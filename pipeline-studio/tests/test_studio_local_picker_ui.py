"""Execute the shipped picker binding handler, including stale-response rejection."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

@pytest.mark.parametrize("case,expected", [("valid",1),("invalid",0),("stale",0)])
def test_local_picker_binds_only_checked_current_selection(case, expected):
    node=shutil.which("node")
    if not node:
        pytest.skip("Node required")
    source=(ROOT/"ui/dist/production/page.mjs").read_text()
    handler=source[source.index("  async function chooseLocalVideo(path) {"):source.index("  const rows = arr(library && library.items);")]
    harness=r"""
const CASE=CASE_VALUE, serial={current:0}, calls=[], patches=[], errors=[];
const API="/studio";
const setPending=()=>{}; const setError=e=>errors.push(e);
const onPatch=p=>patches.push(p);
const api={post:async(path,payload)=>{calls.push({path,payload});if(CASE==="stale")serial.current++;return {parameters:{source_path:payload.source_path,sha256:CASE==="invalid"?"bad":"a".repeat(64),bytes:123,media_type:"video"}};}};
HANDLER
await chooseLocalVideo("workspace/assets/card.mp4");
process.stdout.write(JSON.stringify({calls,patches,errors}));
""".replace("CASE_VALUE",json.dumps(case)).replace("HANDLER",handler)
    result=subprocess.run([node,"--input-type=module","-e",harness],capture_output=True,text=True,check=True,timeout=15)
    out=json.loads(result.stdout)
    assert len(out["patches"])==expected
    assert out["calls"]==[{"path":"/studio/local-video","payload":{"source_path":"workspace/assets/card.mp4"}}]
    if expected:
        assert out["patches"][0]["parameters"]=={"source_path":"workspace/assets/card.mp4","sha256":"a"*64,"bytes":123,"media_type":"video"}
