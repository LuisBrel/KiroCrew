"""Bind comparison practice to one literal list and seed for subtraction folds."""

import re

from . import tutor_modes


_INTEGER = r'[+−-]?[0-9]{1,2}'
_LIST = re.compile(rf'\[[ \t]*{_INTEGER}(?:[ \t]*,[ \t]*{_INTEGER}){{0,7}}[ \t]*,?[ \t]*\]')
_START = re.compile(r'\b(?:start(?:ing)?(?: value| accumulator)?|initial(?: value| accumulator)?)\b'
                    rf'(?:[ \t]+(?:at|with|of|is|from))?[ \t]*(?:[:=][ \t]*)?`?({_INTEGER})`?'
                    r'(?=[ \t]*(?:[.!?;,](?![0-9])|(?:and|then)\b|$))', re.I)
_PAIR = re.compile(r'\b(?:left\s+(?:and|versus|vs\.?)\s+right|right\s+(?:and|versus|vs\.?)\s+left)[- ]folds?\b', re.I)
_LEFT = re.compile(r'\bleft[- ]folds?\b', re.I)
_RIGHT = re.compile(r'\bright[- ]folds?\b', re.I)
_STEPS = re.compile(r'\bstep(?:per|s)?\b', re.I)
_REVEAL = re.compile(r'\breveal\b', re.I)
_SUBTRACT = re.compile(r'\bsubtract(?:ion|ing)?\b', re.I)
_OTHER_OPERATOR = re.compile(r'\b(?:addition|multiplication|division)\b', re.I)
_DECLINE = re.compile(r'\b(?:plain[- ]text|text[- ]only|only (?:plain )?text)\b|'
                      r'\b(?:skip|omit|avoid|no|do not|don[’\']t)\b[^.!?;\n]{0,20}'
                      r'\b(?:subtraction|stepper|widget|panel)\b', re.I)


def _integer(text):
    return int(text.strip().replace('−', '-'))


def select(course, message, requested_mode, approach):
    if (course != 'oop-functional-python' or requested_mode not in ('default', 'auto')
            or approach not in ('default', 'guided') or len(message) > 1600 or '```' in message or '~~~' in message
            or not (_PAIR.search(message) or (_LEFT.search(message) and _RIGHT.search(message)))
            or not _STEPS.search(message) or not _REVEAL.search(message) or not _SUBTRACT.search(message)
            or _OTHER_OPERATOR.search(message) or _DECLINE.search(message)
            or tutor_modes.uses_only_supplied_source(message) or tutor_modes.unassisted_practice(message, course_id=course)
            or message.count('[') != 1 or message.count(']') != 1):
        return None
    values = _LIST.search(message)
    seeds = _START.findall(message)
    if not values or len(seeds) != 1:
        return None
    return {'values': [_integer(token) for token in re.findall(_INTEGER, values[0])], 'start': _integer(seeds[0])}


GUIDANCE = (
    ' The app adds an exact subtraction Fold stepper for these inputs. Point to Step, then ask the learner to '
    'predict each total before using the two separate Reveal buttons. Explain the left and right operand orders '
    'without listing the arithmetic trace, supplying either total or generating another card or HTML fallback.'
)
