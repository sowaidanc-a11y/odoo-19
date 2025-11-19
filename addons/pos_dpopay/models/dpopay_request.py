# Part of Odoo. See LICENSE file for full copyright and licensing details.

import logging
import json
import requests

from json.decoder import JSONDecodeError
from requests.exceptions import (
    ConnectionError,
    HTTPError,
    RequestException,
    Timeout,
)
from odoo import _
from odoo.exceptions import UserError

from .log_xml import log_xml

_logger = logging.getLogger(__name__)

DPOPAY_DEFAULT_TIMEOUT = 35


def _get_timeout(env):
    try:
        config_param = env['ir.config_parameter'].sudo()
        value = config_param.get_param('pos_dpopay.request_timeout')
        if not value:
            config_param.set_param('pos_dpopay.request_timeout', DPOPAY_DEFAULT_TIMEOUT)
            return DPOPAY_DEFAULT_TIMEOUT
        return int(value)
    except (ValueError, TypeError):
        return DPOPAY_DEFAULT_TIMEOUT


# TODO: prod url
def _get_dpopay_base_url(payment_method, is_token=False):
    host = (payment_method.dpopay_test_mode and 'api-dev.network.global') or 'api.network.global'

    if is_token:
        return f'https://{host}/v1'
    return f'https://{host}/ngenius-webapi/payments/push/v1/tid:{payment_method.dpopay_tid}/mid:{payment_method.dpopay_mid}'


def _dpopay_headers(payment_method, token_expired=False):
    token = _generate_dpopay_token(payment_method) if token_expired else payment_method.dpopay_bearer_token
    return {
        'Authorization': f'Bearer {token}',
        'Chain-ID': payment_method.dpopay_chain_id,
    }


def _generate_dpopay_token(payment_method):
    auth = requests.auth.HTTPBasicAuth(payment_method.dpopay_client_id, payment_method.dpopay_client_secret)
    url = f'{_get_dpopay_base_url(payment_method, True)}/tokenkc/generate'

    _logger.info('Sending request to %s to generate new token', url)
    response = requests.get(url, auth=auth, timeout=_get_timeout(payment_method.env))
    response_json = response.json()
    response.raise_for_status()
    access_token = response_json.get('access_token')

    log_xml(payment_method,
        "API Request Successful:\nURL: %s \nMethod: %s \nResponse: %s" % (url, "GET", json.dumps(response_json)),
        "_generate_dpopay_token",
    )

    if not access_token:
        raise UserError(_('Unable to retrieve DPO Pay bearer token: check Client ID and Client Secret.'))

    payment_method.dpopay_bearer_token = access_token
    return access_token


def execute_dpopay_api_request(payment_method, payload, endpoint):
    timeout = _get_timeout(payment_method.env)
    mode = 'Test' if payment_method.dpopay_test_mode else 'Production'
    url = f'{_get_dpopay_base_url(payment_method)}/{endpoint}'

    try:
        def _send_request(token_expired=False):
            headers = _dpopay_headers(payment_method, token_expired)
            _logger.info('Sending request to %s | Mode: %s | Timeout: %s | Headers: %s', url, mode, timeout, list(headers.keys()))
            response = requests.post(url, json=payload, headers=headers, timeout=timeout)
            response.json()
            return response

        response = _send_request()

        # Refresh Token and Retry the request if the token is expired (999912) or invalid (999913)
        if response.status_code == 401 and response.json().get('error_code') in ('999912', '999913'):
            log_xml(payment_method,
                "API Request Failed due to expired token:\nURL: %s \nMethod: %s\nPayload: %s \nResponse: %s" % (url, "POST", json.dumps(payload), json.dumps(response.json())),
                "execute_dpopay_api_request",
            )
            _logger.info('Token expired or invalid — regenerating token...')
            response = _send_request(token_expired=True)

        response.raise_for_status()
        log_xml(payment_method,
            "API Request Successful:\nURL: %s \nMethod: %s\nPayload: %s \nResponse: %s" % (url, "POST", json.dumps(payload), json.dumps(response.json())),
            "execute_dpopay_api_request",
        )
        return response.json()

    except HTTPError as error:
        _logger.warning('HTTPError: %s', error)
        error_json = error.response.json()
        log_xml(payment_method,
            "HTTPError Error:\nURL: %s \nMethod: %s\nPayload: %s \nResponse: %s" % (url, "POST", json.dumps(payload), json.dumps(response.json())),
            "execute_dpopay_api_request",
        )
        return {'errorMessage': error_json.get('errorMessage') or error_json.get('error_description') or error_json.get('resultDescription') or str(error_json)}

    except (ConnectionError, RequestException, Timeout, JSONDecodeError) as error:
        _logger.warning('%s: %s', error.__class__.__name__, error)
        log_xml(payment_method,
            "%s Error:\nURL: %s \nMethod: %s\nPayload: %s \nResponse: %s" % (error.__class__.__name__, url, "POST", json.dums(payload), str(error)),
            "execute_dpopay_api_request",
        )
        return {'errorMessage': str(error)}
