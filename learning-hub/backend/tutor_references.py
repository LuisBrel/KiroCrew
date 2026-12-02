"""Select authored source notes for a verified lesson and teaching turn."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from . import tutor_modes

_PATH = Path(__file__).resolve().parents[1] / "setup" / "tutor-references.json"
_WORDS = re.compile(r"[^\W_]+")
_ASKS_TO_TEACH = re.compile(
    r"\b(?:explain|explanation|teach|help me|understand|coach me|guide me|walk me through|"
    r"guided practice|step by step|feedback|erklär\w*|hilf mir|schritt für schritt|"
    r"explica\w*|ayúdame|paso a paso)\b",
    re.I,
)
_ASKS_FOR_EXERCISE = re.compile(
    r"\b(?:give|set|pose|prepare|write|gib|stell|dame|ponme)\b[^.!?\n]{0,120}"
    r"\b(?:task|exercise|problem|drill|aufgabe|übung|ejercicio)\b",
    re.I,
)
_TEACHING = frozenset({"beginner", "debate", "in_chat", "lookup", "planning", "practice", "stalled", "teaching"})
_VOTE_REFERENCE = "german-vote-causative"
_REWRITE = re.compile(r"\b(?:schreib\w*|formulier\w*|paraphrasier\w*|rewrite|rephrase)\b", re.I)
_VERBAL_STYLE = re.compile(r"\b(?:verbalstil|verbal style)\b", re.I)
_REWRITE_CONSTRAINT = re.compile(
    r"\b(?:ohne|without|avoid|vermeide|nicht|don['’]t|do not|als frage|as a question)\b", re.I,
)
_QUOTED_CLAUSE = re.compile(r'„([^“\n]{1,150})“|«([^»\n]{1,150})»|»([^«\n]{1,150})«|"([^"\n]{1,150})"')
_NOUN = r"[A-ZÄÖÜ][A-Za-zÄÖÜäöüß-]{1,35}"
_MODIFIERS = r"(?:[a-zäöüß-]{1,24}(?:e|en|er|es) ){0,2}"
_PUT_TO_A_VOTE = re.compile(
    rf"(?P<subject>(?:Der|Die|Das|Ein|Eine) {_MODIFIERS}{_NOUN}) "
    rf"(?P<verb>bringt|bringen) (?P<matter>(?:den|die|das|einen|eine|ein) {_MODIFIERS}{_NOUN}) "
    r"zur Abstimmung\.?"
)


def _phrase(value):
    return " " + " ".join(_WORDS.findall(value.casefold())) + " "


def _mentions(terms, wording):
    return isinstance(terms, list) and any(
        isinstance(term, str) and (phrase := _phrase(term)).strip() and phrase in wording for term in terms
    )


def _matches(row, wording):
    if _mentions(row.get("terms"), wording):
        return True
    # Each group describes a concept through co-occurring signals. One synonym
    # from each part of a group suffices, even if the learner uses a paraphrase.
    groups = row.get("signal_groups")
    return isinstance(groups, list) and any(
        isinstance(group, list) and group and all(_mentions(terms, wording) for terms in group)
        for group in groups
    )


def _validated_note(row):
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
    check = row.get("check")
    if isinstance(check, str) and 0 < len(check.strip()) <= 400:
        note["check"] = check
    return note


def _vote_rewrite_check(message):
    # Bind only simple quoted active clauses with explicit noun phrases. The source
    # object and the topic after über are both accusative in this construction.
    request = _QUOTED_CLAUSE.sub(" ", message)
    if not _REWRITE.search(request) or not _VERBAL_STYLE.search(request) or _REWRITE_CONSTRAINT.search(request):
        return ""
    clauses = [next(group for group in quote.groups() if group is not None)
               for quote in _QUOTED_CLAUSE.finditer(message)]
    matches = [match for clause in clauses if (match := _PUT_TO_A_VOTE.fullmatch(clause.strip()))]
    if len(matches) != 1:
        return ""
    subject, verb, matter = matches[0].groups()
    causative = {"bringt": "lässt", "bringen": "lassen"}[verb]
    return (f"Beginne die verlangte Umformulierung mit dem bedeutungsgleichen Satz „{subject} {causative} über "
            f"{matter} abstimmen.“ Gib ihn als die Umformulierung. Erfinde keine Abstimmenden und kein Ergebnis.")


@lru_cache(maxsize=2)
def _catalog(path, stamp):
    del stamp
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def select(course, unit, section, message, intent):
    """Return bounded notes for this exact lesson and an explicitly named concept."""
    if intent not in _TEACHING or tutor_modes.withholds_teaching_reference(message, course_id=course):
        return []
    if (intent in {"in_chat", "practice"} or _ASKS_FOR_EXERCISE.search(message)) and not _ASKS_TO_TEACH.search(message):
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
        if not _matches(row, wording):
            continue
        if note := _validated_note(row):
            if note["id"] == _VOTE_REFERENCE and (check := _vote_rewrite_check(message)):
                note["check"] = f"{check} {note.get('check', '')}".strip()
            result.append(note)
        if len(result) == 2:
            break
    return result
