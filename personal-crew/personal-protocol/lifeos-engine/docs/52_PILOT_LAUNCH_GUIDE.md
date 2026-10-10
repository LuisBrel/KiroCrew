# PILOT LAUNCH GUIDE (Gate REL-PILOT-01)

> **EXECUTION RECORD 2026-08-23:** this pilot was executed end-to-end via `~/.lifeos-pilot/run_pilot.py`
> against an isolated encrypted state root — **12/12 checks PASS** (pilot `b9871ddd-bb60-43a8-9988-136f01d1f16d`,
> completion digest `46c23a7d…da84`). Receipts: `~/.lifeos-pilot/artifacts/pilot-receipts.json`
> (mirrored into `releases/independent-review-packet-2026-08-23.zip`). Per `docs/49`, formal
> certification remains the explicit user's sign-off of that receipt log. The instructions below are
> retained as the reference procedure.

Ready-to-run companion to `49_CONTROLLED_PILOT_RUNBOOK.md`. Prepared 2026-08-22 on the
headless build (763 tests green). Estimated time: 30–60 min. Operator: **Luis-B personally**.

## Session bootstrap

```bash
cd /Users/luisbrel/Desktop/agents/personal-protocol/lifeos-engine
export PILOT_STATE="$HOME/.lifeos-pilot/state"
mkdir -p "$PILOT_STATE"
cp -R schemas config "$PILOT_STATE/"          # fresh external state dir (runbook precondition)
~/.lifeos-demo/venv/bin/python - <<'PY'
from runtime.app import build_runtime
rt = build_runtime(ROOT, "$PILOT_STATE/lifeos.db.enc",
                   storage_backend="encrypted_memory", passphrase="<PILOT-PASSPHRASE>")
from runtime.pilot_protocol import PilotProtocol
pp = PilotProtocol(rt.services)
pid = pp.start(instance_id="pilot-2026-08-22")
print("PILOT_ID:", pid)
PY
```

Use non-critical sample data only. Do not enable live providers.

## The 12 checks → concrete actions

| # | Check | How to execute |
|---|---|---|
| 1 | Encrypted store opens/closes | bootstrap above + `rt.close()` / reopen |
| 2 | SQLite integrity | `integrity_check` on the decrypted store via `system_health()` |
| 3 | Verified encrypted backup | encrypted backup op; note artifact SHA-256 |
| 4 | Restore rehearsal | restore into a *separate* target path; compare counts |
| 5 | Journal absent after reopen | add temp journal entry → close → reopen → assert absent |
| 6 | Evidence persists w/ provenance | `submit_personal_evidence`; re-read provenance chain |
| 7 | Luis-B correction versioning | `correct_luis_b`; inspect version history |
| 8 | Lineage-aware erasure | create derived records → `delete_with_lineage` → verify invalidation |
| 9 | Grant revocation fails closed | grant connector → revoke → attempt use → expect refusal |
| 10 | Sealed data isolation | seal an item → search/browser views must not return it |
| 11 | KCE evidence-gating | attempt capability without evidence (denied) → submit evidence → unlocked |
| 12 | Clean close/reopen after sequence | final close → reopen → `status` integrity ok |

After **each** check record a bounded receipt:

```python
pp.record(pid, check_id="01-encrypted-open-close", outcome="pass",
          receipt={"integrity": "ok", "duration_ms": 412})
```

Receipts may contain operation names, counts, integrity results, durations, error classes,
SHA-256 — **never** journal text, identity content, credentials or provider content.

## Pass criterion & completion

All 12 recorded `pass`, none failed/blocked:

```python
print(pp.status(pid)); pp.complete(pid)
```

Any failure pauses release packaging until fixed and rerun. On pass:
REL-PILOT-01 is satisfied → REL-03 (final ZIP) unblocks alongside Gate 2.
