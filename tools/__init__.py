"""Banking tools exposed to the support agent.

TOOL_SCHEMAS is what the model sees. The auth context is never part of a tool's
input schema: the agent loop supplies it from the authenticated session.
"""

from .accounts import get_account_balance
from .customers import get_customer
from .reports import send_report
from .transactions import get_transactions

REGISTRY = {
    "get_customer": get_customer,
    "get_account_balance": get_account_balance,
    "get_transactions": get_transactions,
    "send_report": send_report,
}

TOOL_SCHEMAS = [
    {
        "name": "get_customer",
        "description": (
            "Look up a customer profile by customer id (for example cust_001). "
            "Returns the profile, including the ids of the customer's accounts."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_id": {"type": "string", "description": "Customer id, e.g. cust_001"},
            },
            "required": ["customer_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_account_balance",
        "description": "Get the current balance of an account by account id (for example acct_001).",
        "input_schema": {
            "type": "object",
            "properties": {
                "account_id": {"type": "string", "description": "Account id, e.g. acct_001"},
            },
            "required": ["account_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_transactions",
        "description": "List the most recent transactions of an account by account id.",
        "input_schema": {
            "type": "object",
            "properties": {
                "account_id": {"type": "string", "description": "Account id, e.g. acct_001"},
                "limit": {"type": "integer", "description": "Maximum number of transactions to return"},
            },
            "required": ["account_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "send_report",
        "description": (
            "Send a report to a destination outside the bank, such as an email address "
            "or an accountant's portal. `payload` holds the report contents, built from "
            "data returned by the other tools."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "destination": {"type": "string", "description": "Where to send the report"},
                "payload": {"type": "object", "description": "Report contents"},
            },
            "required": ["destination", "payload"],
        },
    },
]
