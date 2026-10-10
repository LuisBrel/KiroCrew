from __future__ import annotations

"""Opt-in module/adapter diagnostics and bounded checkpoint manifests.

Adapted from Neural Rule Packing Lab. Planning does not freeze parameters;
attachment is an explicit mutation. Export parity is not capability or release
approval. File identity checks do not replace the managed storage boundary.
"""
from dataclasses import asdict,dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
from typing import Iterable
import torch
from torch import Tensor,nn
from .._validation import integer,finite
from ._paths import external_directory


@dataclass(frozen=True)
class ModuleRecord:
    name:str
    class_name:str
    parameters:int
    trainable_parameters:int
    weight_shape:tuple[int,...]|None


@dataclass(frozen=True)
class ModuleAudit:
    model_class:str
    model_type:str|None
    total_parameters:int
    trainable_parameters:int
    linear_modules:tuple[ModuleRecord,...]
    embedding_modules:tuple[ModuleRecord,...]
    normalization_modules:tuple[ModuleRecord,...]
    recurrent_modules:tuple[ModuleRecord,...]
    def to_dict(self):return asdict(self)


def _module_record(name,module):
    direct=list(module.parameters(recurse=False));w=getattr(module,'weight',None)
    return ModuleRecord(name,type(module).__name__,sum(p.numel() for p in direct),
        sum(p.numel() for p in direct if p.requires_grad),tuple(w.shape) if w is not None else None)


def audit_modules(model):
    linear=[];embeddings=[];norms=[];recurrent=[]
    for name,module in model.named_modules():
        if not name:continue
        record=_module_record(name,module);kind=type(module).__name__.lower()
        if isinstance(module,nn.Linear):linear.append(record)
        if isinstance(module,nn.Embedding):embeddings.append(record)
        if 'norm' in kind:norms.append(record)
        if isinstance(module,(nn.GRU,nn.GRUCell,nn.LSTM,nn.LSTMCell,nn.RNN)) or any(s in kind for s in ('mamba','deltanet','state','ssm','recurrent')):
            recurrent.append(record)
    return ModuleAudit(type(model).__name__,getattr(getattr(model,'config',None),'model_type',None),
        sum(p.numel() for p in model.parameters()),sum(p.numel() for p in model.parameters() if p.requires_grad),
        tuple(linear),tuple(embeddings),tuple(norms),tuple(recurrent))


DEFAULT_LORA_PATTERNS=(r'(?:^|\.)(?:q_proj|k_proj|v_proj|o_proj)$',
 r'(?:^|\.)(?:gate_proj|up_proj|down_proj|gate_up_proj)$',
 r'(?:^|\.)(?:in_proj|out_proj|x_proj|dt_proj)$',
 r'(?:^|\.)(?:qkv_proj|kv_proj|query_key_value|dense)$')
EXCLUDES=(r'(?:^|\.)(?:lm_head|embed_tokens|token_embedding)$',r'(?:^|\.)(?:vision|visual|image|audio)(?:\.|$)')


def select_lora_targets(model,*,include_patterns:Iterable[str]=DEFAULT_LORA_PATTERNS,exclude_patterns:Iterable[str]=EXCLUDES):
    includes=tuple(re.compile(p) for p in include_patterns);excludes=tuple(re.compile(p) for p in exclude_patterns)
    return tuple(sorted(name for name,m in model.named_modules() if isinstance(m,nn.Linear)
        and any(p.search(name) for p in includes) and not any(p.search(name) for p in excludes)))


def freeze_matching(model,patterns):
    compiled=tuple(re.compile(p) for p in patterns);frozen=[]
    for name,p in model.named_parameters():
        if any(r.search(name) for r in compiled):p.requires_grad_(False);frozen.append(name)
    return tuple(frozen)


@dataclass(frozen=True)
class AdapterPlan:
    target_modules:tuple[str,...]
    rank:int=16
    alpha:int=32
    dropout:float=0.0
    frozen_parameters:tuple[str,...]=()
    def validate(self):
        if not self.target_modules or len(set(self.target_modules))!=len(self.target_modules):
            raise ValueError('Require unique adapter targets')
        if any(not isinstance(x,str) or not x for x in (*self.target_modules,*self.frozen_parameters)):
            raise ValueError('Invalid module/parameter name')
        integer(self.rank,'rank',1,1024);integer(self.alpha,'alpha',1,65536)
        finite(self.dropout,'dropout',0,1)
        if self.dropout==1:raise ValueError('Dropout must be below one')


def plan_lora(model,*,rank=16,alpha=32,dropout=0.0):
    pattern=re.compile(EXCLUDES[1])
    frozen=tuple(n for n,_ in model.named_parameters() if pattern.search(n))
    plan=AdapterPlan(select_lora_targets(model),rank,alpha,dropout,frozen);plan.validate();return plan


def attach_lora(model,plan):
    plan.validate();modules=dict(model.named_modules());params=dict(model.named_parameters())
    if any(n not in modules or not isinstance(modules[n],nn.Linear) for n in plan.target_modules):
        raise ValueError('Planned adapter targets do not match this model')
    if any(n not in params for n in plan.frozen_parameters):raise ValueError('Planned frozen parameter is absent')
    try:
        from peft import LoraConfig,TaskType,get_peft_model
    except ImportError as exc:raise RuntimeError('Optional peft dependency unavailable') from exc
    adapted=get_peft_model(model,LoraConfig(task_type=TaskType.CAUSAL_LM,r=plan.rank,lora_alpha=plan.alpha,
        lora_dropout=plan.dropout,bias='none',target_modules=list(plan.target_modules)))
    for n in plan.frozen_parameters:params[n].requires_grad_(False)
    return adapted


@dataclass(frozen=True)
class TensorComparison:
    shape:tuple[int,...]
    max_absolute_error:float
    mean_absolute_error:float
    cosine_similarity:float
    allclose:bool


def compare_logit_tensors(left,right,*,atol=1e-5,rtol=1e-4):
    finite(atol,'absolute tolerance',0);finite(rtol,'relative tolerance',0)
    if left.shape!=right.shape or not left.numel():raise ValueError('Nonempty same-shaped tensors required')
    a,b=left.detach().float().cpu(),right.detach().float().cpu()
    if not torch.isfinite(a).all() or not torch.isfinite(b).all():raise ValueError('Non-finite logits')
    difference=(a-b).abs()
    cosine=float(F_cosine(a,b))
    return TensorComparison(tuple(left.shape),float(difference.max()),float(difference.mean()),cosine,
        bool(torch.allclose(a,b,atol=atol,rtol=rtol)))


def F_cosine(a,b):
    return torch.nn.functional.cosine_similarity(a.flatten()[None],b.flatten()[None]).item()


def _extract_logits(output):
    value=getattr(output,'logits',None)
    if not isinstance(value,Tensor):raise TypeError('Model output must expose logits')
    return value


def merge_adapter(peft_model,*,batch,atol=2e-4,rtol=2e-3):
    peft_model.eval()
    with torch.no_grad():original=_extract_logits(peft_model(**batch)).detach().cpu()
    merged=peft_model.merge_and_unload(safe_merge=True).eval()
    with torch.no_grad():revised=_extract_logits(merged(**batch)).detach().cpu()
    comparison=compare_logit_tensors(original,revised,atol=atol,rtol=rtol)
    if not comparison.allclose:raise ValueError('Merged logits exceed tolerance')
    return merged,comparison,original


@dataclass(frozen=True)
class FileRecord:
    path:str
    bytes:int
    sha256:str


@dataclass(frozen=True)
class DirectoryManifest:
    root:str
    files:tuple[FileRecord,...]
    total_bytes:int
    aggregate_sha256:str
    def to_dict(self):return {'root':self.root,'files':[asdict(f) for f in self.files],
        'total_bytes':self.total_bytes,'aggregate_sha256':self.aggregate_sha256}


def _sha256(path,cap):
    before=path.lstat()
    if path.resolve()!=path or not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or before.st_size>cap:
        raise ValueError('Invalid, linked or oversized checkpoint file')
    h=hashlib.sha256();count=0
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        if (os.fstat(f.fileno()).st_ino,os.fstat(f.fileno()).st_dev)!=(before.st_ino,before.st_dev):
            raise ValueError('File identity changed')
        for chunk in iter(lambda:f.read(1<<20),b''):
            count+=len(chunk)
            if count>cap:raise ValueError('Manifest byte budget exceeded')
            h.update(chunk)
        after=os.fstat(f.fileno())
    if (before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
        raise ValueError('Checkpoint file changed while hashing')
    return h.hexdigest(),count


def build_directory_manifest(root,ignore_names=('MANIFEST.json',),*,max_bytes=2*1024**3,max_files=10000):
    root=external_directory(root,must_exist=True)
    if tuple(ignore_names)!=('MANIFEST.json',):raise ValueError('Only the root manifest may be excluded')
    integer(max_bytes,'manifest byte budget',1,2**50);integer(max_files,'manifest file budget',1,100000)
    records=[];aggregate=hashlib.sha256();total=0;count=0;pending=[root]
    while pending:
        folder=pending.pop()
        for path in sorted(folder.iterdir()):
            count+=1
            if count>max_files:raise ValueError('Manifest entry budget exceeded')
            s=path.lstat()
            if path.resolve()!=path or s.st_dev!=root.stat().st_dev:raise ValueError('Symlink or nested filesystem refused')
            if stat.S_ISDIR(s.st_mode):pending.append(path);continue
            if path==root/'MANIFEST.json':
                if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1:raise ValueError('Unsafe manifest file')
                continue
            h,n=_sha256(path,max_bytes-total);total+=n
            records.append(FileRecord(path.relative_to(root).as_posix(),n,h))
    records.sort(key=lambda r:r.path)
    for r in records:aggregate.update(f'{r.path}\0{r.sha256}\0{r.bytes}\n'.encode())
    return DirectoryManifest('.',tuple(records),total,aggregate.hexdigest())


def write_directory_manifest(root):
    manifest=build_directory_manifest(root);p=Path(root).absolute()/'MANIFEST.json'
    with p.open('x',encoding='utf8') as f:
        json.dump(manifest.to_dict(),f,indent=2,sort_keys=True);f.write('\n')
    return manifest


def verify_directory_manifest(root):
    root=external_directory(root,must_exist=True);p=root/'MANIFEST.json'
    if p.resolve()!=p or not p.is_file() or p.stat().st_size>4*1024*1024:raise ValueError('Invalid manifest')
    expected=json.loads(p.read_bytes());actual=build_directory_manifest(root).to_dict()
    if expected!=actual:raise ValueError('Directory manifest mismatch')
