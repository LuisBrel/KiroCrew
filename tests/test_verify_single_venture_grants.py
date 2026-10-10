"""tools/verify_single_venture.py accepts the reviewed local agent grants, and only those.

Offline: runs the verifier in-process over this checkout. Negative cases swap one
agent's parsed spec through the module's own JSON reader; no file is written.
"""
import copy
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("verify_single_venture", ROOT / "tools/verify_single_venture.py")
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)
AGENT = "chief-of-staff.json"


def test_shipped_venture_package_verifies():
    # The accepted R13 roster gives every agent local tools; the old check wanted none.
    V.check(ROOT)


def mutate(spec):
    real = V.read

    def read(path):
        data = real(path)
        if Path(path).name == AGENT:
            data = copy.deepcopy(data)
            spec(data)
        return data
    return read


@pytest.mark.parametrize("change, message", [
    (lambda s: s["tools"].append("web_fetch"), "unexpected source grant"),
    (lambda s: s["tools"].append("@kirocrew-dashboard/chat_folder_create"), "unexpected source grant"),
    (lambda s: s.update(tools="*"), "unexpected source grant"),
    (lambda s: (s["tools"].append("execute_bash"), s["allowedTools"].append("execute_bash")),
     "write or command auto-approved"),
    (lambda s: (s["tools"].append("fs_write"), s["allowedTools"].append("fs_write")),
     "write or command auto-approved"),
    (lambda s: s.pop("includeMcpJson"), "global MCP config not excluded"),
    (lambda s: s.update(hooks={"agentSpawn": [{"command": "true"}]}), "runtime surface in agent"),
    (lambda s: s.update(mcpServers={"x": {"command": "true"}}), "runtime surface in agent"),
    (lambda s: s.update(toolsSettings={"execute_bash": {"allowedCommands": [".*"]}}), "runtime surface in agent"),
])
def test_every_agent_stays_strict(monkeypatch, change, message):
    monkeypatch.setattr(V, "read", mutate(change))
    with pytest.raises(ValueError, match=message):
        V.check(ROOT)
