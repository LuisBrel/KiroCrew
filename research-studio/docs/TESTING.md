# Reproduce the validation

Use Python 3.12+ in a virtual environment OUTSIDE the application. Review and install requirements/development.txt, plus requirements/documents.txt and requirements/encryption.txt for those optional tests. Supply a compatible Chromium separately. Nothing is provisioned automatically by tests or startup.

```sh
python tools/doctor.py --json
python tools/validate.py --output ../rs-validation --coverage
```

Reports are written outside source. validation.json records exact counts, skips, errors, environment, syntax checks, executable-source fingerprint and whether source stayed unchanged. junit.xml and pytest.txt retain test details; coverage.json records measured statements. On slower hosts coverage can take several minutes. Do not infer a pass from a killed/timed-out validation process or an earlier report; inspect its completed_at and final exit code.

## Layers exercised

Engine/store tests cover optimistic concurrency, idempotence, admission and stale state. Audit regressions reproduce both 0.2 failures and check their repaired paths. Upgrade tests verify migration exclusion, historical authority reset and non-migrating source backups. Lifecycle tests cover encrypted roundtrip/failure, archive/erasure, receipt retention and crash recovery. Learning tests cover the module graph, fixed generators, assistance, curriculum changes, numerical parsing and the cross-project portfolio. Evidence tests run actual text extraction and one real PDF-text fixture, exact quotes and amendment staleness. Investigation tests combine actual fixed workers with fixture model selections. Improvement tests use fixture responses to test comparison/consumption/promotion/canary mechanics; they are NOT live improvement measurements.

Browser tests mount the real ui/app.mjs and ui/extensions.mjs and ui/presentation.mjs in Chromium and bridge their requests to the actual authenticated local HTTP service. This is an explicitly declared workaround: managed Chromium denied ordinary localhost navigation. It verifies DOM interactions and controller integration, not normal CSP/navigation, browser-token persistence, native AppHost/import-map or ChatPanel behavior. Browser fixture launch uses --no-sandbox only in the test environment; that is not an application execution configuration.

## First-run journey, tutorial and tour (R13)

`tests/test_first_run_journey.py` follows docs/TUTORIAL.md through the real controller's HTTP routes, from the install preview to an exported research bundle, with every non-loopback connection refused. `tests/test_tutorial.py` keeps docs/TUTORIAL.md generated from the UI text source, checks that every tooltip names a rendered control, and runs the tour state machine and storage in Node. `tests/test_browser_tutorial.py` drives the tour, the tooltips and the same journey through the real UI in Chromium; `tests/test_browser_r13_fixes.py` holds regressions for the R13 UI fixes. Any Chromium-family binary works: set `RS_CHROMIUM_PATH` (for example to an installed Chrome).

## Actual scientific example

The Iris capstone executes Python on pinned real historical data with three prespecified stratified splits, writes a complete example manuscript/export and reruns the exported worker. Tests compare actual outputs, guard train-only preprocessing and check tamper refusal. The supplied HTML renderer is exercised for tables, text escaping and citation anchors. These checks do not certify the choice of scientific design, generalization, originality or the learner's competence.

## Release procedure

After intentionally changing source, review the diff and update documentation. `python tools/release.py --refresh-checksums` regenerates the content inventory. Run the suite against unchanged source. Copy the actual report into reports/, refresh checksums for those report files, and package to a NEW external path:

```sh
python tools/release.py --output ../Research-Studio-Consolidated-0.5.1.zip
```

Extract the final ZIP into a clean directory, run doctor, verify checksums, rerun the entire suite and compare source fingerprints. The packager uses deterministic file order, timestamps and permissions, refuses runtime databases/secrets/symlinks and refuses changed source or existing output. Checksums/CRC are integrity checks, not publisher authentication or a zero-bug proof.

Live host/model/daemon/rendering tests and independent scientific/teaching review remain separately recorded under HOST_SMOKE_TEST.md. No current vulnerability scan or clean network dependency install was possible in the build environment.

## GUI capture and interaction checks

`tests/test_browser_v4.py` adds overview truth, grouped navigation, keyboard dialog containment, focus mode, jump search, section-separated drafts, stale-scope recovery, safe writing preview, explicit record links, busy-submit exclusion, responsive widths and appearance checks. It uses the same actual HTTP controller bridge as earlier browser tests.

For actual reproducible screenshots, run `python tools/capture_ui.py --output ../gui-captures` in an empty external output directory. It creates a temporary non-sensitive controller home, executes the fixed Iris teaching study, mounts the actual ESM UI through a declared bridge, captures ten states and emits a receipt. It makes no live model calls or user-host changes. Review each image before copying it into screenshots/.

The source fingerprint covers executable and instructional inputs. Documentation and screenshots are covered by the separate whole-package SHA256SUMS.json inventory. Never infer a source pass from an uncompleted report or label fixture/bridge behavior as native acceptance.
