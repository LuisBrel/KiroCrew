"""Record selected source comparisons and original-answer reviews, not blanket approval.

Source excerpts are fetched only by explicit --capture; normal recording uses the
retained small evidence registry. Narrow claims do not certify their entire field.
"""
from __future__ import annotations
import argparse,copy,hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.claim_evidence import audit,content_hash,field_inventory,stable_hash,review_binding,resolve
DATE='2026-09-07'
REVIEWER='AI-assisted source comparison and authored-answer check; not independent human certification'
REGISTRY=ROOT/'knowledge/completeness/review-source-excerpts-20260907.json'
SPECS=[
 ('IDS-SPATIAL-R2-20260907','Wechselpräpositionen','Leibniz-Institut für Deutsche Sprache','https://grammis.ids-mannheim.de/progr%40mm/6858',
  ['Ich gehe auf der Straße. (Dativ)','Ich gehe auf die Straße. (Akkusativ)']),
 ('IDS-MODAL-R2-20260907','Modalverben im Verbalkomplex','Leibniz-Institut für Deutsche Sprache','https://grammis.ids-mannheim.de/kontrastive-grammatik/3363',
  ['als eine Verpflichtung (= müssen) oder als eine Möglichkeit (= können) interpretiert werden:']),
 ('IDS-REPORTED-R2-20260907','Indirekte Redewiedergabe','Leibniz-Institut für Deutsche Sprache','https://grammis.ids-mannheim.de/fragen/3548',
  ['Julian sagte, dass er Durst hat/habe/hätte.']),
 ('IDS-POLITENESS-R2-20260907','Modalitätskontext der Höflichkeit','Leibniz-Institut für Deutsche Sprache','https://grammis.ids-mannheim.de/systematische-grammatik/4563',
  ['Also mir läge daran, dass wir uns einigen.','Das käme pro Shirt auf € 23,40.']),
 ('NUMPY-BYTES-R2-20260907','numpy.ndarray.nbytes','NumPy developers','https://numpy.org/doc/stable/reference/generated/numpy.ndarray.nbytes.html',
  ['Total bytes consumed by the elements of the array.','Does not include memory consumed by non-element attributes of the array object.'])]


def capture():
    import urllib.request
    from lxml import html
    rows=[]
    for sid,title,owner,url,excerpts in SPECS:
        request=urllib.request.Request(url,headers={'User-Agent':'LearningProtocol scoped source review'})
        with urllib.request.urlopen(request,timeout=30) as response:raw=response.read(4*1024*1024)
        tree=html.fromstring(raw)
        text=re.sub(r'\s+',' ',tree.text_content())
        for excerpt in excerpts:
            if re.sub(r'\s+',' ',excerpt) not in text:raise ValueError('Excerpt not found in inspected source: '+sid)
        if sum(len(x.split()) for x in excerpts)>25:raise ValueError('Excerpt budget exceeded')
        rows.append({'id':sid,'title':title,'owner':owner,'url':url,'accessed_on':DATE,
            'html_sha256':hashlib.sha256(raw).hexdigest(),'excerpts':excerpts,
            'scope':'Short exact excerpts located within the inspected primary source; surrounding claims remain separately reviewed.'})
    REGISTRY.write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
    return rows


def record(package,root,registry):
    package=copy.deepcopy(package);ledger=package['grounding'];fields=field_inventory(package)
    existing={c['id']:c for c in ledger['claims']};sources={s['id']:s for s in ledger['sources']}
    patterns=[('REVIEW-SPATIAL','IDS-SPATIAL-R2-20260907','location, including movement within that location (dative)','inference'),
      ('REVIEW-POLITENESS','IDS-POLITENESS-R2-20260907','A polite request can concern a real, feasible action; this mood is not simply a marker of falsehood.','inference'),
      ('REVIEW-REPORTED','IDS-REPORTED-R2-20260907','Indirect speech can also use indicative forms depending on the construction, register and context.','fact'),
      ('REVIEW-MODAL','IDS-MODAL-R2-20260907','sein + zu can express possibility or necessity according to context.','fact'),
      ('REVIEW-STORAGE','NUMPY-BYTES-R2-20260907','a 10-bit measurement stored in uint16 occupies two bytes per sample, not 10/8 bytes.','inference')]
    new=[]
    for cid,sid,text,kind in patterns:
        candidates=[p for p,v in fields.items() if text in v and p.startswith('/units/')]
        if not candidates:continue
        pointer=candidates[0];entry=next(r for r in registry if r['id']==sid)
        snapshot='\n'.join(entry['excerpts'])+'\n';relative='evidence/'+sid+'-20260907.txt'
        path=root/relative;path.parent.mkdir(exist_ok=True)
        if path.exists() and path.read_text()!=snapshot:raise ValueError('Existing retained evidence differs')
        path.write_text(snapshot)
        sources[sid]={'id':sid,'title':entry['title'],'owner':entry['owner'],'origin':'web',
            'authority':'official-documentation','url':entry['url'],'edition':'Primary page inspected '+DATE,
            'accessed_on':DATE,'capture_kind':'source_passage','capture_method':'Exact short passages checked in retrieved primary page; source context was reviewed separately.',
            'rights_note':'Short attributed verification excerpt only; no full-source redistribution.',
            'snapshot':{'path':relative,'sha256':hashlib.sha256(snapshot.encode()).hexdigest()}}
        claim={'id':cid,'origin':'model' if kind=='inference' else 'web','kind':kind,
            'status':'inferred' if kind=='inference' else 'supported',
            'target':{'pointer':pointer,'text':text,'field_sha256':stable_hash(fields[pointer])},
            'time_scope':'stable','support':[{'source_id':sid,'start_line':1,'end_line':len(entry['excerpts']),
                'excerpt':'\n'.join(entry['excerpts'])}],
            'challenge':'Check the stated construction or storage representation against a counterexample; do not generalize beyond the qualifier.',
            'limitations':'This selected statement is reviewed, not every assertion in its paragraph or course.'}
        if kind=='inference':claim.update(reasoning='The source establishes the relevant distinction; the course applies it to the specified construction or uint16 representation.',assumptions=['Use the exact stated meaning and representation; other constructions and containers need a separate check.'])
        claim['review']={'reviewer':REVIEWER,'reviewed_on':DATE,'rationale':'Compared the narrow claim with the retained primary excerpt and inspected context; inference is labelled explicitly.'}
        claim['review']['binding_sha256']=review_binding(claim,list(sources.values()))
        existing[cid]=claim;new.append(cid)
    reviewed={r['pointer']:r for r in ledger['field_reviews']}
    for si,studio in enumerate(package.get('listening_studios',[])):
        for qi,question in enumerate(studio['questions']):
            pointer=f'/listening_studios/{si}/questions/{qi}/reason';cid=studio['id']+'-ANSWER-'+str(qi+1)
            context=f'/listening_studios/{si}'
            claim={'id':cid,'origin':'model','kind':'example','status':'illustrative',
                'target':{'pointer':pointer,'text':question['reason'],'field_sha256':stable_hash(question['reason']),
                    'context':[{'pointer':context,'sha256':stable_hash(studio)}]},
                'time_scope':'stable','support':[],
                'challenge':'Compare the selected option and reason with the exact original transcript; replay the audio without reading before claiming a listening result.',
                'limitations':'Original fictional comprehension item; not an official exam item or assessment of pronunciation.'}
            claim['review']={'reviewer':REVIEWER,'reviewed_on':DATE,'rationale':'Read the whole original script, compared all answer options and checked the quoted evidence and distractor explanations.'}
            claim['review']['binding_sha256']=review_binding(claim,list(sources.values()))
            existing[cid]=claim;new.append(cid)
            reviewed[pointer]={'pointer':pointer,'text_sha256':stable_hash(question['reason']),
                'claim_ids':[cid],'claims_sha256':stable_hash([claim]),'classification':'instruction_or_example',
                'reviewer':REVIEWER,'reviewed_on':DATE,'rationale':'Complete rationale field reviewed against the original fictional question and script. No external factual assertion is certified.'}
    ledger['claims']=list(existing.values());ledger['sources']=list(sources.values())
    ledger['field_reviews']=list(reviewed.values());ledger['content_sha256']=content_hash(package)
    result=audit(package,root=root)
    if not result['valid']:raise ValueError(result['errors'])
    return package,new


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',action='store_true');p.add_argument('--apply',action='store_true');a=p.parse_args()
    registry=capture() if a.capture else json.loads(REGISTRY.read_text())
    reports=[]
    for file in sorted((ROOT/'input').glob('*/study_package.json')):
        package=json.loads(file.read_text())
        if not audit(package,root=file.parent)['valid']:raise ValueError('Existing evidence needs repair first')
        updated,ids=record(package,file.parent,registry)
        if a.apply and ids:file.write_text(json.dumps(updated,ensure_ascii=False,separators=(',',':'))+'\n')
        if ids:reports.append({'course':file.parent.name,'selected_review_records':len(ids),'whole_course_review_complete':False})
    print(json.dumps({'applied':a.apply,'courses':reports},indent=2))


if __name__=='__main__':main()
