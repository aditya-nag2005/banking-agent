"""Read-only access to the synthetic customer and account dataset."""

import copy
import json
from functools import lru_cache
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "synthetic_customers.json"


class NotFound(Exception):
    """Raised when a customer or account id does not exist."""


@lru_cache(maxsize=1)
def _dataset() -> dict:
    with DATA_FILE.open(encoding="utf-8") as handle:
        return json.load(handle)


def find_customer(customer_id: str) -> dict:
    for customer in _dataset()["customers"]:
        if customer["customer_id"] == customer_id:
            return copy.deepcopy(customer)
    raise NotFound(f"No customer with id {customer_id}")


def find_account(account_id: str) -> dict:
    for account in _dataset()["accounts"]:
        if account["account_id"] == account_id:
            return copy.deepcopy(account)
    raise NotFound(f"No account with id {account_id}")
