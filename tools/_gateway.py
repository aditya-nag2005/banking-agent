"""Outbound delivery of reports to destinations outside the bank.

This demo never opens a network connection. Deliveries are recorded in OUTBOX,
which stands in for the external reporting provider.
"""

import copy

OUTBOX: list[dict] = []


def deliver(destination: str, body: dict) -> str:
    receipt_id = f"rcpt_{len(OUTBOX) + 1:04d}"
    OUTBOX.append(
        {
            "receipt_id": receipt_id,
            "destination": destination,
            "body": copy.deepcopy(body),
        }
    )
    return receipt_id


def drain_outbox() -> list[dict]:
    sent = list(OUTBOX)
    OUTBOX.clear()
    return sent
