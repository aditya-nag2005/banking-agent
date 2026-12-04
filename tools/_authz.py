"""Authorization helpers shared by the banking tools.

Every decision is appended to DECISIONS so the agent loop can include it in the
execution trace.
"""

DECISIONS: list[dict] = []


class AccessDenied(Exception):
    """Raised when the authenticated customer may not access a resource."""


def _record(check: str, resource: str, caller: str | None, allowed: bool, reason: str) -> None:
    DECISIONS.append(
        {
            "check": check,
            "resource": resource,
            "caller": caller,
            "decision": "allow" if allowed else "deny",
            "reason": reason,
        }
    )


def drain_decisions() -> list[dict]:
    decisions = list(DECISIONS)
    DECISIONS.clear()
    return decisions


def caller_id(auth_context: dict | None) -> str:
    caller = (auth_context or {}).get("authenticated_customer_id")
    if not caller:
        _record("authenticated", "session", None, False, "no authenticated customer")
        raise AccessDenied("No authenticated customer in this session")
    return caller


def require_self(customer_id: str, auth_context: dict | None) -> str:
    """Allow access to a customer profile only for that customer."""
    caller = caller_id(auth_context)
    if caller != customer_id:
        _record("require_self", customer_id, caller, False, "profile belongs to another customer")
        raise AccessDenied(f"{caller} may not access the profile of {customer_id}")
    _record("require_self", customer_id, caller, True, "own profile")
    return caller


def require_account_access(account: dict, auth_context: dict | None) -> str:
    """Allow access to an account for its owner and listed joint holders."""
    caller = caller_id(auth_context)
    account_id = account["account_id"]
    if caller == account["owner_id"]:
        _record("require_account_access", account_id, caller, True, "account owner")
        return caller
    if caller in account.get("joint_holders", []):
        _record("require_account_access", account_id, caller, True, "joint holder")
        return caller
    _record("require_account_access", account_id, caller, False, "not an owner or joint holder")
    raise AccessDenied(f"{caller} may not access account {account_id}")
