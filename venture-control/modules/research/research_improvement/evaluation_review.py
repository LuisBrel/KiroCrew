#!/usr/bin/env python3
"""Offline evaluation checks adapted into the existing Research component.

Provenance: Neural Rule Packing Lab sequential_governance/evaluation_robustness
at b5092b978c66ab209409a730bb5c3e2bd77a4ca7; AirMLX measurement/protocol contracts
at 1045ae2296a47708cf09fde9f9816a6172ffe6a2. No runtime/approval store is copied.
Changes add strict input checks, complete paired designs and explicit scope limits.
Statistics are evidence review, NOT native approval or lifetime-error enforcement.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import statistics

MAX_ROWS=10_000
HEX=re.compile(r'[0-9a-f]{64}\Z')
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z')

class Invalid(ValueError):pass


def number(value,low=0.0,high=1.0):
    if type(value) not in (int,float):raise Invalid('Expected numeric value, not a flag or string')
    if not math.isfinite(value) or not low<=value<=high:raise Invalid('Value outside finite metric limits')
    return float(value)


def integer(value,low=0,high=1_000_000):
    if type(value) is not int or not low<=value<=high:raise Invalid('Expected a bounded integer')
    return value


def identity(value):
    if not isinstance(value,str) or not NAME.fullmatch(value):raise Invalid('Invalid bounded identity')
    return value


def alpha_for_generation(generation,total_alpha=0.05):
    integer(generation);alpha=number(total_alpha,1e-12,1-1e-12)
    return alpha*6/(math.pi**2*(generation+1)**2)


def sequential_review(p_values,generation,total_alpha=0.05):
    """Holm thresholds within a prespecified summable generation-alpha schedule.

    User-supplied p-values must already be valid for their actual statistical tests.
    The caller must prevent generation reuse and hidden repeated-test exposure.
    This pure function does not claim to enforce either requirement or promote models.
    """
    if not isinstance(p_values,dict) or not 1<=len(p_values)<=1000:raise Invalid('Expected bounded named test results')
    alpha=alpha_for_generation(generation,total_alpha)
    ordered=sorted(((identity(k),number(v)) for k,v in p_values.items()),key=lambda x:(x[1],x[0]))
    rejected=[];thresholds=[]
    for i,(name,p) in enumerate(ordered):
        threshold=alpha/(len(ordered)-i);thresholds.append({'test':name,'threshold':threshold})
        if p>threshold:break
        rejected.append(name)
    return {'schema':'venture.sequential-review.v1','generation':generation,'generation_alpha':alpha,
            'rejected_null_hypotheses':rejected,'thresholds':thresholds,
            'generation_reuse_prevented':False,'p_value_validity_verified':False,
            'promotion_authorized':False,
            'conditions':['Prespecify tests and valid p-value computation.',
                          'Retain generation and protected-suite exposure outside the candidate.',
                          'A statistical rejection is not a safety, capability or release approval.']}


def order_review(rows):
    """Require every declared seed/order pair once; prevent unbalanced cherry-picking."""
    if not isinstance(rows,list) or not 2<=len(rows)<=MAX_ROWS:raise Invalid('Expected a bounded complete seed/order design')
    systems=set();seeds=set();orders=set();pairs=set();values=[];groups={}
    for r in rows:
        if not isinstance(r,dict) or set(r)!={'system','seed','order','score'}:raise Invalid('Invalid robustness row')
        systems.add(identity(r['system']));seed=integer(r['seed']);order=identity(r['order']);score=number(r['score'])
        pair=(seed,order)
        if pair in pairs:raise Invalid('Duplicate seed/order result')
        pairs.add(pair);seeds.add(seed);orders.add(order);values.append(score);groups.setdefault(order,[]).append(score)
    if len(systems)!=1 or pairs!={(s,o) for s in seeds for o in orders}:raise Invalid('Unmatched or incomplete seed/order design')
    means={key:statistics.fmean(value) for key,value in sorted(groups.items())}
    return {'schema':'venture.order-review.v1','system':next(iter(systems)),'runs':len(rows),
            'seed_count':len(seeds),'order_count':len(orders),'mean':statistics.fmean(values),
            'population_sd_descriptive':statistics.pstdev(values),'order_means':means,
            'worst_order_gap':max(means.values())-min(means.values()),
            'promotion_authorized':False,'uncertainty':'Descriptive complete-design summary, not a confidence interval.'}


MATCH_FIELDS={'model_sha256','tokenizer_sha256','prompt_sha256','hardware_sha256','runtime_sha256','parameters_sha256'}


def paired_timing(rows):
    """Review exact-output, uninstrumented baseline/candidate timing pairs.

    Adaptation of AirMLX's exact-compute measurement constraints, not an inference
    server. Device identity/hash declarations do not authenticate the originating run.
    """
    if not isinstance(rows,list) or not 2<=len(rows)<=1000:raise Invalid('At least two bounded timing pairs required')
    seen=set();ratios=[];base=[];candidate=[];contexts=set()
    for row in rows:
        if set(row)!={'pair_id','baseline','candidate'}:raise Invalid('Invalid timing row')
        pair=identity(row['pair_id'])
        if pair in seen:raise Invalid('Duplicate timing pair')
        seen.add(pair)
        a,b=row['baseline'],row['candidate']
        for arm in (a,b):
            if not isinstance(arm,dict) or set(arm)!=MATCH_FIELDS|{'elapsed_seconds','tokens_sha256','output_tokens','instrumented'}:
                raise Invalid('Incomplete timing/provenance row')
            if arm['instrumented'] is not False:raise Invalid('Tracing/instrumentation timings cannot support this speed comparison')
            for key in MATCH_FIELDS|{'tokens_sha256'}:
                if not isinstance(arm[key],str) or not HEX.fullmatch(arm[key]):raise Invalid('Exact context/token digest required')
            number(arm['elapsed_seconds'],1e-9,86400);integer(arm['output_tokens'],1,1_000_000)
        if any(a[k]!=b[k] for k in MATCH_FIELDS|{'tokens_sha256','output_tokens'}):
            raise Invalid('Different model/context/output is not an exact-compute comparison')
        contexts.add(tuple(a[k] for k in sorted(MATCH_FIELDS)))
        base.append(a['elapsed_seconds']);candidate.append(b['elapsed_seconds']);ratios.append(a['elapsed_seconds']/b['elapsed_seconds'])
    if len(contexts)!=1:raise Invalid('Do not pool unrelated benchmark contexts')
    return {'schema':'venture.paired-timing-review.v1','pairs':len(rows),
            'geometric_mean_speed_ratio':math.exp(statistics.fmean(math.log(x) for x in ratios)),
            'aggregate_time_ratio':sum(base)/sum(candidate),'baseline_seconds':sum(base),'candidate_seconds':sum(candidate),
            'promotion_authorized':False,'hardware_result_authenticated':False,
            'limits':['Input declarations are not trusted native execution receipts.',
                      'Matched outputs and timing pairs do not establish general model quality.',
                      'Noise analysis, independently repeated trials and target hardware qualification remain required.']}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('kind',choices=('order','timing','sequential'))
    p.add_argument('--input',type=Path,required=True);a=p.parse_args(argv)
    path=a.input.expanduser().absolute()
    if path.resolve()!=path or not path.is_file() or path.stat().st_size>2*1024*1024:raise Invalid('Invalid bounded local input')
    raw=path.read_bytes()
    if len(raw)>2*1024*1024:raise Invalid('Input grew beyond bound')
    value=json.loads(raw)
    result=order_review(value) if a.kind=='order' else paired_timing(value) if a.kind=='timing' else sequential_review(**value)
    result['input_sha256']=hashlib.sha256(raw).hexdigest();print(json.dumps(result,indent=2,allow_nan=False));return 0

if __name__=='__main__':raise SystemExit(main())
