"""A Syntea-format mock exam in Chromium.

Drives the REAL Practice view and exam dialog (ui/app/exam.mjs) against the REAL backend dispatch through
the H4 harness bridge: the Paper choice appears only when the course has an imported Syntea bank, the paper
shows each question's points, no answer reaches the page before the hand-in, and the result is in points.
"""
import json

import pytest

from test_h4_pack_ui import COURSE, SESSION, FakeHub, backend, data, open_pack  # noqa: F401  (fixtures)
import practice  # noqa: E402  (test_h4_pack_ui put backend/ on sys.path)

PKG = {"units": [
    {"number": "1", "title": "Sequences and Series", "sections": [{"number": "1.1", "title": "Sequences"}]},
    {"number": "2", "title": "Functions", "sections": [{"number": "2.1", "title": "Functions"}]}]}
SHAPE = {"questions_per_exam": 4, "max_points_total": [15],
         "per_exam_type_difficulty_points": {"single_choice/easy/3": 3, "open_question/easy/6": 1}}
DLG = 'dialog.lh-exam-dialog[open]'


def _bank():
    items = []
    for i in range(1, 4):
        options = [f"Choice {i}{k}" for k in "ABCD"]
        items.append({"question_id": f"mcq{i:013d}", "question_type": "mcq", "stem": f"Pick the right one {i}",
                      "options": options, "correct_answer": options[1], "max_points": 3, "difficulty_score": 0.28,
                      "unit_id": "Unit 1", "cycle_id": "1.1"})
    items.append({"question_id": "oeq0000000000001", "question_type": "open_ended", "stem": "Explain convergence.",
                  "options": [], "correct_answer": "SECRET-MODEL-ANSWER", "max_points": 6, "difficulty_score": 0.38,
                  "unit_id": "Unit 2", "cycle_id": "2.1", "open_ended_rubric": {"model_answer": "SECRET-MODEL-ANSWER"}})
    return items


@pytest.fixture
def syntea_bank(data, monkeypatch, tmp_path):
    path = tmp_path / "study_package.json"
    path.write_text(json.dumps(PKG), encoding="utf-8")
    monkeypatch.setattr(practice, "package_path", lambda course, root: path)
    practice.upsert_syntea_course_bank(COURSE, _bank(), {"evaluation_and_portfolio": {"mock_exam_shape_observed": SHAPE}})


def _card(h):
    h.page.evaluate("() => window.__h4.mountPractice({})")
    card = h.page.locator('#practice-root [data-part="exam-card"]')
    card.wait_for(timeout=15000)
    return card


def test_paper_choice_hidden_without_a_syntea_bank(open_pack):
    card = _card(open_pack())
    card.page.wait_for_timeout(300)
    assert card.locator('[data-part="exam-source-field"]').is_hidden()


def test_syntea_paper_shows_points_hides_answers_and_scores_in_points(open_pack, syntea_bank):
    h = open_pack()
    page, card = h.page, _card(h)
    field = card.locator('[data-part="exam-source-field"]')
    field.wait_for(state="visible", timeout=10000)
    card.locator('select[data-part="exam-source"]').select_option("syntea")
    assert card.locator('[data-part="exam-source-note"]').inner_text().startswith("A paper in the course's Syntea mock-exam shape (4 questions, 15 points)")
    assert card.locator('input[data-part="exam-minutes"]').input_value() == "90"
    card.locator('input[data-part="exam-minutes"]').fill("30")
    card.get_by_role("button", name="Start mock exam").click()
    dlg = page.locator(DLG)
    dlg.wait_for(timeout=10000)
    assert "SECRET-MODEL-ANSWER" not in page.evaluate("document.documentElement.outerHTML")
    kickers = []
    for i in range(4):
        q = dlg.locator('[data-part="exam-question"]')
        kickers.append(q.locator(".lh-kicker").first.text_content())
        if q.locator(".lh-opt").count():
            q.locator('.lh-opt[data-choice="1"] label').click()
        else:
            q.locator('textarea[data-part="exam-answer"]').fill("A sequence converges when it has a limit.")
        if i < 3:
            dlg.get_by_role("button", name="Next question").click()
    assert sorted(k.split(" · ")[-1] for k in kickers) == ["3 points", "3 points", "3 points", "6 points"]
    dlg.locator('[data-part="exam-hand-in"]').click()
    dlg.get_by_role("button", name="Hand in now").click()
    score = dlg.locator('[data-part="exam-score"]')
    score.wait_for(timeout=10000)
    assert score.inner_text().startswith("9 of 15 points")
    assert dlg.locator('[data-part="unit-points"]').count() == 2
    assert "SECRET-MODEL-ANSWER" in dlg.inner_text()
    calls = page.evaluate("window.__h4.calls.filter(c => c.path.endsWith('/practice/exam') && c.method === 'POST')")
    assert calls and calls[-1]["body"] == {"course_id": COURSE, "minutes": 30, "source": "syntea"}
