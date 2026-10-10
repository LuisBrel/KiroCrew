from tools.pedagogy_quality import answer_support_report
from tools.claim_evidence import field_inventory
from tools.gap_review import inventory
import unittest
_NO_MATPLOTLIB = __import__("importlib.util").util.find_spec("matplotlib") is None
_NEEDS_MATPLOTLIB_REASON = "matplotlib is not installed: this test draws figures into a DOCX guide (pip install -r learning-hub/requirements.txt)"

def task(**updates):
    q={'question':'Why is the edge not necessarily an object boundary?', 'answer':'Brightness may change within one object.'}
    q.update(updates)
    return {'meta':{}, 'diagnostic':[q]}

def test_legacy_gap_is_visible_and_required_answer_blocks_build():
    p=task(); r=answer_support_report(p)
    assert not r['errors'] and len(r['missing_support'])==1
    p['meta']['answer_support_required']=True
    assert answer_support_report(p)['errors']

def test_specific_support_is_valid_but_repeated_answer_is_rejected():
    p=task(explanation_required=True, answer_explanation='A shadow changes the recorded brightness on the same surface.', answer_example='A shadow crosses one white sheet of paper.')
    assert not answer_support_report(p)['errors']
    p['diagnostic'][0]['answer_explanation']=p['diagnostic'][0]['answer']
    assert answer_support_report(p)['errors']

def test_invalid_support_types_and_empty_examples_are_rejected():
    p=task(answer_explanation=['not prose'], answer_example=' ', explanation_required='yes')
    assert len(answer_support_report(p)['errors']) >= 3

def test_new_explanations_enter_claim_inventory_without_becoming_reviewed():
    p=task(answer_explanation='Reason',answer_example='Example',common_mistake='Correction')
    fields=field_inventory(p)
    assert set(fields)>={'/diagnostic/0/answer_explanation','/diagnostic/0/answer_example','/diagnostic/0/common_mistake'}

def test_gap_queue_requests_actual_answer_review():
    p=task(); p.update(units=[],glossary=[])
    rows=inventory(p)['issues']
    q=next(row for row in rows if row['kind']=='answer_explanation')
    assert q['pointer']=='/diagnostic/0'
    assert 'answer_example' in q['detail']['missing']


def test_generated_formula_and_prediction_tasks_are_not_silently_exempt():
    p={'meta':{'answer_support_required':True},'units':[{'sections':[{'formulas':[{'expression':'x+y','meaning':'Sum'}],'execution_labs':[{'prediction':'What prints?','expected_stdout':'2'}]}]}]}
    r=answer_support_report(p)
    assert r['tasks']==2 and len(r['missing_support'])==2 and len(r['errors'])==2


@unittest.skipIf(_NO_MATPLOTLIB, _NEEDS_MATPLOTLIB_REASON)
def test_programming_answer_example_preserves_assignment_as_text(tmp_path):
    import runpy
    from pathlib import Path
    sample=runpy.run_path(str(Path(__file__).with_name("test_comprehensive_unified_standard.py")))["sample"]
    from tools.enrich_unified_courses import universalize
    from tools.build_docs import BuildContext
    from tools.unified_study_guide import build_unified_guide
    from docx.oxml.ns import qn
    p=universalize(sample(), 'sample')
    section=p['units'][0]['sections'][0]
    section['teaching_mode']='programming'
    section['recall_questions'][0]['answer_example']='For items=[], append adds a value.'
    out=tmp_path/'output';out.mkdir()
    doc=build_unified_guide(p,BuildContext(p,[tmp_path,out]))
    paragraphs=[x for x in doc.paragraphs if 'For items=[]' in x.text]
    assert paragraphs
    assert paragraphs[0].text.split('\nReturn to question',1)[0]=='For items=[], append adds a value.'
    assert not list(paragraphs[0]._p.iter(qn('m:oMath')))


def test_full_worked_example_uses_actual_steps_as_reasoning_without_filler():
    p={'meta':{'answer_support_required':True},'worked_examples':[{'question':'Add 3 and 5 then double.', 'answer':'16', 'steps':[{'work':'3+5=8','reason':'Combine the two values.'},{'work':'2*8=16','reason':'Double their sum.'}]}]}
    assert not answer_support_report(p)['errors']
    p['worked_examples'][0]['steps'][1]['reason']=''
    assert answer_support_report(p)['errors']


def test_listening_choice_requires_distinct_support_under_global_gate():
    question={'question':'When will they meet?', 'options':['At three.', 'At four.'],
              'correct':0, 'evidence':'um drei Uhr', 'reason':'Drei names the hour three.'}
    p={'meta':{'answer_support_required':True}, 'listening_studios':[{'questions':[question]}]}
    report=answer_support_report(p)
    assert report['tasks']==1 and len(report['errors'])==1
    assert report['missing_support'][0]['path']=='/listening_studios/0/questions/0'
    assert set(report['missing_support'][0]['missing'])=={'answer_explanation','answer_example'}
    question.update(answer_explanation='The phrase um drei Uhr gives the agreed meeting time.',
                    answer_example='Um vier Uhr would instead mean at four oclock.')
    assert not answer_support_report(p)['errors']
    question['answer_example']=question['options'][question['correct']]
    assert any('distinct teaching' in e for e in answer_support_report(p)['errors'])


def test_legacy_listening_support_is_reported_and_per_item_gate_is_enforced():
    question={'question':'Which day?', 'options':['Monday','Tuesday'], 'correct':1}
    p={'meta':{},'listening_studios':[{'questions':[question]}]}
    report=answer_support_report(p)
    assert not report['errors'] and len(report['missing_support'])==1
    question['explanation_required']=True
    assert answer_support_report(p)['errors']
    # Invalid option indices remain the audio validator's responsibility; the
    # support inventory still finds the task without indexing beyond the list.
    question['correct']=99
    assert answer_support_report(p)['tasks']==1
