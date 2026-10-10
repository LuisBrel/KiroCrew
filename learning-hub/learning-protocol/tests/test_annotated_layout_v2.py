"""Native Word paragraph, cue, math, and subject-sensitive guidance checks."""
from __future__ import annotations

import copy
from types import SimpleNamespace

import pytest
from docx import Document
from docx.oxml.ns import qn
from lxml import etree

from tools.annotated_teaching import (
    ROLES, annotated_run, normalize, reading_plan, render_guidance, render_reading,
)
from tools.gen_utils import add_rich_text


def context(course_type='hybrid', language='en'):
    return SimpleNamespace(meta={'course_type': course_type, 'language': language},
                           auto_math=course_type != 'language')


def equations(doc):
    return [etree.tostring(node, method='c14n') for node in doc.element.xpath('.//m:oMath')]


@pytest.mark.parametrize('expression', [
    r'$P = \frac{1}{f}$', r'$x^2+y^2=z^2$', r'$\frac{a_1+a_2}{2}$',
    r'$\sqrt{x^2+1}$', r'$\sum_{i=1}^{n}x_i$', r'$\lim_{x\to 0}\frac{\sin x}{x}$',
    r'$\begin{pmatrix}1&2\\3&4\end{pmatrix}$', r'\(\text{if } x>0\)',
    r'$[a,b)$', r'$\lvert x+1\rvert$', r'$\alpha+\beta$',
])
def test_reformatting_keeps_equation_xml_identical(expression):
    source = 'What is the value? A known value is ' + expression + '. Explain the condition.'
    baseline = Document()
    add_rich_text(baseline.add_paragraph(), source, auto_math=False)
    updated = Document()
    section = {'explanation': source, 'definitions': [['known value', 'Defined quantity']]}
    render_reading(updated, section, 'explanation', auto_math=False)
    assert equations(updated) == equations(baseline)
    assert len(equations(updated)) == 1


@pytest.mark.parametrize('role', sorted(ROLES))
def test_semantic_roles_use_native_word_formatting(role):
    doc = Document(); p = doc.add_paragraph()
    annotated_run(p, 'This is a significant term with a stated condition.',
                  [{'text': 'significant term', 'role': role}])
    run = next(r for r in p.runs if r.text == 'significant term')
    colour, fill, bold = ROLES[role]
    assert str(run.font.color.rgb) == colour
    assert run.bold == bold
    shading = run._r.find('.//' + qn('w:shd'))
    assert (shading.get(qn('w:fill')) if shading is not None else None) == fill
    assert p.text == 'This is a significant term with a stated condition.'


def test_questions_are_separate_bold_paragraphs_not_an_unbreakable_bank():
    source = {'explanation': 'Separate three questions. What reaches the eye? How is it converted? How is it interpreted? Now explain the stages.'}
    doc = Document(); render_reading(doc, source, 'explanation')
    questions = [p for p in doc.paragraphs if p.text.endswith('?')]
    assert [p.text for p in questions] == ['What reaches the eye?', 'How is it converted?', 'How is it interpreted?']
    assert all(all(r.bold for r in p.runs if r.text) for p in questions)
    assert questions[0].paragraph_format.keep_with_next is False
    assert questions[1].paragraph_format.keep_with_next is False
    assert questions[2].paragraph_format.keep_with_next is True
    assert normalize(' '.join(p.text for p in doc.paragraphs)) == normalize(source['explanation'])


def test_visual_callback_still_receives_original_block_once_after_all_subparagraphs():
    text = 'Start here. What is measured? What is inferred? Explain the distinction.'
    source = {'explanation': text, 'reading_views': {'explanation': [{'text': text, 'title': 'Three jobs'}]}}
    doc = Document(); calls = []
    render_reading(doc, source, 'explanation', on_block=lambda i,b: calls.append((i, b['text'], len(doc.paragraphs))))
    assert calls == [(0, text, len(doc.paragraphs))]
    assert len(doc.paragraphs) >= 5


def test_long_authored_mark_is_neither_lost_nor_repeated():
    text = 'A known value has a precise interpretation. ' * 18
    source = {'explanation': text, 'reading_views': {'explanation': [{
        'title': 'A concept', 'text': text,
        'emphasis': [{'text': 'known value', 'role': 'key', 'occurrence': 8}],
    }]}}
    before = copy.deepcopy(source)
    doc = Document(); render_reading(doc, source, 'explanation')
    assert len(doc.element.xpath('.//w:shd')) == 1
    assert normalize(' '.join(p.text for p in doc.paragraphs[1:])) == normalize(text)
    assert source == before


def test_conceptual_guidance_separates_conditions_and_keeps_all_information():
    section = {
        'teaching_mode': 'procedure', 'formulas': [{}],
        'method_selection': ['Check focus, saturation and resolution at the input actually used by the model.',
                             'If discriminating marks survive, inspect labels and recognition errors rather than changing camera focus blindly.'],
        'considerations': ['The camera analogy is functional. Retinal organization and neural processing are not reproduced by a uniform pixel grid. Optical power uses focal length in metres.'],
    }
    before = copy.deepcopy(section)
    doc = Document(); render_guidance(doc, section, context())
    text = '\n'.join(p.text for p in doc.paragraphs)
    assert 'How to choose an approach' in text
    assert 'Conditions and limits' in text
    assert 'Before you calculate' not in text
    assert 'Condition: If discriminating marks survive,' in text
    assert 'Action: inspect labels and recognition errors rather than changing camera focus blindly.' in text
    for sentence in ('The camera analogy is functional.',
                     'Retinal organization and neural processing are not reproduced by a uniform pixel grid.',
                     'Optical power uses focal length in metres.'):
        assert any(p.text == sentence for p in doc.paragraphs)
    condition = next(p for p in doc.paragraphs if p.text.startswith('Condition:'))
    assert condition.paragraph_format.keep_with_next is True
    assert section == before


@pytest.mark.parametrize('course_type,mode,method_title,check_title', [
    ('procedural', 'procedure', 'Choose a method', 'Before solving'),
    ('hybrid', 'programming', 'Implementation choices', 'Before implementing'),
    ('language', 'language', 'Choose the expression', 'Before you respond'),
])
def test_guidance_labels_match_other_course_types(course_type, mode, method_title, check_title):
    doc = Document()
    section = {'teaching_mode': mode, 'method_selection': ['Use the stated method.'],
               'considerations': ['Keep the stated condition.']}
    render_guidance(doc, section, context(course_type))
    text = '\n'.join(p.text for p in doc.paragraphs)
    assert method_title in text and check_title in text


def test_german_dialogue_and_exercise_blanks_are_not_broken_into_technical_checks():
    source = 'Wie heißt du? Ich heiße Anna. Wo wohnst du? Ich wohne in Berlin. Ergänze: Ich ___ hier.'
    section = {'teaching_mode': 'language', 'explanation': source,
               'method_selection': ['Wähle das passende Verb.'], 'considerations': ['Prüfe die Wortstellung.']}
    doc = Document(); render_reading(doc, section, 'explanation', auto_math=False, course_type='language')
    assert any(p.text == source for p in doc.paragraphs)
    render_guidance(doc, section, context('language', 'de'))
    assert not equations(doc)
    assert any(p.text == 'Den passenden Ausdruck wählen' for p in doc.paragraphs)
    assert any(p.text == 'Vor der Antwort' for p in doc.paragraphs)


def test_programming_guidance_does_not_infer_equations_from_assignments():
    section = {'teaching_mode': 'programming',
               'method_selection': ['For items=[], inspect the empty case.'],
               'considerations': ['A path such as output/data.json is not an equation.']}
    doc = Document(); render_guidance(doc, section, context())
    assert not equations(doc)
    assert any(p.text == section['method_selection'][0] for p in doc.paragraphs)


def test_studio_cues_are_native_bold_coloured_terms_and_source_unchanged():
    parent = {'definitions': [['Transduction', 'Conversion'], ['Retina', 'Neural tissue']]}
    studio = {'explanation': '**Convert light.** Transduction converts the signal. The retina also processes information.'}
    doc = Document(); before = copy.deepcopy(studio)
    render_reading(doc, studio, 'explanation', parent=parent)
    terms = [r for p in doc.paragraphs for r in p.runs if r.text.lower() in {'transduction', 'retina'}]
    assert len(terms) == 2
    assert all(r.bold and str(r.font.color.rgb) == ROLES['term'][0] for r in terms)
    assert studio == before


def test_unit_route_preserves_every_title_and_does_not_repeat_summary():
    from tools.annotated_teaching import render_unit_route
    unit = {'number': '1', 'title': 'Vision fundamentals', 'sections': [
        {'number': '1.1', 'title': 'The Human Visual System', 'summary': 'A complete teaching summary must occur only in its lesson.', 'worked_examples': [{}]},
        {'number': '1.2', 'title': 'Pinhole and Lens Cameras', 'summary': 'A second full summary must not be copied into the route.', 'recall_questions': [{}]},
    ]}
    before = copy.deepcopy(unit); calls = []
    def add_link(paragraph, title, target):
        # Spy on the owning renderer's unchanged link/anchor interface.
        calls.append((title, target)); paragraph.add_run(title)
    doc = Document()
    render_unit_route(doc, unit, add_link=add_link,
                      section_anchor=lambda number: 'section_' + number.replace('.', '_'))
    assert calls == [('1.1 · The Human Visual System', 'section_1_1'),
                     ('1.2 · Pinhole and Lens Cameras', 'section_1_2')]
    text = '\n'.join(p.text for p in doc.paragraphs)
    assert all(s['summary'] not in text for s in unit['sections'])
    assert 'Worked examples' in text and 'Recall check' in text
    assert '…' not in text
    assert unit == before


def test_long_route_title_is_not_truncated_or_locked_into_one_page():
    from tools.annotated_teaching import render_unit_route
    title = ('A deliberately long but complete source title ' * 35).strip()
    unit = {'sections': [{'number': '9.9', 'title': title}]}
    doc = Document()
    render_unit_route(doc, unit, add_link=lambda p,t,a: p.add_run(t), section_anchor=lambda x: x)
    route = doc.paragraphs[-1]
    assert route.text == '9.9 · ' + title
    assert route.paragraph_format.keep_together is False


def test_german_route_keeps_labels_in_german():
    from tools.annotated_teaching import render_unit_route
    doc = Document()
    render_unit_route(doc, {'sections': [{'number': '1.1', 'title': 'Begrüßungen', 'dialogues': [{}]}]},
                      add_link=lambda p,t,a: p.add_run(t), section_anchor=lambda x: x,
                      language='de', label='Lernroute der Einheit')
    text = '\n'.join(p.text for p in doc.paragraphs)
    assert 'Lernroute der Einheit' in text and 'Wähle unten eine Lektion.' in text
    assert 'Dialoge' in text and 'Choose a lesson' not in text
