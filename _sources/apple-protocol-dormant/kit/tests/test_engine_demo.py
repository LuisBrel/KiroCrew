from pathlib import Path
from apple_agents_core.engine import AgentEngine, run_demo

def feature(path): path.write_text("# Feature\n\n## Problem\nP\n\n## User outcome\nO\n\n## In scope\nI\n\n## Out of scope\nO\n\n## Acceptance criteria\n- A\n"); return path
def test_demo_completes_with_checkpoints(tmp_path):
    result=run_demo(tmp_path); assert result["state"]=="COMPLETED"; assert result["report"]
def test_pause_resume_reconciles(tmp_path):
    ws=tmp_path/"ws"; ws.mkdir(); engine=AgentEngine(ws); engine.initialize(); plan=engine.plan(feature(ws/"FEATURE.md"),auto_approve=True)
    engine.db.transition_run(plan["run_id"],__import__('apple_agents_core.models',fromlist=['RunState']).RunState.RUNNING,actor="test")
    assert engine.pause()["state"]=="PAUSED"; assert engine.resume()["state"]=="RUNNING"
