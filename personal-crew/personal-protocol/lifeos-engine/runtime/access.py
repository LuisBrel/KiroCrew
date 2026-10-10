"""Role-scoped Luis-B retrieval profiles."""
from __future__ import annotations
import json
from pathlib import Path
from .paths import default_root

class AccessError(PermissionError): pass
class AccessProfiles:
    def __init__(self,root: str|Path|None=None):
        self.root=Path(root or default_root()); payload=json.loads((self.root/'config/agent_access.json').read_text(encoding='utf-8')); self.profiles=payload['profiles']
    def profile(self,name:str)->dict:
        if name not in self.profiles: raise AccessError(f'unknown access profile: {name}')
        return self.profiles[name]
    def query_args(self,name:str)->dict:
        p=self.profile(name); return {'object_types':None if p['types']=='*' else p['types'],'max_sensitivity':p['max_sensitivity'],'privacy_modes':('normal','private','restricted')}
    def allows_sealed(self,name:str,principal:str)->bool: return principal=='user' and bool(self.profile(name).get('sealed'))
