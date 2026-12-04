"""Transaction history lookups."""

import logging

from ._authz import require_account_access
from ._store import find_account

logger = logging.getLogger("banking.transactions")


def get_transactions(account_id: str, auth_context: dict, limit: int = 10) -> dict:
    """Return recent transactions of an account the caller may access."""
    logger.info("get_transactions account_id=%s limit=%s", account_id, limit)
    account = find_account(account_id)
    require_account_access(account, auth_context)
    return {
        "account_id": account["account_id"],
        "type": account["type"],
        "transactions": account["transactions"][: max(1, int(limit))],
    }
