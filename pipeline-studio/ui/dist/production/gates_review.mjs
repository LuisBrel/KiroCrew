/** Pipeline Studio 2.0 - Gates & review (R31 G): the engine's gates and its A/V review queue.
 *
 * R31 Q moved both out of the retired repo dashboard into five signed routes: GET /studio/gates,
 * POST /studio/gates/decide, GET /studio/review-queue, POST /studio/review-queue/decide and
 * GET /studio/review-queue/media. The engine owns the state (each session's review ledger and the
 * queue under its output root); this page reads it and records a decision. All five are GATED
 * (the ledger append needs fcntl's lock), so every control that calls one carries data-run-control:
 * on a PC without run controls it shows "· Mac/Linux only" and does nothing, and the reads are
 * refused before they are sent. Every element is built with createElement and text children.
 */
import * as React from "react";
import { useAppApi } from "./studio_api.mjs";
import { tabListKeyDown, tabProps } from "./tabs.mjs";
import { CSS as STORYBOARD_CSS, apiFailure } from "./storyboard.mjs";
import { digestBytes } from "./history_export.mjs";
import { createObjectUrlOwner } from "./history_async.mjs";
import { RUN_CONTROLS_REASON, isRunControlsError } from "./run_controls.mjs";

const h = React.createElement;
const { useEffect, useRef, useState } = React;
const API = "/apps/pipeline-studio/api/studio";
const MAX_TEXT = 2000; // backend/studio/server.py MAX_GATE_TEXT; the queue's reason limit too
const MEDIA_MAX = 256 * 1024 * 1024;
const PENDING = "pending_independent_human_review";
const ENTRY_ID = /^[a-z0-9][a-z0-9._-]{1,127}$/;
const HEX = /^[0-9a-f]{64}$/;
const SECTIONS = [["gates", "Gates"], ["queue", "A/V review queue"]];
const SECTION_IDS = SECTIONS.map(([id]) => id);
const GATE_ACTIONS = [["continue", "Continue"], ["modify", "Modify"], ["reject", "Reject"]];
const DECIDED = Object.freeze({ continue: "Continued", modify: "Modification requested", reject: "Rejected" });
const LEDGER = Object.freeze({ approved: "Approved", override: "Approved (override)", rejected: "Rejected",
  modification_requested: "Retake requested", timed_out: "Timed out" });
const CHECKLISTS = [["review_modes", "required_review_modes", "Review modes"],
  ["visual_observations", "required_visual_observations", "Visual observations"],
  ["audio_gates", "required_audio_gates", "Audio gates"]];
export const MESSAGES = Object.freeze({
  modifyNeedsText: "Modify needs instructions: say what to change.",
  textTooLong: "Keep the text to 2000 characters or fewer.",
  approveNeedsAll: "Every required review mode, visual observation, and audio gate must pass.",
  notesRequired: "Concrete notes are required for rejection or retake.",
  mediaChanged: "The candidate's bytes differ from its queue entry, so it is not shown.",
  mediaTooLarge: "This candidate is over 256 MiB, too large to play here.",
  mediaRoute: "This queue entry names no valid media route.",
});
const CSS = `
.vgr-page .vs-content{max-width:1180px}.vgr-tabs{display:inline-flex;gap:4px;padding:4px;border:1px solid var(--vs-border);border-radius:11px;background:var(--vs-card);margin:0 0 14px}.vgr-tab{min-height:32px;padding:5px 12px;border:1px solid transparent;border-radius:8px;background:transparent;color:var(--vs-muted);font-size:12px;font-weight:650}.vgr-tab[aria-selected="true"]{background:var(--vs-soft);border-color:color-mix(in srgb,var(--vs-accent) 25%,var(--vs-card));color:var(--vs-accent)}
.vgr-panel{padding:14px 16px;display:grid;gap:10px}.vgr-panel h2{font:400 19px/1.3 var(--vs-serif);margin:0}.vgr-item{border:1px solid var(--vs-border);border-radius:12px;padding:11px 13px;background:var(--vs-bg);display:grid;gap:8px}.vgr-item h3{margin:0;font-size:14px;font-weight:650}.vgr-meta{font:11px/1.5 var(--vs-mono);color:var(--vs-muted);overflow-wrap:anywhere}.vgr-alert{margin:0;font-size:12px;color:var(--vs-danger)}.vgr-checks{display:grid;gap:4px;border:1px solid var(--vs-border);border-radius:9px;padding:7px 10px;margin:0}.vgr-checks legend{font-size:10px;letter-spacing:1px;text-transform:uppercase;color:var(--vs-muted);font-weight:700}.vgr-check{display:flex;gap:7px;align-items:center;font-size:12px}.vgr-item video,.vgr-item audio{width:100%;max-height:420px;border-radius:9px;background:var(--vs-card)}.vgr-errors{margin:0;padding-left:18px;font-size:11px;color:var(--vs-warning)}
`;

const obj = (value) => (value && typeof value === "object" && !Array.isArray(value) ? value : {});
const arr = (value) => (Array.isArray(value) ? value : []);
const str = (value) => (typeof value === "string" ? value : "");
const plural = (n, one, many) => n + " " + (n === 1 ? one : many);
export const humanize = (key) => { const t = String(key).replace(/[_-]+/g, " ").trim(); return t.charAt(0).toUpperCase() + t.slice(1); };
const gateKey = (gate) => "gate:" + gate.session_id + ":" + gate.request_id;
const entryKey = (entry) => "entry:" + entry.entry_id;

/** The text a refusal shows: "Mac/Linux only" for run controls, else the server's own detail or error. */
export function failureText(reason) {
  if (isRunControlsError(reason)) return RUN_CONTROLS_REASON;
  return apiFailure(reason).message;
}

/** POST /studio/gates/decide: exactly session_id, request_id and action, plus the text when there is any. */
export function gateDecision(gate, action, text = "") {
  const note = String(text || "").trim();
  if (!DECIDED[action]) throw new Error("Unknown gate action.");
  if (note.length > MAX_TEXT) throw new Error(MESSAGES.textTooLong);
  if (action === "modify" && !note) throw new Error(MESSAGES.modifyNeedsText);
  const body = { session_id: gate.session_id, request_id: gate.request_id, action };
  if (note) body.text = note;
  return body;
}

/** POST /studio/review-queue/decide: all seven fields, every required checklist key as a boolean. */
export function queueDecision(entry, decision, ui) {
  const review = obj(ui), reason = str(review.notes).trim();
  if (reason.length > MAX_TEXT) throw new Error(MESSAGES.textTooLong);
  const lists = Object.fromEntries(CHECKLISTS.map(([kind, required]) =>
    [kind, Object.fromEntries(arr(entry[required]).map((key) => [key, obj(review[kind])[key] === true]))]));
  const passed = CHECKLISTS.every(([kind]) => Object.values(lists[kind]).every(Boolean));
  if (decision === "approve_candidate" && !passed) throw new Error(MESSAGES.approveNeedsAll);
  if ((decision === "reject" || decision === "request_retake") && !reason) throw new Error(MESSAGES.notesRequired);
  const shots = str(review.shot_ids).split(",").map((s) => s.trim()).filter(Boolean);
  return { entry_id: entry.entry_id, decision, reason, ...lists,
    retake_scope: decision === "request_retake" ? { shot_ids: shots, instructions: reason } : {} };
}

/** The studio path of an entry's media: only the exact route the backend names for that entry_id. */
export function mediaPath(entry) {
  const id = str(entry.entry_id), route = "/studio/review-queue/media?entry_id=" + encodeURIComponent(id);
  if (!ENTRY_ID.test(id) || entry.media_route !== route) throw new Error(MESSAGES.mediaRoute);
  return API + route.slice("/studio".length);
}

async function rawFailure(response) {
  const status = Number(response && response.status) || 0;
  let body = {};
  try { body = obj(await response.json()); } catch { body = {}; }
  return Object.assign(new Error("HTTP " + status), { name: "ApiError", status, body: JSON.stringify(body) });
}

/** The candidate's bytes, read raw through the gated door and kept only when they match its entry. */
export async function readCandidate(api, entry) {
  const path = mediaPath(entry), bytes = entry.final_media_bytes, sha = entry.final_media_sha256;
  if (!Number.isSafeInteger(bytes) || bytes <= 0 || !HEX.test(str(sha))) throw new Error(MESSAGES.mediaChanged);
  if (bytes > MEDIA_MAX) throw new Error(MESSAGES.mediaTooLarge);
  const response = await api.raw(path, { method: "GET", cache: "no-store" });
  if (!response || !response.ok) throw await rawFailure(response);
  const type = str(response.headers && response.headers.get("content-type")).split(";", 1)[0].trim().toLowerCase();
  if (!/^(video|audio)\/[a-z0-9.+-]+$/.test(type)) throw new Error("The candidate is not a video or audio file (" + (type || "no type") + ").");
  const data = new Uint8Array(await response.arrayBuffer());
  if (data.length !== bytes || await digestBytes(data) !== sha) throw new Error(MESSAGES.mediaChanged);
  return new Blob([data], { type });
}

function acceptGates(value) {
  const v = obj(value);
  if (!Array.isArray(v.gates)) throw new Error("The gates response was incomplete.");
  return { gates: v.gates.filter((g) => g && typeof g.session_id === "string" && typeof g.request_id === "string"),
    errors: arr(v.errors), truncated: v.truncated === true };
}
function acceptQueue(value) {
  const v = obj(value);
  if (!Array.isArray(v.entries)) throw new Error("The review queue response was incomplete.");
  return { entries: v.entries.filter((e) => e && typeof e.entry_id === "string"), errors: arr(v.errors), reviewer: obj(v.reviewer) };
}
function gatesSummary(value) {
  const waiting = value.gates.filter((g) => g.waiting === true).length;
  return waiting + " waiting · " + plural(value.gates.length, "gate", "gates") + "." +
    (value.errors.length ? " " + plural(value.errors.length, "review ledger", "review ledgers") + " could not be read." : "") +
    (value.truncated ? " Only the first 200 sessions are listed." : "");
}
function queueSummary(value) {
  const pending = value.entries.filter((e) => e.status === PENDING).length, n = value.errors.length;
  const who = str(value.reviewer.actor) || "pipeline-studio", role = str(value.reviewer.role) || "approver";
  return pending + " pending · " + plural(value.entries.length, "candidate", "candidates") + "." +
    (n ? (n === 1 ? " 1 invalid queue entry was withheld." : " " + n + " invalid queue entries were withheld.") : "") +
    " Decisions are recorded as " + who + " (" + role + "); a candidate approval never grants production or publication authority.";
}

export default function GatesReviewPage() {
  const api = useAppApi();
  const apiRef = useRef(api);
  apiRef.current = api;
  const mounted = useRef(false);
  const urls = useRef(null);
  if (urls.current === null) urls.current = createObjectUrlOwner();
  const [section, setSection] = useState("gates");
  const [gates, setGates] = useState({ state: "loading", value: null, error: "" });
  const [queue, setQueue] = useState({ state: "loading", value: null, error: "" });
  const [notice, setNotice] = useState({ gates: "", queue: "" });
  const [busy, setBusy] = useState("");
  const [texts, setTexts] = useState({});
  const [problems, setProblems] = useState({});
  const [reviews, setReviews] = useState({});
  const [media, setMedia] = useState(null);
  const problem = (key, message) => setProblems((p) => ({ ...p, [key]: message }));

  async function loadGates() {
    try {
      const value = acceptGates(await apiRef.current.get(API + "/gates"));
      if (mounted.current) setGates({ state: "ready", value, error: "" });
    } catch (reason) { if (mounted.current) setGates({ state: "error", value: null, error: failureText(reason) }); }
  }
  async function loadQueue() {
    try {
      const value = acceptQueue(await apiRef.current.get(API + "/review-queue"));
      if (mounted.current) setQueue({ state: "ready", value, error: "" });
    } catch (reason) { if (mounted.current) setQueue({ state: "error", value: null, error: failureText(reason) }); }
  }
  useEffect(() => {
    mounted.current = true;
    loadGates();
    loadQueue();
    return () => { mounted.current = false; urls.current.clear(); };
  }, []);

  async function decideGate(gate, action) {
    const key = gateKey(gate);
    let body;
    try { body = gateDecision(gate, action, texts[key]); } catch (reason) { problem(key, reason.message); return; }
    problem(key, ""); setNotice((n) => ({ ...n, gates: "" })); setBusy(key);
    try {
      await apiRef.current.post(API + "/gates/decide", body);
      if (!mounted.current) return;
      setTexts((t) => ({ ...t, [key]: "" }));
      setNotice((n) => ({ ...n, gates: "Recorded " + action + " for " + gate.phase + " in " + gate.session_id + "." }));
      await loadGates();
    } catch (reason) { if (mounted.current) problem(key, failureText(reason)); }
    finally { if (mounted.current) setBusy(""); }
  }
  const reviewOf = (entry) => reviews[entry.entry_id] ||
    { review_modes: {}, visual_observations: {}, audio_gates: {}, notes: "", shot_ids: "" };
  const editReview = (entry, change) => setReviews((r) => ({ ...r, [entry.entry_id]: { ...reviewOf(entry), ...change } }));
  async function decideEntry(entry, decision, label) {
    const key = entryKey(entry);
    let body;
    try { body = queueDecision(entry, decision, reviewOf(entry)); } catch (reason) { problem(key, reason.message); return; }
    problem(key, ""); setNotice((n) => ({ ...n, queue: "" })); setBusy(key);
    try {
      await apiRef.current.post(API + "/review-queue/decide", body);
      if (!mounted.current) return;
      setReviews((r) => { const next = { ...r }; delete next[entry.entry_id]; return next; });
      setNotice((n) => ({ ...n, queue: "Recorded " + label.toLowerCase() + " for " + entry.label + "." }));
      await loadQueue();
    } catch (reason) { if (mounted.current) problem(key, failureText(reason)); }
    finally { if (mounted.current) setBusy(""); }
  }
  async function play(entry) {
    const key = entryKey(entry);
    problem(key, ""); setBusy("play:" + entry.entry_id);
    try {
      const blob = await readCandidate(apiRef.current, entry);
      if (!mounted.current) return;
      setMedia({ entry_id: entry.entry_id, url: urls.current.preview(blob), kind: blob.type.startsWith("audio/") ? "audio" : "video" });
    } catch (reason) {
      if (!mounted.current) return;
      if (media && media.entry_id === entry.entry_id) { urls.current.clearPreview(); setMedia(null); }
      problem(key, failureText(reason));
    } finally { if (mounted.current) setBusy(""); }
  }

  const runButton = (label, aria, click) => h("button", { "data-run-control": "", type: "button", className: "vs-btn",
    "aria-label": aria, disabled: !!busy, onClick: click }, label);
  const alert = (key) => (problems[key] ? h("p", { className: "vgr-alert", role: "alert" }, problems[key]) : null);
  const live = (name, text) => h("p", { className: "vs-live", role: "status", "aria-live": "polite", "aria-label": name + " status" }, text);
  const errorList = (rows, id) => (rows.length ? h("ul", { className: "vgr-errors" },
    ...rows.map((row, i) => h("li", { key: i }, str(obj(row)[id]) + ": " + str(obj(row).error)))) : null);

  function gateView(gate) {
    const key = gateKey(gate), name = gate.phase + " for " + gate.session_id;
    const meta = "session " + gate.session_id + " · request " + gate.request_id.slice(0, 8) + " · requested " +
      (str(gate.requested_at) || "—") + " · " + plural(arr(gate.artifacts).length, "artifact", "artifacts");
    const decided = gate.waiting === true ? null : (DECIDED[gate.action] || "Decided") + " by " + (str(gate.decided_by) || "—") +
      " at " + (str(gate.decided_at) || "—") + (str(gate.reason) ? ": " + gate.reason : "");
    return h("article", { key, className: "vgr-item", "aria-label": "Gate " + name },
      h("div", { className: "vs-row vs-between" }, h("h3", null, gate.phase),
        h("span", { className: "vs-badge " + (gate.waiting === true ? "warn" : "ok") }, gate.waiting === true ? "Waiting" : "Decided")),
      h("div", { className: "vgr-meta" }, meta),
      decided ? h("p", { className: "vs-small", style: { margin: 0 } }, decided) : null,
      gate.waiting === true ? h("label", { className: "vs-field" }, "Instructions (required for Modify)",
        h("textarea", { value: texts[key] || "", maxLength: MAX_TEXT, "aria-label": "Instructions for " + gate.phase + " in " + gate.session_id,
          onChange: (event) => setTexts((t) => ({ ...t, [key]: event.target.value })) })) : null,
      gate.waiting === true ? h("div", { className: "vs-actions" },
        ...GATE_ACTIONS.map(([action, label]) => runButton(label, label + " " + name, () => decideGate(gate, action)))) : null,
      alert(key));
  }
  function entryView(entry) {
    const key = entryKey(entry), ui = reviewOf(entry), pending = entry.status === PENDING;
    const decision = obj(entry.decision), shown = media && media.entry_id === entry.entry_id ? media : null;
    const decided = entry.decision ? (LEDGER[decision.type] || humanize(str(decision.type))) + " by " + str(decision.actor) +
      " (" + str(decision.actor_role) + ") at " + str(decision.created_at) + (str(decision.reason) ? ": " + decision.reason : "") : "";
    return h("article", { key, className: "vgr-item", "aria-label": "Candidate " + entry.label },
      h("div", { className: "vs-banner warn" }, str(entry.required_disclaimer) || "CANDIDATE HUMAN REVIEW — NOT PRODUCTION"),
      h("div", { className: "vs-row vs-between" }, h("h3", null, entry.label),
        h("span", { className: "vs-badge " + (pending ? "warn" : "ok") }, humanize(str(entry.status)))),
      h("div", { className: "vgr-meta" }, str(entry.family_id) + " · " + str(entry.package_id) + " · SHA-256 " + str(entry.final_media_sha256)),
      decided ? h("p", { className: "vs-small", style: { margin: 0 } }, decided) : null,
      shown ? h(shown.kind, { src: shown.url, controls: true, preload: "metadata", "aria-label": "Playback of " + entry.label }) : null,
      pending ? h(React.Fragment, null,
        ...CHECKLISTS.map(([kind, required, legend]) => (arr(entry[required]).length ? h("fieldset", { key: kind, className: "vgr-checks" },
          h("legend", null, legend),
          ...arr(entry[required]).map((check) => h("label", { key: check, className: "vgr-check" },
            h("input", { type: "checkbox", checked: obj(ui[kind])[check] === true, "aria-label": humanize(check) + " for " + entry.label,
              onChange: (event) => editReview(entry, { [kind]: { ...obj(ui[kind]), [check]: event.target.checked === true } }) }),
            h("span", null, humanize(check))))) : null)),
        h("label", { className: "vs-field" }, "Notes (required to reject or request a retake)",
          h("textarea", { value: ui.notes, maxLength: MAX_TEXT, "aria-label": "Notes for " + entry.label,
            onChange: (event) => editReview(entry, { notes: event.target.value }) })),
        h("label", { className: "vs-field" }, "Shots to retake (comma-separated)",
          h("input", { type: "text", value: ui.shot_ids, placeholder: "shot-01, shot-02", "aria-label": "Shots to retake for " + entry.label,
            onChange: (event) => editReview(entry, { shot_ids: event.target.value }) }))) : null,
      h("div", { className: "vs-actions" },
        runButton("Play candidate", "Play " + entry.label, () => play(entry)),
        ...(pending ? [
          runButton("Approve candidate", "Approve candidate " + entry.label, () => decideEntry(entry, "approve_candidate", "Approve candidate")),
          runButton("Request retake", "Request retake of " + entry.label, () => decideEntry(entry, "request_retake", "Request retake")),
          runButton("Reject", "Reject " + entry.label, () => decideEntry(entry, "reject", "Reject"))] : [])),
      alert(key));
  }

  const gatesText = gates.state === "ready" ? gatesSummary(gates.value) : gates.state === "error" ? gates.error : "Loading gates…";
  const queueText = queue.state === "ready" ? queueSummary(queue.value) : queue.state === "error" ? queue.error : "Loading the review queue…";
  const counts = {
    gates: gates.state === "ready" ? " (" + gates.value.gates.filter((g) => g.waiting === true).length + " waiting)" : "",
    queue: queue.state === "ready" ? " (" + queue.value.entries.filter((e) => e.status === PENDING).length + " pending)" : "",
  };
  const panel = section === "gates"
    ? h("section", { role: "tabpanel", "aria-label": "Gates", className: "vs-card vgr-panel" },
      h("div", { className: "vs-row vs-between" }, h("h2", null, "Gates"), runButton("Refresh gates", "Refresh gates", () => loadGates())),
      live("Gates", (notice.gates ? notice.gates + " " : "") + gatesText),
      gates.state === "ready" ? errorList(gates.value.errors, "session_id") : null,
      ...(gates.state === "ready" ? gates.value.gates.map(gateView) : []))
    : h("section", { role: "tabpanel", "aria-label": "A/V review queue", className: "vs-card vgr-panel" },
      h("div", { className: "vs-row vs-between" }, h("h2", null, "A/V review queue"),
        runButton("Refresh review queue", "Refresh review queue", () => loadQueue())),
      live("A/V review queue", (notice.queue ? notice.queue + " " : "") + queueText),
      queue.state === "ready" ? errorList(queue.value.errors, "entry_id") : null,
      ...(queue.state === "ready" ? queue.value.entries.map(entryView) : []));
  return h("div", { className: "vs-studio vgr-page" },
    h("style", null, STORYBOARD_CSS + CSS),
    h("div", { className: "vs-content" },
      h("p", { className: "vs-kicker" }, "Production studio"),
      h("h1", { className: "vs-title" }, "Gates & review"),
      h("p", { className: "vs-lede" }, "Decide a gated run's open gate, and review sealed A/V candidates. The engine records each decision in the session's review ledger; nothing here approves production."),
      h("div", { className: "vgr-tabs", role: "tablist", "aria-label": "Gates and review", onKeyDown: tabListKeyDown(SECTION_IDS, section, setSection) },
        ...SECTIONS.map(([id, label]) => h("button", { key: id, type: "button", ...tabProps(id, section), className: "vgr-tab",
          onClick: () => setSection(id) }, label + counts[id]))),
      panel));
}
