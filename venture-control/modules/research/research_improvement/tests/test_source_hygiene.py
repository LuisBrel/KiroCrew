"""Staged Git fixtures only. No modifications to real repositories or hooks."""
from pathlib import Path
import subprocess
import sys
import pytest
sys.path.insert(0,str(Path(__file__).parents[1]))
import source_hygiene as H

@pytest.mark.parametrize('path',[
    'runs/result.json','model.safetensors','model.pt','archive.tar.xz',
    'measurement.json.gz.b64.part00','.env','checkpoints/small.json','weights.gguf',
])
def test_heavy_and_runtime_files_refused_even_when_small(path):
    assert H.inspect_entries([{'path':H.SCOPE+'/'+path,'mode':'100644','bytes':20}])

def test_regular_code_and_small_docs_allowed():
    assert H.inspect_entries([{'path':H.SCOPE+'/reporting.py','mode':'100644','bytes':1024}])==[]

def test_link_and_oversized_source_refused():
    assert H.inspect_entries([{'path':H.SCOPE+'/link.py','mode':'120000','bytes':50}])
    assert H.inspect_entries([{'path':H.SCOPE+'/encoded.py','mode':'100644','bytes':H.MAX_SOURCE_BYTES+1}])

def test_actual_staged_git_objects_checked_without_commit(tmp_path):
    def git(*a):return subprocess.run(['git','-C',str(tmp_path),*a],check=True,capture_output=True).stdout
    git('init','-q')
    folder=tmp_path/H.SCOPE;folder.mkdir(parents=True)
    (folder/'code.py').write_text('x=1\n');git('add','.')
    before=git('status','--porcelain');assert H.check(tmp_path)['status']=='passed'
    assert git('status','--porcelain')==before
    (folder/'model.safetensors').write_bytes(b'synthetic-small-file');git('add','.')
    assert H.check(tmp_path)['status']=='blocked'

def test_empty_repo_is_not_a_successful_scan(tmp_path):
    subprocess.run(['git','init','-q',str(tmp_path)],check=True)
    with pytest.raises(ValueError):H.check(tmp_path)
