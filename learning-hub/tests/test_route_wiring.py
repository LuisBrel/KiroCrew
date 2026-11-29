"""Every new F7 route answers through ``server.dispatch`` (PLAN 5.1 C1, 5.3 F7).

Tutor, practice, content, render and study routes run against a temp app data root;
the protocol-backed ones use the real Learning Protocol adapter on a temp state root
(real file locks on every OS). Content backends are B2's fakes, so
nothing renders for real, downloads or loads a model.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import render_bridge  # noqa: E402
import server  # noqa: E402
import service  # noqa: E402
import study_timer  # noqa: E402
import library  # noqa: E402
from content import api as content_api, config as content_config, fakes, registry, runner  # noqa: E402

COURSE = "math-analysis"
TOPICS = ("section-1.1", "section-1.2")
TURNS = [{"speaker": "A", "text": "Does a_n -> 0 make a series converge?"},
         {"speaker": "B", "text": "No: the harmonic series diverges."}]
STATE_MODULES = ("state_store", "tutor_handoff", "family_courses", "learning_hub_protocol_adapter")


@pytest.fixture
def data(tmp_path, monkeypatch):
    """One temp app data root for the study ledger, tutor store, guides and content."""
    root = tmp_path / "data"
    monkeypatch.setattr(study_timer, "_app_data", lambda: root)
    monkeypatch.setattr(content_config, "app_data", lambda: root)
    for name in content_config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    previous = registry.use(launcher=runner.execute)
    yield root
    registry.restore(previous)


@pytest.fixture
def hub(tmp_path, monkeypatch):
    """The real Learning Protocol adapter on a temp state root, math-analysis initialised."""
    config = tmp_path / "hub-config.json"
    config.write_text(json.dumps({"protocol_root": str(ROOT / "learning-protocol"),
                                  "state_root": str(tmp_path / "state")}), encoding="utf-8")
    before = set(sys.modules)
    real, _ = service.load_hub(config)
    real.initialize(COURSE, "learner-1")
    yield real
    for name in set(sys.modules) - before:
        if name in STATE_MODULES:
            sys.modules.pop(name, None)


def call(hub, method, target, payload=None):
    return server.dispatch(hub, method, target, {} if payload is None else payload)


def publish(data):
    """Publish math-analysis the way C3 will (F5): the learner view of its bundled contract."""
    view, source = render_bridge.guide_view(COURSE, data_root=data)
    assert source == "contract" and view["units"], "the bundled math-analysis contract builds a learner view"
    target = data / "guides" / COURSE / "learner_view.json"
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps(view), encoding="utf-8")
    return view


def missed_twice(hub, topic, session):
    """Two confirmed fails with feedback: a misconception the engine must propose a fix for."""
    for _ in range(2):
        attempt = call(hub, "POST", f"/api/courses/{COURSE}/attempts", {
            "session_id": session, "topic_id": topic, "learner_output": "a_n -> 0, so it converges",
            "result": "fail", "stage": "recall", "support_used": [],
            "feedback": "Mixes up a_n -> 0 with convergence of the series."})
        call(hub, "POST", f"/api/courses/{COURSE}/attempts/{attempt['attempt']['id']}/confirm")


def test_outline_and_study_routes_serve_the_published_guide(data):
    view = render_bridge.augment_course_view(COURSE, publish(data))
    outline = call(None, "GET", f"/api/courses/{COURSE}/outline")
    assert outline["state"] == "ready" and outline["source"] == "published"
    assert [u["id"] for u in outline["units"]] == [u["id"] for u in view["units"]]
    assert outline["sections"] == sum(len(u["sections"]) for u in view["units"])
    # Verify both a Unit 0 section and the first published chapter section render via study route
    first = view["units"][0]["sections"][0]["id"]
    section = call(None, "GET", f"/api/courses/{COURSE}/study/{first}")
    assert section["state"] == "ready", section.get("detail")
    assert section["section"]["id"] == first and "<" in section["html"]
    first_pub = view["units"][1]["sections"][0]["id"]
    section_pub = call(None, "GET", f"/api/courses/{COURSE}/study/{first_pub}")
    assert section_pub["state"] == "ready", section_pub.get("detail")
    assert section_pub["source"] == "published" and section_pub["section"]["id"] == first_pub and "<" in section_pub["html"]


def test_the_outline_falls_back_to_the_contract_or_bundled_foundations(data, monkeypatch):
    import practice
    outline = call(None, "GET", f"/api/courses/{COURSE}/outline")
    assert outline["state"] == "ready" and outline["source"] == "contract" and outline["sections"] > 0
    orig_pkg = practice.package_path
    monkeypatch.setattr(practice, "package_path", lambda cid, root=None: None if cid == "german" else orig_pkg(cid, root))
    foundation = call(None, "GET", "/api/courses/german/outline")
    assert foundation["source"] == "foundations" and foundation["sections"] > 0
    assert [unit["id"] for unit in foundation["units"]] == ["unit-0-foundations"]
    monkeypatch.setattr(render_bridge, "_load_unit0_rich", lambda *args, **kwargs: {})
    missing = call(None, "GET", "/api/courses/german/outline")
    assert missing["state"] == "not-available" and missing["units"] == [] and missing["detail"]
    with pytest.raises(ValueError):
        call(None, "GET", f"/api/courses/{COURSE}/outline?x=1")


def test_the_course_view_carries_the_published_outline(data, hub):
    before = call(hub, "GET", f"/api/courses/{COURSE}")["outline"]
    assert before["state"] == "not-available" and "not published" in before["detail"]
    publish(data)
    after = call(hub, "GET", f"/api/courses/{COURSE}")["outline"]
    assert after["state"] == "ready" and after["source"] == "published" and after["sections"] > 0


def test_render_route_answers_through_dispatch(data):
    out = call(None, "POST", "/api/render", {"text": "**bold** and $x^2$"})
    assert {"html", "engine"} <= set(out) and "bold" in out["html"]


def test_tutor_routes_answer_through_dispatch(data, hub):
    session = call(hub, "POST", f"/api/courses/{COURSE}/resume", {"mode": "practice", "topic_id": TOPICS[0]})
    for topic in TOPICS:
        missed_twice(hub, topic, session["session_id"])
    weak = call(hub, "GET", f"/api/courses/{COURSE}/weak-areas")
    assert [block["course_id"] for block in weak["courses"]] == [COURSE]
    listed = call(hub, "GET", f"/api/tutor/proposals?course_id={COURSE}")
    assert listed["count"] >= 2, listed
    first, second = (p["proposal_id"] for p in listed["proposals"][:2])
    assert call(hub, "POST", f"/api/tutor/proposals/{first}/accept")["status"] == "accepted"
    assert call(hub, "POST", f"/api/tutor/proposals/{second}/dismiss")["status"] == "dismissed"


def test_practice_routes_answer_through_dispatch(data):
    saved = call(None, "POST", f"/api/courses/{COURSE}/practice", {"scope": "unit:u1", "kind": "quiz"})
    assert saved["status"] == "saved" and saved["set"]["count"] > 0
    listed = call(None, "GET", f"/api/courses/{COURSE}/practice?scope=unit:u1")
    assert [s["set_id"] for s in listed["sets"]] == [saved["set"]["set_id"]]
    card = saved["set"]["items"][0]["card_id"]
    reviewed = call(None, "POST", f"/api/practice/cards/{card}/review", {"grade": "good"})
    assert reviewed["status"] == "reviewed" and reviewed["result"] == "pass"


def test_content_routes_answer_through_dispatch(data):
    (data / "content").mkdir(parents=True)
    (data / "content" / "config.json").write_text(
        json.dumps({"podcast": {"voice_a": "Samantha", "voice_b": "Daniel"}}), encoding="utf-8")
    registry.use(fakes.fake_backends("ready"))
    rows = call(None, "GET", "/api/content/backends")["backends"]
    assert [r["backend"] for r in rows] == ["narration", "podcast", "image", "narrated-slides", "variant"]
    script = content_api.save_script(COURSE, "podcast", {"title": "Series", "language": "en", "turns": TURNS})
    job = call(None, "POST", f"/api/courses/{COURSE}/content/jobs",
               {"script_id": script["script_id"], "backend": "podcast"})
    assert job["started"] is True and job["status"] == "completed" and job["review"] == "candidate"
    assert call(None, "GET", f"/api/content/jobs/{job['job_id']}")["job_id"] == job["job_id"]
    listing = call(None, "GET", f"/api/courses/{COURSE}/content")
    assert [j["job_id"] for j in listing["jobs"]] == [job["job_id"]]


def test_library_file_import_answers_through_dispatch_without_a_hub(data, tmp_path, monkeypatch):
    uploads = tmp_path / "crew" / "uploads"
    uploads.mkdir(parents=True)
    monkeypatch.setattr(library, "_data_home", lambda: uploads.parent)
    source = uploads / ("a" * 32 + "_course-notes.pdf")
    source.write_bytes(b"%PDF-1.7\nfixture")

    imported = call(None, "POST", "/api/courses/statistics/library-resources", {
        "upload_path": str(source), "scope": "unit:u1", "title": "Course notes",
    })
    row = imported["resource"]
    assert imported["status"] == "added" and row["title"] == "Course notes"
    listed = call(None, "GET", "/api/courses/statistics/library-resources")
    assert [item["resource_id"] for item in listed["resources"]] == [row["resource_id"]]
    served = call(None, "GET", f"/api/courses/statistics/library-resources/{row['resource_id']}/file")
    try:
        assert served.content_type == "application/pdf" and served.body() == source.read_bytes()
    finally:
        served.close()


def _signed_get(port, path):
    stamp = str(int(time.time()))
    message = f"{stamp}:GET:{path}:{hashlib.sha256(b'').hexdigest()}"
    signature = stamp + ":" + hmac.new(b"fixture", message.encode(), hashlib.sha256).hexdigest()
    return urlopen(Request(f"http://127.0.0.1:{port}{path}", headers={"X-KiroCrew-Proxy": signature}), timeout=10)


def test_hub_free_routes_answer_before_the_protocol_is_configured(data):
    registry.use(fakes.fake_backends("not-installed"))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    worker = threading.Thread(target=httpd.serve_forever, daemon=True)
    worker.start()
    unconfigured = service.ConfigurationError("Learning Protocol is not connected.")
    try:
        with patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": "fixture"}), \
                patch("server.load_hub", side_effect=unconfigured):
            with _signed_get(httpd.server_port, "/api/content/backends") as ok:
                assert ok.status == 200 and len(json.loads(ok.read())["backends"]) == 5
            with _signed_get(httpd.server_port, f"/api/courses/{COURSE}/outline") as ok:
                assert json.loads(ok.read())["state"] == "ready"
            with pytest.raises(HTTPError) as caught:
                _signed_get(httpd.server_port, f"/api/courses/{COURSE}/weak-areas")
            assert caught.value.code == 503 and json.loads(caught.value.read())["configured"] is False
    finally:
        httpd.shutdown()
        httpd.server_close()
        worker.join(timeout=5)
