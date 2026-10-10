"""Execute Studio UI proof that the retired vector layer editor is absent."""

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


def test_retired_vector_projection_has_no_layer_position_controls():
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
const inputLabels=()=>[];
const Empty=()=>null,Notice=()=>null,LocalVideoPicker=()=>null,FirstFrameEditor=()=>null;
const cloudProviders=()=>[];const cloudCheckMatches=()=>false;const voiceChoices=()=>[];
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
  id:"scene",provider:"vector_animation",
  request:{capability:"vector_animation",workflow_id:"vector_2d.scene.v1",
    parameters:{scene:{read_only:true,summary:"Historical scene"}},
    vector_editor:{source_scene_sha256:"a".repeat(64),width:1080,height:1920,
      layers:[{id:"subject",parent:null,role:"subject"}]}}
};
const tree=Inspector({
  workflow:{id:"historical",nodes:[retired]},node:retired,edit:null,voices:[],count:0,
  canSave:false,draft:null,review:null,busy:"",execution:{enabled:false,reason:"retired"},
  selectedRun:null,hostedQuote:null,onQuote:()=>{},onPatch:value=>patches.push(value),
  onValidate:()=>{},onSave:()=>{},onStart:()=>{},onRetake:()=>{}
});
const labels=find(tree,node=>node.props&&typeof node.props["aria-label"]==="string")
  .map(node=>node.props["aria-label"]);
const buttons=find(tree,node=>node.type==="button")
  .map(node=>(node.children||[]).flat().join(""));
process.stdout.write(JSON.stringify({labels,buttons,patches,text:JSON.stringify(tree)}));
""".replace("INSPECTOR", inspector)
    result = _node(harness)
    assert all("offset" not in label.lower() for label in result["labels"])
    assert all("layer" not in label.lower() for label in result["buttons"])
    assert result["patches"] == []
    assert "Apply layer offset" not in result["text"]
    assert "Parent transforms can affect" not in result["text"]


def test_retired_vector_editor_code_is_absent_from_source_and_distribution():
    source = PAGE.read_text(encoding="utf-8")
    assert "function qualifiedVectorEditor(" not in source
    assert "function LayerPositionEditor(" not in source
    assert "layer_offsets" not in source
    # R30 M2: a src-vs-dist self-comparison was retired here (PS ships ui/dist only; no src/dist pair exists).
