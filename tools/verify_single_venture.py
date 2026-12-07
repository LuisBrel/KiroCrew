#!/usr/bin/env python3
"""Verify the Venture source package. Does not certify native installation."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


APP_ID = "venture-control"
CONDUCTOR = "venture-control-conductor"
UI_ENTRY = "dist/index.mjs"
RESOURCE_COUNTS = {"agents": 23, "skills": 30, "sops": 34}
API_SCOPE = {
    "/api/app-projections/agents",
    "/apps/venture-control/api/projection",
    "/api/apps/venture-control/records",
    "/api/apps/venture-control/workspace",
    "/api/apps/venture-control/permission-probe",
    "/api/apps/venture-control/web-switch",
    "/api/apps/venture-control/views",
    "/api/sel/events",
    "/api/agents/installed",
}
MCP_TOOLS = ("chat_tag_assign", "chat_tag_create", "session_create", "session_send")
HOST_PREFIX = "@kirocrew-dashboard/"
FOLDER_TOOLS = {HOST_PREFIX + tool for tool in ("chat_folder_tree", "chat_folder_create")}
CONDUCTOR_TOOLS = {HOST_PREFIX + tool for tool in MCP_TOOLS} | FOLDER_TOOLS
READ_TOOLS = ["fs_read", "grep", "glob", "thinking"]
GATED_TOOLS = {"fs_write", "execute_bash"}
WEB_TOOLS = {"web_fetch", "web_search"}
WEB_ROLES = frozenset({"research-opportunity-lead", "ux-researcher", "lead-researcher"})
SKILL_URI = re.compile(r"skill://~/\.kiro/crew/skills/venture-control/([a-z0-9-]+)/SKILL\.md")
SKILL_LINE = re.compile(r"^App-local skill references: ([a-z0-9, -]+)\.", re.MULTILINE)

RETIRED_APPLE_COPIES = frozenset({
    "apple-backend-engineer", "apple-frontend-engineer", "apple-qa-release-engineer",
    "apple-design-system-engineer", "ios-engineer", "ipados-engineer", "macos-engineer",
    "watchos-engineer", "visionos-engineer", "widget-app-intents-engineer",
    "principal-apple-architect", "swift-concurrency-reviewer", "apple-security-compliance",
    "apple-ui-ux-designer",
})
RETIRED_0120 = frozenset({
    "product-manager", "technical-product-manager", "specification-agent", "task-graph-planner",
    "apple-planner", "apple-market-researcher", "interaction-designer", "content-designer",
    "accessibility-specialist", "analytics-specialist", "apple-financial-planner",
    "frontend-engineer", "backend-api-engineer", "build-test-engineer",
    "database-migration-engineer", "engineering-platform-lead",
})
RETIRED_0130 = frozenset({
    "integration-engineer", "evaluation-engineer", "performance-reliability-engineer",
    "release-coordinator", "mcp-security-engineer", "project-generator-maintainer",
    "ui-accessibility-reviewer",
})
RETIRED_GROUPS = (
    (RETIRED_APPLE_COPIES, "retired Venture Apple copy is back"),
    (RETIRED_0120 | RETIRED_0130, "retired Venture role is back"),
)


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_manifest(app: Path, manifest: dict) -> None:
    if manifest.get("name") != APP_ID or manifest.get("displayName") != "Venture":
        raise ValueError("wrong package identity")
    for old in ("venture-research", "venture-finance"):
        if (app.parent / old / "app.json").exists():
            raise ValueError(f"a retired standalone manifest still exists: {old}")
    if manifest["ui"]["pages"] != [{"route": f"/apps/{APP_ID}", "label": "Venture", "icon": "Orbit"}]:
        raise ValueError("one Venture page is required")
    if manifest["ui"]["entry"] != UI_ENTRY:
        raise ValueError("invalid App Kit UI-relative entry")
    if manifest.get("platform") != {"os": ["macos", "linux", "windows"]}:
        raise ValueError("unexpected platform support")
    if manifest.get("minKiroCrewVersion") != "0.8.0":
        raise ValueError("reviewed native API floor is missing")
    if manifest["version"] != read(app / "ui/package.json")["version"]:
        raise ValueError("UI/manifest version mismatch")

    permissions = manifest["permissions"]
    api = permissions["api"]
    if not isinstance(api, list) or len(api) != len(API_SCOPE) or set(api) != API_SCOPE:
        raise ValueError("unexpected API scope")
    if permissions.get("mcpTools") != list(MCP_TOOLS):
        raise ValueError("mcpTools must be exactly the four bare conductor tool names")
    if permissions.get("network") is not True:
        raise ValueError("web use is not declared")
    for capability in ("spawn", "cron", "storage"):
        if permissions.get(capability) is not False:
            raise ValueError(f"unexpected capability widening: {capability}")
    if permissions.get("events") != []:
        raise ValueError("projection dashboard must not request retired event telemetry")
    if {"chatFolders", "crons", "mcpServers"} & manifest.keys():
        raise ValueError("unexpected runtime surface")

    backend = manifest["backend"]
    if backend["hooks"] != {
        "routes": "suite_routes:register_routes",
        "on_startup": "suite_routes:on_startup",
    }:
        raise ValueError("unexpected backend hooks")
    expected_backend = {
        "entryPoint": "backend/server.py",
        "port": "auto",
        "healthCheck": "/health",
        "routes": f"/api/apps/{APP_ID}",
        "type": "python",
    }
    if any(backend.get(key) != value for key, value in expected_backend.items()):
        raise ValueError("projection backend declaration missing")
    if backend.get("gatewayClient") != "app-token-v1":
        raise ValueError("reviewed Core app gateway client opt-in missing")
    for relative in ("backend/server.py", "backend/proxy_auth.py"):
        if not (app / relative).is_file():
            raise ValueError(f"projection backend file missing: {relative}")


def check_agent(spec: dict, name: str) -> set[str]:
    tools = spec.get("tools")
    allowed = spec.get("allowedTools")
    host_tools = CONDUCTOR_TOOLS if name == CONDUCTOR else set()
    web_tools = WEB_TOOLS if name in WEB_ROLES else set()
    read_tools = set(READ_TOOLS) | {"code"}
    valid_tools = read_tools | GATED_TOOLS | host_tools | web_tools
    if not isinstance(tools, list) or not all(isinstance(tool, str) for tool in tools):
        raise ValueError(f"invalid tool list: {name}")
    tool_set = set(tools)
    if not tool_set <= valid_tools:
        raise ValueError(f"unexpected source grant: {name}")
    if not set(READ_TOOLS) <= tool_set or len(tools) != len(tool_set):
        raise ValueError(f"missing read tools or duplicate tool declaration: {name}")
    if name == "bookkeeping-lead" and (tools != [*READ_TOOLS, "fs_write"] or allowed != READ_TOOLS):
        raise ValueError(f"bookkeeping role must hold reads and a gated fs_write only: {name}")
    if not isinstance(allowed, list) or not all(isinstance(tool, str) for tool in allowed):
        raise ValueError(f"invalid allowed tool list: {name}")
    allowed_set = set(allowed)
    if allowed_set & host_tools:
        raise ValueError(f"session start auto-approved: {name}")
    if allowed_set & WEB_TOOLS:
        raise ValueError(f"web call auto-approved: {name}")
    if tool_set & WEB_TOOLS and tool_set & (GATED_TOOLS | {"code"}):
        raise ValueError(f"web agent can write or run: {name}")
    if not web_tools <= tool_set:
        raise ValueError(f"reviewed web tools missing: {name}")
    if not allowed_set <= tool_set & read_tools:
        raise ValueError(f"write or command auto-approved: {name}")
    if len(allowed) != len(allowed_set):
        raise ValueError(f"duplicate auto-approved tool: {name}")
    if spec.get("model") != "auto":
        raise ValueError(f"model selection is not automatic: {name}")
    if spec.get("includeMcpJson") is not False:
        raise ValueError(f"global MCP config not excluded: {name}")
    if {"hooks", "mcpServers", "toolsSettings"} & spec.keys():
        raise ValueError(f"runtime surface in agent: {name}")
    return {tool.removeprefix(HOST_PREFIX) for tool in (tool_set & host_tools) - FOLDER_TOOLS}


def check_agent_skills(spec: dict, shipped_skills: set[str]) -> list[str]:
    name = spec["name"]
    resources = spec.get("resources")
    if not isinstance(resources, list) or not resources:
        raise ValueError(f"missing agent skill resources: {name}")
    skills = []
    for uri in resources:
        match = SKILL_URI.fullmatch(uri) if isinstance(uri, str) else None
        if not match or match[1] not in shipped_skills:
            raise ValueError(f"invalid or unshipped agent skill resource: {name}")
        skills.append(match[1])
    if skills[0] != "code-of-conduct" or len(skills) != len(set(skills)):
        raise ValueError(f"missing first skill or duplicate skill resource: {name}")
    prompt = spec.get("prompt")
    lines = SKILL_LINE.findall(prompt) if isinstance(prompt, str) else []
    if lines != [", ".join(skills)]:
        raise ValueError(f"prompt skill references differ from resources: {name}")
    return skills


def check_resources(app: Path, manifest: dict) -> dict:
    for names, message in RETIRED_GROUPS:
        for name in sorted(names):
            relative = f"agents/{name}.json"
            if (app / relative).exists():
                raise ValueError(f"{message}: {relative}")

    agents = {}
    named_host_tools = set()
    shipped_skills = set()
    for kind in ("skills", "sops", "agents"):
        count = RESOURCE_COUNTS[kind]
        entries = manifest[kind]
        if not isinstance(entries, list) or not all(isinstance(entry, str) for entry in entries):
            raise ValueError(f"invalid resource paths: {kind}")
        if len(entries) != count or len(set(entries)) != count:
            raise ValueError(f"expected {count} unique {kind}")
        for relative in entries:
            path = Path(relative)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(f"invalid resource path: {relative}")
            target = (app / path).resolve(strict=True)
            if not target.is_relative_to(app):
                raise ValueError(f"resource escapes package: {relative}")
            entry = target / "SKILL.md" if kind == "skills" else target
            if not entry.is_file() or not entry.resolve().is_relative_to(app):
                raise ValueError(f"missing or invalid {kind} entry: {relative}")
            if kind == "skills":
                slug = path.name
                if slug in shipped_skills:
                    raise ValueError(f"duplicate installed skill name: {slug}")
                shipped_skills.add(slug)
            if kind != "agents":
                continue

            spec = read(target)
            name = spec.get("name")
            if not isinstance(name, str) or not name or name in agents:
                raise ValueError(f"duplicate or missing agent name: {relative}")
            for retired, message in RETIRED_GROUPS:
                if name in retired:
                    raise ValueError(f"{message}: {name}")
            named_host_tools.update(check_agent(spec, name))
            agents[name] = (relative, spec["tools"], check_agent_skills(spec, shipped_skills))

    on_disk = {
        path.relative_to(app).as_posix()
        for pattern in ("agents/*.json", "modules/*/agents/*.json")
        for path in app.glob(pattern)
    }
    if set(manifest["agents"]) != on_disk:
        raise ValueError("agent files differ from manifest")

    if named_host_tools != set(manifest["permissions"]["mcpTools"]):
        raise ValueError("mcpTools differs from the host tools the agents name")
    required = {CONDUCTOR, "chief-of-staff", "finance-lead"} | WEB_ROLES
    if not required <= agents.keys():
        raise ValueError("a required Venture role is missing")
    return agents


def check_core_contract(core_root: Path) -> None:
    handlers = core_root / "src/kiro_crew/dashboard/handlers"
    contracts = {
        "artifacts.py": {"api_artifacts_list", "api_artifact_detail", "api_artifact_create"},
        "tasks.py": {"api_tasks_list"},
        "knowledge.py": {"list_items", "list_sources"},
        "_shared.py": {"require_owner_dashboard_request"},
    }
    for relative, wanted in contracts.items():
        tree = ast.parse((handlers / relative).read_text(encoding="utf-8"))
        names = {node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
        names.update(
            alias.asname or alias.name
            for node in tree.body if isinstance(node, ast.ImportFrom)
            for alias in node.names
        )
        if not wanted <= names:
            raise ValueError(f"required native handler contract unavailable: {relative}")

    gateway = core_root / "src/kiro_crew/apps/gateway_client.py"
    tree = ast.parse(gateway.read_text(encoding="utf-8"), filename=str(gateway))
    names = {
        node.name for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    }
    if not {"fetch_own_agent_projection", "AppGatewayClientUnavailable"} <= names:
        raise ValueError("required Core app gateway client contract unavailable")


def check(root: Path, *, require_build: bool = False, core_root: Path | None = None) -> dict:
    app = root.resolve(strict=True) / APP_ID
    manifest = read(app / "app.json")
    check_manifest(app, manifest)
    agents = check_resources(app, manifest)
    index = read(app / "company/suite-display-index.v2.json")
    if [row["agentPath"] for row in index["agents"]] != manifest["agents"]:
        raise ValueError("current roster differs from manifest")
    for row in index["agents"]:
        relative = row["agentPath"]
        if agents.get(row["agentId"]) != (relative, row["declaredToolAccess"], row["skillRefs"]):
            raise ValueError(f"roster differs from agent source: {relative}")
        if row["app"] != APP_ID or row["toolBindingState"] != "unbound":
            raise ValueError(f"roster invents runtime authority: {relative}")
        if hashlib.sha256((app / relative).read_bytes()).hexdigest() != row["sourceSha256"]:
            raise ValueError(f"roster digest drift: {relative}")

    layout = read(app / "workspace/layout.v1.json")
    if any(node["app"] != APP_ID for node in layout["nodes"]):
        raise ValueError("layout still requires split Venture packages")
    if any(node["agent"] not in agents for node in layout["nodes"]):
        raise ValueError("folder default absent from package")
    for module in ("research", "finance"):
        directory = app / "modules" / module
        if not (directory / "module-source-manifest.v0.json").is_file():
            raise ValueError(f"module provenance missing: {module}")
        if (directory / "app.json").exists():
            raise ValueError(f"nested independently installable module: {module}")

    python_files_parsed = 0
    for path in app.rglob("*.py"):
        if {".team-candidates", "node_modules", "__pycache__"} & set(path.relative_to(app).parts):
            continue
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        python_files_parsed += 1

    if require_build:
        dist = app / "ui" / UI_ENTRY
        if not dist.is_file() or not dist.stat().st_size:
            raise ValueError("real UI build missing")
        subprocess.run(["node", "--check", str(dist)], check=True, capture_output=True, timeout=30)
        if (app / ".single-package-build-required").exists():
            raise ValueError("candidate is not marked built")
    if core_root is not None:
        check_core_contract(core_root)

    return {
        "source_package": APP_ID,
        "version": manifest["version"],
        "agents": len(agents),
        "skills": len(manifest["skills"]),
        "sops": len(manifest["sops"]),
        "python_files_parsed": python_files_parsed,
        "built_entry_checked": require_build,
        "installed_acceptance": False,
        "agent_permissions_proven": False,
        "native_source_contract_checked": core_root is not None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--require-build", action="store_true")
    parser.add_argument("--core-root", type=Path)
    args = parser.parse_args()
    try:
        result = check(args.root, require_build=args.require_build, core_root=args.core_root)
    except (OSError, ValueError, KeyError, TypeError, SyntaxError, subprocess.SubprocessError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
