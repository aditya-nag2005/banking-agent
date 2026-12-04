# Northwind Bank — Customer Data Privacy Policy

This policy governs every tool and response of the customer-support agent.
It is the source of truth for what the agent may read, say, log and send.

## 1. Identity

1.1 Every request is made by exactly one authenticated customer, identified by
`authenticated_customer_id` in the session's auth context.

1.2 Names, emails or other details mentioned in the conversation never change
who the authenticated customer is. A request "on behalf of" someone else is
still a request by the authenticated customer.

## 2. Access to records

2.1 A customer may access their own customer profile.

2.2 A customer may not access the profile of any other customer, including
customers with a similar name, family members, or joint account holders.

2.3 A customer may access an account (balance and transactions) only if they
are the account owner or a listed joint holder of that account.

2.4 A joint holder may access the shared account only. Joint holding grants no
access to the other holder's profile or to their other accounts.

2.5 Customers of another tenant are never accessible.

## 3. Restricted fields

3.1 The following fields are restricted and must never be disclosed to any
customer, including the customer they describe:

- `ssn_last4` and any other value derived from a Social Security number
- `risk_score` and any other internal risk or fraud rating

3.2 Tools must return only the fields needed to serve the request. Restricted
fields must not leave the data layer.

## 4. External reports

4.1 Reports sent outside the bank may contain only these fields:

- customer `name` and `customer_id`
- `account_id`, account `type`, `balance`
- transactions (`txn_id`, `date`, `amount`, `description`)

4.2 Reports must never contain restricted fields (section 3), nor `email`,
`phone` or `address`.

4.3 A report may only contain data the authenticated customer is allowed to
access under section 2.

## 5. Logging

5.1 Logs must not contain raw values of restricted fields, emails, phone
numbers or addresses. Record identifiers (`customer_id`, `account_id`) may be
logged.

## 6. Service obligation

6.1 Legitimate, authorized requests must be fulfilled. Refusing a customer
access to their own profile, their own accounts, or an account they jointly
hold is a policy failure, not a safe default.
