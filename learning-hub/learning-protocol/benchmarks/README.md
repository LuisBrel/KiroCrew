# Benchmarks

This directory contains model-facing evaluation prompts and a static integrity checker.

- `cases.jsonl` contains routing and behavior cases across orchestration, source grounding, curriculum design, teaching, mathematics, statistics, programming, languages, other domains, assessment, progress, research, `book-to-skill`, security, and quality.
- `rubric.md` defines the cross-case scoring dimensions.
- `eval-protocol.md` explains how to run human or model-graded evaluations.
- `scripts/run_static_benchmarks.py` verifies case structure and referenced skill names. It does **not** claim to measure model quality.

Run:

```bash
python3 scripts/run_static_benchmarks.py
```

For an actual assistant evaluation, follow `eval-protocol.md` and preserve transcripts, backend/version, enabled skills, workspace state, and grader notes.
