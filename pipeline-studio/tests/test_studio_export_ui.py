"""Execute output and voice UI controls with an offline App Kit stub."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def execute_ui(harness):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node required for UI execution")
    source = (ROOT / "ui/dist/production/page.mjs").read_text(encoding="utf-8")  # R30 M2: as on the Mac
    source = "\n".join(line for line in source.splitlines() if not line.startswith("import "))
    source = source.replace("export default function", "function")
    stub = """
const React = {createElement:(tag,props,...children)=>({tag,props:props||{},children:children.flat(Infinity)}),Fragment:"fragment"};
const useAppApi = () => ({});
"""
    # R30 M2 plumbing: Windows caps a command line at 32,767 characters, so the script goes in a file.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "run.mjs"
        script.write_text(stub + source + harness, encoding="utf-8")
        result = subprocess.run([node, str(script)],
                                capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(result.stdout)


def test_voice_picker_rejects_disabled_or_unadvertised_profiles():
    result = execute_ui(r"""
const patches=[];
const node={id:"voice",provider:"local_editorial",request:{capability:"text_to_speech",workflow_id:"tts.phrase_narration.v2",prompt:"Hello",parameters:{}},studio_control:{voice_options:[
{id:"local",label:"Local",provider:"qwen_customvoice",model:"qwen",status:"needs_runtime_qualification",selectable:true,reason:"Check local runtime."},
{id:"remote",label:"Remote",provider:"openrouter",model:"remote",status:"unsupported",selectable:false,reason:"Not admitted."}]}};
const tree=Inspector({workflow:{id:"recipe:test"},node,edit:null,voices:[{id:"unadvertised"}],execution:{enabled:false},onPatch:v=>patches.push(v)});
function find(n,id){if(!n||typeof n!=="object")return null;if(n.props?.id===id)return n;for(const c of n.children||[]){const r=find(c,id);if(r)return r;}return null;}
const picker=find(tree,"vpc-voice");
picker.props.onChange({target:{value:"remote"}});
picker.props.onChange({target:{value:"unadvertised"}});
picker.props.onChange({target:{value:"local"}});
process.stdout.write(JSON.stringify({patches,options:picker.children.filter(c=>c&&c.tag==="option").map(c=>({id:c.props.value,disabled:c.props.disabled===true})),missing:voiceChoices({})}));
""")
    assert result["patches"] == [{"voice_profile_id": "local"}]
    assert {"id": "remote", "disabled": True} in result["options"]
    assert not any(row["id"] == "unadvertised" for row in result["options"])
    assert result["missing"] == []

def test_export_verifies_large_video_chunks_and_final_receipt_before_download():
    result = execute_ui(r"""
const input=new Uint8Array(9*1024*1024+3).fill(71);
const digest=async value=>Buffer.from(await crypto.subtle.digest("SHA-256",value)).toString("hex");
const expected=await digest(input),run={id:"studio:"+"a".repeat(32)};
const output={path:"nodes/edit/master.mp4",bytes:input.length,sha256:expected,media_type:"video"};
let calls=0,mode="good",last=0;
const api={get:async url=>{
  calls++;
  const offset=Number(new URL("http://local"+url).searchParams.get("offset"));
  const chunk=input.slice(offset,offset+EXPORT_CHUNK_BYTES);
  return {schema_version:1,run_id:run.id,path:output.path,sha256:mode==="final"?"b".repeat(64):expected,bytes:input.length,mime_type:"video/mp4",offset:mode==="offset"?offset+1:offset,next_offset:offset+chunk.length,complete:offset+chunk.length===input.length,chunk_sha256:mode==="chunk"?"c".repeat(64):await digest(chunk),data_base64:Buffer.from(chunk).toString("base64")};
}};
const complete=await exportVideoBytes(api,run,output,(n)=>last=n,()=>false);
const good={calls,bytes:complete.bytes.length,sha:await digest(complete.bytes),last};
const failures={};
for(const scenario of ["chunk","offset","final"]){
  mode=scenario;calls=0;
  try{await exportVideoBytes(api,run,scenario==="final"?{...output,sha256:"b".repeat(64)}:output,()=>{},()=>false);}
  catch(error){failures[scenario]={error:error.message,calls};}
}
calls=0;
try{await exportVideoBytes(api,run,output,()=>{},()=>true);}catch(error){failures.cancel={error:error.message,calls};}
process.stdout.write(JSON.stringify({good,expected,failures}));
""")
    assert result["good"] == {"calls": 10, "bytes": 9 * 1024 * 1024 + 3,
                              "sha": result["expected"], "last": 9 * 1024 * 1024 + 3}
    assert result["failures"]["chunk"] == {"error": "Download chunk hash differs.", "calls": 1}
    assert result["failures"]["offset"]["calls"] == 1
    assert result["failures"]["final"] == {
        "error": "Complete video hash differs from the run receipt.", "calls": 10}
    assert result["failures"]["cancel"] == {"error": "Download cancelled.", "calls": 0}

def test_export_cancellation_aborts_supported_sdk_request():
    result = execute_ui(r"""
const control=new AbortController();let aborted=false,calls=0;
const api={get:async (_url,init)=>new Promise((resolve,reject)=>{
  calls++;
  init.signal.addEventListener("abort",()=>{aborted=true;reject(new Error("aborted"));},{once:true});
  queueMicrotask(()=>control.abort());
})};
let error="";
try {await exportVideoBytes(api,{id:"run:test"},{path:"video.mp4",bytes:10,sha256:"a".repeat(64),media_type:"video"},()=>{},()=>control.signal.aborted,control.signal);} catch(e){error=e.message;}
const configured={studio_control:{model_options:[{id:"fixed",selectable:false}]}};
process.stdout.write(JSON.stringify({aborted,calls,error,readonly:modelOptions(configured),legacy:modelOptions({request:{model_options:["unqualified"]}})}));
""")
    assert result["aborted"] is True
    assert result["calls"] == 1
    assert result["error"] == "aborted"
    assert result["readonly"] == []
    assert result["legacy"] == []
