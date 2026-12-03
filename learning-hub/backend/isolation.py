"""Read-only, fail-closed preflight for native course chat. No global config edits.

This verifies the app admission path; it is not an OS sandbox for every course
file or a replacement for host-wide admission checks on other chat endpoints.
"""
from __future__ import annotations
import copy
import json
import os
import sys
from pathlib import Path

try:
    from .course_catalog import COURSES as _COURSES
except ImportError:  # fixed app-local direct launch
    from course_catalog import COURSES as _COURSES
COURSES = frozenset(_COURSES)
KNOWLEDGE_TOOL = "@kirocrew-core/local_knowledge_search"
class IsolationError(ValueError):
    pass

_APP_SKILL_URIS = frozenset(
    f"skill://~/.kiro/crew/skills/learning-hub/{skill}/SKILL.md"
    for skill in ("course-tutor", "learning-protocol")
)

def _own_skill_resources_only(resources) -> bool:
    """True when *resources* is empty/absent or holds only this app's own course skills."""
    if resources is None:
        return True
    if not isinstance(resources, list):
        return False
    if any(not isinstance(uri, str) for uri in resources):
        return False
    if len(set(resources)) != len(resources):
        return False
    return set(resources) <= _APP_SKILL_URIS

def course_identity(course):
    if course not in COURSES:
        raise IsolationError("Unknown course")
    return f"learning-hub--{course}", f"learning-hub:{course}"

def execution_confined(cfg, backend):
    """Whether this host would actually OS-confine a private member execution.

    Core 0.8.0 removed ``member_memory_auth.private_memory_execution_supported``
    (added in 9481302b5, removed in bc0d2b0cf) and ``sandbox._private_memory_layout``.
    This reproduces the sandbox half of that gate from the sandbox/members APIs
    that remain: the OS mechanism must be activatable and no Kiro-internal
    delegation may bypass it. Returns False (fail closed) on any doubt.
    """
    if sys.platform == "win32":
        return False
    try:
        from kiro_crew import sandbox
        mode = sandbox._clamp_sandbox_mode(cfg.agent.sandbox)
        if mode == "off":
            return False
        if sys.platform == "darwin":
            from kiro_crew.acp_backends import ACP_BACKENDS_INTERNAL_SANDBOX
            if backend in ACP_BACKENDS_INTERNAL_SANDBOX and sandbox.kiro_internal_sandbox_enabled():
                return False
        return sandbox.detect_backend(config_mode=mode) in {"namespace", "sandbox-exec"}
    except Exception:
        return False

def neutralized_spec(spec, ambient):
    """Return an installation candidate, never edit the global MCP registry."""
    result = copy.deepcopy(spec)
    servers = result.setdefault("mcpServers", {})
    granted = {ref[1:] for ref in result.get("tools", []) if isinstance(ref, str) and ref.startswith("@")}
    for name, entry in ambient.items():
        if name not in granted:
            if not isinstance(entry, dict) or not entry.get("command"):
                raise IsolationError("Ambient server cannot be safely neutralized")
            servers[name] = {**copy.deepcopy(entry), "disabled": True}
    return result

def _same_program(actual, expected) -> bool:
    """Whether two command strings name the same interpreter.

    The host materializes the declared ``python3`` as the ``python3.12`` it points
    at, so resolve both before comparing. Everything else about the launch
    (arguments, url, environment) is still compared exactly.
    """
    if not isinstance(actual, str) or not isinstance(expected, str) or not actual or not expected:
        return False
    return os.path.realpath(actual) == os.path.realpath(expected)


NATIVE_COURSE_BACKENDS = frozenset({"", "kiro", "kas", "claude"})


def verify(course, spec, ambient, member, stores, backend, sandbox_supported, expected_launch=None,
           *, knowledge_search=False, host_model=None):
    alias, server = course_identity(course)
    expected = ["@" + server]
    if knowledge_search:
        expected.append(KNOWLEDGE_TOOL)
    if spec.get("name") != alias:
        raise IsolationError("Course native mode name does not match its registered member")
    if backend not in NATIVE_COURSE_BACKENDS:
        raise IsolationError("Course isolation currently requires the Kiro, KAS or Claude Code backend")
    # Existing course pins are authoritative. New course templates run directly on
    # Core 0.13, which refuses to create a member with an installed template's name.
    if member is not None:
        if member.get("kiro_agent") != alias:
            raise IsolationError("Named course member is not registered")
        model = member.get("model")
    else:
        configured = spec.get("model")
        model = host_model if configured in (None, "", "auto") else configured
    if not isinstance(model, str) or not model.strip() or model.strip().lower() == "auto" or model != model.strip():
        raise IsolationError("Select a concrete model for this tutor in Kiro Crew")
    # The OS sandbox gate (``sandbox_supported`` / ``execution_confined``) guarded a
    # PRIVATE member memory store. Host KiroCrew 0.13.x refuses an app session that
    # runs on a member row or any non-shared store as a Bot
    # (``dashboard/slot_ownership.selects_bot_identity`` ->
    # ``execution_context.is_bot_own_execution``), so the tutor now runs on the app's
    # own TEMPLATE agent on the SHARED store and has no private store to OS-confine.
    # ``sandbox_supported`` is kept in the signature (callers still pass it) but no
    # longer refuses: it only ever protected the private store this path no longer uses.
    if spec.get("tools") != expected or spec.get("allowedTools") != expected:
        raise IsolationError("Tutor tool exposure changed; review configuration")
    # A tutor may map ONLY this app's own course skills, each by its skill:// URI
    # under the app's installed skills tree. Every other resource, and any hook, is
    # still refused. The blanket refusal this replaces also rejected the two skills a
    # tutor needs, which made admission unsatisfiable: the app's own installer requires
    # exactly these URIs (prepare_install._resources_ok) and tests/test_family_wiring
    # asserts them. The ambient-exposure refusal is unchanged.
    if spec.get("hooks") or not _own_skill_resources_only(spec.get("resources")):
        raise IsolationError("Tutor must not load ambient resources or hooks")
    servers = spec.get("mcpServers", {})
    own = servers.get(server)
    if not isinstance(own, dict) or own.get("disabled") is True:
        raise IsolationError("Course MCP server missing")
    if expected_launch is None:
        expected_launch = {"command": "python3", "args": [str(Path(__file__).resolve().parents[1] / "mcp/course.py"), "--course", course]}
    if (not _same_program(own.get("command"), expected_launch.get("command"))
            or own.get("args") != expected_launch.get("args")
            or own.get("url") != expected_launch.get("url")
            or (own.get("env") or {}) != (expected_launch.get("env") or {})):
        raise IsolationError("Course MCP launch command changed")
    args = own.get("args", [])
    if not isinstance(args, list) or args[-2:] != ["--course", course]:
        raise IsolationError("Course MCP process is not bound to this course")
    for name in set(ambient) | set(servers):
        if name != server and not (isinstance(servers.get(name), dict) and servers[name].get("disabled") is True):
            raise IsolationError("Ambient MCP server is not disabled for this tutor")
    # Template sessions always use the shared host store. A legacy member's
    # private memory is separate and this route never adopts it.
    return {"agent": alias, "server": server, "memory_store": "", "backend": backend, "model": model}

def _manifest(root):
    path = Path(root) / "app.json"
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 1024 * 1024:
            raise IsolationError("App manifest is not a bounded regular file")
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise IsolationError("App manifest must be an object")
        return data
    except (ValueError, OSError, AttributeError) as exc:
        raise IsolationError("App manifest cannot be verified") from exc


def declared_launch_command(root, course):
    """Match the interpreter shipped by prepare_install, including an explicit owner choice."""
    entry = (_manifest(root).get("mcpServers") or {}).get(course)
    command = entry.get("command") if isinstance(entry, dict) else None
    if command is None:
        return "python3"
    if not isinstance(command, str) or not command.strip():
        raise IsolationError("Course MCP launch command is invalid")
    return command

def _course_backend(course, policy):
    from kiro_crew.members import select_provider_backend

    backend = select_provider_backend("dashboard:learning-" + course, policy.member_acp_backend, policy.acp_backend)
    if backend not in NATIVE_COURSE_BACKENDS:
        if policy.member_acp_backend != "claude":
            raise IsolationError("Configure Claude Code as the member backend to use course tutoring with this gateway")
        # Course templates are not member DMs. Explicitly select the owner's
        # member route and require the host to accept it without degrading.
        backend = "claude"
    if backend == "claude":
        from kiro_crew.agent_sdk.backends import resolve_selected_backend

        if resolve_selected_backend("claude") != "claude":
            raise IsolationError("Claude Code is unavailable for course tutoring under this gateway configuration")
    return backend


def inspect_host(course):
    """Inspect current host configuration through host-owned path/config helpers."""
    from dataclasses import asdict
    from kiro_crew.config.loader import KiroCrewConfig
    from kiro_crew.agent import agent_spec_path
    from kiro_crew.apps.bridges import resolve_stdio_command
    alias, _ = course_identity(course)
    cfg = KiroCrewConfig.load()
    if cfg.agent.provider != "acp":
        raise IsolationError("Course tutoring requires the verified ACP provider")
    member = cfg.agents.get(alias)
    path = agent_spec_path(alias)
    if path is None:
        raise IsolationError("Course agent template unavailable")
    spec = json.loads(Path(path).read_text())
    backend = _course_backend(course, cfg.agent)
    root = Path(__file__).resolve().parents[1]
    if member is None:
        # Only this installed app's tutor may bootstrap without a legacy member.
        installed = json.loads((root / "agents" / f"{course}.json").read_text(encoding="utf-8"))
        if (installed.get("name") != alias or not installed.get("prompt")
                or installed["prompt"] != spec.get("prompt") or installed.get("model") != spec.get("model")):
            raise IsolationError("Registered tutor does not match this app's installed course template")
    expected = resolve_stdio_command({"command": declared_launch_command(root, course), "args": [str(root / "mcp/course.py"), "--course", course]}, app_root=root)
    ambient_path=Path.home()/".kiro/settings/mcp.json"
    try:
        ambient_path.lstat()
    except FileNotFoundError:
        ambient={}
    else:
        if not ambient_path.is_file() or ambient_path.stat().st_size>1024*1024:
            raise IsolationError("Ambient MCP registry is not a bounded regular file")
        try:
            ambient=json.loads(ambient_path.read_text()).get("mcpServers")
        except (ValueError,OSError,AttributeError) as exc:
            raise IsolationError("Ambient MCP registry cannot be verified") from exc
        if not isinstance(ambient,dict) or any(not isinstance(v,dict) for v in ambient.values()):
            raise IsolationError("Ambient MCP registry has invalid entries")
    verified = verify(course, spec, ambient, asdict(member) if member is not None else None,
                      {name: asdict(value) for name, value in cfg.memory_stores.items()},
                      backend, execution_confined(cfg, backend), expected_launch=expected, host_model=cfg.agent.model,
                      knowledge_search=KNOWLEDGE_TOOL in (_manifest(root).get("permissions") or {}).get("mcpTools", []))
    verified["tool_grants"] = tuple(ref for ref in spec["allowedTools"] if ref in spec["tools"])
    if backend == "claude":
        verified["backend_pin"] = "claude"
    member_effort = str(getattr(member, "reasoning_effort", "") or "").strip().lower()
    if member_effort:
        verified["reasoning_effort"] = member_effort
    return verified
