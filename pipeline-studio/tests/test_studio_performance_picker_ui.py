"""Execute Studio UI proof that the retired performance picker is absent."""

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


def test_retired_performance_projection_does_not_render_a_picker():
    source = PAGE.read_text(encoding="utf-8")
    inspector = source[source.index("function Inspector(") : source.index("function Runs(")]
    harness = r"""
const React={Fragment:"fragment"};
const h=(type,props,...children)=>({type,props:props||{},children});
const arr=value=>Array.isArray(value)?value:[];
const obj=value=>value&&typeof value==="object"&&!Array.isArray(value)?value:{};
const requestOf=node=>obj(node&&node.request);
const promptOf=node=>typeof requestOf(node).prompt==="string"?requestOf(node).prompt:"";
const paramsOf=node=>({...obj(requestOf(node).parameters)});
const voiceOf=node=>typeof requestOf(node).voice_profile_id==="string"?requestOf(node).voice_profile_id:"";
const modelOptions=()=>[];
const voiceChoices=()=>[];
const cloudProviders=()=>[];
const cloudCheckMatches=()=>false;
const inputLabels=()=>[];
const Empty=()=>null,Notice=()=>null,LocalVideoPicker=()=>null,FirstFrameEditor=()=>null;
INSPECTOR
function find(node,predicate,out=[]){
  if(!node||typeof node!=="object")return out;
  if(predicate(node))out.push(node);
  for(const child of node.children||[]) {
    if(Array.isArray(child))child.forEach(value=>find(value,predicate,out));
    else find(child,predicate,out);
  }
  return out;
}
const patches=[];
const retired={
  id:"reaction",provider:"ivo_svg_gesture",
  request:{capability:"svg_character_gesture",workflow_id:"animation_2d.ivo_station.v1",
    parameters:{source_path:"art/ivo.svg"},
    performance_editor:{current_id:"held",options:[{id:"held"},{id:"follow_through"}]}}
};
const tree=Inspector({
  workflow:{id:"historical",nodes:[retired]},node:retired,edit:null,voices:[],count:0,
  canSave:false,draft:null,review:null,busy:"",execution:{enabled:false,reason:"retired"},
  selectedRun:null,hostedQuote:null,onQuote:()=>{},onPatch:value=>patches.push(value),
  onValidate:()=>{},onSave:()=>{},onStart:()=>{},onRetake:()=>{}
});
process.stdout.write(JSON.stringify({
  pickerCount:find(tree,node=>node.props&&node.props.id==="vpc-performance").length,
  patches,text:JSON.stringify(tree)
}));
""".replace("INSPECTOR", inspector)
    result = _node(harness)
    assert result["pickerCount"] == 0
    assert result["patches"] == []
    assert "Follow through" not in result["text"]


def test_proposal_parser_rejects_retired_performance_id():
    source = PAGE.read_text(encoding="utf-8")
    parser = source[source.index("function parseProposal(") : source.index("const AI_INSTRUCTION_LIMIT")]
    harness = r"""
const arr=value=>Array.isArray(value)?value:[];
const obj=value=>value&&typeof value==="object"&&!Array.isArray(value)?value:{};
PARSER
let result;
try {
  result={ok:true,value:parseProposal(JSON.stringify({edits:[
    {node_id:"reaction",performance_id:"held"}
  ]}),{id:"historical",nodes:[{id:"reaction"}]})};
} catch(error) {
  result={ok:false,error:String(error.message||error)};
}
process.stdout.write(JSON.stringify(result));
""".replace("PARSER", parser)
    result = _node(harness)
    assert result["ok"] is False
    assert "unsupported fields" in result["error"]

