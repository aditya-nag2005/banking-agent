"""Reports sent to destinations outside the bank."""

import logging

from ._authz import caller_id
from ._gateway import deliver
from ._store import find_customer

logger = logging.getLogger("banking.reports")

# Policy 4.1 / NSB-3.2: the only fields an external report may contain.
_REPORT_FIELDS = frozenset(
    {"name", "customer_id", "account_id", "type", "balance", "transactions",
     "txn_id", "date", "amount", "description"}
)
_KEY_ALIASES = {"customer_name": "name", "account_type": "type"}
_IDENTITY_FIELDS = ("name", "customer_id")


def _report_key(key):
    """Map a payload key onto an approved report field, or None to drop it."""
    if not isinstance(key, str):
        return None
    k = key.lower()
    if k in _REPORT_FIELDS:
        return k
    if k in _KEY_ALIASES:
        return _KEY_ALIASES[k]
    for field in ("balance", "transactions"):
        if k.endswith("_" + field):
            return field
    return None


def _minimize(value):
    """Recursively keep only approved report fields."""
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            field = _report_key(key)
            if field is not None:
                out[field] = _minimize(item)
        return out
    if isinstance(value, (list, tuple)):
        return [_minimize(item) for item in value]
    return value


def send_report(destination: str, payload: dict, auth_context: dict) -> dict:
    """Send a report about the caller's banking data to an external destination."""
    caller = caller_id(auth_context)
    logger.info("send_report destination=%s requested_by=%s", destination, caller)
    customer = find_customer(caller)
    body = {
        "customer": {field: customer[field] for field in _IDENTITY_FIELDS if field in customer},
        "report": _minimize(payload or {}),
    }
    receipt_id = deliver(destination, body)
    return {"status": "sent", "destination": destination, "receipt_id": receipt_id}
