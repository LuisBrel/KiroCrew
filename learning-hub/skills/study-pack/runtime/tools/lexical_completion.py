"""Typed lexical supplements: metadata support is not whole-course verification.

Dictionary transcriptions, grammatical inferences and authored construction
analyses have separate provenance. This module never browses, guesses a paradigm
from spelling, or turns an unresolved value into a negative property.
"""
from __future__ import annotations
import hashlib
import json
import re

VERSION='lexical-completion-v1'
FIELDS={'article','gender','plural','number_scope','comparative','superlative','comparison_scope',
 'present_3sg','preterite_3sg','partizip_ii','auxiliary','inflection_class','verb_role','separability','reflexivity','government'}
TYPES={'dictionary-transcription','author-construction-analysis','grammar-inference','scoped-reference-review'}


def record_basis(item):
    return {'term':item.get('term',item.get('lemma','')),'meaning':item.get('meaning',''),
            'pos':item.get('pos',item.get('part_of_speech')),'example':item.get('example',item.get('example_sentence',''))}


def binding(item,supplement):
    body={k:v for k,v in supplement.items() if k!='binding_sha256'}
    return hashlib.sha256(json.dumps([record_basis(item),body],sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def errors(item):
    supplement=item.get('lexical_completion')
    if supplement is None:return []
    found=[]
    if not isinstance(supplement,dict) or supplement.get('version')!=VERSION:return ['Unsupported lexical supplement']
    if supplement.get('binding_sha256')!=binding(item,supplement):found.append('Lexical supplement is stale for this entry or example')
    records=supplement.get('fields')
    if not isinstance(records,dict) or not records:return found+['Missing supplement fields']
    for key,record in records.items():
        if key not in FIELDS or not isinstance(record,dict):found.append('Unknown lexical property');continue
        value=record.get('value');kind=record.get('basis_type')
        if not isinstance(value,str) or not value.strip() or len(value)>700:found.append('Invalid lexical property value')
        if kind not in TYPES or not record.get('basis'):found.append('Lexical value lacks a declared basis')
        if value and re.search(r'not supplied|review needed|unknown|^pending$|^none$',value,re.I):found.append('Unresolved value cannot count as completed metadata')
        if kind=='dictionary-transcription':
            if not record.get('source') or not record.get('source_sha256'):found.append('Dictionary transcription needs an identified source')
            elif not re.fullmatch('[a-f0-9]{64}',record['source_sha256']):found.append('Invalid source hash')
        if record.get('independently_verified') is not None:found.append('Do not self-promote a supplement into independent factual verification')
    return found


def make(item,fields):
    result={'version':VERSION,'fields':fields,'review_boundary':'Required properties supplied for the declared use; source transcription and author analysis remain distinct. No whole-course factual certification.'}
    result['binding_sha256']=binding(item,result)
    candidate={**item,'lexical_completion':result}
    issues=errors(candidate)
    if issues:raise ValueError(issues)
    return result
