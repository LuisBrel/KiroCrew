"""Content-free controlled pilot protocol for a real encrypted LifeOS instance."""
from __future__ import annotations
from datetime import datetime,timezone
from hashlib import sha256
from typing import Any,Mapping,Sequence
import json,uuid

class PilotPolicyError(PermissionError): pass
class PilotValidationError(ValueError): pass

REQUIRED_CHECKS=(
 "encrypted_store_open_close","integrity_check","verified_backup","restore_rehearsal",
 "temporary_journal_non_persistence","selected_evidence_persistence","luis_b_correction",
 "lineage_erasure","connector_grant_revocation","sealed_data_isolation",
 "kce_capability_evidence","fresh_reopen",
)

def _now(): return datetime.now(timezone.utc).isoformat()
def _digest(value): return sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

class PilotProtocol:
 def __init__(self,store): self.store=store
 def start(self, *, instance_id: str, duration_days: int=7, actor: str="user") -> str:
  if actor!="user": raise PilotPolicyError("pilot start requires the explicit user")
  if not (1<=duration_days<=30): raise PilotValidationError("pilot duration out of bounds")
  existing=self.store.query(object_types=["pilot_plan"],max_sensitivity="private",limit=100)
  if any(x["payload"].get("state")=="active" for x in existing): raise PilotPolicyError("an active pilot already exists")
  payload={"instance_hash":sha256(instance_id.encode()).hexdigest(),"duration_days":duration_days,"required_checks":list(REQUIRED_CHECKS),
   "state":"active","started_at":_now(),"completed_at":None,"external_telemetry":False,"personal_content_persisted_in_receipts":False}
  return self.store.put("pilot_plan",payload,sensitivity="private",actor=actor)
 def record(self, pilot_id: str, *, check_id: str, outcome: str, receipt: Mapping[str,Any], actor: str="user") -> str:
  if actor!="user": raise PilotPolicyError("pilot checks require the explicit user")
  plan=self.store.get(pilot_id,include_sealed=True)
  if not plan or plan["object_type"]!="pilot_plan" or plan["payload"].get("state")!="active": raise PilotPolicyError("pilot is not active")
  if check_id not in REQUIRED_CHECKS: raise PilotValidationError("unknown pilot check")
  if outcome not in {"pass","fail","blocked"}: raise PilotValidationError("invalid outcome")
  # Receipts are reduced to bounded non-content fields and a digest.
  allowed={k:receipt.get(k) for k in ("operation","object_count","integrity","duration_ms","error_class","artifact_sha256") if k in receipt}
  payload={"pilot_id":pilot_id,"check_id":check_id,"outcome":outcome,"receipt_digest":_digest(receipt),"bounded_receipt":allowed,
   "recorded_at":_now(),"personal_content_persisted":False,"credentials_persisted":False}
  oid=self.store.put("pilot_check",payload,sensitivity="private",actor=actor)
  self.store.link(pilot_id,oid,"has_check",actor=actor); return oid
 def status(self,pilot_id: str)->Mapping[str,Any]:
  plan=self.store.get(pilot_id,include_sealed=True)
  if not plan or plan["object_type"]!="pilot_plan": raise KeyError("pilot not found")
  rows=[x["payload"] for x in self.store.query(object_types=["pilot_check"],max_sensitivity="private",limit=1000) if x["payload"].get("pilot_id")==pilot_id]
  latest={}
  for row in rows: latest[row["check_id"]]=row
  passed=sorted(k for k,v in latest.items() if v["outcome"]=="pass")
  return {"pilot_id":pilot_id,"state":plan["payload"]["state"],"required":list(REQUIRED_CHECKS),"passed":passed,
   "failed":sorted(k for k,v in latest.items() if v["outcome"]=="fail"),"blocked":sorted(k for k,v in latest.items() if v["outcome"]=="blocked"),
   "remaining":sorted(set(REQUIRED_CHECKS)-set(passed)),"external_telemetry":False}
 def complete(self,pilot_id: str,*,actor: str="user")->Mapping[str,Any]:
  if actor!="user": raise PilotPolicyError("pilot completion requires the explicit user")
  status=self.status(pilot_id)
  if status["remaining"] or status["failed"] or status["blocked"]: raise PilotPolicyError("all required pilot checks must pass")
  row=self.store.get(pilot_id,include_sealed=True); payload=dict(row["payload"]); payload.update(state="complete",completed_at=_now())
  self.store.put("pilot_plan",payload,object_id=pilot_id,sensitivity="private",actor=actor)
  return {**status,"state":"complete","completion_digest":_digest({"pilot_id":pilot_id,"passed":status["passed"]})}
