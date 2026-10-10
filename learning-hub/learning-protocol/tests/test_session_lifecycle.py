from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run_script(ws: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, "scripts/session_lifecycle.py", "--workspace", str(ws), *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    if check and result.returncode:
        raise AssertionError(f"command failed: {result.stderr or result.stdout}")
    return result


def init_workspace(ws: Path) -> None:
    subprocess.run(
        [sys.executable, "scripts/init_workspace.py", str(ws), "--name", "Lifecycle Test"],
        cwd=ROOT,
        check=True,
        text=True,
        capture_output=True,
    )


def start_and_submit(ws: Path, *, stage: str = "recall", text: str = "answer") -> str:
    init_workspace(ws)
    run_script(ws, "start", "--objective", "test", "--topic", "topic.test")
    submitted = json.loads(
        run_script(ws, "submit", "--topic-id", "topic.test", "--stage", stage, "--text", text).stdout
    )
    return submitted["attempt_id"]


class SessionLifecycleTests(unittest.TestCase):
    def test_score_bands_and_evaluation_stage(self) -> None:
        for score, expected in ((0.20, "not_passed"), (0.50, "partial"), (0.85, "passed")):
            with self.subTest(score=score), tempfile.TemporaryDirectory() as td:
                ws = Path(td)
                attempt = start_and_submit(ws, stage="recall")
                result = json.loads(
                    run_script(
                        ws,
                        "evaluate",
                        "--attempt-id",
                        attempt,
                        "--score",
                        str(score),
                        "--stage",
                        "explanation",
                    ).stdout
                )
                self.assertEqual(result["result"], expected)
                state = json.loads((ws / "ledger/state.json").read_text())
                self.assertEqual(
                    state["open_session"]["evaluations"][attempt]["stage"], "explanation"
                )

    def test_terminal_evaluation_cannot_be_repeated_or_duplicate_evidence_written(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            attempt = start_and_submit(ws)
            run_script(ws, "evaluate", "--attempt-id", attempt, "--score", "0.85")
            repeated = run_script(ws, "evaluate", "--attempt-id", attempt, "--score", "0.90", check=False)
            self.assertNotEqual(repeated.returncode, 0)
            run_script(ws, "confirm", "--attempt-id", attempt)
            repeated_confirm = run_script(ws, "confirm", "--attempt-id", attempt, check=False)
            self.assertNotEqual(repeated_confirm.returncode, 0)
            progress = json.loads((ws / "progress/progress.json").read_text())
            self.assertEqual(len(progress["evidence"]), 1)
            self.assertEqual(progress["evidence"][0]["confirmed"], True)

    def test_artifact_is_existing_bounded_content_and_hash(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td) / "workspace"
            artifact = Path(td) / "answer.txt"
            artifact.write_bytes(b"artifact answer")
            init_workspace(ws)
            run_script(ws, "start", "--objective", "test", "--topic", "topic.test")
            submitted = json.loads(
                run_script(
                    ws,
                    "submit",
                    "--topic-id",
                    "topic.test",
                    "--artifact",
                    str(artifact),
                ).stdout
            )
            event = json.loads((ws / "ledger/journal.jsonl").read_text().splitlines()[-1])
            data = event["data"]
            self.assertEqual(data["response_sha256"], hashlib.sha256(artifact.read_bytes()).hexdigest())
            self.assertEqual(data["response_bytes"], artifact.stat().st_size)
            self.assertEqual(submitted["response_sha256"], data["response_sha256"])

            missing = run_script(
                ws,
                "submit",
                "--topic-id",
                "topic.test",
                "--artifact",
                str(Path(td) / "missing.txt"),
                check=False,
            )
            self.assertNotEqual(missing.returncode, 0)

    def test_confidence_and_delayed_retention_are_validated(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            attempt = start_and_submit(ws, stage="delayed-retention")
            invalid = run_script(
                ws,
                "evaluate",
                "--attempt-id",
                attempt,
                "--score",
                "0.85",
                "--confidence",
                "1.5",
                check=False,
            )
            self.assertNotEqual(invalid.returncode, 0)

    def test_verify_reports_malformed_journal_as_structured_failure(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            init_workspace(ws)
            journal = ws / "ledger/journal.jsonl"
            journal.parent.mkdir(parents=True, exist_ok=True)
            journal.write_text("not-json\n", encoding="utf-8")
            result = run_script(ws, "verify", check=False)
            self.assertNotEqual(result.returncode, 0)
            report = json.loads(result.stdout)
            self.assertFalse(report["ok"])
            self.assertTrue(any("invalid JSON" in problem for problem in report["problems"]))

    def test_empty_session_cannot_be_completed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            init_workspace(ws)
            run_script(ws, "start", "--objective", "test")
            result = run_script(ws, "complete", check=False)
            self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
