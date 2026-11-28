"""New course wiring; source functions with isolated host services, no live tutor."""
import ast
import asyncio
import copy
import importlib.util
import json
from pathlib import Path
import sys
import types

import pytest
ROOT=Path(__file__).parents[1]

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
V=load('family_vocabulary',ROOT/'backend/course_catalog.py')
APP_AGENTS=('learning-hub-conductor','learning-hub-study-coach')
TUTOR_RESOURCES=['skill://~/.kiro/crew/skills/learning-hub/course-tutor/SKILL.md',
                 'skill://~/.kiro/crew/skills/learning-hub/learning-protocol/SKILL.md']


def test_eight_course_manifest_keeps_one_existing_app_and_ui_path():
 m=json.loads((ROOT/'app.json').read_text())
 assert m['name']=='learning-hub' and m['ui']['entry']=='index.mjs'
 assert set(m['mcpServers'])==set(V.COURSES)|{'conductor'} and len(m['agents'])==len(V.COURSES)+len(APP_AGENTS)
 assert {Path(p).stem for p in m['agents']}==set(V.COURSES)|set(APP_AGENTS)
 assert m['backend']['hooks']['routes']=='backend.gateway_routes:register_routes'
 conductor=m['mcpServers']['conductor']
 assert conductor.get('command')=='python3' and set(conductor)=={'command','args'}
 assert conductor['args']==['mcp/conductor.py'] or (len(conductor['args'])==1 and conductor['args'][0].endswith('/mcp/conductor.py'))
 for cid,entry in ((c,m['mcpServers'][c]) for c in V.COURSES):
  # prepare_install.py deliberately absolutizes the MCP entry point to the
  # installed root (docs/INSTALL_CANDIDATE_BOUNDARY.md), so the installed copy of
  # this manifest legitimately differs from the source-relative form. Accept
  # either, but require the same course-bound entry point and nothing else.
  args=list(entry.get('args',[]))
  assert entry.get('command')=='python3' and set(entry)=={'command','args'}
  assert args[:1]==['mcp/course.py'] or (len(args)==3 and args[0].endswith('/mcp/course.py'))
  assert args[-2:]==['--course',cid]


@pytest.mark.parametrize('cid',V.FAMILY_IDS)
def test_new_tutor_is_course_bound_without_general_execution(cid):
 spec=json.loads((ROOT/'agents'/f'{cid}.json').read_text())
 assert spec['tools']==spec['allowedTools']==['@learning-hub:'+cid]
 assert spec['includeMcpJson'] is False and spec['resources']==TUTOR_RESOURCES
 assert spec['prompt'].count('<!-- canonical-team-modes:v1 -->')==1
 assert spec['prompt'].count('<!-- /canonical-team-modes:v1 -->')==1
 for mode in ('## Teach me','## Build with me','## Execute and report'):
  assert mode in spec['prompt']


@pytest.mark.parametrize('cid',V.COURSES)
def test_actual_isolation_identity_recognizes_only_fixed_courses(monkeypatch,cid):
 monkeypatch.syspath_prepend(str(ROOT/'backend'))
 m=load('isolated_course_guard',ROOT/'backend/isolation.py')
 assert m.course_identity(cid)==('learning-hub--'+cid,'learning-hub:'+cid)
 with pytest.raises(m.IsolationError):m.course_identity('../private')


@pytest.mark.parametrize('cid',V.COURSES)
def test_actual_folder_helper_has_names_and_preserves_existing_rows(monkeypatch,cid):
 tree=ast.parse((ROOT/'backend/gateway_routes.py').read_text())
 function=next(n for n in tree.body if isinstance(n,ast.AsyncFunctionDef) and n.name=='_course_folder')
 ns={'COURSE_TITLES':V.COURSE_TITLES,'APP':'learning-hub','_FOLDER_LOCK':asyncio.Lock()}
 exec(compile(ast.Module(body=[function],type_ignores=[]),str(ROOT/'backend/gateway_routes.py'),'exec'),ns)
 rows=[{'id':'private','name':'Keep','owner_app':'other'}]
 class State:
  async def read_folders(self,fn):return fn(copy.deepcopy(rows))
 async def create(_state,**kwargs):
  r={'id':str(len(rows)),'name':kwargs['name'],'parent_id':kwargs.get('parent_id',''),
     'owner_app':kwargs['request_app'],'default_agent':kwargs.get('default_agent','')}
  rows.append(r);return r
 for name in ('kiro_crew','kiro_crew.dashboard'):
  m=types.ModuleType(name);m.__path__=[];monkeypatch.setitem(sys.modules,name,m)
 m=types.ModuleType('kiro_crew.dashboard.chat_folders');m.create_folder_record=create
 monkeypatch.setitem(sys.modules,m.__name__,m)
 async def run():
  state=State();agent='learning-hub--'+cid
  first=await ns['_course_folder'](None,state,cid,agent)
  again=await ns['_course_folder'](None,state,cid,agent)
  assert first==again and len(rows)==5
  assert rows[0]=={'id':'private','name':'Keep','owner_app':'other'}
  assert [row['name'] for row in rows[-4:]] == ['Learning Hub','Courses',V.COURSE_TITLES[cid],'Tutor chats']
  assert rows[-1]['name']=='Tutor chats' and rows[-1]['default_agent']==agent
 asyncio.run(run())


def test_mixed_protocol_version_cannot_partially_initialize_courses(tmp_path,monkeypatch):
 service=types.ModuleType('backend.service');service.COURSES=V.COURSES;service.load_hub=lambda:None
 monkeypatch.setitem(sys.modules,'backend.service',service)
 m=load('family_configure',ROOT/'configure.py')
 protocol=tmp_path/'protocol';(protocol/'scripts').mkdir(parents=True)
 (protocol/'scripts/learning_hub.py').write_text('''class LearningHub:
    def __init__(self,root): self.courses={'math-analysis':{}}
    def initialize(self,*args): raise AssertionError('must not modify any course')
''')
 state=protocol/'output/learner-workspaces/learning-hub';config=tmp_path/'config.json'
 with pytest.raises(ValueError,match='missing courses'):
  m.configure(protocol,state,'synthetic-learner',config)
 assert not config.exists() and not list(state.glob('*/.learning-state'))


def test_manifest_lists_windows_beside_macos_and_linux():
 # Round 2 (G11): the app suite and the SAPI narration route run on Windows.
 m=json.loads((ROOT/'app.json').read_text())
 assert m['platform']['os']==['macos','linux','windows']
