"""The offline preview rebuild keeps LF line endings on every OS."""
from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_rebuild_writes_lf_only(tmp_path):
    workspace = tmp_path / "workspace"
    preview = workspace / "preview"
    preview.mkdir(parents=True)
    for name in ("layout.v1.json", "coverage.v1.json"):
        shutil.copyfile(ROOT / "workspace" / name, workspace / name)
    shutil.copyfile(ROOT / "workspace" / "preview" / "build.py", preview / "build.py")
    (preview / "index.html").write_bytes(
        b'<html>\n<body>\n<script id="workspace-data" type="application/json">{"stale":true}</script>\n</body>\n</html>\n')
    spec = importlib.util.spec_from_file_location("venture_preview_build_lf", preview / "build.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    build.build()
    written = (preview / "index.html").read_bytes()
    assert b'"stale"' not in written and b"\r\n" not in written
    build.build(check=True)
