import copy
import json
from pathlib import Path
import pytest
import yaml
from tools.claim_evidence import audit,content_hash,field_inventory,new_ledger,resolve,stable_hash
from tools.review_priorities import priority_targets
from tools.verify_priority_review import SOURCE_EDITION,load_review_cases,reference,equivalent,validate_binding,verify
from tools.apply_priority_review import review_course
import importlib.util as _importlib_util
import pytest as _pytest
NEEDS_MATPLOTLIB = _pytest.mark.skipif(_importlib_util.find_spec('matplotlib') is None,
                                       reason='draws with matplotlib (learning-hub/requirements.txt)')
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'knowledge/priority-review-20260906'
CASES=load_review_cases(ROOT)


@pytest.mark.parametrize('case',CASES,ids=[c['id'] for c in CASES])
def test_reviewed_numeric_and_behavior_cases_match_current_context(case):
    package=json.loads((ROOT/'input'/case['course']/'study_package.json').read_text())
    assert validate_binding(package,case)==[]
    assert equivalent(reference(case['id']),case['expected'])


def test_unknown_oracle_is_not_interpreted_as_python():
    with pytest.raises(ValueError,match='No reviewed oracle'):
        reference('__import__("os").system("echo bad")')


def test_results_do_not_pass_by_truncating_or_confusing_booleans():
    assert not equivalent([1,2],[1])
    assert not equivalent(1,True)
    assert not equivalent(float('nan'),1)


def test_question_change_invalidates_review_even_when_answer_is_unchanged():
    path=ROOT/'input/introduction_to_computer_vision/study_package.json'
    package=json.loads(path.read_text())
    example=package['units'][0]['sections'][0]['worked_examples'][0]
    example['question']=example['question']+' Instead use a focal length of 100 mm.'
    package['grounding']['content_sha256']=content_hash(package)
    result=audit(package,root=path.parent)
    assert not result['valid']
    assert any('Related question' in error for error in result['errors'])


def test_table_example_is_bound_with_its_case_label():
    path=ROOT/'input/german_a1_b2_researched/study_package.json'
    package=json.loads(path.read_text())
    row=package['units'][13]['sections'][1]['paradigms'][2]['rows'][1]
    assert row[0]=='preposition + Dat.' and 'an dem' in row[2]
    row[2]='A different sentence with a different case.'
    package['grounding']['content_sha256']=content_hash(package)
    result=audit(package,root=path.parent)
    assert not result['valid'] and any('Related question' in x for x in result['errors'])


def test_paradigm_notes_and_table_cells_are_in_review_inventory():
    package={'units':[{'sections':[{'paradigms':[{'rows':[['Akkusativ','an dem']],'note':'An unsupported rule.'}]}]}]}
    fields=field_inventory(package)
    assert fields['/units/0/sections/0/paradigms/0/rows/0/1']=='an dem'
    assert fields['/units/0/sections/0/paradigms/0/note']=='An unsupported rule.'
    queue=priority_targets(package)
    assert queue['pending_fields']==3 and queue['targets'][0]['priority']==95
    assert not queue['network_performed'] and not queue['content_transmitted']
    assert all('text' not in item for item in queue['targets'])


@pytest.mark.parametrize('bad',[0,True,-1,1001,2.5])
def test_queue_limits_are_bounded(bad):
    with pytest.raises(ValueError):priority_targets({},limit=bad)


def test_queue_includes_unregistered_answer_fields():
    package={'units':[{'sections':[{'summary':'A concept.','practice_problems':[{'problem':'Add 1 and 2.','answer':'3'}]}]}]}
    package['grounding']=new_ledger(package)
    queue=priority_targets(package)
    assert queue['targets'][0]['pointer'].endswith('/answer')
    assert queue['pending_fields']==3


def test_applied_review_does_not_rewrite_or_reapprove_when_repeated():
    path=ROOT/'input/german_a1_b2_researched/study_package.json'
    data=json.loads(path.read_text());before=stable_hash(data)
    result,changes,files,views=review_course(path,json.loads((BATCH/'review-batch.json').read_text()))
    assert stable_hash(result)==before and not changes and not files and not views


def test_priority_regressions_and_journal_match():
    result=verify()
    assert result['passed'],result
    assert len(result['numerical_and_behavior_cases'])==35
    assert len(result['correction_bindings'])==48


def test_edition_review_keeps_original_numeric_claim_and_binds_new_scaffolding():
    package = json.loads((ROOT / 'input/introduction_to_computer_vision/study_package.json').read_text())
    case = copy.deepcopy(next(case for case in CASES if case['id'] == 'CV-IMAGE-STORAGE'))
    binding = case['context'][0]
    item = resolve(package, binding['pointer'])
    assert '640 by 480 uncompressed RGB pixels' in item['exam_phrasing']
    item['exam_phrasing'] += ' Additional alternative wording.'
    assert validate_binding(package, case) == ['Reviewed source edition changed: ' + binding['pointer']]
    item['answer'] = '640 bytes.'
    binding['source_edition']['sha256'] = stable_hash(item)
    assert validate_binding(package, case) == [
        'Historically reviewed question, answer or conditions changed: ' + binding['pointer'],
    ]


def test_cv_source_edition_points_to_current_claim_and_field_reviews():
    package = json.loads((ROOT / 'input/introduction_to_computer_vision/study_package.json').read_text())
    edition = json.loads((ROOT / SOURCE_EDITION).read_text())
    assert all(case['observation'] for case in edition['cases'])
    claims = {row['id']: row for row in package['grounding']['claims']}
    fields = {row['pointer']: row for row in package['grounding']['field_reviews']}
    for rebound in edition['claim_rebindings']:
        claim = claims[rebound['id']]
        for context in rebound['context']:
            assert context['before_sha256'] != context['after_sha256']
            assert {'pointer': context['pointer'], 'sha256': context['after_sha256']} in claim['target']['context']
        if rebound['prior_review']:
            assert claim['review']['binding_sha256'] == rebound['edition_binding_sha256']
            assert rebound['edition_binding_sha256'] != rebound['prior_review']['binding_sha256']
    for rebound in edition['field_rebindings']:
        field = fields[rebound['pointer']]
        assert field['text_sha256'] == rebound['prior_review']['text_sha256']
        assert field['claims_sha256'] == rebound['edition_claims_sha256']


def test_ci_default_does_not_install_or_run_the_full_renderer():
    # The package ships inside kirocrew_apps/learning-hub; the workflow lives at that repository root.
    workflow=yaml.load((ROOT.parents[1]/'.github/workflows/learning-protocol.yml').read_text(),Loader=yaml.BaseLoader)
    assert workflow['permissions']=={'contents':'read'}
    inputs=workflow['on']['workflow_dispatch']['inputs']
    assert inputs['render_documents']['default']=='false' and inputs['full_render']['default']=='false'
    job=workflow['jobs']['compiler'];assert job['runs-on']=='ubuntu-24.04'
    install=next(s for s in job['steps'] if 'headless review' in s.get('name',''))
    assert "github.event_name == 'workflow_dispatch'" in install['if']
    assert 'inputs.render_documents || inputs.full_render' in install['if']
    test=next(s for s in job['steps'] if 'check_build.py' in s.get('run',''))
    assert 'if [ "$RENDER_DOCUMENTS" = "true" ]; then args+=(--reproduce --office' in test['run']
    assert 'scripts/check_build.py "${args[@]}"' in test['run']
    assert not any('self-hosted' in str(s) for s in job['steps'])
    artifact=next(s for s in job['steps'] if 'upload-artifact@' in s.get('uses',''))
    assert artifact['with']['retention-days']=='7'


def test_assessment_scopes_match_the_actual_program_not_a_guessed_exam():
    p=json.loads((ROOT/'input/python_zero_to_ml_ai/study_package.json').read_text())
    projects=json.loads((ROOT/'knowledge/python-zero-to-ai/project-ladder.json').read_text())['projects']
    assert len(projects)==15 and projects[-1]['id']=='PY14'
    assert 'P00–P14' in p['assessment']['overview'] and 'internal curriculum' in p['assessment']['overview']
    assert 'PY14' in p['assessment']['final']
    p=json.loads((ROOT/'input/german_a1_b2_researched/study_package.json').read_text())
    assert 'does not establish an exhaustive B2' in p['assessment']['signals'][2]
    assert 'authored learning tasks' in p['assessment']['signals'][1]
    assert audit(p,root=ROOT/'input/german_a1_b2_researched')['status']=='partial_review'


def test_review_inventory_includes_assessment_limits_and_rubric_signals():
    fields=field_inventory({'assessment':{'portfolio':'An internal plan.','final':'An authored project.',
        'signals':['A dated external claim.'],'where_marks_are':['An internal criterion.']}})
    assert len(fields)==4
    assert '/assessment/signals/0' in fields and '/assessment/portfolio' in fields


@NEEDS_MATPLOTLIB
def test_diagram_node_bounds_are_checked_before_painting():
    from tools.visual_assets import Canvas
    c=Canvas(width=1200,height=900)
    label='A long two-line grammar rule'
    detail='A detailed explanation that must fit inside the diagram rather than extending over its border.'
    required=c.node_height(520,label,detail)
    assert required>135
    with pytest.raises(ValueError,match='allocated'):
        c.node(20,20,520,100,label,detail)
    c.node(20,20,520,required,label,detail)


@NEEDS_MATPLOTLIB
def test_long_mind_map_labels_get_measured_height_without_losing_text(tmp_path):
    from tools.visual_assets import render_visual
    spec={'id':'review-long-map','kind':'concept_map','title':'Long labels','root':'Grammar contrasts',
          'purpose':'Retain readable explanations','caption':'Synthetic regression fixture','alt_text':'Two bounded boxes.',
          'nodes':[{'label':'The forms in a real sentence','detail':'Use the complete construction rather than replacing its meaning with an oversimplified one-word rule.'}]*2}
    result=render_visual(spec,tmp_path)
    svg=(tmp_path/result['svg']).read_text()
    assert 'oversimplified' in svg and 'one-word' in svg


def test_formula_claim_is_native_math_not_raw_latex_in_evidence_appendix():
    from docx import Document
    from tools.claim_evidence_render import add_appendix
    doc=Document()
    expression=r'\frac{1}{f}=\frac{1}{u}+\frac{1}{v}'
    fixture={'grounding':{'sources':[],'claims':[{'id':'FORMULA','status':'illustrative',
        'target':{'pointer':'/formulas/0/expression','text':expression},'support':[],
        'limitations':'Test-only authored mathematical example.','challenge':'Rearrange the identity.'}]}}
    add_appendix(doc,fixture,{'status':'partial_review'})
    assert len(doc.element.xpath('.//m:f'))==3
    assert all(r'\frac' not in p.text for p in doc.paragraphs)
