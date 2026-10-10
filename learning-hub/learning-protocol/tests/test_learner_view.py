"""F1 learner view: every learner text leaf becomes an atom; nothing is dropped silently."""

import copy
import json
from pathlib import Path

import pytest

from tools.guide_html import learner_view as lv

LP = Path(__file__).resolve().parents[1]
LONG = "Use a limit law, squeeze argument or the formal definition; finite observation is not proof."


def tiny_contract() -> dict:
    """A small contract exercising every routing rule (shared by the guide tests)."""
    vocab = [{"term": w, "meaning": m, "pos": "noun", "level": "A1", "example": f"Das ist {w}.",
              "dictionary_evidence": {"license": "CC BY-SA 4.0", "binding_sha256": "ab" * 32,
                                      "sources": [{"url": f"https://example.org/{w}", "revision": 7}]},
              "dictionary_forms": {"plural": f"die {w}s", "number_scope": "Plural forms still require review."},
              "auxiliary": aux, "lexical_details": {"auxiliary": aux}}
             for w, m, aux in (("Tisch", "table", "haben"), ("Stuhl", "chair", "sein"), ("Lampe", "lamp", "haben"))]
    section = {
        "number": "1.1", "title": "Sequences", "priority": "HIGH", "priority_rationale": "Tested every year.",
        "summary": "A sequence assigns a real number to each index.", "key_points": ["Check the index domain.", LONG],
        "definitions": [{"term": "Sequence", "definition": "An ordered list indexed by n."}],
        "formulas": [{"name": "Difference", "expression": "\\Delta a_n=a_{n+1}-a_n", "meaning": "Its sign shows monotony.",
                      "verified_with": "Checked symbolically."}],
        "traps": [{"mistake": "Checking a few terms.", "avoid": LONG}],
        "worked_examples": [{"title": "Dominant powers", "question": "Find $\\lim_{n\\to\\infty} 1/n$.",
                             "steps": [{"work": "1/n \\to 0", "format": "math", "reason": "The denominator grows.",
                                        "source": "Question data or stated rule"}],
                             "answer": "The limit is $0$.", "verification": "SymPy limit returned 0."}],
        "practice_problems": [{"id": "P-1", "problem": "Is (1/n) bounded?", "hint": "Look at n = 1.",
                               "answer": "Yes, between 0 and 1.", "difficulty": "easy"}],
        "recall_questions": [{"question": "What does convergence need?", "answer": "A finite limit.", "type": "explain"}],
        "vocabulary": vocab,
        "voice_activity": "The tutor asks one question and waits for the attempt.",
        "source_refs": [{"file": "Course_Book.pdf", "pages": "12-20", "role": "primary"}],
        "teaching_note_provenance": {"kind": "authored pedagogical synthesis", "source_fields_sha256": "cd" * 32},
        "generated_scaffold_replacements": [{"field": "intuition", "reason": "Filler removed.", "sha256": "ef" * 32}],
        "teaching_mode": "procedure",
    }
    section2 = {"number": "1.2", "title": "Series", "summary": "A series sums the terms of a sequence.",
                "key_points": [LONG], "voice_activity": "The tutor asks one question and waits for the attempt.",
                "visuals": [{"id": "V-1", "kind": "flow", "title": "From terms to sums", "nodes": ["Terms", "Partial sums"],
                             "alt_text": "Terms feed partial sums.", "question": "What do partial sums add?",
                             "answer": "The first n terms.", "purpose": "Make the relation visible."}]}
    return {
        "schema_version": "1.0", "content_profile": "unified-visual-v1",
        "meta": {"course_name": "Tiny Analysis", "course_code": "TA01", "course_type": "procedural", "language": "en",
                 "document_theme": "terracotta", "source_policy": "Coursebook first; supplements are labelled."},
        "how_to_use": "Read the Study Guide in order. Use the Revision Companion for retrieval.",
        "ai_use_policy": {"principle": "AI may scaffold but must not replace retrieval."},
        "glossary": [{"term": "Sequence", "definition": "An ordered list indexed by n.", "unit": "1"}],
        "units": [{"number": "1", "title": "Sequences and Series", "objectives": ["Analyse sequences."],
                   "tutor_prompt": "You are my tutor for Unit 1.", "sections": [section, section2],
                   "unit_self_test": [{"question": "Give a bounded divergent sequence.", "answer": "(-1)^n."}]}],
        "assessment": {"overview": "A written exam with 20 questions.",
                       "practice_exam": [{"id": "E-1", "question": "Define convergence.", "answer": "Terms approach L."}]},
        "grounding": {"claims": [{"id": "C-1", "target": {"pointer": "/units/0", "text": "location"},
                                  "review": {"reviewer": "AI-assisted check; not human certification"}}]},
        "lexical_inventory": {"A1": ["de.a1.0001.tisch"]},
    }


@pytest.fixture(scope="module")
def built():
    c = tiny_contract()
    return c, lv.learner_view(c, course_type="procedural")


def test_every_text_leaf_is_an_atom_or_an_allowlisted_exclusion(built):
    contract, view = built
    texts = lv.atom_texts(view)
    for rel, val in lv._flatten(contract):
        if not isinstance(val, str) or not val.strip():
            continue
        ptr = lv.pointer(rel)
        if lv.exclusion_rule(rel):
            assert ptr not in texts, ptr
            assert lv.exclusion_rule(rel) in lv.EXCLUDED_FIELDS
        else:
            assert ptr in texts, f"dropped: {ptr}"
            assert lv.norm_key(texts[ptr]) == lv.norm_key(lv.fix_stale(val)[0])


def test_atom_ids_are_unique_json_pointers(built):
    _, view = built
    ids = lv.atoms(view)
    assert len(ids) == len(set(ids)) and ids
    assert all(i.startswith("/") for i in ids)
    assert "/units/0/sections/0/traps/0/avoid" in ids
    assert view["meta"]["atoms"] == len(ids)


def test_excluded_fields_are_counted_with_a_reason(built):
    _, view = built
    exc = view["excluded"]
    for rule in ("hash", "identifier", "pointer", "lexical id list", "render setting", "layout hint"):
        assert exc.get(rule, 0) > 0, rule
    assert set(exc) <= set(view["excluded_reasons"])


def _flow_atoms(view):
    return {b["atom"] for part in view["units"] for owner in [part] + part["sections"]
            for b in lv._walk_blocks(owner["blocks"] + owner.get("end", [])) if b.get("atom")}


def _appendix_atoms(view):
    out = set()
    for b in lv._walk_blocks(view["appendix"]):
        out.update([b["atom"]] if b.get("atom") else [])
        out.update((b.get("data") or {}).get("covers", ()))
    return out


def test_governance_evidence_and_tutor_text_move_to_the_appendix(built):
    _, view = built
    flow, app = _flow_atoms(view), _appendix_atoms(view)
    for ptr in ("/units/0/sections/0/voice_activity", "/units/0/sections/0/source_refs/0/file",
                "/units/0/sections/0/generated_scaffold_replacements/0/reason", "/units/0/tutor_prompt",
                "/units/0/sections/0/formulas/0/verified_with", "/units/0/sections/0/worked_examples/0/verification",
                "/units/0/sections/0/vocabulary/0/dictionary_evidence/license", "/ai_use_policy/principle",
                "/meta/source_policy", "/grounding/claims/0/review/reviewer",
                "/units/0/sections/0/vocabulary/0/dictionary_forms/number_scope"):
        assert ptr in app, ptr
        assert ptr not in flow, ptr
    assert "/units/0/sections/0/summary" in flow


def test_stale_companion_prose_is_rewritten_and_recorded(built):
    _, view = built
    texts = lv.atom_texts(view)
    assert "Companion" not in texts["/how_to_use"]
    assert "this guide" in texts["/how_to_use"]
    assert "/how_to_use" in view["meta"]["stale_fixed"]
    assert lv.fix_stale("add destination/companionship as needed")[1] == []
    assert lv.fix_stale("Use the Assessment_Companion to rehearse.")[0] == "Use the Exam preparation part of this guide to rehearse."



def test_repeats_become_refs_merges_and_hoisted_notes(built):
    _, view = built
    blocks = list(lv.iter_blocks(view))
    refs = {b["atom"]: b["data"]["refs"] for b in blocks if b["kind"] == "ref" and b.get("atom")}
    # LONG appears first as a key point of 1.1; the trap fix and 1.2's key point point back to it.
    assert refs["/units/0/sections/0/traps/0/avoid"] == ["/units/0/sections/0/key_points/1"]
    assert refs["/units/0/sections/1/key_points/0"] == ["/units/0/sections/0/key_points/1"]
    # Within one entry, equal values are shown once and carry every id.
    merged = [b for b in blocks if (b.get("data") or {}).get("also")]
    assert any(b["atom"].endswith("/vocabulary/0/auxiliary") and
               b["data"]["also"] == ["/units/0/sections/0/vocabulary/0/lexical_details/auxiliary"] for b in merged)
    # A field identical in every entry of a list is shown once, covering all of them.
    hoisted = [b for b in blocks if b["kind"] == "hoisted"]
    level = next(b for b in hoisted if b["data"]["pattern"].endswith("/*/level"))
    assert level["text"] == "A1" and len(level["data"]["covers"]) == 3


def test_questions_keep_hint_and_answer_with_them(built):
    _, view = built
    sec = view["units"][0]["sections"][0]
    qa = next(b for b in lv._walk_blocks(sec["blocks"]) if b["kind"] == "qa" and b["data"].get("qid") == "P-1")
    assert qa["data"]["question"]["atom"] == "/units/0/sections/0/practice_problems/0/problem"
    assert [b["atom"] for b in qa["data"]["hint"]] == ["/units/0/sections/0/practice_problems/0/hint"]
    assert [b["atom"] for b in qa["data"]["answer"]] == ["/units/0/sections/0/practice_problems/0/answer"]
    assert view["units"][0]["end"], "unit self-test sits at the unit end"


def test_focus_box_carries_priority_and_key_points(built):
    _, view = built
    first = view["units"][0]["sections"][0]["blocks"][0]
    assert first["kind"] == "focus"
    assert first["data"]["priority"]["text"] == "HIGH"
    assert view["units"][0]["sections"][0]["priority"] == "HIGH"


def test_only_authored_visuals_and_missing_ones_are_listed(built):
    _, view = built
    visuals = [b for b in lv.iter_blocks(view) if b["kind"] == "visual"]
    assert [b["data"]["vid"] for b in visuals] == ["V-1"]
    assert [m["number"] for m in view["meta"]["visuals_missing"]] == ["1.1"]


def test_section_ids_and_view_shape_follow_f1(built):
    _, view = built
    assert set(view) >= {"meta", "units", "glossary", "appendix", "excluded"}
    sec = view["units"][0]["sections"][0]
    assert {"id", "title", "priority", "blocks"} <= set(sec)
    assert [s["id"] for s in view["units"][0]["sections"]] == ["s-1-1", "s-1-2"]
    assert all({"atom", "kind"} <= set(b) for b in lv.iter_blocks(view))


def test_contract_is_not_modified():
    c = tiny_contract()
    before = json.dumps(c, sort_keys=True)
    lv.learner_view(c, course_type=None)
    assert json.dumps(c, sort_keys=True) == before


def test_classification_rules():
    assert lv.exclusion_rule(("units", 0, "sections", 0, "generated_scaffold_replacements", 0, "sha256")) == "hash"
    assert lv.exclusion_rule(("meta", "document_theme")) == "render setting"
    assert lv.exclusion_rule(("units", 0, "sections", 0, "summary")) is None
    assert lv.classify(("units", 0, "sections", 0, "voice_activity")) == "appendix"
    assert lv.classify(("units", 0, "sections", 0, "vocabulary", 0, "lexical_completion", "fields",
                        "government", "value")) == "flow"
    assert lv.classify(("units", 0, "sections", 0, "vocabulary", 0, "lexical_completion", "fields",
                        "government", "basis")) == "appendix"
    assert lv.field_pattern("/units/0/sections/2/traps/1/avoid") == "units[].sections[].traps[].avoid"


@pytest.mark.parametrize("slug", ["math_analysis", "cloud_computing"])
def test_real_contract_is_total(slug):
    path = LP / "input" / slug / "study_package.json"
    if not path.exists():
        pytest.skip(f"{slug} contract not present")
    contract = json.loads(path.read_text(encoding="utf-8"))
    snapshot = copy.deepcopy(contract)
    view = lv.learner_view(contract, course_type=None)
    texts = lv.atom_texts(view)
    dropped = [lv.pointer(rel) for rel, val in lv._flatten(contract)
               if isinstance(val, str) and val.strip() and not lv.exclusion_rule(rel) and lv.pointer(rel) not in texts]
    assert dropped == []
    assert len(lv.atoms(view)) == len(set(lv.atoms(view)))
    assert contract == snapshot



def test_a_question_repeated_with_the_same_answer_points_to_its_first_use():
    c = tiny_contract()
    rq = {"question": "What evidence would convince you that the behavior is correct?",
          "answer": "Independent expected results, automated checks and a changed-context retry."}
    c["units"][0]["sections"][0]["recall_questions"] = [dict(rq)]
    c["units"][0]["sections"][1]["recall_questions"] = [dict(rq), {"question": rq["question"], "answer": "Other."}]
    view = lv.learner_view(c, course_type=None)
    qs = {b["atom"]: b for b in lv.iter_blocks(view) if (b.get("atom") or "").endswith("/question")
          and "recall_questions" in b["atom"]}
    first, again, other = (qs[f"/units/0/sections/{s}/recall_questions/{i}/question"] for s, i in ((0, 0), (1, 0), (1, 1)))
    assert first["kind"] == "question"
    assert again["kind"] == "ref" and again["data"]["refs"] == [first["atom"]] and again["data"]["where"] == "1.1"
    assert other["kind"] == "question", "same question, different answer: shown in full"
