# Change 2026-09-16 - Permission modes and Tailnet auto-detection

## What changed

1. **Permission mode in the panel Settings tab: Ask / Trust / YOLO.** The static
   "Permissions" explainer is now a live selector over the reviewed read-only
   requests her runtime offers:
   - **Ask** (default): every request shows the one-shot review card.
   - **Trust**: read-only requests are auto-approved until this call ends
     (session-scoped; it never rides into the next call).
   - **YOLO**: same auto-approval, kept on for future calls until changed.
   Auto-approval goes through the same exact one-shot decision endpoint; a
   rejected approval fails back to the human card instead of losing the
   request. The invariants are unchanged: proposals are read-only, one-shot,
   and the model can never execute anything itself.
2. **Tailnet auto-detection for phone access.** The app page gains a Detect
   button next to Trusted Tailnet host and auto-fills the field when it is
   empty. Detection uses the page's own hostname when it is not loopback
   (the phone case) and otherwise reads KiroCrew's own dashboard URL through
   the new `/api/integration/tailnet-suggest` endpoint - the exact MagicDNS
   origin the owner already publishes to phones. Nothing is guessed from DNS.
   NOTE: the endpoint is backend code and is served after the app backend's
   next restart; the page's loopback-side detection and the rest of this
   change are live on a reload.

## Verification

- UI suite 24/24 (new: trust-mode auto-approval without a card, yolo
  persistence, trust reverting to the stored mode after Stop).
- Backend 48/48 (new: tailnet suggestion reads the KiroCrew dashboard URL and
  fails closed to None on missing/malformed config).
