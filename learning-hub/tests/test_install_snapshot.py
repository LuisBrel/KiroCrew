"""Real filesystem candidate tests with synthetic private data and no live host."""
from __future__ import annotations
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import types

import pytest
from host_caps import chmod_posix, mkfifo, symlink_to

ROOT = Path(__file__).parents[1]
COURSES = ('math-analysis', 'computer-vision', 'statistics', 'artificial-intelligence',
           'german', 'python', 'cloud-computing', 'interdisciplinary-knowledge', 'communication-business')


@pytest.fixture
def context(tmp_path, monkeypatch):
    service = types.ModuleType('backend.service')
    service.COURSES = COURSES
    monkeypatch.setitem(sys.modules, 'backend.service', service)
    spec = importlib.util.spec_from_file_location('candidate_under_test', ROOT/'prepare_install.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    source = tmp_path/'source'
    (source/'agents').mkdir(parents=True)
    (source/'backend').mkdir()
    (source/'backend/course_catalog.py').write_text('COURSES = ()\n')
    (source/'mcp').mkdir()
    (source/'mcp/course.py').write_text('# synthetic entrypoint\n')
    (source/'mcp/conductor.py').write_text('# synthetic conductor entrypoint\n')
    manifest = {'name': 'learning-hub', 'agents': [f'agents/{c}.json' for c in COURSES]
                + [f'agents/{a}.json' for a in module.APP_AGENTS],
                'ui': {'entry':'index.mjs'}, 'permissions': {'storage':True}}
    (source/'app.json').write_text(json.dumps(manifest))
    for c in COURSES:
        (source/'agents'/f'{c}.json').write_text(json.dumps({
            'name':c, 'prompt':'Synthetic course rules', 'model':'auto', 'includeMcpJson':False,
            'tools':['@learning-hub:'+c], 'allowedTools':['@learning-hub:'+c], 'resources':[]}))
    for a, scope in module.APP_AGENTS.items():
        (source/'agents'/f'{a}.json').write_text(json.dumps({
            'name':a, 'prompt':'Synthetic app agent', 'model':'auto', 'includeMcpJson':False,
            'tools':list(scope['tools']), 'allowedTools':list(scope['allowedTools']), 'resources':[]}))
    ambient = tmp_path/'ambient.json'
    ambient.write_text(json.dumps({'mcpServers': {'external': {'command':'never-run',
                                   'env': {'SECRET':'synthetic-secret'}}}}))
    destination = source/'data/candidate'
    installed = tmp_path/'installed/learning-hub'
    return types.SimpleNamespace(m=module, src=source, dest=destination,
                                 installed=installed, ambient=ambient, tmp=tmp_path)


def prepare(c):
    return c.m.prepare(c.src, c.dest, c.installed, c.ambient)


def test_all_eight_courses_and_hashes_without_activation(context):
    c=context
    before={str(p.relative_to(c.src)):p.read_bytes() for p in c.src.rglob('*') if p.is_file()}
    a=c.ambient.read_bytes()
    result=prepare(c)
    assert result['course_count']==9 and result['activated'] is False
    assert not c.installed.exists() and c.ambient.read_bytes()==a
    assert not (c.dest/'.incomplete').exists()
    manifest=json.loads((c.dest/'app.json').read_text())
    assert manifest['permissions']=={'storage':True}
    assert manifest['ui']['entry']=='index.mjs'
    assert set(manifest['mcpServers'])==set(COURSES)|{'conductor'}
    for course in COURSES:
        spec=json.loads((c.dest/'agents'/f'{course}.json').read_text())
        assert spec['name']=='learning-hub--'+course
        assert spec['tools']==spec['allowedTools']==['@learning-hub:'+course]
        assert 'synthetic-secret' not in json.dumps(spec)
        assert 'never-run' not in json.dumps(spec)
        assert len(spec['mcpServers'])==10  # 8 other courses + conductor + 1 ambient, all disabled
        assert all(x['disabled'] is True for x in spec['mcpServers'].values())
        assert manifest['mcpServers'][course]['args']==[str(c.installed/'mcp/course.py'),'--course',course]
    receipt=json.loads((c.dest/'install-candidate-provenance.json').read_text())
    assert receipt['runtime_verified'] is False and receipt['host_configuration_changed'] is False
    for rel, digest in receipt['output_hashes'].items():
        assert hashlib.sha256((c.dest/rel).read_bytes()).hexdigest()==digest
    assert before=={rel:(c.src/rel).read_bytes() for rel in before}


@pytest.mark.parametrize('kind',['file','directory','broken','fifo'])
def test_external_or_special_source_cannot_be_copied(context,kind):
    c=context
    private=c.tmp/'private';private.mkdir();(private/'secret.txt').write_text('SYNTHETIC PRIVATE')
    if kind=='file': symlink_to(c.src/'alias', private/'secret.txt')
    elif kind=='directory': symlink_to(c.src/'alias', private, target_is_directory=True)
    elif kind=='broken': symlink_to(c.src/'alias', private/'missing')
    else: mkfifo(c.src/'alias')
    with pytest.raises(ValueError): prepare(c)
    assert not c.dest.exists()
    assert (private/'secret.txt').read_text()=='SYNTHETIC PRIVATE'


@pytest.mark.parametrize('name',['data','output','.team-candidates','node_modules','.env','.env.local'])
def test_ignored_private_material_stays_out(context,name):
    c=context
    if name.startswith('.env'): (c.src/name).write_text('SYNTHETIC PRIVATE')
    else:
        (c.src/name).mkdir()
        (c.src/name/'private.txt').write_text('SYNTHETIC PRIVATE')
    prepare(c)
    assert not (c.dest/name).exists()


@pytest.mark.parametrize('value',[[],None,True,{}, {'mcpServers':[]}, {'mcpServers':{'x':[]}},
                                  {'mcpServers':{'':{}}}, {'mcpServers':{'x\u200b':{}}}])
def test_bad_ambient_registry_fails_before_output(context,value):
    c=context;c.ambient.write_text(json.dumps(value))
    with pytest.raises(ValueError): prepare(c)
    assert not c.dest.exists()


def test_missing_ambient_is_unknown_not_empty(context):
    c=context;c.ambient.unlink()
    with pytest.raises(ValueError,match='missing'): prepare(c)
    assert not c.dest.exists()


def test_symlinked_ambient_registry_is_refused(context):
    c=context;p=c.tmp/'other.json';p.write_bytes(c.ambient.read_bytes());c.ambient.unlink();symlink_to(c.ambient, p)
    with pytest.raises(ValueError,match='symlink'):prepare(c)
    assert not c.dest.exists()


@pytest.mark.parametrize('problem',['file-size','total-size','entries','ambient-size'])
def test_resource_bounds_are_enforced(context,monkeypatch,problem):
    c=context
    monkeypatch.setattr(c.m,{'file-size':'MAX_FILE','total-size':'MAX_TOTAL','entries':'MAX_ENTRIES','ambient-size':'MAX_AMBIENT'}[problem],1)
    with pytest.raises(ValueError): prepare(c)
    assert not c.dest.exists()


@pytest.mark.parametrize('problem',['name','list','missing-agent','duplicate-agent','missing-entry'])
def test_manifest_preflight_is_complete_before_copy(context,problem):
    c=context;p=c.src/'app.json';m=json.loads(p.read_text())
    if problem=='name':m['name']='other'
    elif problem=='list':m['agents']=None
    elif problem=='missing-agent':(c.src/m['agents'][0]).unlink()
    elif problem=='duplicate-agent':m['agents'][0]=m['agents'][1]
    elif problem=='missing-entry':(c.src/'mcp/course.py').unlink()
    p.write_text(json.dumps(m))
    with pytest.raises((ValueError,KeyError)):prepare(c)
    assert not c.dest.exists()


@pytest.mark.parametrize('field,value',[('name','foreign'),('tools',['execute_bash']),
    ('allowedTools',['*']),('resources',['global']),('hooks',{'run':'x'}),('includeMcpJson',True)])
def test_tutor_privileges_are_not_silently_admitted(context,field,value):
    c=context;p=c.src/'agents/python.json';s=json.loads(p.read_text());s[field]=value;p.write_text(json.dumps(s))
    with pytest.raises(ValueError,match='scope'):prepare(c)
    assert not c.dest.exists()


def test_namespaced_source_tutor_can_be_reprepared(context):
    c=context;p=c.src/'agents/python.json';s=json.loads(p.read_text());s['name']='learning-hub--python';p.write_text(json.dumps(s))
    prepare(c)
    assert (c.dest/'agents/python.json').exists()


def test_existing_output_never_overwritten(context):
    c=context;c.dest.mkdir(parents=True);(c.dest/'keep').write_text('KEEP')
    with pytest.raises(ValueError,match='already exists'):prepare(c)
    assert (c.dest/'keep').read_text()=='KEEP'


def test_source_with_incomplete_marker_is_never_accepted(context):
    c=context;(c.src/'.incomplete').write_text('FAILED')
    with pytest.raises(ValueError,match='completed'):prepare(c)
    assert not c.dest.exists()


def test_destination_symlink_escape_is_refused(context):
    c=context;symlink_to(c.src/'data', c.tmp/'outside', target_is_directory=True)
    with pytest.raises(ValueError):prepare(c)
    assert not (c.tmp/'outside').exists()


def test_output_error_leaves_explicit_incomplete_marker(context,monkeypatch):
    c=context;original=Path.open
    def failing(path,mode='r',*args,**kwargs):
        if mode=='xb' and path.name=='app.json':raise OSError('simulated write failure')
        return original(path,mode,*args,**kwargs)
    monkeypatch.setattr(Path,'open',failing)
    with pytest.raises(OSError):prepare(c)
    assert (c.dest/'.incomplete').exists()
    assert not c.installed.exists()
    with pytest.raises(ValueError,match='already exists'):prepare(c)


def test_receipt_regeneration_has_no_stale_self_digest(context):
    c=context;(c.src/'install-candidate-provenance.json').write_text('{"old":"receipt"}')
    prepare(c)
    r=json.loads((c.dest/'install-candidate-provenance.json').read_text())
    assert 'install-candidate-provenance.json' not in r['output_hashes']


def test_executable_mode_is_retained(context):
    c=context;p=c.src/'script.sh';p.write_text('#!/bin/sh\nexit 0\n');chmod_posix(p, 0o755)
    prepare(c)
    assert (c.dest/'script.sh').stat().st_mode & 0o777 == 0o755


def test_source_change_during_snapshot_blocks_publication(context,monkeypatch):
    c=context;original=c.m._read;seen=[]
    def raced(path,cap):
        result=original(path,cap)
        if path.is_relative_to(c.src):
            if len(seen)==1:
                seen[0].write_bytes(seen[0].read_bytes()+b' ')
            seen.append(path)
        return result
    monkeypatch.setattr(c.m,'_read',raced)
    with pytest.raises(ValueError,match='changed'):prepare(c)
    assert not c.dest.exists()


def test_file_replacement_between_stat_and_open_is_refused(context,monkeypatch):
    c=context;original=c.m.os.open;changed=[]
    def raced(path,flags,*args,**kwargs):
        path=Path(path)
        if path.is_relative_to(c.src) and not changed:
            path.write_bytes(path.read_bytes()+b' ')
            changed.append(path)
        return original(path,flags,*args,**kwargs)
    monkeypatch.setattr(c.m.os,'open',raced)
    with pytest.raises(ValueError,match='changed while opening'):prepare(c)
    assert not c.dest.exists()


def test_file_change_while_it_is_being_read_is_refused(context,monkeypatch):
    """A file that grows between the open and the end of its read is refused by the read guard.

    The descriptor is compared with itself (fstat before and after the read), so this holds
    on Windows too, where lstat and fstat report st_ctime from different clocks."""
    c=context;real_open,real_fdopen=c.m.os.open,c.m.os.fdopen;paths={};changed=[]
    def opened(path,flags,*args):
        fd=real_open(path,flags,*args);paths[fd]=Path(path);return fd
    class Racing:
        def __init__(self,stream,path):self.stream,self.path=stream,path
        def __enter__(self):return self
        def __exit__(self,*exc):return self.stream.__exit__(*exc)
        def fileno(self):return self.stream.fileno()
        def read(self,size):
            data=self.stream.read(size)
            if not changed and self.path.is_relative_to(c.src):
                with self.path.open('ab') as other:other.write(b' ')
                changed.append(self.path)
            return data
    monkeypatch.setattr(c.m.os,'open',opened)
    monkeypatch.setattr(c.m.os,'fdopen',lambda fd,*a,**k:Racing(real_fdopen(fd,*a,**k),paths.get(fd,c.tmp)))
    with pytest.raises(ValueError,match='changed while reading'):prepare(c)
    assert changed and not c.dest.exists()
