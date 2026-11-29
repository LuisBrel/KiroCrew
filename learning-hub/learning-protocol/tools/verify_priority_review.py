"""Recheck fixed reviewed teaching examples against exact bound course content.

No eval/exec, downloaded code, learner code, web access, or model invocation.
A passing result is scoped to the retained inputs and conventions, not a whole
course, deployment, source authority or empirical model-performance claim.
"""
from __future__ import annotations
import argparse
import copy
from fractions import Fraction as F
import hashlib
import itertools
import json
import math
from pathlib import Path
import statistics
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.claim_evidence import resolve, stable_hash

REVIEW_ROOT = Path('knowledge/priority-review-20260906')
SOURCE_EDITION = REVIEW_ROOT / 'source-edition-review-20261129.json'


def load_review_cases(root: Path = ROOT):
    cases = json.loads((root / REVIEW_ROOT / 'numerical-review.json').read_text())['cases']
    edition_path = root / SOURCE_EDITION
    if not edition_path.is_file():
        return cases
    edition = json.loads(edition_path.read_text())
    contexts = {(case['id'], entry['pointer']): entry for case in cases for entry in case['context']}
    for case in edition['cases']:
        for entry in case['context']:
            historical = contexts.get((case['id'], entry['pointer']))
            if historical is None or historical['sha256'] != entry['original_sha256'] or 'source_edition' in historical:
                raise ValueError('Source-edition review does not reference a unique historical binding: ' + case['id'])
            historical['source_edition'] = {**entry, 'reviewed_on': edition['reviewed_on']}
    return cases


def _historical_context(current, projection):
    """Recover only the signed core from the explicitly reviewed CV edition."""
    retained = copy.deepcopy(current)
    if not isinstance(retained, dict):
        raise ValueError('Reviewed context is not an object')
    if projection == 'worked-example':
        for field in ('exam_phrasing', 'exam_plan', 'exam_tip'):
            retained.pop(field, None)
        retained['difficulty'] = retained['difficulty'].lower()
    elif projection == 'formula':
        for field in ('exam_clues', 'real_world_example', 'when_to_use', 'when_not_to_use'):
            retained.pop(field, None)
        for symbol in retained['symbols']:
            symbol.pop('spoken', None)
    else:
        raise ValueError('Unknown source-edition projection')
    return retained


def reference(identifier):
    """Maintained finite oracle corpus. Each case was inspected before inclusion."""
    import numpy as np
    if identifier=='CV-OPTICAL-POWER':return float(1/F(50,1000))
    if identifier=='CV-PROJECTION':return float(-F(50,1000)*100)
    if identifier=='CV-APERTURE':return [float(F(50,4)),float((F(50,8)/F(50,4))**2)]
    if identifier=='CV-IMAGE-STORAGE':
        pixels=640*480;samples=pixels*3;return [pixels,samples,samples*8//8]
    if identifier=='CV-FILTER-PATCH':
        patch=[2,2,2,2,6,2,2,2,2]
        kernels=[[F(1,9)]*9,[F(v,16) for v in [1,2,1,2,4,2,1,2,1]],[0,-1,0,-1,5,-1,0,-1,0]]
        return [float(sum(a*b for a,b in zip(patch,k))) for k in kernels]
    if identifier=='CV-DFT-DC':
        import cmath
        values=[2,2,2,2]
        direct=sum(v*cmath.exp(-2j*math.pi*0*n/len(values)) for n,v in enumerate(values))
        assert abs(direct.imag)<1e-12
        assert abs(direct-np.fft.fft(values)[0])<1e-12
        return [direct.real,direct.real/len(values)]
    if identifier=='CV-MEDIAN-MODE':
        data=[0]+[10]*7+[255];return [statistics.mean(data),statistics.median(data),statistics.mode(data)]
    if identifier=='CV-HESSIAN':
        h=np.array([[3.,1.],[1.,2.]]);return [float(np.linalg.det(h)),float(np.trace(h))]
    if identifier=='CV-DERIVATIVES':return [8-5,(8-5)-(5-2)]
    if identifier=='CV-GRADIENT':return math.dist((0,0),(3,4))
    if identifier=='CV-HOUGH':return [3*math.cos(0)+y*math.sin(0) for y in [-20,0,7]]
    if identifier=='CV-HARRIS':
        matrix=np.diag([4.,3.]);return [float(np.linalg.det(matrix)-.04*np.trace(matrix)**2),float(np.linalg.eigvalsh(matrix).min())]
    if identifier=='CV-MORPHOLOGY':
        fg={(2,2)};offsets=set(itertools.product((-1,0,1),repeat=2))
        dilation={(r+dr,c+dc) for r,c in fg for dr,dc in offsets}
        erosion={(r,c) for r,c in itertools.product(range(5),repeat=2) if all((r+dr,c+dc) in fg for dr,dc in offsets)}
        return [len(dilation),len(erosion)]
    if identifier=='CV-NEURON':
        z=sum(x*w for x,w in zip([2,-1],[.5,1]))+1;a=max(0,z);return [z,a,(a-3)**2]
    if identifier=='CV-POOLING':
        data=[1,0,4,6];return [max(data),min(data),statistics.mean(data),sum(data)]
    if identifier=='CV-CLASS-METRICS':
        tp=set(range(8));fp={8,9};fn=set(range(10,14));return [len(tp)/len(tp|fp),len(tp)/len(tp|fn)]
    if identifier=='CV-SEGMENT-IOU':
        prediction=set(range(6));truth=set(range(5))|{6,7,8};return len(prediction&truth)/len(prediction|truth)
    if identifier=='CV-DILATION':
        positions=list(range(0,3*2,2));return max(positions)-min(positions)+1
    if identifier=='CV-BOX-IOU':
        a=set(itertools.product(range(0,4),range(0,3)));b=set(itertools.product(range(2,6),range(1,4)))
        return len(a&b)/len(a|b)
    if identifier=='CV-VIDEO-RATE':
        frame=1920*1080*24//8;return [frame,frame*30]
    if identifier=='CV-FLOW':
        solution=np.linalg.solve([[2,0],[0,2]],[6,4]);return solution.tolist()
    if identifier=='CV-TRACK-PREDICT':return float(F(14)+(F(14)-F(10))/F(1,5)*F(1,5))
    if identifier=='CV-ASSOCIATION':
        costs=[[1,4],[3,2]];return [sum(costs[i][j] for i,j in enumerate(p)) for p in itertools.permutations(range(2))]
    if identifier=='CV-TEMPORAL-IOU':
        first=set(range(2,6));second=set(range(4,8));return len(first&second)/len(first|second)
    if identifier=='CV-THIN-LENS-IDENTITY':
        import sympy as sp
        f,u=sp.symbols('f u',positive=True)
        v=f*u/(u-f)
        return bool(sp.simplify(1/u+1/v-1/f)==0)
    if identifier=='CV-GAUSSIAN-NORMALIZATION':
        import sympy as sp
        x,y=sp.symbols('x y',real=True);sigma=sp.symbols('sigma',positive=True)
        g=lambda t:sp.exp(-t*t/(2*sigma*sigma))/(sp.sqrt(2*sp.pi)*sigma)
        integral=sp.integrate(g(x),(x,-sp.oo,sp.oo))
        product=sp.simplify(g(x)*g(y)-sp.exp(-(x*x+y*y)/(2*sigma*sigma))/(2*sp.pi*sigma*sigma))
        derivative=sp.simplify(sp.diff(g(x),x)+x*g(x)/(sigma*sigma))
        return [bool(integral==1),bool(product==0),bool(derivative==0)]
    if identifier=='PY-NESTED-COPY':
        original=[[1],[2]];alias=original;snapshot=original.copy();alias[0].append(9);alias.append([3])
        return [original,snapshot,alias is original,snapshot is original,snapshot[0] is original[0]]
    if identifier=='PY-NUMPY-VIEW':
        x=np.array([0,1,2,3]);view=x[1:3];picked=x[[1,2]];view[0]=99;picked[1]=88
        return [x.tolist(),view.tolist(),picked.tolist()]
    if identifier=='PY-NUMPY-BROADCAST':
        value=np.array([[1],[2]])+np.array([10,20,30])
        failed=False
        try:np.ones((2,2))+np.ones(3)
        except ValueError:failed=True
        # Include the empty-axis edge case; a naive 'largest size' rule is wrong.
        empty=(np.ones((0,1))+np.ones((1,3))).shape
        return [list(value.shape),value.tolist(),failed,list(empty)]
    if identifier=='PY-TRAIN-MEAN':
        train=[8,10,12];test=[100];mu=statistics.mean(train)
        return [mu,test[0]-mu,statistics.mean(train+test)]
    if identifier=='PY-DEFAULT-TIME':
        amount=2
        def get(value=amount):return value
        amount=9
        return [get(),get(4)]
    if identifier=='PY-ANNOTATIONS':
        def double(value:int)->int:return value*2
        return double('3')
    if identifier=='PY-ITERATOR':
        it=iter([1,4,9]);first=next(it);rest=list(it);again=list(it)
        return [first,rest,again,next(it,'exhausted')]
    if identifier=='PY-GRADIENT':
        x=np.array([1.,3.]);parameters=np.array([2.,-1.,2.]);target=4
        def loss(p):return (max(0,float(p[:2]@x+p[2]))-target)**2
        epsilon=1e-5;g=[]
        for i in range(3):
            plus=parameters.copy();minus=parameters.copy();plus[i]+=epsilon;minus[i]-=epsilon
            g.append((loss(plus)-loss(minus))/(2*epsilon))
        return [g,(parameters-.1*np.array(g)).tolist()]
    if identifier=='PY-CONV-SHAPE':
        def enumerate_starts(n,k,p,stride,dilation):
            span=(k-1)*dilation+1
            return len(range(0,n+2*p-span+1,stride))
        return [enumerate_starts(7,3,1,2,1),[enumerate_starts(n,3,0,2,1) for n in [7,9]]]
    raise ValueError('No reviewed oracle: '+identifier)


def equivalent(actual, expected):
    if isinstance(expected,bool):return isinstance(actual,bool) and actual==expected
    if isinstance(expected,str):return actual==expected
    if isinstance(expected,list):
        return isinstance(actual,(list,tuple)) and len(actual)==len(expected) and all(equivalent(a,b) for a,b in zip(actual,expected))
    if type(expected) in (int,float):
        return type(actual) in (int,float) and math.isclose(actual,expected,rel_tol=1e-7,abs_tol=1e-7)
    return False


def validate_binding(package, case):
    errors=[]
    for entry in case['context']:
        try:current=resolve(package,entry['pointer'])
        except (KeyError,IndexError,ValueError):errors.append('Missing reviewed target: '+entry['pointer']);continue
        edition = entry.get('source_edition')
        if edition is None:
            if stable_hash(current) != entry['sha256']:
                errors.append('Reviewed content changed: ' + entry['pointer'])
            continue
        if stable_hash(current) != edition['sha256']:
            errors.append('Reviewed source edition changed: ' + entry['pointer'])
        try:
            retained = _historical_context(current, edition['projection'])
            if stable_hash(retained) != entry['sha256']:
                errors.append('Historically reviewed question, answer or conditions changed: ' + entry['pointer'])
        except (KeyError, ValueError, TypeError, AttributeError):
            errors.append('Reviewed source edition cannot be compared to the historical context: ' + entry['pointer'])
    return errors


def verify(root:Path=ROOT):
    packages={};results=[]
    for case in load_review_cases(root):
        slug=case['course']
        if slug not in packages:packages[slug]=json.loads((root/'input'/slug/'study_package.json').read_text())
        errors=validate_binding(packages[slug],case)
        actual=None
        if not errors:
            actual=reference(case['id'])
            if not equivalent(actual,case['expected']):errors.append('Reference result differs from the reviewed expected result')
        edition_date = next((entry['source_edition']['reviewed_on'] for entry in case['context'] if 'source_edition' in entry), None)
        results.append({'id':case['id'],'course':slug,'passed':not errors,'actual':actual,'expected':case['expected'],
                        'source_edition_reviewed_on':edition_date,'errors':errors})
    journal=json.loads((root / REVIEW_ROOT / 'corrections.json').read_text())
    corrections=[]
    for record in journal['changes']:
        slug=record['course']
        if slug not in packages:packages[slug]=json.loads((root/'input'/slug/'study_package.json').read_text())
        try:match=stable_hash(resolve(packages[slug],record['pointer']))==record['after_sha256']
        except (KeyError,IndexError,ValueError):match=False
        superseded=False
        followup=root/'knowledge/completeness/content-review-journal-20260907.json'
        if not match and followup.is_file():
            chain=record['after_sha256']
            for batch in json.loads(followup.read_text()):
                if batch['course']!=slug:continue
                for change in batch['changes']:
                    if change['pointer']==record['pointer'] and stable_hash(change['before'])==chain:
                        chain=stable_hash(change['after'])
            try:superseded=chain!=record['after_sha256'] and stable_hash(resolve(packages[slug],record['pointer']))==chain
            except (KeyError,IndexError,ValueError):superseded=False
        corrections.append({'course':slug,'rule':record['rule'],'pointer':record['pointer'],'passed':match or superseded,'superseded_by_recorded_correction':superseded})
    return {'version':'priority-review-v1','passed':all(x['passed'] for x in results+corrections),
            'numerical_and_behavior_cases':results,'correction_bindings':corrections,
            'oracle_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Exact reviewed exercises and correction targets only; no source code from contracts is executed, no complete factual or pedagogical audit is implied.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.parse_args()
    result=verify();target=ROOT/'output/_checks/priority-content.json';target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'passed':result['passed'],'cases':len(result['numerical_and_behavior_cases']),
        'correction_bindings':len(result['correction_bindings']),
        'failures':[x for x in result['numerical_and_behavior_cases']+result['correction_bindings'] if not x['passed']]},indent=2))
    return 0 if result['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
