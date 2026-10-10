# Course Contract Inventory and Provenance

Learning Protocol reports two independent properties:

1. **Structural validity** — whether `study_package.json` satisfies the content, assessment, source-reference, verification, and course-type rules.
2. **Source reproducibility** — whether the source set named in `meta.generated_from` is present locally or represented by a retained intake manifest.

A structurally valid contract can still be useful when proprietary source files are intentionally not redistributed. It must not, however, be described as locally reproducible until those files are supplied and intake is rerun.

Run:

```bash
python aion.py courses-audit
python aion.py courses-audit --json
```

## Bundled inventory

| Course slug | Contract | Local provenance | Notes |
|---|---:|---|---|
| `german_a1` | valid | `local_sources_complete` | CEFR reference and course project are included. |
| `german_a2` | valid | `local_sources_complete` | CEFR reference and course project are included. |
| `german_b1` | valid | `local_sources_complete` | CEFR reference and course project are included. |
| `german_b2` | valid | `local_sources_complete` | CEFR reference and course project are included. |
| `math_analysis` | valid | `contract_only` | The imported 2025 coursebook and hard-exercise sources named by the contract are not redistributed. |
| `statistics` | valid | `contract_only` | The contract names coursebook, review, session, and transcript sources not redistributed here. |
| `cloud_computing` | valid | `contract_only` | The contract names coursebook, slides, solution, and transcript sources not redistributed here. |
| `artificial_intelligence` | pending | not applicable | `COURSE_PROJECT.md` exists; model synthesis has not yet authored the content contract. |

## Provenance states

- `intake_manifest` — a retained intake manifest accounts for the source set and hashes.
- `local_sources_complete` — every path named in `meta.generated_from` exists under the course directory.
- `contract_only` — the content contract is present, but one or more named authoring sources are absent locally.

## Re-grounding a contract-only course

1. Place the authorized sources under `input/<slug>/` using the paths named by the contract, or create a new source set and update `COURSE_PROJECT.md`.
2. Run `python aion.py course intake <slug>`.
3. Review the generated authority and conflict map.
4. Run W28 to reconcile or regenerate `study_package.json` from that exact source edition.
5. Validate, rebuild, render, visually inspect, and publish through W29–W30.
6. Preserve stable topic IDs only where meaning and assessment scope remain materially unchanged.
