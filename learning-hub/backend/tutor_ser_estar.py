"""Bind Spanish es/está cards only when each supplied cue has one supported reading."""

import re
import unicodedata

from . import tutor_modes


_FEMININE = r'(?:biblioteca|escuela|estación|casa|farmacia|plaza|oficina|cafetería|iglesia|tienda|universidad|entrada|calle)'
_MASCULINE = r'(?:museo|hospital|edificio|parque|colegio|jardín|centro|puente|hotel|barrio|río)'
_FEMININE_PLACE = re.compile(rf'la {_FEMININE}')
_MASCULINE_PLACE = re.compile(rf'el {_MASCULINE}')
_LOCATION = re.compile(
    rf'(?:(?:al lado|cerca|lejos|enfrente|delante|detrás) (?:de la {_FEMININE}|del {_MASCULINE})|'
    rf'(?:frente|junto) (?:a la {_FEMININE}|al {_MASCULINE})|en (?:la {_FEMININE}|el {_MASCULINE}))'
)
_FEMININE_SIZE = {'grande', 'pequeña', 'amplia', 'estrecha'}
_MASCULINE_SIZE = {'grande', 'pequeño', 'amplio', 'estrecho'}

_QUOTE = re.compile(r'«([^«»\r\n]{1,120})»|“([^“”\r\n]{1,120})”|"([^"\r\n]{1,120})"')
_OPTION = r'(?:«(?:es|está)»|“(?:es|está)”|"(?:es|está)")'
_OPTIONS = re.compile(rf'\bbotones?\s+{_OPTION}\s*(?:y|o|,)\s*{_OPTION}', re.I)
_REQUEST = re.compile(r'\b(?:tarjetas? (?:para completar|con huecos)|completa\w* (?:estas|las) tarjetas?)\b', re.I)
_WHEN = re.compile(r'\b(?:s[oó]lo cuando (?:yo )?(?:elija|seleccione|pulse|haga clic)|'
                   r'(?:al|tras|despu[eé]s de) (?:elegir|seleccionar|pulsar|hacer clic))\b', re.I)
_COUNTS = {'una': 1, 'dos': 2, 'tres': 3, 'cuatro': 4, 'cinco': 5, 'seis': 6}
_COUNT = re.compile(r'\b(una|dos|tres|cuatro|cinco|seis|[0-9]{1,2})\s+tarjetas?\b', re.I)
_DECLINE = re.compile(
    r'\b(?:solo texto|solo (?:en (?:el |este )?chat|c[oó]digo|html)|sin (?:botones|tarjetas|panel)|'
    r'no quiero (?:un panel|botones|tarjetas)|despu[eé]s de (?:enviar|completar) (?:las|todas)|'
    r'(?:cuando|hasta que) (?:yo )?(?:termine|env[ií]e|responda) (?:ambas|todas|en el chat))\b', re.I,
)
_AMBIGUOUS_CONTEXT = re.compile(
    r'\b(?:eventos?|exposici[oó]n|inauguraci[oó]n|concierto|espect[aá]culo|se celebra|tiene lugar|'
    r'hoy|por ahora|en este momento|temporalmente|parece|despu[eé]s de la reforma)\b', re.I,
)


def _fold(text):
    return ' '.join(unicodedata.normalize('NFC', text).casefold().split())


def _quoted(text):
    return [next(value for value in match.groups() if value is not None) for match in _QUOTE.finditer(text)]


def cue(sentence):
    """Classify exact physical-place locations and ordinary size descriptions."""
    parts = _fold(sentence).removesuffix('.').split(' ___ ')
    if len(parts) != 2:
        return None
    subject, predicate = parts
    if _FEMININE_PLACE.fullmatch(subject):
        sizes = _FEMININE_SIZE
    elif _MASCULINE_PLACE.fullmatch(subject):
        sizes = _MASCULINE_SIZE
    else:
        return None
    if _LOCATION.fullmatch(predicate):
        return 'location'
    if predicate in sizes:
        return 'size'
    return None


def select(course, message, requested_mode, approach):
    if (course != 'spanish' or requested_mode not in ('default', 'auto')
            or approach not in ('default', 'guided') or len(message) > 1600 or '```' in message or '~~~' in message
            or _DECLINE.search(message) or _AMBIGUOUS_CONTEXT.search(message)
            or tutor_modes.uses_only_supplied_source(message) or tutor_modes.unassisted_practice(message, course_id=course)
            or not (request := _REQUEST.search(message)) or not (timing := _WHEN.search(message))):
        return None
    options = _OPTIONS.findall(message)
    if len(options) != 1 or {_fold(value) for value in _quoted(options[0])} != {'es', 'está'}:
        return None
    cards = [value for value in _quoted(message) if '___' in value]
    counts = _COUNT.findall(message)
    expected = {_COUNTS.get(count.casefold()) or int(count) for count in counts}
    if (not 2 <= len(cards) <= 4 or len({_fold(card) for card in cards}) != len(cards)
            or message.count('___') != len(cards) or any(count != len(cards) for count in expected)
            or any(cue(card) is None for card in cards)):
        return None
    return {'cards': cards, 'request': request[0], 'options': options[0], 'timing': timing[0]}


GUIDANCE = (
    ' The app provides the exact Spanish es/está cards and checks each choice when clicked. '
    'Reply with one short Spanish invitation to use the buttons. Keep the completed sentences, '
    'keys and explanations out of your reply. Omit additional activities, simulator markup and HTML fallback.'
)
