"""Cross-check the mounted teaching controls against the values they claim to model."""
from collections import Counter
import json
from pathlib import Path
import sqlite3

from backend import render_sims

APP = Path(__file__).resolve().parents[2]


def mount(page, tmp_path, sim_id, params):
    spec = {"version": 1, "sim_id": sim_id, "title": "Explore the example", "params": params}
    body = render_sims.sim_html(json.dumps(spec))
    source = tmp_path / "example.html"
    css = (APP / "ui/app/lh.css").as_uri()
    source.write_text(f'<meta charset="utf-8"><link rel="stylesheet" href="{css}"><main class="lh-app">{body}</main>')
    page.goto(source.as_uri())
    page.evaluate("""async module => {
      const {hydrateSimulators} = await import(module);
      hydrateSimulators(document.body, {onWorksheet: (_, source) => { window.worksheetSource = source; }});
    }""", (APP / "ui/app/artifacts/sims/registry.mjs").as_uri())
    return page.locator('[data-sim-mounted="true"]')


def test_join_diagram_and_worksheet_agree_for_nulls_types_and_missing_values(harness, tmp_path):
    page = harness(viewport=(390, 844)).page
    host = mount(page, tmp_path, "sql-join-explorer", {
        "left_key": "group id", "right_key": "group id",
        "left_rows": [{"group id": None, "label": "unknown"}, {"group id": 1}, {"added": "later column"}],
        "right_rows": [{"group id": None}, {"group id": "1"}, {"group id": 1}, {"group id": 1}],
    })
    for join, expected in [("INNER", 2), ("LEFT", 4), ("RIGHT", 4), ("FULL", 6), ("CROSS", 12)]:
        host.get_by_role("button", name=join, exact=True).click()
        rows = host.locator("tbody tr").evaluate_all("rows => rows.map(r => Array.from(r.cells, c => c.innerText))")
        assert len(rows) == expected
        host.get_by_role("button", name="Open in Worksheet").click()
        sql = page.evaluate("window.worksheetSource")
        setup, query = sql.rsplit("SELECT l.*, r.*", 1)
        conn = sqlite3.connect(":memory:")
        try:
            conn.executescript(setup)
            actual = conn.execute("SELECT l.*, r.*" + query).fetchall()
        finally:
            conn.close()
        assert Counter(map(tuple, rows)) == Counter(
            tuple("NULL" if cell is None else str(cell) for cell in row) for row in actual)


def test_bayes_parameter_controls_reflect_the_actual_probabilities(harness, tmp_path):
    page = harness(viewport=(390, 844)).page
    host = mount(page, tmp_path, "bayes-explorer", {
        "prior": .80, "sensitivity": .05, "false_positive_rate": .85, "population": 10000,
    })
    sliders = host.get_by_role("slider")
    assert [float(v) for v in sliders.evaluate_all("items => items.map(el => el.value)")] == [.80, .05, .85]
    assert "19.05%" in host.locator(".lh-sim-readout").inner_text()
    sliders.nth(0).fill("0.1")
    assert "0.65%" in host.locator(".lh-sim-readout").inner_text()


def test_diamond_stepper_matches_python_and_its_worksheet_runs_in_declaration_order(harness, tmp_path):
    from contextlib import redirect_stdout
    from io import StringIO

    page = harness(viewport=(390, 844)).page
    host = mount(page, tmp_path, "mro-dispatch-stepper", {
        "classes": [{"name": "D", "bases": ["B", "C"]}, {"name": "B", "bases": ["A"], "methods": ["run"]},
                    {"name": "C", "bases": ["A"]}, {"name": "A", "methods": ["run"]}],
        "target_class": "D", "method_name": "run",
    })
    host.get_by_role("button", name="Run MRO in Worksheet").click()
    code = page.evaluate("window.worksheetSource")
    stdout = StringIO()
    with redirect_stdout(stdout):
        exec(code, {})
    assert stdout.getvalue().strip() == "['D', 'B', 'C', 'A', 'object']"
    assert "D -> B -> C -> A -> object" in host.locator(".lh-sim-readout").inner_text()
    assert "first match for .run(): B" in host.locator(".lh-sim-readout").inner_text()
