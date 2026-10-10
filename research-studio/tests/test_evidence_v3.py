import base64,hashlib
import pytest
from backend.common import StudioError,digest
from backend.evidence import canonical_doi,store_document,quote_document,review_support,support_current,screening_decision,screening_summary
from backend.documents import extract_document
from backend.store import Tx


def source(command):return command('source.save',{'title':'A paper','url':'https://example.org/paper','doi':'','access':'metadata'})

@pytest.mark.parametrize('raw',['HTTPS://DOI.ORG/10.1234/ABC','doi:10.1234/ABC','10.1234/abc'])
def test_doi_normalizes(raw):assert canonical_doi(raw)=='10.1234/abc'

@pytest.mark.parametrize('raw',['not a doi','10.1/a','10.1234/ a'])
def test_invalid_doi_refused(raw):
    with pytest.raises(StudioError):canonical_doi(raw)

@pytest.mark.asyncio
async def test_actual_text_import_quote_provenance(store,project,command):
    s=source(command);raw=b'The measured mean is 4.0. The scope is narrow.'
    result=await extract_document('paper.txt',base64.b64encode(raw).decode())
    doc=store.mutate(project['id'],'document.import',{},lambda tx:store_document(tx,dict(result,source_id=s['id'],filename='paper.txt',rights='Operator has permission to process this document.')))['result']
    quote='The measured mean is 4.0.'
    passage=store.mutate(project['id'],'passage.quote',{},lambda tx:quote_document(tx,{'document_id':doc['id'],'page':1,'start':0,'end':len(quote),'quote':quote,'interpretation':'This reports a measured mean in a narrow setting.'}))['result']
    assert passage['quote']==quote and doc['content_sha256']==hashlib.sha256(raw).hexdigest()
    # A passage anchors the extracted *text* it quoted, so its hash field names
    # that ("document_text_hash" == the document record's text_sha256). It must
    # not reuse "document_hash", which elsewhere (campaign inventory / agent_read)
    # means the digest of the whole document *record*; conflating the two misleads
    # any reader who compares a passage against digest(document).
    assert passage['document_text_hash']==doc['text_sha256'] and 'document_hash' not in passage
    assert passage['document_text_hash']!=digest(store.record_get(project['id'],doc['id']))
    assert store.record_get(project['id'],s['id'])['access']=='provided_material'
    claim=command('claim.save',{'statement':'The reported mean is 4.0.','source_ids':[s['id']],'run_ids':[],'limitations':'Only the stated narrow setting.'})
    review=store.mutate(project['id'],'support',{},lambda tx:review_support(tx,{'claim_id':claim['id'],'decision':'supported','passage_ids':[passage['id']],'reviewer':'Independent human','rationale':'The passage states the exact number and scope of this claim.'}))['result']
    with store.connection() as c:assert support_current(Tx(c,project['id']),review)
    command('source.annotate',{'source_id':s['id'],'retracted':True,'reason':'A correction notice requires this evidence to be rechecked.'})
    with store.connection() as c:assert not support_current(Tx(c,project['id']),review)

@pytest.mark.asyncio
async def test_bad_document_refused():
    with pytest.raises(StudioError):await extract_document('../paper.txt','YWJj')
    with pytest.raises(StudioError):await extract_document('paper.html','YWJj')
    with pytest.raises(StudioError):await extract_document('paper.txt','not base64')
    with pytest.raises(StudioError):await extract_document('paper.txt',base64.b64encode(b'\x00bad').decode())


def test_screening_conflicts_are_explicit(store,project,command):
    s=source(command);p=command('protocol.save',{'content':'Include studies measuring sample uncertainty.','primary_outcome':'Reported standard error','stopping_rule':'Finish a fixed dated search.'})
    for who,decision in [('Reviewer A','include'),('Reviewer B','exclude')]:
        store.mutate(project['id'],'screen',{},lambda tx:screening_decision(tx,{'source_id':s['id'],'protocol_id':p['id'],'stage':'title_abstract','decision':decision,'reviewer':who,'reason':'Criterion interpreted differently; adjudication is needed.'}))
    with store.connection() as c:r=screening_summary(Tx(c,project['id']))
    assert r['rows'][0]['conflict'] and r['rows'][0]['decision']=='unresolved'
