"""Sense-aware lexical requirements. Unknown is never converted to False.

Projection preserves authored values, hides unreviewed rule-generated morphology,
and distinguishes a filled field from dictionary review. No network or inference.
"""
from __future__ import annotations
from collections import Counter
import hashlib
import json
import re

VERSION = 'german-lexical-v1'
UNKNOWN = 'Not supplied — review needed'
NOUN_FIELDS = ('article', 'gender', 'plural', 'number_scope')
VERB_FIELDS = ('present_3sg', 'preterite_3sg', 'partizip_ii', 'auxiliary',
               'separability', 'reflexivity', 'inflection_class', 'verb_role', 'government')
ADJECTIVE_FIELDS = ('comparative', 'superlative', 'comparison_scope')


def word_class(value):
    p = str(value or '').strip().lower()
    if re.match(r'^(noun|substantiv|nomen)(?:$|[ (/-])', p): return 'noun'
    if p.startswith('verb') or p in {'modal verb', 'auxiliary verb'}: return 'verb'
    if 'adjective' in p: return 'adjective'
    if p == 'adverb': return 'adverb'
    if p.startswith('prepos'): return 'preposition'
    return p or 'unknown'


def binding(item, details):
    data = [item.get('term', item.get('lemma', '')), item.get('meaning', ''), details]
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _flag(value):
    if value is True or value == 'yes': return 'yes'
    if value is False or value == 'no': return 'no'
    return None


def dictionary_binding(item,forms,evidence):
    value=[item.get('term',item.get('lemma','')),item.get('meaning',''),forms,
           {k:v for k,v in evidence.items() if k!='binding_sha256'}]
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def project(item):
    """Adapt old and canonical records without inventing absent word properties."""
    if not isinstance(item, dict): raise ValueError('Vocabulary needs named fields')
    pos = word_class(item.get('pos', item.get('part_of_speech')))
    raw = item.get('forms') if isinstance(item.get('forms'), dict) else {}
    details = dict(item.get('lexical_details', {}))
    data, origins = {}, {}
    def put(key, value, origin='authored-unreviewed'):
        if value is not None and str(value).strip() and str(value).strip().lower() not in {'—', '--', '-', 'unknown', 'pending', 'not yet supplied/reviewed', 'none'}:
            data[key] = str(value).strip(); origins[key] = origin
    term = str(item.get('term', item.get('lemma', '')))
    inferred = item.get('morphology_provenance') in {'rule-derived-regular','withheld-rule-inference'}
    if pos == 'noun':
        article = item.get('gender') or item.get('article') or raw.get('article_or_gender')
        put('article', article)
        if article in {'der', 'die', 'das'}:
            put('gender', {'der':'masculine (maskulin)', 'die':'feminine (feminin)',
                           'das':'neuter (neutrum)'}[article], 'article-decoding')
        elif article:
            put('gender', 'Multiple forms or plural entry: see article and sense', 'scope-required')
        put('plural', item.get('plural') or raw.get('plural'))
        put('genitive_singular', item.get('genitive_singular'))
        if re.search(r'plural|pl\.', str(article), re.I):
            put('plural', term, 'authored-form-entry')
            put('number_scope', 'This entry presents a plural form; do not infer absence of a singular.', 'authored-form-entry')
        elif data.get('plural'):
            put('number_scope', 'Plural as supplied for this sense; verify variants and countability.', 'scope-required')
    elif pos == 'verb':
        parts = item.get('principal_parts') or raw.get('principal_parts')
        if parts and not inferred:
            split = re.split(r'\s+[–—-]\s+', str(parts))
            if len(split) == 3:
                for key, value in zip(VERB_FIELDS[:3], split): put(key, value)
            else: put('retained_forms_note', parts)
        put('auxiliary', item.get('auxiliary') or raw.get('perfect_auxiliary'))
        for key, legacy in [('separability', 'separable'), ('reflexivity', 'reflexive')]:
            value = item.get(legacy, raw.get(legacy))
            # Old canonical exports filled absent flags with False. It is not evidence.
            if raw and value is False: value = None
            put(key, _flag(value))
        if term.startswith('sich '): put('reflexivity', 'yes, in this presented construction', 'explicit-lemma')
        put('government', item.get('case') or item.get('government'))
        put('inflection_class', item.get('inflection_class'))
        put('verb_role', item.get('verb_role'))
    elif pos in {'adjective', 'adverb'}:
        for key in ADJECTIVE_FIELDS: put(key, item.get(key))
    elif pos == 'preposition': put('government', item.get('case') or item.get('government'))
    if isinstance(item.get('forms'), str): put('retained_forms_note', item['forms'])
    dictionary=item.get('dictionary_forms',{})
    for key,value in dictionary.items(): put(key,value,'primary-dictionary-transcription')
    for key, value in details.items(): put(key, value, 'curated-detail')
    from tools.lexical_completion import errors as completion_errors
    completion=item.get('lexical_completion') or {}
    completion_problems=completion_errors(item)
    if not completion_problems:
        for key,record in completion.get('fields',{}).items():
            if isinstance(record,dict):put(key,record.get('value'),record.get('basis_type','unassessed'))
    review = item.get('lexical_review', {})
    reviewed = []
    errors = completion_problems
    evidence=item.get('dictionary_evidence',{})
    if dictionary:
        if (not evidence.get('sources') or evidence.get('license')!='CC BY-SA 4.0'
            or evidence.get('binding_sha256')!=dictionary_binding(item,dictionary,evidence)):
            errors.append('Dictionary transcription has missing or changed provenance')
        for source in evidence.get('sources',[]):
            if (type(source.get('revision')) is not int or source['revision']<1
                or source.get('url')!='https://de.wiktionary.org/w/index.php?oldid='+str(source['revision'])
                or not re.fullmatch(r'[a-f0-9]{64}',source.get('raw_sha256',''))):
                errors.append('Invalid dictionary revision identity')
    if review:
        if review.get('binding_sha256') != binding(item, details):
            errors.append('Lexical review no longer matches this lemma, sense or detail')
        elif not review.get('sources') or not review.get('reviewed_on'):
            errors.append('Lexical review needs sources and a review date')
        else:
            reviewed = [key for key in review.get('fields', []) if key in details]
            for key in reviewed: origins[key] = 'review-recorded'
    required = NOUN_FIELDS if pos == 'noun' else VERB_FIELDS if pos == 'verb' else (
        ADJECTIVE_FIELDS if pos == 'adjective' else ('government',) if pos == 'preposition' else ())
    missing = [key for key in required if key not in data]
    return {'version': VERSION, 'term': term, 'pos': pos, 'values': data,
            'origins': origins, 'required': list(required), 'missing': missing,
            'reviewed_fields': reviewed, 'errors': errors,
            'withheld_inferred_forms': inferred and not all(k in data for k in VERB_FIELDS[:3]),
            'meaning': 'Metadata availability and reviewer records, not universal linguistic truth.'}


def entries(package):
    def walk(value, path=''):
        if isinstance(value, dict):
            for key, child in value.items():
                if key in {'vocabulary','vocabulary_core','vocab','lexicon','lexical_prerequisites'} and isinstance(child,list):
                    for i, item in enumerate(child): yield path+'/'+key+'/'+str(i), item
                elif key not in {'grounding','lexical_review'}: yield from walk(child,path+'/'+key)
        elif isinstance(value,list):
            for i, child in enumerate(value): yield from walk(child,path+'/'+str(i))
    yield from walk(package)


def audit(package):
    rows = []
    for pointer, item in entries(package):
        if not isinstance(item,dict):
            rows.append({'pointer':pointer,'term':'unnamed row','missing':['named word fields'],
                         'errors':['Legacy positional vocabulary row requires migration']})
            continue
        record=project(item); record['pointer']=pointer; rows.append(record)
    pending=[r for r in rows if r['missing'] or r.get('withheld_inferred_forms')]
    return {'version':VERSION, 'entries':len(rows),
            'by_part_of_speech':dict(Counter(r.get('pos','unknown') for r in rows)),
            'entries_with_missing_required_metadata':len(pending),
            'missing_fields':dict(Counter(k for r in rows for k in r['missing'])),
            'withheld_rule_inferences':sum(r.get('withheld_inferred_forms',False) for r in rows),
            'errors':[{'pointer':r['pointer'],'issues':r['errors']} for r in rows if r['errors']],
            'metadata_complete':not pending and not any(r['errors'] for r in rows),
            'pending':pending,
            'scope':'Occurrences include repeated reference-bank entries; not a count of distinct words or verified claims.'}


def render_table(doc, items, *, title=None, catalogue=None):
    from tools.german_catalogue import render_grouped
    return render_grouped(doc,items,catalogue=catalogue,title=title)


def is_german(meta):
    return meta.get('target_language') == 'de' or 'german' in str(meta.get('course_name','')).casefold() or 'deutsch' in str(meta.get('course_name','')).casefold()
