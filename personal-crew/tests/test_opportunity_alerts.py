"""Opportunity alerts: clean output, event-only transitions and safe delivery."""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import pathlib
import tempfile
import unittest

APP = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = APP / "skills" / "opportunity-alerts" / "scripts" / "opportunity_alerts.py"

spec = importlib.util.spec_from_file_location("opportunity_alerts", SCRIPT)
OA = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(OA)

NOW = dt.datetime(2026, 10, 22, 15, 42, tzinfo=dt.timezone.utc)


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        self.app = self.root / "app"
        self.state = self.root / "state"
        self.slug = "barcelona-jazz-2027"
        self.delivered: list[str] = []

    def watch(self, **overrides):
        option = {
            "id": "general",
            "label": "General admission",
            "url": "https://example.com/tickets",
            "fields": ["presence", "price"],
            "match": "General admission",
            "require_text": "Official tickets",
            "price_currency": "EUR",
            "action_label": "Open tickets",
            "trigger": {
                "presence": "appear",
                "max_price": {"amount": 120, "currency": "EUR"},
                "price_direction": "down",
                "price_delta_percent": 8,
            },
        }
        payload = {
            "schema": 1,
            "slug": self.slug,
            "kind": "event",
            "title": "Barcelona Jazz tickets",
            "subtitle": "Barcelona · 12 Jun 2027 · 2 adults",
            "enabled": True,
            "expires_at": "2027-06-13T00:00:00+02:00",
            "schedule": {"every_minutes": 30},
            "delivery": {"mode": "owner-imessage", "cooldown_minutes": 360},
            "failure_notice_after": 2,
            "notify_recovery": True,
            "options": [option],
            "checkpoints": [],
        }
        payload.update(overrides)
        path = OA.watch_path(self.app, payload["slug"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")
        return payload

    def page(self, text: str):
        return lambda _url: {"ok": True, "status": 200, "blocked": None, "text": text}

    def blocked(self, reason: str = "http_503"):
        return lambda _url: {"ok": False, "status": 503, "blocked": reason, "text": ""}

    def deliver_ok(self, text: str):
        self.delivered.append(text)
        return True, "imessage"

    def deliver_fail(self, text: str):
        self.delivered.append(text)
        return False, "bridge_timeout"

    def run_watch(self, fetch, *, dry=False, deliver=None, now=NOW, slug=None):
        return OA.run_watch(
            app_root=self.app,
            slug=slug or self.slug,
            state_root=self.state,
            now=now,
            dry=dry,
            fetch=fetch,
            deliver=deliver,
            write_state=not dry,
        )


class ValidationTests(unittest.TestCase):
    def test_accepts_a_public_https_watch(self) -> None:
        value = Base()
        value.setUp()
        self.addCleanup(value.tmp.cleanup)
        raw = value.watch()
        normalized = OA.validate_watch(raw)
        self.assertEqual(normalized["slug"], value.slug)
        self.assertEqual(normalized["options"][0]["trigger"]["max_price"]["amount"], 120)

    def test_private_and_non_https_urls_are_refused(self) -> None:
        for url in (
            "http://example.com/tickets",
            "https://127.0.0.1/tickets",
            "https://192.168.1.10/tickets",
            "https://user:pass@example.com/tickets",
        ):
            with self.subTest(url=url), self.assertRaises(OA.WatchError):
                OA.normalize_https_url(url)

    def test_an_overlong_url_is_refused_before_it_can_be_truncated(self) -> None:
        with self.assertRaisesRegex(OA.WatchError, "at most 2048"):
            OA.normalize_https_url("https://example.com/" + ("x" * OA.MAX_URL_CHARS))

    def test_presence_requires_a_literal_match(self) -> None:
        value = Base()
        value.setUp()
        self.addCleanup(value.tmp.cleanup)
        raw = value.watch()
        raw["options"][0].pop("match")
        with self.assertRaisesRegex(OA.WatchError, "match is required"):
            OA.validate_watch(raw)

    def test_price_requires_a_trigger_that_can_fire(self) -> None:
        value = Base()
        value.setUp()
        self.addCleanup(value.tmp.cleanup)
        raw = value.watch()
        raw["options"][0]["trigger"] = {}
        with self.assertRaisesRegex(OA.WatchError, "price needs"):
            OA.validate_watch(raw)

    def test_unknown_keys_and_string_booleans_are_refused(self) -> None:
        value = Base()
        value.setUp()
        self.addCleanup(value.tmp.cleanup)
        raw = value.watch()
        raw["typo"] = True
        with self.assertRaisesRegex(OA.WatchError, "unknown key"):
            OA.validate_watch(raw)
        raw = value.watch()
        raw["enabled"] = "false"
        with self.assertRaisesRegex(OA.WatchError, "enabled must be true or false"):
            OA.validate_watch(raw)


class TransitionTests(Base):
    def test_presence_transition_alerts_once_with_clean_copy(self) -> None:
        self.watch()
        baseline, code = self.run_watch(self.page("Official tickets On sale soon"))
        self.assertEqual(code, 0)
        self.assertEqual(baseline["alerts"], [])
        self.assertEqual(self.delivered, [])

        summary, code = self.run_watch(
            self.page("Official tickets General admission €95"),
            deliver=self.deliver_ok,
        )
        self.assertEqual(code, 0)
        self.assertEqual(summary["alerts"], ["presence_found"])
        self.assertEqual(len(self.delivered), 1)
        text = self.delivered[0]
        self.assertTrue(text.startswith("✨ EVENT OPEN — Barcelona Jazz tickets"))
        self.assertIn("Barcelona · 12 Jun 2027 · 2 adults", text)
        self.assertIn("General admission is available now.", text)
        self.assertIn("https://example.com/tickets", text)
        self.assertIn("Checked 22 Oct ·", text)
        self.assertIn("No booking was made.", text)
        self.assertNotIn("**", text)

        again, code = self.run_watch(
            self.page("Official tickets General admission €95"),
            deliver=self.deliver_ok,
        )
        self.assertEqual(code, 0)
        self.assertEqual(again["alerts"], [])
        self.assertEqual(len(self.delivered), 1)

    def test_dry_run_does_not_advance_state_or_deliver(self) -> None:
        self.watch()
        self.run_watch(self.page("Official tickets On sale soon"))
        before = (self.state / self.slug / "last.json").read_bytes()
        summary, code = self.run_watch(
            self.page("Official tickets General admission €95"),
            dry=True,
        )
        self.assertEqual(code, 0)
        self.assertEqual(summary["alerts"], ["presence_found"])
        self.assertEqual(self.delivered, [])
        self.assertEqual(before, (self.state / self.slug / "last.json").read_bytes())

    def test_price_drop_uses_the_stated_currency_and_shows_old_and_new(self) -> None:
        self.watch()
        self.run_watch(self.page("Official tickets General admission €130"))
        summary, code = self.run_watch(
            self.page("Official tickets General admission €95"),
            deliver=self.deliver_ok,
        )
        self.assertEqual(code, 0)
        self.assertEqual(summary["alerts"], ["price_drop", "price_target"])
        self.assertIn("€130 → €95", self.delivered[0])
        self.assertIn("−", self.delivered[0])
        self.assertIn("−26.9%", self.delivered[0])
        self.assertNotIn("−-", self.delivered[0])
        self.assertIn("\n  ↗ Open tickets:", self.delivered[0])
        self.assertIn("At or below your €120 target", self.delivered[0])
        self.assertEqual(self.delivered[0].count("General admission"), 1)
        self.assertEqual(self.delivered[0].count("https://example.com/tickets"), 1)

    def test_currency_is_never_converted(self) -> None:
        self.watch()
        self.run_watch(self.page("Official tickets €120"))
        summary, code = self.run_watch(
            self.page("Official tickets General admission SEK 900"),
            deliver=self.deliver_ok,
        )
        self.assertEqual(code, 1)
        self.assertEqual(summary["alerts"], [])
        self.assertEqual(summary["options"]["general"]["status"], "blocked")
        self.assertIn("price_currency_not_stated", summary["options"]["general"]["reason"])

    def test_price_scan_stays_near_the_matched_item(self) -> None:
        self.watch()
        self.run_watch(self.page("Official tickets General admission €130"))
        page = (
            "Official tickets General admission €120\n"
            + ("unrelated catalogue text " * 80)
            + "Snack €1"
        )
        summary, code = self.run_watch(self.page(page), deliver=self.deliver_ok)
        self.assertEqual(code, 0)
        self.assertIn("price_target", summary["alerts"])
        self.assertIn("€120", self.delivered[0])
        self.assertNotIn("Snack", self.delivered[0])

    def test_absolute_move_uses_the_trigger_currency(self) -> None:
        payload = self.watch()
        option = payload["options"][0]
        option["price_currency"] = "SEK"
        option["trigger"] = {
            "price_delta_amount": {"amount": 10, "currency": "EUR"},
            "price_direction": "both",
        }
        self.watch(options=[option])
        self.run_watch(self.page("Official tickets General admission SEK 100"))
        summary, code = self.run_watch(
            self.page("Official tickets General admission SEK 80"),
            deliver=self.deliver_ok,
        )
        self.assertEqual(code, 0)
        self.assertEqual(summary["alerts"], [])

    def test_failed_delivery_stays_pending_then_sends_once(self) -> None:
        self.watch()
        self.run_watch(self.page("Official tickets On sale soon"))
        summary, code = self.run_watch(
            self.page("Official tickets General admission €95"),
            deliver=self.deliver_fail,
        )
        self.assertEqual(code, 1)
        self.assertFalse(summary["delivered"])
        pending = json.loads((self.state / self.slug / "last.json").read_text())
        self.assertEqual(len(pending["pending_events"]), 1)

        summary, code = self.run_watch(
            self.page("Official tickets General admission €95"),
            deliver=self.deliver_ok,
        )
        self.assertEqual(code, 0)
        self.assertTrue(summary["delivered"])
        self.assertEqual(len(self.delivered), 2)
        self.assertIn("General admission is available now", self.delivered[1])
        pending = json.loads((self.state / self.slug / "last.json").read_text())
        self.assertEqual(pending["pending_events"], [])

    def test_a_blocked_read_keeps_the_last_good_values_and_waits_two_runs(self) -> None:
        self.watch()
        self.run_watch(self.page("Official tickets General admission €95"))
        first, code = self.run_watch(self.blocked("http_503"), deliver=self.deliver_ok)
        self.assertEqual(code, 1)
        self.assertEqual(first["alerts"], [])
        second, code = self.run_watch(self.blocked("http_503"), deliver=self.deliver_ok)
        self.assertEqual(code, 1)
        self.assertEqual(second["alerts"], ["check_failed"])
        self.assertEqual(len(self.delivered), 1)
        self.assertIn("Last good result was kept", self.delivered[0])
        state = json.loads((self.state / self.slug / "last.json").read_text())
        self.assertEqual(state["reads"]["general"]["values"]["price"]["amount"], 95)

    def test_recovery_is_silent_unless_requested(self) -> None:
        self.watch()
        self.run_watch(self.page("Official tickets On sale soon"))
        self.run_watch(self.blocked(), deliver=self.deliver_ok)
        summary, code = self.run_watch(
            self.page("Official tickets On sale soon"),
            deliver=self.deliver_ok,
        )
        self.assertEqual(code, 0)
        self.assertEqual(summary["alerts"], ["recovered"])
        self.assertTrue(self.delivered[0].startswith("✅ WATCH RECOVERED"))

    def test_checkpoint_fires_once(self) -> None:
        self.watch(checkpoints=[{
            "id": "final-check",
            "label": "Final ticket check",
            "at": "2026-10-22T15:40:00+00:00",
            "url": "https://example.com/tickets",
        }])
        self.run_watch(self.page("Official tickets On sale soon"), now=NOW - dt.timedelta(minutes=5))
        summary, code = self.run_watch(
            self.page("Official tickets On sale soon"),
            deliver=self.deliver_ok,
        )
        self.assertEqual(code, 0)
        self.assertEqual(summary["alerts"], ["checkpoint"])
        self.assertIn("Final ticket check", self.delivered[0])
        again, _ = self.run_watch(
            self.page("Official tickets On sale soon"),
            deliver=self.deliver_ok,
            now=NOW + dt.timedelta(minutes=1),
        )
        self.assertEqual(again["alerts"], [])


class OutputTests(Base):
    def event_message(self, kind: str, events: list[dict], title="Something"):
        watch = OA.validate_watch({
            **self.watch(kind=kind, title=title),
            "slug": "output-example",
        })
        return OA.render_message(watch, events, NOW)

    def test_travel_deal_and_gone_headings_are_distinct(self) -> None:
        found = [{
            "type": "presence_found", "option": "train", "label": "SJ overnight",
            "to": {"present": True}, "url": "https://example.com/sj",
            "action_label": "Open SJ",
        }]
        self.assertTrue(self.event_message("travel", found, "Stockholm → Narvik")
                        .startswith("🧭 NEW OPTION"))
        self.assertTrue(self.event_message("deal", found, "Barcelona hotel")
                        .startswith("💸 GOOD DEAL"))
        gone = [{
            "type": "presence_gone", "option": "train", "label": "SJ overnight",
            "url": "https://example.com/sj",
        }]
        self.assertTrue(self.event_message("travel", gone, "Stockholm → Narvik")
                        .startswith("⚠️ GONE"))

    def test_mixed_update_is_coalesced_and_capped(self) -> None:
        events = []
        for index in range(9):
            events.append({
                "type": "presence_found", "option": f"ticket-{index}",
                "label": f"Ticket {index + 1}", "url": "https://example.com/t",
            })
        text = self.event_message("ticket", events, "Festival")
        self.assertIn("Plus 4 more update(s)", text)
        self.assertLessEqual(len(text.splitlines()), OA.MAX_MESSAGE_LINES)
        self.assertTrue(text.endswith("No booking was made."))

    def test_footer_survives_a_full_multi_line_update(self) -> None:
        events = []
        for index in range(9):
            events.append({
                "type": "price_drop",
                "option": f"ticket-{index}",
                "label": f"Ticket {index + 1}",
                "from": {"amount": 150, "currency": "EUR"},
                "to": {"amount": 95, "currency": "EUR"},
                "delta": -55,
                "percent": -36.7,
                "url": "https://example.com/t",
            })
        text = self.event_message("ticket", events, "Festival")
        self.assertLessEqual(len(text.splitlines()), OA.MAX_MESSAGE_LINES)
        self.assertIn("Plus ", text)
        self.assertIn("Checked 22 Oct", text)
        self.assertTrue(text.endswith("No booking was made."))

    def test_character_cap_keeps_whole_blocks_and_footer(self) -> None:
        events = []
        url = "https://example.com/" + ("x" * 2_000)
        for index in range(6):
            events.append({
                "type": "presence_found",
                "option": f"ticket-{index}",
                "label": f"Ticket {index + 1}",
                "to": {"present": True},
                "url": url,
                "action_label": "Open tickets",
            })
        text = self.event_message("ticket", events, "Festival")
        self.assertLessEqual(len(text), OA.MAX_MESSAGE_CHARS)
        self.assertLessEqual(len(text.splitlines()), OA.MAX_MESSAGE_LINES)
        self.assertIn("Plus ", text)
        self.assertTrue(text.endswith("No booking was made."))


class InstallAndDueTests(Base):
    def test_default_state_root_is_in_preserved_app_data(self) -> None:
        self.assertEqual(
            OA.default_state_root(self.app),
            self.app / "data" / "alerts" / "_state",
        )

    def test_install_validates_and_writes_only_the_watch(self) -> None:
        source = self.root / "incoming.json"
        payload = self.watch()
        OA.watch_path(self.app, self.slug).unlink()
        source.write_text(json.dumps(payload), encoding="utf-8")
        result = OA.install_watch(self.app, source)
        self.assertTrue(result["ok"])
        self.assertEqual(OA.load_watch(self.app, self.slug)["title"], payload["title"])
        with self.assertRaisesRegex(OA.WatchError, "already exists"):
            OA.install_watch(self.app, source)
        self.assertFalse(OA.set_enabled(self.app, self.slug, False)["enabled"])
        self.assertFalse(OA.load_watch(self.app, self.slug)["enabled"])

    def test_replace_keeps_a_superseded_copy(self) -> None:
        source = self.root / "incoming.json"
        payload = self.watch()
        OA.watch_path(self.app, self.slug).unlink()
        source.write_text(json.dumps(payload), encoding="utf-8")
        OA.install_watch(self.app, source)
        payload["title"] = "Barcelona Jazz tickets, revised"
        source.write_text(json.dumps(payload), encoding="utf-8")
        OA.install_watch(self.app, source, replace=True)
        backups = list(OA.watch_path(self.app, self.slug).parent.glob("watch.json.superseded-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(json.loads(backups[0].read_text())["title"], "Barcelona Jazz tickets")

    def test_due_respects_interval_and_expiry(self) -> None:
        self.watch()
        first = OA.run_due(app_root=self.app, state_root=self.state, now=NOW, dry=False,
                           deliver=self.deliver_ok, fetch=self.page("Official tickets On sale soon"))
        self.assertEqual(first["checked"], 1)
        state_file = self.state / self.slug / "last.json"
        self.assertTrue(state_file.is_file())
        too_soon = OA.run_due(
            app_root=self.app, state_root=self.state,
            now=NOW + dt.timedelta(minutes=10), dry=False, deliver=self.deliver_ok,
            fetch=self.page("Official tickets On sale soon"),
        )
        self.assertEqual(too_soon["results"], [])

    def test_expired_watch_never_checks_the_page(self) -> None:
        self.watch(expires_at="2026-10-22T15:41:00+00:00")
        summary, code = self.run_watch(self.page("never fetched"), deliver=self.deliver_ok)
        self.assertEqual(code, 0)
        self.assertTrue(summary["expired"])
        self.assertFalse((self.state / self.slug / "last.json").exists())


class HostRunnerTests(Base):
    def test_host_runner_uses_imessage_then_dashboard_fallback(self) -> None:
        spec = importlib.util.spec_from_file_location(
            "personal_crew_opportunity_watch_cron",
            APP / "crons" / "opportunity_watch.py",
        )
        cron = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(cron)

        class Ctx:
            def __init__(self, fail_imessage: bool):
                self.fail_imessage = fail_imessage
                self.calls = []

            def notify(self, text, **kwargs):
                self.calls.append((text, kwargs))
                if self.fail_imessage and kwargs.get("session") == "imessage":
                    raise RuntimeError("bridge unavailable")
                return {"ok": True, "delivered_to": "imessage" if kwargs.get("session") else "notification"}

        ok = Ctx(False)
        self.assertEqual(cron.deliver(ok, "hello"), (True, "imessage"))
        self.assertEqual(ok.calls[0][1], {"session": "imessage"})

        fallback = Ctx(True)
        delivered, detail = cron.deliver(
            fallback,
            "hello",
            bridge_sender=lambda text, app_root=None: (True, "imessage-bridge"),
        )
        self.assertEqual((delivered, detail), (True, "imessage-bridge"))
        self.assertEqual(len(fallback.calls), 1)

        dashboard = Ctx(True)
        delivered, detail = cron.deliver(
            dashboard,
            "hello",
            bridge_sender=lambda text, app_root=None: (False, "bridge_unavailable"),
        )
        self.assertTrue(delivered)
        self.assertIn("dashboard-fallback", detail)
        self.assertEqual(dashboard.calls[1][1], {})

    def test_repeated_config_error_is_not_notified_on_every_tick(self) -> None:
        spec = importlib.util.spec_from_file_location(
            "personal_crew_opportunity_watch_cron_errors",
            APP / "crons" / "opportunity_watch.py",
        )
        cron = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(cron)
        errors = [{"slug": "broken", "error": "schema must be 1"}]
        self.assertTrue(cron._error_notice_due(errors, self.state, now=NOW))
        self.assertFalse(cron._error_notice_due(errors, self.state, now=NOW + dt.timedelta(hours=1)))
        changed = [{"slug": "broken", "error": "expires_at must be an ISO timestamp"}]
        self.assertTrue(cron._error_notice_due(changed, self.state, now=NOW + dt.timedelta(hours=2)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
