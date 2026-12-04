#!/usr/bin/env python3
"""Start the fixed on-demand LinkedIn radar with a local MLX interpreter."""
import os
from pathlib import Path
import subprocess
import sys


def main():
    app = Path(__file__).resolve().parents[3]
    override = os.environ.get('AI_RADAR_PYTHON')
    local = Path.home() / 'runtime' / 'mtplx' / '.venv' / 'bin' / 'python'
    python = override or (str(local) if local.is_file() else sys.executable)
    try:
        check = subprocess.run([python, '-c', 'import laya_mlx'], timeout=15,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        check = None
    if check is None or check.returncode:
        print('Local Laya runtime unavailable; set AI_RADAR_PYTHON to a Python with laya_mlx installed.', file=sys.stderr)
        return 78
    os.execv(python, [python, str(app / 'skills' / 'ai-radar' / 'scripts' / 'radar.py')])


if __name__ == '__main__':
    sys.exit(main())
