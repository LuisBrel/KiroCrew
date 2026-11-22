# Syntea Scan & Portfolio Analysis: Object Oriented and Functional Programming with Python (`DLBDSOOFPP01`)

- **Scanned**: `2026-11-22` (authenticated Syntea + myCampus/CARE sweep)
- **Enrollment status in myCampus/CARE**: Currently `pending` / unbooked (`Enroll / Cancel` on CARE study plan), so not listed in the active Syntea sidebar dropdown, **but directly accessible via Syntea `contentservice`**.
- **Assessment Type**: **100% 3-Phase Portfolio** (`PebblePad` + `Atlas` + `myCampus` Electronic Affidavit + Public GitHub Repo + ZIP Archive).
- **Syntea Surface Availability**:
  - `contentservice/private/v1/book/iu/DLBDSOOFPP01/structure` + `book/by_filter_query`: **PRESENT** — 1 unit (`unit_number: 0`, *"Assignments for your portfolio"*) containing the complete **10-page official Portfolio Task specification** (`materials/05_DLBDSOOFPP01_Portfolio_Assignments.md`).
  - `contentservice/private/courseware/script`: `404 No script found for course` (no written Course Book PDF for this project module).
  - `trainerservice` (Mock Exam & Cycle Quiz): `[]` / `404` (`0` questions — no PZ exam trainer).
  - `radiocontentservice`: `404 COURSE_NOT_FOUND` (`0` podcast episodes).
  - `courseware?course=DLBDSOOFPP01`: Info-Center general PDFs only (no course-specific slides/files).

## Mandatory Task (No Free Topic Choice)

> *"Within the framework of this course, the following topic must be selected."*
> **Task 1: Create a Habit Tracking App** (Python `3.7+` CLI backend — **no GUI required or rewarded with extra points**).

### Technical Acceptance Criteria (`DLBDSOOFPP01` Pages 2–3)
1. Define multiple habits with **task specification** and **periodicity** (e.g., daily/weekly) + **5 predefined habits** with **4 weeks** of sample tracking data as a test fixture.
2. Track **creation timestamp** and **completion timestamps** (check-off per period; breaking vs. extending streak of `x` consecutive periods).
3. Persist data between sessions (`sqlite3` DB or `json` files — `sqlite3` recommended as cleaner/more professional).
4. **Functional Programming Analytics Module** (explicitly required in FP paradigm): list all tracked habits, list habits by periodicity, longest run streak across all habits, longest run streak for a given habit.
5. Clean CLI API (`click` / `fire` / interactive `input` menu) + **`pytest` or `unittest` unit test suite** covering habit tracking and analytics.
6. Third-party existing habit-tracker tools are prohibited.

## 3-Phase Deliverable Specification (`DLBDSOOFPP01` Pages 4–10)
1. **Phase 1 — Conception Phase**: `1–3` DIN A4 pages PDF explaining architecture + **>= 1 UML/process diagram** (`Name-FirstName_MatrNo_OOFPP_Habits_Submission_Conception.pdf`, attached as PebblePad Media file).
2. **Phase 2 — Development / Reflection Phase**: Working OOP+FP implementation + **`5–10` slide composite presentation PDF** written customer-facing (`Name-FirstName_MatrNo_OOFPP_Habits_Submission_Development.pdf`).
3. **Phase 3 — Finalization Phase**:
   - **Public GitHub repo**: `https://github.com/<user_name>/<repository_name>` (well-written `README.md` + commented code).
   - **Identical ZIP archive** (`Name-FirstName_MatrNo_OOFPP_Habits_Submission_Final.zip`) with root `Name-FirstName_MatrNo_OOFPP_Habits` and subfolders `OOFPP_Habits_Phase1`, `OOFPP_Habits_Phase2`, `OOFPP_Habits_Phase3`.
   - **2-page DIN A4 Abstract PDF** (`Name-FirstName_MatrNo_OOFPP_Habits_Submission_Abstract.pdf`; Arial 11pt text, 12pt headings, 1.5 line spacing, 2cm margins, justified, 6pt spacing after paragraph, including GitHub link — uploaded to *both* `Abstract` and `Final Product`).
   - Resubmit Phase 1 & Phase 2 + complete electronic Affidavit on myCampus.

## Evaluation Rubric
- Problem Solving Techniques: **10%**
- Methodology / Ideas / Procedure (OOP domain + FP analytics): **20%**
- Quality of Implementation & Documentation: **40%**
- Creativity / Correctness (unit tests): **20%**
- Formal Requirements: **10%**
