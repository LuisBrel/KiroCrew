# Release Checklist — Version 2.0.0

**Internal release status:** complete.

**Latest verification:** 2026-08-22.

**Evidence boundary:** this checklist certifies the 2026-08-22 package only. The
2026-08-26 German/Python knowledge, external-tutor, and living-roadmap extensions
have separate validation evidence under `output/` and still require target-host
acceptance before a new full release verdict.

**External target-host acceptance:** required after installation.

## Content and architecture

- [x] `VERSION`, package metadata, README, quickstart, and changelog identify version 2.0.0.
- [x] Original Learning OS capabilities and University Study-Pack compiler are integrated behind one CLI.
- [x] Assistant manifest references only existing Rule profiles and Agent Skills.
- [x] Skill frontmatter, folder names, focused trigger descriptions, and referenced files validate.
- [x] Workflow index matches 34 workflow files.
- [x] Source intake, optional reference compilation, content-contract synthesis, deterministic build, runtime publication, evidence, and update paths are documented.
- [x] Course examples distinguish source-grounded scope, enrichment, contract-only fixtures, and pending synthesis.
- [x] The IU Mathematics source-edition conflict is recorded rather than silently reconciled.
- [x] `book-to-skill` integration is optional and external: neither this package nor the Learning app bundles it, and this package installs nothing. Learners install a reviewed upstream tag themselves.

## Correctness, provenance, and security

- [x] `python scripts/validate_package.py`
- [x] `python scripts/run_portability_checks.py`
- [x] `python aion.py courses-audit`
- [x] `python -m unittest discover -s tests -v` — 116 tests passed (latest verification: 2026-08-26).
- [x] `python scripts/run_static_benchmarks.py` — 89 cases valid.
- [x] Aggregate course audit — 8/8 contracts structurally valid; 4/8 locally source-reproducible.
- [x] Artificial Intelligence course project is explicitly reported as pending contract synthesis.
- [x] Source/skill fixtures pass security and injection-oriented checks.
- [x] No credentials, learner data, nested ZIPs, generated output trees, caches, bytecode, or personal/container-specific paths are packaged.
- [x] Third-party notices, security boundaries, and redistribution constraints are documented.

## Document generation and render QA

- [x] Mathematics Study Guide rebuilt and rendered — 56 pages.
- [x] German A1 Study Guide rebuilt and rendered — 72 pages.
- [x] Both rendered PDFs pass replacement-glyph scans with zero `¿`, `�`, `□`, or `▯` characters.
- [x] Representative mathematics pages inspected across formulas, delimiters, tables, procedures, and final sections.
- [x] Representative German pages inspected across vocabulary, grammar, exercises, and tables.
- [x] Final mathematics approximation-symbol regression inspected on page 43.
- [x] Python render QA covers every page of the five published DOCX files through numbered contact sheets.

## Packaging

- [x] Remove `__pycache__`, `.pyc`, generated course outputs, and stale release metadata before the final gate.
- [x] Run the complete smoke suite before archive creation.
- [x] Generate `manifest.json` and `CHECKSUMS.sha256`.
- [x] Build a deterministic ZIP with one root directory.
- [x] Exclude `output/`, caches, virtual environments, and nested archives.
- [x] Extract the ZIP into a clean directory and rerun the complete smoke suite.
- [x] Verify archive root, inventory, component counts, checksums, size, and SHA-256.

## Deployment acceptance outside this repository

- [ ] Register a disposable Skills root in the target host installation.
- [ ] Create the selected assistant profile in the UI and verify enabled skills/tools.
- [ ] Execute representative benchmark prompts on the chosen production backend.
- [ ] Verify workspace permissions, backups, document rendering, and course publication in that environment.
- [ ] Promote from disposable to primary learner workspace only after target-host acceptance passes.
