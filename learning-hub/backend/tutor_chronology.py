"""Bind a small order exercise to exact dated snippets in one learner message."""
from __future__ import annotations

from datetime import date
import re

from . import tutor_modes

_ORDER = re.compile(r"\b(?:sort|reorder|arrange|order|organize|organise|orden\w*|sortier\w*|anordn\w*)\b", re.I)
_CHRONOLOGICAL = re.compile(
    r"\b(?:chronolog\w*|cronol[oó]g\w*|by (?:date(?:s)?|when)|date order|"
    r"(?:earliest|oldest) (?:to|before) (?:latest|newest)|(?:latest|newest) (?:to|before) (?:earliest|oldest)|"
    r"(?:earliest|latest|oldest|newest) first|por fecha|nach datum|vom [äa]ltesten)\b", re.I,
)
_LEARNER_ACTIVITY = re.compile(
    r"\b(?:let (?:me|us)|(?:can|could) (?:i|we)|(?:i|we) (?:want|would like) to|(?:i|we) can|"
    r"practice|practise|exercise|interactive|so (?:i|we) can|d[eé]jame|puedo|practi\w*|ejercicio|"
    r"lass mich|kann ich|ich (?:will|möchte)|[uü]bung|interactiv[ao]|interaktiv\w*)\b", re.I,
)
_DECLINES = re.compile(
    r"\b(?:plain[- ]text|text[- ]only|only text|just text|nur (?:text|klartext)|solo texto)\b|"
    r"\b(?:no|without|skip|avoid|omit|not|sin|keine?|ohne)\b[^.!?;\n]{0,24}"
    r"\b(?:cards?|widgets?|controls?|buttons?|interact\w*|karten|botones?)\b", re.I,
)
_ASKS_FOR_ANSWER = re.compile(
    r"\b(?:give|tell|show|provide) (?:me )?(?:the|your) (?:(?:sorted |correct |chronological )?order|answer|solution)\b|"
    r"\b(?:sort|arrange|order) (?:them|the cards|these cards) for me\b|"
    r"\b(?:wait for my|until i (?:send|submit|reply|respond))\b", re.I,
)
_REVERSE = re.compile(
    r"\b(?:reverse chronolog\w*|(?:latest|newest) (?:to|before) (?:earliest|oldest)|(?:latest|newest) first)\b", re.I,
)
_DATE = re.compile(r"(?<![\w/−-])[1-9][0-9]{3}(?:-[0-9]{2}-[0-9]{2})?(?![\w/−-])")
_SLASH_DATE = re.compile(r"\b(?:[0-9]{4}/[0-9]{1,2}|[0-9]{1,2}/[0-9]{1,2}/[0-9]{4})\b")
_NON_GREGORIAN = re.compile(r"\b(?:BCE|BC|v\.\s*Chr|a\.\s*C)\b", re.I)
_COUNT = re.compile(r"\b(one|two|three|four|five|six|[0-9]+)\s+(?:dated )?(?:(?:evidence|event|source) )?cards?\b", re.I)
_COUNTS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}


def select(course_id: str, message: str) -> dict | None:
    if (len(message) > 4_000 or not _ORDER.search(message) or not _CHRONOLOGICAL.search(message)
            or _DECLINES.search(message) or _ASKS_FOR_ANSWER.search(message) or _NON_GREGORIAN.search(message)
            or _SLASH_DATE.search(message)
            or tutor_modes.uses_only_supplied_source(message)
            or tutor_modes.withholds_teaching_reference(message, course_id=course_id)):
        return None
    # A fenced quote can contain unrelated dates and requests. Use a plain list or contiguous snippets.
    if "```" in message or "~~~" in message:
        return None
    # Keep delimiters and learner wording, including what a source claims.
    fragments = re.split(r"\r?\n+|(?<=[.!?;])\s+", message.strip())
    cards, positions, request = [], [], []
    for position, fragment in enumerate(fragments):
        dates = _DATE.findall(fragment)
        if not dates:
            request.append(fragment)
            continue
        if len(dates) != 1 or len(fragment) > 320 or (_ORDER.search(fragment) and _CHRONOLOGICAL.search(fragment)):
            return None
        value = dates[0]
        if len(value) == 10:
            try:
                date.fromisoformat(value)
            except ValueError:
                return None
        cards.append({"date": value, "text": fragment.strip()})
        positions.append(position)
    directions = " ".join(request)
    if (not _ORDER.search(directions) or not _CHRONOLOGICAL.search(directions) or not _LEARNER_ACTIVITY.search(directions)
            or not 2 <= len(cards) <= 5 or positions[-1] - positions[0] + 1 != len(cards)):
        return None
    if count := _COUNT.search(directions):
        value = count[1].lower()
        if (_COUNTS[value] if value in _COUNTS else int(value)) != len(cards):
            return None
    values = [card["date"] for card in cards]
    if len(set(values)) != len(cards) or len({len(value) for value in values}) != 1:
        return None
    return {"direction": "latest" if _REVERSE.search(directions) else "earliest", "cards": cards}


GUIDANCE = (
    " The app will show an interactive ordering exercise containing the learner's exact dated cards. "
    "Point to the Move up, Move down and Check order buttons. The cards use buttons, so do not describe dragging. "
    "Leave the order and its result to the exercise. The reply is available as Tutor notes after the exercise. "
    "If they ask what else to check, ask what independent record could help without giving a conclusion. "
    "A correct chronology does not establish which source is reliable or earn a grade. Leave card markup to the app."
)
