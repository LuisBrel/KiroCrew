"""Page logic checks: ui/dist/model.mjs under node, no browser, no network.

Each test runs one small script in `node` with a hard timeout. PS_UI_MODEL points the
same checks at another module: the red runs in the 1.2.0 evidence used a faithful
transcription of the 1.1 page logic (ui/src/App.tsx, deleted on 2026-10-04) to show each
bug failing first.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
MODEL = Path(os.environ.get("PS_UI_MODEL") or APP / "ui" / "dist" / "model.mjs")
NODE = shutil.which("node")


def sdk_permits(path: str, declared: list[str]) -> bool:
    """The host SDK's useAppApi rule: the pathname must sit under a declared permissions.api entry."""
    pathname = path.split("?", 1)[0].split("#", 1)[0]
    for entry in declared:
        t = entry.strip()
        if not t:
            continue
        if t.endswith("/*"):
            base = t[:-2]
            if pathname == base or pathname.startswith(base + "/"):
                return True
        elif t.endswith("*"):
            if pathname.startswith(t[:-1]):
                return True
        elif pathname == t or pathname.startswith(t + "/"):
            return True
    return False


@unittest.skipIf(NODE is None, "node is needed to load the page modules")
class Model(unittest.TestCase):
    def node(self, body: str, timeout: int = 15):
        script = ("const m = await import(process.env.PS_MODEL_URL);\n"
                  "const out = await (async () => {\n" + body + "\n})();\n"
                  "process.stdout.write(JSON.stringify(out));\n")
        env = dict(os.environ, PS_MODEL_URL=MODEL.resolve().as_uri())
        try:
            proc = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True,
                                  text=True, timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            self.fail(f"the page logic did not finish within {timeout}s")
        self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
        return json.loads(proc.stdout)

    def test_every_request_path_is_one_the_host_sdk_permits(self):
        declared = json.loads((APP / "app.json").read_text(encoding="utf-8"))["permissions"]["api"]
        paths = self.node("return [m.ROUTES.status, m.ROUTES.workflows, m.ROUTES.workflow('workflow_a b'),"
                          " m.ROUTES.sourceWork, m.ROUTES.canaries, m.fileUrl('experiments/x/a.png')];")
        refused = [p for p in paths if not sdk_permits(p, declared)]
        self.assertEqual(refused, [], f"the SDK would refuse these before sending: {refused}")

    def test_layout_finishes_on_a_cycle(self):
        out = self.node("const n=[{id:'1'},{id:'2'},{id:'3'}];"
                        "return m.layoutGraph(n,[{from:'1',to:'2'},{from:'2',to:'3'},{from:'3',to:'2'}]);")
        placed = sorted(i for col in out["columns"] for i in col)
        self.assertEqual(placed, ["1", "2", "3"])
        self.assertEqual(out["level"]["1"], 0)

    def test_layout_uses_the_longest_path(self):
        out = self.node("return m.layoutGraph([{id:'a'},{id:'b'},{id:'c'}],"
                        "[{from:'a',to:'b'},{from:'b',to:'c'},{from:'a',to:'c'}]);")
        self.assertEqual(out["columns"], [["a"], ["b"], ["c"]])

    def test_an_unreadable_workflow_draws_as_an_error_not_a_crash(self):
        out = self.node("const g=m.normalizeGraph({id:'w',name:'w',error:'not JSON'});"
                        "const l=m.layoutGraph(g.nodes,g.edges); return {error:g.error, columns:l.columns};")
        self.assertEqual((out["error"], out["columns"]), ("not JSON", []))

    def test_a_slow_answer_for_an_earlier_selection_is_ignored(self):
        out = self.node("const l=m.createLatest(); const a=l.next(); const b=l.next();"
                        "return [l.isCurrent(a), l.isCurrent(b)];")
        self.assertEqual(out, [False, True])

    def test_a_failed_read_is_unavailable_not_empty(self):
        out = self.node("const err=Object.assign(new Error('API 503: x'),{status:503,body:'{\"error\":\"ledger missing\"}'});"
                        "const bad=await m.settleList(Promise.reject(err),'workflows');"
                        "const empty=await m.settleList(Promise.resolve({workflows:[]}),'workflows');"
                        "return [bad.state, empty.state, bad.error && bad.error.detail];")
        self.assertEqual(out, ["unavailable", "empty", "ledger missing"])

    def test_an_absent_production_flag_is_not_shown_as_no(self):
        out = self.node("return [m.readyLabel(true).text, m.readyLabel(false).text, m.readyLabel(null).text];")
        self.assertEqual(out, ["Yes", "No", "Not stated"])

    def test_an_unencodable_file_name_does_not_throw(self):
        # encodeURIComponent throws URIError on a lone surrogate; the page must not crash on one name.
        out = self.node("try { return [m.fileUrl('ok.png') !== null, m.fileUrl('bad\\ud800.png')]; }"
                        " catch (e) { return ['threw', String(e)]; }")
        self.assertEqual(out, [True, None])

    def test_layout_of_a_very_large_graph_does_not_overflow_the_stack(self):
        out = self.node("const n=Array.from({length:200000},(_, i)=>({id:String(i)}));"
                        "const e=n.slice(1).map((x,i)=>({from:String(i),to:x.id}));"
                        "const l=m.layoutGraph(n,e); return [l.columns.length, l.level['199999']];", timeout=60)
        self.assertEqual(out, [200000, 199999])


if __name__ == "__main__":
    unittest.main()
