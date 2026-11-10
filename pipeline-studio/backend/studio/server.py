#!/usr/bin/env python3
"""Signed KiroCrew adapter for the pipeline-owned visual studio contract.

Moved from Video Pipeline Studio 0.3.8 (backend/server.py) into Pipeline Studio
2.0.0, which mounts it at /api/studio/ through backend/studio_bridge.py. Changed
on the move, nothing else: the app name and version, the config folder (the
app's data/ folder) and the pipeline root, which falls back to Pipeline Studio's
own repository setting when no PIPELINE_ROOT alias names one.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import mimetypes
import os
import re
import signal
import stat
import subprocess
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from uuid import uuid4

sys.dont_write_bytecode = True

APP_NAME = "pipeline-studio"
APP_VERSION = "2.2.0"
DEFAULT_PORT = 9183
PROXY_HEADER = "X-KiroCrew-Proxy"
MAX_BODY_BYTES = 256 * 1024
MAX_HELPER_OUTPUT_BYTES = 2 * 1024 * 1024
MAX_MEDIA_BYTES = 256 * 1024 * 1024
STREAM_CHUNK = 1024 * 1024  # R31 L11: media responses go out in pieces of at most 1 MiB
MAX_PREVIEW_BYTES = 8 * 1024 * 1024
EXPORT_CHUNK_BYTES = 1024 * 1024
EXPORT_SCHEMA_VERSION = 1
SESSION_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
UUID_HEX = re.compile(r"[0-9a-f]{32}\Z")
MODEL_SETTINGS_KEYS = frozenset({"model_id", "job", "from_model", "spec_id", "overrides", "cloud_parameters"})
# R29 storyboard + compare routes (CONTRACT R29-v1.1).
PROJECT_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}\Z")
ITEM_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")
MODEL_ID = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}(?:/[A-Za-z0-9][A-Za-z0-9._-]{0,63})?\Z"
)
_SAFE_SEGMENT = r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}"
RECIPE_ID = re.compile(r"(?:recipe:)?" + _SAFE_SEGMENT + r"\Z")
RELATIVE_PATH = re.compile(_SAFE_SEGMENT + r"(?:/" + _SAFE_SEGMENT + r")*\Z")
MAX_RELATIVE_PATH = 512
RUN_ID = re.compile(r"(?:run|studio):[A-Za-z0-9][A-Za-z0-9_-]{0,95}\Z")
_APPROVAL_NAME = r"(?:[A-Za-z0-9][A-Za-z0-9._-]*/)*[A-Za-z0-9][A-Za-z0-9._-]*\.json\Z"
APPROVAL_PATH = re.compile(r"workspace/private/(?:image|video)-approvals/" + _APPROVAL_NAME)
PROVIDER_APPROVAL_PATHS = {
    "openrouter_image": re.compile(r"workspace/private/image-approvals/" + _APPROVAL_NAME),
    "openrouter_video": re.compile(r"workspace/private/video-approvals/" + _APPROVAL_NAME),
}
STORYBOARD_STAGES = ("frames", "motion", "in_between", "voice_scratch", "voice_final", "music")
# R31 T6: the per-shot asset chip write (the engine's storyboard_project SHOT_RE and asset ids).
SHOT_ID = re.compile(r"s[0-9]{2,4}[a-z]{1,2}\Z")
ASSET_ID = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,46}[a-z0-9])?\Z")
SHOT_ASSET_USES = ("reference", "prompt", "none")
COMPARE_JOBS = ("t2i", "edit", "i2v", "t2v")
MAX_SEED = 2**31 - 1
HELPER_TIMEOUT_S = 60
# R29 F: a real LLM scene decompose can outlast the 60 s helper bound (W2-S hand-off 2).
DECOMPOSE_HELPER_TIMEOUT_S = 300
# R29 F: the one structured refusal that keeps a status outside 400/404/409 (W2-S hand-off 1).
PASSTHROUGH_502_ERRORS = frozenset({"decomposer_failed"})
STRUCTURED_HELPER_ACTIONS = frozenset(
    {
        "storyboard-list",
        "storyboard-read",
        "storyboard-create",
        "storyboard-edit",
        "storyboard-plan",
        "storyboard-generate",
        "storyboard-retake",
        "compare-list",
        "compare-read",
        "compare-plan",
        "compare-start",
        "compare-use",
        "asset-list",  # R30 A: the Assets view's read (configs/assets), called directly
        "storyboard-shot-asset",  # R31 T6: a shot's asset chip on/off, through the session runner
        "voice-consent-status",  # R31 A9: voice assets' consent status, read only, called directly
        # R31 Q: gates + the A/V review queue (moved from the repo dashboard), called directly
        "gate-list",
        "gate-decide",
        "review-queue-list",
        "review-queue-decide",
        # R31 P10: the asset write route (through the session runner) and the publish
        # draft, drafts read and upload (the upload only behind its setting + confirmation)
        "asset-create",
        "asset-reuse",
        "publish-draft",
        "publish-draft-list",
        "publish-upload",
        "packaging-build",  # R31 P10 fix round 1: one run's packaging, through the session runner
        # R31 L11 (G29): the analytics view: list the exports Luis placed (direct, read) and
        # normalize one (through the session runner, a write); never the network.
        "analytics-list",
        "analytics-normalize",
        "optical-shaders-list",
        "optical-shaders-apply",
        "voice-profiles-list",
        "multiplane-tiers-list",
        "visemes-catalog",
        "episode-manifest-template",
    }
)
# R31 P10: publishing. The upload route is OFF unless data/config.json holds exactly
# "youtube_upload_enabled": true; when on, each post spends one confirmation minted for
# the exact draft sha256 the page showed (5 minutes, one post).
PUBLISH_UPLOAD_TIMEOUT_S = 1800  # one resumable upload plus the publisher's 900 s processing poll
PACKAGING_BUILD_TIMEOUT_S = 300  # one local LM Studio answer (the engine bounds its writer call at 240 s)
PACKAGING_BUILD_KEYS = ("run_id", "platform", "brief", "timeline")
UPLOAD_SETTING = "youtube_upload_enabled"
CONFIRMATION_TTL_S = 300
MAX_CONFIRMATIONS = 64
UPLOAD_OFF = {"error": "publish_off",
              "detail": "YouTube upload is off. Turning it on is Luis's decision: set \"youtube_upload_enabled\": "
                        "true in the app's data/config.json; each post then needs its own confirmation of the exact "
                        "draft sha256."}
PUBLISH_DRAFT_KEYS = ("run_id", "platform", "title", "thumbnail", "video", "thumbnail_file", "captions", "facts",
                      "editorial", "template", "voice", "rights", "completion")
_CONFIRM_LOCK = threading.Lock()
_CONFIRMATIONS: dict[str, tuple[str, str, float]] = {}
ANALYTICS_EXPORT = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._()-]{0,119}\.csv\Z")  # = the engine's rule
# R31 Q: the gate and review-queue routes' identifiers (the engine re-checks every one).
GATE_SESSION_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z")
GATE_ACTIONS = ("continue", "modify", "reject")
MAX_GATE_TEXT = 2000
REVIEW_ENTRY_ID = re.compile(r"[a-z0-9][a-z0-9._-]{1,127}\Z")
QUEUE_DECISION_KEYS = frozenset(
    {"entry_id", "decision", "reason", "review_modes", "visual_observations", "audio_gates", "retake_scope"}
)
_LEGACY_HELPER_ACTIONS = (
    "snapshot", "validate", "save", "recover-check", "retake-check", "video-quote",
    "cloud-check", "ai-models", "ai-propose", "model-options", "model-settings",
    "media-list", "media-bind",  # R29 W2-S: the local-media routes; media-bind only reads and hashes, so direct
)
APP_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("PIPELINE_STUDIO_DATA_DIR") or APP_ROOT / "data")
CONFIG_PATH = DATA_DIR / "studio-config.json"
# Pipeline Studio's own repository (data/config.json "repo", else $PIPELINE_STUDIO_REPO),
# set by backend/studio_bridge.py: the pipeline root when no PIPELINE_ROOT alias names one.
STUDIO_REPO: Path | None = None
_CONFIG_V1_FIELDS = {"schema_version", "pipeline_root", "python", "session_id"}
_CONFIG_V2_FIELDS = _CONFIG_V1_FIELDS | {"runtimes"}
_REPLAY_LOCK = threading.Lock()
_REPLAY_CACHE: dict[str, float] = {}


class ApiError(Exception):
    def __init__(self, status: int, message: str, body: dict | None = None):
        super().__init__(message)
        self.status = status
        self.message = message
        # R29: a structured error body for the storyboard / compare routes;
        # every other route keeps the plain {"error": message} body.
        self.body = body


def canonical_json(value: object) -> str:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        )
    except (TypeError, ValueError, RecursionError) as error:
        raise ApiError(400, "request must be finite JSON") from error


def verify_proxy_signature(
    header: str,
    *,
    method: str,
    target: str,
    body: bytes,
    secret: str,
    now: float | None = None,
) -> bool:
    if not secret or not isinstance(header, str):
        return False
    parts = header.split(":")
    if len(parts) != 2 or not (parts[0].isascii() and parts[0].isdigit()) or HEX64.fullmatch(parts[1]) is None:
        return False
    timestamp = int(parts[0])
    current = time.time() if now is None else now
    if abs(current - timestamp) > 60:
        return False
    body_sha256 = hashlib.sha256(body).hexdigest()
    message = f"{timestamp}:{method}:{target}:{body_sha256}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, parts[1])


def _studio_config() -> dict:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(CONFIG_PATH, flags)
    except FileNotFoundError:
        return {}
    except OSError as error:
        raise ApiError(503, "studio-config.json must be an unlinked regular file") from error
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise ApiError(503, "studio-config.json must be an unlinked regular file")
        if not 0 < before.st_size <= 16 * 1024:
            raise ApiError(503, "studio-config.json must be between 1 byte and 16 KiB")
        chunks = []
        remaining = before.st_size
        while remaining:
            chunk = os.read(descriptor, remaining)
            if not chunk:
                raise ApiError(503, "studio-config.json changed while reading")
            chunks.append(chunk)
            remaining -= len(chunk)
        after = os.fstat(descriptor)
        if (
            before.st_dev,
            before.st_ino,
            before.st_size,
            before.st_mtime_ns,
        ) != (
            after.st_dev,
            after.st_ino,
            after.st_size,
            after.st_mtime_ns,
        ):
            raise ApiError(503, "studio-config.json changed while reading")
        raw = b"".join(chunks)
    finally:
        os.close(descriptor)

    def unique_object(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError("duplicate key")
            value[key] = item
        return value

    def reject_nonfinite(_value):
        raise ValueError("nonfinite value")

    try:
        value = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_nonfinite,
        )
    except (UnicodeError, ValueError, RecursionError) as error:
        raise ApiError(503, "studio-config.json must be strict JSON") from error
    if not isinstance(value, dict) or type(value.get("schema_version")) is not int:
        raise ApiError(503, "studio-config.json has unknown or missing fields")
    version = value["schema_version"]
    expected = _CONFIG_V1_FIELDS if version == 1 else _CONFIG_V2_FIELDS if version == 2 else None
    if expected is None:
        raise ApiError(503, "unsupported studio-config.json schema")
    if set(value) != expected:
        raise ApiError(503, "studio-config.json has unknown or missing fields")
    for field in ("pipeline_root", "python"):
        item = value[field]
        if not isinstance(item, str) or not item.strip():
            raise ApiError(503, f"studio-config.json {field} must be a non-empty string")
        if not Path(item).expanduser().is_absolute():
            raise ApiError(503, f"studio-config.json {field} must be absolute")
    session_id = value["session_id"]
    if not isinstance(session_id, str) or (
        session_id and SESSION_ID.fullmatch(session_id) is None
    ):
        raise ApiError(503, "studio-config.json session_id is invalid")
    if version == 2:
        _validate_runtime_shape(value["runtimes"])
    return value


def _validate_runtime_shape(value) -> None:
    if not isinstance(value, dict) or set(value) - {"blender", "comfyui"}:
        raise ApiError(503, "studio-config.json runtimes has unsupported fields")
    if "comfyui" in value:
        item = value["comfyui"]
        if not isinstance(item, dict) or set(item) != {"host", "port", "input_root"}:
            raise ApiError(503, "studio-config.json ComfyUI runtime is malformed")
        if item["host"] != "127.0.0.1":
            raise ApiError(503, "studio-config.json ComfyUI host must be 127.0.0.1")
        if type(item["port"]) is not int or not 1 <= item["port"] <= 65535:
            raise ApiError(503, "studio-config.json ComfyUI port is invalid")
        if not isinstance(item["input_root"], str) or not Path(item["input_root"]).expanduser().is_absolute():
            raise ApiError(503, "studio-config.json ComfyUI input_root must be absolute")
    if "blender" in value:
        item = value["blender"]
        if not isinstance(item, dict) or set(item) != {"executable"}:
            raise ApiError(503, "studio-config.json Blender runtime is malformed")
        if not isinstance(item["executable"], str) or not Path(item["executable"]).expanduser().is_absolute():
            raise ApiError(503, "studio-config.json Blender executable must be absolute")


def _configured_runtimes() -> dict:
    value = _studio_config()
    runtimes = value.get("runtimes", {})
    _validate_runtime_shape(runtimes)
    return runtimes


def _setting(environment: str, field: str) -> str:
    override = os.environ.get(environment, "")
    if override.strip():
        return override
    value = _studio_config().get(field, "")
    return value if isinstance(value, str) else ""


def consume_proxy_signature(header: str, *, now: float | None = None) -> bool:
    current = time.time() if now is None else now
    with _REPLAY_LOCK:
        expired = [key for key, seen in _REPLAY_CACHE.items() if current - seen > 60]
        for key in expired:
            del _REPLAY_CACHE[key]
        if header in _REPLAY_CACHE or len(_REPLAY_CACHE) >= 4096:
            return False
        _REPLAY_CACHE[header] = current
    return True


def _configured_root() -> Path:
    value = _setting("PIPELINE_ROOT", "pipeline_root")
    alias = bool(value)
    if not value and STUDIO_REPO is not None:
        value = str(STUDIO_REPO)
    if not value:
        raise ApiError(503, "PIPELINE_ROOT is not configured")
    supplied = Path(value).expanduser()
    if not supplied.is_absolute():
        raise ApiError(503, "PIPELINE_ROOT must be absolute")
    try:
        root = supplied.resolve(strict=True)
    except OSError as error:
        raise ApiError(503, "PIPELINE_ROOT is unavailable") from error
    if root != supplied or not root.is_dir():
        raise ApiError(503, "PIPELINE_ROOT must be an unlinked project directory")
    for relative in ("tools/studio_control.py", "tools/session_workspace.py"):
        member = root / relative
        if member.is_symlink() or not member.is_file():
            raise ApiError(503, f"configured pipeline is missing {relative}")
    if alias and STUDIO_REPO is not None:
        try:
            same = Path(STUDIO_REPO).expanduser().resolve(strict=True) == root
        except OSError:
            same = False
        if not same:
            raise ApiError(503, "PIPELINE_ROOT and Pipeline Studio's repository name different folders")
    return root


def _configured_python() -> str:
    value = _setting("STUDIO_PYTHON", "python")
    if not value and STUDIO_REPO is not None:
        value = sys.executable
    if not value:
        raise ApiError(503, "STUDIO_PYTHON is not configured")
    path = Path(value).expanduser()
    if not path.is_absolute() or not path.is_file() or not os.access(path, os.X_OK):
        raise ApiError(503, "STUDIO_PYTHON must name an existing executable")
    return str(path)


def _configured_session() -> str:
    value = _setting("STUDIO_SESSION_ID", "session_id")
    if SESSION_ID.fullmatch(value) is None:
        raise ApiError(503, "STUDIO_SESSION_ID is required for save and run")
    return value


def _parse_json_values(raw: bytes) -> list[dict]:
    if len(raw) > MAX_HELPER_OUTPUT_BYTES:
        raise ApiError(502, "studio helper output exceeded its bound")
    try:
        text = raw.decode("utf-8")
    except UnicodeError as error:
        raise ApiError(502, "studio helper returned non-UTF-8 output") from error
    decoder = json.JSONDecoder()
    values = []
    offset = 0
    while True:
        while offset < len(text) and text[offset].isspace():
            offset += 1
        if offset == len(text):
            break
        try:
            value, offset = decoder.raw_decode(text, offset)
        except json.JSONDecodeError as error:
            raise ApiError(502, "studio helper returned malformed JSON") from error
        if not isinstance(value, dict):
            raise ApiError(502, "studio helper response must be a JSON object")
        values.append(value)
    if not values:
        raise ApiError(502, "studio helper returned no JSON response")
    return values


def _helper_argv(action: str, payload: dict, *, via_runner: bool) -> tuple[list[str], Path]:
    if action not in _LEGACY_HELPER_ACTIONS and action not in STRUCTURED_HELPER_ACTIONS:
        raise ApiError(500, "unsupported studio helper action")
    root = _configured_root()
    python = _configured_python()
    encoded = canonical_json(payload)
    helper = [
        python,
        str(root / "tools/studio_control.py"),
        action,
        "--payload",
        encoded,
        "--runtime-config",
        canonical_json(_configured_runtimes()),
    ]
    if not via_runner:
        return helper, root
    runner = [
        python,
        "tools/session_workspace.py",
        "run",
        "--session",
        _configured_session(),
        "--",
    ]
    return runner + helper, root


def _helper_environment() -> dict[str, str]:
    permitted = {"HOME", "LANG", "LC_ALL", "LC_CTYPE", "PATH", "TMPDIR"}
    environment = {key: value for key, value in os.environ.items() if key in permitted}
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    session = _setting("STUDIO_SESSION_ID", "session_id")
    if session:
        if SESSION_ID.fullmatch(session) is None:
            raise ApiError(503, "STUDIO_SESSION_ID is invalid")
        environment["STUDIO_SESSION_ID"] = session
    return environment


def _launch_environment(cloud_authority: bool) -> dict[str, str]:
    if type(cloud_authority) is not bool:
        raise ApiError(500, "cloud launch authority state is invalid")
    environment = _helper_environment()
    if cloud_authority:
        key = os.environ.get("OPENROUTER_API_KEY")
        if key is None:
            raise ApiError(503, "OpenRouter credential is unavailable for cloud launch")
        if (
            not isinstance(key, str)
            or not key
            or len(key) > 4096
            or any(character in key for character in ("\r", "\n", "\0"))
        ):
            raise ApiError(503, "OpenRouter credential is malformed")
        environment["OPENROUTER_API_KEY"] = key
    return environment


def _run_assistant_helper(argv, root, environment):
    """Own and reap the runner/helper process group if the app deadline expires."""
    process = subprocess.Popen(
        argv, cwd=root, env=environment, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
    )
    try:
        stdout, stderr = process.communicate(timeout=60)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.communicate(timeout=5)
        raise ApiError(502, "local assistant helper timed out; server completion is unknown, do not automatically retry") from None
    return subprocess.CompletedProcess(argv, process.returncode, stdout, stderr)

def _helper_timeout(action: str, payload: dict) -> int:
    source = payload.get("source") if isinstance(payload, dict) else None
    if action == "storyboard-create" and isinstance(source, dict) and source.get("kind") == "decompose":
        return DECOMPOSE_HELPER_TIMEOUT_S
    if action == "publish-upload":
        return PUBLISH_UPLOAD_TIMEOUT_S
    if action == "packaging-build":
        return PACKAGING_BUILD_TIMEOUT_S
    return HELPER_TIMEOUT_S


def invoke_helper(action: str, payload: dict, *, via_runner: bool = False) -> dict:
    argv, root = _helper_argv(action, payload, via_runner=via_runner)
    environment = _helper_environment()
    try:
        result = _run_assistant_helper(argv, root, environment) if action == "ai-propose" else subprocess.run(
            argv,
            cwd=root,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=_helper_timeout(action, payload),
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ApiError(502, f"studio {action} helper failed to complete") from error
    if len(result.stdout) > MAX_HELPER_OUTPUT_BYTES or len(result.stderr) > MAX_HELPER_OUTPUT_BYTES:
        raise ApiError(502, "studio helper output exceeded its bound")
    values = _parse_json_values(result.stdout)
    response = values[0]
    if via_runner:
        if (
            len(values) != 2
            or set(values[1]) != {"session_evidence", "returncode"}
            or values[1]["returncode"] != result.returncode
        ):
            raise ApiError(502, "session runner receipt is missing or malformed")
    elif len(values) != 1:
        raise ApiError(502, "studio helper returned ambiguous JSON")
    if result.returncode:
        message = response.get("error")
        if action in STRUCTURED_HELPER_ACTIONS and isinstance(message, str) and message:
            raise _structured_helper_error(response)
        raise ApiError(409, message if isinstance(message, str) else f"studio {action} rejected")
    if "error" in response:
        raise ApiError(502, "studio helper returned an error with success status")
    return response


def _preflight_launch(
    root: Path,
    draft_id: str,
    runtime_config: dict,
    approvals=None,
) -> dict:
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        from pipeline.studio_control import prepare_draft_launch

        admission = prepare_draft_launch(
            root,
            draft_id,
            approvals,
            runtime_config=runtime_config,
            probe_live=True,
        )
    except OSError as error:
        raise ApiError(
            409, "saved studio draft is unavailable or invalid"
        ) from error
    except (ImportError, ValueError, KeyError, TypeError) as error:
        message = str(error).strip()
        raise ApiError(
            409,
            message if message else "saved studio draft is unavailable or invalid",
        ) from error
    if not admission["execution"]["enabled"]:
        raise ApiError(409, admission["execution"]["reason"])
    return admission


def _reap_detached(process) -> None:
    wait = getattr(process, "wait", None)
    if not callable(wait):
        return

    def _wait() -> None:
        try:
            wait()
        except Exception:
            pass

    threading.Thread(target=_wait, name=f"studio-reap-{getattr(process, 'pid', 'x')}", daemon=True).start()


def launch_run(draft_id: str, approvals=None) -> dict:
    if not isinstance(draft_id, str) or UUID_HEX.fullmatch(draft_id) is None:
        raise ApiError(400, "draft_id must be a saved studio draft id")
    root = _configured_root()
    python = _configured_python()
    session = _configured_session()
    runtime_config = _configured_runtimes()
    admission = (
        _preflight_launch(root, draft_id, runtime_config)
        if approvals is None
        else _preflight_launch(root, draft_id, runtime_config, approvals)
    )
    run_id = uuid4().hex
    child_payload = {"draft_id": draft_id, "run_id": run_id}
    if approvals is not None:
        child_payload["approvals"] = approvals
    payload = canonical_json(child_payload)
    argv = [
        python,
        "tools/session_workspace.py",
        "run",
        "--session",
        session,
        "--",
        python,
        str(root / "tools/studio_control.py"),
        "run",
        "--payload",
        payload,
        "--runtime-config",
        canonical_json(runtime_config),
    ]
    try:
        process = subprocess.Popen(
            argv,
            cwd=root,
            env=_launch_environment(
                bool(admission and admission.get("authorities"))
            ),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        _reap_detached(process)
    except OSError as error:
        raise ApiError(502, "studio run could not be submitted") from error
    return {"run_id": "studio:" + run_id, "status": "submitted"}


def _recovery_payload(payload: dict) -> dict:
    fields = {"source_run_id", "failed_node_id", "failure_sha256"}
    if not isinstance(payload, dict) or set(payload) != fields:
        raise ApiError(400, "recover requires source_run_id, failed_node_id and failure_sha256")
    source_run_id = payload["source_run_id"]
    if not isinstance(source_run_id, str) or ":" not in source_run_id:
        raise ApiError(400, "source_run_id is invalid")
    namespace, source_name = source_run_id.split(":", 1)
    if namespace not in {"run", "studio"} or re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}", source_name
    ) is None:
        raise ApiError(400, "source_run_id is invalid")
    if (
        not isinstance(payload["failed_node_id"], str)
        or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}", payload["failed_node_id"])
        is None
    ):
        raise ApiError(400, "failed_node_id is invalid")
    if (
        not isinstance(payload["failure_sha256"], str)
        or HEX64.fullmatch(payload["failure_sha256"]) is None
    ):
        raise ApiError(400, "failure_sha256 is invalid")
    return payload


def launch_recovery(payload: dict) -> dict:
    request = _recovery_payload(payload)
    checked = invoke_helper("recover-check", request)
    if checked.get("eligible") is not True:
        reason = checked.get("reason")
        raise ApiError(
            409,
            reason if isinstance(reason, str) else "recovery request is not eligible",
        )
    if (
        checked.get("source_run_id") != request["source_run_id"]
        or checked.get("failed_node_id") != request["failed_node_id"]
        or checked.get("failure_sha256") != request["failure_sha256"]
    ):
        raise ApiError(409, "recovery request identity changed during preflight")
    root = _configured_root()
    python = _configured_python()
    session = _configured_session()
    runtime_config = _configured_runtimes()
    run_id = uuid4().hex
    helper_payload = canonical_json({**request, "run_id": run_id})
    argv = [
        python,
        "tools/session_workspace.py",
        "run",
        "--session",
        session,
        "--",
        python,
        str(root / "tools/studio_control.py"),
        "recover",
        "--payload",
        helper_payload,
        "--runtime-config",
        canonical_json(runtime_config),
    ]
    try:
        process = subprocess.Popen(
            argv,
            cwd=root,
            env=_helper_environment(),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        _reap_detached(process)
    except OSError as error:
        raise ApiError(502, "studio recovery could not be submitted") from error
    return {
        "run_id": "studio:" + run_id,
        "status": "submitted",
        **request,
        "run": {
            "id": "studio:" + run_id,
            "label": "Recovery of " + request["failed_node_id"],
            "status": "submitted",
            "nodes": [],
            "outputs": [],
            "completed_nodes": 0,
            "total_nodes": 0,
            "node_percent": None,
            "elapsed_seconds": None,
            "recovery_origin": {
                "source_run_id": request["source_run_id"],
                "failed_nodes": [request["failed_node_id"]],
                "production_approved": False,
            },
        },
    }


def _retake_payload(payload: dict) -> dict:
    fields = {"source_run_id", "draft_id", "selected_node_id"}
    if not isinstance(payload, dict) or set(payload) != fields:
        raise ApiError(
            400,
            "retake requires source_run_id, draft_id and selected_node_id",
        )
    source_run_id = payload["source_run_id"]
    if not isinstance(source_run_id, str) or ":" not in source_run_id:
        raise ApiError(400, "source_run_id is invalid")
    namespace, source_name = source_run_id.split(":", 1)
    if namespace not in {"run", "studio"} or re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}", source_name
    ) is None:
        raise ApiError(400, "source_run_id is invalid")
    if (
        not isinstance(payload["draft_id"], str)
        or UUID_HEX.fullmatch(payload["draft_id"]) is None
    ):
        raise ApiError(400, "draft_id is invalid")
    if (
        not isinstance(payload["selected_node_id"], str)
        or re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}", payload["selected_node_id"]
        )
        is None
    ):
        raise ApiError(400, "selected_node_id is invalid")
    return payload


def launch_retake(payload: dict) -> dict:
    request = _retake_payload(payload)
    checked = invoke_helper("retake-check", request)
    if checked.get("eligible") is not True:
        reason = checked.get("reason")
        raise ApiError(
            409,
            reason if isinstance(reason, str) else "retake is not eligible",
        )
    if any(checked.get(field) != request[field] for field in request):
        raise ApiError(409, "retake request identity changed during preflight")
    pins = (
        "source_header_sha256",
        "source_result_sha256",
        "draft_workflow_sha256",
        "draft_record_sha256",
        "retake_sha256",
    )
    if any(
        not isinstance(checked.get(field), str)
        or HEX64.fullmatch(checked[field]) is None
        for field in pins
    ):
        raise ApiError(409, "retake preflight omitted an exact identity")
    if (
        checked.get("changed_nodes") != [request["selected_node_id"]]
        or not isinstance(checked.get("regenerate_nodes"), list)
        or request["selected_node_id"] not in checked["regenerate_nodes"]
        or not isinstance(checked.get("imported_nodes"), list)
    ):
        raise ApiError(409, "retake scope changed during preflight")
    kind = checked.get("retake_kind")
    if kind not in ("voice", "visual", "editor", "retained_visual", "still"):
        raise ApiError(409, "retake preflight omitted a supported kind")
    root = _configured_root()
    python = _configured_python()
    session = _configured_session()
    runtime_config = _configured_runtimes()
    run_id = uuid4().hex
    helper_request = {
        **request,
        "run_id": run_id,
        **{field: checked[field] for field in pins},
    }
    argv = [
        python,
        "tools/session_workspace.py",
        "run",
        "--session",
        session,
        "--",
        python,
        str(root / "tools/studio_control.py"),
        "retake",
        "--payload",
        canonical_json(helper_request),
        "--runtime-config",
        canonical_json(runtime_config),
    ]
    try:
        process = subprocess.Popen(
            argv,
            cwd=root,
            env=_helper_environment(),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        _reap_detached(process)
    except OSError as error:
        raise ApiError(502, "studio retake could not be submitted") from error
    run_identity = "studio:" + run_id
    return {
        "run_id": run_identity,
        "status": "submitted",
        **request,
        "run": {
            "id": run_identity,
            "label": {"visual": "Shot retake", "voice": "Voice retake", "editor": "Edit rebuild", "retained_visual": "Local shot replacement", "still": "Still image"}[kind],
            "status": "submitted",
            "nodes": [],
            "outputs": [],
            "completed_nodes": 0,
            "total_nodes": 0,
            "node_percent": None,
            "elapsed_seconds": None,
            "retake_origin": {
                "retake_kind": kind,
                "source_run_id": request["source_run_id"],
                "selected_nodes": [request["selected_node_id"]],
                "changed_nodes": checked["changed_nodes"],
                "regenerate_nodes": checked["regenerate_nodes"],
                "imported_nodes": checked["imported_nodes"],
                "retake_sha256": checked["retake_sha256"],
                "production_approved": False,
            },
        },
    }


# ---------------------------------------------------------------------------
# R29: storyboard + compare routes (CONTRACT R29-v1.1). Top-level shape only;
# deep op and plan validation is the pipeline helper's.
# ---------------------------------------------------------------------------


def _invalid(detail: str) -> ApiError:
    return ApiError(400, detail, body={"error": "invalid_request", "detail": detail})


def _structured_helper_error(response: dict) -> ApiError:
    """Answer a refusing R29 helper with its status and only the allowed keys."""
    status = response.get("status")
    passthrough_502 = status == 502 and response["error"] in PASSTHROUGH_502_ERRORS
    if type(status) is not int or (status not in (400, 404, 409) and not passthrough_502):
        status = 409
    body = {"error": response["error"]}
    if isinstance(response.get("detail"), str):
        body["detail"] = response["detail"]
    revision = response.get("revision")
    if type(revision) is int and revision >= 0:
        body["revision"] = revision
    missing = response.get("missing")
    if isinstance(missing, list) and all(isinstance(item, str) for item in missing):
        body["missing"] = missing
    return ApiError(status, body.get("detail", body["error"]), body=body)


def _object(value, field: str, required, optional=()) -> dict:
    if not isinstance(value, dict):
        raise _invalid(f"{field} must be a JSON object")
    missing = set(required) - set(value)
    unknown = set(value) - set(required) - set(optional)
    if missing:
        raise _invalid(f"{field} is missing {', '.join(sorted(missing))}")
    if unknown:
        raise _invalid(f"{field} has unknown field {', '.join(sorted(unknown))}")
    return value


def _matching(value, pattern: re.Pattern, field: str) -> str:
    if not isinstance(value, str) or pattern.fullmatch(value) is None:
        raise _invalid(f"{field} is invalid")
    return value


def _bounded_text(value, field: str, limit: int) -> str:
    if not isinstance(value, str) or len(value) > limit:
        raise _invalid(f"{field} must be text of at most {limit} characters")
    return value


def _whole(value, field: str, low: int, high: int | None = None) -> int:
    if type(value) is not int or value < low or (high is not None and value > high):
        bound = f"{low}..{high}" if high is not None else f">= {low}"
        raise _invalid(f"{field} must be an integer {bound}")
    return value


def _relative_path(value, field: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) > MAX_RELATIVE_PATH
        or RELATIVE_PATH.fullmatch(value) is None
    ):
        raise _invalid(f"{field} must be a safe relative path")
    return value


def _approvals(value, key_pattern: re.Pattern, field: str) -> dict:
    """One {path, sha256} approval reference per cloud call; no approve-all."""
    if not isinstance(value, dict) or len(value) > 100:
        raise _invalid(f"{field} must map at most 100 ids to approval references")
    for key, reference in value.items():
        _matching(key, key_pattern, f"{field} key")
        _object(reference, f"{field}[{key}]", ("path", "sha256"))
        path = reference["path"]
        if (
            not isinstance(path, str)
            or len(path) > MAX_RELATIVE_PATH
            or APPROVAL_PATH.fullmatch(path) is None
        ):
            raise _invalid(f"{field}[{key}] path must be a canonical approval file")
        _matching(reference["sha256"], HEX64, f"{field}[{key}] sha256")
    return value


def _storyboard_create_payload(payload: dict) -> dict:
    _object(payload, "storyboard create", ("project", "title", "source"))
    _matching(payload["project"], PROJECT_ID, "project")
    _bounded_text(payload["title"], "title", 200)
    source = payload["source"]
    kind = source.get("kind") if isinstance(source, dict) else None
    if kind == "empty":
        _object(source, "source", ("kind",))
    elif kind == "recipe":
        _object(source, "source", ("kind", "recipe_id"))
        _matching(source["recipe_id"], RECIPE_ID, "source recipe_id")
    elif kind == "decomposition":
        _object(source, "source", ("kind", "path"))
        _relative_path(source["path"], "source path")
    elif kind == "decompose":
        _object(source, "source", ("kind", "beats"))
        _bounded_text(source["beats"], "source beats", 20000)
    else:
        raise _invalid("source kind must be empty, recipe, decomposition or decompose")
    return payload


def _storyboard_edit_payload(payload: dict) -> dict:
    _object(payload, "storyboard edit", ("project", "base_revision", "ops"))
    _matching(payload["project"], PROJECT_ID, "project")
    _whole(payload["base_revision"], "base_revision", 0)
    ops = payload["ops"]
    if not isinstance(ops, list) or not 1 <= len(ops) <= 200:
        raise _invalid("ops must be a list of 1 to 200 operations")
    for index, op in enumerate(ops):
        name = op.get("op") if isinstance(op, dict) else None
        if not isinstance(name, str) or not 1 <= len(name) <= 64:
            raise _invalid(f"ops[{index}] must be an object with a string op")
    return payload


def _storyboard_plan_payload(payload: dict) -> dict:
    _object(payload, "storyboard plan", ("project", "stage", "scope"))
    _matching(payload["project"], PROJECT_ID, "project")
    if not isinstance(payload["stage"], str) or payload["stage"] not in STORYBOARD_STAGES:
        raise _invalid("stage must be one of " + ", ".join(STORYBOARD_STAGES))
    scope = payload["scope"]
    if not isinstance(scope, list) or len(scope) > 500:
        raise _invalid("scope must be a list of at most 500 item ids")
    for item in scope:
        _matching(item, ITEM_ID, "scope item")
    return payload


def _storyboard_shot_asset_payload(payload: dict) -> dict:
    _object(payload, "storyboard shot-asset", ("project", "base_revision", "shot", "asset", "use"))
    _matching(payload["project"], PROJECT_ID, "project")
    _whole(payload["base_revision"], "base_revision", 0)
    _matching(payload["shot"], SHOT_ID, "shot")
    _matching(payload["asset"], ASSET_ID, "asset")
    if not isinstance(payload["use"], str) or payload["use"] not in SHOT_ASSET_USES:
        raise _invalid("use must be one of " + ", ".join(SHOT_ASSET_USES))
    return payload


def _asset_create_payload(payload: dict) -> dict:
    """POST /studio/assets/create: exactly {asset: <asset object>}; the engine validates the asset."""
    if set(payload) != {"asset"} or not isinstance(payload["asset"], dict):
        raise _invalid("assets create takes exactly asset (an asset object)")
    return payload


def _asset_reuse_payload(payload: dict) -> dict:
    """POST /studio/assets/reuse: exactly {asset, agents_may_reuse: true|false}."""
    _object(payload, "assets reuse", ("asset", "agents_may_reuse"))
    _matching(payload["asset"], ASSET_ID, "asset")
    if type(payload["agents_may_reuse"]) is not bool:
        raise _invalid("agents_may_reuse must be true or false")
    return payload


def _packaging_build_payload(payload: dict) -> dict:
    """POST /studio/packaging/build: exactly run_id, platform, brief and timeline; the engine checks each one."""
    if set(payload) != set(PACKAGING_BUILD_KEYS):
        raise _invalid("packaging build takes exactly run_id, platform, brief and timeline")
    return payload


def _publish_draft_payload(payload: dict) -> dict:
    """POST /studio/publish/draft: exactly the draft fields; the engine checks each one."""
    if set(payload) != set(PUBLISH_DRAFT_KEYS):
        raise _invalid("publish draft takes exactly " + ", ".join(PUBLISH_DRAFT_KEYS[:-1]) + " and "
                       + PUBLISH_DRAFT_KEYS[-1])
    return payload


def _analytics_normalize_payload(payload: dict) -> dict:
    """POST /studio/analytics/normalize: exactly one export file name (the engine re-checks it)."""
    _object(payload, "analytics normalize", ("export",))
    _matching(payload["export"], ANALYTICS_EXPORT, "export")
    return payload


def _optical_shader_apply_payload(payload: dict) -> dict:
    """POST /studio/optical-shaders/apply: apply physical optical shader preset to video."""
    _object(payload, "optical shader apply", ("video", "preset"), ("output", "fps"))
    _matching(payload["video"], RELATIVE_PATH, "video")
    if not isinstance(payload["preset"], str):
        raise _invalid("preset must be a string")
    return payload


def _storyboard_generate_payload(payload: dict) -> dict:
    _object(
        payload,
        "storyboard generate",
        ("project", "base_revision", "plan_sha256"),
        ("approvals",),
    )
    _matching(payload["project"], PROJECT_ID, "project")
    _whole(payload["base_revision"], "base_revision", 0)
    _matching(payload["plan_sha256"], HEX64, "plan_sha256")
    if "approvals" in payload:
        _approvals(payload["approvals"], ITEM_ID, "approvals")
    return payload


def _storyboard_retake_payload(payload: dict) -> dict:
    # v1.2: a cloud retake must be approvable (DL4), so approvals are optional
    # and validated exactly like generate's.
    _object(payload, "storyboard retake", ("project", "base_revision", "item"), ("approvals",))
    _matching(payload["project"], PROJECT_ID, "project")
    _whole(payload["base_revision"], "base_revision", 0)
    _matching(payload["item"], ITEM_ID, "item")
    if "approvals" in payload:
        _approvals(payload["approvals"], ITEM_ID, "approvals")
    return payload


def _compare_plan_payload(payload: dict) -> dict:
    _object(
        payload,
        "compare plan",
        ("job", "prompt", "seed", "reference", "model_ids"),
        ("negative_prompt", "target"),
    )
    if not isinstance(payload["job"], str) or payload["job"] not in COMPARE_JOBS:
        raise _invalid("job must be one of " + ", ".join(COMPARE_JOBS))
    _bounded_text(payload["prompt"], "prompt", 4000)
    if "negative_prompt" in payload:
        _bounded_text(payload["negative_prompt"], "negative_prompt", 4000)
    _whole(payload["seed"], "seed", 0, MAX_SEED)
    reference = payload["reference"]
    if reference is not None:
        _object(reference, "reference", ("run_id", "path", "sha256"))
        _matching(reference["run_id"], RUN_ID, "reference run_id")
        _relative_path(reference["path"], "reference path")
        _matching(reference["sha256"], HEX64, "reference sha256")
    model_ids = payload["model_ids"]
    if not isinstance(model_ids, list) or not 1 <= len(model_ids) <= 8:
        raise _invalid("model_ids must be a list of 1 to 8 model ids")
    for model_id in model_ids:
        _matching(model_id, MODEL_ID, "model_ids entry")
    if len(set(model_ids)) != len(model_ids):
        raise _invalid("model_ids must not repeat a model")
    if "target" in payload:
        target = _object(payload["target"], "target", ("project", "item"))
        _matching(target["project"], PROJECT_ID, "target project")
        _matching(target["item"], ITEM_ID, "target item")
    return payload


def _compare_start_payload(payload: dict) -> dict:
    _object(payload, "compare start", ("compare_id", "plan_sha256"), ("approvals",))
    _matching(payload["compare_id"], UUID_HEX, "compare_id")
    _matching(payload["plan_sha256"], HEX64, "plan_sha256")
    if "approvals" in payload:
        _approvals(payload["approvals"], MODEL_ID, "approvals")
    return payload


def _compare_use_payload(payload: dict) -> dict:
    _object(payload, "compare use", ("compare_id", "model_id"))
    _matching(payload["compare_id"], UUID_HEX, "compare_id")
    _matching(payload["model_id"], MODEL_ID, "model_id")
    return payload


def _helper_batch(response: dict) -> dict:
    """Check the helper's {batch_id, drafts, queued} before acting on it."""
    malformed = ApiError(502, "studio helper returned a malformed batch")
    if set(response) != {"batch_id", "drafts", "queued"}:
        raise malformed
    if not isinstance(response["batch_id"], str) or UUID_HEX.fullmatch(response["batch_id"]) is None:
        raise malformed
    drafts = response["drafts"]
    if not isinstance(drafts, list) or not 1 <= len(drafts) <= 500:
        raise malformed
    seen = set()
    for draft in drafts:
        if not isinstance(draft, dict) or set(draft) != {"draft_id", "approvals"}:
            raise malformed
        draft_id = draft["draft_id"]
        if not isinstance(draft_id, str) or UUID_HEX.fullmatch(draft_id) is None or draft_id in seen:
            raise malformed
        seen.add(draft_id)
        approvals = draft["approvals"]
        if approvals is None:
            continue
        if not isinstance(approvals, dict):
            raise malformed
        for provider, reference in approvals.items():
            pattern = PROVIDER_APPROVAL_PATHS.get(provider)
            if (
                pattern is None
                or not isinstance(reference, dict)
                or set(reference) != {"path", "sha256"}
                or not isinstance(reference["path"], str)
                or pattern.fullmatch(reference["path"]) is None
                or not isinstance(reference["sha256"], str)
                or HEX64.fullmatch(reference["sha256"]) is None
            ):
                raise malformed
    queued = response["queued"]
    if not isinstance(queued, list) or len(queued) > 500 or any(
        not isinstance(item, str)
        or (ITEM_ID.fullmatch(item) is None and MODEL_ID.fullmatch(item) is None)
        for item in queued
    ):
        raise malformed
    return response


def launch_batch(action: str, request: dict) -> dict:
    """Save a batch through the helper, preflight every draft, spawn one runner."""
    root = _configured_root()
    python = _configured_python()
    session = _configured_session()
    runtime_config = _configured_runtimes()
    batch = _helper_batch(invoke_helper(action, request, via_runner=True))
    admissions = [
        _preflight_launch(root, draft["draft_id"], runtime_config)
        if draft["approvals"] is None
        else _preflight_launch(root, draft["draft_id"], runtime_config, draft["approvals"])
        for draft in batch["drafts"]
    ]
    # Cloud authority comes only from the server's own admissions, never from
    # anything the helper says about the batch.
    environment = _launch_environment(
        any(bool(admission and admission.get("authorities")) for admission in admissions)
    )
    argv = [
        python,
        "tools/session_workspace.py",
        "run",
        "--session",
        session,
        "--",
        python,
        str(root / "tools/studio_control.py"),
        "batch-run",
        "--payload",
        canonical_json({"batch_id": batch["batch_id"]}),
        "--runtime-config",
        canonical_json(runtime_config),
    ]
    try:
        process = subprocess.Popen(
            argv,
            cwd=root,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        _reap_detached(process)
    except OSError as error:
        raise ApiError(502, "studio batch could not be submitted") from error
    return {"batch_id": batch["batch_id"], "status": "submitted", "queued": batch["queued"]}


STUDIO_POST_ROUTES = {
    "/studio/storyboard/create": ("storyboard-create", _storyboard_create_payload, "write"),
    "/studio/storyboard/edit": ("storyboard-edit", _storyboard_edit_payload, "write"),
    "/studio/storyboard/plan": ("storyboard-plan", _storyboard_plan_payload, "read"),
    "/studio/storyboard/generate": ("storyboard-generate", _storyboard_generate_payload, "batch"),
    "/studio/storyboard/retake": ("storyboard-retake", _storyboard_retake_payload, "batch"),
    "/studio/storyboard/shot-asset": ("storyboard-shot-asset", _storyboard_shot_asset_payload, "write"),
    "/studio/compare/plan": ("compare-plan", _compare_plan_payload, "write"),
    "/studio/compare/start": ("compare-start", _compare_start_payload, "batch"),
    "/studio/compare/use": ("compare-use", _compare_use_payload, "write"),
    "/studio/assets/create": ("asset-create", _asset_create_payload, "write"),  # R31 P10
    "/studio/assets/reuse": ("asset-reuse", _asset_reuse_payload, "write"),  # R31 P10
    "/studio/publish/draft": ("publish-draft", _publish_draft_payload, "write"),  # R31 P10
    "/studio/packaging/build": ("packaging-build", _packaging_build_payload, "write"),  # R31 P10 fix round 1
    "/studio/analytics/normalize": ("analytics-normalize", _analytics_normalize_payload, "write"),  # R31 L11
}
STUDIO_GET_ROUTES = {
    # route: (query key, pattern, list action, read action, read payload field)
    "/studio/storyboard": ("project", PROJECT_ID, "storyboard-list", "storyboard-read", "project"),
    "/studio/compare": ("compare", UUID_HEX, "compare-list", "compare-read", "compare_id"),
}


def _gate_decision_payload(payload: dict) -> dict:
    """POST /studio/gates/decide: exactly session_id, request_id, action, optional text."""
    if not {"session_id", "request_id", "action"} <= set(payload) <= {"session_id", "request_id", "action", "text"}:
        raise _invalid("gate decision takes session_id, request_id and action, with optional text")
    _matching(payload["session_id"], GATE_SESSION_ID, "session_id")
    _matching(payload["request_id"], UUID_HEX, "request_id")
    if payload["action"] not in GATE_ACTIONS:
        raise _invalid("action must be continue, modify or reject")
    if "text" in payload and (not isinstance(payload["text"], str) or len(payload["text"]) > MAX_GATE_TEXT):
        raise _invalid("text must be a string of at most 2000 characters")
    return payload


def _queue_decision_payload(payload: dict) -> dict:
    """POST /studio/review-queue/decide: the seven fields the engine's review queue records."""
    entry = payload.get("entry_id")
    if set(payload) != QUEUE_DECISION_KEYS or not isinstance(entry, str) or REVIEW_ENTRY_ID.fullmatch(entry) is None:
        raise _invalid("review decision takes entry_id, decision, reason, review_modes, "
                       "visual_observations, audio_gates and retake_scope")
    return payload


def _review_queue_query(target: str) -> dict:
    """GET /studio/review-queue: no query lists every candidate; one entry_id reads one."""
    query = urllib.parse.urlsplit(target).query
    if not query and "?" not in target:
        return {}
    try:
        parsed = urllib.parse.parse_qs(query, keep_blank_values=True, strict_parsing=True)
    except ValueError:
        parsed = {}
    values = parsed.get("entry_id", [])
    if set(parsed) != {"entry_id"} or len(values) != 1 or REVIEW_ENTRY_ID.fullmatch(values[0]) is None:
        raise _invalid("review queue takes no query or one valid entry_id")
    return {"entry_id": values[0]}


def resolve_review_media(entry_id: str) -> tuple[Path, str, int, str]:
    """(path, sha256, bytes, content type) of one validated A/V candidate, from the engine.

    The engine's ``studio_review.review_queue_media`` validates the queue entry and its
    presentation record; it raises ValueError when either does not verify.
    """
    root = _configured_root()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        from pipeline.studio_review import review_queue_media
    except (ImportError, OSError) as error:
        raise ApiError(503, "pipeline review queue resolver is unavailable") from error
    return review_queue_media(root, entry_id)


def publish_upload_enabled() -> bool:
    """True only when the app's data/config.json holds exactly "youtube_upload_enabled": true."""
    path = DATA_DIR / "config.json"
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 64 * 1024:
            return False
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return False
    return isinstance(data, dict) and data.get(UPLOAD_SETTING) is True


def _publish_identity(payload: dict, keys: tuple[str, ...]) -> dict:
    if set(payload) != set(keys):
        raise _invalid("publish " + ("upload" if "confirmation" in keys else "confirm") + " takes exactly "
                       + ", ".join(keys))
    _matching(payload["draft_id"], UUID_HEX, "draft_id")
    _matching(payload["draft_sha256"], HEX64, "draft_sha256")
    if "confirmation" in keys:
        _matching(payload["confirmation"], UUID_HEX, "confirmation")
    return payload


def publish_confirm(payload: dict) -> dict:
    """Mint one confirmation for the exact draft sha256, after re-reading the draft's bytes."""
    if not publish_upload_enabled():
        raise ApiError(403, UPLOAD_OFF["detail"], body=dict(UPLOAD_OFF))
    _publish_identity(payload, ("draft_id", "draft_sha256"))
    current = invoke_helper("publish-draft-list", {"draft_id": payload["draft_id"]})
    if current.get("sha256") != payload["draft_sha256"]:
        detail = "the draft's bytes no longer hash to the sha256 shown; read the draft again and confirm it"
        raise ApiError(409, detail, body={"error": "draft_changed", "detail": detail})
    token = uuid4().hex
    now = time.time()
    with _CONFIRM_LOCK:
        for key in [
            key
            for key, (existing_draft, existing_sha, expiry) in _CONFIRMATIONS.items()
            if expiry <= now or (existing_draft, existing_sha) == (payload["draft_id"], payload["draft_sha256"])
        ]:
            del _CONFIRMATIONS[key]
        if len(_CONFIRMATIONS) >= MAX_CONFIRMATIONS:
            raise ApiError(429, "too many open confirmations")
        _CONFIRMATIONS[token] = (payload["draft_id"], payload["draft_sha256"], now + CONFIRMATION_TTL_S)
    return {"confirmation": token, "draft_id": payload["draft_id"], "draft_sha256": payload["draft_sha256"],
            "expires_in_s": CONFIRMATION_TTL_S,
            "message": "Confirmed this exact draft for one post. Post it within 5 minutes, or confirm again."}


def publish_upload(payload: dict) -> dict:
    """Post one draft: off unless enabled; spends its one confirmation before any helper runs."""
    if not publish_upload_enabled():
        raise ApiError(403, UPLOAD_OFF["detail"], body=dict(UPLOAD_OFF))
    _publish_identity(payload, ("draft_id", "draft_sha256", "confirmation"))
    with _CONFIRM_LOCK:
        held = _CONFIRMATIONS.pop(payload["confirmation"], None)
    if held is None or held[2] <= time.time() or held[:2] != (payload["draft_id"], payload["draft_sha256"]):
        detail = "each post needs a fresh confirmation of this exact draft and sha256"
        raise ApiError(409, detail, body={"error": "confirmation_required", "detail": detail})
    return invoke_helper("publish-upload", {"draft_id": payload["draft_id"], "draft_sha256": payload["draft_sha256"]},
                         via_runner=True)


def _publish_drafts_query(target: str) -> dict:
    """GET /studio/publish/drafts: no query lists the drafts; one draft_id reads one."""
    query = urllib.parse.urlsplit(target).query
    if not query and "?" not in target:
        return {}
    try:
        parsed = urllib.parse.parse_qs(query, keep_blank_values=True, strict_parsing=True)
    except ValueError:
        parsed = {}
    values = parsed.get("draft_id", [])
    if set(parsed) != {"draft_id"} or len(values) != 1 or UUID_HEX.fullmatch(values[0]) is None:
        raise _invalid("publish drafts takes no query or one draft_id (32 lowercase hex)")
    return {"draft_id": values[0]}


def studio_post(route: str, payload: dict) -> dict:
    action, validate, mode = STUDIO_POST_ROUTES[route]
    request = validate(payload)
    if mode == "batch":
        return launch_batch(action, request)
    return invoke_helper(action, request, via_runner=mode == "write")


def studio_get(route: str, target: str) -> dict:
    key, pattern, list_action, read_action, field = STUDIO_GET_ROUTES[route]
    query = urllib.parse.urlsplit(target).query
    if not query:
        return invoke_helper(list_action, {})
    try:
        parsed = urllib.parse.parse_qs(query, keep_blank_values=True, strict_parsing=True)
    except ValueError as error:
        raise _invalid("malformed query") from error
    if set(parsed) != {key} or len(parsed[key]) != 1:
        raise _invalid(f"query takes exactly one {key}")
    return invoke_helper(read_action, {field: _matching(parsed[key][0], pattern, key)})


def _query_one(target: str) -> dict[str, str]:
    query = urllib.parse.urlsplit(target).query
    try:
        parsed = urllib.parse.parse_qs(query, keep_blank_values=True, strict_parsing=True)
    except ValueError as error:
        raise ApiError(400, "malformed media query") from error
    expected = {"run_id", "path", "sha256"}
    if set(parsed) != expected or any(len(values) != 1 for values in parsed.values()):
        raise ApiError(400, "media requires one run_id, path and sha256")
    result = {key: values[0] for key, values in parsed.items()}
    if not result["run_id"] or not result["path"] or HEX64.fullmatch(result["sha256"]) is None:
        raise ApiError(400, "invalid media identity")
    return result


def _export_chunk_query(target: str) -> dict[str, str]:
    query = urllib.parse.urlsplit(target).query
    try:
        parsed = urllib.parse.parse_qs(query, keep_blank_values=True, strict_parsing=True)
    except ValueError as error:
        raise ApiError(400, "malformed export query") from error
    expected = {"run_id", "path", "sha256", "offset"}
    if set(parsed) != expected or any(len(values) != 1 for values in parsed.values()):
        raise ApiError(400, "export requires one run_id, path, sha256 and offset")
    result = {key: values[0] for key, values in parsed.items()}
    if not result["run_id"] or not result["path"] or HEX64.fullmatch(result["sha256"]) is None:
        raise ApiError(400, "invalid export identity")
    offset = result["offset"]
    if re.fullmatch(r"0|[1-9][0-9]*", offset) is None:
        raise ApiError(400, "export offset must be a canonical non-negative decimal")
    if len(offset) > len(str(MAX_MEDIA_BYTES - 1)):
        raise ApiError(400, "export offset exceeds the supported media bound")
    offset_value = int(offset)
    if offset_value >= MAX_MEDIA_BYTES:
        raise ApiError(400, "export offset exceeds the supported media bound")
    if offset_value % EXPORT_CHUNK_BYTES:
        raise ApiError(400, "export offset must be aligned to the fixed chunk size")
    return result


def resolve_media_request(target: str, *, allow_image: bool = False) -> tuple[Path, str, int]:
    query = _query_one(target)
    root = _configured_root()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        from pipeline.studio_control import resolve_media
    except (ImportError, OSError) as error:
        raise ApiError(503, "pipeline studio media resolver is unavailable") from error
    try:
        path = resolve_media(root, query["run_id"], query["path"], query["sha256"])
    except (OSError, ValueError) as error:
        raise ApiError(404, "media output is unavailable or changed") from error
    if path.is_symlink() or not path.is_file():
        raise ApiError(404, "media output is unavailable")
    try:
        size = path.stat().st_size
    except OSError as error:
        raise ApiError(404, "media output is unavailable") from error
    if not 0 < size <= MAX_MEDIA_BYTES:
        raise ApiError(413, "media output exceeds the streaming bound")
    content_type = mimetypes.guess_type(path.name)[0] or ""
    permitted = content_type.startswith("video/") or content_type.startswith("audio/")
    if allow_image:
        permitted = permitted or content_type.startswith("image/")
    if not permitted:
        raise ApiError(415, "only verified video, audio or preview image outputs are available")
    return path, content_type, size


def resolve_export_chunk_request(
    target: str,
) -> tuple[Path, str, int, dict[str, str], int]:
    query = _export_chunk_query(target)
    split = urllib.parse.urlsplit(target)
    media_target = urllib.parse.urlunsplit(
        (
            split.scheme,
            split.netloc,
            split.path,
            urllib.parse.urlencode(
                {
                    "run_id": query["run_id"],
                    "path": query["path"],
                    "sha256": query["sha256"],
                }
            ),
            "",
        )
    )
    path, content_type, size = resolve_media_request(media_target)
    if not content_type.startswith("video/"):
        raise ApiError(415, "only verified video outputs are exportable")
    offset = int(query["offset"])
    if offset >= size:
        raise ApiError(416, "export offset is outside the verified video")
    return path, content_type, size, query, offset


def _read_verified_export_chunk(
    path: Path, *, size: int, offset: int, expected_sha256: str
) -> bytes:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        raise ApiError(404, "media output is unavailable") from error
    try:
        before = os.fstat(descriptor)
        identity = (
            before.st_dev,
            before.st_ino,
            before.st_size,
            before.st_mtime_ns,
        )
        try:
            path_identity = path.lstat()
        except OSError as error:
            raise ApiError(409, "media output changed before export") from error
        if (
            not stat.S_ISREG(before.st_mode)
            or before.st_nlink != 1
            or before.st_size != size
            or identity
            != (
                path_identity.st_dev,
                path_identity.st_ino,
                path_identity.st_size,
                path_identity.st_mtime_ns,
            )
        ):
            raise ApiError(409, "media output changed before export")
        digest = hashlib.sha256()
        selected = bytearray()
        selected_end = min(offset + EXPORT_CHUNK_BYTES, size)
        position = 0
        while position < size:
            chunk = os.read(descriptor, min(EXPORT_CHUNK_BYTES, size - position))
            if not chunk:
                raise ApiError(409, "media output changed before export")
            digest.update(chunk)
            chunk_end = position + len(chunk)
            overlap_start = max(offset, position)
            overlap_end = min(selected_end, chunk_end)
            if overlap_start < overlap_end:
                selected.extend(chunk[overlap_start - position : overlap_end - position])
            position = chunk_end
        after = os.fstat(descriptor)
        try:
            final_path_identity = path.lstat()
        except OSError as error:
            raise ApiError(409, "media output changed before export") from error
        after_identity = (
            after.st_dev,
            after.st_ino,
            after.st_size,
            after.st_mtime_ns,
        )
        final_identity = (
            final_path_identity.st_dev,
            final_path_identity.st_ino,
            final_path_identity.st_size,
            final_path_identity.st_mtime_ns,
        )
        if (
            digest.hexdigest() != expected_sha256
            or identity != after_identity
            or identity != final_identity
            or len(selected) != selected_end - offset
        ):
            raise ApiError(409, "media output changed before export")
        return bytes(selected)
    finally:
        os.close(descriptor)


def build_export_chunk_response(target: str) -> dict:
    path, content_type, size, query, offset = resolve_export_chunk_request(target)
    chunk = _read_verified_export_chunk(
        path,
        size=size,
        offset=offset,
        expected_sha256=query["sha256"],
    )
    next_offset = offset + len(chunk)
    return {
        "schema_version": EXPORT_SCHEMA_VERSION,
        "run_id": query["run_id"],
        "path": query["path"],
        "sha256": query["sha256"],
        "bytes": size,
        "mime_type": content_type,
        "offset": offset,
        "next_offset": next_offset,
        "complete": next_offset == size,
        "chunk_sha256": hashlib.sha256(chunk).hexdigest(),
        "data_base64": base64.b64encode(chunk).decode("ascii"),
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "VideoPipelineControl/0.2"

    def log_message(self, fmt: str, *args) -> None:
        if os.environ.get("VPC_VERBOSE"):
            super().log_message(fmt, *args)

    def _send_json(self, status: int, payload: dict) -> None:
        body = canonical_json(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, error: ApiError) -> None:
        body = error.body if error.body is not None else {"error": error.message}
        self._send_json(error.status, body)

    def _read_body(self) -> bytes:
        header = self.headers.get("Content-Length")
        if header is None or not (header.isascii() and header.isdigit()):
            raise ApiError(411, "a decimal Content-Length is required")
        length = int(header)
        if not 0 < length <= MAX_BODY_BYTES:
            raise ApiError(413, "request body must be between 1 byte and 256 KiB")
        body = self.rfile.read(length)
        if len(body) != length:
            raise ApiError(400, "request body ended before Content-Length")
        return body

    def _json_object(self, body: bytes) -> dict:
        def unique_object(pairs):
            value = {}
            for key, item in pairs:
                if key in value:
                    raise ValueError("duplicate JSON key")
                value[key] = item
            return value

        def reject_nonfinite(_value):
            raise ValueError("nonfinite JSON value")

        try:
            value = json.loads(
                body.decode("utf-8"),
                object_pairs_hook=unique_object,
                parse_constant=reject_nonfinite,
            )
        except (UnicodeError, ValueError, RecursionError) as error:
            raise ApiError(400, "request body must be strict JSON") from error
        if not isinstance(value, dict):
            raise ApiError(400, "request body must be a JSON object")
        canonical_json(value)
        return value

    def _authorized(self, body: bytes) -> bool:
        secret = os.environ.get("KIROCREW_PROXY_SECRET", "")
        if not secret:
            raise ApiError(503, "proxy authentication is not configured")
        header = self.headers.get(PROXY_HEADER, "")
        valid = verify_proxy_signature(
            header,
            method=self.command,
            target=self.path,
            body=body,
            secret=secret,
        )
        if valid and self.command == "POST":
            valid = consume_proxy_signature(header)
        return valid

    def _route(self) -> str:
        path = urllib.parse.urlsplit(self.path).path.rstrip("/") or "/"
        for prefix in (f"/apps/{APP_NAME}/api", "/api"):
            if path == prefix or path.startswith(prefix + "/"):
                return path[len(prefix):] or "/"
        return path

    def do_GET(self) -> None:  # noqa: N802
        route = self._route()
        if route == "/health":
            self._send_json(200, {"ok": True, "app": APP_NAME, "version": APP_VERSION})
            return
        try:
            if not self._authorized(b""):
                raise ApiError(401, "invalid proxy signature")
            if route == "/studio/snapshot":
                self._send_json(200, invoke_helper("snapshot", {}))
            elif route == "/studio/ai-models":
                response = invoke_helper("ai-models", {})
                self._send_json(200, response)
            elif route == "/studio/model-options":
                self._send_json(200, invoke_helper("model-options", {}))
            elif route == "/studio/local-videos":
                self._send_json(200, invoke_helper("media-list", {}))
            elif route == "/studio/media":
                self._send_media()
            elif route == "/studio/media-data":
                self._send_media_data()
            elif route == "/studio/export-chunk":
                self._send_export_chunk()
            elif route in STUDIO_GET_ROUTES:
                self._send_json(200, studio_get(route, self.path))
            elif route == "/studio/assets":
                if urllib.parse.urlsplit(self.path).query or "?" in self.path:
                    raise _invalid("assets takes no query")
                self._send_json(200, invoke_helper("asset-list", {}))
            elif route == "/studio/voice-consent":
                # Read only: no route records or changes consent (Luis writes the asset file).
                if urllib.parse.urlsplit(self.path).query or "?" in self.path:
                    raise _invalid("voice-consent takes no query")
                self._send_json(200, invoke_helper("voice-consent-status", {}))
            elif route == "/studio/analytics":
                # R31 L11: read only; the exports are files Luis placed, nothing is fetched.
                if urllib.parse.urlsplit(self.path).query or "?" in self.path:
                    raise _invalid("analytics takes no query")
                self._send_json(200, invoke_helper("analytics-list", {}))
            elif route == "/studio/optical-shaders":
                if urllib.parse.urlsplit(self.path).query or "?" in self.path:
                    raise _invalid("optical-shaders takes no query")
                self._send_json(200, invoke_helper("optical-shaders-list", {}))
            elif route == "/studio/voice-profiles":
                if urllib.parse.urlsplit(self.path).query or "?" in self.path:
                    raise _invalid("voice-profiles takes no query")
                self._send_json(200, invoke_helper("voice-profiles-list", {}))
            elif route == "/studio/multiplane-tiers":
                if urllib.parse.urlsplit(self.path).query or "?" in self.path:
                    raise _invalid("multiplane-tiers takes no query")
                self._send_json(200, invoke_helper("multiplane-tiers-list", {}))
            elif route == "/studio/visemes-catalog":
                if urllib.parse.urlsplit(self.path).query or "?" in self.path:
                    raise _invalid("visemes-catalog takes no query")
                self._send_json(200, invoke_helper("visemes-catalog", {}))
            elif route == "/studio/episode-manifest-template":
                if urllib.parse.urlsplit(self.path).query or "?" in self.path:
                    raise _invalid("episode-manifest-template takes no query")
                self._send_json(200, invoke_helper("episode-manifest-template", {}))
            elif route == "/studio/gates":
                if urllib.parse.urlsplit(self.path).query or "?" in self.path:
                    raise _invalid("gates takes no query")
                self._send_json(200, invoke_helper("gate-list", {}))
            elif route == "/studio/review-queue":
                self._send_json(200, invoke_helper("review-queue-list", _review_queue_query(self.path)))
            elif route == "/studio/review-queue/media":
                self._send_review_media()
            elif route == "/studio/publish/drafts":
                response = invoke_helper("publish-draft-list", _publish_drafts_query(self.path))
                self._send_json(200, {**response, "upload_enabled": publish_upload_enabled()})
            else:
                raise ApiError(404, "unknown studio endpoint")
        except ApiError as error:
            self._send_error(error)
        except Exception:
            self._send_error(ApiError(500, "unexpected studio backend failure"))

    def do_POST(self) -> None:  # noqa: N802
        try:
            body = self._read_body()
            if not self._authorized(body):
                raise ApiError(401, "invalid proxy signature")
            payload = self._json_object(body)
            route = self._route()
            if route == "/studio/validate":
                response = invoke_helper("validate", payload)
            elif route == "/studio/ai-propose":
                response = invoke_helper("ai-propose", payload, via_runner=True)
            elif route == "/studio/local-video":
                response = invoke_helper("media-bind", payload)
            elif route == "/studio/model-settings":
                if not {"model_id", "job"} <= set(payload) <= MODEL_SETTINGS_KEYS or (
                    "spec_id" in payload and not isinstance(payload["spec_id"], str)
                ):
                    raise ApiError(400, "model settings take model_id and job, with optional from_model, spec_id, overrides and cloud_parameters")
                response = invoke_helper("model-settings", payload)
            elif route == "/studio/save":
                response = invoke_helper("save", payload, via_runner=True)
            elif route == "/studio/video-quote":
                if set(payload) != {"draft_id"} or not isinstance(payload["draft_id"], str) or UUID_HEX.fullmatch(payload["draft_id"]) is None:
                    raise ApiError(400, "video quote requires exactly a saved draft_id")
                response = invoke_helper("video-quote", payload)
            elif route == "/studio/cloud-check":
                if set(payload) != {"draft_id", "approvals"}:
                    raise ApiError(400, "cloud check requires exactly draft_id and approvals")
                response = invoke_helper("cloud-check", payload)
            elif route == "/studio/start":
                if set(payload) not in ({"draft_id"}, {"draft_id", "approvals"}):
                    raise ApiError(400, "start requires draft_id with optional approvals")
                response = launch_run(payload["draft_id"], payload.get("approvals"))
            elif route == "/studio/recover":
                response = launch_recovery(payload)
            elif route == "/studio/retake":
                response = launch_retake(payload)
            elif route == "/studio/gates/decide":
                response = invoke_helper("gate-decide", _gate_decision_payload(payload))
            elif route == "/studio/review-queue/decide":
                response = invoke_helper("review-queue-decide", _queue_decision_payload(payload))
            elif route == "/studio/publish/confirm":
                response = publish_confirm(payload)
            elif route == "/studio/publish/upload":
                response = publish_upload(payload)
            elif route == "/studio/optical-shaders/apply":
                response = invoke_helper("optical-shaders-apply", _optical_shader_apply_payload(payload))
            elif route in STUDIO_POST_ROUTES:
                response = studio_post(route, payload)
            else:
                raise ApiError(404, "unknown studio endpoint")
            self._send_json(200, response)
        except ApiError as error:
            self._send_error(error)
        except Exception:
            self._send_error(ApiError(500, "unexpected studio backend failure"))

    def do_PUT(self) -> None:  # noqa: N802
        self._send_error(ApiError(405, "method not allowed"))

    def _send_media_data(self) -> None:
        path, content_type, size = resolve_media_request(self.path, allow_image=True)
        if size > MAX_PREVIEW_BYTES:
            raise ApiError(413, "media preview exceeds 8 MiB")
        expected = _query_one(self.path)["sha256"]
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(path, flags)
        except OSError as error:
            raise ApiError(404, "media output is unavailable") from error
        try:
            before = os.fstat(descriptor)
            if before.st_size != size or not 0 < before.st_size <= MAX_PREVIEW_BYTES:
                raise ApiError(409, "media output changed before preview")
            chunks = []
            digest = hashlib.sha256()
            remaining = size
            while remaining:
                chunk = os.read(descriptor, min(1024 * 1024, remaining))
                if not chunk:
                    raise ApiError(409, "media output changed before preview")
                chunks.append(chunk)
                digest.update(chunk)
                remaining -= len(chunk)
            after = os.fstat(descriptor)
            if (
                digest.hexdigest() != expected
                or (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
                != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
            ):
                raise ApiError(409, "media output changed before preview")
        finally:
            os.close(descriptor)
        encoded = base64.b64encode(b"".join(chunks)).decode("ascii")
        self._send_json(
            200,
            {
                "data_url": f"data:{content_type};base64,{encoded}",
                "mime_type": content_type,
                "bytes": size,
                "sha256": expected,
            },
        )

    def _send_export_chunk(self) -> None:
        self._send_json(200, build_export_chunk_response(self.path))


    def _send_review_media(self) -> None:
        """The exact bytes of one validated A/V review candidate (R31 Q)."""
        query = urllib.parse.urlsplit(self.path).query
        try:
            parsed = urllib.parse.parse_qs(query, keep_blank_values=True, strict_parsing=True) if query else {}
        except ValueError:
            parsed = {}
        values = parsed.get("entry_id", [])
        if set(parsed) != {"entry_id"} or len(values) != 1 or REVIEW_ENTRY_ID.fullmatch(values[0]) is None:
            raise ApiError(400, "review media requires one valid entry_id")
        try:
            path, expected, size, content_type = resolve_review_media(values[0])
        except ValueError as error:
            raise ApiError(404, "review candidate is unavailable or changed") from error
        if not 0 < size <= MAX_MEDIA_BYTES:
            raise ApiError(413, "media output exceeds the streaming bound")
        if not (content_type.startswith("video/") or content_type.startswith("audio/")):
            raise ApiError(415, "only verified video or audio candidates are reviewable")
        self._stream_verified(path, content_type, size, expected)

    def _send_media(self) -> None:
        path, content_type, size = resolve_media_request(self.path)
        expected = _query_one(self.path)["sha256"]
        self._stream_verified(path, content_type, size, expected)

    def _stream_verified(self, path: Path, content_type: str, size: int, expected: str) -> None:
        """Stream ``path`` only if its bytes hash to ``expected``, holding at most two chunks.

        R31 L11: chapter masters reach 256 MiB, so nothing keeps the whole file. Pass one hashes
        the file; a mismatch answers 409 before any byte is sent. Pass two re-reads the same
        descriptor and sends it in ``STREAM_CHUNK`` pieces while hashing again, holding back the
        last piece until that hash and the file identity still match. A file that changed in
        between is cut short (``close_connection``, ``_stream_aborted``) with its last piece
        unsent, so a complete response is always exactly the verified bytes.
        """
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        try:
            descriptor = os.open(path, flags)
        except OSError as error:
            raise ApiError(404, "media output is unavailable") from error
        try:
            before = os.fstat(descriptor)
            if before.st_size != size or not 0 < before.st_size <= MAX_MEDIA_BYTES:
                raise ApiError(409, "media output changed before streaming")
            identity = (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
            digest = hashlib.sha256()
            remaining = size
            while remaining:
                chunk = os.read(descriptor, min(STREAM_CHUNK, remaining))
                if not chunk:
                    raise ApiError(409, "media output changed before streaming")
                digest.update(chunk)
                remaining -= len(chunk)
            after = os.fstat(descriptor)
            if digest.hexdigest() != expected or (
                    after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns) != identity:
                raise ApiError(409, "media output changed before streaming")
            os.lseek(descriptor, 0, os.SEEK_SET)
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(size))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            digest, held, remaining = hashlib.sha256(), None, size
            while remaining:
                chunk = os.read(descriptor, min(STREAM_CHUNK, remaining))
                if not chunk:
                    break
                digest.update(chunk)
                remaining -= len(chunk)
                if held is not None:
                    self.wfile.write(held)
                held = chunk
            after = os.fstat(descriptor)
            if remaining or digest.hexdigest() != expected or (
                    after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns) != identity:
                self.close_connection = True
                self._stream_aborted = "media output changed while streaming"
                return
            self.wfile.write(held)
        finally:
            os.close(descriptor)


def main() -> None:
    port_value = os.environ.get("PORT", str(DEFAULT_PORT))
    if not port_value.isdigit() or not 1 <= int(port_value) <= 65535:
        raise SystemExit("PORT must be between 1 and 65535")
    server = ThreadingHTTPServer(("127.0.0.1", int(port_value)), Handler)
    print(f"[{APP_NAME}] backend on 127.0.0.1:{server.server_address[1]}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
