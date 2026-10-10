# Current quickstart

Use [docs/BUILD_AND_RELEASE.md](docs/BUILD_AND_RELEASE.md) for the supported version-3 compiler and course builds. Historical workspace/runtime examples below remain available; they do not replace the single-guide build route.

# Quickstart

## A. Validate and install

```bash
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python aion.py smoke
python aion.py courses-audit
python aion.py skills install --skills-root ~/.agents/skills
```

`courses-audit` distinguishes structural contract validity from local source reproducibility. Resolve a `contract_only` result before claiming that a course can be regenerated from the original authoritative sources.

In your Agent Skills host, register the selected skills directory, create an assistant, and paste `agents/kopfsprung-all-in-one.md` into its Rules. The assistant manifest lists focused faculty profiles for multi-agent deployment. The project is stored on disk as `learning-protocol/`; the `kopfsprung` IDs and rule filename remain compatibility identifiers.

## B. Initialize the learner workspace

```bash
python aion.py workspace init ~/AionLearning \
  --name "Your Name" \
  --learner-id default \
  --skills-root ~/.agents/skills
python aion.py workspace validate ~/AionLearning
```

The workspace—not chat memory—is authoritative for progress and continuity.

Seed the maintained German and Python roadmaps:

```bash
python scripts/tutor_handoff.py --workspace ~/AionLearning seed-programs
```

## C. Build a course from source files

### 1. Bootstrap

```bash
python aion.py course bootstrap calculus \
  --name "Calculus" \
  --type procedural
```

Add official materials to `input/calculus/`. Complete `COURSE_PROJECT.md` with the official hierarchy, assessment mode, and course type.

### 2. Intake

```bash
python aion.py course transcribe calculus --pending
python aion.py course intake calculus
python aion.py course prepare calculus
```

Review:

- `output/calculus/assets/intake/manifest.json`
- `output/calculus/assets/intake/corpus.md`
- `output/calculus/assets/authoring/synthesis-job.md`

Do not claim full coverage while relevant material is unread or untranscribed.

### 3. Agent synthesis

Enable the `content-contract-authoring` skill and instruct the Content Contract Architect to execute the synthesis job. Required output:

```text
input/calculus/study_package.json
```

### 4. Deterministic validation and build

```bash
python aion.py course validate calculus
python aion.py course build calculus
python aion.py course render calculus --scan-only
python aion.py course render calculus          # full page render when engine is available
python aion.py course roadmap calculus
```

### 5. Publish to interactive learning

```bash
python aion.py course publish calculus --workspace ~/AionLearning
python aion.py workspace validate ~/AionLearning
```

The workspace now contains the curriculum, roadmap, course skill, source manifest, study artifacts, not-started topic state, and exact next action.

## D. One-command deterministic pipeline

```bash
python aion.py course pipeline calculus --workspace ~/AionLearning
```

When the content contract is missing, exit code `3` means **waiting for model synthesis**, not failure. Resume:

```bash
python aion.py course pipeline calculus \
  --from-stage validate \
  --workspace ~/AionLearning
```

## E. Optional dual compilation with `book-to-skill`

The source compiler is not bundled. Install it yourself from [upstream](https://github.com/virgiliojr94/book-to-skill) (MIT) at a reviewed tagged release, and run its extractor with `--install-missing no`. See `integration/book-to-skill/README.md`.

Convert the source into a private reference skill, audit it, then publish the course with the link:

```bash
python aion.py source audit --skill-dir ~/.agents/skills/calculus-source \
  --output ~/AionLearning/research/calculus-source-audit.json

python aion.py course publish calculus \
  --workspace ~/AionLearning \
  --book-skill-dir ~/.agents/skills/calculus-source
```

Use the course skill for scope and learning sequence; use the source skill for deeper on-demand reference.

## F. Start learning

1. Run learner onboarding if not completed.
2. Open the published roadmap.
3. Run diagnostic placement for the first topic.
4. Teach one concept or variant at a time.
5. Record independent and transfer evidence.
6. Schedule delayed review.
7. Save the exact next action at session close.

Useful commands:

```bash
python aion.py progress --workspace ~/AionLearning summary
python aion.py reviews --workspace ~/AionLearning due
python aion.py session --workspace ~/AionLearning list
python aion.py report --workspace ~/AionLearning --output ~/AionLearning/reports/progress.md
```

## G. Study with an external AI and preserve continuity

```bash
python scripts/tutor_handoff.py --workspace ~/AionLearning start-prompt \
  --program german-a1-b2 --output ~/AionLearning/sessions/next-prompt.md

python scripts/tutor_handoff.py --workspace ~/AionLearning import-report \
  --report ~/Downloads/session-report.json

python scripts/tutor_handoff.py --workspace ~/AionLearning import-report \
  --report ~/Downloads/session-report.json --confirm

python scripts/render_learning_dashboard.py --workspace ~/AionLearning \
  --output-dir output/status
```
