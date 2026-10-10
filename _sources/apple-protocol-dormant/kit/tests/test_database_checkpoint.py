from pathlib import Path
from datetime import UTC, datetime, timedelta
import pytest
from apple_agents_core.checkpoints import create_checkpoint, validate_checkpoint
from apple_agents_core.db import Database
from apple_agents_core.errors import PolicyViolationError
from apple_agents_core.models import RunState, TaskSpec, TaskState

def setup_db(tmp_path):
    db=Database(tmp_path/"state.sqlite3"); db.migrate(); project=db.create_project("P",tmp_path); run=db.create_run(project,"F"); return db,run
def spec(): return TaskSpec(id="AA-001",title="Valid task",role="Engineer",file_scopes=["src/**"],acceptance_criteria=["done"],required_tests=["unit"])
def test_transaction_rolls_back_and_migration_is_idempotent(tmp_path):
    db,run=setup_db(tmp_path); db.migrate()
    with pytest.raises(RuntimeError):
        with db.transaction() as c: c.execute("INSERT INTO agents VALUES (?,?,?,?,?)",("a","r","mock",1,"now")); raise RuntimeError()
    with db.connect() as c: assert c.execute("SELECT count(*) FROM agents").fetchone()[0]==0
def test_reviewer_independence_and_approval_single_use(tmp_path):
    db,run=setup_db(tmp_path); db.add_task(run,spec(),TaskState.READY)
    with pytest.raises(PolicyViolationError): db.record_review(run,"AA-001","same","same","APPROVED",[])
    approval=db.request_approval(run,"external.write",{"path":"x"},"agent",10); db.decide_approval(approval,True,"human"); db.consume_approval(approval,"external.write",{"path":"x"})
    with pytest.raises(PolicyViolationError): db.consume_approval(approval,"external.write",{"path":"x"})
def test_checkpoint_hash_and_snapshot(tmp_path):
    db,run=setup_db(tmp_path); cp=create_checkpoint(db,tmp_path/"state",run,1,{"task_graph":{},"pending_approvals":[]})
    meta=validate_checkpoint(Path(cp["path"])); assert meta["run_id"]==run and (Path(cp["path"])/"state.sqlite3").is_file()
