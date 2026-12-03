"""Recognize worked partial sums of the reciprocal telescoping example."""

import re

from . import tutor_modes

_SERIES = re.compile(
    r"[Σ∑]\s*1\s*/\s*\[\s*n\s*\(\s*n\s*\+\s*1\s*\)\s*\]"
    r"\s+for\s+n\s*(?:≥|>=)\s*1(?=\s*[.!?,]|$)", re.I,
)
_REQUEST = re.compile(
    r"\b(?:compare|derive|explain|show|plot|chart)\b[^.!?\n]{0,100}\bpartial sums?\b", re.I,
)
_TEXT_ONLY = re.compile(
    r"\b(?:text only|plain[- ]text|only (?:text|the (?:formula|answer|proof))|"
    r"only use the material in my message|(?:no|without|skip) (?:any )?(?:visual|graph|plot|chart|diagram)s?)\b", re.I,
)

GUIDANCE = (
    " The app plots the supplied series' partial sums and displays exact fractions and marked approximations. "
    "Derive Sₙ = 1 − 1/(n+1) = n/(n+1) from cancellation and distinguish the terms from the sums. "
    "Explain why the terms tending to zero does not establish convergence. The limit is 1, but every finite "
    "partial sum is strictly below 1. Refer to the native chart if useful and do not duplicate it with a widget."
)


def select(course, message, mode, approach):
    if (course != "math-analysis" or mode not in {"auto", "default"}
            or approach not in {"default", "guided", "coach"} or len(message) > 750
            or "```" in message or "~~~" in message or _TEXT_ONLY.search(message)
            or tutor_modes.uses_only_supplied_source(message)
            or tutor_modes.withholds_teaching_reference(message, course_id=course)
            or not _REQUEST.search(message)):
        return None
    patterns = list(_SERIES.finditer(message))
    if len(patterns) == 1 and sum(message.count(symbol) for symbol in "Σ∑") == 1:
        return patterns[0].group()
    return None
