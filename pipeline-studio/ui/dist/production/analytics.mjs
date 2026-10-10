/** Pipeline Studio 2.0 - the Analytics tab (R31 L11, plan G29): exports Luis provides, nothing fetched.
 *
 * Luis exports a table from YouTube Studio (its analytics lag 48-72 hours) and places the CSV in the
 * configured checkout's workspace/analytics/exports/. This tab lists those files (GET /studio/analytics)
 * and normalizes one (POST /studio/analytics/normalize, a gated write through the session runner) to
 * workspace/analytics/normalized/<name>.json, the file the analytics-readout skill reads with fs_read.
 * No YouTube API and no network: the backend reads only files already in the checkout.
 */
import * as React from "react";
import { useAppApi } from "./studio_api.mjs";

const h = React.createElement;
const API = "/apps/pipeline-studio/api/studio";
export const ANALYTICS_LIST = API + "/analytics";
export const ANALYTICS_NORMALIZE = API + "/analytics/normalize";
const CSS = `
.vs-analytics{padding:18px 20px;display:grid;gap:14px;max-width:1100px}
.vs-analytics h2{margin:0;font-size:16px}.vs-analytics p{margin:0;color:var(--ps-muted)}
.vs-an-table{width:100%;border-collapse:collapse}.vs-an-table th,.vs-an-table td{padding:7px 9px;text-align:left;border-bottom:1px solid var(--ps-border)}
.vs-an-path{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:11px}
.vs-an-btn{min-height:30px;padding:5px 11px;border:1px solid var(--ps-border);border-radius:8px;background:var(--ps-card);color:var(--ps-text);font:inherit;cursor:pointer}
.vs-an-btn:focus-visible{outline:2px solid var(--ps-accent);outline-offset:2px}
.vs-an-note{padding:9px 11px;border:1px solid var(--ps-border);border-radius:9px;background:var(--ps-soft)}
`;

/** The list answer as rows; anything unexpected becomes an empty list, never a guess. */
export function analyticsRows(body) {
  const list = body && typeof body === "object" && Array.isArray(body.exports) ? body.exports : [];
  return list.filter((row) => row && typeof row === "object" && typeof row.file === "string").map((row) => ({
    file: row.file,
    bytes: Number.isInteger(row.bytes) ? row.bytes : null,
    normalized: typeof row.normalized === "string" ? row.normalized : null,
    target: typeof row.normalized_file === "string" ? row.normalized_file : null,
  }));
}

/** One line for a normalize answer or refusal. */
export function normalizeNotice(answer, error) {
  if (error) {
    let detail = String(error.message || "the request failed");
    try { const body = JSON.parse(error.body || "{}"); detail = String(body.detail || body.error || detail); } catch { /* keep */ }
    return "Not normalized: " + detail;
  }
  if (answer && answer.status === "unchanged") return "Already normalized, unchanged: " + answer.file;
  if (answer && answer.status === "written") return "Wrote " + answer.file + " (" + answer.rows + " rows)";
  return "Unexpected answer from the backend.";
}

export default function AnalyticsPage() {
  const api = useAppApi();
  const [state, setState] = React.useState({ status: "loading", rows: [], error: null });
  const [notice, setNotice] = React.useState("");
  const [busy, setBusy] = React.useState("");
  const load = React.useCallback(async () => {
    setState((s) => ({ ...s, status: "loading" }));
    try {
      const body = await api.get(ANALYTICS_LIST);
      const rows = analyticsRows(body);
      setState({ status: rows.length ? "ready" : "empty", rows, error: null });
    } catch (error) {
      setState({ status: "unavailable", rows: [], error: String(error && error.message || error) });
    }
  }, [api]);
  React.useEffect(() => { load(); }, [load]);
  const normalize = async (file) => {
    setBusy(file);
    try {
      setNotice(normalizeNotice(await api.post(ANALYTICS_NORMALIZE, { export: file }), null));
    } catch (error) {
      setNotice(normalizeNotice(null, error));
    }
    setBusy("");
    await load();
  };
  const rows = state.rows.map((row) => h("tr", { key: row.file },
    h("td", { className: "vs-an-path" }, row.file),
    h("td", null, row.bytes === null ? "-" : row.bytes.toLocaleString("en-US") + " bytes"),
    h("td", { className: "vs-an-path" }, row.normalized || "not yet"),
    h("td", null, h("button", {
      "data-run-control": "", type: "button", className: "vs-an-btn", disabled: busy !== "",
      "aria-label": "Normalize " + row.file, onClick: () => normalize(row.file),
    }, row.normalized ? "Normalize again" : "Normalize"))));
  return h("section", { className: "vs-studio vs-analytics", "aria-labelledby": "vs-analytics-title" },
    h("style", null, CSS),
    h("h2", { id: "vs-analytics-title" }, "Analytics"),
    h("p", null, "Place a YouTube Studio CSV export in workspace/analytics/exports/ of the configured checkout. "
      + "Normalize writes workspace/analytics/normalized/<name>.json for the analytics readout. Nothing is "
      + "fetched from YouTube; numbers stay exactly as exported."),
    h("div", { className: "vs-live", role: "status", "aria-live": "polite" }, notice),
    state.status === "loading" ? h("p", null, "Reading workspace/analytics/exports\u2026")
      : state.status === "unavailable" ? h("div", { className: "vs-an-note", role: "alert" }, "Exports unavailable: " + state.error)
        : state.status === "empty" ? h("div", { className: "vs-an-note" }, "No exports yet: workspace/analytics/exports holds no .csv file.")
          : h("table", { className: "vs-an-table" },
            h("caption", { className: "ps-sr" }, state.rows.length + " exports"),
            h("thead", null, h("tr", null, ["Export", "Size", "Normalized file", "Action"].map((t) => h("th", { key: t, scope: "col" }, t)))),
            h("tbody", null, rows)),
    h("button", { type: "button", className: "vs-an-btn", onClick: load }, "Refresh"));
}
