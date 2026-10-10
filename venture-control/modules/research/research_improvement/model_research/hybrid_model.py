from __future__ import annotations

"""CPU-testable recurrent/attention research reference, not a promoted runtime.

Adapted from Neural Rule Packing Lab hybrid_model.py, commit
85aaba9879afffae008251109da46a173e01722e, blob
c3545f7d7945c71f176e45ed2e1e8433ee0a7a95. Only the normalization import and
configuration/packed-sequence validation are changed. This is not an official
Mamba kernel; state accounting below is theoretical, not measured allocation.
"""
from dataclasses import dataclass
import math
import torch
from torch import Tensor, nn
import torch.nn.functional as F
from .normalization import RMSNorm


@dataclass(frozen=True)
class HybridConfig:
    vocab_size: int
    width: int = 64
    layers: int = 4
    heads: int = 4
    kv_heads: int | None = None
    attention_every: int = 4
    state_size: int = 64
    ffn_multiplier: int = 4
    conv_kernel: int = 3
    max_positions: int = 256
    dropout: float = 0.0

    def __post_init__(self):
        kv_heads = self.heads if self.kv_heads is None else self.kv_heads
        object.__setattr__(self, 'kv_heads', kv_heads)
        for field in ('vocab_size','width','layers','heads','kv_heads','attention_every',
                      'state_size','ffn_multiplier','conv_kernel','max_positions'):
            if type(getattr(self, field)) is not int or getattr(self, field) <= 0:
                raise ValueError('Configuration dimensions must be positive integers')
        if self.width % self.heads or self.heads % kv_heads:
            raise ValueError('Incompatible grouped-query attention dimensions')
        if type(self.dropout) not in (int,float) or not math.isfinite(self.dropout) or not 0 <= self.dropout < 1:
            raise ValueError('Dropout must be finite in [0,1)')


@dataclass
class MixerState:
    recurrent: Tensor
    convolution: Tensor


class StateSpaceMixer(nn.Module):
    def __init__(self, width, state_size, conv_kernel):
        super().__init__(); self.width=width; self.state_size=state_size; self.conv_kernel=conv_kernel
        self.in_proj=nn.Linear(width,state_size*4,bias=False)
        self.out_proj=nn.Linear(state_size,width,bias=False)
        self.decay=nn.Parameter(torch.zeros(state_size))
        self.conv_weight=nn.Parameter(torch.empty(state_size,conv_kernel))
        nn.init.normal_(self.conv_weight,std=conv_kernel**-.5)

    def initial_state(self,batch,*,device,dtype):
        return MixerState(torch.zeros(batch,self.state_size,device=device,dtype=dtype),
            torch.zeros(batch,self.state_size,self.conv_kernel-1,device=device,dtype=dtype))

    def step(self,x,state,reset=None):
        if reset is not None:
            keep=(~reset).to(x.dtype)[:,None]
            recurrent=state.recurrent*keep; convolution=state.convolution*keep[:,:,None]
        else:
            recurrent,convolution=state.recurrent,state.convolution
        candidate,write,read,delta=self.in_proj(x).chunk(4,dim=-1)
        window=torch.cat((convolution,candidate[:,:,None]),dim=-1)
        convolved=(window*self.conv_weight[None]).sum(-1)
        next_convolution=window[:,:,1:]
        decay=torch.sigmoid(self.decay)[None]
        proposal=torch.tanh(convolved+torch.tanh(delta)*recurrent)
        recurrent=decay*recurrent+torch.sigmoid(write)*proposal
        output=self.out_proj(torch.sigmoid(read)*recurrent)
        return output,MixerState(recurrent,next_convolution)

    def forward(self,x,reset_mask=None):
        batch,time,_=x.shape;state=self.initial_state(batch,device=x.device,dtype=x.dtype);outputs=[]
        for i in range(time):
            output,state=self.step(x[:,i],state,None if reset_mask is None else reset_mask[:,i])
            outputs.append(output)
        return torch.stack(outputs,dim=1)


class CausalGQAAttention(nn.Module):
    def __init__(self,width,heads,kv_heads,dropout=0.0):
        super().__init__();self.width=width;self.heads=heads;self.kv_heads=kv_heads
        self.head_dim=width//heads;self.groups=heads//kv_heads
        self.q_proj=nn.Linear(width,heads*self.head_dim,bias=False)
        self.k_proj=nn.Linear(width,kv_heads*self.head_dim,bias=False)
        self.v_proj=nn.Linear(width,kv_heads*self.head_dim,bias=False)
        self.out_proj=nn.Linear(width,width,bias=False);self.dropout=dropout

    def forward(self,x,*,attention_mask=None,segment_ids=None):
        batch,time,_=x.shape
        q=self.q_proj(x).view(batch,time,self.heads,self.head_dim).transpose(1,2)
        k=self.k_proj(x).view(batch,time,self.kv_heads,self.head_dim).transpose(1,2)
        v=self.v_proj(x).view(batch,time,self.kv_heads,self.head_dim).transpose(1,2)
        if self.groups>1:
            k=k.repeat_interleave(self.groups,dim=1);v=v.repeat_interleave(self.groups,dim=1)
        allowed=torch.ones(batch,1,time,time,dtype=torch.bool,device=x.device)
        allowed &= torch.tril(torch.ones(time,time,dtype=torch.bool,device=x.device))[None,None]
        if attention_mask is not None:allowed &= attention_mask[:,None,None,:]
        if segment_ids is not None:allowed &= segment_ids[:,None,:,None].eq(segment_ids[:,None,None,:])
        bias=torch.zeros_like(allowed,dtype=q.dtype).masked_fill(~allowed,float('-inf'))
        output=F.scaled_dot_product_attention(q,k,v,attn_mask=bias,
            dropout_p=self.dropout if self.training else 0.0)
        return self.out_proj(output.transpose(1,2).contiguous().view(batch,time,self.width))


class HybridBlock(nn.Module):
    def __init__(self,config,kind,residual_scale):
        super().__init__();self.kind=kind;self.norm1=RMSNorm(config.width)
        self.mixer=CausalGQAAttention(config.width,config.heads,config.kv_heads,config.dropout) if kind=='attention' else StateSpaceMixer(config.width,config.state_size,config.conv_kernel)
        self.norm2=RMSNorm(config.width);inner=config.width*config.ffn_multiplier
        self.up=nn.Linear(config.width,inner*2,bias=False);self.down=nn.Linear(inner,config.width,bias=False)
        self.dropout=nn.Dropout(config.dropout);self.residual_scale=residual_scale

    def forward(self,x,*,attention_mask=None,reset_mask=None,segment_ids=None):
        mixed=self.mixer(self.norm1(x),attention_mask=attention_mask,segment_ids=segment_ids) if self.kind=='attention' else self.mixer(self.norm1(x),reset_mask)
        x=x+self.residual_scale*self.dropout(mixed)
        gate,value=self.up(self.norm2(x)).chunk(2,dim=-1)
        x=x+self.residual_scale*self.dropout(self.down(F.silu(gate)*value))
        if attention_mask is not None:x=x*attention_mask[...,None].to(x.dtype)
        return x


@dataclass
class HybridOutput:
    logits: Tensor
    hidden_states: Tensor


def _segment_positions(time,batch,device,reset_mask):
    if reset_mask is None:return torch.arange(time,device=device)[None].expand(batch,-1)
    positions=torch.zeros(batch,time,dtype=torch.long,device=device)
    current=torch.zeros(batch,dtype=torch.long,device=device)
    for i in range(time):
        if i>0:current=current+1
        current=torch.where(reset_mask[:,i],torch.zeros_like(current),current)
        positions[:,i]=current
    return positions


class HybridMambaTransformerLM(nn.Module):
    def __init__(self,config:HybridConfig):
        super().__init__();self.config=config
        self.token_embedding=nn.Embedding(config.vocab_size,config.width)
        self.position_embedding=nn.Embedding(config.max_positions,config.width)
        self.layer_kinds=tuple('attention' if (i+1)%config.attention_every==0 else 'ssm' for i in range(config.layers))
        self.layers=nn.ModuleList(HybridBlock(config,k,1/math.sqrt(config.layers)) for k in self.layer_kinds)
        self.norm=RMSNorm(config.width);self.lm_head=nn.Linear(config.width,config.vocab_size,bias=False)
        self.lm_head.weight=self.token_embedding.weight

    def forward(self,input_ids,*,attention_mask=None,reset_mask=None,segment_ids=None,**_):
        if input_ids.ndim!=2 or input_ids.shape[0]<1 or input_ids.shape[1]<1:
            raise ValueError('Require nonempty [batch,time] tokens')
        batch,time=input_ids.shape
        if time>self.config.max_positions:raise ValueError('Sequence exceeds max_positions')
        if (reset_mask is None)!=(segment_ids is None):
            raise ValueError('Packed sequences require BOTH recurrent resets and attention segment IDs')
        for mask in (attention_mask,reset_mask):
            if mask is not None and (mask.shape!=input_ids.shape or mask.dtype is not torch.bool):
                raise ValueError('Masks must be boolean and match token shape')
        if segment_ids is not None:
            if segment_ids.shape!=input_ids.shape or segment_ids.dtype not in (torch.int32,torch.int64):
                raise ValueError('Invalid segment IDs')
            if time>1 and not torch.equal(reset_mask[:,1:],segment_ids[:,1:]!=segment_ids[:,:-1]):
                raise ValueError('Segment boundaries and recurrent resets disagree')
            # Reusing an earlier ID would reconnect attention across segments.
            for row in segment_ids.tolist():
                groups=[row[0]]+[b for a,b in zip(row,row[1:]) if a!=b]
                if len(groups)!=len(set(groups)):raise ValueError('Segment IDs cannot recur noncontiguously')
        positions=_segment_positions(time,batch,input_ids.device,reset_mask)
        hidden=self.token_embedding(input_ids)+self.position_embedding(positions)
        if attention_mask is not None:hidden=hidden*attention_mask[...,None].to(hidden.dtype)
        for layer in self.layers:
            hidden=layer(hidden,attention_mask=attention_mask,reset_mask=reset_mask,segment_ids=segment_ids)
        hidden=self.norm(hidden)
        return HybridOutput(self.lm_head(hidden),hidden)

    def objective(self,output,labels,**_):
        loss=F.cross_entropy(output.logits.flatten(0,1),labels.flatten(),ignore_index=-100)
        return loss,{'loss':float(loss.detach()),'language':float(loss.detach())}

    def runtime_state_elements(self,context):
        if type(context) is not int or context<0:raise ValueError('Invalid context')
        recurrent=sum(k=='ssm' for k in self.layer_kinds)*(self.config.state_size+self.config.state_size*max(0,self.config.conv_kernel-1))
        kv=sum(k=='attention' for k in self.layer_kinds)*context*self.config.kv_heads*(self.config.width//self.config.heads)*2
        return {'recurrent':recurrent,'kv_cache':kv,'total':recurrent+kv}

    def architecture_summary(self):
        return {'width':self.config.width,'layers':self.config.layers,'layer_pattern':self.layer_kinds,
            'heads':self.config.heads,'kv_heads':self.config.kv_heads,'parameters':sum(p.numel() for p in self.parameters())}
