"""Learner state may live outside the protocol tree (macOS TCC / host project rules).

The supported host layout is the installed protocol runtime plus an explicit
state directory under ~/Library/Application Support/LearningHub. These checks
pin the derivation the app-facing media paths and the owner family plan use.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "learning-protocol"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_media_jobs_use_the_configured_state_root(tmp_path):
    sys.path.insert(0, str(PROTOCOL / "scripts"))
    module = _load("learning_media_jobs_external_state", PROTOCOL / "scripts/learning_media_jobs.py")
    root, state, media = module.roots(
        {"protocol_root": str(PROTOCOL), "state_root": str(tmp_path)}, "math-analysis")
    assert root == PROTOCOL.resolve()
    assert state == tmp_path.absolute()
    assert media == tmp_path.absolute() / "media-explainers"


def test_media_jobs_honour_an_explicit_media_root(tmp_path):
    sys.path.insert(0, str(PROTOCOL / "scripts"))
    module = _load("learning_media_jobs_explicit_media", PROTOCOL / "scripts/learning_media_jobs.py")
    media_dir = tmp_path / "videos"
    _, _, media = module.roots(
        {"protocol_root": str(PROTOCOL), "state_root": str(tmp_path), "media_root": str(media_dir)},
        "german")
    assert media == media_dir.absolute()


def test_backend_media_derives_from_the_state_root(tmp_path):
    sys.path.insert(0, str(ROOT / "backend"))
    import media
    assert media.media_root({"state_root": str(tmp_path), "protocol_root": str(PROTOCOL)}) == \
        tmp_path.absolute() / "media-explainers"
    assert media.media_root({"state_root": str(tmp_path), "media_root": str(tmp_path / "v")}) == \
        (tmp_path / "v").absolute()


def test_family_plan_accepts_an_external_state_root(tmp_path):
    sys.path.insert(0, str(PROTOCOL / "scripts"))
    module = _load("register_family_sources_external_state", PROTOCOL / "scripts/register_family_sources.py")
    plan = module.build_plan(PROTOCOL, tmp_path, "luisbrel")
    assert plan["state_root"] == str(tmp_path.absolute())
    assert plan["existing_courses_modified"] is False
    assert plan["mastery_awarded"] is False
    assert plan["sources"]
