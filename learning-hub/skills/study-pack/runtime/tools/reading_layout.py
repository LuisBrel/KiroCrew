"""Source-preserving reading structure; no model, network, or learner-state writes.

Keep presentation separate from teaching claims. The source fields and the
indices in reading_views remain authoritative; finer paragraph boundaries are a
rendering projection, not a new content edition or an evidence review.
"""
from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from typing import Iterable

PROTECTED = re.compile(
    r'(\*\*[^*]+\*\*|```[\s\S]*?```|~~~[\s\S]*?~~~|`[^`\n]*`|'
    r'\$\$[\s\S]*?\$\$|\$(?:\\.|[^$\n])+\$|'
    r'\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\])'
)
ABBREVIATIONS = re.compile(
    r'(?:\b(?:e\.g|i\.e|etc|Dr|Mr|Mrs|Ms|Prof|Fig|Figs|Eq|Eqs|vs|'
    r'z\.B|bzw|ca)\.|\b[A-Z]\.)$', re.I
)
_SENTENCE_BREAK = re.compile(r'[.!?]["\u201d\u2019\u00bb\)]*\s+|\n\s*\n')
_CONTRAST_START = re.compile(
    r'^(?:However\b|By contrast\b|In contrast\b|Conversely\b|'
    r'This does not mean\b|Do not confuse\b|Nevertheless\b)', re.I
)
_CONDITION_START = re.compile(r'^(?:If\b|When\b|Unless\b|Provided that\b)', re.I)
_ACTION_START = re.compile(
    r'^(?:(?:then|first|instead)\s+)?(?:check|inspect|use|choose|select|compare|'
    r'convert|calculate|compute|verify|test|try|keep|avoid|do not|never|'
    r'look|consider|return|stop|start|ask|record|review|apply|reduce|increase|'
    r'ensure|investigate|repeat|solve|substitute|measure|define|write|read|'
    r'explain|retain|remove|add|change|correct|evaluate)\b', re.I
)


def normalized(value: str) -> str:
    return ' '.join(value.split())


def protected_ranges(text: str, extra: Iterable[tuple[int, int]] = ()) -> list[tuple[int, int]]:
    """Return ranges which must never be split, including exact authored marks."""
    ranges = [(m.start(), m.end()) for m in PROTECTED.finditer(text)]
    for pair in extra:
        if (not isinstance(pair, (tuple, list)) or len(pair) != 2
                or any(type(n) is not int for n in pair)
                or not 0 <= pair[0] < pair[1] <= len(text)):
            raise ValueError('Invalid protected source range')
        ranges.append(tuple(pair))
    return sorted(ranges)


def _covered(position: int, ranges: list[tuple[int, int]]) -> bool:
    return any(start <= position < end for start, end in ranges)


def sentence_spans(text: str, extra: Iterable[tuple[int, int]] = ()) -> list[tuple[int, int]]:
    """Contiguous sentence/paragraph spans, retaining punctuation and source order.

    Decimals, initials, abbreviations, authored bold, code and explicit mathematics
    remain intact. A numbered marker such as ``1. `` is not a sentence of its own.
    Whitespace is the only part excluded between returned spans.
    """
    ranges = protected_ranges(text, extra)
    spans: list[tuple[int, int]] = []
    start = 0
    for match in _SENTENCE_BREAK.finditer(text):
        if _covered(match.start(), ranges):
            continue
        separator = match.group()
        punctuation = separator[0] in '.!?'
        end = match.start() + len(separator.rstrip()) if punctuation else match.start()
        # A presentation mark may cross the proposed whitespace boundary.
        if any(a < match.end() and end < b for a, b in ranges):
            continue
        before = text[start:end].strip()
        if punctuation and separator[0] == '.':
            if ABBREVIATIONS.search(text[max(0, end - 24):end]):
                continue
            if re.fullmatch(r'\d+[.]', before):
                continue
        left = start
        while left < end and text[left].isspace():
            left += 1
        right = end
        while right > left and text[right - 1].isspace():
            right -= 1
        if left < right:
            spans.append((left, right))
        start = match.end()
    end = len(text)
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    if start < end:
        spans.append((start, end))
    if normalized(' '.join(text[a:b] for a, b in spans)) != normalized(text):
        raise ValueError('Sentence layout did not preserve the complete source')
    return spans


def is_question(text: str) -> bool:
    """A visible standalone prose question, not a question mark inside code/math."""
    clean = text.strip()
    if clean.startswith('**') and clean.endswith('**'):
        clean = clean[2:-2].strip()
    clean = clean.rstrip('\"\u201d\u2019\u00bb)')
    if not clean.endswith('?') or not any(char.isalpha() for char in clean):
        return False
    return not _covered(len(clean) - 1, protected_ranges(clean))


def reading_segments(text: str, *, protected_extra=(), continuous: bool = False,
                     max_chars: int = 420) -> list[str]:
    """Expose questions and idea boundaries without changing a single source word.

    Connected language readings keep their authored paragraphs. Technical prose
    uses short, coherent groups, not one bullet per sentence. Explicit source
    block indices are deliberately NOT changed by this function.
    """
    if not isinstance(text, str):
        raise ValueError('Reading text must be a string')
    if type(max_chars) is not int or max_chars < 80:
        raise ValueError('max_chars must be an integer of at least 80')
    if not text.strip():
        return []
    pieces = sentence_spans(text, protected_extra)
    result: list[str] = []
    group_start = group_end = None
    sentence_count = 0

    def flush():
        nonlocal group_start, group_end, sentence_count
        if group_start is not None:
            result.append(text[group_start:group_end].strip())
        group_start = group_end = None
        sentence_count = 0

    for start, end in pieces:
        piece = text[start:end]
        explicit_break = group_end is not None and re.search(r'\n\s*\n', text[group_end:start])
        question = not continuous and is_question(piece)
        contrast = not continuous and bool(_CONTRAST_START.match(piece))
        # A source-authored bold lead-in starts an independent labelled idea.
        labelled = not continuous and bool(re.match(r'^\*\*[^*]+\*\*', piece))
        if group_start is not None and (
                explicit_break or question or contrast or labelled
                or (not continuous and (end - group_start > max_chars or sentence_count >= 3))):
            flush()
        if group_start is None:
            group_start = start
        group_end = end
        sentence_count += 1
        if question:
            flush()
    flush()
    if normalized(' '.join(result)) != normalized(text):
        raise ValueError('Reading layout did not preserve the complete source')
    return result


def language_reading(section: dict, parent: dict | None = None,
                     course_type: str | None = None) -> bool:
    """Language practice must not be fragmented like a technical decision guide."""
    for data in (section, parent or {}):
        mode = data.get('teaching_mode')
        if mode == 'language' or data.get('cando') or data.get('can_do'):
            return True
    return course_type == 'language'


def repeated_teaching_fields(section: dict) -> dict[str, str]:
    """Alias only exact repeated teaching fields with no unique presentation.

    Never fuzzy-delete text or remove spaced retrieval, answers, glossary entries,
    worked examples, sources, or studio practice. A distinct note, curated view,
    or placed visual makes even identical source prose a separate authored view.
    """
    seen: dict[str, str] = {}
    aliases: dict[str, str] = {}
    views = section.get('reading_views', {})
    for field in ('summary', 'explanation', 'deep_dive'):
        value = section.get(field)
        if not isinstance(value, str) or not value.strip():
            continue
        key = normalized(value)
        placed = any(isinstance(v, dict) and isinstance(v.get('placement'), dict)
                     and v['placement'].get('field') == field for v in section.get('visuals', []))
        curated = isinstance(views, dict) and field in views
        if key in seen and not curated and not placed:
            aliases[field] = seen[key]
        else:
            seen.setdefault(key, field)
    return aliases


def guidance_mode(section: dict, course_type: str | None = None) -> str:
    """Use the actual activity, not the mere presence of a formula, for headings."""
    if language_reading(section, course_type=course_type):
        return 'language'
    if section.get('teaching_mode') == 'programming' or section.get('execution_labs'):
        return 'programming'
    if section.get('procedure'):
        return 'procedure'
    if section.get('teaching_mode') == 'concept':
        return 'concept'
    if course_type == 'procedural':
        return 'procedure'
    return 'concept'


def guidance_values(values) -> list[str]:
    """Normalize the existing string/list contract without iterating characters."""
    if values is None:
        return []
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
        raise ValueError('Guidance must be text or a list of text entries')
    return [value for value in values if value.strip()]


def condition_action(text: str) -> tuple[str, str] | None:
    """Separate an authored if/when clause from its action; do not infer a rule.

    Preserve the comma and all text. Commas inside code, maths, quotes or brackets
    do not split the condition. Complex or ambiguous forms simply remain prose.
    """
    if not _CONDITION_START.match(text.strip()):
        return None
    ranges = protected_ranges(text)
    brackets: list[str] = []
    quote = None
    opening = {'(': ')', '[': ']', '{': '}'}
    for index, char in enumerate(text):
        if _covered(index, ranges):
            continue
        if quote:
            if char == quote and (not index or text[index - 1] != '\\'):
                quote = None
            continue
        if char in '\"\u201c\u2018' or (char == "'" and (not index or not text[index - 1].isalnum())):
            quote = {'\u201c': '\u201d', '\u2018': '\u2019'}.get(char, char)
        elif char in opening:
            brackets.append(opening[char])
        elif brackets and char == brackets[-1]:
            brackets.pop()
        elif char == ',' and not brackets:
            left, right = text[:index + 1].strip(), text[index + 1:].strip()
            if left and right and _ACTION_START.match(right):
                return left, right
    return None


def route_activities(section: dict, *, german: bool = False) -> list[str]:
    """Describe available activities; never duplicate or truncate lesson summaries."""
    values = []
    for present, en, de in (
        (section.get('worked_examples'), 'Worked examples', 'Durchgerechnete Beispiele'),
        (section.get('execution_labs') or section.get('implementation_labs'), 'Code and execution', 'Code und Ausführung'),
        (section.get('dialogues'), 'Dialogues', 'Dialoge'),
        (section.get('practice_problems') or any(s.get('practice') for s in section.get('learning_studios', [])),
         'Independent practice', 'Selbstständige Übungen'),
        (section.get('recall_questions'), 'Recall check', 'Wissenscheck'),
    ):
        if present:
            values.append(de if german else en)
    return values


def repetition_report(package: dict) -> dict:
    """Locate exact paragraph repeats for review; never fuzzy-delete teaching.

    Stable JSON-pointer-style locations and a normalized-text fingerprint make a
    candidate actionable without copying whole lessons into a technical report.
    The scan deliberately excludes question/answer, glossary and review banks.
    """
    aliases = []
    occurrences = defaultdict(list)

    def collect(value, location, section):
        if not isinstance(value, str):
            return
        for index, paragraph in enumerate(re.split(r'\n\s*\n', value)):
            text = normalized(paragraph)
            if len(text) >= 120:
                occurrences[text].append({'section': section, 'field': location,
                                          'paragraph_index': index})

    for ui, unit in enumerate(package.get('units', [])):
        for si, section in enumerate(unit.get('sections', [])):
            number = str(section.get('number', ''))
            root = f'/units/{ui}/sections/{si}'
            aliases.extend({'section': number, 'field': field, 'shown_in': target}
                           for field, target in repeated_teaching_fields(section).items())
            for field in ('summary', 'explanation', 'deep_dive'):
                collect(section.get(field), root + '/' + field, number)
            for kind in ('learning_studios', 'execution_labs', 'implementation_labs'):
                for index, item in enumerate(section.get(kind, [])):
                    collect(item.get('explanation'), f'{root}/{kind}/{index}/explanation', number)
    candidates = []
    for text, locations in occurrences.items():
        if len(locations) > 1:
            sections = sorted({item['section'] for item in locations})
            candidates.append({'sections': sections, 'characters': len(text),
                               'occurrences': len(locations), 'locations': locations,
                               'normalized_text_sha256': hashlib.sha256(text.encode()).hexdigest(),
                               'scope': 'within-section' if len(sections) == 1 else 'cross-section',
                               'action': 'review-in-context; no automatic deletion'})
    return {'version': 'reading-layout-v2', 'route_policy': 'navigation-not-duplicate-lessons',
            'exact_field_aliases': aliases, 'review_candidates': candidates,
            'preserved': ['source fields', 'glossary', 'questions', 'answers', 'worked examples', 'spaced review'],
            'learner_state_changed': False}
