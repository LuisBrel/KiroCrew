"""tools/guide_html/svg: visual specs -> accessible, theme-following inline SVG (F2)."""
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pytest

from tools.guide_html import svg
from tools.guide_html.svg import UnsupportedVisual, render
from tools.guide_html.svg.plot import nice_ticks

ROOT = Path(__file__).resolve().parents[1]
NS = "{http://www.w3.org/2000/svg}"


def _walk(node, out):
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ("visuals", "visual") or key.endswith(("_visual", "_visuals")):
                for item in value if isinstance(value, list) else [value]:
                    if isinstance(item, dict) and isinstance(item.get("kind"), str):
                        out.append(item)
            _walk(value, out)
    elif isinstance(node, list):
        for value in node:
            _walk(value, out)


def contract_specs():
    specs = []
    for path in sorted((ROOT / "input").glob("*/study_package.json")):
        _walk(json.loads(path.read_text(encoding="utf-8")), specs)
    return specs


SPECS = contract_specs()
FIRST = {}
for _spec in SPECS:
    FIRST.setdefault(_spec["kind"], _spec)


def parse(out):
    root = ET.fromstring(out)
    assert root.tag == NS + "svg"
    return root


def visible_text(root):
    return "".join(t.text or "" for t in root.iter(NS + "tspan"))


def test_every_visual_in_the_eleven_contracts_renders():
    # 10 course contracts + 2 family contracts (interdisciplinary-knowledge, communication-business; L-S1)
    # + artificial_intelligence (R24 B8, built from public sources): exactly these 13 contracts
    assert sorted(p.parent.name for p in (ROOT / "input").glob("*/study_package.json")) == [
        "artificial_intelligence",
        "cloud_computing",
        "communication-business",
        "german_a1",
        "german_a1_b2_researched",
        "german_a2",
        "german_b1",
        "german_b2",
        "interdisciplinary-knowledge",
        "introduction_to_computer_vision",
        "math_analysis",
        "python_zero_to_ml_ai",
        "statistics"]
    counts, failures = Counter(), []
    for spec in SPECS:
        try:
            parse(render(spec))
            counts[spec["kind"]] += 1
        except UnsupportedVisual as exc:
            failures.append((spec["kind"], spec.get("id"), str(exc)))
    assert failures == []
    assert sum(counts.values()) == len(SPECS) >= 141 and len(counts) >= 28
    assert set(counts) <= set(svg.KINDS)


@pytest.mark.parametrize("kind", sorted(FIRST))
def test_each_kind_is_accessible_and_follows_the_theme(kind):
    spec = FIRST[kind]
    out = render(spec)
    root = parse(out)
    assert root.get("role") == "img"
    title, desc = root.find(NS + "title"), root.find(NS + "desc")
    assert title.text == spec["title"] and desc.text == spec["alt_text"]
    assert root.get("aria-labelledby") == f"{title.get('id')} {desc.get('id')}"
    assert "currentColor" in out and "var(--lhv-" in out
    assert re.fullmatch(r"0 0 720 \d+", root.get("viewBox"))
    assert "<script" not in out and not re.search(r"\son\w+=", out)
    assert not re.search(r'href="(?!#)|url\((?!#)', out)  # only internal references
    assert len(root.findall(f".//{NS}text")) >= 1


@pytest.mark.parametrize("kind", sorted(k for k in FIRST if k in svg.NODE_KINDS | {"timeline"}))
def test_node_diagrams_keep_every_label_and_detail_whole(kind):
    spec = FIRST[kind]
    shown = re.sub(r"\s+", "", visible_text(parse(render(spec))))
    for node in spec.get("nodes") or spec.get("events"):
        for part in ([node] if isinstance(node, str) else [node.get("label", ""), node.get("detail", "")]):
            assert re.sub(r"\s+", "", part) in shown, part


def test_long_and_many_nodes_grow_the_canvas_instead_of_cutting():
    long_text = "word " * 120 + "LASTWORD"
    spec = {"kind": "flow", "id": "big", "title": "Big", "alt_text": "a",
            "nodes": [{"label": f"Step {i}", "detail": long_text} for i in range(100)]}
    root = parse(render(spec))
    assert int(root.get("height")) > 10000
    assert visible_text(root).count("LASTWORD") == 100


def test_matrix_values_are_exact_and_shaded_by_size():
    spec = {"kind": "matrix", "id": "m", "title": "M", "alt_text": "a",
            "panels": [{"label": "Kernel", "values": [[0, -1, 0], [-1, 5, -1], [0.125, -1, 0]]}]}
    out = render(spec)
    for value in ("-1", "5", "0.125"):
        assert f">{value}</tspan>" in out
    assert 'class="acc2" fill-opacity' in out and 'class="acc" fill-opacity' in out


def test_plot_draws_every_sample_on_shared_nice_axes():
    spec = {"kind": "plot", "id": "p", "title": "P", "alt_text": "a", "x_label": "x", "y_label": "y",
            "series": [{"label": "a", "x": [0, 1, 2], "y": [0, 1, 4]},
                       {"label": "b", "x": [0, 1, 2, 3], "y": [1, 1, 1, 9]}]}
    root = parse(render(spec))
    lines = root.findall(f".//{NS}polyline")
    assert [len(l.get("points").split()) for l in lines] == [3, 4]
    assert nice_ticks(0, 9)[0] <= 0 and nice_ticks(0, 9)[-1] >= 9
    assert nice_ticks(3, 3) == sorted(nice_ticks(3, 3)) and len(nice_ticks(3, 3)) >= 2


def test_reference_graph_draws_one_arrow_per_link_and_sentence_lanes_mark_the_verb():
    ref = next(s for s in SPECS if s["kind"] == "reference_graph")
    assert render(ref).count("marker-end=") == len(ref["links"])
    lanes = {"kind": "sentence_lanes", "id": "l", "title": "L", "alt_text": "a",
             "columns": ["Field", "Finite verb", "Rest"], "rows": [["Heute", "lerne", "ich."]]}
    assert render(lanes).count('class="tint"') == 2  # header + cell of the verb column


def test_architecture_requires_connections_and_grid_to_match_nodes():
    spec = {"kind": "architecture", "nodes": [
        {"id": "client", "label": "Client", "col": 1},
        {"id": "api", "label": "API", "col": 2},
    ], "edges": [{"from": "client", "to": "api"}]}
    assert "API" in visible_text(parse(render(spec)))
    spec["edges"][0]["to"] = "unresolved"
    with pytest.raises(UnsupportedVisual, match="declared nodes"):
        render(spec)
    spec["nodes"][0]["col"] = 0
    with pytest.raises(UnsupportedVisual, match="bounded grid positions"):
        render(spec)


def test_layered_stack_requires_explicit_owners_for_every_column():
    spec = {"kind": "layered_stack", "columns": ["IaaS", "PaaS"],
            "layers": [{"label": "Runtime", "owners": ["customer", "provider"]}]}
    assert "Provider" in visible_text(parse(render(spec)))
    spec["layers"][0]["owners"].pop()
    with pytest.raises(UnsupportedVisual, match="owner for each column"):
        render(spec)


def test_text_is_escaped_inside_svg():
    spec = {"kind": "contrast", "id": "x", "title": "<b>T</b> & \"q\"", "alt_text": "<script>",
            "nodes": [{"label": "<script>alert(1)</script>", "detail": "a & b < c"}]}
    out = render(spec)
    root = parse(out)
    assert "<script" not in out and root.find(NS + "desc").text == "<script>"
    assert "<script>alert(1)</script>" in visible_text(root)


def test_output_is_deterministic_and_ids_differ_per_spec():
    a, b = FIRST["flow"], FIRST["contrast"]
    assert render(a) == render(a)
    ids = {parse(render(s)).find(NS + "title").get("id") for s in (a, b)}
    assert len(ids) == 2


@pytest.mark.parametrize("spec", [
    None, [], {"kind": "image_asset", "id": "i", "title": "t", "alt_text": "a", "path": "x.png"},
    {"kind": "hologram"}, {"kind": "flow", "nodes": []}, {"kind": "flow", "nodes": [{"detail": "x"}]},
    {"kind": "matrix", "panels": [{"values": [[1, 2], [3]]}]},
    {"kind": "matrix", "panels": [{"values": [[True]]}]},
    {"kind": "plot", "x_label": "x", "y_label": "y", "series": [{"x": [1, 2], "y": [1]}]},
    {"kind": "plot", "x_label": "x", "y_label": "y", "series": [{"x": [1], "y": [float("nan")]}]},
    {"kind": "reference_graph", "names": [{"id": "a", "label": "a"}], "objects": [{"id": "o", "label": "o"}],
     "links": [{"from": "a", "to": "missing"}]},
    {"kind": "sentence_lanes", "columns": ["a", "b"], "rows": [["only one"]]},
])
def test_unknown_or_malformed_specs_raise_unsupported_visual(spec):
    with pytest.raises(UnsupportedVisual):
        render(spec)
    assert issubclass(UnsupportedVisual, ValueError)


def test_no_plotting_or_imaging_library_is_imported():
    for path in (ROOT / "tools/guide_html/svg").glob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+(matplotlib|PIL|numpy)\b", source, re.M), path.name
    code = ("import sys\nfor m in ('matplotlib','PIL','numpy'): sys.modules[m] = None\n"
            "from tools.guide_html import svg\nimport json, pathlib\n"
            "print(len(svg.KINDS))")
    result = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, capture_output=True,
                            text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    assert int(result.stdout.strip()) >= 28


def test_svg_math_normalizes_ascii_set_ops_and_omega():
    spec = {
        "kind": "flow",
        "id": "set-ops",
        "title": "Probability Set Operations",
        "alt_text": "Set operations flow",
        "nodes": [
            {"label": "1. Define Omega", "detail": "Sample space Omega and intersection P(A cap B)"},
            {"label": "2. Union rule", "detail": "Combine events via A cup B inside Omega"},
        ],
    }
    root = parse(render(spec))
    shown = visible_text(root)
    assert "Ω" in shown and "A ∩ B" in shown and "A ∪ B" in shown
    assert "cap" not in shown and "cup" not in shown and "Omega" not in shown
