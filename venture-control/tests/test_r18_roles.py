"""R18 V1: the sales, customer-success and legal & contracts roles a one-person company needs.

Source contracts only: they prove the files agree, not that KiroCrew Core mounted an
agent or that a workflow ran.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
KEYS = {"name", "description", "model", "prompt", "tools", "allowedTools", "resources", "includeMcpJson"}
WRITER = ["fs_read", "grep", "glob", "thinking", "fs_write"]
READS = ["fs_read", "grep", "glob", "thinking"]
URI = re.compile(r"skill://~/\.kiro/crew/skills/venture-control/([a-z0-9-]+)/SKILL\.md")
# agent -> (department id, declared folder). Venture 0.18.0: the kit's tree, one declared folder per agent;
# chats are filed by piece of work (tools/folder_for.py), the role is a tag, and no specialist has a layout node.
ROLES = {
    "sales-lead": ("sales", "Venture/sales-lead"),
    "customer-success-lead": ("customer-success", "Venture/customer-success-lead"),
    "legal-contracts-reviewer": ("legal-contracts", "Venture/legal-contracts-reviewer"),
}
NEW_SOPS = {
    "sops/workflows/customer-support.md": "customer-success-lead",
    "sops/workflows/contract-review.md": "legal-contracts-reviewer",
}


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def team_folder(agent):
    """The folder setup/session-folders.json gives *agent*, after its one line in the conductor's team list.

    Venture 0.18.0: the team list names no folder (tools/folder_for.py files each chat by its piece of
    work), and the declared tree is the session-folders kit's: one folder per agent.
    """
    prompt = read("agents/venture-control-conductor.json")["prompt"]
    block = prompt.split("Your team (agent: what it does; folder_for.py picks the folder):\n", 1)[1].split("\n\n", 1)[0]
    found = [line for line in block.splitlines()
             if agent in [a.strip() for a in line[2:].split(": ", 1)[0].split(",")]]
    assert len(found) == 1 and " -> " not in found[0], (agent, found)
    return f"Venture/{agent}"


def manifest():
    return read("app.json")


def shipped_names():
    return {read(rel)["name"]: rel for rel in manifest()["agents"]}


def steps(rel):
    """(owner_agent, execution_mode, approval, skill_ref) per step of a SOP's yaml block."""
    block = text(rel).split("```yaml", 1)[1].split("```", 1)[0]
    rows = []
    for chunk in block.split("\n- sequence: ")[1:]:
        field = lambda key: re.search(rf"^\s+{key}: (\S+)$", chunk, re.M).group(1)
        rows.append((field("owner_agent"), field("execution_mode"), field("approval"), field("skill_ref")))
    return rows


@pytest.mark.parametrize("name", sorted(ROLES))
def test_new_role_exists_and_follows_the_writer_pattern(name):
    rel = f"agents/{name}.json"
    assert shipped_names().get(name) == rel, f"{rel} is not in app.json agents"
    spec = read(rel)
    assert set(spec) == KEYS and spec["name"] == name and spec["model"] == "auto"
    assert spec["includeMcpJson"] is False and spec["description"].strip()
    assert spec["tools"] == WRITER and spec["allowedTools"] == READS
    skills = [URI.fullmatch(u).group(1) for u in spec["resources"]]
    shipped = {Path(s).name for s in manifest()["skills"]}
    assert skills and set(skills) <= shipped and len(set(skills)) == len(skills)
    last = spec["prompt"].rstrip().splitlines()[-1]
    assert last == "App-local skill references: " + ", ".join(skills) + "."
    for mode in ("Teach me", "Build with me", "Execute and report"):
        assert mode in spec["prompt"]
    assert "every fs_write waits for the person's yes" in spec["prompt"]
    assert "You cannot run commands." in spec["prompt"]


@pytest.mark.parametrize("name", sorted(ROLES))
def test_new_role_is_pinned_in_every_ledger(name):
    rel = f"agents/{name}.json"
    spec = read(rel)
    sha = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
    skills = [URI.fullmatch(u).group(1) for u in spec["resources"]]
    rows = [r for r in read("company/suite-display-index.v2.json")["agents"] if r["agentId"] == name]
    assert len(rows) == 1
    row = rows[0]
    assert row["agentPath"] == rel and row["sourceSha256"] == sha and row["skillRefs"] == skills
    assert row["declaredToolAccess"] == spec["tools"] and row["toolBindingState"] == "unbound"
    assert row["departmentId"] == ROLES[name][0]
    ext = [r for r in read("company/workspace-extension.v1.json")["agents"] if r["agentId"] == name]
    assert len(ext) == 1 and ext[0]["agentPath"] == rel and ext[0]["skillRefs"] == skills
    assert ext[0]["declaredToolAccess"] == spec["tools"]
    dist = text("ui/dist/index.mjs")
    assert f'agentId: "{name}",' in dist and f'sourceSha256: "{sha}"' in dist


@pytest.mark.parametrize("name", sorted(ROLES))
def test_department_and_folder_agree_across_organization_session_folders_and_layout(name):
    department, folder = ROLES[name]
    org = read("company/organization.v1.json")["organization"]
    assert [a["departmentId"] for a in org["agents"] if a["id"] == name] == [department]
    assert department in {d["id"] for d in org["departments"]}
    assert org["counts"]["departments"] == len(org["departments"])
    assert org["counts"]["agents"] == len(org["agents"])
    folders = {f["path"]: f["default_agent"] for f in read("setup/session-folders.json")["folders"]}
    assert folder in folders and team_folder(name) == folder
    nodes = read("workspace/layout.v1.json")["nodes"]
    by_key = {n["key"]: n for n in nodes}

    def path(node):
        return path(by_key[node["parent"]]) + "/" + node["name"] if node["parent"] else node["name"]

    matches = [n for n in nodes if n["agent"] == name]
    assert folders[folder] == name and matches == [] and department not in by_key
    assert {path(n) for n in nodes} == {"Venture", "Venture/Conductor"}
    # The Overview map has a card for the department in source and in the shipped bundle.
    assert f"{{ id: '{department}'," in text("ui/src/ControlOverview.tsx")
    assert f'{{ id: "{department}",' in text("ui/dist/index.mjs")


def test_legal_prompt_never_signs_accepts_sends_or_advises():
    prompt = read("agents/legal-contracts-reviewer.json")["prompt"]
    for line in ("You never sign anything",
                 "You never accept terms",
                 "You never send anything",
                 "You never present your output as legal advice",
                 "Every draft is for the Founder or a qualified lawyer to review"):
        assert line in prompt, line


@pytest.mark.parametrize("rel,owner", sorted(NEW_SOPS.items()))
def test_new_sop_is_shipped_resolves_and_is_owned_by_its_role(rel, owner):
    assert rel in manifest()["sops"]
    body = text(rel)
    assert "\n## App-local instruction\n" in body and "Status: `staged-not-active`" in body
    names = shipped_names()
    readers = {n for n, r in names.items() if "fs_write" not in read(r)["tools"]}
    rows = steps(rel)
    assert rows and owner in {r[0] for r in rows}
    for agent, mode, approval, skill_ref in rows:
        assert agent in names, agent
        assert (ROOT / skill_ref).is_file(), skill_ref
        assert mode in {"read_only", "reversible_write", "irreversible"}
        if mode == "reversible_write":
            assert agent not in readers, f"{agent} is read-only but owns a write step"
        if mode == "irreversible":
            assert approval == "founder_required"
    for ref in re.findall(r"prompt_ref: (\S+)", body):
        assert ref == rel + "#app-local-instruction"
    index = {w["sopPath"] for w in read("company/suite-display-index.v2.json")["workflows"]}
    assert rel in index


def test_sales_pipeline_names_sales_lead_as_an_owner():
    assert "sales-lead" in {r[0] for r in steps("sops/workflows/sales-pipeline.md")}


def test_readme_counts_match_the_manifest():
    m = manifest()
    head = " ".join(text("README.md").split("## Agents", 1)[0].split())
    assert f"ships {len(m['agents'])} agents" in head
    assert f"plus {len(m['agents']) - 1} specialist roles" in head
    assert f"and {len(m['sops'])} SOP documents" in head
