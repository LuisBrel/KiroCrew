"""The App Kit backend is a signed adapter over pipeline-owned studio contracts."""

from __future__ import annotations

import hashlib
import hmac
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "backend/studio/server.py"


@pytest.fixture(scope="module")
def backend():
    spec = importlib.util.spec_from_file_location("video_pipeline_control_backend", SERVER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _header(secret: str, timestamp: int, method: str, target: str, body: bytes) -> str:
    body_hash = hashlib.sha256(body).hexdigest()
    message = f"{timestamp}:{method}:{target}:{body_hash}".encode()
    digest = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return f"{timestamp}:{digest}"


def _configure(monkeypatch):
    monkeypatch.setenv("PIPELINE_ROOT", str(ROOT))
    monkeypatch.setenv("STUDIO_PYTHON", sys.executable)
    monkeypatch.setenv("STUDIO_SESSION_ID", "studio-20260908-6fbbad3812")


def test_single_page_studio_unifies_creative_and_history_surfaces():
    ui_root = ROOT / "ui" / "dist" / "production"  # R30 M2 plumbing
    source = (ui_root / "studio.mjs").read_text(encoding="utf-8")
    # R30 M2: a src-vs-dist self-comparison was retired here (PS ships ui/dist only; no src/dist pair exists).
    assert '"Creative workflows"' in source
    assert '"History & biography"' in source
    assert "HistoryWorkflowPage" in source


def test_inspector_source_and_distribution_expose_requirements_and_registry_hosted_models():
    source = (
        ROOT / "ui/dist/production/page.mjs"
    ).read_text(encoding="utf-8")
    # R30 M2: a src-vs-dist self-comparison was retired here (PS ships ui/dist only; no src/dist pair exists).
    assert "Model requirements · catalog bound" in source
    assert "request.model_requirements" in source
    assert 'field.control === "textarea"' in source
    assert 'field.control === "number" || typeof paramsOf(node)[key] === "number"' in source
    assert "const next = numeric ?" in source
    assert "editor.boundary" in source
    assert "Save the draft and get a new quote to check availability, settings and cost." in source
    assert "patchHostedVideoModel(onPatch, edit, event.target.value)" in source
    # R28 B2: the six static suggestions are replaced by the registry list (GET /studio/model-options).
    assert "HOSTED_VIDEO_MODEL_SUGGESTIONS" not in source
    assert "Suggested OpenRouter video model · catalog suggestion" not in source
    assert 'id: "vpc-suggested-video-model"' not in source
    assert 'api.get(API + "/model-options")' in source
    assert 'api.post(API + "/model-settings", body)' in source
    assert 'h(ModelPicker, { key: "cloud:" + hostedVideoJob(request, parameters)' in source
    assert 'location: "cloud", current: model' in source
    assert "patchHostedVideoChoice(onPatch, edit, id, result.cloud_parameters)" in source
    assert "disabled: !row.runnable" in source
    for model in (
        "google/veo-3.1-fast",
        "google/veo-3.1-lite",
        "alibaba/wan-3.0",
        "bytedance/seedance-2.0-fast",
        "bytedance/seedance-2.0",
        "runway/gen-4.5",
    ):
        assert model not in source


def test_hosted_model_suggestion_and_custom_override_use_the_same_patch_shape():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node required to execute the shared model patch helper")
    source = (ROOT / "ui/dist/production/page.mjs").read_text(
        encoding="utf-8"
    )
    helper = source[
        source.index("function patchHostedVideoModel(") : source.index("function voiceChoices(")
    ]
    script = """
const obj = (value) => value && typeof value === "object" && !Array.isArray(value) ? value : {};
let selected, custom;
HELPER
patchHostedVideoModel((value) => { selected = value; }, {parameters:{resolution:"720p",aspect_ratio:"9:16"}}, "alibaba/wan-3.0");
patchHostedVideoModel((value) => { custom = value; }, {parameters:{resolution:"720p",aspect_ratio:"9:16"}}, "vendor/custom-video");
process.stdout.write(JSON.stringify({selected,custom}));
""".replace("HELPER", helper)
    result = subprocess.run(
        [node, "--input-type=module", "-e", script],
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(result.stdout) == {
        "selected": {
            "parameters": {
                "model": "alibaba/wan-3.0",
                "resolution": "720p",
                "aspect_ratio": "9:16",
            }
        },
        "custom": {
            "parameters": {
                "model": "vendor/custom-video",
                "resolution": "720p",
                "aspect_ratio": "9:16",
            }
        },
    }

