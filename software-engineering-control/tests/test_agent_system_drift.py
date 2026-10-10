"""The vendor-neutral kit must not drift from the Apple kit without review."""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / 'tools' / 'check_agent_system_drift.py'


class AgentSystemDrift(unittest.TestCase):
    def test_no_unrecorded_kit_drift(self):
        result = subprocess.run([sys.executable, str(CHECK)],
                                capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_manifest_is_a_reviewed_record(self):
        import json
        manifest = json.loads(
            (ROOT / 'library/agent-system/divergence-from-apple-kit.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['schema'], 'kirocrew.agent-system.divergence.v1')
        self.assertTrue(manifest['diverged'], 'expected the reviewed divergences')
        for name, row in manifest['diverged'].items():
            with self.subTest(name=name):
                self.assertNotEqual(row['apple'], row['swe'])


if __name__ == '__main__':
    unittest.main()
