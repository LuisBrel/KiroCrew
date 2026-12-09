"""Study links bind the ingested PDF bytes to the verified course and unit."""
import hashlib
import hmac
import json
import shutil
import sys
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / "backend"))
import server
import study_timer
import unit_slides


@pytest.fixture
def ingested(monkeypatch, tmp_path):
    monkeypatch.setattr(study_timer, "_app_data", lambda: tmp_path)
    source = APP / "syntea-research" / "Courses Analysis"
    courses = {
        "cloud-computing": "Cloud Computing",
        "python": "Introduction to Programming with Python",
        "statistics": "Statistics - Probability and Descriptive Statistics",
        "math-analysis": "Mathematics - Analysis",
    }
    root = tmp_path / "tutor" / "exam_prep_materials"
    for course, folder in courses.items():
        decks = source / folder / "materials" / "sessions"
        if course == "math-analysis" and not decks.is_dir():
            continue  # the Math decks are IU files kept out of git; a local harvest brings them back
        shutil.copytree(decks, root / course / "sessions")
    return root


def test_study_units_use_deck_topics_instead_of_session_numbers(ingested):
    expected = {
        "cloud-computing": {f"u{i}": [f"session-{i}", "course-recap"] for i in range(1, 6)},
        "statistics": {"u1": ["session-1"], "u2": ["session-2"], "u3": ["session-3"],
                       "u4": ["session-4", "session-5"], "u5": ["session-6"]},
        "python": {"u2": ["session-1"], "u3": ["session-2", "session-3"], "u4": ["session-2", "session-3"],
                   "u5": ["session-4"], "u6": ["session-2", "session-5"], "u7": ["session-6"],
                   "u11": ["session-6"], "u12": ["session-6"], "u15": ["session-6"]},
        "math-analysis": {f"u{i}": [f"session-{i}", "course-recap", f"q4-2024-session-{i}"] for i in range(1, 6)},
    }
    for course, units in expected.items():
        if not (ingested / course / "sessions").is_dir():
            continue
        for index in range(1, 17):
            unit = f"u{index}"
            result = server.dispatch(None, "GET", f"/api/courses/{course}/exam-prep/unit-slides/{unit}", {})
            assert [row["id"] for row in result["decks"]] == units.get(unit, [])
            assert all(set(row) == {"id", "title", "page"} for row in result["decks"])
    assert unit_slides.list_decks("german", "u1")["decks"] == []
    assert unit_slides.list_decks("statistics", "unit-0-foundations")["decks"] == []


def test_deck_rechecks_file_bytes_and_unit_title(ingested, monkeypatch):
    python_decks = ingested / "python" / "sessions"
    (python_decks / "Session_01_DLBDSIPWP01_Session_1.pdf").unlink()
    assert [row["id"] for row in unit_slides.list_decks("python", "u2")["decks"]] == ["session-1"]
    alternative = python_decks / "Session_01_DLBDSIPWP01.pdf"
    data = alternative.read_bytes()
    alternative.write_bytes(data[:-1] + b"X")
    result = unit_slides.list_decks("python", "u2")
    assert result["decks"] == []
    assert len(result["unavailable"]) == 1
    assert set(result["unavailable"][0]) == {"id", "title"}
    assert result["unavailable"][0]["id"] == "session-1"
    with pytest.raises(KeyError):
        unit_slides.open_deck("python", "u2", "session-1")

    monkeypatch.setattr(unit_slides, "course_outline", lambda course: {"units": [{"id": "u5", "title": "Unrelated unit"}]})
    assert unit_slides.list_decks("python", "u5")["decks"] == []
    with pytest.raises(KeyError):
        unit_slides.open_deck("python", "u5", "session-4")


def test_signed_http_download_is_scoped_and_supports_preview_ranges(ingested, monkeypatch):
    monkeypatch.setenv("KIROCREW_PROXY_SECRET", "slides-fixture")
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    unit = "/api/courses/statistics/exam-prep/unit-slides/u4"
    file = unit + "/session-5"

    def read(path, *, signed=True, headers=None):
        headers = dict(headers or {})
        if signed:
            stamp = str(int(time.time()))
            message = f"{stamp}:GET:{path}:{hashlib.sha256(b'').hexdigest()}".encode()
            headers["X-KiroCrew-Proxy"] = f"{stamp}:{hmac.new(b'slides-fixture', message, hashlib.sha256).hexdigest()}"
        return urlopen(Request(f"http://127.0.0.1:{httpd.server_port}{path}", headers=headers), timeout=10)

    try:
        with pytest.raises(HTTPError) as denied:
            read(file, signed=False)
        assert denied.value.code == 401
        with read(unit) as reply:
            props = json.load(reply)
            assert props["decks"][1] == {"id": "session-5", "title": "Central moments and moment-generating functions", "page": 3}
        with read(file, headers={"Range": "bytes=0-15"}) as reply:
            source = ingested / "statistics" / "sessions" / "Session_05_DLBDSSPDS01-01.pdf"
            assert reply.status == 206
            assert reply.headers["Content-Type"] == "application/pdf"
            assert reply.headers["Cache-Control"] == "no-store"
            assert reply.read() == source.read_bytes()[:16]
        for path in (file.replace("/u4/", "/u5/"), file.replace("/statistics/", "/cloud-computing/"),
                     unit + "/%2e%2e", unit + "/etc%2Fpasswd"):
            with pytest.raises(HTTPError) as missing:
                read(path)
            assert missing.value.code == 404
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)
