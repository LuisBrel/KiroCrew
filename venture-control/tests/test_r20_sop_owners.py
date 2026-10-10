"""R20 W6: SOP write steps belong to writer roles (Luis's R18 picks 6, 7 and 8).

S9 found 18 SOP steps that write but are owned by a read-only role (no fs_write):
13 `reversible_write` steps with no founder gate, and 5 founder-gated request steps.
The 13 move to a writer role picked by what the step produces (content ->
content-production-lead, knowledge and records -> knowledge-curator, sales ->
sales-lead). The 5 founder-gated steps keep their owner, mode, approval and gates,
except sales-pipeline step 5 `communication-request`, which moves to sales-lead and
stays founder-gated. Coverage control-15 (Sales & communication) moves to sales-lead,
and the offline preview embeds the same catalog.

Source contracts only: they prove the files agree, not that a workflow ran.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WRITERS = {"content-production-lead", "knowledge-curator", "sales-lead"}

# (sop, step_id) -> (old owner, new owner). The 13 reversible_write steps of S9.
MOVED = {
    ("sops/workflows/daily-operations.md", "prepare-brief"): ("chief-of-staff", "content-production-lead"),
    ("sops/workflows/dream-mode-dry-run.md", "generate-proposals"): ("research-opportunity-lead", "knowledge-curator"),
    ("sops/workflows/dream-mode-dry-run.md", "morning-report"): ("chief-of-staff", "content-production-lead"),
    ("sops/workflows/sales-pipeline.md", "economics"): ("finance-lead", "sales-lead"),
    ("sops/workflows/weekly-board.md", "packet"): ("chief-of-staff", "content-production-lead"),
    ("sops/workflows/youtube-production.md", "distribution-plan"): ("growth-marketing-lead", "content-production-lead"),
    ("modules/research/sops/workflows/opportunity-discovery.md", "synthesize"): ("research-opportunity-lead", "knowledge-curator"),
    ("modules/research/sops/workflows/opportunity-discovery.md", "score"): ("research-opportunity-lead", "knowledge-curator"),
    ("modules/research/sops/workflows/opportunity-discovery.md", "handoff"): ("chief-of-staff", "knowledge-curator"),
    ("modules/research/sops/workflows/research-brief.md", "author"): ("research-opportunity-lead", "knowledge-curator"),
    ("modules/research/sops/workflows/venture-experiment.md", "define-hypothesis"): ("research-opportunity-lead", "knowledge-curator"),
    ("modules/research/sops/workflows/venture-experiment.md", "record"): ("chief-of-staff", "knowledge-curator"),
}
# R21 2026-10-08 (audit F16): cost-model went back to finance-lead as a read_only analysis, since the cost
# ceiling needs financial-modeling, which the library curator does not hold; the record step still persists it.
R21_RETURNED = {
    ("modules/research/sops/workflows/venture-experiment.md", "cost-model"): ("knowledge-curator", "finance-lead"),
}

# (sop, step_id) -> (owner, execution_mode, approval, gates). The 5 founder-gated steps.
FOUNDER_GATED = {
    ("sops/workflows/linkedin-publishing.md", "publish-request"):
        ("growth-marketing-lead", "irreversible", "founder_required",
         ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED", "PUBLISHING_CREDENTIALS_BROKERED"]),
    ("sops/workflows/sales-pipeline.md", "communication-request"):
        ("sales-lead", "irreversible", "founder_required",
         ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED", "COMMUNICATION_CREDENTIALS_BROKERED"]),
    ("sops/workflows/sales-pipeline.md", "commitment-request"):
        ("finance-lead", "irreversible", "founder_required", ["P0_ACCEPTED", "FOUNDER_AUTHENTICATED"]),
    # R21 2026-10-08 (audit F5): a founder-gated write still needs fs_write, so the queue moved to a writer.
    ("sops/workflows/weekly-board.md", "decision-queue"):
        ("content-production-lead", "reversible_write", "founder_required", ["APPROVAL_ROUTER_ACCEPTED"]),
    ("sops/workflows/youtube-production.md", "publish-request"):
        ("growth-marketing-lead", "irreversible", "founder_required",
         ["P0_ACCEPTED", "APPROVAL_ROUTER_ACCEPTED", "PUBLISHING_CREDENTIALS_BROKERED"]),
}


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def manifest():
    return read("app.json")


def agents():
    return {read(rel)["name"]: read(rel) for rel in manifest()["agents"]}


def readers():
    return {name for name, spec in agents().items() if "fs_write" not in spec["tools"]}


def steps(rel):
    """{step_id: {owner_agent, execution_mode, approval, required_capability, gates}} of a SOP."""
    parts = (ROOT / rel).read_text(encoding="utf-8").split("```yaml", 1)
    rows = {}
    if len(parts) == 1:  # rituals carry no workflow contract, so no steps
        return rows
    block = parts[1].split("```", 1)[0]
    for chunk in block.split("\n- sequence: ")[1:]:
        field = lambda key: re.search(rf"^\s+{key}: (\S+)$", chunk, re.M).group(1)
        gates = re.search(r"^  gates:(.*?)^  on_denial:", chunk, re.M | re.S).group(1)
        rows[field("step_id")] = {
            "owner_agent": field("owner_agent"),
            "execution_mode": field("execution_mode"),
            "approval": field("approval"),
            "required_capability": field("required_capability"),
            "gates": [] if gates.strip() == "[]" else re.findall(r"^  - (\S+)$", gates, re.M),
        }
    return rows


def all_steps():
    return [(sop, step_id, row) for sop in manifest()["sops"] for step_id, row in steps(sop).items()]


def test_the_s9_set_is_exactly_thirteen_ungated_writes_and_five_founder_gated_steps():
    assert len(MOVED) == 12 and len(R21_RETURNED) == 1 and len(FOUNDER_GATED) == 5
    assert not set(MOVED) & set(FOUNDER_GATED)
    for sop, step_id in list(MOVED) + list(FOUNDER_GATED):
        assert sop in manifest()["sops"] and step_id in steps(sop), (sop, step_id)


def test_no_ungated_write_step_is_owned_by_a_read_only_role():
    bad = [(sop, step_id, row["owner_agent"]) for sop, step_id, row in all_steps()
           if row["execution_mode"] != "read_only" and row["approval"] != "founder_required"
           and row["owner_agent"] in readers()]
    assert not bad, f"write steps owned by read-only roles: {bad}"


@pytest.mark.parametrize("key", sorted(MOVED), ids=["/".join(k).split("/")[-2] + ":" + k[1] for k in sorted(MOVED)])
def test_each_moved_step_has_its_writer_owner_and_keeps_its_contract(key):
    sop, step_id = key
    old, new = MOVED[key]
    row = steps(sop)[step_id]
    assert row["owner_agent"] == new, f"{sop} {step_id}: {row['owner_agent']} (was {old})"
    assert new in WRITERS and new not in readers()
    assert old in readers()
    assert row["execution_mode"] == "reversible_write" and row["approval"] == "none" and row["gates"] == []


@pytest.mark.parametrize("key", sorted(FOUNDER_GATED), ids=["/".join(k).split("/")[-2] + ":" + k[1] for k in sorted(FOUNDER_GATED)])
def test_founder_gated_steps_keep_mode_approval_gates_and_owner(key):
    sop, step_id = key
    owner, mode, approval, gates = FOUNDER_GATED[key]
    row = steps(sop)[step_id]
    assert (row["owner_agent"], row["execution_mode"], row["approval"], row["gates"]) == (owner, mode, approval, gates)


def test_sales_pipeline_step_5_is_owned_by_sales_lead_and_stays_founder_gated():
    rows = list(steps("sops/workflows/sales-pipeline.md").items())
    step_id, row = rows[4]
    assert step_id == "communication-request"
    assert row["owner_agent"] == "sales-lead"
    assert row["required_capability"] == "external-communication"
    assert row["execution_mode"] == "irreversible" and row["approval"] == "founder_required"
    assert "P0_ACCEPTED" in row["gates"] and "COMMUNICATION_CREDENTIALS_BROKERED" in row["gates"]


def test_every_irreversible_step_stays_founder_gated():
    for sop, step_id, row in all_steps():
        if row["execution_mode"] == "irreversible":
            assert row["approval"] == "founder_required" and "P0_ACCEPTED" in row["gates"], (sop, step_id)


def test_control_15_sales_and_communication_is_owned_by_sales_lead():
    domains = {d["id"]: d for d in read("workspace/coverage.v1.json")["domains"]}
    assert domains["control-15"]["name"] == "Sales & communication"
    assert domains["control-15"]["owner"] == "sales-lead"
    assert domains["control-16"]["owner"] == "client-delivery-lead"


def test_preview_embeds_the_canonical_coverage_catalog():
    raw = (ROOT / "workspace/coverage.v1.json").read_bytes()
    html = (ROOT / "workspace/preview/index.html").read_text(encoding="utf-8")
    payload = re.search(r'<script id="workspace-data" type="application/json">(.*?)</script>', html, re.S).group(1)
    data = json.loads(payload)
    assert data["catalog"] == json.loads(raw)
    assert data["source"]["catalog_sha256"] == hashlib.sha256(raw).hexdigest()
    owners = {d["id"]: d["owner"] for d in data["catalog"]["domains"]}
    assert owners["control-15"] == "sales-lead"


@pytest.mark.parametrize("rel", sorted({sop for sop, _ in MOVED if sop.startswith("modules/")}))
def test_migration_ledger_newest_row_is_each_edited_research_sop(rel):
    sha = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
    edits = [r for r in read("company/single-package-migration.v1.json")["post_migration_edits"]
             if r["path"] == "venture-control/" + rel]
    assert edits and edits[-1]["sha256_after"] == sha


@pytest.mark.parametrize("key", sorted(R21_RETURNED))
def test_r21_returned_step_is_a_read_only_finance_analysis(key):
    sop, step_id = key
    old, new = R21_RETURNED[key]
    row = steps(sop)[step_id]
    assert row["owner_agent"] == new == "finance-lead" and old == "knowledge-curator"
    assert new in readers()
    assert row["execution_mode"] == "read_only" and row["approval"] == "none" and row["gates"] == []
    assert row["required_capability"] == "financial-modeling"
    assert steps(sop)["record"]["owner_agent"] == "knowledge-curator"
