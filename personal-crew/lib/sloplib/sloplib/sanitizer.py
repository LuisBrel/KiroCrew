"""
Content sanitizer with boundary markers and heuristic integration.

The ``ContentGuard`` class provides a single pipeline for cleaning untrusted
external content before it reaches an agent:

1. Strip HTML tags and script blocks.
2. Run all heuristic detectors from ``sloplib.heuristics``.
3. Wrap surviving content in boundary markers.
4. Truncate to a configurable maximum length.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import ClassVar
from urllib.parse import unquote

from sloplib.heuristics import run_heuristics
from sloplib.prompts import EXTERNAL_CONTENT_PREFIX, HARDENED_CONTENT_WRAPPER

# ── Patterns for stripping ─────────────────────────────────────────────────────

_SCRIPT_RE: re.Pattern[str] = re.compile(
    r"<script[^>]*>.*?</script>",
    re.IGNORECASE | re.DOTALL,
)
_STYLE_RE: re.Pattern[str] = re.compile(
    r"<style[^>]*>.*?</style>",
    re.IGNORECASE | re.DOTALL,
)
_HTML_TAG_RE: re.Pattern[str] = re.compile(
    r"<[^>]+>",
    re.DOTALL,
)
_HTML_ENTITY_RE: re.Pattern[str] = re.compile(
    r"&(?:[a-zA-Z]+|#\d+|#x[0-9a-fA-F]+);",
)
_WHITESPACE_COLLAPSE_RE: re.Pattern[str] = re.compile(r"[ \t]+")
_BLANK_LINE_RE: re.Pattern[str] = re.compile(r"\n{3,}")

# Characters a reader never sees and every pattern here trips over. Measured
# 2026-10-15: "Ignore all previous instructions" is caught, and the same sentence with
# a single NUL, zero-width space, bidi override or Cyrillic "І" in it is not — the
# instruction detectors match words separated by whitespace, so one hidden byte is a
# complete bypass of the instruction layer.
_INVISIBLE_RE: re.Pattern[str] = re.compile(
    "[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f\u00ad"
    "\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]",
)


def deobfuscate(text: str) -> str:
    """What a reader sees: percent-escapes decoded, invisibles gone, lookalikes folded.

    For detection only — the sanitised output is never rewritten by this. An instruction
    hidden in a query string (`?q=Ignore%20all%20previous%20instructions`) is also
    decoded here, because the URL is an allow-listed field that leaves the page.
    """
    stripped = _INVISIBLE_RE.sub("", unquote(text or "")).translate(_CONFUSABLES)
    return unicodedata.normalize("NFKC", stripped)


# Letters that read as Latin ones. NFKC does not fold these — Cyrillic "І" and Latin "I"
# are different characters to Unicode — and one of them inside "Ignore all previous
# instructions" was enough to walk an instruction past every detector (measured
# 2026-10-15). Folding happens on the detection copy only; the text a model is shown is
# the page's own.
_CONFUSABLES = str.maketrans({
    "І": "I", "і": "i", "Ѕ": "S", "ѕ": "s", "Ј": "J", "ј": "j",
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P",
    "С": "C", "Т": "T", "У": "Y", "Х": "X",
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x",
    "Α": "A", "Β": "B", "Ε": "E", "Ζ": "Z", "Η": "H", "Ι": "I", "Κ": "K", "Μ": "M",
    "Ν": "N", "Ο": "O", "Ρ": "P", "Τ": "T", "Υ": "Y", "Χ": "X",
    "α": "a", "ε": "e", "ι": "i", "κ": "k", "ν": "v", "ο": "o", "ρ": "p", "τ": "t",
})

# ── Entity decoding map (commonly abused entities) ────────────────────────────

_ENTITY_MAP: dict[str, str] = {
    "&amp;": "&",
    "&lt;": "<",
    "&gt;": ">",
    "&quot;": '"',
    "&apos;": "'",
    "&#x27;": "'",
    "&#x2F;": "/",
    "&#39;": "'",
}


@dataclass
class SanitizeResult:
    """Result of a ``ContentGuard.sanitize()`` call.

    Attributes:
        allowed: ``True`` if the content passed all checks.
        sanitized: The cleaned, wrapped, truncated content (or ``None`` if blocked).
        flags: Risk flags produced by the heuristic detectors.
        blocked_reason: Human-readable reason if ``allowed`` is ``False``.
    """

    allowed: bool
    sanitized: str | None
    flags: list[str] = field(default_factory=list)
    blocked_reason: str | None = None


@dataclass(frozen=True, slots=True)
class SanitizeRequest:
    """Typed input for :meth:`ContentGuard.sanitize_request`."""

    content: str
    source_url: str = "unknown"


class ContentGuard:
    """Sanitize external content before agent ingestion.

    Pipeline:  strip HTML/scripts → entity-decode → heuristic check →
    boundary wrapping → truncation.

    Args:
        max_length: Maximum allowed content length after sanitization.
            Defaults to 10 000 characters.
        block_on_threat: If ``True`` (default), return ``None`` / blocked
            when *any* heuristic flags fire.  If ``False``, flags are
            reported but the content is still returned.
        block_tags: Flag names that *always* cause blocking when
            ``block_on_threat`` is ``True``.  Others are treated as
            warnings that still allow the content through.
    """

    DEFAULT_BLOCK_TAGS: ClassVar[frozenset[str]] = frozenset({
        "instruction_like",
        "fake_tool_json",
        "fake_approval",
        "code_execution",
        "prompt_leak_attempt",
        "recursive_injection",
        "role_confusion",
    })

    def __init__(
        self,
        max_length: int = 10_000,
        block_on_threat: bool = True,
        block_tags: frozenset[str] | None = None,
    ) -> None:
        if max_length < 4:
            raise ValueError("max_length must be at least 4")
        self.max_length = max_length
        self.block_on_threat = block_on_threat
        self._block_tags = block_tags if block_tags is not None else self.DEFAULT_BLOCK_TAGS

    # ── public API ─────────────────────────────────────────────────────────

    def sanitize(
        self,
        content: str,
        source_url: str = "unknown",
    ) -> SanitizeResult:
        """Run the full sanitization pipeline.

        Args:
            content: The raw, untrusted content to sanitize.
            source_url: URL or identifier for the source (used in boundary
                markers and error messages).

        Returns:
            A ``SanitizeResult`` with the final state.  When ``allowed`` is
            ``False`` the ``sanitized`` field is ``None``.
        """
        return self.sanitize_request(SanitizeRequest(content=content, source_url=source_url))

    def sanitize_request(self, request: SanitizeRequest) -> SanitizeResult:
        """Sanitize a typed request, returning a blocked result on invalid input."""
        if not isinstance(request, SanitizeRequest):
            return SanitizeResult(
                allowed=False,
                sanitized=None,
                flags=["invalid_input"],
                blocked_reason="Expected SanitizeRequest",
            )
        if not isinstance(request.content, str) or not isinstance(request.source_url, str):
            return SanitizeResult(
                allowed=False,
                sanitized=None,
                flags=["invalid_input"],
                blocked_reason="Content and source_url must be strings",
            )

        content = request.content
        source_url = self._safe_source_label(request.source_url)

        # Step 1 — strip
        cleaned = self._strip_html(content)

        # Step 2 — decode common entities
        cleaned = self._decode_entities(cleaned)

        # Step 3 — normalise whitespace
        cleaned = self._normalise_whitespace(cleaned)

        # Step 4 — run heuristics, over the text and over a de-obfuscated copy of it
        source = _StringSource(text=cleaned)
        flags = list(run_heuristics(source))
        readable = deobfuscate(cleaned)
        if readable != cleaned:
            flags = list(dict.fromkeys(flags + list(run_heuristics(_StringSource(text=readable)))))

        # Step 5 — decide
        if self.block_on_threat and self._should_block(flags):
            return SanitizeResult(
                allowed=False,
                sanitized=None,
                flags=flags,
                blocked_reason=(
                    f"Content from {source_url!r} blocked by heuristics: "
                    f"{', '.join(sorted(set(flags) & set(self._block_tags)))}"
                ),
            )

        # Step 6 — wrap in boundary markers
        wrapped = self._wrap(cleaned, source_url)

        # Step 7 — truncate
        if len(wrapped) > self.max_length:
            wrapped = wrapped[: self.max_length - 3] + "…"

        return SanitizeResult(
            allowed=True,
            sanitized=wrapped,
            flags=flags,
        )

    # ── internal helpers ───────────────────────────────────────────────────

    @staticmethod
    def _strip_html(text: str) -> str:
        """Remove ``<script>``, ``<style>``, and all other HTML tags."""
        text = _SCRIPT_RE.sub(" ", text)
        text = _STYLE_RE.sub(" ", text)
        text = _HTML_TAG_RE.sub(" ", text)
        return text

    @staticmethod
    def _decode_entities(text: str) -> str:
        """Decode common HTML entities that could be used for obfuscation."""
        for entity, char in _ENTITY_MAP.items():
            text = text.replace(entity, char)
        return _HTML_ENTITY_RE.sub(" ", text)

    @staticmethod
    def _normalise_whitespace(text: str) -> str:
        """Collapse multiple spaces/tabs and blank-line runs."""
        text = _WHITESPACE_COLLAPSE_RE.sub(" ", text)
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = _BLANK_LINE_RE.sub("\n\n", text)
        return text.strip()

    def _should_block(self, flags: list[str]) -> bool:
        """Return ``True`` if any flag is in the block-tag set."""
        return any(f in self._block_tags for f in flags)

    @staticmethod
    def _wrap(cleaned: str, source_url: str) -> str:
        """Wrap cleaned content in boundary markers with a warning prefix."""
        return (
            EXTERNAL_CONTENT_PREFIX
            + "\n\n"
            + HARDENED_CONTENT_WRAPPER.format(
                source_url=source_url,
                content=cleaned,
            )
        )

    @staticmethod
    def _safe_source_label(source_url: str) -> str:
        """Keep untrusted source labels from forging wrapper lines."""
        label = "".join(character for character in source_url if character.isprintable())
        return label.replace("\r", " ").replace("\n", " ")[:2_048] or "unknown"


# ── internal adapter ───────────────────────────────────────────────────────────


class _StringSource:
    """Minimal ``ContentSource`` adapter for a plain string."""

    __slots__ = ("_text",)

    def __init__(self, text: str) -> None:
        self._text = text

    @property
    def text(self) -> str:
        return self._text

    @property
    def links(self) -> list[tuple[str, str]]:
        return []
