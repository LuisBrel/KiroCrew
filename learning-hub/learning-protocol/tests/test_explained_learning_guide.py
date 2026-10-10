"""Reader-facing regression checks for complete routes and explained feedback."""
import copy
import json

from docx.oxml.ns import qn

from tools.build_docs import BuildContext
from tools.unified_study_guide import anchor, build_unified_guide, glossary_groups
import unittest
_NO_MATPLOTLIB = __import__("importlib.util").util.find_spec("matplotlib") is None
_NEEDS_MATPLOTLIB_REASON = "matplotlib is not installed: this test draws figures into a DOCX guide (pip install -r learning-hub/requirements.txt)"


def package():
    return {
        "schema_version": "1.0", "content_profile": "unified-visual-v1",
        "meta": {"course_name": "Readable course", "course_code": "RC", "course_type": "hybrid",
                 "language": "en", "assessment_type": "practice", "source_policy": "Retained teaching",
                 "generated_from": ["source.md"]},
        "how_to_use": "Read a lesson, attempt a question, then explain your correction.",
        "glossary": [{"term": "Edge", "definition": "A change in image intensity."}],
        "units": [{"number": "1", "title": "Image foundations", "objectives": ["Explain an edge."],
                   "sections": [{"number": "1.1", "title": "Edges and boundaries",
                                 "summary": "An edge is a change in image intensity.",
                                 "definitions": [{"term": "Edge", "definition": "A change in image intensity."}],
                                 "source_refs": [{"file": "source.md"}]}]}],
        "assessment": {"overview": "Original practice", "task_types": ["explain"]},
    }


def build(tmp_path, source):
    output = tmp_path / "output"
    output.mkdir()
    original = copy.deepcopy(source)
    doc = build_unified_guide(source, BuildContext(source, [tmp_path, output]))
    assert source == original
    bank = json.loads((output / "assets/tutor_index.json").read_text())["questions"]
    return doc, bank


def answer_block(doc, identifier):
    paragraphs = doc.paragraphs
    index = next(i for i, p in enumerate(paragraphs)
                 if any(mark.get(qn("w:name")) == anchor("a:" + identifier)
                        for mark in p._p.findall(qn("w:bookmarkStart"))))
    end = next((i for i in range(index + 1, len(paragraphs))
                if paragraphs[i].style.name.startswith("Heading")), len(paragraphs))
    return paragraphs[index:end]


def test_route_links_to_complete_focus_once_in_the_lesson(tmp_path):
    source = package()
    summary = ("The edge records a local brightness change, so first describe the change you actually observe. "
               "Then consider whether it comes from a material boundary, a shadow or surface texture. "
               "This final sentence must remain fully visible in the lesson.")
    source["units"][0]["sections"][0]["summary"] = summary
    doc, _ = build(tmp_path, source)
    paragraphs = doc.paragraphs
    start = next(i for i,p in enumerate(paragraphs) if p.text == "Unit learning route")
    end = next(i for i,p in enumerate(paragraphs) if any(
        mark.get(qn("w:name")) == "section_1_1" for mark in p._p.findall(qn("w:bookmarkStart"))))
    route = " ".join("".join(p._p.xpath(".//w:t/text()")) for p in paragraphs[start:end])
    assert "1.1 · Edges and boundaries" in route
    assert summary not in route
    assert "…" not in route
    body = " ".join(" ".join(doc.element.xpath(".//w:t/text()")).split())
    assert body.count(summary) == 1
    assert any(link.get(qn("w:anchor")) == "section_1_1"
               for p in paragraphs[start:end] for link in p._p.findall(qn("w:hyperlink")))
    assert not any(summary in cell.text for table in doc.tables for row in table.rows for cell in row.cells)


def test_answers_restate_question_explain_and_keep_navigation(tmp_path):
    source = package()
    task = {"question": "Why is a shadow edge not necessarily an object boundary?",
            "answer": "A shadow can cross one continuous object.",
            "answer_explanation": "A brightness change identifies an edge; it does not determine its cause.",
            "answer_example": "A tree shadow can cross an unbroken pavement.",
            "common_mistake": "Do not label every dark-to-light transition as a separate object.",
            "hint": "Think about changing the light while keeping the scene fixed."}
    source["diagnostic"] = [task]
    doc, bank = build(tmp_path, source)
    block = answer_block(doc, "DIAG-1")
    text = "\n".join(p.text for p in block)
    assert block[0].text == "Diagnostic check 1 · DIAG-1"
    assert "Question: " + task["question"] in text
    for field in ("answer", "answer_explanation", "answer_example", "common_mistake"):
        assert task[field] in text
    for label in ("Direct answer", "Why", "Example"):
        assert any(p.text == label and any(r.bold for r in p.runs) for p in block)
    links = doc._element.findall(".//" + qn("w:hyperlink"))
    assert any(link.get(qn("w:anchor")) == anchor("q:DIAG-1") for link in links)
    recorded = next(row for row in bank if row["id"] == "DIAG-1")
    assert recorded["answer"] == task["answer"]
    assert recorded["answer_example"] == task["answer_example"]


def test_unit_glossary_preserves_duplicates_senses_and_unlinked_entries():
    source = package()
    source["units"].append({"number": "2", "title": "Graphs", "sections": [
        {"number": "2.1", "title": "Graph edges", "definitions": [
            {"term": "Edge", "definition": "A link between graph nodes."}]}]})
    source["glossary"] = [
        {"term": "Edge", "definition": "A change in image intensity."},
        {"term": "Edge", "definition": "A link between graph nodes."},
        {"term": "Edge", "definition": "A link between graph nodes."},
        {"term": "Edge", "definition": "An ambiguous meaning without a unit."},
        {"term": "Assigned", "definition": "Explicit unit wins.", "unit": "2"},
        {"term": "Unknown", "definition": "Do not drop an invalid unit.", "unit": "99"},
        ["Loose entry", "A retained list-shaped definition."],
        "Plain term - A retained string-shaped definition.",
    ]
    before = copy.deepcopy(source)
    groups = dict(glossary_groups(source))
    assert ["Edge", "A change in image intensity."] in groups["Unit 1 · Image foundations"]
    assert groups["Unit 2 · Graphs"].count(["Edge", "A link between graph nodes."]) == 2
    assert ["Assigned", "Explicit unit wins."] in groups["Unit 2 · Graphs"]
    shared = groups["Shared terms and terms without a unit link"]
    assert ["Edge", "An ambiguous meaning without a unit."] in shared
    assert ["Unknown", "Do not drop an invalid unit."] in shared
    assert sum(len(rows) for rows in groups.values()) == len(source["glossary"])
    assert source == before


@unittest.skipIf(_NO_MATPLOTLIB, _NEEDS_MATPLOTLIB_REASON)
def test_visual_and_practice_answers_keep_their_own_support(tmp_path):
    source = package()
    section = source["units"][0]["sections"][0]
    source["orientation_visual"] = {
        "id": "MAP", "kind": "flow", "title": "From light to an image",
        "purpose": "Follow the measured information.", "caption": "An original teaching model.",
        "alt_text": "Light reaches a sensor, which produces numbers.",
        "nodes": [{"label": "Light"}, {"label": "Sensor"}, {"label": "Numbers"}],
        "question": "What does the sensor contribute?", "answer": "It measures incoming light.",
        "answer_explanation": "A numerical image depends on those measurements.",
        "answer_example": "A covered sensor receives little light.",
        "source_refs": [{"file": "source.md"}],
    }
    section["practice_problems"] = [{"id": "EDGE-TASK", "problem": "Name one edge cause.",
                                    "answer": "A shadow.", "answer_example": "A lamp casts a hand shadow."}]
    doc, bank = build(tmp_path, source)
    visual_text = "\n".join(p.text for p in answer_block(doc, "VIS-MAP"))
    assert "From light to an image · VIS-MAP" in visual_text
    assert source["orientation_visual"]["answer_explanation"] in visual_text
    practice_text = "\n".join(p.text for p in answer_block(doc, "EDGE-TASK"))
    assert "1.1 · Edges and boundaries · EDGE-TASK" in practice_text
    assert "A lamp casts a hand shadow." in practice_text
    assert len({item["id"] for item in bank}) == len(bank)


def test_python_answer_preserves_code_and_does_not_infer_question_equations(tmp_path):
    source = package()
    section = source["units"][0]["sections"][0]
    section["teaching_mode"] = "programming"
    section["execution_labs"] = [{
        "id": "PY-TRACE", "title": "Trace a list", "explanation": "A list preserves insertion order.",
        "prediction": "For items=[], what does this code print?",
        "code": "items = []\nitems.append(2)\nprint(items)",
        "expected_stdout": "[2]\n", "reason": "append adds one value.",
        "answer_explanation": "The original list receives the new item.",
    }]
    doc, _ = build(tmp_path, source)
    block = answer_block(doc, "PY-TRACE")
    assert any(p.text == "Question: For items=[], what does this code print?" for p in block)
    assert any(p.text == "[2]\nappend adds one value." for p in block)
    assert "The original list receives the new item." in "\n".join(p.text for p in block)


def test_worked_example_keeps_answer_support_and_step_reason():
    from docx import Document
    from tools.build_docs import _render_worked_example
    doc = Document()
    example = {"title": "Work through a small sum", "question": "Add two and three.",
               "steps": [{"work": "2 + 3 = 5", "reason": "Combine the two amounts."}],
               "answer": "Five items.", "answer_explanation": "The total includes both groups.",
               "answer_example": "Two red counters and three green counters make five counters.",
               "common_mistake": "Do not count the same counter twice.",
               "verification": "Separate the groups and count again."}
    original = copy.deepcopy(example)
    _render_worked_example(doc, example, BuildContext(package()), anchor="example_fixture")
    text = "\\n".join(p.text for p in doc.paragraphs)
    for field in ("answer", "answer_explanation", "answer_example", "common_mistake", "verification"):
        assert example[field] in text
    assert text.index(example["answer"]) < text.index(example["answer_explanation"])
    assert text.index(example["common_mistake"]) < text.index(example["verification"])
    assert "Combine the two amounts." in "\\n".join(c.text for t in doc.tables for r in t.rows for c in r.cells)
    assert any(m.get(qn("w:name")) == "example_fixture" for m in doc._element.findall(".//" + qn("w:bookmarkStart")))
    assert example == original


def test_listening_callback_receives_each_tasks_support(monkeypatch):
    from docx import Document
    from tools import listening_practice
    studio = {"id": "LISTEN-1", "level": "A1", "title": "An appointment", "gist": "Agree on a time.",
              "transcript": "Wir treffen uns um drei Uhr.", "external_practice": "Official practice reference",
              "questions": [{"question": "At what time?", "options": ["Three", "Four"], "correct": 0,
                             "evidence": "um drei Uhr", "reason": "drei means three",
                             "answer_example": "Um vier Uhr would mean at four o'clock."}],
              "pronunciation": {"focus": "Time phrases", "prompt": "State a new time.", "repair": "Repeat clearly."}}
    # This checks the renderer callback contract; source/audio validation is
    # independently tested by the listening corpus suite.
    monkeypatch.setattr(listening_practice, "validate", lambda studios: [])
    calls = []
    def record(question, answer, identifier, **kwargs):
        calls.append((identifier, kwargs))
    listening_practice.add_to_doc(Document(), [studio], record)
    assert calls[0][0] == "LISTEN-1-Q1"
    assert calls[0][1]["details"] == studio["questions"][0]
    assert calls[0][1]["title"] == "A1 · An appointment"
    assert calls[1][1]["title"] == "A1 · An appointment · Transcript"


@unittest.skipIf(_NO_MATPLOTLIB, _NEEDS_MATPLOTLIB_REASON)
def test_image_caption_stays_with_its_diagram(tmp_path):
    source = package()
    source["orientation_visual"] = {
        "id": "COHESION", "kind": "flow", "title": "A captioned sequence",
        "purpose": "Keep the measured steps connected.", "caption": "Caption belongs to this diagram.",
        "alt_text": "Light is measured and represented as numbers.",
        "nodes": [{"label": "Light"}, {"label": "Measurement"}, {"label": "Numbers"}],
        "source_refs": [{"file": "source.md"}],
    }
    doc, _ = build(tmp_path, source)
    paragraphs = doc.paragraphs
    caption = next(i for i, p in enumerate(paragraphs) if p.text == source["orientation_visual"]["caption"])
    picture = paragraphs[caption - 1]
    assert picture._p.findall(".//" + qn("w:drawing"))
    assert picture.paragraph_format.keep_with_next is True


def test_return_navigation_is_part_of_final_feedback_and_preserves_bare_code(tmp_path):
    source = package()
    source["diagnostic"] = [{"question": "What changes?", "answer": "Only the measured brightness changes."}]
    section = source["units"][0]["sections"][0]
    section["teaching_mode"] = "programming"
    section["execution_labs"] = [{
        "id": "BARE-CODE", "title": "A literal output", "explanation": "Print a literal.",
        "prediction": "What appears?", "code": "print(2)", "expected_stdout": "2\n",
        "reason": "The literal is printed.",
    }]
    doc, _ = build(tmp_path, source)
    block = answer_block(doc, "DIAG-1")
    final = next(p for p in block if source["diagnostic"][0]["answer"] in p.text)
    assert final._p.findall(".//" + qn("w:br"))
    assert any(link.get(qn("w:anchor")) == anchor("q:DIAG-1")
               for link in final._p.findall(qn("w:hyperlink")))
    assert final.paragraph_format.keep_together is True
    code_block = answer_block(doc, "BARE-CODE")
    code = next(p for p in code_block if p.text == "2\nThe literal is printed.")
    assert not code._p.findall(qn("w:hyperlink"))
    assert code.paragraph_format.keep_with_next is True
    assert any(link.get(qn("w:anchor")) == anchor("q:BARE-CODE")
               for p in code_block for link in p._p.findall(qn("w:hyperlink")))


@unittest.skipIf(_NO_MATPLOTLIB, _NEEDS_MATPLOTLIB_REASON)
def test_glossary_prose_symbols_and_numeric_mean_are_retained(tmp_path):
    source = package()
    definitions = [
        {"term": "Object distance", "definition": "Distance from the lens to the object; written u here. Example: u = 1000 mm."},
        {"term": "Image distance", "definition": "Distance from the lens to the focused image plane; written v here."},
    ]
    source["glossary"] = definitions
    section = source["units"][0]["sections"][0]
    section["definitions"] = definitions
    sentence = "Dividing the DC coefficient by the sample count recovers the mean 2."
    section["explanation"] = sentence
    doc, _ = build(tmp_path, source)
    glossary = next(t for t in doc.tables if any("Object distance" in c.text for r in t.rows for c in r.cells))
    cells = " ".join(c.text for r in glossary.rows for c in r.cells)
    assert "written u here." in cells
    assert "written v here." in cells
    assert any(p.text == sentence for p in doc.paragraphs)


def test_tutor_prompt_lives_once_in_linked_appendix(tmp_path):
    source = package()
    prompt = 'Teach this unit one task at a time and wait for the learner.'
    source['units'][0]['tutor_prompt'] = prompt
    doc, _ = build(tmp_path, source)
    paragraphs = [p.text for p in doc.paragraphs]
    body = '\n'.join(paragraphs)
    assert body.count(prompt) == 1
    assert body.index(prompt) > body.index('AI and voice tutor contract')
    links = doc.element.xpath('.//w:hyperlink/@w:anchor')
    assert anchor('unit-tutor:1') in links
    assert 'unit_1' in links
    marks = doc.element.xpath('.//w:bookmarkStart/@w:name')
    assert marks.count(anchor('unit-tutor:1')) == 1
    assert set(links).issubset(set(marks))


def test_identical_teaching_fields_render_once_without_changing_contract(tmp_path):
    source = package()
    section = source['units'][0]['sections'][0]
    teaching = 'The observed brightness changes across the image.'
    section.update(summary=teaching, explanation=teaching, deep_dive=teaching)
    doc, _ = build(tmp_path, source)
    assert sum(teaching in p.text for p in doc.paragraphs) == 1
    report = json.loads((tmp_path / 'output/assets/readability_report.json').read_text())
    rows = {row['field']: row for row in report['fields']}
    assert rows['summary']['source_preserved']
    assert rows['explanation']['rendered_as'] == 'summary'
    assert rows['deep_dive']['paragraphs_emitted'] == 0
    assert section['explanation'] == teaching and section['deep_dive'] == teaching


@unittest.skipIf(_NO_MATPLOTLIB, _NEEDS_MATPLOTLIB_REASON)
def test_deep_dive_has_distinct_heading_and_keeps_placed_visual_once(tmp_path):
    source = package()
    section = source['units'][0]['sections'][0]
    section['explanation'] = 'A brightness change is measured in the image.'
    section['deep_dive'] = 'What causes the change? The cause needs additional scene evidence.'
    section['visuals'] = [{
        'id': 'DEEP-VIS', 'kind': 'flow', 'title': 'Evidence before interpretation',
        'purpose': 'Distinguish measurement from interpretation.',
        'caption': 'An original teaching sequence.',
        'alt_text': 'A measurement is checked before interpretation.',
        'nodes': [{'label': 'Measure'}, {'label': 'Check'}, {'label': 'Interpret'}],
        'source_refs': [{'file': 'source.md'}],
        'placement': {'field': 'deep_dive', 'after_block': 0},
    }]
    doc, _ = build(tmp_path, source)
    body = '\n'.join(p.text for p in doc.paragraphs)
    assert body.count('Further detail') == 1
    assert body.index('Further detail') < body.index('What causes the change?')
    assert body.count('Evidence before interpretation') == 1
    assert body.index('What causes the change?') < body.index('Evidence before interpretation')
    manifest = json.loads((tmp_path / 'output/assets/visual_manifest.json').read_text())
    assert sum(v['id'] == 'DEEP-VIS' for v in manifest['visuals']) == 1


@unittest.skipIf(_NO_MATPLOTLIB, _NEEDS_MATPLOTLIB_REASON)
def test_generic_unit_route_map_is_not_fabricated(tmp_path):
    source = package()
    section = source['units'][0]['sections'][0]
    section['visuals'] = [{
        'id': 'TEACHING-VIS', 'kind': 'flow', 'title': 'A purposeful diagram',
        'purpose': 'Explain a relationship, not repeat navigation.',
        'caption': 'A retained teaching diagram.', 'alt_text': 'Measure then interpret.',
        'nodes': [{'label': 'Measure'}, {'label': 'Interpret'}],
        'source_refs': [{'file': 'source.md'}],
    }]
    doc, _ = build(tmp_path, source)
    manifest = json.loads((tmp_path / 'output/assets/visual_manifest.json').read_text())
    assert [v['id'] for v in manifest['visuals']] == ['TEACHING-VIS']
    assert 'Unit learning route' in '\n'.join(p.text for p in doc.paragraphs)
