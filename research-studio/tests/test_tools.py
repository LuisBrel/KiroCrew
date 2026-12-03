import asyncio
import importlib.util
import json
import sys
import zipfile
from pathlib import Path

import pytest
from backend.common import StudioError, read_limited
from backend.jobs import Jobs

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('rs_data', ROOT/'tools/data.py')
data = importlib.util.module_from_spec(spec); spec.loader.exec_module(data)
spec = importlib.util.spec_from_file_location('rs_doctor', ROOT/'tools/doctor.py')
doctor = importlib.util.module_from_spec(spec); spec.loader.exec_module(doctor)


def test_package_doctor_manifest_and_resources():
    result = doctor.check_package()
    assert result['ok'], result['failures']
    assert not result['live_host_verified']


def test_backup_restore_preserves_records_without_authority(store, project, command, tmp_path):
    command('attempt.save', {'phase': 0, 'content': 'Private learner content.'})
    (Path(project['workspace'])/'code/example.py').write_text('print(1)\n')
    archive = tmp_path/'private.zip'
    result = data.backup(store.root, archive)
    assert result['private']
    home = tmp_path/'restored'
    data.restore(archive, home)
    from backend.store import Store
    restored = Store(home)
    snapshot = restored.snapshot(project['id'])
    assert snapshot['project']['workspace'] == str(home/'projects'/project['id'])
    assert snapshot['project']['binding'] == {}
    assert snapshot['project']['active_policy'] is None
    assert snapshot['records'][0]['content'] == 'Private learner content.'
    assert (home/'projects'/project['id']/'code/example.py').read_text() == 'print(1)\n'
    assert restored.verify()['integrity'] == 'ok'
    with pytest.raises(StudioError): data.restore(archive, home)


@pytest.mark.asyncio
async def test_backup_requires_stopped_controller(store, tmp_path):
    jobs = Jobs(store)
    try:
        with pytest.raises(StudioError, match='Another controller'):
            data.backup(store.root, tmp_path/'private.zip')
    finally: await jobs.close()


def test_backup_does_not_follow_symlinks(store, project, tmp_path):
    outside = tmp_path/'secret.txt'; outside.write_text('PRIVATE')
    link = Path(project['workspace'])/'linked'
    try: link.symlink_to(outside)
    except OSError: pytest.skip('This test host cannot create symlinks.')
    with pytest.raises(StudioError, match='symlink'):
        data.backup(store.root, tmp_path/'backup.zip')
    assert not (tmp_path/'backup.zip').exists()


@pytest.mark.parametrize('name', ['../outside', '/absolute', 'projects/../../outside', 'projects/a\\b', 'projects/C:evil', 'other/file'])
def test_restore_path_contract(name):
    assert not data.valid_name(name)


@pytest.mark.asyncio
async def test_chunked_bodies_are_read_completely():
    class Stream:
        async def iter_chunked(self, _):
            for chunk in (b'{"x":', b'"second', b' packet"}'):
                await asyncio.sleep(0)
                yield chunk
    assert json.loads(await read_limited(Stream(), 100)) == {'x': 'second packet'}
    with pytest.raises(StudioError): await read_limited(Stream(), 5)


def test_installer_preview_is_non_mutating(tmp_path):
    import subprocess
    result = subprocess.run([sys.executable, str(ROOT/'tools/install.py')], capture_output=True, text=True, timeout=20)
    assert result.returncode == 0 and 'No changes made.' in result.stdout

@pytest.mark.parametrize('name', ['projects/CON', 'projects/con.txt', 'projects/a.', 'projects/a ', 'projects/<bad>', 'projects/a\x01b'])
def test_restore_refuses_nonportable_names(name):
    assert not data.valid_name(name)


def test_doctor_validation_is_not_disabled_by_optimization():
    import subprocess
    program = "import sys;sys.path.insert(0,'tools');from doctor import enforce;enforce(False,'must refuse')"
    result = subprocess.run([sys.executable, '-O', '-c', program], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode != 0 and 'must refuse' in result.stderr


def test_agent_guidance_is_present_without_declared_mcp_tools():
    for path in (ROOT/'agents').glob('*.json'):
        profile = json.loads(path.read_text())
        if profile['name']=='rs-mentor':
            assert 'in-app curriculum' in profile['prompt']
            assert 'On a greeting' in profile['prompt']
        elif profile['name']=='research-studio-conductor':
            for phrase in ('Learn by doing','Assisted research','Autonomous research','You have no tools',
                           'Never claim that you saved, approved, ran','untrusted data','On a greeting'):
                assert phrase in profile['prompt'],phrase
            manifest=json.loads((ROOT/'app.json').read_text())
            assert profile['resources']==['skill://~/.kiro/crew/skills/research-studio/'+s.split('/')[-1]+'/SKILL.md' for s in manifest['skills']]
            assert profile['permissions']=={'rules':[{'capability':'all','match':['*'],'effect':'deny'}]}
        else:
            assert 'Original method guidance' in profile['prompt']
        assert profile['tools'] == [] and not profile.get('mcpServers')


def test_release_is_deterministic_and_refuses_private_or_modified_files(tmp_path):
    from tools.release import refresh,build,inventory
    root=tmp_path/'app';root.mkdir();(root/'app.json').write_text('{"name":"research-studio"}')
    refresh(root)
    a=build(tmp_path/'a.zip',root);b=build(tmp_path/'b.zip',root)
    assert a['sha256']==b['sha256']
    (root/'app.json').write_text('changed')
    with pytest.raises(ValueError,match='stale'):build(tmp_path/'stale.zip',root)
    (root/'studio.sqlite3').write_bytes(b'PRIVATE')
    with pytest.raises(ValueError,match='private'):inventory(root)

def test_standalone_entrypoint_names_the_module_form_instead_of_traceback():
    """The documented way to run the standalone server is the module form.

    ``python backend/server.py`` cannot resolve the package its relative import
    needs, so it used to fail with a bare "attempted relative import with no known
    parent package". Every documented/tested invocation (START_HERE.md,
    tools/capture_ui.py, tests/test_browser.py) already uses ``-m backend.server``,
    so the file form must name that instead of leaking an import traceback.
    """
    import subprocess,sys
    root=Path(__file__).resolve().parents[1]
    direct=subprocess.run([sys.executable,str(root/'backend/server.py'),'--help'],cwd=root,capture_output=True,text=True,timeout=60)
    assert direct.returncode!=0
    assert 'python -m backend.server' in (direct.stdout+direct.stderr)
    assert 'relative import' not in (direct.stdout+direct.stderr)
    module=subprocess.run([sys.executable,'-m','backend.server','--help'],cwd=root,capture_output=True,text=True,timeout=60)
    assert module.returncode==0 and '--home' in module.stdout and '--port' in module.stdout


def test_encrypted_backup_cli_explains_a_missing_terminal(monkeypatch,capsys,tmp_path):
    """`--encrypted` without a terminal must name the requirement, not raise EOFError.

    Observed: running the encrypted backup from a pipe/cron produced a raw
    ``EOFError`` traceback from ``getpass``, which says nothing about what to do.
    """
    import getpass
    from backend import backup_crypto
    from tools import data as data_tool
    monkeypatch.setattr(sys,'argv',['data.py','backup','--home',str(tmp_path),'--output',str(tmp_path/'x.rsb'),'--encrypted'])
    monkeypatch.setattr(backup_crypto, 'require_available', lambda: None)
    monkeypatch.setattr(getpass,'getpass',lambda *a,**k:(_ for _ in ()).throw(EOFError()))
    with pytest.raises(SystemExit) as exit_info:data_tool.main()
    assert exit_info.value.code==1
    err=capsys.readouterr().err
    assert 'interactive terminal' in err and 'EOFError' not in err


def test_encrypted_backup_checks_the_dependency_before_prompting(monkeypatch,capsys,tmp_path):
    """A missing cryptography dependency must be reported before any prompt.

    Otherwise the operator types the passphrase twice and only then learns the run
    cannot use it.
    """
    import getpass
    from tools import data as data_tool
    from backend import backup_crypto
    asked=[]
    monkeypatch.setattr(sys,'argv',['data.py','backup','--home',str(tmp_path),'--output',str(tmp_path/'x.rsb'),'--encrypted'])
    monkeypatch.setattr(getpass,'getpass',lambda *a,**k:asked.append(a) or 'x'*20)
    def refuse():raise StudioError('encryption_unavailable','Install the reviewed optional cryptography dependency to use encrypted backups. No plaintext fallback.',503)
    monkeypatch.setattr(backup_crypto,'require_available',refuse)
    with pytest.raises(SystemExit) as exit_info:data_tool.main()
    assert exit_info.value.code==1
    assert 'cryptography' in capsys.readouterr().err and asked==[]


def test_shipped_example_exports_match_their_own_manifest():
    """A shipped export's integrity layer must describe the bytes it ships.

    Observed: both committed examples recorded stale digests for the two manuscript
    prose files, so anyone verifying `export-manifest.json` found a mismatch that
    nothing in the suite would have caught (the generator's own tests verify a
    freshly built export, and the export's tools/reproduce.py re-hashes only the
    experiment files).
    """
    import hashlib
    manifests = sorted((ROOT/'examples').rglob('export-manifest.json'))
    assert manifests, 'the shipped examples must carry an export manifest'
    checked = 0
    for manifest in manifests:
        data = json.loads(manifest.read_text())
        for relative, recorded in data['files'].items():
            path = manifest.parent/relative
            assert path.is_file(), f'{manifest}: {relative} is missing'
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            assert actual == recorded, f'{manifest}: {relative} does not match its recorded digest'
            checked += 1
    assert checked > 0


def test_release_inventory_refuses_sqlite_sidecars(tmp_path):
    """A WAL/SHM/journal holds un-checkpointed private bytes.

    Observed: ``p.suffix`` for ``studio.sqlite3-wal`` is ``.sqlite3-wal``, so the
    ``.sqlite3``/``.db`` suffix test never matched a sidecar and one could be
    checksummed into SHA256SUMS.json and shipped in the release ZIP.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location('rs_release', ROOT/'tools/release.py')
    release = importlib.util.module_from_spec(spec); spec.loader.exec_module(release)
    (tmp_path/'app.json').write_text('{}')
    for name in ('studio.sqlite3-wal', 'studio.sqlite3-shm', 'studio.sqlite3-journal', 'studio.sqlite3'):
        (tmp_path/name).write_text('private bytes')
        with pytest.raises(ValueError, match='cannot enter release'):
            release.inventory(tmp_path)
        (tmp_path/name).unlink()
    assert 'app.json' in release.inventory(tmp_path)


def test_doctor_probe_distinguishes_auth_refusal_from_unreachable(monkeypatch):
    """A 401/403 means the gateway answered; it is not a transport failure.

    Observed live: with a valid CLI bearer, all five probed dashboard paths answered
    403, and the report said ``reachable: false`` for a host that was serving fine.
    """
    import urllib.error
    class Refusing:
        def __init__(self, error): self.error = error
        def open(self, request, timeout=None): raise self.error
    monkeypatch.setattr(doctor.urllib.request, 'build_opener',
                        lambda *a, **k: Refusing(urllib.error.HTTPError('http://127.0.0.1:5476/x', 403, 'Forbidden', {}, None)))
    out = doctor.probe_gateway('http://127.0.0.1:5476', 'x'*32)
    probes = out['read_only_probes']
    assert probes and all(p.get('reachable') is True for p in probes.values())
    assert all('dashboard session cookie' in (p.get('auth') or '') for p in probes.values())

    monkeypatch.setattr(doctor.urllib.request, 'build_opener',
                        lambda *a, **k: Refusing(urllib.error.URLError('connection refused')))
    out = doctor.probe_gateway('http://127.0.0.1:5476', 'x'*32)
    assert all(p.get('reachable') is False for p in out['read_only_probes'].values())

    monkeypatch.setattr(doctor.urllib.request, 'build_opener',
                        lambda *a, **k: Refusing(urllib.error.HTTPError('http://127.0.0.1:5476/x', 503, 'Busy', {}, None)))
    out = doctor.probe_gateway('http://127.0.0.1:5476', 'x'*32)
    assert all(p.get('reachable') is True and p.get('status') == 503 for p in out['read_only_probes'].values())


def test_unreadable_database_is_a_one_line_refusal(tmp_path, monkeypatch, capsys):
    """sqlite3.Error is not OSError/ValueError, so a foreign studio.sqlite3 dumped a traceback.

    Observed: `tools/data.py backup` against a home whose studio.sqlite3 is not a
    SQLite database raised sqlite3.DatabaseError out of the CLI's except tuple,
    instead of the named refusal every other path in the tool prints.
    """
    home = tmp_path/'home'; (home/'projects').mkdir(parents=True)
    (home/'studio.sqlite3').write_bytes(b'not a sqlite database, just text')
    monkeypatch.setattr(sys, 'argv', ['data.py', 'backup', '--home', str(home), '--output', str(tmp_path/'out.zip')])
    with pytest.raises(SystemExit) as exit_info:
        data.main()
    assert exit_info.value.code == 1
    err = capsys.readouterr().err
    assert 'unreadable_database' in err and 'Traceback' not in err
    assert not (tmp_path/'out.zip').exists()


def test_public_export_says_its_validation_came_from_a_wider_snapshot():
    """A public export ships no support_review record but a validation verdict built from one.

    Observed: `validation.json` in a public export could report zero warnings while
    the claim-support review that cleared `semantic_review_missing` was filtered out
    of the same export, and nothing said so.
    """
    from backend.exports import check_manuscript
    from backend.store import Store
    from backend.engine import Engine
    import tempfile
    with tempfile.TemporaryDirectory() as directory:
        store = Store(Path(directory)/'home')
        project = store.create('Export provenance check','Question?','computational','create-key')['project']
        engine = Engine(store)
        snapshot = store.snapshot(project['id'])
        result = check_manuscript(snapshot)
    assert 'computed_from' in result
    assert 'support_review' in result['computed_from'] and 'public export' in result['computed_from']
    assert 'Structural provenance checks' in result['scope']


def test_install_names_the_failed_step_and_what_may_already_have_applied(tmp_path, monkeypatch, capsys):
    """install and enable are independent host commands; a failure must name the step.

    Observed: the --apply loop called subprocess.run(check=True) with no handler, so a
    failing step escaped as a traceback and the operator had no way to tell whether the
    earlier step had already changed the host.
    """
    import importlib.util
    sys.path.insert(0, str(ROOT/'tools'))
    try:
        spec = importlib.util.spec_from_file_location('rs_install', ROOT/'tools/install.py')
        install = importlib.util.module_from_spec(spec); spec.loader.exec_module(install)
    finally:
        sys.path.remove(str(ROOT/'tools'))
    monkeypatch.setattr(install, 'check_package', lambda: {'ok': True})
    monkeypatch.setattr(install.shutil, 'which', lambda name: '/fake/kirocrew')
    monkeypatch.setenv('KIROCREW_HOME', str(tmp_path))

    class Done:
        def __init__(self, code, out='', err=''): self.returncode = code; self.stdout = out; self.stderr = err
    calls = []
    def failing(cmd, **kw):
        calls.append(list(cmd)); return Done(2, 'install output', 'install error')
    monkeypatch.setattr(install.subprocess, 'run', failing)
    monkeypatch.setattr(sys, 'argv', ['install.py', '--apply', '--trust-in-process-hooks'])
    with pytest.raises(SystemExit) as exit_info:
        install.main()
    assert exit_info.value.code == 1
    err = capsys.readouterr().err
    assert 'install failed with exit 2' in err
    assert 'may already have applied' in err
    assert 'Traceback' not in err
    assert len(calls) == 1 and calls[0][1:3] == ['app', 'install']   # stopped at the failed step

    calls.clear()
    def working(cmd, **kw):
        calls.append(list(cmd)); return Done(0, 'ok output')
    monkeypatch.setattr(install.subprocess, 'run', working)
    install.main()
    assert [c[1:3] for c in calls] == [['app', 'install'], ['app', 'enable']]
    assert 'returned successfully' in capsys.readouterr().out


def test_doctor_tolerates_host_runtime_state_but_not_a_stray_file(tmp_path):
    """A correctly installed app must not read as a broken package.

    Observed live: running tools/doctor.py inside the installed app reported
    `ok: false` / "an unexpected file was added" for a tree whose 239 reviewed files
    all matched SHA256SUMS.json, because the gateway's own state (.app_secret,
    installed.json, data/) sits beside them.
    """
    import shutil
    tree = tmp_path/'app'
    shutil.copytree(ROOT, tree, ignore=shutil.ignore_patterns('.git', '.pytest_cache', '__pycache__'))
    healthy = doctor.check_package(tree)
    assert healthy['ok'] is True, healthy['failures']
    (tree/'.app_secret').write_text('host secret, not release content')
    (tree/'installed.json').write_text('{"name": "research-studio"}')
    (tree/'data').mkdir(exist_ok=True)
    (tree/'data'/'.kirocrew-deps.lock').write_text('{}')
    (tree/'data'/'kv').mkdir(exist_ok=True)
    (tree/'data'/'kv'/'state').write_text('host runtime state')
    still = doctor.check_package(tree)
    assert still['ok'] is True, still['failures']
    assert still['checked_files'] == healthy['checked_files']
    (tree/'rogue.py').write_text('print("added outside the reviewed release")')
    broken = doctor.check_package(tree)
    assert broken['ok'] is False
    assert 'unexpected file was added' in broken['failures'][0]
