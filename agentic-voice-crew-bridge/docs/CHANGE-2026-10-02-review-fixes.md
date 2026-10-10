# 2026-10-02 — review fixes (v0.3.8)

A full review of the backend, UI and docs (R14). Each fix has a regression test in
`tests/test_review_fixes.py` that failed on the previous code.

## Backend

- Usage readback no longer races a reservation: `GET /api/usage` folds history under
  the same lock as reserve/release, so a concurrent read cannot erase a hold (cap bypass).
- Provider save: the unused `openai` route is refused up front (it used to crash after
  forwarding); an unreadable `config.json` is reported (409) before anything is
  forwarded, instead of being overwritten with defaults.
- State files are written through a unique temp file per write, so concurrent handlers
  cannot truncate each other's file; config read-modify-write takes a lock.
- Invalid UTF-8 in `config.json`, `usage.json`, `usage-history.json` or a request body
  is an error answer, not a dropped connection. A negative `Content-Length` is refused
  before any read.
- A cap of the wrong type in a hand-edited config falls back to its default and is
  reported as `readError`.
- Runtime health uses the control plane's no-proxy, no-redirect opener, so a runtime
  cannot bounce the probe past the loopback/Tailnet allow-list.
- GPT Audio Mini is `catalog-only`: it cannot be a default, a role agent or a started
  session, and its runtime readback says so (it used to blame Think Fast 1.0).
- A cloud spend cap of 0 refuses cloud routes; otherwise cloud spend is reported as not
  metered (there is still no authoritative usage receipt).
- A reservation open at midnight is charged to the new day when it is released.
- An omitted role model keeps its default; the control URL is stored as validated; the
  Tailnet suggestion offers only a host the validator accepts; a boolean
  `...Configured` status flag survives redaction (secrets still do not).
- Proxy signatures compare as bytes, as the gateway's own verifier does, so a non-ASCII
  header is a refusal, not an exception.
- `credential_store` imports on every OS (the Keychain lookup still runs on macOS only).
- One version (0.3.8) in app.json, the UI package, the User-Agent and the server banner.

## Verifier and tests

- `scripts/verify_bridge_contract.py` digests and requires `backend/proxy_auth.py` and
  `backend/credential_store.py`; its offline check also forbids `http`, `http.client`
  and `ssl`; an unreadable `app.json` is a FAIL, not a traceback.
- Tests read sources as UTF-8 and use temporary data folders throughout.

## UI (source and hand-mirrored bundle; rebuild on the Mac)

- The chip's Settings readout finds the xAI profile (the catalog says provider `grok`;
  the chip looked for `xai`, so the requalification state never showed). The UI test
  fixture now uses the real provider value.
- Four tabs, four columns; the chip header reads Wanda.
- A start interrupted by a chat switch clears the shared busy flag, so Stop is not
  left disabled in every chat.
- Default and role selects allow only startable profiles and name the status of the
  others; the OpenRouter credential card shows the pipeline route; the readiness
  line says "Selected voice runtime ready"; the new `catalog_only` state has a label.
- The standalone preview's SDK shim answers the page's own `/apps/...` routes and
  its fixtures match the backend catalog.

`ui/dist/` was edited by hand to mirror each `ui/src/` change, because no Node
toolchain is installed on the review host (`node --check` passes on both bundles,
and `tests/test_review_fixes.py::UiSourceAndBundle` pins each fix in both).
`npm ci && npm test && npm run build` on the Mac regenerates the bundle.

Not changed (left for a Mac session with the UI toolchain, each needs a rebuild and
a mounted test): the page's stale-closure Tailnet auto-detect, its full refresh on
every slot pick and `chat_status` event, the approvals nav badge that never counts
down, receipt announcements living inside the mounted control, the live error being
cleared when a control opens, and loading profiles with `Promise.all`.

## Docs

README (the chip and the page, build-before-install, xAI qualification wording),
ARCHITECTURE (four views; the call outlives the control), VERIFICATION (current
lifecycle wording), and the skill (the OpenRouter pipeline row, receipts, Trust/YOLO).
