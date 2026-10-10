"""Advanced, provenance-safe autobiographical graph workflows."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime,timezone
from hashlib import sha256
from typing import Any,Mapping,Sequence
import json,re,uuid

class LifeGraphPolicyError(PermissionError): pass
class LifeGraphValidationError(ValueError): pass
GRAPH_TYPES={"life_epoch","autobiographical_event","person","relationship","relationship_event","place","context","group_context"}

def _now(): return datetime.now(timezone.utc).isoformat()
def _hash(payload): return sha256(json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
def _norm(value): return re.sub(r"[^a-z0-9]+"," ",str(value or "").lower()).strip()

class AdvancedLifeGraph:
    def __init__(self,store): self.store=store
    def _get(self,oid,*,sealed=False):
        row=self.store.get(oid,include_sealed=sealed)
        if not row: raise KeyError("graph object not found")
        return row
    def detect_duplicates(self, *, object_type: str, limit: int=500)->list[Mapping[str,Any]]:
        if object_type not in GRAPH_TYPES: raise LifeGraphValidationError("unsupported graph type")
        rows=self.store.query(object_types=[object_type],max_sensitivity="restricted",privacy_modes=("normal","private","restricted"),limit=limit)
        proposals=[]
        for i,a in enumerate(rows):
            for b in rows[i+1:]:
                pa,pb=a["payload"],b["payload"]
                labels=[pa.get(k) for k in ("name","title","label","display_name") if pa.get(k)]
                labels2=[pb.get(k) for k in ("name","title","label","display_name") if pb.get(k)]
                if not labels or not labels2: continue
                same=_norm(labels[0])==_norm(labels2[0]) and bool(_norm(labels[0]))
                if not same: continue
                shared=set(pa.get("evidence_ids",()) or pa.get("source_ids",())) & set(pb.get("evidence_ids",()) or pb.get("source_ids",()))
                confidence=.75 + (.15 if shared else 0)
                proposals.append({"left_id":a["id"],"right_id":b["id"],"object_type":object_type,
                    "confidence":min(confidence,.95),"reason":"normalized label match"+(" with shared provenance" if shared else ""),
                    "requires_user_confirmation":True})
        return proposals
    def propose_merge(self, *, primary_id: str, duplicate_id: str, field_strategy: Mapping[str,str]|None=None,
                      actor: str="user")->str:
        if actor!="user": raise LifeGraphPolicyError("only the user may propose a canonical merge")
        if primary_id==duplicate_id: raise LifeGraphValidationError("objects must differ")
        a,b=self._get(primary_id,sealed=True),self._get(duplicate_id,sealed=True)
        if a["object_type"]!=b["object_type"] or a["object_type"] not in GRAPH_TYPES:
            raise LifeGraphValidationError("merge types must match")
        if a.get("privacy_mode")=="sealed" or b.get("privacy_mode")=="sealed":
            raise LifeGraphPolicyError("sealed records require a dedicated sealed-data workflow")
        payload={"primary_id":primary_id,"duplicate_id":duplicate_id,"object_type":a["object_type"],
            "primary_version":a["version"],"duplicate_version":b["version"],"primary_hash":_hash(a["payload"]),
            "duplicate_hash":_hash(b["payload"]),"field_strategy":dict(field_strategy or {}),"state":"proposed",
            "requires_user_confirmation":True,"created_at":_now(),"applied_at":None}
        sensitivity=max((a.get("sensitivity","ordinary"),b.get("sensitivity","ordinary")),key=lambda x:{"public":0,"ordinary":1,"private":2,"sensitive":3,"restricted":4}.get(x,4))
        return self.store.put("lifegraph_merge_proposal",payload,sensitivity=sensitivity,actor=actor)
    def apply_merge(self, proposal_id: str, *, actor: str="user")->Mapping[str,Any]:
        if actor!="user": raise LifeGraphPolicyError("merge requires the explicit user")
        p=self._get(proposal_id,sealed=True)
        if p["object_type"]!="lifegraph_merge_proposal": raise LifeGraphValidationError("not a merge proposal")
        data=dict(p["payload"])
        if data["state"]!="proposed": raise LifeGraphPolicyError("merge proposal is not pending")
        a,b=self._get(data["primary_id"],sealed=True),self._get(data["duplicate_id"],sealed=True)
        if a["version"]!=data["primary_version"] or b["version"]!=data["duplicate_version"] or _hash(a["payload"])!=data["primary_hash"] or _hash(b["payload"])!=data["duplicate_hash"]:
            raise LifeGraphPolicyError("merge proposal is stale")
        merged=dict(a["payload"])
        for field,strategy in data.get("field_strategy",{}).items():
            if field in {"id","created_at","source_ids","evidence_ids","sensitivity","privacy_mode"}: raise LifeGraphPolicyError("protected field strategy")
            if strategy=="duplicate" and field in b["payload"]: merged[field]=b["payload"][field]
            elif strategy=="union":
                merged[field]=list(dict.fromkeys(list(merged.get(field,[]) or [])+list(b["payload"].get(field,[]) or [])))
            elif strategy not in {"primary","duplicate","union"}: raise LifeGraphValidationError("invalid merge strategy")
        provenance=list(dict.fromkeys(list(merged.get("merged_from",[]) or [])+[data["duplicate_id"]]))
        merged["merged_from"]=provenance; merged["updated_at"]=_now()
        self.store.put(a["object_type"],merged,object_id=a["id"],sensitivity=a.get("sensitivity","private"),privacy_mode=a.get("privacy_mode","normal"),actor=actor)
        duplicate=dict(b["payload"]); duplicate["merge_state"]="merged_alias"; duplicate["canonical_id"]=a["id"]; duplicate["updated_at"]=_now()
        self.store.put(b["object_type"],duplicate,object_id=b["id"],sensitivity=b.get("sensitivity","private"),privacy_mode=b.get("privacy_mode","normal"),actor=actor)
        self.store.link(b["id"],a["id"],"merged_into",{"proposal_id":proposal_id},actor=actor)
        data["state"]="applied"; data["applied_at"]=_now()
        self.store.put("lifegraph_merge_proposal",data,object_id=proposal_id,sensitivity=p.get("sensitivity","private"),actor=actor)
        return {"canonical_id":a["id"],"alias_id":b["id"],"proposal_id":proposal_id}
    def create_uncertain_date(self, *, target_id: str, earliest: str|None, latest: str|None,
                              precision: str, confidence: float, evidence_ids: Sequence[str], actor: str="user")->str:
        if actor!="user": raise LifeGraphPolicyError("uncertain dates require explicit-user confirmation")
        target=self._get(target_id,sealed=True)
        if target["object_type"] not in GRAPH_TYPES: raise LifeGraphValidationError("unsupported target")
        if precision not in {"day","month","year","range","before","after","unknown"}: raise LifeGraphValidationError("invalid precision")
        if not 0<=confidence<=1 or not evidence_ids: raise LifeGraphValidationError("confidence/evidence required")
        for eid in evidence_ids: self._get(eid,sealed=True)
        payload={"target_id":target_id,"earliest":earliest,"latest":latest,"precision":precision,"confidence":confidence,
            "evidence_ids":list(dict.fromkeys(evidence_ids)),"created_at":_now(),"confirmed_by_user":True}
        oid=self.store.put("uncertain_date",payload,sensitivity=target.get("sensitivity","private"),privacy_mode=target.get("privacy_mode","normal"),actor=actor)
        for eid in evidence_ids: self.store.link(eid,oid,"supports",actor=actor)
        self.store.link(oid,target_id,"dates",actor=actor)
        return oid
    def create_group_context(self, *, name: str, group_type: str, member_ids: Sequence[str], evidence_ids: Sequence[str],
                             start: str|None=None,end: str|None=None,actor: str="user")->str:
        if actor!="user": raise LifeGraphPolicyError("group contexts require explicit-user confirmation")
        if group_type not in {"household","family","friend_group","school","work","community","other"}: raise LifeGraphValidationError("invalid group type")
        if not name.strip() or not member_ids or not evidence_ids: raise LifeGraphValidationError("name, members and evidence required")
        sens="ordinary"; privacy="normal"; ranks={"public":0,"ordinary":1,"private":2,"sensitive":3,"restricted":4}
        for oid in [*member_ids,*evidence_ids]:
            row=self._get(oid,sealed=True)
            if ranks.get(row.get("sensitivity","ordinary"),4)>ranks[sens]: sens=row.get("sensitivity","restricted")
            if row.get("privacy_mode")=="sealed": privacy="sealed"
            elif row.get("privacy_mode") in {"restricted","private"} and privacy!="sealed": privacy=row.get("privacy_mode")
        if privacy=="sealed": raise LifeGraphPolicyError("sealed members require dedicated sealed workflow")
        payload={"name":name.strip()[:300],"group_type":group_type,"member_ids":list(dict.fromkeys(member_ids)),
            "evidence_ids":list(dict.fromkeys(evidence_ids)),"start":start,"end":end,"review_status":"confirmed",
            "created_at":_now(),"updated_at":_now()}
        oid=self.store.put("group_context",payload,sensitivity=sens,privacy_mode=privacy,actor=actor)
        for x in member_ids: self.store.link(oid,x,"has_member",actor=actor)
        for x in evidence_ids: self.store.link(x,oid,"supports",actor=actor)
        return oid
    def register_attachment_provenance(self, *, target_id: str, content_sha256: str, media_type: str,
                                       byte_size: int, storage_reference: str, source_role: str,
                                       captured_at: str|None=None,actor: str="user")->str:
        if actor!="user": raise LifeGraphPolicyError("attachment provenance requires explicit user action")
        target=self._get(target_id,sealed=True)
        if not re.fullmatch(r"[0-9a-f]{64}",content_sha256): raise LifeGraphValidationError("invalid content hash")
        if not (0<=byte_size<=2_000_000_000): raise LifeGraphValidationError("invalid attachment size")
        if not storage_reference.startswith("external:"): raise LifeGraphPolicyError("attachments must remain outside canonical database")
        if source_role not in {"user_upload","user_document","photo","recording","imported_archive","other"}: raise LifeGraphValidationError("invalid source role")
        payload={"target_id":target_id,"content_sha256":content_sha256,"media_type":media_type[:200],"byte_size":byte_size,
            "storage_reference":storage_reference[:500],"source_role":source_role,"captured_at":captured_at,"registered_at":_now(),
            "raw_attachment_persisted_in_canonical_state":False}
        oid=self.store.put("attachment_provenance",payload,sensitivity=target.get("sensitivity","private"),privacy_mode=target.get("privacy_mode","normal"),actor=actor)
        self.store.link(oid,target_id,"documents",actor=actor); return oid
    def start_reconstruction(self, *, focus: str, evidence_ids: Sequence[str], max_questions: int=8,
                             actor: str="user")->Mapping[str,Any]:
        if actor!="user": raise LifeGraphPolicyError("memory reconstruction requires the explicit user")
        if not (1<=max_questions<=8): raise LifeGraphValidationError("question limit out of bounds")
        for eid in evidence_ids: self._get(eid,sealed=True)
        templates=["What do you directly remember, without interpretation?","Approximately when could this have occurred?",
            "Who else was present or involved?","Where did it happen?","What evidence or artifact supports this memory?",
            "What parts are uncertain or reconstructed later?","What did you think it meant then?","What do you think it means now?"]
        payload={"focus":focus[:500],"evidence_ids":list(dict.fromkeys(evidence_ids)),"question_limit":max_questions,
            "state":"open","created_at":_now(),"canonical_graph_writes_created":False}
        oid=self.store.put("memory_reconstruction_session",payload,sensitivity="private",actor=actor)
        return {"session_id":oid,"questions":templates[:max_questions],"canonical_graph_writes_created":False}
