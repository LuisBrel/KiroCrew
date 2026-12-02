"""Bind Tutor's shared-cursor stepper to a limited Python list and iterator alias."""
import keyword
import re

from . import tutor_modes


_NAME = r'[A-Za-z_][A-Za-z0-9_]{0,23}'
_ITEM = r'''(?:'[^'\\\x00-\x1f\x7f]{0,48}'|"[^"\\\x00-\x1f\x7f]{0,48}"|-?(?:0|[1-9][0-9]{0,5})|True|False|None)'''
_ITEMS = rf'\[\s*(?:{_ITEM}(?:\s*,\s*{_ITEM}){{0,11}}\s*,?\s*)?\]'
_SEP = r'[ \t]*`?[ \t]*(?:;[ \t\r\n]*|\r?\n[ \t]*)`?[ \t]*'
_BINDING = re.compile(
    rf'(?<![\w.])(?P<sequence>{_NAME})[ \t]*=[ \t]*{_ITEMS}{_SEP}'
    rf'(?P<first>{_NAME})[ \t]*=[ \t]*iter\([ \t]*(?P=sequence)[ \t]*\){_SEP}'
    rf'(?P<second>{_NAME})[ \t]*=[ \t]*(?P=first)(?=[ \t]*(?:`|[.!?](?=\s|$)|\r?\n|$))'
)
_REQUEST = re.compile(r'\b(?:stepper|step[- ]through|interactive|buttons?|controls?)\b', re.I)
_DECLINE = re.compile(
    r'\b(?:plain[- ]text|text[- ]only|only (?:plain )?text|describe how to)\b|'
    r'\b(?:use|using|based on) only (?:the |my )?source (?:excerpt|passage)\b|'
    r'\b(?:skip|omit|avoid|no|do not|don[’\']t)\b[^.!?;\n]{0,30}'
    r'\b(?:stepper|widget|panel|interactive|buttons?|controls?)\b', re.I
)


def select(course, message, requested_mode, approach):
    """Recognize only a current request that supplies the complete three assignments."""
    if (course != 'python' or requested_mode not in ('default', 'auto')
            or approach not in ('default', 'guided') or len(message) > 2200
            or _DECLINE.search(message) or tutor_modes.uses_only_supplied_source(message)
            or tutor_modes.unassisted_practice(message, course_id=course)):
        return None
    matches = list(_BINDING.finditer(message))
    if len(matches) != 1:
        return None
    match = matches[0]
    names = match.group('sequence', 'first', 'second')
    if (len(match[0]) > 1000 or len(set(names)) != 3 or {'iter', 'next', '__debug__'}.intersection(names)
            or any(map(keyword.iskeyword, names))):
        return None
    before, after = message[:match.start()], message[match.end():]
    # In a code fence, only the complete initializer can describe the initial cursor.
    if before.count('```') % 2:
        header = before.rsplit('```', maxsplit=1)[-1].strip()
        suffix, closing, _ = after.partition('```')
        if header not in ('', 'py', 'python') or not closing or suffix.strip():
            return None
    # A second assignment or next call on its own line changes the cursor model.
    assigned = '|'.join((*names, 'iter', 'next'))
    other = re.compile(rf'\b(?:{assigned})[ \t]*=(?!=)')
    calls = re.compile(rf'(?m)^[ \t]*(?:next\([ \t]*(?:{"|".join(names[1:])})\b|{names[0]}\.\w+\()')
    if other.search(before) or other.search(after) or calls.search(before) or calls.search(after):
        return None
    if not (request := _REQUEST.search(before) or _REQUEST.search(after)):
        return None
    return {'binding': match[0], 'request': request[0]}


GUIDANCE = (
    ' The app adds a shared list-iterator stepper with one Next button per alias and a Reset button. '
    'Point to those controls and the shared cursor. The trace starts empty, so leave the individual '
    'results and the point at which the iterator is exhausted for the learner to discover. Do not '
    'generate a competing widget, static trace, or HTML fallback for this bound request.'
)
