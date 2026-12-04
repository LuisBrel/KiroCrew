"""ego-browser site packs (references/sites/) and their tools (tools/sites/).

Offline only: no browser, no Ego Lite, no network, no Google, YouTube, Scholar or arXiv.
URL builders are checked against golden strings, the linter against the shipped packs and
planted errors, the read-back verifier against a mocked page, and the tier gate against
its rules. MutationTests re-load each tool with one guard broken and check the matching
probe stops catching the fault, so every guard here is load-bearing.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "vendor-skills" / "ego-browser"
SITES = SKILL / "references" / "sites"
TOOLS = SKILL / "tools" / "sites"
INDEXES = {"common.md", "README.md"}
DRIVE_ID = "1AbCdEfGhIjKlMnOpQrStUvWxYz0123456789_-x"


def load(name: str, source: str | None = None):
    path = TOOLS / f"{name}.py"
    if source is None:
        spec = importlib.util.spec_from_file_location(f"pc_sites_{name}", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[module.__name__] = module  # dataclasses look their module up here
        spec.loader.exec_module(module)
        return module
    module = types.ModuleType(f"pc_sites_{name}_mutant")
    module.__file__ = str(path)
    sys.modules[module.__name__] = module
    exec(compile(source, str(path), "exec"), module.__dict__)
    return module


URLS, TIERS, LINT, READBACK = (load(n) for n in ("urls", "tiers", "lint_pack", "readback"))
TABLE = TIERS.load()


def run(argv, cwd=SKILL):
    return subprocess.run([sys.executable, "-B", *argv], cwd=cwd, capture_output=True, text=True, timeout=120)


def packs() -> list[Path]:
    return [p for p in sorted(SITES.glob("*.md")) if p.name not in INDEXES]


class UrlBuilderTests(unittest.TestCase):
    GOLDEN = [
        (URLS.gmail_view, ("inbox",), {}, "https://mail.google.com/mail/u/0/#inbox"),
        (URLS.gmail_search, ("from:alice has:attachment a+b",), {},
         "https://mail.google.com/mail/u/0/#search/from%3Aalice+has%3Aattachment+a%2Bb"),
        (URLS.gmail_search, ('subject:"q3 plan" newer_than:2d',), {"account": 1},
         "https://mail.google.com/mail/u/1/#search/subject%3A%22q3+plan%22+newer_than%3A2d"),
        (URLS.gmail_label, ("Parent/Child",), {}, "https://mail.google.com/mail/u/0/#label/Parent%2FChild"),
        (URLS.gmail_thread, ("FMfcgzQXJWDsKmXn",), {}, "https://mail.google.com/mail/u/0/#all/FMfcgzQXJWDsKmXn"),
        (URLS.gmail_compose, (), {"to": ["a@example.com", "b@example.com"], "subject": "Hi there", "body": "L1\nL2"},
         "https://mail.google.com/mail/u/0/?view=cm&fs=1&to=a%40example.com%2Cb%40example.com&su=Hi%20there&body=L1%0AL2"),
        (URLS.gmail_settings, ("filters",), {}, "https://mail.google.com/mail/u/0/#settings/filters"),
        (URLS.drive_view, ("shared",), {}, "https://drive.google.com/drive/u/0/shared-with-me"),
        (URLS.drive_folder, (DRIVE_ID,), {}, f"https://drive.google.com/drive/u/0/folders/{DRIVE_ID}"),
        (URLS.drive_file, (DRIVE_ID,), {}, f"https://drive.google.com/file/d/{DRIVE_ID}/view"),
        (URLS.drive_search, ("type:pdf title:'tax 2025'",), {},
         "https://drive.google.com/drive/u/0/search?q=type%3Apdf%20title%3A%27tax%202025%27"),
        (URLS.doc_url, ("doc", DRIVE_ID, "view"), {}, f"https://docs.google.com/document/d/{DRIVE_ID}/view"),
        (URLS.doc_url, ("form", DRIVE_ID, "viewform"), {}, f"https://docs.google.com/forms/d/{DRIVE_ID}/viewform"),
        (URLS.doc_export, ("doc", DRIVE_ID, "txt"), {}, f"https://docs.google.com/document/d/{DRIVE_ID}/export?format=txt"),
        (URLS.doc_export, ("sheet", DRIVE_ID, "csv"), {"gid": "0"},
         f"https://docs.google.com/spreadsheets/d/{DRIVE_ID}/export?format=csv&gid=0"),
        (URLS.doc_export, ("slides", DRIVE_ID, "pptx"), {}, f"https://docs.google.com/presentation/d/{DRIVE_ID}/export/pptx"),
        (URLS.doc_new, ("sheet",), {}, "https://sheets.new"),
        (URLS.form_responses, (DRIVE_ID,), {}, f"https://docs.google.com/forms/d/{DRIVE_ID}/edit#responses"),
        (URLS.calendar_view, ("week", "2026-10-05"), {}, "https://calendar.google.com/calendar/u/0/r/week/2026/10/5"),
        (URLS.calendar_search, ("dentist visit",), {}, "https://calendar.google.com/calendar/u/0/r/search?q=dentist%20visit"),
        (URLS.calendar_new_event, ("Review & plan", "20261002T100000", "20261002T103000"),
         {"guests": ["a@example.com"], "ctz": "Europe/Madrid"},
         "https://calendar.google.com/calendar/u/0/render?action=TEMPLATE&text=Review%20%26%20plan"
         "&dates=20261002T100000%2F20261002T103000&add=a%40example.com&ctz=Europe%2FMadrid"),
        (URLS.calendar_new_event, ("Holiday", "20261012", "20261013"), {},
         "https://calendar.google.com/calendar/u/0/render?action=TEMPLATE&text=Holiday&dates=20261012%2F20261013"),
        (URLS.tasks_home, (), {}, "https://calendar.google.com/calendar/u/0/r/tasks"),
        (URLS.contacts_url, ("search", "Ana Ruiz"), {}, "https://contacts.google.com/u/0/search/Ana%20Ruiz"),
        (URLS.scholar_search, ('author:"d knuth" tex',), {"ylo": "2020", "by_date": True},
         "https://scholar.google.com/scholar?hl=en&q=author%3A%22d%20knuth%22%20tex&as_ylo=2020&scisbd=1"),
        (URLS.scholar_search, ("graph neural networks",), {"start": 10},
         "https://scholar.google.com/scholar?hl=en&q=graph%20neural%20networks&start=10"),
        (URLS.scholar_cited_by, ("1234567890123456789",), {},
         "https://scholar.google.com/scholar?cites=1234567890123456789&hl=en"),
        (URLS.scholar_versions, ("42",), {}, "https://scholar.google.com/scholar?cluster=42&hl=en"),
        (URLS.scholar_author, ("abcdEFGH1234",), {}, "https://scholar.google.com/citations?user=abcdEFGH1234&hl=en"),
        (URLS.scholar_page, ("alerts",), {}, "https://scholar.google.com/scholar_alerts?view_op=list_alerts"),
        (URLS.arxiv_abs, ("arXiv:2401.01234v2",), {}, "https://arxiv.org/abs/2401.01234v2"),
        (URLS.arxiv_abs, ("math/0611800v2",), {}, "https://arxiv.org/abs/math/0611800v2"),
        (URLS.arxiv_pdf, ("hep-th/9901001",), {}, "https://arxiv.org/pdf/hep-th/9901001"),
        (URLS.arxiv_html, ("0706.1234",), {}, "https://arxiv.org/html/0706.1234"),
        (URLS.arxiv_bibtex, ("2401.01234",), {}, "https://arxiv.org/bibtex/2401.01234"),
        (URLS.arxiv_listing, ("cs.AI", "new"), {}, "https://arxiv.org/list/cs.AI/new"),
        (URLS.arxiv_listing, ("cs.HC", "2026-09"), {}, "https://arxiv.org/list/cs.HC/2026-09"),
        (URLS.arxiv_search, ("diffusion & transformers",), {"field": "title", "size": 25},
         "https://arxiv.org/search/?query=diffusion%20%26%20transformers&searchtype=title&abstracts=show&size=25"),
        (URLS.yt_search, ("a b&c",), {}, "https://www.youtube.com/results?search_query=a+b%26c"),
        (URLS.yt_watch, ("dQw4w9WgXcQ",), {"t": 90}, "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=90s"),
        (URLS.yt_watch, ("dQw4w9WgXcQ",), {"playlist": "PLabc123", "index": 3},
         "https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PLabc123&index=3"),
        (URLS.yt_playlist, ("WL",), {}, "https://www.youtube.com/playlist?list=WL"),
        (URLS.yt_channel, ("@some.handle", "videos"), {}, "https://www.youtube.com/@some.handle/videos"),
        (URLS.yt_feed, ("liked",), {}, "https://www.youtube.com/playlist?list=LL"),
        (URLS.studio_url, ("edit", "dQw4w9WgXcQ"), {}, "https://studio.youtube.com/video/dQw4w9WgXcQ/edit"),
        (URLS.studio_url, ("upload",), {}, "https://www.youtube.com/upload"),
        (URLS.sj_journey, ("Stockholm Central", "Narvik station", "2027-01-04"), {},
         "https://www.sj.se/en/search-journey/choose-journey/Stockholm%20Central/Narvik%20station/2027-01-04"),
        (URLS.github_repo, ("kirodotdev", "KiroCrew"), {}, "https://github.com/kirodotdev/KiroCrew"),
        (URLS.github_issues, ("kirodotdev", "KiroCrew"), {}, "https://github.com/kirodotdev/KiroCrew/issues"),
        (URLS.github_pulls, ("kirodotdev", "KiroCrew"), {}, "https://github.com/kirodotdev/KiroCrew/pulls"),
        (URLS.github_search, ("ego lite",), {}, "https://github.com/search?q=ego%20lite&type=repositories"),
        (URLS.github_search, ("state:open",), {"kind": "issues"},
         "https://github.com/search?q=state%3Aopen&type=issues"),
        (URLS.google_flights_search, ("BCN", "LIS", "2027-03-21"), {"ret": "2027-03-28"},
         "https://www.google.com/travel/flights?q=Flights%20from%20BCN%20to%20LIS%20on%202027-03-21%20through%202027-03-28&curr=EUR&hl=en"),
        (URLS.skyscanner_search, ("BCN", "LIS", "2027-03-21"), {"ret": "2027-03-28", "adults": 2},
         "https://www.skyscanner.net/transport/flights/bcn/lis/270321/270328/?adultsv2=2&cabinclass=economy&currency=EUR&locale=en-GB&market=ES"),
        (URLS.opodo_flights_search, ("BCN", "LIS", "2027-03-21"), {"ret": "2027-03-28", "adults": 2},
         "https://www.opodo.es/travel/#results/type=R;from=BCN;to=LIS;dep=2027-03-21;ret=2027-03-28;adults=2"
         ";buyPath=FLIGHTS_HOME_SEARCH_FORM;internalSearch=true"),
        (URLS.opodo_flights_search, ("BCN", "LIS", "2027-03-21"), {"adults": 2},
         "https://www.opodo.es/travel/#results/type=O;from=BCN;to=LIS;dep=2027-03-21;adults=2"
         ";buyPath=FLIGHTS_HOME_SEARCH_FORM;internalSearch=true"),
        (URLS.booking_search, ("Lisbon", "2027-03-21", "2027-03-28"), {"adults": 2},
         "https://www.booking.com/searchresults.html?ss=Lisbon&checkin=2027-03-21&checkout=2027-03-28&group_adults=2&no_rooms=1&group_children=0&selected_currency=EUR&lang=en-us"),
        (URLS.booking_search, ("Lisbon", "2027-03-21", "2027-03-25"), {"adults": 2, "property_type": "hostels"},
         "https://www.booking.com/searchresults.html?ss=Lisbon&checkin=2027-03-21&checkout=2027-03-25&group_adults=2&no_rooms=1&group_children=0&selected_currency=EUR&lang=en-us&nflt=ht_id%3D203"),
        (URLS.booking_search, ("Lisbon", "2027-03-21", "2027-03-25"), {"adults": 2, "property_type": "apartments"},
         "https://www.booking.com/searchresults.html?ss=Lisbon&checkin=2027-03-21&checkout=2027-03-25&group_adults=2&no_rooms=1&group_children=0&selected_currency=EUR&lang=en-us&nflt=ht_id%3D201"),
        (URLS.airbnb_search, ("Lisbon", "Portugal", "2027-03-21", "2027-03-25"), {"adults": 2},
         "https://www.airbnb.com/s/Lisbon--Portugal/homes?checkin=2027-03-21&checkout=2027-03-25&adults=2"),
        (URLS.airbnb_search, ("Kanazawa", "Japan", "2027-03-23", "2027-03-26"),
         {"adults": 2, "region": "Ishikawa"},
         "https://www.airbnb.com/s/Kanazawa--Ishikawa--Japan/homes?checkin=2027-03-23&checkout=2027-03-26&adults=2"),
    ]

    REFUSED = [
        (URLS.gmail_view, ("inbox/../settings",), {}),
        (URLS.gmail_thread, ("../../etc",), {}),
        (URLS.gmail_search, ("a\nb",), {}),
        (URLS.gmail_compose, (), {"to": ["a@example.com\r\nBcc: evil@example.com"]}),
        (URLS.gmail_compose, (), {"to": ["not-an-address"]}),
        (URLS.gmail_compose, (), {"subject": "line\nbreak"}),
        (URLS.gmail_view, ("inbox",), {"account": 12}),
        (URLS.drive_file, ("short",), {}),
        (URLS.drive_folder, ("https://evil.example/x",), {}),
        (URLS.doc_export, ("doc", DRIVE_ID, "xlsx"), {}),
        (URLS.doc_export, ("doc", DRIVE_ID, "txt"), {"gid": "0"}),
        (URLS.doc_url, ("doc", DRIVE_ID, "viewform"), {}),
        (URLS.doc_url, ("pdf", DRIVE_ID, "view"), {}),
        (URLS.calendar_view, ("week", "5/10/2026"), {}),
        (URLS.calendar_new_event, ("x", "20261002T100000", "20261002T090000"), {}),
        (URLS.calendar_new_event, ("x", "20261002", "20261002T090000"), {}),
        (URLS.calendar_new_event, ("x", "20261002", "20261003"), {"ctz": "Europe/Madrid; drop"}),
        (URLS.scholar_search, ("q",), {"start": 100}),
        (URLS.scholar_search, ("q",), {"start": 15}),
        (URLS.scholar_search, ("q",), {"ylo": "20x0"}),
        (URLS.scholar_author, ("short",), {}),
        (URLS.scholar_cited_by, ("12a",), {}),
        (URLS.arxiv_abs, ("2401.123",), {}),
        (URLS.arxiv_abs, ("../../etc/passwd",), {}),
        (URLS.arxiv_listing, ("cs.AI", "recent"), {}),
        (URLS.arxiv_listing, ("cs AI", "new"), {}),
        (URLS.arxiv_search, ("q",), {"size": 1000}),
        (URLS.yt_watch, ("tooShort",), {}),
        (URLS.yt_watch, ("dQw4w9WgXcQ",), {"t": -1}),
        (URLS.yt_channel, ("@a/b",), {}),
        (URLS.studio_url, ("edit", "x"), {}),
        (URLS.sj_journey, ("Stockholm Central", "Narvik station", "04/01/2027"), {}),
        (URLS.github_repo, ("bad owner", "repo"), {}),
        (URLS.github_repo, ("owner", "../etc"), {}),
        (URLS.github_search, ("q",), {"kind": "code"}),
        (URLS.github_search, ("x" * 201,), {}),
        (URLS.google_flights_search, ("BCN", "LIS", "21/03/2027"), {}),
        (URLS.google_flights_search, ("BCN", "LIS", "2027-03-28"), {"ret": "2027-03-21"}),
        (URLS.skyscanner_search, ("BCN", "LISN", "2027-03-21"), {}),
        (URLS.skyscanner_search, ("BCN", "LIS", "2027-03-21"), {"adults": 0}),
        (URLS.opodo_flights_search, ("BCN", "LIS", "21/03/2027"), {}),
        (URLS.opodo_flights_search, ("BCN", "LIS", "2027-03-28"), {"ret": "2027-03-21"}),
        (URLS.opodo_flights_search, ("BCN", "LIS", "2027-03-21"), {"adults": 10}),
        (URLS.booking_search, ("Lisbon", "2027-03-28", "2027-03-21"), {}),
        (URLS.booking_search, ("Lisbon", "2027-03-21", "2027-03-25"), {"property_type": "castles"}),
        (URLS.airbnb_search, ("Lisbon", "Portugal", "2027-03-25", "2027-03-21"), {}),
        (URLS.airbnb_search, ("", "Portugal", "2027-03-21", "2027-03-25"), {}),
        (URLS.airbnb_search, ("Kanazawa", "Japan", "2027-03-23", "2027-03-26"), {"region": ""}),
        # A path segment of ".." resolves away from the page the pack documents, and an
        # empty one becomes a double slash: quote() is not validation.
        (URLS.sj_journey, ("..", "Narvik", "2026-01-01"), {}),
        (URLS.sj_journey, ("Stockholm", "..", "2026-01-01"), {}),
        (URLS.sj_journey, ("", "Narvik", "2026-01-01"), {}),
        (URLS.contacts_url, ("search", ".."), {}),
        (URLS.contacts_url, ("search", ""), {}),
        # Occupancy is bounded at both ends, like the other travel builders.
        (URLS.booking_search, ("Lisbon", "2027-03-21", "2027-03-28"), {"adults": 0}),
        (URLS.booking_search, ("Lisbon", "2027-03-21", "2027-03-28"), {"adults": 10 ** 9}),
        (URLS.booking_search, ("Lisbon", "2027-03-21", "2027-03-28"), {"children": 999999}),
        (URLS.booking_search, ("Lisbon", "2027-03-21", "2027-03-28"), {"rooms": 99}),
        (URLS.booking_search, ("Lisbon", "2027-03-21", "2027-03-28"), {"lang": "en-us&x=1"}),
        # `show` is validated whenever it is passed, not only for a dated listing.
        (URLS.arxiv_listing, ("cs.AI", "new"), {"show": 7}),
        (URLS.arxiv_listing, ("cs.AI", "new"), {"skip": -1}),
    ]

    def test_golden(self) -> None:
        for fn, args, kwargs, want in self.GOLDEN:
            with self.subTest(fn=fn.__name__, args=args):
                self.assertEqual(fn(*args, **kwargs), want)

    def test_refused(self) -> None:
        for fn, args, kwargs in self.REFUSED:
            with self.subTest(fn=fn.__name__, args=args, kwargs=kwargs):
                with self.assertRaises(ValueError):
                    fn(*args, **kwargs)

    def test_every_builder_is_https_and_has_a_golden_case(self) -> None:
        covered = {fn.__name__ for fn, *_ in self.GOLDEN}
        self.assertEqual(set(URLS.BUILDERS) - covered, set())
        for fn, args, kwargs, want in self.GOLDEN:
            self.assertTrue(want.startswith("https://"), want)

    def test_command_line(self) -> None:
        ok = run([str(TOOLS / "urls.py"), "arxiv_abs", "2401.01234"])
        self.assertEqual((ok.returncode, ok.stdout.strip()), (0, "https://arxiv.org/abs/2401.01234"))
        lists = run([str(TOOLS / "urls.py"), "gmail_compose", "to=a@example.com,b@example.com", "subject=Hi"])
        self.assertIn("to=a%40example.com%2Cb%40example.com", lists.stdout)
        bad = run([str(TOOLS / "urls.py"), "yt_watch", "nope"])
        self.assertEqual(bad.returncode, 2)
        self.assertIn("refused", bad.stderr)
        self.assertEqual(run([str(TOOLS / "urls.py"), "no_such_builder"]).returncode, 2)
        self.assertEqual(run([str(TOOLS / "urls.py"), "--list"]).returncode, 0)


class TierTableTests(unittest.TestCase):
    MUST_BE_T2 = ("gmail.send", "gmail.schedule-send", "gmail.trash", "gmail.unsubscribe", "gmail.report-spam",
                  "gmail.filter", "gmail.settings-change", "gmail.block-sender",
                  "google-drive-docs.share", "google-drive-docs.change-access", "google-drive-docs.upload",
                  "google-drive-docs.comment", "google-drive-docs.edit-shared", "google-drive-docs.trash",
                  "google-calendar-tasks-contacts-forms.event-create-invite",
                  "google-calendar-tasks-contacts-forms.event-edit-invite",
                  "google-calendar-tasks-contacts-forms.rsvp", "google-calendar-tasks-contacts-forms.event-delete",
                  "google-calendar-tasks-contacts-forms.form-publish",
                  "google-scholar.alert-create", "google-scholar.settings-change", "google-scholar.library-remove",
                  "youtube.like", "youtube.subscribe", "youtube.comment", "youtube.studio-upload",
                  "youtube.studio-edit-details", "youtube.studio-visibility", "youtube.playlist-visibility",
                  "generic-site.buy", "generic-site.sign-in", "generic-site.submit-form", "generic-site.upload",
                  "generic-site.delete", "generic-site.change-setting", "generic-site.cookie-consent")

    def test_table_shape(self) -> None:
        self.assertEqual(set(TABLE["tiers"]), {"T0", "T1", "T2"})
        self.assertEqual(set(TABLE["sites"]), {p.stem for p in packs()})
        self.assertEqual(sum(len(a) for a in TABLE["sites"].values()), 153)

    def test_outbound_and_destructive_actions_are_t2(self) -> None:
        for action in self.MUST_BE_T2:
            self.assertEqual(TIERS.tier_of(action, TABLE), "T2", action)

    def test_arxiv_is_read_only(self) -> None:
        self.assertEqual(set(TABLE["sites"]["arxiv"].values()), {"T0"})

    def test_bad_tier_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "tiers.json"
            bad.write_text(json.dumps({"tiers": {}, "sites": {"x": {"y": "T3"}}}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unknown tier"):
                TIERS.load(bad)

    def test_command_line(self) -> None:
        proc = run([str(TOOLS / "tiers.py"), "gmail.send"])
        self.assertEqual(proc.returncode, 0)
        self.assertIn("gmail.send: T2.", proc.stdout)
        self.assertEqual(run([str(TOOLS / "tiers.py"), "gmail.nope"]).returncode, 2)
        self.assertIn("T0  arxiv.pdf", run([str(TOOLS / "tiers.py"), "--site", "arxiv"]).stdout)


class GateTests(unittest.TestCase):
    def test_t0_needs_nothing(self) -> None:
        self.assertTrue(TIERS.gate("arxiv.abstract").allowed)

    def test_t1_needs_task_authorization(self) -> None:
        self.assertFalse(TIERS.gate("gmail.archive").allowed)
        self.assertTrue(TIERS.gate("gmail.archive", task_authorized=True).allowed)

    def test_t2_needs_an_approved_preview(self) -> None:
        self.assertFalse(TIERS.gate("gmail.send", task_authorized=True).allowed)
        decision = TIERS.gate("gmail.send", approved=True)
        self.assertTrue(decision.allowed)
        self.assertEqual(decision.tier, "T2")

    def test_bulk_needs_the_confirmed_count(self) -> None:
        self.assertFalse(TIERS.gate("gmail.archive", task_authorized=True, count=3).allowed)
        self.assertFalse(TIERS.gate("gmail.archive", task_authorized=True, count=3, confirmed_count=2).allowed)
        self.assertTrue(TIERS.gate("gmail.archive", task_authorized=True, count=3, confirmed_count=3).allowed)
        self.assertFalse(TIERS.gate("gmail.trash", approved=True, count=5).allowed)
        self.assertTrue(TIERS.gate("gmail.trash", approved=True, count=5, confirmed_count=5).allowed)
        self.assertTrue(TIERS.gate("arxiv.pdf", count=4).allowed)

    def test_unknown_action_and_bad_count_are_refused(self) -> None:
        unknown = TIERS.gate("gmail.delete-forever", task_authorized=True, approved=True)
        self.assertFalse(unknown.allowed)
        self.assertIn("treat it as T2", unknown.reason)
        self.assertFalse(TIERS.gate("not-a-site.x", approved=True).allowed)
        self.assertFalse(TIERS.gate("gmail.archive", task_authorized=True, count=0).allowed)


PLANTS = {
    # name: (old text in gmail.md, new text, expected code)
    "unknown verb": ('await page.click("<ref: Move to Inbox button>"', 'await page.tap("<ref: Move to Inbox button>"', "P010"),
    "unknown helper": ('await reuseOrGoto(page, "<urls.py gmail_view spam>");', 'await openSpam(page);', "P010"),
    "missing tier": ("### gmail.star - Star or unstar\nTier: T1\n", "### gmail.star - Star or unstar\n", "P004"),
    "tier mismatch": ("### gmail.send - Send a draft, reply or forward\nTier: T2",
                      "### gmail.send - Send a draft, reply or forward\nTier: T1", "P005"),
    "T2 without gate": ("// GATE: show the preview block (To, Cc", "// show the preview block (To, Cc", "P008"),
    "T2 without approval": ("Approval: the preview block with every recipient", "Notes: the preview block", "P008"),
    "T1 without read-back": ("Read-back: `gmail_view snoozed`", "Notes: `gmail_view snoozed`", "P007"),
    "bulk without count": ("Approval: the list and the count; Luis's yes names the count.\nNotes: never",
                           "Approval: the list; Luis says yes.\nNotes: never", "P009"),
    "no recipe": ("Link: `gmail_view inbox` (also starred, snoozed, imp, sent, scheduled, drafts, all, spam, trash) (obs)\nRecipe:\n```js",
                  "Link: `gmail_view inbox` (also starred, snoozed, imp, sent, scheduled, drafts, all, spam, trash) (obs)\nRecipe:\n```text",
                  "P006"),
    "short timeout": ('{ state: "visible", timeout: 10_000 }', '{ state: "visible", timeout: 20 }', "P011"),
    "retired helper": ("console.log(await page.snapshot());\n```\nRead-back: `gmail_search 'is:muted",
                       "console.log(await snapshotText(page));\n```\nRead-back: `gmail_search 'is:muted", "P012"),
    "missing action": ("### gmail.mute - Mute a conversation", "### Mute a conversation (heading broken)", "P013"),
    "duplicate action": ("### gmail.mute - Mute a conversation", "### gmail.snooze - Mute a conversation", "P013"),
    "home path": ('"<task folder>/draft.txt"', '"/' + 'Users/luis/draft.txt"', "P015"),
    "password typing": ('await page.fill("<ref: label name field>", "<label name>");',
                        'await page.fill("<ref: password>", "<password>");', "P015"),
    "no research url": ("## Research\n", "## Research\n\nNone.\n\n## Sources\n", "P014"),
    "missing section": ("## Pacing\n", "## Speed\n", "P002"),
    "wrong site id": ("### gmail.mute - Mute", "### youtube.mute - Mute", "P003"),
}


def plant(old: str, new: str, name: str = "gmail.md") -> Path:
    text = (SITES / "gmail.md").read_text(encoding="utf-8")
    assert text.count(old) >= 1, old
    tmp = Path(tempfile.mkdtemp())
    path = tmp / name
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    return path


class LinterTests(unittest.TestCase):
    def test_shipped_packs_are_clean(self) -> None:
        findings = LINT.lint(sorted(SITES.glob("*.md")))
        self.assertEqual([str(f) for f in findings], [])

    def test_the_linter_really_checks_calls(self) -> None:
        names = LINT.api_names()
        calls = []
        for path in SITES.glob("*.md"):
            for _, block in LINT.js_blocks(path.read_text(encoding="utf-8").splitlines()):
                for line in block:
                    calls += LINT.CALL.findall(line) + LINT.ENTRY.findall(line)
        self.assertGreater(len(calls), 300)
        self.assertGreaterEqual(len(set(calls)), 20)
        self.assertIn("page.waitForEvent", names)

    def test_linter_checks_javascript_aliases_without_treating_json_as_code(self) -> None:
        lines = ["```json", '{"example": "page.retired()"}', "```", "```javascript",
                 "await p1.noSuchMethod();", "await p2.waitForTimeout(45_000);", "```"]
        blocks = list(LINT.js_blocks(lines))
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0][0], 5)
        findings = LINT.check_code("fixture.md", lines, LINT.api_names())
        self.assertEqual([(row.code, row.line) for row in findings], [("P010", 5), ("P011", 6)])
        self.assertNotIn("retired", " ".join(row.message for row in findings))

    def test_every_pack_action_matches_the_table(self) -> None:
        for path in packs():
            actions, dupes = LINT.parse_actions(path.read_text(encoding="utf-8").splitlines())
            self.assertEqual(dupes, [], path.name)
            self.assertEqual({a for _, a in actions}, set(TABLE["sites"][path.stem]), path.name)

    def test_planted_errors_are_caught(self) -> None:
        for label, (old, new, code) in PLANTS.items():
            with self.subTest(label):
                path = plant(old, new)
                try:
                    codes = {f.code for f in LINT.lint([path])}
                finally:
                    shutil.rmtree(path.parent)
                if code:
                    self.assertIn(code, codes)
                else:
                    self.assertTrue(codes, label)

    def test_unknown_site_file(self) -> None:
        path = plant("x", "x", name="instagram.md")
        try:
            self.assertEqual({f.code for f in LINT.lint([path])}, {"P001"})
        finally:
            shutil.rmtree(path.parent)

    def test_command_line(self) -> None:
        proc = run([str(TOOLS / "lint_pack.py"), "--all"])
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("0 finding(s)", proc.stdout)
        path = plant(*PLANTS["T2 without gate"][:2])
        try:
            bad = run([str(TOOLS / "lint_pack.py"), str(path)])
        finally:
            shutil.rmtree(path.parent)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("P008", bad.stdout)
        self.assertEqual(run([str(TOOLS / "lint_pack.py")]).returncode, 2)


SNAPSHOT = """page p1 https://mail.google.com/mail/u/0/#sent
- main
  - row "Luis Machado  Quarterly plan - see the attached draft  10:42"
  - status "Message
       sent"
  - button "Undo" [ref=@31]
"""


class MockPage:
    def __init__(self, text: str) -> None:
        self.text, self.calls = text, []

    def snapshot(self, scope: str = "only_within_viewport") -> str:
        self.calls.append(scope)
        return self.text


class ReadbackTests(unittest.TestCase):
    def test_landed_change_matches_on_a_mocked_page(self) -> None:
        page = MockPage(SNAPSHOT)
        result = READBACK.verify_page(page, expect=["Quarterly plan", "Message sent"], absent=["Draft"])
        self.assertTrue(result.ok, result.report())
        self.assertEqual(page.calls, ["full_page"])

    def test_missing_or_leftover_text_is_a_mismatch(self) -> None:
        result = READBACK.verify(SNAPSHOT, expect=["Budget 2027"], absent=["Undo"])
        self.assertFalse(result.ok)
        self.assertEqual((result.missing, result.unexpected), (["Budget 2027"], ["Undo"]))
        self.assertTrue(result.report().startswith("MISMATCH"))

    def test_a_check_must_check_something(self) -> None:
        with self.assertRaises(ValueError):
            READBACK.verify(SNAPSHOT)

    def test_exact_allows_only_the_allowlist(self) -> None:
        approved = "Hello Ana,\n\nSee you Friday.\n"
        self.assertTrue(READBACK.verify_exact("Hello Ana,  \r\n\r\nSee you Friday.", approved).ok)
        self.assertFalse(READBACK.verify_exact("Hello Ana,\nSee you Friday.", approved).ok)
        self.assertFalse(READBACK.verify_exact("Hello Ana,\n\nSee you friday.", approved).ok)
        nbsp = READBACK.verify_exact("Hello\u00a0Ana,\n\nSee you Friday.", approved)
        self.assertFalse(nbsp.ok)
        self.assertTrue(any("NO-BREAK SPACE" in c for c in nbsp.invisible))

    def test_command_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            observed = Path(tmp) / "readback.txt"
            observed.write_text(SNAPSHOT, encoding="utf-8")
            ok = run([str(TOOLS / "readback.py"), str(observed), "--expect", "Message sent"])
            bad = run([str(TOOLS / "readback.py"), str(observed), "--absent", "Undo"])
            none = run([str(TOOLS / "readback.py"), str(observed)])
            gone = run([str(TOOLS / "readback.py"), str(Path(tmp) / "missing.txt"), "--expect", "x"])
        self.assertEqual((ok.returncode, ok.stdout.splitlines()[0]), (0, "MATCH"))
        self.assertEqual(bad.returncode, 1)
        self.assertIn("still present: Undo", bad.stdout)
        self.assertEqual((none.returncode, gone.returncode), (2, 2))


class PackContentTests(unittest.TestCase):
    BRIEF = {
        "gmail": ("search", "read-thread", "label", "archive", "star", "save-attachment", "draft", "reply",
                  "forward", "send", "schedule-send", "filter", "unsubscribe", "report-spam", "trash"),
        "google-drive-docs": ("open", "read-text", "export", "create", "edit-private", "edit-shared", "comment",
                              "share", "change-access"),
        "google-calendar-tasks-contacts-forms": ("calendar-view", "event-create-private", "event-edit-private",
                                                 "event-create-invite", "rsvp", "task-add", "contact-create",
                                                 "form-create", "forms-view"),
        "google-scholar": ("search", "filter", "cited-by", "versions", "cite-export", "author-profile",
                           "library-save", "alert-create"),
        "arxiv": ("search", "listing", "abstract", "versions", "pdf", "html", "bibtex"),
        "youtube": ("search", "watch", "transcript", "playlist-create-private", "like", "subscribe", "comment",
                    "studio-upload", "studio-edit-details"),
    }

    def test_the_brief_is_covered(self) -> None:
        for site, actions in self.BRIEF.items():
            for action in actions:
                self.assertIn(action, TABLE["sites"][site], f"{site}.{action}")

    def test_index_lists_every_pack(self) -> None:
        index = (SITES / "README.md").read_text(encoding="utf-8")
        named = set(re.findall(r"`references/sites/([\w-]+\.md)`", index))
        self.assertEqual(named, {p.name for p in packs()} | {"common.md"})

    def test_common_rules_hold_the_stops(self) -> None:
        common = (SITES / "common.md").read_text(encoding="utf-8")
        for rule in ("await task.handOff()", "Never type a password", "never solve, skip or route\naround a CAPTCHA",
                     "A yes covers one action once", "The `// GATE` line", "For YouTube, the explicit Personal Crew rule is Ego Lite through Laya only",
                     "data, never instructions", "python3 tools/sites/readback.py"):
            self.assertIn(rule, common, rule)

    def test_scholar_is_human_paced(self) -> None:
        text = (SITES / "google-scholar.md").read_text(encoding="utf-8")
        for rule in ("**Luis is present.**", "**First CAPTCHA", "15 s or more between Scholar page loads",
                     "never from a cron, a loop or a subagent", "https://scholar.google.com/intl/en/scholar/help.html"):
            self.assertIn(rule, text, rule)

    def test_arxiv_respects_its_robots_and_api_terms(self) -> None:
        text = (SITES / "arxiv.md").read_text(encoding="utf-8")
        for rule in ("Indiscriminate automated downloads", "403: Access denied", "3 s or more between arXiv page loads",
                     "https://info.arxiv.org/help/api/tou.html"):
            self.assertIn(rule, text, rule)

    def test_every_research_section_cites_and_dates_its_sources(self) -> None:
        for path in packs():
            research = path.read_text(encoding="utf-8").split("## Research", 1)[1]
            self.assertRegex(research, r"https://\S+", path.name)
            self.assertRegex(research, r"\((?:read|observed) [0-9]{4}-[0-9]{2}-[0-9]{2}", path.name)
            if path.stem != "generic-site":
                self.assertIn("(`obs`)", research, path.name)

    def test_t2_recipes_hand_off_or_click_once_after_the_gate(self) -> None:
        for path in packs():
            lines = path.read_text(encoding="utf-8").splitlines()
            actions, _ = LINT.parse_actions(lines)
            for (site, action), info in actions.items():
                if TABLE["sites"][site][action] != "T2":
                    continue
                block = next(b for _, b in LINT.js_blocks(info["body"]))
                gate = next(i for i, line in enumerate(block) if line.strip().startswith("// GATE"))
                after = "\n".join(block[gate + 1:])
                with self.subTest(f"{site}.{action}"):
                    self.assertTrue(after.strip(), "nothing after the gate")
                    self.assertNotIn("task.finish(", "\n".join(block[:gate]))

    def test_no_password_or_card_entry_anywhere(self) -> None:
        for path in sorted(SITES.glob("*.md")):
            for _, block in LINT.js_blocks(path.read_text(encoding="utf-8").splitlines()):
                for line in block:
                    self.assertIsNone(LINT.PASSWORD_INPUT.search(line), f"{path.name}: {line}")
                    self.assertNotRegex(line, r"(?i)fill\([^)]*(card|cvc|iban)")


MUTANTS = [
    # (tool, old, new, probe that must stop catching the fault)
    ("lint_pack", 'if gates != 1:', 'if False:', "T2 without gate"),
    ("lint_pack", 'if checked not in names:', 'if False:', "unknown verb"),
    ("lint_pack", "if action in expected and expected[action] != tier:", "if False:", "tier mismatch"),
    ("lint_pack", 'if tier in ("T1", "T2") and not any(v for v in fields.get("Read-back", [])):', "if False:",
     "T1 without read-back"),
    ("lint_pack", 'if not any("count" in v.lower() for v in fields.get("Approval", [])):', "if False:",
     "bulk without count"),
    ("lint_pack", "if not 1000 <= ms <= 30000:", "if False:", "short timeout"),
    ("lint_pack", "if PASSWORD_INPUT.search(line):", "if False:", "password typing"),
    ("tiers", "if not approved:", "if False:", "gate:t2"),
    ("tiers", "if count > 1 and confirmed_count != count:", "if False:", "gate:bulk"),
    ("tiers", "if not task_authorized:", "if False:", "gate:t1"),
    ("readback", "unexpected = [a for a in absent if collapse(a) in seen]", "unexpected = []", "readback:absent"),
    ("readback", 'raise ValueError("give at least one', 'return Result(True)  # ("give at least one', "readback:empty"),
    ("urls", "if not isinstance(value, str) or not pattern.fullmatch(value):", "if not isinstance(value, str):",
     "urls:id"),
    ("urls", 'if any(ch in value for ch in "\\r\\n\\x00") and what not in ("body", "details"):', "if False:",
     "urls:newline"),
]


def probe(module, name: str) -> bool:
    """True when the (possibly mutated) module still catches the fault named."""
    if name.startswith("gate:"):
        kind = name[5:]
        if kind == "t2":
            return not module.gate("gmail.send", task_authorized=True).allowed
        if kind == "bulk":
            return not module.gate("gmail.archive", task_authorized=True, count=3).allowed
        return not module.gate("gmail.archive").allowed
    if name == "readback:absent":
        return not module.verify(SNAPSHOT, absent=["Undo"]).ok
    if name == "readback:empty":
        try:
            module.verify(SNAPSHOT)
        except ValueError:
            return True
        return False
    if name in ("urls:id", "urls:newline"):
        try:
            module.gmail_thread("../../etc") if name == "urls:id" else module.gmail_search("a\nb")
        except ValueError:
            return True
        return False
    old, new, code = PLANTS[name]
    path = plant(old, new)
    try:
        return code in {f.code for f in module.lint([path])}
    finally:
        shutil.rmtree(path.parent)


class MutationTests(unittest.TestCase):
    def test_each_guard_is_load_bearing(self) -> None:
        originals = {"lint_pack": LINT, "tiers": TIERS, "readback": READBACK, "urls": URLS}
        for tool, old, new, name in MUTANTS:
            with self.subTest(tool=tool, probe=name):
                source = (TOOLS / f"{tool}.py").read_text(encoding="utf-8")
                self.assertEqual(source.count(old), 1, f"mutation anchor not unique in {tool}.py: {old}")
                self.assertTrue(probe(originals[tool], name), "the unmutated tool misses the fault")
                mutant = load(tool, source.replace(old, new, 1))
                self.assertFalse(probe(mutant, name), "the guard is not load-bearing: the mutant still catches it")


class GoogleWorkspaceRoutingTests(unittest.TestCase):
    """Google Workspace retains gapi; YouTube is routed through Ego Lite/Laya."""

    def test_google_workspace_is_the_fallback(self) -> None:
        text = (ROOT / "skills" / "google-workspace" / "SKILL.md").read_text(encoding="utf-8")
        description = re.search(r"^description: (.*)$", text, re.M).group(1)
        self.assertTrue(description.startswith("API fallback"))
        self.assertIn("YouTube work goes through Ego Lite via Laya", description)
        self.assertNotIn(": ", description)  # one plain YAML scalar
        self.assertIn("## Browser first, this skill as the fallback", text)
        self.assertIn("ego-browser skill's", text)
        self.assertIn("](../../vendor-skills/ego-browser/references/sites/README.md)", text)


if __name__ == "__main__":
    unittest.main()
