// src/App.tsx
import { useAppApi as useAppApi6, useChatLauncher } from "@kirocrew/app-sdk";
import { Badge as Badge6, Btn as Btn6, Card as Card6, EmptyState as EmptyState6, PageHeader, SegmentedControl as SegmentedControl2 } from "@kirocrew/app-sdk/ui";
import { useCallback as useCallback6, useEffect as useEffect6, useRef as useRef6, useState as useState6 } from "react";

// src/api.ts
var API = "/apps/ai-research-bench/api";
function fmtNum(val, digits = 1) {
  if (val == null || Number.isNaN(Number(val))) return "unknown";
  return Number(val).toFixed(digits);
}
function fmtPct(val, digits = 1) {
  if (val == null || Number.isNaN(Number(val))) return "unknown";
  const n = Number(val);
  const scaled = n <= 1 && n >= 0 ? n * 100 : n;
  return `${scaled.toFixed(digits)}%`;
}
function fmtBytes(bytes) {
  if (bytes == null || Number.isNaN(Number(bytes))) return "unknown";
  const b = Number(bytes);
  if (b >= 1e9) return `${(b / 1e9).toFixed(2)} GB`;
  if (b >= 1e6) return `${(b / 1e6).toFixed(1)} MB`;
  if (b >= 1e3) return `${(b / 1e3).toFixed(1)} KB`;
  return `${b} B`;
}

// src/benderStyles.ts
var BENDER_CSS = `
.bb-root {
  display: grid;
  gap: 16px;
  color: var(--text, #242824);
  font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif;
}
.bb-serif {
  font-family: Georgia, 'Times New Roman', serif;
}
.bb-mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-variant-numeric: tabular-nums;
}
.bb-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.bb-between {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.bb-grid-4 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 12px;
}
.bb-grid-2 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
  gap: 14px;
}
.bb-split {
  display: grid;
  grid-template-columns: minmax(260px, 340px) minmax(0, 1fr);
  gap: 14px;
}
@media (max-width: 860px) {
  .bb-split {
    grid-template-columns: 1fr;
  }
}
.bb-muted {
  font-size: 12px;
  opacity: 0.76;
}
.bb-table-wrap {
  overflow-x: auto;
  border: 1px solid var(--border, rgba(128, 128, 128, 0.22));
  border-radius: 10px;
}
.bb-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}
.bb-table th,
.bb-table td {
  padding: 8px 10px;
  text-align: left;
  border-bottom: 1px solid var(--border, rgba(128, 128, 128, 0.16));
  vertical-align: top;
}
.bb-table th {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  opacity: 0.72;
}
.bb-input,
.bb-select {
  padding: 7px 10px;
  border-radius: 8px;
  border: 1px solid var(--border, rgba(128, 128, 128, 0.3));
  background: transparent;
  color: inherit;
  font-size: 12.5px;
}
.bb-pre {
  margin: 0;
  padding: 12px;
  border-radius: 10px;
  border: 1px solid var(--border, rgba(128, 128, 128, 0.22));
  background: rgba(32, 37, 31, 0.92);
  color: #dce3d4;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 11.5px;
  line-height: 1.5;
  overflow: auto;
  max-height: 360px;
  white-space: pre-wrap;
  word-break: break-word;
}
.bb-list-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  width: 100%;
  text-align: left;
  padding: 8px 10px;
  border: none;
  border-bottom: 1px solid var(--border, rgba(128, 128, 128, 0.16));
  background: transparent;
  color: inherit;
  cursor: pointer;
}
.bb-list-item:hover {
  background: rgba(80, 99, 68, 0.12);
}
.bb-list-item.active {
  background: rgba(80, 99, 68, 0.2);
}
.bb-bar-track {
  width: 100%;
  height: 7px;
  border-radius: 999px;
  background: rgba(128, 128, 128, 0.2);
  overflow: hidden;
}
.bb-bar-fill {
  height: 100%;
  border-radius: 999px;
  background: var(--ok, #506344);
}

.bb-stack { display: grid; gap: 14px; }
.bb-link { color: var(--accent, #526b7a); font-size: 12px; font-weight: 600; text-decoration: none; }
.bb-link:hover { text-decoration: underline; }
.bb-status-grid { display: grid; gap: 9px; margin-top: 12px; }
.bb-pipeline { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 8px; margin-top: 12px; }
.bb-pipeline-stage, .bb-notice { padding: 10px; border: 1px solid var(--border, rgba(128,128,128,.25)); border-radius: 10px; background: var(--surface, rgba(128,128,128,.06)); overflow-wrap: anywhere; }
.bb-pipeline-stage strong { display: block; margin-bottom: 5px; }
.bb-warning { color: var(--warning, #b66b3f); font-weight: 600; }
.bb-chip { border: 1px solid var(--border, rgba(128,128,128,.3)); border-radius: 999px; padding: 6px 10px; background: transparent; color: inherit; cursor: pointer; font-size: 12px; }
.bb-chip.active { background: var(--accent, #526b7a); border-color: var(--accent, #526b7a); color: #fff; }
.bb-chip:focus-visible, .bb-link:focus-visible, .bb-list-item:focus-visible { outline: 2px solid var(--accent, #526b7a); outline-offset: 2px; }
.bb-document-list { max-height: 520px; overflow-y: auto; margin-top: 8px; }
.bb-pagination { margin-top: 10px; }
.bb-memory { height: 14px; border-radius: 999px; overflow: hidden; background: rgba(128,128,128,.22); margin: 14px 0 8px; }
.bb-memory-fill { height: 100%; background: var(--accent, #526b7a); }
`;

// src/views/BenchmarksTab.tsx
import { useAppApi } from "@kirocrew/app-sdk";
import { Badge, Btn, Card, CardTitle, EmptyState, SegmentedControl } from "@kirocrew/app-sdk/ui";
import { useCallback, useEffect, useRef, useState } from "react";
import { jsx, jsxs } from "react/jsx-runtime";
function BenchmarksTab({ activeProject, workerOnline }) {
  const api = useAppApi();
  const apiRef = useRef(api);
  apiRef.current = api;
  const [track, setTrack] = useState("all");
  const [offset, setOffset] = useState(0);
  const [ledger, setLedger] = useState(null);
  const [ledgerError, setLedgerError] = useState(null);
  const [sub, setSub] = useState("matrix");
  const [comparison, setComparison] = useState(null);
  const [suites, setSuites] = useState([]);
  const [traces, setTraces] = useState([]);
  const [pelican, setPelican] = useState(null);
  const [suite, setSuite] = useState("gsm8k");
  const [candidate, setCandidate] = useState("jimmy_zero_regression_champion");
  const [limit, setLimit] = useState(10);
  const [liveEval, setLiveEval] = useState(false);
  const [running, setRunning] = useState(false);
  const [runResult, setRunResult] = useState(null);
  const [error, setError] = useState(null);
  const load = useCallback(async () => {
    try {
      const client = apiRef.current;
      const [comp, s15, tr, pel] = await Promise.all([
        client.get(`${API}/benchmarks/comparison?project=${encodeURIComponent(activeProject)}`),
        client.get(`${API}/benchmarks/15`),
        client.get(`${API}/benchmarks/traces?limit=30`),
        client.get(`${API}/pelican`)
      ]);
      setComparison(comp);
      setSuites(s15?.suites ?? []);
      setTraces(tr?.traces ?? []);
      setPelican(pel);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }, [activeProject]);
  useEffect(() => {
    void load();
  }, [load]);
  useEffect(() => {
    let current = true;
    const query = new URLSearchParams({ limit: "20", offset: String(offset) });
    if (track !== "all") query.set("track", track);
    setLedger(null);
    apiRef.current.get(`${API}/fusion/receipts?${query}`).then((data) => {
      if (current) {
        setLedger(data);
        setLedgerError(null);
      }
    }).catch((err) => {
      if (current) {
        setLedger(null);
        setLedgerError(err instanceof Error ? err.message : String(err));
      }
    });
    return () => {
      current = false;
    };
  }, [track, offset]);
  async function runFlight() {
    setRunning(true);
    setError(null);
    try {
      const res = await api.post(`${API}/benchmarks/run`, {
        suite,
        candidate,
        limit,
        live: liveEval && workerOnline
      });
      setRunResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setRunning(false);
    }
  }
  const rows = comparison?.rows ?? [];
  const pelicanModels = pelican?.models ?? [];
  return /* @__PURE__ */ jsxs("div", { style: { display: "grid", gap: 14 }, children: [
    /* @__PURE__ */ jsxs(Card, { children: [
      /* @__PURE__ */ jsxs("div", { className: "bb-between", children: [
        /* @__PURE__ */ jsxs("div", { children: [
          /* @__PURE__ */ jsx(CardTitle, { children: "Evaluation Receipt Ledger" }),
          /* @__PURE__ */ jsx("div", { className: "bb-muted bb-mono", children: "eval_receipt_v1.jsonl \xB7 paired McNemar gate \xB7 n=150" })
        ] }),
        /* @__PURE__ */ jsx(SegmentedControl, { value: track, onChange: (v) => {
          setTrack(v);
          setOffset(0);
        }, segments: [{ key: "all", label: "All" }, { key: "agent", label: "Agent Track" }, { key: "weight", label: "Weight Track" }] })
      ] }),
      ledgerError ? /* @__PURE__ */ jsxs("p", { className: "bb-muted", children: [
        "Ledger unavailable: ",
        ledgerError
      ] }) : !ledger ? /* @__PURE__ */ jsx("p", { className: "bb-muted", children: "Loading ledger\u2026" }) : ledger.status !== "available" ? /* @__PURE__ */ jsxs("p", { className: "bb-muted", children: [
        "Ledger status: ",
        ledger.status
      ] }) : ledger.receipts.length === 0 ? /* @__PURE__ */ jsx(EmptyState, { title: "No receipts found" }) : /* @__PURE__ */ jsx("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs("table", { className: "bb-table", children: [
        /* @__PURE__ */ jsx("thead", { children: /* @__PURE__ */ jsxs("tr", { children: [
          /* @__PURE__ */ jsx("th", { children: "Receipt" }),
          /* @__PURE__ */ jsx("th", { children: "Track" }),
          /* @__PURE__ */ jsx("th", { children: "McNemar Gate \xB7 n=150" }),
          /* @__PURE__ */ jsx("th", { children: "Provenance" })
        ] }) }),
        /* @__PURE__ */ jsx("tbody", { children: ledger.receipts.map((r, i) => /* @__PURE__ */ jsxs("tr", { children: [
          /* @__PURE__ */ jsx("td", { children: String(r.run_id ?? r.id ?? r.timestamp ?? `Receipt ${offset + i + 1}`) }),
          /* @__PURE__ */ jsx("td", { children: /* @__PURE__ */ jsx(Badge, { variant: "muted", children: String(r.track ?? "unknown") }) }),
          /* @__PURE__ */ jsx("td", { children: /* @__PURE__ */ jsxs(Badge, { variant: "muted", children: [
            String(r.mcnemar_verdict ?? r.mcnemar_gate ?? "unknown"),
            " \xB7 n=",
            String(r.n ?? r.sample_size ?? "unknown")
          ] }) }),
          /* @__PURE__ */ jsx("td", { children: /* @__PURE__ */ jsxs("details", { children: [
            /* @__PURE__ */ jsx("summary", { children: "View provenance" }),
            /* @__PURE__ */ jsxs("div", { className: "bb-mono", children: [
              "git_sha: ",
              String(r.git_sha ?? "unknown"),
              /* @__PURE__ */ jsx("br", {}),
              "occamy_verdict: ",
              String(r.occamy_verdict ?? "unknown")
            ] })
          ] }) })
        ] }, offset + i)) })
      ] }) }),
      ledger?.status === "available" && /* @__PURE__ */ jsxs("div", { className: "bb-between bb-pagination", children: [
        /* @__PURE__ */ jsx("span", { className: "bb-muted", children: ledger.total ? `${offset + 1}\u2013${Math.min(offset + ledger.receipts.length, ledger.total)} of ${ledger.total}` : "0 receipts" }),
        /* @__PURE__ */ jsxs("div", { className: "bb-row", children: [
          /* @__PURE__ */ jsx(Btn, { disabled: offset === 0, onClick: () => setOffset(Math.max(0, offset - 20)), children: "Previous" }),
          /* @__PURE__ */ jsx(Btn, { disabled: offset + 20 >= ledger.total, onClick: () => setOffset(offset + 20), children: "Next" })
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsxs("div", { className: "bb-between", children: [
      /* @__PURE__ */ jsx(
        SegmentedControl,
        {
          value: sub,
          onChange: (v) => setSub(v),
          segments: [
            { key: "matrix", label: "Scorecard Matrix" },
            { key: "runner", label: `15-Suite Runner (${suites.length})` },
            { key: "traces", label: `Traces (${traces.length}) & Pelican` }
          ]
        }
      ),
      /* @__PURE__ */ jsx(Btn, { onClick: () => void load(), children: "Refresh" })
    ] }),
    error && /* @__PURE__ */ jsxs(Card, { children: [
      /* @__PURE__ */ jsx(Badge, { variant: "warn", children: "error" }),
      " ",
      error
    ] }),
    sub === "matrix" && /* @__PURE__ */ jsxs(Card, { children: [
      /* @__PURE__ */ jsx("div", { className: "bb-between", style: { marginBottom: 10 }, children: /* @__PURE__ */ jsxs("div", { children: [
        /* @__PURE__ */ jsxs(CardTitle, { children: [
          "Scorecard Matrix \xB7 ",
          activeProject
        ] }),
        /* @__PURE__ */ jsxs("div", { className: "bb-muted", children: [
          "n/suite: ",
          comparison?.n_per_suite ?? "unknown",
          " \xB7 Baseline: ",
          comparison?.has_baseline ? "Same-Class Present" : "absent",
          " \xB7 Head-to-Head: ",
          comparison?.has_head_to_head ? "present" : "absent"
        ] })
      ] }) }),
      rows.length === 0 ? /* @__PURE__ */ jsx(EmptyState, { title: "No comparison scorecard on disk for this project" }) : /* @__PURE__ */ jsx("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs("table", { className: "bb-table", children: [
        /* @__PURE__ */ jsx("thead", { children: /* @__PURE__ */ jsxs("tr", { children: [
          /* @__PURE__ */ jsx("th", { children: "Suite" }),
          /* @__PURE__ */ jsx("th", { children: "Category" }),
          /* @__PURE__ */ jsx("th", { children: "Base" }),
          /* @__PURE__ */ jsx("th", { children: "Champion" }),
          /* @__PURE__ */ jsx("th", { children: "Delta" }),
          /* @__PURE__ */ jsx("th", { children: "McNemar Gate" })
        ] }) }),
        /* @__PURE__ */ jsx("tbody", { children: rows.map((r) => /* @__PURE__ */ jsxs("tr", { children: [
          /* @__PURE__ */ jsx("td", { children: r.suite }),
          /* @__PURE__ */ jsx("td", { className: "bb-mono", children: r.category }),
          /* @__PURE__ */ jsx("td", { className: "bb-mono", children: fmtPct(r.base) }),
          /* @__PURE__ */ jsx("td", { className: "bb-mono", children: fmtPct(r.champion) }),
          /* @__PURE__ */ jsx("td", { className: "bb-mono", children: r.delta != null ? `${Number(r.delta) >= 0 ? "+" : ""}${Number(r.delta).toFixed(1)}%` : "unknown" }),
          /* @__PURE__ */ jsx("td", { className: "bb-mono", children: /* @__PURE__ */ jsx(Badge, { variant: r.mcnemar_p != null && Number(r.mcnemar_p) < 0.05 ? "ok" : "muted", children: r.mcnemar_p != null ? `p=${Number(r.mcnemar_p).toFixed(4)}` : "untested" }) })
        ] }, r.suite)) })
      ] }) })
    ] }),
    sub === "runner" && /* @__PURE__ */ jsxs("div", { className: "bb-split", children: [
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsx(CardTitle, { children: "Ground-Truth Flight Runner" }),
        /* @__PURE__ */ jsx("div", { className: "bb-muted", style: { marginBottom: 12 }, children: "Requires the MLX Worker online. Uncached suites return explicit cache_miss (zero synthetic samples)." }),
        /* @__PURE__ */ jsxs("div", { style: { display: "grid", gap: 10 }, children: [
          /* @__PURE__ */ jsxs("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Candidate",
            /* @__PURE__ */ jsxs("select", { className: "bb-select", value: candidate, onChange: (e) => setCandidate(e.target.value), children: [
              /* @__PURE__ */ jsx("option", { value: "jimmy_zero_regression_champion", children: "Jimmy Zero-Regression Champion" }),
              /* @__PURE__ */ jsx("option", { value: "proto_nemotron", children: "Proto Nemotron 3.5" }),
              /* @__PURE__ */ jsx("option", { value: "gemma4_base", children: "Gemma-4 Base" }),
              /* @__PURE__ */ jsx("option", { value: "qwen2-0.5b-abliterated", children: "Qwen2-0.5B-Abliterated" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Benchmark Suite",
            /* @__PURE__ */ jsx("select", { className: "bb-select", value: suite, onChange: (e) => setSuite(e.target.value), children: suites.map((s) => /* @__PURE__ */ jsxs("option", { value: s.id, children: [
              s.name,
              " (",
              s.category,
              ")"
            ] }, s.id)) })
          ] }),
          /* @__PURE__ */ jsxs("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Sample Limit",
            /* @__PURE__ */ jsx(
              "input",
              {
                className: "bb-input bb-mono",
                type: "number",
                min: 1,
                max: 200,
                value: limit,
                onChange: (e) => setLimit(Number(e.target.value) || 10)
              }
            )
          ] }),
          /* @__PURE__ */ jsxs("label", { className: "bb-row", style: { fontSize: 12 }, children: [
            /* @__PURE__ */ jsx(
              "input",
              {
                type: "checkbox",
                checked: liveEval,
                disabled: !workerOnline,
                onChange: (e) => setLiveEval(e.target.checked)
              }
            ),
            "Run live on MLX worker (requires online) ",
            !workerOnline ? "\u2014 worker offline" : ""
          ] }),
          /* @__PURE__ */ jsx(Btn, { primary: true, disabled: running || !workerOnline, onClick: () => void runFlight(), children: running ? "Evaluating\u2026" : workerOnline ? "Run Verification Flight" : "Start MLX Worker in Overview" })
        ] }),
        runResult && /* @__PURE__ */ jsxs("div", { style: { marginTop: 12 }, children: [
          /* @__PURE__ */ jsx(Badge, { variant: runResult.status === "ok" ? "ok" : "warn", children: runResult.status }),
          /* @__PURE__ */ jsx("div", { className: "bb-mono", style: { marginTop: 6, fontSize: 12 }, children: runResult.status === "ok" ? `${fmtPct(runResult.accuracy)} (${runResult.passed_samples}/${runResult.evaluated_samples})${runResult.latency_ms != null ? ` \xB7 ${runResult.latency_ms} ms` : ""}${runResult.source ? ` \xB7 ${runResult.source}` : ""}` : runResult.message || runResult.error || "No cached samples" })
        ] })
      ] }),
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsx(CardTitle, { children: "15 Integrated Evaluation Suites" }),
        /* @__PURE__ */ jsx("div", { className: "bb-grid-4", style: { marginTop: 10 }, children: suites.map((s) => /* @__PURE__ */ jsxs(
          "div",
          {
            style: {
              border: "1px solid var(--border, rgba(128,128,128,0.22))",
              borderRadius: 10,
              padding: 10,
              display: "grid",
              gap: 4
            },
            children: [
              /* @__PURE__ */ jsxs("div", { className: "bb-between", children: [
                /* @__PURE__ */ jsx("strong", { style: { fontSize: 13 }, children: s.name }),
                /* @__PURE__ */ jsxs(Badge, { variant: "muted", children: [
                  s.default_samples,
                  "n"
                ] })
              ] }),
              /* @__PURE__ */ jsx("div", { className: "bb-muted", children: s.category }),
              /* @__PURE__ */ jsx(Btn, { onClick: () => setSuite(s.id), children: "Select" })
            ]
          },
          s.id
        )) })
      ] })
    ] }),
    sub === "traces" && /* @__PURE__ */ jsxs("div", { className: "bb-grid-2", children: [
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsxs(CardTitle, { children: [
          "Raw .jsonl Evaluation Traces (",
          traces.length,
          ")"
        ] }),
        traces.length === 0 ? /* @__PURE__ */ jsx(EmptyState, { title: "No .jsonl sample traces found" }) : /* @__PURE__ */ jsx("div", { className: "bb-table-wrap", style: { marginTop: 10 }, children: /* @__PURE__ */ jsxs("table", { className: "bb-table", children: [
          /* @__PURE__ */ jsx("thead", { children: /* @__PURE__ */ jsxs("tr", { children: [
            /* @__PURE__ */ jsx("th", { children: "Suite" }),
            /* @__PURE__ */ jsx("th", { children: "Prompt" }),
            /* @__PURE__ */ jsx("th", { children: "Expected" }),
            /* @__PURE__ */ jsx("th", { children: "Result" })
          ] }) }),
          /* @__PURE__ */ jsx("tbody", { children: traces.slice(0, 25).map((t, i) => /* @__PURE__ */ jsxs("tr", { children: [
            /* @__PURE__ */ jsx("td", { className: "bb-mono", children: t.suite || "unknown" }),
            /* @__PURE__ */ jsx("td", { children: String(t.prompt || "").slice(0, 90) }),
            /* @__PURE__ */ jsx("td", { className: "bb-mono", children: String(t.expected || "").slice(0, 30) }),
            /* @__PURE__ */ jsx("td", { children: /* @__PURE__ */ jsx(Badge, { variant: t.passed ? "ok" : "warn", children: t.passed ? "PASS" : "FAIL" }) })
          ] }, i)) })
        ] }) })
      ] }),
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsx(CardTitle, { children: "Pelican Spatial Geometry Showcase" }),
        pelicanModels.length === 0 ? /* @__PURE__ */ jsx(EmptyState, { title: "No Pelican showcase reports found" }) : /* @__PURE__ */ jsx("div", { className: "bb-table-wrap", style: { marginTop: 10 }, children: /* @__PURE__ */ jsxs("table", { className: "bb-table", children: [
          /* @__PURE__ */ jsx("thead", { children: /* @__PURE__ */ jsxs("tr", { children: [
            /* @__PURE__ */ jsx("th", { children: "Model" }),
            /* @__PURE__ */ jsx("th", { children: "Structural" }),
            /* @__PURE__ */ jsx("th", { children: "Perceptual" }),
            /* @__PURE__ */ jsx("th", { children: "Rigor" })
          ] }) }),
          /* @__PURE__ */ jsx("tbody", { children: pelicanModels.map((m, i) => /* @__PURE__ */ jsxs("tr", { children: [
            /* @__PURE__ */ jsx("td", { children: m.model || m.model_name || `Model ${i + 1}` }),
            /* @__PURE__ */ jsx("td", { className: "bb-mono", children: m.structural_score ?? "unknown" }),
            /* @__PURE__ */ jsx("td", { className: "bb-mono", children: m.perceptual_score ?? "unknown" }),
            /* @__PURE__ */ jsx("td", { className: "bb-mono", children: m.visual_rigor_score ?? "unknown" })
          ] }, i)) })
        ] }) })
      ] })
    ] })
  ] });
}

// src/views/LibraryTab.tsx
import { useAppApi as useAppApi2 } from "@kirocrew/app-sdk";
import { Badge as Badge2, Btn as Btn2, Card as Card2, CardTitle as CardTitle2, EmptyState as EmptyState2 } from "@kirocrew/app-sdk/ui";
import { useCallback as useCallback2, useEffect as useEffect2, useMemo, useRef as useRef2, useState as useState2 } from "react";
import { jsx as jsx2, jsxs as jsxs2 } from "react/jsx-runtime";
var sources = [
  ["all", "All"],
  ["platform_atlas", "Platform Atlas"],
  ["harkness_notebook", "Harkness Notebooks 00\u201316"],
  ["research_notes", "Research Notes"],
  ["briefs", "Auto-Briefs"],
  ["scorecards", "Scorecards"],
  ["papers", "Papers"]
];
function LibraryTab() {
  const api = useAppApi2();
  const apiRef = useRef2(api);
  apiRef.current = api;
  const requestId = useRef2(0);
  const [source, setSource] = useState2("all");
  const [query, setQuery] = useState2("");
  const [items, setItems] = useState2([]);
  const [selected, setSelected] = useState2(null);
  const [publicSafePreview, setPublicSafePreview] = useState2(false);
  const [content, setContent] = useState2(null);
  const [loading, setLoading] = useState2(false);
  const [error, setError] = useState2(null);
  const load = useCallback2(async () => {
    const [vault, legacy] = await Promise.allSettled([
      apiRef.current.get(`${API}/fusion/vault`),
      apiRef.current.get(`${API}/library`)
    ]);
    const documents = vault.status === "fulfilled" ? vault.value.items ?? [] : [];
    const scorecards = legacy.status === "fulfilled" ? (legacy.value.items ?? []).filter((item) => /scorecard/i.test(String(item.rel_path))).map((item) => ({ ...item, source: "scorecards", visibility: "Internal Only", legacy: true })) : [];
    setItems([...documents, ...scorecards]);
    setError([vault.status === "rejected" ? "Federated vault unavailable" : "", legacy.status === "rejected" ? "Scorecards unavailable" : ""].filter(Boolean).join(" \xB7 ") || null);
  }, []);
  useEffect2(() => {
    void load();
  }, [load]);
  const filtered = useMemo(() => items.filter((item) => (source === "all" || item.source === source) && `${item.title} ${item.rel_path} ${item.source}`.toLowerCase().includes(query.trim().toLowerCase())), [items, source, query]);
  async function inspect(item, redacted = publicSafePreview) {
    const id = ++requestId.current;
    setSelected(item);
    setLoading(true);
    setContent(null);
    try {
      let preview;
      if (item.legacy && !redacted) {
        const res = await api.get(`${API}/reports/content?path=${encodeURIComponent(item.rel_path)}`);
        preview = res.content ?? res.note ?? "Content unavailable";
      } else {
        const params = new URLSearchParams({ source: item.source, rel_path: item.rel_path });
        if (redacted) params.set("redacted", "1");
        const res = await api.get(`${API}/fusion/doc?${params}`);
        if (redacted && (res.redacted !== true || res.redacted_preview !== true)) {
          throw new Error("Public-safe preview unavailable.");
        }
        preview = res.content === null ? "PDF indexed on disk. Text preview unavailable." : res.content + (res.truncated ? "\n\n[Preview truncated]" : "");
      }
      if (id === requestId.current) setContent(preview);
    } catch (err) {
      if (id === requestId.current) {
        setContent(redacted ? "Public-safe preview unavailable." : err instanceof Error ? err.message : String(err));
      }
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }
  function togglePreview() {
    const redacted = !publicSafePreview;
    setPublicSafePreview(redacted);
    if (selected) void inspect(selected, redacted);
  }
  return /* @__PURE__ */ jsxs2("div", { className: "bb-stack", children: [
    /* @__PURE__ */ jsxs2("div", { className: "bb-between", children: [
      /* @__PURE__ */ jsx2("div", { className: "bb-row", children: sources.map(([key, label]) => /* @__PURE__ */ jsx2("button", { type: "button", className: `bb-chip ${source === key ? "active" : ""}`, "aria-pressed": source === key, onClick: () => setSource(key), children: label }, key)) }),
      /* @__PURE__ */ jsxs2("div", { className: "bb-row", children: [
        /* @__PURE__ */ jsx2("input", { className: "bb-input", "aria-label": "Search library", placeholder: "Search all sources\u2026", value: query, onChange: (e) => setQuery(e.target.value) }),
        /* @__PURE__ */ jsx2(Btn2, { onClick: () => void load(), children: "Refresh" })
      ] })
    ] }),
    error && /* @__PURE__ */ jsxs2(Card2, { children: [
      /* @__PURE__ */ jsx2(Badge2, { variant: "warn", children: "unavailable" }),
      " ",
      error
    ] }),
    /* @__PURE__ */ jsxs2("div", { className: "bb-split", children: [
      /* @__PURE__ */ jsxs2(Card2, { children: [
        /* @__PURE__ */ jsxs2(CardTitle2, { children: [
          "Documents (",
          filtered.length,
          ")"
        ] }),
        /* @__PURE__ */ jsx2("div", { className: "bb-document-list", children: filtered.map((item) => /* @__PURE__ */ jsxs2("button", { type: "button", className: `bb-list-item ${selected?.id === item.id ? "active" : ""}`, onClick: () => void inspect(item), children: [
          /* @__PURE__ */ jsxs2("div", { children: [
            /* @__PURE__ */ jsxs2("div", { className: "bb-mono bb-muted", children: [
              sources.find(([key]) => key === item.source)?.[1] ?? item.source,
              " \xB7 ",
              item.type
            ] }),
            /* @__PURE__ */ jsx2("strong", { children: item.title })
          ] }),
          /* @__PURE__ */ jsxs2("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsx2(Badge2, { variant: item.visibility === "Public-Safe" ? "ok" : "warn", children: item.visibility }),
            /* @__PURE__ */ jsx2(Badge2, { variant: "muted", children: fmtBytes(item.size_bytes) })
          ] })
        ] }, item.id)) }),
        filtered.length === 0 && /* @__PURE__ */ jsx2(EmptyState2, { title: "No matching documents" })
      ] }),
      /* @__PURE__ */ jsxs2(Card2, { children: [
        /* @__PURE__ */ jsxs2("div", { className: "bb-between", children: [
          /* @__PURE__ */ jsx2(CardTitle2, { children: selected?.title ?? "Document Reader" }),
          /* @__PURE__ */ jsx2("button", { type: "button", className: `bb-chip ${publicSafePreview ? "active" : ""}`, "aria-pressed": publicSafePreview, onClick: togglePreview, children: "Public-Safe Preview" })
        ] }),
        selected && /* @__PURE__ */ jsx2("div", { className: "bb-mono bb-muted", children: selected.rel_path }),
        !selected ? /* @__PURE__ */ jsx2(EmptyState2, { title: "Select a document" }) : loading ? /* @__PURE__ */ jsx2("p", { className: "bb-muted", children: "Loading document\u2026" }) : /* @__PURE__ */ jsx2("pre", { className: "bb-pre", children: content })
      ] })
    ] })
  ] });
}

// src/views/OverviewTab.tsx
import { Badge as Badge3, Btn as Btn3, Card as Card3, CardTitle as CardTitle3, EmptyState as EmptyState3, StatCard } from "@kirocrew/app-sdk/ui";
import { useCallback as useCallback3, useEffect as useEffect3, useRef as useRef3, useState as useState3 } from "react";
import { useAppApi as useAppApi3 } from "@kirocrew/app-sdk";
import { jsx as jsx3, jsxs as jsxs3 } from "react/jsx-runtime";
function OverviewTab({ data, fusion, busy, onSelectProject, onWorkerAction, onSwarmAction }) {
  const api = useAppApi3();
  const apiRef = useRef3(api);
  apiRef.current = api;
  const [adapters, setAdapters] = useState3(null);
  const loadAdapters = useCallback3(async () => {
    try {
      setAdapters(await apiRef.current.get(`${API}/fusion/adapters`));
    } catch {
      setAdapters(null);
    }
  }, []);
  useEffect3(() => {
    void loadAdapters();
  }, [loadAdapters]);
  const [showLogs, setShowLogs] = useState3(true);
  const swarm = data.live_swarm;
  const workerOnline = data.worker.state === "online";
  const genVal = swarm.current_generation != null && swarm.total_generations != null ? `${swarm.current_generation} / ${swarm.total_generations}` : `${data.generations.length} logged`;
  const tokVal = swarm.tokens_processed != null ? `${Number(swarm.tokens_processed).toLocaleString()} (${fmtNum(swarm.tokens_per_second)} tok/s)` : "unknown";
  const hwVal = swarm.m4_max_watts != null || swarm.peak_memory_mb != null ? `${fmtNum(swarm.m4_max_watts)} W \xB7 ${swarm.peak_memory_mb != null ? (swarm.peak_memory_mb / 1024).toFixed(1) : "unknown"} GB` : "unknown";
  return /* @__PURE__ */ jsxs3("div", { style: { display: "grid", gap: 14 }, children: [
    /* @__PURE__ */ jsxs3("div", { className: "bb-grid-2", children: [
      /* @__PURE__ */ jsxs3(Card3, { children: [
        /* @__PURE__ */ jsx3(CardTitle3, { children: "Unified Platform Co-Residency" }),
        /* @__PURE__ */ jsxs3("div", { className: "bb-status-grid", children: [
          [["Harkness Studio", "harkness_studio", 8420], ["MLX Daemon", "mlx_daemon", 8e3]].map(([label, key, port]) => /* @__PURE__ */ jsxs3("div", { className: "bb-between", children: [
            /* @__PURE__ */ jsxs3("span", { children: [
              label,
              " \xB7 :",
              port
            ] }),
            /* @__PURE__ */ jsx3(Badge3, { variant: fusion?.services?.[String(key)]?.status === "online" ? "ok" : "muted", children: fusion?.services?.[String(key)]?.status ?? "unknown" })
          ] }, String(key))),
          /* @__PURE__ */ jsxs3("div", { className: "bb-between", children: [
            /* @__PURE__ */ jsx3("span", { children: "OMLX \xB7 :8199" }),
            /* @__PURE__ */ jsxs3("span", { children: [
              /* @__PURE__ */ jsx3(Badge3, { variant: fusion?.local_models?.status === "online" ? "ok" : "muted", children: fusion?.local_models?.status ?? "unknown" }),
              " ",
              /* @__PURE__ */ jsxs3("span", { className: "bb-muted", children: [
                "\xB7 ",
                fusion?.local_models?.resident_routes == null ? "unknown routes" : `${fusion.local_models.resident_routes.length} ${fusion.local_models.resident_routes.length === 1 ? "route" : "routes"}`,
                " \xB7 ",
                fusion?.local_models?.total_resident_gb == null ? "unknown" : `${fmtNum(fusion.local_models.total_resident_gb)} GB`
              ] })
            ] })
          ] }),
          /* @__PURE__ */ jsxs3("div", { className: "bb-between", children: [
            /* @__PURE__ */ jsxs3("span", { children: [
              "MLX Worker \xB7 :",
              data.worker.port
            ] }),
            /* @__PURE__ */ jsx3(Badge3, { variant: workerOnline ? "ok" : "muted", children: data.worker.state })
          ] }),
          /* @__PURE__ */ jsxs3("div", { className: "bb-between", children: [
            /* @__PURE__ */ jsx3("span", { className: "bb-mono", children: "metal_lease.json" }),
            /* @__PURE__ */ jsx3(Badge3, { variant: fusion?.metal_lease ? "warn" : "muted", children: fusion?.metal_lease ? "available" : "unknown" })
          ] })
        ] }),
        /* @__PURE__ */ jsx3("div", { style: { marginTop: 12 }, children: /* @__PURE__ */ jsx3("a", { href: "/apps/local-models", children: "Open Local Models \u2197" }) })
      ] }),
      /* @__PURE__ */ jsxs3(Card3, { children: [
        /* @__PURE__ */ jsxs3("div", { className: "bb-between", children: [
          /* @__PURE__ */ jsx3(CardTitle3, { children: "Adapter Promotion Pipeline" }),
          /* @__PURE__ */ jsx3(Btn3, { onClick: () => void loadAdapters(), children: "Refresh" })
        ] }),
        /* @__PURE__ */ jsx3("div", { className: "bb-pipeline", children: [["_staging", adapters?.staging], ["ACTIVE", adapters?.active], ["_quarantine", adapters?.quarantine]].map(([label, value]) => /* @__PURE__ */ jsxs3("div", { className: "bb-pipeline-stage", children: [
          /* @__PURE__ */ jsx3("strong", { children: String(label) }),
          /* @__PURE__ */ jsx3("div", { className: "bb-mono bb-muted", children: value == null ? "unknown" : Array.isArray(value) ? value.length ? value.join(", ") : "empty" : typeof value === "object" ? JSON.stringify(value) : String(value) })
        ] }, String(label))) }),
        adapters?.serving_candidate && /* @__PURE__ */ jsxs3("div", { style: { marginTop: 10, display: "grid", gap: 4 }, children: [
          /* @__PURE__ */ jsx3("div", { children: /* @__PURE__ */ jsx3(Badge3, { variant: "ok", children: "Serving Candidate Ready" }) }),
          /* @__PURE__ */ jsxs3("div", { className: "bb-mono bb-muted", style: { fontSize: 12 }, children: [
            adapters.serving_candidate.adapter_name ?? "unknown adapter",
            " \xB7 ",
            adapters.serving_candidate.base_model ?? "unknown base model"
          ] }),
          adapters.serving_candidate.omlx_cli_hint && /* @__PURE__ */ jsx3("div", { className: "bb-mono bb-muted", style: { fontSize: 12 }, children: adapters.serving_candidate.omlx_cli_hint })
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsx3(Card3, { children: /* @__PURE__ */ jsxs3("div", { className: "bb-between", children: [
      /* @__PURE__ */ jsxs3("div", { children: [
        /* @__PURE__ */ jsx3(CardTitle3, { children: "Campaign & MLX Worker Controls" }),
        /* @__PURE__ */ jsxs3("div", { className: "bb-muted", children: [
          "Architecture: ",
          data.project?.base_architecture || "unknown",
          " \xB7 Disk views run offline; start MLX Worker (:",
          data.worker.port,
          ") for live Metal kernels & swarm runs."
        ] })
      ] }),
      /* @__PURE__ */ jsxs3("div", { className: "bb-row", children: [
        /* @__PURE__ */ jsx3(
          "select",
          {
            className: "bb-select",
            "aria-label": "Select campaign project",
            value: data.active_project,
            onChange: (e) => onSelectProject(e.target.value),
            disabled: !!busy,
            children: data.projects.map((p) => /* @__PURE__ */ jsxs3("option", { value: p.id, children: [
              p.name,
              " (",
              p.scorecards_count,
              " scorecards)"
            ] }, p.id))
          }
        ),
        workerOnline ? /* @__PURE__ */ jsx3(Btn3, { disabled: !!busy, onClick: () => onWorkerAction("stop"), children: busy === "worker:stop" ? "Stopping\u2026" : "Stop MLX Worker" }) : /* @__PURE__ */ jsx3(Btn3, { primary: true, disabled: !!busy || !data.worker.mlx_python_exists, onClick: () => onWorkerAction("start"), children: busy === "worker:start" ? "Starting\u2026" : "Start MLX Worker" }),
        workerOnline && (swarm.is_running ? /* @__PURE__ */ jsx3(Btn3, { disabled: !!busy, onClick: () => onSwarmAction("stop"), children: "Stop Swarm" }) : /* @__PURE__ */ jsx3(Btn3, { disabled: !!busy, onClick: () => onSwarmAction("start"), children: "Launch Swarm" }))
      ] })
    ] }) }),
    /* @__PURE__ */ jsxs3("div", { className: "bb-grid-4", children: [
      /* @__PURE__ */ jsx3(StatCard, { label: "Generations", value: genVal, accent: true }),
      /* @__PURE__ */ jsx3(StatCard, { label: "MLX Worker", value: `${data.worker.state} \xB7 :${data.worker.port}` }),
      /* @__PURE__ */ jsx3(StatCard, { label: "Swarm Telemetry", value: swarm.telemetry_available ? tokVal : "unknown" }),
      /* @__PURE__ */ jsx3(StatCard, { label: "Silicon / Runs", value: `${hwVal} \xB7 ${data.runs_count} runs` })
    ] }),
    /* @__PURE__ */ jsxs3(Card3, { children: [
      /* @__PURE__ */ jsxs3("div", { className: "bb-between", style: { marginBottom: 10 }, children: [
        /* @__PURE__ */ jsxs3("div", { children: [
          /* @__PURE__ */ jsx3(CardTitle3, { children: "Tournament Generation Ledger" }),
          /* @__PURE__ */ jsxs3("div", { className: "bb-muted", children: [
            "Disk-verified scorecards from outputs/",
            data.active_project,
            "/02_findings_and_evaluations/ \xB7 Gate: crowned = promoted, shielded = baseline retained (0.0% regression)"
          ] })
        ] }),
        /* @__PURE__ */ jsxs3(Badge3, { variant: "muted", children: [
          data.generations.length,
          " generations"
        ] })
      ] }),
      data.generations.length === 0 ? /* @__PURE__ */ jsx3(EmptyState3, { title: "No generation scorecards found", description: "Select another campaign or run an evaluation." }) : /* @__PURE__ */ jsx3("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs3("table", { className: "bb-table", children: [
        /* @__PURE__ */ jsx3("thead", { children: /* @__PURE__ */ jsxs3("tr", { children: [
          /* @__PURE__ */ jsx3("th", { children: "Gen" }),
          /* @__PURE__ */ jsx3("th", { children: "Suite" }),
          /* @__PURE__ */ jsx3("th", { children: "Candidate" }),
          /* @__PURE__ */ jsx3("th", { children: "Cohort" }),
          /* @__PURE__ */ jsx3("th", { children: "Base \u2192 Champ" }),
          /* @__PURE__ */ jsx3("th", { children: "Gate" })
        ] }) }),
        /* @__PURE__ */ jsx3("tbody", { children: data.generations.map((g) => /* @__PURE__ */ jsxs3("tr", { children: [
          /* @__PURE__ */ jsxs3("td", { className: "bb-mono", children: [
            "Gen ",
            g.generation
          ] }),
          /* @__PURE__ */ jsx3("td", { className: "bb-mono", children: String(g.target_suite).toUpperCase() }),
          /* @__PURE__ */ jsx3("td", { children: g.winning_candidate }),
          /* @__PURE__ */ jsx3("td", { className: "bb-mono", children: g.winning_cohort }),
          /* @__PURE__ */ jsxs3("td", { className: "bb-mono", children: [
            fmtPct(g.baseline_score),
            " \u2192 ",
            fmtPct(g.champion_score)
          ] }),
          /* @__PURE__ */ jsx3("td", { children: /* @__PURE__ */ jsx3(Badge3, { variant: g.promoted ? "ok" : "muted", children: g.promoted ? "crowned" : "shielded" }) })
        ] }, String(g.generation))) })
      ] }) })
    ] }),
    /* @__PURE__ */ jsxs3("div", { className: "bb-grid-2", children: [
      /* @__PURE__ */ jsxs3(Card3, { children: [
        /* @__PURE__ */ jsxs3("div", { className: "bb-between", style: { marginBottom: 10 }, children: [
          /* @__PURE__ */ jsxs3(CardTitle3, { children: [
            "Verified Flight Runs (",
            data.runs_count,
            ")"
          ] }),
          /* @__PURE__ */ jsx3(Badge3, { variant: "muted", children: "SQLite + Ledger" })
        ] }),
        data.recent_runs.length === 0 ? /* @__PURE__ */ jsx3(EmptyState3, { title: "No recorded flight runs" }) : /* @__PURE__ */ jsx3("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs3("table", { className: "bb-table", children: [
          /* @__PURE__ */ jsx3("thead", { children: /* @__PURE__ */ jsxs3("tr", { children: [
            /* @__PURE__ */ jsx3("th", { children: "Run" }),
            /* @__PURE__ */ jsx3("th", { children: "Type" }),
            /* @__PURE__ */ jsx3("th", { children: "Status" })
          ] }) }),
          /* @__PURE__ */ jsx3("tbody", { children: data.recent_runs.map((r) => /* @__PURE__ */ jsxs3("tr", { children: [
            /* @__PURE__ */ jsxs3("td", { children: [
              /* @__PURE__ */ jsx3("div", { children: r.name || r.run_id }),
              /* @__PURE__ */ jsx3("div", { className: "bb-mono bb-muted", children: r.run_id })
            ] }),
            /* @__PURE__ */ jsx3("td", { className: "bb-mono", children: r.type || "unknown" }),
            /* @__PURE__ */ jsx3("td", { children: /* @__PURE__ */ jsx3(Badge3, { variant: r.status === "COMPLETED" || r.status === "PROMOTED" ? "ok" : "muted", children: r.status || "unknown" }) })
          ] }, String(r.run_id))) })
        ] }) })
      ] }),
      /* @__PURE__ */ jsxs3(Card3, { children: [
        /* @__PURE__ */ jsxs3("div", { className: "bb-between", style: { marginBottom: 10 }, children: [
          /* @__PURE__ */ jsx3(CardTitle3, { children: "Live Activity Log" }),
          /* @__PURE__ */ jsx3(Btn3, { onClick: () => setShowLogs((v) => !v), children: showLogs ? "Hide" : "Show" })
        ] }),
        showLogs && /* @__PURE__ */ jsx3("pre", { className: "bb-pre", children: data.logs.length > 0 ? data.logs.slice(-40).join("\n") : "No active log lines recorded." })
      ] })
    ] })
  ] });
}

// src/views/StorageTab.tsx
import { useAppApi as useAppApi4 } from "@kirocrew/app-sdk";
import { Badge as Badge4, Btn as Btn4, Card as Card4, CardTitle as CardTitle4, EmptyState as EmptyState4 } from "@kirocrew/app-sdk/ui";
import { useCallback as useCallback4, useEffect as useEffect4, useRef as useRef4, useState as useState4 } from "react";
import { Fragment, jsx as jsx4, jsxs as jsxs4 } from "react/jsx-runtime";
function StorageTab() {
  const api = useAppApi4();
  const apiRef = useRef4(api);
  apiRef.current = api;
  const [fusion, setFusion] = useState4(null);
  const [harness, setHarness] = useState4(null);
  const [leaseMessage, setLeaseMessage] = useState4(null);
  const [unloadResult, setUnloadResult] = useState4(null);
  const [unloadError, setUnloadError] = useState4(null);
  const [breakdown, setBreakdown] = useState4(null);
  const [diag, setDiag] = useState4(null);
  const [dryRunResult, setDryRunResult] = useState4(null);
  const [busy, setBusy] = useState4(false);
  const [error, setError] = useState4(null);
  const load = useCallback4(async () => {
    try {
      const client = apiRef.current;
      const [st, dg] = await Promise.all([
        client.get(`${API}/storage/breakdown`),
        client.get(`${API}/diagnostics`)
      ]);
      const [fs, hs] = await Promise.allSettled([client.get(`${API}/fusion/status`), client.get(`${API}/fusion/harness_storage`)]);
      setFusion(fs.status === "fulfilled" ? fs.value : null);
      setHarness(hs.status === "fulfilled" ? hs.value : null);
      setBreakdown(st);
      setDiag(dg);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }, []);
  useEffect4(() => {
    void load();
  }, [load]);
  async function runPrune(dryRun) {
    setBusy(true);
    setError(null);
    try {
      const res = await api.post(`${API}/storage/prune`, { targets: ["caches", "tmp"], dry_run: dryRun });
      setDryRunResult(res);
      if (!dryRun) await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }
  async function releaseLease() {
    if (!window.confirm("Request release of this stale Metal lease? The gateway will verify that release is safe.")) return;
    setBusy(true);
    setLeaseMessage(null);
    try {
      const res = await api.post(`${API}/fusion/lease/release`, { confirm_stale: true });
      setLeaseMessage(res.status);
      await load();
    } catch (err) {
      setLeaseMessage(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }
  async function unloadIdle() {
    if (!window.confirm("Unload idle oMLX routes? Routes with active requests will be skipped.")) return;
    setBusy(true);
    setUnloadResult(null);
    setUnloadError(null);
    try {
      const res = await api.post(`${API}/fusion/local_models/unload_idle`, { confirm_idle: true });
      setUnloadResult(res);
      await load();
    } catch (err) {
      setUnloadError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }
  const detail = diag?.worker?.state === "online" ? diag.worker.detail : null;
  const active = typeof detail?.mlx_active_gb === "number" ? detail.mlx_active_gb : null;
  const resident = fusion?.local_models?.total_resident_gb ?? null;
  const routes = fusion?.local_models?.resident_routes;
  const dirs = breakdown?.directories ?? [];
  const totalBytes = Number(breakdown?.total_bytes || 0) || 1;
  return /* @__PURE__ */ jsxs4("div", { style: { display: "grid", gap: 14 }, children: [
    error && /* @__PURE__ */ jsxs4(Card4, { children: [
      /* @__PURE__ */ jsx4(Badge4, { variant: "warn", children: "error" }),
      " ",
      error
    ] }),
    /* @__PURE__ */ jsxs4("div", { className: "bb-grid-2", children: [
      /* @__PURE__ */ jsxs4(Card4, { children: [
        /* @__PURE__ */ jsx4(CardTitle4, { children: "128 GB Unified Memory Co-Residency" }),
        /* @__PURE__ */ jsx4("div", { className: "bb-muted", children: "Plane 2 active Metal memory and oMLX resident memory each shown against 128 GB. Other processes and available headroom are unknown." }),
        [["Plane 2 active", active], ["oMLX :8199 resident", resident]].map(([label, value]) => /* @__PURE__ */ jsxs4("div", { children: [
          /* @__PURE__ */ jsxs4("div", { className: "bb-mono", style: { marginTop: 10 }, children: [
            label,
            ": ",
            value == null ? "unknown" : `${fmtNum(Number(value), 2)} GB`,
            " / 128 GB"
          ] }),
          /* @__PURE__ */ jsx4("div", { className: "bb-memory", role: "img", "aria-label": `${label}: ${value == null ? "unknown" : `${value} GB`} out of 128 GB`, style: { margin: "5px 0 8px" }, children: /* @__PURE__ */ jsx4("div", { className: "bb-memory-fill", style: { width: `${value == null ? 0 : Math.min(100, Math.max(0, Number(value) / 128 * 100))}%` } }) })
        ] }, String(label))),
        /* @__PURE__ */ jsxs4("div", { className: "bb-mono bb-muted", children: [
          "Plane 2 PID ",
          diag?.worker?.pid ?? "unknown",
          " \xB7 Cache ",
          fmtNum(detail?.mlx_cache_gb, 2),
          " GB \xB7 Peak ",
          fmtNum(detail?.mlx_peak_gb, 2),
          " GB \xB7 RSS ",
          fmtNum(detail?.process_rss_mb, 1),
          " MB"
        ] }),
        resident != null && resident > 40 && /* @__PURE__ */ jsx4("div", { className: "bb-warning", style: { marginTop: 10 }, children: "oMLX resident memory exceeds 40 GB. Check memory before heavy MLX runs." }),
        /* @__PURE__ */ jsxs4("div", { style: { marginTop: 12 }, children: [
          /* @__PURE__ */ jsx4("strong", { children: "Loaded :8199 routes" }),
          routes == null ? /* @__PURE__ */ jsx4("div", { className: "bb-muted", children: "unknown" }) : routes.length === 0 ? /* @__PURE__ */ jsx4("div", { className: "bb-muted", children: "No resident routes" }) : /* @__PURE__ */ jsx4("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs4("table", { className: "bb-table", children: [
            /* @__PURE__ */ jsx4("thead", { children: /* @__PURE__ */ jsxs4("tr", { children: [
              /* @__PURE__ */ jsx4("th", { children: "Route" }),
              /* @__PURE__ */ jsx4("th", { children: "Size" }),
              /* @__PURE__ */ jsx4("th", { children: "Active requests" })
            ] }) }),
            /* @__PURE__ */ jsx4("tbody", { children: routes.map((route) => /* @__PURE__ */ jsxs4("tr", { children: [
              /* @__PURE__ */ jsx4("td", { className: "bb-mono", children: route.id }),
              /* @__PURE__ */ jsx4("td", { children: route.size_gb == null ? "unknown" : `${fmtNum(route.size_gb, 2)} GB` }),
              /* @__PURE__ */ jsx4("td", { children: route.active_requests ?? "unknown" })
            ] }, route.id)) })
          ] }) })
        ] }),
        /* @__PURE__ */ jsxs4("div", { className: "bb-row", style: { marginTop: 12 }, children: [
          /* @__PURE__ */ jsx4("a", { href: "/apps/local-models", children: "Open Local Models \u2197" }),
          /* @__PURE__ */ jsx4(Btn4, { disabled: busy, onClick: () => void unloadIdle(), children: "Unload Idle oMLX Routes\u2026" })
        ] }),
        unloadResult && /* @__PURE__ */ jsxs4("div", { role: "status", className: "bb-muted", style: { marginTop: 10 }, children: [
          unloadResult.ok ? "Unload request completed." : "Unload request reported errors.",
          " Unloaded: ",
          unloadResult.unloaded.length ? unloadResult.unloaded.join(", ") : "none",
          " \xB7 Skipped busy: ",
          unloadResult.skipped_busy.length ? unloadResult.skipped_busy.join(", ") : "none",
          unloadResult.errors.length > 0 && /* @__PURE__ */ jsxs4(Fragment, { children: [
            " \xB7 Errors: ",
            JSON.stringify(unloadResult.errors)
          ] })
        ] }),
        unloadError && /* @__PURE__ */ jsx4("div", { role: "alert", className: "bb-warning", style: { marginTop: 10 }, children: unloadError })
      ] }),
      /* @__PURE__ */ jsxs4(Card4, { children: [
        /* @__PURE__ */ jsxs4("div", { className: "bb-between", children: [
          /* @__PURE__ */ jsx4(CardTitle4, { children: "metal_lease.json Inspector" }),
          /* @__PURE__ */ jsx4(Btn4, { disabled: busy || !fusion?.metal_lease, onClick: () => void releaseLease(), children: "Release Stale Lease\u2026" })
        ] }),
        /* @__PURE__ */ jsx4("div", { className: "bb-muted", children: "The gateway verifies staleness before release." }),
        /* @__PURE__ */ jsx4("pre", { className: "bb-pre", children: fusion?.metal_lease ? JSON.stringify(fusion.metal_lease, null, 2) : "unknown" }),
        leaseMessage && /* @__PURE__ */ jsx4("div", { role: "status", className: "bb-muted", children: leaseMessage })
      ] })
    ] }),
    /* @__PURE__ */ jsxs4("div", { className: "bb-grid-2", children: [
      /* @__PURE__ */ jsxs4(Card4, { children: [
        /* @__PURE__ */ jsx4(CardTitle4, { children: "~/.harness/ Storage \xB7 Read Only" }),
        !harness ? /* @__PURE__ */ jsx4(EmptyState4, { title: "Harness storage unavailable" }) : /* @__PURE__ */ jsx4("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs4("table", { className: "bb-table", children: [
          /* @__PURE__ */ jsx4("thead", { children: /* @__PURE__ */ jsxs4("tr", { children: [
            /* @__PURE__ */ jsx4("th", { children: "Entry" }),
            /* @__PURE__ */ jsx4("th", { children: "Status" }),
            /* @__PURE__ */ jsx4("th", { children: "Entries" }),
            /* @__PURE__ */ jsx4("th", { children: "Size" })
          ] }) }),
          /* @__PURE__ */ jsx4("tbody", { children: harness.entries.map((entry) => /* @__PURE__ */ jsxs4("tr", { children: [
            /* @__PURE__ */ jsx4("td", { className: "bb-mono", children: entry.name }),
            /* @__PURE__ */ jsx4("td", { children: entry.status }),
            /* @__PURE__ */ jsx4("td", { children: entry.entry_count ?? "unknown" }),
            /* @__PURE__ */ jsx4("td", { children: fmtBytes(entry.size_bytes) })
          ] }, entry.name)) })
        ] }) })
      ] }),
      /* @__PURE__ */ jsxs4(Card4, { children: [
        /* @__PURE__ */ jsxs4("div", { className: "bb-between", style: { marginBottom: 10 }, children: [
          /* @__PURE__ */ jsxs4("div", { children: [
            /* @__PURE__ */ jsx4(CardTitle4, { children: "Engine Disk Footprint" }),
            /* @__PURE__ */ jsxs4("div", { className: "bb-mono bb-muted", children: [
              "Total: ",
              fmtBytes(breakdown?.total_bytes)
            ] })
          ] }),
          /* @__PURE__ */ jsx4(Btn4, { onClick: () => void load(), children: "Refresh" })
        ] }),
        dirs.length === 0 ? /* @__PURE__ */ jsx4(EmptyState4, { title: "Storage breakdown unavailable" }) : /* @__PURE__ */ jsx4("div", { style: { display: "grid", gap: 8 }, children: dirs.map((d) => /* @__PURE__ */ jsxs4("div", { style: { display: "grid", gap: 4 }, children: [
          /* @__PURE__ */ jsxs4("div", { className: "bb-between", style: { fontSize: 12 }, children: [
            /* @__PURE__ */ jsxs4("span", { className: "bb-mono", children: [
              d.name,
              "/ ",
              d.is_symlink ? "(symlink)" : ""
            ] }),
            /* @__PURE__ */ jsx4("span", { className: "bb-mono", children: fmtBytes(d.size_bytes) })
          ] }),
          /* @__PURE__ */ jsx4("div", { className: "bb-bar-track", children: /* @__PURE__ */ jsx4(
            "div",
            {
              className: "bb-bar-fill",
              style: { width: `${Math.max(2, Number(d.size_bytes || 0) / totalBytes * 100)}%` }
            }
          ) })
        ] }, d.name)) })
      ] }),
      /* @__PURE__ */ jsxs4("div", { style: { display: "grid", gap: 14 }, children: [
        /* @__PURE__ */ jsxs4(Card4, { children: [
          /* @__PURE__ */ jsx4(CardTitle4, { children: "Safe Prune (Caches & Temp Only)" }),
          /* @__PURE__ */ jsx4("div", { className: "bb-muted", style: { margin: "6px 0 12px" }, children: "Targets __pycache__, .pytest_cache, and outputs/tmp*. Never deletes models, papers, ledger, or docs." }),
          /* @__PURE__ */ jsxs4("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsx4(Btn4, { disabled: busy, onClick: () => void runPrune(true), children: "Preview Dry-Run" }),
            /* @__PURE__ */ jsx4(
              Btn4,
              {
                primary: true,
                disabled: busy || !dryRunResult || dryRunResult.count === 0 || !dryRunResult.dry_run,
                onClick: () => void runPrune(false),
                children: "Confirm Prune"
              }
            )
          ] }),
          dryRunResult && /* @__PURE__ */ jsxs4("div", { className: "bb-mono", style: { marginTop: 10, fontSize: 12 }, children: [
            dryRunResult.dry_run ? "Preview: " : "Pruned: ",
            dryRunResult.count,
            " items (",
            fmtBytes(dryRunResult.reclaimable_bytes),
            ")"
          ] })
        ] }),
        /* @__PURE__ */ jsxs4(Card4, { children: [
          /* @__PURE__ */ jsx4(CardTitle4, { children: "Runtime Diagnostics" }),
          !diag ? /* @__PURE__ */ jsx4(EmptyState4, { title: "Diagnostics unavailable" }) : /* @__PURE__ */ jsxs4("div", { style: { display: "grid", gap: 6, marginTop: 8, fontSize: 12 }, children: [
            /* @__PURE__ */ jsxs4("div", { children: [
              /* @__PURE__ */ jsx4("strong", { children: "Engine root:" }),
              " ",
              /* @__PURE__ */ jsx4("span", { className: "bb-mono", children: diag.engine_root }),
              " (",
              diag.engine_root_exists ? "ok" : "missing",
              ")"
            ] }),
            /* @__PURE__ */ jsxs4("div", { children: [
              /* @__PURE__ */ jsx4("strong", { children: "MLX Python:" }),
              " ",
              /* @__PURE__ */ jsx4("span", { className: "bb-mono", children: diag.mlx_python || "unknown" }),
              " (",
              diag.mlx_python_exists ? "ok" : "missing",
              ")"
            ] }),
            /* @__PURE__ */ jsxs4("div", { children: [
              /* @__PURE__ */ jsx4("strong", { children: "Worker target:" }),
              " ",
              /* @__PURE__ */ jsxs4("span", { className: "bb-mono", children: [
                diag.worker_host,
                ":",
                diag.worker_port
              ] }),
              " (",
              diag.worker?.state || "unknown",
              diag.worker?.pid ? ` \xB7 PID ${diag.worker.pid}` : "",
              ")"
            ] }),
            diag.worker?.state === "online" && diag.worker?.detail && /* @__PURE__ */ jsxs4("div", { className: "bb-mono bb-muted", children: [
              "MLX Active: ",
              diag.worker.detail.mlx_active_gb ?? "unknown",
              " GB \xB7 Cache: ",
              diag.worker.detail.mlx_cache_gb ?? "unknown",
              " GB \xB7 Peak: ",
              diag.worker.detail.mlx_peak_gb ?? "unknown",
              " GB \xB7 RSS: ",
              diag.worker.detail.process_rss_mb ?? "unknown",
              " MB"
            ] }),
            /* @__PURE__ */ jsxs4("div", { children: [
              /* @__PURE__ */ jsx4("strong", { children: "Config source:" }),
              " ",
              /* @__PURE__ */ jsx4("span", { className: "bb-mono", children: diag.config_source })
            ] }),
            /* @__PURE__ */ jsx4("div", { className: "bb-muted", children: "Precedence: env vars > data/config.json > ~/.config/bender-bench/config.json > bundled ./engine" })
          ] })
        ] })
      ] })
    ] })
  ] });
}

// src/views/WeightLabTab.tsx
import { useAppApi as useAppApi5 } from "@kirocrew/app-sdk";
import { Badge as Badge5, Btn as Btn5, Card as Card5, CardTitle as CardTitle5, EmptyState as EmptyState5 } from "@kirocrew/app-sdk/ui";
import { useCallback as useCallback5, useEffect as useEffect5, useRef as useRef5, useState as useState5 } from "react";
import { jsx as jsx5, jsxs as jsxs5 } from "react/jsx-runtime";
var COHORT_HINTS = {
  pure_svd: "Truncates the plastic tail of the SVD spectrum with Smooth Tanh windowing.",
  pure_dual: "Bilinear Procrustes (Q = U V^T) alignment across attention and MLP circuits.",
  pure_graft: "128-neuron Sinkhorn Optimal Transport skill graft onto the target basis.",
  hybrid: "Nullspace-projected hybrid crossover preserving anchor orthogonal directions."
};
function WeightLabTab({ workerOnline, onOpenStorage }) {
  const api = useAppApi5();
  const apiRef = useRef5(api);
  apiRef.current = api;
  const [models, setModels] = useState5([]);
  const [project, setProject] = useState5("qwen2");
  const [cohort, setCohort] = useState5("pure_svd");
  const [layer, setLayer] = useState5(7);
  const [moduleName, setModuleName] = useState5("mlp.down_proj");
  const [alpha, setAlpha] = useState5(5e-4);
  const [rank, setRank] = useState5(16);
  const [nullspace, setNullspace] = useState5(true);
  const [storageMode, setStorageMode] = useState5("bf16_residual");
  const [busy, setBusy] = useState5(false);
  const [preflight, setPreflight] = useState5(null);
  const [result, setResult] = useState5(null);
  const [error, setError] = useState5(null);
  const loadModels = useCallback5(async () => {
    try {
      const res = await apiRef.current.get(`${API}/models`);
      setModels(res?.models ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }, []);
  useEffect5(() => {
    void loadModels();
  }, [loadModels]);
  async function runPreflight() {
    setBusy(true);
    setError(null);
    setPreflight(null);
    try {
      const selected2 = models.find((m) => m.resolved_path === project);
      setPreflight(await api.post(`${API}/preflight/safetensors`, { model_id: selected2?.id ?? project, model_path: selected2?.resolved_path }));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }
  async function executeKernel() {
    setBusy(true);
    setError(null);
    try {
      const res = await api.post(`${API}/mlx/spectrum`, {
        project: models.find((m) => m.resolved_path === project)?.id ?? project,
        model_path: models.find((m) => m.resolved_path === project)?.resolved_path,
        cohort,
        layer,
        module: moduleName,
        alpha,
        rank,
        nullspace,
        storage_mode: storageMode
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setResult(null);
    } finally {
      setBusy(false);
    }
  }
  const selected = models.find((m) => m.resolved_path === project);
  const headroom = preflight?.headroom_gb;
  const estimate = preflight?.estimated_metal_gb ?? selected?.estimated_metal_gb;
  const sv = result?.top_singular_values ?? [];
  const maxSv = Math.max(...sv, 1e-6);
  return /* @__PURE__ */ jsxs5("div", { style: { display: "grid", gap: 14 }, children: [
    /* @__PURE__ */ jsxs5(Card5, { children: [
      /* @__PURE__ */ jsxs5("div", { className: "bb-between", style: { marginBottom: 10 }, children: [
        /* @__PURE__ */ jsxs5(CardTitle5, { children: [
          "Local Model Store Inventory (",
          models.length,
          ")"
        ] }),
        /* @__PURE__ */ jsx5(Btn5, { onClick: () => void loadModels(), children: "Refresh" })
      ] }),
      models.length === 0 ? /* @__PURE__ */ jsx5(EmptyState5, { title: "No local model directories found" }) : /* @__PURE__ */ jsx5("div", { className: "bb-grid-2", children: models.map((m) => /* @__PURE__ */ jsxs5(
        "div",
        {
          style: {
            border: "1px solid var(--border, rgba(128,128,128,0.22))",
            borderRadius: 10,
            padding: 12,
            display: "grid",
            gap: 6
          },
          children: [
            /* @__PURE__ */ jsxs5("div", { className: "bb-between", children: [
              /* @__PURE__ */ jsx5("strong", { children: m.id }),
              /* @__PURE__ */ jsxs5("div", { className: "bb-row", children: [
                /* @__PURE__ */ jsx5(Badge5, { variant: "muted", children: m.architecture ?? "unknown" }),
                /* @__PURE__ */ jsx5(Badge5, { variant: "muted", children: m.quantized == null ? "quantization unknown" : m.quantized ? "quantized" : "unquantized" }),
                /* @__PURE__ */ jsx5(Badge5, { variant: m.weights_status === "weights_ready" ? "ok" : "warn", children: m.weights_status })
              ] })
            ] }),
            /* @__PURE__ */ jsxs5("div", { className: "bb-mono bb-muted", children: [
              m.source,
              " \xB7 ",
              m.model_type,
              " \xB7 estimated Metal ",
              fmtNum(m.estimated_metal_gb, 2),
              " GB \xB7 ",
              m.num_hidden_layers ?? "?",
              "L \xB7 dim ",
              m.hidden_size ?? "?",
              " \xB7 ",
              fmtBytes(m.size_bytes)
            ] }),
            /* @__PURE__ */ jsx5("div", { className: "bb-mono bb-muted", children: m.resolved_path })
          ]
        },
        m.resolved_path
      )) })
    ] }),
    /* @__PURE__ */ jsxs5("div", { className: "bb-split", children: [
      /* @__PURE__ */ jsxs5(Card5, { children: [
        /* @__PURE__ */ jsx5(CardTitle5, { children: "Physical Tensor Kernel Runner" }),
        /* @__PURE__ */ jsx5("div", { className: "bb-muted", style: { marginBottom: 12 }, children: "Slices physical safetensors shards on Apple Silicon Metal. Returns HTTP 422 if weights are absent on disk." }),
        /* @__PURE__ */ jsxs5("div", { style: { display: "grid", gap: 10 }, children: [
          /* @__PURE__ */ jsxs5("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Target Weight Source",
            /* @__PURE__ */ jsxs5("select", { className: "bb-select", value: project, onChange: (e) => {
              setProject(e.target.value);
              setPreflight(null);
              setResult(null);
              setError(null);
            }, children: [
              /* @__PURE__ */ jsx5("option", { value: "qwen2", children: "qwen2 (configured worker default)" }),
              models.map((m) => /* @__PURE__ */ jsxs5("option", { value: m.resolved_path, children: [
                m.id,
                " \xB7 ",
                m.source,
                " \xB7 ",
                m.weights_status
              ] }, m.resolved_path)),
              /* @__PURE__ */ jsx5("option", { value: "proto", children: "Proto Nemotron 3.5" }),
              /* @__PURE__ */ jsx5("option", { value: "jimmy", children: "Jimmy Gemma-4" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs5("div", { className: "bb-notice", children: [
            "Estimated Metal: ",
            fmtNum(estimate, 2),
            " GB \xB7 Headroom: ",
            fmtNum(headroom, 2),
            " GB ",
            /* @__PURE__ */ jsx5("span", { className: "bb-muted", children: "(serialized weights baseline; excludes runtime overhead)" }),
            estimate != null && headroom != null && estimate > headroom && /* @__PURE__ */ jsx5("div", { className: "bb-warning", children: "Estimated footprint exceeds reported headroom." })
          ] }),
          /* @__PURE__ */ jsx5(Btn5, { disabled: busy || !workerOnline, onClick: () => void runPreflight(), children: "Preflight Check" }),
          preflight && /* @__PURE__ */ jsxs5("div", { className: "bb-notice", children: [
            /* @__PURE__ */ jsxs5("div", { className: "bb-between", children: [
              /* @__PURE__ */ jsxs5(Badge5, { variant: preflight.ok ? "ok" : "warn", children: [
                "Preflight \xB7 ",
                preflight.status ?? "unknown"
              ] }),
              !preflight.ok && onOpenStorage && /* @__PURE__ */ jsx5(Btn5, { onClick: onOpenStorage, children: "Open Storage & Health" })
            ] }),
            !preflight.ok && /* @__PURE__ */ jsx5("p", { className: "bb-muted", children: "Inspect the model shards and memory headroom before running a kernel." }),
            /* @__PURE__ */ jsx5("pre", { className: "bb-pre", children: JSON.stringify(preflight, null, 2) })
          ] }),
          /* @__PURE__ */ jsxs5("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Operator Cohort",
            /* @__PURE__ */ jsxs5("select", { className: "bb-select", value: cohort, onChange: (e) => setCohort(e.target.value), children: [
              /* @__PURE__ */ jsx5("option", { value: "pure_svd", children: "Cohort 1: Plastic Tail SVD" }),
              /* @__PURE__ */ jsx5("option", { value: "pure_dual", children: "Cohort 2: Bilinear Procrustes" }),
              /* @__PURE__ */ jsx5("option", { value: "pure_graft", children: "Cohort 3: Subspace Blue \xB7 Optimal Transport Graft" }),
              /* @__PURE__ */ jsx5("option", { value: "hybrid", children: "Cohort 4: Hybrid Nullspace" })
            ] }),
            /* @__PURE__ */ jsx5("span", { className: "bb-muted", children: COHORT_HINTS[cohort] })
          ] }),
          /* @__PURE__ */ jsxs5("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsxs5("label", { style: { display: "grid", gap: 4, fontSize: 12, flex: 1 }, children: [
              "Layer",
              /* @__PURE__ */ jsx5(
                "input",
                {
                  className: "bb-input bb-mono",
                  type: "number",
                  min: 0,
                  max: Math.max(0, Number(models.find((m) => project.includes(String(m.id).split("-")[0]))?.num_hidden_layers ?? 52) - 1),
                  value: layer,
                  onChange: (e) => setLayer(Number(e.target.value) || 0)
                }
              )
            ] }),
            /* @__PURE__ */ jsxs5("label", { style: { display: "grid", gap: 4, fontSize: 12, flex: 1 }, children: [
              "Rank k",
              /* @__PURE__ */ jsx5(
                "input",
                {
                  className: "bb-input bb-mono",
                  type: "number",
                  min: 1,
                  max: 64,
                  value: rank,
                  onChange: (e) => setRank(Number(e.target.value) || 1)
                }
              )
            ] })
          ] }),
          /* @__PURE__ */ jsxs5("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Module",
            /* @__PURE__ */ jsxs5("select", { className: "bb-select", value: moduleName, onChange: (e) => setModuleName(e.target.value), children: [
              /* @__PURE__ */ jsx5("option", { value: "mlp.down_proj", children: "mlp.down_proj" }),
              /* @__PURE__ */ jsx5("option", { value: "self_attn.o_proj", children: "self_attn.o_proj" }),
              /* @__PURE__ */ jsx5("option", { value: "mixer.shared_experts.down_proj", children: "mixer.shared_experts.down_proj" }),
              /* @__PURE__ */ jsx5("option", { value: "mixer.o_proj", children: "mixer.o_proj" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs5("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Alpha (",
            alpha,
            ")",
            /* @__PURE__ */ jsx5(
              "input",
              {
                type: "range",
                min: 1e-4,
                max: 0.01,
                step: 1e-4,
                value: alpha,
                onChange: (e) => setAlpha(Number(e.target.value))
              }
            ),
            /* @__PURE__ */ jsxs5("div", { className: "bb-row", children: [
              /* @__PURE__ */ jsx5(Btn5, { onClick: () => setAlpha(5e-4), children: "0.0005 Conservative" }),
              /* @__PURE__ */ jsx5(Btn5, { onClick: () => setAlpha(2e-3), children: "0.002 Balanced" }),
              /* @__PURE__ */ jsx5(Btn5, { onClick: () => setAlpha(8e-3), children: "0.008 Aggressive" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs5("label", { className: "bb-row", style: { fontSize: 12 }, children: [
            /* @__PURE__ */ jsx5("input", { type: "checkbox", checked: nullspace, onChange: (e) => setNullspace(e.target.checked) }),
            "Orthogonal Nullspace Projection"
          ] }),
          /* @__PURE__ */ jsxs5("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Storage Mode",
            /* @__PURE__ */ jsxs5("select", { className: "bb-select", value: storageMode, onChange: (e) => setStorageMode(e.target.value), children: [
              /* @__PURE__ */ jsx5("option", { value: "bf16_residual", children: "BF16 Residual Adapter (Recommended)" }),
              /* @__PURE__ */ jsx5("option", { value: "bf16_lowrank_residual", children: "BF16 Low-Rank Residual (Compact)" }),
              /* @__PURE__ */ jsx5("option", { value: "baked_bf16", children: "Baked BF16" }),
              /* @__PURE__ */ jsx5("option", { value: "requant_4bit", children: "4-Bit Requantized" })
            ] })
          ] }),
          /* @__PURE__ */ jsx5(Btn5, { primary: true, disabled: busy || !workerOnline, onClick: () => void executeKernel(), children: busy ? "Computing SVD\u2026" : workerOnline ? "Execute Physical MLX Kernel" : "Start MLX Worker in Overview" })
        ] })
      ] }),
      /* @__PURE__ */ jsxs5(Card5, { children: [
        /* @__PURE__ */ jsx5(CardTitle5, { children: "Singular Spectrum & Tensor Readout" }),
        error && /* @__PURE__ */ jsxs5(
          "div",
          {
            style: {
              marginTop: 10,
              padding: 12,
              borderRadius: 10,
              background: "rgba(184, 98, 59, 0.08)",
              border: "1px solid #b8623b",
              display: "grid",
              gap: 8
            },
            children: [
              /* @__PURE__ */ jsxs5("div", { className: "bb-between", children: [
                /* @__PURE__ */ jsx5(Badge5, { variant: "warn", children: error.includes("409") || error.includes("kernel_busy") ? "409 \xB7 Resource busy" : error.includes("422") || error.includes("weights_unavailable") || error.includes("non_finite") ? "422 \xB7 Preflight or weights" : "Request error" }),
                onOpenStorage && /* @__PURE__ */ jsx5(Btn5, { onClick: onOpenStorage, children: "Open Storage & Health" })
              ] }),
              /* @__PURE__ */ jsx5("div", { className: "bb-mono", style: { fontSize: 12 }, children: error }),
              /* @__PURE__ */ jsx5("div", { className: "bb-muted", children: "Check model shards and available memory; if a lease is blocking work, inspect its holder in Storage & Health." })
            ]
          }
        ),
        !result && !error && /* @__PURE__ */ jsx5(
          EmptyState5,
          {
            title: workerOnline ? "Ready to slice physical weights" : "MLX Worker offline",
            description: workerOnline ? "Run a kernel on qwen2-0.5b-abliterated or another local checkpoint." : "Start the MLX Worker from Overview to slice tensors on Metal."
          }
        ),
        result && /* @__PURE__ */ jsxs5("div", { style: { display: "grid", gap: 12, marginTop: 10 }, children: [
          /* @__PURE__ */ jsxs5("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsxs5(Badge5, { variant: "ok", children: [
              fmtNum(result.latency_ms, 2),
              " ms"
            ] }),
            /* @__PURE__ */ jsxs5(Badge5, { variant: "muted", children: [
              "Shape [",
              (result.tensor_shape || []).join(" \xD7 "),
              "]"
            ] }),
            /* @__PURE__ */ jsxs5(Badge5, { variant: "muted", children: [
              "\u2016\u0394W\u2016_F ",
              fmtNum(result.frobenius_norm, 6)
            ] }),
            /* @__PURE__ */ jsxs5(Badge5, { variant: "muted", children: [
              "Retained ",
              fmtNum(result.retained_energy_pct, 2),
              "%"
            ] }),
            /* @__PURE__ */ jsxs5(Badge5, { variant: "muted", children: [
              "BF16 drift ",
              result.bf16_drift_pct == null ? "unknown" : `${fmtNum(result.bf16_drift_pct, 6)}%`
            ] }),
            /* @__PURE__ */ jsxs5(Badge5, { variant: "muted", children: [
              "Adapter overhead ",
              result.adapter_overhead_kb == null ? "unknown" : `${fmtNum(result.adapter_overhead_kb, 2)} KB`
            ] }),
            /* @__PURE__ */ jsxs5(Badge5, { variant: "muted", children: [
              "Compression ratio ",
              result.compression_ratio == null ? "unknown" : fmtNum(result.compression_ratio, 2)
            ] }),
            /* @__PURE__ */ jsxs5(Badge5, { variant: "muted", children: [
              "Signal survival cosine ",
              fmtNum(result.signal_survival_cos, 6)
            ] }),
            /* @__PURE__ */ jsxs5(Badge5, { variant: "muted", children: [
              "Predicted anchor drift ",
              fmtNum(result.predicted_anchor_drift_pct, 6),
              "%"
            ] }),
            result.rank_preserved != null && /* @__PURE__ */ jsxs5(
              "span",
              {
                className: "bb-mono",
                style: {
                  fontSize: 11,
                  padding: "2px 8px",
                  borderRadius: 999,
                  border: "1px solid #4a6785",
                  color: "#4a6785"
                },
                children: [
                  "Nullspace cutoff k_r=",
                  result.rank_preserved
                ]
              }
            )
          ] }),
          /* @__PURE__ */ jsx5("div", { style: { display: "grid", gap: 6 }, children: sv.map((val, idx) => /* @__PURE__ */ jsxs5("div", { className: "bb-row", style: { gap: 10 }, children: [
            /* @__PURE__ */ jsxs5("span", { className: "bb-mono", style: { width: 34, fontSize: 11.5 }, children: [
              "\u03C3",
              idx + 1
            ] }),
            /* @__PURE__ */ jsx5("div", { className: "bb-bar-track", style: { flex: 1 }, children: /* @__PURE__ */ jsx5("div", { className: "bb-bar-fill", style: { width: `${Math.max(4, val / maxSv * 100)}%` } }) }),
            /* @__PURE__ */ jsx5("span", { className: "bb-mono", style: { width: 72, textAlign: "right", fontSize: 11.5 }, children: val.toFixed(2) })
          ] }, idx)) }),
          /* @__PURE__ */ jsx5("pre", { className: "bb-pre", children: JSON.stringify(result, null, 2) })
        ] })
      ] })
    ] })
  ] });
}

// src/App.tsx
import { Fragment as Fragment2, jsx as jsx6, jsxs as jsxs6 } from "react/jsx-runtime";
function BenderBench() {
  const api = useAppApi6();
  const apiRef = useRef6(api);
  apiRef.current = api;
  const { openChat } = useChatLauncher();
  const [tab, setTab] = useState6("overview");
  const [overview, setOverview] = useState6(null);
  const [fusion, setFusion] = useState6(null);
  const [lastSynced, setLastSynced] = useState6("");
  const [busy, setBusy] = useState6("");
  const [error, setError] = useState6(null);
  const refresh = useCallback6(async () => {
    try {
      const next = await apiRef.current.get(`${API}/overview`);
      setOverview(next);
      try {
        setFusion(await apiRef.current.get(`${API}/fusion/status`));
      } catch {
        setFusion(null);
      }
      setLastSynced((/* @__PURE__ */ new Date()).toLocaleTimeString([], { hour12: false }));
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }, []);
  useEffect6(() => {
    void refresh();
    const timer = window.setInterval(() => {
      if (!document.hidden) void refresh();
    }, 5e3);
    return () => window.clearInterval(timer);
  }, [refresh]);
  async function selectProject(projectId) {
    setBusy("project");
    setError(null);
    try {
      await api.post(`${API}/select_project`, { project_id: projectId });
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy("");
    }
  }
  async function workerAction(action) {
    setBusy(`worker:${action}`);
    setError(null);
    try {
      await api.post(`${API}/worker/${action}`, {});
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy("");
    }
  }
  async function swarmAction(action) {
    setBusy(`swarm:${action}`);
    setError(null);
    try {
      await api.post(`${API}/swarm/${action}`, {});
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy("");
    }
  }
  const workerOnline = overview?.worker?.state === "online";
  const lockBusy = Boolean(overview?.worker?.kernel_lock?.busy);
  const lockOp = overview?.worker?.kernel_lock?.op;
  return /* @__PURE__ */ jsxs6("div", { className: "bb-root", children: [
    /* @__PURE__ */ jsx6("style", { children: BENDER_CSS }),
    /* @__PURE__ */ jsx6(
      PageHeader,
      {
        title: `AI Research Bench${overview?.project?.name ? ` \xB7 ${overview.project.name}` : ""}`,
        subtitle: "Apple Silicon MLX Weight-Space Programming, 15-Suite Ground-Truth Evaluator & Dossier Vault",
        actions: /* @__PURE__ */ jsxs6("div", { className: "bb-row", children: [
          /* @__PURE__ */ jsx6(Badge6, { variant: workerOnline ? "ok" : "muted", children: workerOnline ? `MLX Worker :${overview?.worker?.port}` : "MLX Worker offline (disk mode)" }),
          /* @__PURE__ */ jsx6(Badge6, { variant: lockBusy ? "warn" : "muted", children: lockBusy ? `Kernel Busy \xB7 ${lockOp || "op"}` : "Kernel Idle" }),
          /* @__PURE__ */ jsxs6(Badge6, { variant: fusion?.metal_lease ? "warn" : "muted", children: [
            "Metal Lease \xB7 ",
            fusion?.metal_lease ? "held" : "unknown"
          ] }),
          /* @__PURE__ */ jsxs6(Badge6, { variant: fusion?.services?.harkness_studio?.status === "online" ? "ok" : "muted", children: [
            "Harkness :8420 \xB7 ",
            fusion?.services?.harkness_studio?.status ?? "unknown"
          ] }),
          /* @__PURE__ */ jsx6("a", { className: "bb-link", href: "http://127.0.0.1:8420", target: "_blank", rel: "noopener noreferrer", children: "Open Harkness Studio \u2197" }),
          lastSynced && /* @__PURE__ */ jsxs6("span", { className: "bb-mono bb-muted", children: [
            "Synced ",
            lastSynced
          ] }),
          /* @__PURE__ */ jsx6(Btn6, { onClick: () => void refresh(), disabled: !!busy, children: "Refresh" }),
          /* @__PURE__ */ jsx6(
            Btn6,
            {
              primary: true,
              onClick: () => openChat({
                agent: "ai-research-bench-conductor",
                folder: "AI-Research-Bench/Conductor",
                prompt: "Summarize the active AI Research Bench campaign, recent verified runs, and storage posture."
              }),
              children: "Ask Conductor"
            }
          )
        ] })
      }
    ),
    error && /* @__PURE__ */ jsxs6(Card6, { children: [
      /* @__PURE__ */ jsx6(Badge6, { variant: "warn", children: "error" }),
      " ",
      error
    ] }),
    /* @__PURE__ */ jsx6(
      SegmentedControl2,
      {
        value: tab,
        onChange: (v) => setTab(v),
        segments: [
          { key: "overview", label: "Overview & Swarm" },
          { key: "benchmarks", label: "Benchmarks & Traces" },
          { key: "weightlab", label: "Weight Lab" },
          { key: "library", label: "Library & Reports" },
          { key: "storage", label: "Storage & Health" }
        ]
      }
    ),
    !overview ? /* @__PURE__ */ jsx6(EmptyState6, { title: "Loading Bender-Bench workspace", description: "Reading consolidated engine state via KiroCrew gateway." }) : /* @__PURE__ */ jsxs6(Fragment2, { children: [
      tab === "overview" && /* @__PURE__ */ jsx6(
        OverviewTab,
        {
          data: overview,
          fusion,
          busy,
          onSelectProject: (id) => void selectProject(id),
          onWorkerAction: (a) => void workerAction(a),
          onSwarmAction: (a) => void swarmAction(a)
        }
      ),
      tab === "benchmarks" && /* @__PURE__ */ jsx6(BenchmarksTab, { activeProject: overview.active_project, workerOnline }),
      tab === "weightlab" && /* @__PURE__ */ jsx6(WeightLabTab, { workerOnline, onOpenStorage: () => setTab("storage") }),
      tab === "library" && /* @__PURE__ */ jsx6(LibraryTab, {}),
      tab === "storage" && /* @__PURE__ */ jsx6(StorageTab, {})
    ] })
  ] });
}
export {
  BenderBench as default
};
