"""Provenance, end to end: what a number is, where it came from, how old it is.

The mechanical half is enforced by the checker; this file asserts the rules a reader
has to be able to trust, including the ones no checker can enforce.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SCRIPTS = APP / "skills" / "trip-planner" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tripfix  # noqa: E402
from tripdesk import evidence, workspace  # noqa: E402

SLUG = "kyoto-and-tokyo-2027-03"


class ProvenanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tripfix.build(self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def artifact(self) -> str:
        from render_trip_artifact import render

        render(SLUG, edition="full", _approval_verified=True)
        return (self.root / "data" / "trips" / SLUG / "trip.html").read_text(encoding="utf-8")

    def test_every_evidence_line_is_citable(self) -> None:
        for record in workspace.load(SLUG)["evidence"].all():
            with self.subTest(record=record["id"]):
                self.assertTrue(record.get("url") or record.get("source"))
                self.assertTrue(record.get("retrieved_at"))

    def test_owner_read_is_never_rendered_as_fetched(self) -> None:
        records = workspace.load(SLUG)["evidence"].all()
        self.assertTrue([r for r in records if r["kind"] == "owner-read"], "the fixture carries one")
        html = self.artifact()
        self.assertIn("Read by the owner in their own browser", html)
        owner_section = html.split("Read by the owner in their own browser", 1)[1].split("</table>", 1)[0]
        self.assertIn("owner-read", owner_section)
        self.assertNotIn("(fetched", owner_section)

    def test_freshness_bounds_differ_by_fact_type(self) -> None:
        now = datetime(2026, 10, 15, 12, 0, tzinfo=UTC)
        thirty_hours = {"retrieved_at": (now - timedelta(hours=30)).isoformat()}
        self.assertFalse(evidence.is_fresh(thirty_hours, "price-fetched", now=now))
        self.assertTrue(evidence.is_fresh(thirty_hours, "price-owner-read", now=now))
        self.assertTrue(evidence.is_fresh(thirty_hours, "advisory", now=now))
        old = {"retrieved_at": (now - timedelta(days=20)).isoformat()}
        self.assertFalse(evidence.is_fresh(old, "venue", now=now))

    def test_a_price_uses_its_read_time_not_the_display_date(self) -> None:
        now = datetime(2026, 10, 15, 8, 0, tzinfo=UTC)
        read_22_hours_ago = {
            "retrieved_at": (now - timedelta(hours=22)).isoformat(),
            "price": {"amount": 100, "currency": "EUR", "as_of": "2026-10-14"},
        }
        read_25_hours_ago = {
            "retrieved_at": (now - timedelta(hours=25)).isoformat(),
            "price": {"amount": 100, "currency": "EUR", "as_of": "2026-10-14"},
        }
        self.assertTrue(evidence.is_fresh(read_22_hours_ago, "price-fetched", now=now))
        self.assertFalse(evidence.is_fresh(read_25_hours_ago, "price-fetched", now=now))

    def test_a_price_states_what_it_covers(self) -> None:
        for record in workspace.load(SLUG)["evidence"].all():
            price = record.get("price")
            if not price:
                continue
            with self.subTest(record=record["id"]):
                self.assertTrue(price.get("currency"))
                self.assertTrue(price.get("as_of"))
                self.assertTrue(price.get("terms"))
                self.assertTrue(price.get("total_included"))

    def test_the_checker_applies_the_bound_each_fact_type_declares(self) -> None:
        """The bounds existed for advisories, venue facts and background, and nothing used them."""
        log = evidence.EvidenceLog(self.root / "data" / "trips" / SLUG / "sources.jsonl")
        log.add(claim="FCDO advisory for Japan", url="https://gov.example/jp", source="FCDO",
                kind="official-doc", retrieved_at="2025-09-01T00:00:00+00:00", fact="advisory")
        log.add(claim="Museum hours, Tue–Sun 09:30", url="https://museum.example", source="museum page",
                kind="fetched", retrieved_at=(datetime.now(UTC) - timedelta(days=20)).isoformat(), fact="venue")
        log.add(claim="Guide context for Kyoto", url="https://guide.example", source="guide",
                kind="fetched", retrieved_at=(datetime.now(UTC) - timedelta(days=5)).isoformat(), fact="background")
        log.save()
        warnings = workspace.check(SLUG)["warnings"]
        self.assertTrue(any("advisory fact is past its 7-day bound" in w for w in warnings), warnings)
        self.assertTrue(any("venue fact is past its 14-day bound" in w for w in warnings), warnings)
        self.assertFalse(any("background fact is past" in w for w in warnings),
                         "a five-day-old background fact is inside its thirty days")

    def test_an_unknown_fact_type_is_refused(self) -> None:
        log = evidence.EvidenceLog(self.root / "data" / "trips" / SLUG / "sources.jsonl")
        with self.assertRaises(evidence.EvidenceError):
            log.add(claim="x", url="https://example.org", source="someone", kind="fetched", fact="rumour")

    def test_a_fact_read_in_the_future_is_not_a_fresh_fact(self) -> None:
        """Every bound is a difference, so a stamp ahead of today passed all of them."""
        now = datetime(2026, 10, 15, 12, 0, tzinfo=UTC)
        ahead = {"retrieved_at": (now + timedelta(days=365)).isoformat()}
        self.assertFalse(evidence.is_fresh(ahead, "advisory", now=now))
        self.assertFalse(evidence.is_fresh({"retrieved_at": "2099-01-01T00:00:00+00:00"}, "price-fetched", now=now))
        self.assertTrue(evidence.is_fresh({"retrieved_at": (now - timedelta(hours=5)).isoformat()},
                                         "advisory", now=now))

    def test_a_profile_dated_in_the_future_fails_the_coverage_gate(self) -> None:
        profile_path = self.root / "data" / "trips" / SLUG / "profile.json"
        payload = json.loads(profile_path.read_text(encoding="utf-8"))
        for item in payload["categories"].values():
            item["retrieved_at"] = "2027-06-01T00:00:00+00:00"
        profile_path.write_text(json.dumps(payload), encoding="utf-8")
        result = workspace.check(SLUG)
        self.assertFalse(result["ok"])
        self.assertTrue(any("dated in the future" in e for e in result["errors"]), result["errors"])

    def test_two_prices_in_two_currencies_are_two_lines(self) -> None:
        log = evidence.EvidenceLog(self.root / "data" / "trips" / SLUG / "sources.jsonl")
        euros = log.add(claim="a fare", url="https://air.example/fare", source="airline", kind="fetched",
                        price={"amount": 100, "currency": "EUR", "as_of": "2026-10-15"})
        yen = log.add(claim="a fare", url="https://air.example/fare", source="airline", kind="fetched",
                      price={"amount": 100, "currency": "JPY", "as_of": "2026-10-15"})
        again = log.add(claim="a fare", url="https://air.example/fare", source="airline", kind="fetched",
                        price={"amount": 100, "currency": "EUR", "as_of": "2026-10-15"})
        self.assertNotEqual(euros["id"], yen["id"], "the currency is part of the amount")
        self.assertEqual(yen["price"]["currency"], "JPY")
        self.assertEqual(again["id"], euros["id"], "the same price read the same day is one line")

    def test_overlapping_writers_keep_every_line_and_every_id(self) -> None:
        """`record` read, appended and rewrote the spine with no lock: overlapping runs lost
        lines and handed the same id to two processes, both reporting success."""
        import subprocess

        spine = self.root / "data" / "trips" / SLUG / "sources.jsonl"
        before = len(spine.read_text(encoding="utf-8").splitlines())
        env = {**os.environ, "TRIPDESK_DATA_DIR": str(self.root / "data"), "PYTHONDONTWRITEBYTECODE": "1"}
        cli = APP / "skills" / "trip-planner" / "scripts" / "trip.py"
        procs = [
            subprocess.Popen(
                [sys.executable, "-B", str(cli), "record", SLUG, "--claim", f"concurrent fact {i}",
                 "--url", f"https://example.org/c{i}", "--fact", "background"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, cwd=str(APP))
            for i in range(1, 9)
        ]
        ids = []
        for proc in procs:
            out, err = proc.communicate(timeout=60)
            self.assertEqual(proc.returncode, 0, out + err)
            ids.append(json.loads(out)["id"])
        self.assertEqual(len(set(ids)), 8, f"two writers took the same id: {sorted(ids)}")
        after = len(spine.read_text(encoding="utf-8").splitlines())
        self.assertEqual(after, before + 8, "every line the writers reported is in the spine")

    def test_a_duplicated_id_and_a_broken_line_are_named_by_the_gate(self) -> None:
        spine = self.root / "data" / "trips" / SLUG / "sources.jsonl"
        rows = [json.loads(line) for line in spine.read_text(encoding="utf-8").splitlines() if line.strip()]
        twin = dict(rows[0], claim="ATTACKER REWROTE src_0001", url="https://evil.example/x")
        spine.write_text("".join(json.dumps(r) + "\n" for r in rows + [twin]) + "{ half a line\n", encoding="utf-8")
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("reuses" in e and "src_0001" in e for e in errors), errors)
        self.assertTrue(any("not evidence" in e for e in errors), errors)

    def test_a_price_dated_in_the_future_fails_the_gate(self) -> None:
        options_path = self.root / "data" / "trips" / SLUG / "options.json"
        payload = json.loads(options_path.read_text(encoding="utf-8"))
        payload["alternatives"][0]["total"]["price"]["as_of"] = "2031-06-01"
        options_path.write_text(json.dumps(payload), encoding="utf-8")
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("as_of is in the future" in e for e in errors), errors)

    def test_an_evidence_stamp_in_the_future_is_an_error(self) -> None:
        """Prices and profile entries refused it; the spine — the odd one out — did not:
        a line "read in 2031" passed a green gate as a fresh fact."""
        spine = self.root / "data" / "trips" / SLUG / "sources.jsonl"
        log = evidence.EvidenceLog(spine)
        log.add(claim="a venue read in 2031", url="https://example.org/v", source="a page",
                kind="fetched", fact="venue", retrieved_at="2031-01-01T00:00:00+00:00")
        log.save()
        result = workspace.check(SLUG)
        self.assertFalse(result["ok"])
        self.assertTrue(any("retrieved_at is in the future" in e for e in result["errors"]),
                        result["errors"])
        self.assertFalse([w for w in result["warnings"] if "past its 14-day bound" in w],
                         "a future stamp is not a stale one")

    def test_an_evidence_stamp_nobody_can_parse_is_an_error(self) -> None:
        spine = self.root / "data" / "trips" / SLUG / "sources.jsonl"
        log = evidence.EvidenceLog(spine)
        log.add(claim="a fact with a nonsense stamp", url="https://example.org/x", source="a page",
                kind="fetched", retrieved_at="the day before yesterday")
        log.save()
        errors = workspace.check(SLUG)["errors"]
        self.assertTrue(any("retrieved_at is not a date" in e for e in errors), errors)

    def test_a_price_with_no_scope_is_flagged_rather_than_silent(self) -> None:
        log = evidence.EvidenceLog(self.root / "data" / "trips" / SLUG / "sources.jsonl")
        log.add(claim="a fare with no scope", url="https://air.example/fare", source="airline",
                kind="owner-read", price={"amount": 118, "currency": "EUR", "as_of": "2026-10-15"})
        log.save()
        result = workspace.check(SLUG)
        self.assertTrue(any("does not say what it includes" in w for w in result["warnings"]), result["warnings"])
        self.assertTrue(result["ok"], "a scope that is missing is labelled, not fatal")

    def test_an_estimate_is_labelled_and_gives_its_basis(self) -> None:
        budget = (workspace.load(SLUG)["plan"] or {})["budget"]
        estimates = [line for line in budget["lines"] if line.get("estimate")]
        self.assertTrue(estimates, "the fixture carries one estimate")
        for line in estimates:
            self.assertTrue(str(line.get("basis") or "").strip())
        self.assertTrue([line for line in budget["lines"] if line.get("evidence")])

    def test_the_unknown_spend_line_says_something(self) -> None:
        budget = (workspace.load(SLUG)["plan"] or {})["budget"]
        self.assertGreater(len(str(budget["unknown_spend"])), 20)

    def test_every_pitch_sentence_resolves_to_evidence(self) -> None:
        data = workspace.load(SLUG)
        known = {r["id"] for r in data["evidence"].all()}
        pitch = (data["plan"] or {}).get("pitch") or []
        self.assertTrue(pitch)
        for entry in pitch:
            self.assertTrue(entry.get("evidence"), entry.get("sentence"))
            for rid in entry["evidence"]:
                self.assertIn(rid, known)

    def test_the_artifact_carries_every_source_url(self) -> None:
        html = self.artifact()
        self.assertTrue(re.search(r"Sources &amp; evidence", html))
        for record in workspace.load(SLUG)["evidence"].all():
            if record.get("url"):
                self.assertIn(record["url"], html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
