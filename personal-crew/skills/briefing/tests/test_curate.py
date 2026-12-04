"""Offline tests for local-model curation and the deterministic fallback."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "lib" / "agent-core"))

from engine.brief.curate import LocalCurator, _clean_bullets  # noqa: E402
from engine.brief.fetchers.youtube import _knowledge_score, extract_highlights  # noqa: E402


class CleanBulletsTests(unittest.TestCase):
    def test_parses_json_array(self) -> None:
        got = _clean_bullets('["DeepSeek shipped V4.1 Flash.", "The harness is open source now."]', 5)
        self.assertEqual(got, ["DeepSeek shipped V4.1 Flash.", "The harness is open source now."])

    def test_parses_bullet_lines_fallback(self) -> None:
        got = _clean_bullets("- Gemini 4.0 Pro is on a checkpoint release now.\n* Latency fell to 200 ms.", 5)
        self.assertEqual(len(got), 2)
        self.assertFalse(got[0].startswith("-"))

    def test_respects_limit_and_rejects_junk(self) -> None:
        self.assertIsNone(_clean_bullets("", 5))
        self.assertEqual(len(_clean_bullets('["a","b","c","d"]', 2)), 2)

    def test_salvages_bullets_from_a_truncated_array(self) -> None:
        """A budget-truncated array must yield its complete strings, not one blob."""
        raw = ('["Kimi K2.8 supports a 1M token context window.", '
               '"OpenAI fixed the GPT-6 regression within 24-36 hours", "Open')
        got = _clean_bullets(raw, 5)
        self.assertEqual(len(got), 2)
        self.assertTrue(got[0].startswith("Kimi K2.8"))
        self.assertFalse(got[0].startswith("["))

    def test_strips_reasoning_preamble(self) -> None:
        raw = ' thinkingWeighing the options... <｜end▁of▁thinking｜>["Deadline moved to Friday."]'
        self.assertEqual(_clean_bullets(raw, 3), ["Deadline moved to Friday."])


class ModelProbeTests(unittest.TestCase):
    def test_availability_uses_the_model_listing(self) -> None:
        """`available()` must not hinge on a tiny completion.

        Reasoning models answer a 4-token probe with an empty string, which
        silently disabled curation. The /models listing is the reliable signal.
        """
        curator = LocalCurator(base_url="http://x", model="m", api_key="k")
        curator._available_models = lambda: ["nvidia-nemotron-3.5-lightning-30b-a3b"]  # type: ignore[method-assign]
        self.assertTrue(curator.available())

    def test_prefers_a_named_chat_model(self) -> None:
        from engine.brief.curate import _pick_model

        offered = ["glm-ocr", "text-embed-x", "nvidia-nemotron-3.5-lightning-30b-a3b"]
        self.assertEqual(_pick_model("", offered), "nvidia-nemotron-3.5-lightning-30b-a3b")
        self.assertEqual(_pick_model("nvidia-nemotron-3.5-lightning-30b-a3b", offered),
                         "nvidia-nemotron-3.5-lightning-30b-a3b")


class KnowledgeScoreTests(unittest.TestCase):
    def test_facts_outrank_narration(self) -> None:
        fact = "DeepSeek released V4.1 Flash, scoring 62.4% on SWE-bench at 40% lower cost."
        narration = "I think that is kind of a big deal, you know, and anyway here we are."
        self.assertGreater(_knowledge_score(fact), _knowledge_score(narration))

    def test_extract_prefers_information_dense_sentences(self) -> None:
        transcript = (
            "It's getting wild in the AI space and Google might slowly be making a comeback here. "
            "Join the Discord and subscribe for more AI news, link in the description below. "
            "Gemini 4.0 Pro reportedly scores 74.2% on a new benchmark at half the latency."
        )
        picks = extract_highlights(transcript, limit=2)
        self.assertTrue(any("74.2" in p for p in picks))
        self.assertFalse(any("discord" in p.casefold() for p in picks))


class CuratorConfigTests(unittest.TestCase):
    def test_unconfigured_curator_is_inert(self) -> None:
        c = LocalCurator(base_url="", model="", api_key="x")
        self.assertFalse(c.configured)
        self.assertIsNone(c.takeaways("t", "some transcript text here"))
        self.assertIsNone(c.why_it_matters("t", "s"))

    def test_unreachable_model_returns_none_not_raises(self) -> None:
        c = LocalCurator(base_url="http://127.0.0.1:9/v1", model="nope", api_key="x", timeout=0.5)
        self.assertTrue(c.configured)
        self.assertIsNone(c.takeaways("t", "some transcript text here"))
        c.close()

    def test_source_summary_is_bounded_and_rejects_unsupported_numbers(self) -> None:
        curator = LocalCurator(base_url="http://local", model="m", api_key="k")
        curator._ask = lambda *args, **kwargs: "The repository provides local inference tools for Apple Silicon."  # type: ignore[method-assign]
        self.assertIsNotNone(curator.summarize_source("MLX tools", "A repository for local inference on Apple Silicon."))
        curator._ask = lambda *args, **kwargs: "The project reports a 99% improvement in local inference."  # type: ignore[method-assign]
        self.assertIsNone(curator.summarize_source("MLX tools", "A repository for local inference on Apple Silicon."))

    def test_source_summary_uses_type_and_rejects_a_misidentified_source(self) -> None:
        curator = LocalCurator(base_url="http://local", model="m", api_key="k")
        calls = []
        def ask(_system, user, **_kwargs):
            calls.append(user)
            return "This repository documents comparative quantization experiments."
        curator._ask = ask  # type: ignore[method-assign]
        self.assertIsNone(curator.summarize_source("Quantization study", "An abstract describing experiments.", source_kind="paper"))
        self.assertIn("Source type: paper", calls[0])
        self.assertIsNotNone(curator.summarize_source("Quantization tool", "A repository describing experiments.", source_kind="repository"))

    def test_source_summary_retries_incomplete_generation_and_never_accepts_truncated_text(self) -> None:
        from core.llm import Completion, parse_completion
        class FakeClient:
            def __init__(self, replies):
                self.replies = iter(replies)
                self.budgets = []
            def complete(self, **kwargs):
                self.budgets.append(kwargs["max_tokens"])
                return next(self.replies)
        curator = LocalCurator(base_url="http://local", model="m", api_key="k")
        incomplete = parse_completion({"choices": [{"finish_reason": "length", "message": {"content": "A plausible but incomplete summary"}}]})
        complete = Completion(content="The repository provides local inference tools for Apple Silicon.", finish_reason="stop")
        client = FakeClient([incomplete, complete])
        curator._get_client = lambda: client  # type: ignore[method-assign]
        self.assertEqual(curator.summarize_source("MLX tools", "A repository for local inference on Apple Silicon."), complete.content)
        self.assertEqual(client.budgets, [4096, 8192])
        client = FakeClient([incomplete, incomplete])
        curator._get_client = lambda: client  # type: ignore[method-assign]
        self.assertIsNone(curator.summarize_source("MLX tools", "A repository for local inference on Apple Silicon."))


if __name__ == "__main__":
    unittest.main()
