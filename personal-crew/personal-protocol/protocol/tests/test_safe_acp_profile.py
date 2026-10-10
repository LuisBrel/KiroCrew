"""Retired launch entrypoints stay inert; retained pure policies remain restrictive.

These are source/disposable tests, not an installed Buzz or macOS acceptance run.
"""
from pathlib import Path
import importlib.util
import json
import subprocess
import sys
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "runtime"


def load(name):
    spec = importlib.util.spec_from_file_location(name, RUNTIME / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    # Pin the historical policy fixture, not the host's actual architecture.
    with patch("platform.machine", return_value="arm64"):
        spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("launcher", ["protocol_safe_acp.sh", "protocol_safe_agent_exec.sh"])
@pytest.mark.parametrize("latch", ["", "1"])
def test_retired_shell_route_cannot_launch_with_old_latches(launcher, latch):
    result = subprocess.run(["/bin/sh", str(RUNTIME / launcher)], capture_output=True,
        text=True, timeout=3, env={"PATH":"/usr/bin:/bin", "PROTOCOL_SAFE_ACP_LATCH":latch,
        "PROTOCOL_CREDENTIAL_CUSTODY_LATCH":"1", "BUZZ_PRIVATE_KEY":"synthetic-secret",
        "BUZZ_AUTH_TAG":"synthetic-auth", "BUZZ_RELAY_URL":"synthetic-relay"})
    assert result.returncode == 78
    assert result.stdout == ""
    assert result.stderr.strip() == "Protocol launch disabled: required MCP safety transport was retired."
    assert "synthetic" not in result.stderr


@pytest.mark.parametrize("name", ["protocol_safe_exec", "protocol_safe_agent_exec"])
def test_python_entrypoint_cannot_bypass_retirement(name):
    module = load(name)
    with patch.object(module.os, "execve") as execute, patch.object(module, "build_child_environment") as build:
        assert module.main([getattr(module, "ACP_PATH", getattr(module, "CODEX_PATH", ""))]) == 78
        execute.assert_not_called()
        build.assert_not_called()


def test_registration_is_not_replaced_with_empty_inheritable_mcp(tmp_path):
    module = load("protocol_render_harness")
    destination = tmp_path / "profile.json"
    destination.write_text("preserve")
    with pytest.raises(ValueError, match="required_protocol_mcp_transport_retired"):
        module.render(destination, template=tmp_path / "missing-template.json")
    assert destination.read_text() == "preserve"


def test_scope_has_only_public_identity_and_channel_material():
    scope = (RUNTIME / "buzz_scope.yaml").read_text()
    assert "private_key" not in scope
    assert "auth_tag" not in scope
    assert "channel_subscription_ids:" in scope


def test_safe_exec_allowlists_environment_without_secret_argv():
    module = load("protocol_safe_exec")
    source = {"BUZZ_RELAY_URL":"fixture-relay", "BUZZ_PRIVATE_KEY":"fixture-private",
        "BUZZ_AUTH_TAG":"fixture-auth", "CODEX_CONFIG":'{"mcp_servers":{}}',
        "PYTHONPATH":"/untrusted", "SSH_AUTH_SOCK":"/untrusted", "HTTPS_PROXY":"/untrusted"}
    child = module.build_child_environment(source)
    for key in module.REQUIRED:
        assert child[key] == source[key]
    for key in ("PYTHONPATH", "SSH_AUTH_SOCK", "HTTPS_PROXY"):
        assert key not in child
    for key in ("HOME", "TMPDIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME"):
        assert child[key] == "/var/empty"
    assert "/opt/homebrew/bin" not in child["PATH"]


def test_safe_exec_requires_managed_values_and_fixed_acp():
    module = load("protocol_safe_exec")
    with pytest.raises(ValueError):
        module.build_child_environment({"CODEX_CONFIG":"{}"})
    assert module.ACP_PATH == "/Applications/Buzz.app/Contents/MacOS/buzz-acp"


def test_agent_environment_never_inherits_buzz_identity():
    module = load("protocol_safe_agent_exec")
    config = '{"approval_policy":"never","sandbox_mode":"read-only","mcp_servers":{},"features":{"memories":false}}'
    source = {"CODEX_CONFIG":config, "PROTOCOL_AGENT_CODE":"PPL-01", "BUZZ_PRIVATE_KEY":"fixture",
        "BUZZ_AUTH_TAG":"fixture", "BUZZ_RELAY_URL":"fixture", "SSH_AUTH_SOCK":"fixture", "PYTHONPATH":"fixture"}
    child = module.build_child_environment(source)
    assert child["CODEX_CONFIG"] == config
    assert child["CODEX_HOME"] == "/private/tmp/protocol-safe-codex/PPL-01"
    for key in ("HOME", "TMPDIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME"):
        assert child[key] == "/var/empty"
    for key in ("BUZZ_PRIVATE_KEY", "BUZZ_AUTH_TAG", "BUZZ_RELAY_URL", "SSH_AUTH_SOCK", "PYTHONPATH"):
        assert key not in child


def test_retained_agent_policy_keeps_fixed_runtime_and_deny_exec():
    module = load("protocol_safe_agent_exec")
    with pytest.raises(ValueError): module.build_child_environment({})
    assert module.CODEX_PATH.endswith("/Buzz/node-tools/bin/codex-acp")
    assert module.NODE_PATH.endswith("/Buzz/runtimes/node/v24.18.0/darwin-arm64/bin/node")
    assert module.SANDBOX_EXEC == "/usr/bin/sandbox-exec"
    assert module.STATE_ROOT == Path("/private/tmp/protocol-safe-codex")
    profile = module.sandbox_profile()
    assert "(deny process-exec)" in profile
    assert module.NODE_PATH in profile
    assert module.CODEX_NATIVE_PATH in profile


@pytest.mark.parametrize("config", [
    '{"mcp_servers":{"computer-use":{}}}',
    '{"approval_policy":"never","sandbox_mode":"danger-full-access","mcp_servers":{},"features":{"memories":false}}',
    'not-json',
])
def test_agent_exec_rejects_tampered_policy(config):
    module = load("protocol_safe_agent_exec")
    with pytest.raises(ValueError):
        module.build_child_environment({"CODEX_CONFIG":config, "PROTOCOL_AGENT_CODE":"PPL-01"})
