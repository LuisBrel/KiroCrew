"""Model registry (plan Phase 2, G02/G17): one record per model, joined to the
licence record, with derived runnability, dropdown options, read-only adapters
over the six existing registries, and the phase A/B LLM model_id binding.

No network, no model runtime: every check reads repository files or uses a
fake HTTP opener.
"""

from __future__ import annotations

import ast
import io
import json
from pathlib import Path

import pytest

import sys as _r30_sys  # R30 M2 plumbing: the engine is not in this package
from pathlib import Path as _R30Path
import pytest as _r30_pytest
_r30_sys.path.insert(0, str(_R30Path(__file__).resolve().parent))
from studio_support import ENGINE as _R30_ENGINE  # noqa: E402
if _R30_ENGINE is None:
    _r30_pytest.skip("needs the video-pipeline engine: set PIPELINE_STUDIO_REPO", allow_module_level=True)
_r30_sys.path.insert(0, str(_R30_ENGINE))
from pipeline import model_registry as mr
from pipeline import model_registry_adapters as adapters
from pipeline.inference_router import (
    InferenceBindingError,
    load_bindings,
    resolve_client,
    validate_bindings,
)
from pipeline.model_licences import load_model_licences

REPO = _R30_ENGINE  # R30 M2 plumbing: registry files come from the engine checkout
REGISTRY_JSON = REPO / "configs" / "models" / "registry.json"
CATALOG_JSON = REPO / "content_pipelines" / "_shared" / "workflows" / "catalog.json"
BINDINGS_JSON = REPO / "configs" / "inference" / "stage-bindings.json"
PAGE_MJS = Path(__file__).resolve().parents[1] / "ui" / "dist" / "production" / "page.mjs"  # R30 M2 plumbing
ROLE_ORDER = {"main": 0, "alternative": 1, "retired": 2}
OPTION_KEYS = {"model_id", "label", "role", "licence_badge", "installed_badge", "runnable", "reason"}
# The six static ids at ui/dist/production/page.mjs:13-18 at d7258ba.
FORMER_PAGE_MJS_CLOUD_IDS = (
    "google/veo-3.1-fast", "google/veo-3.1-lite", "alibaba/wan-3.0",
    "bytedance/seedance-2.0-fast", "bytedance/seedance-2.0", "runway/gen-4.5",
)
SIX_REGISTRIES = {
    "inference_router": "pipeline/inference_router.py",
    "creative": "pipeline/creative/registry.py",
    "tts": "pipeline/tts/registry.py",
    "animation": "pipeline/animation/registry.py",
    "publishing": "pipeline/publishing/registry.py",
    "workflow_catalog": "pipeline/workflow_catalog.py",
}


@pytest.fixture(scope="module")
def registry():
    return mr.load_registry()


def _raw_registry() -> dict:
    return json.loads(REGISTRY_JSON.read_text(encoding="utf-8"))


def _write_variant(tmp_path: Path, mutate) -> Path:
    payload = _raw_registry()
    mutate(payload)
    path = tmp_path / "registry.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


# --- runnability -----------------------------------------------------------


def _add_unwired_cloud(payload):
    payload["models"].append({
        "model_id": "example/unwired-video",
        "display_name": "Unwired cloud video (fixture)",
        "kinds": ["i2v"],
        "location": "cloud",
        "provider": "openrouter",
        "role": "alternative",
        "status": "experimental",
        "installed": True,
        "adapter": None,
        "requires_approval": True,
        "licence": {"licence": "unknown", "licence_url": "unknown",
                    "commercial_ok": "unknown", "eu_ok": "unknown"},
        "note": "test fixture",
        "sources": ["tests/test_model_registry.py"],
    })


# --- joins and coverage ----------------------------------------------------


def test_cloud_registry_covers_page_mjs_and_wired_cloud_models(registry):
    text = PAGE_MJS.read_text(encoding="utf-8")
    # R28 B2: the static list at page.mjs:12-19 (d7258ba) is gone; VPC builds the cloud list from the registry.
    assert "HOSTED_VIDEO_MODEL_SUGGESTIONS" not in text
    assert 'API + "/model-options"' in text
    page_ids = FORMER_PAGE_MJS_CLOUD_IDS
    cloud = {m.model_id for m in registry.models if m.location == "cloud"}
    wired = {
        "bytedance-seed/seedream-4.5",        # pipeline/history_workflow.py:44
        "x-ai/grok-voice-tts-1.0",            # pipeline/history_workflow.py:60
        "openai/gpt-4o-mini-tts-2025-12-15",  # configs/speech-profiles/openrouter-example-v1.json:3
        "xai-tts",                            # pipeline/tts/http_speech.py:118 (no model selector)
        "z-ai/glm-5.3-flash",                 # configs/inference/stage-bindings.json:6
        "deepseek/deepseek-chat-v3.1",        # configs/inference/stage-bindings.json:7
        "qwen/qwen3-vl-235b-a22b-instruct",   # configs/inference/stage-bindings.json:8
    }
    assert set(page_ids) | wired <= cloud
    # flf where the OpenRouter catalog lists last_frame (configs/models/profiles.json, R28 C; R28 B2).
    assert {model_id: registry.get(model_id).kinds for model_id in page_ids} == {
        "google/veo-3.1-fast": ("t2v", "i2v", "flf"),
        "google/veo-3.1-lite": ("t2v", "i2v", "flf"),
        "alibaba/wan-3.0": ("t2v", "i2v"),
        "bytedance/seedance-2.0-fast": ("t2v", "i2v", "flf"),
        "bytedance/seedance-2.0": ("t2v", "i2v", "flf"),
        "runway/gen-4.5": ("t2v", "i2v"),
    }


# --- ordering and dropdowns ------------------------------------------------


# --- VPC options payload and auto-config (R28 B2) ---------------------------


def _blocked(registry):
    return {m.model_id for m in registry.models
            if m.installed is False or m.role == "retired" or m.status == "retired"}


def _cloud_plan(model_id):
    return {"nodes": [{"id": "shot", "provider": "openrouter_video", "inputs": {}, "request": {
        "capability": "text_to_video", "workflow_id": "openrouter.text_to_video.v1",
        "parameters": {"model": model_id, "resolution": "720p", "aspect_ratio": "9:16"}}}]}


# --- validation (the loader refuses a malformed record) --------------------


# --- adapters over the six existing registries -----------------------------


# --- G17: phase A/B LLM model_id bound from the registry --------------------


class _Response:
    def __init__(self, body: dict):
        self._stream = io.BytesIO(json.dumps(body).encode())
        self.headers = {}

    def read(self, n=-1):
        return self._stream.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def _opener(captured: list):
    def opener(request, timeout=None):
        captured.append(json.loads(request.data))
        return _Response({"choices": [{"message": {"content": "ok"}}], "model": "served", "id": "r1"})
    return opener

