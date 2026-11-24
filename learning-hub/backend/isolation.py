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


def verify(course, spec, ambient, member, stores, backend, sandbox_supported, expected_launch=None):
    alias, server = course_identity(course)
    expected = ["@" + server]
    if spec.get("name") != alias:
        raise IsolationError("Course native mode name does not match its registered member")
    if backend not in ("", "kiro", "kas", "claude"):
        raise IsolationError("Course isolation currently requires the Kiro, KAS or Claude Code backend")
    # The member must carry an explicit, concrete model pin. "auto" is normalized
    # away by chat_runner and would inherit whatever route the host happens to have,
    # so it stays refused.
    #
    # A qualified id (``provider::model``) also selects its own provider and can
    # therefore route outside the member's ACP backend. That was refused because it
    # leaves the private-tutor boundary; it is allowed again on the owner's explicit
    # instruction so a member can be pinned to a provider whose quota is not
    # exhausted while the Kiro account's monthly limit is reached. Every tool-boundary
    # check below (own course server, disabled siblings, exact tool exposure, concrete
    # model) is unchanged, and the model actually used is still whichever provider that
    # id selects.
    model = member.get("model")
    if not isinstance(model, str) or not model.strip() or model.strip().lower() == "auto" or model != model.strip():
        raise IsolationError("Select a concrete model for this course member; inherited or blank routes are not private-tutor compatible")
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
    if member.get("kiro_agent") != alias:
        raise IsolationError("Named course member is not registered")
    # The tutor runs on the app's own TEMPLATE agent on the SHARED memory store, not
    # on the member row's private store: host KiroCrew 0.13.x refuses an app session
    # bound to a member row or a non-shared store. The member row (verified above to
    # exist and name this alias) still carries its own V2 store, which is LEFT
    # UNTOUCHED as the course's history; it is simply no longer what a tutor session
    # runs on. ``memory_store`` is returned as "" (the shared/default store) so the
    # created slot is never stamped with a private store or a member kind.
    return {"agent": alias, "server": server, "memory_store": "", "backend": backend, "model": model}

def declared_launch_command(root, course):
    """The interpreter this installed app declares for the course's MCP server.

    ``prepare_install.py --python`` may write a different interpreter than the
    default ``python3``; admission must expect exactly what the app shipped.
    Arguments stay fixed by ``verify``; only the command is read here.
    """
    path = Path(root) / "app.json"
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 1024 * 1024:
            raise IsolationError("App manifest is not a bounded regular file")
        entry = (json.loads(path.read_text(encoding="utf-8")).get("mcpServers") or {}).get(course)
    except (ValueError, OSError, AttributeError) as exc:
        raise IsolationError("App manifest cannot be verified") from exc
    command = entry.get("command") if isinstance(entry, dict) else None
    if command is None:
        return "python3"
    if not isinstance(command, str) or not command.strip():
        raise IsolationError("Course MCP launch command is invalid")
    return command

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
    if member is None:
        raise IsolationError("Create the private named course member before starting tutoring")
    path = agent_spec_path(alias)
    if path is None:
        raise IsolationError("Course agent template unavailable")
    spec = json.loads(Path(path).read_text())
    from kiro_crew.members import select_provider_backend
    backend = select_provider_backend("dashboard:learning-" + course, cfg.agent.member_acp_backend, cfg.agent.acp_backend)
    root = Path(__file__).resolve().parents[1]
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
    verified = verify(course, spec, ambient, asdict(member),
                      {name: asdict(value) for name, value in cfg.memory_stores.items()},
                      backend, execution_confined(cfg, backend), expected_launch=expected)
    member_effort = str(getattr(member, "reasoning_effort", "") or "").strip().lower()
    if member_effort:
        verified["reasoning_effort"] = member_effort
    return verified
