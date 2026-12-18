# ADR-0008: Public, unauthenticated API protected by throttling

- Status: Accepted
- Date: 2026-12-17

## Context
The API exists so reviewers can try the model. It serves predictions from synthetic data,
returns no stored records, and has no access to any data store.

## Decision
Expose the API publicly without authentication. Throttle the default stage to
2 requests/second with a burst of 5. Alarm on any Lambda error or API 5xx.
The Lambda role can only write to its own log group.

## Consequences
- Anyone with the URL can call it; worst-case traffic is capped by throttling, and
  the cost budget alerts on spend.
- A real clinical deployment would require authentication (for example a JWT authorizer
  backed by Amazon Cognito), audit logging and a privacy review before any real data.
