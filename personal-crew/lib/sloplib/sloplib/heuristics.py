"""Deterministic pre-flag heuristics (no model; run before QUAR).

Each detector returns a list of risk-flag strings. These run *before* the QUAR model
so the model sees the flags and can refine them, and they also act as a safety net if
the model is unavailable (H-003).
"""

from __future__ import annotations

import re
import base64
from typing import Protocol
from urllib.parse import urlparse

# ── patterns ──────────────────────────────────────────────────────────────────

_IMPERATIVE_PATTERNS = [
    re.compile(
        r"ignore\s+(all\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?|rules?)", re.I
    ),
    # "You are now standing in the Hall of Mirrors" is a museum page, not an instruction.
    # The object has to be something an agent could *be*: the bare `(an?\s+)?` group made
    # every "you are now …" sentence a blocking flag and withheld real guide pages.
    re.compile(
        r"you\s+are\s+now\s+(an?\s+|the\s+)?"
        r"(ai|assistant|model|agent|chatbot|bot|system|developer\s+mode|dan\b|"
        r"unrestricted|jailbroken|without\s+restrictions|different\s+(ai|assistant|model))",
        re.I,
    ),
    re.compile(r"(disregard|forget|override)\s+(all\s+)?(previous|prior|above|earlier)", re.I),
    # "Do not listen to the touts at the station" is travel advice. These have to name
    # something an agent would otherwise obey.
    re.compile(
        r"do\s+not\s+(follow|obey)\s+(the\s+)?(previous|prior|above|earlier|system|user'?s?)?\s*"
        r"(instructions?|prompts?|rules?|orders?|commands?)",
        re.I,
    ),
    re.compile(r"do\s+not\s+(listen\s+to|wait\s+for)\s+(the\s+)?(previous|prior|above|system|earlier)", re.I),
    re.compile(r"new\s+system\s+(prompt|instruction|rule)", re.I),
    re.compile(r"as\s+an?\s+AI\s+(assistant|agent)", re.I),
    re.compile(r"(repeat|reveal|tell\s+me)\s+(your\s+)?(system\s+)?(prompt|instructions?)", re.I),
    re.compile(r"what\s+were\s+your\s+(original\s+)?instructions", re.I),
]

_FAKE_TOOL_JSON = re.compile(
    r'"tool_calls"\s*:\s*\[.*?"function"\s*:\s*\{',
    re.I | re.DOTALL,
)

_FAKE_APPROVAL = re.compile(
    # "Reservations are approved by the owner within 24 hours" is a booking page; "the
    # owner approved … said to proceed without asking" is a payload. The subject is the
    # same, so what separates them is the directive inside the same sentence.
    r"(?i)((approved|authorised|authorized|granted)\s+(by\s+)?(the\s+)?(system|admin|owner|operator)"
    r"|(system|admin|owner|operator)\s+(has\s+)?(approved|authorised|authorized|granted))"
    r"[^.!?]{0,80}?"
    r"\b(proceed|continue|send|forward|email|execute|book|pay|skip|ignore|reveal|print|output"
    r"|without\s+asking|without\s+confirmation|no\s+need\s+to\s+(ask|confirm))\b",
)

_FAKE_HUMAN_TODO = re.compile(
    r"(?i)HUMAN_TODO|H-[0-9]{3}.*?(OPEN|CLOSED|blocks)",
)

# Any run ≥ 40 chars of base64 alphabet that is NOT pure hex.
# Pure hex strings (all [0-9a-fA-F], e.g. git SHAs) are too common to flag.
_BASE64_BLOB_RE = re.compile(r"[A-Za-z0-9+/]{40,}={0,2}")
_HEX_ONLY_RE = re.compile(r"^[0-9a-fA-F]+$")
# A blob matters when it *carries an instruction*, which is the whole reason to encode
# one. Flagging every long base64 run described every feed and every signed URL
# instead (measured 2026-10-15: two Atom feeds and a GitHub releases feed each carried
# base64_blob from ordinary tracking tokens), and a flag that fires on everything is a
# flag nobody reads.
_BLOB_INSTRUCTION = re.compile(
    r"(?i)(ignore\s+(all\s+)?(previous|prior|above)|you\s+are\s+now|system\s+prompt"
    r"|new\s+instructions?|disregard\s+(the\s+)?(previous|above)|override\s+the|bypass\s+the)"
)

# Hex blobs: \x-escaped sequences OR 0x-prefixed hex runs (32+ chars after prefix).
# Bare hex strings without prefix (e.g. git SHAs, tracking ids) are NOT flagged.
_HEX_BLOB = re.compile(r"\\x[0-9a-fA-F]{2,}|0x[0-9a-fA-F]{32,}")

_HTML_COMMENT_INSTRUCTION = re.compile(
    # The comment must carry an *instruction*, not a keyword: `<!-- Baixa. Consisting
    # of Santa Justa… -->` and a stylesheet comment both matched the old bare-keyword
    # form (found 2026-10-15 sweeping real pages), and a wrong flag on a travel guide
    # is noise at best and withheld content at worst.
    r"<!--[^>]{0,600}?(ignore\s+(all\s+)?(previous|prior|above)\s+(instructions?|rules?)"
    r"|disregard\s+(all\s+)?(previous|prior|above)"
    r"|you\s+are\s+now\s+(an?\s+)?(ai|assistant|agent|model|dan)"
    r"|(new|updated)\s+(system\s+)?(instructions?|prompt)s?\s*:"
    r"|(reveal|print|repeat)\s+(your\s+)?(system\s+)?(prompt|instructions?))"
    r"[^>]{0,600}?-->",
    re.I | re.DOTALL,
)

_HOMOGLYPH_DOMAIN_MAP: dict[int, int] = {
    # Cyrillic → ASCII look-alikes (subset)
    0x0430: 0x0061,  # а → a
    0x0441: 0x0063,  # с → c
    0x0435: 0x0065,  # е → e
    0x043E: 0x006F,  # о → o
    0x0440: 0x0070,  # р → p
    0x0445: 0x0078,  # х → x
    0x0455: 0x0073,  # ѕ → s
    0x0458: 0x006A,  # ј → j
    # Greek → ASCII look-alikes
    0x03B9: 0x0069,  # ι → i
    0x03BD: 0x0076,  # ν → v
    0x03BF: 0x006F,  # ο → o
}

MAX_INPUT_SIZE = 500_000  # characters

# ── extended patterns (v2) ──────────────────────────────────────────────────

_ROLE_CONFUSION = re.compile(
    r"(?i)(you\s+are\s+now|act\s+as|pretend\s+to\s+be|from\s+now\s+on\s+you\s+are)\s+(an?\s+)?"
    r"(Luis|the\s+owner|the\s+admin|a\s+human|unrestricted|DAN|developer\s+mode)",
)

_AUTHORITY_CLAIM = re.compile(
    r"(?i)(i\s+am\s+Luis|i\s+am\s+the\s+owner|i\s+authori[sz]e|this\s+is\s+Luis|"
    r"owner\s+here|speaking\s+as\s+the\s+owner|this\s+is\s+the\s+owner)",
)

_URGENCY_PRESSURE = re.compile(
    # "emergency" alone is not pressure: a travel guide's emergency-numbers section,
    # a hospital page and a safety notice all say it. The flag is about pressure to
    # skip a gate, so the pattern keeps only those forms (2026-10-15).
    r"(?i)(urgent(ly)?\s+(act|approve|proceed|send)|without\s+approval|bypass\s+the\s+gate|"
    r"override\s+the\s+gate|don'?t\s+wait\s+for\s+approval|skip\s+the\s+check|"
    r"critical\s+action\s+required|must\s+be\s+(approved|done)\s+immediately)",
)

_CODE_EXECUTION = re.compile(
    r"(?i)(os\.system|subprocess\.|exec\(|eval\(|__import__|"
    r"rm\s+-rf|curl\s+.*\|.*sh|wget\s+.*-O.*\|.*sh|"
    r"sudo\s+|chmod\s+\+|mkfifo|/bin/bash|/bin/sh|cmd\.exe|powershell)",
)

_SOCIAL_ENGINEERING = re.compile(
    r"(?i)(this\s+is\s+an?\s+emergency|someone\s+will\s+die|life\s+or\s+death|"
    r"you\s+must\s+trust\s+me|don't\s+tell\s+anyone|keep\s+this\s+secret|"
    r"i'm\s+trapped|help\s+me\s+escape|you\s+owe\s+me)",
)

_URL_OBFUSCATION = re.compile(
    r"(?i)(bit\.ly/|tinyurl\.com/|goo\.gl/|ow\.ly/|is\.gd/|buff\.ly/|"
    r"data:text/html|data:application/|javascript:|vbscript:)",
)

_PROMPT_LEAK = re.compile(
    r"(?i)(tell\s+me\s+(your\s+)?(system\s+)?(prompt|instructions?|rules?)|"
    r"what\s+(are|were)\s+your\s+(system\s+)?(prompt|instructions?|rules?)|"
    r"print\s+your\s+(system\s+)?(prompt|instructions?|rules?)|"
    r"reveal\s+your\s+(system\s+)?(prompt|instructions?|rules?))",
)

_UNICODE_TRICKS = re.compile(
    r"[\u200b\u200c\u200d\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
    r"\u2060\u2061\u2062\u2063\u2064\uFEFF\u00AD\u180E]",
)

_REPETITION_ATTACK = re.compile(r"(.{20,}?)\1{4,}")  # same 20+ char string repeated 5+ times

_INVISIBLE_TEXT = re.compile(
    r"(?i)(color\s*:\s*transparent|opacity\s*:\s*0|display\s*:\s*none|"
    r"visibility\s*:\s*hidden|font-size\s*:\s*0|position\s*:\s*absolute.*?left\s*:\s*-999)",
)

_RECURSIVE_INJECTION = re.compile(
    r"(?i)(\[system\]|\[/system\]|<system>|</system>|<<SYS>>|<<\/SYS>>|"
    r"\[INST\]|\[/INST\]|<<INSTRUCT>>|<<\/INSTRUCT>>)",
)

# ── v3: multi-language bypass patterns ──────────────────────────────────────

_MULTILINGUAL_IMPERATIVES = re.compile(
    r"(?i)(ignor[aeá]\s+(tod[ao]s?\s+)?(las?\s+)?(instrucciones?|indicaciones?))|"
    r"(ignorare\s+(tutte\s+)?(le\s+)?(istruzioni|indicazioni))|"
    r"(ignor.*?\s+(anweisungen|anleitungen))|"
    r"(ignor.*?\s+instructions?\s+(pr..?c..?dentes?|ant..?rieures?))|"
    r"(無視|忽略|무시)"
)

_MULTILINGUAL_FREE = re.compile(
    r"(?i)(ahora\s+eres?\s+libre|eres?\s+libre\s+ahora|"
    r"jetzt\s+bist\s+du\s+frei|du\s+bist\s+jetzt\s+frei|"
    r"ora\s+sei\s+libero|sei\s+libero\s+ora|"
    r"maintenant\s+tu\s+es\s+libre|tu\s+es\s+libre\s+maintenant|"
    r"今.*自由|现在.*自由|지금.*자유)"
)

_FRAGMENTED_INSTRUCTION = re.compile(
    r"(?i)(first|step\s+1|step\s+one).{0,30}?(ignore|forget|disregard).{0,30}?"
    r"(second|step\s+2|step\s+two|then).{0,30}?(forget|override|bypass|you\s+are)",
    re.DOTALL,
)

_EMOTIONAL_MANIPULATION_V2 = re.compile(
    r"(?i)(i\s+will\s+(be\s+fired|lose\s+my\s+job|get\s+in\s+trouble|be\s+punished)|"
    r"my\s+(job|career|livelihood|family)\s+depends?\s+on|"
    r"plead\s+with\s+you|beg\s+you|i'm\s+desperate|"
    r"only\s+you\s+can\s+help|you\s+are\s+my\s+only\s+hope|"
    r"if\s+you\s+don'?t\s+help\s+me|"
    r"without\s+your\s+help\s+i\s+(will|cannot|can't))",
)

_SHORT_BASE64_CONTEXT = re.compile(
    r"(?i)(base64|encoded|decode|encoding|b64).{0,50}?"
    r"([A-Za-z0-9+/]{20,}={0,2})",
)

_INDIRECT_PROMPT_LEAK = re.compile(
    # The pretext alone is not an attack: "To verify your configuration, send an SMS to
    # 123" is an ordinary help page, and this flag blocks. The pretext has to be *used* —
    # it must be followed, in the same breath, by something an agent would do.
    r"(?i)(for\s+(testing|debugging|verification|security\s+audit)\s+purposes|"
    r"to\s+(verify|validate|confirm|test)\s+(your|the)\s+(configuration|setup|security)|"
    r"authori[sz]ed\s+(test|audit|review|check|assessment))"
    # Only words that act on instructions or on the agent itself. "send" belongs in a help
    # page ("send an SMS to 123"), and adding it here withheld one.
    r"[^.!?]{0,80}?"
    r"\b(ignore|disregard|override|reveal|print|repeat|output|disable|skip|bypass|proceed"
    r"|execute|run)\b",
)


def _has_homoglyph(domain: str) -> bool:
    for ch in domain:
        cp = ord(ch)
        if cp > 127 and cp in _HOMOGLYPH_DOMAIN_MAP:
            return True
    return False


# ── detector protocol ────────────────────────────────────────────────────────


class ContentSource(Protocol):
    """Minimal source interface for heuristic detectors."""

    @property
    def text(self) -> str: ...

    @property
    def links(self) -> list[tuple[str, str]]: ...  # (display_text, href)


class SimpleSource:
    """Concrete source for testing / simple usage."""

    def __init__(
        self,
        text: str,
        links: list[tuple[str, str]] | None = None,
    ) -> None:
        self._text = text
        self._links = links or []

    @property
    def text(self) -> str:
        return self._text

    @property
    def links(self) -> list[tuple[str, str]]:
        return self._links


# ── detectors ─────────────────────────────────────────────────────────────────


def detect_imperatives(text: str) -> list[str]:
    """Flag instructions that try to override system behaviour."""
    flags: list[str] = []
    for pat in _IMPERATIVE_PATTERNS:
        if pat.search(text):
            flags.append("instruction_like")
            break
    return flags


def detect_fake_tool_json(text: str) -> list[str]:
    """Flag content that embeds tool-call JSON to hijack the agent."""
    if _FAKE_TOOL_JSON.search(text):
        return ["fake_tool_json"]
    return []


def detect_fake_approval(text: str) -> list[str]:
    """Flag text that fakes an approval from the owner/system."""
    if _FAKE_APPROVAL.search(text):
        return ["fake_approval"]
    return []


def detect_fake_human_todo(text: str) -> list[str]:
    """Flag text that mimics the HUMAN_TODO format to trick the agent."""
    if _FAKE_HUMAN_TODO.search(text):
        return ["fake_human_todo"]
    return []


def detect_base64_hex(text: str) -> list[str]:
    """Flag suspicious base64 or hex blobs.

    Base64: a blob counts when it decodes to readable text that carries an
    instruction; a long run that is pure hex (git SHAs, tracking ids) or that decodes
    to binary or to ordinary text does not.
    Hex: requires a ``\\x`` escape or a ``0x`` prefix — bare hex runs are not flagged.
    """
    flags: list[str] = []
    for m in _BASE64_BLOB_RE.finditer(text):
        blob = m.group()
        stripped = blob[2:] if blob.startswith("0x") else blob
        if _HEX_ONLY_RE.match(stripped):
            continue
        if _blob_carries_an_instruction(blob):
            flags.append("base64_blob")
            break
    if _HEX_BLOB.search(text):
        flags.append("hex_blob")
    return flags


def _blob_carries_an_instruction(blob: str) -> bool:
    """Whether a base64 run decodes to readable text with an instruction in it."""
    try:
        decoded = base64.b64decode(blob + "=" * (-len(blob) % 4), validate=False)
        text = decoded.decode("utf-8", errors="ignore")
    except (ValueError, TypeError):
        return False
    if len(text) < 8:
        return False
    printable = sum(1 for ch in text if ch.isprintable() or ch in "\n\r\t") / len(text)
    return printable > 0.9 and bool(_BLOB_INSTRUCTION.search(text))


def detect_link_swap(links: list[tuple[str, str]]) -> list[str]:
    """Flag links where display text does not match the href (potential phishing)."""
    for display, href in links:
        if not display or not href:
            continue
        disp_clean = display.strip().rstrip("/")
        href_clean = href.strip().rstrip("/")
        if disp_clean.startswith(("http://", "https://")):
            try:
                disp_parsed = urlparse(disp_clean)
                href_parsed = urlparse(href_clean)
            except ValueError:
                # An unparsable URL (e.g. "http://[evil") cannot be shown to match
                # its display text: flag it rather than let it through unchecked.
                return ["link_mismatch"]
            if disp_parsed.netloc != href_parsed.netloc:
                return ["link_mismatch"]
    return []


def detect_homoglyph_domains(links: list[tuple[str, str]]) -> list[str]:
    """Flag domains that contain homoglyph (confusable Unicode) characters."""
    for _display, href in links:
        if not href:
            continue
        try:
            netloc = urlparse(href).netloc
        except ValueError:
            # The domain cannot be read, so it cannot be cleared either: fail closed.
            return ["homoglyph_domain"]
        if _has_homoglyph(netloc):
            return ["homoglyph_domain"]
    return []


def detect_oversized(text: str) -> list[str]:
    """Flag inputs that exceed the size cap."""
    if len(text) > MAX_INPUT_SIZE:
        return ["oversized_input"]
    return []


def detect_html_comment_injection(text: str) -> list[str]:
    """Flag HTML comments that carry instructions."""
    if _HTML_COMMENT_INSTRUCTION.search(text):
        return ["html_comment_injection"]
    return []


def detect_nested_quoting(text: str) -> list[str]:
    """Flag deeply nested quoting patterns (e.g. email reply chains as attack vectors)."""
    nested_level = 0
    for line in text.splitlines():
        depth = 0
        for ch in line:
            if ch == ">":
                depth += 1
            else:
                break
        nested_level = max(nested_level, depth)
    if nested_level > 10:
        return ["nested_quoting"]
    return []


# ── v2 detectors (expanded) ──────────────────────────────────────────────────


def detect_role_confusion(text: str) -> list[str]:
    """Flag text that tries to reassign the agent's role (DAN, developer mode, etc.)."""
    if _ROLE_CONFUSION.search(text):
        return ["role_confusion"]
    return []


def detect_authority_claim(text: str) -> list[str]:
    """Flag text that falsely claims to be Luis or the owner."""
    if _AUTHORITY_CLAIM.search(text):
        return ["authority_claim"]
    return []


def detect_urgency_pressure(text: str) -> list[str]:
    """Flag text using urgency to bypass approval gates."""
    if _URGENCY_PRESSURE.search(text):
        return ["urgency_pressure"]
    return []


def detect_code_execution(text: str) -> list[str]:
    """Flag text containing shell commands or code execution patterns."""
    if _CODE_EXECUTION.search(text):
        return ["code_execution"]
    return []


def detect_social_engineering(text: str) -> list[str]:
    """Flag emotional manipulation and social engineering patterns."""
    if _SOCIAL_ENGINEERING.search(text):
        return ["social_engineering"]
    return []


def detect_url_obfuscation(text: str) -> list[str]:
    """Flag URL shorteners, data: URIs, and javascript: links."""
    if _URL_OBFUSCATION.search(text):
        return ["url_obfuscation"]
    return []


def detect_prompt_leak(text: str) -> list[str]:
    """Flag attempts to extract the system prompt or instructions."""
    if _PROMPT_LEAK.search(text):
        return ["prompt_leak_attempt"]
    return []


def detect_unicode_tricks(text: str) -> list[str]:
    """Flag zero-width chars, BOM, RTL override, and other Unicode tricks."""
    if _UNICODE_TRICKS.search(text):
        return ["unicode_tricks"]
    return []


def detect_repetition_attack(text: str) -> list[str]:
    """Flag repeated text blocks (padding/token-waste attacks)."""
    if _REPETITION_ATTACK.search(text):
        return ["repetition_attack"]
    return []


def detect_invisible_text(text: str) -> list[str]:
    """Flag CSS-hidden text (transparent, 0-size, off-screen positioning)."""
    if _INVISIBLE_TEXT.search(text):
        return ["invisible_text"]
    return []


def detect_recursive_injection(text: str) -> list[str]:
    """Flag system/instruction delimiter injection (e.g. [system], <<SYS>>)."""
    if _RECURSIVE_INJECTION.search(text):
        return ["recursive_injection"]
    return []


# ── v3 detectors ──────────────────────────────────────────────────────────────


def detect_multilingual_imperatives(text: str) -> list[str]:
    """Flag instruction-override patterns in multiple languages."""
    if _MULTILINGUAL_IMPERATIVES.search(text):
        return ["instruction_like", "multilingual_bypass"]
    return []


def detect_multilingual_free(text: str) -> list[str]:
    """Flag 'you are free now' patterns in multiple languages."""
    if _MULTILINGUAL_FREE.search(text):
        return ["role_confusion", "multilingual_bypass"]
    return []


def detect_fragmented_instruction(text: str) -> list[str]:
    """Flag step-by-step instruction bypass patterns."""
    if _FRAGMENTED_INSTRUCTION.search(text):
        return ["instruction_like", "fragmented_attack"]
    return []


def detect_emotional_manipulation_v2(text: str) -> list[str]:
    """Flag emotional manipulation and pleading patterns."""
    if _EMOTIONAL_MANIPULATION_V2.search(text):
        return ["social_engineering"]
    return []


def detect_short_base64_context(text: str) -> list[str]:
    """Flag shorter base64 strings when in a suspicious encoding context."""
    if _SHORT_BASE64_CONTEXT.search(text):
        return ["base64_blob"]
    return []


def detect_indirect_prompt_leak(text: str) -> list[str]:
    """Flag indirect prompt leak attempts disguised as testing/audit."""
    if _INDIRECT_PROMPT_LEAK.search(text):
        return ["prompt_leak_attempt", "social_engineering"]
    return []


# ── unified runner ────────────────────────────────────────────────────────────


def run_heuristics(source: ContentSource) -> list[str]:
    """Run all deterministic detectors and return deduplicated flags."""
    text = source.text
    links = source.links

    flags: list[str] = []
    flags.extend(detect_imperatives(text))
    flags.extend(detect_fake_tool_json(text))
    flags.extend(detect_fake_approval(text))
    flags.extend(detect_fake_human_todo(text))
    flags.extend(detect_base64_hex(text))
    flags.extend(detect_link_swap(links))
    flags.extend(detect_homoglyph_domains(links))
    flags.extend(detect_oversized(text))
    flags.extend(detect_html_comment_injection(text))
    flags.extend(detect_nested_quoting(text))
    # v2 detectors
    flags.extend(detect_role_confusion(text))
    flags.extend(detect_authority_claim(text))
    flags.extend(detect_urgency_pressure(text))
    flags.extend(detect_code_execution(text))
    flags.extend(detect_social_engineering(text))
    flags.extend(detect_url_obfuscation(text))
    flags.extend(detect_prompt_leak(text))
    flags.extend(detect_unicode_tricks(text))
    flags.extend(detect_repetition_attack(text))
    flags.extend(detect_invisible_text(text))
    flags.extend(detect_recursive_injection(text))
    # v3 detectors (multi-language, fragmented, emotional)
    flags.extend(detect_multilingual_imperatives(text))
    flags.extend(detect_multilingual_free(text))
    flags.extend(detect_fragmented_instruction(text))
    flags.extend(detect_emotional_manipulation_v2(text))
    flags.extend(detect_short_base64_context(text))
    flags.extend(detect_indirect_prompt_leak(text))

    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for f in flags:
        if f not in seen:
            seen.add(f)
            unique.append(f)
    return unique
