/**
 * Video Pipeline Studio — Compare tab (R29 U2, Phase 3 same-prompt compare).
 * One prompt, seed and reference; one column per model, main first. Plans, run state and
 * takes come only from the signed backend. Every element is built with React.createElement
 * and text children: no HTML string is ever parsed from data.
 */
import * as React from "react";
import { useAppApi } from "./studio_api.mjs";
import { cloudApprovalMap, redactFailureDetail } from "./page.mjs";
import { CSS as STORYBOARD_CSS, acceptStoryboard, apiFailure, createMediaStore, indexBoard } from "./storyboard.mjs";

const h = React.createElement;
const { useEffect, useRef, useState } = React;
const API = "/apps/pipeline-studio/api/studio";
const POLL_MS = 4000;
const MAX_MODELS = 8;
const MAX_SEED = 2147483647;
const TEXT_LIMIT = 16000;
const PROJECT_ID = /^[a-z0-9][a-z0-9-]{0,63}$/;
export const NOTICE = "Picking a take is not approval to publish.";
export const COMPARE_JOBS = Object.freeze([["t2i", "Text to image"], ["edit", "Image edit"], ["i2v", "Image to video"], ["t2v", "Text to video"]]);
const JOB_LABEL = Object.fromEntries(COMPARE_JOBS);
const REFERENCE_JOBS = new Set(["edit", "i2v"]);
const ACTIVE = new Set(["queued", "running"]);
const STATUS = { planned: ["", "Planned"], skipped: ["", "Skipped"], queued: ["run", "Queued"], running: ["run", "Generating"], complete: ["ok", "Done"], failed: ["bad", "Failed"] };
const NO_DRAFT = "No saved cloud draft for this column yet, so there is nothing to quote.";

const COMPARE_CSS = `
.vs-compare{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}.vs-col{display:flex;flex-direction:column;overflow:hidden}.vs-col.picked{outline:2px solid var(--vs-accent);outline-offset:2px}.vs-col-body{padding:10px 13px 12px;display:grid;gap:7px}.vs-col h3{margin:0;font-size:13px;font-weight:650}
.vs-kv{display:grid;grid-template-columns:auto minmax(0,1fr);gap:2px 10px;margin:0;font-size:11px}.vs-kv dt{color:var(--vs-muted)}.vs-kv dd{margin:0;overflow-wrap:anywhere}
.vs-scrub{display:flex;gap:10px;align-items:center;font-size:11px}.vs-scrub input[type=range]{flex:1;accent-color:var(--vs-accent)}
.vs-plan{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}.vs-picks{display:grid;gap:4px;margin:0;padding:0;border:0}.vs-picks label{display:flex;gap:6px;align-items:flex-start;font-size:12px}
.vs-history{display:grid;gap:4px;margin:0;padding:0;list-style:none}.vs-history li{display:flex;gap:8px;align-items:center;flex-wrap:wrap;border:1px solid var(--vs-border);border-radius:7px;padding:4px 8px;font-size:12px}
`;

const arr = (value) => (Array.isArray(value) ? value : []);
const obj = (value) => (value && typeof value === "object" && !Array.isArray(value) ? value : {});
const str = (value) => (typeof value === "string" ? value : "");

/** Model rows for one job from GET /model-options, main first (the server already orders them; this keeps it so). */
export function jobModels(options, job) {
  const rows = arr(obj(obj(options).kinds)[job]).filter((row) => row && typeof row.model_id === "string" && typeof row.runnable === "boolean");
  return [...rows.filter((row) => row.role === "main"), ...rows.filter((row) => row.role !== "main")];
}
function modelChoiceLabel(row) {
  const parts = [str(row.label) || row.model_id, str(row.role), str(row.licence_badge), str(row.installed_badge)];
  if (!row.runnable) parts.push(str(row.reason) || "not runnable");
  return parts.filter(Boolean).join(" · ");
}
const defaultPicks = (models) => models.filter((row) => row.role === "main" && row.runnable).slice(0, 1).map((row) => row.model_id);
const itemJobs = (item) => (String(item).endsWith(".motion") ? ["i2v", "t2v"] : String(item).includes(".") ? [] : ["t2i", "edit"]);

function parseSeed(text) {
  const raw = String(text).trim();
  if (!/^[0-9]+$/.test(raw)) return null;
  const value = Number(raw);
  return Number.isSafeInteger(value) && value <= MAX_SEED ? value : null;
}

/** The exact POST /compare/plan body, or the reason the form cannot plan yet. */
export function planRequest(form, models) {
  if (!JOB_LABEL[form.job]) return { why: "Pick a job." };
  if (!String(form.prompt).trim()) return { why: "Write a prompt." };
  if (String(form.prompt).length > TEXT_LIMIT || String(form.negative).length > TEXT_LIMIT) return { why: "Prompt and negative prompt: at most 16000 characters each." };
  const seed = parseSeed(form.seed);
  if (seed === null) return { why: "Enter a whole seed from 0 to 2147483647." };
  const needsReference = REFERENCE_JOBS.has(form.job), chosen = obj(form.refs[form.refKey]);
  if (needsReference && !chosen.reference) return { why: JOB_LABEL[form.job] + " needs a reference still: pick one from a storyboard." };
  const ids = models.filter((row) => row.runnable && form.picked.includes(row.model_id)).map((row) => row.model_id);
  if (!ids.length || ids.length > MAX_MODELS) return { why: "Pick 1 to 8 models." };
  const body = { job: form.job, prompt: form.prompt };
  if (String(form.negative).trim()) body.negative_prompt = form.negative;
  body.seed = seed;
  body.reference = needsReference ? { ...chosen.reference } : null;
  body.model_ids = ids;
  if (form.target && itemJobs(form.target.item).includes(form.job)) body.target = { project: form.target.project, item: form.target.item };
  return { body };
}

const approvalProvider = (job, entry) => (job === "t2i" || job === "edit" || str(obj(entry).workflow_id).startsWith("openrouter.text_to_image") ? "openrouter_image" : "openrouter_video");
/** A cloud column that will run needs its own approval reference (DL4). Skipped and started columns do not. */
export const needsApproval = (entry) => obj(entry).location === "cloud" && obj(entry).status === "planned";

/** One approval {path, sha256} per cloud column, validated with page.mjs's path rule. There is no approve-all. */
export function compareApprovals(compare, refs) {
  const out = {};
  for (const entry of arr(obj(compare).entries)) {
    if (!needsApproval(entry)) continue;
    const provider = approvalProvider(compare.job, entry), ref = obj(obj(refs)[entry.model_id]);
    try { out[entry.model_id] = cloudApprovalMap({ [provider]: { path: ref.path, sha256: ref.sha256 } }, [provider])[provider]; }
    catch (reason) { throw new Error((str(entry.label) || entry.model_id) + ": " + String((reason && reason.message) || reason)); }
  }
  return out;
}

/** Why Start is disabled, or "" when it may start. */
export function startWhy(compare, refs) {
  if (!arr(obj(compare).entries).some((entry) => obj(entry).status === "planned")) return "Nothing left to start: every column has started or was skipped.";
  try { compareApprovals(compare, refs); } catch (reason) { return String((reason && reason.message) || reason); }
  return "";
}

function orderEntries(compare, options) {
  const roles = new Map(jobModels(options, compare.job).map((row) => [row.model_id, row.role]));
  const list = arr(compare.entries).filter((entry) => entry && typeof entry.model_id === "string");
  return [...list.filter((entry) => roles.get(entry.model_id) === "main"), ...list.filter((entry) => roles.get(entry.model_id) !== "main")];
}
function acceptCompare(value) {
  const compare = obj(obj(value).compare);
  if (typeof compare.compare_id !== "string" || typeof compare.plan_sha256 !== "string" || !Array.isArray(compare.entries)) throw new Error("The compare response was incomplete.");
  return compare;
}
function acceptPlan(value) {
  const plan = obj(value);
  if (typeof plan.compare_id !== "string" || typeof plan.plan_sha256 !== "string" || !Array.isArray(plan.entries)) throw new Error("The compare plan response was incomplete.");
  return plan;
}
function failText(reason) {
  const failure = apiFailure(reason), detail = str(failure.body.detail);
  if (failure.status === 409 && failure.code === "plan_changed") return "The plan changed since it was made" + (detail ? " (" + detail + ")" : "") + ". Plan it again.";
  if (failure.status === 404 && failure.code === "unknown_compare") return "Unknown compare" + (detail ? ": " + detail : "") + ".";
  if (failure.status === 400 && failure.code === "invalid_request") return "The server refused it: " + (detail || "invalid_request") + ".";
  if (failure.status === 401) return "The request was not signed (401). Reload the app.";
  return failure.message;
}

function clock(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return "—";
  const total = Math.max(0, Math.floor(Number(value)));
  const hours = Math.floor(total / 3600), minutes = Math.floor((total % 3600) / 60), rest = total % 60;
  return hours ? hours + "h " + String(minutes).padStart(2, "0") + "m" : String(minutes).padStart(2, "0") + ":" + String(rest).padStart(2, "0");
}
const seconds = (settings) => (Number.isFinite(settings.seconds) ? settings.seconds : Number.isFinite(settings.frames) && settings.fps > 0 ? settings.frames / settings.fps : null);
function lengthText(settings) {
  const s = obj(settings), secs = seconds(s);
  if (Number.isFinite(s.frames) && Number.isFinite(s.fps)) return s.frames + " f @ " + s.fps + " fps" + (secs !== null ? " · " + secs.toFixed(1) + " s" : "");
  if (secs !== null) return secs.toFixed(1) + " s";
  if (Number.isFinite(s.width) && Number.isFinite(s.height)) return s.width + "×" + s.height;
  return "—";
}
function costText(entry) {
  if (entry.location !== "cloud") return "local, no fee";
  return typeof entry.cost === "string" && entry.cost ? "$" + entry.cost : "quote needed";
}
function quoteText(result) {
  if (!result) return "";
  if (result.error) return result.error;
  const proposal = obj(result.proposal), quotes = arr(proposal.quotes);
  const expired = quotes.some((quote) => !Number.isFinite(Date.parse(quote.expires_at)) || Date.parse(quote.expires_at) <= Date.now());
  return expired ? "Quote expired · get a new one before approving."
    : "Quote $" + String(proposal.max_estimated_total_usd) + " · expires " + String(obj(quotes[0]).expires_at) + " · not approved";
}

function Media({ media, take, label, video }) {
  const entry = media ? media.get(take) : null;
  if (!entry) return h("div", { className: "empty" }, "No preview for this take");
  if (entry.state === "loading") return h("div", { className: "empty" }, "Loading preview…");
  if (entry.state === "error") return h("div", { className: "empty" }, "Preview unavailable: " + entry.error);
  if (entry.mime.startsWith("image/")) return h("img", { src: entry.url, alt: label });
  if (entry.mime.startsWith("video/")) return h("video", { src: entry.url, controls: true, preload: "metadata", "aria-label": label, ...video });
  return h("audio", { src: entry.url, controls: true, preload: "metadata", "aria-label": label });
}

function initialForm(prefill) {
  const p = obj(prefill), refs = {};
  const reference = obj(p.reference);
  const hasReference = typeof reference.run_id === "string" && typeof reference.path === "string" && typeof reference.sha256 === "string";
  if (hasReference) refs.prefill = { reference: { run_id: reference.run_id, path: reference.path, sha256: reference.sha256 }, bytes: p.referenceBytes, label: str(p.referenceLabel) || "From the storyboard" };
  const target = obj(p.target);
  return {
    job: JOB_LABEL[p.job] ? p.job : "i2v", prompt: str(p.prompt), negative: str(p.negative_prompt),
    seed: Number.isInteger(p.seed) ? String(p.seed) : "", refKey: hasReference ? "prefill" : "", refs, picked: null,
    target: PROJECT_ID.test(str(target.project)) && str(target.item) ? { project: target.project, item: target.item } : null,
  };
}

export default function ComparePage({ prefill = null, pollMs = POLL_MS } = {}) {
  const api = useAppApi();
  const apiRef = useRef(api);
  apiRef.current = api;
  const busyRef = useRef(false), mediaRef = useRef(null), videos = useRef(new Map()), syncRef = useRef(true);
  const [options, setOptions] = useState(null), [form, setForm] = useState(() => initialForm(prefill));
  const [compare, setCompare] = useState(null), [history, setHistory] = useState([]), [drafts, setDrafts] = useState({});
  const [approvals, setApprovals] = useState({}), [quotes, setQuotes] = useState({}), [boards, setBoards] = useState(null);
  const [busy, setBusy] = useState(false), [message, setMessage] = useState(""), [scrub, setScrub] = useState(0), [sync, setSync] = useState(true);
  const [, setTick] = useState(0);
  syncRef.current = sync;

  useEffect(() => {
    const store = createMediaStore(() => apiRef.current, () => setTick((value) => value + 1));
    mediaRef.current = store;
    setTick((value) => value + 1);
    return () => { store.clear(); if (mediaRef.current === store) mediaRef.current = null; };
  }, []);
  useEffect(() => {
    apiRef.current.get(API + "/model-options").then(setOptions).catch((reason) => setMessage("Model list unavailable: " + failText(reason)));
    loadHistory();
  }, []);

  async function loadHistory() {
    try { setHistory(arr(obj(await apiRef.current.get(API + "/compare")).compares).filter((row) => row && typeof row.compare_id === "string")); }
    catch (reason) { setMessage("Past compares unavailable: " + failText(reason)); }
  }
  async function loadCompare(id, { fresh = false } = {}) {
    try {
      const next = acceptCompare(await apiRef.current.get(API + "/compare?compare=" + encodeURIComponent(id)));
      if (fresh) { setApprovals({}); setQuotes({}); setScrub(0); videos.current = new Map(); }
      setCompare(next);
      return next;
    } catch (reason) { setMessage(failText(reason)); return null; }
  }
  useEffect(() => {
    if (!compare || !arr(compare.entries).some((entry) => ACTIVE.has(obj(entry).status))) return undefined;
    const id = compare.compare_id;
    const timer = setTimeout(() => { loadCompare(id); }, pollMs);
    return () => clearTimeout(timer);
  }, [compare, pollMs]);

  async function guarded(fn) {
    if (busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    try { await fn(); } catch (reason) { setMessage(failText(reason)); } finally { busyRef.current = false; setBusy(false); }
  }

  const models = jobModels(options, form.job);
  const picked = form.picked || defaultPicks(models);
  const planned = planRequest({ ...form, picked }, models);
  const planWhy = !options ? "Loading the model registry…" : planned.why || "";

  const change = (patch) => setForm((current) => ({ ...current, ...patch }));
  function togglePick(row, checked) {
    if (!row.runnable) return;
    const next = picked.filter((id) => id !== row.model_id);
    if (checked && next.length < MAX_MODELS) next.push(row.model_id);
    change({ picked: next });
  }
  const plan = () => guarded(async () => {
    if (!planned.body) return;
    const answer = acceptPlan(await apiRef.current.post(API + "/compare/plan", planned.body));
    setDrafts(Object.fromEntries(answer.entries.filter((entry) => entry && typeof entry.draft_id === "string" && entry.draft_id).map((entry) => [entry.model_id, entry.draft_id])));
    const next = await loadCompare(answer.compare_id, { fresh: true });
    if (next) setMessage("Planned compare " + next.compare_id.slice(0, 8) + " · " + next.entries.length + " column(s). Nothing runs until Start.");
    await loadHistory();
  });
  const start = () => guarded(async () => {
    if (!compare || startWhy(compare, approvals)) return;
    const body = { compare_id: compare.compare_id, plan_sha256: compare.plan_sha256 };
    const map = compareApprovals(compare, approvals);
    if (Object.keys(map).length) body.approvals = map;
    const result = obj(await apiRef.current.post(API + "/compare/start", body));
    if (typeof result.batch_id !== "string" || result.status !== "submitted" || !Array.isArray(result.queued)) throw new Error("The compare start response was incomplete.");
    setMessage("Started batch " + result.batch_id + " · " + result.queued.length + " queued.");
    await loadCompare(compare.compare_id);
    await loadHistory();
  });
  const quote = (entry, draftId) => guarded(async () => {
    try {
      const result = await apiRef.current.post(API + "/video-quote", { draft_id: draftId });
      if (!result || result.draft_id !== draftId || result.execution_enabled !== false || obj(result.proposal).approved !== false
          || !arr(obj(result.proposal).quotes).length || !/^[0-9a-f]{64}$/.test(String(result.draft_workflow_sha256))
          || !/^[0-9a-f]{64}$/.test(String(result.draft_record_sha256))) throw new Error("The cost proposal did not match this column's draft or its unapproved state.");
      setQuotes((current) => ({ ...current, [entry.model_id]: result }));
    } catch (reason) { setQuotes((current) => ({ ...current, [entry.model_id]: { error: failText(reason) } })); }
  });
  const useTake = (entry) => guarded(async () => {
    const result = obj(await apiRef.current.post(API + "/compare/use", { compare_id: compare.compare_id, model_id: entry.model_id }));
    const board = result.storyboard && typeof result.storyboard === "object" ? result.storyboard : null;
    const where = !board ? "" : board.picked === true ? "Recorded as the picked take of " + str(board.item) + " in " + str(board.project) + ". "
      : "Not picked on the board: " + (str(board.reason) || "the item is locked") + ". ";
    await loadCompare(compare.compare_id);
    setMessage("Chose " + (str(entry.label) || entry.model_id) + ". " + where + NOTICE);
  });
  const loadBoards = () => guarded(async () => {
    const projects = arr(obj(await apiRef.current.get(API + "/storyboard")).projects).filter((row) => row && PROJECT_ID.test(str(row.project_id)));
    setBoards({ projects, project: "" });
    if (!projects.length) setMessage("No storyboards yet.");
  });
  const chooseBoard = (projectId) => guarded(async () => {
    if (!projectId) return;
    const board = acceptStoryboard(await apiRef.current.get(API + "/storyboard?project=" + encodeURIComponent(projectId)));
    const ix = indexBoard(board), added = {};
    for (const [frameId, frame] of Object.entries(ix.frames)) {
      const take = obj(ix.takes[obj(frame).picked]), output = obj(take.output);
      if (take.status !== "complete" || typeof take.run_id !== "string" || typeof output.path !== "string" || typeof output.sha256 !== "string") continue;
      added["board:" + projectId + ":" + frameId] = { reference: { run_id: take.run_id, path: output.path, sha256: output.sha256 }, bytes: output.bytes,
        label: "Storyboard " + projectId + " · frame " + frameId + " · take " + str(take.id) };
    }
    setBoards((current) => ({ ...obj(current), project: projectId }));
    setForm((current) => ({ ...current, refs: { ...current.refs, ...added } }));
    setMessage(Object.keys(added).length + " picked still(s) from " + projectId + " can be the reference.");
  });

  function mirror(source, fn) {
    if (!syncRef.current) return;
    for (const element of videos.current.values()) if (element && element !== source) fn(element);
  }
  const videoHandlers = (id) => ({
    ref: (element) => { if (element) videos.current.set(id, element); else videos.current.delete(id); },
    onPlay: (event) => mirror(event.currentTarget, (element) => { const playing = element.play(); if (playing && playing.catch) playing.catch(() => {}); }),
    onPause: (event) => mirror(event.currentTarget, (element) => element.pause()),
    onSeeked: (event) => { const time = event.currentTarget.currentTime; mirror(event.currentTarget, (element) => { if (Math.abs(element.currentTime - time) > 0.05) element.currentTime = time; }); },
  });
  function scrubTo(value) {
    const time = Number(value);
    if (!Number.isFinite(time)) return;
    setScrub(time);
    for (const element of videos.current.values()) if (element) element.currentTime = time;
  }

  const target = form.target;
  const fits = target ? itemJobs(target.item).includes(form.job) : false;
  const refChoices = Object.entries(form.refs);
  const planForm = h("section", { className: "vs-panel", role: "region", "aria-label": "Plan a compare" },
    h("h2", null, "Plan a compare"),
    h("div", { className: "vs-plan" },
      h("label", { className: "vs-field" }, "Job",
        h("select", { "aria-label": "Job", value: form.job, disabled: busy, onChange: (event) => change({ job: event.target.value, picked: null }) },
          ...COMPARE_JOBS.map(([id, label]) => h("option", { key: id, value: id }, label)))),
      h("label", { className: "vs-field" }, "Seed",
        h("input", { "aria-label": "Seed", type: "text", inputMode: "numeric", value: form.seed, placeholder: "0 to 2147483647", onChange: (event) => change({ seed: event.target.value }) })),
      h("label", { className: "vs-field" }, "Reference still",
        h("select", { "aria-label": "Reference", value: form.refKey, disabled: busy || !REFERENCE_JOBS.has(form.job), onChange: (event) => change({ refKey: event.target.value }) },
          h("option", { value: "" }, "None · text only"),
          ...refChoices.map(([key, choice]) => h("option", { key, value: key }, choice.label))),
        REFERENCE_JOBS.has(form.job) ? null : h("span", { className: "vs-small vs-muted" }, JOB_LABEL[form.job] + " takes no reference still."),
        h("div", { className: "vs-row" },
          h("button", { type: "button", className: "vs-btn", disabled: busy, onClick: loadBoards }, "Load storyboard stills"),
          boards ? h("select", { "aria-label": "Storyboard", value: boards.project, disabled: busy, onChange: (event) => chooseBoard(event.target.value) },
            h("option", { value: "" }, "Choose a storyboard"),
            ...boards.projects.map((row) => h("option", { key: row.project_id, value: row.project_id }, str(row.title) || row.project_id))) : null))),
    h("label", { className: "vs-field" }, "Prompt (the same for every model)",
      h("textarea", { "aria-label": "Prompt", value: form.prompt, maxLength: TEXT_LIMIT, onChange: (event) => change({ prompt: event.target.value }) })),
    h("label", { className: "vs-field" }, "Negative prompt (optional)",
      h("textarea", { "aria-label": "Negative prompt", value: form.negative, maxLength: TEXT_LIMIT, onChange: (event) => change({ negative: event.target.value }) })),
    h("fieldset", { className: "vs-picks", "aria-label": "Models" },
      h("legend", { className: "vs-small vs-muted" }, "Models · main first, then alternatives · 1 to 8"),
      ...(options ? models.map((row) => {
        const checked = picked.includes(row.model_id);
        return h("label", { key: row.model_id },
          h("input", { type: "checkbox", value: row.model_id, checked, disabled: !row.runnable || (!checked && picked.length >= MAX_MODELS),
            "aria-label": modelChoiceLabel(row), onChange: (event) => togglePick(row, !!event.target.checked) }),
          h("span", null, modelChoiceLabel(row)));
      }) : [h("span", { key: "loading", className: "vs-small vs-muted" }, "Loading the model registry…")])),
    target ? h("p", { id: "compare-target", className: "vs-small vs-muted" }, fits
      ? "Records the take you pick into " + target.item + " of " + target.project + "."
      : "Not linked to the storyboard: " + target.item + " takes " + itemJobs(target.item).join(" or ") + " takes only.") : null,
    h("div", { className: "vs-row" },
      h("button", { "data-run-control": "", type: "button", className: "vs-btn primary", disabled: !!planWhy || busy, title: planWhy, onClick: plan }, "Plan compare"),
      h("span", { id: "compare-plan-why", className: "vs-small vs-muted" }, planWhy)));

  let view = null;
  if (compare) {
    const entries = orderEntries(compare, options);
    const why = startWhy(compare, approvals), chosen = str(obj(compare.chosen).model_id);
    const reference = obj(compare.reference), known = Object.values(form.refs).find((choice) => obj(choice.reference).sha256 === reference.sha256 && obj(choice.reference).path === reference.path);
    const still = known && Number.isSafeInteger(known.bytes) ? { run_id: reference.run_id, status: "complete", output: { path: reference.path, sha256: reference.sha256, bytes: known.bytes } } : null;
    const lengths = entries.filter((entry) => entry.status === "complete" && obj(entry.output).media_type === "video").map((entry) => seconds(obj(entry.settings))).filter((value) => value !== null);
    const longest = lengths.length ? Math.max(...lengths) : 0;
    view = h(React.Fragment, null,
      h("section", { className: "vs-card vs-panel", role: "region", "aria-label": "Compare header" },
        h("div", { className: "vs-row vs-between" }, h("b", null, "Compare " + compare.compare_id.slice(0, 8) + " · " + (JOB_LABEL[compare.job] || str(compare.job))),
          compare.target ? h("span", { className: "vs-small vs-muted" }, "For " + str(obj(compare.target).item) + " in " + str(obj(compare.target).project)) : null),
        reference.path ? h("div", { className: "vs-row" },
          still ? h("div", { className: "vs-frame", style: { width: "220px" } }, h(Media, { media: mediaRef.current, take: still, label: "Shared reference still" })) : null,
          h("span", { className: "vs-small vs-muted" }, "Same still for every model: " + str(reference.path))) : null,
        h("p", { style: { margin: 0 } }, str(compare.prompt)),
        compare.negative_prompt ? h("p", { className: "vs-small vs-muted", style: { margin: 0 } }, "Negative prompt: " + str(compare.negative_prompt)) : null,
        h("span", { className: "vs-small" }, "Seed " + String(compare.seed))),
      h("div", { className: "vs-banner" }, NOTICE),
      lengths.length ? h("div", { className: "vs-row vs-between" },
        h("div", { className: "vs-scrub", style: { flex: "1" } }, h("span", null, "0.0 s"),
          h("input", { type: "range", "aria-label": "Scrub all takes", min: 0, max: longest, step: 0.1, value: scrub, onChange: (event) => scrubTo(event.target.value) }),
          h("span", null, scrub.toFixed(1) + " / " + longest.toFixed(1) + " s")),
        h("button", { type: "button", className: "vs-btn", "aria-pressed": String(sync), onClick: () => setSync((value) => !value) }, "Sync playback")) : null,
      h("div", { className: "vs-compare", role: "list" }, ...entries.map((entry) => {
        const [tone, label] = needsApproval(entry) ? ["warn", "Needs approval"] : STATUS[entry.status] || ["", str(entry.status) || "unknown"];
        const settings = obj(entry.settings), draftId = str(entry.draft_id) || str(drafts[entry.model_id]), ref = obj(approvals[entry.model_id]);
        const name = str(entry.label) || entry.model_id;
        const notes = [];
        if (entry.reason) notes.push(h("p", { key: "reason", className: "vs-small vs-muted", style: { margin: 0 } }, str(entry.reason)));
        if (entry.error) notes.push(h("p", { key: "error", className: "vs-small", style: { margin: 0 } }, "Failed: " + redactFailureDetail(entry.error).slice(0, 500)));
        if (arr(entry.changes).length) notes.push(h("ul", { key: "changes", className: "vs-changes" }, ...arr(entry.changes).map((line, index) => h("li", { key: index }, String(line)))));
        const cloud = needsApproval(entry) ? h("div", { className: "vs-field" },
          h("button", { type: "button", className: "vs-btn", disabled: !draftId || busy, title: draftId ? "" : NO_DRAFT, "aria-label": "Get quote for " + entry.model_id,
            onClick: () => quote(entry, draftId) }, "Get quote"),
          quotes[entry.model_id] ? h("span", { className: "vs-small" }, quoteText(quotes[entry.model_id])) : null,
          h("span", null, "Approval path"),
          h("input", { "aria-label": "Approval path for " + entry.model_id, value: str(ref.path), disabled: busy,
            placeholder: approvalProvider(compare.job, entry) === "openrouter_image" ? "workspace/private/image-approvals/…json" : "workspace/private/video-approvals/…json",
            onChange: (event) => setApprovals((current) => ({ ...current, [entry.model_id]: { ...obj(current[entry.model_id]), path: event.target.value } })) }),
          h("span", null, "Approval SHA-256"),
          h("input", { "aria-label": "Approval SHA-256 for " + entry.model_id, value: str(ref.sha256), maxLength: 64, disabled: busy,
            onChange: (event) => setApprovals((current) => ({ ...current, [entry.model_id]: { ...obj(current[entry.model_id]), sha256: event.target.value.trim() } })) })) : null;
        const pick = entry.status === "complete" ? h("label", { className: "vs-row vs-small" },
          h("input", { type: "radio", name: "compare-use-" + compare.compare_id, value: entry.model_id, checked: chosen === entry.model_id, disabled: busy,
            "data-run-control": "", "aria-label": "Use this take: " + name, onChange: () => useTake(entry) }), "Use this take") : null;
        return h("article", { key: entry.model_id, role: "listitem", className: "vs-card vs-col" + (chosen === entry.model_id ? " picked" : ""), "aria-label": "Compare column " + entry.model_id },
          h("div", { className: "vs-frame" }, entry.status === "complete" && entry.output
            ? h(Media, { media: mediaRef.current, take: entry, label: "Take from " + name, video: videoHandlers(entry.model_id) })
            : h("div", { className: "empty" }, entry.status === "skipped" ? "Not run: " + (str(entry.reason) || "skipped") : ACTIVE.has(entry.status) ? "Generating…" : "Not generated yet")),
          h("div", { className: "vs-col-body" },
            h("div", { className: "vs-row vs-between" }, h("h3", null, name), h("span", { className: "vs-badge " + tone }, label)),
            h("dl", { className: "vs-kv" },
              h("dt", null, "Runs on"), h("dd", null, entry.location === "cloud" ? "Cloud via OpenRouter" : "Local"),
              h("dt", null, "Workflow"), h("dd", null, h("code", null, str(entry.workflow_id) || "—")),
              h("dt", null, "Length"), h("dd", null, lengthText(settings)),
              h("dt", null, "Steps"), h("dd", null, Number.isFinite(settings.steps) ? String(settings.steps) : entry.location === "cloud" ? "provider" : "—"),
              h("dt", null, "Wall time"), h("dd", null, clock(entry.elapsed_s)),
              h("dt", null, "Cost"), h("dd", null, costText(entry))),
            ...notes, cloud, pick));
      })),
      h("div", { className: "vs-row" },
        h("button", { "data-run-control": "", type: "button", className: "vs-btn primary", disabled: !!why || busy, title: why, onClick: start }, "Start compare"),
        h("span", { id: "compare-start-why", className: "vs-small vs-muted" }, why)));
  }

  return h("div", { className: "vs-studio vs-comparepage" },
    h("style", null, STORYBOARD_CSS + COMPARE_CSS),
    h("div", { className: "vs-content" },
      h("p", { className: "vs-kicker" }, "Compare takes · one prompt, several models"),
      h("h1", { className: "vs-title" }, "Compare models"),
      h("p", { className: "vs-live", role: "status", "aria-live": "polite" }, message),
      planForm,
      view,
      h("section", { className: "vs-panel", role: "region", "aria-label": "Past compares" },
        h("h2", null, "Past compares"),
        history.length ? h("ul", { className: "vs-history" }, ...history.map((row) => h("li", { key: row.compare_id },
          h("span", null, str(row.created_at) + " · " + (JOB_LABEL[row.job] || str(row.job)) + " · " + str(row.prompt).slice(0, 80)),
          h("span", { className: "vs-small vs-muted" }, arr(row.models).length + " model(s) · " + arr(row.statuses).join(", ") + (obj(row.chosen).model_id ? " · chose " + obj(row.chosen).model_id : "")),
          h("button", { type: "button", className: "vs-btn", disabled: busy, "aria-label": "Open compare " + row.compare_id,
            onClick: () => guarded(() => loadCompare(row.compare_id, { fresh: true })) }, "Open"))))
          : h("p", { className: "vs-small vs-muted" }, "No compares yet."))));
}
