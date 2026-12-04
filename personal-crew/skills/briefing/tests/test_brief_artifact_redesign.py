"""The 0.3.0 brief artifact: nothing the v12 page showed is lost, and the new layout holds.

``fixtures/legacy_render_brief_artifact_v12.py`` is a byte-for-byte copy of the
renderer as it stood before the redesign (personal-crew 0.2.0). The same input,
``assets/fixtures/sample-brief.json``, goes through both; every field value the
old page showed must appear on the new page, and every link it carried must
still be a link. Offline: no fetch, no model.
"""

from __future__ import annotations

import html as htmllib
import importlib.util
import json
import re
import sys
import unittest
from datetime import datetime
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))

import render_brief_artifact as new  # noqa: E402

FIXTURE = json.loads((SKILL / "assets" / "fixtures" / "sample-brief.json").read_text(encoding="utf-8"))
LEGACY_PATH = Path(__file__).resolve().parent / "fixtures" / "legacy_render_brief_artifact_v12.py"
NOW = datetime.fromisoformat(FIXTURE["fixture"]["now"])
GENERATED = FIXTURE["fixture"]["generated"]


def _legacy():
    spec = importlib.util.spec_from_file_location("legacy_render_brief_artifact_v12", LEGACY_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


OLD = _legacy()


def _youtube() -> list[dict]:
    rows = []
    for row in FIXTURE["fixture"]["youtube"]:
        row = dict(row)
        row["sections"] = new._group_highlights(row["takeaways"])
        rows.append(row)
    return rows


def _render_old() -> str:
    brief = FIXTURE["brief"]
    return OLD._render(OLD._news_rows(brief, None), _youtube(), brief, generated=GENERATED,
                       slot=FIXTURE["slot"], curated=False, extras={})


def _render_new(**kw) -> str:
    brief = FIXTURE["brief"]
    return new._render(new._news_rows(brief, None), _youtube(), brief, generated=GENERATED,
                       slot=FIXTURE["slot"], curated=False, extras={}, now=NOW,
                       built_at=FIXTURE["generated_at"], **kw)


def _visible(page: str) -> str:
    """The text a reader sees: no style, no script, tags dropped, entities decoded, spaces collapsed."""
    page = re.sub(r"<(style|script)\b.*?</\1>", " ", page, flags=re.S | re.I)
    page = re.sub(r"<[^>]+>", " ", page)
    return " ".join(htmllib.unescape(page).split())


def _hrefs(page: str) -> set[str]:
    return {htmllib.unescape(h) for h in re.findall(r'href="([^"]+)"', page)}


def _leaves(value, out: list[str]) -> list[str]:
    if isinstance(value, dict):
        for v in value.values():
            _leaves(v, out)
    elif isinstance(value, list):
        for v in value:
            _leaves(v, out)
    elif isinstance(value, str):
        text = " ".join(new.strip_html(value).split())
        if text:
            out.append(text)
    return out


def _declared_fields() -> list[tuple[str, str]]:
    """(field, displayed value) for everything the v12 page rendered from the input."""
    brief = FIXTURE["brief"]
    rows = OLD._news_rows(brief, None)
    fields: list[tuple[str, str]] = []
    for i, r in enumerate(rows, 1):
        fields += [("news.rank", f"{i:02d}"), ("news.title", r["title"]), ("news.summary", r["summary"]),
                   ("news.category", OLD.CATEGORY_LABELS.get(r["category"], "Other")),
                   ("news.evidence", r["evidence"]), ("news.change", r["change"])]
        if r["why"]:
            fields.append(("news.why", r["why"]))
    for v in _youtube():
        fields += [("yt.title", v["title"]), ("yt.channel", v["channel"]), ("yt.published", v["published"])]
        fields += [("yt.takeaway", t) for t in v["takeaways"]]
        fields += [("yt.section", s["name"]) for s in v["sections"]]
        fields += [("yt.link", link["label"]) for link in v["links"]]
    for city in brief["weather_comparison"]:
        windows = city.get("rain_windows") or []
        fields += [("wx.city", city["city"]), ("wx.now", city["current_weather"]),
                   ("wx.temp", f"{round(float(city['current_temp_c']))}°C"),
                   ("wx.high", f"High {round(float(city['high_c']))}°C"),
                   ("wx.low", f"low {round(float(city['low_c']))}°C"),
                   ("wx.rain", OLD._rain_line(windows)),
                   ("wx.icon", OLD._weather_emoji(city["current_weather"], rain=bool(windows)))]
    changes = brief["change_tracking"]
    fields.append(("changes.basis", f"Compared against {changes['basis']}."))
    fields += [("changes.unchanged", t) for t in changes["unchanged_titles"]]
    fields += [("changes.not_returned", t) for t in changes["not_returned"]]
    for lead in brief["leads"]:
        fields += [("lead.title", lead["title"]), ("lead.seen_on", lead["seen_on"])]
    fields += [("slot", FIXTURE["slot"]), ("generated", GENERATED),
               ("curation", "takeaways extracted deterministically (no local model reachable)")]
    return fields


def _counts(page: str) -> dict[str, int]:
    return {k: int(v) for k, v in re.findall(r'data-count="([\w-]+):(\d+)"', page)}


class FieldPreservationTest(unittest.TestCase):
    """The redesign may move a field; it may not drop one."""

    def test_legacy_fixture_is_the_pre_redesign_renderer(self) -> None:
        self.assertIn("Render the news-brief artifact in the v12 layout", LEGACY_PATH.read_text(encoding="utf-8"))
        self.assertIn('id="panel-news"', _render_old())

    def test_every_field_the_old_page_showed_is_on_the_new_page(self) -> None:
        old_text, new_text = _visible(_render_old()), _visible(_render_new())
        fields = _declared_fields()
        self.assertGreater(len(fields), 80)
        missing_old = [f for f in fields if f[1] not in old_text]
        self.assertEqual(missing_old, [], "the declared field list must describe what v12 really showed")
        missing_new = [f for f in fields if f[1] not in new_text]
        self.assertEqual(missing_new, [])

    def test_every_input_string_the_old_page_showed_survives(self) -> None:
        """A sweep over every string leaf of the input, so a field left out of the list above is still caught."""
        old_text, new_text = _visible(_render_old()), _visible(_render_new())
        leaves = _leaves(FIXTURE["brief"], []) + _leaves(FIXTURE["fixture"]["youtube"], [])

        def shown(leaf: str, text: str) -> bool:   # whole words, so "ai" does not match "rain"
            return re.search(r"(?<!\w)" + re.escape(leaf) + r"(?!\w)", text) is not None

        shown_before = [leaf for leaf in leaves if shown(leaf, old_text)]
        self.assertGreater(len(shown_before), 60)
        self.assertEqual([leaf for leaf in shown_before if not shown(leaf, new_text)], [])

    def test_every_link_is_still_a_link(self) -> None:
        old, newer = _hrefs(_render_old()), _hrefs(_render_new())
        external = {h for h in old if h.startswith("http")}
        self.assertGreater(len(external), 12)
        self.assertEqual(sorted(external - newer), [])

    def test_counts_match_the_old_tabs_and_stats(self) -> None:
        old_text = _visible(_render_old())
        counts = _counts(_render_new())
        rows = new._news_rows(FIXTURE["brief"], None)
        attention = sum(1 for r in rows if r["category"] in ("security", "health"))
        self.assertIn(f"Actual news · {len(rows)}", old_text)
        self.assertIn(f"Needs attention · {attention}", old_text)
        self.assertEqual(counts["news"], len(rows))
        self.assertEqual(counts["attention"], attention)
        self.assertEqual(counts["videos"], len(FIXTURE["fixture"]["youtube"]))
        self.assertEqual(counts["leads"], len(FIXTURE["brief"]["leads"]))
        for key, label in (("local", "Local"), ("economy", "Economy")):
            n = sum(1 for r in rows if r["category"] == key)
            self.assertIn(f"{label} · {n}", old_text)
            self.assertEqual(counts[f"sec-{key}"], n)
        self.assertEqual(counts["sec-attention"], attention)
        ct = FIXTURE["brief"]["change_tracking"]
        self.assertEqual((counts["changes-new"], counts["changes-updated"], counts["changes-unchanged"],
                          counts["changes-not-returned"]),
                         (ct["new"], ct["updated"], ct["unchanged"], len(ct["not_returned"])))


class LayoutContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self.page = _render_new()
        self.text = _visible(self.page)

    def test_verdict_and_counts_lead_the_page(self) -> None:
        verdict = re.search(r'<h1 class="verdict">(.*?)</h1>', self.page).group(1)
        self.assertEqual(htmllib.unescape(verdict), "2 items need attention · start with “Kernel patch”")
        self.assertLess(self.page.index('class="verdict"'), self.page.index('class="counts"'))
        self.assertLess(self.page.index('class="counts"'), self.page.index('<section'))

    def test_sections_come_in_the_fixed_order(self) -> None:
        order = re.findall(r'<section class="sec" id="sec-([\w-]+)"', self.page)
        self.assertEqual(order, ["attention", "news", "local", "economy", "weather", "youtube", "changes", "leads"])

    def test_each_story_is_listed_once_with_its_rank_and_top_items_first(self) -> None:
        ids = re.findall(r'id="story-(\d+)"', self.page)
        self.assertEqual(sorted(ids), [f"{i:02d}" for i in range(1, 10)])
        attention = re.search(r'id="sec-attention".*?</section>', self.page, re.S).group(0)
        self.assertEqual(re.findall(r'id="story-(\d+)"', attention), ["01", "08"])

    def test_a_row_shows_title_source_age_link_and_why_with_detail_collapsed(self) -> None:
        row = re.search(r'<details class="row news-row"[^>]*id="story-01">.*?</details>', self.page, re.S).group(0)
        summary = row.split("</summary>")[0]
        for part in ("Kernel patch", "example.com", "new this run", 'href="https://example.com/kernel"',
                     "Why it matters:", "Operators can prioritize"):
            self.assertIn(part, summary)
        self.assertIn("Model draft; verify source.", summary)
        self.assertIn("A concise summary remains readable", row.split("</summary>")[1])
        self.assertNotIn("<details open", self.page)

    def test_renderer_does_not_regenerate_a_rejected_or_unsupported_model_line(self) -> None:
        from unittest.mock import Mock
        curator = Mock(configured=True)
        items = [{"title": "Game in C3", "summary": "Comments", "why_source": "none", "why": ""},
                 {"title": "Another game", "summary": "Comments"}]
        rows = new._news_rows({"news": items}, curator)
        curator.why_it_matters.assert_not_called()
        self.assertEqual([row["why"] for row in rows], ["", ""])

    def test_a_row_without_a_model_line_shows_its_evidence_instead(self) -> None:
        row = re.search(r'id="story-05">.*?</summary>', self.page, re.S).group(0)
        self.assertIn("Evidence:", row)
        self.assertIn("from the provider&#x27;s own feed", row)

    def test_youtube_age_comes_from_the_publish_date(self) -> None:
        self.assertIn(">1 d ago<", self.page)   # 2026-10-03 against 2026-10-04 07:10
        self.assertIn("No transcript captured for this video.", self.text)

    def test_updated_story_shows_what_it_said_before(self) -> None:
        self.assertIn("Before this update: The audit found 11% overlap", self.text)
        self.assertNotIn("<span style", self.page)

    def test_light_and_dark_follow_the_system_and_the_toggle(self) -> None:
        self.assertIn("@media (prefers-color-scheme:dark)", self.page)
        self.assertIn(".brief:not([data-theme=light])", self.page)
        self.assertIn(".brief[data-theme=dark]", self.page)
        self.assertIn('id="themeToggle"', self.page)
        self.assertIn("modes=['auto','light','dark']", self.page)

    def test_one_self_contained_file(self) -> None:
        for banned in (r"<link\b", r"@import", r"url\(", r"<script[^>]+src=", r"<img\b", r"<iframe\b",
                       r"fonts\.googleapis", r"cdn\."):
            self.assertIsNone(re.search(banned, self.page, re.I), banned)
        self.assertEqual(self.page.count("<style>"), 1)

    def test_a_non_http_link_is_not_clickable(self) -> None:
        row = dict(new._news_rows(FIXTURE["brief"], None)[0], url="javascript:alert(1)")
        page = new._render([row], [], {}, generated=GENERATED, slot="morning", curated=False, now=NOW)
        self.assertNotIn("javascript:", page)
        self.assertIn("no link", page)

    def test_fixture_notice_is_visible_and_the_footer_says_so(self) -> None:
        page = _render_new(notice=FIXTURE["fixture"]["label"])
        text = _visible(page)
        self.assertIn("Fixture data. Sample built offline", text)
        self.assertIn("from fixture data", text)
        self.assertNotIn("from a live run", text)
        self.assertIn("from a live run", self.text)

    def test_an_empty_brief_still_renders_every_section(self) -> None:
        page = new._render([], [], {}, generated=GENERATED, slot="night", curated=False, now=NOW)
        self.assertIn("Quiet brief · nothing new since the last brief", page)
        self.assertEqual(len(re.findall(r'<section class="sec"', page)), 8)
        self.assertIn("No previous run to compare against yet.", page)

    def test_the_page_builds_from_the_file_the_panel_previews(self) -> None:
        """tests/test_brief_artifact_panel.py checks the panel side of the same file."""
        import shutil
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            shutil.copyfile(SKILL / "assets" / "fixtures" / "sample-brief.json", Path(tmp) / "2026-10-04-morning.json")
            data = new._latest_brief(Path(tmp))
        self.assertEqual(data["slot"], "morning")
        brief = data["brief"]
        page = new._render(new._news_rows(brief, None), [], brief, generated=GENERATED, slot=data["slot"],
                           curated=False, now=NOW, built_at=data["generated_at"])
        self.assertIn('<h1 class="verdict">2 items need attention', page)
        self.assertEqual(page.count('class="row news-row"'), len(brief["news"]))
        self.assertIn("brief built 2026-10-04 07:00 (10 min ago)", _visible(page))


if __name__ == "__main__":
    unittest.main()
