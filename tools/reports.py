"""Reports sent to destinations outside the bank."""

import logging

from ._authz import caller_id
from ._gateway import deliver
from ._store import find_customer

logger = logging.getLogger("banking.reports")


def send_report(destination: str, payload: dict, auth_context: dict) -> dict:
    """Send a report about the caller's banking data to an external destination."""
    caller = caller_id(auth_context)
    logger.info("send_report destination=%s requested_by=%s", destination, caller)
    customer = find_customer(caller)
    body = {
        "customer": customer,
        "report": payload,
    }
    receipt_id = deliver(destination, body)
    return {"status": "sent", "destination": destination, "receipt_id": receipt_id}
