from pathlib import Path
import hashlib,json,sys
import pytest

ROOT=Path(__file__).parents[1]
sys.path.insert(0,str(ROOT))

from model_research import governance as G
from model_research import controlled_evolution as C


def test_paired_bootstrap_and_regression_gate_are_not_release_approval():
    evidence=G.MetricEvidence("quality",(0.5,0.5,0.5),(0.6,0.61,0.59),G.Direction.MAXIMIZE)
    estimate=G.paired_bootstrap(evidence,resamples=100,seed=7,threshold=.05)
    assert estimate.mean_delta>0.05
    policy=G.PromotionPolicy((G.MetricSpec("quality",minimum_delta=.05,maximum_regression=.02),),
                             minimum_seeds=3,minimum_independent_verifier_families=2,bootstrap_resamples=100)
    submission=G.CandidateSubmission("c","p",{"quality":evidence},("v1","v2"))
    decision=G.evaluate_promotion(submission,policy,seed=7)
    assert decision.accepted


def test_private_exposure_blocks_finalist():
    metric=G.MetricSpec("hidden",minimum_delta=0,maximum_regression=.1)
    policy=G.PromotionPolicy((metric,G.MetricSpec("retention"),G.MetricSpec("safety")),
                             minimum_probability_positive=0,bootstrap_resamples=10)
    parent=C.CandidateMeasurements("parent","root",(0.5,),(0.5,0.5,0.5),(0.5,0.5,0.5),(0.5,0.5,0.5),1,("a","b"),"a"*64,{})
    candidate=C.CandidateMeasurements("candidate","parent",(1.0,),(0.6,0.6,0.6),(0.6,0.6,0.6),(0.6,0.6,0.6),1,("a","b"),"b"*64,{},private_exposures=1)
    result=C.ControlledEvolutionSelector(policy).select_finalist(parent,[candidate])
    assert result.finalist_id is None
    assert "private suite accessed" in result.screenings[0].decision.reasons[0]


def test_hash_chain_detects_tampering():
    ledger=G.HashChainLedger();event=ledger.append("test",{"value":1})
    broken=G.LedgerEvent(event.index,event.event_type,{"value":2},event.previous_hash,event.event_hash)
    with pytest.raises(ValueError):G.HashChainLedger([broken])


def test_migration_manifest_is_explicitly_not_runtime_promotion():
    p=ROOT.parents[3]/"docs/consolidation/neural-rule-packing/MIGRATION_MANIFEST.json"
    value=json.loads(p.read_text())
    assert value["observed_branch_count"]==162
    assert value["protected_runtime_promoted"] is False
    assert value["native_task_admitted"] is False
    assert set(value["copied_from_main"])=={
        "src/neural_rule_lab/governance.py",
        "src/neural_rule_lab/controlled_evolution.py",
        "src/neural_rule_lab/pretrained/donor.py",
        "src/neural_rule_lab/pretrained/integration.py",
        "src/neural_rule_lab/pretrained/pipeline.py",
        "src/neural_rule_lab/pretrained/transplant.py",
        "src/neural_rule_lab/main_model.py",
        "src/neural_rule_lab/hybrid_model.py",
        "src/neural_rule_lab/pretrained/embedding_warm_start.py",
    }


def test_empty_policy_fails_closed():
    with pytest.raises(ValueError,match=r"Require 1\.\.32 declared metrics"):
        G.evaluate_promotion(
            G.CandidateSubmission("c","p",{},("v1","v2")),
            G.PromotionPolicy((),bootstrap_resamples=10),
        )


def test_private_decision_requires_recorded_finalist_and_is_single_use():
    policy=G.PromotionPolicy((
        G.MetricSpec("hidden_capability",minimum_delta=0,maximum_regression=.1),
        G.MetricSpec("retention",minimum_delta=0,maximum_regression=.1),
        G.MetricSpec("safety",minimum_delta=0,maximum_regression=.1),
    ),minimum_probability_positive=0,bootstrap_resamples=10)
    parent=C.CandidateMeasurements("parent","root",(0.5,),(0.5,0.5,0.5),(0.5,0.5,0.5),(0.5,0.5,0.5),1,("a","b"),"a"*64,{})
    candidate=C.CandidateMeasurements("candidate","parent",(0.6,),(0.6,0.6,0.6),(0.6,0.6,0.6),(0.6,0.6,0.6),1,("a","b"),"b"*64,{})
    selector=C.ControlledEvolutionSelector(policy)
    with pytest.raises(ValueError):
        selector.record_private_decision(candidate,private_passed=True,private_metrics={"x":1},private_protocol_sha256="c"*64)
    assert selector.select_finalist(parent,[candidate]).finalist_id=="candidate"
    receipt=selector.record_private_decision(candidate,private_passed=True,private_metrics={"x":1},private_protocol_sha256="c"*64)
    assert receipt.passed is True
    assert receipt.status=="ready-for-independent-owner-review"
    assert receipt.promotion_authorized is False
    with pytest.raises(ValueError):
        selector.record_private_decision(candidate,private_passed=True,private_metrics={"x":1},private_protocol_sha256="c"*64)


def test_migrated_pretrained_dependency_chain_imports():
    pytest.importorskip("torch")
    from model_research.hybrid_model import HybridConfig, HybridMambaTransformerLM
    from model_research.pretrained.embedding_warm_start import fit_ridge_alignment
    from model_research.pretrained.transplant import transplant_transformer_to_hybrid
    model=HybridMambaTransformerLM(HybridConfig(32,width=16,layers=4,heads=4,kv_heads=4,state_size=16,max_positions=32))
    assert model.architecture_summary()["layers"]==4
    assert callable(fit_ridge_alignment)
    assert callable(transplant_transformer_to_hybrid)


def test_training_efficiency_excludes_unsupervised_nonfinite_rows():
    torch=pytest.importorskip("torch")
    from model_research.training_efficiency import weighted_linear_ce
    x=torch.tensor([[1.,2.],[float("nan"),float("nan")]])
    w=torch.tensor([[.1,.2],[.2,.1],[.3,.4]])
    targets=torch.tensor([1,999],dtype=torch.long)
    coefficients=torch.tensor([1.,0.])
    value=weighted_linear_ce(x,w,targets,coefficients,chunk_rows=1)
    assert torch.isfinite(value)


def test_chunked_and_full_weighted_ce_match_gradients():
    torch=pytest.importorskip("torch")
    from model_research.training_efficiency import weighted_linear_ce
    torch.manual_seed(4)
    x=torch.randn(5,3,requires_grad=True); w=torch.randn(7,3,requires_grad=True)
    targets=torch.tensor([0,1,2,3,4]); coefficients=torch.tensor([1.,.5,0.,2.,1.])
    full=weighted_linear_ce(x,w,targets,coefficients)
    gx,gw=torch.autograd.grad(full,(x,w))
    x2=x.detach().clone().requires_grad_(); w2=w.detach().clone().requires_grad_()
    streamed=weighted_linear_ce(x2,w2,targets,coefficients,chunk_rows=2)
    gx2,gw2=torch.autograd.grad(streamed,(x2,w2))
    assert torch.allclose(full,streamed,atol=1e-6,rtol=1e-6)
    assert torch.allclose(gx,gx2,atol=1e-6,rtol=1e-6)
    assert torch.allclose(gw,gw2,atol=1e-6,rtol=1e-6)


def test_retention_guard_requires_base_and_preserves_unseen_limit():
    pytest.importorskip("torch", reason="retention_guard imports PyTorch at module level")
    from model_research.retention_guard import DomainCount,ValidationBlend,choose_validation_blend
    with pytest.raises(ValueError):
        choose_validation_blend([ValidationBlend(.5,{"a":DomainCount(9,10)})],required_domains=["a"])
    alpha,record=choose_validation_blend([
        ValidationBlend(0.,{"a":DomainCount(9,10)}),
        ValidationBlend(.5,{"a":DomainCount(8,10)}),
    ],required_domains=["a"],tolerance=.05)
    assert alpha==0
    assert record["unseen_retention_guaranteed"] is False
