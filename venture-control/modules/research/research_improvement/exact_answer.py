"""Public whole-answer smoke evaluation adapted from AirMLX Exact Compute Lab.

Source: nibelung-vault/AirMLX, commit 1045ae2296a47708cf09fde9f9816a6172ffe6a2,
mac_studio/eclab/quality.py (under parallel_research/exact_compute_lab).
Upstream blob fa5493cdd96d180519378c72569f461fb972a723. Apache-2.0; see
licenses/AirMLX-Apache-2.0.txt. Changes: remove runtime dependency on eclab.common,
add input-bundle validation and comparison reporting. No model calls or execution.
"""
from __future__ import annotations
import hashlib,json,re

class Invalid(ValueError):pass

def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def cases():
    out=[]
    for i,(a,b) in enumerate(((37,24),(19,17),(123,8),(46,29),(71,13),(58,16),(91,22),(67,31))):
        out.append({'id':f'multiply-{i}','kind':'integer','prompt':f'Calculate {a} * {b}. Output only the integer, without explanation.','expected':a*b})
    for i,(a,b) in enumerate(((157,11),(203,17),(991,13),(518,23))):
        out.append({'id':f'modulo-{i}','kind':'integer','prompt':f'What is the remainder when {a} is divided by {b}? Output only the integer.','expected':a%b})
    for i,values in enumerate(((8,2,9,1),(13,-4,0,7),(3,3,-2,11),(42,6,-8,5))):
        out.append({'id':f'sort-{i}','kind':'integer_list','prompt':f'Sort {list(values)} in ascending order. Output only a JSON array of integers.','expected':sorted(values)})
    for i,text in enumerate(('redwood','atlas','planet','matrix')):
        out.append({'id':f'reverse-{i}','kind':'text','prompt':f'Reverse the characters of {text}. Output only the reversed word.','expected':text[::-1]})
    return out

def score(case,response):
    """No substring matching, thought stripping, generated code or model judge."""
    if not isinstance(response,str) or len(response)>100000:raise Invalid('Invalid response text')
    value=response.strip();kind=case['kind']
    if kind=='integer':return bool(re.fullmatch(r'-?[0-9]{1,30}',value)) and int(value)==case['expected']
    if kind=='integer_list':
        try:parsed=json.loads(value)
        except (ValueError,RecursionError):return False
        return isinstance(parsed,list) and all(type(x) is int for x in parsed) and parsed==case['expected']
    if kind=='text':return value==case['expected']
    raise Invalid('Unknown scoring rule')

def suite_identity():
    return {'name':'ecl-original-exact-answer-smoke-v1','sha256':digest(cases()),'cases':len(cases()),
            'scope':'Public development smoke cases. Not held-out research quality, training data, or broad model capability.'}

def evaluate(responses,source_identity):
    expected={c['id']:c for c in cases()}
    if not isinstance(responses,dict) or set(responses)!=set(expected):raise Invalid('Return one complete response per fixed case')
    if not isinstance(source_identity,str) or not re.fullmatch('[0-9a-f]{64}',source_identity):raise Invalid('Exact model or run content hash required')
    results=[{'id':key,'passed':bool(score(case,responses[key]))} for key,case in expected.items()]
    return {'suite':suite_identity(),'source_identity':source_identity,'results':results,
            'accuracy':sum(r['passed'] for r in results)/len(results),'promoted':False,
            'interpretation':'format-sensitive public smoke test, not general model quality'}
