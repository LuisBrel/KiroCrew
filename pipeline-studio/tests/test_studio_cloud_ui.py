"""Execute the cloud-authority UI helpers without a browser or network."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_cloud_authority_helpers_bind_raw_saved_workflow_and_keep_local_start_compatible():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node required to execute the UI helpers")
    source = (ROOT / "ui/dist/production/page.mjs").read_text()
    helpers = source[source.index("const arr =") : source.index("function elapsed(")]
    harness = r"""
HELPERS
const workflowSha = "a".repeat(64);
const reference = {openrouter_image:{path:"workspace/private/image-approvals/approved.json",sha256:"b".repeat(64)}};
const cloudDraft = {id:"draft-a",workflowSha256:workflowSha,execution:{enabled:false,reason:"This route requires exact, current cloud execution authority.",cloud_authority_required:true,cloud_providers:["openrouter_image"],local_constraints_passed:true}};
const localDraft = {id:"draft-local",workflowSha256:"c".repeat(64),execution:{enabled:true,cloud_authority_required:false}};
const response = {draft_id:"draft-a",draft_workflow_sha256:workflowSha,execution:{enabled:true,reason:"Exact cloud authority is current; execution remains a runtime check.",cloud_authority_required:true,cloud_providers:["openrouter_image"],local_constraints_passed:true},authorities:[{provider:"openrouter_image",approval_sha256:"b".repeat(64),approval_id:"approval-1",expires_at:"2030-01-01T00:00:00Z"}]};
const approvals = cloudApprovalMap(reference, cloudProviders(cloudDraft.execution));
const checked = cloudCheckResponse(response, cloudDraft, approvals, cloudProviders(cloudDraft.execution));
const observed = {
  local: cloudStartPayload(localDraft, null, {}),
  cloud: cloudStartPayload(cloudDraft, checked, reference),
  staleReference: cloudCheckMatches(checked, cloudDraft, {openrouter_image:{...reference.openrouter_image,sha256:"d".repeat(64)}}, cloudProviders(cloudDraft.execution)),
  switchedDraft: cloudCheckMatches(checked, {...cloudDraft,id:"draft-b"}, reference, cloudProviders(cloudDraft.execution)),
};
let missing = "";
try { cloudStartPayload(cloudDraft, checked, {openrouter_image:{path:"workspace/private/image-approvals/approved.json",sha256:"short"}}); } catch (error) { missing = error.message; }
observed.missing = missing;
process.stdout.write(JSON.stringify(observed));
""".replace("HELPERS", helpers)
    result = subprocess.run([node, "--input-type=module", "-e", harness],
                            capture_output=True, text=True, check=True)
    observed = json.loads(result.stdout)
    assert observed["local"] == {"draft_id": "draft-local"}
    assert observed["cloud"] == {
        "draft_id": "draft-a",
        "approvals": {"openrouter_image": {
            "path": "workspace/private/image-approvals/approved.json",
            "sha256": "b" * 64,
        }},
    }
    assert observed["staleReference"] is False
    assert observed["switchedDraft"] is False
    assert observed["missing"] == "Enter a canonical approval path and SHA-256 for openrouter_image."


def test_cloud_ui_source_distribution_and_closed_request_shape_match():
    source = (ROOT / "ui/dist/production/page.mjs").read_text()
    # R30 M2: a src-vs-dist self-comparison was retired here (PS ships ui/dist only; no src/dist pair exists).
    assert 'API + "/cloud-check", { draft_id: String(saved.id), approvals }' in source
    assert 'cloudStartPayload(draft, cloudCheck, cloudApprovals)' in source
    assert 'draft_workflow_sha256' in source
    assert 'local_constraints_passed !== true' in source
    assert 'CLOUD_APPROVAL_PROVIDERS = ["openrouter_image", "openrouter_video"]' in source
    assert "API key" in source
    assert "bounded local health probes" in source
    assert "!snapshot.execution.enabled" in source


def test_cloud_start_handler_admits_only_bound_authority_for_false_saved_execution():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node required to execute the UI handler")
    source = (ROOT / "ui/dist/production/page.mjs").read_text()
    helpers = source[source.index("const arr =") : source.index("function elapsed(")]
    handler = source[source.index("  async function start() {"):
                     source.index("  async function retakeSelected()")]
    harness = r'''
HELPERS
const calls = [], reviews = [];
const API = "/studio";
const workflowSha = "a".repeat(64);
const draft = {id:"draft-a",workflowSha256:workflowSha,execution:{enabled:false,reason:"This route requires exact, current cloud execution authority.",cloud_authority_required:true,cloud_providers:["openrouter_image"],local_constraints_passed:true}};
const snapshot = {execution:{enabled:true}};
const cloudApprovals = {openrouter_image:{path:"workspace/private/image-approvals/approved.json",sha256:"b".repeat(64)}};
const authorities = [{provider:"openrouter_image",approval_sha256:"b".repeat(64),approval_id:"approval-1",expires_at:"2030-01-01T00:00:00Z"}];
let cloudCheck = cloudCheckResponse({draft_id:"draft-a",draft_workflow_sha256:workflowSha,execution:{enabled:true,reason:"Exact cloud authority is current.",cloud_authority_required:true,cloud_providers:["openrouter_image"],local_constraints_passed:true},authorities}, draft, cloudApprovals, cloudProviders(draft.execution));
const apiRef = {current:{post:async(path,payload)=>{calls.push({path,payload});return {run_id:"studio:run",status:"submitted"};}}};
const setBusy = () => {}, setRunId = () => {}, setTab = () => {}, setReview = value => reviews.push(value), refresh = async () => {};
HANDLER
start().then(async () => {
  cloudCheck = null;
  await start();
  cloudCheck = cloudCheckResponse({draft_id:"draft-a",draft_workflow_sha256:workflowSha,execution:{enabled:true,reason:"Exact cloud authority is current.",cloud_authority_required:true,cloud_providers:["openrouter_image"],local_constraints_passed:true},authorities}, draft, cloudApprovals, cloudProviders(draft.execution));
  snapshot.execution.enabled = false;
  await start();
  process.stdout.write(JSON.stringify({calls,reviews}));
}).catch(error=>{console.error(error);process.exitCode=1});
'''.replace("HELPERS", helpers).replace("HANDLER", handler)
    result = subprocess.run([node, "--input-type=module", "-e", harness],
                            capture_output=True, text=True, check=True)
    observed = json.loads(result.stdout)
    assert observed["calls"] == [{
        "path": "/studio/start",
        "payload": {"draft_id": "draft-a", "approvals": {
            "openrouter_image": {
                "path": "workspace/private/image-approvals/approved.json",
                "sha256": "b" * 64,
            },
        }},
    }]
    assert observed["reviews"][-1]["error"] == "Check matching existing cloud approvals before launch."



def test_the_price_note_names_the_approval_check_not_a_missing_integration():
    # R33: the quote note said a paid launch "still requires separate approval and app integration",
    # but launch is admitted only after "Check existing approval" binds an approval to the saved draft.
    source = (ROOT / "ui/dist/production/page.mjs").read_text(encoding="utf-8")
    assert "app integration" not in source
    assert ("Client estimate, not a provider-enforced spending cap. A paid launch also needs an existing "
            "approval bound to this saved workflow (Check existing approval, below).") in source
    assert '"Check matching existing cloud approvals before launch."' in source
