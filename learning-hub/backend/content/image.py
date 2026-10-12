"""Image-explainer backend: a Pruna-optimised Qwen-Image checkpoint run locally.

``image.model_id`` is unset by default, so the backend reports
``not-configured`` until the owner sets it on the Mac. The configured id is
recorded as configured, never as verified: Learning Hub cannot check which
checkpoint a folder holds. ``status()`` only looks at paths (the runtime
interpreter, ``model_index.json``, package folders in the runtime's
site-packages); it never starts the interpreter or loads the model. The worker
runs under ``image.python`` with HF_HUB_OFFLINE=1 and TRANSFORMERS_OFFLINE=1.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from . import config, runner
from .base import ContentError, make_status, png_size

WORKER = Path(__file__).resolve().parent / "workers" / "qwen_image_worker.py"
#: The ComfyUI path: the workflow template this app hands to a server that already has the models.
#: The ComfyUI worker and its workflow template live under learning-protocol/scripts/, NOT under this
#: backend package, because they are the only files in this app that speak HTTP and the backend is
#: HTTP-free by construction (tests/test_chat_gateway.py::Registration enforces it). The backend runs
#: the worker as a subprocess, exactly like every other engine here.
COMFY_WORKER = Path(__file__).resolve().parents[2] / "learning-protocol" / "scripts" / "learning_media_comfy_worker.py"
COMFY_WORKFLOW = Path(__file__).resolve().parents[2] / "learning-protocol" / "scripts" / "learning_media_comfy_workflow.json"
ENDPOINT_FIX = ("Set image.endpoint in data/content/config.json to the local ComfyUI address (for "
                "example http://127.0.0.1:8000) and image.loader to comfyui.")
ENGINE = "qwen-image"
SETUP_FIX = ("On the Mac, set image.model_id, image.python and image.model_dir in "
             "data/content/config.json (the Pruna-optimised Qwen-Image id is not verified by Learning Hub).")
INSTALL_FIX = "Install the packages into the image runtime venv on the Mac (with that venv's pip, not here)."


def _platform():
    return sys.platform


def site_packages(python):
    """Candidate site-packages folders of the venv that owns *python* (path checks only)."""
    venv = Path(python).parent.parent
    found = [p for p in sorted((venv / "lib").glob("python3*/site-packages")) if p.is_dir()]
    windows = venv / "Lib" / "site-packages"
    if windows.is_dir():
        found.append(windows)
    return found


def required_packages(loader):
    return ("torch", "diffusers", "pruna") if loader == "pruna" else ("torch", "diffusers")


class Image:
    name = "image"
    engine = ENGINE

    def __init__(self, run=None):
        self.run = run or runner.run_command

    def status(self):
        cfg = config.load()["image"]
        model_id = cfg["model_id"]

        def row(state, detail, fix=None):
            return make_status(self.name, ENGINE, state, detail, fix, model_id)

        plat = _platform()
        if plat not in ("darwin", "linux"):
            return row("unsupported-platform",
                       "Not available: image generation is unsupported on this PC. The local image model "
                       f"(torch, diffusers, pruna) runs only on macOS or Linux; this host is {plat}.")
        if cfg["loader"] == "comfyui":
            return self._comfy_status(row, cfg)
        if not model_id:
            return row("not-configured", "No image model is configured (image.model_id is unset).", SETUP_FIX)
        for key in ("python", "model_dir"):
            if not cfg[key]:
                return row("not-configured", f"image.{key} is not set.", SETUP_FIX)
        if not Path(cfg["python"]).is_file():
            return row("not-installed", f"Image runtime interpreter not found: {cfg['python']}", SETUP_FIX)
        if not (Path(cfg["model_dir"]) / "model_index.json").is_file():
            return row("not-installed", f"No model_index.json in {cfg['model_dir']}.",
                       "Copy the checkpoint folder to the Mac and point image.model_dir at it.")
        sites = site_packages(cfg["python"])
        if not sites:
            return row("not-installed", f"Cannot find site-packages next to {cfg['python']}.", INSTALL_FIX)
        missing = [name for name in required_packages(cfg["loader"])
                   if not any((site / name).is_dir() for site in sites)]
        if missing:
            return row("not-installed", "The image runtime lacks: " + ", ".join(missing) + ".", INSTALL_FIX)
        if not WORKER.is_file():
            return row("error", "backend/content/workers/qwen_image_worker.py is missing.")
        return row("ready", f"{cfg['loader']} loader, configured model {model_id} (id not verified by "
                            f"Learning Hub), {cfg['size']} px, {cfg['steps']} steps.")

    def _comfy_status(self, row, cfg):
        """Ready when a local ComfyUI answers and the template is here; never loads a model itself."""
        if not cfg["endpoint"]:
            return row("not-configured", "image.endpoint is not set.", ENDPOINT_FIX)
        if not COMFY_WORKER.is_file() or not COMFY_WORKFLOW.is_file():
            return row("error", f"{COMFY_WORKER.name} or {COMFY_WORKFLOW.name} is missing from "
                                "learning-protocol/scripts/.")
        # The one readiness check in this app that runs a process: a local renderer cannot be probed by
        # looking at a path, so the worker is asked (and it is the worker that speaks HTTP, not us).
        python = cfg["python"] or _default_python()
        try:
            result = self.run([python, "-B", str(COMFY_WORKER), "--endpoint", cfg["endpoint"], "--probe"],
                              timeout=30)
            stats = runner.last_json(getattr(result, "stdout", "") or "", "comfyui")
        except Exception as error:  # noqa: BLE001 - no answer means not ready, whatever the reason
            return row("not-installed",
                       f"Nothing answered at {cfg['endpoint']} ({type(error).__name__}).", ENDPOINT_FIX)
        return row("ready", f"comfyui loader, {stats.get('comfyui_version') or 'a local ComfyUI'} answering at "
                            f"{cfg['endpoint']}" + (f" on {stats['device']}" if stats.get("device") else "")
                            + f"; {cfg['size']} px, {cfg['steps']} steps, template "
                              f"{COMFY_WORKFLOW.name} (the checkpoint names in it are the operator's).")

    def render(self, spec, out_dir):
        out = Path(out_dir)
        cfg = config.load()
        image = cfg["image"]
        if image["loader"] == "comfyui":
            return self._render_comfy(spec, out, cfg)
        if not image["python"] or not image["model_dir"]:
            raise ContentError("image.python and image.model_dir must be set")
        request = {"prompt": spec["prompt"], "negative_prompt": spec.get("negative_prompt") or "",
                   "size": spec["size"], "steps": spec["steps"], "seed": spec["seed"]}
        request_path = out / "image.request.json"
        request_path.write_text(json.dumps(request, ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8", newline="\n")
        target = out / "image.png"
        result = self.run([image["python"], "-B", WORKER, "--model-dir", image["model_dir"],
                           "--model-id", spec["model_id"], "--loader", spec["loader"],
                           "--request", request_path, "--out", target], timeout=cfg["jobs"]["timeout"])
        summary = runner.last_json(result.stdout, ENGINE)
        if not target.is_file():
            raise ContentError("The image worker wrote no image.png")
        width, height = png_size(target)
        if (width, height) != (spec["size"], spec["size"]):
            raise ContentError(f"The image is {width}x{height}, not the requested {spec['size']} px square")
        prompt = {"schema_version": 1, "kind": "image-brief", "prompt": spec["prompt"],
                  "negative_prompt": request["negative_prompt"], "alt": spec["alt"],
                  "caption": spec.get("caption", ""), "model_id": spec["model_id"],
                  "model_id_verified": False, "loader": spec["loader"], "seed": spec["seed"],
                  "steps": spec["steps"], "size": spec["size"], "device": summary.get("device"),
                  "seconds": summary.get("seconds"),
                  "prompt_sha256": hashlib.sha256(spec["prompt"].encode("utf-8")).hexdigest(),
                  "review_status": "candidate-check-against-sources"}
        (out / "prompt.json").write_text(json.dumps(prompt, indent=2, ensure_ascii=False) + "\n",
                                         encoding="utf-8", newline="\n")
        return {"image": "image.png", "prompt": "prompt.json"}

    def _render_comfy(self, spec, out, cfg):
        """Hand the workflow to the local ComfyUI and fetch the PNG back.

        No model is loaded here and nothing is downloaded: the server owns the checkpoints, and this
        only fills the template the operator can edit. The receipt says so, and does not claim to have
        verified which checkpoint the server loaded.
        """
        image = cfg["image"]
        if not image["endpoint"]:
            raise ContentError("image.endpoint must be set for the comfyui loader")
        out.mkdir(parents=True, exist_ok=True)
        python = image["python"] or _default_python()
        request = {"prompt": spec["prompt"], "negative_prompt": spec.get("negative_prompt") or "",
                   "size": spec["size"], "steps": spec["steps"], "seed": spec["seed"],
                   "prefix": f"lh-{spec['seed']}"}
        request_path = out / "image.request.json"
        request_path.write_text(json.dumps(request, ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8", newline="\n")
        target = out / "image.png"
        result = self.run([python, "-B", str(COMFY_WORKER), "--endpoint", image["endpoint"],
                           "--workflow", str(COMFY_WORKFLOW), "--request", str(request_path),
                           "--out", str(target), "--timeout", str(cfg["jobs"]["timeout"])],
                          timeout=cfg["jobs"]["timeout"] + 60)
        summary = runner.last_json(result.stdout, "comfyui")
        if not target.is_file():
            raise ContentError("The ComfyUI worker wrote no image.png")
        width, height = png_size(target)
        if (width, height) != (spec["size"], spec["size"]):
            raise ContentError(f"The image is {width}x{height}, not the requested {spec['size']} px square")
        prompt = {"schema_version": 1, "kind": "image-brief", "prompt": spec["prompt"],
                  "negative_prompt": request["negative_prompt"], "alt": spec["alt"],
                  "caption": spec.get("caption", ""), "model_id": spec["model_id"],
                  "model_id_verified": False, "loader": "comfyui", "endpoint": summary.get("endpoint"),
                  "server_file": summary.get("file"), "seed": spec["seed"], "steps": spec["steps"],
                  "size": spec["size"], "seconds": summary.get("seconds"),
                  "prompt_sha256": hashlib.sha256(spec["prompt"].encode("utf-8")).hexdigest(),
                  "review_status": "candidate-check-against-sources"}
        (out / "prompt.json").write_text(json.dumps(prompt, indent=2, ensure_ascii=False) + "\n",
                                         encoding="utf-8", newline="\n")
        return {"image": "image.png", "prompt": "prompt.json"}


def _default_python():
    """A python for the ComfyUI worker, which needs nothing but the standard library."""
    for candidate in ("/usr/bin/python3", sys.executable):
        if candidate and Path(candidate).is_file():
            return candidate
    return sys.executable

