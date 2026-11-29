import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import pytest
from tools.apply_content_review import correct
from tools.claim_evidence import audit as evidence_audit,stable_hash
from tools.listening_practice import validate,html_panel,inspect_saved_audio,release_safe,inventory_hash

ROOT=Path(__file__).resolve().parents[1]
LABS=ROOT/'knowledge/python-zero-to-ai/implementation-labs'


def test_every_declared_correction_was_applied_and_old_reviews_not_forged():
    rules=json.loads((ROOT/'knowledge/completeness/content-review-corrections-20260907.json').read_text())['rules']
    journal=json.loads((ROOT/'knowledge/completeness/content-review-journal-20260907.json').read_text())
    assert {r['id'] for r in rules}=={c['rule'] for course in journal for c in course['changes']}
    assert sum(len(c['changes']) for c in journal)==33
    assert sum(len(c['retired_reviews']) for c in journal)==2
    for course in journal:
        file=ROOT/'input'/course['course']/'study_package.json'
        package=json.loads(file.read_text());changed,patches,retired=correct(package)
        assert not patches and not retired and changed==package
        assert evidence_audit(package,root=file.parent)['valid']


def test_scoped_rule_does_not_rewrite_a_distinct_source_statement():
    package={'meta':{},'note':'An unrelated phrase with wo and wohin.'}
    corrected,changes,retired=correct(package)
    assert corrected==package and not changes and not retired


@pytest.fixture
def studios():
    return json.loads((ROOT/'knowledge/german-a1-b2/listening-studios.json').read_text())['studios']


def test_all_levels_have_original_audio_tasks_and_exact_answer_evidence(studios):
    assert len(studios)==10 and not validate(studios)
    for level in ('A1','A2','B1','B2','C1'):assert sum(s['level']==level for s in studios)==2
    assert sum(len(s['questions']) for s in studios)==30
    for s in studios:
        assert all(q['evidence'] in s['transcript'] for q in s['questions'])
        assert all(s['pronunciation'][k] for k in ('focus','prompt','repair'))


def test_an_answer_cannot_cite_absent_recording_content(studios):
    studios[0]['questions'][0]['evidence']='Invented source phrase'
    assert any('absent' in e for e in validate(studios))


@pytest.mark.parametrize('change',[lambda s:s.append(copy.deepcopy(s[0])),
    lambda s:s[0].update(level='C9'),lambda s:s[0]['questions'][0].update(correct=True),
    lambda s:s[0]['questions'][0].update(options='abc'),lambda s:s.append(None)])
def test_malformed_listening_contracts_are_rejected(studios,change):
    change(studios);assert validate(studios)


def test_fresh_template_has_no_audio_assessment_or_permission_to_publish_recordings(studios):
    source=html_panel(studios)
    record=inspect_saved_audio(source)
    assert record['attempts']=={} and record['recordings']=={}
    assert release_safe(source)
    record['attempts'][studios[0]['id']]={'score':3}
    changed=source.replace(json.dumps(inspect_saved_audio(source),ensure_ascii=False,separators=(',',':')),json.dumps(record,ensure_ascii=False,separators=(',',':')))
    with pytest.raises(ValueError):release_safe(changed)


def test_template_script_injection_is_escaped(studios):
    studios[0]['title']='</script><script>alert(1)</script>'
    source=html_panel(studios)
    assert '<script>alert(1)</script>' not in source
    assert inspect_saved_audio(source)['studios'][0]['title']==studios[0]['title']


def test_only_trusted_named_new_programs_are_executed():
    results={}
    for name in ('process_supervision','distributed_gradient','research_ablation'):
        run=subprocess.run([sys.executable,str(LABS/(name+'.py'))],capture_output=True,text=True,timeout=40)
        assert run.returncode==0,run.stderr
        results[name]=json.loads(run.stdout)
    assert results['process_supervision']['no_owned_child_leak']
    assert results['distributed_gradient']['max_gradient_error']<1e-10
    assert results['distributed_gradient']['naive_unweighted_error']>0.001
    assert results['research_ablation']['repeatability']
    assert len(results['research_ablation']['all_runs'])==8


def test_practical_depth_is_not_marked_as_complete_professional_mastery():
    p=json.loads((ROOT/'input/python_zero_to_ml_ai/study_package.json').read_text())
    all_labs=[l for u in p['units'] for s in u['sections'] for l in s.get('implementation_labs',[])]
    assert len(all_labs)==8
    for lab in all_labs:
        assert lab['code']==(LABS/lab['source_filename']).read_text()
        assert lab['code_sha256']==hashlib.sha256(lab['code'].encode()).hexdigest()
    scopes={c['id']:c for c in p['coverage_requirements']['capabilities']}
    for key in ('PY-SYSTEMS','PY-DISTRIBUTED','PY-MODEL-TRAINING','PY-RESEARCH'):
        assert scopes[key]['status']=='partial' and scopes[key]['implementation_ids']


def test_reference_scripts_change_audio_identity(studios):
    first=inventory_hash(studios);studios[0]['transcript']+=' Eine Ergänzung.'
    assert inventory_hash(studios)!=first


def test_personal_audio_never_enters_release_even_without_attempts(studios):
    media={studios[0]['id']:{'base64':'AAAA','sha256':'a'*64,'duration_seconds':12}}
    with pytest.raises(ValueError):release_safe(html_panel(studios,media=media))


def test_recorded_answer_review_covers_the_question_and_script():
    package=json.loads((ROOT/'input/german_a1_b2_researched/study_package.json').read_text())
    report=evidence_audit(package,root=ROOT/'input/german_a1_b2_researched')
    assert report['valid']
    package['listening_studios'][0]['questions'][0]['correct']=0
    from tools.claim_evidence import content_hash
    package['grounding']['content_sha256']=content_hash(package)
    changed=evidence_audit(package,root=ROOT/'input/german_a1_b2_researched')
    assert not changed['valid']
    assert any('Related question' in error for error in changed['errors'])


def test_optional_torch_program_compiles_without_installing_torch_in_compiler():
    import ast
    source=(LABS/'torch_training.py').read_text()
    ast.parse(source)
    assert 'weights_only=True' in source and 'error_if_nonfinite=True' in source
    assert 'torch==2.14.0' in (LABS/'torch-macos-py312-requirements.txt').read_text()
