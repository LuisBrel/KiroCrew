import copy
import json
from pathlib import Path
import pytest
from docx import Document
from tools.annotated_teaching import chunks, normalize, spans, reading_blocks, annotated_run, render_reading, view_issues
from tools.learning_design import enrich_design
ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('text',[
    'An amount is 3.14. The next amount is 9.50. Keep both numbers.',
    'Compare e.g. A and B. Then use Eq. 4. The equation is $x^2 + y^2 = z^2$.',
    'Das ist z.B. ein Test. Danach kommt eine neue Aussage.',
    '**Already emphasized. Still one mark.** Next sentence. More detail.',
    'Code: `items.append(3)` is not a formula. The result changes the list.',
    'First paragraph.\n\nSecond paragraph. Preserve every source sentence.',
])
def test_sentence_chunks_preserve_every_word(text):
    assert normalize(' '.join(chunks(text,35)))==normalize(text)
    assert all(part for part in chunks(text,35))


def test_views_cannot_change_or_drop_source():
    section={'explanation':'First fact. Second fact.', 'reading_views':{'explanation':[{'text':'First fact.'}]}}
    assert any('changes source' in e or 'drops' in e for e in view_issues(section))

@pytest.mark.parametrize('mark',[
    {'text':'absent','role':'key'}, {'text':'known','role':'unknown'},
    {'text':'x','role':'key'}, {'text':'known','occurrence':9},
])
def test_invalid_annotation_fails(mark):
    with pytest.raises(ValueError): spans('A known value is $x$.',[mark])


def test_annotated_runs_are_native_and_math_is_preserved():
    doc=Document();p=doc.add_paragraph()
    annotated_run(p,'A known value is $x^2$.',[{'text':'known','role':'key'}],auto_math=False)
    assert p._p.xpath('.//w:shd')
    assert p._p.xpath('.//m:oMath')
    assert any(r.bold and r.text=='known' for r in p.runs)


def test_render_splits_long_blocks_without_dropping_marks():
    body='A known value has a precise interpretation. ' * 18
    section={'explanation':body,'reading_views':{'explanation':[{'title':'A concept','text':body,'emphasis':[{'text':'known value','role':'key','occurrence':8}]}]}}
    before=copy.deepcopy(section);doc=Document();render_reading(doc,section,'explanation')
    assert section==before
    assert len(doc.paragraphs)>2
    assert normalize(' '.join(p.text for p in doc.paragraphs[1:]))==normalize(body)
    assert len(doc.element.xpath('.//w:shd'))==1


def test_all_maintained_studios_have_valid_views():
    for corpus in ('python-zero-to-ai','german-a1-b2'):
        data=json.loads((ROOT/'knowledge'/corpus/'annotated-studios.json').read_text())
        assert len(data['studios'])==8
        for studio in data['studios']:
            assert view_issues(studio)==[],studio['id']
            assert normalize(' '.join(b['text'] for b in reading_blocks(studio,'explanation')))==normalize(studio['explanation'])


def test_enrichment_is_idempotent_and_preserves_original_lesson_text():
    for slug in ('introduction_to_computer_vision','german_a1_b2_researched','python_zero_to_ml_ai'):
        package=json.loads((ROOT/'input'/slug/'study_package.json').read_text())
        before=copy.deepcopy(package)
        result=enrich_design(package,slug)
        assert package==before
        assert enrich_design(result,slug)==result
        for original,updated in zip([s for u in package['units'] for s in u['sections']], [s for u in result['units'] for s in u['sections']]):
            for field in ('number','title','summary','explanation','deep_dive','source_refs'):
                assert original.get(field)==updated.get(field),(slug,field)


def test_curated_map_rejects_changed_source():
    p=json.loads((ROOT/'input/introduction_to_computer_vision/study_package.json').read_text())
    p['units'][0]['sections'][1]['explanation']+=' New assertion.'
    with pytest.raises(ValueError,match='Source changed'):enrich_design(p,'introduction_to_computer_vision')
