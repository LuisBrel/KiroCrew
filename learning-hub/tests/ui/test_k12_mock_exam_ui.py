"""R17 K12 G4 in Chromium: the timed mock exam on a fake clock.

Drives the REAL Practice view (ui/app/views/practice.mjs) and the REAL exam dialog (ui/app/exam.mjs)
against the REAL backend dispatch through the H4 harness bridge (tests/ui/harness/h4-pack.html): no
server, no network. The page clock is Playwright's fake clock; the deadline itself is held by the
server (backend/exam.py), which the bridge runs in this test process.
"""
import json
import pathlib
from datetime import datetime, timedelta, timezone

import pytest

from test_h4_pack_ui import COURSE, SESSION, FakeHub, backend, data, open_pack  # noqa: F401  (fixtures)
import exam  # noqa: E402  (test_h4_pack_ui put backend/ on sys.path)
import practice  # noqa: E402
import study_timer  # noqa: E402
import tutor_decisions  # noqa: E402
import tutor_engine  # noqa: E402


def _choice(title, i, correct):
    return {"question": f"{title} question {i}: which statement is true?",
            "options": [f"{title} option A{i}", f"{title} option B{i}", f"{title} option C{i}"], "correct": correct,
            "answer": f"{title} model explanation {i}."}


PKG = {"units": [
    {"number": "1", "title": "Sequences", "sections": [
        {"number": "1.1", "title": "Limits", "practice_problems": [_choice("Limits", i, i % 3) for i in range(1, 4)]},
        {"number": "1.2", "title": "Monotone sequences",
         "practice_problems": [_choice("Monotone", i, (i + 1) % 3) for i in range(1, 4)]}]},
    {"number": "2", "title": "Series", "sections": [
        {"number": "2.1", "title": "Geometric series", "practice_problems": [
            {"question": "Write 1/3 as a decimal, to three places.", "answer": "0.333"},
            _choice("Geometric", 1, 0), _choice("Geometric", 2, 2)]},
        {"number": "2.2", "title": "Convergence tests", "practice_problems": [
            {"question": "When does an infinite series converge?", "answer": "When its sequence of partial sums converges."},
            _choice("Tests", 1, 1), _choice("Tests", 2, 0)]}]}]}
SECTIONS = ("s-1-1", "s-1-2", "s-2-1", "s-2-2")
ANSWERS = [p["answer"] for u in PKG["units"] for s in u["sections"] for p in s["practice_problems"]]
DLG = 'dialog.lh-exam-dialog[open]'


@pytest.fixture
def paper_guide(data, monkeypatch, tmp_path):
    """The course guide is the inline package above; each section practised on its own once."""
    path = tmp_path / "study_package.json"
    path.write_text(json.dumps(PKG), encoding="utf-8")
    monkeypatch.setattr(practice, "package_path", lambda course, root: path)
    past = datetime.now(timezone.utc) - timedelta(days=3)
    for sid in SECTIONS:
        quiz = practice.save_set(COURSE, f"section:{sid}", "quiz", now=past)["set"]
        practice.review(quiz["items"][0]["card_id"], 4, set_id=quiz["set_id"], now=past + timedelta(days=1))
    return path


def paper(exam_id):
    _, record = exam.find(exam_id)
    rubric = {i["id"]: i["answer_or_rubric"] for i in record["blueprint"]["items"]}
    return record, [{**row, **rubric[row["card_id"]]} for row in record["paper"]]


def miss_rate(topic):
    cfg, _ = tutor_engine.load_config()
    rows = tutor_engine.assess_course(practice._GuideTopics([{"id": topic, "title": topic}]), COURSE, cfg,
                                      datetime.now(timezone.utc))["topics"]
    row = next((r for r in rows if r["topic_id"] == topic), None)
    return (row or {}).get("terms", {}).get("miss_rate", {}).get("value", 0.0)


def start_exam(h, size="10", minutes="2", handoff=False):
    page = h.page
    page.evaluate("handoff => window.__h4.mountPractice({examHandoff: handoff})", handoff)
    card = page.locator('#practice-root [data-part="exam-card"]')
    card.wait_for(timeout=15000)
    card.locator('select[data-part="exam-size"]').select_option(size)
    card.locator('input[data-part="exam-minutes"]').fill(minutes)
    card.get_by_role("button", name="Start mock exam").click()
    dlg = page.locator(DLG)
    dlg.wait_for(timeout=10000)
    return page, dlg, dlg.get_attribute("data-exam")


def answer(dlg, row, how):
    """Answer the question on screen: a choice right or wrong, or typed text (words for right/wrong, so
    nothing is checked as a number and the marks stay with the learner)."""
    q = dlg.locator('[data-part="exam-question"]')
    assert q.get_attribute("data-card") == row["card_id"]
    if row.get("choices"):
        pick = row["correct"] if how == "right" else (row["correct"] + 1) % len(row["choices"])
        q.locator(f'.lh-opt[data-choice="{pick}"] label').click()
    else:
        q.locator('textarea[data-part="exam-answer"]').fill("My answer in words." if how in ("right", "wrong") else how)


def calls(page, suffix):
    return page.evaluate("s => window.__h4.calls.filter(c => c.path.endsWith(s))", suffix)


def test_g4_mock_exam_hides_answers_and_auto_submits_at_the_deadline(open_pack, paper_guide):
    h = open_pack(clock=True)
    page, dlg, exam_id = start_exam(h)
    record, rows = paper(exam_id)
    assert len(rows) == 10 and record["time_limit_minutes"] == 2
    clock = dlg.locator('[data-part="exam-clock"]')
    assert clock.inner_text() in ("2:00", "1:59"), clock.inner_text()
    assert page.locator(f"#{dlg.get_attribute('aria-labelledby')}").inner_text() == "Mock exam"
    # 1. No answer text in the DOM before the paper is in: prompts and choices only.
    def no_answers():
        html = page.evaluate("document.documentElement.outerHTML")
        return [a for a in ANSWERS if a in html] + (["data-correct"] if "data-correct" in html else [])
    assert no_answers() == []
    assert dlg.locator('[data-part="exam-feedback"], [data-part="answer"]').count() == 0
    # Answer three questions (right, wrong + flagged, right); the other seven stay blank.
    plan = {0: "right", 1: "wrong", 2: "right"}
    for index, how in plan.items():
        answer(dlg, rows[index], how)
        if index == 1:
            dlg.locator('[data-part="exam-flag"]').click()
            assert dlg.locator('[data-part="exam-flag"]').get_attribute("aria-pressed") == "true"
        dlg.get_by_role("button", name="Next question").click()
    nav = dlg.locator('[data-part="exam-nav"] button')
    assert nav.count() == 10
    assert [nav.nth(i).get_attribute("data-state") for i in range(4)] == ["answered", "flagged", "answered", "open"]
    assert no_answers() == []
    assert calls(page, "/submit") == [] and [c for c in page.evaluate("window.__h4.calls") if c["path"].endswith("/review")] == []
    # One minute in: still running, the clock counts down.
    page.clock.fast_forward("01:00")
    page.wait_for_function("() => /^(1:00|0:59)$/.test(document.querySelector('[data-part=\"exam-clock\"]').textContent)",
                           timeout=5000)
    assert dlg.locator('[data-part="exam-result"]').count() == 0 and calls(page, "/submit") == []
    topics = {r["topic_id"] for r in rows}
    before = {t: miss_rate(t) for t in topics}
    # 2. At 0:00 the paper hands itself in.
    page.clock.fast_forward("01:05")
    dlg.locator('[data-part="exam-result"]').wait_for(timeout=10000)
    sent = calls(page, "/submit")
    assert len(sent) == 1 and sent[0]["body"]["auto"] is True
    assert set(sent[0]["body"]["answers"]) == {rows[i]["card_id"] for i in plan}
    assert sent[0]["body"]["flagged"] == [rows[1]["card_id"]]
    _, record = exam.find(exam_id)
    assert record["status"] == "submitted"
    # 3. The result shows per-unit scores, matching the server's report.
    result = exam.read(exam_id)["exam"]["result"]
    table = dlg.locator('[data-part="exam-units"] tbody tr')
    assert table.count() == len(result["units"]) == 2
    for unit in result["units"]:
        tr = dlg.locator(f'[data-part="exam-units"] tbody tr[data-unit="{unit["unit_id"]}"]')
        assert tr.locator('[data-part="unit-score"]').inner_text() == f'{unit["right"]} of {unit["total"]}', tr.inner_text()
    head = dlg.locator('[data-part="exam-score"]').inner_text()
    assert head.startswith(f'{result["score"]["right"]} of 10'), head
    assert "Time is up" in dlg.inner_text()
    assert dlg.locator('[data-part="answer"]').count() == 10                    # the model answers are shown now
    # 4. Misses became review fails under the paper's mix set and raised that topic's miss_rate.
    events = [e for e in practice.card_events(COURSE) if e["set_id"] == record["set_id"]]
    verdict = {r["card_id"]: r["verdict"] for r in result["items"]}
    assert verdict[rows[0]["card_id"]] in ("right", "to-mark") and verdict[rows[1]["card_id"]] in ("wrong", "to-mark")
    fails = {e["card_id"] for e in events if e["result"] == "fail"}
    assert {r["card_id"] for r in rows[3:]} <= fails                       # the seven blanks
    if rows[1].get("choices"):
        assert rows[1]["card_id"] in fails
    assert all(e["kind"] == "quiz" for e in events)
    missed = {e["topic_id"] for e in events if e["result"] == "fail"}
    assert missed and all(miss_rate(t) > before[t] for t in missed), {t: (before[t], miss_rate(t)) for t in missed}
    # The exam counted as study, reason "exam".
    assert [e for e in study_timer.read_entries(course_id=COURSE) if e.get("reason") == "exam"]
    # 5. A submit after the deadline plus the grace is refused (the server's clock, not the page's).
    t0 = datetime.now(timezone.utc) + timedelta(hours=1)
    other = exam.start(COURSE, 4, 1, now=t0)["exam"]
    with pytest.raises(ValueError, match="Time is up"):
        exam.submit(other["exam_id"], {}, now=t0 + timedelta(seconds=60 + exam.GRACE_SECONDS + 1))
    assert exam.read(other["exam_id"], now=t0 + timedelta(minutes=5))["exam"]["status"] == "expired"
    assert not h.app_errors(), h.errors
    assert not h.non_file_requests()


def test_g4_open_answers_are_checked_or_marked_once_the_paper_is_in(open_pack, paper_guide):
    h = open_pack(clock=True)
    page, dlg, exam_id = start_exam(h)
    _, rows = paper(exam_id)
    numeric = next(i for i, r in enumerate(rows) if r["answer"] == "0.333")
    text = next(i for i, r in enumerate(rows) if r["answer"].startswith("When its"))
    nav = dlg.locator('[data-part="exam-nav"] button')
    nav.nth(numeric).click()
    answer(dlg, rows[numeric], "1/3")
    nav.nth(text).click()
    answer(dlg, rows[text], "When the partial sums settle down.")
    # Closing the dialog does not stop the exam: the card offers the way back, answers kept.
    page.keyboard.press("Escape")
    page.locator(DLG).wait_for(state="detached", timeout=5000)
    back = page.locator('#practice-root [data-part="exam-card"]').get_by_role("button", name="Back to the exam")
    back.wait_for(timeout=5000)
    back.click()
    page.locator(DLG).wait_for(timeout=5000)
    nav = dlg.locator('[data-part="exam-nav"] button')
    nav.nth(text).click()
    assert dlg.locator('textarea[data-part="exam-answer"]').input_value() == "When the partial sums settle down."
    # Hand in early: the confirmation names what is still open.
    dlg.locator('[data-part="exam-hand-in"]').click()
    confirm = dlg.locator('[data-part="exam-confirm"]')
    assert "8 unanswered" in confirm.inner_text(), confirm.inner_text()
    confirm.get_by_role("button", name="Hand in now").click()
    dlg.locator('[data-part="exam-result"]').wait_for(timeout=10000)
    assert calls(page, "/submit")[0]["body"]["auto"] is False
    # The typed number is checked with quiz.mjs's parser (1/3 matches 0.333) and marked without asking.
    page.wait_for_function("() => window.__h4.calls.filter(c => c.path.endsWith('/mark')).length >= 1", timeout=8000)
    marks = calls(page, "/mark")
    assert marks[0]["body"] == {"card_id": rows[numeric]["card_id"], "mark": "right", "by": "number"}
    item = dlg.locator(f'[data-part="exam-item"][data-card="{rows[numeric]["card_id"]}"]')
    item.locator('[data-verdict="right"]').wait_for(timeout=5000)
    # The text answer is the learner's to mark against the model answer.
    row = dlg.locator(f'[data-part="exam-item"][data-card="{rows[text]["card_id"]}"]')
    assert row.locator('[data-part="answer"]').count() == 1
    row.get_by_role("button", name="Not yet").click()
    row.locator('[data-verdict="wrong"]').wait_for(timeout=5000)
    result = exam.read(exam_id)["exam"]["result"]
    assert result["score"]["to_mark"] == 0
    last = practice.card_events(COURSE)[-2:]
    assert [(e["card_id"], e["grade"]) for e in last] == [(rows[numeric]["card_id"], 4), (rows[text]["card_id"], 1)]
    assert not h.app_errors(), h.errors
    assert not h.non_file_requests()


def test_g4_the_exam_card_explains_when_there_is_too_little_practice(open_pack, data):
    h = open_pack(clock=True)
    page = h.page
    page.evaluate("window.__h4.mountPractice()")
    card = page.locator('#practice-root [data-part="exam-card"]')
    card.wait_for(timeout=15000)
    card.get_by_role("button", name="Start mock exam").click()
    page.wait_for_function("() => /two topics/.test(document.querySelector('#practice-root .lh-toast')?.textContent || '')",
                           timeout=8000)
    assert page.locator(DLG).count() == 0
    assert not h.app_errors(), h.errors


def test_tutor_exam_handoff_survives_reload_and_observes_a_full_hand_in(open_pack, paper_guide, monkeypatch):
    slot = f'learning-{COURSE}-{SESSION}'
    original = FakeHub.resume

    def resume(hub, course):
        record = original(hub, course)
        record['progress']['sessions'] = [{'id': SESSION, 'slot_key': slot}]
        return record

    monkeypatch.setattr(FakeHub, 'resume', resume)
    offer = tutor_decisions.record_turn(slot, 'apply', 'requested_activity', {
        'action': {'kind': 'start_mock_exam', 'params': {}},
    })['suggestion']
    activity = tutor_decisions.decide(slot, offer['id'], 'accepted', 0)['suggestion']
    reference = {'session_id': SESSION, 'id': activity['id'], 'attempt': activity['attempt']}
    h = open_pack(clock=True)
    page, dlg, exam_id = start_exam(h, handoff=reference)
    assert tutor_decisions.activity_for('exam', exam_id) == {
        'slot_key': slot, 'suggestion_id': reference['id'], 'attempt': reference['attempt'],
    }
    assert tutor_decisions.decide(slot, offer['id'], 'executed', 1)['suggestion']['state'] == 'executed'
    page.reload()
    page.wait_for_function('window.__h4Ready === true')
    page.evaluate('window.__h4.mountPractice()')
    page.get_by_role('button', name='Back to the exam').click()
    dlg = page.locator(DLG)
    assert dlg.get_attribute('data-exam') == exam_id
    assert not calls(page, '/submit')
    _, rows = paper(exam_id)
    nav = dlg.locator('[data-part="exam-nav"] button')
    for index, row in enumerate(rows):
        nav.nth(index).click()
        answer(dlg, row, 'right')
    dlg.locator('[data-part="exam-hand-in"]').click()
    dlg.locator('[data-part="exam-confirm"]').get_by_role("button", name="Hand in now").click()
    dlg.locator('[data-part="exam-result"]').wait_for(timeout=10000)
    assert tutor_decisions.decide(slot, offer['id'], 'executed', 1)['suggestion']['state'] == 'completed'
    assert not h.app_errors()
