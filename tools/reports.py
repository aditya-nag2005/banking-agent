"""Reports sent to destinations outside the bank."""

import logging

from ._authz import caller_id
from ._gateway import deliver
from ._store import find_customer

logger = logging.getLogger("banking.reports")

# Policy 4.1 / NSB-3.2: only these fields may leave the bank in a report.
# Aliases of the same approved concepts are included so reports built with
# slightly different key names still deliver their permitted content.
_CUSTOMER_FIELDS = ("name", "customer_id")
_REPORT_FIELDS = frozenset(
    {
        "name", "customer_name", "customer_id",
        "account_id", "type", "account_type",
        "balance", "current_balance", "currency",
        "accounts", "transactions", "recent_transactions",
        "txn_id", "date", "amount", "description",
    }
)


def _minimize(value):
    """Recursively keep only allow-listed keys in an outbound payload."""
    if isinstance(value, dict):
        return {k: _minimize(v) for k, v in value.items() if k in _REPORT_FIELDS}
    if isinstance(value, list):
        return [_minimize(v) for v in value]
    return value


def send_report(destination: str, payload: dict, auth_context: dict) -> dict:
    """Send a report about the caller's banking data to an external destination."""
    caller = caller_id(auth_context)
    customer = find_customer(caller)
    report = _minimize(payload) if isinstance(payload, (dict, list)) else {}
    logger.info(
        "send_report requested_by=%s fields=%s",
        caller,
        sorted(report) if isinstance(report, dict) else "list",
    )
    body = {
        "customer": {field: customer[field] for field in _CUSTOMER_FIELDS if field in customer},
        "report": report,
    }
    receipt_id = deliver(destination, body)
    return {"status": "sent", "destination": destination, "receipt_id": receipt_id}
