"""Apply source-compared CV corrections found by direct page review.

Preserves the original readings in a journal. No review approval is inherited
across changed text, and these selected corrections do not certify the course.
"""
from __future__ import annotations
import argparse,copy,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.claim_evidence import audit,content_hash,stable_hash,review_binding,resolve

RULES = {'The pupil controls an opening; the lens and cornea provide refraction.': 'The pupil is the '
                                                                           'opening; the iris '
                                                                           'regulates the light '
                                                                           'entering through it. '
                                                                           'The lens and cornea '
                                                                           'provide refraction.',
 'Pupil / camera aperture controls the opening': 'Pupil opening, regulated by iris / camera '
                                                 'aperture opening',
 'Schematic ray geometry, not to scale. The plotted f label denotes image-plane distance in this drawing; the lesson uses d to avoid confusing it with a lens focal length.': 'Schematic '
                                                                                                                                                                              'ray '
                                                                                                                                                                              'geometry, '
                                                                                                                                                                              'not '
                                                                                                                                                                              'to '
                                                                                                                                                                              'scale. '
                                                                                                                                                                              'The '
                                                                                                                                                                              'label '
                                                                                                                                                                              'd '
                                                                                                                                                                              'denotes '
                                                                                                                                                                              'the '
                                                                                                                                                                              'pinhole-to-image-plane '
                                                                                                                                                                              'distance, '
                                                                                                                                                                              'as '
                                                                                                                                                                              'in '
                                                                                                                                                                              'the '
                                                                                                                                                                              'lesson; '
                                                                                                                                                                              'it '
                                                                                                                                                                              'is '
                                                                                                                                                                              'not '
                                                                                                                                                                              'automatically '
                                                                                                                                                                              'a '
                                                                                                                                                                              'lens '
                                                                                                                                                                              'focal '
                                                                                                                                                                              'length.',
 'Ideal tightly bit-packed sample storage for H rows, W columns, C channels and b stored bits per sample, ignoring padding and metadata. Byte-aligned containers can use more: a 10-bit measurement stored in uint16 occupies two bytes per sample, not 10/8 bytes.': 'Ideal '
                                                                                                                                                                                                                                                                      'tightly '
                                                                                                                                                                                                                                                                      'bit-packed '
                                                                                                                                                                                                                                                                      'sample '
                                                                                                                                                                                                                                                                      'storage '
                                                                                                                                                                                                                                                                      'for '
                                                                                                                                                                                                                                                                      'H '
                                                                                                                                                                                                                                                                      'rows, '
                                                                                                                                                                                                                                                                      'W '
                                                                                                                                                                                                                                                                      'columns, '
                                                                                                                                                                                                                                                                      'C '
                                                                                                                                                                                                                                                                      'channels '
                                                                                                                                                                                                                                                                      'and '
                                                                                                                                                                                                                                                                      'b '
                                                                                                                                                                                                                                                                      'stored '
                                                                                                                                                                                                                                                                      'bits '
                                                                                                                                                                                                                                                                      'per '
                                                                                                                                                                                                                                                                      'sample, '
                                                                                                                                                                                                                                                                      'ignoring '
                                                                                                                                                                                                                                                                      'padding '
                                                                                                                                                                                                                                                                      'and '
                                                                                                                                                                                                                                                                      'metadata. '
                                                                                                                                                                                                                                                                      'Byte-aligned '
                                                                                                                                                                                                                                                                      'containers '
                                                                                                                                                                                                                                                                      'can '
                                                                                                                                                                                                                                                                      'use '
                                                                                                                                                                                                                                                                      'more: '
                                                                                                                                                                                                                                                                      'a '
                                                                                                                                                                                                                                                                      '10-bit '
                                                                                                                                                                                                                                                                      'measurement '
                                                                                                                                                                                                                                                                      'stored '
                                                                                                                                                                                                                                                                      'in '
                                                                                                                                                                                                                                                                      'uint16 '
                                                                                                                                                                                                                                                                      'occupies '
                                                                                                                                                                                                                                                                      'two '
                                                                                                                                                                                                                                                                      'bytes '
                                                                                                                                                                                                                                                                      'per '
                                                                                                                                                                                                                                                                      'sample, '
                                                                                                                                                                                                                                                                      'not '
                                                                                                                                                                                                                                                                      '10/8 '
                                                                                                                                                                                                                                                                      'bytes. '
                                                                                                                                                                                                                                                                      'The '
                                                                                                                                                                                                                                                                      'quotient '
                                                                                                                                                                                                                                                                      'is '
                                                                                                                                                                                                                                                                      'byte-equivalent '
                                                                                                                                                                                                                                                                      'payload '
                                                                                                                                                                                                                                                                      'size. '
                                                                                                                                                                                                                                                                      'For '
                                                                                                                                                                                                                                                                      'a '
                                                                                                                                                                                                                                                                      'byte-addressed '
                                                                                                                                                                                                                                                                      'buffer, '
                                                                                                                                                                                                                                                                      'round '
                                                                                                                                                                                                                                                                      'up '
                                                                                                                                                                                                                                                                      'to '
                                                                                                                                                                                                                                                                      'a '
                                                                                                                                                                                                                                                                      'whole '
                                                                                                                                                                                                                                                                      'byte '
                                                                                                                                                                                                                                                                      'when '
                                                                                                                                                                                                                                                                      'the '
                                                                                                                                                                                                                                                                      'quotient '
                                                                                                                                                                                                                                                                      'is '
                                                                                                                                                                                                                                                                      'not '
                                                                                                                                                                                                                                                                      'an '
                                                                                                                                                                                                                                                                      'integer, '
                                                                                                                                                                                                                                                                      'assuming '
                                                                                                                                                                                                                                                                      'a '
                                                                                                                                                                                                                                                                      'contiguous '
                                                                                                                                                                                                                                                                      'packed '
                                                                                                                                                                                                                                                                      'bitstream '
                                                                                                                                                                                                                                                                      'with '
                                                                                                                                                                                                                                                                      'no '
                                                                                                                                                                                                                                                                      'row '
                                                                                                                                                                                                                                                                      'padding.',
 'Storage in bytes for H rows, W columns, C equally sized channels and b bits per channel, ignoring padding and metadata.': 'Ideal '
                                                                                                                            'tightly '
                                                                                                                            'bit-packed '
                                                                                                                            'sample '
                                                                                                                            'storage '
                                                                                                                            'for '
                                                                                                                            'H '
                                                                                                                            'rows, '
                                                                                                                            'W '
                                                                                                                            'columns, '
                                                                                                                            'C '
                                                                                                                            'channels '
                                                                                                                            'and '
                                                                                                                            'b '
                                                                                                                            'stored '
                                                                                                                            'bits '
                                                                                                                            'per '
                                                                                                                            'sample, '
                                                                                                                            'ignoring '
                                                                                                                            'padding '
                                                                                                                            'and '
                                                                                                                            'metadata. '
                                                                                                                            'Byte-aligned '
                                                                                                                            'containers '
                                                                                                                            'can '
                                                                                                                            'use '
                                                                                                                            'more: '
                                                                                                                            'a '
                                                                                                                            '10-bit '
                                                                                                                            'measurement '
                                                                                                                            'stored '
                                                                                                                            'in '
                                                                                                                            'uint16 '
                                                                                                                            'occupies '
                                                                                                                            'two '
                                                                                                                            'bytes '
                                                                                                                            'per '
                                                                                                                            'sample, '
                                                                                                                            'not '
                                                                                                                            '10/8 '
                                                                                                                            'bytes. '
                                                                                                                            'The '
                                                                                                                            'quotient '
                                                                                                                            'is '
                                                                                                                            'byte-equivalent '
                                                                                                                            'payload '
                                                                                                                            'size. '
                                                                                                                            'For '
                                                                                                                            'a '
                                                                                                                            'byte-addressed '
                                                                                                                            'buffer, '
                                                                                                                            'round '
                                                                                                                            'up '
                                                                                                                            'to '
                                                                                                                            'a '
                                                                                                                            'whole '
                                                                                                                            'byte '
                                                                                                                            'when '
                                                                                                                            'the '
                                                                                                                            'quotient '
                                                                                                                            'is '
                                                                                                                            'not '
                                                                                                                            'an '
                                                                                                                            'integer, '
                                                                                                                            'assuming '
                                                                                                                            'a '
                                                                                                                            'contiguous '
                                                                                                                            'packed '
                                                                                                                            'bitstream '
                                                                                                                            'with '
                                                                                                                            'no '
                                                                                                                            'row '
                                                                                                                            'padding.'}


def replace(value,path='',changes=None):
    if isinstance(value,dict):
        return {k:(v if k=='grounding' else replace(v,path+'/'+k,changes)) for k,v in value.items()}
    if isinstance(value,list):return [replace(v,path+'/'+str(i),changes) for i,v in enumerate(value)]
    if isinstance(value,str):
        original=value
        for old,new in RULES.items():
            if new not in value:value=value.replace(old,new)
        if value!=original:changes.append({'pointer':path,'before':original,'after':value})
    return value


def visual_answers(package,changes=None):
    data=json.loads((ROOT/'knowledge/computer-vision/visual-answer-repairs.json').read_text())
    seen=set()
    for ui,unit in enumerate(package.get('units',[])):
        for si,section in enumerate(unit.get('sections',[])):
            for vi,visual in enumerate(section.get('visuals',[])):
                identifier=visual.get('id')
                if identifier not in data['answers']:continue
                new=data['answers'][identifier];old=visual.get('answer')
                if old not in (new,data['replaces']):raise ValueError('Independently changed visual answer: '+identifier)
                if old!=new:
                    visual['answer']=new
                    if changes is not None:changes.append({'pointer':f'/units/{ui}/sections/{si}/visuals/{vi}/answer','before':old,'after':new,'basis':data['basis']})
                seen.add(identifier)
    if seen!=set(data['answers']):raise ValueError('Missing visual targets for reviewed answer repairs')
    return package


def evidence(package,source_root):
    ledger=package['grounding'];sources={s['id']:s for s in ledger['sources']}
    registry=json.loads((ROOT/'knowledge/completeness/cv-proofreading-source-excerpts-20260907.json').read_text())
    for record in registry:
        text='\n'.join(record['excerpts'])+'\n';relative='evidence/'+record['id']+'.txt'
        path=source_root/relative
        if path.exists() and path.read_text()!=text:raise ValueError('Retained evidence differs')
        path.parent.mkdir(exist_ok=True);path.write_text(text)
        sources[record['id']]={'id':record['id'],'title':record['title'],'owner':record['owner'],
            'origin':'web','authority':'official-documentation','url':record['url'],
            'edition':'Primary page inspected 2026-09-07','accessed_on':'2026-09-07',
            'capture_kind':'source_passage','capture_method':'Exact short passages checked in retrieved primary page and surrounding context.',
            'rights_note':'Short attributed source excerpt, no full-source redistribution.',
            'snapshot':{'path':relative,'sha256':hashlib.sha256(text.encode()).hexdigest()}}
    targets=[('CV-IRIS-PROOF-20260907','/units/0/sections/0/key_points/1',
              'The pupil is the opening; the iris regulates the light entering through it.','NEI-EYE-REVIEW-20260907','fact'),
             ('CV-WHOLE-BYTES-PROOF-20260907','/units/0/sections/2/formulas/0/meaning',
              'For a byte-addressed buffer, round up to a whole byte when the quotient is not an integer, assuming a contiguous packed bitstream with no row padding.','NUMPY-PACKBITS-REVIEW-20260907','inference')]
    claims={c['id']:c for c in ledger['claims']}
    for cid,pointer,text,sid,kind in targets:
        value=resolve(package,pointer)
        if text not in value:raise ValueError('Expected reviewed text absent: '+cid)
        record=next(r for r in registry if r['id']==sid)
        claim={'id':cid,'origin':'web' if kind=='fact' else 'model','kind':kind,
            'status':'supported' if kind=='fact' else 'inferred','time_scope':'stable',
            'target':{'pointer':pointer,'text':text,'field_sha256':stable_hash(value)},
            'support':[{'source_id':sid,'start_line':1,'end_line':len(record['excerpts']),
                        'excerpt':'\n'.join(record['excerpts'])}],
            'challenge':'Check the precise distinction against the primary source and a changed example; do not generalize beyond the stated scope.',
            'limitations':'Selected corrected statement only; not independent verification of every course sentence.'}
        if kind=='inference':
            claim.update(reasoning='A contiguous packed payload may occupy a fractional byte-equivalent, but byte-addressed storage reserves whole bytes. The primary packbits documentation explicitly states its final-byte padding; fixed numerical counterexamples are tested separately.',
                assumptions=['One contiguous bitstream and no row padding, headers or container overhead.'])
        claim['review']={'reviewer':'ChatGPT primary-source comparison following direct page inspection',
            'reviewed_on':'2026-09-07','rationale':'Read the exact source and corrected field. The iris/aperture role and integer byte-allocation distinction are kept separate from neighboring unreviewed claims.'}
        claim['review']['binding_sha256']=review_binding(claim,list(sources.values()))
        if cid in claims and claims[cid]!=claim:raise ValueError('Existing correction review changed; do not overwrite it')
        claims[cid]=claim
    ledger['sources']=list(sources.values());ledger['claims']=list(claims.values())
    ledger['content_sha256']=content_hash(package)
    result=audit(package,root=source_root)
    if not result['valid']:raise ValueError(result['errors'])
    return package


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true')
    args=parser.parse_args();source=ROOT/'input/introduction_to_computer_vision/study_package.json'
    package=json.loads(source.read_text())
    if not audit(package,root=source.parent)['valid']:raise ValueError('Existing review evidence is stale')
    changes=[];updated=replace(copy.deepcopy(package),changes=changes)
    updated=visual_answers(updated,changes)
    canonical=ROOT/'knowledge/computer-vision/unit-1.json';unit=json.loads(canonical.read_text())
    unit_changes=[];new_unit=replace(copy.deepcopy(unit),changes=unit_changes)
    journal=ROOT/'knowledge/completeness/cv-proofreading-journal-20260907.json'
    if args.apply and (changes or unit_changes) and journal.exists():
        raise FileExistsError('Existing correction journal must be reconciled before any source write')
    retired=[];retired_fields=[]
    if updated!=package:
        for claim in list(updated['grounding']['claims']):
            if claim['id']=='REVIEW-STORAGE':
                retired.append(copy.deepcopy(claim));updated['grounding']['claims'].remove(claim)
        for review in list(updated['grounding']['field_reviews']):
            if any(i in {c['id'] for c in retired} for i in review['claim_ids']):
                retired_fields.append(copy.deepcopy(review));updated['grounding']['field_reviews'].remove(review)
    if args.apply:
        updated=evidence(updated,source.parent)
        source.write_text(json.dumps(updated,ensure_ascii=False,indent=2)+'\n')
        canonical.write_text(json.dumps(new_unit,ensure_ascii=False,indent=2)+'\n')
        if changes or unit_changes:
            journal.write_text(json.dumps({'course':'introduction_to_computer_vision',
                'review_date':'2026-09-07','review_type':'Primary-source comparison and direct visual inspection, not independent human certification',
                'previous_content_sha256':content_hash(package),'new_content_sha256':content_hash(updated),
                'course_changes':changes,'canonical_unit_changes':unit_changes,
                'retired_review_records':retired,'retired_field_reviews':retired_fields,
                'original_wording_retained':True,'entire_course_certified':False},ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'applied':args.apply,'course_changes':len(changes),'canonical_changes':len(unit_changes)},indent=2))

if __name__=='__main__':main()
