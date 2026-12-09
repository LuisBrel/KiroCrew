---
name: syntea-ingestion
description: Harvest an IU course from Syntea into Learning Hub, or refresh one - the File Finder documents (course book, formulary, review book, practice exam, master solution, session slides), Radio Syntea episodes and transcripts, every cycle-quiz and mock-exam question until no new ones appear, official answer keys, and graded fail / partial / full sample answers for every open question - then build and import the exam-prep bank. Use when the learner says "ingest", "import from Syntea", "refresh Syntea", "redo the mock exams / quizzes", "get the course book from Syntea", or adds a course that exists in Syntea.
---
# Syntea ingestion

Everything runs from `learning-hub/syntea-research/` of a source checkout, through one CLI:
`python3 pipeline/syntea_course.py <status|run|harvest|build|import> --course <slug>`.
The browser part runs in Ego Lite (`ego-browser nodejs` with `pipeline/syntea_harvest.mjs`); the CLI
drives it in short steps and polls long jobs every 60 seconds. You need a shell. Without one (the Learning
Hub conductor), give the exact commands and send the learner to a `kirocrew-conductor` session.

## 1. Which course

Registered courses are in `pipeline/config.py` (`SYNTEA_COURSES`): slug, Syntea code, folder under
`Courses Analysis/`, the name Syntea shows, and the study-guide folder. For a course not listed, pass
`--code`, `--folder` (no `:` or `/`), `--syntea-name` (exactly as in Syntea's header) and `--study-folder`,
or add a line to `SYNTEA_COURSES`. The slug must exist in `backend/course_catalog.py`, and the build needs
the course's study guide (`learning-protocol/input/<study-folder>/study_package.json`; see course-factory).

## 2. Ask before you harvest

Run `status` first and show the learner what exists: documents (with course book yes/no), radio episodes,
cycle-quiz and mock-exam pool sizes with their capture dates and zero-new streaks, answer keys, probe tiers,
the built bank and the app's imported item count. If anything already exists, ask which mode they want:

| Mode | Harvests | Grades on Syntea? |
|---|---|---|
| `from-zero` | everything; first moves the course's data to `_archive/<timestamp>/` (never deleted) | yes |
| `refresh-all` | everything again; keeps known answer keys and probes, grades only the gaps | yes |
| `documents` | File Finder documents only | no |
| `assessments` | cycle quizzes, mock exams, answer keys and probes | yes |
| `radio` | Radio Syntea episodes and transcripts | no |

For a single piece use `harvest --phases documents,radio,cycle,mock,grade` (any subset), then `build` and
`import`. A brand-new course with no data needs no question: use `from-zero`.

Tell the learner, before any mode that grades:
- Grading submits real mock-exam attempts on their Syntea account (Math Analysis took ~370 for 1,034
  questions). Mock exams do not count towards exam admission. Pass `--yes` only after they agree.
- Cycle quizzes are only drawn, never submitted, so exam admission (PZ) is untouched.
- Rough times seen for ~1,000 questions: documents and radio under a minute each, cycle sweep ~2 min,
  mock saturation ~4 min, grading 25-35 min.

## 3. Preconditions in Ego Lite

- Syntea is logged in (https://syntea.com/). If not, the CLI hands the space to the learner and stops:
  ask them to log in, then re-run.
- Syntea's current course is the one being harvested (sidebar, "Change course"). The CLI refuses a
  different course and says which one is open.

## 4. Run

```bash
cd learning-hub/syntea-research
python3 pipeline/syntea_course.py status --course <slug>
python3 pipeline/syntea_course.py run --course <slug> --mode <mode> --dry-run   # the plan
python3 pipeline/syntea_course.py run --course <slug> --mode <mode> [--yes]
```

Run long modes as a background process and read its output at sensible intervals (one line per poll).
`run` = harvest, then `build` (derives probe files, radio Markdown and a PDF of any .docx with LibreOffice,
then writes `analytics/question_bank.json`), then `import` (Learning Hub exam-prep store, documents synced
to the app and mirrored into the installed app's data). Learner progress on existing items is preserved.

## 5. What "complete" means

- Cycle quizzes: per cycle, oversized draws until 19 in a row add nothing, then 10 real-sized random
  quizzes per cycle as a check. Mock exams: whole papers until 40 in a row add nothing (Math Analysis
  then ran 200 more with none new). Report the zero-new streaks from `status`, never "all questions".
- Every question in either pool has an official answer key, and every open question has three graded
  samples: a non-answer, the first half of the model answer, and the full model answer, with Syntea's
  points and feedback. `status` shows the tier counts. Single-choice keys come from the grader itself.

## 6. Check and report

Run `status` again and compare with the first one. Then:

```bash
cd learning-hub
python3 -m pytest -q tests/test_syntea_import_and_mcp.py tests/test_syntea_mock_exam.py tests/test_unit_slides.py
```

Imported data is live in the installed app at once (Exam prep, Syntea tab per section, Radio, documents,
the Syntea-format mock exam in Practice). Code changes still need an install candidate
(`prepare_install.py`) and `kirocrew app update learning-hub`. University slide decks per unit are
registered by hand in `backend/unit_slides.py` (file name, sha256, unit, first page).

## Rules

- The documents are IU's copyrighted material for the learner's own study. Keep them private; ask before
  committing them or anything derived from them to git.
- Never invent counts: every number you report comes from `status`, `harvest_log.json` or the bank.
- Endpoints, request shapes and side effects are documented at the top of `pipeline/syntea_harvest.mjs`.
  If Syntea changes an endpoint, fix it there and note the date.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `wrong-course` | Switch Syntea to the course named in the error, re-run |
| `not-logged-in` / `no-token` | Log in to Syntea in Ego Lite, re-run |
| `The <job> job is gone` | The Syntea page reloaded mid-job; re-run that phase (saved phases stay saved) |
| HTTP 401 mid-run | Token expired; re-run (grading resumes from the saved keys and probes) |
| Course book `413` | Handled: the book is fetched through `courseware/script` |
| `.docx` not converted | Install LibreOffice (`soffice`), re-run `build` |
| `build` says no study package | Build the course guide first (course-factory) |
