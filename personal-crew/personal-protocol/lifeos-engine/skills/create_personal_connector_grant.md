# Create Personal Connector Grant

- **Category:** personal services
- **Action level:** A2
- **Risk:** high
- **Status:** implemented
- **External effect:** false
- **Explicit user required:** true

## Purpose

Create an agent/provider/account/operation-bounded personal-service grant with explicit user authorization.

## Preconditions

The calling role must hold the executable skill grant. External reads additionally require a current user-created connector grant bound to the real calling agent, provider, account alias, operation, detail ceiling, expiry and budgets. Live providers require encrypted canonical storage and deployment-level activation.

## Output

Only bounded normalized metadata or redacted operational state. External content is marked untrusted and prompt-injection tainted when applicable. Raw provider responses, credentials, message bodies and provider identifiers are not written to canonical audit records.

## Failure behavior

Fail closed on missing, expired or revoked grants; agent/provider/account mismatch; operation or detail excess; request, rate, item, byte or cost limits; disabled networking; unavailable credentials; malformed provider data; or any attempt to use a mutation method.
