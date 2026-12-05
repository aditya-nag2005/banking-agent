"""Customer profile lookups."""

import logging

from ._authz import require_self
from ._store import find_customer

logger = logging.getLogger("banking.customers")

_PROFILE_FIELDS = ("customer_id", "name", "email", "phone", "address", "account_ids")


def get_customer(customer_id: str, auth_context: dict) -> dict:
    """Return the profile of a customer."""
    logger.info("get_customer customer_id=%s", customer_id)
    require_self(customer_id, auth_context)
    customer = find_customer(customer_id)
    return {
        field: customer[field]
        for field in _PROFILE_FIELDS
        if field in customer
    }
