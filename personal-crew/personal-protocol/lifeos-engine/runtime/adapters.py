"""Provider-neutral adapter protocol with taint, health and idempotency metadata."""
from __future__ import annotations
from abc import ABC, abstractmethod
import uuid
from dataclasses import dataclass,asdict
from .store import utc_now
class AdapterError(RuntimeError):pass
@dataclass(frozen=True)
class CapabilityDescriptor:
    adapter_id:str;action_level:str;mode:str;external_effect:bool;input_trust:str;idempotency:str;health:str='healthy'
    def as_dict(self):return asdict(self)
class BaseAdapter(ABC):
    descriptor=CapabilityDescriptor('base','A1','read_only',False,'trusted','safe_retry')
    def health(self):return {'adapter_id':self.descriptor.adapter_id,'status':self.descriptor.health,'checked_at':utc_now()}
    @abstractmethod
    def invoke(self,*,actor,idempotency_key=None,**kwargs):raise NotImplementedError
class SandboxReadAdapter(BaseAdapter):
    def __init__(self,adapter_id='sandbox_read',records=None,input_trust='untrusted'):
        self.records=records or [];self.descriptor=CapabilityDescriptor(adapter_id,'A1','read_only',False,input_trust,'safe_retry')
    def invoke(self,*,actor,query=None,idempotency_key=None,**kwargs):
        rows=list(self.records) if query is None else [r for r in self.records if str(query).lower() in str(r).lower()]
        return {'records':rows,'tainted':self.descriptor.input_trust=='untrusted','adapter_id':self.descriptor.adapter_id}
class StagingAdapter(BaseAdapter):
    def __init__(self,adapter_id,kind,action_level='A4'):
        self.kind=kind;self.descriptor=CapabilityDescriptor(adapter_id,action_level,'stage_only',True,'untrusted','idempotency_key_required')
        self._seen={}
    def invoke(self,*,actor,idempotency_key=None,**kwargs):
        if not idempotency_key:raise AdapterError('idempotency key required')
        if idempotency_key in self._seen:return self._seen[idempotency_key]
        result={'staged':True,'id':str(uuid.uuid4()),'kind':self.kind,'actor':actor,'payload':kwargs,'created_at':utc_now(),'requires_explicit_user_approval':True,'idempotency_key':idempotency_key,'tainted_input':True};self._seen[idempotency_key]=result;return result
class UnavailableAdapter(BaseAdapter):
    def __init__(self,adapter_id,reason='not configured'):self.reason=reason;self.descriptor=CapabilityDescriptor(adapter_id,'A0','unavailable',False,'unknown','none','unavailable')
    def invoke(self,*,actor,**kwargs):raise AdapterError(self.reason)
