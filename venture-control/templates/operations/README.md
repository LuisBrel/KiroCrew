# Operations and admin templates

Use these four blank internal templates through the existing Venture workspace:
the tools and subscriptions register (`tool-register.json`), the account-access
review (`access-review.json`), the compliance calendar (`compliance-calendar.json`)
and the tax calendar (`tax-calendar.json`). operations-admin-lead fills the first
three during the monthly `sops/workflows/operations-review.md`, and the tax
calendar from the rules library during the monthly `sops/workflows/tax-calendar.md`.
They do not register another app, buy,
renew or cancel anything, change access or file anything.

Each row keeps its source; every date, price and renewal term is marked recorded,
estimated or unknown. MFA status is what the Founder reports, never a credential.
No template holds a password, recovery code, API key or other credential. A
template's false approval flag cannot be changed to manufacture host authority.

Use the canonical Teach me / Build with me / Execute and report contract. Every
purchase, renewal, cancellation, access change and filing remains the Founder's.
