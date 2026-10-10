"""tools/verify_single_venture.py --core-root reads Core sources as UTF-8 on every host.

The fixture Core tree carries a character whose UTF-8 bytes are undefined in
Windows' cp1252, and the verifier runs with UTF-8 mode off, so a locale-default
read fails exactly where the real Core checkout would. Offline; reads files only.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "verify_single_venture.py"
NOTE = "# \u00c1 non-cp1252 bytes (C3 81)\n"
CORE = {
    "src/kiro_crew/dashboard/handlers/artifacts.py":
        "def api_artifacts_list(): ...\ndef api_artifact_detail(): ...\ndef api_artifacts_create(): ...\n",
    "src/kiro_crew/dashboard/handlers/tasks.py": "def api_tasks_list(): ...\n",
    "src/kiro_crew/dashboard/handlers/knowledge.py": "def list_items(): ...\ndef list_sources(): ...\n",
    "src/kiro_crew/dashboard/handlers/_shared.py": "def require_owner_dashboard_request(): ...\n",
    "src/kiro_crew/apps/gateway_client.py":
        "class AppGatewayClientUnavailable(Exception): ...\ndef fetch_own_agent_projection(): ...\n",
}


def test_core_root_contract_is_read_as_utf8(tmp_path):
    for rel, body in CORE.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((NOTE + body).encode("utf-8"))
    env = {k: v for k, v in os.environ.items() if k != "PYTHONUTF8"}
    result = subprocess.run(
        [sys.executable, "-B", "-X", "utf8=0", str(SCRIPT), "--root", str(ROOT), "--core-root", str(tmp_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=120,
    )
    assert result.returncode == 0, result.stderr
    assert '"native_source_contract_checked": true' in result.stdout
