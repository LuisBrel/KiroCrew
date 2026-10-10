# LifeOS · Luis-B — Engineering-Complete Beta Delivery

This is the single self-contained ZIP delivery explicitly requested by the user.

## Delivery classification

- Engineering version: `0.13.0.dev1`
- Package type: **engineering-complete beta**
- Packaged at: `2026-08-16T10:03:55.765486+00:00`
- Automated engineering qualification: **PASS**
- Production certification: **NOT CLAIMED**

The implemented release scope is complete and fail-closed. The source tree includes Luis-B, IICS calibration, journal/reflection, goals/planning, the Knowledge & Capability Engine, autobiographical graph, encrypted local-first storage, governance, reviewed model/research boundaries, read-only calendar/email/contacts, and local notifications. The graphical Control Center was removed on 2026-08-22; the product is headless, operated through the `lifeos` CLI.

**Scope boundary (2026-08-23):** the learner-side capability (course production, learning sessions, spaced review) is no longer part of this engine — it lives in the companion `agents/learning-protocol` system. The 22 retired contracts are formally recorded in `config/release_scope.json` with replacement pointers.

## Verified automated gates

- Full dependency-backed preflight: **PASS — all gates** (`reports/PREFLIGHT_FINAL.json`, 2026-08-23)
- Repository/catalog/schema validation: PASS
- Current deterministic suite: **752/752 PASS**
- Adversarial evaluation via preflight: **148/148 PASS**
- Internal release audit: PASS
- Secret scan: PASS — zero findings
- Python and JavaScript syntax checks: PASS
- Isolated wheel build/install/runtime smoke: PASS

## External qualification status

Two gates require real people and are not self-certified in this package:

1. **Controlled encrypted real-user pilot** (`docs/49_CONTROLLED_PILOT_RUNBOOK.md`) — **EXECUTED 2026-08-23: all twelve checks passed** (pilot `b9871ddd-bb60-43a8-9988-136f01d1f16d`, completion digest `46c23a7d…da84`). **SIGNED OFF 2026-08-24** — REL-PILOT-01 closed (`reports/PILOT_SIGNOFF.json`).
2. **Independent accessibility, usability, localization, privacy, and security review** (`docs/50_INDEPENDENT_REVIEW_PACKET.md`) — packet sealed and **DISPATCHED 2026-08-24** (`releases/independent-review-packet-2026-08-23.zip`; handoff record `releases/REL-EXT-01_HANDOFF.json`) — awaiting reviewer acceptance.

This package may be installed and evaluated as a beta. It should not be represented as independently certified or production-final until those two gates close and any findings are remediated.

## Safety defaults

- No production credentials are included.
- Live model, research, calendar, email, and contacts providers remain disabled by default.
- External content remains tainted and proposal-only.
- Email/calendar/contact mutations and autonomous consequential actions are outside the release scope.
- Canonical personal state is external to the source tree and must use the encrypted runtime path for sensitive use.
- The development CLI/runtime default is still plaintext for fixture and engineering workflows; do not use that default with real personal data. Select `--storage-backend encrypted_memory` and provide a deployment-owned passphrase for sensitive use.

## Start

Read, in order:

1. `README.md`
2. `docs/00_START_HERE.md`
3. `docs/32_ENCRYPTED_CANONICAL_STORE.md`
4. `docs/49_CONTROLLED_PILOT_RUNBOOK.md`
5. `docs/50_INDEPENDENT_REVIEW_PACKET.md`

Basic source validation:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/validate_repository.py
python -m pytest -q
```
