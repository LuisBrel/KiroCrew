from __future__ import annotations

"""Conservative tensor transfer into an explicitly constructed hybrid candidate.

Adapted from Neural Rule Packing Lab. Matching names and shapes are NOT evidence
of semantic/behavioral compatibility. No baseline registration or promotion occurs.
"""
from dataclasses import asdict,dataclass
from typing import Any,Iterable
import torch
from torch import Tensor,nn
from ..hybrid_model import HybridMambaTransformerLM


@dataclass(frozen=True)
class TransplantRecord:
    source:str
    target:str
    shape:tuple[int,...]
    operation:str


@dataclass(frozen=True)
class TransplantSkip:
    source:str|None
    target:str
    reason:str


@dataclass(frozen=True)
class TransplantReport:
    copied:tuple[TransplantRecord,...]
    skipped:tuple[TransplantSkip,...]
    copied_parameters:int
    target_parameters:int
    copied_fraction:float
    semantic_compatibility_verified:bool=False
    promotion_authorized:bool=False
    def to_dict(self):return asdict(self)


def _resolve(root:Any,paths:Iterable[str]):
    for path in paths:
        current=root
        try:
            for part in path.split('.'):current=getattr(current,part)
            return path,current
        except AttributeError:pass
    return None,None


def _copy(source:Tensor,target:Tensor,*,source_name,target_name,copied,skipped,operation='copy'):
    if source.shape!=target.shape:
        skipped.append(TransplantSkip(source_name,target_name,f'shape mismatch {tuple(source.shape)} != {tuple(target.shape)}'))
        return
    with torch.no_grad():target.copy_(source.to(target.device,target.dtype))
    copied.append(TransplantRecord(source_name,target_name,tuple(target.shape),operation))


def _layers(donor):
    _,layers=_resolve(donor,('model.layers','transformer.h','gpt_neox.layers','model.decoder.layers'))
    return list(layers) if layers is not None else []


def transplant_transformer_to_hybrid(donor:nn.Module,target:HybridMambaTransformerLM,*,donor_layer_indices=None):
    if not isinstance(target,HybridMambaTransformerLM):raise TypeError('Require the explicit hybrid candidate type')
    source_embedding=donor.get_input_embeddings();source_output=donor.get_output_embeddings()
    donor_layers=_layers(donor);target_attention=[i for i,k in enumerate(target.layer_kinds) if k=='attention']
    if donor_layer_indices is None:
        donor_layer_indices=[round(p*(len(donor_layers)-1)/max(1,len(target_attention)-1)) for p in range(len(target_attention))] if donor_layers else []
    donor_layer_indices=list(donor_layer_indices)
    if len(donor_layer_indices)!=len(target_attention) or any(type(i) is not int or not 0<=i<len(donor_layers) for i in donor_layer_indices):
        raise ValueError('Provide one valid donor layer index per target attention layer')
    if any(not torch.isfinite(p).all() for p in donor.parameters()):raise ValueError('Donor contains non-finite tensors')
    copied=[];skipped=[]
    _copy(source_embedding.weight,target.token_embedding.weight,source_name='get_input_embeddings().weight',
          target_name='token_embedding.weight',copied=copied,skipped=skipped)
    target_tied=target.lm_head.weight.data_ptr()==target.token_embedding.weight.data_ptr()
    source_tied=source_output is not None and source_output.weight.data_ptr()==source_embedding.weight.data_ptr()
    if source_output is not None and (source_tied or not target_tied):
        _copy(source_output.weight,target.lm_head.weight,source_name='get_output_embeddings().weight',
              target_name='lm_head.weight',copied=copied,skipped=skipped)
    elif source_output is not None:
        skipped.append(TransplantSkip('get_output_embeddings().weight','lm_head.weight',
                                     'target head is tied; preserving transplanted input embeddings'))
    norm_path,donor_norm=_resolve(donor,('model.norm','transformer.ln_f','gpt_neox.final_layer_norm','model.decoder.final_layer_norm'))
    if donor_norm is not None and hasattr(donor_norm,'weight'):
        _copy(donor_norm.weight,target.norm.weight,source_name=f'{norm_path}.weight',target_name='norm.weight',copied=copied,skipped=skipped)
    for target_index,donor_index in zip(target_attention,donor_layer_indices):
        donor_layer=donor_layers[donor_index];target_layer=target.layers[target_index]
        attention_path,attention=_resolve(donor_layer,('self_attn','attention','attn'))
        if attention is None:
            skipped.append(TransplantSkip(None,f'layers.{target_index}.mixer','donor attention not found'));continue
        for source_names,target_name in ((('q_proj','query'),'q_proj'),(('k_proj','key'),'k_proj'),
                                         (('v_proj','value'),'v_proj'),(('o_proj','out_proj','dense'),'out_proj')):
            source_path,module=_resolve(attention,source_names)
            if module is None or not hasattr(module,'weight'):
                skipped.append(TransplantSkip(None,f'layers.{target_index}.mixer.{target_name}.weight','donor projection not found'));continue
            _copy(module.weight,getattr(target_layer.mixer,target_name).weight,
                  source_name=f'layers.{donor_index}.{attention_path}.{source_path}.weight',
                  target_name=f'layers.{target_index}.mixer.{target_name}.weight',copied=copied,skipped=skipped)
        mlp_path,mlp=_resolve(donor_layer,('mlp','feed_forward','ffn'))
        if mlp is not None:
            gate_path,gate=_resolve(mlp,('gate_proj','w1'));up_path,up=_resolve(mlp,('up_proj','w3'));down_path,down=_resolve(mlp,('down_proj','w2'))
            if gate is not None and up is not None:
                _copy(torch.cat((gate.weight,up.weight),dim=0),target_layer.up.weight,
                    source_name=f'layers.{donor_index}.{mlp_path}.[{gate_path},{up_path}].weight',
                    target_name=f'layers.{target_index}.up.weight',copied=copied,skipped=skipped,operation='concatenate')
            if down is not None:
                _copy(down.weight,target_layer.down.weight,source_name=f'layers.{donor_index}.{mlp_path}.{down_path}.weight',
                      target_name=f'layers.{target_index}.down.weight',copied=copied,skipped=skipped)
    by_name=dict(target.named_parameters(remove_duplicate=False))
    unique={id(by_name[r.target]):by_name[r.target] for r in copied}
    copied_parameters=sum(p.numel() for p in unique.values());total=sum(p.numel() for p in target.parameters())
    return TransplantReport(tuple(copied),tuple(skipped),copied_parameters,total,copied_parameters/max(1,total))
