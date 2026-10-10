"""Portable project exports, conservative archive import, and citation checks."""
from __future__ import annotations
import hashlib
import io
import json
import zipfile
from pathlib import Path
from .common import digest, dumps, finite_tree, now, require, text, fields, safe_id
from .store import Store

PUBLIC_KINDS={'source','claim','protocol','run','investigation','manuscript','venue','report','draft_suggestion'}
IMPORT_KINDS={'source','claim','protocol','run','investigation','manuscript','venue','report','note','attempt','feedback','assessment','draft_suggestion'}

def manuscript_sections(records):
    """Manuscript records keyed by section, skipping any without a section name."""
    return {r.get('section'):r for r in records if r.get('kind')=='manuscript' and isinstance(r.get('section'),str)}


def check_manuscript(snapshot: dict) -> dict:
    byid={r['id']:r for r in snapshot['records']};warnings=[]
    latest=manuscript_sections(snapshot['records'])
    for s in ('title','abstract','methods','results','limitations','disclosures'):
        if s not in latest:warnings.append({'code':'missing_section','section':s,'message':f'Missing {s} section.'})
    for m in latest.values():
        if m.get('origin','').startswith('model'): warnings.append({'code':'model_assisted_draft','section':m.get('section'),'message':'Review model-assisted text and the target venue disclosure rules.'})
        if m.get('section') in ('results','discussion') and not m.get('run_ids') and not m.get('claim_ids'):
            warnings.append({'code':'unlinked_section','section':m.get('section'),'message':'No claim or execution links recorded.'})
        for rid in linked_ids(m.get('claim_ids'))+linked_ids(m.get('run_ids')):
            if rid not in byid:warnings.append({'code':'broken_reference','record':m['id'],'message':'Referenced record is missing.'})
    for r in byid.values():
        if r['kind']=='claim':
            for sid in linked_ids(r.get('source_ids')):
                s=byid.get(sid,{})
                if s.get('access')=='metadata':warnings.append({'code':'metadata_only','record':r['id'],'message':'A claim links to metadata-only evidence.'})
                if s.get('retracted'):warnings.append({'code':'retracted_source','record':r['id'],'message':'A claim links to a source marked retracted.'})
    for claim in (r for r in byid.values() if r['kind']=='claim'):
        reviews=[r for r in byid.values() if r['kind']=='support_review' and r.get('claim_id')==claim['id']]
        review=reviews[-1] if reviews else None
        review_hashes=review.get('input_hashes') if isinstance(review,dict) and isinstance(review.get('input_hashes'), dict) else {}
        if not review:
            warnings.append({'code':'semantic_review_missing','record':claim['id'],'message':'No explicit claim-support review is recorded.'})
        elif review.get('scope_revision')!=snapshot['project'].get('scope_revision') or review.get('claim_hash')!=digest(claim) or any(rid not in byid or digest(byid[rid])!=h for rid,h in review_hashes.items()):
            warnings.append({'code':'semantic_review_stale','record':claim['id'],'message':'Evidence or claim changed since semantic review.'})
        elif review.get('decision')!='supported':
            warnings.append({'code':'claim_not_supported','record':claim['id'],'message':'Latest review does not support this claim.'})
    for run in (r for r in byid.values() if r['kind']=='run'):
        if run.get('approved_scope_revision')!=snapshot['project'].get('scope_revision'):
            warnings.append({'code':'historical_scope','record':run['id'],'message':'Run belongs to a different or unrecorded project scope. Review its relevance; do not silently reuse it as a current result.'})
    return {'warnings':warnings,'checked_at':now(),'scope':'Structural provenance checks, not semantic peer review or publication approval.',
            'computed_from':'The full project snapshot. A public export ships only the record kinds in export-manifest.json, so a verdict here can rest on evidence that export does not carry (for example the `support_review` record that clears semantic_review_missing); re-deriving these warnings from a public export alone can report more than were computed here.'}

def as_text(value):
    """A record field rendered as text.

    The store is owner-editable, so a field that is not a string (an int after an
    edit, or a list) used to reach escape()/concatenation and raise
    AttributeError/TypeError, so the export, validation and manuscript views could
    not be produced at all. Render what is there instead of failing.
    """
    if isinstance(value, str): return value
    if value is None: return ''
    return str(value)


def linked_ids(value):
    """The id list a record field should hold, or an empty list."""
    return value if isinstance(value, list) else []


def bib_escape(s):
    return str(s).replace('\\','\\textbackslash{}').replace('{','(').replace('}',')').replace('\n',' ').replace('%','\\%').replace('&','\\&').replace('_','\\_')

def project_zip(store: Store,pid: str,private: bool=False) -> bytes:
    snap=store.snapshot(pid);p=snap['project'];latest=manuscript_sections(snap['records'])
    order=['title','abstract','introduction','related_work','methods','results','discussion','limitations','contributions','disclosures']
    title_row=latest.get('title') if isinstance(latest.get('title'),dict) else {}
    title=as_text(title_row.get('content',p.get('title')))
    manuscript='# '+title+'\n\n'+''.join('## '+s.replace('_',' ').title()+'\n\n'+as_text(latest[s].get('content'))+'\n\n' for s in order if s!='title' and s in latest)
    files={'manuscript/manuscript.md':manuscript,'manuscript/_quarto.yml':'project:\n  type: manuscript\n  output-dir: _output\nformat:\n  html: default\n  docx: default\nexecute:\n  enabled: false\nbibliography: references.bib\n','manuscript/index.qmd':'---\ntitle: '+json.dumps(title)+'\n---\n\n'+manuscript,'validation.json':dumps(check_manuscript(snap))}
    bibliography=[]
    for r in snap['records']:
        if r['kind']=='source':
            bibliography.append('@misc{source_'+as_text(r.get('id'))+',\n  title={'+bib_escape(r.get('title'))+'},\n  url={'+bib_escape(r.get('url'))+'}'+(',\n  doi={'+bib_escape(r.get('doi'))+'}' if r.get('doi') else '')+'\n}\n')
        if private or r['kind'] in PUBLIC_KINDS:
            row=dict(r)
            if not private and row['kind']=='source':
                row.pop('passage',None);row['export_notice']='Full-text passages omitted; review rights before sharing.'
            files[f'records/{r["kind"]}/{r["id"]}.json']=dumps(row)
    for run in snap['records']:
        if run['kind']=='run' and run.get('tool') in ('sampling','iris') and run.get('status')=='completed':
            code=run.get('code')
            if code and hashlib.sha256(code.encode()).hexdigest()==run['code_sha256']:
                files[f'experiments/{run["id"]}/{run["tool"]}_worker.py']=code
                if run['tool']=='iris':
                    csv=run.get('dataset_csv','');meta=run.get('dataset_provenance',{})
                    require(hashlib.sha256(csv.encode()).hexdigest()==meta.get('sha256'),'dataset_hash_mismatch','Recorded dataset bytes do not match provenance.')
                    files[f'experiments/{run["id"]}/iris.csv']=csv
                    files[f'experiments/{run["id"]}/data-provenance.json']=dumps(meta)
                files[f'experiments/{run["id"]}/input.json']=dumps(run['input'])
                files[f'experiments/{run["id"]}/expected.json']=dumps(run['output'])
    files['tools/reproduce.py']=(Path(__file__).resolve().parent.parent/'tools/reproduce.py').read_text(encoding='utf-8')
    files['manuscript/references.bib']='\n'.join(bibliography)
    files['manuscript/manuscript.html']=manuscript_html(snap)
    files['README.md']='# Research Studio project export\n\nPrivate local export; nothing was published. Review all content for sensitive information and third-party rights before sharing. A public export carries only the record kinds named in `export-manifest.json`: notes, learning records (attempts, feedback, assessments), claim-support reviews, model traces, candidate evaluations, execution plans and job records are omitted, and a private archive is the one that carries them. Structural validation is not peer review.\n\nReproduce fixed educational runs after reviewing the included source: `python tools/reproduce.py`. Numerical output comparison requires a compatible Python interpreter; differing interpreter metadata is reported separately. Private model traces are not reproducible without the original provider.\n\nRender optional Quarto sources with `quarto render manuscript`. No computation is auto-executed.\n'
    crate={'@context':'https://w3id.org/ro/crate/1.1/context','@graph':[{'@id':'ro-crate-metadata.json','@type':'CreativeWork','about':{'@id':'./'},'conformsTo':{'@id':'https://w3id.org/ro/crate/1.1'}},{'@id':'./','@type':'Dataset','name':as_text(p.get('title')),'description':as_text(p.get('question')),'dateCreated':now(),'hasPart':[{'@id':n} for n in files]}]+[{'@id':n,'@type':'File','name':n} for n in files]}
    files['ro-crate-metadata.json']=dumps(crate)
    if private:
        files['private-snapshot.json']=dumps({'format':'research-studio-archive','version':1,'snapshot':snap,'snapshot_hash':digest(snap),'warning':'Historical records. Import never restores execution approvals or claims independent mastery.'})
    manifest={'format_version':1,'created_at':now(),'project_id':pid,'private':private,'files':{n:hashlib.sha256(v.encode()).hexdigest() for n,v in files.items()}}
    files['export-manifest.json']=dumps(manifest)
    output=io.BytesIO()
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
        for n,v in files.items():z.writestr(n,v)
    return output.getvalue()

def archive_import(store: Store,body: dict,key: str) -> dict:
    fields(body,{'format','version','snapshot','snapshot_hash','warning'},{'format','version','snapshot','snapshot_hash'})
    require(body['format']=='research-studio-archive' and body['version']==1,'invalid_archive','Unsupported archive format.')
    snap=body['snapshot'];finite_tree(snap)
    require(digest(snap)==body['snapshot_hash'],'archive_hash_mismatch','Archive checksum does not match.')
    fields(snap,{'project','records','events','record_counts','truncated','snapshot_revision'},{'project','records'})
    require(isinstance(snap['records'],list) and len(snap['records'])<=1000,'archive_limit','Archive has too many records.')
    p=snap['project'];require(isinstance(p,dict),'invalid_archive','Project must be an object.');title=text(p.get('title'),'title',120);q=text(p.get('question'),'question',4000)
    from .engine import METHODS
    require(isinstance(p.get('method'),str) and p['method'] in METHODS,'invalid_method','Unsupported method pack.')
    # Validate the entire payload before creating anything. Imported records are inert:
    # they cannot become approvals, live jobs, mastery evidence or active policies.
    seen=set()
    for r in snap['records']:
        require(isinstance(r,dict) and isinstance(r.get('kind'),str),'invalid_archive','Invalid archived record.')
        rid=safe_id(r.get('id'));require(rid not in seen,'duplicate_record','An archive contains duplicate record IDs.');seen.add(rid)
        require(len(dumps(r))<200000,'archive_limit','An archived record is too large.')
    created=store.create(title[:100]+' (archive)',q,p['method'],key+'-project')
    pid=created['project']['id']
    def op(tx):
        ids=[]
        for r in snap['records']:
            if r['kind'] in IMPORT_KINDS:ids.append(tx.record('imported_record',{'original':r,'verification':'Untrusted historical archive. Copy/revalidate individual items before use.'})['id'])
        return {'project_id':pid,'imported_records':len(ids),'notice':'No learning gates, native bindings, approvals, jobs or active policies restored.'}
    return store.mutate(pid,'archive.import',{'snapshot_hash':body['snapshot_hash']},op,key=key+'-records')


def manuscript_html(snapshot: dict) -> str:
    """No execution, external assets or raw HTML interpretation. Safe reading output."""
    from html import escape
    sections=manuscript_sections(snapshot['records'])
    title_row=sections.get('title') if isinstance(sections.get('title'),dict) else {}
    title=as_text(title_row.get('content',snapshot['project'].get('title')))
    ordered=('abstract','introduction','related_work','methods','results','discussion','limitations','contributions','disclosures')
    import re
    sources=[r for r in snapshot['records'] if r['kind']=='source']
    source_numbers={as_text(r.get('id')):i+1 for i,r in enumerate(sources)}
    def inline(value):
        # Escape first; only fixed citation syntax may become an internal link.
        escaped=escape(value)
        return re.sub(r'\[@source_([a-z0-9_-]+)\]',lambda m:'<a href="#ref-'+m.group(1)+'">['+str(source_numbers[m.group(1)])+']</a>' if m.group(1) in source_numbers else m.group(0),escaped)
    def prose(value):
        blocks=[]
        for block in value.split('\n\n'):
            lines=block.splitlines()
            if len(lines)>1 and lines[0].startswith('|') and re.fullmatch(r'[| :\-]+',lines[1]):
                cells=lambda line:[x.strip() for x in line.strip().strip('|').split('|')]
                header='<tr>'+''.join('<th>'+inline(x)+'</th>' for x in cells(lines[0]))+'</tr>'
                rows=''.join('<tr>'+''.join('<td>'+inline(x)+'</td>' for x in cells(line))+'</tr>' for line in lines[2:])
                blocks.append('<div class="table-scroll"><table><thead>'+header+'</thead><tbody>'+rows+'</tbody></table></div>')
            else:blocks.append('<p>'+inline(block).replace('\n','<br>')+'</p>')
        return ''.join(blocks)
    body=[]
    for name in ordered:
        if name not in sections:continue
        row=sections[name]
        body.append('<section><h2>'+escape(name.replace('_',' ').title())+'</h2><div class="prose">'+prose(as_text(row.get('content')))+'</div>')
        ids=linked_ids(row.get('claim_ids'))+linked_ids(row.get('run_ids'))
        if ids:body.append('<p class="links">Evidence records: '+', '.join('<code>'+escape(as_text(x))+'</code>' for x in ids)+'</p>')
        body.append('</section>')
    if sources:body.append('<section><h2>References</h2><ol>'+''.join('<li id="ref-'+escape(as_text(r.get('id')))+'">'+escape(as_text(r.get('title')))+'. '+escape(as_text(r.get('url')))+(' · DOI '+escape(as_text(r.get('doi'))) if r.get('doi') else '')+'</li>' for r in sources)+'</ol></section>')
    warnings=check_manuscript(snapshot)['warnings']
    warning_html='<ul>'+''.join('<li>'+escape(w['message'])+'</li>' for w in warnings)+'</ul>' if warnings else '<p>No structural warnings were generated. This is not peer review.</p>'
    head="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>"""
    css="""</title><style>body{font:18px/1.65 Georgia,serif;margin:4rem auto;padding:0 1.5rem;max-width:850px;color:#202a35;background:#faf9f6}h1{font-size:2.4rem;line-height:1.15}h2{margin-top:2.4rem;font-size:1.35rem}.prose{overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;font:14px/1.5 system-ui}th,td{border-bottom:1px solid #bcc3ca;padding:.5rem;text-align:right}th{font-weight:600}.table-scroll{overflow-x:auto}li{overflow-wrap:anywhere}a{color:inherit}.notice,.links{font:14px/1.6 system-ui,sans-serif;color:#465361}aside{border-top:1px solid #b7bcc2;margin-top:3rem}code{font-size:.8em;overflow-wrap:anywhere}@media print{body{margin:1cm auto;background:white}}</style><main><p class="notice">Research Studio · private research draft · not a publication or certification</p><h1>"""
    return head+escape(title)+css+escape(title)+'</h1>'+''.join(body)+'<aside><h2>Checks and review status</h2><div class="notice">'+warning_html+'</div></aside></main></html>'
