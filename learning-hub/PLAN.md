# Learning Hub v0.26.28 — Execution Plan (Objectives 1–4)

The current Study and Tutor release work is tracked in [Study and Tutor implementation and verification](docs/study-and-tutor-release.md).

## Ground-Truth Baseline (Verified 2026-11-24)
- **Repo:** `learning-hub` (`main @ 1804258`)
- **Backend:** `BaseHTTPRequestHandler` in `backend/server.py` dispatching `tutor_routes.py` (`handles(parts)` / `dispatch_tutor(...)`), `study_routes.py`, and gateway hooks in `backend/gateway_routes.py`.
- **SQLite (`data/tutor/metrics.sqlite3`):** Managed by `backend/metrics_store.py`. `study_plans` table exists (`id, course_id, created_at, horizon_days, plan_json, source, status`) with `0` rows.
- **Official IU Guidelines (Fetched via Ego Lite 2026-11-24):** All 11 official PDFs stored in `data/guidelines/iu/raw/*.pdf`, metadata in `/tmp/iu_fetched_raw.json`, extracted text in `/tmp/iu_pdf_texts/*.txt`.
- **Frontend:** Zero-build ES modules under `ui/index.mjs` and `ui/app/views/*.mjs` (no build step).

## Work Packets (Zero File Overlap)
1. **Packet 1 (`gpt-6.2-sol` high):** Guidelines store & normalized JSONs (`data/guidelines/iu/manifest.json`, `data/guidelines/iu/normalized/*.json`, `backend/guidelines_store.py`), Catch-Up Scheduler (`backend/catchup_scheduler.py`, `backend/metrics_store.py` horizon adjustment if needed), Readiness Gate (`backend/pz_readiness.py:evaluate_exam_booking_gate`), + unit tests.
2. **Packet 2 (`gpt-6-luna` xhigh):** Non-Exam Assessment Workflows backend (`backend/non_exam_store.py`, `backend/non_exam_engine.py`, `tests/test_non_exam_workflows.py`) covering the 8 pending non-exam modules (`DLBDSOOFPP`, `DLBSEPCP_E`, `DLBAIPCV`, `DLBAIPNLP`, `DLBDSMLUSL`, `DLBDSNNDL`, `DLBDSMTP`, `DLBDSSECDS`).
3. **Packet 3 (`gpt-6-luna` xhigh):** Modular IU Tutor Skills (`skills/iu-*/SKILL.md`, `app.json`, `agents/*.json`), Outreach setup doc (`docs/OUTREACH_SETUP.md`), and Objective 1 5-domain cross-domain audit (`scripts/verify_cross_domain.py`, `tests/test_cross_domain_e2e.py`).
4. **Packet 4 (`gpt-6.2-sol` high — after Packets 1–3):** HTTP route wiring (`backend/tutor_routes.py`, `backend/tutor_engine.py`, `backend/apple_outreach.py`) and UI components (`ui/app/views/guidelines-banner.mjs`, `non-exam-workspace.mjs`, `oral-defense-timer.mjs`, `catchup-scheduler.mjs`, `exam-readiness-card.mjs`, `tutor-outreach.mjs`, `ui/app/views/index.mjs`, `ui/app/views/exam-prep.mjs`).
5. **Final Gate:** Full `pytest -q`, `node --check`, `scripts/verify_cross_domain.py --json`, Local `Inkling` (`high`) red-team audit, and Gemini Web `@antigravity-diff-auditor` review.
