"""R16 H4 in Chromium: End session in ask and auto mode, the idle trigger on a fake clock,
practising the saved cards, the Practice view listing them, and light/dark screenshots.

The page is tests/ui/harness/h4-pack.html: views/tutor-pack.mjs mounted against the R16
hook contract. Its transport calls a Playwright-exposed Python function that runs the REAL
backend dispatch (server.dispatch -> tutor_routes -> session_pack/practice) in this test
process on a temp app data root: no server, no network.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys

import pytest

LH = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LH / "backend"))
import practice  # noqa: E402
import server  # noqa: E402
import study_timer  # noqa: E402
import tutor_settings  # noqa: E402

PAGE = pathlib.Path(__file__).resolve().parent / "harness" / "h4-pack.html"
COURSE = "math-analysis"
SESSION = "session-h4test"
ROWS = [
    {"role": "user", "content": "Can you explain when an infinite series converges? I mix up the terms and the partial sums."},
    {"role": "assistant", "content": "The **partial sum** is what matters.\n\n- **Telescoping series**: a series whose partial sums "
     "collapse so that only a few terms remain.\n\nThe harmonic series shows that terms tending to zero is not enough."},
    {"role": "user", "content": "So the series converges when the partial sums converge?"},
    {"role": "assistant", "content": "Exactly: when its sequence of partial sums has a finite limit."},
]
TOPICS = [{"id": "section-1.1", "title": "Sequences"}, {"id": "section-1.2", "title": "Series"}]


class FakeHub:
    def resume(self, course):
        attempts = [{"id": "attempt-0001", "session_id": SESSION, "topic_id": "section-1.1", "result": "fail",
                     "support_used": [], "stage": "recall", "confidence": None, "confirmed": True,
                     "feedback": "A sequence must be monotone AND bounded to be sure it converges.",
                     "learner_output": "Every bounded sequence converges.", "created_at": "2026-10-02T09:00:00Z"}]
        return {"course": {"id": course, "topics": TOPICS}, "progress": {"attempts": attempts, "topics": {}},
                "reviews": {"items": []}, "misconceptions": {"items": []}}

    def catalog(self):
        return {"courses": [{"id": COURSE, "topics": TOPICS}]}


@pytest.fixture
def data(monkeypatch, tmp_path):
    root = tmp_path / "data"
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    return root


def backend(method, path, body):
    """The in-process bridge: the app's own dispatch, errors as {__status}."""
    rest = path.split("/apps/learning-hub", 1)[-1]
    try:
        return server.dispatch(FakeHub(), method, rest, body or {})
    except ValueError as exc:
        return {"__status": 400, "error": str(exc)}
    except KeyError:
        return {"__status": 404, "error": "not found"}
    except Exception as exc:  # noqa: BLE001 -- the page sees a 503 like the real handler
        return {"__status": 503, "error": type(exc).__name__}


@pytest.fixture
def open_pack(harness, data):
    def make(theme="light", rows=ROWS, clock=False, **cfg):
        h = harness(viewport=(1280, 900), color_scheme=theme)
        page = h.page
        if clock:
            page.clock.install(time="2026-10-02T10:00:00Z")
        page.expose_function("lhBackend", backend)
        config = {"theme": theme, "rows": rows, "sessionId": SESSION, "courseId": COURSE, **cfg}
        if os.environ.get("H4_PACK_MODULE"):  # the red-before run: the first contract stub
            config["module"] = pathlib.Path(os.environ["H4_PACK_MODULE"]).resolve().as_uri()
        page.add_init_script("window.__h4Config = " + json.dumps(config) + ";")
        page.goto(PAGE.as_uri(), timeout=20000)
        page.wait_for_function("window.__h4Ready === true", timeout=15000)
        page.wait_for_function("window.__h4.calls.some(c => c.path.endsWith('/tutor/settings'))")
        return h
    return make


def calls(page, suffix):
    return page.evaluate("s => window.__h4.calls.filter(c => c.path.endsWith(s))", suffix)


def assert_clean(h):
    assert not h.app_errors(), h.errors
    assert not h.non_file_requests(), h.non_file_requests()


def saved_sets():
    return practice.list_sets(COURSE)["sets"]


def assert_no_form_traps(page):
    """H1's constraint: tests find the tutor's own textarea and submit button in strict mode, so
    nothing H4 renders may add a textarea or a type=submit button; edit fields are type=text."""
    found = page.evaluate("""() => {
      const mine = Array.from(document.querySelectorAll('[data-part="end-session"], .lh-pack-settings, .lh-pack-card, dialog.lh-pack-dialog'));
      const all = sel => mine.flatMap(n => [n, ...n.querySelectorAll('*')]).filter(e => e.matches(sel));
      return {areas: all('textarea').length, submits: all('button[type=submit], input[type=submit]').length,
        nonButtons: all('button').filter(b => b.type !== 'button').length,
        inputs: all('input').map(i => i.type).sort(), roots: mine.length};
    }""")
    assert found["roots"] >= 2 and found["areas"] == 0 and found["submits"] == 0 and found["nonButtons"] == 0, found
    assert set(found["inputs"]) <= {"radio", "checkbox", "text"}, found


def test_end_session_in_ask_mode_previews_removes_saves_and_practises(open_pack):
    h = open_pack()
    page = h.page
    end = page.locator('[data-part="end-session"]')
    end.click()
    dialog = page.locator("dialog.lh-pack-dialog")
    dialog.wait_for()
    # Labelled, modal, and focus starts inside on the title.
    assert dialog.get_attribute("aria-modal") == "true"
    title_id = dialog.get_attribute("aria-labelledby")
    assert page.locator(f"#{title_id}").inner_text() == "Your session pack"
    assert page.locator(f"#{dialog.get_attribute('aria-describedby')}").inner_text().startswith("Flashcards and a short quiz")
    assert page.evaluate("document.activeElement.id") == title_id
    assert_no_form_traps(page)
    cards = dialog.locator('[data-part="pack-cards"] .lh-pack-item')
    questions = dialog.locator('[data-part="pack-questions"] .lh-pack-item')
    n_cards, n_questions = cards.count(), questions.count()
    assert 6 <= n_cards <= 10 and 3 <= n_questions <= 5
    assert dialog.locator('[data-origin="mistake"]').count() >= 1  # this session's wrong attempt
    # Focus trap: Tab and Shift+Tab never leave the dialog.
    for key in ["Tab"] * 40 + ["Shift+Tab"] * 40:
        page.keyboard.press(key)
        assert page.evaluate("!!document.activeElement.closest('dialog.lh-pack-dialog')"), key
    # Escape discards: nothing saved, focus back on End session.
    page.keyboard.press("Escape")
    dialog.wait_for(state="detached")
    assert page.evaluate("document.activeElement.dataset.part") == "end-session"
    assert not calls(page, "/practice/pack/save") and saved_sets() == []

    end.click()
    dialog.wait_for()
    removed = cards.nth(0).locator(".lh-pack-q").inner_text()
    cards.nth(0).locator(".lh-pack-remove").click()
    assert cards.count() == n_cards - 1
    assert page.evaluate("document.activeElement.classList.contains('lh-pack-remove')")
    assert f"{n_cards - 1} flashcards" in dialog.locator('[data-part="pack-summary"]').inner_text()
    dialog.locator('[data-part="pack-save"]').click()
    dialog.wait_for(state="detached")
    card = page.locator('[data-part="pack-card"][data-state="saved"]')
    card.wait_for()
    assert "Saved to your practice deck" in card.inner_text()
    assert_no_form_traps(page)
    sets = {s["kind"]: s for s in saved_sets()}
    assert sets["flashcards"]["count"] == n_cards - 1 and sets["quiz"]["count"] == n_questions
    assert removed not in [i["prompt"] for i in sets["flashcards"]["items"]]
    assert sets["flashcards"]["provenance"]["session_id"] == SESSION and sets["quiz"]["source"] == "tutor"
    # Practise now runs the saved flashcards in the app's own dialog, and the grade is recorded.
    card.locator('[data-part="pack-practise"]').click()
    front = page.locator('[data-part="card-front"]')
    front.wait_for()
    assert front.inner_text().strip() == sets["flashcards"]["items"][0]["prompt"]
    page.get_by_role("button", name="Show answer").click()
    page.locator('[data-part="rate"]').get_by_role("button", name="Good").click()
    page.wait_for_function("window.__h4.calls.some(c => /\\/practice\\/cards\\/c-[0-9a-f]{20}\\/review$/.test(c.path))")
    assert practice.card_events(COURSE)[0]["grade"] == 4
    page.keyboard.press("Escape")
    page.locator('[data-part="card-front"]').wait_for(state="detached")
    # Quiz me on it opens the quiz dialog on the saved questions.
    card.locator('[data-part="pack-quiz"]').click()
    page.locator('[data-part="quiz"]').wait_for()
    assert page.locator('[data-part="quiz-count"]').count() == 1
    assert_clean(h)


def test_end_session_in_auto_mode_saves_at_once_and_the_practice_view_lists_the_sets(open_pack):
    h = open_pack()
    page = h.page
    page.locator('[data-part="pack-mode-auto"]').check()
    page.wait_for_function("window.__h4.calls.some(c => c.method === 'POST' && c.path.endsWith('/tutor/settings'))")
    assert tutor_settings.read()["pack"] == "auto"
    assert calls(page, "/tutor/settings")[-1]["body"] == {"pack": "auto"}
    page.locator('[data-part="end-session"]').click()
    card = page.locator('[data-part="pack-card"][data-state="saved"]')
    card.wait_for()
    assert page.locator("dialog").count() == 0
    sets = saved_sets()
    assert {s["kind"] for s in sets} == {"flashcards", "quiz"}
    assert all(s["provenance"]["kind"] == "session-pack" for s in sets)
    # The Practice view shows them under Your saved sets, as tutor-written sets.
    page.evaluate("window.__h4.mountPractice()")
    listed = page.locator('#practice-root [data-part="sets"] > li')
    listed.first.wait_for()
    assert listed.count() == 2
    text = page.locator('#practice-root [data-part="sets"]').inner_text()
    assert "Tutor session" in text and "written by your tutor" in text
    page.locator('#practice-root [data-part="sets"] > li', has_text="Flashcards").get_by_role("button", name="Review cards").click()
    page.locator('[data-part="card-front"]').wait_for()
    assert_clean(h)


def test_an_empty_conversation_says_there_is_nothing_to_pack_yet(open_pack):
    h = open_pack(rows=[])
    page = h.page
    page.locator('[data-part="end-session"]').click()
    card = page.locator('[data-part="pack-card"][data-state="empty"]')
    card.wait_for()
    assert "Nothing to pack yet" in card.inner_text()
    assert "Ask the tutor about this section first" in card.inner_text()
    assert page.locator("dialog").count() == 0 and not calls(page, "/practice/pack/save")
    assert_clean(h)


def test_end_session_waits_while_the_tutor_is_answering(open_pack):
    h = open_pack()
    page = h.page
    end = page.locator('[data-part="end-session"]')
    page.evaluate("window.__h4.startTurn()")
    page.wait_for_function("document.querySelector('[data-part=\"end-session\"]').disabled === true", timeout=5000)
    assert "Wait for the tutor" in end.get_attribute("title")
    page.evaluate("window.__h4.finishTurn('Here is more about series.')")
    page.wait_for_function("document.querySelector('[data-part=\"end-session\"]').disabled === false", timeout=5000)
    assert not calls(page, "/practice/pack")
    assert_clean(h)


def test_the_idle_trigger_waits_for_quiet_never_fires_mid_turn_and_fires_once(open_pack, data):
    tutor_settings.update({"pack_on_idle": True, "idle_minutes": 5})
    h = open_pack(clock=True)
    page = h.page
    packs = lambda: [c for c in calls(page, "/practice/pack") if c["method"] == "POST"]  # noqa: E731
    page.clock.run_for("04:00")
    assert not packs()
    # The learner asks something at minute 4: the tutor is mid-turn through minute 10.
    page.evaluate("window.__h4.startTurn('And the ratio test?')")
    page.clock.run_for("06:00")
    assert not packs(), "the idle pack must never fire mid-turn"
    page.evaluate("window.__h4.finishTurn('The ratio test compares neighbouring terms.')")
    page.clock.run_for("04:50")
    assert not packs(), "the quiet period restarts when a reply finishes"
    page.clock.run_for("00:20")
    page.wait_for_function("window.__h4.calls.some(c => c.method === 'POST' && c.path.endsWith('/practice/pack'))")
    card = page.locator('[data-part="pack-card"][data-state="ready"]')
    card.wait_for()
    assert page.locator("dialog").count() == 0, "ask mode never pops a dialog over the learner unasked"
    body = packs()[0]["body"]
    assert body["session_id"] == SESSION and body["turns"][-1]["text"].startswith("The ratio test")
    page.clock.run_for("30:00")
    assert len(packs()) == 1, "at most once per conversation"
    assert page.evaluate("sessionStorage.getItem('learning-hub:pack-fired:v1:math-analysis|session-h4test')") == "1"
    card.locator('[data-part="pack-review"]').click()
    page.locator("dialog.lh-pack-dialog").wait_for()
    assert not calls(page, "/practice/pack/save")
    assert_clean(h)


def test_the_pack_settings_controls_validate_and_save(open_pack):
    h = open_pack()
    page = h.page
    minutes = page.locator('[data-part="pack-idle-minutes"]')
    assert minutes.is_disabled() and minutes.get_attribute("type") == "text"
    assert_no_form_traps(page)
    page.locator('[data-part="pack-idle"]').check()
    page.wait_for_function("window.__h4.calls.filter(c => c.method === 'POST').length === 1")
    assert tutor_settings.read()["pack_on_idle"] is True and minutes.is_enabled()
    minutes.fill("3")
    minutes.dispatch_event("change")
    assert "from 5 to 120" in page.locator('[data-part="pack-settings-note"]').inner_text()
    assert minutes.input_value() == "20"
    minutes.fill("45")
    minutes.dispatch_event("change")
    page.wait_for_function("window.__h4.calls.filter(c => c.method === 'POST').length === 2")
    assert tutor_settings.read()["idle_minutes"] == 45
    assert [c["body"] for c in calls(page, "/tutor/settings") if c["method"] == "POST"] == [{"pack_on_idle": True}, {"idle_minutes": 45}]
    assert tutor_settings.read()["offers"] == "ask", "H4 never writes H3's key"
    assert_clean(h)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_h4_screenshots(open_pack, shots_dir, theme):
    h = open_pack(theme=theme)
    page = h.page
    page.locator('[data-part="end-session"]').click()
    dialog = page.locator("dialog.lh-pack-dialog")
    dialog.wait_for()
    assert dialog.locator(".lh-pack-item").first.is_visible()
    bg = page.evaluate("getComputedStyle(document.querySelector('dialog.lh-pack-dialog')).backgroundColor")
    assert bg == ("rgb(255, 255, 255)" if theme == "light" else "rgb(32, 41, 35)"), bg
    # One scroll: the Save / Discard bar stays in view even when the pack is long.
    box = dialog.locator('[data-part="pack-save"]').bounding_box()
    assert box and box["y"] + box["height"] <= 900, box
    page.screenshot(path=str(shots_dir / f"h4-preview-{theme}.png"))
    dialog.locator('[data-part="pack-save"]').click()
    card = page.locator('[data-part="pack-card"][data-state="saved"]')
    card.wait_for()
    card.scroll_into_view_if_needed()
    page.screenshot(path=str(shots_dir / f"h4-saved-{theme}.png"))
    assert_clean(h)
