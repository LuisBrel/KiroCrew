"""Bind Tutor's closure stepper to a literal loop and one supported lambda."""
import keyword
import re

from . import tutor_modes
from .tutor_iterator import _ITEM, _NAME


_SEQUENCE = rf'(?:\(\s*{_ITEM}(?:\s*,\s*{_ITEM}){{0,7}}\s*,?\s*\)|\[\s*{_ITEM}(?:\s*,\s*{_ITEM}){{0,7}}\s*,?\s*\])'
_HEAD = rf'\bdef (?P<function>{_NAME})\([ \t]*\):'
_INIT = rf'(?P<output>{_NAME})[ \t]*=[ \t]*\[[ \t]*\]'
_LOOP = rf'for (?P<variable>{_NAME}) in[ \t]+(?P<sequence>{_SEQUENCE}):'
_LAMBDA = r'lambda(?:(?P<capture>[ \t]+(?P=variable)[ \t]*=[ \t]*(?P=variable)))?[ \t]*:[ \t]*(?P=variable)'
_APPEND = rf'(?P=output)\.append\([ \t]*{_LAMBDA}[ \t]*\)'
_RETURN = r'return (?P=output)'
_PROSE = re.compile(rf'{_HEAD} followed by indented {_INIT};[ \t]*{_LOOP}[ \t]*{_APPEND};[ \t]*{_RETURN}(?=[.`\n]|$)')
_CODE = re.compile(rf'{_HEAD}\r?\n(?P<indent> {{2,8}}){_INIT}\r?\n(?P=indent){_LOOP}'
                   rf'\r?\n(?P=indent)(?P=indent){_APPEND}\r?\n(?P=indent){_RETURN}')
_REQUEST = re.compile(r'\b(?:stepper|step[- ]through|interactive)\b', re.I)
_DELTA = re.compile(rf'\b(?:change|replace)\s+(?:(?:just|only)\s+)?(?:the\s+)?lambda\s+(?:to|with)\s+`?'
                    rf'(lambda(?:[ \t]+{_NAME}[ \t]*=[ \t]*{_NAME})?[ \t]*:[ \t]*{_NAME})(?=`|[.!?\n]|$)', re.I)
_DECLINE = re.compile(r'\b(?:text[- ]only|plain[- ]text|only text|describe how to)\b|'
                      r'\b(?:no|omit|skip|avoid|do not|don[’\']t)\b[^.!?;\n]{0,20}\b(?:stepper|widget|controls?|panel)\b', re.I)


def _base(message):
    embedded = re.findall(r'```(?:python|py)?[ \t]*\r?\n(.*?)\r?\n```', message, re.S)
    code = _CODE.fullmatch(embedded[0]) if len(embedded) == 1 else None
    prose = list(_PROSE.finditer(message))
    if code and prose or len(prose) > 1:
        return None
    match = code or next(iter(prose), None)
    if not match or len(match[0]) > 650 or message.count(match[0]) != 1:
        return None
    sequence = match['sequence']
    if sequence.startswith('(') and not re.fullmatch(rf'\(\s*{_ITEM}\s*,.*\)', sequence, re.S):
        return None
    names = match.group('function', 'output', 'variable')
    if len(set(names)) != 3 or '__debug__' in names or any(map(keyword.iskeyword, names)):
        return None
    request = _REQUEST.search(message.replace(match[0], '', 1))
    return (match, request[0]) if request else None


def _last_user(rows):
    return next((row.get('content') for row in reversed(rows or ())
                 if isinstance(row, dict) and row.get('role') == 'user'), None)


def _allowed(course, message):
    return (isinstance(message, str) and len(message) <= 2200 and not _DECLINE.search(message)
            and not tutor_modes.uses_only_supplied_source(message)
            and not tutor_modes.unassisted_practice(message, course_id=course))


def select(course, message, requested_mode, approach, prior_rows=()):
    if (course != 'python' or requested_mode not in ('default', 'auto')
            or approach not in ('default', 'guided') or not _allowed(course, message)):
        return None
    if base := _base(message):
        match, request = base
        return {'binding': match[0], 'request': request}
    deltas = list(_DELTA.finditer(message))
    if len(deltas) != 1 or not re.search(r'\b(?:call all|stepper|trace)\b', message, re.I):
        return None
    delta = deltas[0]
    previous = _last_user(prior_rows)
    if not _allowed(course, previous) or not (base := _base(previous)):
        return None
    match, request = base
    replacement = re.sub(r'\s+', '', delta[1])
    variable = match['variable']
    expected = f'lambda:{variable}' if match['capture'] else f'lambda{variable}={variable}:{variable}'
    if replacement != expected:
        return None
    return {'binding': match[0], 'request': request, 'replacement': delta[0]}


GUIDANCE = (
    ' The app adds a closure stepper for this exact example. Each Step shows the current loop value '
    'and the number of functions created. Call all is enabled after the final creation step and then '
    'shows the results. Point to these working controls and explain the applicable binding rule '
    'without listing the final results in the reply. Do not generate a competing widget or HTML fallback.'
)
