#!/usr/bin/env python3
"""Bounded CPU research worker, not a service or protected runtime replacement.

Real gradient updates of one tiny next-token model. No model download, pickle,
remote code, arbitrary architecture, optimizer/plugin loading or native approval.
The caller must supply an already admitted workspace and finite job budget.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import platform
import re
import stat
import sys
import time

MAX_BYTES = 8 * 1024 * 1024
ARCH = {"family": "tiny-context-lm-v1", "vocabulary": 16, "context": 4,
        "embedding": 16, "hidden": 64, "tasks": 2}


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def bounded(root, relative, limit=MAX_BYTES):
    if not isinstance(relative, str) or not relative or "\\" in relative:
        raise ValueError("Expected a workspace-relative POSIX path")
    parts = relative.split('/')
    if any(p in ('', '.', '..') for p in parts) or PurePosixPath(relative).is_absolute():
        raise ValueError("Path escapes the admitted workspace")
    path = root.joinpath(*parts)
    if path.resolve(strict=True) != path or not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("Inputs must be non-symlink regular files")
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    with os.fdopen(os.open(path, flags), 'rb') as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError("Input changed type")
        raw = f.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Input exceeds byte budget")
    return raw


def pinned(root, path, expected):
    if not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected):
        raise ValueError("Expected exact SHA-256")
    raw = bounded(root, path)
    if sha(raw) != expected:
        raise ValueError("Input hash differs from the admitted plan")
    return raw


def dataset(root, path, expected, allowed):
    raw = pinned(root, path, expected)
    value = json.loads(raw)
    if (not isinstance(value, dict) or set(value) != {'schema','split','provenance','examples'}
            or value['schema'] != 'venture.synthetic-sequences.v1'
            or value['split'] not in allowed or value['provenance'] != 'generated-synthetic-no-personal-data'):
        raise ValueError("Dataset scope or split is not admitted")
    rows = value['examples']
    if not isinstance(rows, list) or not 32 <= len(rows) <= 10000:
        raise ValueError("Expected 32..10000 examples")
    seen = set()
    for r in rows:
        if not isinstance(r, dict) or set(r) != {'id','tokens','task','label'}:
            raise ValueError("Invalid example fields")
        if type(r['task']) is not int or r['task'] not in (0, 1):
            raise ValueError("Invalid task")
        if not isinstance(r['tokens'], list) or len(r['tokens']) != 4 or any(type(x) is not int or not 0 <= x < 16 for x in r['tokens']):
            raise ValueError("Invalid context tokens")
        if type(r['label']) is not int or not 0 <= r['label'] < 16:
            raise ValueError("Invalid label")
        identity = sha(encode({'tokens':r['tokens'],'task':r['task']}))
        if r['id'] != identity or identity in seen:
            raise ValueError("Duplicate or incorrect example identity")
        seen.add(identity)
    return value


def runtime(seed):
    import torch
    import safetensors
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)
    return torch, safetensors


def model_class(torch):
    class TinyContextLM(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.token = torch.nn.Embedding(16,16)
            self.task = torch.nn.Embedding(2,8)
            self.hidden = torch.nn.Linear(72,64)
            self.output = torch.nn.Linear(64,16)
        def forward(self, tokens, tasks):
            x = torch.cat((self.token(tokens).flatten(1), self.task(tasks)), dim=1)
            return self.output(torch.nn.functional.gelu(self.hidden(x)))
    return TinyContextLM


def load_model(torch, root, directory, expected):
    # expected authenticates the small manifest; the manifest pins both config
    # and tensor bytes. Artifact identity is not a permission or safety proof.
    manifest_raw = pinned(root, directory + '/checkpoint.json', expected)
    m = json.loads(manifest_raw)
    if not isinstance(m, dict) or set(m) != {'schema','architecture','weights_sha256','source_sha256'} or m['schema'] != 'venture.tiny-checkpoint.v1' or m['architecture'] != ARCH:
        raise ValueError("Unsupported checkpoint architecture or manifest")
    weights = pinned(root, directory + '/model.safetensors', m['weights_sha256'])
    from safetensors.torch import load
    tensors = load(weights)  # loads verified bytes, not a re-opened filename
    model = model_class(torch)()
    expected_tensors = model.state_dict()
    if tensors.keys() != expected_tensors.keys():
        raise ValueError("Checkpoint tensor names differ")
    for key, tensor in tensors.items():
        if tensor.shape != expected_tensors[key].shape or tensor.dtype != torch.float32 or not torch.isfinite(tensor).all():
            raise ValueError("Checkpoint shape/dtype/value is invalid")
    model.load_state_dict(tensors, strict=True)
    return model


def tensors(torch, rows):
    return (torch.tensor([r['tokens'] for r in rows], dtype=torch.long),
            torch.tensor([r['task'] for r in rows], dtype=torch.long),
            torch.tensor([r['label'] for r in rows], dtype=torch.long))


def create_output(root, relative):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,79}', relative):
        raise ValueError("Output must be a fresh simple workspace directory")
    path = root / relative
    path.mkdir(exist_ok=False)
    (path / '.incomplete').write_text('Job incomplete; do not use checkpoint.\n')
    return path


def write(path, raw):
    with path.open('xb') as f:
        f.write(raw); f.flush(); os.fsync(f.fileno())


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('operation', choices=('train','evaluate'))
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--output', required=True)
    p.add_argument('--data', required=True); p.add_argument('--data-sha', required=True)
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--steps', type=int, default=0); p.add_argument('--lr', type=float, default=0.005)
    p.add_argument('--mode', choices=('scratch','finetune'), default='scratch')
    p.add_argument('--base'); p.add_argument('--base-sha')
    p.add_argument('--seconds', type=int, default=60)
    a = p.parse_args(argv)
    if (not 0 <= a.seed < 2**31 or not 1 <= a.seconds <= 120 or
        not math.isfinite(a.lr) or not 0 < a.lr <= 0.1 or not 0 <= a.steps <= 1000):
        raise ValueError('Training request exceeds fixed limits')
    if a.operation == 'train' and a.steps < 1:
        raise ValueError('Training needs a finite positive step count')
    if a.operation == 'train' and a.mode == 'scratch' and (a.base or a.base_sha):
        raise ValueError('Scratch training cannot silently use a base')
    if (a.operation == 'evaluate' or a.mode == 'finetune') and (not a.base or not a.base_sha):
        raise ValueError('Evaluation/fine-tuning requires an exact local checkpoint')
    root = a.root.expanduser().absolute()
    if root.resolve(strict=True) != root or not root.is_dir():
        raise ValueError('Workspace must be a real, non-redirected directory')
    if a.base and (not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,79}', a.base) or (root/a.base/'.incomplete').exists()):
        raise ValueError('Base checkpoint is incomplete or outside an admitted job directory')
    data = dataset(root, a.data, a.data_sha, {'train'} if a.operation == 'train' else {'development','heldout'})
    start = time.monotonic()
    torch, safetensors = runtime(a.seed)
    model = load_model(torch, root, a.base, a.base_sha) if a.base else model_class(torch)()
    x, task, labels = tensors(torch, data['examples'])
    output = create_output(root, a.output)
    source_sha = sha(Path(__file__).read_bytes())
    common = {'schema':'venture.worker-result.v1','operation':a.operation,
              'data_sha256':a.data_sha, 'data_split':data['split'], 'seed':a.seed,
              'base_checkpoint_sha256':a.base_sha, 'worker_source_sha256':source_sha,
              'torch_version':torch.__version__, 'safetensors_version':safetensors.__version__,
              'python_version':platform.python_version(), 'device':'cpu', 'threads':1,
              'parameter_count':sum(v.numel() for v in model.parameters()),
              'native_run_id':None, 'runtime_admission_verified':False,
              'evidence_level':'synthetic-model-gradient-experiment'}
    if a.operation == 'train':
        optimizer = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.01)
        generator = torch.Generator().manual_seed(a.seed + 100)
        model.train(); losses=[]
        for step in range(a.steps):
            if time.monotonic() - start > a.seconds:
                raise TimeoutError('Cooperative training deadline exceeded')
            ids = torch.randint(len(labels), (64,), generator=generator)
            loss = torch.nn.functional.cross_entropy(model(x[ids],task[ids]),labels[ids])
            if not torch.isfinite(loss):
                raise ValueError('Non-finite training loss')
            optimizer.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.0)
            optimizer.step()
            if step == 0 or step == a.steps-1: losses.append(float(loss.detach()))
        model.eval()
        from safetensors.torch import save
        state = {k:v.detach().contiguous().clone() for k,v in model.state_dict().items()}
        weights = save(state)
        manifest = {'schema':'venture.tiny-checkpoint.v1','architecture':ARCH,
                    'weights_sha256':sha(weights), 'source_sha256':source_sha}
        manifest_raw = encode(manifest)
        write(output/'model.safetensors',weights); write(output/'checkpoint.json',manifest_raw)
        # Real serialization/inference parity, not just successful file creation.
        reloaded = load_model(torch,root,a.output,sha(manifest_raw))
        with torch.inference_mode():
            error = float((model(x[:32],task[:32])-reloaded(x[:32],task[:32])).abs().max())
        result = {**common,'mode':a.mode,'steps':a.steps,'lr':a.lr,'batch_size':64,
                  'endpoint_training_losses':losses, 'checkpoint_sha256':sha(manifest_raw),
                  'weights_sha256':sha(weights),'checkpoint_bytes':len(weights),
                  'reload_max_abs_logit_error':error,'optimizer_state_saved':False}
    else:
        model.eval()
        with torch.inference_mode():
            logits=model(x,task); per_loss=torch.nn.functional.cross_entropy(logits,labels,reduction='none')
            correct=(logits.argmax(-1)==labels).to(torch.float32)
            metrics={}
            for family in (0,1):
                sel=task==family
                if not sel.any(): raise ValueError('Evaluation requires both retention and target families')
                metrics[str(family)]={'n':int(sel.sum()),'accuracy':float(correct[sel].mean()),'nll':float(per_loss[sel].mean())}
            # Warm single-example next-token inference. CPU wall-clock is noisy;
            # these are measurements on this machine, not target-device speed.
            for _ in range(10): model(x[:1],task[:1])
            latencies=[]
            for _ in range(100):
                tick=time.perf_counter_ns(); model(x[:1],task[:1])
                latencies.append((time.perf_counter_ns()-tick)/1e6)
        latencies.sort()
        result={**common,'metrics':metrics,'aggregate_nll':float(per_loss.mean()),
                'inference':{'batch_size':1,'samples':100,'warmup':10,
                             'p50_ms':latencies[49],'p95_ms':latencies[94],
                             'metric':'one-forward-next-token; not generation throughput'},
                'per_example_correct':correct.to(torch.int64).tolist(),
                'prediction_sha256':sha(encode(logits.argmax(-1).tolist()))}
    result['wall_seconds']=time.monotonic()-start
    if result['wall_seconds'] > a.seconds:
        raise TimeoutError('Worker deadline exceeded')
    write(output/'result.json',encode(result))
    (output/'.incomplete').unlink()
    print(json.dumps({'status':'completed-local-worker','result':a.output+'/result.json'}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
