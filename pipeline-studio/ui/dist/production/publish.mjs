/** Pipeline Studio 2.0 - Publish (R31 P10 fix round 1): packaging, drafts and the post that asks.
 *
 * The Production studio's publish tab. It builds a run's packaging (POST /studio/packaging/build:
 * the engine's local writer, refused while none is bound), writes a publish draft
 * (POST /studio/publish/draft), lists the drafts and shows one draft's full card
 * (GET /studio/publish/drafts), and posts one draft only when Luis says yes to THAT post:
 * Post opens a confirmation that repeats the draft's title, privacy and sha256, and its yes
 * calls POST /studio/publish/confirm then POST /studio/publish/upload. The yes is spent by that
 * one post; another post needs a new yes. While the backend's upload_enabled is not exactly
 * true, Confirm this draft and Post are disabled with UPLOAD_OFF_TEXT. Every control that calls
 * a gated route carries data-run-control, so on a PC without run controls it is locked
 * ("Mac/Linux only") and its request is refused before it is sent. Every element is built with
 * createElement and text children.
 */
import * as React from "react";
import { useAppApi } from "./studio_api.mjs";
import { CSS as STORYBOARD_CSS, apiFailure } from "./storyboard.mjs";
import { RUN_CONTROLS_REASON, isRunControlsError } from "./run_controls.mjs";

const h = React.createElement;
const { useEffect, useRef, useState } = React;
const API = "/apps/pipeline-studio/api/studio";
const DRAFT_ID = /^[0-9a-f]{32}$/;
const HEX = /^[0-9a-f]{64}$/;
export const UPLOAD_OFF_TEXT = "YouTube upload is off (Luis turns it on in data/config.json)";
export const DRAFT_KEYS = Object.freeze(["run_id", "platform", "title", "thumbnail", "video", "thumbnail_file",
  "captions", "facts", "editorial", "template", "voice", "rights", "completion"]);
export const MESSAGES = Object.freeze({
  buildFields: "Build packaging needs a run id, a platform, a topic and a summary.",
  timelinePair: "Give the chapter timeline's path and its sha256 (64 lowercase hex), or neither.",
  draftJson: "The draft request must be one JSON object with exactly: " + DRAFT_KEYS.join(", ") + ".",
  posted: "This draft is already posted.",
  noDraft: "The draft answer was incomplete, so nothing can be confirmed or posted.",
});
export const DRAFT_TEMPLATE = JSON.stringify({
  run_id: "", platform: "youtube", title: 0, thumbnail: 0, video: { path: "", sha256: "" }, thumbnail_file: null,
  captions: [], facts: { synthetic: true, real_event: false, real_person_depicted: false, real_people: [], music: [],
    voice_assets: [], prompts: [] }, editorial: { by: "", on: "", note: "" }, template: "", voice: null,
  rights: { models: [], music: [], assets: [], stock: [] }, completion: null }, null, 2);
const CSS = `
.vpb-page .vs-content{max-width:1180px}.vpb-panel{padding:14px 16px;display:grid;gap:10px;margin-bottom:14px}.vpb-panel h2{font:400 19px/1.3 var(--vs-serif);margin:0}
.vpb-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.vpb-mono{font:11px/1.5 var(--vs-mono);overflow-wrap:anywhere}.vpb-alert{margin:0;font-size:12px;color:var(--vs-danger)}
.vpb-off{margin:0;font-size:12px;color:var(--vs-warning);font-weight:650}.vpb-card{border:1px solid var(--vs-border);border-radius:12px;padding:11px 13px;background:var(--vs-bg);display:grid;gap:8px}
.vpb-facts{display:grid;grid-template-columns:minmax(120px,190px) minmax(0,1fr);gap:4px 12px;margin:0}.vpb-facts dt{color:var(--vs-muted);font-size:11px;font-weight:650}.vpb-facts dd{margin:0;font-size:12px;white-space:pre-wrap;overflow-wrap:anywhere}
.vpb-ask{border:1px solid var(--vs-warning);border-radius:12px;padding:11px 13px;display:grid;gap:6px}.vpb-table{width:100%;border-collapse:collapse;font-size:12px}.vpb-table th,.vpb-table td{text-align:left;padding:5px 6px;border-bottom:1px solid var(--vs-border);vertical-align:top}
@media(max-width:720px){.vpb-grid{grid-template-columns:1fr}}
`;

const obj = (value) => (value && typeof value === "object" && !Array.isArray(value) ? value : {});
const arr = (value) => (Array.isArray(value) ? value : []);
const str = (value) => (typeof value === "string" ? value : "");
const strings = (value) => arr(value).filter((item) => typeof item === "string");

/** The text a refusal shows: "Mac/Linux only" for run controls, else the server's own detail or error. */
export function failureText(reason) {
  if (isRunControlsError(reason)) return RUN_CONTROLS_REASON;
  return apiFailure(reason).message;
}

/** POST /studio/packaging/build: exactly run_id, platform, brief {topic, summary} and timeline. */
export function buildRequest(form) {
  const f = obj(form), value = (key) => str(f[key]).trim();
  if (!value("run_id") || !value("platform") || !value("topic") || !value("summary")) throw new Error(MESSAGES.buildFields);
  const path = value("timeline_path"), sha = value("timeline_sha256");
  if ((path || sha) && !(path && HEX.test(sha))) throw new Error(MESSAGES.timelinePair);
  return { run_id: value("run_id"), platform: value("platform"), brief: { topic: value("topic"), summary: value("summary") },
    timeline: path ? { path, sha256: sha } : null };
}

/** POST /studio/publish/draft: the textarea's JSON, one object with exactly the draft keys. */
export function draftRequest(text) {
  let value;
  try { value = JSON.parse(String(text || "")); } catch { throw new Error(MESSAGES.draftJson); }
  const keys = Object.keys(obj(value));
  if (!value || typeof value !== "object" || Array.isArray(value) || keys.length !== DRAFT_KEYS.length
      || !DRAFT_KEYS.every((key) => keys.includes(key))) throw new Error(MESSAGES.draftJson);
  return value;
}

function acceptDrafts(value) {
  const v = obj(value);
  if (!Array.isArray(v.drafts)) throw new Error("The drafts answer has no drafts list.");
  return { rows: v.drafts.filter((d) => d && DRAFT_ID.test(str(d.draft_id))), uploadEnabled: v.upload_enabled === true };
}

/** One draft as the card a post confirms: every field plus the sha256 of its exact bytes. */
export function acceptDraft(value) {
  const v = obj(value), d = obj(v.draft);
  if (!DRAFT_ID.test(str(v.draft_id)) || !HEX.test(str(v.sha256)) || !str(d.title)) throw new Error(MESSAGES.noDraft);
  const thumb = obj(d.thumbnail), disc = obj(d.disclosure), rights = obj(d.rights_ledger), quota = obj(d.quota);
  const pack = obj(d.packaging), variant = Number.isInteger(thumb.variant) ? thumb.variant + 1 : "?";
  return {
    id: v.draft_id, sha256: v.sha256, title: d.title, runId: str(d.run_id), platform: str(d.platform),
    privacy: str(d.privacy_status) || "unknown", video: str(obj(d.video).path),
    thumbnail: "Variant " + variant + ": " + str(thumb.prompt) + " + overlay \u201c" + str(thumb.overlay_text) + "\u201d (editorial layer)",
    thumbnailFile: str(obj(thumb.file).path), description: str(d.description), tags: strings(d.tags), hashtags: strings(d.hashtags),
    chapters: arr(d.chapters).map((c) => str(obj(c).stamp) + " " + str(obj(c).title)),
    disclosure: disc.value === true ? "Disclose: " + str(disc.field) + " = true"
      : disc.value === false ? "Not needed: " + str(disc.field) + " = false" : "Unknown",
    reasons: strings(disc.reasons), c2pa: str(disc.c2pa) || "C2PA: NOT CHECKED (no signer)",
    rightsPath: str(rights.path), rightsSha: str(rights.sha256), open: strings(rights.open),
    quota: quota.verdict === "ask" ? "Within quota (asks)" : quota.verdict === "refuse" ? "Refused" : "Unknown",
    refusals: strings(quota.refusals), packagingPath: str(pack.path), packagingSha: str(pack.sha256),
    posted: v.posted && typeof v.posted === "object" ? obj(v.posted) : null, uploadEnabled: v.upload_enabled === true,
  };
}

export default function PublishPage() {
  const api = useAppApi();
  const apiRef = useRef(api);
  apiRef.current = api;
  const mounted = useRef(false);
  const [list, setList] = useState({ state: "loading", rows: [], uploadEnabled: false, error: "" });
  const [open, setOpen] = useState({ state: "none", draft: null, error: "" });
  const [form, setForm] = useState({ run_id: "", platform: "youtube", topic: "", summary: "", timeline_path: "", timeline_sha256: "" });
  const [draftText, setDraftText] = useState(DRAFT_TEMPLATE);
  const [notes, setNotes] = useState({ build: "", draft: "", post: "" });
  const [problems, setProblems] = useState({ build: "", draft: "", post: "" });
  const [asking, setAsking] = useState(null);
  const [busy, setBusy] = useState("");
  const note = (key, text) => setNotes((n) => ({ ...n, [key]: text }));
  const problem = (key, text) => setProblems((p) => ({ ...p, [key]: text }));

  async function loadList() {
    try {
      const value = acceptDrafts(await apiRef.current.get(API + "/publish/drafts"));
      if (mounted.current) setList({ state: "ready", ...value, error: "" });
    } catch (reason) { if (mounted.current) setList({ state: "error", rows: [], uploadEnabled: false, error: failureText(reason) }); }
  }
  async function openDraft(id) {
    try {
      const draft = acceptDraft(await apiRef.current.get(API + "/publish/drafts?draft_id=" + encodeURIComponent(id)));
      if (mounted.current) setOpen({ state: "ready", draft, error: "" });
      return draft;
    } catch (reason) { if (mounted.current) setOpen({ state: "error", draft: null, error: failureText(reason) }); return null; }
  }
  useEffect(() => {
    mounted.current = true;
    loadList();
    return () => { mounted.current = false; };
  }, []);

  async function run(key, work) {
    problem(key, ""); note(key, ""); setBusy(key);
    try { await work(); } catch (reason) { if (mounted.current) problem(key, failureText(reason)); }
    finally { if (mounted.current) setBusy(""); }
  }
  const buildPackaging = () => run("build", async () => {
    const body = buildRequest(form);
    const made = obj(await apiRef.current.post(API + "/packaging/build", body));
    if (mounted.current) note("build", "Packaging written: " + str(made.path) + " · sha256 " + str(made.sha256));
  });
  const createDraft = () => run("draft", async () => {
    const body = draftRequest(draftText);
    const made = obj(await apiRef.current.post(API + "/publish/draft", body));
    if (!mounted.current) return;
    note("draft", "Draft written: " + str(made.path) + " · sha256 " + str(made.sha256));
    await loadList();
    if (DRAFT_ID.test(str(made.draft_id))) await openDraft(made.draft_id);
  });
  const canPost = (draft) => !!draft && draft.uploadEnabled && !draft.posted;
  const confirmDraft = (draft) => run("post", async () => {
    if (!canPost(draft)) return;
    const held = obj(await apiRef.current.post(API + "/publish/confirm", { draft_id: draft.id, draft_sha256: draft.sha256 }));
    if (mounted.current) note("post", str(held.message) || "Confirmed this exact draft for one post.");
  });
  const askToPost = (draft) => {
    if (!canPost(draft)) return;
    problem("post", ""); note("post", "");
    setAsking({ draft_id: draft.id, sha256: draft.sha256, title: draft.title, privacy: draft.privacy });
  };
  // The yes is spent the moment it is clicked: the question closes before the first request,
  // so a second post always needs Post and a new yes.
  const yesPost = () => {
    const ask = asking;
    if (!ask) return;
    setAsking(null);
    return run("post", async () => {
      const body = { draft_id: ask.draft_id, draft_sha256: ask.sha256 };
      const held = obj(await apiRef.current.post(API + "/publish/confirm", body));
      const posted = obj(await apiRef.current.post(API + "/publish/upload", { ...body, confirmation: str(held.confirmation) }));
      if (!mounted.current) return;
      note("post", "Posted " + ask.title + ": video " + str(posted.video_id) + (str(posted.watch_url) ? " · " + posted.watch_url : "") + ".");
      await loadList();
      await openDraft(ask.draft_id);
    });
  };

  const runButton = (label, click, disabled = false, extra = {}) => h("button", { "data-run-control": "", type: "button",
    className: "vs-btn", disabled: !!busy || disabled, onClick: click, ...extra }, label);
  const plainButton = (label, click, extra = {}) => h("button", { type: "button", className: "vs-btn", onClick: click, ...extra }, label);
  const alert = (key) => (problems[key] ? h("p", { className: "vpb-alert", role: "alert" }, problems[key]) : null);
  const live = (key, name) => h("p", { className: "vs-live", role: "status", "aria-live": "polite", "aria-label": name + " status" }, notes[key]);
  const field = (key, label, extra = {}) => h("label", { className: "vs-field" }, label,
    h("input", { type: "text", value: form[key], "aria-label": label, onChange: (event) => setForm((f) => ({ ...f, [key]: event.target.value })), ...extra }));
  const fact = (term, ...value) => [h("dt", { key: term + ":t" }, term), h("dd", { key: term + ":d" }, ...value)];
  const items = (rows, empty) => (rows.length ? h("ul", null, ...rows.map((row, i) => h("li", { key: i }, row))) : empty);

  function card(draft) {
    const off = !draft.uploadEnabled, reason = off ? UPLOAD_OFF_TEXT : draft.posted ? MESSAGES.posted : "";
    const disabled = !canPost(draft);
    return h("article", { className: "vpb-card", "aria-label": "Draft " + draft.title },
      h("h3", null, draft.title),
      h("dl", { className: "vpb-facts" },
        ...fact("Draft sha256 (what a post confirms)", h("span", { className: "vpb-mono" }, draft.sha256)),
        ...fact("Privacy", draft.privacy),
        ...fact("Platform · run", draft.platform + " · " + draft.runId),
        ...fact("Video", h("span", { className: "vpb-mono" }, draft.video)),
        ...fact("Thumbnail", draft.thumbnail, draft.thumbnailFile ? h("div", { className: "vpb-mono" }, draft.thumbnailFile) : null),
        ...fact("Description", draft.description),
        ...fact("Tags", draft.tags.join(", ")),
        ...fact("Hashtags", draft.hashtags.join(" ")),
        ...fact("Chapters", items(draft.chapters, "None")),
        ...fact("AI disclosure", h("div", null, draft.disclosure), items(draft.reasons, null), h("div", null, draft.c2pa)),
        ...fact("Rights ledger", h("div", { className: "vpb-mono" }, draft.rightsPath), h("div", { className: "vpb-mono" }, draft.rightsSha),
          items(draft.open, "No open rows")),
        ...fact("YouTube quota", h("div", null, draft.quota), items(draft.refusals, null)),
        ...fact("Packaging", h("div", { className: "vpb-mono" }, draft.packagingPath), h("div", { className: "vpb-mono" }, draft.packagingSha)),
        ...fact("Posted", draft.posted ? "Posted: video " + str(draft.posted.video_id) : "Not posted")),
      reason ? h("p", { className: off ? "vpb-off" : "vs-small", id: "vpb-why-" + draft.id }, reason) : null,
      h("div", { className: "vs-actions" },
        runButton("Confirm this draft", () => confirmDraft(draft), disabled, reason ? { title: reason, "aria-describedby": "vpb-why-" + draft.id } : {}),
        runButton("Post", () => askToPost(draft), disabled, reason ? { title: reason, "aria-describedby": "vpb-why-" + draft.id } : {})),
      asking && asking.draft_id === draft.id ? h("div", { className: "vpb-ask", role: "dialog", "aria-label": "Post this draft?" },
        h("strong", null, "Post this draft to YouTube?"),
        h("div", null, "Title: " + asking.title),
        h("div", null, "Privacy: " + asking.privacy),
        h("div", { className: "vpb-mono" }, "Draft sha256: " + asking.sha256),
        h("p", { className: "vs-small", style: { margin: 0 } }, "Yes posts this exact draft once. Another post needs Post and a new yes."),
        h("div", { className: "vs-actions" },
          runButton("Yes, post this draft", yesPost),
          plainButton("Cancel", () => setAsking(null)))) : null,
      live("post", "Post"), alert("post"));
  }

  const rows = list.rows;
  return h("div", { className: "vs-studio vpb-page" },
    h("style", null, STORYBOARD_CSS + CSS),
    h("div", { className: "vs-content" },
      h("p", { className: "vs-kicker" }, "Production studio"),
      h("h1", { className: "vs-title" }, "Publish"),
      h("p", { className: "vs-lede" }, "Build a run's packaging, write a publish draft, read its full card, and post it only after you say yes to that post. Drafts are always private."),
      list.state === "ready" && !list.uploadEnabled ? h("p", { className: "vpb-off" }, UPLOAD_OFF_TEXT) : null,
      h("section", { className: "vs-card vpb-panel", "aria-label": "Build packaging" },
        h("h2", null, "Build packaging"),
        h("div", { className: "vpb-grid" }, field("run_id", "Run id"), field("platform", "Platform"), field("topic", "Topic"),
          field("summary", "Summary"), field("timeline_path", "Chapter timeline path (optional)"),
          field("timeline_sha256", "Chapter timeline sha256 (optional)")),
        h("div", { className: "vs-actions" }, runButton("Build packaging", buildPackaging)),
        live("build", "Build packaging"), alert("build")),
      h("section", { className: "vs-card vpb-panel", "aria-label": "Create draft" },
        h("h2", null, "Create draft"),
        h("label", { className: "vs-field" }, "Draft request (JSON)",
          h("textarea", { value: draftText, rows: 14, "aria-label": "Draft request (JSON)", onChange: (event) => setDraftText(event.target.value) })),
        h("div", { className: "vs-actions" }, runButton("Create draft", createDraft)),
        live("draft", "Create draft"), alert("draft")),
      h("section", { className: "vs-card vpb-panel", "aria-label": "Publish drafts" },
        h("div", { className: "vs-row vs-between" }, h("h2", null, "Publish drafts"), plainButton("Refresh drafts", () => loadList())),
        list.state === "error" ? h("p", { className: "vpb-alert", role: "alert" }, list.error)
          : list.state === "loading" ? h("p", { className: "vs-small" }, "Loading the drafts…")
            : !rows.length ? h("p", { className: "vs-small" }, "No publish drafts yet.")
              : h("table", { className: "vpb-table" },
                h("thead", null, h("tr", null, ...["Title", "Run", "Platform", "Created", "Draft sha256", "Disclose", "Quota", "Posted", ""].map((t, i) => h("th", { key: i }, t)))),
                h("tbody", null, ...rows.map((r) => h("tr", { key: r.draft_id },
                  h("td", null, str(r.title)), h("td", null, str(r.run_id)), h("td", null, str(r.platform)), h("td", null, str(r.created_at)),
                  h("td", { className: "vpb-mono" }, str(r.sha256)),
                  h("td", null, r.disclose === true ? "Disclose" : r.disclose === false ? "Not needed" : "Unknown"),
                  h("td", null, r.quota_verdict === "ask" ? "Within quota (asks)" : r.quota_verdict === "refuse" ? "Refused" : "Unknown"),
                  h("td", null, r.posted === true ? "Posted" : "Not posted"),
                  h("td", null, plainButton("Open", () => openDraft(r.draft_id), { "aria-label": "Open " + str(r.title) })))))),
        open.state === "error" ? h("p", { className: "vpb-alert", role: "alert" }, open.error) : null,
        open.state === "ready" ? card(open.draft) : null)));
}
