"""Content core: the frozen contract, fakes for every state, jobs, runner, F6 api, conductor wiring.

Offline. Fakes are injected through ``registry.use``; the app data folder is a
temp folder; no engine, model or network is touched.
"""
from __future__ import annotations

import importlib.util
import json
import os
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from content import api, base, config, fakes, jobs, lp, registry, runner  # noqa: E402

TURNS = [{"speaker": "A", "text": "What is a derivative?"}, {"speaker": "B", "text": "A rate of change."}]


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_data", lambda: tmp_path / "data")
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    previous = registry.use(launcher=runner.execute)
    yield tmp_path / "data"
    registry.restore(previous)


def configure(data, **sections):
    path = data / "content" / "config.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sections), encoding="utf-8")


def podcast_script(course="math-analysis"):
    return api.save_script(course, "podcast", {"title": "Derivatives", "language": "en", "turns": TURNS})


def ready_podcast(data):
    """A ready pipeline on the shipped fallback engine, whose voices these job tests can name."""
    configure(data, podcast={"voice_a": "Samantha", "voice_b": "Daniel"})
    registry.use(fakes.fake_backends("ready"))


def test_states_backends_and_status_shape_are_the_frozen_contract():
    assert base.STATES == ("ready", "not-installed", "not-configured", "unsupported-platform", "error")
    assert base.BACKENDS == ("narration", "podcast", "image", "narrated-slides", "variant")
    row = base.make_status("image", "qwen-image", "not-configured", "unset", "set it")
    assert set(row) == {"backend", "engine", "state", "detail", "fix", "model_id", "checked_at"}
    assert row["checked_at"].endswith("Z")
    with pytest.raises(ValueError):
        base.make_status("image", "x", "broken", "no")


@pytest.mark.parametrize("state", base.STATES)
def test_fakes_drive_every_gui_state(data, state):
    registry.use(fakes.fake_backends(state))
    rows = api.list_backends()
    assert [r["backend"] for r in rows] == list(base.BACKENDS)
    for row in rows:
        expected = "ready" if row["backend"] == "variant" else state
        assert row["state"] == expected
        assert (row["fix"] is None) == (expected == "ready")


def test_real_list_backends_is_a_pure_probe_and_writes_nothing(data, monkeypatch):
    def refuse(*_a, **_k):
        raise AssertionError("status() must not start a process or open a socket")
    for target, name in ((subprocess, "run"), (subprocess, "Popen"), (socket, "create_connection"),
                         (socket, "socket")):
        monkeypatch.setattr(target, name, refuse)
    rows = api.list_backends()
    assert [r["backend"] for r in rows] == list(base.BACKENDS)
    assert all(r["state"] in base.STATES and r["detail"] for r in rows)
    states = {r["backend"]: r["state"] for r in rows}
    expected_image = "not-configured" if sys.platform in ("darwin", "linux") else "unsupported-platform"
    assert states["image"] == expected_image and states["variant"] == "ready"
    assert not data.exists()


def test_a_broken_probe_is_an_error_row_and_hides_nothing_else(data):
    class Broken(fakes.FakeStatus):
        def status(self):
            raise RuntimeError("probe exploded")
    registry.use({**fakes.fake_backends("ready"), "image": Broken("image")})
    rows = {r["backend"]: r for r in api.list_backends()}
    assert rows["image"]["state"] == "error" and "probe exploded" in rows["image"]["detail"]
    assert rows["narration"]["state"] == "ready"


def test_config_defaults_aliases_and_strict_keys(data):
    cfg = config.load()
    assert cfg["narration"]["engine"] == "macos-say" and cfg["image"]["model_id"] is None
    assert cfg["jobs"]["max_concurrent"] == 1
    configure(data, narration={"engine": "kokoro"})
    assert config.load()["narration"]["engine"] == "kokoro-mlx-local"
    configure(data, image={"modelid": "x"})
    with pytest.raises(base.ContentError, match="image.modelid"):
        config.load()
    rows = {r["backend"]: r for r in api.list_backends()}
    assert rows["image"]["state"] == "error" and "config.json" in rows["image"]["fix"]
    (data / "content" / "config.json").write_text("{not json", encoding="utf-8")
    assert {r["state"] for r in api.list_backends() if r["backend"] != "variant"} == {"error"}
    assert "image.model_id" in config.keys() and "podcast.voice_b_de" in config.keys()


def test_env_overrides_the_image_settings(data, monkeypatch):
    monkeypatch.setenv("LEARNING_IMAGE_MODEL_ID", "owner/configured-id")
    assert config.load()["image"]["model_id"] == "owner/configured-id"


def test_request_answers_not_ready_without_creating_a_job(data):
    registry.use(fakes.fake_backends("ready", podcast="not-installed"))
    script = podcast_script()
    result = api.request("math-analysis", script["script_id"], "podcast")
    assert result == {"started": False, "backend": "podcast", "state": "not-installed",
                      "detail": "Fake podcast: not-installed.", "fix": "fake fix"}
    assert not jobs.index_path().exists()


def test_a_ready_fake_job_ends_as_a_candidate_under_data_content(data):
    ready_podcast(data)
    script = podcast_script()
    job = api.request("math-analysis", script["script_id"], "podcast")
    assert job["started"] is True and job["status"] == "completed", job
    assert job["job_id"].startswith("cg-") and len(job["job_id"]) == 27
    assert job["kind"] == "podcast" and job["review"] == "candidate" and job["label"] == base.CANDIDATE_LABEL
    folder = data / "content" / "math-analysis" / job["job_id"]
    for role, rel in job["outputs"].items():
        assert rel.startswith(f"math-analysis/{job['job_id']}/"), role
        assert (data / "content" / rel).is_file()
    for role, digest in job["sha256"].items():
        assert jobs.sha256(data / "content" / job["outputs"][role]) == digest
    receipt = json.loads((folder / "receipt.json").read_text(encoding="utf-8"))
    assert receipt["review"] == "candidate" and receipt["offline_env"] == runner.OFFLINE_ENV
    spec = json.loads((folder / "spec.json").read_text(encoding="utf-8"))
    assert spec["voices"] == {"A": "Samantha", "B": "Daniel"} and spec["script_id"] == script["script_id"]
    events = [json.loads(line)["event"] for line in jobs.index_path().read_text(encoding="utf-8").splitlines()]
    assert events == ["created", "running", "completed"]
    assert api.job_status(job["job_id"])["status"] == "completed"


def test_the_jobs_index_only_ever_gains_lines(data):
    ready_podcast(data)
    script = podcast_script()
    api.request("math-analysis", script["script_id"], "podcast")
    first = jobs.index_path().read_text(encoding="utf-8")
    api.request("math-analysis", script["script_id"], "podcast")
    second = jobs.index_path().read_text(encoding="utf-8")
    assert second.startswith(first) and len(second.splitlines()) == 6


def test_a_dead_worker_reads_as_failed_after_its_deadline(data):
    job = jobs.create("python", "narration", {"kind": "narration"}, deadline_seconds=60)
    assert jobs.view(job)["status"] == "queued"
    late = jobs.view(job, now=time.time() + 61)
    assert late["status"] == "failed" and late["error"] == jobs.DEAD
    assert jobs.load(job["job_id"])["status"] == "queued"


def test_render_failure_and_escaping_outputs_are_recorded_not_raised(data):
    configure(data, podcast={"voice_a": "Samantha", "voice_b": "Daniel"})

    class Escaping(fakes.FakeStatus):
        def render(self, spec, out_dir):
            return {"audio": "../../outside.wav"}
    script = podcast_script()
    registry.use({**fakes.fake_backends("ready"), "podcast": fakes.FakeStatus("podcast", fail="engine broke")})
    failed = api.request("math-analysis", script["script_id"], "podcast")
    assert failed["status"] == "failed" and failed["error"] == "engine broke"
    registry.use({**fakes.fake_backends("ready"), "podcast": Escaping("podcast")})
    escaped = api.request("math-analysis", script["script_id"], "podcast")
    assert escaped["status"] == "failed" and "plain file names" in escaped["error"]
    assert not (data / "content" / "outside.wav").exists()


def test_a_launcher_that_cannot_start_fails_the_job_at_once(data):
    ready_podcast(data)

    def broken(job_id):
        raise OSError("no python")
    registry.use(launcher=broken)
    job = api.request("math-analysis", podcast_script()["script_id"], "podcast")
    assert job["status"] == "failed" and "could not start" in job["error"]


def test_one_job_at_a_time_by_default(data):
    ready_podcast(data)
    registry.use(launcher=lambda job_id: None)
    script = podcast_script()
    assert api.request("math-analysis", script["script_id"], "podcast")["status"] == "queued"
    with pytest.raises(base.ContentError, match="Another content job"):
        api.request("math-analysis", script["script_id"], "podcast")


def test_simultaneous_requests_cannot_both_win_admission(data, monkeypatch):
    """The capacity check and queued record are one atomic admission operation."""
    ready_podcast(data)
    registry.use(launcher=lambda job_id: None)
    script_id = podcast_script()["script_id"]
    active_count = jobs.active_count

    def slow_active_count():
        # Without admission locking both callers can observe zero before either
        # request writes its queued job. With locking the second caller waits.
        found = active_count()
        time.sleep(0.1)
        return found

    monkeypatch.setattr(jobs, "active_count", slow_active_count)

    def request():
        try:
            return ("started", api.request("math-analysis", script_id, "podcast"))
        except base.ContentError as exc:
            return ("refused", str(exc))

    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(lambda _: request(), range(2)))
    assert [row[0] for row in rows].count("started") == 1
    assert [row[0] for row in rows].count("refused") == 1
    assert active_count() == 1


@pytest.mark.parametrize("call", [
    lambda s: api.request("../private", s, "podcast"),
    lambda s: api.request("math-analysis", s, "video"),
    lambda s: api.request("math-analysis", "../etc/passwd", "podcast"),
    lambda s: api.request("python", s, "podcast"),
    lambda s: api.request("math-analysis", s, "image"),
    lambda s: api.request("math-analysis", s, "variant"),
    lambda s: api.job_status("cg-" + "0" * 24),
    lambda s: api.job_status("../cg"),
    lambda s: api.list_content("nope"),
    lambda s: api.save_script("math-analysis", "essay", {}),
])
def test_bad_requests_are_refused(data, call):
    ready_podcast(data)
    script = podcast_script()["script_id"]
    with pytest.raises(base.ContentError):
        call(script)


def test_list_content_is_per_course(data):
    ready_podcast(data)
    api.request("math-analysis", podcast_script()["script_id"], "podcast")
    podcast_script("python")
    mine = api.list_content("math-analysis")
    assert len(mine["jobs"]) == 1 and len(mine["scripts"]) == 1 and mine["variants"] == []
    everything = api.list_content()
    assert len(everything["scripts"]) == 2 and {s["course_id"] for s in everything["scripts"]} == \
        {"math-analysis", "python"}
    assert api.list_content("german") == {"course_id": "german", "jobs": [], "scripts": [], "variants": []}


def test_run_command_forces_offline_env_timeouts_and_exit_codes():
    probe = "import os; print(os.environ['HF_HUB_OFFLINE'], os.environ['TRANSFORMERS_OFFLINE'])"
    assert runner.run_command([sys.executable, "-B", "-c", probe], timeout=60).stdout.split() == ["1", "1"]
    with pytest.raises(base.ContentError, match=r"rc=3"):
        runner.run_command([sys.executable, "-B", "-c", "import sys; sys.exit(3)"], timeout=60)
    with pytest.raises(base.ContentError, match="limit"):
        runner.run_command([sys.executable, "-B", "-c", "import time; time.sleep(10)"], timeout=1)
    assert runner.child_env()["HF_HUB_OFFLINE"] == "1" and runner.child_env()["TRANSFORMERS_OFFLINE"] == "1"


def test_spawn_starts_one_detached_offline_worker(data, monkeypatch):
    job = jobs.create("german", "podcast", {"kind": "podcast"}, deadline_seconds=60)
    seen = {}

    class Popen:
        def __init__(self, args, **kwargs):
            seen["args"], seen["kwargs"] = args, kwargs
    monkeypatch.setattr(subprocess, "Popen", Popen)
    runner.spawn(job["job_id"])
    assert seen["args"] == [sys.executable, "-B", "-m", "content", "run", job["job_id"]]
    assert seen["kwargs"]["cwd"] == str(ROOT / "backend")
    assert seen["kwargs"]["env"]["HF_HUB_OFFLINE"] == "1" and seen["kwargs"]["env"]["TRANSFORMERS_OFFLINE"] == "1"
    assert (data / "content" / "german" / job["job_id"] / "worker.log").is_file()


def test_runner_main_renders_a_queued_job(data):
    ready_podcast(data)
    registry.use(launcher=lambda job_id: None)
    job = api.request("math-analysis", podcast_script()["script_id"], "podcast")
    assert runner.main(["run", job["job_id"]]) == 0
    assert api.job_status(job["job_id"])["status"] == "completed"
    assert runner.main(["oops"]) == 2


def test_module_entry_point_runs_and_refuses_an_unknown_job(tmp_path):
    run = subprocess.run([sys.executable, "-B", "-m", "content", "run", "cg-" + "0" * 24],
                         cwd=str(ROOT / "backend"), capture_output=True, text=True, timeout=120,
                         env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert run.returncode == 2 and "Unknown content job" in run.stderr


def _conductor(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "backend"))
    spec = importlib.util.spec_from_file_location("conductor_for_content", ROOT / "mcp/conductor.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_conductor_now_gets_real_backend_rows_and_jobs(data, monkeypatch):
    conductor = _conductor(monkeypatch)

    def never_load():
        raise AssertionError("content tools must not load the hub")
    rows = conductor.invoke("list_content_backends", {}, load=never_load)
    assert isinstance(rows, list) and [r["backend"] for r in rows] == list(base.BACKENDS)
    assert all(r["state"] in base.STATES for r in rows)
    ready_podcast(data)
    script = podcast_script("german")
    job = conductor.invoke("request_content", {"course_id": "german", "script_id": script["script_id"],
                                               "backend": "podcast"}, load=never_load)
    assert job["started"] is True and job["status"] == "completed"
    assert conductor.invoke("content_job_status", {"job_id": job["job_id"]}, load=never_load)["status"] == \
        "completed"
    listed = conductor.invoke("list_content", {"course_id": "german"}, load=never_load)
    assert [j["job_id"] for j in listed["jobs"]] == [job["job_id"]]
