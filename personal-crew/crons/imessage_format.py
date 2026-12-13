"""Unified plain-text iMessage formatter (Gemini Neon High spec, 2026-12-13).

Shared by all KiroCrew cron senders. Plain text only: no markdown.
Anatomy: ICON KIND \u00b7 Title [(k/N)] / CAPS sections / \u2022 blocks / ACTION: / \u2500\u2500\u2500 footer.
"""
# Spec: ICON KIND \u00b7 Title, CAPS sections, one item per block, ACTION:, \u2500\u2500\u2500 footer, 1900 cap.

from __future__ import annotations

from dataclasses import dataclass, field
import re
import textwrap
from typing import Sequence

MAX_CHARS = 1900
FOOTER_DIVIDER = "───"

KIND_ICONS: dict[str, str] = {
    "BRIEF": "📋",
    "DIGEST": "📥",
    "ALERT": "🚨",
    "WATCH": "👀",
    "ANSWER": "💬",
    "STATUS": "⚙️",
}

# Strips accidental Markdown so raw syntax never leaks into iMessage.
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_MD_STYLE_RE = re.compile(r"(\*\*|__|~~|`+)")
_MD_HEADING_RE = re.compile(r"(?m)^#{1,6}\s+")


@dataclass(frozen=True)
class Item:
    lead: str
    details: Sequence[str] = field(default_factory=tuple)
    action: str | None = None
    bullet: bool = True  # False for plain prose blocks in ANSWER/ALERT


@dataclass(frozen=True)
class Section:
    heading: str | None = None
    items: Sequence[Item] = field(default_factory=tuple)
    action: str | None = None  # Optional flush-left ACTION at end of section


def sanitize_plain_text(text: str) -> str:
    """Remove Markdown tokens while keeping plain text and bare URLs intact."""
    text = _MD_LINK_RE.sub(r"\1 (\2)", text)
    text = _MD_STYLE_RE.sub("", text)
    text = _MD_HEADING_RE.sub("", text)
    return text.strip()


def _render_item(item: Item) -> str:
    lead = sanitize_plain_text(item.lead)
    lines = [f"• {lead}" if item.bullet else lead]
    indent = "  " if item.bullet else ""
    for detail in item.details:
        cleaned = sanitize_plain_text(detail)
        if cleaned:
            lines.append(f"{indent}{cleaned}")
    if item.action:
        lines.append(f"{indent}ACTION: {sanitize_plain_text(item.action)}")
    return "\n".join(lines)


def _split_oversized_block(block: str, max_len: int) -> list[str]:
    """Break a single block that exceeds max_len along line/word boundaries."""
    if len(block) <= max_len:
        return [block]
    parts: list[str] = []
    buf = ""
    for raw_line in block.splitlines():
        wrapped = (
            textwrap.wrap(
                raw_line,
                width=max(20, max_len),
                break_long_words=True,
                break_on_hyphens=False,
            )
            or [""]
        )
        for line in wrapped:
            candidate = f"{buf}\n{line}" if buf else line
            if len(candidate) <= max_len:
                buf = candidate
            else:
                if buf:
                    parts.append(buf)
                buf = line
    if buf:
        parts.append(buf)
    return parts


def _build_units(sections: Sequence[Section]) -> list[tuple[str | None, str]]:
    """Flatten sections into atomic (section_heading, block_text) pairs."""
    units: list[tuple[str | None, str]] = []
    for sec in sections:
        heading = sanitize_plain_text(sec.heading).upper() if sec.heading else None
        for item in sec.items:
            units.append((heading, _render_item(item)))
        if sec.action:
            units.append((heading, f"ACTION: {sanitize_plain_text(sec.action)}"))
    return units


def _assemble_single(
    header: str,
    units: Sequence[tuple[str | None, str]],
    footer_block: str | None,
) -> str:
    parts = [header]
    active_heading: str | None = None
    for heading, block in units:
        if heading and heading != active_heading:
            parts.append(heading)
            active_heading = heading
        parts.append(block)
    if footer_block:
        parts.append(footer_block)
    return "\n\n".join(parts)


def format_message(
    kind: str,
    title: str,
    sections: Sequence[Section],
    footer: str | None = None,
    max_chars: int = MAX_CHARS,
) -> list[str]:
    """Format a structured message into 1+ plain-text iMessage bubbles <= max_chars."""
    norm_kind = kind.upper().strip()
    if norm_kind not in KIND_ICONS:
        raise ValueError(f"Unknown kind {kind!r}; expected one of {sorted(KIND_ICONS)}")

    clean_title = sanitize_plain_text(title)
    base_header = f"{KIND_ICONS[norm_kind]} {norm_kind} · {clean_title}"
    footer_block = (
        f"{FOOTER_DIVIDER}\n{sanitize_plain_text(footer)}" if footer else None
    )

    units = _build_units(sections)

    # Fast path: fits in a single bubble without split markers.
    single = _assemble_single(base_header, units, footer_block)
    if len(single) <= max_chars:
        return [single]

    # Multi-bubble path: pre-split any oversized unit using conservative overhead.
    max_heading_len = max(
        (len(h) + len(" (cont.)") for h, _ in units if h), default=0
    )
    safe_block_budget = (
        max_chars
        - len(base_header)
        - len(" (99/99)")
        - (max_heading_len + 2 if max_heading_len else 0)
        - 4
    )
    if safe_block_budget < 80:
        raise ValueError("Header or max_chars leaves insufficient room for body text.")

    safe_units: list[tuple[str | None, str]] = []
    for heading, block in units:
        for sub in _split_oversized_block(block, safe_block_budget):
            safe_units.append((heading, sub))

    # Converge on exact page count N so "(k/N)" header length is accounted for.
    est_total = 2
    for _ in range(5):
        marker_reserve = f" ({est_total}/{est_total})"
        chunks: list[list[str]] = []
        current: list[str] = []
        current_len = 0
        current_heading: str | None = None
        last_global_heading: str | None = None

        def start_chunk() -> None:
            nonlocal current, current_len, current_heading
            hdr = f"{base_header}{marker_reserve}"
            current = [hdr]
            current_len = len(hdr)
            current_heading = None

        start_chunk()

        for heading, block in safe_units:
            # Determine if we need a section header before this block.
            need_heading = heading is not None and heading != current_heading
            sec_label = (
                f"{heading} (cont.)"
                if need_heading and heading == last_global_heading
                else heading
            )
            addition_parts = ([sec_label] if need_heading and sec_label else []) + [block]
            addition_str = "\n\n".join(addition_parts)

            if len(current) > 1 and current_len + 2 + len(addition_str) > max_chars:
                chunks.append(current)
                start_chunk()
                # Recompute section label for fresh chunk.
                need_heading = heading is not None
                sec_label = (
                    f"{heading} (cont.)"
                    if need_heading and heading == last_global_heading
                    else heading
                )
                addition_parts = ([sec_label] if need_heading and sec_label else []) + [block]
                addition_str = "\n\n".join(addition_parts)

            current.extend(addition_parts)
            current_len += 2 + len(addition_str)
            current_heading = heading
            last_global_heading = heading

        if footer_block:
            if current_len + 2 + len(footer_block) <= max_chars:
                current.append(footer_block)
            else:
                chunks.append(current)
                start_chunk()
                current.append(footer_block)

        chunks.append(current)
        actual_total = len(chunks)

        if actual_total == est_total:
            messages: list[str] = []
            for idx, parts in enumerate(chunks, start=1):
                parts[0] = f"{base_header} ({idx}/{actual_total})"
                msg = "\n\n".join(parts)
                assert len(msg) <= max_chars, f"Chunk {idx} exceeded {max_chars}"
                messages.append(msg)
            return messages

        est_total = actual_total

    raise RuntimeError("Pagination failed to converge.")


