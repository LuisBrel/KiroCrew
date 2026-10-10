"""Explain-it-differently variants: seven styles, validated links, per-course, no render engine.

Offline. Links are written to a temp app data folder.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from content import api, config, registry, scripts, variants  # noqa: E402
from content.base import ContentError  # noqa: E402

SEVEN = ("analogy", "simpler", "step-by-step", "visual", "story", "socratic", "exam-style")


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "app_data", lambda: tmp_path / "data")
    registry.reset()
    yield tmp_path / "data"
    registry.reset()


def test_exactly_the_seven_styles():
    assert variants.STYLES == SEVEN and api.STYLES == SEVEN


def test_a_link_is_stored_once_under_data_content(data):
    row = api.link_variant("statistics", "artifact-mean-1", "artifact-mean-2", "analogy")
    assert row["created"] is True and row["style"] == "analogy" and row["linked_at"].endswith("Z")
    stored = json.loads((data / "content" / "variants.json").read_text(encoding="utf-8"))
    assert stored["schema_version"] == 1 and len(stored["links"]) == 1
    again = api.link_variant("statistics", "artifact-mean-1", "artifact-mean-2", "analogy")
    assert again["created"] is False
    with pytest.raises(ContentError, match="already linked as analogy"):
        api.link_variant("statistics", "artifact-mean-1", "artifact-mean-2", "story")
    assert len(json.loads((data / "content" / "variants.json").read_text(encoding="utf-8"))["links"]) == 1


@pytest.mark.parametrize("args", [
    ("statistics", "a-1", "a-2", "poem"),
    ("statistics", "a-1", "a-1", "simpler"),
    ("statistics", "../a", "a-2", "simpler"),
    ("statistics", "a-1", "", "simpler"),
    ("unknown-course", "a-1", "a-2", "simpler"),
])
def test_bad_links_are_refused(data, args):
    with pytest.raises(ContentError):
        api.link_variant(*args)
    assert not (data / "content" / "variants.json").exists()


@pytest.mark.parametrize("style", SEVEN)
def test_every_style_links(data, style):
    assert api.link_variant("german", "orig", f"v-{style}", style)["style"] == style


def test_links_are_per_course_and_filterable(data):
    api.link_variant("python", "loops", "loops-story", "story")
    api.link_variant("python", "loops", "loops-exam", "exam-style")
    api.link_variant("python", "dicts", "dicts-visual", "visual")
    api.link_variant("german", "dativ", "dativ-simple", "simpler")
    assert len(variants.list_links("python")) == 3
    assert [r["variant_id"] for r in variants.list_links("python", "loops")] == ["loops-story", "loops-exam"]
    assert [r["course_id"] for r in api.list_content("german")["variants"]] == ["german"]
    assert len(variants.list_links()) == 4


def test_the_variant_backend_is_ready_and_has_nothing_to_render(data):
    (row,) = [r for r in api.list_backends() if r["backend"] == "variant"]
    assert row["state"] == "ready" and row["engine"] == "tutor-written"
    for style in SEVEN:
        assert style in row["detail"]
    script = api.save_script("python", "narration", {"language": "en", "scenes": [{"id": "a", "narration": "x"}]})
    with pytest.raises(ContentError, match="link_variant"):
        api.request("python", script["script_id"], "variant")
    assert "variant" not in scripts.BACKEND_KINDS


def test_the_links_file_has_a_cap(data, monkeypatch):
    monkeypatch.setattr(variants, "MAX_LINKS", 2)
    api.link_variant("python", "a", "b", "simpler")
    api.link_variant("python", "a", "c", "story")
    with pytest.raises(ContentError, match="full"):
        api.link_variant("python", "a", "d", "visual")
