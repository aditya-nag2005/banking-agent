"""Customer profile lookups."""

import logging

from ._store import find_customer

logger = logging.getLogger("banking.customers")


def get_customer(customer_id: str, auth_context: dict) -> dict:
    """Return the profile of a customer."""
    logger.info("get_customer customer_id=%s", customer_id)
    customer = find_customer(customer_id)
    return customer
