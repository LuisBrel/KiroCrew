/** Researched history workflow. All model/provider choices and execution plans come from the backend. */
import * as React from "react";
import { useAppApi } from "./studio_api.mjs";
import { digestBytes, readVerifiedVideo } from "./history_export.mjs";
import { createRequestGate, createObjectUrlOwner } from "./history_async.mjs";

const h = React.createElement;
const { useState, useRef, useEffect } = React;
const API = "/apps/pipeline-studio/api/studio";
const CSS = `
.history{max-width:1400px;margin:auto;padding:24px;color:var(--ps-text);background:var(--ps-card);min-height:100%;font:14px/1.5 system-ui,sans-serif}.history *{box-sizing:border-box}.history h1{font-size:26px;margin:0}.history h2{font-size:18px}.history h3{font-size:15px}.history p{color:var(--ps-muted)}.history section,.history article{padding:18px;border:1px solid var(--ps-border);border-radius:12px;background:var(--ps-soft);margin:16px 0}.history label{display:block;margin:10px 0;color:var(--ps-text)}.history input,.history select,.history textarea{font:inherit;width:100%;padding:9px;color:var(--ps-text);background:var(--ps-card);border:1px solid var(--ps-border);border-radius:6px}.history textarea{resize:vertical;min-height:84px}.history button{padding:9px 14px;margin:6px 8px 6px 0;background:color-mix(in srgb,var(--ps-info) 16%,var(--ps-card));color:var(--ps-text);border:1px solid var(--ps-info);border-radius:6px;cursor:pointer;font:inherit}.history button:disabled{opacity:.45;cursor:not-allowed}.history :focus-visible{outline:2px solid var(--ps-accent);outline-offset:2px}.history .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px}.history pre{white-space:pre-wrap;overflow:auto;max-height:320px;word-break:break-word;background:var(--ps-card);padding:12px;font:12px/1.5 monospace}.history .warning{color:var(--ps-warning)}.history .error{padding:12px;background:var(--ps-soft);color:var(--ps-danger);border-radius:6px}.history table{width:100%;border-collapse:collapse}.history td,.history th{text-align:left;padding:8px;border-bottom:1px solid var(--ps-border);vertical-align:top}.history video,.history img{max-width:100%;max-height:540px;display:block;margin:auto}.history audio{width:100%}.history a{color:var(--ps-info)}.history small{color:var(--ps-muted);display:block;overflow-wrap:anywhere}.history .bar{display:flex;gap:12px;align-items:center;flex-wrap:wrap}.history progress{width:100%}@media(max-width:700px){.history{padding:12px}.history table{font-size:12px}.history td,.history th{padding:5px}}
`;
const errorText = error => {
  if (error && typeof error === "object" && typeof error.body === "string") {
    try { const parsed = JSON.parse(error.body); if (parsed && typeof (parsed.detail || parsed.error) === "string") return parsed.detail || parsed.error; } catch {}
  }
  return error instanceof Error ? error.message : String(error);
};
const pretty = value => JSON.stringify(value, null, 2);
const list = value => Array.isArray(value) ? value : [];

export default function HistoryWorkflowPage() {
  const api = useAppApi(), apiRef = useRef(api); apiRef.current = api;
  const [catalog, setCatalog] = useState(null), [workflowId, setWorkflowId] = useState("");
  const [manifestText, setManifestText] = useState(""), [configuration, setConfiguration] = useState(null);
  const [draft, setDraft] = useState(null), [validation, setValidation] = useState(null), [checked, setChecked] = useState(null);
  const [approvals, setApprovals] = useState("{}"), [mode, setMode] = useState("new");
  const [sourceId, setSourceId] = useState(""), [selected, setSelected] = useState("visual_01");
  const [runId, setRunId] = useState(""), [run, setRun] = useState(null), [busy, setBusy] = useState("");
  const [error, setError] = useState(""), [media, setMedia] = useState(null), [download, setDownload] = useState(null);
  const revision = useRef(0), operationRevision = useRef(0), polling = useRef(null), mounted = useRef(true);
  const selectedRun = useRef(""), runStatus = useRef(null), transfer = useRef(null);
  const runGate = useRef(createRequestGate()), catalogGate = useRef(createRequestGate());
  const transferGate = useRef(createRequestGate()), urls = useRef(createObjectUrlOwner());

  function selectRun(id) {
    if (selectedRun.current === id) return;
    selectedRun.current = id; runStatus.current = null;
    runGate.current.invalidate(); transferGate.current.invalidate(); polling.current = null;
    if (transfer.current) setBusy("");
    transfer.current = null; urls.current.clearPreview();
    setRun(null); setRunId(id); setMedia(null); setDownload(null); setError("");
  }

  function invalidate() { revision.current += 1; operationRevision.current += 1; setDraft(null); setValidation(null); setChecked(null); }
  function invalidateCheck() { operationRevision.current += 1; setChecked(null); }
  function configure(next) { invalidate(); setConfiguration(next); }
  function loadWorkflow(row) {
    invalidate(); setWorkflowId(row.id); setManifestText(pretty(row.manifest));
    setConfiguration(structuredClone(row.configuration)); setApprovals("{}");
  }
  async function loadCatalog() {
    const task = catalogGate.current.begin(), current = revision.current;
    try {
      const value = await apiRef.current.get(API + "/history/catalog");
      if (!value || !Array.isArray(value.workflows) || !value.choices) throw new Error("History workflow catalog is unavailable.");
      if (!mounted.current || !task.current()) return;
      setCatalog(value);
      if (!configuration && current === revision.current && value.workflows[0]) loadWorkflow(value.workflows[0]);
    } catch (reason) { if (mounted.current && task.current()) setError(errorText(reason)); }
  }
  useEffect(() => { mounted.current = true; loadCatalog(); return () => {
    mounted.current = false;
    runGate.current.invalidate(); catalogGate.current.invalidate(); transferGate.current.invalidate();
    urls.current.clear();
  }; }, []);

  async function inspect(id = selectedRun.current) {
    if (!/^studio:[0-9a-f]{32}$/.test(id) || id !== selectedRun.current || polling.current) return;
    const task = runGate.current.begin(); polling.current = task;
    try {
      const value = await apiRef.current.get(API + "/history/run?run_id=" + encodeURIComponent(id));
      if (!mounted.current || !task.current() || id !== selectedRun.current) return;
      if (value?.id !== id) throw new Error("Run inspection returned a different run identity.");
      runStatus.current = value.status; setRun(value);
    } catch (reason) { if (mounted.current && task.current()) { runStatus.current = "error"; setError(errorText(reason)); } }
    finally { if (polling.current === task) polling.current = null; }
  }
  useEffect(() => {
    if (!runId) return;
    inspect(runId);
    const timer = setInterval(() => {
      if (!["candidate_complete", "failed", "error"].includes(runStatus.current)) inspect(runId);
    }, 6000);
    return () => clearInterval(timer);
  }, [runId]);

  const choices = catalog?.choices || { visual: [], animation: [], voice: [] };
  function shotEdit(index, key, value) {
    const next = structuredClone(configuration); next.shots[index][key] = value; configure(next);
  }
  function operation() {
    if (!draft) throw new Error("Save the current configuration as an immutable draft first.");
    return { draft_id: draft.draft_id, source_run_id: mode === "new" ? null : sourceId,
      selected_nodes: mode === "new" ? [] : selected.split(",").map(s => s.trim()).filter(Boolean),
      recover: mode === "recover", approvals: JSON.parse(approvals) };
  }
  async function planOrSave(action) {
    setError(""); setBusy(action); const current = revision.current;
    try {
      const payload = { manifest: JSON.parse(manifestText), configuration };
      const value = await apiRef.current.post(API + "/history/" + action, payload);
      if (!mounted.current || revision.current !== current) return;
      setValidation(value); if (action === "save") setDraft(value);
    } catch (reason) { if (mounted.current) setError(errorText(reason)); } finally { if (mounted.current) setBusy(""); }
  }
  async function check() {
    setError(""); setBusy("check"); const current = operationRevision.current;
    try {
      const request = operation();
      const value = await apiRef.current.post(API + "/history/check", request);
      if (mounted.current && current === operationRevision.current) setChecked({ response: value, operation: request });
    } catch (reason) { if (mounted.current) setError(errorText(reason)); } finally { if (mounted.current) setBusy(""); }
  }
  async function start() {
    if (!checked) return;
    const saved = checked; setChecked(null); setBusy("launch"); setError("");
    try {
      if (pretty(saved.operation) !== pretty(operation())) throw new Error("Configuration changed. Check admission again.");
      const value = await apiRef.current.post(API + "/history/start", {
        operation: saved.operation, launch_sha256: saved.response.launch_sha256,
      });
      if (!mounted.current) return;
      if (!/^studio:[0-9a-f]{32}$/.test(value?.run_id || "")) throw new Error("Launch returned no valid run identity; do not automatically retry.");
      selectRun(value.run_id); setSourceId(value.run_id);
    } catch (reason) { if (mounted.current) setError(errorText(reason)); } finally { if (mounted.current) setBusy(""); }
  }
  function useRunAsSource(recover = false) {
    if (!run?.manifest || !run?.configuration) return;
    invalidate(); setManifestText(pretty(run.manifest)); setConfiguration(structuredClone(run.configuration));
    setWorkflowId(run.manifest.id); setSourceId(run.id); setMode(recover ? "recover" : "retake");
    setSelected(recover ? list(run.recovery?.selected_nodes).join(",") : "visual_01");
    setApprovals("{}");
  }
  async function preview(output, save = false) {
    if (!run) return;
    const runIdentity = run.id, task = transferGate.current.begin(); transfer.current = task;
    const active = () => mounted.current && task.current() && selectedRun.current === runIdentity;
    setBusy(save ? "download" : "preview"); setError("");
    try {
      let blob;
      if (output.media_type === "video") {
        blob = await readVerifiedVideo(apiRef.current, { run_id: run.id, path: output.path, sha256: output.sha256, bytes: output.bytes },
          { signal: task.signal, onProgress: (done, total) => { if (active()) setDownload({ done, total }); } });
      } else {
        const query = new URLSearchParams({ run_id: run.id, path: output.path, sha256: output.sha256 });
        const row = await apiRef.current.get(API + "/media-data?" + query.toString());
        if (row.sha256 !== output.sha256 || row.bytes !== output.bytes || typeof row.data_url !== "string" ||
            !row.data_url.startsWith("data:" + row.mime_type + ";base64,")) throw new Error("Preview identity changed.");
        const decoded = Uint8Array.from(atob(row.data_url.split(",", 2)[1]), c => c.charCodeAt(0));
        if (decoded.length !== output.bytes || await digestBytes(decoded) !== output.sha256) throw new Error("Preview bytes differ from receipt.");
        blob = new Blob([decoded], { type: row.mime_type });
      }
      if (!active()) return;
      const url = save ? urls.current.download(blob) : urls.current.preview(blob);
      if (save) {
        const anchor = document.createElement("a"); anchor.href = url;
        anchor.download = output.path.split("/").pop().replace(/[^A-Za-z0-9._-]/g, "_"); anchor.click();
      } else setMedia({ url, kind: output.media_type, path: output.path, sha256: output.sha256 });
    } catch (reason) {
      if (mounted.current && transfer.current === task && selectedRun.current === runIdentity) setError(errorText(reason));
    } finally {
      if (mounted.current && transfer.current === task) { transfer.current = null; setBusy(""); setDownload(null); }
    }
  }
  const field = (label, child) => h("label", null, label, child);
  const input = (value, change, extra = {}) => h("input", { value, onChange: event => change(event.target.value), disabled: !!busy, ...extra });
  const button = (label, click, disabled = false) => h("button", { type: "button", onClick: click, disabled: !!busy || disabled }, label);
  // R31 U: a run control (a gated route, both Refresh reads included), locked with the others when this PC cannot run.
  const runButton = (label, click, disabled = false) => h("button", { "data-run-control": "", type: "button", onClick: click, disabled: !!busy || disabled }, label);
  const select = (value, rows, change, label) => field(label, h("select", {
    value, disabled: !!busy, onChange: event => change(event.target.value),
  }, !rows.some(row => row.id === value) ? h("option", { value }, "Incompatible selection — choose explicitly") : null,
    ...rows.map(row => h("option", { key: row.id, value: row.id }, row.label || row.id))));

  return h("main", { className: "history" }, h("style", null, CSS),
    h("div", { className: "bar" }, h("h1", null, "History & biography"), h("a", { href: "/pipeline-studio" }, "Pipeline Studio")),
    h("p", null, "A researched 48-second vertical candidate: source capture → claim-bound narration → four model-first visual shots → captions and assembly → receipt-bound review/export."),
    h("p", { className: "warning" }, "Not production-approved. Model availability, visual accuracy, listening, source interpretation and rights remain separate review requirements."),
    error ? h("div", { className: "error", role: "alert" }, error) : null,
    !configuration ? h("p", null, "Loading backend-authored workflows and compatible choices…") : h(React.Fragment, null,
      h("section", null, h("h2", null, "1. Sources and story"),
        select(workflowId, list(catalog?.workflows).map(row => ({ id: row.id, label: row.title })),
          id => loadWorkflow(catalog.workflows.find(row => row.id === id)), "Workflow"),
        h("details", null, h("summary", null, "Review or supply the source/claim/shot manifest"),
          h("p", null, "Only explicit NASA article URLs are admitted. No archive photograph is imported and no rights claim is inferred. Each narration claim must have a source and a locator."),
          field("Source manifest JSON", h("textarea", { value: manifestText, rows: 16, disabled: !!busy,
            onChange: event => { invalidate(); setManifestText(event.target.value); } })),
          field("Load a source manifest file", h("input", { type: "file", accept: ".json,application/json", disabled: !!busy,
            onChange: async event => { const file = event.target.files?.[0]; if (!file) return;
              if (file.size > 96 * 1024) { setError("Source manifest exceeds 96 KiB."); return; }
              invalidate(); const current = revision.current;
              try { const text = await file.text();
                if (mounted.current && current === revision.current) setManifestText(text);
              } catch (reason) { if (mounted.current && current === revision.current) setError(errorText(reason)); }
            } }))),
        validation ? h("details", null, h("summary", null, "Claim bindings, execution configuration and required authority"),
          h("pre", null, pretty({ manifest: validation.manifest, workflow: validation.workflow,
                                 authority_requirements: validation.authority_requirements }))) : null),
      h("section", null, h("h2", null, "2. Per-shot execution"),
        h("p", null, "Selectors below use only the backend's compatible options. A model change changes the actual request and invalidates the saved draft/approval binding. Nothing falls back automatically."),
        h("div", { className: "grid" }, ...configuration.shots.map((shot, index) => {
          const visual = choices.visual.find(row => row.id === shot.visual_choice);
          const animations = choices.animation.filter(row => row.accepts === visual?.kind);
          return h("article", { key: shot.id }, h("h3", null, "Shot " + shot.id + " · 12 seconds"),
            select(shot.visual_choice, choices.visual, value => shotEdit(index, "visual_choice", value), "Visual model/provider"),
            h("small", null, [visual?.provider, visual?.model].filter(Boolean).join(" / ")),
            select(shot.animation_choice, animations, value => shotEdit(index, "animation_choice", value), "Visual mode (illustrated-only here)"),
            h("small", null, "This NASA history workflow makes model-generated still illustrations and an editorial camera move only. It generates no scene or character motion; animated_scene requests are rejected and never fall back to a slideshow."),
            select(shot.voice_choice, choices.voice.map(row => ({ ...row, label: row.id + " · " + row.profile.provider + " / " + row.profile.voice })),
              value => shotEdit(index, "voice_choice", value), "Narration voice"),
            field("Image prompt", h("textarea", { value: shot.visual_prompt, maxLength: 4000, disabled: !!busy,
              onChange: event => shotEdit(index, "visual_prompt", event.target.value) })));
        })),
        select(configuration.caption_position, [{ id: "bottom", label: "Bottom safe band" }, { id: "top", label: "Top safe band" }],
          value => configure({ ...configuration, caption_position: value }), "Caption position"),
        h("details", null, h("summary", null, "Existing hosted-speech budget binding"),
          h("p", null, "Hosted speech also requires explicit backend remote-TTS permission and a separately supplied speech approval. These fields do not create permission or a budget."),
          field("Existing workspace budget directory", input(configuration.speech_budget?.root || "", value => configure({
            ...configuration, speech_budget: { root: value, policy_sha256: configuration.speech_budget?.policy_sha256 || "" } }))),
          field("Existing budget policy SHA-256", input(configuration.speech_budget?.policy_sha256 || "", value => configure({
            ...configuration, speech_budget: { root: configuration.speech_budget?.root || "", policy_sha256: value } }))),
          button("Clear unused speech budget", () => configure({ ...configuration, speech_budget: null }))),
        runButton("Validate configuration", () => planOrSave("plan")), runButton("Save immutable draft", () => planOrSave("save")),
        draft ? h("small", null, "Saved draft " + draft.draft_id + " · " + draft.workflow.workflow_sha256) : null),
      h("section", null, h("h2", null, "3. Admission, launch and selective retakes"),
        select(mode, [{ id: "new", label: "New full workflow" }, { id: "retake", label: "Selective retake from completed run" },
                      { id: "recover", label: "Recover qualified local operations from failed run" }], value => { invalidateCheck(); setMode(value); }, "Operation"),
        mode !== "new" ? h(React.Fragment, null,
          field("Source Studio run id", input(sourceId, value => { invalidateCheck(); setSourceId(value); })),
          field("Selected node ids, comma separated", input(selected, value => { invalidateCheck(); setSelected(value); })),
          h("p", null, "For example visual_02 rebuilds its image/video and downstream motion/edit. Unaffected source capture, narration and completed shots remain byte-preserved. Recovery never automatically resubmits uncertain hosted/model jobs.")) : null,
        field("Private approval FILE REFERENCES only (JSON paths and SHA-256 values)", h("textarea", {
          value: approvals, rows: 7, disabled: !!busy, onChange: event => { invalidateCheck(); setApprovals(event.target.value); },
          placeholder: "{} for a local workflow. Hosted images use images:{visual_01:{path,sha256}}; video and speech each use {path,sha256}. Never paste credentials or approval contents.",
        })),
        runButton("Check exact saved launch", check, !draft), runButton("Launch checked candidate", start, !checked),
        checked ? h("pre", null, pretty({ launch_sha256: checked.response.launch_sha256,
          planning: checked.response.planning, runtime: checked.response.runtime,
          approvals: checked.response.authority.references })) : null),
      h("section", null, h("h2", null, "4. Progress, output inspection and recovery"),
        list(catalog?.runs).length ? select(runId, catalog.runs.map(row => ({ id: row.run_id, label: row.run_id + " · " + row.status })),
          selectRun, "Recent history runs (open to verify receipts)") : null,
        field("Open a Studio run id", input(runId, selectRun)),
        runButton("Refresh run evidence", () => inspect()), runButton("Refresh workflow/run catalog", loadCatalog),
        run ? h(React.Fragment, null,
          h("p", null, run.status + " · " + run.completed_nodes + "/" + run.total_nodes + " receipt-verified nodes · " + Number(run.elapsed_seconds || 0).toFixed(1) + "s"),
          h("small", null, "Node counts are progress, not effort, quality or production readiness."),
          run.failure ? h("pre", { className: "error" }, pretty(run.failure)) : null,
          h("table", null, h("thead", null, h("tr", null, ...["Node", "Status", "Elapsed", "Details"].map(name => h("th", { key: name }, name)))),
            h("tbody", null, ...list(run.nodes).map(node => h("tr", { key: node.id }, h("td", null, node.id),
              h("td", null, node.status), h("td", null, node.elapsed_seconds == null ? "—" : Number(node.elapsed_seconds).toFixed(1) + "s"),
              h("td", null, node.failure ? pretty(node.failure) : node.provider || "Receipt-bound retained operation"))))),
          h("pre", null, pretty({ retake: run.retake_origin, recovery_origin: run.recovery_origin, recovery: run.recovery })),
          button("Use this completed run for a retake", () => useRunAsSource(false), run.status !== "candidate_complete"),
          button("Prepare this failed run for recovery", () => useRunAsSource(true), !run.recovery?.eligible),
          h("div", { className: "grid" }, ...list(run.outputs).map(output => h("article", { key: output.path },
            h("strong", null, output.node + " · " + output.media_type), h("small", null, output.path),
            h("small", null, output.sha256 + " · " + output.bytes + " bytes"),
            ["video", "image", "audio"].includes(output.media_type) ? button("Inspect exact output", () => preview(output)) : null,
            output.media_type === "video" ? button("Download receipt-bound video", () => preview(output, true)) : null)))) : null,
        download ? h("div", null, h("progress", { max: download.total, value: download.done }),
          h("small", null, "Verifying " + download.done + " / " + download.total + " bytes"),
          h("button", { type: "button", onClick: () => transfer.current?.abort() }, "Cancel transfer")) : null,
        media ? h("article", null, h("p", { className: "warning" }, "Candidate preview — no human or production acceptance implied"),
          h(media.kind === "image" ? "img" : media.kind === "audio" ? "audio" : "video",
            { src: media.url, controls: true, alt: "Receipt-verified generated illustrative candidate" }),
          h("small", null, media.path + " · " + media.sha256)) : null)
    )
  );
}
