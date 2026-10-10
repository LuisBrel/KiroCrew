# Learning Protocol MCP map

Learning Protocol owns pedagogy, source-to-mastery contracts, learner evidence,
and domain workflows. Root `mcps/` owns executable MCP implementations, state
stores, privileged operations, and machine-neutral registration.

## Declared domain bindings

| Domain | MCPs | Purpose |
|---|---|---|
| German/CEFR | `language-tutor` | Placement, correction, practice, review, and language progress mechanics |
| Core | `reproducibility`, `Ego Browser` | Evidence and source verification |
| Math | `math-sympy`, `reproducibility` | Deterministic computation and verification |
| Statistics | `math-sympy`, `reproducibility` | Deterministic calculation and reproducibility |
| Programming/AI | `forge`, `math-sympy`, `reproducibility` | Code practice, computation, and verification |
| Science/Engineering | `math-sympy`, `reproducibility` | Models, calculations, and verification |
| Humanities/Writing | `Ego Browser` | Current/source-attributed research |
| Business/Economics | `Ego Browser`, `reproducibility` | Research and evidence checks |
| Course Factory | `course-manager`, `forge` | Course registration plus controlled build support |

## Important boundaries

- `coursepack_cli.py` and Course Factory skills compile source material into
  validated learning packages. `course-manager` archives/indexes courses and
  supports assignments, templates, and study plans; it is not the compiler.
- `language-tutor` and `course-manager` have their own local state files. Their
  state is not learner mastery evidence until an adapter records confirmed
  evidence in the governed Learning Protocol ledger.
- `math-sympy`, `reproducibility`, `Ego Browser`, and `forge` remain root shared
  services because multiple non-learning consumers need the same trust boundary.
- `fusion`, `ingest-pipeline`, `vision-extract`, `sword`, `citation-verify`, and
  `research-controller` are useful learning-adjacent services, but must not be
  represented as active Learning Protocol bindings until a domain contract,
  permission scope, and test evidence are added.

## Learning-related MCP inventory

- `course-manager`: learning-specific course indexing, assignments, templates,
  and study plans. Keep at root because it owns executable local state; do not
  merge it into the document compiler.
- `language-tutor`: learning-specific CEFR placement, correction, practice, and
  review mechanics. Keep at root; bridge only confirmed evidence into the
  Learning Protocol mastery ledger.
- `math-sympy`: shared deterministic mathematics and symbolic verification.
  Keep shared because learning, research, and engineering can all use it.
- `forge`: shared controlled code/build support for programming practice and
  Course Factory. Keep shared and approval-bounded.
- `reproducibility`: shared evidence and reproducibility checks. It is a declared
  learning binding but not a learner-state owner.
- `Ego Browser`: shared current, source-attributed retrieval. Built-in Codex web
  search remains the default for repository research unless Ego Lite is
  explicitly requested.
- `ingest-pipeline` and `vision-extract`: useful source-intake adapters for
  supported documents and images. They remain adjacent until a tested Learning
  Protocol adapter owns provenance and permissions end to end.
- `knowledge-distillation`, `graph-knowledge`, `fusion`, and `sword`: useful for
  paper/corpus knowledge work, but none may promote learner mastery directly.
- `research-controller`, `research-loop`, and `citation-verify`: useful research
  planning and evidence services. Only `citation-verify` is currently enabled by
  default in the repository catalog; catalog presence is not process proof.
- `orchestration-state` with `feedback`, `reflection`, `state-manager`, and
  `memory-tracker`: shared state/runtime infrastructure. Learning Protocol keeps
  its governed evidence ledger authoritative instead of merging these stores.

No learning MCP should be moved physically under `learning-protocol/`: the root
MCP fleet owns executable trust, state, and permission boundaries, while the
Learning Protocol folder owns pedagogy, bindings, curricula, and evidence rules.

## German CEFR status

The repository includes source-grounded German A1, A2, B1, and B2 contracts.
The generic language compiler can bootstrap C1/C2 work, but no C1/C2 source
packages, vocabulary ledgers, roadmaps, assessment contracts, or regression
fixtures are bundled. Do not claim a ready C1/C2 programme without those assets.

## Activation rule

Binding declaration is not live activation. A Learning Protocol MCP becomes
operational only after catalog registration, dependencies, startup/tool listing,
permission verification, and one scoped real operation have been accepted.
