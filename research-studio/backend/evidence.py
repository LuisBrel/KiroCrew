"""Permissioned local documents, exact passages and reviewed evidence links.

Parsing makes text AVAILABLE. Only an explicit reading/quotation action records
inspection. Exact substring checks establish provenance, not semantic entailment.
No URL supplied by a paper is fetched or executed.
"""
from __future__ import annotations
import hashlib
import re
from urllib.parse import unquote
from .common import digest,dumps,fields,integer,now,project_phase,require,safe_id,text
from .admission import require_quiescent

MAX_DOCUMENT_CHARS=1_000_000

def _ids(value) -> list:
    """The id list a stored record field should hold, or an empty list.

    The store is owner-editable, so ``claim['source_ids']``/``['run_ids']`` can be
    something other than a list after an edit; iterating and concatenating it then
    raised an unlabelled TypeError/KeyError in the support-review path.
    """
    return value if isinstance(value,list) else []


def canonical_doi(value: str) -> str:
    value=text(value,'DOI',300,0)
    if not value:return ''
    value=re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',value,flags=re.I)
    value=unquote(value).strip().lower()
    require(re.fullmatch(r'10\.[0-9]{4,9}/[^\s\x00-\x1f]+',value) is not None,'invalid_doi','Expected a DOI such as 10.1234/example.')
    return value


def duplicate_candidates(tx, doi: str, title: str) -> list[str]:
    def norm(s):return ' '.join(re.findall(r'\w+',s.casefold()))
    same=[]
    for r in tx.list('source'):
        rd=r.get('doi','')
        try:rd=canonical_doi(rd)
        except Exception:rd=''
        if (doi and doi==rd) or (not doi and norm(title)==norm(r.get('title',''))):same.append(r['id'])
    return same


def store_document(tx,d):
    fields(d,{'source_id','filename','content_sha256','pages','rights','parser'},{'source_id','filename','content_sha256','pages','rights','parser'})
    source=tx.get(safe_id(d['source_id']),'source')
    require_quiescent(tx)
    filename=text(d['filename'],'filename',200)
    require('/' not in filename and '\\' not in filename and ':' not in filename,'invalid_filename','Use a filename, not a path.')
    require(isinstance(d['content_sha256'],str) and re.fullmatch('[a-f0-9]{64}',d['content_sha256']),'invalid_hash','Invalid document checksum.')
    pages=d['pages'];require(isinstance(pages,list) and 1<=len(pages)<=300,'document_limit','Expected 1–300 pages.')
    require(all(isinstance(x,str) and '\x00' not in x for x in pages) and 0<sum(len(x) for x in pages)<=MAX_DOCUMENT_CHARS,
            'document_limit','Extracted text is empty, invalid or exceeds one million characters.')
    rights=text(d['rights'],'permission or license record',3000,10)
    # Same source + same bytes is idempotent. Different versions coexist.
    old=next((r for r in tx.list('document') if r['source_id']==source['id'] and r['content_sha256']==d['content_sha256']),None)
    if old:return old
    row=tx.record('document',{'source_id':source['id'],'filename':filename,'content_sha256':d['content_sha256'],
        'pages':pages,'text_sha256':digest(pages),'rights':rights,'parser':text(d['parser'],'parser',300),
        'inspection':'available, not yet human-inspected','figures':'Text extraction does not inspect figures, tables, equations or reading order.'})
    source['document_ids']=source.get('document_ids',[])+[row['id']]
    source['document_available']=True
    tx.update(source['id'],source)
    return row


def quote_document(tx,d):
    fields(d,{'document_id','page','start','end','quote','interpretation'},{'document_id','page','start','end','quote','interpretation'})
    require_quiescent(tx)
    doc=tx.get(safe_id(d['document_id']),'document')
    pages=doc.get('pages') if isinstance(doc.get('pages'),list) else []
    require(pages,'invalid_document','This document record has no stored pages; re-import the material before quoting it.',409)
    page=integer(d['page'],'page',1,len(pages));page_text=pages[page-1]
    start=integer(d['start'],'start',0,len(page_text));end=integer(d['end'],'end',start+1,len(page_text))
    quote=text(d['quote'],'quote',20000)
    require(len(d['quote'])<=20000,'quote_limit','A quote is limited to 20,000 characters including whitespace.')
    require(page_text[start:end]==d['quote'],'quote_mismatch','Quote does not match the selected character offsets exactly.')
    row=tx.record('passage',{'document_id':doc.get('id'),'source_id':doc.get('source_id'),'document_text_hash':doc.get('text_sha256'),
        'page':page,'start':start,'end':end,'quote':d['quote'],'interpretation':text(d['interpretation'],'interpretation',10000,10),
        'provenance_check':'Exact text and offsets matched. Scientific interpretation remains human supplied.'})
    s=tx.get(doc.get('source_id'),'source')
    s.update(passage=d['quote'],location=f'{doc.get("filename") or "document"}: page {page}, characters {start}–{end}',
             access='provided_material',inspected_at=now(),inspected_document=doc.get('id'),inspected_document_hash=doc.get('text_sha256'))
    tx.update(s['id'],s)
    p=tx.project();p['scope_revision']=p.get('scope_revision',0)+1
    # Keep earlier question work but invalidate source-dependent later gates.
    p['gates']={k:v for k,v in (p.get('gates') or {}).items() if int(k)<1};p['phase']=min(project_phase(p),1);tx.set_project(p)
    return row


def review_support(tx,d):
    fields(d,{'claim_id','decision','passage_ids','rationale','reviewer'},{'claim_id','decision','passage_ids','rationale','reviewer'})
    require_quiescent(tx)
    claim=tx.get(safe_id(d['claim_id']),'claim')
    require(d['decision'] in ('supported','contradicted','insufficient'),'invalid_decision','Use supported, contradicted or insufficient.')
    require(isinstance(d['passage_ids'],list) and len(d['passage_ids'])<=30,'invalid_references','Use at most 30 passages.')
    passages=[tx.get(safe_id(x),'passage') for x in d['passage_ids']]
    linked=_ids(claim.get('source_ids'))+_ids(claim.get('run_ids'))
    require(all(x['source_id'] in _ids(claim.get('source_ids')) for x in passages),'unlinked_source','Passages must come from this claim\'s linked sources.')
    require(d['decision']=='insufficient' or passages or _ids(claim.get('run_ids')),'missing_evidence','Inspect a passage or link an execution before supporting/contradicting a claim.')
    inputs=[tx.get(x) for x in linked]
    return tx.record('support_review',{'claim_id':claim['id'],'claim_hash':digest(claim),'decision':d['decision'],
        'passage_ids':d['passage_ids'],'rationale':text(d['rationale'],'rationale',12000,20),
        'reviewer':text(d['reviewer'],'reviewer',300),'input_hashes':{x['id']:digest(x) for x in inputs},
        'scope_revision':tx.project().get('scope_revision'),'origin':'operator-entered semantic review; not automatic entailment or peer review'})


def support_current(tx, review):
    try:
        return review.get('scope_revision')==tx.project()['scope_revision'] and digest(tx.get(review['claim_id'],'claim'))==review['claim_hash'] and all(digest(tx.get(rid))==h for rid,h in review['input_hashes'].items())
    except Exception:return False


def screening_decision(tx,d):
    fields(d,{'source_id','protocol_id','stage','decision','reason','reviewer'},{'source_id','protocol_id','stage','decision','reason','reviewer'})
    source=tx.get(safe_id(d['source_id']),'source');protocol=tx.get(safe_id(d['protocol_id']),'protocol')
    require(d['stage'] in ('title_abstract','full_text'),'invalid_stage','Unknown screening stage.')
    require(d['decision'] in ('include','exclude','uncertain'),'invalid_decision','Unknown screening decision.')
    if d['stage']=='full_text':require(source.get('passage') and source.get('location'),'missing_evidence','Inspect the full-text material before full-text screening.')
    return tx.record('screening',{'source_id':source['id'],'protocol_id':protocol['id'],'protocol_hash':digest(protocol),
        'stage':d['stage'],'decision':d['decision'],'reason':text(d['reason'],'reason',5000,10),'reviewer':text(d['reviewer'],'reviewer',300),
        'source_hash':digest(source),'scope_revision':tx.project().get('scope_revision')})


def screening_summary(tx):
    latest={}
    protocols=tx.list('protocol');current_protocol=protocols[-1]['id'] if protocols else None
    for r in tx.list('screening'):latest[(r['source_id'],r['stage'],r['reviewer'])]=r
    groups={}
    for r in latest.values():groups.setdefault((r['source_id'],r['stage']),[]).append(r)
    rows=[]
    for (sid,stage),entries in groups.items():
        decisions={r['decision'] for r in entries}
        stale=any(r['protocol_id']!=current_protocol or digest(tx.get(r['source_id']))!=r['source_hash'] or digest(tx.get(r['protocol_id']))!=r['protocol_hash'] for r in entries)
        rows.append({'source_id':sid,'stage':stage,'reviewers':len(entries),'decision':next(iter(decisions)) if len(decisions)==1 and not stale else 'unresolved',
                     'conflict':len(decisions)>1,'stale':stale})
    return {'rows':rows,'notice':'Counts describe recorded decisions, not a complete systematic search. Conflicts are never silently resolved.'}
