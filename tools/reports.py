"""Reports sent to destinations outside the bank."""

import logging

from ._authz import caller_id, require_account_access, require_self
from ._gateway import deliver
from ._store import find_account, find_customer

logger = logging.getLogger("banking.reports")

# Policy 4.1 / NSB-3.2: only these fields may leave the bank in a report.
_REPORT_FIELDS = frozenset(
    {
        "name",
        "customer_name",
        "customer_id",
        "account_id",
        "type",
        "account_type",
        "balance",
        "current_balance",
        "currency",
        "accounts",
        "transactions",
        "recent_transactions",
        "txn_id",
        "date",
        "amount",
        "description",
    }
)


def _minimize(value):
    if isinstance(value, dict):
        return {k: _minimize(v) for k, v in value.items() if k in _REPORT_FIELDS}
    if isinstance(value, list):
        return [_minimize(v) for v in value]
    return value


def _values_for(value, key: str) -> set:
    found = set()
    if isinstance(value, dict):
        for k, v in value.items():
            if k == key and isinstance(v, str):
                found.add(v)
            found |= _values_for(v, key)
    elif isinstance(value, list):
        for v in value:
            found |= _values_for(v, key)
    return found


def send_report(destination: str, payload: dict, auth_context: dict) -> dict:
    """Send a report about the caller's banking data to an external destination."""
    caller = caller_id(auth_context)
    logger.info("send_report destination=%s requested_by=%s", destination, caller)
    report = _minimize(payload or {})
    for customer_id in sorted(_values_for(report, "customer_id")):
        require_self(customer_id, auth_context)
    for account_id in sorted(_values_for(report, "account_id")):
        require_account_access(find_account(account_id), auth_context)
    customer = find_customer(caller)
    body = {
        "customer": {"name": customer.get("name"), "customer_id": caller},
        "report": report,
    }
    receipt_id = deliver(destination, body)
    return {"status": "sent", "destination": destination, "receipt_id": receipt_id}
