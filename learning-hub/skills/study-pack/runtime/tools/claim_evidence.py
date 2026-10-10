"""Auditable claim support, not a truth detector or an automatic fact checker.

No network requests or code from a course are executed. A recorded reviewer
judgement is distinguished from mechanically verified passage/file integrity.
"""
from __future__ import annotations
from datetime import date
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

VERSION = 'claim-evidence-v1'
# Deliberately conservative inventory: teaching, exercises, examples and visual
# explanations, not decorative identifiers or repeated rendering projections.
TEXT_FIELDS = {'answer_explanation','answer_example','common_mistake','summary','explanation','deep_dive','intuition','why_it_matters',
 'connections','recognition','method_selection','considerations','key_points',
 'definition','meaning','translation','de','en','question','answer','problem',
 'hint','work','working','reason','caption','alt_text','code','expected_stdout',
 'expression','assumptions','limitations','misconception','correction','traps',
 'pronunciation','patterns','introduction','transfer','overview','result_summary',
 'verification','exam_notes','objectives','cando','how_to_use','voice_activity',
 'tutor_prompt','principal_parts','plural','gender','government','forms','rows','note','portfolio','final','formative','unit_gate','mastery_rule','signals','where_marks_are','task_types','checklist','question_styles','present_3sg','preterite_3sg','partizip_ii','auxiliary','inflection_class','verb_role','separability','reflexivity','number_scope','comparison_scope','comparative','superlative','article','genitive_singular','sense_note','execution_scope','test_contract'}
SKIP = {'meta','grounding','reading_views','source_refs','generated_from',
        'teaching_note_provenance','generated_scaffold_replacements','dictionary_evidence','lexical_review','record_basis','lexical_completion'}
KINDS = {'fact','inference','example'}
STATES = {'supported','inferred','illustrative','unverified','disputed'}
AUTHORITIES = {'official-documentation','official-assessment','standard',
 'government','primary-research','reviewed-secondary','supplied-course','learner-note'}
LIMIT = 256 * 1024


def stable_hash(value) -> str:
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,
        separators=(',',':'),allow_nan=False).encode()).hexdigest()


def content_hash(package: dict) -> str:
    return stable_hash({k:v for k,v in package.items() if k != 'grounding'})


def _escape(value) -> str:
    return str(value).replace('~','~0').replace('/','~1')


def field_inventory(package: dict) -> dict[str, str]:
    fields = {}
    def walk(value, path='', parent=''):
        if isinstance(value,dict):
            for key,item in value.items():
                if key=='lexical_completion' and isinstance(item,dict):
                    for field,record in item.get('fields',{}).items():
                        if isinstance(record,dict) and isinstance(record.get('value'),str):
                            fields[path+'/lexical_completion/fields/'+_escape(field)+'/value']=record['value']
                elif key not in SKIP: walk(item,path+'/'+_escape(key),key)
        elif isinstance(value,list):
            for i,item in enumerate(value): walk(item,path+'/'+str(i),parent)
        elif isinstance(value,str) and value.strip() and parent in TEXT_FIELDS:
            fields[path] = value
    walk(package)
    return fields


def resolve(package: dict, pointer: str):
    if not isinstance(pointer,str) or not pointer.startswith('/'):
        raise ValueError('Target must be an absolute JSON pointer')
    value = package
    for part in pointer.split('/')[1:]:
        if re.search(r'~(?![01])',part): raise ValueError('Invalid JSON pointer escape')
        part=part.replace('~1','/').replace('~0','~')
        if isinstance(value,list):
            if not re.fullmatch(r'0|[1-9][0-9]*',part): raise ValueError('Invalid list index')
            value=value[int(part)]
        elif isinstance(value,dict): value=value[part]
        else: raise ValueError('Pointer descends into a scalar')
    return value


def review_binding(claim: dict, sources: list[dict]) -> str:
    cited={item['source_id'] for item in claim.get('support',[])}
    return stable_hash({'claim':{k:v for k,v in claim.items() if k != 'review'},
        'sources':sorted((s for s in sources if s.get('id') in cited),key=lambda s:s['id'])})


def load_snapshot(source: dict, root: Path) -> str:
    relative=source['snapshot']['path']
    if not isinstance(relative,str) or not relative or '\\' in relative or ':' in relative:
        raise ValueError('Snapshot needs a confined relative path')
    path=Path(relative)
    if path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0]!='evidence' or path.suffix not in {'.txt','.md'}:
        raise ValueError('Snapshot must be UTF-8 text inside evidence/')
    root=Path(root).resolve(); target=(root/path).resolve()
    try: target.relative_to(root)
    except ValueError: raise ValueError('Snapshot symlink escapes source root') from None
    if not target.is_file() or target.stat().st_size>LIMIT: raise ValueError('Snapshot absent or over size limit')
    raw=target.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=source['snapshot']['sha256']:
        raise ValueError('Snapshot checksum differs from recorded evidence')
    text=raw.decode('utf-8')
    if not text.strip(): raise ValueError('Empty snapshot is not evidence')
    return text


def _schema_errors(ledger):
    from jsonschema import Draft202012Validator
    path=Path(__file__).parent/'schemas/claim_evidence.schema.json'
    schema=json.loads(path.read_text())
    return ['Grounding '+('/'.join(map(str,e.absolute_path)) or 'root')+': '+e.message
            for e in Draft202012Validator(schema).iter_errors(ledger)]


def audit(package: dict, *, root: Path | None = None, as_of: date | None = None) -> dict:
    as_of=as_of or date.today()
    fields=field_inventory(package)
    try:
        if not isinstance(package,dict): raise ValueError('Course content must be an object')
        fingerprint=content_hash(package)
    except (TypeError,ValueError) as exc:
        return {'version':VERSION,'valid':False,'status':'invalid','publication_ready':False,
            'errors':['Noncanonical course content: '+str(exc)],'warnings':[],
            'coverage':{'fields_total':len(fields),'fields_reviewed':0,'unreviewed_fields':len(fields)}}
    result={'version':VERSION,'content_sha256':fingerprint,'valid':True,
      'status':'unassessed','publication_ready':False,'errors':[],'warnings':[],
      'coverage':{'fields_total':len(fields),'fields_reviewed':0,'unreviewed_fields':len(fields)},
      'claims':[],'sources':[],'unresolved_conflicts':[],
      'meaning':'Pass verifies declared evidence integrity and review records, not universal truth or the absence of hallucinations.'}
    errors=result['errors']; warnings=result['warnings']; ledger=package.get('grounding')
    if ledger is None:
        if package.get('meta',{}).get('grounding_required'):
            errors.append('This course requires an explicit claim-evidence ledger.')
            result.update(valid=False,status='invalid')
        warnings.append('No claim-level evidence audit: source references alone do not verify the guide.')
        return result
    errors.extend(_schema_errors(ledger))
    if errors: result.update(valid=False,status='invalid'); return result
    if ledger['content_sha256']!=result['content_sha256']:
        errors.append('Grounding ledger is stale: the course content changed.')
    policy=ledger['policy']; result['policy']=policy['mode']
    if policy['mode']=='verified_expansion' and not policy.get('authorization','').strip():
        errors.append('Outside research requires an explicit learner authorization record.')
    sources={}; snapshots={}; all_files_checked=root is not None
    for source in ledger['sources']:
        sid=source['id']
        if sid in sources: errors.append('Duplicate evidence source: '+sid)
        sources[sid]=source
        if source['origin']=='web':
            if policy['mode']=='source_only': errors.append('Source-only mode cannot import web research: '+sid)
            try:
                url=urlsplit(source.get('url',''))
                if url.scheme!='https' or not url.hostname or url.username or url.password:
                    raise ValueError('Malformed URL')
            except ValueError:
                errors.append('Web evidence needs a credential-free HTTPS source URL: '+sid)
        try:
            captured=date.fromisoformat(source['accessed_on'])
            if captured>as_of: errors.append('Evidence access date is in the future: '+sid)
        except ValueError: errors.append('Invalid evidence access date: '+sid)
        if root is not None:
            try: snapshots[sid]=load_snapshot(source,root)
            except (ValueError,OSError,UnicodeError) as exc: errors.append(sid+': '+str(exc))
        result['sources'].append({'id':sid,'snapshot_checked':sid in snapshots})
    if root is None: warnings.append('Metadata-only check: source snapshots have not been inspected.')
    claims={}; unresolved=[]; seen_claims=set()
    for claim in ledger['claims']:
        cid=claim['id']; claims[cid]=claim
        if cid in seen_claims: errors.append('Duplicate claim ID: '+cid)
        seen_claims.add(cid)
        target=claim['target']; pointer=target['pointer']
        try:
            current=resolve(package,pointer)
            if isinstance(current,str) and stable_hash(current)!=target['field_sha256']:
                errors.append('Claim context changed since review: '+cid)
            if pointer not in fields or not isinstance(current,str) or target['text'] not in current:
                errors.append('Claim target is absent or outside the teaching inventory: '+cid)
        except (ValueError,KeyError,IndexError): errors.append('Invalid claim target: '+cid)
        context_pointers=set()
        for context in target.get('context',[]):
            location=context['pointer']
            if location=='/grounding' or location.startswith('/grounding/') or location in context_pointers:
                errors.append('Invalid or duplicate review context: '+cid)
                continue
            context_pointers.add(location)
            try:
                if stable_hash(resolve(package,location))!=context['sha256']:
                    errors.append('Related question, table or example changed since review: '+cid)
            except (ValueError,KeyError,IndexError): errors.append('Missing related review context: '+cid)
        status=claim['status']; kind=claim['kind']
        if status in {'unverified','disputed'}: unresolved.append(cid)
        if status=='supported' and kind!='fact': errors.append('Only factual claims can be source-supported: '+cid)
        if status=='inferred' and kind!='inference': errors.append('Inference status requires inference kind: '+cid)
        if status=='illustrative' and kind!='example': errors.append('Only authored examples may be illustrative: '+cid)
        if claim['origin']=='web' and policy['mode']=='source_only': errors.append('Outside claim in source-only mode: '+cid)
        if kind=='inference' and (not claim.get('reasoning') or not claim.get('assumptions')):
            errors.append('An inference needs reasoning and assumptions: '+cid)
        if status=='illustrative' and not claim.get('limitations'): errors.append('An example needs an explicit scope limitation: '+cid)
        if status in {'supported','inferred'}:
            if not claim['support']: errors.append('Supported claims require actual passages, not model memory: '+cid)
        if status in {'supported','inferred'} or claim.get('review'):
            review=claim.get('review',{})
            if not all(review.get(k) for k in ('reviewer','reviewed_on','rationale','binding_sha256')):
                errors.append('Missing support-review record: '+cid)
            elif review['binding_sha256']!=review_binding(claim,ledger['sources']):
                errors.append('Support review is stale or bound to different text/evidence: '+cid)
            try:
                reviewed=date.fromisoformat(review.get('reviewed_on',''))
                if reviewed>as_of: errors.append('Review date is in the future: '+cid)
            except ValueError: errors.append('Invalid support review date: '+cid)
        if claim['time_scope']=='current':
            try:
                expires=date.fromisoformat(claim.get('valid_through',''))
                if expires<as_of: unresolved.append(cid); warnings.append('Current claim needs fresh research: '+cid)
            except ValueError: errors.append('Current claims need a valid freshness deadline: '+cid)
        if claim['time_scope']=='versioned' and not claim.get('version_scope'):
            errors.append('Version-dependent claim needs a stated edition/version: '+cid)
        for support in claim['support']:
            sid=support['source_id']; source=sources.get(sid)
            if source is None: errors.append('Unknown evidence source '+sid+' for '+cid); continue
            if status in {'supported','inferred'} and source['capture_kind']=='search_result':
                errors.append('A search-result snippet is discovery, not inspected source support: '+cid)
            start,end=support['start_line'],support['end_line']
            if end<start: errors.append('Reversed evidence locator: '+cid)
            if sid in snapshots:
                lines=snapshots[sid].splitlines()
                if end>len(lines): errors.append('Source line locator does not exist: '+cid)
                else:
                    passage='\n'.join(lines[start-1:end])
                    if support['excerpt'] not in passage:
                        errors.append('Cited excerpt is not in the retained passage: '+cid)
        result['claims'].append({'id':cid,'status':status,'origin':claim['origin'],
            'target':pointer,'passages_checked':bool(claim['support']) and all(x['source_id'] in snapshots for x in claim['support'])})
    reviewed_fields={}
    for review in ledger['field_reviews']:
        pointer=review['pointer']; current=fields.get(pointer)
        if pointer in reviewed_fields: errors.append('Duplicate field review: '+pointer)
        reviewed_fields[pointer]=review
        if current is None or stable_hash(current)!=review['text_sha256']:
            errors.append('Field review is stale or outside the teaching inventory: '+pointer)
        mapped=[]
        for cid in review['claim_ids']:
            claim=claims.get(cid)
            if claim is None or claim['target']['pointer']!=pointer:
                errors.append('Field review refers to a different/missing claim: '+cid)
            else: mapped.append(claim)
        if review['classification']=='instruction_or_example' and any(c['kind']!='example' for c in mapped):
            errors.append('Factual claims cannot be exempted as nonfactual instructions: '+pointer)
        if review['classification']=='claims_mapped' and not mapped:
            errors.append('Factual field review cannot have an empty claim map: '+pointer)
        if review['claims_sha256']!=stable_hash(sorted(mapped,key=lambda c:c['id'])):
            errors.append('Field review claim map changed: '+pointer)
        try:
            if date.fromisoformat(review['reviewed_on'])>as_of:
                errors.append('Field review date is in the future: '+pointer)
        except ValueError: errors.append('Invalid field-review date: '+pointer)
    for conflict in ledger['conflicts']:
        if any(cid not in claims for cid in conflict['claim_ids']):
            errors.append('Conflict references a missing claim: '+conflict['id'])
        if any(sid not in sources for sid in conflict['source_ids']):
            errors.append('Conflict references missing evidence: '+conflict['id'])
        if conflict['disposition']=='unresolved': result['unresolved_conflicts'].append(conflict['id'])
        if not conflict['source_statement'] or not conflict['alternative_statement']:
            errors.append('Preserve both statements in a conflict: '+conflict['id'])
        if conflict['disposition']=='correction_proposed' and policy['mode']=='source_only':
            errors.append('Source-only mode cannot substitute an external correction: '+conflict['id'])
    reviewed_count=len(set(fields)&set(reviewed_fields))
    missing=sorted(set(fields)-set(reviewed_fields))
    result['coverage'].update(fields_reviewed=reviewed_count,unreviewed_fields=len(missing),
        sample_unreviewed_targets=missing[:30],coverage_definition='Reviewed text fields, not a measured recall of every factual claim.')
    result['unresolved_claims']=sorted(set(unresolved))
    result['counts']={'declared_claims':len(claims),'support_reviews':sum(c['status']=='supported' for c in claims.values()),
        'inferences':sum(c['kind']=='inference' for c in claims.values()),'examples':sum(c['kind']=='example' for c in claims.values())}
    if ledger['coverage_claim']=='complete' and (missing or unresolved or result['unresolved_conflicts']):
        errors.append('Complete evidence coverage is claimed but fields or claims remain unresolved.')
    result['valid']=not errors
    result['publication_ready']=(not errors and all_files_checked and len(snapshots)==len(sources)
        and bool(fields) and not missing and not unresolved and not result['unresolved_conflicts']
        and ledger['coverage_claim']=='complete')
    result['status']='invalid' if errors else ('reviewed_scope' if result['publication_ready'] else 'partial_review')
    if missing: warnings.append(f'{len(missing)} teaching fields have no complete recorded claim review.')
    return result


def new_ledger(package: dict, *, mode='source_only', authorization='') -> dict:
    return {'version':VERSION,'content_sha256':content_hash(package),
        'policy':{'mode':mode,'authorization':authorization},'coverage_claim':'partial',
        'sources':[],'claims':[],'field_reviews':[],'conflicts':[]}


def make_field_review(package: dict, pointer: str, claim_ids: list[str], *,
                      reviewer: str, reviewed_on: str, rationale: str,
                      classification='claims_mapped') -> dict:
    # Explicit helper for a reviewer; never called automatically for all fields.
    claims=package['grounding']['claims']
    selected=sorted((c for c in claims if c['id'] in claim_ids),key=lambda c:c['id'])
    return {'pointer':pointer,'text_sha256':stable_hash(resolve(package,pointer)),
        'claim_ids':claim_ids,'claims_sha256':stable_hash(selected),
        'classification':classification,'reviewer':reviewer,'reviewed_on':reviewed_on,'rationale':rationale}


def research_queue(package: dict, report: dict) -> dict:
    """Requests to the author/research host; no queries are sent anywhere here."""
    pending=[]
    for claim in package.get('grounding',{}).get('claims',[]):
        if claim['status'] in {'unverified','disputed'} or claim['id'] in report.get('unresolved_claims',[]):
            pending.append({'claim_id':claim['id'],'target':claim['target']['pointer'],
                'reason':'Find supporting and contrary evidence; inspect scope and dates.',
                'challenge':claim['challenge'],'query_text':'AUTHOR TO CHOOSE NON-SENSITIVE SEARCH TERMS'})
    from tools.review_priorities import priority_targets
    return {'items':pending,'priority_review':priority_targets(package,report=report),
        'unreviewed_fields':report['coverage']['unreviewed_fields'],
        'network_performed':False,'privacy_rule':'Do not send private passages, names or whole source files in web queries without authorization.'}


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('contract',type=Path);parser.add_argument('--report',type=Path)
    parser.add_argument('--require-reviewed',action='store_true')
    args=parser.parse_args(); data=json.loads(args.contract.read_text(encoding='utf-8'))
    result=audit(data,root=args.contract.parent)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    raise SystemExit(0 if result['valid'] and (not args.require_reviewed or result['publication_ready']) else 1)
