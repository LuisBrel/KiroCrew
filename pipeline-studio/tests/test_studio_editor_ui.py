"""Execute the shipped click handler, including its route guard, in Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_studio_workflow_picker_and_run_context_are_human_readable():
    source = (ROOT / "ui/dist/production/page.mjs").read_text()
    # R30 M2: a src-vs-dist self-comparison was retired here (PS ships ui/dist only; no src/dist pair exists).
    assert 'type: "search"' in source and 'aria-label": "Search workflows"' in source
    assert '"Story briefs"' in source and '"Creative recipe"' in source
    assert '"recipe:model-first-fresh-sequence-v1"' in source
    assert '"Runs for the selected workflow"' in source
    assert '"Show all runs"' in source
    assert "not this workflow" in source
    assert 'position:sticky;bottom:-13px' in source
    assert '"Preparing the verified studio snapshot"' in source
    assert 'window.setTimeout(() => setLoadingSlow(true), 8000)' in source
    assert '"Retry snapshot"' in source


@pytest.mark.parametrize("selected,expected", [
    ({"provider":"local_editorial","request":{"capability":"narrated_sequence","workflow_id":"ffmpeg.narrated_visual_sequence.v2"}}, 1),
    ({"provider":"local_editorial","request":{"capability":"narrated_sequence","workflow_id":"ffmpeg.narrated_sound_sequence.v3"}}, 1),
    ({"provider":"local_editorial","request":{"capability":"narrated_sequence","workflow_id":"ffmpeg.narrated_timed_sequence.v4"}}, 0),
    ({"provider":"local_editorial","request":{"capability":"narrated_sequence","workflow_id":"ffmpeg.unknown-editor.v1"}}, 0),
    ({"provider":"retained_media","request":{"capability":"retained_media","workflow_id":"retained_media.file.v1","parameters":{"media_type":"video"}}}, 1),
    ({"provider":"retained_media","request":{"capability":"retained_media","workflow_id":"retained_media.file.v1","parameters":{"media_type":"audio"}}}, 0),
    ({"provider":"retained_media","request":{"capability":"retained_media","workflow_id":"retained_media.unknown.v1","parameters":{"media_type":"video"}}}, 0),
])
def test_editor_rebuild_click_dispatches_only_supported_route(selected, expected):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node required to execute the UI handler")
    source = (ROOT / "ui/dist/production/page.mjs").read_text()
    handler = source[source.index("  async function retakeSelected() {"):
                     source.index("  async function recover(")]
    harness = r'''
const calls = [];
const draft = {id:"saved-draft"};
const run = {id:"run:source"};
const node = {id:"edit",...SELECTED};
const requestOf = n => n.request;
const API = "/studio";
const apiRef = {current:{post:async(path,payload)=>{
  calls.push({path,payload});
  return {run_id:"studio:new",run:{id:"studio:new"},status:"submitted"};
}}};
const setBusy = () => {};
const setSnapshot = () => {};
const setRunId = () => {};
const setTab = () => {};
const setReview = value => {if(value.valid === false)throw Error(value.error)};
const arr = value => Array.isArray(value)?value:[];
HANDLER
retakeSelected().then(()=>process.stdout.write(JSON.stringify(calls))).catch(error=>{console.error(error);process.exitCode=1});
'''.replace("SELECTED", json.dumps(selected)).replace("HANDLER", handler)
    result = subprocess.run([node, "--input-type=module", "-e", harness],
                            capture_output=True, text=True, check=True)
    calls = json.loads(result.stdout)
    assert len(calls) == expected
    if expected:
        assert calls == [{"path": "/studio/retake", "payload": {
            "source_run_id": "run:source", "draft_id": "saved-draft",
            "selected_node_id": "edit",
        }}]


def test_v3_editor_button_and_handler_share_exact_allowlist_and_distribution():
    source = (ROOT / "ui/dist/production/page.mjs").read_text()
    allowlist = (
        '["ffmpeg.narrated_visual_sequence.v2", '
        '"ffmpeg.narrated_sound_sequence.v3"].includes'
    )

    # R30 M2: a src-vs-dist self-comparison was retired here (PS ships ui/dist only; no src/dist pair exists).
    assert source.count(allowlist) == 2
    assert 'typeof field.label === "string" ? field.label : key' in source


def test_background_freeze_controls_are_closed_and_source_and_dist_match():
    source = (ROOT / "ui/dist/production/page.mjs").read_text()
    # R30 M2: a src-vs-dist self-comparison was retired here (PS ships ui/dist only; no src/dist pair exists).
    assert 'studioControl.source_picker_locked === true' in source
    assert '!sourcePickerLocked' in source
    assert 'backgroundFreeze.enabled === true' in source
    assert 'editableParameters.has(key)' in source
    assert 'field.control === "select"' in source
    assert 'arr(field.options)' in source
    assert 'node.id === "freeze-background"' not in source
    assert 'String(item.id) === "source"' not in source
    assert "Sealed source and mask bundle · read only" in source


def test_run_progress_uses_completed_workflow_steps_and_safe_recovery_details():
    source = (ROOT / "ui/dist/production/page.mjs").read_text()
    # R30 M2: a src-vs-dist self-comparison was retired here (PS ships ui/dist only; no src/dist pair exists).
    assert "Workflow complete · " in source
    assert "completed workflow steps" in source
    assert "not model sampling or an ETA" in source
    assert "Elapsed " in source
    assert "recoveryStatusDetail(node)" in source
    assert "redactFailureDetail(recovery.reason)" in source
    assert "[redacted]" in source
    assert "Recovery status · " in source
    assert "actual failure diagnostic is unavailable in this snapshot." in source
    assert "node_percent" not in source
    assert "vpc-progress" not in source
    assert "redactFailureDetail(recovery.reason)" in source
    assert "String(recovery.reason" not in source


def test_run_progress_and_failure_helpers_execute_with_bounded_redaction():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node required to execute the UI helpers")
    source = (ROOT / "ui/dist/production/page.mjs").read_text()
    helpers = source[
        source.index("function workflowStepSummary(") : source.index("function tone(")
    ]
    harness = r'''
const obj = value => value && typeof value === "object" && !Array.isArray(value) ? value : {};
HELPERS
const result = {
  unknown: workflowStepSummary({status:"unknown",completed_nodes:0,total_nodes:0}),
  failed: workflowStepSummary({status:"failed",completed_nodes:1,total_nodes:3}),
  complete: workflowStepSummary({status:"candidate_complete",completed_nodes:2,total_nodes:2}),
  url: redactFailureDetail("request failed https://example.test/run?token=top-secret"),
  bearer: redactFailureDetail("authorization: Bearer bearer-secret"),
  apiKey: redactFailureDetail("api_key=api-key-secret"),
  ordinary: redactFailureDetail("GPU unavailable after 30 seconds"),
};
process.stdout.write(JSON.stringify(result));
'''.replace("HELPERS", helpers)
    result = subprocess.run(
        [node, "--input-type=module", "-e", harness],
        capture_output=True,
        text=True,
        check=True,
    )
    observed = json.loads(result.stdout)
    assert observed == {
        "unknown": "Awaiting reported workflow steps",
        "failed": "1 of 3 completed workflow steps",
        "complete": "Workflow complete · 2 completed workflow steps",
        "url": "request failed https://example.test/run?token=[redacted]",
        "bearer": "authorization=[redacted] [redacted]",
        "apiKey": "api_key=[redacted]",
        "ordinary": "GPU unavailable after 30 seconds",
    }
