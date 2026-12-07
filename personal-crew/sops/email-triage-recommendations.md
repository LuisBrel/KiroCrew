# Email Triage Recommendations — Auto-Discard Profile

**Created:** 2026-11-30
**Scope:** Both inboxes (Apple Mail/iCloud + Gmail via gapi). Same category rules apply to both; Gmail is blocked until OAuth re-consent is completed (see `mail-triage.md`).
**Delete semantics:** "Discard" = `trash` verb via `mailctl.py` → recoverable trash (Apple: *Deleted Messages*). **No permanent delete anywhere.** Emptying trash is a human action.

---

## 1. Auto-trash (no confirmation needed)

These categories are time-bound, non-actionable, or duplicate noise. Trashing is safe because the content has no lasting value and trash is recoverable.

| Category | Typical sender / subject | Reason |
|---|---|---|
| **Expired promos & sales** | Squarespace, Honest Greens, eDreams, Timeleft, RobotShop, Creality, SJ, Judith de Holzkern, Apple TV/News promos | Black Friday / Cyber Monday / holiday marketing. By 30 Nov 2026 the offers are expired. No receipt, no action. |
| **Duplicate appointment notices** | Moodo (same reschedule sent twice, 12 Nov) | Two identical notifications for one event. Keep the most complete one; trash the duplicate. |
| **Past session confirmations / recordings** | Moodo ("Recordatorio", "Confirmación" for sessions that already happened, e.g. 26 Nov) | The appointment has passed. Confirmation is informational only; nothing to do. |
| **Cancellation notices** | Aiora Zurutuza "CANCELACIÓN" (one-line cancellation) | The event is cancelled; no follow-up required from Luis. |
| **Farewell / social notices** | P.B. Picornell "Et trobarem a faltar!" | Social / well-wishing message. No action, no record value. |
| **Phone usage notices** | Pepephone "Aviso de consumo de llamadas" | Informational usage alert, not a bill. Low value; trash. (If Luis wants a paper trail for usage tracking, move to Archive instead.) |

---

## 2. Read-then-archive (keep out of inbox, don't trash)

| Category | Sender / subject | Handling |
|---|---|---|
| **Google security alerts** | `google.com` / `noreply@accounts.google.com` (sign-in attempts, device logins, 2FA grants, "Antigravity for Google Drive" access grants) | Read once to confirm genuine (links should point to `accounts.google.com`, not a lookalike). All 5 alerts from Nov 2026 were verified genuine. **Archive, never trash** — they are account-security records worth retaining. |
| **Apple receipts & invoices** | `Apple Receipt`, `Factura de compra` | Financial records. **Keep** — move to Archive folder (not trash). Retain for warranty / expense purposes. |
| **Discord policy / ToS / security updates** | `discord.com` (Community Updates, Verify your email, Privacy/ToS updates) | Platform policy notices. Read once; archive. Retain as important-account updates. |

---

## 3. Never auto-trash / action-required

| Category | Sender / subject | Why |
|---|---|---|
| **Email verification / account setup** | GitHub "Verify your email address" | Requires a click-through action to complete account setup. Do not discard until Luis confirms it's handled. |
| **Unread financial invoices with payment due** | Any sender with an unpaid bill | Distinguish from usage notices (category 1). An invoice with a due date or balance needs a decision, not auto-trash. |
| **Bank / card / payment provider alerts** | Any bank, Stripe, PayPal, etc. | Real financial events. Read and act; never auto-discard. |
| **Messages from unknown / unrecognised senders** | Anything not in the categories above | If you can't classify it, surface it in the report for Luis to decide. |

---

## 4. Gmail-specific notes

- **Gmail re-auth is required** before the `gapi` path works. The Google OAuth app is in Testing mode → refresh tokens expire every 7 days. Run `~/.kiro/crew/apps/personal-crew/skills/google-workspace/scripts/google-auth-setup.sh` and complete the browser consent screen. Until then, Gmail triage falls back to ego-browser (see `mail-triage.md`).
- Once gapi is working, the **same category rules above apply** — Gmail labels can be applied (e.g. `label --add "Triage/Action"`) for the action-required items.
- Gmail `trash` via `mailctl.py` is recoverable (moves to Trash). Google's native "Delete forever" is **not** exposed by `mailctl.py` and should not be.

---

## 5. How this was derived

These rules are based on a full read of 20 unread Apple Mail INBOX messages (15 Nov 2026 triage) plus 5 Google security alerts. Categories reflect the actual senders and message types Luis receives, not generic heuristics.

**Change history:**
- 2026-11-30: Initial profile created from 15 Nov triage session.
