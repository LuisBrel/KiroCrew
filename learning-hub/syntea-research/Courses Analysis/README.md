# Courses Analysis

Reproducible per-course Syntea extraction, open-ended rubric probing, frequency/difficulty analytics, and Learning Hub ingestion.

## Directory Layout

Each analyzed course lives under `Courses Analysis/<Course Name>/`:

- `materials/` — Downloaded File Finder PDFs (`00_*_Course_Book.pdf`, `01_*Formulary*.pdf`, `02_*Review_Book*.pdf`, `03_*Practice_Exam*.pdf`, `04_*Mastersolution*.pdf`, `sessions/Session_01..NN_*.pdf`).
- `raw_runs/` — Captured JSON records from Cycle-based Quiz (6 questions), Course-based Mock Exam (20 questions), Study Loop (5 phases), and Exam Admission (PZ) probes.
- `rubric_probes/` — Staged adversarial open-ended probes (`tier_0_fail`, `tier_1_partial`, `tier_2_full`) capturing Syntea's exact grading feedback and deductions.
- `analytics/` — Generated `question_bank.json`, `unit_importance.json`, and `COURSE_ANALYSIS.md`.

## Reproducible Pipeline

1. **Extract & Probe (Ego Lite)**: Use `pipeline/ego_workflow.mjs` after signing into `https://syntea.com/`.
2. **Analyze**:
   ```bash
   python3 pipeline/run_course_pipeline.py \
     --course "Statistics - Probability and Descriptive Statistics" \
     --slug statistics \
     --code DLBDSSPDS01-01 \
     --phases analyze
   ```
3. **Import into Learning Hub**:
   ```bash
   cd ~/Desktop/kirocrew_apps/learning-hub
   python3 import_syntea_analysis.py \
     --source "/Users/luisbrel/Desktop/Research AI/Syntea-Learning-Research/Courses Analysis/Statistics - Probability and Descriptive Statistics" \
     --course statistics --json
   ```
