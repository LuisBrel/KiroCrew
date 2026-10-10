"""Collectors against their LIVE captures (G10 AI labs, G11 newsletters, G12 HF daily papers).

A collector's parser was written offline. Before its source may be switched on,
``scripts/capture_live_fixture.py capture <id>`` saves one live response to
``tests/fixtures/live/<id>.<ext>`` on the Mac, with Luis present, and this test
must pass against it. Until then each source's test SKIPS with the runbook step
to run (R13-F.4), so a skip here is "not yet captured", never "verified".
"""

from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from datetime import datetime
from pathlib import Path

import yaml

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))

from engine.brief.fetchers import collectors  # noqa: E402

REGISTRY = yaml.safe_load((SKILL / "config" / "source-registry.yaml").read_text(encoding="utf-8"))
SOURCES = [s for s in REGISTRY["sources"] if s.get("collector")]
FEEDPARSER = importlib.util.find_spec("feedparser") is not None


class LiveFixtureTest(unittest.TestCase):
    def test_every_captured_collector_parses_its_live_fixture(self) -> None:
        self.assertTrue(SOURCES, "the registry lists no collector sources")
        missing, tested = [], 0
        for source in SOURCES:
            path = collectors.fixture_path(source)
            if not path.is_file() or (source["collector"] == "rss" and not FEEDPARSER):
                missing.append(source["id"])
                continue
            tested += 1
            with self.subTest(source["id"]):
                meta_path = path.with_name(f"{source['id']}.meta.json")
                meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
                self.assertEqual(meta.get("url"), source["url"], "the capture is of a different URL")
                fetched = meta.get("fetched_at")
                items = collectors.parse(source, path.read_bytes(),
                                         now=datetime.fromisoformat(fetched) if fetched else None)
                self.assertTrue(items, f"{source['id']}: the live shape did not parse; fix the collector, do not enable")
                for item in items:
                    self.assertTrue(item.title.strip())
                    self.assertTrue(item.source_ref.startswith("https://"), item.source_ref)
        if not tested:
            self.skipTest(f"no live capture yet for {len(missing)} collector sources; on the Mac run "
                          "scripts/capture_live_fixture.py capture <id> (runbook R13-F.4)")

    def test_fixture_folder_holds_only_captures_of_registry_sources(self) -> None:
        known = {collectors.fixture_path(s).name for s in SOURCES}
        known |= {f"{s['id']}.meta.json" for s in SOURCES}
        root = collectors.LIVE_FIXTURE_DIR
        stray = sorted(p.name for p in root.iterdir() if p.is_file() and p.name != "README.md") if root.is_dir() else []
        self.assertEqual([name for name in stray if name not in known], [])


if __name__ == "__main__":
    unittest.main()
