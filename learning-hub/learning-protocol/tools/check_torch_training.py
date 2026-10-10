"""Optional real PyTorch acceptance checks, outside the document compiler env."""
from __future__ import annotations
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def check():
    import torch
    if torch.__version__.split('+')[0]!='2.14.0':raise ValueError('Run the recorded optional torch 2.14.0 environment')
    file=ROOT/'knowledge/python-zero-to-ai/implementation-labs/torch_training.py'
    spec=importlib.util.spec_from_file_location('lp_torch_training',file)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    errors=[]
    for config in (module.Config(heads=0),module.Config(heads=3),module.Config(context=2),module.Config(layers=True),module.Config(context=8.0),module.Config(vocabulary=True)):
        try:config.validate()
        except ValueError:pass
        else:errors.append('Invalid configuration accepted')
    for texts,context in (([],24),([''],24),(['hello'],True),(['hello'],1)):
        try:module.corpus(texts,context)
        except ValueError:pass
        else:errors.append('Invalid corpus accepted')
    result=module.demo()
    assert result['accumulation_max_gradient_error']<2e-6
    assert all(result[key] for key in ('exact_resumed_next_update','causal_boundary','corpus_mismatch_rejected'))
    assert result['training_loss']<result['initial_loss']
    assert result['adaptation_after']<result['adaptation_before']
    return {'passed':not errors,'errors':errors,'code_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),
            'python':sys.version.split()[0],'result':result,
            'scope':'Actual bounded CPU training; not GPU, multi-host or large-model qualification.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    r=check();a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
    raise SystemExit(0 if r['passed'] else 1)
