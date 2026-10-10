import json
from pathlib import Path

import pytest

from personal.protocol.runtime.protocol_render_harness import REASON, main, render


def test_render_harness_refuses_registration_output(tmp_path: Path) -> None:
    """The retired MCP-dependent harness must not emit a registration document."""
    output = tmp_path / "protocol-safe-acp.json"
    with pytest.raises(ValueError) as excinfo:
        render(output)
    assert str(excinfo.value) == REASON
    assert not output.exists()


def test_render_harness_refuses_even_when_output_already_exists(tmp_path: Path) -> None:
    """The 2026-09-25 retirement refuses output even when a file is already there."""
    output = tmp_path / "protocol-safe-acp.json"
    output.write_text("pre-existing", encoding="utf-8")
    with pytest.raises(ValueError):
        render(output)
    # Refusal must not overwrite or delete what was already on disk.
    assert output.read_text(encoding="utf-8") == "pre-existing"


def test_main_reports_blocked_and_writes_nothing(capsys) -> None:
    """The Python execution entrypoint returns 78 and claims no host effect."""
    assert main() == 78
    payload = json.loads(capsys.readouterr().out.strip())
    assert payload == {
        "status": "blocked",
        "reason": REASON,
        "registration_written": False,
        "host_activated": False,
    }
