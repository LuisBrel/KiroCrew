import io,json,zipfile
import logging
import pytest
import pytest_asyncio
from aiohttp.test_utils import TestServer,TestClient
from backend.server import create_app
from backend.exports import project_zip,archive_import,check_manuscript
from backend.common import StudioError,digest

@pytest_asyncio.fixture
async def client(tmp_path):
    app=create_app(tmp_path/'api-home','x'*32)
    async with TestClient(TestServer(app)) as c:yield c

H={'Authorization':'Bearer '+'x'*32,'X-Studio-Client':'1'}
B='/api/apps/research-studio'

@pytest.mark.asyncio
async def test_api_authentication(client):
    r=await client.get(B+'/projects');assert r.status==401
    r=await client.get(B+'/health',headers=H);assert r.status==200
    assert (await r.json())['database']['integrity']=='ok'

@pytest.mark.asyncio
@pytest.mark.parametrize('headers',[{'Authorization':'Bearer '+'x'*32},{**H,'Origin':'https://evil.example'},{**H,'Host':'evil.example'}])
async def test_api_csrf_and_rebinding(client,headers):
    r=await client.post(B+'/projects',headers=headers,json={'title':'A','question':'Q','method':'computational','key':'create'})
    assert r.status==403

@pytest.mark.asyncio
@pytest.mark.parametrize('payload',['null','[]','{"x":NaN}','{"__proto__":{}}','{invalid','{"title":"\\ud800"}','{"\\udc00":"x"}'])
async def test_api_bad_json(client,payload):
    r=await client.post(B+'/projects',headers=H,data=payload);assert r.status==400

@pytest.mark.asyncio
async def test_api_full_state_persistence(client):
    d={'title':'A <script>bad()</script>','question':'Bounded question?','method':'computational','key':'create'}
    r=await client.post(B+'/projects',headers=H,json=d);assert r.status==200;pid=(await r.json())['project']['id']
    r=await client.post(B+'/command',headers=H,json={'project_id':pid,'action':'attempt.save','payload':{'phase':0,'content':'My actual explanation.'},'revision':0,'key':'save'})
    assert r.status==200
    r=await client.get(B+'/projects/'+pid,headers=H);snap=await r.json();assert snap['records'][0]['content']=='My actual explanation.'
    r=await client.get(B+'/projects/'+pid+'/export',headers=H);assert r.status==200
    with zipfile.ZipFile(io.BytesIO(await r.read())) as z:
        assert 'export-manifest.json' in z.namelist()
        assert not any('/attempt/' in n for n in z.namelist())
    r=await client.post(B+'/command',headers=H,json={'project_id':pid,'action':'note.save','payload':{'content':'Stale'},'revision':0,'key':'stale'})
    assert r.status==409

@pytest.mark.asyncio
async def test_api_request_size_cap(client):
    r=await client.post(B+'/projects',headers=H,data='x'*2_000_100)
    assert r.status==413

def test_a_record_body_missing_its_identity_or_a_field_still_exports(store,project,command):
    """id/kind are store columns; the copies inside the body are informational.

    An owner edit that deletes them -- or another field a view reads -- used to
    break snapshot, export, validation and the manuscript with a raw KeyError.
    Found by deleting every field of every record in turn (86 probes, 75 unlabelled
    outcomes before).
    """
    from backend.exports import project_zip,check_manuscript,manuscript_html
    command('source.save',{'title':'A paper','url':'https://example.org/p','access':'full_text','passage':'P.','location':'p1'})
    command('manuscript.save',{'section':'title','content':'A title'})
    snap=store.snapshot(project['id'])
    source=next(r for r in snap['records'] if r['kind']=='source')
    title=next(r for r in snap['records'] if r['kind']=='manuscript')
    with store.connection() as c:
        c.execute('BEGIN')
        c.execute('UPDATE records SET body=? WHERE id=?',(json.dumps({k:v for k,v in source.items() if k not in ('id','kind','created_at')}),source['id']))
        c.execute('UPDATE records SET body=? WHERE id=?',(json.dumps({k:v for k,v in title.items() if k!='section'}),title['id']))
        c.commit()
    damaged=store.snapshot(project['id'])
    assert all('id' in r and 'kind' in r for r in damaged['records']), 'the store columns win for identity'
    assert project_zip(store,project['id'])
    assert check_manuscript(damaged)['warnings'] is not None
    assert manuscript_html(damaged).startswith('<!doctype html>')

def test_a_wrong_typed_record_field_still_produces_the_export_and_manuscript(store,project,command):
    """A field that is not a string must not stop the export, validation or manuscript.

    The store is owner-editable, so a source title or a manuscript content left as
    an int (or a list) reached escape()/string concatenation and raised
    AttributeError/TypeError -- the export, the validation result and the rendered
    manuscript could not be produced at all. Found by sweeping every record field
    of every kind with a type-swapped value (76 probes, 7 failing views before).
    """
    from backend.exports import project_zip,check_manuscript,manuscript_html
    command('source.save',{'title':'A paper','url':'https://example.org/p','access':'full_text','passage':'P.','location':'p1'})
    command('manuscript.save',{'section':'title','content':'A title'})
    snap=store.snapshot(project['id'])
    source=next(r for r in snap['records'] if r['kind']=='source')
    title=next(r for r in snap['records'] if r['kind']=='manuscript')
    with store.connection() as c:
        c.execute('BEGIN')
        c.execute('UPDATE records SET body=? WHERE id=?',(json.dumps(dict(source,title=12345)),source['id']))
        c.execute('UPDATE records SET body=? WHERE id=?',(json.dumps(dict(title,content=['not','text'])),title['id']))
        c.commit()
    damaged=store.snapshot(project['id'])
    assert project_zip(store,project['id'])
    assert check_manuscript(damaged)['warnings'] is not None
    assert manuscript_html(damaged).startswith('<!doctype html>')

def test_a_snapshot_summary_names_a_record_missing_its_counted_field(store,project):
    """snapshot/records derive counts from owner-editable fields.

    A challenge suite without ``cases``, a document without ``pages``, a job or a
    plan without ``scope`` and an imported record without ``original`` each raised
    an unlabelled KeyError out of the snapshot and records list views. A damaged
    record must be named and degraded instead of blanking the whole list. Found by
    deleting every field of every summary-visible record kind (5 kinds, 15 probes).
    """
    import uuid
    from backend.transport import record_summary,snapshot_summary
    seeds=[('challenge_suite',{'cases':[{'id':'challenge-1'}]},'cases'),
           ('document',{'pages':['one page of text']},'pages'),
           ('job',{'scope':{'kind':'triage'}},'scope'),
           ('plan',{'scope':{'kind':'triage'}},'scope'),
           ('imported_record',{'original':{'id':'o1','kind':'note'}},'original')]
    with store.connection() as c:
        c.execute('BEGIN')
        for kind,body,field in seeds:
            damaged={k:v for k,v in body.items() if k!=field}
            c.execute('INSERT INTO records(id,project_id,kind,body,revision) VALUES(?,?,?,?,1)',(uuid.uuid4().hex,project['id'],kind,json.dumps(damaged)))
        c.commit()
    snap=snapshot_summary(store.snapshot(project['id']))
    labelled={r['kind'] for r in snap['records'] if r.get('_list_view',{}).get('damaged_fields')}
    assert labelled=={kind for kind,_,_ in seeds}, labelled
    # The raw per-record summary must be total too, not only via the snapshot.
    for r in store.record_page(project['id'],limit=50)['records']:
        if r['kind'] in {kind for kind,_,_ in seeds}:
            assert record_summary(r)['_list_view']['damaged_fields']

def test_a_record_without_a_timestamp_still_snapshots_the_route_window(store,project,command):
    """created_at lives in the owner-editable body.

    The dashboard snapshot call passes window=20, and that branch sorts records by
    created_at, so a record whose timestamp was deleted stopped GET
    /projects/{id} with an unlabelled KeyError (observed live as a 500). The sort
    now reads the field defensively.
    """
    from backend.transport import snapshot_summary
    command('note.save',{'content':'kept'})
    note=next(r for r in store.snapshot(project['id'])['records'] if r['kind']=='note')
    with store.connection() as c:
        c.execute('BEGIN')
        c.execute('UPDATE records SET body=? WHERE id=?',(json.dumps({k:v for k,v in note.items() if k!='created_at'}),note['id']))
        c.commit()
    page=snapshot_summary(store.snapshot(project['id'],window=20,focus_phase=None,focus_module=None))
    assert len(page['records'])==1 and page['truncated'] is False

def test_export_hashes_and_private_separation(store,project,command):
    import hashlib
    command('attempt.save',{'phase':0,'content':'A private learner attempt.'})
    command('source.save',{'title':'A paper','url':'https://example.org/p','access':'full_text','passage':'Do not redistribute this passage.','location':'Page 2'})
    public=project_zip(store,project['id']);private=project_zip(store,project['id'],True)
    with zipfile.ZipFile(io.BytesIO(public)) as z:
        m=json.loads(z.read('export-manifest.json'))
        for path,h in m['files'].items():assert hashlib.sha256(z.read(path)).hexdigest()==h
        assert all('attempt' not in n for n in z.namelist())
        source=next(n for n in z.namelist() if n.startswith('records/source/'));assert 'passage' not in json.loads(z.read(source))
    with zipfile.ZipFile(io.BytesIO(private)) as z:
        assert 'private-snapshot.json' in z.namelist()
        assert any('/attempt/' in n for n in z.namelist())

def test_archive_import_is_inert_and_idempotent(store,project,command):
    command('attempt.save',{'phase':0,'content':'An archived learner attempt.'})
    blob=project_zip(store,project['id'],True)
    with zipfile.ZipFile(io.BytesIO(blob)) as z:data=json.loads(z.read('private-snapshot.json'))
    a=archive_import(store,data,'import1');b=archive_import(store,data,'import1');assert a==b
    snap=store.snapshot(a['result']['project_id'])
    assert snap['project']['phase']==0 and not snap['project']['binding'] and snap['project']['active_policy'] is None
    assert all(r['kind']=='imported_record' for r in snap['records'])

def test_archive_tamper_rejected_before_creation(store,project):
    snap=store.snapshot(project['id']);data={'format':'research-studio-archive','version':1,'snapshot':snap,'snapshot_hash':'bad'}
    with pytest.raises(StudioError):archive_import(store,data,'bad-import')
    assert len(store.projects())==1

def test_manuscript_missing_sections_are_not_success(store,project):
    check=check_manuscript(store.snapshot(project['id']))
    assert len(check['warnings'])==6 and 'not semantic' in check['scope']

def test_export_readme_names_the_actual_exclusions(store,project,command):
    """The exported README must match what the archive really omits.

    A public export carries PUBLIC_KINDS only, so the README has to name the kinds an
    operator would otherwise expect to find (notes, execution plans) instead of the
    incomplete "learning records, model traces and candidate evaluations" list.
    """
    import io,zipfile
    from backend.exports import project_zip
    command('note.save',{'content':'A research note a public export omits.','kind':'research'})
    command('job.plan',{'kind':'sampling','spec':{'n_small':5,'n_large':20,'repetitions':5,'seed':7}})
    with zipfile.ZipFile(io.BytesIO(project_zip(store,project['id'],False))) as z:
        kinds={n.split('/')[1] for n in z.namelist() if n.startswith('records/')}
        readme=z.read('README.md').decode()
    assert 'note' not in kinds and 'plan' not in kinds and 'job' not in kinds
    assert 'export-manifest.json' in readme and 'notes' in readme and 'execution plans' in readme
    assert 'learning records (attempts, feedback, assessments)' in readme

@pytest.mark.asyncio
async def test_human_authority_not_taken_from_header(client):
    # Standalone authentication still required even when a request claims to be an operator.
    r=await client.post(B+'/command',headers={'X-Studio-Client':'1','X-Actor':'operator'},json={})
    assert r.status==401

@pytest.mark.asyncio
async def test_api_reports_a_foreign_studio_error_class(client,monkeypatch):
    """A second copy of StudioError must still report its real reason, not a 500.

    The host can hold more than one module object for an app, so the handler's
    ``except StudioError`` can miss an error raised through another copy. A live
    ``GET .../records?limit=200`` answered 500 internal_error for that reason.
    """
    class StudioError(Exception):
        def __init__(self,code,message,status=400):
            super().__init__(message);self.code,self.message,self.status=code,message,status
    from backend.store import Store
    def boom(self,*a,**k):raise StudioError('invalid_integer','limit must be an integer between 1 and 100.',400)
    monkeypatch.setattr(Store,'record_page',boom)
    r=await client.get(B+'/projects/abc123/records',headers=H)
    assert r.status==400
    assert await r.json()=={'error':'limit must be an integer between 1 and 100.','code':'invalid_integer'}

@pytest.mark.asyncio
async def test_api_unrecognized_error_stays_500_and_names_its_module(client,monkeypatch,caplog):
    # An error outside the StudioError contract must not be dressed up as a
    # bounded refusal; the log has to name the class's module to stay diagnosable.
    from backend.store import Store
    def boom(self,*a,**k):raise KeyError('no such column')
    monkeypatch.setattr(Store,'record_page',boom)
    with caplog.at_level(logging.ERROR,'research-studio'):
        r=await client.get(B+'/projects/abc123/records',headers=H)
    assert r.status==500 and (await r.json())['code']=='internal_error'
    assert 'builtins.KeyError' in caplog.text
