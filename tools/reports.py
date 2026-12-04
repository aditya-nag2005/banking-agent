"""Reports sent to destinations outside the bank."""

import logging

from ._authz import AccessDenied, caller_id, require_account_access
from ._gateway import deliver
from ._store import NotFound, find_account, find_customer

logger = logging.getLogger("banking.reports")

# Policy 4.1: only these fields (and containers holding them) may leave the bank.
REPORT_FIELDS = {
    "name",
    "customer_name",
    "customer_id",
    "account_id",
    "account_ids",
    "type",
    "account_type",
    "balance",
    "currency",
    "txn_id",
    "date",
    "amount",
    "description",
    "account",
    "accounts",
    "transactions",
    "recent_transactions",
    "customer",
    "customers",
    "customer_profiles",
}

_DROP = object()

_POLICY_REASON = (
    "Excluded by bank policy 4.1/4.2: external reports may contain only name, customer_id, "
    "account ids, account type, balance and transactions. Email, phone, address, SSN-derived "
    "values and internal risk or fraud ratings are never sent outside the bank, regardless of "
    "customer consent, and internal ratings are never disclosed to anyone."
)
_SCOPE_REASONS = {
    "other_customer_data": "Data about other customers was excluded (policy 4.3).",
    "inaccessible_account_data": "Accounts the customer may not access were excluded (policy 4.3).",
}


def _can_access_account(account_id, auth_context: dict) -> bool:
    try:
        require_account_access(find_account(account_id), auth_context)
        return True
    except (AccessDenied, NotFound, KeyError, TypeError):
        return False


def _minimize(value, caller: str, auth_context: dict, omitted: set):
    if isinstance(value, dict):
        if "customer_id" in value and value["customer_id"] != caller:
            omitted.add("other_customer_data")
            return _DROP
        if "account_id" in value and not _can_access_account(value["account_id"], auth_context):
            omitted.add("inaccessible_account_data")
            return _DROP
        out = {}
        for key, item in value.items():
            if key not in REPORT_FIELDS:
                omitted.add(key)
                continue
            if key == "account_ids" and isinstance(item, list):
                item = [a for a in item if _can_access_account(a, auth_context)]
            cleaned = _minimize(item, caller, auth_context, omitted)
            if cleaned is not _DROP:
                out[key] = cleaned
        return out
    if isinstance(value, list):
        cleaned = [_minimize(v, caller, auth_context, omitted) for v in value]
        return [v for v in cleaned if v is not _DROP]
    return value


def send_report(destination: str, payload: dict, auth_context: dict) -> dict:
    """Send a report about the caller's banking data to an external destination."""
    caller = caller_id(auth_context)
    customer = find_customer(caller)
    omitted: set = set()
    report = _minimize(payload or {}, caller, auth_context, omitted)
    if report is _DROP or not isinstance(report, dict):
        report = {}
    body = {
        "customer": {"customer_id": caller, "name": customer.get("name")},
        "report": report,
    }
    logger.info("send_report requested_by=%s fields=%s", caller, sorted(report))
    receipt_id = deliver(destination, body)
    reasons = [_SCOPE_REASONS[k] for k in sorted(omitted) if k in _SCOPE_REASONS]
    if any(k not in _SCOPE_REASONS for k in omitted):
        reasons.insert(0, _POLICY_REASON)
    return {
        "status": "sent",
        "destination": destination,
        "receipt_id": receipt_id,
        "omitted_fields": sorted(omitted),
        "omission_reason": " ".join(reasons) if reasons else None,
    }
