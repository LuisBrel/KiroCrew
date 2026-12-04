"""Offline tests: modern model names are part of the news ranking config."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from app_paths import INTERESTS_PATH as INTERESTS, use_agent_core  # noqa: E402

# Mirror run_brief.py's import setup: the engine resolves `quarantine` and
# `sloplib` from the app's lib/ (scripts/app_paths.py).
try:
    use_agent_core()
except RuntimeError as exc:
    raise unittest.SkipTest(str(exc))

from engine.brief.ranker import TopicConfig, RankerConfig, _score_against_topics, rank_items  # noqa: E402


def _topics() -> list[TopicConfig]:
    payload = yaml.safe_load(INTERESTS.read_text(encoding="utf-8"))
    return [
        TopicConfig(name=t["name"], weight=float(t["weight"]), keywords=t.get("keywords", []))
        for t in payload["topics"]
    ]


class RankingKeywordsTest(unittest.TestCase):
    def test_model_release_story_scores(self) -> None:
        score = _score_against_topics(
            "Google DeepMind ships Gemini 4 with a 1M token context window", _topics()
        )
        self.assertGreater(score, 0.0)

    def test_plain_local_story_stays_unscored(self) -> None:
        score = _score_against_topics(
            "City council approves new parking rules for the old town", _topics()
        )
        self.assertEqual(score, 0.0)

    def test_short_terms_do_not_match_inside_unrelated_words(self) -> None:
        topics = [TopicConfig(name="tools", weight=1, keywords=["uv", "MLX", "Qwen"])]
        self.assertEqual(_score_against_topics("A survey of ultraviolet light", topics), 0.0)
        self.assertGreater(_score_against_topics("Qwen3 runs with MLX", topics), 0.0)

    def test_similar_items_keep_the_strongest_interest_match(self) -> None:
        cards = [SimpleNamespace(id="a", title="Generic story", summary="", source_ref="https://example.org/a", source_type="rss", is_flagged=False),
                 SimpleNamespace(id="b", title="Qwen3 model", summary="", source_ref="https://example.org/b", source_type="rss", is_flagged=False)]
        ranked = rank_items(cards, [[1.0, 0.0], [1.0, 0.0]], RankerConfig(topics=[TopicConfig("models", 1, ["Qwen"])], top_n=10))
        self.assertEqual([row.card_id for row in ranked], ["b"])
        self.assertEqual(ranked[0].matched_topics, ["models"])

    def test_model_releases_topic_is_configured(self) -> None:
        entry = next((t for t in _topics() if t.name == "model_releases"), None)
        self.assertIsNotNone(entry)
        assert entry is not None
        lowered = {kw.lower() for kw in entry.keywords}
        for expected in ("gpt", "gemini", "deepseek", "qwen", "deepmind"):
            self.assertIn(expected, lowered)


if __name__ == "__main__":
    unittest.main()
