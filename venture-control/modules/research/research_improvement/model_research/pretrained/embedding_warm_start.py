from __future__ import annotations

"""Explicit candidate embedding alignment; adapted from Neural Rule Packing Lab.

Source blob 7f3c692719d7b9618e5e234f5192a90abcda35cc. Original regression
alignment and index_copy_ behavior retained, with finite/input checks added.
Cosine fit on supplied anchors is not semantic compatibility or downstream quality.
"""
from dataclasses import asdict,dataclass
import math
import torch
from torch import Tensor,nn


@dataclass(frozen=True)
class AlignmentReport:
    source_dimension:int
    target_dimension:int
    anchors:int
    mean_cosine_before:float|None
    mean_cosine_after:float
    regularization:float
    def to_dict(self):return asdict(self)


def fit_ridge_alignment(source:Tensor,target:Tensor,*,regularization=1e-4):
    if source.ndim!=2 or target.ndim!=2 or source.shape[0]!=target.shape[0] or source.shape[0]<2:
        raise ValueError('Paired matrix anchors are required')
    if type(regularization) not in (float,int) or not math.isfinite(regularization) or regularization<=0:
        raise ValueError('Positive finite regularization required')
    if source.device!=target.device or not torch.isfinite(source).all() or not torch.isfinite(target).all():
        raise ValueError('Finite anchors on the same device are required')
    a,b=source.float(),target.float();identity=torch.eye(a.shape[1],device=a.device,dtype=a.dtype)
    return torch.linalg.solve(a.T@a+regularization*identity,a.T@b)


def _mean_cosine(a,b):
    return float(torch.nn.functional.cosine_similarity(a.float(),b.float(),dim=-1).mean())


def warm_start_embedding(target_embedding,source_vectors,anchor_pairs,*,row_pairs=None,regularization=1e-4):
    if source_vectors.ndim!=2 or not torch.isfinite(source_vectors).all():raise ValueError('Invalid source embeddings')
    anchors=list(anchor_pairs)
    pairs=list(row_pairs) if row_pairs is not None else [(i,i) for i in range(min(source_vectors.shape[0],target_embedding.num_embeddings))]
    for group in (anchors,pairs):
        if not group or len(group)>1_000_000:raise ValueError('Nonempty bounded row pairs required')
        for pair in group:
            if len(pair)!=2 or any(type(i) is not int for i in pair) or not 0<=pair[0]<len(source_vectors) or not 0<=pair[1]<target_embedding.num_embeddings:
                raise ValueError('Invalid embedding row pair')
    if len({b for _,b in pairs})!=len(pairs):raise ValueError('Target row IDs must be unique')
    sa=source_vectors[torch.tensor([a for a,_ in anchors],device=source_vectors.device)].to(target_embedding.weight.device)
    ta=target_embedding.weight.detach()[torch.tensor([b for _,b in anchors],device=target_embedding.weight.device)]
    projection=fit_ridge_alignment(sa,ta,regularization=regularization)
    aligned_anchor=sa.float()@projection
    before=_mean_cosine(sa,ta) if sa.shape[1]==ta.shape[1] else None
    sr=torch.tensor([a for a,_ in pairs],device=source_vectors.device);tr=torch.tensor([b for _,b in pairs],device=target_embedding.weight.device)
    aligned=source_vectors.index_select(0,sr).to(target_embedding.weight.device).float()@projection
    if not torch.isfinite(aligned).all():raise ValueError('Alignment produced non-finite values')
    with torch.no_grad():target_embedding.weight.index_copy_(0,tr,aligned.to(target_embedding.weight.dtype))
    written=target_embedding.weight.detach().index_select(0,tr)
    return AlignmentReport(source_vectors.shape[1],target_embedding.embedding_dim,len(anchors),before,
        min(_mean_cosine(written,aligned),_mean_cosine(aligned_anchor,ta)),regularization)


class SemanticRetrievalHead(nn.Module):
    def __init__(self,hidden_size,embedding_size):
        super().__init__();self.projection=nn.Linear(hidden_size,embedding_size,bias=False)
    def forward(self,hidden):return torch.nn.functional.normalize(self.projection(hidden),dim=-1)
    def contrastive_loss(self,queries,positives,*,temperature=.05):
        if type(temperature) not in (float,int) or not math.isfinite(temperature) or temperature<=0:
            raise ValueError('Positive finite temperature required')
        logits=self(queries)@torch.nn.functional.normalize(positives,dim=-1).T/temperature
        return torch.nn.functional.cross_entropy(logits,torch.arange(logits.shape[0],device=logits.device))
