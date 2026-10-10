# personal-protocol

Luis-B's personal system layer: the operating protocol, the curated knowledge
library, and now the LifeOS engine itself.

```
personal-protocol/
├── protocol/        ← how Luis-B operates (docs, rules)
├── knowledge/       ← lifeos-library (58 files), health notes, strategy watchlists
├── lifeos-engine/   ← the LifeOS product (moved from ~/Desktop/LifeOS on 2026-08-24)
└── releases/        ← sealed audit trail (review packet + hashes; zips gitignored by policy)
```

## lifeos-engine

The sealed headless LifeOS product — encrypted local-first store, 204-skill
capability registry (118 implemented), 45-agent faculty, evidence-gated KCE
knowledge pipeline, `lifeos` CLI. Self-certifying: run its own preflight.

```bash
cd personal-protocol/lifeos-engine
PYTHONPATH=. ~/.lifeos-demo/venv/bin/python scripts/preflight.py
```

Status: REL-PILOT-01 **closed** (pilot 12/12 signed off); full preflight
**ALL GATES PASS**; suite 752/752. Learning capability lives separately in
`learning-protocol/` (Phase 2 retirement complete). The Research Breakthrough
Radar cron (`crons/protocol-research-breakthrough-radar`) resolves this copy
directly — no bundled duplicate exists anymore.
