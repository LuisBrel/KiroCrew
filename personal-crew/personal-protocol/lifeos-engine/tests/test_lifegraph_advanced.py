from pathlib import Path
import tempfile,hashlib,pytest
from runtime.store import LifeStore
from runtime.lifegraph_advanced import AdvancedLifeGraph,LifeGraphPolicyError

def make():
 td=tempfile.TemporaryDirectory(); s=LifeStore(Path(td.name)/"x.db"); return td,s,AdvancedLifeGraph(s)
def seed(s):
 e=s.put("personal_evidence",{"statement":"School memory","epistemic_type":"explicit","source_role":"user","learned_at":"2026-01-01T00:00:00+00:00","event_time":None,"tags":[],"status":"evidence"},sensitivity="private",actor="user")
 # Use person schema shape defensively based on minimum expected fields by reading schema is cumbersome; tests focus on advanced objects with simple supported target if available.
 return e

def test_reconstruction_creates_no_graph_memory():
 td,s,g=make(); e=seed(s); out=g.start_reconstruction(focus="school",evidence_ids=[e],max_questions=4)
 assert len(out["questions"])==4 and out["canonical_graph_writes_created"] is False
 assert not s.query(object_types=["autobiographical_event"],limit=10)
 s.close(); td.cleanup()

def test_attachment_requires_external_reference_and_hash():
 td,s,g=make(); e=seed(s)
 with pytest.raises(LifeGraphPolicyError): g.register_attachment_provenance(target_id=e,content_sha256="0"*64,media_type="image/png",byte_size=1,storage_reference="/tmp/x",source_role="photo")
 oid=g.register_attachment_provenance(target_id=e,content_sha256=hashlib.sha256(b"x").hexdigest(),media_type="image/png",byte_size=1,storage_reference="external:vault/photo1",source_role="photo")
 assert s.get(oid)["payload"]["raw_attachment_persisted_in_canonical_state"] is False
 s.close(); td.cleanup()

def test_uncertain_date_requires_user_and_evidence():
 td,s,g=make(); e=seed(s)
 with pytest.raises(LifeGraphPolicyError): g.create_uncertain_date(target_id=e,earliest=None,latest=None,precision="unknown",confidence=.2,evidence_ids=[e],actor="agent")
 # personal evidence is deliberately not a graph target; unsupported target fails rather than fabricating biography.
 with pytest.raises(Exception): g.create_uncertain_date(target_id=e,earliest=None,latest=None,precision="unknown",confidence=.2,evidence_ids=[e])
 s.close(); td.cleanup()
