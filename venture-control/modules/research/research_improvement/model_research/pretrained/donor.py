from __future__ import annotations

"""Explicit local-cache-only donor loading; no remote code, token lookup or download.

Adapted from Neural Rule Packing Lab. Acquisition/licence review and native
resource admission must happen separately. A supplied hash is identity, not a grant.
"""
from dataclasses import asdict, dataclass
import importlib.metadata
import json
import os
import platform
from pathlib import Path
import re
import sys
from typing import Any, Literal
import torch
from ._paths import external_directory

IMMUTABLE_REVISION = re.compile(r'(?:[0-9a-f]{40}|[0-9a-f]{64})\Z')
MODEL_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}/[A-Za-z0-9][A-Za-z0-9_.-]{0,95}\Z')


@dataclass(frozen=True)
class DonorSpec:
    model_id: str
    revision: str
    task: Literal['causal-lm','embedding'] = 'causal-lm'
    tokenizer_id: str | None = None
    tokenizer_revision: str | None = None
    trust_remote_code: bool = False
    license_id: str | None = None
    expected_architecture: str | None = None
    dtype: str = 'auto'

    def validate(self, *, allow_non_hash_revision=False):
        if allow_non_hash_revision is not False:
            raise ValueError('Mutable or abbreviated revisions are not supported')
        if not isinstance(self.model_id,str) or not MODEL_ID.fullmatch(self.model_id):
            raise ValueError('Model identity must be owner/name, not a URL or path')
        if not isinstance(self.revision,str) or not IMMUTABLE_REVISION.fullmatch(self.revision):
            raise ValueError('A full immutable model commit hash is required')
        if self.task not in ('causal-lm','embedding') or self.trust_remote_code is not False:
            raise ValueError('Unsupported task or executable model code request')
        if (self.tokenizer_id is None)!=(self.tokenizer_revision is None):
            raise ValueError('A separate tokenizer needs both identity and revision')
        if self.tokenizer_id is not None:
            if not isinstance(self.tokenizer_id,str) or not MODEL_ID.fullmatch(self.tokenizer_id):
                raise ValueError('Invalid tokenizer identity')
            if not isinstance(self.tokenizer_revision,str) or not IMMUTABLE_REVISION.fullmatch(self.tokenizer_revision):
                raise ValueError('A full immutable tokenizer hash is required')
        if self.license_id is not None and (not isinstance(self.license_id,str) or not self.license_id.strip() or len(self.license_id)>256):
            raise ValueError('Invalid licence reference')
        if self.expected_architecture is not None and (not isinstance(self.expected_architecture,str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,128}', self.expected_architecture)):
            raise ValueError('Invalid architecture name')
        _dtype(self.dtype)

    @classmethod
    def from_json(cls,path):
        p=Path(path).absolute()
        if p.resolve()!=p or not p.is_file() or p.stat().st_size>16_384:
            raise ValueError('Invalid donor specification file')
        result=cls(**json.loads(p.read_bytes()));result.validate();return result

    def to_json(self,path):
        self.validate();destination=Path(path).absolute()
        external_directory(destination.parent,must_exist=True)
        if destination.resolve()!=destination:raise ValueError('Redirected specification destination')
        with destination.open('x',encoding='utf8') as f:
            json.dump(asdict(self),f,indent=2,sort_keys=True,allow_nan=False)
            f.write('\n')


@dataclass(frozen=True)
class EnvironmentAudit:
    python:str
    platform:str
    torch:str
    transformers:str|None
    peft:str|None
    accelerate:str|None
    safetensors:str|None
    huggingface_hub:str|None
    cuda_available:bool
    cuda_version:str|None
    mps_available:bool
    cpu_count:int|None
    deterministic_algorithms:bool


def _version(name):
    try:return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:return None


def audit_environment():
    return EnvironmentAudit(sys.version,platform.platform(),torch.__version__,
        *[_version(n) for n in ('transformers','peft','accelerate','safetensors','huggingface_hub')],
        torch.cuda.is_available(),torch.version.cuda,
        bool(hasattr(torch.backends,'mps') and torch.backends.mps.is_available()),
        os.cpu_count(),torch.are_deterministic_algorithms_enabled())


def write_environment_audit(path):
    audit=audit_environment();p=Path(path).absolute();external_directory(p.parent,must_exist=True)
    if p.resolve()!=p:raise ValueError('Redirected output')
    with p.open('x',encoding='utf8') as f:
        json.dump(asdict(audit),f,indent=2,sort_keys=True);f.write('\n')
    return audit


def _dtype(name):
    if not isinstance(name,str):raise ValueError('Invalid dtype')
    mapping={'auto':'auto','fp32':torch.float32,'float32':torch.float32,
             'fp16':torch.float16,'float16':torch.float16,'bf16':torch.bfloat16,'bfloat16':torch.bfloat16}
    if name not in mapping:raise ValueError('Unsupported dtype')
    return mapping[name]


def load_donor(spec:DonorSpec, *, device_map:str|dict[str,Any]|None=None,
               local_files_only=True, cache_directory=None):
    spec.validate()
    if local_files_only is not True:
        raise PermissionError('This library does not download models; acquire an approved snapshot separately')
    if not spec.license_id:
        raise ValueError('Record the reviewed model licence before loading')
    if cache_directory is None:
        raise ValueError('An explicit external local cache is required')
    cache=external_directory(cache_directory,must_exist=True)
    try:
        from transformers import AutoModel,AutoModelForCausalLM,AutoTokenizer
    except ImportError as exc:
        raise RuntimeError('Optional transformers dependency is unavailable; nothing was downloaded') from exc
    common={'trust_remote_code':False,'local_files_only':True,'cache_dir':str(cache),'token':False}
    tokenizer=AutoTokenizer.from_pretrained(spec.tokenizer_id or spec.model_id,
        revision=spec.tokenizer_revision or spec.revision,**common)
    cls=AutoModelForCausalLM if spec.task=='causal-lm' else AutoModel
    model=cls.from_pretrained(spec.model_id,revision=spec.revision,torch_dtype=_dtype(spec.dtype),
        device_map=device_map,use_safetensors=True,**common)
    if spec.expected_architecture and getattr(model.config,'model_type',None)!=spec.expected_architecture:
        raise ValueError('Loaded architecture differs from the specification')
    return model,tokenizer
