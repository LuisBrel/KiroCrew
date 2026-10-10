"""Complete, addressable second-review inventory; no model or network calls.

Every existing teaching field is assigned to one bounded review packet. Split
records retain their source location but require the full source for any final
context-dependent adjudication. Model
screening is not source certification, and a packet receipt cannot approve itself.
"""
from __future__ import annotations
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.claim_evidence import field_inventory,content_hash,stable_hash,resolve

VERSION='complete-review-inventory-v1'


def record_root(pointer):
    for pattern in (r'^/units/\d+/sections/\d+',r'^/units/\d+',
                    r'^/reference_sections/\d+/lexicon/\d+',
                    r'^/reference_sections/\d+/lessons/\d+',
                    r'^/lexical_prerequisites/\d+',r'^/glossary/\d+',
                    r'^/listening_studios/\d+',r'^/diagnostic/\d+'):
        match=re.match(pattern,pointer)
        if match:return match.group()
    return '/'+pointer.split('/')[1]


# Presentation metadata can itself carry teaching: include titles, table headers,
# diagram labels, numeric examples and decision flags absent from the old ledger.
def presentation_inventory(package):
    result=field_inventory(package)
    skip={'meta','grounding','source_manifest','source_refs','dictionary_evidence',
          'lexical_review','lexical_completion','record_basis','generated_from',
          'teaching_note_provenance','generated_scaffold_replacements','spelling_source'}
    identity={'id','version','schema_version','number','level','level_intro','level_id',
              'format','kind','content_profile','language','source_filename','binding_sha256',
              'code_sha256','source_sha256','file_sha256','reference_id','base_lexical_id',
              'review_of','morphology_provenance','source_id','origin','pointer'}
    def visit(value,path='',key=''):
        if isinstance(value,dict):
            for name,child in value.items():
                if name in skip or name.endswith('_sha256'):continue
                escaped=name.replace('~','~0').replace('/','~1')
                visit(child,path+'/'+escaped,name)
        elif isinstance(value,list):
            for i,child in enumerate(value):visit(child,path+'/'+str(i),key)
        elif key not in identity and value is not None:
            if isinstance(value,str) and value.strip():result[path]=value
            elif isinstance(value,(int,float,bool)):result[path]=json.dumps(value,allow_nan=False)
    visit(package)
    return result


def records(package,course):
    inventory=presentation_inventory(package);groups=defaultdict(list)
    for pointer,value in inventory.items():groups[record_root(pointer)].append((pointer,value))
    result=[]
    for number,(prefix,fields) in enumerate(groups.items(),1):
        original=resolve(package,prefix)
        context={key:original[key] for key in ('id','number','title','term','lemma','pos','part_of_speech','level','level_intro') if isinstance(original,dict) and key in original}
        body={'id':f'R{number:05d}','location':prefix,'context':context,
              'fields':[{'path':p[len(prefix):] or '/', 'text':text} for p,text in fields]}
        supports=[]
        for claim in package.get('grounding',{}).get('claims',[]):
            if claim['target']['pointer'] not in {p for p,_ in fields}:continue
            for evidence in claim.get('support',[]):
                source=next(s for s in package['grounding']['sources'] if s['id']==evidence['source_id'])
                supports.append({'source_id':source['id'],'url':source.get('url'),
                    'authority':source['authority'],'excerpt':evidence['excerpt'],
                    'scope':'Retained evidence; source support still requires substantive judgement.'})
        if supports:body['retained_evidence']=supports
        result.append(body)
    return result,inventory


def prepare(package,course,*,max_chars=38000):
    if type(max_chars) is not int or not 2048 <= max_chars <= 200000:
        raise ValueError('Review record budget must be an integer from 2048 to 200000 characters')
    if not isinstance(course,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',course):
        raise ValueError('Invalid course identity')
    items,fields=records(package,course);packets=[];pending=[]
    def emit():
        if pending:
            packets.append({'version':VERSION,'course':course,'content_sha256':content_hash(package),
                'packet_id':f'{course}-{len(packets)+1:04d}','records':list(pending)})
            pending.clear()
    for item in items:
        pieces=[];chunk=[]
        for field in item['fields']:
            if len(json.dumps(field,ensure_ascii=False))>max_chars:
                raise ValueError('Indivisible teaching field exceeds the review budget: '+item['location']+field['path'])
            candidate={**item,'fields':chunk+[field]}
            if chunk and len(json.dumps(candidate,ensure_ascii=False))>max_chars:
                pieces.append({**item,'fields':chunk});chunk=[]
            chunk.append(field)
        if chunk:pieces.append({**item,'fields':chunk})
        for part,piece in enumerate(pieces,1):
            if len(json.dumps(piece,ensure_ascii=False))>max_chars:
                raise ValueError('Complete field context/evidence exceeds the bounded record; review it separately: '+item['location'])
            if len(pieces)>1:piece['id']+='-P'+str(part)
            if pending and (len(pending)>=20 or len(json.dumps(pending+[piece],ensure_ascii=False))>max_chars):emit()
            pending.append(piece)
    emit()
    assigned={}
    for packet in packets:
        packet['request_sha256']=stable_hash(packet)
        for record in packet['records']:
            for field in record['fields']:
                pointer=record['location']+(field['path'] if field['path']!='/' else '')
                if pointer in assigned:raise ValueError('A review field was duplicated')
                assigned[pointer]={'packet_id':packet['packet_id'],'record_id':record['id'],
                                   'field_sha256':stable_hash(field['text'])}
    if set(assigned)!=set(fields):raise ValueError('Review inventory lost teaching fields')
    return packets,{'version':VERSION,'course':course,'content_sha256':content_hash(package),
        'fields':assigned,'packets':len(packets),'records':sum(len(p['records']) for p in packets),
        'meaning':'Assigned review coverage, not reviewed facts or proofreading completion.'}


def validate_response(packet,response):
    """Validate response provenance/locations, never accept its semantic conclusion."""
    errors=[]
    if not isinstance(packet,dict) or not isinstance(packet.get('records'),list):
        return ['Malformed review packet']
    try:
        if not packet['records'] or len(packet['records'])>20:return ['Review packet must contain 1 to 20 records']
        for record in packet['records']:
            if not isinstance(record,dict) or not isinstance(record.get('location'),str) or not record['location'].startswith('/'):
                return ['Malformed record location']
            fields=record.get('fields')
            if not isinstance(fields,list) or not fields:return ['Review fields are missing']
            seen=set()
            for field in fields:
                if (not isinstance(field,dict) or set(field)!={'path','text'} or not isinstance(field['path'],str)
                    or not field['path'].startswith('/') or not isinstance(field['text'],str) or not field['text'].strip()
                    or field['path'] in seen):return ['Malformed or duplicate review fields']
                seen.add(field['path'])
        expected=[r['id'] for r in packet['records']]
        if not all(isinstance(x,str) and x for x in expected) or len(set(expected))!=len(expected):
            return ['Malformed or duplicate request record IDs']
        if packet.get('request_sha256')!=stable_hash({k:v for k,v in packet.items() if k!='request_sha256'}):
            errors.append('Changed review request')
    except (KeyError,TypeError,ValueError):return ['Malformed review request']
    if not isinstance(response,dict):return errors+['Review response must be an object']
    if set(response)!={'reviewed_ids','findings','limitations','exhausted'}:errors.append('Unexpected review response fields')
    ids=response.get('reviewed_ids')
    if (not isinstance(ids,list) or not all(isinstance(x,str) for x in ids)
        or len(ids)!=len(expected) or set(ids)!=set(expected)):
        errors.append('Skipped, duplicate or invented record IDs')
    if not isinstance(response.get('limitations'),str) or not response['limitations'].strip() or len(response['limitations'])>10000:
        errors.append('The reviewer must state its limitations')
    findings=response.get('findings')
    if not isinstance(findings,list) or len(findings)>100:return errors+['Findings must be a bounded list']
    by_id={r['id']:r for r in packet['records']}
    required={'record_id','field','quote','issue_type','reason','suggested_fix','basis'}
    for finding in findings:
        if not isinstance(finding,dict) or not required.issubset(finding) or set(finding)-required-{'exact_quote_locations'}:
            errors.append('Malformed finding fields');continue
        if not all(isinstance(finding[k],str) and finding[k].strip() for k in required):
            errors.append('Finding text must be nonempty strings');continue
        if any(len(finding[k])>20000 for k in required):errors.append('Finding text exceeds its bound');continue
        record=by_id.get(finding['record_id'])
        if record is None:errors.append('Finding names a foreign record');continue
        field=next((f for f in record['fields'] if f['path']==finding['field']),None)
        if field is None or finding['quote'] not in field['text']:
            errors.append('Finding quote does not occur in the named field')
        if 'exact_quote_locations' in finding:
            actual=[f['path'] for f in record['fields'] if finding['quote'] in f['text']]
            if finding['exact_quote_locations']!=actual:errors.append('Quote-location projection differs from the actual record')
        if finding['basis'] not in {'provided_evidence','deduction','model_candidate'}:
            errors.append('Invalid finding basis')
        if finding['basis']=='provided_evidence' and not record.get('retained_evidence'):
            errors.append('No supplied evidence exists for the claimed evidence-based finding')
        if finding['issue_type'] not in {'fact','calculation','answer','grammar','translation','teaching','proofreading'}:
            errors.append('Invalid finding type')
    if response.get('exhausted') is not True:errors.append('Reviewer reported unfinished packet')
    return errors


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('course');parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]+',args.course):parser.error('Use an existing course slug')
    destination=args.out.resolve()
    if not destination.is_relative_to(ROOT/'output'):parser.error('Review artifacts belong inside learning-protocol/output')
    source=ROOT/'input'/args.course/'study_package.json'
    package=json.loads(source.read_text());packets,manifest=prepare(package,args.course)
    destination.mkdir(parents=True,exist_ok=False)
    for packet in packets:
        (destination/(packet['packet_id']+'.json')).write_text(json.dumps(packet,ensure_ascii=False,indent=2)+'\n')
    (destination/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'course':args.course,'packets':len(packets),'records':manifest['records'],
        'fields':len(manifest['fields']),'content_sha256':manifest['content_sha256']},indent=2))
