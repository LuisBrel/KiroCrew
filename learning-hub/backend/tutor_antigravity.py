"""Owner-enabled Antigravity text turns in a dedicated CLI profile."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import shutil
import stat
from tempfile import TemporaryDirectory

PROVIDER = "antigravity-cli"
_PREFIX = PROVIDER + "::"
MODELS = {
    "gemini-4-hydrogen": "Gemini 4 Hydrogen",
    "gemini-4-neon": "Gemini 4 Neon",
}
EFFORT_LEVELS = ("low", "medium", "high", "xhigh")
DEFAULT_EFFORT = "medium"
_TIMEOUT = 95
_MAX_WIRE = 768_000
_ACTIVE = asyncio.Lock()
_SETTINGS = json.dumps({
    "agentMode": "", "allowNonWorkspaceAccess": False, "toolPermission": "strict",
    "modelProvider": "", "useG1Credits": False, "historySize": 0,
    "statusLine": {"enabled": False}, "title": {"enabled": False},
    "permissions": {"allow": [], "ask": [], "deny": [
        f"{action}(*)" for action in
        ("read_file", "write_file", "command", "unsandboxed", "read_url", "execute_url", "mcp")
    ]},
})


class AntigravityTutorError(RuntimeError):
    pass


def is_model(model):
    return isinstance(model, str) and model.startswith(_PREFIX)


def _configuration(config):
    settings = config.get("antigravity_tutor")
    if not isinstance(settings, dict) or not isinstance(settings.get("models"), list):
        return None
    ids = tuple(name for name in MODELS if name in settings["models"])
    home = settings.get("home")
    binary = settings.get("binary") or shutil.which("agy")
    if not (ids and isinstance(home, str) and isinstance(binary, str)):
        return None
    try:
        home, binary = Path(home), Path(binary)
        if not home.is_absolute() or not binary.is_absolute() or home.is_symlink():
            return None
        home = home.resolve(strict=True)
        mode = home.stat()
        if (home == Path.home().resolve() or not home.is_dir() or home == home.parent
                or mode.st_uid != os.getuid() or stat.S_IMODE(mode.st_mode) & 0o077
                or not binary.is_file() or not os.access(binary, os.X_OK)):
            return None
        provider_config = home / ".gemini/config/config.json"
        if provider_config.is_symlink() or not provider_config.is_file() or provider_config.stat().st_size > 4096:
            return None
        if json.loads(provider_config.read_bytes()) != {"plugins": {"swarm": {"enabled": False}}}:
            return None
        # The operator profile contains the CLI login and a disabled Swarm plugin. CLI hooks would fire outside
        # tool permission checking. Refuse them, along with ambient MCP and plugins.
        for path in (".gemini/config", ".gemini/antigravity-cli"):
            base = home / path
            if (home / ".gemini").is_symlink() or base.is_symlink():
                return None
            if any(os.path.lexists(base / name) for name in ("hooks.json", "plugins", "skills", "rules", "agents")):
                return None
            mcp = base / "mcp_config.json"
            if os.path.lexists(mcp):
                if mcp.is_symlink() or not mcp.is_file() or mcp.stat().st_size > 4096:
                    return None
                declared = json.loads(mcp.read_bytes().strip() or b"{}")
                if declared not in ({}, {"mcpServers": {}}):
                    return None
    except (OSError, ValueError, RuntimeError):
        return None
    return binary, home, ids


def choices(config):
    ready = _configuration(config)
    return [] if ready is None else [
        {"model_name": _PREFIX + name, "display_name": MODELS[name], "transport": PROVIDER,
         "description": "Hosted text chat through your Antigravity CLI account.",
         "capability": "chat", "supports_effort": True, **effort_state("")}
        for name in ready[2]
    ]


def effort_state(selected):
    return {"reasoning_effort": selected or "", "default_reasoning_effort": DEFAULT_EFFORT,
            "effort_supported": True, "effort_levels": list(EFFORT_LEVELS)}


def require_model(config, model):
    ready = _configuration(config)
    name = model.removeprefix(_PREFIX) if is_model(model) else ""
    if ready is None or name not in ready[2]:
        raise AntigravityTutorError("This Antigravity Tutor model is unavailable. Check the owner configuration or choose a different model.")
    return (*ready[:2], name)


def require_capacity():
    if _ACTIVE.locked():
        raise AntigravityTutorError("Antigravity is answering another Tutor chat. Wait for it to finish.")


def parse_response(rows, model):
    conversation = None
    result = None
    for row in rows:
        event = row["event"]
        if event == "init":
            init = row["init"]
            conversation_id = row["conversation_id"]
            if conversation or init.get("model") != model or not isinstance(conversation_id, str) or not conversation_id:
                raise AntigravityTutorError("Antigravity did not confirm the requested model.")
            conversation = conversation_id
        elif event == "step_update":
            if row["step_update"].get("step_type") == "tool":
                raise AntigravityTutorError("Antigravity requested a tool during a text-only Tutor turn.")
        elif event == "result":
            if result is not None:
                raise AntigravityTutorError("Antigravity returned multiple results for one Tutor turn.")
            result = row["result"]
    if (not conversation or not isinstance(result, dict) or result.get("conversation_id") != conversation
            or result.get("status") != "SUCCESS" or result.get("num_turns") != 1):
        raise AntigravityTutorError("Antigravity did not complete the turn. Check its sign-in or remaining plan quota.")
    answer = result.get("response")
    if not isinstance(answer, str) or not answer.strip() or len(answer) > 24_000:
        raise AntigravityTutorError("Antigravity returned an empty or oversized Tutor reply.")
    reported = result.get("usage")
    fields = ("input_tokens", "output_tokens", "thinking_tokens", "cache_read_tokens", "total_tokens")
    usage = {key: reported[key] for key in fields if isinstance(reported, dict)
             and type(reported.get(key)) is int and reported[key] >= 0}
    return answer, usage


async def _exchange(process, payload):
    try:
        process.stdin.write(payload)
        await process.stdin.drain()
    finally:
        process.stdin.close()
    rows, size = [], 0
    async for line in process.stdout:
        size += len(line)
        if size > _MAX_WIRE:
            raise AntigravityTutorError("Antigravity exceeded the Tutor response limit.")
        if line.strip():
            row = json.loads(line)
            if row.get("event") == "step_update" and row["step_update"].get("step_type") == "tool":
                raise AntigravityTutorError("Antigravity requested a tool during a text-only Tutor turn.")
            rows.append(row)
    if await process.wait():
        raise AntigravityTutorError("Antigravity did not complete the turn. Check its sign-in or remaining plan quota.")
    return rows


def model_slug(name, effort):
    return f"{name}-{effort or DEFAULT_EFFORT}"


async def reply(config, model, effort, messages):
    binary, home, name = require_model(config, model)
    selected = effort or DEFAULT_EFFORT
    if selected not in EFFORT_LEVELS:
        raise AntigravityTutorError("Choose one of the Antigravity thinking effort levels.")
    content = ("Answer the current Learning Hub Tutor question from the following JSON transcript. The system "
               "row contains Tutor instructions. Prior messages are from this Tutor conversation. Use the "
               "supplied text and respond in chat. Do not call tools.\n" + json.dumps(messages, ensure_ascii=False))
    payload = (json.dumps({"event": "user", "message": {"content": content}}) + "\n").encode()
    if len(payload) > 240_000:
        raise AntigravityTutorError("This turn exceeds the Antigravity Tutor input limit.")
    slug = model_slug(name, selected)
    command = [str(binary), "--model", slug, "--sandbox", "--disable-slash-commands",
               "--settings", _SETTINGS, "--print-timeout", "85s", "--input-format", "stream-json",
               "--output-format", "stream-json"]
    env = {"HOME": str(home), "PATH": os.defpath, "LANG": "en_US.UTF-8"}
    require_capacity()
    async with _ACTIVE:
        with TemporaryDirectory(prefix="lh-antigravity-") as cwd:
            process = await asyncio.create_subprocess_exec(*command, cwd=cwd, env={**env, "TMPDIR": cwd},
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
                limit=_MAX_WIRE)
            try:
                rows = await asyncio.wait_for(_exchange(process, payload), timeout=_TIMEOUT)
                return parse_response(rows, slug)
            except TimeoutError:
                raise AntigravityTutorError("Antigravity took too long to answer.") from None
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                raise AntigravityTutorError("Could not verify the Antigravity Tutor response.") from None
            finally:
                if process.returncode is None:
                    try:
                        process.kill()
                    except ProcessLookupError:
                        pass
                    await process.wait()
