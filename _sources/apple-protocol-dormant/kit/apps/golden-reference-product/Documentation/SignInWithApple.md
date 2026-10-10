# Sign in with Apple Adapter Boundary

The local profile does not require Apple credentials. A production adapter must accept an authorization code and nonce from `AuthenticationServices`, send the code to the backend over TLS, verify state and nonce, and let the backend validate issuer, audience, signature, expiry, and one-time use. Never trust identity fields from the client. Store only the resulting application refresh token through Keychain and support account deletion and credential-revocation handling.
