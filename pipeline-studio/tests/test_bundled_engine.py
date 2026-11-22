"""Pipeline Studio 2.2.0 (R32): the video-pipeline engine ships inside the app at ``<app>/engine``.

- With no ``data/config.json`` "repo" and no ``$PIPELINE_STUDIO_REPO`` the backend uses its own
  bundled engine, found from the backend file's location (a copied app finds its own copy).
- ``data/config.json`` "repo", then ``$PIPELINE_STUDIO_REPO``, still win in that order, and a
  setting that names a missing folder is an error, never silently replaced by the bundle.
- The studio's pipeline root must still name the same folder, for the bundle and for overrides.
- The app's own state stays in ``data/`` (it survives a KiroCrew update; ``engine/`` does not).
- The app's pytest never collects the engine's own test suite.
- The app's test run writes no bytecode into ``engine/`` (tests/conftest.py turns it off).
- KiroCrew's install copy drops every ``.git`` folder, so the engine's history ships as
  ``engine.bundle``; ``SHA256SUMS.txt`` lists the bundle and leaves ``engine/`` to it.
"""
from __future__ import annotations

import configparser
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1]
ENGINE = APP / "engine"
BUNDLE = APP / "engine.bundle"
# The shipped engine: E1's R32 build of video-pipeline (main = the R31 integration head).
ENGINE_HEAD = "01dff42d9803ea222db388609ecb1b01778b5d3c"
ENGINE_TREE = "dd2d0f3ebc82026812111c1b98c3c7cc28fcf4f9"
ENGINE_COMMITS = 88
ENGINE_REFS = {
    "HEAD": ENGINE_HEAD,
    "refs/heads/main": ENGINE_HEAD,
    "refs/heads/r27/phase1": "d7258ba0e99ec0d936c8bcc885a79be6a3fc82ad",
    "refs/heads/r28/phase2": "82473b6eb084e5f822e00a78609eb00d89d82b7e",
    "refs/heads/r29/phase3-4": "4e7c20512e633e57b1906e8fabb7c0732ff9c945",
    "refs/heads/r30/integration": "f1bdc2a2c8a3209b486a5cd1735306231f7aa07e",
    "refs/heads/r31/integration": ENGINE_HEAD,
}
GIT = shutil.which("git")
GIT_ENV = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _engine_fixture(root: Path) -> Path:
    """The two files the studio checks before it uses a pipeline root."""
    (root / "tools").mkdir(parents=True)
    for name in ("studio_control.py", "session_workspace.py"):
        (root / "tools" / name).write_text("raise SystemExit('fixture')\n", encoding="utf-8")
    return root.resolve()


def _copied_app(dest: Path, *, engine: bool) -> Path:
    """A copy of this app's backend somewhere else, with or without an engine fixture beside it."""
    shutil.copytree(APP / "backend", dest / "backend", ignore=shutil.ignore_patterns("__pycache__"))
    if engine:
        _engine_fixture(dest / "engine")
    return dest.resolve()


@pytest.fixture()
def clean_env(monkeypatch, tmp_path):
    for key in ("PIPELINE_STUDIO_REPO", "PIPELINE_ROOT", "STUDIO_PYTHON", "STUDIO_SESSION_ID"):
        monkeypatch.delenv(key, raising=False)
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("PIPELINE_STUDIO_DATA_DIR", str(data))
    monkeypatch.setenv("KIROCREW_PROXY_SECRET", "")
    return data


@pytest.fixture()
def server(clean_env):
    return _load(APP / "backend" / "server.py", "pipeline_studio_server_bundled")


# --------------------------------------------------------------------------- resolution


def test_without_any_setting_the_bundled_engine_is_the_repository(server, tmp_path):
    bundled = _engine_fixture(tmp_path / "app" / "engine")
    found = server.resolve_repo(environ={}, config_path=tmp_path / "absent.json", bundled=bundled)
    assert found == bundled


def test_the_default_bundle_is_the_engine_folder_beside_the_backend(server):
    assert server.BUNDLED_ENGINE == Path(server.__file__).resolve().parents[1] / "engine"
    assert server.BUNDLED_ENGINE == APP / "engine"


def test_a_copied_app_finds_its_own_engine_not_this_one(clean_env, tmp_path):
    copy = _copied_app(tmp_path / "elsewhere" / "pipeline-studio", engine=True)
    module = _load(copy / "backend" / "server.py", "pipeline_studio_server_copy_default")
    assert module.BUNDLED_ENGINE == copy / "engine"
    assert module.resolve_repo(environ={}, config_path=tmp_path / "absent.json") == copy / "engine"


def test_the_default_argument_reads_the_module_bundle(server, monkeypatch, tmp_path):
    bundled = _engine_fixture(tmp_path / "bundle")
    monkeypatch.setattr(server, "BUNDLED_ENGINE", bundled)
    assert server.resolve_repo(environ={}, config_path=tmp_path / "absent.json") == bundled


def test_config_file_then_env_var_then_bundle(server, tmp_path):
    bundled = _engine_fixture(tmp_path / "bundle")
    from_file = _engine_fixture(tmp_path / "from-file")
    from_env = _engine_fixture(tmp_path / "from-env")
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"repo": str(from_file)}), encoding="utf-8")
    env = {"PIPELINE_STUDIO_REPO": str(from_env)}
    assert server.resolve_repo(environ=env, config_path=config, bundled=bundled) == from_file
    config.unlink()
    assert server.resolve_repo(environ=env, config_path=config, bundled=bundled) == from_env
    assert server.resolve_repo(environ={}, config_path=config, bundled=bundled) == bundled


def test_blank_settings_fall_through_to_the_bundle(server, tmp_path):
    bundled = _engine_fixture(tmp_path / "bundle")
    config = tmp_path / "config.json"
    for body in ({}, {"repo": ""}, {"repo": "   "}):
        config.write_text(json.dumps(body), encoding="utf-8")
        found = server.resolve_repo(environ={"PIPELINE_STUDIO_REPO": "  "}, config_path=config, bundled=bundled)
        assert found == bundled, body


def test_a_setting_that_names_a_missing_folder_is_never_replaced_by_the_bundle(server, tmp_path):
    bundled = _engine_fixture(tmp_path / "bundle")
    missing = tmp_path / "nowhere"
    with pytest.raises(server.ConfigError, match="is not a directory"):
        server.resolve_repo(environ={"PIPELINE_STUDIO_REPO": str(missing)}, config_path=tmp_path / "absent.json",
                            bundled=bundled)
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"repo": str(missing)}), encoding="utf-8")
    with pytest.raises(server.ConfigError, match="is not a directory"):
        server.resolve_repo(environ={}, config_path=config, bundled=bundled)


def test_an_unreadable_config_is_never_replaced_by_the_bundle(server, tmp_path):
    bundled = _engine_fixture(tmp_path / "bundle")
    config = tmp_path / "config.json"
    config.write_text("[not json", encoding="utf-8")
    with pytest.raises(server.ConfigError, match="cannot read"):
        server.resolve_repo(environ={}, config_path=config, bundled=bundled)


def test_no_setting_and_no_bundle_names_all_three_choices(server, tmp_path):
    bundled = tmp_path / "app" / "engine"
    config = tmp_path / "config.json"
    with pytest.raises(server.ConfigError) as caught:
        server.resolve_repo(environ={}, config_path=config, bundled=bundled)
    message = str(caught.value)
    assert "not configured" in message
    assert str(bundled) in message
    assert str(config) in message
    assert "$PIPELINE_STUDIO_REPO" in message


def test_a_copied_app_without_an_engine_exits_2_before_binding(clean_env, tmp_path):
    copy = _copied_app(tmp_path / "pipeline-studio", engine=False)
    env = {k: v for k, v in os.environ.items() if k != "PIPELINE_STUDIO_REPO"}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run([sys.executable, "-B", str(copy / "backend" / "server.py")], env=env,
                          capture_output=True, text=True, timeout=60)
    assert proc.returncode == 2, proc.stderr
    assert "not configured" in proc.stderr
    assert str(copy / "engine") in proc.stderr


# --------------------------------------------------------------------------- pipeline root


def _history(module):
    app = module.create_app()
    return app[module.studio_bridge.HISTORY_KEY]


def _studio_config(data: Path, pipeline_root: Path) -> None:
    (data / "studio-config.json").write_text(json.dumps({
        "schema_version": 1, "pipeline_root": str(pipeline_root), "python": sys.executable, "session_id": "",
    }), encoding="utf-8")


def test_the_bundled_engine_is_the_pipeline_root_and_another_alias_is_refused(clean_env, monkeypatch, tmp_path):
    copy = _copied_app(tmp_path / "pipeline-studio", engine=True)
    module = _load(copy / "backend" / "server.py", "pipeline_studio_server_copy_root")
    history = _history(module)
    assert module.REPO == copy / "engine"
    assert history.base.STUDIO_REPO == copy / "engine"
    assert history.base._configured_root() == copy / "engine"
    other = _engine_fixture(tmp_path / "other-pipeline")
    monkeypatch.setenv("PIPELINE_ROOT", str(other))
    with pytest.raises(history.base.ApiError, match="different folders"):
        history.base._configured_root()
    monkeypatch.setenv("PIPELINE_ROOT", str(copy / "engine"))
    assert history.base._configured_root() == copy / "engine"
    monkeypatch.delenv("PIPELINE_ROOT")
    _studio_config(clean_env, other)
    with pytest.raises(history.base.ApiError, match="different folders"):
        history.base._configured_root()
    _studio_config(clean_env, copy / "engine")
    assert history.base._configured_root() == copy / "engine"


def test_an_overridden_repository_is_the_pipeline_root_and_the_bundle_is_then_refused(clean_env, tmp_path):
    copy = _copied_app(tmp_path / "pipeline-studio", engine=True)
    override = _engine_fixture(tmp_path / "video-pipeline")
    (clean_env / "config.json").write_text(json.dumps({"repo": str(override)}), encoding="utf-8")
    module = _load(copy / "backend" / "server.py", "pipeline_studio_server_copy_override")
    history = _history(module)
    assert module.REPO == override
    assert history.base._configured_root() == override
    _studio_config(clean_env, copy / "engine")
    with pytest.raises(history.base.ApiError, match="different folders"):
        history.base._configured_root()
    _studio_config(clean_env, override)
    assert history.base._configured_root() == override


# --------------------------------------------------------------------------- app state outside engine/


def test_the_apps_own_state_defaults_to_data_never_to_the_engine(monkeypatch):
    monkeypatch.delenv("PIPELINE_STUDIO_DATA_DIR", raising=False)
    module = _load(APP / "backend" / "server.py", "pipeline_studio_server_defaults")
    studio = _load(APP / "backend" / "studio" / "server.py", "pipeline_studio_studio_defaults")
    assert module.DATA_DIR == APP / "data"
    assert module.CONFIG_PATH == APP / "data" / "config.json"
    assert studio.DATA_DIR == APP / "data"
    assert studio.CONFIG_PATH == APP / "data" / "studio-config.json"
    for path in (module.DATA_DIR, module.CONFIG_PATH, studio.DATA_DIR, studio.CONFIG_PATH):
        assert not path.is_relative_to(module.BUNDLED_ENGINE), path


def test_engine_helpers_get_no_path_into_the_engine_and_write_no_bytecode(clean_env, monkeypatch, tmp_path):
    copy = _copied_app(tmp_path / "pipeline-studio", engine=True)
    module = _load(copy / "backend" / "server.py", "pipeline_studio_server_copy_env")
    history = _history(module)
    monkeypatch.setenv("TMPDIR", str(tmp_path / "tmp"))
    environment = history.base._helper_environment()
    assert environment["PYTHONDONTWRITEBYTECODE"] == "1"
    engine = str(copy / "engine")
    assert [key for key, value in environment.items() if engine in value] == []


# --------------------------------------------------------------------------- pytest collection


def test_the_pytest_config_keeps_collection_to_the_apps_tests():
    parser = configparser.ConfigParser()
    assert parser.read(APP / "pytest.ini", encoding="utf-8") == [str(APP / "pytest.ini")]
    assert parser.get("pytest", "testpaths").split() == ["tests"]
    assert "engine" in parser.get("pytest", "norecursedirs").split()


def test_a_bare_pytest_run_collects_only_the_apps_tests():
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"],
                          cwd=APP, env=env, capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, proc.stdout[-4000:] + proc.stderr[-4000:]
    ids = [line for line in proc.stdout.splitlines() if "::" in line]
    assert ids, proc.stdout[-2000:]
    assert [i for i in ids if not i.startswith("tests/")] == []
    assert [i for i in ids if "engine/" in i.split("::")[0][len("tests/"):]] == []


# --------------------------------------------------------------------------- engine.bundle


def _git(*args, cwd=None, timeout=120) -> str:
    proc = subprocess.run([GIT, "-c", "core.autocrlf=false", *args], cwd=cwd, env=GIT_ENV,
                          capture_output=True, timeout=timeout)
    assert proc.returncode == 0, (args, proc.stderr.decode("utf-8", "replace"))
    return proc.stdout.decode("utf-8", "replace")


@pytest.fixture(scope="module")
def bundle_clone(tmp_path_factory):
    if GIT is None:
        pytest.skip("git is not installed")
    target = tmp_path_factory.mktemp("engine-bundle") / "engine.git"
    _git("clone", "--bare", "-q", str(BUNDLE), str(target))
    return target


def test_the_engine_bundle_holds_the_whole_engine_history(bundle_clone):
    heads = {}
    for line in _git("bundle", "list-heads", str(BUNDLE)).splitlines():
        sha, ref = line.split(" ", 1)
        heads[ref] = sha
    assert heads == ENGINE_REFS
    assert _git("rev-parse", "HEAD", cwd=bundle_clone).strip() == ENGINE_HEAD
    assert _git("rev-parse", "HEAD^{tree}", cwd=bundle_clone).strip() == ENGINE_TREE
    assert _git("rev-list", "--count", "HEAD", cwd=bundle_clone).strip() == str(ENGINE_COMMITS)
    _git("fsck", "--full", "--no-dangling", cwd=bundle_clone, timeout=300)


def _engine_bytecode() -> list[str]:
    return sorted(p.relative_to(ENGINE).as_posix() for p in ENGINE.rglob("*")
                  if ".git" not in p.relative_to(ENGINE).parts and (p.name == "__pycache__" or p.suffix == ".pyc"))


@pytest.mark.skipif(not ENGINE.is_dir(), reason="engine disabled: this copy of the app has no engine/ folder")
def test_the_suite_writes_no_bytecode_into_the_engine():
    # tests/conftest.py: off in this process (the UI tests import engine/pipeline in-process)
    # and, through the environment, in every child Python a test starts without -B.
    assert sys.dont_write_bytecode is True
    assert os.environ.get("PYTHONDONTWRITEBYTECODE") == "1"
    child = subprocess.run([sys.executable, "-c", "import sys; print(sys.flags.dont_write_bytecode)"],
                           capture_output=True, text=True, timeout=60)
    assert child.stdout.strip() == "1", child.stderr
    assert _engine_bytecode() == []


@pytest.mark.skipif(not ENGINE.is_dir(), reason="engine disabled: this copy of the app has no engine/ folder")
def test_the_engine_folder_is_exactly_the_bundles_head_tree(bundle_clone):
    listing = _git("ls-tree", "-r", "-z", "HEAD", cwd=bundle_clone)
    entries = [item for item in listing.split("\0") if item]
    mismatched = []
    for item in entries:
        meta, path = item.split("\t", 1)
        mode, _kind, sha = meta.split()
        target = ENGINE / path
        if mode == "120000" and target.is_symlink():
            data = os.readlink(target).replace("\\", "/").encode("utf-8")
        else:
            data = target.read_bytes() if target.is_file() else None
        if data is None or hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() != sha:
            mismatched.append(path)
    assert mismatched == []
    on_disk = [p for p in ENGINE.rglob("*") if (p.is_file() or p.is_symlink()) and ".git" not in p.relative_to(ENGINE).parts]
    assert len(on_disk) == len(entries)
    if (ENGINE / ".git").is_dir():  # the source tree; KiroCrew's install copy drops .git
        assert _git("rev-parse", "HEAD", cwd=ENGINE).strip() == ENGINE_HEAD


# --------------------------------------------------------------------------- SHA256SUMS.txt


def test_checksums_skip_the_engine_folder_and_list_the_bundle(tmp_path):
    checksums = _load(APP / "scripts" / "checksums.py", "pipeline_studio_checksums")
    (tmp_path / "engine" / "tools").mkdir(parents=True)
    (tmp_path / "engine" / "tools" / "studio_control.py").write_text("x\n", encoding="utf-8")
    (tmp_path / "engine.bundle").write_bytes(b"bundle")
    (tmp_path / "app.json").write_text("{}", encoding="utf-8")
    rows = checksums.inventory(tmp_path)
    assert rows == {"app.json": hashlib.sha256(b"{}").hexdigest(),
                    "engine.bundle": hashlib.sha256(b"bundle").hexdigest()}


def test_the_shipped_sums_match_and_cover_the_bundle_not_the_engine_files():
    rows = {}
    for line in (APP / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        digest, _, rel = line.partition("  ")
        rows[rel] = digest
    assert [rel for rel in rows if rel.startswith("engine/")] == []
    assert rows["engine.bundle"] == hashlib.sha256(BUNDLE.read_bytes()).hexdigest()
    proc = subprocess.run([sys.executable, "-B", str(APP / "scripts" / "checksums.py"), "--check"],
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stdout
    assert proc.stdout.strip().splitlines()[-1] == f"PASS SHA256SUMS.txt: {len(rows)} files match"
