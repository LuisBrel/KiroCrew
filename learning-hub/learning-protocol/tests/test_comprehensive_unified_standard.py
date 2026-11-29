import json
from pathlib import Path
from docx import Document

from tools.build_docs import BuildContext, validate_for_html
from tools.enrich_unified_courses import universalize
from tools.gen_utils import TERRACOTTA, DEEP_TERRACOTTA, PEARL
from tools.unified_study_guide import build_unified_guide
from tools.validate_study_package import validate
from tools.visual_assets import derive_section_visual, visual_issues
import importlib.util as _importlib_util
import pytest as _pytest
NEEDS_MATPLOTLIB = _pytest.mark.skipif(_importlib_util.find_spec('matplotlib') is None,
                                       reason='draws with matplotlib (learning-hub/requirements.txt)')

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ("key_points", "voice_activity")


def sample(course_type="hybrid"):
    return {
        "schema_version":"1.0", "content_profile":"unified-visual-v1",
        "meta":{"course_name":"Sample Course","course_code":"S1","course_type":course_type,
                "assessment_type":"practice","language":"en","source_policy":"retained source",
                "generated_from":["source.md"],"excluded_sources":["study_outputs/**"]},
        "how_to_use":"Use one comprehensive guide.",
        "glossary":[{"term":"Input","definition":"Information supplied to a process."}],
        "assessment":{"overview":"Authored practice.","task_types":["explain"]},
        "units":[{"number":"1","title":"Foundations","objectives":["Explain the retained mechanism."],
                  "tutor_prompt":"Ask one question, wait, hint, then correct.",
                  "sections":[{"number":"1.1","title":"A mechanism","summary":"Inputs move through a retained mechanism to an output.",
                               "key_points":["Inputs are distinct from outputs.","Check the stated boundary."],
                               "recall_questions":[{"question":"What is distinct?","answer":"Input and output."}],
                               "source_refs":[{"file":"source.md"}]}],
                  "unit_self_test":[{"question":"Explain it.","answer":"Use the section mechanism."}]}]}


def test_universalize_preserves_core_and_does_not_invent_empty_teaching_fields():
    package = sample()
    original_summary = package["units"][0]["sections"][0]["summary"]
    enriched = universalize(package, "sample")
    section = enriched["units"][0]["sections"][0]
    assert section["summary"] == original_summary
    assert all(section.get(field) for field in REQUIRED)
    assert enriched["meta"]["document_layout"] == "comprehensive-unified"
    assert enriched["meta"]["document_theme"] == "learning-protocol-terracotta"


def test_language_scaffold_keeps_communication_and_evidence_separate():
    package = sample("language")
    section = package["units"][0]["sections"][0]
    section["cando"] = ["Ask for a simple time and respond to one follow-up."]
    enriched = universalize(package, "language")
    item = enriched["units"][0]["sections"][0]
    assert "intuition" not in item  # No circular filler is manufactured.
    assert "listening" in item["voice_activity"].lower()
    assert "text" in item["voice_activity"].lower()


def test_source_derived_visual_is_valid_and_explicitly_noncausal():
    section = universalize(sample(), "sample")["units"][0]["sections"][0]
    spec = derive_section_visual(section, "hybrid")
    assert spec is not None
    assert not visual_issues(spec)
    assert "do not assert causal" in spec["caption"].lower()
    assert spec["source_refs"][0]["file"] == "source.md"


@NEEDS_MATPLOTLIB
def test_unified_document_keeps_unit_tutor_prompt_objectives_and_routes(tmp_path):
    source = sample()
    source["units"][0]["sections"][0].update(intuition="An input carries observations; an output is produced by the stated transformation.", why_it_matters="An input error and an incorrect transformation require different repairs.")
    package = universalize(source, "sample")
    course = tmp_path / "output"; course.mkdir()
    doc = build_unified_guide(package, BuildContext(package, [tmp_path, course]))
    body = "\n".join(p.text for p in doc.paragraphs)
    assert "Ask one question, wait, hint, then correct." in body
    assert "Learning objectives" in body
    assert "Explain the retained mechanism." in body
    assert "Unit learning route" in body
    assert "Intuition" in body and "Why it matters" in body
    assert "AI and voice tutor contract" in body
    assert TERRACOTTA == "C8613A" and DEEP_TERRACOTTA == "8F3F27" and PEARL == "FCF8F3"
    manifest = json.loads((course / "assets" / "visual_manifest.json").read_text())
    assert manifest["count"] >= 1  # Section teaching visual; no forced duplicate unit map.
    ids = {item["id"] for item in manifest["visuals"]}
    assert all(v["id"] in ids for u in package["units"] for v in u.get("visuals", []))


def test_repository_unified_contracts_meet_comprehensive_gate():
    for path in ROOT.glob("input/*/study_package.json"):
        package = json.loads(path.read_text())
        if package.get("content_profile") != "unified-visual-v1":
            continue
        report = validate_for_html(package)
        assert report["valid"], f"{path.parent.name}: {report['errors'][:5]}"
        assert all(unit.get("tutor_prompt") for unit in package["units"])
        for unit in package["units"]:
            for section in unit["sections"]:
                assert all(section.get(field) for field in REQUIRED), (path.parent.name, section["number"])


def test_python_execution_labs_use_predict_run_explain_modify_debug_procedure():
    package = json.loads((ROOT / "input/python_zero_to_ml_ai/study_package.json").read_text())
    lab_sections = [s for u in package["units"] for s in u["sections"] if s.get("execution_labs")]
    assert lab_sections
    for section in lab_sections:
        actions = " ".join(str(step.get("action", "")) for step in section.get("procedure", []))
        for word in ("Predict", "Run", "Explain", "Modify", "Debug"):
            assert word.lower() in actions.lower(), (section["number"], word)
