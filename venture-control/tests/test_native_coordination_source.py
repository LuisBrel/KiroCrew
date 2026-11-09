"""Native validator + restricted-builtins checks; model/host calls remain doubles."""
from __future__ import annotations

import asyncio
import builtins
import copy
from contextlib import contextmanager
import importlib.util
import json
import os
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).parents[1]
SPEC = importlib.util.spec_from_file_location("coordination_source_gate", ROOT / "maintenance/verify_coordination_source.py")
G = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(G)
WORKFLOW = ROOT / "workflows/coordination_plan.py"


@pytest.fixture
def core():
    root = os.environ.get("KIROCREW_TEST_ROOT")
    if not root:
        pytest.skip("Exact Core validator source is required; no live acceptance is implied")
    return Path(root)


def arguments(mode="build-with-me"):
    return {
        "request_id": "synthetic-test", "objective": "Propose a small internal change",
        "repository": "example/project", "candidate_sha": "a" * 40,
        "working_mode": mode, "constraints": ["No implementation or external actions"],
    }


def outputs(area="web-aws"):
    return [
        {"area": area, "reason": "Synthetic scope classification"},
        {"summary": "A proposal", "steps": ["Review actual scope"], "risks": ["Tool admission unknown"], "questions": []},
        {"verdict": "ready-for-owner-review", "findings": ["Verify actual permissions"]},
    ]


class Context:
    def __init__(self, args=None, replies=None):
        self.args = arguments() if args is None else args
        self.replies = outputs() if replies is None else replies
        self.calls = []
        self.phases = []

    @contextmanager
    def phase(self, name):
        self.phases.append(name)
        yield

    async def agent(self, prompt, **options):
        self.calls.append((prompt, options))
        answer = self.replies[len(self.calls) - 1]
        if isinstance(answer, BaseException):
            raise answer
        return copy.deepcopy(answer)


def sandbox(core):
    validator, _ = G.load_native_validator(core)
    source = WORKFLOW.read_text()
    result = validator.validate(source)
    assert result.ok, result.errors
    assert validator.check_ctx_surface(source, validator.CORE_CTX_SURFACE) == []
    # This mirrors Core's builtin allowlist, not its provider or app admission.
    scope = {"__builtins__": {name: getattr(builtins, name) for name in validator.SAFE_BUILTINS}}
    exec(compile(source, "coordination_plan.py", "exec"), scope)
    return scope


def test_exact_native_validator_accepts_current_source(core):
    result = G.verify(core, WORKFLOW)
    assert result["status"] == "source-compatible"
    assert result["static_errors"] == result["surface_errors"] == []
    assert result["validator"]["git_blob"] == G.VALIDATOR_BLOB
    for field in ("runtime_verified", "permissions_granted", "implementation_authorized", "artifact_saved", "installed_core_revision_verified"):
        assert result[field] is False


@pytest.mark.parametrize("area", ["web-aws", "business", "research", "finance"])
@pytest.mark.parametrize("mode", ["teach-me", "build-with-me", "execute-and-report"])
def test_all_routes_execute_under_native_builtin_allowlist(core, area, mode):
    scope = sandbox(core)
    ctx = Context(arguments(mode), outputs(area))
    result = asyncio.run(scope["workflow"](ctx))
    lead, reviewer = scope["ROUTES"][area]
    assert lead != reviewer
    assert [options["agent"] for _, options in ctx.calls] == ["chief-of-staff", lead, reviewer]
    assert result["working_mode"] == mode
    assert result["status"] == "ready-for-owner-review"
    assert result["implementation_authorized"] is result["artifact_saved"] is False
    assert "slug" not in result["artifact_proposal"]
    assert len(ctx.phases) == 3


@pytest.mark.parametrize("stage", [0, 1, 2])
def test_dead_model_result_stops_without_retry(core, stage):
    scope = sandbox(core); values = outputs(); values[stage] = None
    ctx = Context(replies=values)
    result = asyncio.run(scope["workflow"](ctx))
    assert result["status"].startswith("blocked-invalid-")
    assert len(ctx.calls) == stage + 1
    assert result["implementation_authorized"] is False


@pytest.mark.parametrize("failure", [asyncio.CancelledError, RuntimeError, TimeoutError])
def test_host_failures_propagate_no_success_or_duplicate_work(core, failure):
    scope = sandbox(core); ctx = Context(replies=[failure("synthetic failure")])
    with pytest.raises(failure):
        asyncio.run(scope["workflow"](ctx))
    assert len(ctx.calls) == 1


def test_uncovered_requests_do_not_arm_new_teams(core):
    scope = sandbox(core); ctx = Context(replies=[{"area":"uncovered", "reason":"Not mapped"}])
    result = asyncio.run(scope["workflow"](ctx))
    assert result["status"] == "blocked-uncovered-scope" and len(ctx.calls) == 1


@pytest.mark.parametrize("mutation", ["import os\n", "open('never-created', 'w')\n", "ctx._ports\n"])
def test_actual_native_validator_rejects_forbidden_changes(core, tmp_path, mutation):
    p = tmp_path / "invalid.py"; p.write_text(mutation + WORKFLOW.read_text())
    result = G.verify(core, p)
    assert result["status"] == "blocked" and result["static_errors"]
    assert not (tmp_path / "never-created").exists()


def test_context_port_not_in_core_is_reported(core, tmp_path):
    p = tmp_path / "unwired.py"
    p.write_text('META = {}\nasync def workflow(ctx):\n    return await ctx.send_message("hello")\n')
    result = G.verify(core, p)
    assert result["status"] == "blocked"
    assert result["static_errors"] == [] and result["surface_errors"]


def test_unknown_validator_cannot_execute(tmp_path):
    p = tmp_path / G.VALIDATOR_PATH; p.parent.mkdir(parents=True)
    sentinel = tmp_path / "executed"
    p.write_text(f"open({str(sentinel)!r}, 'w').write('BAD')")
    with pytest.raises(G.SourceCheckError, match="differs"):
        G.load_native_validator(tmp_path)
    assert not sentinel.exists()


def _symlink(link, target, **kwargs):
    # Windows refuses symlinks without Developer Mode or admin (WinError 1314).
    # That is a host limit, not a pass or a failure of the refusal under test.
    try:
        link.symlink_to(target, **kwargs)
    except OSError as exc:
        if getattr(exc, "winerror", None) == 1314:
            pytest.skip("this Windows account cannot create symlinks (WinError 1314)")
        raise


@pytest.mark.parametrize("kind", ["file", "directory", "parent", "broken"])
def test_source_redirection_is_refused(tmp_path, kind):
    actual = tmp_path / "actual"; actual.mkdir(); (actual / "file").write_text("x")
    if kind == "parent":
        link = tmp_path / "link"; _symlink(link, actual, target_is_directory=True); target = link / "file"
    else:
        target = tmp_path / "link"
        _symlink(target, actual if kind == "directory" else actual / ("absent" if kind == "broken" else "file"))
    with pytest.raises((ValueError, OSError)):
        G.read_source(target)


def test_bound_on_source_reads(tmp_path):
    p = tmp_path / "big.py"; p.write_bytes(b"x" * 21)
    with pytest.raises(G.SourceCheckError, match="bound"):
        G.read_source(p, 20)


def test_missing_core_is_nonzero_not_skipped_success(tmp_path, capsys):
    assert G.main(["--core-root", str(tmp_path)]) == 2
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "blocked" and result["runtime_verified"] is False


def test_cli_success_still_reports_source_only(core, capsys):
    assert G.main(["--core-root", str(core), "--workflow", str(WORKFLOW)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "source-compatible" and not result["implementation_authorized"]


def test_unknown_validator_cli_fails_before_opening_workflow(tmp_path, capsys):
    p = tmp_path / G.VALIDATOR_PATH; p.parent.mkdir(parents=True); p.write_text("raise RuntimeError('must not execute')")
    assert G.main(["--core-root", str(tmp_path), "--workflow", str(tmp_path / "missing")]) == 2
    assert json.loads(capsys.readouterr().out)["reason"] == "SourceCheckError"


def test_loading_does_not_replace_process_module_state(core):
    name = "_venture_verified_core_" + G.VALIDATOR_BLOB
    original = sys.modules.get(name)
    G.load_native_validator(core)
    assert sys.modules.get(name) is original


def test_same_bytes_are_executed_after_verification(core, tmp_path, monkeypatch):
    raw = (core / G.VALIDATOR_PATH).read_bytes()
    def source_once(path, limit=G.MAX_SOURCE_BYTES):
        return raw
    monkeypatch.setattr(G, "read_source", source_once)
    module, observed = G.load_native_validator(tmp_path)
    assert observed == raw
    assert module.validate("META = {}\nasync def workflow(ctx):\n    return None\n").ok


def test_saved_command_requests_missing_scope_without_dispatch(core):
    scope = sandbox(core); ctx = Context(args={"input":"Build a website"})
    result = asyncio.run(scope["workflow"](ctx))
    assert result["status"] == "needs-owner-input"
    assert result["missing_fields"] == ["request_id", "repository", "candidate_sha", "working_mode"]
    assert result["implementation_authorized"] is False
    assert ctx.calls == []
