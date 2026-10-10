"""R31 L11 (plan G29): the Analytics production tab, executed in Node with the Storyboard tests' hook runtime.

It lists the exports Luis placed (GET /studio/analytics) and normalizes one through the gated write
(POST /studio/analytics/normalize). Every route is a scripted fake; nothing is fetched from YouTube.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_studio_storyboard_ui import API, SRC, run_ui  # noqa: E402  (skips the module without the engine)

LISTED = {"exports": [
    {"file": "Table data.csv", "bytes": 1536, "normalized": None,
     "normalized_file": "workspace/analytics/normalized/table-data.json"},
    {"file": "shorts.csv", "bytes": 80, "normalized": "workspace/analytics/normalized/shorts.json",
     "normalized_file": "workspace/analytics/normalized/shorts.json"}],
    "normalized_dir": "workspace/analytics/normalized", "production_approved": False}

ANALYTICS = r"""
const { default: AnalyticsPage, analyticsRows, normalizeNotice } = await import(process.env.UI_DIR + "/analytics.mjs");
let listed = clone(DATA.listed);
let answer = DATA.answer;
route = (method, path, body) => {
  if (method === "GET" && path === API + "/analytics") return clone(listed);
  if (method === "POST" && path === API + "/analytics/normalize") {
    if (answer.error) throw apiError(answer.status, answer.error);
    listed.exports[0].normalized = answer.file;
    return clone(answer);
  }
  throw apiError(404, { error: "not_found" });
};
R.root = h(AnalyticsPage, {});
await R.flush();
"""


def test_the_tab_lists_the_exports_and_normalizes_one_through_the_gated_write(tmp_path):
    out = run_ui(tmp_path, ANALYTICS + r"""
const rows = () => findAll((n) => n.type === "tr").slice(1).map((tr) => tr.children.map(text));
const before = rows();
const control = button("Normalize Table data.csv", { aria: true });
await click(control);
finish({ before, after: rows(), live: live(), posts: posts("/analytics/normalize"), gets: gets("/analytics"),
  control: control.props["data-run-control"], again: text(button("Normalize shorts.csv", { aria: true })) });
""", {"listed": LISTED, "answer": {"status": "written", "file": "workspace/analytics/normalized/table-data.json",
                                   "rows": 2}})
    assert out["before"] == [["Table data.csv", "1,536 bytes", "not yet", "Normalize"],
                             ["shorts.csv", "80 bytes", "workspace/analytics/normalized/shorts.json", "Normalize again"]]
    assert out["posts"] == [{"export": "Table data.csv"}]
    assert out["live"] == "Wrote workspace/analytics/normalized/table-data.json (2 rows)"
    assert out["after"][0] == ["Table data.csv", "1,536 bytes", "workspace/analytics/normalized/table-data.json",
                               "Normalize again"]
    assert out["gets"] == [API + "/analytics", API + "/analytics"]
    assert out["control"] == "" and out["again"] == "Normalize again"


def test_a_refused_normalize_shows_the_backend_reason(tmp_path):
    out = run_ui(tmp_path, ANALYTICS + r"""
await click(button("Normalize Table data.csv", { aria: true }));
finish({ live: live() });
""", {"listed": LISTED, "answer": {"status": 409, "error": {
        "error": "conflict", "detail": "a different normalized file already exists at "
                                      "workspace/analytics/normalized/table-data.json; give the new export another file name"}}})
    assert out["live"] == ("Not normalized: a different normalized file already exists at "
                           "workspace/analytics/normalized/table-data.json; give the new export another file name")


def test_no_exports_and_an_unreadable_list_are_said_not_hidden(tmp_path):
    out = run_ui(tmp_path, ANALYTICS + r"""
const empty = allText();
route = () => { throw apiError(502, { error: "studio helper failed" }); };
await click(button("Refresh"));
finish({ empty, failed: allText(), rows: analyticsRows({ exports: [{ file: 3 }, null, { file: "a.csv", bytes: "x" }] }),
  odd: normalizeNotice({ status: "maybe" }, null) });
""", {"listed": {"exports": []}, "answer": {}})
    assert "No exports yet: workspace/analytics/exports holds no .csv file." in out["empty"]
    assert "Exports unavailable: studio helper failed" in out["failed"]
    assert out["rows"] == [{"file": "a.csv", "bytes": None, "normalized": None, "target": None}]
    assert out["odd"] == "Unexpected answer from the backend."


def test_the_production_studio_has_the_analytics_tab():
    studio = (SRC / "studio.mjs").read_text(encoding="utf-8")
    assert '["analytics", "Analytics"]' in studio
    assert 'import AnalyticsPage from "./analytics.mjs";' in studio
    gated = (SRC / "run_controls.mjs").read_text(encoding="utf-8")
    assert "'POST /analytics/normalize'" in gated
