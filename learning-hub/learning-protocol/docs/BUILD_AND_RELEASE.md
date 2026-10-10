# Canonical build and release

`main` is the only active Learning Protocol implementation. The normal learner
output is one comprehensive `Study_Guide.docx` per authored course/program.
Builds do not publish learner state, reset progress, or authorize external tools.

## Reproduce the environment

From `learning-protocol/`, install uv 0.12.9 and run:

```bash
uv sync --locked
uv run --locked python tools/build_doctor.py
uv run --locked kopfsprung --help
```

`.python-version` pins Python 3.12.14. `uv.lock` pins the dependency graph and
hashes. `requirements.lock` is the exported pip compatibility set; do not edit it
by hand. The canonical compiler refuses an unqualified Python/dependency setup.
No application preferences, installed live model or learner account is changed.

## Rebuild documents

```bash
uv run --locked python tools/rebuild_unified_guides.py \
  introduction_to_computer_vision python_zero_to_ml_ai german_a1_b2_researched
# Or all available authored course contracts:
uv run --locked python tools/rebuild_unified_guides.py
```

Each result lives under `output/<course>/Study_Guide.docx`. Internal contracts,
figures, editable SVG, provenance, hashes and logs stay under `assets/`.
Previous output files are preserved in `assets/previous_builds/` before replacement.
The complete German A1–B2 guide is primary; level variants are optional alternatives.

A new topic requires sources, declared scope and an authored `study_package.json`.
The synthesis stage remains an author/model task; a topic title is not a complete
verified curriculum. Source-limited courses must retain their source-basis label.
The template's placeholders are rejected at release checks until replaced.

## Rendering

Install an authorized LibreOffice build; never bypass an OS permission prompt.
The verified Mac renderer is LibreOffice 26.8.0.3. Its installer is fingerprinted
in `build-environment.json`; no installer or font is bundled in this repository.

```bash
export LEARNING_OFFICE=/absolute/path/to/soffice
uv run --locked python tools/build_doctor.py --office "$LEARNING_OFFICE"
uv run --locked python tools/rebuild_unified_guides.py --render --office "$LEARNING_OFFICE"
```

The cache identity includes the document, renderer binary/version, relevant font
hashes, package environment, render code, profile and DPI. Body text retains Aptos
metadata; review rendering uses the documented Carlito/Liberation Mono substitutions.
Figure text uses the locked Matplotlib font in place. No font files are redistributed.
Exact PDF pagination on another office renderer or OS is not promised.

## Verification and guarantees

```bash
uv run --locked python scripts/check_build.py --reproduce
uv run --locked python scripts/check_build.py --reproduce --office "$LEARNING_OFFICE" --all-courses
```

The repeatability test builds the three primary guides twice into fresh output
directories and compares entire DOCX bytes and ZIP contents. Generated DOCX ZIP
metadata is canonicalized with a declared epoch; SVG identities and incidental
metadata are stable. The guarantee is same-source, same-qualified-toolchain DOCX
repeatability, not a claim that every operating system creates identical PDFs.

All entry points consume the same failure rules: stale identity, changed PDF,
invalid structure or nonzero geometry failures prevent a render pass. Missing
source material is not fabricated. Render and source preservation are not factual
re-verification or learning mastery. Full visual approval requires a separately
recorded reviewer receipt covering the exact DOCX/PDF and all pages.

## Repository organization

- `tools/`: current reusable authoring, compiler, validation and release tools.
- `knowledge/`: maintained program content and visual/teaching contracts.
- `input/`: authored course contracts and legally retained source references.
- `output/`: local generated artifacts, QA and historical builds (not Git source).
- `docs/design/`: one shared visual/teaching standard.
- `docs/reports/`: concise versioned test and release evidence.
- `docs/history/`: explicitly retired approaches and applied migration records.
- `scripts/`: operational entry points, including the check workflow.
- `tests/`: positive, negative, preservation, rendering and runtime regressions.

`make clean` only lists disposable bytecode caches. `make clean-bytecode` removes
those caches after an explicit request; neither touches outputs or learner records.
Legacy companion builders are compatibility exports, not competing default pipelines.

## Export a versioned review bundle

```bash
uv run --locked python tools/export_guides.py output/exports/my-versioned-review
```

The exporter checks structure, matching contract, current render evidence and
artifact hashes, then copies the three primary documents and creates checksums,
a manifest and a ZIP. It never overwrites an existing export directory or uploads
files automatically. This is review distribution, not learner-runtime publication.

## Model knowledge and claim-support review

See `MODEL_KNOWLEDGE_AND_EVIDENCE.md`. The model may author candidate teaching,
but memory is not factual evidence. Source-only is the default for supplied-source
study; explicit research expansion is forwarded through `course prepare` or
`course pipeline` with `--research-authorization`. The deterministic build itself
does not browse, start an LLM or grant tools access.

Run `uv run --locked python tools/grounding_cli.py audit input/<course>/study_package.json`
for evidence status, and add `--require-reviewed` for the strict claim-review gate.
A legacy/partial evidence ledger may build a clearly disclosed review document,
but may not be described as completely fact-checked or published as a reviewed
learner guide. Integrity checks are not a semantic truth oracle. Any real source
correction must preserve the original statement and show the alternative evidence.

## Keep deliverables inside the owner

The export command with no destination creates a fresh timestamped folder under `output/exports/`. Relative export paths are resolved from the Learning Protocol root. Both export commands reject outside destinations without the explicit `--allow-external-output` flag, which must correspond to a user request. Never use the Desktop as the default export directory. See [local artifact ownership](LOCAL_ARTIFACTS.md).

## Complete review bundle and recovery

Use `tools/release_bundle.py` for a checked Word-plus-HTML delivery. It requires a clean committed checkout, stages in an absent temporary destination, verifies browser receipts, and includes every selected format in the final ZIP. See `RELEASE_BUNDLES.md`. Existing partial export folders remain untouched; select a new version instead of precreating or overwriting them.

## Maintain current course contracts safely

The reviewed `input/<course>/study_package.json` is the current authoring contract.
Build it with the canonical unified compiler. Historical reconstruction scripts
such as `tools/build_cv_contract.py` and `tools/author_computer_vision.py` may rebuild
an earlier teaching edition; do not run them over a reviewed current contract as a
routine build step. Inspect their exact write scope first, stage any proposed
regeneration in a session-owned location, review its diff and reapply/verify current
clarity, source and visual annotations before adopting it. No provider change is
required to author or rebuild a course. Use the current authorized author/subagents.

Read `docs/design/digestible-teaching-standard.md` for explanatory answers, unit
routes, per-unit glossary and German/Python/quantitative teaching checks. New
contracts opt into `meta.answer_support_required: true`; legacy migrations report
remaining missing support instead of filling it with boilerplate.

## Owner publication: register large teaching contracts

A successful guide build does not modify learner state or register its sources. After reviewing the generated contract, the owner can make a large JSON guide retrievable without raising tutor extraction limits:

```sh
python scripts/register_learning_contract.py --course german --source /absolute/protocol/input/german/study_package.json --protocol-root /absolute/protocol --state-root /absolute/protocol/output/learner-workspaces/learning-hub
```

Use the configured protocol and state roots. This owner-only command preserves every JSON field in deterministic UTF-8 parts of at most 1 MiB, with JSON pointers and the original SHA256. Complete subtrees stay together; only oversized strings use ordered character-offset fragments. Parts are authored-unverified, not official source certification. All files are validated before one curriculum transaction; progress, attempts and other records remain unchanged. The 100-source capacity includes unrelated registrations. A later edition replaces only helper-managed records for the same exact original source path; older files remain as evidence and unrelated sources are preserved. Builds never run this mutation automatically.
