"""Bind only a click-first, single-question ticket-counter exercise."""

import re

from . import tutor_modes


_SCENE = re.compile(r'\b(?:fahrkarten|ticket)[- ]?schalter\b', re.I)
_SINGLE = r'(?:„einfach“|«einfach»|“einfach”|"einfach")'
_RETURN = r'(?:„hin und zurück“|«hin und zurück»|“hin und zurück”|"hin und zurück")'
_FARES = re.compile(rf'\bschaltfl[aä]chen?[, :]+(?:{_SINGLE} (?:und|oder) {_RETURN}|{_RETURN} (?:und|oder) {_SINGLE})', re.I)
_AFTER = r'(?:danach|anschlie(?:ß|ss)end|nach (?:der|meiner) wahl|nach (?:dem|einem) klick)'
_ASK = re.compile(rf'\b{_AFTER}\b[^.!?\n]{{0,28}}?\b(?:(?:genau|nur) )?eine (?:kurze |einzige )?frage\b'
                  r'[^.!?\n]{0,42}?\bnach (?:meinem|dem|unserem) ziel\b(?=[ \t]*(?:[.!?\n]|$))', re.I)
_LEARNER = re.compile(r'\b(?:schreib(?:e)? (?:die antwort des lernenden|meine antwort) nicht vor|'
                      r'lass mich selbst antworten|keine beispielantwort)\b', re.I)
_DECLINE = re.compile(
    r'\b(?:plain[- ]text|text[- ]only|nur (?:als )?(?:klartext|text)|nur im chat|manuell|'
    r'(?:ohne|keine?) (?:schaltfl[aä]chen|buttons|widgets?|artefakte?)|'
    r'(?:no|without) (?:an? )?(?:widgets?|artifacts?|buttons?)|'
    r'nur (?:den |als )?(?:html[ -]?|quell)code|'
    r'ich m[oö]chte kein (?:interaktives fenster|panel)|'
    r'[uü]bersetz\w*|erkl[aä]r\w*|korrigier\w*|zus[aä]tzlich|auf (?:englisch|spanisch))\b|'
    r'(?:^|[.!?;]\s*)kein (?:interaktives fenster|panel)\b', re.I,
)


def select(course, message, requested_mode, approach):
    if (course != 'german' or requested_mode not in ('default', 'auto')
            or approach not in ('default', 'guided') or len(message) > 1600 or '```' in message or '~~~' in message
            or _DECLINE.search(message) or not tutor_modes.german_ticket_request(message)
            or tutor_modes.uses_only_supplied_source(message) or tutor_modes.unassisted_practice(message, course_id=course)):
        return None
    pattern_matches = [list(pattern.finditer(message)) for pattern in (_SCENE, _FARES, _ASK, _LEARNER)]
    if any(len(matches) != 1 for matches in pattern_matches):
        return None
    scene, fares, ask, learner = (matches[0] for matches in pattern_matches)
    if not scene.start() < fares.start() < ask.start() < learner.start():
        return None
    return {'scene': scene[0], 'fares': fares[0], 'ask': ask[0], 'learner': learner[0]}


GUIDANCE = (
    ' The app provides the exact two fare choices and asks one German destination question only after a click. '
    'Keep the question out of your reply. Omit translations, sample answers, further questions, '
    'interactive markup and HTML fallback. The learner supplies the destination.'
)
