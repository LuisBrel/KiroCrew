"""Bind an explicit cubic extrema practice to its exact learner-supplied intervals."""
from fractions import Fraction
from math import isqrt
import re

from . import tutor_modes


_MAG = r'(?:[0-9]{1,2}[ \t]*\*?[ \t]*)'
_CUBIC = (rf'([+−-]?[ \t]*{_MAG}?)x(?:\^3|³)'
          rf'(?:([ \t]*[+−-][ \t]*{_MAG}?)x(?:\^2|²))?'
          rf'(?:([ \t]*[+−-][ \t]*{_MAG}?)x)?([ \t]*[+−-][ \t]*[0-9]{{1,2}})?')
_HEAD = r'\bf[ \t]*\([ \t]*x[ \t]*\)[ \t]*=[ \t]*'
_FUNCTION = re.compile(rf'{_HEAD}{_CUBIC}(?=[ \t]*(?:[.!?,;`$](?![0-9])|on\b|over\b|$))', re.I)
_NUMBER = r'[+−-]?(?:[0-9]{1,2}\.[0-9]{1,3}|[0-9]{1,3}(?:[ \t]*/[ \t]*[1-9][0-9]?)?)'
_INTERVAL = rf'([\[(])[ \t]*({_NUMBER})[ \t]*,[ \t]*({_NUMBER})[ \t]*([\])])'
_DOMAINS = re.compile(rf'\b(?:toggle|switch|alternate)\b[^.!?;\n]{{0,42}}?\bbetween[ \t]+{_INTERVAL}[ \t]+and[ \t]+{_INTERVAL}', re.I)
_CONCEPT = re.compile(r'\b(?:extrema|maximum|minimum)\b', re.I)
_REVEAL = re.compile(r'\breveal\b', re.I)
_DECLINE = re.compile(r'\b(?:plain[- ]text|text[- ]only|only (?:plain )?text)\b|'
                      r'\b(?:skip|omit|avoid|no|do not|don[’\']t)\b[^.!?;\n]{0,20}'
                      r'\b(?:plot|graph|switch|toggle|widget)\b', re.I)


def _compact(text):
    return re.sub(r'[ \t*]', '', text.replace('−', '-'))


def _coefficient(text):
    if text is None:
        return 0
    return int({'': '1', '+': '1', '-': '-1'}.get(token := _compact(text), token))


def select(course, message, requested_mode, approach):
    if (course != 'math-analysis' or requested_mode not in ('default', 'auto')
            or approach not in ('default', 'guided') or len(message) > 1600 or '```' in message or '~~~' in message
            or not _CONCEPT.search(message) or not (reveal := _REVEAL.search(message)) or _DECLINE.search(message)
            or tutor_modes.uses_only_supplied_source(message) or tutor_modes.unassisted_practice(message, course_id=course)):
        return None
    formulas = list(_FUNCTION.finditer(message))
    domains = list(_DOMAINS.finditer(message))
    if (len(formulas) != 1 or len(domains) != 1 or len(re.findall(_HEAD, message, re.I)) != 1
            or len(re.findall(_INTERVAL, message)) != 2):
        return None
    a, b, c, d = map(_coefficient, formulas[0].groups())
    if not a or max(map(abs, (a, b, c, d))) > 24:
        return None
    discriminant = b * b - 3 * a * c
    if discriminant >= 0 and isqrt(discriminant)**2 != discriminant:
        return None
    left1, a1, b1, right1, left2, a2, b2, right2 = domains[0].groups()
    start, end, other_start, other_end = (Fraction(_compact(n)) for n in (a1, b1, a2, b2))
    if ((start, end) != (other_start, other_end) or (left1, right1) == (left2, right2)
            or not -12 <= start < end <= 12):
        return None
    return {'formula': formulas[0][0], 'domains': domains[0][0], 'reveal': reveal[0]}


GUIDANCE = (
    ' The app adds the exact cubic candidate plot and both requested interval settings. '
    'Point to the endpoint markers and the Reveal button. Keep the final maximum, minimum, '
    'supremum and infimum out of the reply until the learner has made their own prediction. '
    'Do not generate a competing chart or a fallback HTML block for this bound request.'
)
