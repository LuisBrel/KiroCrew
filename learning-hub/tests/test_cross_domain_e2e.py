"""Read-only end-to-end contract checks across five Learning Hub course domains."""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("verify_cross_domain", ROOT / "scripts" / "verify_cross_domain.py")
VERIFY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFY)


def test_practice_explainer_widgets_and_tutor_styles_cover_requested_domains():
    report = VERIFY.verify()
    assert report["courses"] == [
        "german",
        "python",
        "sql-databases",
        "math-analysis",
        "statistics",
        "oop-functional-python",
        "computer-vision",
        "artificial-intelligence",
        "cloud-computing",
        "communication-business",
        "interdisciplinary-knowledge",
    ]
    assert all(row["api"] for row in report["practice"].values())
    assert all(row["shared_step_extractor"] for row in report["explaining"].values())
    assert all(report["widgets"].values())
    assert report["tutor_pedagogy"]["states"] == [
        "default", "debate", "coach", "apply", "guided",
        "case_study", "portfolio", "project_report", "research_essay", "oral_defense",
    ]
    assert report["tutor_pedagogy"]["mode_style_contract"]
    assert report["tutor_pedagogy"]["turn1_routing"]
    assert all(report["tutor_pedagogy"]["turn2_bindings"].values())
    assert all(report["tutor_pedagogy"]["course_agents"].values())
    assert all(row["state"] == "ready" for row in report["practice"].values())
    assert report["practice"]["german"]["units"] == 25
    assert all(row["course_spec"] for row in report["explaining"].values())
    assert report["gaps"] == []
    assert report["ok"] is True


def test_all_ui_modules_pass_static_node_check():
    result = VERIFY._node_checks()
    assert result["checked"] >= 1
    assert result["missing"] == []
    assert result["failures"] == []
