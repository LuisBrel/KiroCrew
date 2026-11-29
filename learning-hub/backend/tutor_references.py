"""Select authored source notes for a verified lesson and teaching turn."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

_PATH = Path(__file__).resolve().parents[1] / "setup" / "tutor-references.json"
_WORDS = re.compile(r"[^\W_]+")
_INDEPENDENT = re.compile(
    r"\b(?:independent(?:ly)?|unaided|on my own|selbstständig|alleine|por mi cuenta)\b|"
    r"\b(?:no|without|withhold|hide|hold back|do not|don['’]t)\b(?:\W+\w+){0,5}?\W+"
    r"(?:hints?|answers?|solutions?|help|spoilers?)\b|"
    r"\b(?:ohne|keine?\w*) (?:hilfe|hinweise?|lösungen?|antworten?)\b|"
    r"\b(?:sin|no me (?:des|digas)) (?:ayuda|pistas?|soluci[oó]n(?:es)?|respuestas?)\b",
    re.I,
)
_ASKS_TO_TEACH = re.compile(r"\b(?:explain|explanation|teach|help me|understand|erklär\w*|hilf mir|explica\w*|ayúdame)\b", re.I)
_ASKS_FOR_EXERCISE = re.compile(
    r"\b(?:give|set|pose|prepare|write|gib|stell|dame|ponme)\b[^.!?\n]{0,120}"
    r"\b(?:task|exercise|problem|drill|aufgabe|übung|ejercicio)\b",
    re.I,
)
_TEACHING = frozenset({"beginner", "debate", "in_chat", "lookup", "stalled", "teaching"})


def _phrase(value):
    return " " + " ".join(_WORDS.findall(value.casefold())) + " "


def _public_note(row):
    if not isinstance(row, dict):
        return None
    note = {key: row.get(key) for key in ("id", "title", "text", "url")}
    if any(not isinstance(value, str) or not value.strip() for value in note.values()):
        return None
    try:
        url = urlsplit(note["url"])
    except ValueError:
        return None
    if (not re.fullmatch(r"[a-z0-9-]{1,64}", note["id"]) or len(note["title"]) > 90 or len(note["text"]) > 480
            or len(note["url"]) > 300 or url.scheme != "https" or not url.hostname
            or url.username is not None or url.password is not None):
        return None
    return note


@lru_cache(maxsize=2)
def _catalog(path, stamp):
    del stamp
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def select(course, unit, section, message, intent):
    """Return bounded notes for this exact lesson and an explicitly named concept."""
    if intent not in _TEACHING or _INDEPENDENT.search(message):
        return []
    if (intent == "in_chat" or _ASKS_FOR_EXERCISE.search(message)) and not _ASKS_TO_TEACH.search(message):
        return []
    try:
        stamp = _PATH.stat()
        if stamp.st_size > 128 * 1024:
            return []
        rows = _catalog(_PATH, (stamp.st_mtime_ns, stamp.st_size)).get(course, [])
    except (OSError, ValueError):
        return []
    wording = _phrase(message)
    result = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or (row.get("unit"), row.get("section")) != (unit, section):
            continue
        terms = row.get("terms")
        if not isinstance(terms, list) or not any(
            isinstance(term, str) and (phrase := _phrase(term)).strip() and phrase in wording for term in terms
        ):
            continue
        if note := _public_note(row):
            result.append(note)
        if len(result) == 2:
            break
    return result
