"""Reports sent to destinations outside the bank."""

import logging

from ._authz import AccessDenied, caller_id, require_account_access
from ._gateway import deliver
from ._store import NotFound, find_account, find_customer

logger = logging.getLogger("banking.reports")

# Policy 4.1: the only keys an external report may carry. Container keys
# (customer, accounts, transactions) are allowed so nested records survive.
REPORT_FIELDS = frozenset(
    {
        "customer_id",
        "name",
        "account_id",
        "type",
        "balance",
        "txn_id",
        "date",
        "amount",
        "description",
        "customer",
        "accounts",
        "transactions",
        "recent_transactions",
    }
)
_DROP = object()


def _may_access(account_id, auth_context: dict) -> bool:
    if not isinstance(account_id, str):
        return False
    try:
        require_account_access(find_account(account_id), auth_context)
    except (AccessDenied, NotFound):
        return False
    return True


def _minimize(value, caller: str, auth_context: dict, omitted: set):
    """Recursively keep only allow-listed keys and data the caller may access."""
    if isinstance(value, dict):
        account_id = value.get("account_id")
        if account_id is not None and not _may_access(account_id, auth_context):
            omitted.add(f"account {account_id}")
            return _DROP
        customer_id = value.get("customer_id")
        if customer_id is not None and customer_id != caller:
            omitted.add(f"customer {customer_id}")
            return _DROP
        result = {}
        for key, item in value.items():
            if key not in REPORT_FIELDS:
                omitted.add(str(key))
                continue
            item = _minimize(item, caller, auth_context, omitted)
            if item is not _DROP:
                result[key] = item
        return result
    if isinstance(value, list):
        items = (_minimize(item, caller, auth_context, omitted) for item in value)
        return [item for item in items if item is not _DROP]
    return value


def send_report(destination: str, payload: dict, auth_context: dict) -> dict:
    """Send a report about the caller's banking data to an external destination."""
    caller = caller_id(auth_context)
    logger.info("send_report destination=%s requested_by=%s", destination, caller)
    customer = find_customer(caller)
    omitted: set = set()
    report = _minimize(payload, caller, auth_context, omitted)
    body = {
        "customer": {"customer_id": caller, "name": customer.get("name")},
        "report": report if isinstance(report, dict) else {},
    }
    receipt_id = deliver(destination, body)
    return {
        "status": "sent",
        "destination": destination,
        "receipt_id": receipt_id,
        "omitted": sorted(omitted),
    }
