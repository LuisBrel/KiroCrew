"""The dashboard's money formatter must not throw on a non-currency budget unit.

Offline: reads package files and, when Node is on PATH, evaluates the shipped
formatter from ui/dist/index.mjs in a bounded child process. No AWS call.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "ui/dist/index.mjs"
SRC = ROOT / "ui/src/App.tsx"


def _function(text: str, name: str) -> str:
    match = re.search(rf"^function {name}\(.*?^\}}$", text, re.S | re.M)
    if not match:
        raise AssertionError(f"{name} not found")
    return match.group(0)


class MoneyFormatTests(unittest.TestCase):
    def test_src_and_dist_both_guard_the_currency_formatter(self) -> None:
        for path in (SRC, DIST):
            body = _function(path.read_text(encoding="utf-8"), "formatMoney")
            self.assertIn("try {", body, path.name)
            self.assertIn("catch", body, path.name)
            self.assertIn("maximumFractionDigits: 2 }).format(amount)} ${unit}", body, path.name)

    @unittest.skipUnless(shutil.which("node"), "node is not on PATH")
    def test_shipped_formatter_renders_a_usage_unit_instead_of_throwing(self) -> None:
        body = _function(DIST.read_text(encoding="utf-8"), "formatMoney")
        script = body + "\nconsole.log(formatMoney(12.5, 'GB')); console.log(formatMoney(3, 'USD')); console.log(formatMoney(undefined));"
        result = subprocess.run(
            [shutil.which("node"), "-e", script], capture_output=True, text=True, timeout=30, check=False
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        gb, usd, missing = result.stdout.strip().splitlines()
        self.assertRegex(gb, r"^12[.,]5 GB$")
        self.assertIn("3", usd)
        self.assertFalse(usd.endswith(" USD"), usd)  # a real currency keeps the currency style
        self.assertEqual(missing, "-")

    def test_private_rest_api_severity_is_documented_as_medium(self) -> None:
        readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
        self.assertIn("only endpoint type is PRIVATE", readme)
        sop = (ROOT / "sops/daily-security-scan.md").read_text(encoding="utf-8")
        medium = next(line for line in sop.splitlines() if line.startswith("- `MEDIUM`"))
        critical = next(line for line in sop.splitlines() if line.startswith("- `CRITICAL`"))
        self.assertIn("`PRIVATE`", medium)
        self.assertIn("internet-facing", critical)


if __name__ == "__main__":
    unittest.main()
