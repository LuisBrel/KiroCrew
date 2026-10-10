"""course-factory is Learning Hub's one course-building skill: a short router with its references.

The SKILL.md routes; the references hold the quality rulebook, a playbook per course type, the golden
examples (each pointing at a real unit, section and method card), the model-brief template and the
portable route. study-pack is reduced to a pointer plus the runtime it keeps.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

LH = Path(__file__).resolve().parents[1]
CF = LH / "skills" / "course-factory"
SP = LH / "skills" / "study-pack"
LP = LH / "learning-protocol"
REFERENCES = {"quality-rulebook.md", "golden-examples.md", "model-brief.md", "portable-route.md",
              "playbook-math-statistics.md", "playbook-programming.md", "playbook-language.md",
              "playbook-conceptual-humanities.md", "playbook-business-communication.md", "playbook-hybrid.md"}
GATES = ("coverage", "structure", "priorities", "exam_signals", "diagrams", "method_cards")
RUBRIC = ("validation", "key_points", "glossary", "math_delimited", "teaching_depth", "python_checks",
          "renderer_sync")


def front_matter(text: str) -> dict:
    block = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert block, "SKILL.md has no front matter"
    return dict(line.split(": ", 1) for line in block.group(1).splitlines() if ": " in line)


def test_skill_md_is_a_short_router_to_every_reference():
    text = (CF / "SKILL.md").read_text(encoding="utf-8")
    assert front_matter(text)["name"] == "course-factory"
    assert len(text.splitlines()) <= 80, "SKILL.md must stay a router; detail belongs in references/"
    assert {p.name for p in (CF / "references").iterdir()} == REFERENCES
    for name in REFERENCES:
        assert f"references/{name}" in text, name
    assert "python aion.py course quality <slug>" in text and "python aion.py course factory <slug>" in text
    for name in GATES + RUBRIC:
        assert name in text, name


def test_references_are_utf8_lf_without_bom():
    for path in [CF / "SKILL.md", *sorted((CF / "references").iterdir())]:
        raw = path.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf") and b"\r\n" not in raw, path.name
        raw.decode("utf-8")


def test_every_golden_example_names_a_real_unit_section_and_card():
    text = (CF / "references" / "golden-examples.md").read_text(encoding="utf-8")
    rows = [r for r in text.splitlines() if r.startswith("| ") and "study_package.json" in r]
    assert len(rows) >= 9
    types = set()
    for line in rows:
        cells = [c.strip() for c in line.strip("|").split("|")]
        kind, contract_rel, unit_no, sections, cards = cells[:5]
        types.add(kind.split(" ")[0])
        contract_path = LP / contract_rel
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        units = {str(u.get("number")): u for u in contract["units"]}
        assert unit_no in units, (contract_rel, unit_no)
        numbers = {str(s.get("number")) for s in units[unit_no]["sections"]}
        for number in [s.strip() for s in sections.split(",")]:
            assert number in numbers, (contract_rel, unit_no, number)
        if cards != "none":
            overlay = json.loads((contract_path.parent / "method_cards.json").read_text(encoding="utf-8"))
            ids = {card["id"] for card in overlay["cards"]}
            for card in [c.strip() for c in cards.split(",")]:
                assert card in ids, (contract_rel, card)
    assert {"procedural", "math/statistics", "programming", "language", "conceptual", "humanities", "hybrid",
            "business/communication"} <= types


def test_model_brief_template_carries_the_rules_into_the_model_step():
    text = (CF / "references" / "model-brief.md").read_text(encoding="utf-8")
    for needle in ("study_package.json", "method_cards.json", "$..$", "1 easy + 2 medium + 3 hard",
                   "answer_support_required", "unresolved_sources", "python aion.py course quality <slug>",
                   "quality-rulebook.md", "golden-examples.md", "never `image_asset`"):
        assert needle in text, needle


def test_the_factory_brief_points_at_playbooks_that_exist():
    brief = (LP / "tools" / "course_factory" / "brief.py").read_text(encoding="utf-8")
    named = set(re.findall(r"playbook-[a-z-]+\.md", brief))
    assert named and named <= REFERENCES, named
    assert '"../skills/course-factory/references"' in brief


def test_study_pack_is_a_pointer_to_course_factory():
    text = (SP / "SKILL.md").read_text(encoding="utf-8")
    meta = front_matter(text)
    assert meta["name"] == "study-pack" and "course-factory" in meta["description"]
    assert len(text.splitlines()) <= 40 and "../course-factory/SKILL.md" in text
    for name in ("content-contract.md", "quality-gates.md", "stem-procedural-mode.md", "path-first.md",
                 "runtime-adapter.md"):
        pointer = (SP / "references" / name).read_text(encoding="utf-8")
        assert "../course-factory/references/" in pointer and len(pointer.splitlines()) <= 8, name
        target = re.search(r"\.\./course-factory/references/([a-z-]+\.md)", pointer).group(1)
        assert target in REFERENCES, (name, target)


def test_the_learning_protocol_router_sends_course_building_to_course_factory():
    for rel in ("skills/learning-protocol/SKILL.md", "skills/learning-protocol/references/routing.md"):
        text = (LH / rel).read_text(encoding="utf-8")
        assert "course-factory" in text and "standalone Word pack" not in text, rel


def test_html_is_the_only_guide_format_and_docx_is_described_as_unmaintained():
    """Luis, 2026-10-04: HTML is the one maintained guide format; DOCX is an older export, not maintained."""
    skill = (CF / "SKILL.md").read_text(encoding="utf-8")
    rulebook = (CF / "references" / "quality-rulebook.md").read_text(encoding="utf-8")
    assert "The guide is HTML only" in skill and "The guide format is HTML only" in rulebook
    docs = [CF / "SKILL.md", *sorted((CF / "references").iterdir()), *sorted((SP / "references").iterdir()),
            LP / "tools" / "course_factory" / "quality.py"]
    for path in docs:
        text = path.read_text(encoding="utf-8").replace("PDF, DOCX, PPTX", "")   # DOCX as a SOURCE is read
        if path.name == "structured-reading.md":
            continue                                                            # a synced LP standard
        if re.search(r"docx|\bword\b \(", text, re.I):
            assert "not maintained" in text, path.name


def test_the_conductor_maps_course_factory_and_explains_the_scorecard():
    spec = json.loads((LH / "agents" / "learning-hub-conductor.json").read_text(encoding="utf-8"))
    assert "skill://~/.kiro/crew/skills/learning-hub/course-factory/SKILL.md" in spec["resources"]
    assert "one course-building skill" in spec["prompt"] and "aion course quality" in spec["prompt"]
    manifest = json.loads((LH / "app.json").read_text(encoding="utf-8"))
    assert "skills/course-factory" in manifest["skills"]
