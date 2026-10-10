"""Offline tests for the Hugging Face model-discovery fetcher."""

from __future__ import annotations

import asyncio
import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from engine.brief.fetchers.huggingface import (  # noqa: E402
    _iso,
    _summary,
    fetch_huggingface_live,
)


class _Resp:
    def __init__(self, payload: object, status: int = 200) -> None:
        self._payload = payload
        self.status_code = status

    def json(self) -> object:
        return self._payload


class _Client:
    """Stands in for httpx.AsyncClient; returns one canned payload per query."""

    def __init__(self, payloads: list[object], **_: object) -> None:
        self._payloads = list(payloads)

    async def __aenter__(self) -> "_Client":
        return self

    async def __aexit__(self, *_: object) -> bool:
        return False

    async def get(self, *_a: object, **_k: object) -> _Resp:
        payload = self._payloads.pop(0) if self._payloads else []
        return _Resp(payload)


def _model(model_id: str, *, days_ago: int = 1, downloads: int = 10) -> dict:
    stamp = (datetime.now(UTC) - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    return {
        "id": model_id,
        "lastModified": stamp,
        "downloads": downloads,
        "likes": 3,
        "pipeline_tag": "text-generation",
        "tags": ["text-generation"],
    }


def _run(payloads: list[object], queries: list[str], **kwargs: object) -> list:
    with mock.patch("httpx.AsyncClient", lambda **kw: _Client(payloads, **kw)):
        return asyncio.run(fetch_huggingface_live(queries, **kwargs))


class HuggingFaceFetcherTests(unittest.TestCase):
    def test_maps_a_model_to_a_categorised_item(self) -> None:
        got = _run([[_model("acme/New-LLM")]], ["llm"])
        self.assertEqual(len(got), 1)
        item = got[0]
        self.assertEqual(item.source_type, "huggingface")
        self.assertEqual(item.source_ref, "https://huggingface.co/acme/New-LLM")
        self.assertEqual((item.raw or {}).get("category"), "ai")
        self.assertIn("downloads", item.text)

    def test_deduplicates_the_same_model_across_queries(self) -> None:
        same = [_model("dup/Model")]
        got = _run([same, same], ["llm", "reasoning"])
        self.assertEqual(len(got), 1)

    def test_drops_models_outside_the_window(self) -> None:
        payload = [_model("fresh/New", days_ago=1), _model("stale/Old", days_ago=90)]
        got = _run([payload], ["llm"], since_days=30)
        self.assertEqual([i.title for i in got], ["fresh/New"])

    def test_tolerates_a_non_list_payload(self) -> None:
        self.assertEqual(_run([{"error": "nope"}], ["llm"]), [])

    def test_helpers(self) -> None:
        self.assertEqual(_iso("2026-09-13T10:00:00.000Z"), "2026-09-13T10:00:00+00:00")
        self.assertIsNone(_iso("not-a-date"))
        self.assertEqual(_summary("text-generation", 1234, 5, "2026-09-13T10:00:00+00:00"),
                         "pipeline: text-generation \u00b7 downloads: 1,234 \u00b7 likes: 5 \u00b7 updated: 2026-09-13")


if __name__ == "__main__":
    unittest.main()
