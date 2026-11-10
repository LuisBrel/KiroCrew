/**
 * Pipeline Studio 2.0 — Creative workflows tab (moved from Video Pipeline Studio 0.3.8).
 * Data and authority come only from the signed app backend.
 */
import * as React from "react";
import { useAppApi } from "./studio_api.mjs";
import { tabListKeyDown, tabProps } from "./tabs.mjs";

const h = React.createElement;
const RUN_TABS = [["runs", "Runs"], ["outputs", "Outputs"], ["ai", "AI proposal review"]];
const RUN_TAB_IDS = RUN_TABS.map(([id]) => id);
const { useCallback, useEffect, useMemo, useRef, useState } = React;
const API = "/apps/pipeline-studio/api/studio";
const UNACCEPTED_OUTPUT_LABEL = "TECHNICAL DEMO — NOT PRODUCTION";

const CSS = `
.vpc{--bg:var(--ps-bg);--panel:var(--ps-card);--panel2:var(--ps-soft);--line:var(--ps-border);--text:var(--ps-text);--muted:var(--ps-muted);--mint:var(--ps-accent);--purple:var(--ps-info);--amber:var(--ps-warning);--red:var(--ps-danger);min-height:100%;color:var(--text);background:radial-gradient(circle at 15% -10%,color-mix(in srgb,var(--ps-accent) 13%,transparent),transparent 34rem),radial-gradient(circle at 95% 8%,color-mix(in srgb,var(--ps-info) 12%,transparent),transparent 31rem),var(--bg);font:13px/1.48 Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
.vpc *{box-sizing:border-box}.vpc button,.vpc input,.vpc select,.vpc textarea{font:inherit}.vpc button:focus-visible,.vpc input:focus-visible,.vpc select:focus-visible,.vpc textarea:focus-visible,.vpc-node:focus-visible{outline:2px solid var(--mint);outline-offset:2px}
.vpc-top{position:sticky;top:0;z-index:10;min-height:72px;padding:14px 20px;display:flex;align-items:center;justify-content:space-between;gap:16px;border-bottom:1px solid color-mix(in srgb,var(--ps-muted) 16%,transparent);background:color-mix(in srgb,var(--ps-bg) 82%,transparent);backdrop-filter:blur(16px)}
.vpc-brand{display:flex;align-items:center;gap:12px;min-width:0}.vpc-title{font-size:17px;font-weight:760;letter-spacing:-.02em}.vpc-sub{color:var(--muted);font-size:11px}.vpc-topmeta{display:flex;align-items:center;justify-content:flex-end;gap:7px;flex-wrap:wrap}.vpc-chip{display:inline-flex;align-items:center;gap:6px;padding:4px 9px;border:1px solid color-mix(in srgb,var(--ps-muted) 17%,transparent);border-radius:999px;color:var(--muted);background:var(--ps-card);font-size:10px}.vpc-dot{width:7px;height:7px;border-radius:50%;background:var(--ps-soft)}.vpc-dot.ok{background:var(--mint)}.vpc-dot.warn{background:var(--amber)}.vpc-clock{font:600 11px ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--ps-text)}
.vpc-layout{display:grid;grid-template-columns:230px minmax(470px,1fr) 330px;gap:12px;padding:12px;min-height:calc(100vh - 72px)}.vpc-panel{border:1px solid color-mix(in srgb,var(--ps-muted) 16%,transparent);border-radius:16px;background:linear-gradient(180deg,color-mix(in srgb,var(--ps-card) 95%,transparent),color-mix(in srgb,var(--ps-card) 96%,transparent));box-shadow:0 18px 52px rgba(0,0,0,.18);overflow:hidden}.vpc-head{min-height:49px;padding:11px 13px;display:flex;align-items:center;justify-content:space-between;gap:8px;border-bottom:1px solid color-mix(in srgb,var(--ps-muted) 14%,transparent)}.vpc-kicker{color:var(--ps-muted);font-size:10px;font-weight:780;letter-spacing:.09em;text-transform:uppercase}.vpc-note{color:var(--ps-muted);font-size:10px}
.vpc-rail{display:flex;flex-direction:column;min-height:620px}.vpc-filter{padding:9px;display:grid;gap:8px;border-bottom:1px solid color-mix(in srgb,var(--ps-muted) 12%,transparent)}.vpc-filter input{width:100%;padding:8px 9px;border:1px solid var(--ps-border);border-radius:9px;color:var(--text);background:var(--ps-card)}.vpc-filterrow{display:flex;gap:5px}.vpc-filterbtn{padding:5px 8px;border:1px solid var(--ps-border);border-radius:999px;color:var(--ps-muted);background:var(--ps-card);font-size:9px;cursor:pointer}.vpc-filterbtn.on{border-color:color-mix(in srgb,var(--ps-accent) 35%,transparent);color:var(--ps-accent);background:color-mix(in srgb,var(--ps-accent) 12%,transparent)}.vpc-list{padding:8px;display:grid;gap:5px;max-height:calc(100vh - 282px);overflow-y:auto}.vpc-wf{width:100%;display:grid;grid-template-columns:27px minmax(0,1fr);align-items:center;gap:8px;padding:9px;border:1px solid transparent;border-radius:11px;background:transparent;color:var(--text);text-align:left;cursor:pointer}.vpc-wf:hover{background:color-mix(in srgb,var(--ps-card) 4%,transparent)}.vpc-wf.on{border-color:color-mix(in srgb,var(--ps-accent) 30%,transparent);background:linear-gradient(90deg,color-mix(in srgb,var(--ps-accent) 13%,transparent),color-mix(in srgb,var(--ps-accent) 3%,transparent))}.vpc-num{width:27px;height:27px;border-radius:9px;display:grid;place-items:center;background:var(--ps-soft);color:var(--mint);font-size:10px;font-weight:800}.vpc-wflabel{font-weight:670;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.vpc-kind{color:var(--muted);font-size:9px;text-transform:capitalize}.vpc-wfid{display:block;margin-top:2px;color:var(--ps-muted);font:8px ui-monospace,SFMono-Regular,Menlo,monospace;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.vpc-railfoot{margin-top:auto;padding:12px;border-top:1px solid color-mix(in srgb,var(--ps-muted) 14%,transparent);color:var(--ps-muted);font-size:10px}
.vpc-main{min-width:0;display:grid;grid-template-rows:minmax(390px,430px) auto;gap:12px}.vpc-graphwrap{overflow:auto;height:345px;min-height:345px;max-height:345px;padding:4px}.vpc-graph{width:100%;height:360px;min-width:560px;display:block}.vpc-edge{stroke:var(--ps-border);stroke-width:1.5;fill:none}.vpc-node{cursor:pointer}.vpc-node rect.box{fill:var(--ps-soft);stroke:var(--ps-border)}.vpc-node:hover rect.box{stroke:var(--ps-muted)}.vpc-node.on rect.box{stroke:var(--mint);stroke-width:1.7;filter:drop-shadow(0 7px 12px color-mix(in srgb,var(--ps-accent) 14%,transparent))}.vpc-nlabel{fill:var(--ps-text);font-size:12px;font-weight:700}.vpc-nmeta{fill:var(--ps-muted);font-size:9px}.vpc-nstate{fill:var(--ps-muted);font-size:8.5px}.vpc-legend{padding:0 14px 11px;color:var(--ps-muted);font-size:9px;display:flex;gap:12px;flex-wrap:wrap}.vpc-legend span{display:inline-flex;align-items:center;gap:5px}
.vpc-tabs{display:flex;gap:3px;padding:7px 9px 0;border-bottom:1px solid color-mix(in srgb,var(--ps-muted) 14%,transparent)}.vpc-tab{padding:8px 11px;border:0;border-bottom:2px solid transparent;background:transparent;color:var(--muted);font-size:10px;font-weight:670;cursor:pointer}.vpc-tab.on{color:var(--text);border-bottom-color:var(--mint)}.vpc-body{padding:12px;max-height:340px;overflow:auto}
.vpc-inspectbody{padding:13px;max-height:calc(100vh - 144px);overflow:auto}.vpc-node-title{font-size:16px;font-weight:740}.vpc-node-id{margin-top:3px;color:var(--mint);font:600 10px ui-monospace,SFMono-Regular,Menlo,monospace}.vpc-authority{margin-top:12px;padding:9px 10px;border:1px solid color-mix(in srgb,var(--ps-muted) 16%,transparent);border-radius:10px;background:var(--ps-card)}.vpc-authority small{display:block;color:var(--muted);font-size:9px;text-transform:uppercase;letter-spacing:.08em}.vpc-authority strong{display:block;margin-top:2px}.vpc-field{margin-top:11px}.vpc-label{display:flex;justify-content:space-between;gap:8px;margin-bottom:5px;color:var(--ps-muted);font-size:10px}.vpc-input,.vpc-select,.vpc-textarea{width:100%;padding:8px 9px;border:1px solid var(--ps-border);border-radius:9px;color:var(--text);background:var(--ps-card)}.vpc-textarea{min-height:96px;resize:vertical}.vpc-input:disabled,.vpc-select:disabled,.vpc-textarea:disabled{opacity:.62}.vpc-param{display:grid;grid-template-columns:minmax(90px,.8fr) minmax(110px,1.2fr);gap:7px;align-items:center;margin-top:7px}.vpc-pkey{color:var(--ps-muted);font:500 9px ui-monospace,SFMono-Regular,Menlo,monospace;overflow-wrap:anywhere}.vpc-inputs{display:flex;gap:5px;flex-wrap:wrap}.vpc-inputchip{max-width:100%;padding:3px 6px;border:1px solid color-mix(in srgb,var(--ps-muted) 14%,transparent);border-radius:6px;color:var(--ps-muted);background:var(--ps-card);font-size:9px;overflow:hidden;text-overflow:ellipsis}
.vpc-actions{position:sticky;bottom:-13px;z-index:3;display:grid;grid-template-columns:1fr 1fr;gap:7px;margin:13px -13px -13px;padding:10px 13px 13px;border-top:1px solid color-mix(in srgb,var(--ps-muted) 16%,transparent);background:color-mix(in srgb,var(--ps-card) 97%,transparent);backdrop-filter:blur(12px)}.vpc-btn{min-height:34px;padding:7px 10px;border:1px solid var(--ps-border);border-radius:9px;color:var(--ps-text);background:var(--ps-soft);font-size:10px;font-weight:680;cursor:pointer}.vpc-btn:hover:not(:disabled){background:var(--ps-soft);border-color:var(--ps-muted)}.vpc-btn.primary{border-color:transparent;color:var(--ps-on-accent);background:linear-gradient(145deg,var(--ps-accent),var(--ps-accent))}.vpc-btn:disabled{opacity:.42;cursor:not-allowed}.vpc-btn.wide{width:100%;margin-top:9px}.vpc-btn.small{min-height:28px;padding:4px 8px}.vpc-callout{margin-top:9px;padding:8px 9px;border:1px solid color-mix(in srgb,var(--ps-muted) 17%,transparent);border-radius:9px;color:var(--muted);background:var(--ps-card);font-size:9.5px;overflow-wrap:anywhere}.vpc-callout.ok{border-color:color-mix(in srgb,var(--ps-accent) 26%,transparent);color:var(--ps-accent)}.vpc-callout.warn{border-color:color-mix(in srgb,var(--ps-warning) 28%,transparent);color:var(--ps-warning)}.vpc-callout.bad{border-color:color-mix(in srgb,var(--ps-danger) 30%,transparent);color:var(--ps-danger)}.vpc-json{margin:6px 0 0;max-height:145px;overflow:auto;color:var(--ps-muted);white-space:pre-wrap;word-break:break-word;font:9px/1.45 ui-monospace,SFMono-Regular,Menlo,monospace}
.vpc-runfilter{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;padding:0 1px}.vpc-runs{display:grid;gap:7px}.vpc-run{width:100%;padding:9px 10px;border:1px solid color-mix(in srgb,var(--ps-muted) 16%,transparent);border-radius:10px;color:inherit;background:var(--ps-card);text-align:left;cursor:pointer}.vpc-run:hover,.vpc-run.on{border-color:var(--ps-border);background:var(--ps-soft)}.vpc-runtop{display:flex;justify-content:space-between;gap:8px}.vpc-runid{font:600 10px ui-monospace,SFMono-Regular,Menlo,monospace;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.vpc-status{padding:2px 6px;border-radius:999px;background:var(--ps-soft);color:var(--ps-muted);font-size:8.5px;text-transform:uppercase}.vpc-status.complete,.vpc-status.completed,.vpc-status.candidate_complete{color:var(--ps-accent);background:color-mix(in srgb,var(--ps-accent) 14%,transparent)}.vpc-status.failed,.vpc-status.error{color:var(--ps-danger);background:color-mix(in srgb,var(--ps-danger) 14%,transparent)}.vpc-status.running,.vpc-status.submitted,.vpc-status.pending{color:var(--ps-warning);background:color-mix(in srgb,var(--ps-warning) 14%,transparent)}.vpc-runmeta{display:flex;justify-content:space-between;gap:8px;margin-top:5px;color:var(--muted);font-size:9px}.vpc-nodepills{display:flex;gap:4px;flex-wrap:wrap;margin-top:8px}.vpc-nodepill{padding:3px 5px;border-radius:5px;background:var(--ps-soft);color:var(--ps-muted);font:8.5px ui-monospace,SFMono-Regular,Menlo,monospace}.vpc-nodepill.complete{color:var(--ps-accent)}.vpc-nodepill.failed{color:var(--ps-danger)}
.vpc-outputs{display:grid;grid-template-columns:repeat(auto-fit,minmax(205px,1fr));gap:8px}.vpc-output{min-width:0;padding:9px;border:1px solid color-mix(in srgb,var(--ps-muted) 16%,transparent);border-radius:10px;background:var(--ps-card)}.vpc-output strong{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.vpc-demo{margin:0 0 8px;padding:6px 8px;border:1px solid color-mix(in srgb,var(--ps-warning) 48%,transparent);border-radius:7px;color:var(--ps-warning);background:color-mix(in srgb,var(--ps-warning) 22%,transparent);font-size:9px;font-weight:850;letter-spacing:.08em;text-align:center}.vpc-showcase{margin-top:3px;color:var(--ps-warning);font-size:10px;font-weight:750}.vpc-ometa{margin:3px 0 7px;color:var(--muted);font-size:8.5px;overflow-wrap:anywhere}.vpc-media{width:100%;max-height:260px;margin-top:8px;border-radius:8px;background:var(--ps-bg);object-fit:contain}
.vpc-wait{max-width:620px;margin:10vh auto;padding:26px;border:1px solid color-mix(in srgb,var(--ps-muted) 16%,transparent);border-radius:16px;background:var(--ps-card);text-align:center;color:var(--muted)}.vpc-wait strong{display:block;color:var(--text);font-size:16px}.vpc-wait p{max-width:480px;margin:8px auto 14px}.vpc-wait .vpc-btn{min-width:130px}
.vpc-ai{display:grid;grid-template-columns:minmax(250px,.9fr) minmax(270px,1.1fr);gap:11px}.vpc-ai h3{margin:0;font-size:13px}.vpc-ai p{margin:4px 0 8px;color:var(--muted);font-size:10px}.vpc-empty{min-height:110px;padding:20px;display:grid;place-items:center;text-align:center;color:var(--muted)}.vpc-empty strong{display:block;color:var(--ps-text)}.vpc-error{margin:12px;padding:10px 12px;border:1px solid color-mix(in srgb,var(--ps-danger) 32%,transparent);border-radius:10px;color:var(--ps-danger);background:color-mix(in srgb,var(--ps-danger) 25%,transparent)}.vpc-loading{padding:36px;text-align:center;color:var(--muted)}
@media(max-width:1160px){.vpc-layout{grid-template-columns:210px minmax(450px,1fr)}.vpc-inspector{grid-column:1/-1}.vpc-inspectbody{max-height:none;display:grid;grid-template-columns:1fr 1fr;gap:16px}}@media(max-width:740px){.vpc-top{align-items:flex-start;padding:13px}.vpc-topmeta{max-width:48%}.vpc-layout{grid-template-columns:1fr;padding:8px}.vpc-rail{min-height:0}.vpc-list{display:flex;max-height:none;overflow:auto}.vpc-graphwrap{max-height:none}.vpc-graph{height:auto}.vpc-body{max-height:none}.vpc-wf{min-width:185px}.vpc-inspector{grid-column:auto}.vpc-inspectbody{display:block}.vpc-ai{grid-template-columns:1fr}}
`;

const arr = (value) => Array.isArray(value) ? value : [];
const obj = (value) => value && typeof value === "object" && !Array.isArray(value) ? value : {};
const requestOf = (node) => obj(node && node.request);
const promptOf = (node) => typeof requestOf(node).prompt === "string" ? requestOf(node).prompt : "";
const paramsOf = (node) => ({ ...obj(requestOf(node).parameters) });
const signatureFor = (edits, workflowId) => JSON.stringify({ workflow_id: String(workflowId || ""), edits });
const voiceOf = (node) => typeof requestOf(node).voice_profile_id === "string" ? requestOf(node).voice_profile_id : "";
const CLOUD_APPROVAL_PROVIDERS = ["openrouter_image", "openrouter_video"];
const CLOUD_APPROVAL_PATHS = {
  openrouter_image: /^workspace\/private\/image-approvals\/(?:[A-Za-z0-9][A-Za-z0-9._-]*\/)*[A-Za-z0-9][A-Za-z0-9._-]*\.json$/,
  openrouter_video: /^workspace\/private\/video-approvals\/(?:[A-Za-z0-9][A-Za-z0-9._-]*\/)*[A-Za-z0-9][A-Za-z0-9._-]*\.json$/,
};
export function cloudProviders(execution) {
  const entry = obj(execution);
  if (entry.cloud_authority_required !== true) return [];
  const providers = arr(entry.cloud_providers).map((provider) => String(provider)).sort();
  if (!providers.length || new Set(providers).size !== providers.length || providers.some((provider) => !CLOUD_APPROVAL_PROVIDERS.includes(provider))) return null;
  return providers;
}
export function cloudApprovalMap(references, providers) {
  if (!Array.isArray(providers)) throw new Error("Cloud authority metadata is incomplete.");
  const map = {};
  providers.forEach((provider) => {
    const reference = obj(obj(references)[provider]), path = reference.path, sha256 = reference.sha256;
    if (typeof path !== "string" || !CLOUD_APPROVAL_PATHS[provider].test(path) || typeof sha256 !== "string" || !/^[0-9a-f]{64}$/.test(sha256)) {
      throw new Error("Enter a canonical approval path and SHA-256 for " + provider + ".");
    }
    map[provider] = { path, sha256 };
  });
  return map;
}
function cloudApprovalSignature(approvals) {
  return JSON.stringify(approvals);
}
function cloudCheckMatches(check, draft, references, providers) {
  if (!check || !draft || !Array.isArray(providers)) return false;
  let approvals;
  try { approvals = cloudApprovalMap(references, providers); } catch { return false; }
  return check.error === undefined
    && check.draftId === String(draft.id)
    && check.workflowSha256 === String(draft.workflowSha256)
    && check.approvalSignature === cloudApprovalSignature(approvals)
    && arr(check.authorities).length === providers.length
    && providers.every((provider) => {
      const authority = arr(check.authorities).find((item) => String(obj(item).provider) === provider);
      return authority && String(obj(authority).approval_sha256) === approvals[provider].sha256;
    });
}
function cloudCheckResponse(result, draft, approvals, providers) {
  const execution = obj(result && result.execution), authorities = arr(result && result.authorities);
  if (!result || String(result.draft_id || "") !== String(draft.id)
      || String(result.draft_workflow_sha256 || "") !== String(draft.workflowSha256)
      || execution.enabled !== true || (execution.reason !== null && typeof execution.reason !== "string")
      || execution.cloud_authority_required !== true || execution.local_constraints_passed !== true
      || JSON.stringify(cloudProviders(execution)) !== JSON.stringify(providers)
      || authorities.length !== providers.length
      || !providers.every((provider) => {
        const authority = authorities.find((item) => String(obj(item).provider) === provider);
        return authority && String(obj(authority).approval_sha256) === approvals[provider].sha256;
      })) {
    throw new Error("Cloud authority check did not bind the saved draft and supplied approval references.");
  }
  return { draftId: String(draft.id), workflowSha256: String(draft.workflowSha256), approvalSignature: cloudApprovalSignature(approvals), authorities };
}
function cloudStartPayload(draft, check, references) {
  const providers = cloudProviders(obj(draft && draft.execution));
  const execution = obj(draft && draft.execution);
  if (!draft || providers === null) throw new Error("Cloud authority metadata is incomplete.");
  if (!providers.length) return { draft_id: String(draft.id) };
  if (execution.local_constraints_passed !== true) throw new Error("The saved draft has not passed its local execution constraints.");
  const approvals = cloudApprovalMap(references, providers);
  if (!cloudCheckMatches(check, draft, approvals, providers)) throw new Error("Check matching existing cloud approvals before launch.");
  return { draft_id: String(draft.id), approvals };
}

function elapsed(value) {
  if (value === null || value === undefined) return "unavailable";
  const seconds = Math.max(0, Math.floor(Number(value) || 0));
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const rest = seconds % 60;
  return hours ? hours + "h " + String(minutes).padStart(2, "0") + "m" : String(minutes).padStart(2, "0") + ":" + String(rest).padStart(2, "0");
}
function workflowStepSummary(run) {
  const total = Math.max(0, Number(run.total_nodes) || 0);
  const complete = Math.max(0, Number(run.completed_nodes) || 0);
  if (!total) return "Awaiting reported workflow steps";
  if (String(run.status || "").toLowerCase() === "candidate_complete" && complete === total) {
    return "Workflow complete · " + complete + " completed workflow steps";
  }
  return complete + " of " + total + " completed workflow steps";
}
export function redactFailureDetail(value) {
  return String(value).replace(/\bbearer\s+\S+/gi, "Bearer [redacted]")
    .replace(/\b(authorization|api[_-]?key|token|secret|password)\s*[:=]\s*\S+/gi, "$1=[redacted]")
    .replace(/\bsk-[A-Za-z0-9_-]+\b/g, "[redacted]");
}
function recoveryStatusDetail(node) {
  if (String(node && node.status || "").toLowerCase() !== "failed") return "";
  const recovery = obj(node && node.recovery);
  const reason = typeof recovery.reason === "string" ? redactFailureDetail(recovery.reason).trim().slice(0, 500) : "";
  if (reason) return reason;
  return "A failure receipt is recorded. The actual failure diagnostic is unavailable in this snapshot.";
}
function tone(status) {
  const value = String(status || "").toLowerCase();
  if (["complete", "completed", "candidate_complete", "passed"].includes(value)) return "ok";
  if (["failed", "error", "blocked"].includes(value)) return "bad";
  if (["running", "submitted", "pending", "queued"].includes(value)) return "warn";
  return "";
}
function Empty({ title, copy }) {
  return h("div", { className: "vpc-empty" }, h("div", null, h("strong", null, title), copy || null));
}
function Badge({ status }) {
  const value = String(status || "unknown");
  const label = value.toLowerCase() === "candidate_complete" ? "Execution complete" : value;
  return h("span", { className: "vpc-status " + value.toLowerCase() }, label);
}
function JSONView({ value }) {
  if (value === undefined || value === null) return null;
  let text;
  try { text = JSON.stringify(value, null, 2); } catch { text = String(value); }
  return h("pre", { className: "vpc-json" }, text);
}
function Notice({ review }) {
  if (!review) return null;
  const kind = review.error ? "bad" : review.valid ? "ok" : "warn";
  return h("div", { className: "vpc-callout " + kind },
    h("strong", null, review.error ? "Request failed" : review.valid ? "Validation passed" : "Review required"),
    review.error ? h("div", null, review.error) : null,
    review.changes !== undefined ? h(JSONView, { value: review.changes }) : null,
    arr(review.warnings).length ? h(JSONView, { value: review.warnings }) : null);
}

function edgesFor(workflow) {
  const nodes = arr(workflow && workflow.nodes);
  const ids = new Set(nodes.map((node) => String(node.id)));
  const edges = [];
  const seen = new Set();
  function add(from, to) {
    const source = String(from || "");
    const target = String(to || "");
    const key = source + "\u0000" + target;
    if (!source || !target || source === target || !ids.has(source) || !ids.has(target) || seen.has(key)) return;
    seen.add(key); edges.push({ source, target });
  }
  const spec = obj(workflow && workflow.workflow);
  [...arr(spec.edges), ...arr(spec.links), ...arr(spec.connections)].forEach((edge) => {
    if (Array.isArray(edge)) add(edge[0], edge[1]);
    else {
      const row = obj(edge);
      add(row.source ?? row.from ?? row.from_node, row.target ?? row.to ?? row.to_node);
    }
  });
  nodes.forEach((node) => {
    [...arr(node.depends_on), ...arr(requestOf(node).depends_on)].forEach((source) => add(source, node.id));
    Object.values(obj(node.inputs)).forEach((binding) => {
      const row = obj(binding);
      if (row.node) add(row.node, node.id);
    });
  });
  return edges;
}
function layoutFor(workflow) {
  const nodes = arr(workflow && workflow.nodes);
  const edges = edgesFor(workflow);
  const level = new Map(nodes.map((node) => [String(node.id), 0]));
  if (edges.length) {
    for (let pass = 0; pass < nodes.length; pass += 1) {
      let changed = false;
      edges.forEach((edge) => {
        const next = Math.min(nodes.length - 1, (level.get(edge.source) || 0) + 1);
        if (next > (level.get(edge.target) || 0)) { level.set(edge.target, next); changed = true; }
      });
      if (!changed) break;
    }
  } else nodes.forEach((node, index) => level.set(String(node.id), Math.floor(index / 4)));
  const groups = new Map();
  nodes.forEach((node) => {
    const key = level.get(String(node.id)) || 0;
    groups.set(key, [...(groups.get(key) || []), node]);
  });
  const positions = new Map();
  groups.forEach((group, column) => group.forEach((node, row) => positions.set(String(node.id), { x: 30 + column * 220, y: 38 + row * 101 })));
  return {
    edges, positions,
    width: Math.max(550, 40 + (Math.max(0, ...groups.keys()) + 1) * 220),
    height: Math.max(330, 52 + Math.max(1, ...[...groups.values()].map((group) => group.length)) * 101),
  };
}
function Graph({ workflow, selected, onSelect, run }) {
  const layout = useMemo(() => layoutFor(workflow), [workflow]);
  const nodes = arr(workflow && workflow.nodes);
  const states = useMemo(() => new Map(arr(run && run.nodes).map((row) => [String(row.id), String(row.status || "")])), [run]);
  if (!nodes.length) return h(Empty, { title: "No graph nodes", copy: "The snapshot reported no nodes for this workflow." });
  const width = 178, height = 66;
  return h(React.Fragment, null,
    h("div", { className: "vpc-graphwrap" },
      h("svg", { className: "vpc-graph", style: { height: layout.height, minWidth: layout.width }, preserveAspectRatio: "xMinYMin meet", viewBox: "0 0 " + layout.width + " " + layout.height, role: "img", "aria-label": "Workflow dependency graph" },
        h("defs", null, h("marker", { id: "vpc-arrow", markerWidth: 7, markerHeight: 7, refX: 5, refY: 3.5, orient: "auto" }, h("path", { d: "M0,0 L7,3.5 L0,7 Z", fill: "#46536a" }))),
        ...layout.edges.map((edge) => {
          const a = layout.positions.get(edge.source), b = layout.positions.get(edge.target);
          if (!a || !b) return null;
          const x1 = a.x + width, y1 = a.y + height / 2, x2 = b.x, y2 = b.y + height / 2;
          return h("path", { key: edge.source + "-" + edge.target, className: "vpc-edge", d: "M" + x1 + "," + y1 + " C" + (x1 + 25) + "," + y1 + " " + (x2 - 25) + "," + y2 + " " + x2 + "," + y2, markerEnd: "url(#vpc-arrow)" });
        }),
        ...nodes.map((node) => {
          const id = String(node.id), at = layout.positions.get(id), status = states.get(id) || "";
          const color = tone(status) === "bad" ? "#ed7f89" : tone(status) === "ok" ? "#65e3c6" : tone(status) === "warn" ? "#efb765" : "#9d8df1";
          return h("g", { key: id, className: "vpc-node " + (selected === id ? "on" : ""), transform: "translate(" + at.x + "," + at.y + ")", tabIndex: 0, role: "button", onClick: () => onSelect(id), onKeyDown: (event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); onSelect(id); } } },
            h("title", null, id + " · " + String(node.provider || "provider not reported")),
            h("rect", { className: "box", width, height, rx: 11 }),
            h("rect", { width: 4, height, rx: 2, fill: color }),
            h("text", { className: "vpc-nlabel", x: 13, y: 22 }, id),
            h("text", { className: "vpc-nmeta", x: 13, y: 39 }, String(node.provider || "provider not reported").slice(0, 28)),
            h("text", { className: "vpc-nstate", x: 13, y: 54 }, (status || requestOf(node).capability || "node").slice(0, 31)),
            status ? h("circle", { cx: width - 15, cy: 17, r: 4, fill: color }) : null);
        }))),
    h("div", { className: "vpc-legend" },
      h("span", null, h("i", { className: "vpc-dot ok" }), "complete"),
      h("span", null, h("i", { className: "vpc-dot warn" }), "active"),
      h("span", null, h("i", { className: "vpc-dot bad" }), "failed"),
      h("span", null, "Edges come from declared node inputs."),
      h("span", null, run ? "Run status · " + String(run.id) : "No matching run status overlay")));
}
function humanWorkflowLabel(workflow) {
  const label = String(workflow.label || "").trim();
  if (label && label !== String(workflow.id || "")) return label;
  return String(workflow.id || "workflow").replace(/^(recipe|brief):/, "").replace(/-v\d+$/, "").replace(/[._-]+/g, " ").replace(/\b[a-z]/g, (letter) => letter.toUpperCase());
}
function Rail({ workflows, selected, onSelect }) {
  const [query, setQuery] = useState("");
  const [kind, setKind] = useState("all");
  const normalizedQuery = query.trim().toLowerCase();
  const visible = workflows.filter((workflow) =>
    (kind === "all" || String(workflow.kind || "") === kind)
    && (!normalizedQuery || (humanWorkflowLabel(workflow) + " " + workflow.id).toLowerCase().includes(normalizedQuery)));
  const kinds = [["all", "All"], ["recipe", "Create"], ["brief", "Story briefs"]];
  const workflowButtons = visible.map((workflow, index) => h("button", {
    type: "button",
    key: String(workflow.id),
    className: "vpc-wf " + (selected === String(workflow.id) ? "on" : ""),
    onClick: () => onSelect(String(workflow.id)),
  },
  h("span", { className: "vpc-num" }, String(index + 1).padStart(2, "0")),
  h("span", null,
    h("div", { className: "vpc-wflabel" }, humanWorkflowLabel(workflow)),
    h("div", { className: "vpc-kind" }, workflow.kind === "brief" ? "Story brief" : "Creative recipe"),
    h("small", { className: "vpc-wfid" }, String(workflow.id)))));
  return h("aside", { className: "vpc-panel vpc-rail" },
    h("div", { className: "vpc-head" },
      h("span", { className: "vpc-kicker" }, "Choose a workflow"),
      h("span", { className: "vpc-note" }, visible.length + " / " + workflows.length)),
    h("div", { className: "vpc-filter" },
      h("input", { type: "search", value: query, placeholder: "Search workflows…", "aria-label": "Search workflows", onChange: (event) => setQuery(event.target.value) }),
      h("div", { className: "vpc-filterrow", role: "group", "aria-label": "Filter workflow type" },
        ...kinds.map(([id, label]) => h("button", {
          key: id, type: "button", className: "vpc-filterbtn" + (kind === id ? " on" : ""),
          "aria-pressed": kind === id, onClick: () => setKind(id),
        }, label)))),
    visible.length ? h("div", { className: "vpc-list" }, ...workflowButtons)
      : h(Empty, {
        title: workflows.length ? "No matching workflows" : "No workflows",
        copy: workflows.length ? "Try a shorter search or another workflow type." : "The backend snapshot returned no workflows.",
      }),
    h("div", { className: "vpc-railfoot" }, "Declared workflow routes; runtime qualification varies."));
}
function modelOptions(node) {
  return arr(obj(node && node.studio_control).model_options)
    .filter((row) => row && typeof row.id === "string" && row.selectable === true)
    .map((row) => ({ id: row.id, label: String(row.label || row.id) }));
}
function patchHostedVideoModel(onPatch, edit, model) {
  onPatch({ parameters: { ...obj(edit && edit.parameters), model } });
}
function voiceChoices(node) {
  return arr(obj(node && node.studio_control).voice_options).filter((row) =>
    row && typeof row.id === "string" && typeof row.selectable === "boolean").map((row) => ({
      ...row, label: String(row.label || row.id), reason: String(row.reason || "Runtime qualification is not reported.")
    }));
}
function inputLabels(node) {
  const inputs = node && node.inputs;
  if (Array.isArray(inputs)) return inputs.map((value) => typeof value === "string" ? value : JSON.stringify(value));
  return Object.entries(obj(inputs)).map(([key, value]) => key + ": " + (typeof value === "string" ? value : JSON.stringify(value)));
}
function FirstFrameEditor({ value, onChange, role = "first" }) {
  const copy = role === "last"
    ? { label: "Last frame · optional end image for first-last frame models", file: "Choose last-frame image", url: "vpc-last-frame-url", remove: "Remove last frame · keep the first frame only" }
    : { label: "First frame · optional continuity reference", file: "Choose first-frame image", url: "vpc-reference-url", remove: "Remove reference · use text prompt only" };
  const reference = obj(value);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const serial = useRef(0);
  const fileInput = useRef(null);
  useEffect(() => () => { serial.current += 1; }, []);
  async function choose(event) {
    const file = event.target.files && event.target.files[0];
    if (!file) return;
    const ticket = ++serial.current;
    const url = String(reference.url || "");
    setError(""); setPending(true);
    onChange({ url, sha256: "", bytes: 0 });
    try {
      if (!["image/png", "image/jpeg"].includes(file.type) || file.size < 1 || file.size > 8388608) throw new Error("Choose a PNG or JPEG up to 8 MiB.");
      const bytes = await file.arrayBuffer();
      const digest = await crypto.subtle.digest("SHA-256", bytes);
      if (ticket !== serial.current) return;
      const sha256 = Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, "0")).join("");
      onChange({ url, sha256, bytes: file.size });
    } catch (reason) {
      if (ticket === serial.current) setError(reason instanceof Error ? reason.message : String(reason));
    } finally { if (ticket === serial.current) setPending(false); }
  }
  return h("div", { className: "vpc-field" },
    h("div", { className: "vpc-label" }, copy.label),
    h("input", { className: "vpc-input", type: "file", ref: fileInput, accept: "image/png,image/jpeg", "aria-label": copy.file, onChange: choose }),
    h("div", { className: "vpc-note" }, "Choose the exact PNG or JPEG used at the hosted URL. File selection stays in this browser; it does not upload the image."),
    h("label", { className: "vpc-label", htmlFor: copy.url }, "Hosted image URL"),
    h("input", { id: copy.url, className: "vpc-input", type: "url", value: String(reference.url || ""), maxLength: 2048, disabled: pending,
      placeholder: "https://…/frame.png", onChange: (event) => onChange({ ...reference, url: event.target.value, sha256: reference.sha256 || "", bytes: reference.bytes || 0 }) }),
    pending ? h("div", { className: "vpc-note" }, "Checking selected file…") : reference.sha256 ? h("div", { className: "vpc-note" }, "File fingerprint ready · " + reference.bytes + " bytes. Validate and save to bind it to the request.") : null,
    value ? h("button", { type: "button", className: "vpc-btn", onClick: () => { serial.current += 1; if (fileInput.current) fileInput.current.value = ""; setPending(false); setError(""); onChange(null); } }, copy.remove) : null,
    error ? h("div", { className: "vpc-callout warn" }, error) : null,
    h("div", { className: "vpc-note" }, "The URL must serve these same bytes without a login. Generation verifies the download; saving and pricing do not fetch it."));
}

function LocalVideoPicker({ parameters, onPatch, disabled }) {
  const api = useAppApi();
  const [library, setLibrary] = useState(null), [pending, setPending] = useState(false), [error, setError] = useState("");
  const serial = useRef(0);
  useEffect(() => () => { serial.current += 1; }, []);
  async function loadLocalVideos() {
    const ticket = ++serial.current; setPending(true); setError("");
    try {
      const result = await api.get(API + "/local-videos");
      if (ticket === serial.current) setLibrary(result);
    } catch (reason) { if (ticket === serial.current) setError(String(reason.message || reason)); }
    finally { if (ticket === serial.current) setPending(false); }
  }
  async function chooseLocalVideo(path) {
    if (!path) return;
    const ticket = ++serial.current; setPending(true); setError("");
    try {
      const result = await api.post(API + "/local-video", { source_path: path });
      if (ticket !== serial.current) return;
      const binding = result && result.parameters;
      if (!binding || binding.source_path !== path || binding.media_type !== "video" || !/^[a-f0-9]{64}$/.test(binding.sha256) || !Number.isSafeInteger(binding.bytes) || binding.bytes <= 0) throw new Error("File check omitted an exact video binding.");
      onPatch({ parameters: { source_path: binding.source_path, sha256: binding.sha256, bytes: binding.bytes, media_type: "video" } });
    } catch (reason) { if (ticket === serial.current) setError(String(reason.message || reason)); }
    finally { if (ticket === serial.current) setPending(false); }
  }
  const rows = arr(library && library.items);
  return h("div", { className: "vpc-field" },
    h("div", { className: "vpc-label" }, "Local video"),
    h("button", { type: "button", className: "vpc-btn wide", disabled: disabled || pending, onClick: loadLocalVideos }, pending ? "Checking local files…" : "Browse project videos"),
    library ? h("select", { className: "vpc-select", "aria-label": "Choose project video", disabled: disabled || pending, value: String(parameters.source_path || ""), onChange: event => chooseLocalVideo(event.target.value) },
      h("option", { value: "" }, "Choose a local video"),
      parameters.source_path && !rows.some(row => row.source_path === parameters.source_path) ? h("option", { value: parameters.source_path }, parameters.source_path) : null,
      ...rows.map(row => h("option", { key: row.source_path, value: row.source_path }, row.source_path.replace(/^workspace\/assets\//, "")))) : null,
    h("div", { className: "vpc-note" }, parameters.source_path ? "Selected: " + parameters.source_path : "No local video selected."),
    library && !rows.length ? h("div", { className: "vpc-note" }, "No local videos found under workspace/assets.") : null,
    library && library.truncated ? h("div", { className: "vpc-callout warn" }, "File list reached its scan limit; additional files may not be shown.") : null,
    error ? h("div", { className: "vpc-callout warn" }, error) : null,
    h("div", { className: "vpc-note" }, "Selection checks the file fingerprint. Validate and save the draft to replace this shot; video decoding is checked during the run."));
}


const MODEL_JOB_LABELS = Object.freeze({
  t2i: "text to image", edit: "image edit", i2v: "image to video", flf: "first-last frame to video",
  t2v: "text to video", tts: "speech", music: "music", llm: "text model", upscale: "upscale",
  interpolate: "frame interpolation", matte: "matte", depth: "depth", animate: "character animation",
  preprocess: "animation preprocessing", parallax: "parallax camera move", crop: "crop",
});
let modelOptionsCache = null;
function hostedVideoJob(request, parameters) {
  if (request.capability !== "image_to_video") return "t2v";
  return parameters.last_frame ? "flf" : "i2v";
}
function hostedCloudParameters(parameters) {
  return typeof parameters.resolution === "string" && typeof parameters.aspect_ratio === "string"
    ? { resolution: parameters.resolution, aspect_ratio: parameters.aspect_ratio } : null;
}
function patchHostedVideoChoice(onPatch, edit, model, cloudParameters) {
  const cloud = obj(cloudParameters);
  const size = typeof cloud.resolution === "string" && typeof cloud.aspect_ratio === "string"
    ? { resolution: cloud.resolution, aspect_ratio: cloud.aspect_ratio } : {};
  onPatch({ parameters: { ...obj(edit && edit.parameters), model, ...size } });
}
function modelChoices(options, kind, location) {
  return arr(obj(obj(options).kinds)[kind]).filter((row) => row && typeof row.model_id === "string"
    && typeof row.runnable === "boolean" && (!location || row.location === location));
}
function modelChoiceLabel(row) {
  const parts = [String(row.label || row.model_id), String(row.role || ""), String(row.licence_badge || ""), String(row.installed_badge || "")];
  if (!row.runnable) parts.push(String(row.reason || "not runnable"));
  return parts.filter(Boolean).join(" · ");
}
let opticalShadersCache = null;
function useOpticalShaders() {
  const api = useAppApi();
  const [shaders, setShaders] = useState(opticalShadersCache), [error, setError] = useState("");
  useEffect(() => {
    if (shaders) return undefined;
    let live = true;
    api.get(API + "/optical-shaders").then((value) => {
      if (!live) return;
      opticalShadersCache = value;
      setShaders(value);
    }).catch((reason) => { if (live) setError(String((reason && reason.message) || reason)); });
    return () => { live = false; };
  }, [api, shaders]);
  return { shaders, error };
}

function OpticalShaderPicker({ current = "none", onSelect }) {
  const { shaders, error } = useOpticalShaders();
  const presets = (shaders && shaders.presets) || {};
  return h("div", { className: "optical-shader-rack", style: { margin: "8px 0", padding: "10px", background: "var(--surface-sunken, #eeede7)", borderRadius: "8px" } },
    h("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px" } },
      h("strong", { style: { fontSize: "12px", textTransform: "uppercase", letterSpacing: "0.05em", color: "#506344" } }, "Tactile Physical Optics & Cadence"),
      h("span", { style: { fontSize: "11px", color: "#656b63" } }, Object.keys(presets).length + " styles available")
    ),
    h("div", { style: { display: "flex", flexWrap: "wrap", gap: "6px" } },
      h("button", {
        type: "button",
        className: "pill-badge",
        style: { padding: "4px 10px", borderRadius: "99px", border: "1px solid " + (current === "none" ? "#506344" : "#dadcd3"), background: current === "none" ? "#506344" : "#f7f6f2", color: current === "none" ? "#ffffff" : "#242824", cursor: "pointer", fontSize: "12px" },
        onClick: () => onSelect && onSelect("none")
      }, "Standard Clean (Off)"),
      Object.entries(presets).map(([key, cfg]) => h("button", {
        key,
        type: "button",
        className: "pill-badge",
        style: { padding: "4px 10px", borderRadius: "99px", border: "1px solid " + (current === key ? "#506344" : "#dadcd3"), background: current === key ? "#506344" : "#f7f6f2", color: current === key ? "#ffffff" : "#242824", cursor: "pointer", fontSize: "12px" },
        onClick: () => onSelect && onSelect(key),
        title: `Subject: ${cfg.subject_fps}fps | Camera: ${cfg.camera_fps}fps | Weave: ${cfg.gate_weave_px}px | Flicker: ${Math.round(cfg.shutter_flicker*100)}% | Halation: ${Math.round(cfg.halation_strength*100)}%`
      }, cfg.name))
    )
  );
}

function useModelOptions() {
  const api = useAppApi();
  const [options, setOptions] = useState(modelOptionsCache), [error, setError] = useState("");
  useEffect(() => {
    if (options) return undefined;
    let live = true;
    api.get(API + "/model-options").then((value) => {
      if (!live) return;
      modelOptionsCache = value;
      setOptions(value);
    }).catch((reason) => { if (live) setError(String((reason && reason.message) || reason)); });
    return () => { live = false; };
  }, [api, options]);
  return { options, error };
}
export function ModelPicker({ kind, location, current, cloudParameters, onApply, preview, specId, overrides }) {
  const api = useAppApi();
  const { options, error: loadError } = useModelOptions();
  const [result, setResult] = useState(null), [error, setError] = useState(""), [pending, setPending] = useState(false);
  const serial = useRef(0);
  useEffect(() => () => { serial.current += 1; }, []);
  useEffect(() => { setResult(null); setError(""); }, [kind]);
  const rows = modelChoices(options, kind, location);
  const selected = rows.find((row) => row.model_id === current);
  async function pick(modelId) {
    const row = rows.find((item) => item.model_id === modelId);
    if (!row || !row.runnable) return;
    const ticket = ++serial.current;
    setPending(true); setError("");
    try {
      const body = { model_id: modelId, job: kind };
      if (current && current !== modelId) body.from_model = current;
      if (specId) body.spec_id = specId;
      if (overrides) body.overrides = overrides;
      if (cloudParameters) body.cloud_parameters = cloudParameters;
      const value = await api.post(API + "/model-settings", body);
      if (ticket !== serial.current) return;
      if (!value || value.model_id !== modelId || !Array.isArray(value.lines)) throw new Error("The model settings response was incomplete.");
      setResult(value);
      if (onApply) onApply(modelId, value);
    } catch (reason) {
      if (ticket === serial.current) setError(String((reason && reason.message) || reason));
    } finally { if (ticket === serial.current) setPending(false); }
  }
  const id = "vpc-model-" + (location || "any") + "-" + kind;
  return h("div", { className: "vpc-field" },
    h("label", { className: "vpc-label", htmlFor: id }, "Model · " + (MODEL_JOB_LABELS[kind] || kind) + (location ? " · " + location : "") + " · from the model registry"),
    options ? h("select", { id, className: "vpc-select", value: selected ? current : "", disabled: pending,
      onChange: (event) => { if (event.target.value) pick(event.target.value); } },
      h("option", { value: "" }, current && !selected ? "Current: " + current + " · not in the registry" : "Choose a model"),
      ...rows.map((row) => h("option", { key: row.model_id, value: row.model_id, disabled: !row.runnable }, modelChoiceLabel(row))))
      : h("div", { className: "vpc-note" }, loadError ? "Model list unavailable." : "Loading the model registry…"),
    selected && !selected.runnable ? h("div", { className: "vpc-callout warn" }, String(selected.label) + " · " + String(selected.reason) + " · it cannot be started.") : null,
    pending ? h("div", { className: "vpc-note" }, "Checking the settings this model needs…") : null,
    result && result.lines.length ? h("ul", { className: "vpc-note", "aria-label": "Settings changed by the model choice" },
      ...result.lines.map((line) => h("li", { key: line }, String(line))))
      : result ? h("div", { className: "vpc-note" }, "No settings needed to change for " + String(result.model_id) + ".") : null,
    preview ? h("div", { className: "vpc-note" }, preview) : null,
    loadError || error ? h("div", { className: "vpc-callout warn" }, error || loadError) : null);
}
const NODE_SETTING_KEYS = ["width", "height", "fps", "seed", "negative_prompt"];
function nodeSettings(node, edit) {
  const out = {};
  const scalar = (value) => typeof value === "number" || typeof value === "string";
  if (edit && edit.settings && typeof edit.settings === "object") {
    for (const key of [...NODE_SETTING_KEYS, "frames"]) if (scalar(edit.settings[key])) out[key] = edit.settings[key];
    return out;
  }
  const request = obj(obj(node).request);
  for (const key of NODE_SETTING_KEYS) if (scalar(request[key])) out[key] = request[key];
  const frames = obj(obj(request.parameters).overrides).num_frames;
  if (Number.isInteger(frames)) out.frames = frames;
  return out;
}
function localWorkflowFor(workflows, modelId, job, preferred) {
  for (const id of preferred) if (obj(workflows[id]).model === modelId && obj(workflows[id]).job === job) return id;
  return Object.keys(workflows).filter((id) => obj(workflows[id]).model === modelId && obj(workflows[id]).job === job).sort()[0] || null;
}
function CatalogModelPicker({ workflowId, node, edit, onPatch }) {
  const { options } = useModelOptions();
  const [error, setError] = useState("");
  const workflows = obj(obj(options).workflows);
  const entry = obj(workflows[workflowId]);
  if (typeof entry.job !== "string" || typeof entry.model !== "string") return null;
  const edited = edit && typeof edit.workflow_id === "string" && obj(workflows[edit.workflow_id]).job === entry.job ? edit.workflow_id : null;
  const spec = edited || workflowId;
  const current = String(obj(workflows[spec]).model);
  function apply(modelId, result) {
    const target = localWorkflowFor(workflows, modelId, entry.job, [spec, workflowId]);
    const settings = obj(result).settings;
    if (!target) { setError("No " + entry.job + " workflow spec exists for " + modelId + ", so this node cannot switch to it."); return; }
    if (!settings || typeof settings !== "object" || Array.isArray(settings)) { setError("The model settings response omitted the settings."); return; }
    setError("");
    if (onPatch) onPatch({ workflow_id: target, settings });
  }
  return h("div", null,
    h(ModelPicker, { key: workflowId, kind: entry.job, location: "local", current, specId: spec, overrides: nodeSettings(node, edit), onApply: apply }),
    edited ? h("div", { className: "vpc-note" }, "Workflow for this node: " + spec + " ("
      + (spec === workflowId ? "its own spec" : "the first " + entry.job + " workflow spec for " + current) + "). Validate and save to apply the switch.") : null,
    error ? h("div", { className: "vpc-callout warn" }, error) : null);
}
function HostedFrameEditors({ model, parameters, onPatch, keyBase }) {
  const { options } = useModelOptions();
  const params = obj(parameters);
  const flf = modelChoices(options, "flf", "cloud").some((row) => row.model_id === model && row.runnable);
  const hasLast = !!params.last_frame;
  const first = h(FirstFrameEditor, { key: keyBase, value: params.first_frame, onChange: (first_frame) =>
    onPatch({ parameters: first_frame === null && hasLast ? { first_frame: null, last_frame: null } : { first_frame } }) });
  if (!flf && !hasLast) return h(React.Fragment, null, first);
  if (!params.first_frame) return h(React.Fragment, null, first, h("div", { className: "vpc-note" }, "Add a first frame to set a last frame."));
  return h(React.Fragment, null, first,
    h(FirstFrameEditor, { key: keyBase + ":last", role: "last", value: params.last_frame, onChange: (last_frame) => onPatch({ parameters: { last_frame } }) }));
}

function Inspector({ workflow, node, edit, voices, count, canSave, draft, review, busy, execution, selectedRun, hostedQuote, cloudApprovals, cloudCheck, onQuote, onCloudApproval, onCloudCheck, onPatch, onValidate, onSave, onStart, onRetake }) {
  if (!workflow || !node) return h(Empty, { title: "Select a node", copy: "Choose a node to inspect its request." });
  const request = requestOf(node);
  const prompt = edit && Object.prototype.hasOwnProperty.call(edit, "prompt") ? edit.prompt : promptOf(node);
  const parameters = { ...paramsOf(node), ...obj(edit && edit.parameters) };
  const voice = edit && Object.prototype.hasOwnProperty.call(edit, "voice_profile_id") ? edit.voice_profile_id : voiceOf(node);
  const canQuote = node.provider === "openrouter_video" && request.quote_mode === "openrouter_video";
  const canImagePrompt = node.provider === "openrouter_image"
    && request.capability === "text_to_image"
    && request.workflow_id === "openrouter.text_to_image.v1";
  const canPrompt = request.capability === "text_to_speech" || node.provider === "comfyui" || canQuote || canImagePrompt;
  const matchingDraft = !!draft && draft.workflowId === String(workflow.id);
  const draftCloudExecution = obj(draft && draft.execution);
  const requiredCloudProviders = cloudProviders(draftCloudExecution);
  const cloudAuthorityRequired = Array.isArray(requiredCloudProviders) && requiredCloudProviders.length > 0;
  const cloudCheckBound = cloudAuthorityRequired && cloudCheckMatches(cloudCheck, draft, cloudApprovals, requiredCloudProviders);
  const cloudLaunchAdmitted = cloudAuthorityRequired && draftCloudExecution.local_constraints_passed === true && cloudCheckBound;
  const quoteResult = matchingDraft && hostedQuote && hostedQuote.draft_id === draft.id ? hostedQuote : null;
  const price = obj(quoteResult && quoteResult.proposal);
  const estimates = arr(price.quotes);
  const expired = estimates.some((quote) => !Number.isFinite(Date.parse(quote.expires_at)) || Date.parse(quote.expires_at) <= Date.now());
  const canVoice = request.capability === "text_to_speech";
  const availableVoices = voiceChoices(node);
  const selectedVoice = availableVoices.find((row) => row.id === voice);
  const studioControl = obj(node.studio_control);
  const backgroundFreeze = obj(studioControl.background_freeze);
  const isBackgroundFreeze = backgroundFreeze.enabled === true;
  const sourcePickerLocked = studioControl.source_picker_locked === true;
  const editableParameters = new Set(arr(backgroundFreeze.editable_parameters).map((value) => String(value)));
  const sourceBinding = obj(backgroundFreeze.source);
  const bundleBinding = obj(backgroundFreeze.bundle);
  const canRetainedRetake = node.provider === "retained_media" && request.capability === "retained_media" && request.workflow_id === "retained_media.file.v1" && parameters.media_type === "video" && !sourcePickerLocked;
  const canVisualRetake = isBackgroundFreeze || request.retake_mode === "visual" || canRetainedRetake;
  const canEditorRetake = node.provider === "local_editorial"
    && request.capability === "narrated_sequence"
    && ["ffmpeg.narrated_visual_sequence.v2", "ffmpeg.narrated_sound_sequence.v3"].includes(request.workflow_id);
  const options = modelOptions(node);
  const configuredModels = arr(studioControl.model_options).filter((row) => row && typeof row.id === "string");
  const requirements = arr(request.model_requirements).filter((value) => typeof value === "string" && value);
  const editor = obj(request.parameter_editor);
  const editorFields = obj(editor.fields);
  const modelKey = Object.prototype.hasOwnProperty.call(parameters, "model") ? "model" : "model_id";
  const model = String(parameters.model_id ?? parameters.model ?? request.model_id ?? request.model ?? "");
  const primitives = Object.entries(parameters).filter(([key, value]) => !canRetainedRetake && !sourcePickerLocked && key !== "model" && key !== "model_id" && !key.endsWith("_options") && (!isBackgroundFreeze || editableParameters.has(key)) && (typeof value === "string" || typeof value === "number"));
  const readonlyCount = Object.entries(parameters).filter(([key, value]) => key !== "first_frame" && key !== "last_frame" && value && typeof value === "object").length + (isBackgroundFreeze ? 4 : 0);
  const launchReason = !execution.enabled
    ? String(execution.reason || "Execution is not configured.")
    : !draft || draft.workflowId !== String(workflow.id)
      ? "Save a draft before launch."
      : requiredCloudProviders === null
        ? "Cloud authority metadata is incomplete."
        : cloudAuthorityRequired
          ? draftCloudExecution.local_constraints_passed !== true
            ? String(draftCloudExecution.reason || "The saved draft has not passed its local execution constraints.")
            : !cloudLaunchAdmitted
              ? "Check matching existing cloud approvals before launch."
              : ""
          : !draftCloudExecution.enabled
            ? String(draftCloudExecution.reason || "This draft route is not admitted for execution.")
            : "";
  const canRetake = (canVoice || canVisualRetake || canEditorRetake)
    && !!draft
    && draft.workflowId === String(workflow.id)
    && arr(draft.editedNodeIds).length === 1
    && String(draft.editedNodeIds[0]) === String(node.id)
    && !!selectedRun
    && String(selectedRun.status || "") === "candidate_complete"
    && String(selectedRun.label || "") === String(obj(workflow.workflow).id || "");
  return h(React.Fragment, null,
    h("div", null,
      h("div", { className: "vpc-node-title" }, node.label || node.id),
      h("div", { className: "vpc-node-id" }, String(node.id)),
      h("div", { className: "vpc-authority" }, h("small", null, "Provider authority"), h("strong", null, node.provider || "Not reported"), h("div", { className: "vpc-note" }, "Provider switching is backend-owned.")),
      canRetainedRetake ? h(LocalVideoPicker, { key: String(workflow.id) + ":" + String(node.id), parameters, onPatch, disabled: !!busy }) : null,
      h("div", { className: "vpc-field" }, h("label", { className: "vpc-label", htmlFor: "vpc-prompt" }, h("span", null, "Prompt"), h("span", { className: "vpc-note" }, canPrompt ? "editable" : "read only")),
        h("textarea", { id: "vpc-prompt", className: "vpc-textarea", value: prompt, disabled: !canPrompt, placeholder: "No prompt reported", onChange: (event) => canPrompt && onPatch({ prompt: event.target.value }) })),
      canQuote ? h("div", { className: "vpc-field" },
        h(ModelPicker, { key: "cloud:" + hostedVideoJob(request, parameters), kind: hostedVideoJob(request, parameters), location: "cloud", current: model,
          cloudParameters: hostedCloudParameters(parameters), onApply: (id, result) => patchHostedVideoChoice(onPatch, edit, id, result.cloud_parameters) }),
        h("div", { className: "vpc-note" }, "Cloud models come from the model registry, main first. Save the draft and get a new quote to check availability, settings and cost. Every paid start still needs its approval."),
        h("label", { className: "vpc-label", htmlFor: "vpc-model" }, "Custom requested cloud model ID · requires fresh quote"),
        h("input", { id: "vpc-model", className: "vpc-input", value: model, maxLength: 200,
          onChange: (event) => patchHostedVideoModel(onPatch, edit, event.target.value) }),
        h("div", { className: "vpc-note" }, "Changing the model requires a new draft, quote and approval. Narration is added separately."))
      : options.length ? h("div", { className: "vpc-field" }, h("label", { className: "vpc-label", htmlFor: "vpc-model" }, "Model · backend-qualified"),
        h("select", { id: "vpc-model", className: "vpc-select", value: model, onChange: (event) => onPatch({ parameters: { ...obj(edit && edit.parameters), [modelKey]: event.target.value } }) },
          !model ? h("option", { value: "" }, "Select a reported model") : null,
          ...options.map((option) => h("option", { key: option.id, value: option.id }, option.label))))
        : requirements.length
          ? h("div", { className: "vpc-authority" },
            h("small", null, "Model requirements · catalog bound"),
            h("div", { className: "vpc-inputs" }, ...requirements.map((value) => h("span", { key: value, className: "vpc-inputchip" }, value))),
            h("div", { className: "vpc-note" }, "Read only. Execution preflight checks the selected workflow's models and nodes."))
          : h("div", { className: "vpc-authority" }, h("small", null, "Model"), h("strong", null, model || "Backend-managed"), h("div", { className: "vpc-note" }, "No selectable model list was reported.")),
      node.provider === "comfyui" && typeof request.workflow_id === "string" ? h(CatalogModelPicker, { key: String(workflow.id) + ":" + String(node.id), workflowId: request.workflow_id, node, edit, onPatch }) : null,
      configuredModels.length ? h("div", { className: "vpc-authority" }, h("small", null, "Recipe model · read only"),
        ...configuredModels.map((row) => h("div", { key: row.id }, h("strong", null, row.label || row.id), h("div", { className: "vpc-note" }, String(row.reason || "Configuration is not runtime qualification."))))) : null,
      canQuote ? h(HostedFrameEditors, { key: String(workflow.id) + ":" + String(node.id) + ":frames", keyBase: String(workflow.id) + ":" + String(node.id), model, parameters, onPatch }) : null,
      canVoice ? h("div", { className: "vpc-field" }, h("label", { className: "vpc-label", htmlFor: "vpc-voice" }, "Voice profile"),
        h("select", { id: "vpc-voice", className: "vpc-select", value: voice, onChange: (event) => { if (availableVoices.some((row) => row.id === event.target.value && row.selectable)) onPatch({ voice_profile_id: event.target.value }); } },
          h("option", { value: "" }, "Current workflow voice · choose a replacement"),
          ...availableVoices.map((profile) => h("option", { key: profile.id, value: profile.id, disabled: !profile.selectable }, profile.label + " · " + String(profile.provider || "provider") + " / " + String(profile.model || "model") + " · " + String(profile.status || "unknown")))),
        h("div", { className: "vpc-note" }, selectedVoice ? selectedVoice.reason : availableVoices.length ? "Only profiles supported by this app can be selected. Configuration does not prove successful speech or listening quality." : "Voice choices are unavailable from this backend. The current workflow voice is preserved.")) : null,
      isBackgroundFreeze ? h("div", { className: "vpc-authority" },
        h("small", null, "Sealed source and mask bundle · read only"),
        h("div", { className: "vpc-note" }, "Source: " + String(sourceBinding.path || "unreported")),
        h("div", { className: "vpc-node-id" }, String(sourceBinding.sha256 || "source hash unavailable")),
        h("div", { className: "vpc-note" }, "Mask bundle: " + String(bundleBinding.path || "unreported")),
        h("div", { className: "vpc-node-id" }, String(bundleBinding.sha256 || "bundle hash unavailable")),
        h("div", { className: "vpc-note" }, "The retained source, bundle path, and bundle hash are rechecked before drafting, running, and retaking.")) : null,
      canRetainedRetake ? null : h("div", { className: "vpc-field" }, h("div", { className: "vpc-label" }, h("span", null, "Parameters"), h("span", { className: "vpc-note" }, primitives.length + " editable · " + readonlyCount + " read only")),
        primitives.length ? h("div", null, ...primitives.map(([key, value]) => {
          const cut = request.workflow_id === "ffmpeg.narrated_visual_sequence.v2"
            ? /^clip_(0[1-8])_(start_frame|frame_count)$/.exec(key) : null;
          const field = cut ? { ...obj(editorFields[key]), min: cut[2] === "start_frame" ? 0 : 1, step: 1 } : obj(editorFields[key]);
          const label = cut ? "Clip " + Number(cut[1]) + (cut[2] === "start_frame" ? " · Start frame (from 0)" : " · Frames to keep") : typeof field.label === "string" ? field.label : key;
          const numeric = field.control === "number" || typeof paramsOf(node)[key] === "number";
          const patch = (next) => onPatch({ parameters: { ...obj(edit && edit.parameters), [key]: next } });
          return h("label", { className: "vpc-param", key }, h("span", { className: "vpc-pkey" }, label),
            field.control === "select"
              ? h("select", { className: "vpc-select", value, onChange: (event) => patch(event.target.value) },
                ...arr(field.options).map((option) => h("option", { key: String(option), value: String(option) }, String(option))))
              : field.control === "textarea"
              ? h("textarea", { className: "vpc-textarea", value, maxLength: field.max_length, onChange: (event) => patch(event.target.value) })
              : h("input", { className: "vpc-input", type: numeric ? "number" : "text", min: field.min, max: field.max, step: field.step ?? (numeric ? "any" : undefined), value, onChange: (event) => {
                const next = numeric ? event.target.value === "" ? "" : Number(event.target.value) : event.target.value;
                patch(next);
              } }));
        })) : h("div", { className: "vpc-callout" }, "No editable scalar parameters were reported."),
        editor.boundary ? h("div", { className: "vpc-note" }, String(editor.boundary)) : null),
      inputLabels(node).length ? h("div", { className: "vpc-field" }, h("div", { className: "vpc-label" }, "Inputs"), h("div", { className: "vpc-inputs" }, ...inputLabels(node).map((label, index) => h("span", { key: index, className: "vpc-inputchip" }, label)))) : null),
    h("div", null,
      h("div", { className: "vpc-actions" },
        h("button", { type: "button", className: "vpc-btn", disabled: !!busy, onClick: onValidate }, busy === "validate" ? "Validating…" : count ? "Validate " + count + " edits" : "Validate unchanged"),
        h("button", { "data-run-control": "", type: "button", className: "vpc-btn primary", disabled: !canSave || !!busy, onClick: onSave }, busy === "save" ? "Saving…" : "Save draft")),
      h(Notice, { review }),
      draft && draft.workflowId === String(workflow.id) ? h("div", { className: "vpc-callout ok" }, "Draft ready · ", h("span", { className: "vpc-node-id" }, draft.id)) : null,
      canQuote ? h("div", { className: "vpc-field" },
        h("button", { type: "button", className: "vpc-btn wide", disabled: !matchingDraft || !!busy, onClick: onQuote },
          busy === "video-quote" ? "Reading public prices…" : "Get cost proposal"),
        h("div", { className: "vpc-note" }, "Reads public model prices for the saved draft. No credential or generation request."),
        quoteResult && quoteResult.error ? h("div", { className: "vpc-callout warn" }, quoteResult.error) : null,
        estimates.length ? h("div", { className: "vpc-callout " + (expired ? "warn" : "") },
          h("strong", null, expired ? "Estimate expired · refresh before approval" : "Price proposal · not authorized"),
          h("div", null, "$" + String(price.max_estimated_total_usd) + " estimated total"),
          ...estimates.map((quote) => {
            const payload = obj(quote.payload);
            return h("div", { key: quote.request_sha256, className: "vpc-field" },
              h("strong", null, String(payload.model || "")),
              h("div", null, String(payload.duration) + " seconds · " + String(payload.resolution) + " · " + String(payload.aspect_ratio)),
              h("div", null, "$" + String(quote.estimated_cost_usd) + " estimated · expires " + String(quote.expires_at)),
              h("details", null, h("summary", null, "Exact requested prompt"), h("pre", { className: "vpc-pre" }, String(payload.prompt || ""))));
          }),
          h("div", { className: "vpc-note" }, "Client estimate, not a provider-enforced spending cap. A paid launch also needs an existing approval bound to this saved workflow (Check existing approval, below).")) : null) : null,
      cloudAuthorityRequired ? h("div", { className: "vpc-field" },
        h("div", { className: "vpc-label" }, h("span", null, "Existing cloud approvals"), h("span", { className: "vpc-note" }, "required before launch")),
        ...requiredCloudProviders.map((provider) => {
          const reference = obj(cloudApprovals && cloudApprovals[provider]);
          return h("div", { key: provider, className: "vpc-field" },
            h("strong", null, provider),
            h("label", { className: "vpc-label", htmlFor: "vpc-cloud-path-" + provider }, "Approval path"),
            h("input", { id: "vpc-cloud-path-" + provider, className: "vpc-input", value: String(reference.path || ""), placeholder: provider === "openrouter_image" ? "workspace/private/image-approvals/…json" : "workspace/private/video-approvals/…json", disabled: !!busy, onChange: (event) => onCloudApproval(provider, "path", event.target.value) }),
            h("label", { className: "vpc-label", htmlFor: "vpc-cloud-sha-" + provider }, "Approval SHA-256"),
            h("input", { id: "vpc-cloud-sha-" + provider, className: "vpc-input", value: String(reference.sha256 || ""), maxLength: 64, disabled: !!busy, onChange: (event) => onCloudApproval(provider, "sha256", event.target.value.trim()) }));
        }),
        h("button", { type: "button", className: "vpc-btn wide", disabled: !matchingDraft || !!busy, onClick: onCloudCheck }, busy === "cloud-check" ? "Checking existing approval…" : "Check existing approval"),
        h("div", { className: "vpc-note" }, "Checks existing, file-bound approvals only. It does not create an approval, accept an API key, call a cloud provider, or launch a process; it may perform bounded local health probes."),
        cloudCheck && cloudCheck.error ? h("div", { className: "vpc-callout warn" }, cloudCheck.error) : null,
        cloudCheckBound ? h("div", { className: "vpc-callout ok" }, "Approval bound to this saved workflow.", ...arr(cloudCheck.authorities).map((authority) => h("div", { key: String(obj(authority).provider) }, String(obj(authority).provider) + " · " + String(obj(authority).approval_id || "approval") + " · expires " + String(obj(authority).expires_at || "unreported")))) : null) : null,
      h("button", { "data-run-control": "", type: "button", className: "vpc-btn primary wide", disabled: !!launchReason || !!busy, title: launchReason || "Start saved draft", onClick: onStart }, busy === "start" ? "Starting…" : "Launch saved draft"),
      (canVoice || canVisualRetake || canEditorRetake) ? h("button", { "data-run-control": "", type: "button", className: "vpc-btn wide", disabled: !canRetake || !!busy, title: canRetake ? (canRetainedRetake ? "Import the bound local video and rebuild its editor while reusing other media" : canVisualRetake ? "Regenerate this shot and downstream editor while reusing verified inputs" : canEditorRetake ? "Rebuild this edit while reusing verified media and narration" : "Regenerate this voice and downstream editor while reusing verified video") : "Select a matching completed run and save one edit for this node.", onClick: onRetake }, busy === "retake" ? "Submitting retake…" : (canRetainedRetake ? "Replace local shot (reuse other media)" : canVisualRetake ? "Retake shot (reuse upstream)" : canEditorRetake ? "Rebuild edit (reuse media)" : "Retake voice (reuse video)")) : null,
      launchReason ? h("div", { className: "vpc-callout warn" }, launchReason) : null));
}
function Runs({ runs, selected, onSelect, onRecover, busy, workflowId }) {
  const [showAll, setShowAll] = useState(false);
  const matching = runs.filter((run) => String(run.label || "") === String(workflowId || ""));
  const visible = showAll ? runs : matching;
  return h(React.Fragment, null,
    h("div", { className: "vpc-runfilter" },
      h("span", { className: "vpc-note" }, showAll ? "All workflow runs" : "Runs for the selected workflow"),
      h("button", { type: "button", className: "vpc-filterbtn" + (showAll ? " on" : ""), "aria-pressed": showAll, onClick: () => setShowAll((value) => !value) }, showAll ? "Show selected only" : "Show all runs")),
    !visible.length ? h(Empty, { title: matching.length ? "No runs" : "No run for this workflow yet", copy: showAll ? "No verified run records were reported." : "Launch this workflow or choose Show all runs to inspect another workflow." }) : null,
    h("div", { className: "vpc-runs" }, ...visible.map((run) => {
    const recoverable = arr(run.nodes).filter((node) => obj(node.recovery).eligible === true);
    return h("div", { key: String(run.id) },
      h("button", { type: "button", className: "vpc-run " + (selected === String(run.id) ? "on" : ""), onClick: () => onSelect(String(run.id)) },
        h("div", { className: "vpc-runtop" }, h("span", { className: "vpc-runid" }, String(run.label || run.id)), h(Badge, { status: run.status })),
        h("div", { className: "vpc-ometa" }, String(run.id)),
        run.recovery_origin ? h("div", { className: "vpc-ometa" }, "Recovered from " + String(run.recovery_origin.source_run_id || run.recovery_origin.source_path || "verified failed run") + " / imported " + arr(run.recovery_origin.imported_nodes).join(", ")) : null,
        run.retake_origin ? h("div", { className: "vpc-ometa" }, (run.retake_origin.retake_kind === "visual" ? "Shot retake from " : "Retake from ") + String(run.retake_origin.source_run_id || run.retake_origin.source_path || "verified completed run") + " / reused " + arr(run.retake_origin.imported_nodes).join(", ")) : null,
        h("div", { className: "vpc-runmeta" }, h("span", null, workflowStepSummary(run)), h("span", null, "Elapsed " + elapsed(run.elapsed_seconds))),
        h("div", { className: "vpc-note" }, "Progress is completed workflow steps, not model sampling or an ETA."),
        arr(run.nodes).length ? h("div", { className: "vpc-nodepills" }, ...run.nodes.map((node) => h(React.Fragment, { key: String(node.id) },
          h("span", { className: "vpc-nodepill " + String(node.status || "").toLowerCase() }, String(node.id) + " / " + String(node.status || "unknown")),
          recoveryStatusDetail(node) ? h("div", { className: "vpc-callout warn", role: "status" }, "Recovery status · " + recoveryStatusDetail(node)) : null))) : null),
      ...recoverable.map((node) => {
        const recovery = obj(node.recovery), key = String(run.id) + ":" + String(node.id);
        const recoveryTitle = typeof recovery.reason === "string" ? redactFailureDetail(recovery.reason).trim().slice(0, 500) : "";
        return h("button", { "data-run-control": "", key, type: "button", className: "vpc-btn small", disabled: !!busy, title: recoveryTitle || "Recover this verified failed local node", onClick: () => onRecover(run, node) }, busy === "recover:" + key ? "Submitting recovery..." : "Recover " + String(node.id));
      }));
    })));
}
function Media({ item }) {
  if (!item || !item.url) return null;
  let element = null;
  if (item.mime.startsWith("image/")) element = h("img", { className: "vpc-media", src: item.url, alt: "Authenticated run output" });
  if (item.mime.startsWith("video/")) element = h("video", { className: "vpc-media", src: item.url, controls: true, preload: "metadata" });
  if (item.mime.startsWith("audio/")) element = h("audio", { className: "vpc-media", src: item.url, controls: true, preload: "metadata" });
  return element ? h(React.Fragment, null, h("div", { className: "vpc-demo" }, UNACCEPTED_OUTPUT_LABEL), element) : null;
}
const EXPORT_CHUNK_BYTES = 1024 * 1024;
const EXPORT_MAX_BYTES = 256 * EXPORT_CHUNK_BYTES;
const PREVIEW_MAX_BYTES = 8 * 1024 * 1024;
async function sha256Hex(bytes) {
  return Array.from(
    new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
    (value) => value.toString(16).padStart(2, "0")
  ).join("");
}
async function exportVideoBytes(api, run, output, progress, cancelled, signal) {
  const size = output.bytes, sha = output.sha256;
  if (output.media_type !== "video" || !Number.isSafeInteger(size) || size <= 0 || size > EXPORT_MAX_BYTES || !/^[a-f0-9]{64}$/.test(sha || "") || typeof output.path !== "string" || !output.path || typeof run.id !== "string") throw new Error("This video has no supported receipt-bound export.");
  const bytes = new Uint8Array(size);
  let offset = 0, mime = null;
  while (offset < size) {
    if (cancelled()) throw new Error("Download cancelled.");
    const query = "?run_id=" + encodeURIComponent(run.id) + "&path=" + encodeURIComponent(output.path) + "&sha256=" + sha + "&offset=" + offset;
    let result, timeout;
    const controller = new AbortController();
    const abortRead = () => controller.abort();
    if (signal) {
      signal.addEventListener("abort", abortRead, { once: true });
      if (signal.aborted) controller.abort();
    }
    try {
      result = await Promise.race([
        api.get(API + "/export-chunk" + query, { signal: controller.signal }),
        new Promise((_, reject) => { timeout = setTimeout(() => { reject(new Error("Download read timed out. No further chunks requested.")); controller.abort(); }, 30000); })
      ]);
    } finally {
      clearTimeout(timeout);
      if (signal) signal.removeEventListener("abort", abortRead);
    }
    if (cancelled()) throw new Error("Download cancelled.");
    const expected = Math.min(EXPORT_CHUNK_BYTES, size - offset);
    if (!result || result.schema_version !== 1 || result.run_id !== run.id || result.path !== output.path || result.sha256 !== sha || result.bytes !== size || result.offset !== offset || result.next_offset !== offset + expected || result.complete !== (offset + expected === size) || !/^video\/[A-Za-z0-9.+-]+$/.test(result.mime_type || "") || (mime !== null && result.mime_type !== mime)) throw new Error("Download response differs from the run receipt.");
    if (typeof result.data_base64 !== "string" || result.data_base64.length !== 4 * Math.ceil(expected / 3) || !/^[A-Za-z0-9+/]*={0,2}$/.test(result.data_base64) || !/^[a-f0-9]{64}$/.test(result.chunk_sha256 || "")) throw new Error("Download chunk encoding is invalid.");
    const decoded = atob(result.data_base64);
    if (decoded.length !== expected) throw new Error("Download chunk size differs.");
    const chunk = Uint8Array.from(decoded, value => value.charCodeAt(0));
    if (await sha256Hex(chunk) !== result.chunk_sha256) throw new Error("Download chunk hash differs.");
    bytes.set(chunk, offset); offset += expected; mime = result.mime_type;
    progress(offset, size);
  }
  if (cancelled()) throw new Error("Download cancelled.");
  if (await sha256Hex(bytes) !== sha) throw new Error("Complete video hash differs from the run receipt.");
  if (cancelled()) throw new Error("Download cancelled.");
  return {bytes, mime};
}
export async function verifiedPreviewBlob(result, output) {
  if (!result || typeof result.data_url !== "string" || !result.data_url.startsWith("data:")) throw new Error("Authenticated media response is invalid.");
  const sha256 = String(output.sha256 || "");
  if (!/^[a-f0-9]{64}$/.test(sha256) || String(result.sha256 || "") !== sha256) throw new Error("Authenticated media hash differs from the run receipt.");
  if (!Number.isSafeInteger(result.bytes) || result.bytes <= 0 || result.bytes > PREVIEW_MAX_BYTES) throw new Error("Authenticated media byte count is invalid.");
  if (!Number.isSafeInteger(output.bytes) || result.bytes !== output.bytes) throw new Error("Authenticated media size differs from the run receipt.");
  const mime = String(result.mime_type || "");
  if (!/^(image|video|audio)\/[A-Za-z0-9.+-]+$/.test(mime)) throw new Error("This retained output is not browser-previewable media.");
  const prefix = "data:" + mime + ";base64,";
  if (!result.data_url.startsWith(prefix)) throw new Error("Authenticated media MIME binding differs.");
  const encoded = result.data_url.slice(prefix.length);
  if (encoded.length !== 4 * Math.ceil(result.bytes / 3) || !/^[A-Za-z0-9+/]*={0,2}$/.test(encoded)) throw new Error("Authenticated media encoding is invalid.");
  let decoded;
  try {
    decoded = atob(encoded);
  } catch {
    throw new Error("Authenticated media encoding is invalid.");
  }
  if (decoded.length !== result.bytes) throw new Error("Authenticated media size differs from the run receipt.");
  const bytes = Uint8Array.from(decoded, (value) => value.charCodeAt(0));
  if (await sha256Hex(bytes) !== sha256) throw new Error("Authenticated media hash differs from the run receipt.");
  return {blob: new Blob([bytes], {type: mime}), mime, bytes: result.bytes};
}
function Outputs({ run, media, downloads, onOpen, onDownload, onCancelDownload }) {
  if (!run) return h(Empty, { title: "Select a run", copy: "Choose a run to inspect its retained outputs." });
  if (!arr(run.outputs).length) return h(Empty, { title: "No outputs", copy: "This run reports no output media." });
  const nodeOrder = new Map(arr(run.nodes).map((node, index) => [String(node.id), index]));
  const outputs = run.outputs.map((output, index) => ({ output, index })).sort((left, right) => {
    const byNode = (nodeOrder.get(String(right.output.node)) ?? -1) - (nodeOrder.get(String(left.output.node)) ?? -1);
    return byNode || left.index - right.index;
  });
  return h("div", { className: "vpc-outputs" }, ...outputs.map(({ output, index }) => {
    const key = String(run.id) + ":" + String(output.path || index) + ":" + String(output.sha256 || index), state = media[key];
    const previewable = ["image", "video", "audio"].includes(String(output.media_type || "").toLowerCase());
    const download = obj(downloads && downloads[key]);
    const exportable = output.media_type === "video" && Number.isSafeInteger(output.bytes) && output.bytes > 0 && output.bytes <= EXPORT_MAX_BYTES && /^[a-f0-9]{64}$/.test(output.sha256 || "");
    const tooLarge = Number.isFinite(Number(output.bytes)) && Number(output.bytes) > 8 * 1024 * 1024;
    const unavailable = !previewable ? "Preview unavailable for this output type." : tooLarge ? "Preview unavailable: output exceeds the authenticated 8 MiB preview limit." : "";
    return h("article", { className: "vpc-output", key },
      h("div", { className: "vpc-demo" }, UNACCEPTED_OUTPUT_LABEL),
      h("strong", null, output.node || "Output"),
      h("div", { className: "vpc-ometa" }, String(output.media_type || "binary") + " · " + String(output.path || "")),
      h("div", { className: "vpc-ometa" }, String(output.sha256 || "hash unavailable")),
      h("button", { type: "button", className: "vpc-btn small", disabled: !!unavailable || !!(state && state.loading), onClick: () => onOpen(run, output, key) }, unavailable ? "Metadata only" : state && state.loading ? "Loading…" : state && state.url ? "Reload preview" : "Open authenticated preview"),
      unavailable ? h("div", { className: "vpc-callout" }, unavailable) : null,
      exportable ? h("button", { type: "button", className: "vpc-btn small", disabled: download.loading === true, onClick: () => onDownload(run, output, key) }, download.loading ? "Downloading " + String(download.percent || 0) + "%" : "Download video") : null,
      download.loading ? h("button", { type: "button", className: "vpc-btn small", onClick: onCancelDownload }, "Cancel download") : null,
      output.media_type === "video" && !exportable ? h("div", { className: "vpc-note" }, "Download requires a verified video of up to 256 MiB.") : null,
      download.message ? h("div", { className: "vpc-note", role: "status" }, download.message) : null,
      download.error ? h("div", { className: "vpc-callout warn" }, download.error) : null,
      state && state.error ? h("div", { className: "vpc-callout warn" }, state.error) : null,
      h(Media, { item: state }));
  }));
}
function parseProposal(text, workflow) {
  let payload;
  try { payload = JSON.parse(text); } catch (error) { throw new Error("Proposal is not valid JSON: " + error.message); }
  if (payload && !Array.isArray(payload) && Object.keys(obj(payload)).some((key) => !["workflow_id", "edits"].includes(key))) throw new Error("Proposal contains unsupported top-level fields.");
  if (payload && payload.workflow_id && String(payload.workflow_id) !== String(workflow.id)) throw new Error("Proposal workflow_id differs from the selected workflow.");
  const edits = Array.isArray(payload) ? payload : payload && payload.edits;
  if (!Array.isArray(edits) || !edits.length) throw new Error("Proposal must contain a non-empty edits array.");
  const ids = new Set(arr(workflow.nodes).map((node) => String(node.id)));
  const seenNodes = new Set();
  return edits.map((item, index) => {
    const row = obj(item), nodeId = String(row.node_id || "");
    if (Object.keys(row).some((key) => !["node_id", "prompt", "parameters", "voice_profile_id", "workflow_id", "settings"].includes(key))) throw new Error("Proposal edit " + (index + 1) + " contains unsupported fields.");
    if (!ids.has(nodeId)) throw new Error("Proposal edit " + (index + 1) + " names an unknown node.");
    if (seenNodes.has(nodeId)) throw new Error("Proposal edit " + (index + 1) + " duplicates node " + nodeId + ".");
    seenNodes.add(nodeId);
    const next = { node_id: nodeId };
    if ("prompt" in row) { if (typeof row.prompt !== "string") throw new Error("Proposal prompts must be strings."); next.prompt = row.prompt; }
    if ("parameters" in row) { if (!row.parameters || typeof row.parameters !== "object" || Array.isArray(row.parameters)) throw new Error("Proposal parameters must be objects."); next.parameters = row.parameters; }
    if ("voice_profile_id" in row) { if (typeof row.voice_profile_id !== "string") throw new Error("Proposal voice profile IDs must be strings."); next.voice_profile_id = row.voice_profile_id; }
    if ("workflow_id" in row) { if (typeof row.workflow_id !== "string" || !row.workflow_id.trim()) throw new Error("Proposal workflow_id must be a non-empty string."); next.workflow_id = row.workflow_id; }
    if ("settings" in row) { if (!row.settings || typeof row.settings !== "object" || Array.isArray(row.settings)) throw new Error("Proposal settings must be objects."); next.settings = row.settings; }
    if (Object.keys(next).length === 1) throw new Error("Proposal edit " + (index + 1) + " is empty.");
    return next;
  });
}
const AI_INSTRUCTION_LIMIT = 1600;

function normalizeAiModels(payload) {
  const source = obj(payload);
  if (source.provider !== "lm_studio" || source.endpoint !== "http://127.0.0.1:1234" || !Array.isArray(source.models)) {
    throw new Error("Loaded-model response did not match the local LM Studio contract.");
  }
  const seen = new Set();
  const models = source.models.map((item) => {
    const row = obj(item), id = String(row.id || ""), modelKey = String(row.model_key || "");
    if (!id || !modelKey || seen.has(id)) throw new Error("Loaded-model response contained an invalid or duplicate model.");
    seen.add(id);
    return { id, model_key: modelKey };
  });
  return {
    models,
    provider: source.provider,
    endpoint: source.endpoint,
    reason: typeof source.reason === "string" ? source.reason : "",
    observedAt: source.observed_at
  };
}

function normalizeAiProposal(payload, workflowId, modelId) {
  const source = obj(payload), proposal = obj(source.proposal), model = obj(source.model);
  const selected = obj(model.selected), response = obj(model.response);
  if (source.execution_attempted !== false || source.production_approved !== false) {
    throw new Error("Assistant response did not preserve the no-execution candidate boundary.");
  }
  if (String(proposal.workflow_id || "") !== String(workflowId) || !Array.isArray(proposal.edits)) {
    throw new Error("Assistant response did not match the selected workflow.");
  }
  if (String(model.requested || "") !== String(modelId)
      || String(selected.instance_id || "") !== String(modelId)
      || String(response.model_instance_id || "") !== String(modelId)) {
    throw new Error("Assistant response did not match the exact requested model.");
  }
  if (typeof source.explanation !== "string"
      || !Number.isFinite(Number(source.elapsed_seconds)) || Number(source.elapsed_seconds) < 0) {
    throw new Error("Assistant response omitted its explanation, response model, or duration.");
  }
  return {
    edits: proposal.edits,
    explanation: source.explanation,
    validation: obj(source.validation),
    model: {
      requested: String(model.requested),
      selected: String(selected.instance_id),
      selectedKey: String(selected.model_key || ""),
      response: String(response.model_instance_id)
    },
    elapsedSeconds: Number(source.elapsed_seconds),
    unsupported: proposal.edits.length === 0,
    requestSha256: String(source.request_sha256 || ""),
    responseSha256: String(source.response_sha256 || ""),
    workflowSha256: String(source.workflow_sha256 || "")
  };
}

function AIReview({ ai, workflowId, value, setValue, review, busy, validate, apply, models, modelId, instruction, assistant, aiBusy, modelState, refreshModels, setModelId, setInstruction, suggest }) {
  const implemented = ai.enabled === true;
  const hasModels = models.length > 0;
  const canSuggest = implemented && !!workflowId && hasModels && !!modelId && !!instruction.trim() && !aiBusy && !busy;
  const modelNote = modelState.error
    ? modelState.error
    : modelState.status === "ready"
      ? (hasModels ? models.length + " eligible loaded local model" + (models.length === 1 ? "" : "s") + "." : String(modelState.reason || "No eligible local models are currently loaded."))
      : "Refresh reads currently loaded LM Studio models only.";
  return h("div", { className: "vpc-ai" },
    h("div", null,
      h("h3", null, "AI proposal review"),
      h("p", null, "Paste narration, voice, or supported model and editor parameter edits. Validate the proposal before applying it as a draft."),
      h("textarea", { id: "vpc-proposal-json", className: "vpc-textarea", style: { minHeight: 145, fontFamily: "ui-monospace,Menlo,monospace" }, value, spellCheck: false, disabled: !!busy, placeholder: '{"edits":[{"node_id":"…","prompt":"Shorten this line."}]}', onChange: (event) => setValue(event.target.value) }),
      h("div", { className: "vpc-actions" },
        h("button", { type: "button", className: "vpc-btn", disabled: !value.trim() || !!busy || !!aiBusy, onClick: validate }, busy === "proposal-validate" ? "Checking…" : "Validate proposal"),
        h("button", { "data-run-control": "", type: "button", className: "vpc-btn primary", disabled: !review || !review.valid || String(review.workflowId || "") !== String(workflowId) || !!busy || !!aiBusy, onClick: apply }, busy === "proposal-save" ? "Applying…" : "Apply as draft"))),
    h("div", null,
      h("div", { className: "vpc-callout " + (assistant && !assistant.error ? "ok" : "warn") },
        assistant && !assistant.error
          ? "The last explicit local proposal request completed. This does not approve or execute its edits."
          : String(ai.reason || (implemented ? "Local proposal support is implemented." : "Local proposal support is unavailable.")) + " Implementation status is not a live runtime connection."),
      h("button", { id: "vpc-ai-refresh", type: "button", className: "vpc-btn wide", disabled: !implemented || !workflowId || !!aiBusy || !!busy, onClick: refreshModels }, aiBusy === "models" ? "Reading loaded models…" : "Refresh loaded local models"),
      h("div", { className: "vpc-note" }, modelNote + " Refresh does not load or start a model."),
      h("div", { className: "vpc-field" },
        h("label", { className: "vpc-label", htmlFor: "vpc-ai-model" }, "Exact currently loaded model"),
        h("select", { id: "vpc-ai-model", className: "vpc-select", value: modelId, disabled: !implemented || !hasModels || !!aiBusy || !!busy, onChange: (event) => setModelId(event.target.value) },
          h("option", { value: "" }, hasModels ? "Select an exact loaded model" : "No eligible loaded local models"),
          ...models.map((model) => h("option", { key: model.id, value: model.id }, model.id + (model.model_key === model.id ? "" : " · " + model.model_key))))),
      h("div", { className: "vpc-field" },
        h("label", { className: "vpc-label", htmlFor: "vpc-ai-instruction" }, h("span", null, "Plain-language edit instruction"), h("span", { className: "vpc-note" }, instruction.length + "/" + AI_INSTRUCTION_LIMIT)),
        h("textarea", { id: "vpc-ai-instruction", className: "vpc-textarea", value: instruction, maxLength: AI_INSTRUCTION_LIMIT, disabled: !implemented || !!busy, placeholder: "For example: shorten the narration while preserving its meaning.", onChange: (event) => setInstruction(event.target.value) })),
      h("div", { className: "vpc-note" }, "The assistant can suggest narration changes and positive-prompt changes for supported native Wan shots. References, negative prompts, model settings, timing, seeds, and graph pins stay fixed."),
      h("button", { "data-run-control": "", id: "vpc-ai-suggest", type: "button", className: "vpc-btn wide primary", disabled: !canSuggest, onClick: suggest }, aiBusy === "propose" ? "Suggesting…" : "Suggest edits"),
      assistant && assistant.error ? h("div", { className: "vpc-callout bad", role: "alert" }, assistant.error) : null,
      assistant && !assistant.error ? h("div", { className: "vpc-callout " + (assistant.unsupported ? "warn" : "ok") },
        h("strong", null, assistant.unsupported ? "No supported edits proposed" : assistant.edits.length + " edit" + (assistant.edits.length === 1 ? "" : "s") + " proposed"),
        h("div", null, assistant.explanation || "No explanation returned."),
        h("div", { className: "vpc-note" }, "Requested " + assistant.model.requested + " · selected " + assistant.model.selected + " · response " + assistant.model.response + " · " + Number(assistant.elapsedSeconds).toFixed(2) + "s"),
        h("div", { className: "vpc-note" }, "Returned validation is informational. Use Validate proposal before Apply as draft.")) : null,
      h(Notice, { review })));
}

export default function VideoPipelineControlPage() {
  const api = useAppApi();
  const apiRef = useRef(api); apiRef.current = api;
  const loadingRef = useRef(false), workflowRef = useRef("");
  const aiModelsGenerationRef = useRef(0), aiProposalGenerationRef = useRef(0), proposalValidationGenerationRef = useRef(0);
  const aiRequestRef = useRef({ token: 0, busy: false });
  const [snapshot, setSnapshot] = useState(null), [loading, setLoading] = useState(true), [loadingSlow, setLoadingSlow] = useState(false), [error, setError] = useState("");
  const [workflowId, setWorkflowId] = useState(""), [nodeId, setNodeId] = useState(""), [runId, setRunId] = useState("");
  const [edits, setEdits] = useState({}), [draft, setDraft] = useState(null), [review, setReview] = useState(null);
  const [hostedQuote, setHostedQuote] = useState(null);
  const [cloudApprovals, setCloudApprovals] = useState({}), [cloudCheck, setCloudCheck] = useState(null);
  const cloudCheckGenerationRef = useRef(0), draftRef = useRef(null), cloudApprovalsRef = useRef({});
  const [busy, setBusy] = useState(""), [tab, setTab] = useState("runs"), [clock, setClock] = useState(new Date());
  const [downloads, setDownloads] = useState({});
  const downloadRef = useRef(null);
  const mediaRequestRef = useRef(new Map()), mediaUrlRef = useRef(new Map()), previewMountedRef = useRef(true);
  useEffect(() => {
    previewMountedRef.current = true;
    return () => {
      previewMountedRef.current = false;
      if (downloadRef.current) { downloadRef.current.cancelled = true; downloadRef.current.controller.abort(); }
      for (const url of mediaUrlRef.current.values()) URL.revokeObjectURL(url);
      mediaUrlRef.current.clear();
      mediaRequestRef.current.clear();
    };
  }, []);
  const [media, setMedia] = useState({}), [proposal, setProposal] = useState(""), [proposalReview, setProposalReview] = useState(null), [proposalEdits, setProposalEdits] = useState(null);
  const [aiModels, setAiModels] = useState([]), [aiModelId, setAiModelId] = useState(""), [aiInstruction, setAiInstruction] = useState("");
  const [aiModelState, setAiModelState] = useState({ status: "idle" }), [aiAssistant, setAiAssistant] = useState(null), [aiBusy, setAiBusy] = useState("");

  const refresh = useCallback(async (quiet) => {
    if (loadingRef.current) return;
    loadingRef.current = true; if (!quiet) { setLoading(true); modelOptionsCache = null; }
    try {
      const value = await apiRef.current.get(API + "/snapshot");
      if (!value || typeof value !== "object") throw new Error("Snapshot response is not an object.");
      setSnapshot({ ...value, workflows: arr(value.workflows), voice_profiles: arr(value.voice_profiles), runs: arr(value.runs), execution: obj(value.execution), ai: obj(value.ai) });
      setError("");
    } catch (reason) { setError(reason instanceof Error ? reason.message : String(reason)); }
    finally { loadingRef.current = false; if (!quiet) setLoading(false); }
  }, []);
  useEffect(() => {
    setLoadingSlow(false);
    if (!loading || snapshot) return undefined;
    const timer = window.setTimeout(() => setLoadingSlow(true), 8000);
    return () => window.clearTimeout(timer);
  }, [loading, snapshot]);
  useEffect(() => {
    refresh(false);
    const poll = window.setInterval(() => refresh(true), 15000), tick = window.setInterval(() => setClock(new Date()), 1000);
    return () => { window.clearInterval(poll); window.clearInterval(tick); };
  }, [refresh]);

  const workflows = snapshot ? snapshot.workflows : [], runs = snapshot ? snapshot.runs : [], voices = snapshot ? snapshot.voice_profiles : [];
  useEffect(() => {
    if (!workflows.length) { setWorkflowId(""); setNodeId(""); return; }
    const starter = workflows.find((item) => String(item.id) === "recipe:model-first-fresh-sequence-v1")
      || workflows.find((item) => String(item.id) === "recipe:last-lantern-quality-keyframe-v1")
      || workflows[0];
    const current = workflows.find((item) => String(item.id) === workflowId) || starter;
    if (String(current.id) !== workflowId) setWorkflowId(String(current.id));
    if (!arr(current.nodes).some((node) => String(node.id) === nodeId)) setNodeId(current.nodes.length ? String(current.nodes[0].id) : "");
  }, [workflows, workflowId, nodeId]);
  useEffect(() => {
    if (!runs.length) setRunId("");
    else if (!runs.some((run) => String(run.id) === runId)) setRunId(String(runs[0].id));
  }, [runs, runId]);
  useEffect(() => {
    aiModelsGenerationRef.current += 1;
    aiProposalGenerationRef.current += 1;
    proposalValidationGenerationRef.current += 1;
    setProposal("");
    setProposalReview(null);
    setProposalEdits(null);
    setAiAssistant(null);
    setBusy("");
    cloudCheckGenerationRef.current += 1;
    setDraft(null); setHostedQuote(null); setCloudApprovals({}); setCloudCheck(null);
  }, [workflowId]);

  workflowRef.current = workflowId;
  draftRef.current = draft;
  cloudApprovalsRef.current = cloudApprovals;
  const workflow = workflows.find((item) => String(item.id) === workflowId) || null;
  const node = workflow ? arr(workflow.nodes).find((item) => String(item.id) === nodeId) || null : null;
  const run = runs.find((item) => String(item.id) === runId) || null;
  const editMap = obj(edits[workflowId]), nodeEdit = node ? editMap[String(node.id)] || null : null, editList = Object.values(editMap);

  function patchNode(patch) {
    if (!workflow || !node) return;
    const id = String(node.id), workflowKey = String(workflow.id);
    setEdits((current) => {
      const currentMap = obj(current[workflowKey]), previous = obj(currentMap[id]);
      const next = { ...previous, ...patch, node_id: id };
      if (patch.parameters) next.parameters = { ...obj(previous.parameters), ...patch.parameters };
      return { ...current, [workflowKey]: { ...currentMap, [id]: next } };
    });
    setDraft(null); setReview(null); setHostedQuote(null);
    cloudCheckGenerationRef.current += 1; setCloudCheck(null);
  }
  async function validate(candidate, mode, guard = () => true) {
    if (!workflow) return null;
    const workflowKey = String(workflow.id);
    setBusy(mode);
    try {
      const result = await apiRef.current.post(API + "/validate", { workflow_id: workflowKey, edits: candidate });
      if (workflowRef.current !== workflowKey || !guard()) return null;
      const checked = { valid: !!(result && result.valid), workflow: result && result.workflow, changes: result && result.changes, warnings: arr(result && result.warnings), execution: obj(result && result.execution), workflowId: workflowKey, signature: signatureFor(candidate, workflowKey) };
      mode === "proposal-validate" ? setProposalReview(checked) : setReview(checked); return checked;
    } catch (reason) {
      if (workflowRef.current !== workflowKey || !guard()) return null;
      const failed = { valid: false, workflowId: workflowKey, error: reason instanceof Error ? reason.message : String(reason) };
      mode === "proposal-validate" ? setProposalReview(failed) : setReview(failed); return failed;
    } finally {
      if (workflowRef.current === workflowKey && guard()) setBusy("");
    }
  }
  async function save(candidate, mode, approval) {
    if (!workflow) return null;
    const workflowKey = String(workflow.id);
    if (!approval || !approval.valid || String(approval.workflowId || "") !== workflowKey || approval.signature !== signatureFor(candidate, workflowKey)) {
      const failed = { valid: false, workflowId: workflowKey, error: "Validate this exact edit set for this workflow before saving." };
      mode === "proposal-save" ? setProposalReview(failed) : setReview(failed);
      return null;
    }
    setBusy(mode);
    try {
      const result = await apiRef.current.post(API + "/save", { workflow_id: workflowKey, edits: candidate });
      if (workflowRef.current !== workflowKey) return null;
      if (!result || !result.draft_id || !/^[0-9a-f]{64}$/.test(String(result.draft_workflow_sha256))) throw new Error("Save response omitted the raw saved workflow SHA-256.");
      const saved = { id: String(result.draft_id), workflowId: workflowKey, workflowSha256: String(result.draft_workflow_sha256), editedNodeIds: candidate.map((item) => String(item.node_id)), execution: obj(result.execution) };
      cloudCheckGenerationRef.current += 1; setCloudApprovals({}); setCloudCheck(null);
      setDraft(saved); setHostedQuote(null); setReview({ valid: true, changes: result.workflow, warnings: [], workflowId: workflowKey, signature: signatureFor(candidate, workflowKey) }); return saved;
    } catch (reason) {
      if (workflowRef.current !== workflowKey) return null;
      const failed = { valid: false, workflowId: workflowKey, error: reason instanceof Error ? reason.message : String(reason) };
      mode === "proposal-save" ? setProposalReview(failed) : setReview(failed); return null;
    } finally {
      if (workflowRef.current === workflowKey) setBusy("");
    }
  }
  async function quoteHosted() {
    if (!draft || !workflow || draft.workflowId !== String(workflow.id)) return;
    const savedId = draft.id;
    setBusy("video-quote"); setHostedQuote(null);
    try {
      const result = await apiRef.current.post(API + "/video-quote", { draft_id: savedId });
      if (!result || result.draft_id !== savedId || result.execution_enabled !== false
          || obj(result.proposal).approved !== false || !arr(obj(result.proposal).quotes).length
          || !/^[0-9a-f]{64}$/.test(String(result.draft_workflow_sha256))
          || !/^[0-9a-f]{64}$/.test(String(result.draft_record_sha256))) {
        throw new Error("Cost proposal did not match the saved draft or its unapproved state.");
      }
      setHostedQuote(result);
    } catch (reason) {
      setHostedQuote({ draft_id: savedId, error: reason instanceof Error ? reason.message : String(reason) });
    } finally { setBusy(""); }
  }
  function patchCloudApproval(provider, field, value) {
    cloudCheckGenerationRef.current += 1;
    setCloudApprovals((current) => ({ ...current, [provider]: { ...obj(current[provider]), [field]: value } }));
    setCloudCheck(null);
  }
  async function checkCloudApprovals() {
    const saved = draft, providers = cloudProviders(obj(draft && draft.execution));
    if (!saved || !Array.isArray(providers) || !providers.length) return;
    let approvals;
    try { approvals = cloudApprovalMap(cloudApprovals, providers); }
    catch (reason) { setCloudCheck({ draftId: String(saved.id), error: reason instanceof Error ? reason.message : String(reason) }); return; }
    const signature = cloudApprovalSignature(approvals), generation = ++cloudCheckGenerationRef.current;
    setBusy("cloud-check"); setCloudCheck(null);
    try {
      const result = await apiRef.current.post(API + "/cloud-check", { draft_id: String(saved.id), approvals });
      if (generation !== cloudCheckGenerationRef.current || workflowRef.current !== saved.workflowId || !draftRef.current || String(draftRef.current.id) !== String(saved.id) || String(draftRef.current.workflowSha256) !== String(saved.workflowSha256)) return;
      let current;
      try { current = cloudApprovalMap(cloudApprovalsRef.current, providers); } catch { return; }
      if (cloudApprovalSignature(current) !== signature) return;
      setCloudCheck(cloudCheckResponse(result, saved, approvals, providers));
    } catch (reason) {
      if (generation === cloudCheckGenerationRef.current && workflowRef.current === saved.workflowId) setCloudCheck({ draftId: String(saved.id), error: reason instanceof Error ? reason.message : String(reason) });
    } finally {
      if (generation === cloudCheckGenerationRef.current) setBusy("");
    }
  }
  async function start() {
    if (!draft || !snapshot || !snapshot.execution.enabled) return;
    const providers = cloudProviders(obj(draft.execution));
    const requiresCloudAuthority = Array.isArray(providers) && providers.length > 0;
    let payload;
    try { payload = cloudStartPayload(draft, cloudCheck, cloudApprovals); }
    catch (reason) { setReview({ valid: false, error: reason instanceof Error ? reason.message : String(reason) }); return; }
    if (!requiresCloudAuthority && (!snapshot.execution.enabled || !obj(draft.execution).enabled)) return;
    setBusy("start");
    try {
      const result = await apiRef.current.post(API + "/start", payload);
      if (!result || !result.run_id) throw new Error("Start response omitted run_id.");
      setRunId(String(result.run_id)); setTab("runs"); setReview({ valid: true, changes: { run_id: result.run_id, status: result.status }, warnings: [] }); await refresh(true);
    } catch (reason) { setReview({ valid: false, error: reason instanceof Error ? reason.message : String(reason) }); }
    finally { setBusy(""); }
  }
  async function retakeSelected() {
    const editor = node && node.provider === "local_editorial"
      && requestOf(node).capability === "narrated_sequence"
      && ["ffmpeg.narrated_visual_sequence.v2", "ffmpeg.narrated_sound_sequence.v3"].includes(requestOf(node).workflow_id);
    const retained = node && node.provider === "retained_media" && requestOf(node).capability === "retained_media" && requestOf(node).workflow_id === "retained_media.file.v1" && (requestOf(node).parameters || {}).media_type === "video";
    const freeze = Boolean(node && node.studio_control && node.studio_control.background_freeze && node.studio_control.background_freeze.enabled === true);
    if (!draft || !run || !node || (!retained && !editor && !freeze && requestOf(node).capability !== "text_to_speech" && requestOf(node).retake_mode !== "visual" && requestOf(node).retake_mode !== "still")) return;
    setBusy("retake");
    try {
      const request = { source_run_id: String(run.id), draft_id: String(draft.id), selected_node_id: String(node.id) };
      const result = await apiRef.current.post(API + "/retake", request);
      if (!result || !result.run_id || !result.run) throw new Error("Retake response omitted the submitted run.");
      setSnapshot((current) => ({ ...current, runs: [result.run, ...arr(current && current.runs)] }));
      setRunId(String(result.run_id)); setTab("runs");
      setReview({ valid: true, changes: { run_id: result.run_id, status: result.status, source_run_id: request.source_run_id, selected_node_id: request.selected_node_id }, warnings: ["Retake submission is unconfirmed until the verified run appears in snapshot readback."] });
    } catch (reason) { setReview({ valid: false, error: reason instanceof Error ? reason.message : String(reason) }); }
    finally { setBusy(""); }
  }
  async function recover(sourceRun, failedNode) {
    const recovery = obj(failedNode && failedNode.recovery);
    if (recovery.eligible !== true) return;
    const key = String(sourceRun.id) + ":" + String(failedNode.id);
    setBusy("recover:" + key);
    try {
      const request = { source_run_id: String(recovery.source_run_id), failed_node_id: String(recovery.failed_node_id), failure_sha256: String(recovery.failure_sha256) };
      const result = await apiRef.current.post(API + "/recover", request);
      if (!result || !result.run_id || !result.run) throw new Error("Recovery response omitted the submitted run.");
      setSnapshot((current) => ({ ...current, runs: [result.run, ...arr(current && current.runs)] }));
      setRunId(String(result.run_id)); setTab("runs");
      setReview({ valid: true, changes: { run_id: result.run_id, status: result.status, source_run_id: request.source_run_id, failed_node_id: request.failed_node_id }, warnings: ["Submission is unconfirmed until the verified run appears in snapshot readback."] });
    } catch (reason) { setReview({ valid: false, error: reason instanceof Error ? reason.message : String(reason) }); }
    finally { setBusy(""); }
  }
  function cancelDownload() {
    const token = downloadRef.current;
    if (!token) return;
    token.cancelled = true;
    token.controller.abort();
    setDownloads((current) => ({ ...current, [token.key]: { loading: false, message: "Download cancelled." } }));
  }
  async function downloadVideo(selectedRun, output, key) {
    if (downloadRef.current) {
      setDownloads((current) => ({ ...current, [key]: { loading: false, message: "Wait for the current download to finish or cancel." } }));
      return;
    }
    const token = { key, cancelled: false, controller: new AbortController() };
    downloadRef.current = token;
    setDownloads((current) => ({ ...current, [key]: { loading: true, percent: 0 } }));
    try {
      const result = await exportVideoBytes(apiRef.current, selectedRun, output,
        (received, size) => { if (!token.cancelled) setDownloads((current) => ({ ...current, [key]: { loading: true, percent: Math.floor(received / size * 100), message: received === size ? "Verifying complete video…" : "" } })); },
        () => token.cancelled, token.controller.signal);
      if (token.cancelled) return;
      const blob = new Blob([result.bytes], { type: result.mime });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = String(output.path).split("/").pop().replace(/[^A-Za-z0-9._-]/g, "_").slice(-180) || "video.mp4";
      try { document.body.appendChild(link); link.click(); }
      finally { link.remove(); setTimeout(() => URL.revokeObjectURL(url), 60000); }
      setDownloads((current) => ({ ...current, [key]: { loading: false, message: "Video verified. Browser download requested." } }));
    } catch (reason) {
      if (!token.cancelled) setDownloads((current) => ({ ...current, [key]: { loading: false, error: reason instanceof Error ? reason.message : String(reason) } }));
    } finally { if (downloadRef.current === token) downloadRef.current = null; }
  }
  function releasePreviewUrl(key) {
    const previous = mediaUrlRef.current.get(key);
    if (previous) URL.revokeObjectURL(previous);
    mediaUrlRef.current.delete(key);
  }
  async function openMedia(selectedRun, output, key) {
    const ticket = (mediaRequestRef.current.get(key) || 0) + 1;
    mediaRequestRef.current.set(key, ticket);
    releasePreviewUrl(key);
    setMedia((current) => ({ ...current, [key]: { loading: true } }));
    try {
      const query = "?run_id=" + encodeURIComponent(String(selectedRun.id)) + "&path=" + encodeURIComponent(String(output.path || "")) + "&sha256=" + encodeURIComponent(String(output.sha256 || ""));
      const result = await apiRef.current.get(API + "/media-data" + query);
      const preview = await verifiedPreviewBlob(result, output);
      if (!previewMountedRef.current || mediaRequestRef.current.get(key) !== ticket) return;
      const url = URL.createObjectURL(preview.blob);
      if (!previewMountedRef.current || mediaRequestRef.current.get(key) !== ticket) {
        URL.revokeObjectURL(url);
        return;
      }
      mediaUrlRef.current.set(key, url);
      setMedia((current) => ({ ...current, [key]: { loading: false, url, mime: preview.mime, bytes: preview.bytes } }));
    } catch (reason) {
      if (previewMountedRef.current && mediaRequestRef.current.get(key) === ticket) {
        setMedia((current) => ({ ...current, [key]: { loading: false, error: reason instanceof Error ? reason.message : String(reason) } }));
      }
    }
  }
  async function refreshAiModels() {
    if (!workflow || obj(snapshot && snapshot.ai).enabled !== true || aiRequestRef.current.busy || busy) return;
    const workflowKey = String(workflow.id), generation = ++aiModelsGenerationRef.current;
    const requestToken = aiRequestRef.current.token + 1;
    aiRequestRef.current = { token: requestToken, busy: true };
    aiProposalGenerationRef.current += 1;
    setAiModels([]);
    setAiModelId("");
    setAiAssistant(null);
    setAiBusy("models");
    setAiModelState({ status: "loading" });
    try {
      const result = normalizeAiModels(await apiRef.current.get(API + "/ai-models"));
      if (generation !== aiModelsGenerationRef.current || workflowRef.current !== workflowKey) return;
      setAiModels(result.models);
      setAiModelState({ status: "ready", provider: result.provider, endpoint: result.endpoint, reason: result.reason, observedAt: result.observedAt });
    } catch (reason) {
      if (generation !== aiModelsGenerationRef.current || workflowRef.current !== workflowKey) return;
      setAiModels([]);
      setAiModelId("");
      setAiModelState({ status: "error", error: reason instanceof Error ? reason.message : String(reason) });
    } finally {
      if (aiRequestRef.current.token === requestToken) {
        aiRequestRef.current = { token: requestToken, busy: false };
        setAiBusy("");
      }
    }
  }
  function changeAiModel(value) {
    aiProposalGenerationRef.current += 1;
    setAiModelId(value);
    setAiAssistant(null);
  }
  function changeAiInstruction(value) {
    aiProposalGenerationRef.current += 1;
    setAiInstruction(String(value).slice(0, AI_INSTRUCTION_LIMIT));
    setAiAssistant(null);
  }
  async function suggestAiEdits() {
    if (!workflow || obj(snapshot && snapshot.ai).enabled !== true || aiRequestRef.current.busy || busy) return;
    const workflowKey = String(workflow.id), instruction = aiInstruction.trim(), modelId = aiModelId;
    if (!instruction || !aiModels.some((model) => model.id === modelId)) return;
    const generation = ++aiProposalGenerationRef.current, requestToken = aiRequestRef.current.token + 1;
    aiRequestRef.current = { token: requestToken, busy: true };
    setAiBusy("propose");
    setAiAssistant(null);
    try {
      const result = normalizeAiProposal(await apiRef.current.post(API + "/ai-propose", { workflow_id: workflowKey, instruction, model_id: modelId }), workflowKey, modelId);
      if (generation !== aiProposalGenerationRef.current || workflowRef.current !== workflowKey) return;
      setProposal(JSON.stringify({ workflow_id: workflowKey, edits: result.edits }, null, 2));
      proposalValidationGenerationRef.current += 1;
      setProposalReview(null);
      setProposalEdits(null);
      setAiAssistant(result);
    } catch (reason) {
      if (generation !== aiProposalGenerationRef.current || workflowRef.current !== workflowKey) return;
      setAiAssistant({ error: reason instanceof Error ? reason.message : String(reason) });
    } finally {
      if (aiRequestRef.current.token === requestToken) {
        aiRequestRef.current = { token: requestToken, busy: false };
        setAiBusy("");
      }
    }
  }
  function changeProposal(value) {
    aiProposalGenerationRef.current += 1;
    proposalValidationGenerationRef.current += 1;
    setProposal(value);
    setProposalReview(null);
    setProposalEdits(null);
    setAiAssistant(null);
  }
  async function validateProposal() {
    if (!workflow) return;
    const workflowKey = String(workflow.id), generation = ++proposalValidationGenerationRef.current;
    try {
      const parsed = parseProposal(proposal, workflow);
      setProposalEdits(parsed);
      const checked = await validate(parsed, "proposal-validate", () => generation === proposalValidationGenerationRef.current);
      if (!checked && generation === proposalValidationGenerationRef.current && workflowRef.current === workflowKey) setProposalEdits(null);
    } catch (reason) {
      if (generation !== proposalValidationGenerationRef.current || workflowRef.current !== workflowKey) return;
      setProposalEdits(null);
      setProposalReview({ valid: false, workflowId: workflowKey, error: reason instanceof Error ? reason.message : String(reason) });
    }
  }
  async function applyProposal() {
    if (!workflow || !proposalEdits || !proposalReview || !proposalReview.valid
        || String(proposalReview.workflowId || "") !== String(workflow.id)
        || proposalReview.signature !== signatureFor(proposalEdits, String(workflow.id))) return;
    const map = {}; proposalEdits.forEach((item) => { map[String(item.node_id)] = item; });
    setEdits((current) => ({ ...current, [String(workflow.id)]: map }));
    const saved = await save(proposalEdits, "proposal-save", proposalReview);
    if (saved) setProposalReview({ valid: true, workflowId: saved.workflowId, signature: signatureFor(proposalEdits, saved.workflowId), changes: { draft_id: saved.id, edits_applied: proposalEdits.length }, warnings: [] });
  }

  const selectedWorkflowRunId = workflow ? String(obj(workflow.workflow).id || "") : "";
  const graphRun = run && selectedWorkflowRunId && String(run.label || "") === selectedWorkflowRunId ? run : null;
  const graphRunNote = graphRun ? "Selected run " + graphRun.id : run ? "Selected run is for “" + String(run.label || run.id) + "”, not this workflow" : "No run selected";
  const active = runs.filter((item) => ["running", "submitted", "pending", "queued"].includes(String(item.status || "").toLowerCase())).length;
  const execution = snapshot ? snapshot.execution : {}, ai = snapshot ? snapshot.ai : {};
  return h("div", { className: "vpc" }, h("style", null, CSS),
    h("header", { className: "vpc-top" },
      h("div", { className: "vpc-brand" }, h("div", null, h("div", { className: "vpc-title" }, "Creative workflows"), h("div", { className: "vpc-sub" }, "Model-generated image and video workflows with editing, audio, captions and VFX"), h("div", { className: "vpc-showcase" }, "No production-approved showcase outputs"))),
      h("div", { className: "vpc-topmeta" },
        h("span", { className: "vpc-chip" }, h("i", { className: "vpc-dot ok" }), workflows.length + " workflows"),
        h("span", { className: "vpc-chip" }, h("i", { className: "vpc-dot " + (active ? "warn" : "") }), active + " active"),
        h("span", { className: "vpc-clock" }, clock.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })),
        h("button", { type: "button", className: "vpc-btn small", disabled: loading, onClick: () => refresh(false) }, loading ? "Loading…" : "Refresh"))),
    error ? h("div", { className: "vpc-error", role: "alert" }, "Studio snapshot unavailable: " + error) : null,
    loading && !snapshot ? h("div", { className: "vpc-wait" },
      h("strong", null, "Preparing the verified studio snapshot"),
      h("p", null, loadingSlow
        ? "This is taking longer than usual. The studio is still waiting for its workflow and receipt readback; no generation has started."
        : "Loading workflow choices and receipt-bound run status. No generation starts while this read is in progress."),
      h("div", { className: "vpc-note" }, loadingSlow ? "If the request returns an error, use Refresh to retry." : "Read-only startup check")) :
    !snapshot ? h("div", { className: "vpc-wait", role: "alert" },
      h("strong", null, "Studio snapshot unavailable"),
      h("p", null, error || "No verified snapshot was returned."),
      h("button", { type: "button", className: "vpc-btn primary", disabled: loading, onClick: () => refresh(false) }, loading ? "Retrying…" : "Retry snapshot")) :
      h("div", { className: "vpc-layout" },
        h(Rail, { workflows, selected: workflowId, onSelect: (id) => { setWorkflowId(id); setNodeId(""); setDraft(null); setReview(null); setProposalReview(null); } }),
        h("main", { className: "vpc-main" },
          h("section", { className: "vpc-panel" },
            h("div", { className: "vpc-head" }, h("span", { className: "vpc-kicker" }, workflow ? humanWorkflowLabel(workflow) : "Dependency graph"), h("span", { className: "vpc-note" }, workflow ? arr(workflow.nodes).length + " nodes · " + graphRunNote : "No workflow selected")),
            workflow ? h(Graph, { workflow, selected: nodeId, onSelect: setNodeId, run: graphRun }) : h(Empty, { title: "No workflow selected" })),
          h("section", { className: "vpc-panel" },
            h("div", { className: "vpc-tabs", role: "tablist", "aria-label": "Run views", onKeyDown: tabListKeyDown(RUN_TAB_IDS, tab, setTab) }, ...RUN_TABS.map(([id, label]) => h("button", { key: id, type: "button", ...tabProps(id, tab), className: "vpc-tab " + (tab === id ? "on" : ""), onClick: () => setTab(id) }, label))),
            h("div", { className: "vpc-body" },
              tab === "runs" ? h(Runs, { runs, selected: runId, onSelect: setRunId, onRecover: recover, busy, workflowId: selectedWorkflowRunId }) :
              tab === "outputs" ? h(Outputs, { run, media, downloads, onOpen: openMedia, onDownload: downloadVideo, onCancelDownload: cancelDownload }) :
              h(AIReview, { ai, workflowId: workflow ? String(workflow.id) : "", value: proposal, setValue: changeProposal, review: proposalReview, busy, validate: validateProposal, apply: applyProposal, models: aiModels, modelId: aiModelId, instruction: aiInstruction, assistant: aiAssistant, aiBusy, modelState: aiModelState, refreshModels: refreshAiModels, setModelId: changeAiModel, setInstruction: changeAiInstruction, suggest: suggestAiEdits })))),
        h("aside", { className: "vpc-panel vpc-inspector" },
          h("div", { className: "vpc-head" }, h("span", { className: "vpc-kicker" }, "Node inspector"), h("span", { className: "vpc-note" }, editList.length ? editList.length + " edited" : "clean")),
          h("div", { className: "vpc-inspectbody" }, h(Inspector, { workflow, node, edit: nodeEdit, voices, count: editList.length, canSave: !!review && review.valid && String(review.workflowId || "") === String(workflow && workflow.id || "") && review.signature === signatureFor(editList, String(workflow && workflow.id || "")), draft, review, busy, execution, selectedRun: run, hostedQuote, cloudApprovals, cloudCheck, onQuote: quoteHosted, onCloudApproval: patchCloudApproval, onCloudCheck: checkCloudApprovals, onPatch: patchNode, onValidate: () => validate(editList, "validate"), onSave: () => save(editList, "save", review), onStart: start, onRetake: retakeSelected })))));
}
