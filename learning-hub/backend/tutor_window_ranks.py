"""Bind one literal leaderboard and an optional next-turn insertion."""

import json
import re

from . import tutor_modes


_NAME = r"[A-Z][A-Za-z]{0,23}"
_SCORE = r"-?[0-9]{1,4}"
_PLAYER = re.compile(rf"({_NAME})[ \t]+({_SCORE})")
_ROWS = re.compile(r"\brows\s+(?:are\s+|:\s*)([^.!?\n]{1,500}?),\s*all in one (?:division|partition)(?=[.!?]|$)", re.I)
_CUTOFF = re.compile(r"\b(?:at most|cutoff of)\s+([1-9][0-9]?)(?!\w|\.\d|\s*\+)", re.I)
_EDIT = re.compile(rf"^(?:Now\s+)?(?:insert|add)\s+({_NAME})\s+at\s+({_SCORE})(?=\s+and\b|[,.!?])", re.I)
_CONTINUE = re.compile(r"\bkeep (?:the )?same cutoff\b", re.I)
_NATIVE = re.compile(r"\b(?:switch|toggle)\b", re.I)
_TIE_ORDER = re.compile(r"\b(?:alphabetical\w*|by name)\b", re.I)
_DECLINE = re.compile(r"\b(?:plain[- ]text|text[- ]only|without (?:a )?(?:panel|widget|control))\b", re.I)


def _literal_board(text):
    if not isinstance(text, str) or len(text) > 1600 or _DECLINE.search(text) or '```' in text or '~~~' in text:
        return None
    if not _NATIVE.search(text) or not _TIE_ORDER.search(text):
        return None
    if not all(re.search(rf"\b{name}\b", text, re.I) for name in ('ROW_NUMBER', 'RANK', 'DENSE_RANK')):
        return None
    matches, limits = list(_ROWS.finditer(text)), list(_CUTOFF.finditer(text))
    if len(matches) != 1 or len(limits) != 1:
        return None
    rows = [_PLAYER.fullmatch(token.strip()) for token in matches[0][1].split(',')]
    if not 2 <= len(rows) <= 16 or not all(rows):
        return None
    players = [(row[1], int(row[2])) for row in rows]
    if len({name.casefold() for name, _score in players}) != len(players):
        return None
    binding = [matches[0][0], limits[0][0]]
    return binding, players, int(limits[0][1])


def ranked(players):
    rows = []
    previous_score, rank, dense = None, 0, 0
    for position, (name, score) in enumerate(sorted(players, key=lambda row: (-row[1], row[0])), 1):
        if score != previous_score:
            previous_score, rank, dense = score, position, dense + 1
        rows.append([name, score, position, rank, dense])
    return rows


def select(course, message, mode, approach, prior_rows=()):
    if (course != 'sql-databases' or mode not in ('default', 'auto') or approach not in ('default', 'guided')
            or len(message) > 1600 or _DECLINE.search(message) or tutor_modes.uses_only_supplied_source(message)
            or tutor_modes.withholds_teaching_reference(message, course_id=course)):
        return None
    if base := _literal_board(message):
        binding, players, cutoff = base
        return {'binding': binding, 'cutoff': cutoff, 'rows': ranked(players)}
    limits = list(_CUTOFF.finditer(message))
    if not (edit := _EDIT.match(message)) or not _CONTINUE.search(message) or len(limits) != 1:
        return None
    previous = next((row.get('content') for row in reversed(prior_rows or ())
                     if isinstance(row, dict) and row.get('role') == 'user'), None)
    if not (base := _literal_board(previous)):
        return None
    binding, players, cutoff = base
    if (int(limits[0][1]) != cutoff or len(players) >= 16
            or any(name.casefold() == edit[1].casefold() for name, _score in players)):
        return None
    players.append((edit[1], int(edit[2])))
    return {'binding': binding, 'cutoff': cutoff, 'rows': ranked(players), 'edit': [edit[0], limits[0][0]]}


def guidance(spec):
    rows, cutoff = spec['rows'], spec['cutoff']
    methods = ('ROW_NUMBER', 'RANK', 'DENSE_RANK')
    kept = {method: [row[0] for row in rows if row[index] <= cutoff] for index, method in enumerate(methods, 2)}
    data = json.dumps({'columns': ['name', 'score', *methods], 'rows': rows, 'cutoff': cutoff, 'kept': kept},
                      separators=(',', ':'))
    return (" The app supplies an exact leaderboard with a ranking method menu and cutoff toggle. These rows use "
            "score descending, then name ascending for display and ROW_NUMBER only. Use score alone for the "
            "other two windows. End any complete result query with an outer ORDER BY score DESC, name ASC, "
            "including after filtering by the cutoff. Preserve all reference values and kept sets in prose. "
            "For everyone tied at the score of the person in the stated position, recommend RANK at or below "
            "the positional cutoff. Leave the activity to the app.\n<computed_ranking>\n" + data + "\n</computed_ranking>\n")
