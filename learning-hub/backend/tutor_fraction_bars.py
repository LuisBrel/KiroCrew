"""Bind a small, explicit request to compare two proper fractions on equal wholes."""

import re
from math import lcm

from . import tutor_modes


_REQUEST = re.compile(
    r'\b(?:show|draw|make|display|use)\b[^.!?;\n]{0,80}?\b'
    r'(?:fraction|same[- ]siz(?:e|ed)|same[- ]length|equal[- ]siz(?:e|ed)|equal[- ]length) bars?\b',
    re.I,
)
_FRACTION = r'([0-9]{1,2})[ \t]*/[ \t]*([0-9]{1,2})'
_SUM = re.compile(rf'(?<![\w/.-]){_FRACTION}[ \t]*\+[ \t]*{_FRACTION}(?![\w/]|\.\d)')
_ANY_FRACTION = re.compile(r'[0-9]+[ \t]*/[ \t]*[0-9]+')
_DECLINE = re.compile(
    r'\b(?:plain[- ]text|text[- ]only|only (?:as text|in (?:plain )?text|in (?:this )?chat|the code)|manual(?:ly| mode)|'
    r'(?:no|without) (?:any |an? )?(?:widgets?|artifacts?|visuals?|diagrams?|bars?|fraction bars?)|'
    r"(?:don['’]t|do not) (?:show|draw|make|display|use)[^.!?;\n]{0,42}?\bbars?\b|"
    r'html|svg|source code)\b|\x60\x60\x60|~~~', re.I,
)
_COMMON = re.compile(r'\b(?:switch|toggle|repartition|show)\b[^.!?;\n]{0,60}?\b'
                     r'(?:common[- ]denominator|matching[- ]sized pieces|matching partitions)\b', re.I)
_INDEPENDENT = re.compile(r'\b(?:let me try|on my own|no hints?|without (?:any )?hints?|'
                          r'leave (?:the |both |my )?(?:sum|answer|common denominator)|'
                          r"(?:don['’]t|do not) (?:give|show|tell|reveal))\b", re.I)
_SOLVE = re.compile(r'\b(?:solve (?:it|the sum|this)|(?:give|show|tell) (?:me )?(?:the )?'
                    r'(?:sum|final answer)|(?:work out|calculate|evaluate) (?:it|the sum|this))\b', re.I)
_OPERATORS = tuple('+-−×÷*/=^')
_NAMES = dict(zip(('halves', 'thirds', 'quarters', 'fifths', 'sixths', 'sevenths',
                   'eighths', 'ninths', 'tenths', 'elevenths', 'twelfths'), range(2, 13)))
_NAMES['fourths'] = 4
_NAMED = re.compile(r'\bbars? for (' + '|'.join(_NAMES) + r') and (' + '|'.join(_NAMES) + r')\b', re.I)


def select(course, message, requested_mode, approach):
    if (course != 'math-analysis' or requested_mode not in ('default', 'auto')
            or approach not in ('default', 'guided') or len(message) > 900 or _DECLINE.search(message)
            or tutor_modes.uses_only_supplied_source(message)):
        return None
    requests = list(_REQUEST.finditer(message))
    sums = list(_SUM.finditer(message))
    if len(requests) != 1 or len(sums) != 1 or len(_ANY_FRACTION.findall(message)) != 2:
        return None
    request, expression = requests[0], sums[0]
    if (message[:expression.start()].rstrip().endswith(_OPERATORS)
            or message[expression.end():].lstrip().startswith(_OPERATORS)):
        return None
    n1, d1, n2, d2 = map(int, expression.groups())
    if not (0 < n1 < d1 <= 12 and 0 < n2 < d2 <= 12 and d1 != d2):
        return None
    if named := _NAMED.search(message):
        if {_NAMES[name.casefold()] for name in named.groups()} != {d1, d2}:
            return None
    independent = _INDEPENDENT.search(message) or tutor_modes.unassisted_practice(message, course_id=course)
    if _SOLVE.search(message) and not independent:
        return None
    common = bool(_COMMON.search(message)) and not independent and lcm(d1, d2) <= 24
    return {'request': request[0], 'expression': expression[0], 'common': bool(common)}


def guidance(spec):
    display = ('Matching pieces can be shown with the labeled control. ' if spec['common'] else
               'The bars are a picture without buttons or other controls. ')
    return (
        ' The app provides two equally long fraction bars using the learner’s exact fractions. ' + display +
        'In plain language explain the bottom number as the number of equal pieces in one whole. '
        'If useful, direct the learner to compare the size of one piece in the two bars. '
        'Leave the sum, conversions and choice of denominator to the learner. Omit duplicate diagrams, '
        'simulator markup and HTML fallback.'
    )
