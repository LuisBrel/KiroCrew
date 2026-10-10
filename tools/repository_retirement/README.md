# Repository retirement: what remains

The retirement this folder served is finished. On 2026-09-20 the owner deleted
`neural-rule-packing-lab` and AirMLX on GitHub, and then their local archives;
see [`docs/consolidation/retirement/STATUS.md`](../../docs/consolidation/retirement/STATUS.md).
Their migrated code lives in `venture-control/modules/research/`. Do not reopen
that work.

One tool stays, `retire.py`, because it is the only way to rebuild AI-Venture's
history: the recovery recipe is kept in this repository, not in an archive. It
never deletes a repository and makes no network call.

| Command | What it does |
|---|---|
| `restore-placeholder` | Rebuilds AI-Venture's exact three Git objects from `docs/consolidation/retirement/AI-Venture.recovery.json` and checks every hash. |
| `backup-local` | Preserves an owner-synchronized bare mirror as a verified bundle plus an independent restore test (repositories: AI-Venture, AirMLX, neural-rule-packing-lab). |
| `verify-backup` | Rechecks and restores a backup using only its preserved files. |
| `assess` | Checklist of unresolved retirement gates. It reports; it never approves a deletion. |

```bash
python tools/repository_retirement/retire.py restore-placeholder \
  --recipe docs/consolidation/retirement/AI-Venture.recovery.json \
  --destination "${ARCHIVE_ROOT:?external location}/AI-Venture.restored.git"
```

The destination must be a fresh path outside every checkout. This recovers Git
history only, not repository settings, integrations or unpushed work.

Tests: `python -m pytest tools/repository_retirement/tests -q` (real temporary Git
repositories; slow on Windows).

Removed in round 13 (2026-10-02), because their only targets no longer exist:
`capture_neural.py`, `audit_neural_local.py` and `LOCAL_AUDIT.md` (neural-rule-packing-lab
only), `migrate.py` (imports from mirrors of the two deleted repositories), and
their tests. Git history keeps them.
