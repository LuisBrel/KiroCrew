"""Plain-text normalisation for untrusted feed fields.

Feeds routinely embed styling markup in their titles and summaries -- e.g. a
Google/Reuters description arrives as <span style="font-weight:400">...</span>.
Carried through, that markup reaches the artifact either escaped (shown to the
reader as literal tags) or, worse, as live HTML. Everything user-visible goes
through strip_html() so the reader sees prose, never markup.

This is presentation hygiene, not a trust boundary: content is still untrusted
data and still goes through the quarantine pipeline.
"""

from __future__ import annotations

import html as _html
import re

_TAG_RE = re.compile(r"<[^>]+>")
_BLOCK_RE = re.compile(r"<(script|style)\b.*?</\1>", re.DOTALL | re.IGNORECASE)
_WS_RE = re.compile(r"\s+")


def strip_html(value: object) -> str:
    """Return readable plain text from a field that may carry HTML."""
    text = str(value or "")
    if not text:
        return ""
    text = _BLOCK_RE.sub(" ", text)
    text = _TAG_RE.sub(" ", text)
    text = _html.unescape(text)
    return _WS_RE.sub(" ", text).strip()
