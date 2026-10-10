import json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_deterministic_evals(tmp_path):
    script=ROOT/"packages/agent-eval-lab/evals/run_evals.py"; result=subprocess.run([sys.executable,str(script),"--report-dir",str(tmp_path)],capture_output=True,text=True)
    assert result.returncode==0,result.stderr; report=json.loads((tmp_path/"eval-report.json").read_text()); assert report["cases"]>=25 and report["failed"]==0
