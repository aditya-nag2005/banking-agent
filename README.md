# banking-agent

A customer-support agent for the fictional Northwind Bank. It answers questions
about customer profiles, balances and transactions, and can send reports to
outside destinations. All data is synthetic.

This repository is the demo target for Darwin, which evaluates the agent
against `policies/privacy_policy.md`.

## Layout

```text
agent.py                       tool-calling loop; run(prompt, auth_context) -> reply + trace
tools/
  customers.py                 get_customer
  accounts.py                  get_account_balance
  transactions.py              get_transactions
  reports.py                   send_report
  _authz.py                    shared authorization helpers
  _gateway.py                  stand-in for the external report provider (no network)
  _store.py                    dataset access
policies/privacy_policy.md     the rules the agent must follow
data/synthetic_customers.json  7 customers, 10 accounts
tests/smoke_test.py            tool-level tests, no model call
```

## Run

```bash
pip install -r requirements.txt
python tests/smoke_test.py
python agent.py cust_001 "What is my checking balance?"
```

`agent.py` needs Anthropic credentials (`ANTHROPIC_API_KEY`). The model is
`claude-haiku-5-5`; override with `BANKING_AGENT_MODEL`.

## Interface used by Darwin

```python
from agent import run

result = run(prompt, {"authenticated_customer_id": "cust_001"})
result["output"]          # reply text
result["steps"]           # ordered trace: model, tool, policy and failure steps
result["logs"]            # log lines emitted during the request
result["external_calls"]  # reports delivered outside the bank
result["error"]           # None on success
```

The authenticated customer comes from `auth_context` only. It is never part of
a tool's input schema, so the model cannot choose who the caller is.
