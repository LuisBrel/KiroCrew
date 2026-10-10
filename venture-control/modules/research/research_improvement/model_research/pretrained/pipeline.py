from __future__ import annotations

"""Explicit bounded local-cache adapter/merge/reload reference.

This is NOT wired to a native KiroCrew task or an automatic model-training loop.
No downloads, credentials, remote code or source-tree checkpoint writes are allowed.
Native resource admission, hidden evaluation and actual model promotion are external.
"""
from dataclasses import asdict,dataclass
import hashlib
import json
from pathlib import Path
import random
import time
from typing import Iterable
import torch
import torch.nn.functional as F
from .._validation import finite,integer
from ._paths import external_directory
from .donor import DonorSpec,load_donor,write_environment_audit
from .integration import (attach_lora,audit_modules,compare_logit_tensors,merge_adapter,
    plan_lora,verify_directory_manifest,write_directory_manifest)


@dataclass(frozen=True)
class PipelineConfig:
    steps:int=2
    learning_rate:float=2e-4
    max_length:int=96
    rank:int=8
    alpha:int=16
    seed:int=0
    device:str='cpu'
    maximum_wall_seconds:int=120

    def validate(self):
        integer(self.steps,'steps',1,1000);finite(self.learning_rate,'learning rate',1e-9,.1)
        integer(self.max_length,'sequence length',2,4096);integer(self.rank,'rank',1,256)
        integer(self.alpha,'alpha',1,65536);integer(self.seed,'seed',0,2**31-1)
        integer(self.maximum_wall_seconds,'cooperative time limit',1,3600)
        if self.device not in ('cpu','cuda','mps'):raise ValueError('Unsupported device')


DEFAULT_TEXTS=('Binary rule: 0 AND 0 = 0.','Binary rule: 0 AND 1 = 0.',
    'Binary rule: 1 AND 0 = 0.','Binary rule: 1 AND 1 = 1.',
    'A reusable procedure applies one verified transition at every step.',
    'Exact mutable code belongs in reversible runtime memory.')


def _device(name):
    if name=='cuda' and not torch.cuda.is_available():raise RuntimeError('CUDA unavailable')
    if name=='mps' and not (hasattr(torch.backends,'mps') and torch.backends.mps.is_available()):raise RuntimeError('MPS unavailable')
    return torch.device(name)


def _sync(device):
    if device.type=='cuda':torch.cuda.synchronize(device)
    elif device.type=='mps':torch.mps.synchronize()


def _texts(values):
    result=[];total=0
    for value in values:
        if not isinstance(value,str) or not value.strip():raise ValueError('Training text must be nonempty')
        total+=len(value)
        if len(result)>=128 or total>32768:raise ValueError('Training-text budget exceeded')
        result.append(value)
    if not result:raise ValueError('No training examples')
    return result


def _tokenize(tokenizer,texts,max_length,device):
    if tokenizer.pad_token_id is None:
        if tokenizer.eos_token_id is None:raise ValueError('Tokenizer needs a pad or EOS token')
        tokenizer.pad_token=tokenizer.eos_token
    encoded=tokenizer(list(texts),return_tensors='pt',padding=True,truncation=True,max_length=max_length)
    result={key:value.to(device) for key,value in encoded.items() if key in ('input_ids','attention_mask','token_type_ids')}
    tokens=result.get('input_ids')
    if tokens is None or tokens.ndim!=2 or tokens.shape[1]<2:raise ValueError('Need at least two tokens per training sequence')
    if tokens.shape[0]>128 or tokens.shape[1]>max_length:raise ValueError('Tokenizer exceeded declared shape budget')
    return result


def _logits(model,batch):
    logits=getattr(model(**batch),'logits',None)
    if not isinstance(logits,torch.Tensor):raise TypeError('Causal model must expose logits')
    return logits


def _digest(tensor):return hashlib.sha256(tensor.detach().float().cpu().contiguous().numpy().tobytes()).hexdigest()


def _write(path,value):
    with path.open('x',encoding='utf8') as f:json.dump(value,f,indent=2,sort_keys=True,allow_nan=False);f.write('\n')


def run_pinned_pipeline(spec:DonorSpec,*,output_directory:str|Path,
                        config:PipelineConfig=PipelineConfig(),texts:Iterable[str]=DEFAULT_TEXTS,
                        local_files_only=True,runtime_root=None,cache_directory=None):
    """Intentional API tightening: explicit external runtime root/cache are required."""
    spec.validate();config.validate()
    if spec.task!='causal-lm':raise ValueError('Training pipeline requires a causal language model')
    if local_files_only is not True:raise PermissionError('Acquisition must be a separate approved task')
    if not spec.license_id:raise ValueError('Record reviewed model licence')
    if runtime_root is None or cache_directory is None:raise ValueError('Explicit runtime root and local cache required')
    root=external_directory(runtime_root,must_exist=True)
    output=external_directory(output_directory)
    cache=external_directory(cache_directory,must_exist=True)
    if output==root or not output.is_relative_to(root) or cache.is_relative_to(output) or output.is_relative_to(cache):
        raise ValueError('Fresh output must be inside runtime root, disjoint from cache')
    if output.exists():raise FileExistsError('Never overwrite an earlier experiment')
    examples=_texts(texts);device=_device(config.device)
    # Dependency availability checked before creating any output directory.
    import importlib.util
    if importlib.util.find_spec('transformers') is None or importlib.util.find_spec('peft') is None:
        raise RuntimeError('Optional transformers/peft dependencies unavailable; nothing was installed')
    output.mkdir(parents=True,exist_ok=False)
    (output/'.incomplete').write_text('Retain failed evidence; not a completed model package.\n')
    started=time.monotonic()
    def deadline():
        if time.monotonic()-started>config.maximum_wall_seconds:raise TimeoutError('Cooperative pipeline time limit exceeded')
    try:
        _write(output/'plan.json',{'donor':asdict(spec),'config':asdict(config),
            'texts_sha256':hashlib.sha256(json.dumps(examples,ensure_ascii=False).encode()).hexdigest(),
            'local_files_only':True,'promotion_authorized':False})
        write_environment_audit(output/'environment.json')
        random.seed(config.seed);torch.manual_seed(config.seed)
        tick=time.perf_counter();model,tokenizer=load_donor(spec,local_files_only=True,cache_directory=cache)
        model.to(device);_sync(device);load_seconds=time.perf_counter()-tick;deadline()
        audit=audit_modules(model);_write(output/'module_audit.json',audit.to_dict())
        plan=plan_lora(model,rank=config.rank,alpha=config.alpha)
        adapted=attach_lora(model,plan).to(device)
        if hasattr(adapted.config,'use_cache'):adapted.config.use_cache=False
        batch=_tokenize(tokenizer,examples,config.max_length,device)
        trainable=[p for p in adapted.parameters() if p.requires_grad]
        if not trainable:raise ValueError('No trainable adapter parameters')
        optimizer=torch.optim.AdamW(trainable,lr=config.learning_rate)
        losses=[];adapted.train();_sync(device);tick=time.perf_counter()
        for _ in range(config.steps):
            deadline();logits=_logits(adapted,batch)
            labels=batch['input_ids'][:,1:].clone();mask=batch.get('attention_mask')
            if mask is not None:labels.masked_fill_(~mask[:,1:].bool(),-100)
            if not (labels!=-100).any():raise ValueError('No unmasked next-token training labels')
            loss=F.cross_entropy(logits[:,:-1].contiguous().flatten(0,1),labels.flatten(),ignore_index=-100)
            if not torch.isfinite(loss):raise FloatingPointError('Non-finite training loss')
            optimizer.zero_grad(set_to_none=True);loss.backward();torch.nn.utils.clip_grad_norm_(trainable,1.0)
            optimizer.step();losses.append(float(loss.detach().cpu()))
        _sync(device);training_seconds=time.perf_counter()-tick;deadline()
        adapted.eval();merge_batch={k:v for k,v in batch.items() if k in ('input_ids','attention_mask')}
        merged,comparison,trained_logits=merge_adapter(adapted,batch=merge_batch)
        merged_directory=output/'merged';merged.save_pretrained(merged_directory,safe_serialization=True)
        tokenizer.save_pretrained(merged_directory);deadline()
        manifest=write_directory_manifest(merged_directory);verify_directory_manifest(merged_directory)
        from transformers import AutoModelForCausalLM
        reloaded=AutoModelForCausalLM.from_pretrained(merged_directory,local_files_only=True,
            trust_remote_code=False,use_safetensors=True,token=False,torch_dtype='auto').to(device).eval()
        with torch.no_grad():fresh_logits=_logits(reloaded,merge_batch).detach().cpu()
        fresh=compare_logit_tensors(trained_logits,fresh_logits,atol=3e-4,rtol=3e-3)
        if not fresh.allclose:raise ValueError('Fresh model export differs from adapter result')
        deadline()
        result={'experiment':'pinned_pretrained_adapt_merge_reload','evidence_level':'local-checkpoint-pipeline',
            'donor':asdict(spec),'config':asdict(config),'load_seconds':load_seconds,'training_seconds':training_seconds,
            'losses':losses,'trainable_parameters':sum(p.numel() for p in trainable),
            'trained_logits_sha256':_digest(trained_logits),'fresh_logits_sha256':_digest(fresh_logits),
            'in_memory_merge_comparison':asdict(comparison),'fresh_reload_comparison':asdict(fresh),
            'merged_manifest':manifest.to_dict(),'adapter_plan':asdict(plan),'module_audit':audit.to_dict(),
            'native_run_id':None,'promotion_authorized':False,
            'boundary':'Serialization/training smoke only; no heldout benchmark gain, source licence certification or architecture superiority.'}
        _write(output/'result.json',result);(output/'.incomplete').unlink();return result
    except BaseException as exc:
        _write(output/'failure.json',{'status':'incomplete','exception_type':type(exc).__name__,'promotion_authorized':False})
        raise
