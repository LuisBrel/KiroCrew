"""Bind a plain-language introduction to one positive reciprocal sequence."""

import re

from . import tutor_modes


_EXPRESSION = re.compile(r'\b(?:with|for|explain|sequence)\s+\$?([1-9][0-9]?)\s*/\s*n\$?(?=[\s,.?!]|$)', re.I)
_INPUTS = re.compile(r'\bn\s*(?:is|=|takes (?:the )?values)\s+([1-9][0-9]{0,2}(?:,\s*[1-9][0-9]{0,2}){0,4}'
                     r'\s*,?\s+and\s+[1-9][0-9]{0,2})(?!\.\d|\w|\s*(?:,|and\b|or\b)\s*[0-9])', re.I)
_INTRO = re.compile(r'\blimits?\b|\bclose (?:to|enough to) (?:zero|0)\b', re.I)
_PLAIN = re.compile(r'\b(?:without (?:greek letters|a?\s*formal proof)|in plain (?:words|language)|no (?:greek letters|formal proof)|intuitively)\b', re.I)
_EXTRA = re.compile(r'\b(?:slider|threshold|cutoff|tolerance|interactive|worksheet|predict|prove|derive|compare|'
                    r'only text|plain[- ]text|without (?:a )?(?:table|diagram)|no (?:table|diagram))\b', re.I)


def select(course, message, mode, approach, depth):
    if (course != 'math-analysis' or depth != 'foundations' or mode not in ('default', 'auto')
            or approach not in ('default', 'guided', 'coach') or len(message) > 560
            or '```' in message or '~~~' in message or _EXTRA.search(message)
            or not _INTRO.search(message) or not _PLAIN.search(message)
            or tutor_modes.uses_only_supplied_source(message)
            or tutor_modes.withholds_teaching_reference(message, course_id=course)):
        return None
    streams = list(_EXPRESSION.finditer(message)), list(_INPUTS.finditer(message))
    if any(len(matches) != 1 for matches in streams):
        return None
    expression, inputs = (rows[0] for rows in streams)
    terms = [int(value) for value in re.findall(r'\d+', inputs[1])]
    if terms != sorted(set(terms)) or expression.start() >= inputs.start():
        return None
    return {'expression': expression[0], 'inputs': inputs[0]}


GUIDANCE = (
    ' The app provides the exact requested input values, a fraction table and the plain-language limit intuition. '
    'Keep your reply short and limited to that same example. Leave formal proof, cutoff, tolerance and symbolic limit '
    'notation for a later request. The learner will see the native table.'
)
