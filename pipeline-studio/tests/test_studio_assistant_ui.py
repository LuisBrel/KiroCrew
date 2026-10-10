"""Exercise the explicit local-assistant controls and stale-response guards in Node."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "ui/dist/production/page.mjs"


def _node(script: str) -> dict:
    executable = shutil.which("node")
    if not executable:
        pytest.skip("Node required to execute the UI")
    result = subprocess.run(
        [executable, "--input-type=module", "-e", script],
        capture_output=True,
        text=True,
        timeout=15,
    )
    if result.returncode != 0:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


def _source() -> str:
    return PAGE.read_text(encoding="utf-8")


def _normalizers(source: str) -> str:
    return source[
        source.index("const AI_INSTRUCTION_LIMIT") : source.index("function AIReview(")
    ]


def test_assistant_controls_are_explicit_and_empty_edits_remain_untrusted():
    source = _source()
    component = source[
        source.index("function AIReview(") : source.index("export default function")
    ]
    harness = r'''
const React={Fragment:"fragment"};
const h=(type,props,...children)=>({type,props:props||{},children});
const Notice=()=>null;
const AI_INSTRUCTION_LIMIT=1600;
COMPONENT
function find(node,predicate,out=[]){
  if(!node||typeof node!=="object")return out;
  if(predicate(node))out.push(node);
  for(const child of node.children||[]){
    if(Array.isArray(child))child.forEach(value=>find(value,predicate,out));
    else find(child,predicate,out);
  }
  return out;
}
const calls={refresh:0,suggest:0,manual:[],model:[],instruction:[]};
const common={
  ai:{enabled:true,reason:"Local proposal support is implemented."},workflowId:"wf-a",
  value:'{"edits":[]}',setValue:value=>calls.manual.push(value),review:null,busy:"",
  validate:()=>{},apply:()=>{},modelId:"",instruction:"",assistant:null,aiBusy:"",
  refreshModels:()=>calls.refresh++,setModelId:value=>calls.model.push(value),
  setInstruction:value=>calls.instruction.push(value),suggest:()=>calls.suggest++
};
const empty=AIReview({...common,models:[],modelState:{status:"ready",reason:"No eligible local models are currently loaded."}});
const before=JSON.parse(JSON.stringify(calls));
const emptySelect=find(empty,node=>node.props&&node.props.id==="vpc-ai-model")[0];
const emptySuggest=find(empty,node=>node.props&&node.props.id==="vpc-ai-suggest")[0];
const refresh=find(empty,node=>node.props&&node.props.id==="vpc-ai-refresh")[0];
const loaded=AIReview({...common,models:[{id:"instance-7",model_key:"qwen/test"}],modelId:"instance-7",instruction:"Shorten the opening.",
  modelState:{status:"ready"},assistant:{unsupported:true,edits:[],explanation:"That edit is unsupported.",elapsedSeconds:0.25,
    model:{requested:"instance-7",selected:"instance-7",response:"instance-7"}}});
const loadedSelect=find(loaded,node=>node.props&&node.props.id==="vpc-ai-model")[0];
const loadedSuggest=find(loaded,node=>node.props&&node.props.id==="vpc-ai-suggest")[0];
const instruction=find(loaded,node=>node.props&&node.props.id==="vpc-ai-instruction")[0];
const manual=find(loaded,node=>node.props&&node.props.id==="vpc-proposal-json")[0];
const apply=find(loaded,node=>node.type==="button"&&(node.children||[]).includes("Apply as draft"))[0];
refresh.props.onClick(); loadedSuggest.props.onClick(); manual.props.onChange({target:{value:"manual-json"}});
const blocked=AIReview({...common,models:[{id:"instance-7",model_key:"qwen/test"}],modelId:"instance-7",instruction:"x",
  modelState:{status:"ready"},assistant:null,aiBusy:"propose",review:{valid:true,workflowId:"wf-a"}});
const blockedValidate=find(blocked,node=>node.type==="button"&&(node.children||[]).includes("Validate proposal"))[0];
const blockedApply=find(blocked,node=>node.type==="button"&&(node.children||[]).includes("Apply as draft"))[0];
const validating=AIReview({...common,models:[],modelState:{status:"ready"},busy:"proposal-validate"});
const blockedManual=find(validating,node=>node.props&&node.props.id==="vpc-proposal-json")[0];
process.stdout.write(JSON.stringify({
  before,emptySelectDisabled:emptySelect.props.disabled,emptySuggestDisabled:emptySuggest.props.disabled,
  loadedValues:(loadedSelect.children||[]).flat().map(node=>node.props.value),instructionLimit:instruction.props.maxLength,
  applyDisabled:apply.props.disabled,blockedValidate:blockedValidate.props.disabled,blockedApply:blockedApply.props.disabled,blockedManual:blockedManual.props.disabled,
  calls,text:JSON.stringify({empty,loaded})
}));
'''.replace("COMPONENT", component)
    result = _node(harness)
    assert result["before"] == {
        "refresh": 0,
        "suggest": 0,
        "manual": [],
        "model": [],
        "instruction": [],
    }
    assert result["emptySelectDisabled"] is True
    assert result["emptySuggestDisabled"] is True
    assert result["loadedValues"] == ["", "instance-7"]
    assert result["instructionLimit"] == 1600
    assert result["applyDisabled"] is True
    assert result["blockedValidate"] is True
    assert result["blockedApply"] is True
    assert result["blockedManual"] is True
    assert result["calls"]["refresh"] == 1
    assert result["calls"]["suggest"] == 1
    assert result["calls"]["manual"] == ["manual-json"]
    assert "No eligible loaded local models" in result["text"]
    assert "Refresh does not load or start a model" in result["text"]
    assert "No supported edits proposed" in result["text"]
    assert "Returned validation is informational" in result["text"]
    assert "Implementation status is not a live runtime connection" in result["text"]


def test_local_contract_normalizers_bind_exact_model_and_no_execution_boundary():
    normalizers = _normalizers(_source())
    harness = r'''
const obj=value=>value&&typeof value==="object"&&!Array.isArray(value)?value:{};
NORMALIZERS
const payload={proposal:{workflow_id:"wf-a",edits:[]},explanation:"Unsupported.",validation:{valid:true},
  model:{requested:"instance-7",selected:{instance_id:"instance-7",model_key:"qwen/test",context_length:8192},
    response:{model_instance_id:"instance-7",total_output_tokens:12,reasoning_output_tokens:0}},
  request_sha256:"a".repeat(64),response_sha256:"b".repeat(64),workflow_sha256:"c".repeat(64),elapsed_seconds:0.5,
  execution_attempted:false,production_approved:false};
const models=normalizeAiModels({models:[{id:"instance-7",model_key:"qwen/test"}],provider:"lm_studio",endpoint:"http://127.0.0.1:1234",reason:"ok",observed_at:"now"});
const accepted=normalizeAiProposal(payload,"wf-a","instance-7");
const failures=[];
for(const changed of [
  {...payload,execution_attempted:true},
  {...payload,model:{...payload.model,selected:{...payload.model.selected,instance_id:"instance-8"}}},
  {...payload,model:{...payload.model,response:{...payload.model.response,model_instance_id:"instance-8"}}}
]){
  try{normalizeAiProposal(changed,"wf-a","instance-7");failures.push(false);}catch(error){failures.push(true);}
}
let remoteRejected=false;
try{normalizeAiModels({models:[],provider:"remote",endpoint:"https://example.test"});}catch(error){remoteRejected=true;}
process.stdout.write(JSON.stringify({models,accepted,failures,remoteRejected}));
'''.replace("NORMALIZERS", normalizers)
    result = _node(harness)
    assert result["models"]["models"] == [{"id": "instance-7", "model_key": "qwen/test"}]
    assert result["accepted"]["unsupported"] is True
    assert result["accepted"]["model"] == {
        "requested": "instance-7",
        "selected": "instance-7",
        "selectedKey": "qwen/test",
        "response": "instance-7",
    }
    assert result["failures"] == [True, True, True]
    assert result["remoteRejected"] is True


def test_manual_edit_wins_over_inflight_suggestion_and_success_never_auto_validates():
    source = _source()
    handlers = source[
        source.index("  async function suggestAiEdits() {") : source.index("  async function validateProposal() {")
    ]
    harness = r'''
const obj=value=>value&&typeof value==="object"&&!Array.isArray(value)?value:{};
NORMALIZERS
let resolveRequest;
const calls=[],proposals=[],reviews=[],edits=[],assistants=[];
let aiBusy="",busy="",proposal="",aiInstruction="Shorten the opening.",aiModelId="instance-7";
const workflow={id:"wf-a"},workflowRef={current:"wf-a"},snapshot={ai:{enabled:true}},aiModels=[{id:"instance-7"}];
const aiProposalGenerationRef={current:0},proposalValidationGenerationRef={current:0},aiRequestRef={current:{token:0,busy:false}};
const apiRef={current:{post:(path,payload)=>{calls.push({path,payload});return new Promise(resolve=>{resolveRequest=resolve;});}}};
const API="/studio";
const setAiBusy=value=>{aiBusy=typeof value==="function"?value(aiBusy):value;};
const setAiAssistant=value=>{assistants.push(value);};
const setProposal=value=>{proposal=value;proposals.push(value);};
const setProposalReview=value=>reviews.push(value),setProposalEdits=value=>edits.push(value);
HANDLERS
const noAutomaticDispatch=calls.length;
const pending=suggestAiEdits();
await Promise.resolve();
changeProposal("manual-json");
const busyAfterManual=aiBusy;
resolveRequest({proposal:{workflow_id:"wf-a",edits:[{node_id:"n1",prompt:"new"}]},explanation:"ok",validation:{valid:true},
  model:{requested:"instance-7",selected:{instance_id:"instance-7",model_key:"qwen/test"},response:{model_instance_id:"instance-7"}},
  elapsed_seconds:0.2,execution_attempted:false,production_approved:false});
await pending;
const staleResult={proposal,aiBusy,busyAfterManual,assistants:[...assistants],reviews:[...reviews],edits:[...edits]};
proposals.length=0;reviews.length=0;edits.length=0;assistants.length=0;proposal="";
apiRef.current.post=async(path,payload)=>{calls.push({path,payload});return {proposal:{workflow_id:"wf-a",edits:[{node_id:"n1",prompt:"new"}]},explanation:"ok",validation:{valid:true},
  model:{requested:"instance-7",selected:{instance_id:"instance-7",model_key:"qwen/test"},response:{model_instance_id:"instance-7"}},
  elapsed_seconds:0.3,execution_attempted:false,production_approved:false};};
await suggestAiEdits();
process.stdout.write(JSON.stringify({noAutomaticDispatch,calls,staleResult,success:{proposal,proposals,reviews,edits,assistants,aiBusy}}));
'''.replace("NORMALIZERS", _normalizers(source)).replace("HANDLERS", handlers)
    result = _node(harness)
    assert result["noAutomaticDispatch"] == 0
    assert result["calls"][0] == {
        "path": "/studio/ai-propose",
        "payload": {
            "workflow_id": "wf-a",
            "instruction": "Shorten the opening.",
            "model_id": "instance-7",
        },
    }
    assert result["staleResult"]["proposal"] == "manual-json"
    assert result["staleResult"]["busyAfterManual"] == "propose"
    assert result["staleResult"]["aiBusy"] == ""
    assert result["staleResult"]["assistants"][-1] is None
    assert json.loads(result["success"]["proposal"]) == {
        "workflow_id": "wf-a",
        "edits": [{"node_id": "n1", "prompt": "new"}],
    }
    assert result["success"]["reviews"] == [None]
    assert result["success"]["edits"] == [None]
    assert result["success"]["assistants"][-1]["explanation"] == "ok"
    assert result["success"]["aiBusy"] == ""


def test_model_refresh_clears_stale_inventory_on_error_and_ignores_stale_workflow():
    source = _source()
    handler = source[
        source.index("  async function refreshAiModels() {") : source.index("  function changeAiModel(")
    ]
    harness = r'''
const obj=value=>value&&typeof value==="object"&&!Array.isArray(value)?value:{};
NORMALIZERS
const calls=[],modelWrites=[],idWrites=[],stateWrites=[];
let aiBusy="",busy="",workflow={id:"wf-a"},workflowRef={current:"wf-a"},snapshot={ai:{enabled:true}};
const aiModelsGenerationRef={current:0},aiProposalGenerationRef={current:0},aiRequestRef={current:{token:0,busy:false}};
const setAiModels=value=>modelWrites.push(value),setAiModelId=value=>idWrites.push(value),setAiAssistant=()=>{};
const setAiBusy=value=>{aiBusy=typeof value==="function"?value(aiBusy):value;};
const setAiModelState=value=>stateWrites.push(value),API="/studio";
let apiRef={current:{get:async path=>{calls.push(path);throw new Error("LM Studio unavailable");}}};
HANDLER
const noAutomaticDispatch=calls.length;
await refreshAiModels();
let resolveRequest;
apiRef.current.get=path=>{calls.push(path);return new Promise(resolve=>{resolveRequest=resolve;});};
const beforeStaleWrites=modelWrites.length;
const pending=refreshAiModels();
await Promise.resolve();
workflowRef.current="wf-b";aiModelsGenerationRef.current++;
resolveRequest({models:[{id:"late",model_key:"late/key"}],provider:"lm_studio",endpoint:"http://127.0.0.1:1234"});
await pending;
process.stdout.write(JSON.stringify({noAutomaticDispatch,calls,modelWrites,idWrites,stateWrites,beforeStaleWrites,aiBusy}));
'''.replace("NORMALIZERS", _normalizers(source)).replace("HANDLER", handler)
    result = _node(harness)
    assert result["noAutomaticDispatch"] == 0
    assert result["calls"] == ["/studio/ai-models", "/studio/ai-models"]
    assert result["modelWrites"][:2] == [[], []]
    assert result["idWrites"][:2] == ["", ""]
    assert result["stateWrites"][1]["status"] == "error"
    assert "LM Studio unavailable" in result["stateWrites"][1]["error"]
    assert len(result["modelWrites"]) == result["beforeStaleWrites"] + 1
    assert {"id": "late", "model_key": "late/key"} not in [
        item for write in result["modelWrites"] for item in write
    ]


def test_signatures_and_validation_are_workflow_bound_and_distribution_matches():
    source = _source()
    signature = source[
        source.index("const signatureFor") : source.index("const voiceOf")
    ]
    result = _node(
        signature
        + '\nconst edits=[{node_id:"n1",prompt:"x"}];process.stdout.write(JSON.stringify({a:signatureFor(edits,"wf-a"),b:signatureFor(edits,"wf-b")}));'
    )
    assert result["a"] != result["b"]
    assert 'String(proposalReview.workflowId || "") !== String(workflow.id)' in source
    assert "proposalReview.signature !== signatureFor(proposalEdits" in source
    workflow_clear = source[source.index("  useEffect(() => {", source.index("const workflows")) : source.index("  workflowRef.current")]
    assert "setProposal(\"\")" in workflow_clear
    assert "setProposalReview(null)" in workflow_clear
    assert "setProposalEdits(null)" in workflow_clear
    # R30 M2: a src-vs-dist self-comparison was retired here (PS ships ui/dist only; no src/dist pair exists).
