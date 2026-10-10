"""Actual HTTP routes: authority, document integrity, pagination and erasure."""
import base64
import uuid
import pytest
from .test_api import client, H, B

async def create(client,title='HTTP project'):
    response=await client.post(B+'/projects',headers=H,json={'title':title,'question':'Does the chosen estimate vary with the sample?','method':'computational','key':uuid.uuid4().hex})
    assert response.status==200
    return (await response.json())['project']['id']

async def command(client,pid,action,payload):
    snap=await (await client.get(B+'/projects/'+pid,headers=H)).json()
    r=await client.post(B+'/command',headers=H,json={'project_id':pid,'action':action,'payload':payload,'revision':snap['project']['revision'],'key':uuid.uuid4().hex})
    assert r.status==200,await r.text()
    return (await r.json())['result']

@pytest.mark.asyncio
@pytest.mark.parametrize('path',['/retention','/curriculum','/methods/computational','/projects/x/records','/projects/x/learning','/projects/x/screening','/projects/x/deletion-preview','/projects/x/manuscript.html'])
async def test_new_reads_require_authentication(client,path):
    r=await client.get(B+path)
    assert r.status==401

@pytest.mark.asyncio
@pytest.mark.parametrize('path',['/documents','/erase'])
async def test_new_writes_refuse_cross_origin(client,path):
    r=await client.post(B+path,headers={**H,'Origin':'https://hostile.example'},json={})
    assert r.status==403

@pytest.mark.asyncio
async def test_document_http_full_flow_and_cross_project_refusal(client):
    pid=await create(client);other=await create(client,'Other')
    source=await command(client,pid,'source.save',{'title':'An authorized note','url':'https://example.org/note','access':'metadata'})
    text='The observed value is four. Scope: this example only.'
    snap=await (await client.get(B+'/projects/'+pid,headers=H)).json()
    payload={'project_id':pid,'source_id':source['id'],'filename':'note.txt','content_base64':base64.b64encode(text.encode()).decode(),'rights':'Original operator-authored text; permission to process granted.','revision':snap['project']['revision'],'key':'doc-import'}
    resp=await client.post(B+'/documents',headers=H,json=payload)
    assert resp.status==200,await resp.text()
    doc=(await resp.json())['result']
    snap=await (await client.get(B+'/projects/'+pid,headers=H)).json()
    assert 'pages' not in next(r for r in snap['records'] if r['kind']=='document')
    exact=await (await client.get(B+'/projects/'+pid+'/records/'+doc['id'],headers=H)).json()
    assert exact['pages']==[text]
    resp=await client.get(B+'/projects/'+other+'/records/'+doc['id'],headers=H)
    assert resp.status==404
    passage=await command(client,pid,'document.quote',{'document_id':doc['id'],'page':1,'start':0,'end':26,'quote':text[:26],'interpretation':'The first sentence states a value within a narrow example.'})
    assert passage['quote']==text[:26]
    resp=await client.post(B+'/documents',headers=H,json=payload)
    assert resp.status==200 and (await resp.json())['result']['id']==doc['id'] # exact duplicate request, no replay
    bad=dict(payload,project_id=other,key='bad-doc')
    resp=await client.post(B+'/documents',headers=H,json=bad)
    assert resp.status==404

@pytest.mark.asyncio
async def test_history_is_bounded_and_cursor_invalidated_on_change(client):
    pid=await create(client)
    for i in range(27):await command(client,pid,'note.save',{'content':f'Observation number {i} is recorded.','kind':'research'})
    snap=await (await client.get(B+'/projects/'+pid,headers=H)).json()
    assert len([r for r in snap['records'] if r['kind']=='note'])==20
    revision=snap['project']['revision']
    first=await (await client.get(B+f'/projects/{pid}/records?kind=note&limit=10&revision={revision}',headers=H)).json()
    assert len(first['records'])==10 and first['next_before']
    next_page=await (await client.get(B+f'/projects/{pid}/records?kind=note&limit=10&before={first["next_before"]}&revision={revision}',headers=H)).json()
    assert not {r['id'] for r in first['records']}&{r['id'] for r in next_page['records']}
    await command(client,pid,'note.save',{'content':'A later observation changes the snapshot.','kind':'research'})
    resp=await client.get(B+f'/projects/{pid}/records?kind=note&limit=10&revision={revision}',headers=H)
    assert resp.status==409
    for q in ('limit=-1','limit=101','before=NaN','revision=1.5','limit=true'):
        assert (await client.get(B+f'/projects/{pid}/records?{q}',headers=H)).status==400

@pytest.mark.asyncio
async def test_erase_requires_archive_fresh_preview_and_exact_title(client):
    pid=await create(client,'Erase target')
    resp=await client.get(B+f'/projects/{pid}/deletion-preview',headers=H)
    assert resp.status==409
    await command(client,pid,'project.archive',{'reason':'The local demonstration is finished.'})
    preview=await (await client.get(B+f'/projects/{pid}/deletion-preview',headers=H)).json()
    payload={'project_id':pid,'preview_hash':preview['hash'],'revision':preview['revision'],'confirm_title':'Wrong','confirm':True}
    resp=await client.post(B+'/erase',headers=H,json=payload)
    assert resp.status==400
    payload['confirm_title']='Erase target'
    resp=await client.post(B+'/erase',headers=H,json=payload)
    assert resp.status==200,await resp.text()
    assert (await client.get(B+f'/projects/{pid}',headers=H)).status==404

@pytest.mark.asyncio
async def test_safe_html_manuscript_http_does_not_execute_markup(client):
    pid=await create(client)
    await command(client,pid,'manuscript.save',{'section':'results','content':'<script>window.pwned=true</script>\n\n| A | B |\n|---|---|\n|1|2|'})
    r=await client.get(B+f'/projects/{pid}/manuscript.html',headers=H)
    html=await r.text()
    assert r.status==200 and '<script>' not in html and '&lt;script&gt;' in html
    assert '<table' in html and 'attachment' in r.headers['Content-Disposition']
