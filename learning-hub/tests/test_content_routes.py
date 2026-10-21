"""content_routes: the F7 content surface over content.api, strict and course-bound (PLAN 5.1 C1)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import content_routes  # noqa: E402
import server  # noqa: E402
from content import api, config, fakes, jobs, registry, runner  # noqa: E402
from content.base import BACKENDS  # noqa: E402

COURSE = "math-analysis"
TURNS = [{"speaker": "A", "text": "What is a limit?"}, {"speaker": "B", "text": "Where a sequence settles."}]


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_data", lambda: tmp_path / "data")
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    previous = registry.use(launcher=runner.execute)
    yield tmp_path / "data"
    registry.restore(previous)


def ready(data):
    folder = data / "content"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "config.json").write_text(json.dumps({"podcast": {"voice_a": "Samantha", "voice_b": "Daniel"}}),
                                        encoding="utf-8")
    registry.use(fakes.fake_backends("ready"))


def script(course=COURSE):
    return api.save_script(course, "podcast", {"title": "Limits", "language": "en", "turns": TURNS})


def route(method, parts, payload=None, query=""):
    return content_routes.dispatch_content(None, method, parts, payload, query)


@pytest.mark.parametrize("parts,expected", [
    (["content", "backends"], True), (["content", "jobs", "cg-1"], True), (["courses", COURSE, "content"], True),
    (["courses", COURSE, "content", "jobs"], True), (["courses", COURSE], False),
    (["courses", COURSE, "practice"], False), (["render"], False), ([], False)])
def test_handles_only_content_paths(parts, expected):
    assert content_routes.handles(parts) is expected


@pytest.mark.parametrize("state", ["ready", "not-installed", "not-configured", "unsupported-platform", "error"])
def test_backends_route_returns_every_row_in_gui_order(data, state):
    registry.use(fakes.fake_backends(state))
    rows = route("GET", ["content", "backends"])["backends"]
    assert [r["backend"] for r in rows] == list(BACKENDS)
    assert {r["state"] for r in rows if r["backend"] != "variant"} == {state}


def test_a_not_ready_backend_is_an_answer_and_creates_no_job(data):
    registry.use(fakes.fake_backends("not-installed"))
    made = script()
    answer = route("POST", ["courses", COURSE, "content", "jobs"], {"script_id": made["script_id"], "backend": "podcast"})
    assert answer["started"] is False and answer["state"] == "not-installed" and answer["fix"]
    assert route("GET", ["courses", COURSE, "content"])["jobs"] == []
    assert not jobs.index_path().exists() or jobs.index_path().read_text(encoding="utf-8") == ""


def test_a_ready_job_is_served_back_by_its_own_routes(data):
    ready(data)
    job = route("POST", ["courses", COURSE, "content", "jobs"], {"script_id": script()["script_id"], "backend": "podcast"})
    assert job["started"] is True and job["status"] == "completed" and job["course_id"] == COURSE
    assert route("GET", ["content", "jobs", job["job_id"]])["status"] == "completed"
    listing = route("GET", ["courses", COURSE, "content"])
    assert listing["course_id"] == COURSE and [j["job_id"] for j in listing["jobs"]] == [job["job_id"]]
    assert [s["script_id"] for s in listing["scripts"]] and listing["variants"] == []


def test_a_saved_script_is_read_back_with_its_words(data):
    """The studio previews the tutor's words before anything is rendered."""
    made = script()
    row = route("GET", ["courses", COURSE, "content", "scripts", made["script_id"]])
    assert row["script_id"] == made["script_id"] and row["course_id"] == COURSE
    assert row["kind"] == "podcast" and row["title"] == "Limits"
    assert row["scope"] == "course" and row["sha256"] == made["sha256"]
    assert row["payload"]["turns"] == TURNS


def test_a_script_read_is_bound_to_its_own_course(data):
    made = script()
    with pytest.raises(ValueError):
        route("GET", ["courses", "german", "content", "scripts", made["script_id"]])
    with pytest.raises(ValueError):
        route("GET", ["courses", COURSE, "content", "scripts", "cs-" + "0" * 24])
    with pytest.raises(ValueError):
        route("GET", ["courses", COURSE, "content", "scripts", "../../etc/passwd"])


@pytest.mark.parametrize("payload", [
    {"script_id": "cs-" + "0" * 24},                                              # missing backend
    {"script_id": "cs-" + "0" * 24, "backend": "podcast", "course_id": "german"},  # second course
    {"script_id": "cs-" + "0" * 24, "backend": "podcast", "path": "/etc"},          # a path
    {"script_id": 7, "backend": "podcast"},                                         # not text
    ["not", "an", "object"]])
def test_job_requests_take_only_a_script_and_a_backend(data, payload):
    with pytest.raises(ValueError):
        route("POST", ["courses", COURSE, "content", "jobs"], payload)


def test_bad_course_backend_script_and_query_are_refused(data):
    ready(data)
    made = script()
    with pytest.raises(ValueError):
        route("GET", ["courses", "not-a-course", "content"])
    for backend in ("variant", "video", ""):
        with pytest.raises(ValueError):
            route("POST", ["courses", COURSE, "content", "jobs"], {"script_id": made["script_id"], "backend": backend})
    with pytest.raises(ValueError):  # a script of another course is not this course's script
        route("POST", ["courses", "german", "content", "jobs"], {"script_id": made["script_id"], "backend": "podcast"})
    with pytest.raises(ValueError):
        route("GET", ["content", "jobs", "cg-" + "f" * 24])                            # unknown job
    with pytest.raises(ValueError):
        route("GET", ["content", "backends"], query="refresh=1")
    with pytest.raises(ValueError):
        route("GET", ["content", "backends"], {"backend": "image"})


@pytest.mark.parametrize("method,parts", [
    ("POST", ["content", "backends"]), ("GET", ["content"]), ("GET", ["content", "jobs"]),
    ("DELETE", ["content", "jobs", "cg-" + "0" * 24]), ("GET", ["courses", COURSE, "content", "jobs"]),
    ("POST", ["courses", COURSE, "content"]), ("GET", ["courses", COURSE, "content", "jobs", "x"])])
def test_unknown_content_routes_are_404(data, method, parts):
    with pytest.raises(KeyError):
        route(method, parts, {})


def test_server_dispatch_reaches_the_content_routes_without_a_hub(data):
    registry.use(fakes.fake_backends("ready"))
    assert len(server.dispatch(None, "GET", "/api/content/backends", {})["backends"]) == 5
    assert server.needs_hub(["content", "backends"]) is False
    assert server.needs_hub(["courses", COURSE, "content", "jobs"]) is False
    assert server.needs_hub(["courses", COURSE, "weak-areas"]) is True


# ---------------------------------------------------- round 4: files, transcript, review

import hashlib  # noqa: E402
import hmac  # noqa: E402
import os  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
from http.server import ThreadingHTTPServer  # noqa: E402
from unittest.mock import patch  # noqa: E402
from urllib.request import Request, urlopen  # noqa: E402


def podcast_job(data):
    ready(data)
    return route("POST", ["courses", COURSE, "content", "jobs"], {"script_id": script()["script_id"], "backend": "podcast"})


def folder(data, job):
    return data / "content" / COURSE / job["job_id"]


def tamper(job_id, **outputs):
    record = jobs.load(job_id)
    record["outputs"].update(outputs)
    jobs.write_json(jobs.job_dir(record["course_id"], job_id) / "job.json", record)


def get_file(job_id, role):
    reply = route("GET", ["content", "jobs", job_id, "files", role])
    with reply:
        return reply.content_type, reply.name, reply.body()


def test_files_route_serves_each_rendered_output_byte_for_byte(data):
    job = podcast_job(data)
    kind, name, body = get_file(job["job_id"], "audio")
    assert kind == "audio/wav" and name == "podcast.wav"
    assert body == (folder(data, job) / "podcast.wav").read_bytes() and body[:4] == b"RIFF"
    kind, _, body = get_file(job["job_id"], "transcript")
    assert kind.startswith("text/markdown") and body == b"# Fake podcast\n"
    assert get_file(job["job_id"], "cues")[0].startswith("application/json")
    assert get_file(job["job_id"], "receipt")[0].startswith("application/json")


def test_subtitles_are_served_as_webvtt_converted_from_srt(data):
    job = podcast_job(data)
    assert (folder(data, job) / "podcast.srt").read_text(encoding="utf-8").startswith("1\n00:00:00,000 -->")
    kind, name, body = get_file(job["job_id"], "subtitles")
    assert kind == "text/vtt; charset=utf-8" and name == "podcast.vtt"
    assert body.decode("utf-8") == "WEBVTT\n\n1\n00:00:00.000 --> 00:00:00.900\nline 1\n"


def test_srt_to_vtt_escapes_markup_and_passes_vtt_through():
    srt = "\ufeff1\r\n00:01:02,345 --> 00:01:03,000\r\nA <b>bold</b> & claim\r\n"
    assert content_routes.srt_to_vtt(srt) == "WEBVTT\n\n1\n00:01:02.345 --> 00:01:03.000\nA &lt;b&gt;bold&lt;/b&gt; &amp; claim\n"
    assert content_routes.srt_to_vtt("WEBVTT\n\n00:00.000 --> 00:01.000\nhi\n") == "WEBVTT\n\n00:00.000 --> 00:01.000\nhi\n"


@pytest.mark.parametrize("role", ["..", "../../config.json", "secret", "spec", "job", "worker.log", "/etc/passwd",
                                  "C:\\Windows\\win.ini", "AUDIO", ""])
def test_a_role_outside_the_allowlist_is_refused(data, role):
    job = podcast_job(data)
    with pytest.raises(ValueError):
        route("GET", ["content", "jobs", job["job_id"], "files", role])


def test_a_role_the_job_did_not_render_is_404(data):
    job = podcast_job(data)
    for role in ("video", "image", "manifest"):
        with pytest.raises(KeyError):
            route("GET", ["content", "jobs", job["job_id"], "files", role])


@pytest.mark.parametrize("stored", [
    "../../../outside.txt",                                   # relative climb, no job prefix
    f"{COURSE}/{{job}}/../../outside.wav",                     # climb out of the job folder
    f"{COURSE}/{{job}}/..\\..\\outside.wav",                   # Windows separators
    f"{COURSE}/{{job}}/sub/podcast.wav",                       # a sub-folder
    "C:/Windows/win.ini", "/etc/passwd.wav",                   # absolute paths
    f"german/{{job}}/podcast.wav",                             # another course's folder
    f"{COURSE}/{{job}}/podcast.wav:stream",                    # an NTFS alternate data stream
    f"{COURSE}/{{job}}/.hidden.wav",                           # a dot file
    f"{COURSE}/{{job}}/spec.json",                             # a non-output, wrong suffix for audio
])
def test_path_traversal_in_a_stored_output_is_refused(data, stored):
    job = podcast_job(data)
    (data / "content" / "outside.wav").write_bytes(b"RIFF-not-yours")
    tamper(job["job_id"], audio=stored.format(job=job["job_id"]))
    with pytest.raises(ValueError):
        route("GET", ["content", "jobs", job["job_id"], "files", "audio"])


def test_a_symlink_out_of_the_job_folder_is_refused(data, tmp_path):
    job = podcast_job(data)
    target = folder(data, job) / "podcast.wav"
    outside = tmp_path / "outside.wav"
    outside.write_bytes(target.read_bytes())
    target.unlink()
    try:
        os.symlink(outside, target)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"symlinks are not available to this user on this host: {exc}")
    with pytest.raises(ValueError):
        route("GET", ["content", "jobs", job["job_id"], "files", "audio"])


def _junction(link, target):
    """A Windows directory junction (no privilege needed), else a POSIX directory symlink."""
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link, target_is_directory=True)


@pytest.mark.parametrize("where", ["outside", "inside-content-root"])
def test_a_job_folder_redirected_by_a_junction_is_refused(data, tmp_path, where):
    """The decoy is a byte-identical copy (job.json included), so only the folder identity differs."""
    job = podcast_job(data)
    real = folder(data, job)
    decoy = tmp_path / "decoy" if where == "outside" else real.with_name("decoy-copy")
    decoy.mkdir()
    for item in real.iterdir():
        (decoy / item.name).write_bytes(item.read_bytes())
    moved = real.with_name(real.name + "-moved")
    real.rename(moved)
    _junction(real, decoy)
    try:
        with pytest.raises(ValueError):
            route("GET", ["content", "jobs", job["job_id"], "files", "audio"])
    finally:
        os.rmdir(real) if sys.platform == "win32" else real.unlink()
        moved.rename(real)


def test_a_symlinked_output_is_refused_even_where_links_cannot_be_made(data, monkeypatch):
    """The lstat branch, driven on hosts where creating a symlink needs a privilege."""
    import stat as stat_module
    from content import api as content_api
    job = podcast_job(data)
    real_lstat = os.lstat

    def as_link(path, *args, **kwargs):
        found = real_lstat(path, *args, **kwargs)
        if str(path).endswith("podcast.wav"):
            return os.stat_result((stat_module.S_IFLNK | 0o777, *tuple(found)[1:]))
        return found

    monkeypatch.setattr(content_api._os, "lstat", as_link)
    with pytest.raises(ValueError):
        route("GET", ["content", "jobs", job["job_id"], "files", "audio"])


def test_bytes_changed_after_render_are_not_served(data):
    job = podcast_job(data)
    (folder(data, job) / "podcast.wav").write_bytes(b"RIFF-swapped-after-render")
    with pytest.raises(ValueError):
        route("GET", ["content", "jobs", job["job_id"], "files", "audio"])


def test_an_unfinished_job_has_no_files_and_cannot_be_reviewed(data):
    ready(data)
    registry.use(fakes.fake_backends("ready"), launcher=lambda job_id: None)  # the worker never starts
    job = route("POST", ["courses", COURSE, "content", "jobs"], {"script_id": script()["script_id"], "backend": "podcast"})
    assert job["status"] == "queued"
    with pytest.raises(ValueError):
        route("GET", ["content", "jobs", job["job_id"], "files", "audio"])
    with pytest.raises(ValueError):
        route("POST", ["content", "jobs", job["job_id"], "review"], {"decision": "accept"})


def test_the_job_view_carries_its_transcript(data):
    job = podcast_job(data)
    assert job["transcript"] == "# Fake podcast\n" and job["transcript_source"] == "file"
    view = route("GET", ["content", "jobs", job["job_id"]])
    assert view["transcript"] == "# Fake podcast\n" and view["transcript_source"] == "file"
    narration = api.save_script(COURSE, "narration", {"title": "Limits", "language": "en", "scenes": [
        {"id": "s1", "narration": "A limit is where   a sequence settles."}, {"id": "s2", "narration": "Not every one does."}]})
    told = route("POST", ["courses", COURSE, "content", "jobs"], {"script_id": narration["script_id"], "backend": "narration"})
    assert told["transcript_source"] == "script"
    assert told["transcript"] == "Limits\n\nA limit is where a sequence settles.\n\nNot every one does."
    brief = api.save_script(COURSE, "image-brief", {"prompt": "A ladder of partial sums", "alt": "Partial sums"})
    image = route("POST", ["courses", COURSE, "content", "jobs"], {"script_id": brief["script_id"], "backend": "image"})
    assert image["transcript"] is None and image["transcript_source"] is None


def test_review_moves_a_job_out_of_candidate_and_is_recorded(data):
    job = podcast_job(data)
    assert job["review"] == "candidate" and "label" in job
    accepted = route("POST", ["content", "jobs", job["job_id"], "review"], {"decision": "accept"})
    assert accepted["review"] == "reviewed" and accepted["unchanged"] is False and "label" not in accepted
    assert accepted["review_record"]["decision"] == "accept" and accepted["review_record"]["sha256"] == job["sha256"]
    again = route("POST", ["content", "jobs", job["job_id"], "review"], {"decision": "accept"})
    assert again["unchanged"] is True and again["review_record"] == accepted["review_record"]
    rejected = route("POST", ["content", "jobs", job["job_id"], "review"], {"decision": "reject"})
    assert rejected["review"] == "rejected" and rejected["label"] == api.REJECTED_LABEL
    assert route("GET", ["content", "jobs", job["job_id"]])["review"] == "rejected"
    events = [json.loads(line)["event"] for line in jobs.index_path().read_text(encoding="utf-8").splitlines()]
    assert events == ["created", "running", "completed", "reviewed", "rejected"]
    assert [j["review"] for j in route("GET", ["courses", COURSE, "content"])["jobs"]] == ["rejected"]


@pytest.mark.parametrize("payload", [{}, {"decision": "approve"}, {"decision": "reviewed"}, {"decision": True},
                                     {"decision": "accept", "note": "x"}, {"decision": "accept", "course_id": "german"}])
def test_review_takes_only_accept_or_reject(data, payload):
    job = podcast_job(data)
    with pytest.raises(ValueError):
        route("POST", ["content", "jobs", job["job_id"], "review"], payload)
    assert route("GET", ["content", "jobs", job["job_id"]])["review"] == "candidate"


def test_a_review_binds_to_the_rendered_bytes(data):
    job = podcast_job(data)
    (folder(data, job) / "transcript.md").write_text("# Edited after render\n", encoding="utf-8")
    with pytest.raises(ValueError):
        route("POST", ["content", "jobs", job["job_id"], "review"], {"decision": "accept"})
    assert jobs.load(job["job_id"])["review"] == "candidate"


def test_review_is_a_learner_route_never_a_tutor_tool():
    import importlib.util
    spec = importlib.util.spec_from_file_location("course_mcp_review_check", ROOT / "mcp/course.py")
    course = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(course)
    assert not [t["name"] for t in course.TOOLS if "review" in t["name"] or "accept" in t["name"]]


def test_server_streams_vtt_and_refuses_an_encoded_climb_over_signed_http(data):
    job = podcast_job(data)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    worker = threading.Thread(target=httpd.serve_forever, daemon=True)
    worker.start()

    def signed(path):
        stamp = str(int(time.time()))
        message = f"{stamp}:GET:{path}:{hashlib.sha256(b'').hexdigest()}"
        digest = hmac.new(b"fixture", message.encode(), hashlib.sha256).hexdigest()
        return Request(f"http://127.0.0.1:{httpd.server_port}{path}", headers={"X-KiroCrew-Proxy": f"{stamp}:{digest}"})

    from urllib.error import HTTPError
    try:
        with patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": "fixture"}), \
                patch("server.load_hub", side_effect=AssertionError("content files never load the hub")):
            with urlopen(signed(f"/api/content/jobs/{job['job_id']}/files/subtitles"), timeout=10) as ok:
                assert ok.headers["Content-Type"] == "text/vtt; charset=utf-8"
                assert ok.headers["X-Content-Type-Options"] == "nosniff"
                assert ok.read().startswith(b"WEBVTT\n\n")
            with urlopen(signed(f"/api/content/jobs/{job['job_id']}/files/audio"), timeout=10) as ok:
                assert ok.headers["Content-Type"] == "audio/wav"
                assert ok.read() == (folder(data, job) / "podcast.wav").read_bytes()
            with pytest.raises(HTTPError) as caught:
                urlopen(signed(f"/api/content/jobs/{job['job_id']}/files/%2e%2e"), timeout=10)
            assert caught.value.code == 400
    finally:
        httpd.shutdown()
        httpd.server_close()
        worker.join(timeout=5)


# ---------------------------------------------------- round 5: deleting a finished job


def job_events():
    return [json.loads(line)["event"] for line in jobs.index_path().read_text(encoding="utf-8").splitlines()]


def delete_job_route(job, course=COURSE, payload=None, query=""):
    return route("POST", ["courses", course, "content", "jobs", job["job_id"], "delete"], payload, query)


def test_delete_moves_the_whole_job_folder_into_a_recoverable_trash(data):
    job = podcast_job(data)
    live = folder(data, job)
    digests = {name: jobs.sha256(live / name) for name in ("podcast.wav", "receipt.json")}
    receipt = delete_job_route(job, payload={})
    assert receipt["removed"] is True and receipt["recoverable"] is True
    assert receipt["job_id"] == job["job_id"] and receipt["course_id"] == COURSE and receipt["at"]
    trashed = Path(receipt["trashed_to"])
    assert trashed.parent.name.startswith(".trash-") and trashed.parent.parent == live.parent
    assert trashed.name == job["job_id"] and not live.exists()
    # Moved byte for byte: nothing was unlinked, re-encoded or rewritten.
    assert {name: jobs.sha256(trashed / name) for name in digests} == digests
    assert (trashed / "deleted.json").is_file()
    assert receipt["files"] >= 2 and receipt["bytes"] > 0


def test_delete_appends_one_ledger_line_and_never_rewrites_the_others(data):
    job = podcast_job(data)
    before = jobs.index_path().read_text(encoding="utf-8")
    delete_job_route(job, payload={})
    after = jobs.index_path().read_text(encoding="utf-8")
    assert after.startswith(before)                       # append-only: every earlier line is byte-identical
    assert len(after.splitlines()) == len(before.splitlines()) + 1
    assert job_events() == ["created", "running", "completed", "deleted"]
    deleted = jobs.events()[-1]
    assert deleted["event"] == "deleted" and deleted["job_id"] == job["job_id"]
    assert deleted["course_id"] == COURSE and deleted["by"] == "owner" and deleted["trashed_to"]


def test_a_deleted_job_leaves_the_course_listing_and_its_view_refuses(data):
    job = podcast_job(data)
    delete_job_route(job, payload={})
    assert [j["job_id"] for j in route("GET", ["courses", COURSE, "content"])["jobs"]] == []
    assert jobs.list_jobs(COURSE) == []
    with pytest.raises(ValueError) as caught:
        route("GET", ["content", "jobs", job["job_id"]])
    assert "deleted" in str(caught.value).lower()


def test_delete_leaves_the_script_and_the_variants_so_the_job_can_be_made_again(data):
    ready(data)
    made = script()
    job = route("POST", ["courses", COURSE, "content", "jobs"], {"script_id": made["script_id"], "backend": "podcast"})
    kept = api.list_content(COURSE)
    delete_job_route(job, payload={})
    after = api.list_content(COURSE)
    assert after["scripts"] == kept["scripts"] and after["variants"] == kept["variants"] == []
    assert (data / "content" / COURSE / "scripts" / f"{made['script_id']}.json").is_file()
    again = route("POST", ["courses", COURSE, "content", "jobs"], {"script_id": made["script_id"], "backend": "podcast"})
    assert again["started"] is True and again["status"] == "completed"
    assert [j["job_id"] for j in route("GET", ["courses", COURSE, "content"])["jobs"]] == [again["job_id"]]


def test_a_second_delete_of_the_same_job_is_honestly_not_found(data):
    job = podcast_job(data)
    delete_job_route(job, payload={})
    with pytest.raises(KeyError):
        delete_job_route(job, payload={})
    assert job_events()[-1] == "deleted"                  # the second attempt appended nothing


def test_a_job_is_deleted_only_through_its_own_course(data):
    job = podcast_job(data)
    with pytest.raises(KeyError):
        delete_job_route(job, course="german", payload={})   # another course never reaches the folder
    assert folder(data, job).is_dir() and job_events()[-1] == "completed"


@pytest.mark.parametrize("payload", [
    {"job_id": "cg-" + "0" * 24}, {"force": True}, {"course_id": "german"}, {"path": "/etc"},
    {"trashed_to": "/tmp/x"}, ["not", "an", "object"], "delete"])
def test_delete_takes_only_an_empty_body(data, payload):
    job = podcast_job(data)
    with pytest.raises(ValueError):
        delete_job_route(job, payload=payload)
    assert folder(data, job).is_dir() and job_events()[-1] == "completed"


def test_delete_refuses_a_query_string(data):
    job = podcast_job(data)
    with pytest.raises(ValueError):
        delete_job_route(job, payload={}, query="force=1")
    assert folder(data, job).is_dir()


def test_a_queued_job_cannot_be_deleted_and_its_folder_stays(data):
    ready(data)
    registry.use(fakes.fake_backends("ready"), launcher=lambda job_id: None)  # the worker never starts
    job = route("POST", ["courses", COURSE, "content", "jobs"], {"script_id": script()["script_id"], "backend": "podcast"})
    assert job["status"] == "queued"
    with pytest.raises(ValueError):
        delete_job_route(job, payload={})
    assert folder(data, job).is_dir() and job_events() == ["created"]
    # The STORED status decides: an overdue queued job reads as failed through view,
    # but a live worker would recreate job.json after the move, so it is still refused.
    stale = jobs.create(COURSE, "podcast", {"kind": "podcast"}, deadline_seconds=-1)
    assert jobs.view(stale)["status"] == "failed" and jobs.load(stale["job_id"])["status"] == "queued"
    with pytest.raises(ValueError):
        delete_job_route(stale, payload={})
    assert jobs.job_dir(COURSE, stale["job_id"]).is_dir()


@pytest.mark.parametrize("where", ["outside", "inside-content-root"])
def test_delete_refuses_a_link_in_place_of_the_job_folder(data, tmp_path, where):
    """A redirected job folder is refused rather than followed, exactly like media.delete_media."""
    job = podcast_job(data)
    live = folder(data, job)
    decoy = tmp_path / "delete-decoy" if where == "outside" else live.with_name("decoy-delete")
    decoy.mkdir()
    for item in live.iterdir():
        (decoy / item.name).write_bytes(item.read_bytes())
    moved = live.with_name(live.name + "-moved")
    live.rename(moved)
    try:
        _junction(live, decoy)
    except (OSError, NotImplementedError) as exc:
        moved.rename(live)
        pytest.skip(f"symlinks are not available to this user on this host: {exc}")
    try:
        with pytest.raises(ValueError) as caught:
            delete_job_route(job, payload={})
        # A link out of the content root escapes it; a link inside the root is refused as a symlink.
        assert "content folder" in str(caught.value) or "symlink" in str(caught.value)
        assert moved.is_dir() and job_events()[-1] == "completed"
    finally:
        os.rmdir(live) if sys.platform == "win32" else live.unlink()
        moved.rename(live)


def test_server_dispatch_reaches_the_delete_route_without_a_hub(data):
    job = podcast_job(data)
    assert server.needs_hub(["courses", COURSE, "content", "jobs", job["job_id"], "delete"]) is False
    receipt = server.dispatch(None, "POST", f"/api/courses/{COURSE}/content/jobs/{job['job_id']}/delete", {})
    assert receipt["removed"] is True and receipt["job_id"] == job["job_id"]
    assert [j["job_id"] for j in route("GET", ["courses", COURSE, "content"])["jobs"]] == []


def test_delete_is_an_owner_route_never_a_tutor_tool():
    import importlib.util
    spec = importlib.util.spec_from_file_location("course_mcp_delete_check", ROOT / "mcp/course.py")
    course = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(course)
    names = [t["name"] for t in course.TOOLS]
    assert not [n for n in names if "delete" in n or "remove" in n]
    # invoke() forwards only a name from TOOLS/OPERATIONS, so a delete name can never reach a provider.
    assert not [key for key in course.OPERATIONS if "delete" in key or "remove" in key]
    with pytest.raises(ValueError):
        course.invoke(None, COURSE, "delete_content", {})
