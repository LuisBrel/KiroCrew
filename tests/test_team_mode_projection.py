"""Temporary Git fixtures, not user checkouts or a running KiroCrew installation."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

P=Path(__file__).parents[1]/'tools/prepare_team_modes.py'
spec=importlib.util.spec_from_file_location('team_modes',P)
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
CONTRACT='# Modes\n## Teach me\nExplain.\n## Build with me\nCollaborate.\n## Execute and report\nVerify.\n'

def git(root,*args):
 return subprocess.run(['git','-C',str(root),*args],check=True,capture_output=True).stdout

def commit(root):
 git(root,'add','.');git(root,'commit','-qm','fixture')

@pytest.fixture
def repos(tmp_path):
 apps=tmp_path/'kirocrew_apps';apps.mkdir();git(apps,'init','-q');git(apps,'config','user.email','test@example.invalid');git(apps,'config','user.name','Fixture')
 git(apps,'remote','add','origin','https://github.com/nibelung-vault/kirocrew_apps.git')
 # The contract is committed in kirocrew_apps itself; no agents repository is read.
 (apps/'docs').mkdir();(apps/'docs/shared-team-working-modes.md').write_text(CONTRACT)
 # aws-operations is the canonical AWS agent source.
 aws={'name':'aws-agent','prompt':'AWS gates\n'+CONTRACT,'tools':['read-only-fixture'],'model':'auto'}
 awsraw=(json.dumps(aws)+'\n').encode()
 for app in M.APPS:
  r=apps/app;(r/'agents').mkdir(parents=True)
  data=awsraw if app=='aws-operations' else json.dumps({'name':'lead','prompt':'Original domain rules','tools':[], 'model':'auto','resources':[]}).encode()
  (r/'agents/lead.json').write_bytes(data)
  (r/'app.json').write_text(json.dumps({'name':app,'agents':['agents/lead.json'],'permissions':{'network':False,'spawn':False},'ui':{'entry':'dist/index.mjs'}}))
  (r/'.gitignore').write_text('.team-candidates/\ndata/private/\n')
  (r/'data/private').mkdir(parents=True);(r/'data/private/secret.txt').write_text('private-sentinel')
 commit(apps)
 return apps

@pytest.mark.parametrize('app',sorted(M.APPS))
def test_every_existing_team_gets_contract_without_new_tools_or_app(repos,app):
 apps=repos;before=git(apps,'rev-parse','HEAD')
 report,files=M.plan(apps,app)
 assert report['new_app_created'] is False and report['permissions_changed'] is False
 assert report['runtime_verified'] is False and report['installed'] is False
 output=json.loads(files['agents/lead.json']);original=json.loads((apps/app/'agents/lead.json').read_text())
 assert CONTRACT.rstrip() in output['prompt']
 assert {k:v for k,v in output.items() if k!='prompt'}=={k:v for k,v in original.items() if k!='prompt'}
 assert files['app.json']==(apps/app/'app.json').read_bytes()
 assert not any('private' in p for p in files)
 assert git(apps,'rev-parse','HEAD')==before


def test_projection_is_idempotent_and_refuses_discarding_later_text():
 once=M.project_prompt('Original',CONTRACT)
 assert once==M.project_prompt(once,CONTRACT)
 with pytest.raises(ValueError):M.project_prompt(once+'human text',CONTRACT)
 with pytest.raises(ValueError):M.project_prompt('Original'+M.MARKER,CONTRACT)
 assert M.project_prompt('Original\n'+CONTRACT,CONTRACT).count('## Teach me')==1


def test_preview_writes_nothing_and_output_never_overwrites(repos):
 apps=repos;app='venture-control'
 assert M.prepare(apps,app)['status']=='preview-only'
 assert not (apps/app/'.team-candidates').exists()
 report=M.prepare(apps,app,'test-candidate');path=Path(report['candidate'])
 assert not (path/'.incomplete').exists() and (path/'team-mode-provenance.json').is_file()
 assert not (path/'data/private').exists()
 with pytest.raises(FileExistsError):M.prepare(apps,app,'test-candidate')


@pytest.mark.parametrize('name',['../escape','/absolute','UPPER','','a/b'])
def test_output_name_cannot_escape(repos,name):
 with pytest.raises(ValueError):M.prepare(repos,'venture-control',name)


def test_dirty_app_source_is_not_packaged(repos):
 apps=repos;(apps/'venture-control/agents/lead.json').write_text('{}')
 with pytest.raises(ValueError,match='Commit'):M.plan(apps,'venture-control')


def test_aws_agent_is_canonical_and_passes_through(repos):
 apps=repos;p=apps/'aws-operations/agents/lead.json'
 report,files=M.plan(apps,'aws-operations')
 assert files['agents/lead.json']==p.read_bytes()
 spec=json.loads(p.read_text());spec['prompt']='AWS gates only';p.write_text(json.dumps(spec)+'\n');commit(apps)
 with pytest.raises(ValueError,match='shared mode contract'):M.plan(apps,'aws-operations')
 spec['prompt']='AWS gates\n'+CONTRACT;spec['name']='other-agent';p.write_text(json.dumps(spec)+'\n');commit(apps)
 with pytest.raises(ValueError,match='canonical aws-agent'):M.plan(apps,'aws-operations')
 spec['name']='aws-agent';p.write_text(json.dumps(spec)+'\n');commit(apps)
 (apps/'docs/shared-team-working-modes.md').write_text('');commit(apps)
 with pytest.raises(ValueError,match='incomplete'):M.plan(apps,'aws-operations')


def test_wrong_origin_and_unknown_app_refused(repos):
 apps=repos
 with pytest.raises(ValueError):M.plan(apps,'new-dashboard')
 git(apps,'remote','set-url','origin','https://github.com/other/kirocrew_apps.git')
 with pytest.raises(ValueError,match='origin'):M.plan(apps,'venture-control')


@pytest.mark.skipif(sys.platform=='win32',reason='Windows: creating a symlink needs the '
 'SeCreateSymbolicLinkPrivilege (WinError 1314) that a normal user session lacks')
def test_symlinked_source_is_not_copied(repos,tmp_path):
 apps=repos;(apps/'venture-control/linked').symlink_to(tmp_path);commit(apps)
 with pytest.raises(ValueError,match='link'):M.plan(apps,'venture-control')


def test_duplicate_agent_names_refused(repos):
 apps=repos;r=apps/'venture-control';(r/'agents/second.json').write_bytes((r/'agents/lead.json').read_bytes())
 p=r/'app.json';m=json.loads(p.read_text());m['agents'].append('agents/second.json');p.write_text(json.dumps(m));commit(apps)
 with pytest.raises(ValueError,match='duplicated'):M.plan(apps,'venture-control')


@pytest.mark.skipif(sys.platform=='win32',reason='Windows: NTFS has no POSIX permission '
 'bits, so chmod(0o755) cannot set or preserve the executable mode')
def test_executable_mode_preserved(repos):
 apps=repos;p=apps/'venture-control/script.sh';p.write_text('#!/bin/sh\nexit 0\n');p.chmod(0o755);commit(apps)
 result=M.prepare(apps,'venture-control','executable-test')
 assert Path(result['candidate'],'script.sh').stat().st_mode & 0o777 == 0o755
