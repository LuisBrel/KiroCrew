"""R16 H2: the tutor chat's Create button, backend side (create_resources + content_routes).

Offline. Every content backend is a fake from ``content.fakes`` or the real one probed
on this host with every subprocess forbidden; the app data root is a temp dir; the
study guide is the bundled math-analysis package, read only.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import content_routes  # noqa: E402
import create_resources as cr  # noqa: E402
import practice  # noqa: E402
import server  # noqa: E402
import study_timer  # noqa: E402
from content import api, config, fakes, jobs, registry, runner, scripts  # noqa: E402

COURSE = "math-analysis"
SLOT = "learning-math-analysis-tutor-1"
OTHER_SLOT = "learning-math-analysis-tutor-2"
MODEL_ID = "PrunaAI/Qwen-Image-fake-test-id"
TURNS = [{"speaker": "A", "text": "What is a limit?"}, {"speaker": "B", "text": "Where a sequence settles."}]
VISUAL = {"kind": "flow", "title": "From sequence to limit", "alt_text": "Three steps from terms to a limit.",
          "nodes": [{"label": "Terms", "detail": "a_n"}, {"label": "Tail", "detail": "n large"},
                    {"label": "Limit", "detail": "L"}]}


@pytest.fixture
def data(tmp_path, monkeypatch):
    root = tmp_path / "data"
    monkeypatch.setattr(config, "app_data", lambda: root)
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    folder = root / "content"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "config.json").write_text(json.dumps({
        "podcast": {"voice_a": "Samantha", "voice_b": "Daniel"},
        "image": {"model_id": MODEL_ID}}), encoding="utf-8")
    previous = registry.use(fakes.fake_backends("ready"), launcher=runner.execute)
    yield root
    registry.restore(previous)


def route(method, parts, payload=None, query=""):
    return content_routes.dispatch_content(None, method, parts, payload, query)


def make(kind, topic="Limits of sequences", prompt=None, slot=SLOT, **extra):
    body = {"slot": slot, "kind": kind, "topic": topic, **extra}
    if prompt is not None:
        body["prompt"] = prompt
    return route("POST", ["courses", COURSE, "content", "create"], body)


def listed(slot=SLOT):
    return route("GET", ["courses", COURSE, "content", "creations", slot])["items"]


LOCAL_MODEL = "localmlx/inkling-2-mini-oq4e-mtp"
LOCAL_ID = "fcba9876543210abcdef0000"


def focused_local(kind, slot=SLOT, **opts):
    return cr.create(COURSE, {"slot": slot, "kind": kind, "topic": "Limits of sequences",
                              "scope": "section:s-1-1", "prompt": "Focus on monotonicity", **opts},
                     local_model=LOCAL_MODEL, local_request_id=LOCAL_ID)


def test_local_deck_claims_its_exact_saved_set_and_is_idempotent(data):
    from backend import local_decks

    def quiz(question):
        return {"prompt": question, "answer": "For n ≥ 1, the term shrinks as the denominator grows.",
                "choices": ["Decreasing", "Increasing", "Alternating", "Constant"], "correct": 0}

    view = focused_local("quiz")
    key = view["creation_id"]
    assert view["state"] == "queued" and view["request_text"] is None
    other = practice.save_set(COURSE, "section:s-1-1", "quiz", [{"prompt": "An unrelated question?",
                             "answer": "No matches."}], source="tutor")["set"]["set_id"]
    assert listed()[0]["set_id"] is None
    assert focused_local("quiz")["creation_id"] == key
    with pytest.raises(ValueError, match="already used"):
        focused_local("quiz", prompt="Different focus")
    with pytest.raises(KeyError):
        cr.begin_local_deck(COURSE, OTHER_SLOT, key, LOCAL_MODEL)
    assert cr.begin_local_deck(COURSE, SLOT, key, LOCAL_MODEL)["state"] == "running"
    assert cr.begin_local_deck(COURSE, SLOT, key, LOCAL_MODEL) is None
    items = local_decks._parse(json.dumps({"items": [quiz("Which pattern describes 1/n?")]}), "quiz", 1, set())
    cr.finish_local_deck(COURSE, SLOT, key, items=items)
    chosen = listed()[0]
    assert chosen["state"] == "done" and chosen["set_id"] != other
    assert focused_local("quiz")["set_id"] == chosen["set_id"]
    saved = next(item for item in practice.list_sets(COURSE)["sets"] if item["set_id"] == chosen["set_id"])
    assert saved["scope"] == "section:s-1-1" and saved["items"][0]["assessment"]["correct"] == 0
    assert listed(OTHER_SLOT) == []


def test_interrupted_local_deck_save_recovers_the_same_card(data, monkeypatch):
    view = focused_local("flashcards")
    key = view["creation_id"]
    cr.begin_local_deck(COURSE, SLOT, key, LOCAL_MODEL)
    items = [{"prompt": "What boundedness supports monotone convergence?",
              "answer": "An increasing sequence needs an upper bound; a decreasing sequence needs a lower bound."}]
    save = practice.save_set

    def interrupt(*args, **kwargs):
        save(*args, **kwargs)
        raise OSError("Interrupted after practice save")

    with monkeypatch.context() as patches:
        patches.setattr(practice, "save_set", interrupt)
        with pytest.raises(OSError):
            cr.finish_local_deck(COURSE, SLOT, key, items=items)
    assert listed()[0]["state"] == "done"
    assert len(practice.list_sets(COURSE)["sets"]) == 1
    assert focused_local("flashcards")["set_id"] == listed()[0]["set_id"]


def test_local_deck_rejects_untrusted_ids_or_unusable_items(data):
    from backend import local_decks
    from backend.local_tutor import LocalTutorError

    with pytest.raises(LocalTutorError, match="unsupported"):
        local_decks._parse('{"items":[{"prompt":"What?","answer":"Details","artifact_id":"foreign"}]}',
                           "flashcards", 1, set())
    view = focused_local("flashcards")
    key = view["creation_id"]
    cr.begin_local_deck(COURSE, SLOT, key, LOCAL_MODEL)
    cr.finish_local_deck(COURSE, SLOT, key, items=[{"prompt": "What?", "answer": "Find it in the library"}])
    assert listed()[0]["state"] == "failed" and listed()[0]["set_id"] is None
    assert practice.list_sets(COURSE)["sets"] == []


def tutor_saves(kind):
    """What the tutor's save_content_script tool stores (mcp/course.py -> content.api.save_script)."""
    payload = {"narration": {"title": "Limits", "language": "en",
                             "scenes": [{"id": "s1", "narration": "A limit is where a sequence settles."}]},
               "podcast": {"title": "Limits", "language": "en", "names": {"A": "Ada", "B": "Ben"}, "turns": TURNS},
               "slides": {"title": "Limits", "language": "en",
                          "slides": [{"id": "s1", "narration": "Terms come closer.", "image": {"color": "#1f2937"}}]}}
    return api.save_script(COURSE, kind, payload[kind])


# ------------------------------------------------------------------ image

def test_image_runs_through_b2_with_the_configured_model_id_and_reads_done(data):
    view = make("image", prompt="show the epsilon band")
    assert view["state"] == "done" and view["kind"] == "image" and view["backend"] == "image"
    assert view["roles"] == ["image", "prompt", "receipt"]
    assert view["alt"] == "Explainer picture about Limits of sequences" and view["caption"] == "show the epsilon band"
    job = jobs.load(view["job_id"])
    spec = jobs.read_spec(job)
    assert spec["model_id"] == MODEL_ID and spec["model_id_verified"] is False and spec["engine"] == "qwen-image"
    assert "Limits of sequences" in spec["prompt"] and "epsilon band" in spec["prompt"]
    saved = scripts.list_scripts(COURSE)
    assert [s["kind"] for s in saved] == ["image-brief"] and view["request_text"] is None


def test_image_failure_is_recorded_with_the_reason(data):
    registry.use(dict(fakes.fake_backends("ready"), image=fakes.FakeStatus("image", fail="The worker ran out of memory")))
    view = make("image")
    assert view["state"] == "failed" and "ran out of memory" in view["error"]


@pytest.mark.parametrize("state", ["not-installed", "not-configured", "unsupported-platform", "error"])
@pytest.mark.parametrize("kind", ["image", "narration", "podcast", "video"])
def test_a_backend_that_is_not_ready_reads_unavailable_and_starts_nothing(data, kind, state):
    registry.use(fakes.fake_backends(state))
    view = make(kind)
    assert view["state"] == "unavailable" and view["backend_state"] == state
    assert view["detail"] and view["request_text"] is None and view["job_id"] is None
    assert scripts.list_scripts(COURSE) == [] and jobs.list_jobs(COURSE) == []


def test_on_this_host_the_real_backends_are_probed_and_nothing_is_spawned(data, monkeypatch):
    """The real B2 backends, as on Luis's Windows PC: no model, TTS or ffmpeg is ever run."""
    registry.reset()
    registry.use(launcher=lambda job_id: pytest.fail("no job may start"))

    def forbidden(*args, **kwargs):
        raise AssertionError(f"subprocess called: {args[:1]}")
    monkeypatch.setattr(subprocess, "run", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    for kind in ("image", "narration", "podcast", "video"):
        view = make(kind)
        if view["state"] != "unavailable":  # only a fully set-up Mac gets past the probe
            pytest.skip(f"{kind} is ready on this host ({sys.platform})")
        assert view["backend_state"] in ("not-installed", "not-configured", "unsupported-platform", "error")
    assert jobs.list_jobs(COURSE) == []


# ------------------------------------------------------------------ narration, podcast, video

@pytest.mark.parametrize("kind,script_kind,roles", [
    ("narration", "narration", ["audio", "cues", "receipt", "subtitles"]),
    ("podcast", "podcast", ["audio", "cues", "receipt", "subtitles", "transcript"]),
    ("video", "slides", ["manifest", "receipt", "subtitles", "video"])])
def test_words_come_from_the_tutor_then_b2_renders_them(data, kind, script_kind, roles):
    view = make(kind, prompt="the epsilon definition")
    assert view["state"] == "waiting" and view["waiting_for"] == "script"
    text = view["request_text"]
    assert "save_content_script" in text and f'kind "{script_kind}"' in text and "Limits of sequences" in text
    assert "the epsilon definition" in text and "request_content" in text
    assert listed()[0]["state"] == "waiting"  # nothing saved yet
    tutor_saves(script_kind)
    shown = listed()[0]
    assert shown["state"] == "done" and shown["roles"] == roles and shown["job_id"]
    if kind == "podcast":
        assert shown["speakers"] == ["Ada", "Ben"]
        assert shown["transcript"] == "# Fake podcast\n"  # the fake renders its own transcript.md, which wins
    if kind == "narration":
        assert "where a sequence settles" in shown["transcript"]


def test_a_script_saved_before_the_request_is_not_claimed(data):
    tutor_saves("podcast")
    time.sleep(1.1)  # created_at has one-second resolution
    view = make("podcast")
    assert listed()[0]["state"] == "waiting" and listed()[0]["job_id"] is None and view["job_id"] is None


def test_one_script_is_claimed_by_one_creation_only(data):
    first, second = make("podcast"), make("podcast")
    tutor_saves("podcast")
    rows = {r["creation_id"]: r for r in listed()}
    assert rows[first["creation_id"]]["state"] == "done"
    assert rows[second["creation_id"]]["state"] == "waiting"


def test_a_job_the_tutor_already_started_is_adopted_not_doubled(data):
    registry.use(launcher=lambda job_id: None)  # the worker never starts on its own
    view = make("narration")
    saved = tutor_saves("narration")
    started = api.request(COURSE, saved["script_id"], "narration")  # the tutor's request_content
    shown = listed()[0]
    assert shown["job_id"] == started["job_id"] and len(jobs.list_jobs(COURSE)) == 1
    assert view["creation_id"] == shown["creation_id"]


def test_job_states_move_queued_running_done(data):
    registry.use(launcher=lambda job_id: None)
    make("podcast")
    tutor_saves("podcast")
    first = listed()[0]
    assert first["state"] == "queued"
    job = jobs.load(first["job_id"])
    job["status"] = "running"
    jobs.save(job, "running")
    assert listed()[0]["state"] == "running"
    job["status"] = "queued"
    jobs.save(job, "queued")
    runner.execute(first["job_id"])
    assert listed()[0]["state"] == "done"


def test_a_render_failure_after_the_script_reads_failed(data):
    registry.use(dict(fakes.fake_backends("ready"), podcast=fakes.FakeStatus("podcast", fail="say crashed")))
    make("podcast")
    tutor_saves("podcast")
    shown = listed()[0]
    assert shown["state"] == "failed" and "say crashed" in shown["error"]


def test_a_waiting_creation_fails_plainly_after_the_deadline(data):
    view = make("narration")
    later = time.time() + cr.WAIT_SECONDS + 5
    shown = cr.list_for_slot(COURSE, SLOT, now=later)["items"][0]
    assert shown["creation_id"] == view["creation_id"] and shown["state"] == "failed"
    assert "did not save a script" in shown["error"]


# ------------------------------------------------------------------ diagram

def reply(spec):
    return "Here it is.\n\n```visual\n" + json.dumps(spec) + "\n```\n\nAsk me about any step."


def test_diagram_waits_for_the_tutor_then_a4_draws_its_spec(data):
    view = make("diagram")
    assert view["state"] == "waiting" and view["waiting_for"] == "visual" and "```visual" in view["request_text"]
    done = route("POST", ["courses", COURSE, "content", "creations", view["creation_id"], "visual"],
                 {"slot": SLOT, "text": reply(VISUAL)})
    assert done["state"] == "done" and '<figure class="lh-visual"' in done["html"] and "<svg" in done["html"]
    assert done["title"] == "From sequence to limit" and done["alt"].startswith("Three steps")
    again = listed()[0]
    assert again["state"] == "done" and again["html"] == done["html"]  # persisted, redrawn the same
    with pytest.raises(ValueError):
        route("POST", ["courses", COURSE, "content", "creations", view["creation_id"], "visual"],
              {"slot": SLOT, "text": reply(VISUAL)})


@pytest.mark.parametrize("text,why", [
    ("No diagram here, sorry.", "had no diagram"),
    ("```visual\n{not json}\n```", "had no diagram"),
    ("```visual\n" + json.dumps({"kind": "no-such-kind", "title": "x"}) + "\n```", "could not be drawn")])
def test_a_reply_without_a_drawable_diagram_reads_failed(data, text, why):
    view = make("diagram")
    done = route("POST", ["courses", COURSE, "content", "creations", view["creation_id"], "visual"],
                 {"slot": SLOT, "text": text})
    assert done["state"] == "failed" and why in done["error"]


def test_hostile_text_in_a_diagram_spec_is_escaped_by_a4(data):
    hostile = dict(VISUAL, title='<script>window.__pwned=1</script>',
                   nodes=[{"label": '<img src=x onerror="alert(1)">', "detail": "javascript:alert(1)"}])
    view = make("diagram")
    done = route("POST", ["courses", COURSE, "content", "creations", view["creation_id"], "visual"],
                 {"slot": SLOT, "text": reply(hostile)})
    html = done["html"]
    assert done["state"] == "done" and "<script" not in html.lower() and "<img" not in html.lower()
    assert not re.search(r"<[^>]*\son[a-z]+\s*=", html, re.I)  # escaped text is fine; no handler attribute
    assert "&lt;img src=x onerror=" in html  # shown as the label's text


# ------------------------------------------------------------------ flashcards and quiz

@pytest.mark.parametrize("kind", ["flashcards", "quiz"])
def test_a_deck_is_built_from_the_study_guide_for_the_section(data, kind):
    view = make(kind, topic="1.1 Sequences", section_id="s-1-1")
    assert view["state"] == "done" and view["scope"] == "section:s-1-1" and view["set_id"].startswith("ps-")
    assert view["count"] >= 2 and view["source"] == "guide"
    sets = practice.list_sets(COURSE)["sets"]
    assert [s["set_id"] for s in sets] == [view["set_id"]]


def test_a_deck_with_a_focus_is_written_by_the_tutor(data):
    view = make("quiz", topic="1.1 Sequences", prompt="monotone sequences", section_id="s-1-1")
    assert view["state"] == "waiting" and view["waiting_for"] == "deck"
    assert "save_practice_set" in view["request_text"] and "monotone sequences" in view["request_text"]
    assert 'scope "section:s-1-1"' in view["request_text"]
    saved = practice.save_set(COURSE, "section:s-1-1", "quiz",
                              items=[{"prompt": "Is 1/n monotone?", "answer": "Yes, decreasing."}], source="tutor")
    shown = listed()[0]
    assert shown["state"] == "done" and shown["set_id"] == saved["set"]["set_id"] and shown["count"] == 1


# ------------------------------------------------------------------ persistence

def test_creations_are_kept_per_conversation_and_reread(data):
    a = make("image", slot=SLOT)
    b = make("quiz", topic="1.1 Sequences", section_id="s-1-1", slot=OTHER_SLOT)
    assert [r["creation_id"] for r in listed(SLOT)] == [a["creation_id"]]
    assert [r["creation_id"] for r in listed(OTHER_SLOT)] == [b["creation_id"]]
    stored = cr.store_path(COURSE, SLOT)
    assert stored.parent == data / "content" / COURSE / "creations" and stored.is_file()
    record = json.loads(stored.read_text(encoding="utf-8"))
    assert record["slot"] == SLOT and record["schema"] == cr.SCHEMA and len(record["items"]) == 1
    assert stored.read_bytes().count(b"\r\n") == 0 and not stored.read_bytes().startswith(b"\xef\xbb\xbf")


def test_the_per_conversation_cap_refuses_rather_than_drops(data, monkeypatch):
    monkeypatch.setattr(cr, "MAX_PER_SLOT", 2)
    make("diagram")
    make("diagram")
    with pytest.raises(ValueError, match="already holds 2"):
        make("diagram")
    assert len(listed()) == 2


def test_a_tampered_creations_file_is_refused(data):
    make("diagram")
    path = cr.store_path(COURSE, SLOT)
    record = json.loads(path.read_text(encoding="utf-8"))
    record["slot"] = OTHER_SLOT
    path.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(ValueError):
        listed()


# ------------------------------------------------------------------ validation and bounds

@pytest.mark.parametrize("body,why", [
    ({"slot": SLOT, "kind": "image"}, "Missing field: topic"),
    ({"slot": SLOT, "kind": "gif", "topic": "x"}, "kind must be"),
    ({"slot": SLOT, "kind": "image", "topic": "x", "path": "/etc"}, "Unsupported field"),
    ({"slot": SLOT, "kind": "image", "topic": "x" * 201}, "at most 200"),
    ({"slot": SLOT, "kind": "image", "topic": "x", "prompt": "y" * 501}, "at most 500"),
    ({"slot": SLOT, "kind": "image", "topic": "   "}, "topic is required"),
    ({"slot": SLOT, "kind": "image", "topic": 5}, "topic must be text"),
    ({"slot": SLOT, "kind": "narration", "topic": "[[slnc 500]] x"}, "speech-control"),
    ({"slot": "learning-german-tutor-1", "kind": "image", "topic": "x"}, "cannot hold creations"),
    ({"slot": "../../etc", "kind": "image", "topic": "x"}, "cannot hold creations"),
    ({"slot": SLOT, "kind": "image", "topic": "x", "section_id": "../x"}, "Invalid section id"),
    ([1, 2], "Expected a JSON object")])
def test_bad_create_bodies_are_400(data, body, why):
    with pytest.raises(ValueError, match=why.replace("[", r"\[")):
        route("POST", ["courses", COURSE, "content", "create"], body)
    assert jobs.list_jobs(COURSE) == [] and scripts.list_scripts(COURSE) == []


def test_text_at_the_bounds_is_accepted_and_control_characters_are_flattened(data):
    view = make("diagram", topic="t" * 200, prompt="a\tb\x07c\n" + "p" * 490)
    assert len(view["topic"]) == 200 and view["prompt"].startswith("a b c ")


def test_route_shapes_are_strict(data):
    with pytest.raises(ValueError):
        route("GET", ["courses", COURSE, "content", "creations", SLOT], {"extra": 1})
    with pytest.raises(ValueError):
        route("GET", ["courses", COURSE, "content", "creations", SLOT], None, "slot=x")
    with pytest.raises(ValueError):
        route("GET", ["courses", "no-such-course", "content", "creations", SLOT])
    with pytest.raises(ValueError):
        route("POST", ["courses", COURSE, "content", "creations", "cc-zz", "visual"], {"slot": SLOT, "text": "x"})
    with pytest.raises(KeyError):
        route("POST", ["courses", COURSE, "content", "creations", "cc-" + "0" * 24, "visual"],
              {"slot": SLOT, "text": "x"})
    with pytest.raises(ValueError):
        route("POST", ["courses", COURSE, "content", "creations", "cc-" + "0" * 24, "visual"],
              {"slot": SLOT, "text": "x" * (cr.MAX_REPLY + 1)})
    with pytest.raises(KeyError):
        route("DELETE", ["courses", COURSE, "content", "create"], {})
    assert listed() == []


def test_server_dispatch_reaches_the_creation_routes(data):
    view = server.dispatch(None, "POST", "/api/courses/math-analysis/content/create",
                           {"slot": SLOT, "kind": "diagram", "topic": "Limits"})
    target = "/api/courses/math-analysis/content/creations/" + SLOT.replace(":", "%3A")
    assert server.dispatch(None, "GET", target, None)["items"][0]["creation_id"] == view["creation_id"]
    assert server.needs_hub(["courses", COURSE, "content", "create"]) is False


def test_hostile_topic_and_prompt_stay_plain_text_in_the_view(data):
    topic, prompt = '<img src=x onerror="window.__pwned=1">', "</textarea><script>alert(1)</script>"
    view = make("narration", topic=topic, prompt=prompt)
    assert view["topic"] == topic and view["prompt"] == prompt  # the card writes them with textContent
    assert topic in view["request_text"]  # sent as the learner's own chat text, which is shown as text


# ------------------------------------------------- the pre-generation choices (style, length)


def test_a_narration_brief_states_the_length_the_learner_chose(data):
    row = make("narration", style="analogy", length="short")
    assert row["state"] == "waiting" and row["waiting_for"] == "script"
    brief = row["request_text"]
    assert "Length: 3 to 4 scenes" in brief and "minutes spoken" in brief
    assert "one everyday picture before you name the idea" in brief          # the style's own brief
    assert '"delivery": "warm"' in brief                                     # the heard advice is kept
    stored = listed()[0]
    assert stored["styles"] == ["analogy"] and stored["length"] == "short"


def test_a_podcast_can_choose_the_two_host_style_and_a_length(data):
    row = make("podcast", style="two-hosts", length="long")
    brief = row["request_text"]
    assert "Length: 18 to 20 turns" in brief
    # The chip's own sentence was rewritten on 2026-10-13: it used to ask for a debate, which is what
    # produced "convince me it is not heavy maths". It now asks them to push back on each other about
    # the idea, and only where the course leaves room to.
    assert "Write the two hosts pushing back on each other on purpose" in brief
    assert "never about whether the subject is worth learning" in brief


def test_the_two_host_style_is_never_kept_for_a_single_voice(data):
    row = make("narration", style="two-hosts", length="medium")
    assert row["styles"] == [], "a two-host style must not be stored for a single voice"
    assert "Write two hosts" not in row["request_text"]
    assert "Length: 5 to 6 scenes" in row["request_text"]     # the length still applies


def test_an_unknown_style_or_length_is_refused_before_anything_is_asked(data):
    with pytest.raises(ValueError, match="styles must be one of"):
        make("narration", style="learning-styles")
    with pytest.raises(ValueError, match="styles must be one of"):
        make("narration", styles=["learning-styles"])
    with pytest.raises(ValueError, match="must not repeat"):
        make("narration", styles=["analogy", "analogy"])
    with pytest.raises(ValueError, match="at most 3 styles"):
        make("narration", styles=["analogy", "simpler", "story", "natural"])
    with pytest.raises(ValueError, match="length must be one of"):
        make("narration", length="enormous")
    with pytest.raises(ValueError, match="Unsupported field"):
        make("narration", tempo="fast")
    assert listed() == []


def test_the_focus_line_and_the_choices_travel_together(data):
    row = make("narration", prompt="the intuition, not the proof", style="misconception", length="long")
    brief = row["request_text"]
    assert "focusing on the intuition, not the proof" in brief
    assert "Begin with the wrong idea a beginner usually holds" in brief
    assert "Length: 7 to 8 scenes" in brief
    # Nothing else about the request changed: the save instruction and the maker claim are intact.
    assert 'save_content_script (kind "narration", language "en")' in brief
    assert "Learning Hub makes it as soon as you save it" in brief


def test_several_styles_travel_in_one_brief_in_the_tables_own_order(data):
    """Several methods can be combined; the brief writes them in the table's order, so the same set
    of chips always produces the same words however they were clicked."""
    # Two styles that are NOT always-on, so the plural label is testing the learner's own set.
    row = make("narration", styles=["misconception", "simpler"], length="medium")
    brief = row["request_text"]
    assert "Styles: " in brief
    simpler = brief.index("Say it in the simplest words")
    mistake = brief.index("Begin with the wrong idea")
    assert simpler < mistake, "the table's order decides, not the click order"
    # ...and the RECORD is normalised to that same order, so a re-read of the card can never produce
    # a different sentence than the one the tutor was actually sent.
    assert row["styles"] == ["simpler", "misconception"]
    # and the single-style label stays singular
    single = make("narration", styles=["simpler"], slot=OTHER_SLOT)
    assert "Style: " in single["request_text"] and "Styles: " not in single["request_text"]


def test_an_always_on_method_is_stated_once_even_when_it_is_chosen(data):
    """Three methods travel in every brief without being chosen (content/styles.py ALWAYS_ON), and two
    of them used to be written out again inside the narration sentence -- which is how a learner could
    tick "With an analogy" and be told the same thing twice. Choosing one now adds nothing: the brief
    says it once, in the always-on block, and the learner's own block carries only what is left."""
    row = make("narration", styles=["analogy", "simpler"], length="medium")
    brief = row["request_text"]
    assert brief.count("Open each segment with one everyday picture") == 1, brief
    assert brief.count("Say plainly which one or two things matter most") == 1, brief
    assert "Style: " in brief and "Styles: " not in brief, brief   # analogy was already the baseline


def test_a_look_choice_is_stored_and_reaches_the_saved_picture(data):
    """The image maker is the one kind the app makes itself, so its look has to land in the script."""
    row = make("image", image_style="labeled-figure")
    assert row["image_style"] == "labeled-figure" and row["state"] in ("queued", "done"), row
    saved = scripts.list_scripts(COURSE)
    brief = [s for s in saved if s["kind"] == "image-brief"][-1]
    record = scripts.load(COURSE, brief["script_id"])["payload"]
    assert "plain filled dot" in record["prompt"]
    assert "no glyphs or symbols" in record["prompt"]
    assert record["size"] == 1328 and "handwriting" in record["negative_prompt"]


def test_the_other_kinds_ignore_a_look_they_cannot_use(data):
    row = make("narration", image_style="labeled-figure")
    assert row["image_style"] == "", "a narration has no look to choose"
    assert "pointer lines" not in row["request_text"]


def test_a_deck_size_reaches_the_brief(data):
    """A deck's size is the one preset these kinds have; the diagram's shape is covered where the
    diagram brief itself is built (tests/test_content_generators.py), because a diagram waits for the
    guide's SVG engine rather than for a script."""
    # With no focus the deck is built from the guide and no tutor is asked, so the preset only has a
    # brief to shape when the learner asks for something specific.
    deck = make("quiz", prompt="the edge cases", deck_size="deep")
    assert "20 questions with model answers and four choices each" in deck["request_text"]
    assert deck["deck_size"] == "deep"
    from_guide = make("quiz", slot=OTHER_SLOT, deck_size="deep")
    assert from_guide["source"] == "guide", "a deck with no focus is still made from the guide"


def test_an_unknown_preset_is_refused_before_anything_is_asked(data):
    for field, value, table in (("image_style", "nope", "image_style"), ("deck_size", "huge", "deck_size"),
                                ("diagram_kind", "spiral", "diagram_kind")):
        with pytest.raises(ValueError, match=f"{field} must be one of"):
            make("image" if field == "image_style" else "quiz", **{field: value})
    assert listed() == []


# ---------------------------------------------------------------- which part of the course

def test_a_creation_records_which_part_of_the_course_it_is_about(data):
    """The learner picks a part of the course in practice.py's own scope vocabulary; the record keeps
    the id AND the words, and the tutor's brief names that part rather than a bare id it would have
    to look up. The Library groups by the same two fields."""
    made = make("podcast", scope="unit:u1")
    assert made["scope"] == "unit:u1"
    assert "Sequences and Series" in made["scope_label"], made["scope_label"]
    assert f'from {made["scope_label"]}' in made["request_text"], made["request_text"]


def test_a_section_scope_names_its_unit_as_well(data):
    """A section id alone means nothing to a tutor reading its own brief, so the label carries the
    section's title and the unit it sits in, both taken from the guide's own outline."""
    made = make("narration", scope="section:s-1-2")
    assert made["scope"] == "section:s-1-2"
    assert "Series: Definition and Convergence" in made["scope_label"], made["scope_label"]
    assert "Sequences and Series" in made["scope_label"], made["scope_label"]
    assert made["scope_label"] in made["request_text"]


def test_the_whole_course_is_the_default_and_is_left_out_of_the_brief(data):
    """Nothing chosen means the whole course -- and the sentence does not say so, because naming the
    part is only worth the words when it narrows anything."""
    made = make("narration")
    assert made["scope"] == "course"
    assert made["scope_label"] == "the whole course"
    assert "the whole course" not in made["request_text"], made["request_text"]


def test_a_part_of_the_course_that_does_not_exist_is_refused(data):
    """'unit:u9' is well formed and absent from this course's guide: refused with words a learner can
    act on, rather than sent to the tutor as a part of the course that is not there. A refused
    creation leaves nothing behind."""
    with pytest.raises(ValueError, match="no unit 'u9'"):
        make("narration", scope="unit:u9")
    with pytest.raises(ValueError, match="no section 's-9-9'"):
        make("podcast", scope="section:s-9-9")
    with pytest.raises(ValueError, match="Choose a course, unit or section practice scope"):
        make("narration", scope="everything")
    assert listed() == []


def test_a_deck_still_names_the_scope_the_tutor_must_save_it_under(data):
    """A deck is saved under a practice scope, so the brief must carry the raw id there -- the words
    the learner chose are for reading, the id is what the tool is called with."""
    deck = make("quiz", prompt="the edge cases", scope="section:s-1-2")
    assert 'save_practice_set (kind "quiz" (scope "section:s-1-2"))' in deck["request_text"], \
        deck["request_text"]
    assert deck["scope"] == "section:s-1-2"


def test_the_briefs_carry_the_rules_that_answer_the_owners_complaints(data):
    """The rules live in one place (content/styles.KIND_RULES) and must actually reach the tutor: a
    rule that stays in the table changes nothing about what gets written."""
    podcast = make("podcast", slot=SLOT)["request_text"]
    assert "Learner Stand-In" in podcast and 'Never: "convince me"' in podcast
    assert "wrong model" in podcast and "counterexample" in podcast
    narration = make("narration", slot=OTHER_SLOT)["request_text"]
    assert "Ground every sentence in my course sources" in narration
    assert "never invent" in narration and "you have no internet" in narration


def test_a_kind_without_its_own_rules_is_asked_exactly_as_before(data):
    """A slide script and a diagram get no source-map or two-host rules: their sentences are what they
    always were, plus the part of the course when the learner chose one."""
    slides = make("video", slot=SLOT)["request_text"]
    assert "Learner Stand-In" not in slides and "Source Map" not in slides
    assert "one idea per slide" in slides
    picture = make("diagram", slot=OTHER_SLOT)["request_text"]
    assert "Learner Stand-In" not in picture and "never invent" not in picture
    assert "as one diagram" in picture


def test_the_chosen_part_of_the_course_travels_with_the_job(data):
    """The Library groups finished audio by the part it came from, and the creation that asked is
    gone by then -- so the choice has to ride on the JOB. It does not go on the tutor's script: that
    artifact has its own recorded digest, and the part chosen is the app's request, not the tutor's
    content."""
    made = make("narration", slot=SLOT, scope="section:s-1-2")
    assert made["scope"] == "section:s-1-2"
    tutor_saves("narration")                      # the tutor writes the script the creation waits for
    listed_here = listed()
    assert listed_here[0]["state"] in ("done", "running", "queued"), listed_here[0]
    jobs_here = route("GET", ["courses", COURSE, "content"])["jobs"]
    assert jobs_here, "the script must have started a job"
    assert jobs_here[0]["scope"] == "section:s-1-2", jobs_here[0]
    # and the script the tutor wrote keeps exactly the digest it was saved with
    script = jobs_here[0]["script_id"]
    saved = scripts.load(COURSE, script)
    assert saved["payload"].get("scope") in (None, "course"), \
        "the tutor's own script must not be rewritten by the app"
    assert saved["sha256"] == scripts.summary(saved)["sha256"]


def test_a_job_with_no_part_of_its_own_reads_as_the_whole_course(data):
    """Older jobs and jobs started without a choice stay whole-course, never an error."""
    make("narration", slot=OTHER_SLOT)             # no scope chosen
    tutor_saves("narration")
    listed(OTHER_SLOT)                             # the creation claims the script and starts the job
    stored = route("GET", ["courses", COURSE, "content"])["jobs"][0]
    assert stored["scope"] == "course", stored


def test_a_silent_deck_asks_for_slide_text_not_a_voice_over(data):
    """A silent deck has no voice at all, so the tutor must be asked for words to READ on the slide.
    Asking for a "narrated slides" script invites "listen for" and "as I said" into a deck nobody
    speaks, which is exactly the sort of thing this release is about not doing."""
    silent = make("video", slot=SLOT, silent=True)
    assert silent["silent"] is True
    assert "write a slide script" in silent["request_text"]
    assert "written to be READ on the slide rather than spoken aloud" in silent["request_text"]
    narrated = make("video", slot=OTHER_SLOT)
    assert narrated["silent"] is None
    assert "write a narrated-slides script" in narrated["request_text"]


def test_silent_belongs_to_the_video_kind_alone(data):
    """A silent picture or a silent quiz is not a thing: refused in words, and nothing is left behind."""
    with pytest.raises(ValueError, match="Only a video can be made without narration"):
        make("quiz", slot=SLOT, silent=True)
    with pytest.raises(ValueError, match="Only a video can be made without narration"):
        make("flashcards", slot=SLOT, silent=False)
    # and a value that is not a boolean at all is refused before the kind is even considered
    with pytest.raises(ValueError, match="silent must be true or false"):
        make("video", slot=SLOT, silent="yes")
    assert listed() == []
