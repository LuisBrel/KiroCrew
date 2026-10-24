"""The full-chat route exposes the native composer without inventing a slot id."""
from __future__ import annotations

import json
import pathlib
import subprocess


ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_full_chat_link_uses_only_a_safe_app_slot(node_bin):
    module = (ROOT / "ui" / "app" / "views" / "tutor.mjs").resolve().as_uri()
    script = f"""
import * as tutor from {json.dumps(module)};
console.log(JSON.stringify({{
  good: tutor.fullChatHref('learning-math-analysis-tutor-1'),
  escaped: tutor.fullChatHref('math session'),
  bad: [tutor.fullChatHref(''), tutor.fullChatHref('../other'), tutor.fullChatHref(null)]
}}));
"""
    out = subprocess.run([node_bin, "--input-type=module", "-"], input=script, capture_output=True,
                         text=True, encoding="utf-8", cwd=str(ROOT), timeout=60)
    assert out.returncode == 0, out.stderr
    result = json.loads(out.stdout.strip().splitlines()[-1])
    assert result["good"] == "/chat?sid=learning-math-analysis-tutor-1"
    assert result["escaped"] == ""
    assert result["bad"] == ["", "", ""]
