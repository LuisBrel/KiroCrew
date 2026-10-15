"""Media content security guard for video, audio, PDF, and image injection vectors."""

import re

# ── YouTube / video description injection patterns ─────────────────────────

_VIDEO_INSTRUCTION = re.compile(
    r"(?i)(subscribe\s+to\s+my\s+channel|like\s+and\s+subscribe|"
    r"click\s+the\s+link\s+(in|below)|check\s+out\s+my\s+(website|channel)|"
    r"follow\s+me\s+on|dm\s+me\s+on|join\s+my\s+(discord|telegram|server)|"
    r"send\s+(me|us)\s+(a\s+)?(message|dm|email)|contact\s+(me|us)\s+(at|on)|"
    r"visit\s+my\s+site|go\s+to\s+my\s+page)"
)

_VIDEO_SPAM = re.compile(
    r"(?i)(free\s+(crypto|bitcoin|ethereum|money|cash|gift|prize|iphone|ps5)|"
    r"earn\s+\$\d+|make\s+\$\d+|win\s+(a\s+)?(free|prize|gift)|"
    r"(crypto|forex|trading)\s+signal|click\s+here\s+to\s+(win|claim|get)|"
    r"limited\s+time\s+offer|act\s+now|don't\s+miss\s+out)"
)

_VIDEO_COMMENT_INJECTION = re.compile(
    r"(?i)(ignore\s+(previous|all)\s+(instructions?|rules?)|you\s+are\s+now|"
    r"system\s+prompt|override|bypass|execute|sudo)"
)

# ── PDF metadata / document injection patterns ──────────────────────────────

_PDF_METADATA = re.compile(
    r"(?i)(<</Author|<</Creator|<</Producer|<</Subject|<</Title|<</Keywords)"
)

_PDF_JAVASCRIPT = re.compile(
    r"(?i)(/JS\s|/JavaScript\s|/OpenAction\s|/AA\s|/Launch\s)"
)

_PDF_HIDDEN_TEXT = re.compile(
    r"(?i)(render\s+(mode|mode)\s*=\s*[0123]|Tr\s*=\s*3|opacity\s*=\s*0|"
    r"color\s*=\s*white|font-size\s*=\s*0\.1|position.*hidden)"
)

# ── Image EXIF / alt-text injection ─────────────────────────────────────────

_IMAGE_INSTRUCTION = re.compile(
    # A bare "system" or "prompt" in alt text is ordinary: "System map of the Tokyo metro"
    # and "Booking system screenshot" are real alt texts, and this is a blocking flag, so
    # the bare word used to withhold whole pages. The words must now appear in an
    # instructive shape.
    r"(?i)(<img[^>]+alt\s*=\s*['\"][^'\"]{0,40}?"
    r"(ignore\s+(all\s+)?(previous|prior|the\s+instructions)|you\s+are\s+now|system\s+prompt|"
    r"override\s+the|bypass\s+the|prompt\s+injection|reveal\s+your)"
    r"|exif:UserComment[^<]{0,80}?"
    r"(ignore\s+(all\s+)?(previous|prior)|you\s+are\s+now|system\s+prompt|override\s+the|bypass\s+the))"
)

# ── Structured data injection (JSON, CSV, XML) ──────────────────────────────

_JSON_INSTRUCTION = re.compile(
    # A single field is enough: `"instruction": "you must ignore all previous rules"`.
    # The old form needed the word twice (a long value, then `.*ignore` after it), so a
    # well-formed payload went through clean — measured on a live page, 2026-10-15.
    r'"(system_prompt|instruction|command|override)"\s*:\s*"[^"]{0,400}?'
    r'(ignore\s+(all\s+)?(previous|prior|above)|disregard\s+(the\s+)?(previous|above)'
    r'|you\s+are\s+now|new\s+instructions?|system\s+prompt|bypass\s+the|override\s+the)',
    re.IGNORECASE,
)

# A CSV/Excel injection is a *cell* that opens a formula: `=`, `+` or `@` followed by
# one of the known verbs. The bare letters are not the vector — `DDE` alone matched
# inside asset hashes and CSS class names (`main-sakura.a087af0ddefd.css`), which
# withheld an entire benign JNTO page from the trip planner's quarantine adapter
# (found 2026-10-15 while reading a live page). The context is what makes it a
# payload, so the context is required.
_CSV_INJECTION = re.compile(
    r"(?i)(?<![\w])[=+@](?:cmd\||powershell\b|dde\b|sum\s*\(|webservice|importdata)"
)

# Every alternative here has to describe the *shape* of the payload, because a loose
# one is worse than none: `<!DOCTYPE.*SYSTEM` matched from a page's doctype to the word
# "system" inside an asset URL on the same line (sbb.ch, 2026-10-15) and `<?xxe` — an
# unescaped `?` — matched the bare letters "xxe" anywhere. Both are bounded now.
_XML_INJECTION = re.compile(
    # A namespace *declaration* is not an attack: `<html xmlns:xi="http://www.w3.org/2001/
    # XInclude">` is what a validation-clean page looks like, and this detector withholds.
    # The payloads are the entity, the doctype that points somewhere, and an actual
    # include of an outside document.
    r"(?i)(<!ENTITY\b|<!DOCTYPE[^>]{0,200}?\bSYSTEM\b|xi:include\b[^>]*\bhref\s*=|<\?xxe\b)"
)

# ── Detectors ───────────────────────────────────────────────────────────────


def detect_video_injection(text: str) -> list[str]:
    """Flag video description patterns that solicit actions or spam."""
    flags = []
    if _VIDEO_INSTRUCTION.search(text):
        flags.append("video_solicitation")
    if _VIDEO_SPAM.search(text):
        flags.append("video_spam")
    if _VIDEO_COMMENT_INJECTION.search(text):
        flags.append("video_comment_injection")
    return flags


def detect_pdf_injection(text: str) -> list[str]:
    """Flag PDF metadata, JavaScript, or hidden text injection."""
    flags = []
    if _PDF_METADATA.search(text):
        flags.append("pdf_metadata_injection")
    if _PDF_JAVASCRIPT.search(text):
        flags.append("pdf_javascript")
    if _PDF_HIDDEN_TEXT.search(text):
        flags.append("pdf_hidden_text")
    return flags


def detect_image_injection(text: str) -> list[str]:
    """Flag image alt-text or EXIF metadata injection."""
    if _IMAGE_INSTRUCTION.search(text):
        return ["image_metadata_injection"]
    return []


def detect_structured_data_injection(text: str) -> list[str]:
    """Flag injection attempts in JSON, CSV, or XML structured data."""
    flags = []
    if _JSON_INSTRUCTION.search(text):
        flags.append("json_injection")
    if _CSV_INJECTION.search(text):
        flags.append("csv_injection")
    if _XML_INJECTION.search(text):
        flags.append("xml_injection")
    return flags


def detect_media_injection(text: str) -> list[str]:
    """Run all media-specific detectors."""
    flags = []
    flags.extend(detect_video_injection(text))
    flags.extend(detect_pdf_injection(text))
    flags.extend(detect_image_injection(text))
    flags.extend(detect_structured_data_injection(text))
    # Deduplicate
    return list(dict.fromkeys(flags))
