import asyncio
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pytest
from backend.store import Store
from backend.engine import Engine

@pytest.fixture
def store(tmp_path):return Store(tmp_path/'home')

@pytest.fixture
def project(store):return store.create('Study','Does increasing n reduce sampling variability?','computational','initial-create')['project']

@pytest.fixture
def command(store,project):
    engine=Engine(store);count=0
    def cmd(action,payload,**kw):
        nonlocal count
        count+=1;rev=store.snapshot(project['id'])['project']['revision']
        return engine.command(project['id'],action,payload,expected=kw.pop('expected',rev),key=kw.pop('key','cmd-'+str(count)),**kw)['result']
    return cmd
