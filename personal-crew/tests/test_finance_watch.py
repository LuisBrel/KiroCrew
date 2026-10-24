"""Zero-model finance watcher host runner."""

from __future__ import annotations

import importlib.util
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

APP = Path(__file__).resolve().parents[1]
RUNNER = APP / "crons" / "finance_watch.py"


def _load_runner():
    spec = importlib.util.spec_from_file_location("personal_crew_finance_watch_test", RUNNER)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class FakeContext:
    def __init__(self):
        self.notifications = []

    def notify(self, text, **_kwargs):
        self.notifications.append(text)
        return {"delivered_to": "notification"}


class FinanceWatchRunnerTests(unittest.TestCase):
    def test_disabled_watcher_is_silent(self) -> None:
        runner = _load_runner()
        watch = SimpleNamespace(check=mock.Mock(return_value={"enabled": False}))
        ctx = FakeContext()
        out = io.StringIO()
        with (
            mock.patch.object(runner, "_load_finance", return_value=watch),
            redirect_stdout(out),
        ):
            runner.main(ctx)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(ctx.notifications, [])

    def test_delivery_acknowledges_without_logging_financial_detail(self) -> None:
        runner = _load_runner()
        event = {
            "id": "event-id",
            "kind": "bill_increase",
            "label": "PRIVATE-SENTINEL financial value",
        }
        watch = SimpleNamespace(
            check=mock.Mock(return_value={"enabled": True, "pending": [event]}),
            acknowledge=mock.Mock(),
            release=mock.Mock(),
        )
        ctx = FakeContext()
        out = io.StringIO()
        with (
            mock.patch.object(runner, "_load_finance", return_value=watch),
            mock.patch.object(runner, "_deliver", return_value=(True, "imessage")),
            redirect_stdout(out),
        ):
            runner.main(ctx)
        watch.acknowledge.assert_called_once()
        payload = json.loads(out.getvalue())
        self.assertEqual(payload, {"ok": True, "delivered": 1, "failed": 0})
        self.assertNotIn("PRIVATE-SENTINEL", out.getvalue())

    def test_failed_delivery_is_not_acknowledged(self) -> None:
        runner = _load_runner()
        event = {"id": "event-id", "kind": "overdue_payment", "label": "Private"}
        watch = SimpleNamespace(
            check=mock.Mock(return_value={"enabled": True, "pending": [event]}),
            acknowledge=mock.Mock(),
            release=mock.Mock(),
        )
        ctx = FakeContext()
        out = io.StringIO()
        with (
            mock.patch.object(runner, "_load_finance", return_value=watch),
            mock.patch.object(runner, "_deliver", return_value=(False, "failed")),
            redirect_stdout(out),
        ):
            runner.main(ctx)
        watch.acknowledge.assert_not_called()
        watch.release.assert_called_once_with(runner._app_root(), [event])
        self.assertEqual(
            json.loads(out.getvalue()),
            {"ok": False, "delivered": 0, "failed": 1},
        )

    def test_watcher_failure_is_generic_and_records_failure(self) -> None:
        runner = _load_runner()
        watch = SimpleNamespace(
            check=mock.Mock(side_effect=RuntimeError("private detail")),
            mark_failure=mock.Mock(),
        )
        ctx = FakeContext()
        out = io.StringIO()
        with (
            mock.patch.object(runner, "_load_finance", return_value=watch),
            redirect_stdout(out),
        ):
            runner.main(ctx)
        watch.mark_failure.assert_called_once_with(
            runner._app_root(), "check-failed"
        )
        self.assertEqual(
            json.loads(out.getvalue()),
            {"ok": False, "delivered": 0, "failed": 0},
        )
        self.assertNotIn("private detail", " ".join(ctx.notifications))


if __name__ == "__main__":
    unittest.main()
