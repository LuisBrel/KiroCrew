"""Concrete content/layout repairs never turn a model screen into approval."""
import copy
import json
from pathlib import Path
import pytest
from docx import Document
from tools.claim_evidence import audit
from tools.apply_cv_proofreading import visual_answers, replace
from tools.gen_utils import add_rich_text
from tools.review_inventory import prepare, validate_response

ROOT=Path(__file__).resolve().parents[1]


def test_cv_corrected_claims_and_journal_are_bound_and_valid():
    path=ROOT/'input/introduction_to_computer_vision/study_package.json'
    package=json.loads(path.read_text());report=audit(package,root=path.parent)
    assert report['valid'],report['errors']
    assert not report['publication_ready']  # Targeted repairs do not certify the course.
    first=package['units'][0]['sections'][0]
    assert 'the iris regulates' in first['key_points'][1]
    assert 'regulated by iris' in first['visuals'][0]['nodes'][1]['detail']
    note=package['units'][0]['sections'][2]['formulas'][0]['meaning']
    assert 'round up to a whole byte' in note and 'no row padding' in note
    journal=json.loads((ROOT/'knowledge/completeness/cv-proofreading-journal-20260907.json').read_text())
    assert journal['original_wording_retained'] and not journal['entire_course_certified']
    assert [r['id'] for r in journal['retired_review_records']]==['REVIEW-STORAGE']


def test_visual_answer_repairs_are_specific_and_idempotent():
    package=json.loads((ROOT/'input/introduction_to_computer_vision/study_package.json').read_text())
    original=copy.deepcopy(package);changes=[]
    assert visual_answers(package,changes)==original and changes==[]
    targets=json.loads((ROOT/'knowledge/computer-vision/visual-answer-repairs.json').read_text())
    actual={v['id']:v['answer'] for u in package['units'] for s in u['sections'] for v in s.get('visuals',[]) if v['id'] in targets['answers']}
    assert actual==targets['answers'] and len(actual)==14
    assert all(answer!=targets['replaces'] for answer in actual.values())
    visual=next(v for u in package['units'] for s in u['sections'] for v in s.get('visuals',[]) if v['id']=='CV-3.1-1')
    visual['answer']='Different independently authored answer'
    with pytest.raises(ValueError,match='Independently changed'):visual_answers(package)


def test_text_repairs_do_not_grow_on_repeated_application():
    package=json.loads((ROOT/'input/introduction_to_computer_vision/study_package.json').read_text())
    changes=[];updated=replace(copy.deepcopy(package),changes=changes)
    assert updated==package and not changes


def test_f_stop_labels_stay_upright_and_explicit_equations_still_work():
    doc=Document();paragraph=doc.add_paragraph()
    add_rich_text(paragraph,'At f/4 and f/8, use $A=f/N$ to find the diameter.',auto_math=True)
    assert 'At f/4 and f/8' in paragraph.text
    assert paragraph._p.xpath('.//m:oMath')
    assert not any('f/4' in ''.join(m.itertext()) for m in paragraph._p.xpath('.//m:oMath'))


def test_transfer_learning_example_distinguishes_update_policies():
    from fractions import Fraction
    package=json.loads((ROOT/'input/python_zero_to_ml_ai/study_package.json').read_text())
    section=next(s for u in package['units'] for s in u['sections'] if s['number']=='21.2')
    example=next(e for e in section['worked_examples'] if e['id']=='PY-FROZEN-VS-FINETUNED')
    values=[1*(3*2),Fraction(3,2)*(3*2),Fraction(3,2)*(Fraction(5,2)*2)]
    assert values==[6,9,Fraction(15,2)]
    assert '6, 9 and 7.5' in example['answer']
    assert 'hypothetical' in ' '.join(example['knowns'])
    assert audit(package,root=ROOT/'input/python_zero_to_ml_ai')['valid']


@pytest.mark.parametrize('budget',[True,0,-1,100,1.5,1000000])
def test_review_budget_is_explicit_and_bounded(budget):
    with pytest.raises(ValueError,match='budget'):prepare({'units':[]},'fixture',max_chars=budget)


def test_record_text_schema_is_checked_before_finding_lookup():
    from tools.claim_evidence import stable_hash
    source={'units':[{'number':'1','title':'Title','sections':[]}]}
    packet=prepare(source,'fixture')[0][0]
    packet['records'][0]['fields']=[None]
    packet['request_sha256']=stable_hash({k:v for k,v in packet.items() if k!='request_sha256'})
    answer={'reviewed_ids':[packet['records'][0]['id']],'findings':[],
            'limitations':'Screening only','exhausted':True}
    assert validate_response(packet,answer)
