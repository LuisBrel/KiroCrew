from pathlib import Path
import tempfile,pytest
from runtime.store import LifeStore
from runtime.pilot_protocol import PilotProtocol,REQUIRED_CHECKS,PilotPolicyError

def test_pilot_requires_all_content_free_checks():
 td=tempfile.TemporaryDirectory(); s=LifeStore(Path(td.name)/"x.db"); p=PilotProtocol(s); pid=p.start(instance_id="test-instance")
 with pytest.raises(PilotPolicyError): p.complete(pid)
 for check in REQUIRED_CHECKS: p.record(pid,check_id=check,outcome="pass",receipt={"operation":check,"integrity":"ok","private_text":"must not persist"})
 out=p.complete(pid); assert out["state"]=="complete" and not out["remaining"]
 blob=str(s.query(object_types=["pilot_check"],limit=100)); assert "must not persist" not in blob and "private_text" not in blob
 s.close(); td.cleanup()

def test_failed_or_blocked_check_prevents_completion():
 td=tempfile.TemporaryDirectory(); s=LifeStore(Path(td.name)/"x.db"); p=PilotProtocol(s); pid=p.start(instance_id="x")
 for check in REQUIRED_CHECKS: p.record(pid,check_id=check,outcome="fail" if check==REQUIRED_CHECKS[0] else "pass",receipt={"operation":check})
 with pytest.raises(PilotPolicyError): p.complete(pid)
 s.close(); td.cleanup()
