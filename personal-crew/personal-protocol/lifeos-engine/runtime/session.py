"""Ephemeral conversational sessions with selected-excerpt-only persistence."""
from __future__ import annotations
import hashlib,secrets
from dataclasses import dataclass,field
from datetime import datetime,timezone,timedelta
from .store import utc_now
class SessionError(RuntimeError):pass
@dataclass
class Turn:
    turn_id:str;role:str;text:str;at:str;model_tainted:bool
@dataclass
class Session:
    session_id:str;created_at:str;expires_at:str;turns:list[Turn]=field(default_factory=list);closed:bool=False
class SessionManager:
    def __init__(self,store,ttl_minutes=120):self.store=store;self.ttl_minutes=ttl_minutes;self._sessions={}
    def start(self)->str:
        now=datetime.now(timezone.utc);sid=secrets.token_urlsafe(18);self._sessions[sid]=Session(sid,now.isoformat(),(now+timedelta(minutes=self.ttl_minutes)).isoformat());return sid
    def _get(self,sid):
        s=self._sessions.get(sid)
        if not s or s.closed:raise SessionError('session unavailable')
        if s.expires_at<=utc_now():self.close(sid);raise SessionError('session expired')
        return s
    def add_turn(self,sid,role,text)->str:
        if role not in {'user','assistant','system','tool'}:raise SessionError('unknown turn role')
        s=self._get(sid);tid=secrets.token_urlsafe(12);s.turns.append(Turn(tid,role,text,utc_now(),role!='user'));return tid
    def select_excerpt(self,sid,turn_ids,*,reason,principal,actor='user')->str:
        if principal!='user':raise SessionError('explicit user selection required')
        s=self._get(sid);chosen=[t for t in s.turns if t.turn_id in set(turn_ids)]
        if not chosen or len(chosen)!=len(set(turn_ids)):raise SessionError('selected turn not found')
        roles=sorted(set(t.role for t in chosen));tainted=any(t.model_tainted for t in chosen);text='\n'.join(f'{t.role}: {t.text}' for t in chosen)
        p={'session_id':sid,'turn_fingerprints':[hashlib.sha256((t.role+'\0'+t.text).encode()).hexdigest() for t in chosen],'roles':roles,'text':text,'reason':reason,'model_tainted':tainted,'selected_at':utc_now(),'promotable_as_explicit_user_evidence':not tainted and roles==['user']}
        return self.store.put('selected_conversation_excerpt',p,sensitivity='private',privacy_mode='private',actor=actor)
    def promote_excerpt(self,excerpt_id,services,*,principal,actor='user'):
        if principal!='user':raise SessionError('explicit user promotion required')
        e=self.store.get(excerpt_id)
        if not e or e['object_type']!='selected_conversation_excerpt':raise SessionError('excerpt not found')
        if not e['payload'].get('promotable_as_explicit_user_evidence'):raise SessionError('model-tainted or mixed excerpt cannot become explicit user evidence')
        result=services.submit_personal_evidence(e['payload']['text'],epistemic_type='explicit',source_role='selected_conversation_excerpt',sensitivity='private',privacy_mode='private',actor=actor)
        if result.get('persisted'):self.store.link(excerpt_id,result['id'],'promoted_to',actor=actor)
        return result
    def close(self,sid):
        s=self._sessions.pop(sid,None)
        if s:s.turns.clear();s.closed=True
        return {'closed':bool(s),'raw_turns_destroyed':True}
    def active_count(self):return len(self._sessions)
