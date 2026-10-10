# Unavailable-Contracts Triage (post-audit 2026-08-22)

The registry (`config/skills.json`) tracks 101 unavailable contracts. Release governance
(`runtime/release_scope.py` → `config/release_scope.json`) already assigns every one a
fail-closed disposition (`merged_alias` · `retired` · `post_1_0_optional`). This document
adds the strategic layer: what we intend to DO with them and when.

## Findings that shape the plan

1. **None of these are hidden bugs.** Each is a documented contract without a governed
   handler in this release — exactly what the registry reason field says.
2. **No service code exists behind them.** A spot audit of goals/health/journal/actions
   families found 0 backing methods — "building" means writing real governed features
   (handler + schema + tests), sized at roughly half a day per family.
3. **Two aliases are governed, not orphans:** `inspect_trace`,
   `schedule_retrieval` (`merged_alias`, replacements mapped). They stay.

## Disposition plan

| Bucket | Families | Decision |
|---|---|---|
| **Build for v0.14** (post-gates) | `actions` (stage/approve/deny/execute) | Core governance loop — first implementation target once Gates 1–2 pass |
| **Build for v0.14** | `journal` read-side (search, period summary) | High user value, low risk (read-only) |
| **Build later (v0.15+)** | `goals` (11) · `health` (10) | Implement family-by-family with tests; needs schema work |
| **Keep as roadmap** | `life_domains` (13) | Deliberate surface declaration; revisit after goals+health exist |
| **No action** | scholarly/model/onboarding stragglers | Already wired internally; registry status reflects dispatcher exposure only |

## Rule going forward

New capability work = implement family-by-family (services → dispatcher registration →
schema → docs → tests → release_scope regeneration). Never flip statuses by hand.
