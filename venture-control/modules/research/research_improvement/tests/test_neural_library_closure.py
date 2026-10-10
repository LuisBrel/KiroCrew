"""Local CPU and admission regressions. No pretrained download or native host.

Toy donor/hybrid tests adapt source tests/test_pretrained_integration.py and
 test_hybrid_segments.py at Neural Rule Packing Lab 85aaba9879afffae008251109da46a173e01722e.
"""
from dataclasses import asdict,replace
import copy
import importlib
import json
from pathlib import Path
import sys
import types
import pytest
torch = pytest.importorskip("torch", reason="model_research needs PyTorch")
from torch import nn

ROOT=Path(__file__).parents[1]
sys.path.insert(0,str(ROOT))
from model_research import governance as G,controlled_evolution as C
from model_research.hybrid_model import HybridConfig,HybridMambaTransformerLM
from model_research.pretrained import donor as D,integration as I,pipeline as P
from model_research.pretrained.embedding_warm_start import warm_start_embedding,fit_ridge_alignment
from model_research.pretrained.transplant import transplant_transformer_to_hybrid


@pytest.fixture(scope='module',autouse=True)
def one_cpu_thread():
    before=torch.get_num_threads();torch.set_num_threads(1)
    yield
    torch.set_num_threads(before)


class ToyAttention(nn.Module):
    def __init__(self,w):
        super().__init__()
        for k in ('q_proj','k_proj','v_proj','o_proj'):setattr(self,k,nn.Linear(w,w,bias=False))
class ToyMLP(nn.Module):
    def __init__(self,w,i):
        super().__init__();self.gate_proj=nn.Linear(w,i,bias=False);self.up_proj=nn.Linear(w,i,bias=False);self.down_proj=nn.Linear(i,w,bias=False)
class ToyLayer(nn.Module):
    def __init__(self,w,i):super().__init__();self.self_attn=ToyAttention(w);self.mlp=ToyMLP(w,i)
class ToyBody(nn.Module):
    def __init__(self,v,w,l,i):
        super().__init__();self.embed_tokens=nn.Embedding(v,w);self.layers=nn.ModuleList(ToyLayer(w,i) for _ in range(l));self.norm=nn.LayerNorm(w)
class ToyDonor(nn.Module):
    def __init__(self,v=32,w=16,l=4,i=64):
        super().__init__();self.model=ToyBody(v,w,l,i);self.lm_head=nn.Linear(w,v,bias=False);self.config=types.SimpleNamespace(model_type='toy')
    def get_input_embeddings(self):return self.model.embed_tokens
    def get_output_embeddings(self):return self.lm_head


def hybrid():
    return HybridMambaTransformerLM(HybridConfig(32,width=16,layers=4,heads=4,kv_heads=4,state_size=16,ffn_multiplier=4,max_positions=32)).eval()


@pytest.mark.parametrize('module',['governance','controlled_evolution','normalization','hybrid_model',
    'pretrained.donor','pretrained.integration','pretrained.pipeline','pretrained.transplant','pretrained.embedding_warm_start'])
def test_every_migrated_module_imports_without_old_repo(module):
    module=importlib.import_module('model_research.'+module)
    assert Path(module.__file__).resolve().is_relative_to(ROOT.resolve())
    assert 'neural_rule_lab' not in sys.modules


def test_donor_audit_and_lora_plan_are_nonmutating():
    model=ToyDonor();model.vision=nn.Linear(16,16)
    before={n:(p.requires_grad,p.detach().clone()) for n,p in model.named_parameters()}
    audit=I.audit_modules(model);plan=I.plan_lora(model)
    assert audit.model_type=='toy'
    assert 'model.layers.0.self_attn.q_proj' in plan.target_modules
    assert 'lm_head' not in plan.target_modules
    assert 'vision.weight' in plan.frozen_parameters
    assert all(p.requires_grad==before[n][0] and torch.equal(p,before[n][1]) for n,p in model.named_parameters())


def test_transplant_and_inference_retain_donor_and_tied_embedding():
    torch.manual_seed(7);donor=ToyDonor();target=hybrid();before=copy.deepcopy(donor.state_dict())
    report=transplant_transformer_to_hybrid(donor,target)
    assert 0<report.copied_fraction<=1 and not report.semantic_compatibility_verified
    assert report.promotion_authorized is False
    assert torch.equal(donor.model.embed_tokens.weight,target.token_embedding.weight)
    assert any('target head is tied' in r.reason for r in report.skipped)
    assert all(torch.equal(v,donor.state_dict()[k]) for k,v in before.items())
    assert torch.isfinite(target(torch.tensor([[1,2,3]])).logits).all()


def test_tied_donor_is_not_double_counted():
    donor=ToyDonor();donor.lm_head.weight=donor.model.embed_tokens.weight;target=hybrid()
    report=transplant_transformer_to_hybrid(donor,target)
    assert report.copied_parameters<sum(torch.tensor(r.shape).prod().item() for r in report.copied)
    assert report.copied_fraction<=1


@pytest.mark.parametrize('indices',[[],[False],[999],[-1],[1,2]])
def test_bad_transplant_mapping_does_not_modify_candidate(indices):
    model=hybrid();before=copy.deepcopy(model.state_dict())
    with pytest.raises(ValueError):transplant_transformer_to_hybrid(ToyDonor(),model,donor_layer_indices=indices)
    assert all(torch.equal(v,model.state_dict()[k]) for k,v in before.items())


def test_packed_equals_separate():
    torch.manual_seed(4);model=hybrid();first=torch.tensor([[1,2,3,4]]);second=torch.tensor([[7,8,9,10]])
    with torch.no_grad():
        a=model(first).logits;b=model(second).logits;packed=torch.cat((first,second),1)
        reset=torch.zeros_like(packed,dtype=torch.bool);reset[:,0]=True;reset[:,4]=True
        segments=torch.cat((torch.zeros_like(first),torch.ones_like(second)),1)
        p=model(packed,reset_mask=reset,segment_ids=segments).logits
    assert torch.allclose(p[:,:4],a,atol=2e-5,rtol=2e-5)
    assert torch.allclose(p[:,4:],b,atol=2e-5,rtol=2e-5)


@pytest.mark.parametrize('field',['reset_mask','segment_ids'])
def test_partial_packed_contract_rejected(field):
    data=torch.tensor([[1,2,3]])
    mask=torch.zeros_like(data,dtype=torch.bool) if field=='reset_mask' else torch.zeros_like(data)
    with pytest.raises(ValueError):hybrid()(data,**{field:mask})


def test_noncontiguous_segments_do_not_reconnect_attention():
    with pytest.raises(ValueError):hybrid()(torch.tensor([[1,2,3]]),segment_ids=torch.tensor([[0,1,0]]),reset_mask=torch.ones(1,3,dtype=torch.bool))


@pytest.mark.parametrize('field,value',[('heads',0),('kv_heads',0),('width',True),('layers',0),('dropout',float('nan')),('vocab_size',-1)])
def test_invalid_architecture_before_allocation(field,value):
    kw={'vocab_size':32};kw[field]=value
    with pytest.raises(ValueError):HybridConfig(**kw)


def test_gqa_theoretical_cache_count_only():
    full=HybridMambaTransformerLM(HybridConfig(64,width=32,layers=4,heads=8,kv_heads=8))
    grouped=HybridMambaTransformerLM(HybridConfig(64,width=32,layers=4,heads=8,kv_heads=2))
    assert grouped.runtime_state_elements(1024)['kv_cache']<full.runtime_state_elements(1024)['kv_cache']


def test_embedding_alignment_real_tensors():
    torch.manual_seed(8);source=torch.randn(20,6);projection=torch.randn(6,4);expected=source@projection;embedding=nn.Embedding(20,4)
    with torch.no_grad():embedding.weight.copy_(expected);embedding.weight[10:].normal_()
    report=warm_start_embedding(embedding,source,[(i,i) for i in range(10)],row_pairs=[(i,i) for i in range(20)],regularization=1e-6)
    assert report.mean_cosine_after>.999
    assert float(torch.nn.functional.cosine_similarity(embedding.weight[10:].detach(),expected[10:],dim=-1).mean())>.99


@pytest.mark.parametrize('reg',[0,-1,float('nan'),True])
def test_bad_alignment_regularization(reg):
    with pytest.raises(ValueError):fit_ridge_alignment(torch.ones(3,2),torch.ones(3,2),regularization=reg)


@pytest.mark.parametrize('revision',['main','a'*7,'a'*39,'A'*40,'a'*40+'\n'])
def test_full_model_pins_required(revision):
    with pytest.raises(ValueError):D.DonorSpec('owner/model',revision).validate()


@pytest.mark.parametrize('kwargs',[{'trust_remote_code':True},{'tokenizer_id':'owner/tokenizer'},
    {'tokenizer_revision':'a'*40},{'task':'anything'},{'dtype':'float64'}])
def test_donor_contract_rejects_unknown_or_executable_requests(kwargs):
    with pytest.raises(ValueError):D.DonorSpec('owner/model','a'*40,**kwargs).validate()


def test_loader_network_denial_happens_before_provider_import(tmp_path):
    spec=D.DonorSpec('owner/model','a'*40,license_id='owner-reviewed')
    with pytest.raises(PermissionError):D.load_donor(spec,local_files_only=False,cache_directory=tmp_path)
    with pytest.raises(ValueError):D.load_donor(spec)


def test_actual_provider_arguments_are_local_safetensors_only(tmp_path,monkeypatch):
    calls=[];spec=D.DonorSpec('owner/model','a'*40,license_id='owner-reviewed',expected_architecture='toy')
    class Loader:
        @classmethod
        def from_pretrained(cls,*a,**kw):calls.append((a,kw));return ToyDonor()
    provider=types.SimpleNamespace(AutoModel=Loader,AutoModelForCausalLM=Loader,AutoTokenizer=Loader)
    monkeypatch.setitem(sys.modules,'transformers',provider)
    D.load_donor(spec,cache_directory=tmp_path)
    assert len(calls)==2
    for _,kw in calls:
        assert kw['local_files_only'] is True and kw['trust_remote_code'] is False and kw['token'] is False
        assert kw['revision']=='a'*40 and kw['cache_dir']==str(tmp_path)
    assert calls[1][1]['use_safetensors'] is True


def test_numerical_export_parity_and_manifest(tmp_path):
    left=torch.tensor([[1.,2.]])
    assert I.compare_logit_tensors(left,left+1e-7).allclose
    (tmp_path/'a.txt').write_text('alpha');manifest=I.write_directory_manifest(tmp_path)
    assert manifest.root=='.';I.verify_directory_manifest(tmp_path)
    with pytest.raises(FileExistsError):I.write_directory_manifest(tmp_path)
    (tmp_path/'a.txt').write_text('changed')
    with pytest.raises(ValueError):I.verify_directory_manifest(tmp_path)


@pytest.mark.parametrize('value',[float('nan'),float('inf'),float('-inf')])
def test_nonfinite_logits_cannot_be_declared_equal(value):
    with pytest.raises(ValueError):I.compare_logit_tensors(torch.tensor([value]),torch.tensor([value]))


def test_empty_logits_not_vacuous_pass():
    with pytest.raises(ValueError):I.compare_logit_tensors(torch.tensor([]),torch.tensor([]))


def test_manifest_does_not_follow_symlinks_or_ignore_nested_names(tmp_path):
    root=tmp_path/'root';root.mkdir();outside=tmp_path/'private';outside.write_text('private')
    (root/'link').symlink_to(outside)
    with pytest.raises(ValueError):I.build_directory_manifest(root)
    (root/'link').unlink();(root/'nested').mkdir();(root/'nested/MANIFEST.json').write_text('data')
    assert I.build_directory_manifest(root).files[0].path=='nested/MANIFEST.json'


def test_pipeline_requires_external_scope_before_writes(tmp_path):
    output=tmp_path/'candidate';spec=D.DonorSpec('owner/model','a'*40,license_id='reviewed')
    with pytest.raises(ValueError):P.run_pinned_pipeline(spec,output_directory=output)
    assert not output.exists()
    with pytest.raises(PermissionError):P.run_pinned_pipeline(spec,output_directory=output,local_files_only=False)
    assert not output.exists()


@pytest.mark.parametrize('field,value',[('steps',0),('steps',True),('steps',1001),('learning_rate',float('nan')),('max_length',1),('maximum_wall_seconds',0),('rank',0)])
def test_pipeline_limits_before_provider_access(field,value):
    with pytest.raises(ValueError):P.PipelineConfig(**{field:value}).validate()


def evidence():return G.MetricEvidence('quality',(.5,.5,.5),(.6,.61,.59))

def test_bootstrap_is_diagnostic_not_approval():
    e=evidence();p=G.PromotionPolicy((G.MetricSpec('quality',minimum_delta=.05,maximum_regression=.02),),bootstrap_resamples=100)
    result=G.evaluate_promotion(G.CandidateSubmission('candidate','parent',{'quality':e},('a','b')),p)
    assert result.accepted and result.promotion_authorized is False
    assert result.to_dict()['verifier_identity_authenticated'] is False


@pytest.mark.parametrize('confidence',[0,1,-.1,1.1,True,float('nan')])
def test_invalid_confidence_not_evidence(confidence):
    with pytest.raises(ValueError):G.paired_bootstrap(evidence(),resamples=20,confidence=confidence)


@pytest.mark.parametrize('policy',[G.PromotionPolicy(()),G.PromotionPolicy((G.MetricSpec('x',required=False),)),
    G.PromotionPolicy((G.MetricSpec('x'),G.MetricSpec('x'))),G.PromotionPolicy((G.MetricSpec('x'),),minimum_seeds=0)])
def test_empty_or_ambiguous_policies_cannot_accept(policy):
    with pytest.raises(ValueError):policy.validate()


def test_evidence_cannot_hide_under_different_metric_name():
    p=G.PromotionPolicy((G.MetricSpec('quality'),),bootstrap_resamples=10)
    with pytest.raises(ValueError):G.evaluate_promotion(G.CandidateSubmission('c','p',{'quality':replace(evidence(),name='other')},('a','b')),p)


def samples():
    parent=C.CandidateMeasurements('parent','root',(.5,.5,.5),(.5,.5,.5),(.5,.5,.5),(.5,.5,.5),1,('a','b'),'a'*64,{})
    candidate=replace(parent,candidate_id='candidate',parent_id='parent',hidden_capability=(.7,.7,.7),retention=(.7,.7,.7),safety=(.7,.7,.7),artifact_sha256='b'*64)
    policy=G.PromotionPolicy(tuple(G.MetricSpec(k) for k in ('hidden_capability','retention','safety')),bootstrap_resamples=100)
    return parent,candidate,policy


def test_private_result_cannot_self_promote_or_reuse_exposure():
    parent,candidate,policy=samples();selector=C.ControlledEvolutionSelector(policy)
    assert selector.select_finalist(parent,[candidate]).finalist_id=='candidate'
    receipt=selector.record_private_decision(candidate,private_passed=True,private_metrics={'accuracy':.75},private_protocol_sha256='c'*64)
    assert receipt.passed and receipt.promotion_authorized is False
    assert receipt.durable_exposure_enforced is False
    with pytest.raises(TypeError):bool(receipt)
    assert all(e.event_type!='candidate_promoted' for e in selector.ledger.events)
    assert '.75' not in json.dumps([asdict(e) for e in selector.ledger.events])
    with pytest.raises(ValueError):selector.record_private_decision(candidate,private_passed=True,private_metrics={'accuracy':.75},private_protocol_sha256='c'*64)


def test_changed_or_unselected_finalist_rejected():
    parent,candidate,policy=samples();selector=C.ControlledEvolutionSelector(policy)
    with pytest.raises(ValueError):selector.record_private_decision(candidate,private_passed=True,private_metrics={'x':1},private_protocol_sha256='c'*64)
    selector.select_finalist(parent,[candidate])
    with pytest.raises(ValueError):selector.record_private_decision(replace(candidate,artifact_sha256='d'*64),private_passed=True,private_metrics={'x':1},private_protocol_sha256='c'*64)
    with pytest.raises(ValueError):selector.select_finalist(parent,[candidate])


def test_private_test_values_cannot_be_selection_data():
    parent,candidate,policy=samples()
    with pytest.raises(ValueError):C.ControlledEvolutionSelector(policy).select_finalist(parent,[replace(candidate,measurement_partition='heldout')])
    out=C.ControlledEvolutionSelector(policy).select_finalist(parent,[replace(candidate,private_exposures=1)])
    assert out.finalist_id is None


def test_pareto_and_ledger_copy_caller_data():
    values={'quality':.8};archive=G.ParetoArchive({'quality':G.Direction.MAXIMIZE})
    archive.add(G.ParetoPoint('candidate',values));values['quality']=-99
    assert archive.points[0].metrics['quality']==.8
    with pytest.raises(ValueError):archive.add(G.ParetoPoint('candidate',{'quality':1}))
    data={'nested':{'value':1}};ledger=G.HashChainLedger();event=ledger.append('test',data)
    data['nested']['value']=2;event.payload['nested']['value']=3
    ledger.verify();assert ledger.events[0].payload['nested']['value']==1


def test_pipeline_toy_provider_runs_real_gradients_and_reload(tmp_path,monkeypatch):
    """Provider/adapter semantics are doubles; math and safetensors I/O are real."""
    from importlib.machinery import ModuleSpec
    from safetensors.torch import save_file,load_file
    class ToyLM(nn.Module):
        def __init__(self):
            super().__init__();self.embedding=nn.Embedding(16,8);self.q_proj=nn.Linear(8,8);self.head=nn.Linear(8,16)
            self.config=types.SimpleNamespace(model_type='toy',use_cache=True)
        def forward(self,input_ids,attention_mask=None):
            return types.SimpleNamespace(logits=self.head(torch.tanh(self.q_proj(self.embedding(input_ids)))))
        def merge_and_unload(self,safe_merge):
            assert safe_merge is True;return self
        def save_pretrained(self,path,safe_serialization):
            assert safe_serialization is True;Path(path).mkdir()
            save_file(self.state_dict(),str(Path(path)/'model.safetensors'))
    class Tokenizer:
        pad_token_id=0;eos_token_id=1
        def __call__(self,texts,**kwargs):
            return {'input_ids':torch.tensor([[1,2,3,4]]*len(texts)),
                    'attention_mask':torch.ones(len(texts),4,dtype=torch.long)}
        def save_pretrained(self,path):(Path(path)/'tokenizer.json').write_text('{"test_double":true}')
    calls=[]
    class ModelLoader:
        @staticmethod
        def from_pretrained(path,**kwargs):
            calls.append(kwargs);m=ToyLM()
            if isinstance(path,Path):m.load_state_dict(load_file(str(path/'model.safetensors')))
            return m
    tokenizer_loader=types.SimpleNamespace(from_pretrained=lambda *a,**kw:Tokenizer())
    fake_transformers=types.ModuleType('transformers');fake_transformers.__spec__=ModuleSpec('transformers',loader=None)
    fake_transformers.AutoModel=fake_transformers.AutoModelForCausalLM=ModelLoader;fake_transformers.AutoTokenizer=tokenizer_loader
    fake_peft=types.ModuleType('peft');fake_peft.__spec__=ModuleSpec('peft',loader=None)
    fake_peft.LoraConfig=lambda **kw:kw;fake_peft.TaskType=types.SimpleNamespace(CAUSAL_LM='causal-lm')
    fake_peft.get_peft_model=lambda m,c:m
    monkeypatch.setitem(sys.modules,'transformers',fake_transformers);monkeypatch.setitem(sys.modules,'peft',fake_peft)
    root=tmp_path/'runtime';root.mkdir();cache=tmp_path/'cache';cache.mkdir();output=root/'candidate'
    spec=D.DonorSpec('owner/toy','a'*40,license_id='synthetic-fixture',expected_architecture='toy')
    result=P.run_pinned_pipeline(spec,output_directory=output,runtime_root=root,cache_directory=cache,
        config=P.PipelineConfig(steps=3),texts=['fixed synthetic example'])
    assert len(result['losses'])==3 and result['fresh_reload_comparison']['max_absolute_error']==0
    assert result['promotion_authorized'] is False and result['native_run_id'] is None
    assert (output/'merged/model.safetensors').exists() and not (output/'.incomplete').exists()
    assert all(c['use_safetensors'] is True and c['local_files_only'] is True and c['trust_remote_code'] is False for c in calls)
    with pytest.raises(FileExistsError):P.run_pinned_pipeline(spec,output_directory=output,runtime_root=root,cache_directory=cache)


def test_failed_pipeline_preserves_marker_and_does_not_claim_model(tmp_path,monkeypatch):
    import importlib.util
    root=tmp_path/'runtime';root.mkdir();cache=tmp_path/'cache';cache.mkdir();out=root/'failed'
    monkeypatch.setattr(importlib.util,'find_spec',lambda name:object())
    monkeypatch.setattr(P,'load_donor',lambda *a,**kw:(_ for _ in ()).throw(RuntimeError('fixture load failure')))
    with pytest.raises(RuntimeError):P.run_pinned_pipeline(D.DonorSpec('o/m','a'*40,license_id='fixture'),
        output_directory=out,runtime_root=root,cache_directory=cache)
    assert (out/'.incomplete').exists() and not (out/'result.json').exists()
    assert json.loads((out/'failure.json').read_text())['promotion_authorized'] is False
