#!/usr/bin/env python3
"""Deterministic package checks for Apple Engineering Control.

Runs on any OS without network or git (needs PyYAML, pinned in
library/scripts/requirements-checks.txt). Every check raises, so ``python -O``
cannot strip them.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import apple_team  # noqa: E402
import library_seal  # noqa: E402

EXPECTED_COUNTS = {
    "roles": 32,
    "entrySkills": 34,
    "specialistReferences": 102,
    "workflows": 16,
    "releaseRequirements": 90,
    "sourceRecords": 110,
}
FOLDER_AGENTS_EXTRA = {"kirocrew-conductor", "kirocrew-worker"}
# Pinned here, not read from the generator: a role moved to "engineer" in ROLE_KIND
# would otherwise change its roster kind and its tools together and still pass.
READ_ONLY_ROLES = {"swift-concurrency-reviewer-ap", "ui-accessibility-reviewer-ap", "security-privacy-reviewer-ap",
                   "final-verification-agent-ap", "ux-researcher-ap"}
MAX_FOLDERS = 40
MAX_FOLDER_NAME = 100
FAILURES: list[str] = []


def check(ok: object, message: str) -> None:
    if not ok:
        FAILURES.append(message)


def read_json(relative: str):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def contained_file(relative: str) -> Path | None:
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT.resolve()):
        check(False, f"path escapes package: {relative}")
        return None
    check(path.is_file(), f"missing package file: {relative}")
    return path


def load_importer():
    spec = importlib.util.spec_from_file_location("apple_protocol_importer", ROOT / "tools" / "import_apple_protocol.py")
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def check_manifest(manifest: dict) -> None:
    check(manifest.get("name") == apple_team.APP_NAME, "manifest name")
    check(manifest.get("version") == apple_team.APP_VERSION, "manifest version")
    check(manifest.get("minKiroCrewVersion") == "0.6.0", "minKiroCrewVersion")
    # Chat-first by design: native chat folders and registered agents, no dashboard.
    check("ui" not in manifest, "operational dashboard removed by design")
    check(not (ROOT / "ui").exists(), "retired dashboard payload must not be packaged")
    check("contributes" not in manifest, "contributes.commands removed by design")
    permissions = manifest.get("permissions", {})
    for key in ("network", "spawn", "cron", "storage"):
        check(permissions.get(key) is False, f"permissions.{key} must be false")
    mounted = [json.loads((ROOT / rel).read_text(encoding="utf-8")) for rel in manifest.get("agents", []) if (ROOT / rel).is_file()]
    check(permissions.get("mcpTools") == apple_team.mcp_tool_refs(mounted), "mcpTools must declare every @tool the agents mount")
    check("api" not in permissions, "retired broad Crew API access removed")
    check("events" not in permissions, "retired telemetry subscriptions removed")
    vendored = (ROOT / apple_team.SESSION_FOLDERS_SKILL / "SKILL.md").is_file()
    check(len(manifest.get("skills", [])) == EXPECTED_COUNTS["entrySkills"] + 1 + int(vendored), "skill count")
    check((apple_team.SESSION_FOLDERS_SKILL in manifest.get("skills", [])) == vendored,
          "the vendored session-folders skill must be registered exactly when it ships")
    for relative in manifest.get("skills", []):
        skill_dir = (ROOT / relative).resolve()
        check(skill_dir.is_relative_to(ROOT.resolve()), f"skill escapes package: {relative}")
        check((skill_dir / "SKILL.md").is_file(), f"missing skill entrypoint: {relative}")
    # KiroCrew links each app skill flat at ~/.kiro/crew/skills/<folder>; another app's same-name
    # folder replaces that link, so every entry-skill folder carries the app's prefix.
    entry_paths = [rel for rel in manifest.get("skills", []) if rel.startswith("library/skills/")]
    check(len(entry_paths) == EXPECTED_COUNTS["entrySkills"], "entry skill paths")
    for relative in entry_paths:
        folder = Path(relative).name
        check(folder.startswith(apple_team.ENTRY_FOLDER_PREFIX),
              f"entry skill folder must start with {apple_team.ENTRY_FOLDER_PREFIX!r}: {relative}")
    check(len(manifest.get("sops", [])) == EXPECTED_COUNTS["workflows"], "workflow count")
    for relative in manifest.get("sops", []):
        contained_file(relative)


def allowed_resources(manifest: dict) -> set[str]:
    names = {Path(rel).name for rel in manifest.get("skills", [])}
    uris = {f"skill://{apple_team.SKILLS_HOME}/{name}/SKILL.md" for name in names}
    cards = ROOT / "library" / "agent-system" / "skills"
    uris |= {f"skill://{apple_team.APP_HOME}/library/agent-system/skills/{p.name}/SKILL.md"
             for p in cards.iterdir() if (p / "SKILL.md").is_file()}
    return uris | set(apple_team.BUILTIN_SKILL_URIS) | set(apple_team.SPECIALIST_BUILTIN_URIS)


# KiroCrew ships these in its own builtin_skills, so they exist on every install. A skill that is
# only present on one host (for example design-critique) must never be named here.
SPECIALIST_BUILTINS_PINNED = {"ios-simulator-preview"}


def check_specialist_builtins(agents: dict[str, dict]) -> None:
    named = {n for names in apple_team.SPECIALIST_BUILTIN_SKILLS.values() for n in names}
    check(named <= SPECIALIST_BUILTINS_PINNED, f"specialist builtin skill is not a KiroCrew builtin: {named - SPECIALIST_BUILTINS_PINNED}")
    uri = "skill://~/.kiro/crew/skills/ios-simulator-preview/SKILL.md"
    holders = sorted(n for n, a in agents.items() if uri in a.get("resources", []))
    check(holders == ["build-test-engineer-ap", "ios-engineer-ap", "ipados-engineer-ap", "ui-accessibility-reviewer-ap"],
          f"ios-simulator-preview holders: {holders}")


def check_agents(manifest: dict) -> set[str]:
    agent_paths = manifest.get("agents", [])
    check(len(agent_paths) == EXPECTED_COUNTS["roles"] + 1, "agent count: 32 specialists plus the app conductor")
    conductor_rel = f"agents/{apple_team.CONDUCTOR_AGENT}.json"
    check(conductor_rel in agent_paths, "the app must ship its own conductor")
    check(len(agent_paths) == len(set(agent_paths)), "duplicate agent paths")
    resources_ok = allowed_resources(manifest)
    roster = {r["id"]: r for r in read_json("data/roster.v1.json")["roles"]}
    names = set()
    loaded: dict[str, dict] = {}
    for relative in agent_paths:
        path = contained_file(relative)
        if path is None or not path.is_file():
            continue
        agent = json.loads(path.read_text(encoding="utf-8"))
        name = agent.get("name", "")
        check(name == Path(relative).stem, f"name/file mismatch: {relative}")
        if relative == conductor_rel:
            check_conductor(agent, resources_ok)
            continue
        names.add(name)
        loaded[name] = agent
        check(name.endswith(apple_team.AGENT_SUFFIX), f"missing -ap suffix: {relative}")
        check(agent.get("model") == "auto", f"model must stay auto: {relative}")
        check(agent.get("includeMcpJson") is False, f"global mcp.json must not bleed in: {relative}")
        kind = roster.get(name, {}).get("kind")
        check(kind in apple_team.TOOLSETS, f"unknown role kind for {name}: {kind}")
        tools = agent.get("tools", [])
        if kind in apple_team.TOOLSETS:
            check(tools == apple_team.TOOLSETS[kind] + apple_team.WORK_TOOLS + apple_team.SKILL_TOOLS, f"tool set drift: {name}")
        if kind in ("reviewer", "observer") or name in READ_ONLY_ROLES:
            check("write" not in tools and "code" not in tools, f"reviewer can write: {name}")
        if name in READ_ONLY_ROLES:
            check(kind in ("reviewer", "observer"), f"read-only role {name} has kind {kind}")
        check(set(agent.get("allowedTools", [])) <= set(apple_team.AUTO_APPROVED), f"auto-approves a write/shell tool: {name}")
        settings = agent.get("toolsSettings", {})
        if "shell" in tools:
            check(settings.get("shell", {}).get("deniedCommands") == apple_team.DENIED_SHELL, f"shell deny list missing: {name}")
        if "write" in tools:
            check(settings.get("write", {}).get("deniedPaths") == apple_team.DENIED_WRITE_PATHS, f"write deny paths missing: {name}")
        resources = agent.get("resources", [])
        check(resources and resources[0] == f"skill://{apple_team.SKILLS_HOME}/{apple_team.ROUTER_SKILL}/SKILL.md",
              f"router skill must be the first resource: {name}")
        for uri in resources:
            check(uri in resources_ok, f"{name} resource does not resolve to a packaged skill: {uri}")
        prompt = agent.get("prompt", "")
        for needle in ["work_brief", "Owner-only actions", "KIT_ROOT", "NOT RUN", "macOS Keychain",
                       *(f"### {h}" for h in apple_team.CONTRACT_SECTIONS), "Role card follows."]:
            check(needle in prompt, f"{name} prompt lacks {needle!r}")
        check("Runtime status" not in prompt.split("Role card follows.")[0], f"{name} inlines the dormant runtime-status section")
    check_specialist_builtins(loaded)
    return names


def check_conductor(agent: dict, resources_ok: set[str]) -> None:
    name = agent.get("name")
    check(agent.get("model") == "auto" and agent.get("includeMcpJson") is False, f"{name} model/mcp containment")
    check(agent.get("tools") == apple_team.CONDUCTOR_TOOLS, f"{name} tool set drift")
    check(not {"write", "code"} & set(agent.get("tools", [])), f"{name} must not edit repositories")
    check(agent.get("allowedTools") == apple_team.CONDUCTOR_AUTO_APPROVED and "shell" not in agent.get("allowedTools", []),
          f"{name} auto-approve list drift")
    check(agent.get("toolsSettings", {}).get("shell", {}).get("deniedCommands") == apple_team.DENIED_SHELL,
          f"{name} shell deny list missing")
    for uri in agent.get("resources", []):
        check(uri in resources_ok, f"{name} resource does not resolve: {uri}")
    prompt = agent.get("prompt", "")
    for needle in ["## Working modes", "Teach me", "Build with me", "Execute and report", "session_create",
                   "work_ledger_record", "KIT_ROOT", "Owner-only", "NOT RUN", apple_team.CONDUCTOR_FOLDER]:
        check(needle in prompt, f"{name} prompt lacks {needle!r}")
    # AP-20 (Luis, 2026-10-05): the only network the conductor's shell may reach is accept_eval.py's own
    # read-only gh calls for a pr_checks item. Exact lines, so a wider exception cannot slip in.
    lines = prompt.splitlines()
    check(AP20_SHELL_BOUNDARY in lines, f"{name} prompt lacks the exact AP-20 shell boundary")
    check(AP20_ASK_BOUNDARY in lines, f"{name} prompt lacks the exact AP-20 ask-first boundary")
    check(sum(1 for line in lines if line.startswith("- Shell is")) == 1, f"{name} has more than one shell rule")


AP20_SHELL_BOUNDARY = (
    "- Shell is for accept_eval.py and read-only inspection only: no builds, installs, edits, pushes or network, "
    "with one exception. For a pr_checks item, accept_eval.py makes its own fixed, read-only GitHub calls: "
    "`gh pr checks <pr> [--repo <repo>]`, and `gh pr view <pr> [--repo <repo>] --json isDraft -q .isDraft` "
    "when the checks are still pending. Never run gh, or any other network command, yourself."
)
AP20_ASK_BOUNDARY = (
    "- Stop and ask Luis when the project, ownership or authority is unclear, or before any dependency, install, "
    "destructive operation, push, network fetch (other than accept_eval.py's pr_checks calls), spending or "
    "account action."
)


def check_deny_patterns() -> None:
    patterns = [re.compile(p) for p in apple_team.DENIED_SHELL]
    denied = [
        "codesign --force --sign 'Developer ID Application: X' App.app",
        "codesign -s ABC123 Foo.app",
        "xcrun notarytool submit App.zip --keychain-profile p",
        "xcrun stapler staple App.app",
        "xcrun altool --upload-app -f App.ipa",
        "fastlane beta",
        "xcodebuild -scheme App archive -archivePath build/App.xcarchive",
        "xcodebuild -exportArchive -archivePath a -exportPath b",
        "xcodebuild build -allowProvisioningUpdates",
        "xcrun devicectl device install app --device X App.app",
        "ios-deploy --bundle App.app",
        "security find-generic-password -s svc -w",
        "security dump-keychain",
        "bash -c \"codesign --sign X a.app\"",
        "true\ncodesign --sign X App.app",
        "echo ok\nxcrun notarytool submit a.zip",
        "security -q find-generic-password -s svc -w",
        "security -v dump-keychain",
        "echo find-generic-password -s x -w | security -i",
        "codesign -fs \"Developer ID Application: X\" App.app",
        "codesign -sABC123 App.app",
        "codesign \"--sign\" X App.app",
        "productbuild --component App.app /Applications --sign \"Developer ID Installer: X\" out.pkg",
        "xcodebuild -scheme App \"archive\"",
        "security add-trusted-cert -d -k login.keychain c.cer",
        "security delete-identity -c X",
        "git credential-osxkeychain get",
        "xcodebuild -scheme App -destination \"platform=iOS,id=00008110\" test",
        "ideviceinstaller -i App.ipa",
        "cfgutil install-app App.ipa",
        "rcodesign sign --p12-file c.p12 App.app",
        "CODESIGN --sign X App.app",
        "xcrun NOTARYTOOL submit a.zip",
    ]
    allowed = [
        "codesign --verify --deep App.app",
        "codesign -dv App.app",
        "xcodebuild -scheme App -destination 'platform=iOS Simulator,name=iPhone 16' test",
        "xcrun simctl list devices",
        "swift test --package-path starter/FieldBriefCore",
        "security find-identity -p codesigning",
        "xcodebuild -scheme App -destination 'platform=macOS' build",
        "xcodebuild -scheme App -destination \"platform=iOS Simulator,id=ABCD\" test",
        "git log --oneline -5",
        "grep -rn securityScope library/skills",
        "python3 scripts/check_kit.py",
        "git status",
    ]
    for cmd in denied:
        check(any(p.fullmatch(cmd) for p in patterns), f"deny list misses: {cmd}")
    for cmd in allowed:
        check(not any(p.fullmatch(cmd) for p in patterns), f"deny list blocks a safe command: {cmd}")


def check_session_folders(manifest: dict, agent_names: set[str]) -> None:
    data = read_json("setup/session-folders.json")
    check(data.get("schema") == 1, "session-folders schema must be 1")
    check(data.get("app") == manifest.get("name"), "session-folders app must match app.json name")
    folders = data.get("folders", [])
    check(0 < len(folders) <= MAX_FOLDERS, f"session folders: 1..{MAX_FOLDERS}, got {len(folders)}")
    paths = [f.get("path") for f in folders]
    check(len(paths) == len(set(paths)), "duplicate session folder paths")
    check(folders and folders[0] == {"path": apple_team.TEAM_FOLDER, "default_agent": None}, "team root folder first, no agent")
    check({"path": apple_team.CONDUCTOR_FOLDER, "default_agent": apple_team.CONDUCTOR_AGENT} in folders, "Conductor folder")
    valid_agents = agent_names | FOLDER_AGENTS_EXTRA | {apple_team.CONDUCTOR_AGENT}
    for folder in folders:
        path = folder.get("path")
        check(set(folder) == {"path", "default_agent"}, f"unexpected folder fields: {folder}")
        check(isinstance(path, str) and "\\" not in path and not path.startswith("/") and not path.endswith("/"),
              f"folder path must be '/'-separated and relative: {path!r}")
        segments = path.split("/") if isinstance(path, str) else []
        check(all(0 < len(s) <= MAX_FOLDER_NAME and s.strip() == s for s in segments), f"bad folder name in {path!r}")
        if len(segments) > 1:
            check("/".join(segments[:-1]) in paths, f"parent folder missing for {path!r}")
        agent = folder.get("default_agent")
        check(agent is None or agent in valid_agents, f"unknown default_agent {agent!r} for {path!r}")
    for name in agent_names:
        check({"path": f"{apple_team.TEAM_FOLDER}/{name}", "default_agent": name} in folders, f"no folder for {name}")


def check_data(agent_names: set[str]) -> None:
    roster = read_json("data/roster.v1.json")
    protocol = read_json("data/protocol-index.v1.json")
    projects = read_json("data/project-register.v1.json")
    policy = read_json("data/tool-policy.v1.json")
    check(len(roster["roles"]) == EXPECTED_COUNTS["roles"], "roster role count")
    check({r["id"] for r in roster["roles"]} == agent_names, "roster ids must equal agent names")
    check(roster["maximumConcurrentAgents"] == 4, "maximum concurrent agents")
    check(len(roster["defaultTeam"]) == 4 and set(roster["defaultTeam"]) <= agent_names, "default team")
    check(roster["conductor"] == {"agent": apple_team.CONDUCTOR_AGENT, "folder": apple_team.CONDUCTOR_FOLDER}, "roster conductor")
    check(all(r["requestedModel"] == "auto" for r in roster["roles"]), "requested model auto")
    entry = {apple_team.skill_id_of(p) for p in (ROOT / "library" / "skills").iterdir() if (p / "SKILL.md").is_file()}
    check(entry == {s for r in roster["roles"] for s in r["skills"]}, "every entry skill needs an owning agent")
    check(protocol["counts"] == EXPECTED_COUNTS, "protocol counts")
    check(protocol["releaseOwnerAuthorized"] is False, "release must stay owner-unauthorized")
    check(projects["status"] == "packaged-reference-not-host-state", "project register status")
    check([p["name"] for p in projects["projects"]] == ["FieldBrief"], "project register entries")
    check(projects["projects"][0]["repository"] is None and projects["projects"][0]["runtimeBinding"] == "none",
          "FieldBrief has no repository binding")
    check(policy["status"] == "role-scoped" and policy["deniedShellCommands"] == apple_team.DENIED_SHELL
          and policy["conductorTools"] == apple_team.CONDUCTOR_TOOLS, "tool policy")
    check(apple_team.CONDUCTOR_AGENT == f"{apple_team.APP_NAME}-conductor", "app conductor must be named <app id>-conductor")
    router = (ROOT / "skills" / apple_team.ROUTER_SKILL / "SKILL.md").read_text(encoding="utf-8")
    for name in agent_names:
        check(f"`{name}`" in router, f"router skill does not route {name}")


def check_seal() -> None:
    provenance = read_json(library_seal.PROVENANCE)
    source = provenance["source"]
    check(source["repository"] == "nibelung-vault/kirocrew_apps", "provenance repository")
    check(source["repositoryId"] == 1360666383, "provenance repository id")
    check(source["logicalRoot"] == library_seal.DORMANT, "provenance logical root")
    check(source["cleanAtImport"] is True, "provenance clean at import")
    check(provenance["capture"]["runtimeReadsSourceCheckout"] is False, "runtime must not read the source checkout")
    # `kirocrew app install` copies the whole app folder, so the source tree must live outside it.
    check(not (ROOT / library_seal.DORMANT).exists(), f"{library_seal.DORMANT}/ is inside the app root; it belongs in kirocrew_apps/_sources/")
    check(library_seal.DORMANT_DIR == "../_sources/apple-protocol-dormant", "dormant source location")
    state = library_seal.check(ROOT)
    check(state["capture_current"], "provenance capture is stale: run tools/library_seal.py --reseal")
    check(state["checksums_current"], "library/SHA256SUMS.txt is stale: run tools/library_seal.py --reseal")
    check(state["mirror_drift"] in (None, []), f"library differs from its dormant source: {state['mirror_drift'][:5] if state['mirror_drift'] else ''}")
    check(state["mirror_missing"] in (None, []), f"dormant source files missing from library: {state['mirror_missing'][:5] if state['mirror_missing'] else ''}")
    # AP-6: the backend template ships; it holds no secret. No other .env* file may reach library/.
    env_files = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "library").rglob(".env*") if p.is_file())
    check(env_files == ["library/optional-backend/.env.example"], f".env files in library: {env_files}")
    for entry in provenance.get("postImportEdits", []):
        check(entry.get("reason") and entry.get("sourceCommitted") in (True, False), f"malformed postImportEdits entry: {entry}")


def check_runtime_paths(manifest: dict) -> None:
    runtime = [ROOT / "app.json", ROOT / "setup" / "session-folders.json", *[ROOT / p for p in manifest.get("agents", [])],
               ROOT / "skills" / apple_team.ROUTER_SKILL / "SKILL.md", *sorted((ROOT / "data").glob("*.json"))]
    # Any absolute path that reaches the dormant source checkout is a runtime source
    # dependency, whatever machine or user wrote it; so is any user home path.
    forbidden = [
        re.compile(r"(?<![\w.\\/-])(?:/|[A-Za-z]:[\\/])[^\"'\s]*apple-protocol-dormant"),
        re.compile(r"[A-Za-z]:\\\\Users\\\\|/Users/[A-Za-z0-9_.-]+/|/home/[A-Za-z0-9_.-]+/"),
    ]
    for path in runtime:
        if not path.is_file():
            continue
        body = path.read_text(encoding="utf-8")
        for pattern in forbidden:
            found = pattern.search(body)
            check(found is None, f"machine or source path in {path.relative_to(ROOT)}: {found.group(0) if found else ''}")


def check_generators() -> None:
    _, changed, stale = apple_team.drift(ROOT)
    check(not changed and not stale, f"generated files drifted from tools/apple_team.py: {changed + stale}")
    importer = load_importer()
    # The manifest is built in tools/apple_team.py (the importer only re-exports it).
    text = (ROOT / "tools" / "apple_team.py").read_text(encoding="utf-8")
    check('"ui": {' not in text, "manifest builder must not restore the retired dashboard")
    check('"/api/crew/teams"' not in text, "manifest builder must not restore broad Crew reads")
    check('"activity_event"' not in text, "manifest builder must not restore telemetry events")
    generated = importer.build_manifest([], [], [])
    check("ui" not in generated and "api" not in generated["permissions"] and "events" not in generated["permissions"],
          "generated manifest must remain chat-first")


def main() -> int:
    manifest = read_json("app.json")
    check_manifest(manifest)
    names = check_agents(manifest)
    check_deny_patterns()
    check_session_folders(manifest, names)
    check_data(names)
    check_seal()
    check_runtime_paths(manifest)
    check_generators()
    if FAILURES:
        print(f"FAIL apple-engineering-control package: {len(FAILURES)} problem(s)")
        for failure in FAILURES:
            print(" -", failure)
        return 1
    captured = read_json(library_seal.PROVENANCE)["capture"]["files"]
    folders = read_json("setup/session-folders.json")["folders"]
    print(
        "PASS apple-engineering-control package: "
        f"{len(names)} specialists + {apple_team.CONDUCTOR_AGENT}, {len(manifest['skills'])} skills, {len(manifest['sops'])} workflows, "
        f"{len(folders)} session folders, {len(captured)} captured library files"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
