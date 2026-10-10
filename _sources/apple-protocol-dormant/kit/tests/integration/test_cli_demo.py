import json, os, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def test_cli_demo(tmp_path):
    env=os.environ.copy(); env["PYTHONPATH"]=":".join(str(ROOT/p) for p in ["packages/apple-agents-core/src","packages/apple-agents-cli/src"])
    result=subprocess.run([sys.executable,"-m","apple_agents_cli","demo","--output-directory",str(tmp_path)],cwd=ROOT,env=env,capture_output=True,text=True)
    assert result.returncode==0,result.stderr; assert 'COMPLETED' in result.stdout
