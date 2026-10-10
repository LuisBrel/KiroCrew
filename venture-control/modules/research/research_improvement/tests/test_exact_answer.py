import sys,json
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).parents[1]))
import exact_answer as E

@pytest.mark.parametrize('case',E.cases(),ids=lambda c:c['id'])
def test_full_answer_and_extra_explanation(case):
    answer=json.dumps(case['expected']) if case['kind']=='integer_list' else str(case['expected'])
    assert E.score(case,answer)
    assert not E.score(case,'The answer is '+answer)
    assert not E.score(case,answer+' explanation')

def test_no_bool_equals_integer_and_no_code_execution():
    c={'kind':'integer_list','expected':[1]}
    assert not E.score(c,'[true]')
    assert not E.score(c,'__import__("os").system("false")')

def test_bundle_requires_complete_identified_results():
    replies={c['id']:json.dumps(c['expected']) if c['kind']=='integer_list' else str(c['expected']) for c in E.cases()}
    r=E.evaluate(replies,'a'*64);assert r['accuracy']==1 and r['promoted'] is False
    replies.pop(next(iter(replies)))
    with pytest.raises(E.Invalid):E.evaluate(replies,'a'*64)
    with pytest.raises(E.Invalid):E.evaluate({},'main')
