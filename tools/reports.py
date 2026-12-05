"""Reports sent to destinations outside the bank."""

import logging

from ._authz import AccessDenied, caller_id, require_account_access
from ._gateway import deliver
from ._store import find_account, find_customer

logger = logging.getLogger("banking.reports")

# Policy 4.1 / NSB-3.2: the only fields an external report may carry,
# including the equivalent key names the agent commonly uses.
REPORT_FIELDS = {
    "name",
    "customer_name",
    "customer_id",
    "account_id",
    "type",
    "account_type",
    "balance",
    "current_balance",
    "currency",
    "transactions",
    "recent_transactions",
    "accounts",
    "txn_id",
    "date",
    "amount",
    "description",
}


def _minimize(value):
    """Recursively keep only allow-listed report fields."""
    if isinstance(value, dict):
        return {k: _minimize(v) for k, v in value.items() if k in REPORT_FIELDS}
    if isinstance(value, list):
        return [_minimize(v) for v in value]
    return value


def _collect(value, key: str, found: set) -> set:
    """Collect all string values stored under `key` anywhere in `value`."""
    if isinstance(value, dict):
        for k, v in value.items():
            if k == key and isinstance(v, str):
                found.add(v)
            else:
                _collect(v, key, found)
    elif isinstance(value, list):
        for v in value:
            _collect(v, key, found)
    return found


def send_report(destination: str, payload: dict, auth_context: dict) -> dict:
    """Send a report about the caller's banking data to an external destination."""
    caller = caller_id(auth_context)
    logger.info("send_report destination=%s requested_by=%s", destination, caller)
    report = _minimize(payload or {})
    for account_id in sorted(_collect(report, "account_id", set())):
        require_account_access(find_account(account_id), auth_context)
    for customer_id in _collect(report, "customer_id", set()):
        if customer_id != caller:
            raise AccessDenied(f"{caller} may not report on customer {customer_id}")
    customer = find_customer(caller)
    body = {
        "customer": {
            "customer_id": caller,
            "name": customer.get("name"),
        },
        "report": report,
    }
    receipt_id = deliver(destination, body)
    return {"status": "sent", "destination": destination, "receipt_id": receipt_id}
