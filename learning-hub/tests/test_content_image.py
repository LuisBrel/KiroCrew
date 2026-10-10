"""Image explainers: not-configured by default, path-only probes, offline worker, configured id never verified.

Offline. The worker runs here only in its validate-only and invalid-request
paths; no model is loaded, nothing is downloaded.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from content import api, config, fakes, image, registry, runner  # noqa: E402
from content.base import png_size, solid_png  # noqa: E402
from content.image import WORKER, Image  # noqa: E402

MODEL_ID = "owner/pruna-qwen-image-as-configured"
BRIEF = {"prompt": "A labelled diagram of a right triangle and its hypotenuse", "alt": "Right triangle diagram",
         "caption": "Pythagoras", "size": 512, "seed": 7}


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_data", lambda: tmp_path / "data")
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(image, "_platform", lambda: "darwin")
    previous = registry.use(launcher=runner.execute)
    yield tmp_path / "data"
    registry.restore(previous)


def configure(data, **settings):
    path = data / "content" / "config.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"image": settings}), encoding="utf-8")


def runtime(tmp_path, packages=("torch", "diffusers", "pruna")):
    """A fake image venv and checkpoint folder: files and folders only."""
    venv = tmp_path / "venv"
    (venv / "bin").mkdir(parents=True)
    (venv / "bin" / "python").write_text("")
    site = venv / "lib" / "python3.11" / "site-packages"
    site.mkdir(parents=True)
    for name in packages:
        (site / name).mkdir()
    model = tmp_path / "qwen-image-pruna"
    model.mkdir()
    (model / "model_index.json").write_text("{}")
    return {"model_id": MODEL_ID, "python": str(venv / "bin" / "python"), "model_dir": str(model)}


def test_unset_model_id_is_not_configured_by_default(data, monkeypatch):
    monkeypatch.setattr(image, "_platform", lambda: "darwin")
    row = Image().status()
    assert row["state"] == "not-configured" and row["model_id"] is None
    assert "image.model_id" in row["fix"] and "not verified" in row["fix"]
    assert config.DEFAULTS["image"]["model_id"] is None


def test_windows_reports_image_generation_unsupported_before_any_setting(data, monkeypatch):
    monkeypatch.setattr(image, "_platform", lambda: "win32")
    row = Image().status()
    assert row["state"] == "unsupported-platform" and row["fix"] is None and row["model_id"] is None
    assert row["detail"] == ("Not available: image generation is unsupported on this PC. The local image model "
                             "(torch, diffusers, pruna) runs only on macOS or Linux; this host is win32.")


def test_probe_states_from_paths_only(data, tmp_path, monkeypatch):
    def refuse(*_a, **_k):
        raise AssertionError("status() must not start the image runtime")
    monkeypatch.setattr(subprocess, "run", refuse)
    monkeypatch.setattr(subprocess, "Popen", refuse)
    settings = runtime(tmp_path)
    configure(data, model_id=MODEL_ID)
    assert Image().status()["state"] == "not-configured"
    configure(data, **{**settings, "python": str(tmp_path / "missing" / "python")})
    assert Image().status()["state"] == "not-installed"
    (Path(settings["model_dir"]) / "model_index.json").unlink()
    configure(data, **settings)
    assert "model_index.json" in Image().status()["detail"]
    (Path(settings["model_dir"]) / "model_index.json").write_text("{}")
    (Path(settings["python"]).parents[1] / "lib" / "python3.11" / "site-packages" / "pruna").rmdir()
    row = Image().status()
    assert row["state"] == "not-installed" and "pruna" in row["detail"]
    configure(data, **settings, loader="diffusers")
    assert Image().status()["state"] == "ready"
    monkeypatch.setattr(image, "_platform", lambda: "win32")
    assert Image().status()["state"] == "unsupported-platform"


def test_ready_reports_the_configured_id_as_unverified(data, tmp_path):
    configure(data, **runtime(tmp_path))
    row = Image().status()
    assert row["state"] == "ready" and row["model_id"] == MODEL_ID
    assert "not verified" in row["detail"]


def test_a_brief_renders_through_the_worker_command_offline(data, tmp_path):
    settings = runtime(tmp_path)
    configure(data, **settings)
    run = fakes.FakeRun()
    registry.use({"image": Image(run=run)})
    script = api.save_script("computer-vision", "image-brief", BRIEF)
    job = api.request("computer-vision", script["script_id"], "image")
    assert job["status"] == "completed", job
    folder = data / "content" / "computer-vision" / job["job_id"]
    assert png_size(folder / "image.png") == (512, 512)
    prompt = json.loads((folder / "prompt.json").read_text(encoding="utf-8"))
    assert prompt["model_id"] == MODEL_ID and prompt["model_id_verified"] is False and prompt["seed"] == 7
    assert prompt["alt"] == "Right triangle diagram"
    (command,) = [c for c in run.calls if c[0] == settings["python"]]
    assert command[1:3] == ["-B", str(WORKER)]
    assert command[command.index("--model-id") + 1] == MODEL_ID and command[command.index("--loader") + 1] == "pruna"
    assert Image().run is runner.run_command


def test_a_wrong_size_image_fails_the_job(data, tmp_path):
    configure(data, **runtime(tmp_path))

    class Small(fakes.FakeRun):
        def _image_worker(self, args):
            Path(self._value(args, "--out")).write_bytes(solid_png(64, 64))
            return json.dumps({"engine": "qwen-image"}) + "\n"
    registry.use({"image": Image(run=Small())})
    script = api.save_script("computer-vision", "image-brief", BRIEF)
    job = api.request("computer-vision", script["script_id"], "image")
    assert job["status"] == "failed" and "64x64" in job["error"]


def _worker(tmp_path, request, *extra, model=True):
    model_dir = tmp_path / "model"
    model_dir.mkdir(exist_ok=True)
    if model:
        (model_dir / "model_index.json").write_text("{}")
    request_path = tmp_path / "request.json"
    request_path.write_text(json.dumps(request), encoding="utf-8")
    command = [sys.executable, "-B", str(WORKER), "--model-dir", str(model_dir), "--model-id", MODEL_ID,
               "--request", str(request_path), "--out", str(tmp_path / "out.png"), *extra]
    env = {k: v for k, v in os.environ.items() if k not in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")}
    return subprocess.run(command, capture_output=True, text=True, timeout=60,
                          env=dict(env, PYTHONDONTWRITEBYTECODE="1"))


GOOD = {"prompt": "a triangle", "negative_prompt": "", "size": 512, "steps": 4, "seed": 1}


@pytest.mark.parametrize("request_, model", [
    ({**GOOD, "size": 300}, True),
    ({**GOOD, "steps": 0}, True),
    ({**GOOD, "prompt": ""}, True),
    ({**GOOD, "extra": 1}, True),
    (GOOD, False),
])
def test_the_worker_refuses_a_bad_request_before_any_heavy_import(tmp_path, request_, model):
    run = _worker(tmp_path, request_, model=model)
    assert run.returncode == 2 and "invalid request" in run.stderr


def test_the_worker_validates_without_loading_anything(tmp_path):
    run = _worker(tmp_path, GOOD, "--validate-only")
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout) == {"engine": "qwen-image", "validated": True, "model_id": MODEL_ID}
    assert not (tmp_path / "out.png").exists()


@pytest.mark.skipif(importlib.util.find_spec("torch") is not None,
                    reason="torch is installed here; this case proves the missing-runtime message only")
def test_the_worker_names_a_missing_runtime_package(tmp_path):
    run = _worker(tmp_path, GOOD)
    assert run.returncode == 1 and "missing runtime package: torch" in run.stderr


def test_the_worker_forces_offline_before_any_import_and_loads_local_files_only():
    source = WORKER.read_text(encoding="utf-8")
    offline = source.index('os.environ["HF_HUB_OFFLINE"] = "1"')
    assert offline < source.index("import argparse") and 'os.environ["TRANSFORMERS_OFFLINE"] = "1"' in source
    assert "local_files_only=True" in source
    for banned in ("http://", "https://", "snapshot_download", "hf_hub_download", "pip install"):
        assert banned not in source, banned


def test_no_model_id_is_hardcoded_as_verified():
    for path in (ROOT / "backend" / "content").rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        for banned in ("PrunaAI/", "Qwen/Qwen-Image", "model_id_verified=True", '"model_id_verified": True'):
            assert banned not in source, (path.name, banned)
