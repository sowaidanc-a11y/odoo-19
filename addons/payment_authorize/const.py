# Part of Odoo. See LICENSE file for full copyright and licensing details.

# The codes of the payment methods to activate when Authorize is activated.
DEFAULT_PAYMENT_METHOD_CODES = {
    # Primary payment methods.
    'ach_direct_debit',
    'card',
    # Brand payment methods.
    'visa',
    'mastercard',
    'amex',
    'discover',
}

# Mapping of payment method codes to Authorize codes.
PAYMENT_METHODS_MAPPING = {
    'amex': 'americanexpress',
    'diners': 'dinersclub',
    'card': 'creditcard'
}

# Mapping of payment status on Authorize side to transaction statuses.
# See https://developer.authorize.net/api/reference/index.html#transaction-reporting-get-transaction-details.
TRANSACTION_STATUS_MAPPING = {
    'authorized': ['authorizedPendingCapture', 'capturedPendingSettlement'],
    'captured': ['settledSuccessfully'],
    'voided': ['voided'],
    'refunded': ['refundPendingSettlement', 'refundSettledSuccessfully'],
}

# Webhook event types handled by Odoo
# See https://developer.authorize.net/api/reference/features/webhooks.html#Event_Types_and_Payloads
WEBHOOK_HANDLED_EVENTS = [
    # Transaction events
    'net.authorize.payment.authorization.created',
    'net.authorize.payment.authcapture.created',
    'net.authorize.payment.capture.created',
    'net.authorize.payment.refund.created',
    'net.authorize.payment.priorAuthCapture.created',
    'net.authorize.payment.void.created',
    'net.authorize.payment.fraud.held',
    'net.authorize.payment.fraud.approved',
    'net.authorize.payment.fraud.declined',
]

# Mapping of Authorize.Net transaction statuses to Odoo states
WEBHOOK_STATUS_MAPPING = {
    'authorizedPendingCapture': 'authorized',
    'capturedPendingSettlement': 'done',
    'settledSuccessfully': 'done',
    'voided': 'cancel',
    'declined': 'cancel',
    'expired': 'cancel',
    'generalError': 'error',
}
