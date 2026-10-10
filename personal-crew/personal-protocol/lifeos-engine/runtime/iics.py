"""Persistent Identity Intake & Calibration System (IICS)."""
from __future__ import annotations
from datetime import datetime,timezone,timedelta
from typing import Any
from .store import utc_now

DEFAULT_DOMAINS = (
    'identity',
    'biography',
    'life_timeline',
    'childhood',
    'education',
    'career',
    'values',
    'beliefs',
    'worldview',
    'principles',
    'meaning_purpose',
    'motivations',
    'goals',
    'priorities',
    'aspirations',
    'preferences',
    'interests',
    'communication_style',
    'decision_style',
    'risk_tolerance',
    'strengths',
    'weaknesses',
    'skills',
    'knowledge',
    'study_patterns',
    'work_patterns',
    'attention_focus',
    'habits',
    'routines',
    'sleep',
    'energy',
    'food',
    'activity',
    'health_preferences',
    'emotional_patterns',
    'coping_recovery',
    'relationships',
    'social_preferences',
    'important_people',
    'responsibilities',
    'finances',
    'travel',
    'leisure',
    'important_memories',
    'formative_experiences',
    'places_contexts',
    'constraints_resources',
    'aspirational_self',
    'future_self',
)

class IICSError(RuntimeError): pass
class IICSManager:
    def __init__(self,store,services=None): self.store=store;self.services=services
    def initialize_domains(self,domains=None,actor='iics')->list[str]:
        existing={r['payload']['domain'] for r in self.store.query(['calibration_domain'],max_sensitivity='sensitive',limit=1000)};ids=[]
        for domain in domains or DEFAULT_DOMAINS:
            if domain in existing:continue
            payload={'domain':domain,'coverage':0.0,'confidence':0.0,'freshness':1.0,'calibration_debt':1.0,'updated_at':utc_now(),'blocked':False}
            ids.append(self.store.put('calibration_domain',payload,sensitivity='private',privacy_mode='private',actor=actor))
        return ids
    def coverage(self)->list[dict[str,Any]]:
        rows=self.store.query(['calibration_domain'],max_sensitivity='sensitive',limit=1000);return sorted(rows,key=lambda r:(-r['payload']['calibration_debt'],r['payload']['domain']))
    @staticmethod
    def score(*,uncertainty:float,relevance:float,contradiction:float=0.0,freshness_need:float=0.0,expected_use:float=0.5,burden:float=0.2,sensitivity_cost:float=0.2,interruption_cost:float=0.2)->float:
        raw=.25*uncertainty+.22*relevance+.15*contradiction+.12*freshness_need+.12*expected_use+.14*(1-burden)-.08*sensitivity_cost-.12*interruption_cost
        return round(max(0.0,min(1.0,raw)),4)
    def queue_question(self,question:str,*,target_domain:str,reason:str,uncertainty=.5,relevance=.5,contradiction=0.0,freshness_need=0.0,expected_use=.5,burden=.2,sensitivity='private',interruption_cost=.2,actor='iics')->str:
        domains={x['payload']['domain']:x for x in self.coverage()}
        if target_domain in domains and domains[target_domain]['payload'].get('blocked'):raise IICSError('calibration domain is blocked')
        sensitivity_cost={'public':0,'ordinary':.1,'private':.25,'sensitive':.5,'restricted':.8}.get(sensitivity,.5)
        score=self.score(uncertainty=uncertainty,relevance=relevance,contradiction=contradiction,freshness_need=freshness_need,expected_use=expected_use,burden=burden,sensitivity_cost=sensitivity_cost,interruption_cost=interruption_cost)
        payload={'question':question,'target_domain':target_domain,'reason':reason,'uncertainty':float(uncertainty),'relevance':float(relevance),'interruption_cost':float(interruption_cost),'priority_score':score,'status':'queued','sensitivity':sensitivity,'created_at':utc_now()}
        return self.store.put('calibration_question',payload,sensitivity=sensitivity,privacy_mode='private',actor=actor)
    def next_question(self,*,dedicated=False,urgent=False)->dict[str,Any]|None:
        if urgent:return None
        rows=self.store.query(['calibration_question'],max_sensitivity='sensitive',limit=1000)
        queued=[r for r in rows if r['payload'].get('status') in {'queued','deferred'}]
        if not dedicated:queued=[r for r in queued if r['payload'].get('interruption_cost',1)<=.35]
        return max(queued,key=lambda r:r['payload'].get('priority_score',0),default=None)
    def start_session(self,*,mode='general',time_budget_minutes=None,domains=None,actor='user')->str:
        payload={'mode':mode,'time_budget_minutes':time_budget_minutes,'domains':domains or [],'status':'active','started_at':utc_now(),'answered':0,'skipped':0,'deferred':0}
        return self.store.put('calibration_session',payload,sensitivity='private',privacy_mode='private',actor=actor)
    def answer(self,question_id:str,answer:str,*,session_id=None,event_time=None,sensitivity='private',actor='user')->dict[str,Any]:
        q=self.store.get(question_id)
        if not q or q['object_type']!='calibration_question':raise IICSError('question not found')
        payload={'question_id':question_id,'session_id':session_id,'answer':answer,'answered_at':utc_now(),'event_time':event_time,'status':'accepted'}
        aid=self.store.put('calibration_answer',payload,sensitivity=sensitivity,privacy_mode='private',actor=actor);self.store.link(question_id,aid,'answered_by',actor=actor)
        qp=dict(q['payload']);qp['status']='answered';self.store.put('calibration_question',qp,object_id=question_id,sensitivity=q['sensitivity'],privacy_mode=q['privacy_mode'],actor=actor)
        evidence=None
        if self.services:
            evidence=self.services.submit_personal_evidence(answer,epistemic_type='explicit',source_role='iics_answer',event_time=event_time,sensitivity=sensitivity,privacy_mode='private',actor=actor,tags=[qp['target_domain']])
            if evidence.get('persisted'):self.store.link(aid,evidence['id'],'accepted_as',actor=actor)
        self._update_domain(qp['target_domain'],coverage_delta=.05,confidence_delta=.06,debt_delta=-.08,actor=actor)
        if session_id:self._increment_session(session_id,'answered',actor)
        return {'answer_id':aid,'evidence':evidence,'evidence_id':evidence.get('id') if isinstance(evidence,dict) else None}
    def _increment_session(self,session_id,field,actor):
        s=self.store.get(session_id)
        if not s:return
        p=dict(s['payload']);p[field]=int(p.get(field,0))+1;self.store.put('calibration_session',p,object_id=session_id,sensitivity=s['sensitivity'],privacy_mode=s['privacy_mode'],actor=actor)
    def _update_domain(self,domain,*,coverage_delta=0,confidence_delta=0,debt_delta=0,actor='iics'):
        row=next((x for x in self.coverage() if x['payload']['domain']==domain),None)
        if not row:
            self.initialize_domains([domain],actor=actor);row=next(x for x in self.coverage() if x['payload']['domain']==domain)
        p=dict(row['payload']);p['coverage']=max(0,min(1,p['coverage']+coverage_delta));p['confidence']=max(0,min(1,p['confidence']+confidence_delta));p['calibration_debt']=max(0,min(1,p['calibration_debt']+debt_delta));p['freshness']=1.0;p['updated_at']=utc_now();self.store.put('calibration_domain',p,object_id=row['id'],sensitivity=row['sensitivity'],privacy_mode=row['privacy_mode'],actor=actor)
    def disposition(self,question_id:str,action:str,*,session_id=None,actor='user')->dict:
        if action not in {'later','skip','never_ask'}:raise IICSError('unknown disposition')
        q=self.store.get(question_id)
        if not q:raise IICSError('question not found')
        p=dict(q['payload']);p['status']={'later':'deferred','skip':'skipped','never_ask':'blocked'}[action]
        if action=='later':p['deferred_until']=(datetime.now(timezone.utc)+timedelta(days=7)).isoformat();p['priority_score']=round(max(0,p['priority_score']-.1),4)
        self.store.put('calibration_question',p,object_id=question_id,sensitivity=q['sensitivity'],privacy_mode=q['privacy_mode'],actor=actor)
        if action=='never_ask':self.block_domain(p['target_domain'],actor=actor)
        if session_id:self._increment_session(session_id,'deferred' if action=='later' else 'skipped',actor)
        return {'question_id':question_id,'status':p['status']}
    def block_domain(self,domain:str,actor='user'):
        row=next((x for x in self.coverage() if x['payload']['domain']==domain),None)
        if not row:self.initialize_domains([domain],actor=actor);row=next(x for x in self.coverage() if x['payload']['domain']==domain)
        p=dict(row['payload']);p['blocked']=True;p['updated_at']=utc_now();self.store.put('calibration_domain',p,object_id=row['id'],sensitivity=row['sensitivity'],privacy_mode=row['privacy_mode'],actor=actor)
