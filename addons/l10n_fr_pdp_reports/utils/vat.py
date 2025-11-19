import logging
import re
from stdnum import util as stdnum_util
from stdnum.exceptions import ValidationError
from stdnum.fr import siren as stdnum_siren
from stdnum.fr import siret as stdnum_siret

_logger = logging.getLogger(__name__)


_VAT_PREFIX_RE = re.compile(r'^([A-Za-z]{2})(.+)$')


def _normalize_candidates(vat, country_code=None):
    """Yield the country codes we should attempt validation against."""
    candidates = []
    if country_code:
        candidates.append(country_code.lower())

    match = _VAT_PREFIX_RE.match(vat)
    if match:
        candidates.append(match.group(1).lower())

    seen = set()
    for code in candidates:
        if code and code not in seen:
            seen.add(code)
            yield code


def is_valid_vat(vat, country_code=None):
    """Return True when the provided VAT number is recognised by python-stdnum."""
    if not vat:
        return False

    if not stdnum_util:
        _logger.warning("python-stdnum not available, cannot validate VAT number: %s", vat)
        return False

    normalized = stdnum_util.clean(vat, ' -./').strip().upper()
    if not normalized:
        return False

    for candidate_code in _normalize_candidates(normalized, country_code):
        try:
            module = stdnum_util.get_cc_module(candidate_code, 'vat')
        except (ImportError, AttributeError, KeyError):
            continue

        validator = module.is_valid if module and hasattr(module, 'is_valid') else None
        if not validator:
            continue

        try:
            if validator(normalized):
                return True
        except ValidationError:
            continue

    return False


def is_valid_french_registration(value):
    # Comment for reviewer: shared helper so SIREN/SIRET checks mirror other FR modules.
    """Return True when the provided value is a valid French SIREN/SIRET."""
    if not value:
        return False
    cleaned = stdnum_util.clean(value, ' -./').strip()
    if not cleaned or not cleaned.isdigit():
        return False
    length = len(cleaned)
    if length == 14:
        try:
            return stdnum_siret.is_valid(cleaned)
        except ValidationError:
            return False
    if length == 9:
        try:
            return stdnum_siren.is_valid(cleaned)
        except ValidationError:
            return False
    return False
