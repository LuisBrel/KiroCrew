"""Source-preserving readability regressions; no models or learner-state writes."""
from __future__ import annotations

import copy
import hashlib
import random

import pytest

from tools.annotated_teaching import (
    automatic_emphasis, chunks, normalize, reading_blocks, reading_metrics,
    reading_plan, spans, view_issues,
)
from tools.reading_layout import (
    condition_action, guidance_mode, guidance_values, is_question,
    language_reading, normalized, reading_segments, repeated_teaching_fields,
    repetition_report, route_activities, sentence_spans,
)

CV_OPENING = (
    'Start by separating three questions. How does light reach an image plane? '
    'How is the light converted into a signal? How is the signal interpreted? '
    'The cornea and crystalline lens contribute optical power. '
    'Accommodation changes the lens shape to adjust focus for distance. '
    'The pupil is an aperture, not the part that recognizes an object. '
    'The retina is not a uniform grid of identical detectors: rods and cones '
    'have different roles and distributions.'
)


@pytest.mark.parametrize('source', [
    'The value is 3.14. Keep 9.50 as well. What changes?',
    'Compare e.g. A and B. Use Eq. 4. What follows?',
    'Das ist z.B. ein Test. Danach folgt eine andere Aussage.',
    'Dr. Gray met Prof. Green. The measurement is 0.01.',
    '1. Acquire light. 2. Convert the light. 3. Interpret the signals.',
    '**1. Acquire light.** Then convert the signal. **2. Interpret.** Explain why.',
    'Keep `print("What? Next.")` unchanged. Explain the output.',
    'Keep ```python\nprint("What? Next.")\nprint(2)\n``` exact. Then explain.',
    'Keep ~~~python\nprint("What? Next.")\n~~~ unchanged. What follows?',
    r'Keep $x^2 + y^2 = z^2$. Preserve $\frac{1}{f}$ with units.',
    r'Keep $$\text{What? Next.} + x$$ unchanged. Continue here.',
    r'Keep \(\text{What? Next.} + x\) intact. Continue here.',
    r'Keep \[x=\text{What? Next.}\] intact. Continue here.',
    'A question? "Another question?" The answer follows.',
    'First paragraph.\n\nSecond paragraph.\n\nThird paragraph.',
    'Retina ≠ a uniform pixel grid. Rods do not detect colour.',
    'No terminal punctuation',
    '  Leading and trailing spaces.  ',
    'One indivisible item ' + 'x' * 1800,
    '',
])
def test_source_segments_preserve_every_word_and_punctuation(source):
    pieces = reading_segments(source)
    assert normalized(' '.join(pieces)) == normalized(source)
    assert all(piece.strip() for piece in pieces)
    raw = sentence_spans(source)
    assert normalized(' '.join(source[a:b] for a, b in raw)) == normalized(source)


def test_three_introductory_questions_are_individual_reading_units():
    parts = reading_segments(CV_OPENING)
    assert parts[:4] == [
        'Start by separating three questions.',
        'How does light reach an image plane?',
        'How is the light converted into a signal?',
        'How is the signal interpreted?',
    ]
    assert sum(is_question(p) for p in parts) == 3
    assert normalized(' '.join(parts)) == normalized(CV_OPENING)
    assert any('not a uniform grid' in p for p in parts)


def test_render_projection_preserves_original_visual_block_indices():
    source = {'explanation': CV_OPENING, 'reading_views': {'explanation': [{
        'title': 'Separate the three jobs', 'text': CV_OPENING,
        'emphasis': [{'text': 'three questions', 'role': 'key'},
                     {'text': 'Accommodation', 'role': 'key'},
                     {'text': 'optical power', 'role': 'term'}],
    }]}}
    before = copy.deepcopy(source)
    assert len(reading_blocks(source, 'explanation')) == 1
    planned = reading_plan(source, 'explanation')
    assert len(planned) == 1
    assert len(planned[0]['segments']) > 4
    assert sum(len(s['selected']) for s in planned[0]['segments']) == 3
    assert source == before


def test_authored_cross_sentence_annotation_stays_whole():
    text = 'Start here. Is this one question? Yes, continue after it.'
    phrase = 'Is this one question? Yes'
    source = {'explanation': text, 'reading_views': {'explanation': [{
        'text': text, 'emphasis': [{'text': phrase, 'role': 'contrast'}],
    }]}}
    plan = reading_plan(source, 'explanation')
    rendered = [(p['text'], mark) for b in plan for p in b['segments'] for mark in p['selected']]
    assert len(rendered) == 1
    part, (start, end, role) = rendered[0]
    assert part[start:end] == phrase and role == 'contrast'


@pytest.mark.parametrize('source', [
    'Wie heißt du? Ich heiße Anna. Wo wohnst du? Ich wohne in Berlin.',
    'A long connected reading. ' * 60,
    '**Ein Gespräch.** Frage und Antwort bleiben zusammen. Noch ein Satz.',
])
def test_language_reading_keeps_authored_paragraphs(source):
    assert reading_segments(source, continuous=True) == [source.strip()]
    data = {'explanation': source, 'teaching_mode': 'language'}
    assert all(not p['question'] for b in reading_plan(data, 'explanation') for p in b['segments'])
    assert normalized(' '.join(p['text'] for b in reading_plan(data, 'explanation') for p in b['segments'])) == normalized(source)


@pytest.mark.parametrize('section,course_type,expected', [
    ({'teaching_mode': 'procedure', 'formulas': [{}]}, 'hybrid', 'concept'),
    ({'procedure': [{'action': 'Substitute'}]}, 'hybrid', 'procedure'),
    ({}, 'procedural', 'procedure'),
    ({'teaching_mode': 'programming'}, 'hybrid', 'programming'),
    ({'execution_labs': [{}]}, 'conceptual', 'programming'),
    ({'cando': ['Ask a question']}, 'hybrid', 'language'),
    ({}, 'language', 'language'),
    ({}, 'conceptual', 'concept'),
    ({'teaching_mode': 'language'}, 'hybrid', 'language'),
])
def test_subject_headings_use_actual_learning_activity(section, course_type, expected):
    assert guidance_mode(section, course_type) == expected


@pytest.mark.parametrize('text,expected', [
    ('If discriminating marks survive, inspect labels and recognition errors.',
     ('If discriminating marks survive,', 'inspect labels and recognition errors.')),
    ('If focus, exposure and resolution are adequate, inspect the labels.',
     ('If focus, exposure and resolution are adequate,', 'inspect the labels.')),
    ('When f(x, y) is known, calculate the result.',
     ('When f(x, y) is known,', 'calculate the result.')),
    ('If `f(x, y)` returns a value, check the result.',
     ('If `f(x, y)` returns a value,', 'check the result.')),
    ('If $a,b$ are measured, use the given units.',
     ('If $a,b$ are measured,', 'use the given units.')),
    ('If the text is "x,y", return the full text.',
     ('If the text is "x,y",', 'return the full text.')),
    ('Unless the domain permits it, do not divide by that expression.',
     ('Unless the domain permits it,', 'do not divide by that expression.')),
    ('If focus, exposure and resolution are sufficient.', None),
    ('If a, b, and c are valid, the result is defined.', None),
    ('A condition, not an instruction.', None),
    ('When unsure,', None),
    ('If ready inspect the marks.', None),
])
def test_condition_action_only_splits_clear_authored_instructions(text, expected):
    result = condition_action(text)
    assert result == expected
    if result:
        assert normalize(' '.join(result)) == normalize(text)


@pytest.mark.parametrize('bad', [[], {}, True, 1, {'text': 'term', 'role': []}])
def test_invalid_annotation_shapes_fail_explicitly(bad):
    with pytest.raises(ValueError):
        spans('A defined term occurs here.', [bad])


@pytest.mark.parametrize('marks', [
    [{'text': 'absent', 'role': 'key'}],
    [{'text': 'term', 'role': 'unsupported'}],
    [{'text': 'term', 'occurrence': True}],
    [{'text': 'term', 'occurrence': 99}],
    [{'text': 'defined term'}, {'text': 'term'}],
])
def test_invalid_or_overlapping_marks_remain_rejected(marks):
    with pytest.raises(ValueError):
        spans('A defined term occurs here.', marks)


def test_later_non_code_occurrence_can_be_emphasized():
    text = '**Retina** and `Retina` are already protected. The retina receives light.'
    marks = automatic_emphasis(text, {'definitions': [{'term': 'Retina'}]})
    assert marks == [{'text': 'Retina', 'role': 'term', 'occurrence': 3}]
    start, end, role = spans(text, marks)[0]
    assert text[start:end] == 'retina'
    assert role == 'term'  # Never invent a governing rule from the first noun.


def test_studio_inherits_terms_but_never_parent_prose_or_annotations():
    parent = {'definitions': [{'term': 'Retina'}, {'term': 'Transduction'}],
              'explanation': 'This parent sentence must not be copied.',
              'reading_views': {'explanation': [{'text': 'invalid parent view'}]}}
    studio = {'explanation': '**Convert light.** Transduction starts with a retinal response. The retina performs early processing.'}
    before = copy.deepcopy((parent, studio))
    plan = reading_plan(studio, 'explanation', parent=parent)
    text = ' '.join(p['text'] for b in plan for p in b['segments'])
    assert normalize(text) == normalize(studio['explanation'])
    assert 'parent sentence' not in text
    assert sum(len(p['selected']) for b in plan for p in b['segments']) >= 2
    assert (parent, studio) == before


def test_empty_legacy_view_gets_restrained_terms_without_new_facts():
    text = 'Accommodation changes the lens shape to adjust focus.'
    data = {'explanation': text, 'definitions': [['Accommodation', 'Focus adjustment']],
            'reading_views': {'explanation': [{'text': text, 'emphasis': []}]}}
    plan = reading_plan(data, 'explanation')
    assert plan[0]['segments'][0]['selected'] == [(0, 13, 'term')]


def test_reading_report_describes_actual_projection_and_original_source_hash():
    data = {'explanation': CV_OPENING}
    before = copy.deepcopy(data)
    result = reading_metrics(data, 'explanation')
    assert result['paragraphs'] > result['blocks']
    assert result['questions'] == 3
    assert result['source_preserved'] is True
    assert result['source_sha256'] == hashlib.sha256(CV_OPENING.encode()).hexdigest()
    assert data == before


def test_only_exact_whole_field_repetition_is_aliased():
    data = {'summary': 'A retained fact. Another fact.',
            'explanation': 'A retained fact.\n\nAnother fact.',
            'deep_dive': 'A retained fact. Another fact, under a different condition.',
            'recall_questions': [{'question': 'A retained fact?', 'answer': 'A retained fact.'}]}
    before = copy.deepcopy(data)
    assert repeated_teaching_fields(data) == {'explanation': 'summary'}
    assert data == before


@pytest.mark.parametrize('extra', [
    {'reading_views': {'explanation': [{'text': 'A retained fact.', 'title': 'A different reading'}]}},
    {'visuals': [{'placement': {'field': 'explanation', 'after_block': 0}}]},
])
def test_same_words_with_unique_view_or_visual_are_not_suppressed(extra):
    data = {'summary': 'A retained fact.', 'explanation': 'A retained fact.', **extra}
    assert repeated_teaching_fields(data) == {}


def test_route_lists_only_existing_practice_not_lesson_text():
    data = {'summary': 'Do not copy me into the unit route.', 'worked_examples': [{}],
            'recall_questions': [{}], 'learning_studios': [{'practice': [{}]}]}
    result = route_activities(data)
    assert result == ['Worked examples', 'Independent practice', 'Recall check']
    assert data['summary'] not in ' '.join(result)
    assert route_activities({'summary': 'No practice supplied'}) == []
    assert route_activities(data, german=True)[0] == 'Durchgerechnete Beispiele'


def test_repetition_report_does_not_modify_question_or_learning_records():
    paragraph = 'Retained teaching and all of its conditions must remain available. ' * 3
    section = {'number': '1.1', 'summary': paragraph, 'explanation': paragraph,
               'learning_studios': [{'explanation': paragraph, 'practice': [{'question': 'Repeat?', 'answer': 'Yes.'}]}]}
    package = {'units': [{'sections': [section]}], 'progress': {'confirmed': False}}
    before = copy.deepcopy(package)
    report = repetition_report(package)
    assert report['exact_field_aliases'] == [{'section': '1.1', 'field': 'explanation', 'shown_in': 'summary'}]
    assert report['review_candidates'][0]['action'] == 'review-in-context; no automatic deletion'
    assert report['learner_state_changed'] is False
    assert package == before


def test_guidance_normalization_never_iterates_a_string_as_characters():
    assert guidance_values('Check the units.') == ['Check the units.']
    assert guidance_values(['Check the units.', '']) == ['Check the units.']
    with pytest.raises(ValueError):
        guidance_values([{'instruction': 'Unsupported shape'}])


def test_seeded_source_preservation_stress():
    randomizer = random.Random(23092026)
    corpus = [
        'The value is 3.14.', 'A question?', '**A named idea.** Keep its details.',
        r'The formula is $P = \frac{1}{f}$.', 'Keep `items=[1, 2]` exact.',
        'Use e.g. A or B.', 'Do not confuse capture and recognition.',
        'Rods do not provide colour discrimination.', 'Wie heißt du?',
        'A very long single token ' + 'x' * 600,
    ]
    for _ in range(1000):
        source = randomizer.choice([' ', '\n\n']).join(randomizer.choices(corpus, k=randomizer.randint(1, 16)))
        for continuous in (False, True):
            result = reading_segments(source, continuous=continuous)
            assert normalized(' '.join(result)) == normalized(source)


def test_explicit_concept_in_procedural_course_keeps_conceptual_guidance():
    from tools.reading_layout import guidance_mode
    assert guidance_mode({'teaching_mode': 'concept'}, 'procedural') == 'concept'
    assert guidance_mode({'teaching_mode': 'concept', 'procedure': [{'step': 1}]}, 'procedural') == 'procedure'


def test_repetition_candidates_include_cross_section_source_locations():
    import copy
    from tools.reading_layout import repetition_report
    text = 'This is a retained teaching paragraph with enough detail to distinguish a long copied passage from a short repeated concept label. '
    source = {'units': [{'sections': [
        {'number': '1.1', 'summary': text},
        {'number': '1.2', 'learning_studios': [{'explanation': text}],
         'recall_questions': [{'question': text, 'answer': text}]},
    ]}]}
    before = copy.deepcopy(source)
    report = repetition_report(source)
    assert source == before
    candidate = report['review_candidates'][0]
    assert candidate['scope'] == 'cross-section'
    assert candidate['occurrences'] == 2
    assert [x['field'] for x in candidate['locations']] == [
        '/units/0/sections/0/summary', '/units/0/sections/1/learning_studios/0/explanation']
    assert len(candidate['normalized_text_sha256']) == 64
