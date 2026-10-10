import json
import os
from pathlib import Path
import subprocess
import pytest
from tests.host_caps import symlink_to
from tools import retire_learning_worktrees as tool
from tools.retire_learning_worktrees import inspect,retire


def setup_repo(tmp_path):
    root=tmp_path/'repo';root.mkdir()
    def run(*args):return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
    run('init','-q');run('config','user.name','Local Test');run('config','user.email','test@example.invalid')
    (root/'.gitignore').write_text('private.dat\n.venv/\n')
    (root/'source.txt').write_text('Committed source')
    run('add','.');run('commit','-qm','fixture')
    old=tmp_path/'learning-protocol-old';run('worktree','add','--detach',str(old),'HEAD')
    return root,old,run('rev-parse','HEAD')+'\trefs/tags/kept'


def test_primary_and_unretained_worktree_cannot_be_deleted(tmp_path):
    root,old,refs=setup_repo(tmp_path)
    with pytest.raises(ValueError):inspect(root,root,refs)
    with pytest.raises(ValueError):inspect(root,old,'')
    assert root.exists() and old.exists()


def test_dirty_source_or_untracked_file_blocks_cleanup(tmp_path):
    root,old,refs=setup_repo(tmp_path)
    (old/'source.txt').write_text('Uncommitted work')
    with pytest.raises(ValueError):inspect(root,old,refs)
    assert old.exists()


def test_ignored_private_data_is_hashed_and_preserved_before_removal(tmp_path):
    import tarfile
    root,old,refs=setup_repo(tmp_path)
    (old/'private.dat').write_bytes(b'personal fixture, never uploaded')
    (old/'.venv').mkdir();(old/'.venv'/'generated-cache').write_bytes(b'regenerable')
    record=inspect(root,old,refs)
    assert len(record['files'])==1 and record['regenerable_cache_files']==1
    result=retire(root,record,root/'archives')
    assert result['removed'] and result['archive_verified'] and root.exists()
    with tarfile.open(result['archive']) as archive:
        assert archive.extractfile('private.dat').read()==b'personal fixture, never uploaded'
    assert not old.exists()


def test_changed_ignored_data_blocks_removal_after_archive(tmp_path):
    root,old,refs=setup_repo(tmp_path)
    (old/'private.dat').write_text('first')
    record=inspect(root,old,refs)
    (old/'private.dat').write_text('changed')
    with pytest.raises(ValueError):retire(root,record,root/'archives')
    assert old.exists()


def test_unregistered_directory_is_refused(tmp_path):
    """A folder that merely has the right name is not a worktree of this repository."""
    root,old,refs=setup_repo(tmp_path)
    stray=tmp_path/'learning-protocol-stray';stray.mkdir()
    with pytest.raises(ValueError,match='explicitly selected'):inspect(root,stray,refs)
    assert stray.exists()


def test_running_processes_are_listed_on_this_host():
    """The active-executable guard needs every process with its executable; this one included."""
    mine=[command for pid,command in tool._running_commands() if pid==str(os.getpid())]
    executable=mine[0] if os.name=='nt' else mine[0].split()[0]
    assert len(mine)==1 and 'python' in Path(executable).name.lower(), mine


def test_an_executable_running_from_the_worktree_blocks_removal(tmp_path,monkeypatch):
    root,old,refs=setup_repo(tmp_path)
    (old/'private.dat').write_text('keep')
    record=inspect(root,old,refs)
    inside=str(Path(record['path'])/'.venv'/'bin'/'python')
    monkeypatch.setattr(tool,'_running_commands',lambda:[('4242',inside+' -m server')])
    with pytest.raises(ValueError,match='PID 4242'):retire(root,record,root/'archives')
    assert old.exists() and (old/'private.dat').read_text()=='keep'


def test_cli_accepts_the_primary_root_and_plans_a_dry_run(tmp_path,monkeypatch,capsys):
    """main() compared git's --show-toplevel (C:/forward/slashes on Windows) with str(root)
    as strings, so the CLI refused every root there before planning anything."""
    root,old,refs=setup_repo(tmp_path)
    real=tool.git
    # ls-remote is the only network call; answer it locally, run every other git for real.
    monkeypatch.setattr(tool,'git',lambda where,*args:refs if args[:1]==('ls-remote',) else real(where,*args))
    monkeypatch.setattr('sys.argv',['retire_learning_worktrees.py',str(old),'--root',str(root)])
    tool.main()
    out=json.loads(capsys.readouterr().out)
    assert out['applied'] is False and out['worktrees'][0]['commit']==refs.split('\t')[0]
    assert old.exists()


def test_cli_refuses_a_root_that_is_not_the_top_level(tmp_path,monkeypatch):
    root,old,refs=setup_repo(tmp_path)
    (root/'sub').mkdir()
    monkeypatch.setattr('sys.argv',['retire_learning_worktrees.py',str(old),'--root',str(root/'sub')])
    with pytest.raises(SystemExit):tool.main()
    assert old.exists()


def test_symlink_destination_is_rejected(tmp_path):
    root,old,refs=setup_repo(tmp_path)
    alias=tmp_path/'learning-protocol-alias';symlink_to(alias, old, target_is_directory=True)
    with pytest.raises(ValueError):inspect(root,alias,refs)
