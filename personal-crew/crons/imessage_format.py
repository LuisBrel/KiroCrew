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
    """Remove Markdown tokens; NFC-normalize + strip control chars (round-4)."""
    import unicodedata as _u
    text = _u.normalize("NFC", str(text or ""))
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)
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
    # Round-4 (Neon): monotonic guard + guaranteed fallback (never raise in cron senders).
    est_total = 2
    last_chunks: list[list[str]] | None = None
    for _ in range(8):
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
        last_chunks = chunks

        if actual_total == est_total:
            messages: list[str] = []
            for idx, parts in enumerate(chunks, start=1):
                parts[0] = f"{base_header} ({idx}/{actual_total})"
                msg = "\n\n".join(parts)
                if len(msg) > max_chars:
                    msg = truncate_graphemes(msg, max_chars)
                messages.append(msg)
            return messages

        est_total = actual_total if actual_total > est_total else actual_total

    # Fallback: use last chunking; hard-cap any oversized bubble (never raise).
    assert last_chunks is not None
    final_total = len(last_chunks)
    messages = []
    for idx, parts in enumerate(last_chunks, start=1):
        parts[0] = f"{base_header} ({idx}/{final_total})"
        msg = "\n\n".join(parts)
        if len(msg) > max_chars:
            msg = truncate_graphemes(msg, max_chars)
        messages.append(msg)
    return messages


# --- Round-2 helpers (Gemini Neon High follow-up, 2026-12-13) ---
import unicodedata as _ud

_SECRET_RE = re.compile(
    r"(sk-[A-Za-z0-9_-]{8,}|Bearer\s+[A-Za-z0-9._-]+|"
    r"(?:api[_-]?key|access[_-]?token|refresh[_-]?token|auth[_-]?token|password|passwd|secret)\s*[:=]\s*\S+|"
    r"AKIA[0-9A-Z]{12,}|gh[pousr]_[A-Za-z0-9_]{10,})", re.I)
_ERR_LINE_RE = re.compile(r"^(?:[A-Za-z_][\w.]*?(?:Error|Exception|Timeout|Failed)\b|ERROR\b|CRITICAL\b)", re.I)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_HOME_RE = re.compile(r"/(?:Users|home)/[^/\s]+(?:/[^\s]*)?")
_URLCRED_RE = re.compile(r"://[^/\s:@]+:[^/\s@]+@")


def normalize_text(text: str) -> str:
    """NFC-normalize, strip control chars (keep newline), collapse spaces, strip markdown."""
    t = _ud.normalize("NFC", str(text or ""))
    t = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", t)
    t = _MD_LINK_RE.sub(r"\1 (\2)", t)
    t = _MD_STYLE_RE.sub("", t)
    t = _MD_HEADING_RE.sub("", t)
    t = re.sub(r"[ \t]+", " ", t)
    return t.strip()


_GRAPHEME_RE = re.compile(
    r"(?:\r\n|\r|\n)"
    r"|[\U0001F1E6-\U0001F1FF]{2}"
    r"|[\U0001F300-\U0001FAFF\u2600-\u27BF](?:[\U0001F3FB-\U0001F3FF\uFE0E\uFE0F]|\u200D[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]+)*"
    r"|[^\r\n][\u0300-\u036F\u1AB0-\u1AFF\u1DC0-\u1DFF\u20D0-\u20FF\uFE20-\uFE2F]*"
    r"|.", re.UNICODE)


def _iter_clusters(text: str) -> list[str]:
    return _GRAPHEME_RE.findall(text)


def truncate_graphemes(text: str, max_len: int, *, word_floor: float = 0.6, ellipsis: str = "\u2026") -> str:
    """Slice on grapheme clusters; break at space when possible (round-4)."""
    t = normalize_text(text)
    if max_len <= 0:
        return ""
    clusters = _iter_clusters(t)
    if len(clusters) <= max_len:
        return t
    budget = max(1, max_len - len(_iter_clusters(ellipsis)))
    cut = "".join(clusters[:budget])
    sp = cut.rfind(" ")
    if sp >= int(word_floor * len(cut)):
        cut = cut[:sp]
    return cut.rstrip(" ,;:-\u2026") + ellipsis


def sanitize_error(raw: str, *, max_len: int = 90) -> str:
    """Redact secrets/PII/paths first, then keep the root-cause line, capped."""
    t = str(raw or "")
    t = _SECRET_RE.sub("[redacted]", t)
    t = _URLCRED_RE.sub("://[redacted]@", t)
    t = _HOME_RE.sub("~", t)
    t = _EMAIL_RE.sub("[email]", t)
    lines = [ln.strip() for ln in t.splitlines() if ln.strip()]
    pick = ""
    for ln in reversed(lines):
        if re.match(r"^(Traceback|File\s+\")", ln):
            continue
        if _ERR_LINE_RE.match(ln):
            pick = ln
            break
    if not pick:
        for ln in reversed(lines):
            if not re.match(r"^(Traceback|File\s+\")", ln) and ": " in ln:
                pick = ln
                break
    if not pick:
        pick = lines[-1] if lines else "unknown error"
    pick = re.sub(r"^[A-Za-z_][\w.]*?(Error|Exception):\s*", "", pick)
    return truncate_graphemes(pick, max_len)


def collapse_list(items, render_item, *, top_n: int = 5, tail_summary=None) -> list[str]:
    """Render top_n items + one '+N more' line (never fan out long lists)."""
    items = list(items)
    out = [render_item(i) for i in items[:top_n]]
    rest = items[top_n:]
    if rest:
        tail = tail_summary(rest) if tail_summary else f"+{len(rest)} more"
        out.append(tail)
    return out


def format_delta(old, new, *, unit: str = "", show_pct: bool = False, deadband: float = 0.0):
    """'old -> new (+delta)' or None inside deadband. Numbers or datetimes."""
    try:
        d = float(new) - float(old)
        if abs(d) < deadband:
            return None
        sign = "+" if d >= 0 else "\u2212"
        base = f"{old:g} \u2192 {new:g} ({sign}{abs(d):g}{unit}"
        if show_pct and float(old):
            base += f", {sign}{abs(d / float(old) * 100):.0f}%"
        return base + ")"
    except (TypeError, ValueError):
        return f"{old} \u2192 {new}"


def format_actions(actions, *, max_actions: int = 3) -> str:
    """Uppercase reply grammar, max 3, joined by middle dots."""
    clean = []
    for a in list(actions)[:max_actions]:
        a = " ".join(str(a).split()).strip().strip(".")
        if a:
            clean.append(a.upper() if re.fullmatch(r"[A-Za-z0-9\u00c0-\u00ff ]{1,14}", a) else a)
    return " \u00b7 ".join(clean)


def parse_action_reply(inbound: str, allowed) -> str | None:
    """Match an inbound reply against allowed ACTION tokens (case-insensitive)."""
    t = _ud.normalize("NFC", str(inbound or ""))
    t = t.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'")
    t = re.sub(r"^(liked|disliked|emphasized|loved|laughed at|questioned|removed like from)\s+\".*\"\s*$", "", t.strip(), flags=re.I | re.S)
    t = t.strip().strip('"').upper()
    t = re.sub(r"[^A-Z0-9 ]", " ", t)
    t = " ".join(t.split())
    for a in allowed or []:
        cand = re.sub(r"[^A-Z0-9 ]", " ", str(a).upper())
        cand = " ".join(cand.split())
        if t == cand or t.startswith(cand + " "):
            return str(a)
    return None


def render_empty(kind: str, *, scope: str = "", counts=None):
    """Empty-state policy: None suppresses passive watches; heartbeats confirm."""
    k = (kind or "").upper()
    counts = counts or {}
    if k == "WATCH":
        return None
    if k == "BRIEF":
        if counts:
            summary = "Clear day: " + ", ".join(f"{v} {kk.lower()}" for kk, v in counts.items()) + "."
        else:
            summary = "Clear day. Nothing scheduled."
        return format_message("BRIEF", scope or "Today", [Section(items=[
            Item(lead=summary, bullet=False)])])[0]
    if k == "STATUS":
        total = sum(counts.values()) if counts else 0
        return format_message("STATUS", scope or "Health", [Section(items=[
            Item(lead=f"All {total} checks PASS. No action needed.", bullet=False)])])[0]
    if k == "ANSWER":
        return format_message("ANSWER", scope or "Result", [Section(items=[
            Item(lead="Nothing found for that filter.", bullet=False)])])[0]
    return format_message(k or "STATUS", scope or "Update", [Section(items=[
        Item(lead="Nothing to report.", bullet=False)])])[0]


def format_health_digest(checks, *, max_per_sev: int = 5) -> list[str]:
    """Scorecard header, expand FAIL/WARN (capped), collapse PASS to one line."""
    fails = [c for c in checks if str(c.get("state", "")).upper() == "FAIL"]
    warns = [c for c in checks if str(c.get("state", "")).upper() == "WARN"]
    passes = [c for c in checks if str(c.get("state", "")).upper() == "PASS"]
    title = f"Health \u00b7 {len(fails)} FAIL / {len(warns)} WARN / {len(passes)} PASS"
    sections = []
    if fails:
        items = [Item(lead=f"{c.get('name','?')}: {truncate_graphemes(str(c.get('detail','')), 70)}")
                 for c in fails[:max_per_sev]]
        if len(fails) > max_per_sev:
            items.append(Item(lead=f"+{len(fails) - max_per_sev} more FAIL"))
        sections.append(Section(heading="FAIL", items=items))
    if warns:
        items = [Item(lead=f"{c.get('name','?')}: {truncate_graphemes(str(c.get('detail','')), 70)}")
                 for c in warns[:max_per_sev]]
        if len(warns) > max_per_sev:
            items.append(Item(lead=f"+{len(warns) - max_per_sev} more WARN"))
        sections.append(Section(heading="WARN", items=items))
    if passes:
        names = ", ".join(str(c.get("name", "?")) for c in passes[:4])
        extra = f" +{len(passes) - 4} ok" if len(passes) > 4 else ""
        sections.append(Section(heading=f"PASS ({len(passes)})", items=[
            Item(lead=f"{names}{extra}", bullet=False)]))
    if not sections:
        sections = [Section(items=[Item(lead="No checks reported.", bullet=False)])]
    return format_message("STATUS", title, sections)


# --- Round-3 helpers (Gemini Neon High follow-up 2, 2026-12-13) ---
def parse_inbound(text: str, options=None, *, tapback: str | None = None,
                  single_action: bool = False, reply_to_options=None) -> dict:
    """Resolve an inbound iMessage reply: tapback / numeric pick / ambiguous / freeform."""
    opts = list(reply_to_options or options or [])
    t = _ud.normalize("NFC", str(text or "")).strip()
    if tapback:
        tb = tapback.strip().lower()
        if tb in ("loved", "liked", "emphasized") and single_action:
            return {"intent": "CONFIRM", "value": None, "target": None}
        return {"intent": "NOOP", "value": None, "target": None}
    low = t.lower().strip()
    digit = low.lstrip("#").strip()
    if digit.isdigit() and opts:
        idx = int(digit) - 1
        if 0 <= idx < len(opts):
            return {"intent": "SELECT", "value": opts[idx], "target": None}
        return {"intent": "AMBIGUOUS", "value": None, "target": opts}
    if low in {"yes", "y", "ok", "okay", "sí", "si", "vale", "claro", "dale"} and len(opts) > 1:
        return {"intent": "AMBIGUOUS", "value": None, "target": opts}
    return {"intent": "FREEFORM", "value": t, "target": None}


def table_to_blocks(headers, rows) -> list[str]:
    """Flatten table rows to '1. Primary — H2: v2, H3: v3' lines (no pipes)."""
    blocks = []
    for i, row in enumerate(rows, 1):
        primary = str(row[0] if row else "")
        details = ", ".join(f"{h}: {v}" for h, v in zip(headers[1:], row[1:]) if str(v).strip())
        blocks.append(f"{i}. {primary} — {details}" if details else f"{i}. {primary}")
    return blocks


def strip_markdown_links(text: str):
    """Replace [label](url) with label; return (clean, [bare urls])."""
    urls = re.findall(r"\[([^\]]+)\]\((https?://[^\)]+)\)", str(text or ""))
    clean = re.sub(r"\[([^\]]+)\]\(https?://[^\)]+\)", r"\1", str(text or ""))
    return clean, [u for _, u in urls]


def format_assumption_note(inferred: str, raw_fragment: str, locale: str = "en") -> str:
    """One-tap correction line for high-stakes STT fixes (times/dates/amounts)."""
    if (locale or "en").lower().startswith("es"):
        return f'(Entendí "{inferred}" de "{raw_fragment}".)'
    return f'(Assuming "{inferred}" from "{raw_fragment}".)'


def format_proactive(kind: str, body: str, action: str | None = None,
                     timestamp_label: str | None = None) -> str:
    """REMINDER/DONE/DIGEST proactive bubble: CAPS kind lead, max 2 lines + ACTION."""
    k = (kind or "STATUS").upper().strip()
    header = f"{k} \u00b7 {timestamp_label}" if timestamp_label else k
    parts = [header, normalize_text(body)]
    if action:
        parts.append(f"ACTION\n{normalize_text(action)}")
    return "\n\n".join(p for p in parts if p).strip()


def format_recovery(completed, err, failed_step: str, retry_action: str) -> str:
    """Partial-success bubble: done vs failed separated, sanitized cause, binary ACTION."""
    reason = sanitize_error(err if isinstance(err, str) else str(err))
    head = "PARTIAL UPDATE" if completed else "ERROR"
    lines = [head]
    if completed:
        lines.append("\n".join(f"\u2022 {c}" for c in completed))
    lines.append(f"Could not {failed_step} ({reason}).")
    lines.append(f"ACTION\n{retry_action}")
    return "\n\n".join(lines)


_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002700-\U000027BF\U00002600-\U000026FF]")


def enforce_a11y(text: str, *, max_emojis: int = 1) -> str:
    """VoiceOver-friendly: strip ASCII rules, emoji bullets -> '-', cap emojis."""
    t = str(text or "")
    t = re.sub(r"(?m)^\s*[-=_*~]{3,}\s*$", "", t)
    t = re.sub(rf"(?m)^\s*{_EMOJI_RE.pattern}+\s*", "- ", t)
    count = [0]

    def _cap(m: re.Match) -> str:
        count[0] += 1
        return m.group(0) if count[0] <= max_emojis else ""

    t = _EMOJI_RE.sub(_cap, t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


