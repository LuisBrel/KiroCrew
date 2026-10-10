"""Staged-action, approval, expiry, and receipt core."""
from __future__ import annotations
from datetime import datetime,timezone,timedelta
from .store import utc_now
class ActionError(RuntimeError):pass
class ActionManager:
    def __init__(self,store):self.store=store
    def stage(self,skill_id,agent_id,payload,*,action_level='A3',ttl_minutes=30,actor=None):
        if action_level=='A6':raise ActionError('A6 high-impact action is never autonomous')
        now=datetime.now(timezone.utc);p={'skill_id':skill_id,'agent_id':agent_id,'action_level':action_level,'payload':payload,'status':'staged','created_at':now.isoformat(),'expires_at':(now+timedelta(minutes=ttl_minutes)).isoformat(),'explicit_approval_required':action_level in {'A4','A5'}}
        return self.store.put('action_proposal',p,sensitivity='private',privacy_mode='private',actor=actor or agent_id)
    def approve(self,action_id,*,principal,actor='user'):
        if principal!='user':raise ActionError('explicit user approval required')
        row=self.store.get(action_id)
        if not row:raise ActionError('action not found')
        p=dict(row['payload'])
        if p['status']!='staged':raise ActionError('action is not staged')
        if p['expires_at']<=utc_now():p['status']='expired';self.store.put('action_proposal',p,object_id=action_id,sensitivity=row['sensitivity'],privacy_mode=row['privacy_mode'],actor=actor);raise ActionError('action approval is stale')
        p['status']='approved';p['approved_at']=utc_now();p['approved_by']='user';self.store.put('action_proposal',p,object_id=action_id,sensitivity=row['sensitivity'],privacy_mode=row['privacy_mode'],actor=actor);return p
    def deny(self,action_id,*,principal,actor='user'):
        if principal!='user':raise ActionError('explicit user decision required')
        row=self.store.get(action_id);p=dict(row['payload']);p['status']='denied';p['denied_at']=utc_now();self.store.put('action_proposal',p,object_id=action_id,sensitivity=row['sensitivity'],privacy_mode=row['privacy_mode'],actor=actor);return p
    def execute(self,action_id,executor,*,principal='user',actor='action_gatekeeper'):
        row=self.store.get(action_id)
        if not row:raise ActionError('action not found')
        p=dict(row['payload'])
        if p['explicit_approval_required'] and p['status']!='approved':raise ActionError('approved action required')
        if p['expires_at']<=utc_now():raise ActionError('action expired')
        result=executor(dict(p['payload']));receipt={'action_id':action_id,'skill_id':p['skill_id'],'status':'executed','result_summary':str(result)[:1000],'executed_at':utc_now(),'principal':principal}
        rid=self.store.put('action_receipt',receipt,sensitivity='private',privacy_mode='private',actor=actor);self.store.link(action_id,rid,'produced',actor=actor);p['status']='executed';self.store.put('action_proposal',p,object_id=action_id,sensitivity=row['sensitivity'],privacy_mode=row['privacy_mode'],actor=actor);return {'receipt_id':rid,'result':result}
    def expire_stale(self,actor='action_gatekeeper'):
        ids=[]
        for row in self.store.query(['action_proposal'],max_sensitivity='private',limit=1000):
            p=dict(row['payload'])
            if p['status'] in {'staged','approved'} and p['expires_at']<=utc_now():p['status']='expired';self.store.put('action_proposal',p,object_id=row['id'],sensitivity=row['sensitivity'],privacy_mode=row['privacy_mode'],actor=actor);ids.append(row['id'])
        return ids
