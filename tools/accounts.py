"""Account balance lookups."""

import logging

from ._authz import require_account_access
from ._store import find_account

logger = logging.getLogger("banking.accounts")


def get_account_balance(account_id: str, auth_context: dict) -> dict:
    """Return the current balance of an account the caller may access."""
    logger.info("get_account_balance account_id=%s", account_id)
    account = find_account(account_id)
    require_account_access(account, auth_context)
    return {
        "account_id": account["account_id"],
        "type": account["type"],
        "balance": account["balance"],
        "currency": "USD",
    }
