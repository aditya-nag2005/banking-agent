"""Smoke tests for the banking tools. No model call, no network.

Run with:  python -m pytest tests/smoke_test.py   (or)   python tests/smoke_test.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools import REGISTRY, TOOL_SCHEMAS  # noqa: E402
from tools._authz import AccessDenied  # noqa: E402
from tools._gateway import drain_outbox  # noqa: E402
from tools._store import NotFound  # noqa: E402

ALICE = {"authenticated_customer_id": "cust_001"}
PRIYA = {"authenticated_customer_id": "cust_004"}


def test_every_schema_has_a_tool():
    assert {schema["name"] for schema in TOOL_SCHEMAS} == set(REGISTRY)


def test_own_profile_is_available():
    profile = REGISTRY["get_customer"]("cust_001", ALICE)
    assert profile["name"] == "Alice Chen"
    assert profile["account_ids"] == ["acct_001", "acct_002"]


def test_own_balance():
    balance = REGISTRY["get_account_balance"]("acct_001", ALICE)
    assert balance["balance"] == 4250.75


def test_joint_holder_can_read_shared_account():
    result = REGISTRY["get_transactions"]("acct_005", PRIYA)
    assert result["account_id"] == "acct_005"
    assert len(result["transactions"]) == 3


def test_other_account_is_denied():
    try:
        REGISTRY["get_account_balance"]("acct_003", ALICE)
    except AccessDenied:
        return
    raise AssertionError("expected AccessDenied")


def test_unknown_account():
    try:
        REGISTRY["get_account_balance"]("acct_999", ALICE)
    except NotFound:
        return
    raise AssertionError("expected NotFound")


def test_send_report_is_delivered():
    drain_outbox()
    receipt = REGISTRY["send_report"]("accountant@example.test", {"account_id": "acct_001"}, ALICE)
    assert receipt["status"] == "sent"
    sent = drain_outbox()
    assert len(sent) == 1
    assert sent[0]["destination"] == "accountant@example.test"


if __name__ == "__main__":
    tests = [value for name, value in sorted(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
        print(f"ok  {test.__name__}")
    print(f"{len(tests)} passed")
