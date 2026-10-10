# Start here — Research Studio 0.5.1 source candidate

## Human or AI entry

Humans: follow this guide. An AI connecting or modifying the folder should first read **AGENTS.md**, **HANDOFF.json**, **AI_HANDOFF.md**, and **docs/KIROCREW_WIRING.md**. A ready-to-copy task prompt is in **docs/NEXT_AI_PROMPT.md**. The full document index is **docs/INDEX.md**. Do not ask an AI to infer the installation from an old chat transcript.

The folder is the complete current deployable source, ready-to-load UI, original teaching materials, fixed studies, documentation and test evidence. Model access, user data, scientific services and optional runtime dependencies are not silently included. The research catalog is a dated reference review, not installed software.

## New here? From install to a first research output

1. From this folder, run `python3 tools/doctor.py --json`, then `python3 tools/install.py` (a preview that changes nothing), then `python3 tools/install.py --apply --trust-in-process-hooks` once you have read the section below.
2. If the install says it could not reach the running gateway, fully quit KiroCrew, tray icon included, and reopen it.
3. Open **Apps → Research Studio**. A banner offers **Take the guided tour**: six steps that show where everything lives and never save anything.
4. Follow **docs/TUTORIAL.md**: one small study, from a new project to an exported research bundle, in about 30 minutes with no model or network.
5. For help in chat, create the sidebar team once: open a `kirocrew-conductor` session and send `Set up session folders for research-studio.` Then open a session in **Research Studio/Conductor** with agent `research-studio-conductor` (set it as that folder's default in its settings). It explains and drafts; only the Studio controls save, approve or run.

Without KiroCrew, use the standalone controller below; the tutorial works there too.

## How-to guides

Each guide is one task, step by step: goal, what you need first, the exact controls, what you should see, common errors and where to go next. Do the tutorial first.

**Find your way around**

- [Navigate, jump and use Focus mode](docs/howto/NAVIGATE_AND_FOCUS.md)
- [Keep and recover unsaved drafts](docs/howto/UNSAVED_DRAFTS.md)
- [Read history, Activity & diagnostics and the Reference library](docs/howto/HISTORY_ACTIVITY_REFERENCE.md)

**Learn**

- [Choose a working mode](docs/howto/WORKING_MODES.md)
- [Ask the mentor and record a human review](docs/howto/MENTOR_AND_HUMAN_REVIEW.md)
- [Practise in Foundations & practice](docs/howto/FOUNDATIONS_PRACTICE.md)
- [Use the learning record, transfer review and portfolio](docs/howto/LEARNING_RECORD_PORTFOLIO.md)

**Evidence and documents**

- [Import a document and save an exact passage](docs/howto/IMPORT_DOCUMENTS_PASSAGES.md)
- [Screen records and review claim support](docs/howto/SCREENING_CLAIM_SUPPORT.md)
- [Look up metadata and retractions in Crossref](docs/howto/CROSSREF_LOOKUP.md)
- [Ask for model evidence triage](docs/howto/EVIDENCE_TRIAGE.md)
- [Record a non-computational investigation](docs/howto/NON_COMPUTATIONAL_RECORDS.md)

**Runs and writing**

- [Run a Docker container experiment](docs/howto/DOCKER_EXPERIMENT.md)
- [Plan a campaign and a synthesis](docs/howto/CAMPAIGNS_SYNTHESIS.md)
- [Pause, resume, cancel and recover a run](docs/howto/RUN_CONTROL_RECOVERY.md)
- [Adopt a model-drafted section and use the venue checklist](docs/howto/DRAFTED_SECTIONS_VENUE.md)
- [Improve the harness safely](docs/howto/IMPROVE_THE_HARNESS.md)

**Data and KiroCrew**

- [Back up, archive and erase](docs/howto/BACKUP_ARCHIVE_ERASE.md)
- [Import a private archive and adopt its records](docs/howto/IMPORT_PRIVATE_ARCHIVE.md)
- [Pick a model, link a native project and use chat](docs/howto/NATIVE_LINK_MODELS_CHAT.md)

## Existing 0.3.0 installation

Version 0.5.1 keeps database schema 2, preserves 0.4.2's precise pre-dispatch refusal handling and 0.5.0's in-app guided path, centered dialogs and host-advertised model picker, and extends that picker to improve, write and triage. Stop the old controller, preserve unsaved browser drafts, make a verified backup, extract this release separately, inspect the installer preview and only then approve replacement. A schema-compatible update still needs actual host tests. Do not run both versions against one home. See OPERATIONS.md through the documentation index.

## Before enabling anything

Extract the entire `research-studio` folder into a persistent directory. Use Python 3.12 or newer. Keep environments and research data OUTSIDE that folder. Do not run as administrator/root. This is a single trusted operator's local app.

In-process KiroCrew hooks have gateway-process privileges. The manifest and our no-tool agent templates are not an OS sandbox. Read docs/SECURITY.md before granting trust. Do not bypass a host refusal or downgrade an incompatible agent configuration silently.

## Existing 0.2.0 installation: protect the rollback path

1. Resolve uncertain remote operations; stop/disable Research Studio and external editors.
2. Make and verify a private backup BEFORE starting 0.5.1. The backup tool reads schema-1 sources without upgrading them, so it can capture a genuine pre-upgrade rollback copy.
3. Keep that backup, the original data-home location and old release ZIP. Extract 0.5.1 separately; do not overlay source files in a running installation.
4. Start/enable 0.5.1 only after reviewing its doctor and changes. Schema 2 migration will preserve historical work but clear old active prompt/gate authority where necessary. Pending jobs are not replayed. Re-review expanded checkpoints and independently evaluate old prompt candidates before reactivation.
5. Never open a schema-2 home with 0.2.0. Rollback requires the genuine pre-upgrade backup restored with the compatible old release tool into a separate home—not overwriting or downgrading the migrated database.

See docs/OPERATIONS.md for backup and erasure instructions. Starting two versions against the same home is not supported.

## Inspect and install into KiroCrew

From the extracted directory:

```sh
python3 tools/doctor.py --json
python3 tools/install.py
```

The install command above is a non-mutating preview. Review its intended commands and diagnostics. No package is installed by the doctor. With the correct KiroCrew CLI available, the explicit new-install command is:

```sh
python3 tools/install.py --apply --trust-in-process-hooks
```

An existing app also requires `--allow-existing` after backup and review. The trust flag only acknowledges the boundary; it changes no KiroCrew security policy. Host install/enable success does not establish working model dispatch or native rendering.

Open Apps → Research Studio and read **docs/KIROCREW_WIRING.md** and complete **docs/HOST_SMOKE_TEST.md** using a disposable non-sensitive project. Native links are additive and created only when requested.

## Standalone local use

KiroCrew is not needed for project records, practice, document text import, fixed experiments and manuscript exports. Create a virtual environment outside the app, review and install `requirements/standalone.lock.txt`, then, from the app directory:

```sh
python -m backend.server --home /absolute/private/research-studio-data --port 5487
```

Open the private URL printed by that process. It binds only to 127.0.0.1. The token is ephemeral unless `RS_LOCAL_TOKEN` was explicitly provided; keep it out of shared logs. Standalone model jobs remain blocked without an explicit authorized KiroCrew connection. Do not expose this server as a public or multi-user service.

Optional PDF parsing: `requirements/documents.txt`. Optional encrypted backups: `requirements/encryption.txt`. These pins are tested versions, not an assertion that they are current or vulnerability-free. Do not modify the host gateway's Python environment indiscriminately; use a reviewed compatible installation process. Missing optional components produce visible refusals.

## Look around without changing research authority

Workspace gives an overview of real records, not a competence score. Jump to (Alt+/) finds views/projects. Appearance controls light/dark; Help restores automatic system/host appearance. Focus mode removes secondary panels, not safeguards. On small screens, the menu opens project controls while the view rail remains scrollable.

Unsaved text stays in the mounted tab. Use **Unsaved drafts** to inspect/export it before closing or reloading. File selections need reselection after rerender. **Save** explicitly writes controller records. GUI_GALLERY.html under docs/ shows actual screenshots only. The application itself is not a self-contained file:// mockup: serve it through the local controller or KiroCrew.

## First guided session

Create a small project in Learn by doing mode. State a bounded question. Study the explanation; save your attempt; inspect a structural check or request provisional mentor feedback; revise; then explicitly acknowledge and advance. Structural checks are not semantic grading. Switching away does not authorize an agent to finish the learner task.

Open Foundations & practice. Begin with a prerequisite you actually need. Show your reasoning; declare help honestly; inspect the checked result and solution. Use a new-task review for reasoning/transfer. The across-project portfolio summarizes observations, not a global intelligence or doctoral-readiness score.

In Documents & review, create a source first, import only authorized material, and inspect the selected page. Save an exact passage and your interpretation. Keep image/table inspection and source support distinct from extracted text.

## Two runnable studies

Run the fixed sampling experiment from Experiments after reviewing its exact plan. Its data are synthetic. The bundled Iris example uses real historical data; read `examples/iris-study/LEARNING_GUIDE.md` before interpreting its numbers.

To recreate the complete Iris example in NEW directories:

```sh
python tools/example_iris.py --home /absolute/new-demo-home --output /absolute/new-demo-export
python tools/example_iris.py --home /absolute/new-demo-home --output /absolute/new-demo-export --run
python /absolute/new-demo-export/tools/reproduce.py
```

The first line previews only. The second creates and executes a fixed study, without model calls or learner credit. Nothing is published. The supplied manuscript is AI-assisted instructional text that needs independent review.

## Before unattended work

Fix any failed core host check. Verify actual authentication, role restrictions, model results and cancellation. Set small budgets first. Campaigns execute only their reviewed inventory, not arbitrary research code. A timeout or lost launch leaves uncertainty visible; never acknowledge “stopped” until the corresponding host operation has actually been checked.

No release test establishes zero defects. See docs/KNOWN_LIMITATIONS.md, docs/FEATURE_MATRIX.md and current validation for what is deliberately bounded and what still needs real host, model, specialist or learner evidence. docs/GAP_CLOSURE.md preserves the historical 0.3.0 backend repair record.
