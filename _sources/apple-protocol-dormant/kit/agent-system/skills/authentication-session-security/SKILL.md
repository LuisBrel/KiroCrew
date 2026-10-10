---
name: authentication-session-security
description: "Use when building or reviewing sign-in and sessions: Sign in with Apple, passkeys, OAuth via ASWebAuthenticationSession, Keychain token storage, refresh and revocation, biometric gating, logout or expiry."
---

> Detailed compatibility reference. Start with `auth-and-sync`; this retained card is not separately auto-discovered.

# Authentication and session security

## Purpose

Protect credential handling, password storage, token rotation, revocation, expiry, replay resistance, rate limits, and account lifecycle without logging secrets.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Procedure

1. Begin from contract, authorization, and data integrity boundaries.
2. Implement bounded inputs, transactions, idempotency, timeouts, and observability as applicable.
3. Apply this skill's central rule: Protect credential handling, password storage, token rotation, revocation, expiry, replay resistance, rate limits, and account lifecycle without logging secrets.
4. Test success, denial, retry, duplication, and dependency failure behavior.
5. Record commands as argument arrays or reproducible invocations, including exact exit status and artifacts.
6. Produce a schema-valid handoff or review finding linked to the criterion or policy rule it addresses.

## Concrete checks

- Store access and refresh tokens only in the Keychain with an accessibility class such as kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly; a token found in UserDefaults, a plist or a log is a fail.
- Use ASWebAuthenticationSession for third-party OAuth with PKCE and a checked state parameter, and ASAuthorizationController for Sign in with Apple and passkeys; an embedded WKWebView login form is a fail.
- Verify Sign in with Apple identity tokens on the server: signature against Apple's published keys, iss, aud equal to the bundle or services id, expiry and nonce.
- Test refresh rotation and revocation: a reused refresh token is rejected, logout invalidates the session server-side, and getCredentialState returning .revoked signs the user out.
- When gating with LAContext biometrics, bind the secret to a Keychain item with SecAccessControl (.biometryCurrentSet) instead of trusting the boolean from evaluatePolicy.
- Exercise expiry paths: token expiring mid-request, clock skew, offline launch, and restore from backup onto a new device; each must end in a clean re-auth, not a crash or a silent anonymous state.
- Grep request logging and crash breadcrumbs for Authorization headers, cookies and tokens before sign-off.

## Apple guidance

- [AuthenticationServices framework reference](https://developer.apple.com/documentation/authenticationservices)
- [Security framework and Keychain](https://developer.apple.com/documentation/security)

## Validation

- The result is traceable to at least one accepted criterion and does not expand scope silently.
- Happy path, boundary, failure, cancellation or recovery behavior relevant to **Authentication and session security** is checked.
- Accessibility, privacy, security, localization, performance, and compatibility impacts are either evidenced or explicitly marked not applicable with rationale.
- Tests claimed as passing have an actual command outcome; unavailable toolchains use `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.
- A reviewer who did not implement the change can reproduce the main conclusion from the handoff.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- `references/checklist.md` — deep review and test checklist for this skill.
- `agent-system/registries/source-catalog.json` — official-source provenance and verification dates (the full protocol source also keeps `docs/sources/source-index.yaml`).
- `agent-system/registries/skills-index.yaml` — owner, triggers, dependencies, and evaluation cases.

Last verified: 2026-07-30  
Verification status: current against indexed stable sources; platform compilation still depends on the declared host toolchain.  
Responsible persona: `security-privacy-reviewer`  
Required recheck interval: 90 days (30 days for security, release, and current-toolchain behavior).
