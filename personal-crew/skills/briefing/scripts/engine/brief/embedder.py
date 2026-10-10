"""EMBED client interface (PLAN §9 P2.S3).

Abstracts the embedding slot behind an injectable interface (mirrors
the ``ChatClient`` pattern from ``core/llm.py``). Provides a deterministic
offline embedder for tests and ``make brief-data``; real embeddings wired
behind ``RUN_LIVE=1`` for local model checks.
"""

from __future__ import annotations

import hashlib
import os
from typing import Protocol

import httpx

from core.config import get_settings


class EmbedClient(Protocol):
    """Protocol for embedding models.

    Real implementation calls a local EMBED model endpoint.
    Deterministic offline version returns a hash-derived pseudo-embedding.
    """

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return embedding vectors, one per input text."""
        ...


class EmbedResponseError(RuntimeError):
    """Raised when an embedding endpoint returns an unexpected payload."""


class DeterministicEmbedder:
    """Offline embedder for tests and ``make brief-data``.

    Produces stable, content-derived vectors by hashing each text.
    Normalised to unit length so cosine similarity works reasonably
    with the same algorithm as real embeddings (dot-product-on-normalised).
    The vectors are NOT semantically meaningful — they are purely for
    offline pipeline testing and will be replaced by a real EMBED client
    when H-003 lands (see DECISIONS).
    """

    DIM = 64

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            vec = self._hash_vec(text)
            vectors.append(vec)
        return vectors

    def close(self) -> None:
        """No-op — deterministic embedder has no resources to release."""

    def _hash_vec(self, text: str) -> list[float]:
        """Derive a deterministic DIM-dimensional unit vector from text hash."""
        h = hashlib.sha256(text.encode()).digest()
        vec: list[float] = []
        for i in range(self.DIM):
            # Use pairs of bytes to build float components
            b = h[(i * 2) % len(h)]
            b2 = h[(i * 2 + 1) % len(h)]
            val = ((b << 8) | b2) / 65535.0  # normalise to [0, 1]
            vec.append(val)
        # Normalise to unit length
        norm = sum(v * v for v in vec) ** 0.5
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec


def _parse_embedding_vector(raw: object) -> list[float]:
    if not isinstance(raw, list):
        raise EmbedResponseError("embedding response item has no vector")
    try:
        return [float(value) for value in raw]
    except (TypeError, ValueError) as exc:
        raise EmbedResponseError("embedding vector contains non-numeric values") from exc


class OpenAICompatEmbedder:
    """OpenAI-compatible embedding client for the local EMBED slot."""

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        api_key: str = "not-needed",
        timeout: float = 60.0,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._url = base_url.rstrip("/") + "/embeddings"
        self._model = model
        self._headers = {"Authorization": f"Bearer {api_key}"}
        self._client = http_client or httpx.Client(timeout=timeout)

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per input text from ``/v1/embeddings``."""
        if not texts:
            return []
        response = self._client.post(
            self._url,
            json={"model": self._model, "input": texts},
            headers=self._headers,
        )
        response.raise_for_status()
        payload = response.json()
        raw_data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(raw_data, list):
            raise EmbedResponseError("embedding response has no data list")

        indexed_vectors: list[tuple[int, list[float]]] = []
        for fallback_index, item in enumerate(raw_data):
            if not isinstance(item, dict):
                raise EmbedResponseError("embedding response data item is not an object")
            raw_index = item.get("index")
            index = raw_index if isinstance(raw_index, int) else fallback_index
            indexed_vectors.append((index, _parse_embedding_vector(item.get("embedding"))))

        if len(indexed_vectors) != len(texts):
            raise EmbedResponseError("embedding response count does not match request count")
        indexed_vectors.sort(key=lambda pair: pair[0])
        return [vector for _, vector in indexed_vectors]

    def close(self) -> None:
        """Release the underlying HTTP client connection pool."""
        self._client.close()


def create_embed_client(*, live: bool | None = None) -> EmbedClient:
    """Create the embed client based on environment.

    Offline tests and normal commands use ``DeterministicEmbedder`` by default.
    ``RUN_LIVE=1`` opts into the real local endpoint.
    """
    should_run_live = os.environ.get("RUN_LIVE") == "1" if live is None else live
    if not should_run_live:
        return DeterministicEmbedder()

    settings = get_settings()
    if not settings.embed_model:
        raise EmbedResponseError("EMBED_MODEL is required when RUN_LIVE=1")
    return OpenAICompatEmbedder(
        base_url=settings.embed_base_url,
        model=settings.embed_model,
        api_key=settings.model_api_key,
    )


def create_offline_embed_client() -> EmbedClient:
    """Explicit offline helper for callers that must stay model-free."""
    return DeterministicEmbedder()
