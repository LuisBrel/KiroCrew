# Study guides

**`aion course build <slug>` writes one offline, self-contained `Study_Guide.html` per
course, and refuses to finish when any text of the course contract is missing from the
page. DOCX is an export (`--format docx`).** The same renderer feeds the GUI's Study view.

Built in R13: A3 (renderer and coverage gate), A4 (SVG diagrams, MathML, code,
markdown), B3 (course-type views, golden fixtures, German per level), C3 (pipeline,
publish, portable pack). Paths below are relative to `learning-hub/learning-protocol/`.

## Build, check, publish

```bash
python -B aion.py course build math_analysis                      # Study_Guide.html + assets/*.json
python -B aion.py course build math_analysis --format docx        # Word export (locked toolchain)
python -B aion.py course build math_analysis --publish            # also copy to the app's data/guides/
python -B aion.py course build math_analysis --publish --data-root <dir>
python -B tools/rebuild_unified_guides.py --format html --all --out <dir>   # all 12 contracts, each gated
python -B tools/guide_coverage.py input/<slug>/study_package.json <out>/Study_Guide.html --out <out>/coverage.json
```

- The HTML build is standard library only and skips `build_doctor`. The contract
  validator runs in full without matplotlib (it is imported only to draw figures).
  If a library the validator itself needs is missing, the validator prints
  `NOT CHECKED: <library> is not installed (pip install -r learning-hub/requirements.txt)`
  and exits 4, and the build says `Validation not run: …; the coverage gate still ran`.
- `--format docx`, or naming DOCX doc types (`study_guide workbook …`), keeps the old
  DOCX route and its `build_doctor` gate (Python 3.12.14 after `uv sync --locked`).
  `--publish`/`--data-root` apply to HTML only; HTML plus doc types is refused.
- `tools/build_docs.py` itself still defaults to DOCX, because
  `assemble_unified_programs.py` and `verify_rebuild.py` call it bare.
  `scripts/run_course_pipeline.py` asks for `--format docx` (its qa and publish stages
  read `Study_Guide.docx`).
- Portable study-pack, from `learning-hub/skills/study-pack/`: `python runtime/cli.py build --input-dir <course> --format html`
  (its default stays DOCX); `tools/sync_portable_visuals.py --check` must report
  `changed=[] removed=[]`.

Output of an HTML build: `Study_Guide.html` plus `assets/coverage.json`,
`assets/learner_view.json` and `assets/html_build_report.json`. A failed gate replaces
nothing and refuses to publish.

## In-app preview and save (Study view)

The Study view's toolbar has a **Study guide** button that opens the course's built
`Study_Guide.html` in a full-screen reader, with a **Save to device** control that writes
the same bytes to the browser's downloads. This is a read-only view of the file above:
the route (`backend/gateway_routes.py:guide`, `GET /api/apps/learning-hub/guide/{course_id}`)
reads the published copy under `<app data>/guides/<course>/` when one exists and otherwise the
build output `<protocol_root>/output/<slug>/`, refuses a missing, oversized or linked file with
a plain sentence, and never writes, rebuilds or edits the guide. The UI
(`ui/app/guide.mjs`) renders that response in a frame from a Blob URL, so the guide's own
inline CSS and JS (theme, reading width, diagram zoom) work exactly as they do when the file
is opened on its own.

## Published layout (F5)

`<app data>/guides/<course_id>/{Study_Guide.html, learner_view.json, coverage.json}`;
the German programme adds `index.html` and `A1.html` … `B2.html`. `<app data>` is the
app's `data/` folder (what `backend/study_timer.py` `_app_data` resolves); it never ships
in the install candidate. Publishing stages into `.publishing` and swaps the folder
whole. Course ids come from the catalog's `source_folder = input/<slug>` rows plus
`PROGRAM_SLUGS = {german: german_a1_b2_researched, python: python_zero_to_ml_ai}`.
`backend/render_bridge.py` reads `learner_view.json` first (capped at 64 MB), else
builds the view from the bundled contract. Today the catalog resolves a contract for 3
of the 8 courses (math-analysis, computer-vision, statistics); German and Python read
only from a published guide. After install, publish with
`python aion.py course build <slug> --publish` for math_analysis, statistics,
introduction_to_computer_vision, python_zero_to_ml_ai and german_a1_b2_researched.

## What a guide contains

- One file: inline CSS and JS, CSP `default-src 'none'; img-src data:; style-src
  'unsafe-inline'; script-src 'unsafe-inline'`, 0 network requests; light, dark and auto
  themes; print CSS (every fold opens for printing); a contents pane with a filter.
- Every learner text leaf of the contract carries an atom id (`data-atom`); the gate
  re-walks the contract and fails on any missing, mismatched or unaccounted atom.
  Only the printed `EXCLUDED_FIELDS` allowlist (hashes, ids, pointers, version and
  layout tags) is left out.
- Hints and answers fold open under each question; governance, evidence and the tutor
  contract sit in a collapsed appendix that is still coverage-checked; templated
  boilerplate is printed once; sections without an authored visual are listed in
  `coverage.json` `visuals_missing` instead of getting an auto-drawn restating map.
- Diagrams are SVG with `<title>`, `role="img"` and `currentColor` (28 kinds, no
  matplotlib); LaTeX becomes MathML; code is highlighted; markdown is escape-first.
- Course-type views (B3): procedural maths and statistics; hybrid programming (Python
  labs: predict, run, expected output) and computer vision; language (German vocabulary
  cards without provenance noise, the article on every card); conceptual. The Python
  master guide (P4) and the German grammar companion (P5) are views of the same file.
  The German programme is one file per CEFR level plus an index.
- Reader settings live in the browser (`localStorage`): theme, and the label language
  button ("Labels: English" / "Beschriftung: Deutsch"), which swaps exact chrome labels
  only; contract text and composed labels stay English.

## Switches

There is no config file. These environment switches exist:

- `GUIDE_HTML_ENGINES=none`: render every text engine's input as escaped text (the gate
  was checked both with and without engines). Also honoured by `render_bridge.py`.
- `GUIDE_HTML_VIEWS=none`: turn off B3's course-type views (A3's plain rendering).
- `GOLDEN_UPDATE=1`: rewrite the golden fixture snapshots
  (`tests/fixtures/golden/<type>/`); review the diff before keeping it.

## Results on the 11 bundled contracts (C3, 2026-10-02)

All 11 rebuild with coverage exit 0 (plus 5 German level files): 369,896 atoms, 0
missing. Before → after: words before lesson 1 at most 10,043 → 255; repeated words up
to 37.4 % → at most 3.03 %; QA lines shown to learners up to 2,998 → 0. Samples, with
the old DOCX labelled "visuals not rendered on this host", open from
`reviews/agents-estate/consolidation/r13-learning-samples/index.html` (outside this
repository).

## Legacy, kept

- `tools/guide_progress_reader.py` (the P9 HTML progress reader) is out of the build
  and the portable pack, kept for its importers; in the portable pack
  `guide_progress.py inspect <file>.html` stops with a message.
- `tools/render_pipeline.py` is the live release-receipts render path, not a duplicate.
- `build_python_master_guide.py` and `build_german_grammar_companion.py` stay as DOCX
  exports (still imported).

## Tests (from `learning-protocol/`)

```bash
python -m pytest tests/test_learner_view.py tests/test_guide_coverage.py tests/test_guide_html.py -q -p no:cacheprovider
python -m pytest tests/test_guide_svg.py tests/test_guide_mathml.py tests/test_guide_markdown.py -q -p no:cacheprovider
python -m pytest tests/test_golden_guides.py -q -p no:cacheprovider
python -m pytest tests/test_html_build_cli.py tests/test_reading_layout_portable.py -q -p no:cacheprovider
```

## NOT CHECKED

- Drawn figures on this Windows PC: matplotlib is pinned in `requirements.txt` but not
  installed here, so the tests that draw skip with that reason; the validator itself runs.
- The DOCX route end to end (refused here by `build_doctor`), and the rendered look of
  any DOCX "before" sample (no LibreOffice or matplotlib).
- A publish into a real running app and the GUI Study view showing it (checked through
  `render_bridge` on a scratch root, and on a temp root by the D1 journey).
- Diagram quality and dark-mode legibility of every SVG (one screenshot per kind, at
  least one theme); text widths are estimated without font metrics.
- Safari and Firefox (Chromium only; MathML is limited to MathML Core); phone width
  (< 640 px stacked step and comparison tables); print preview; screen readers.
- Source-to-contract coverage: the course sources are not in this repository.
- The artificial-intelligence course: no contract yet (it needs Luis's sources on the
  Mac, runbook step R13-L.5). Contracts for the two family courses
  (`input/communication-business`, `input/interdisciplinary-knowledge`) appeared on
  2026-10-02 from the parallel final-guides build; D1's rebuild built and gated them
  (13 of 13), but their content was not reviewed here.
- macOS results for the Windows reds (matplotlib, symlink privilege, bash CRLF).
