# releases — Sealed Audit Trail

Immutable artifacts certifying the LifeOS engine's gate status. **Never edit
contents; never re-create an artifact without updating its hash sidecar.**

> Repo policy: `*.zip` binaries are gitignored — the `.sha256` sidecars are
> the canonical, committed record. Keep archives locally or in your own sync.

## Contents

| Artifact | What it is |
|---|---|
| `independent-review-packet-2026-08-23.zip` + `.sha256` | REL-EXT-01 packet for the independent human reviewer (9 files: runbook docs, status board, receipts). Reseal after any engine change that feeds it. |
| `REL-EXT-01_HANDOFF.json` | Dispatch record: packet sha256, authorization channel, status = DISPATCHED_AWAITING_REVIEWER_ACCEPTANCE. |
| `personal-protocol-backup-2026-08-22.zip` + `.sha256` | Frozen golden backup of the engine at audit time (source of the restored skill-portfolio rows). |

## Gate status this trail certifies

1. **REL-PILOT-01 — CLOSED** 2026-08-24: pilot executed 12/12, signed off
   (`../lifeos-engine/reports/PILOT_SIGNOFF.json`).
2. **REL-EXT-01 — DISPATCHED**: awaiting reviewer acceptance; closes on their
   findings report.

## Resealing the packet (after engine changes)

Rebuild from `lifeos-engine/`: REVIEWER_README.md, BETA_DELIVERY_NOTICE.md,
PROJECT_CHECKPOINT.md, CURRENT_STATUS.md, docs/49 + 50 + 52,
reports/EXTERNAL_GATE_READINESS.json, plus `~/.lifeos-pilot/artifacts/pilot-receipts.json`
→ zip flat → write new `.sha256` → update REL-EXT-01_HANDOFF.json.
