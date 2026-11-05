"""The public CLI remains read-only and validates bounded input."""
import json
from pathlib import Path
import subprocess
import sys
import pytest

ROOT = Path(__file__).parents[1]
CLI = ROOT/'workspace/cli.py'

def call(*args):
    return subprocess.run([sys.executable,str(CLI),*map(str,args)],capture_output=True,text=True,timeout=10)

def test_layout_cli_never_applies(tmp_path):
    layout=json.loads((ROOT/'workspace/layout.v1.json').read_text());registered={}
    for n in layout['nodes']:registered.setdefault(n['app'],set()).add(n['agent'])
    a=tmp_path/'snapshot.json';b=tmp_path/'registered.json'
    a.write_text('[]');b.write_text(json.dumps({k:sorted(v) for k,v in registered.items()}))
    result=call('layout','--snapshot',a,'--registered',b)
    assert result.returncode==0
    data=json.loads(result.stdout);assert data['status']=='preview-only' and data['write_authorized'] is False
    assert len(data['plan']['after'])==20 and a.read_text()=='[]'

def test_missing_json_is_error_not_success(tmp_path):
    result=call('coverage','--inventory',tmp_path/'missing','--evidence',tmp_path/'missing')
    assert result.returncode==2 and json.loads(result.stdout)['write_authorized'] is False

@pytest.mark.parametrize('bad',[False,[],{'app':True},{'app':['duplicate','duplicate']}])
def test_bad_registration_is_not_assumed(tmp_path,bad):
    a=tmp_path/'a.json';b=tmp_path/'b.json';a.write_text('[]');b.write_text(json.dumps(bad))
    result=call('layout','--snapshot',a,'--registered',b)
    assert result.returncode==2 and json.loads(result.stdout)['status']=='blocked'

def test_no_apply_cli_exists():
    result=call('apply')
    assert result.returncode==2


def _registered(tmp_path):
    layout=json.loads((ROOT/'workspace/layout.v1.json').read_text());registered={}
    for n in layout['nodes']:registered.setdefault(n['app'],set()).add(n['agent'])
    path=tmp_path/'registered.json';path.write_text(json.dumps({k:sorted(v) for k,v in registered.items()}))
    return path

def test_layout_cli_accepts_the_anchor_the_plan_asks_for(tmp_path):
    # An existing person-owned "Venture" folder (for example one made by the
    # session-folders setup) must be anchored, not duplicated. The plan says
    # "select an explicit anchor"; the CLI must be able to supply one.
    snapshot=tmp_path/'snapshot.json'
    snapshot.write_text(json.dumps([{'id':'person-venture','name':'Venture','parent_id':''}]))
    blocked=call('layout','--snapshot',snapshot,'--registered',_registered(tmp_path))
    assert blocked.returncode==2 and 'select an explicit anchor for venture' in blocked.stdout
    anchors=tmp_path/'anchors.json';anchors.write_text(json.dumps({'venture':'person-venture'}))
    result=call('layout','--snapshot',snapshot,'--registered',_registered(tmp_path),'--anchors',anchors)
    assert result.returncode==0, result.stdout
    after=json.loads(result.stdout)['plan']['after']
    assert [r['id'] for r in after if r['name']=='Venture']==['person-venture']
    assert sum(r['name']=='Venture' for r in after)==1
