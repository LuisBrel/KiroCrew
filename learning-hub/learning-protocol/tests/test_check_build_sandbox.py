import importlib.util
import io
from pathlib import Path
import subprocess
from types import SimpleNamespace
import pytest

path=Path(__file__).resolve().parents[1]/'scripts/check_build.py'
spec=importlib.util.spec_from_file_location('isolated_build_check',path)
check=importlib.util.module_from_spec(spec);spec.loader.exec_module(check)


def test_pytest_uses_fresh_cleaned_sandbox(monkeypatch):
    paths=[]
    def execute(command,**kwargs):
        assert '--basetemp' in command
        path=Path(command[command.index('--basetemp')+1]);paths.append(path)
        assert path.parent.is_dir() and not path.exists()
        path.mkdir();(path/'only-test-data').write_text('fixture')
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(check.subprocess,'run',execute)
    assert check.run_stage('core',['python','-m','pytest','tests'],Path.cwd(),io.StringIO())==0
    assert check.run_stage('core',['python','-m','pytest','tests'],Path.cwd(),io.StringIO())==0
    assert paths[0]!=paths[1] and all(not p.parent.exists() for p in paths)


def test_timeout_still_removes_only_owned_sandbox(monkeypatch):
    paths=[]
    def timed_out(command,**kwargs):
        paths.append(Path(command[-1]).parent)
        raise subprocess.TimeoutExpired(command,1)
    monkeypatch.setattr(check.subprocess,'run',timed_out)
    with pytest.raises(subprocess.TimeoutExpired):
        check.run_stage('portable',['python','-m','pytest','tests'],Path.cwd(),io.StringIO())
    assert paths and not paths[0].exists()


def test_non_pytest_command_is_not_rewritten(monkeypatch):
    observed=[]
    def execute(command,**kwargs):observed.extend(command);return SimpleNamespace(returncode=7)
    monkeypatch.setattr(check.subprocess,'run',execute)
    command=['python','tools/build_doctor.py']
    assert check.run_stage('doctor',command,Path.cwd(),io.StringIO())==7
    assert observed==command
