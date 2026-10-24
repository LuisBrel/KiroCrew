"""The ComfyUI image loader: render through a ComfyUI that already has the checkpoints.

Offline and HTTP-free here: the backend's one local GET is stubbed, and the worker's stdout is faked,
so these tests are about the app's own promises -- a local endpoint only, a template the operator can
edit, a receipt that does not claim to have verified a checkpoint, and honest states when nothing is
listening. The worker's pure parts (its request validation and template filling) are tested directly.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from content import api, config, fakes, image as image_module, jobs, registry, runner  # noqa: E402
from content.base import ContentError, solid_png  # noqa: E402
from content.image import COMFY_WORKER, COMFY_WORKFLOW, ENDPOINT_FIX, Image  # noqa: E402

COURSE = "computer-vision"
MODEL_ID = "qwen-image-2.1-int8/pruna-8step-comfyui"
BRIEF = {"prompt": "A lamp sliding over a photograph, flat textbook style.", "alt": "A lamp and a photo",
         "size": 1024}

spec = importlib.util.spec_from_file_location("comfy_worker", COMFY_WORKER)
worker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(worker)


def runtime(**image):
    return {"image": {"loader": "comfyui", "endpoint": "http://127.0.0.1:8000", "python": sys.executable,
                      "model_id": MODEL_ID, "steps": 8, "size": 1024, **image}}


@pytest.fixture
def data(tmp_path, monkeypatch):
    root = tmp_path / "data"
    monkeypatch.setattr(config, "app_data", lambda: root)
    monkeypatch.setattr(jobs, "content_root", lambda: root / "content", raising=False)
    for name in config.ENV.values():
        monkeypatch.delenv(name, raising=False)
    (root / "content").mkdir(parents=True, exist_ok=True)
    previous = registry.use(fakes.fake_backends("ready"), launcher=runner.execute)
    yield root
    registry.restore(previous)


def configure(data, **sections):
    (data / "content" / "config.json").write_text(json.dumps(sections), encoding="utf-8")


class FakeComfy(fakes.FakeRun):
    """FakeRun plus the ComfyUI worker, which writes a PNG of the size it was asked for."""

    def __call__(self, args, *, timeout, cwd=None):
        args = [str(a) for a in args]
        if any(a.endswith("learning_media_comfy_worker.py") for a in args[:3]) and "--probe" in args:
            self.calls.append(args)
            return __import__("subprocess").CompletedProcess(
                args, 0, json.dumps({"engine": "comfyui", "endpoint": args[args.index("--endpoint") + 1],
                                     "comfyui_version": "0.37.0", "device": "mps"}) + "\n", "")
        if any(a.endswith("learning_media_comfy_worker.py") for a in args[:3]):
            self.calls.append(args)
            request = json.loads(Path(args[args.index("--request") + 1]).read_text(encoding="utf-8"))
            Path(args[args.index("--out") + 1]).write_bytes(solid_png(request["size"], request["size"]))
            return __import__("subprocess").CompletedProcess(
                args, 0, json.dumps({"engine": "comfyui", "endpoint": "http://127.0.0.1:8000",
                                     "file": "lh_00001_.png", "bytes": 100, "seconds": 51.2}) + "\n", "")
        return super().__call__(args, timeout=timeout, cwd=cwd)

    def comfy(self):
        """The render calls only: a readiness probe is not a render."""
        return [c for c in self.calls if any(a.endswith("learning_media_comfy_worker.py") for a in c)
                and "--probe" not in c]


class FakeProbe(fakes.FakeRun):
    """FakeRun plus the ComfyUI worker's probe answer: the backend asks through the worker, never itself."""

    def __init__(self, *, version="0.37.0", device="mps", refuse=False):
        super().__init__()
        self.version, self.device, self.refuse = version, device, refuse

    def __call__(self, args, *, timeout, cwd=None):
        args = [str(a) for a in args]
        if any(a.endswith("learning_media_comfy_worker.py") for a in args[:3]) and "--probe" in args:
            self.calls.append(args)
            if self.refuse:
                return __import__("subprocess").CompletedProcess(args, 1, "", "nothing answered")
            return __import__("subprocess").CompletedProcess(
                args, 0, json.dumps({"engine": "comfyui", "endpoint": args[args.index("--endpoint") + 1],
                                     "comfyui_version": self.version, "device": self.device}) + "\n", "")
        return super().__call__(args, timeout=timeout, cwd=cwd)

    def probes(self):
        return [c for c in self.calls if "--probe" in c]


def test_the_endpoint_is_what_being_ready_means(data, monkeypatch):
    configure(data, **runtime())
    monkeypatch.setattr(registry, "get", lambda name: Image(run=FakeProbe()) if name == "image" else Image)
    row = Image(run=FakeProbe()).status()
    assert row["state"] == "ready" and "0.37.0" in row["detail"] and "127.0.0.1:8000" in row["detail"]
    assert "not verified" not in row["detail"].lower()
    configure(data, **runtime(endpoint=None))
    row = Image(run=FakeProbe()).status()
    assert row["state"] == "not-configured" and row["fix"] == ENDPOINT_FIX
    configure(data, **runtime())
    row = Image(run=FakeProbe(refuse=True)).status()
    assert row["state"] == "not-installed" and "Nothing answered" in row["detail"] and row["fix"] == ENDPOINT_FIX
    # the readiness question is asked through the worker, and never by the backend itself
    assert FakeProbe(refuse=True).probes() == []
    assert Image(run=FakeProbe()).run is not None


def test_a_brief_renders_through_comfyui_and_says_so(data, tmp_path, monkeypatch):
    configure(data, **runtime())
    run = FakeComfy()
    registry.use({"image": Image(run=run)})
    script = api.save_script(COURSE, "image-brief", BRIEF)
    job = api.request(COURSE, script["script_id"], "image")
    assert job["status"] == "completed", job
    folder = data / "content" / COURSE / job["job_id"]
    assert (folder / "image.png").stat().st_size > 0
    prompt = json.loads((folder / "prompt.json").read_text(encoding="utf-8"))
    assert prompt["loader"] == "comfyui" and prompt["endpoint"] == "http://127.0.0.1:8000"
    assert prompt["server_file"] == "lh_00001_.png" and prompt["model_id_verified"] is False
    (command,) = run.comfy()
    assert command[command.index("--endpoint") + 1] == "http://127.0.0.1:8000"
    assert command[command.index("--workflow") + 1] == str(COMFY_WORKFLOW)
    request = json.loads(Path(command[command.index("--request") + 1]).read_text(encoding="utf-8"))
    assert request["prompt"] == BRIEF["prompt"] and request["size"] == 1024 and request["steps"] == 8
    assert command[command.index("--timeout") + 1] == str(config.load()["jobs"]["timeout"])


def test_a_wrong_sized_picture_fails_the_job(data, tmp_path):
    configure(data, **runtime())

    class Small(FakeComfy):
        def __call__(self, args, *, timeout, cwd=None):
            result = super().__call__(args, timeout=timeout, cwd=cwd)
            if any(str(a).endswith("learning_media_comfy_worker.py") for a in args[:3]) and "--probe" not in args:
                Path([str(a) for a in args][[str(a) for a in args].index("--out") + 1]).write_bytes(solid_png(64, 64))
            return result

    registry.use({"image": Image(run=Small())})
    script = api.save_script(COURSE, "image-brief", BRIEF)
    job = api.request(COURSE, script["script_id"], "image")
    assert job["status"] == "failed" and "not the requested 1024 px square" in job["error"]


def test_the_worker_fills_only_the_placeholders_it_was_given(tmp_path):
    template = {"prompt": {"1": {"class_type": "UNETLoader", "inputs": {"unet_name": "fixed.safetensors"}},
                           "6": {"class_type": "TextEncode", "inputs": {"prompt": "__PROMPT__",
                                                                         "resolution": "__SIZE__"}},
                           "8": {"class_type": "KSampler", "inputs": {"seed": "__SEED__", "steps": "__STEPS__"}}}}
    filled = worker._fill(template, {"prompt": "a lamp", "size": 768, "seed": 5, "steps": 8})
    assert filled["1"]["inputs"]["unet_name"] == "fixed.safetensors", "a value the template owns is kept"
    assert filled["6"]["inputs"] == {"prompt": "a lamp", "resolution": 768}
    assert filled["8"]["inputs"] == {"seed": 5, "steps": 8}
    assert "prompt" not in filled
    with pytest.raises(ValueError, match="unfilled placeholders"):
        worker._fill(template, {"size": 768, "seed": 5, "steps": 8})


@pytest.mark.parametrize("endpoint", [
    "http://example.com:8000",
    "https://127.0.0.1:8000",
    "ftp://x",
    "http://localhost.example.net:8000",
    "http://127.0.0.1.example.net:8000",
    "http://user@127.0.0.1:8000",
    "http://127.0.0.1:8000/path",
    "http://127.0.0.1:8000?remote=1",
    "http://127.0.0.1:8000#fragment",
])
def test_the_worker_refuses_a_non_local_endpoint(endpoint, tmp_path):
    request = tmp_path / "r.json"
    request.write_text(json.dumps({"prompt": "a lamp"}), encoding="utf-8")
    with pytest.raises(ValueError, match="local address"):
        worker._validate_request(type("A", (), {"endpoint": endpoint, "workflow": str(COMFY_WORKFLOW),
                                                "request": str(request), "out": str(tmp_path / "o.png"),
                                                "timeout": 60})())


@pytest.mark.parametrize("endpoint", [
    "http://localhost.example.net:8000",
    "http://127.0.0.1.example.net:8000",
    "http://user@127.0.0.1:8000",
    "http://127.0.0.1:8000/path",
    "http://127.0.0.1:8000?remote=1",
    "http://127.0.0.1:8000#fragment",
])
def test_backend_settings_require_an_exact_loopback_host(data, endpoint):
    configure(data, **runtime(endpoint=endpoint))
    with pytest.raises(ContentError, match="local http address"):
        config.load()


def test_the_worker_validates_the_request_before_any_http(tmp_path):
    workflow = tmp_path / "w.json"
    workflow.write_text(json.dumps({"prompt": {"1": {"class_type": "X", "inputs": {}}}}), encoding="utf-8")
    request = tmp_path / "r.json"

    def check(payload, out="o.png", timeout=60):
        request.write_text(json.dumps(payload), encoding="utf-8")
        return worker._validate_request(type("A", (), {"endpoint": "http://127.0.0.1:8000", "workflow": str(workflow),
                                                       "request": str(request), "out": str(tmp_path / out),
                                                       "timeout": timeout})())

    assert check({"prompt": "a lamp", "size": 512, "steps": 8})["size"] == 512
    with pytest.raises(ValueError, match="non-empty prompt"):
        check({"prompt": "   "})
    with pytest.raises(ValueError, match="size must be"):
        check({"prompt": "x", "size": 9000})
    with pytest.raises(ValueError, match="steps must be"):
        check({"prompt": "x", "steps": 0})
    with pytest.raises(ValueError, match="output file already exists"):
        check({"prompt": "x"}, out="w.json")
    with pytest.raises(ValueError, match="timeout must be"):
        check({"prompt": "x"}, timeout=5)
