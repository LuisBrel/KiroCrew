import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np
import pytest
from docx import Document
from tools.german_lexical import project, audit as lexical_audit, render_table, binding
from tools.curriculum_coverage import audit, implementation_issues, capability_binding
from tools.gen_utils import add_code_block

ROOT=Path(__file__).resolve().parents[1]
LABS=ROOT/'knowledge/python-zero-to-ai/implementation-labs'


def load_lab(name):
    spec=importlib.util.spec_from_file_location('reviewed_'+name,LABS/(name+'.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize('pos,kind',[('noun','noun'),('verb','verb'),('adverb','adverb'),('pronoun','pronoun')])
def test_word_class_is_not_a_substring_guess(pos,kind):
    p=project({'term':'fixture','pos':pos})
    assert p['pos']==kind
    if pos in ('adverb','pronoun'):assert 'partizip_ii' not in p['required'] and 'gender' not in p['required']


def test_missing_flag_is_distinct_from_explicit_false():
    assert project({'term':'lernen','pos':'verb'})['values'].get('separability') is None
    assert project({'term':'lernen','pos':'verb','separable':False})['values']['separability']=='no'


def test_old_canonical_false_is_not_reclassified_as_reviewed_no():
    p=project({'lemma':'lernen','part_of_speech':'verb','forms':{'separable':False}})
    assert 'separability' in p['missing']


def test_inferred_wrong_morphology_is_withheld_not_rendered():
    item={'term':'lernen','pos':'verb','principal_parts':'lernet - lernete - gelernet',
          'morphology_provenance':'rule-derived-regular'}
    p=project(item);assert p['withheld_inferred_forms']
    assert 'partizip_ii' in p['missing']
    doc=Document();render_table(doc,[item])
    text='\n'.join(c.text for t in doc.tables for r in t.rows for c in r.cells)
    assert 'gelernet' not in text and 'Partizip II' in text and 'not supplied' in text.lower()


def test_plural_article_does_not_create_feminine_singular():
    p=project({'term':'die Eltern','pos':'noun','gender':'die (plural only)','plural':'—'})
    assert 'feminine' not in p['values']['gender']
    assert p['values']['plural']=='die Eltern'
    assert 'do not infer' in p['values']['number_scope']


def test_lexical_review_is_bound_to_lemma_and_meaning():
    item={'term':'lernen','meaning':'learn','pos':'verb','lexical_details':{'partizip_ii':'gelernt'}}
    item['lexical_review']={'fields':['partizip_ii'],'sources':['https://www.duden.de/rechtschreibung/lernen'],
        'reviewed_on':'2026-09-06','binding_sha256':binding(item,item['lexical_details'])}
    assert not project(item)['errors']
    item['meaning']='fetch back'
    assert project(item)['errors']


def test_every_vocabulary_location_is_audited():
    package={'units':[{'sections':[{'vocabulary':[{'term':'gehen','pos':'verb'}]}]}],
             'reference_sections':[{'lexicon':[{'term':'Haus','pos':'noun'}]}]}
    report=lexical_audit(package)
    assert report['entries']==2 and not report['metadata_complete']
    assert report['missing_fields']['partizip_ii']==1
    assert report['missing_fields']['gender']==1


def test_no_principal_parts_are_guessed_for_any_infinitive():
    from tools.build_learning_extensions import infer_regular_principal_parts
    for word in ('lernen','wohnen','gehen','wiederholen','überqueren','möchten'):
        assert infer_regular_principal_parts(word,{}) is None


def test_long_program_remains_exact_but_can_cross_a_page():
    code='\n'.join('print('+str(i)+')' for i in range(80))+'\n'
    doc=Document();add_code_block(doc,code,language='python')
    assert doc.paragraphs[-1].text==code
    assert doc.paragraphs[-1].paragraph_format.keep_together is False


def test_empty_coverage_is_not_complete():
    r=audit({'units':[]})
    assert r['valid'] and not r['scope_complete']


def test_foreign_section_and_cyclic_prerequisite_fail():
    base={'units':[{'sections':[{'number':'1.1','explanation':'Teach'}]}],
          'coverage_requirements':{'version':'course-coverage-v1','scope':'Defined','target':'Outcome',
            'limitations':['Scope'],'capabilities':[{'id':'A','outcome':'Build','status':'partial',
                'assessment':'Test','sections':['99.1'],'prerequisites':['A']}]}}
    report=audit(base)
    assert not report['valid'] and any('cycle' in e for e in report['errors'])


def test_complete_model_listings_match_maintained_source():
    package=json.loads((ROOT/'input/python_zero_to_ml_ai/study_package.json').read_text())
    labs=[lab for u in package['units'] for s in u['sections'] for lab in s.get('implementation_labs',[])]
    assert len(labs)==8
    for lab in labs:
        assert not implementation_issues(lab)
        assert lab['code']==(LABS/lab['source_filename']).read_text()
        changed=dict(lab,code=lab['code']+'\n# changed')
        assert any('checksum' in e for e in implementation_issues(changed))


def test_mlp_manual_gradients_and_training():
    m=load_lab('manual_mlp');r=m.demo()
    assert r['gradient_max_abs_error']<5e-6
    assert r['training_loss']<r['initial_loss']*.2
    assert r['held_out_accuracy']>.9
    assert r['checkpoint_prediction_parity']


@pytest.mark.parametrize('values',[[1,2],[[],[]],[[float('nan'),2]]])
def test_mlp_rejects_invalid_input(values):
    m=load_lab('manual_mlp')
    with pytest.raises(ValueError):m.forward(m.initialize(),values)


def test_decoder_gradients_cover_all_parameter_families():
    m=load_lab('numpy_decoder');model=m.Decoder(5,context=4,width=4)
    x=np.array([[0,1,0,2],[2,3,1,4]]);y=(x+1)%5
    assert m.gradient_check(model,x,y,probes=4)<5e-6


def test_decoder_causality_and_restored_generation():
    m=load_lab('numpy_decoder');model=m.Decoder(5,context=4,width=4)
    x=np.array([[0,1,2,3]]);changed=x.copy();changed[0,-1]=4
    np.testing.assert_array_equal(model.forward(x)[0][:,:-1],model.forward(changed)[0][:,:-1])
    restored=m.Decoder.loads(model.dumps())
    assert model.generate([0,1],10)==restored.generate([0,1],10)


def test_decoder_training_is_a_small_real_fit_not_a_fixed_answer():
    m=load_lab('numpy_decoder');r=m.demo(300)
    assert r['training_loss']<r['initial_loss']*.5
    assert r['held_out_loss']<r['initial_loss']
    assert r['gradient_max_abs_error']<5e-6
    assert r['parameters']==2033 and r['causal_test'] and r['round_trip']


@pytest.mark.parametrize('values',[[1,2],[[0.5]],[[9]],[[]]])
def test_decoder_rejects_invalid_tokens(values):
    m=load_lab('numpy_decoder');model=m.Decoder(5,context=4,width=4)
    with pytest.raises(ValueError):model.forward(values)


def test_checkpoint_rejects_wrong_shapes_and_nonfinite_values():
    m=load_lab('numpy_decoder');model=m.Decoder(5,context=4,width=4)
    data=json.loads(model.dumps());data['parameters']['q']=[[0]]
    with pytest.raises(ValueError):m.Decoder.loads(json.dumps(data))
    data=json.loads(model.dumps());data['parameters']['q'][0][0]=float('nan')
    with pytest.raises(ValueError):m.Decoder.loads(json.dumps(data))


def test_transactional_store_contract():
    m=load_lab('task_store');report=m.demo()
    assert report['rollback_preserved_count']==1
    assert report['idempotent_retry'] and report['cross_tenant_read_denied']
    assert report['conflicting_retry_rejected']


def test_independent_tenants_can_use_same_request_key():
    m=load_lab('task_store');store=m.TaskStore()
    try:
        a=store.create('A','same','First');b=store.create('B','same','Second')
        assert a['id']!=b['id'] and store.get('A',b['id']) is None
    finally:store.close()


def test_rollback_does_not_poison_the_next_request():
    m=load_lab('task_store');store=m.TaskStore()
    try:
        with pytest.raises(RuntimeError):store.create('A','key','Title',fail_before_commit=True)
        good=store.create('A','key','Title')
        assert store.get('A',good['id'])==good
    finally:store.close()


def test_program_expansion_is_pure_and_preserves_full_code_on_reassembly():
    from tools.apply_completeness_expansion import expand
    package=json.loads((ROOT/'input/python_zero_to_ml_ai/study_package.json').read_text())
    before=copy.deepcopy(package)
    rebuilt,report=expand(package)
    assert package==before and rebuilt==before
    assert report['sections_deepened']==37 and len(report['implementations'])==8
    assert report['fragment_changes']==[]


def test_curated_reflexive_entry_has_a_matching_construction():
    rows=[json.loads(line) for p in (ROOT/'knowledge/german-a1-b2/lexicon').glob('*.jsonl') for line in p.read_text().splitlines() if line]
    entry=next(x for x in rows if x['lemma']=='sich freuen')
    projected=project(entry)
    assert projected['values']['present_3sg']=='freut sich'
    assert projected['values']['partizip_ii']=='gefreut'
    assert 'Ich freue mich' in entry['example']


def test_vocabulary_extract_includes_reference_entries_and_real_missing_fields(tmp_path,monkeypatch):
    from tools import enrich_vocab
    path=tmp_path/'study_package.json';output=tmp_path/'needs.json'
    path.write_text(json.dumps({'meta':{'target_language':'de'},'reference_sections':[{'lexicon':[{'term':'lernen','pos':'verb'}]}]}))
    monkeypatch.setattr(enrich_vocab,'_contract_path',lambda _:path)
    assert enrich_vocab.extract('fixture',output)==0
    entries=json.loads(output.read_text())
    assert entries[0]['pointer']=='/reference_sections/0/lexicon/0'
    assert 'partizip_ii' in entries[0]['missing']


def test_real_coverage_cli_fails_for_the_gap_not_an_import_error(tmp_path):
    import subprocess,sys
    contract=tmp_path/'course.json';report=tmp_path/'report.json'
    contract.write_text(json.dumps({'units':[{'sections':[{'number':'1.1','summary':'Only summary'}]}]}))
    run=subprocess.run([sys.executable,str(ROOT/'tools/curriculum_coverage.py'),str(contract),
        '--require-complete','--report',str(report)],cwd=tmp_path,text=True,capture_output=True)
    assert run.returncode==1 and 'Traceback' not in run.stderr
    data=json.loads(report.read_text())
    assert data['valid'] and not data['scope_complete']
    assert any(g['kind']=='scope_not_declared' for g in data['gaps'])


def test_real_coverage_cli_can_emit_an_incomplete_review_report(tmp_path):
    import subprocess,sys
    contract=tmp_path/'course.json';contract.write_text(json.dumps({'units':[]}))
    run=subprocess.run([sys.executable,str(ROOT/'tools/curriculum_coverage.py'),str(contract)],
        cwd=tmp_path,text=True,capture_output=True)
    assert run.returncode==0 and json.loads(run.stdout)['scope_complete'] is False
