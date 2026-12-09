# Courses Analysis

Per-course Syntea harvests and the Learning Hub exam-prep banks built from them. The how-to for agents is
`learning-hub/skills/syntea-ingestion/SKILL.md`; this page is the layout.

## One command

```bash
cd learning-hub/syntea-research
python3 pipeline/syntea_course.py status --course <slug>                       # what exists, with dates and counts
python3 pipeline/syntea_course.py run --course <slug> --mode <mode> [--yes]   # harvest -> build -> import
```

Modes: `from-zero` (archive, then everything), `refresh-all` (everything; keeps known keys and probes),
`documents`, `assessments` (cycle quizzes, mock exams, grading), `radio`. Grading needs `--yes` because it
submits real mock-exam attempts on the Syntea account. Courses are registered in `pipeline/config.py`.

## Layout of `Courses Analysis/<folder>/`

- `materials/` — File Finder documents with canonical names: `00_` course book, `01_` formulary, `02_` review
  book (a `.docx` also gets a `.pdf`), `03_` practice exam, `04_` master solution, `sessions/` session and slide
  decks, `radio_transcripts/` readable Radio Syntea transcripts, `.syntea_listing.json` the File Finder listing.
- `raw_runs/` — `cycle_quiz_saturation.json`, `mock_exam_saturation.json` (pools with draw counts and zero-new
  streaks), `answer_keys.json` (official answers from the grader), `open_ended_probes.json` (fail / partial /
  full graded samples per open question), `mock_exam_shape.json` (questions, types and points per paper),
  `harvest_log.json` (the last run).
- `rubric_probes/` — one `oe_probe_<hash>.json` per open question (derived).
- `analytics/` — `radio_transcripts.json`, and the built `question_bank.json`, `unit_importance.json`,
  `COURSE_ANALYSIS.md` that `import_syntea_analysis.py` ingests.
- `_archive/<timestamp>/` — earlier data moved aside by a `from-zero` run.

## Pipeline files

| File | Role |
|---|---|
| `pipeline/syntea_course.py` | CLI: status, run, harvest, build, import |
| `pipeline/syntea_harvest.mjs` | Ego Lite harvest (endpoints and side effects documented at the top) |
| `pipeline/build_course_bank.py` | Course-agnostic bank builder (`--course <slug>`) |
| `pipeline/derive.py` | Probe files, radio Markdown, `.docx` to PDF |
| `pipeline/config.py` | Directory layout and the `SYNTEA_COURSES` registry |
| `pipeline/build_saturated_bank.py` | Older builder used for statistics, python and cloud-computing; its keyword routers are reused |
