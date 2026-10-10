/**
 * Video Pipeline Studio — Storyboard tab (R29 U1, Phase 4 step S7).
 * The board, its revision and every stale{} entry come from the signed backend.
 * This page only shows staleness; it never derives it. Every element is built with
 * React.createElement and text children: no HTML string is ever parsed from data.
 */
import * as React from "react";
import { useAppApi } from "./studio_api.mjs";
import { tabListKeyDown, tabProps } from "./tabs.mjs";
import { ModelPicker, cloudApprovalMap, cloudProviders, redactFailureDetail, verifiedPreviewBlob } from "./page.mjs";

const h = React.createElement;
const { useEffect, useRef, useState } = React;
const API = "/apps/pipeline-studio/api/studio";
const SCHEMA = "vpc.storyboard.v1";
const PROJECT_ID = /^[a-z0-9][a-z0-9-]{0,63}$/;
const POLL_MS = 4000;
const NOTE_LIMIT = 600;
const BEATS_LIMIT = 20000;
const TITLE_LIMIT = 200;
const EDIT_TEXT_LIMIT = 4000; // pipeline/storyboard_project.py TEXT_MAX (R29 E1)
const PREVIEW_LIMIT = 8 * 1024 * 1024;
const ACTIVE = new Set(["queued", "generating"]);
const STAGE_ORDER = ["story", "frames", "motion", "voice", "edit", "delivery"];
const GATES = [
  { id: "story", n: 1, label: "Story", stages: ["story"] },
  { id: "frames", n: 2, label: "Frames", stages: ["frames"] },
  { id: "motion", n: 3, label: "Motion", stages: ["motion"] },
  { id: "finish", n: 4, label: "Voice, edit, delivery", stages: ["voice", "edit", "delivery"] },
];
const GATE_IDS = GATES.map((gate) => gate.id);
// The vertical stage-gate list also roves with Up/Down (tabs.mjs handles Left/Right, Home and End).
const VERTICAL_KEY = { ArrowDown: "ArrowRight", ArrowUp: "ArrowLeft" };
const LOCK_LABEL = { story: "Lock story", frames: "Lock frames", motion: "Lock motion", voice: "Lock voice", edit: "Lock cut", delivery: "Lock delivery" };
const STAGE_NAME = { story: "story", frames: "frames", motion: "motion", voice: "voice", edit: "cut", delivery: "delivery" };
const ORDER_WHY = {
  frames: "Lock story first: frames start from the locked story.",
  motion: "Lock frames first: motion starts from locked frames.",
  voice: "Lock motion first: the final voice follows the locked motion.",
  edit: "Lock voice first: the cut is built from the final voice.",
  delivery: "Lock the cut first: delivery QC runs on the locked cut.",
};
const PLAN_STAGE = { frames: "frames", motion: "motion", in_between: "motion", voice_scratch: "story", voice_final: "voice", music: "voice" };
const MODEL_SLOTS = {
  frames: { kind: "t2i", label: "Frames model" },
  motion: { kind: "i2v", label: "Motion model (one shot)" },
  in_between: { kind: "flf", label: "In-between model (first-last frame)" },
  voice_scratch: { kind: "tts", label: "Scratch voice model (made at Lock story)" },
  voice_final: { kind: "tts", label: "Final voice model" },
  music: { kind: "music", label: "Music model" },
};
const GATE_SLOTS = { story: ["voice_scratch"], frames: ["frames"], motion: ["motion", "in_between"], finish: ["voice_final", "music"] };
const COPY = {
  story: ["Stage 1 of 4 · Story", "Write the whole story first", "Beats become one row per scene: title, what we see, what moves, narration and duration. Edit inline. Locking the story makes a scratch voice, so the animatic in Frames plays at true length."],
  frames: ["Stage 2 of 4 · Frames", "Every frame, then reconcile", "One start frame per shot, plus an end frame where the motion needs one. Continuous makes shot N's end frame the next shot's start frame. Review it all as an animatic, approve shot by shot, then lock frames."],
  motion: ["Stage 3 of 4 · Motion", "Animate a little at a time", "Animate one shot, one in-between, or every approved shot. Takes stack per shot: pick one, lock it. Nothing reruns without a click; stale items say why."],
  finish: ["Stage 4 of 4 · Voice, edit, delivery", "Final voice, music, edit", "The final narration replaces the scratch voice, music is added, the edit is rebuilt and delivery QC runs. Publishing stays a separate gate (G7)."],
};
export const CONTINUOUS_WHY = "Continuous link: the two shots already share one frame, so there is nothing to bridge.";
const CUT_WHY = "Cut link: set it to In-between in the Frames stage first.";

export const CSS = `
.vs-studio{--vs-bg:var(--ps-bg);--vs-card:var(--ps-card);--vs-text:var(--ps-text);--vs-muted:var(--ps-muted);--vs-border:var(--ps-border);--vs-accent:var(--ps-accent);--vs-on-accent:var(--ps-on-accent);--vs-danger:var(--ps-danger);--vs-success:var(--ps-success);--vs-warning:var(--ps-warning);--vs-info:var(--ps-info);--vs-soft:color-mix(in srgb,var(--vs-accent) 9%,var(--vs-card));--vs-hover:color-mix(in srgb,var(--vs-accent) 5%,var(--vs-card));--vs-shadow:var(--ps-shadow);--vs-serif:'Iowan Old Style','Palatino Linotype','Book Antiqua',Georgia,serif;--vs-mono:ui-monospace,SFMono-Regular,Consolas,'Liberation Mono',monospace;font:14px/1.6 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:var(--vs-text);background:var(--vs-bg);min-height:calc(100vh - 60px);color-scheme:dark}
.vs-studio *,.vs-studio *::before,.vs-studio *::after{box-sizing:border-box}.vs-studio button,.vs-studio input,.vs-studio select,.vs-studio textarea{font:inherit;color:inherit}.vs-studio button{cursor:pointer}.vs-studio button:disabled{cursor:not-allowed;opacity:.55}.vs-studio :focus-visible{outline:2px solid var(--vs-accent);outline-offset:2px}.vs-studio code{font:12px/1.6 var(--vs-mono);overflow-wrap:anywhere}
.vs-kicker{font-size:10px;font-weight:700;letter-spacing:1.4px;text-transform:uppercase;color:var(--vs-muted);margin:0}.vs-muted{color:var(--vs-muted)}.vs-small{font-size:12px}.vs-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap;min-width:0}.vs-between{justify-content:space-between}.vs-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.vs-shell{display:grid;grid-template-columns:254px minmax(0,1fr);align-items:start}.vs-sidebar{position:sticky;top:0;max-height:100vh;display:flex;flex-direction:column;padding:22px 16px 16px;border-right:1px solid var(--vs-border);background:var(--vs-card);overflow-y:auto}.vs-brand{font-weight:650;font-size:17px;letter-spacing:-.5px;margin:0 7px 14px}
.vs-box{border:1px solid var(--vs-border);border-radius:12px;padding:11px;background:var(--vs-bg);margin-bottom:14px;display:grid;gap:6px}.vs-box select,.vs-field select,.vs-field input,.vs-field textarea{width:100%;border:1px solid var(--vs-border);border-radius:8px;background:var(--vs-card);padding:6px 8px;font-size:12px}
.vs-gates{display:grid;gap:4px;margin:4px 0 12px}.vs-gate{display:grid;grid-template-columns:26px minmax(0,1fr) auto;gap:8px;align-items:center;width:100%;min-height:44px;padding:6px 9px;border:1px solid transparent;border-radius:9px;background:transparent;text-align:left;font-size:12px;color:var(--vs-text)}.vs-gate[aria-selected=true]{background:var(--vs-soft);border-color:color-mix(in srgb,var(--vs-accent) 20%,var(--vs-card));font-weight:650}.vs-gate:hover{background:var(--vs-hover)}.vs-gate .num{width:24px;height:24px;border-radius:50%;display:grid;place-items:center;border:1px solid var(--vs-border);font-size:11px;background:var(--vs-card)}.vs-gate.locked .num{background:var(--vs-accent);border-color:var(--vs-accent);color:var(--vs-on-accent)}.vs-gate .sub{display:block;font-size:10px;color:var(--vs-muted);font-weight:400}
.vs-sidefoot{margin-top:auto;border-top:1px solid var(--vs-border);padding:12px 7px 0;font-size:10px;color:var(--vs-muted)}.vs-main{min-width:0}.vs-topbar{min-height:60px;border-bottom:1px solid var(--vs-border);display:flex;align-items:center;justify-content:space-between;gap:12px;padding:8px 26px;flex-wrap:wrap}.vs-content{max-width:1480px;margin:0 auto;padding:22px 26px 40px}.vs-title{font:400 28px/1.25 var(--vs-serif);letter-spacing:-.4px;margin:4px 0 6px}.vs-lede{color:var(--vs-muted);font-size:13px;margin:0 0 14px;max-width:900px}
.vs-card{background:var(--vs-card);border:1px solid var(--vs-border);border-radius:15px;box-shadow:var(--vs-shadow);min-width:0}.vs-badge{display:inline-flex;align-items:center;gap:4px;padding:1px 7px;border:1px solid var(--vs-border);border-radius:6px;font-size:10px;line-height:1.6;font-weight:650;color:var(--vs-muted);white-space:normal;max-width:100%}.vs-badge.ok{color:var(--vs-success);border-color:color-mix(in srgb,var(--vs-success) 25%,var(--vs-card))}.vs-badge.run{color:var(--vs-info);border-color:color-mix(in srgb,var(--vs-info) 28%,var(--vs-card))}.vs-badge.warn{color:var(--vs-warning);background:color-mix(in srgb,var(--vs-warning) 10%,var(--vs-card));border-color:color-mix(in srgb,var(--vs-warning) 30%,var(--vs-card))}.vs-badge.bad{color:var(--vs-danger);border-color:color-mix(in srgb,var(--vs-danger) 25%,var(--vs-card))}.vs-badge.accent{color:var(--vs-accent);background:var(--vs-soft);border-color:transparent}
.vs-btn{min-height:30px;display:inline-flex;align-items:center;justify-content:center;gap:6px;border:1px solid var(--vs-border);border-radius:8px;background:var(--vs-card);padding:4px 10px;font-size:11px;font-weight:650}.vs-btn:hover:not(:disabled){background:var(--vs-hover);border-color:color-mix(in srgb,var(--vs-accent) 45%,var(--vs-border))}.vs-btn.primary{background:var(--vs-accent);border-color:var(--vs-accent);color:var(--vs-on-accent)}.vs-btn[aria-pressed=true]{background:var(--vs-soft);border-color:var(--vs-accent);color:var(--vs-accent)}.vs-segmented{display:inline-flex;border:1px solid var(--vs-border);border-radius:8px;overflow:hidden}.vs-segmented button{border:0;background:var(--vs-card);padding:5px 11px;font-size:11px;font-weight:650;color:var(--vs-muted)}.vs-segmented button[aria-pressed=true]{background:var(--vs-soft);color:var(--vs-accent)}.vs-field{display:grid;gap:3px;font-size:11px;color:var(--vs-muted)}.vs-field textarea{min-height:56px;resize:vertical;color:var(--vs-text)}
.vs-stagehead{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:14px;padding:14px 16px;margin-bottom:14px}.vs-est{border:1px solid var(--vs-border);border-radius:10px;padding:10px 12px;background:var(--vs-bg);font-size:12px;display:grid;gap:6px}.vs-est b{font-variant-numeric:tabular-nums}.vs-changes{margin:4px 0 0;padding-left:16px;font-size:11px}.vs-changes li{color:var(--vs-warning)}.vs-banner{border:1px solid var(--vs-border);border-left:3px solid var(--vs-accent);background:var(--vs-soft);padding:8px 12px;border-radius:9px;font-size:12px}.vs-banner.warn{border-left-color:var(--vs-warning)}.vs-banner.bad{border-left-color:var(--vs-danger)}.vs-live{font-size:12px;color:var(--vs-muted);min-height:18px;margin:0 0 8px}
.vs-act{margin:18px 0 8px;display:flex;align-items:baseline;gap:10px}.vs-act h2{font:400 19px/1.3 var(--vs-serif);margin:0}.vs-board{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:14px}.vs-scene{display:flex;flex-direction:column;overflow:hidden}.vs-scene.is-selected{outline:2px solid var(--vs-accent);outline-offset:2px}.vs-scene-head{padding:10px 13px 0}.vs-scene-head h3{margin:0;font-size:14px;font-weight:650}
.vs-frames{display:grid;grid-template-columns:1fr 1fr;gap:6px;padding:8px 13px 0}.vs-frames.single{grid-template-columns:1fr}.vs-frame{position:relative;aspect-ratio:16/9;background:var(--vs-bg);border:1px solid var(--vs-border);border-radius:8px;overflow:hidden}.vs-frame img,.vs-frame video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}.vs-frame .tag{position:absolute;top:5px;left:5px;background:color-mix(in srgb,var(--ps-card) 78%,transparent);color:var(--ps-text);font-size:10px;padding:1px 6px;border-radius:4px;font-weight:650}.vs-frame .flag{position:absolute;top:5px;right:5px}.vs-frame .empty{position:absolute;inset:6px;border:1px dashed var(--vs-border);border-radius:6px;display:grid;place-items:center;color:var(--vs-muted);font-size:11px;text-align:center;padding:4px}.vs-frame .region{position:absolute;border:2px dashed var(--ps-warning);border-radius:3px;pointer-events:none}.vs-frame.stale{box-shadow:inset 0 0 0 2px var(--vs-warning)}
.vs-scene-body{padding:9px 13px 12px;display:grid;gap:7px}.vs-desc{font-size:12px;margin:0;display:grid;gap:1px}.vs-desc dt{font-size:9px;letter-spacing:1px;text-transform:uppercase;color:var(--vs-muted);font-weight:700;margin-top:3px}.vs-desc dd{margin:0}.vs-line{display:grid;grid-template-columns:54px minmax(0,1fr);gap:8px;align-items:start;font-size:11px;border-top:1px solid var(--vs-border);padding-top:7px}.vs-line .lbl{color:var(--vs-muted);font-weight:700;padding-top:4px}
.vs-takes{display:grid;gap:4px;margin:0;padding:0;list-style:none}.vs-takes li{display:flex;gap:5px;align-items:center;flex-wrap:wrap;border:1px solid var(--vs-border);border-radius:7px;padding:3px 6px}.vs-takes li.picked{border-color:var(--vs-accent)}.vs-actions{display:flex;gap:4px;flex-wrap:wrap}.vs-note{border:1px solid color-mix(in srgb,var(--vs-warning) 30%,var(--vs-border));background:color-mix(in srgb,var(--vs-warning) 7%,var(--vs-card));border-radius:8px;padding:6px 8px;font-size:11px;display:grid;gap:3px}.vs-note.done{opacity:.7}.vs-note .where{font:10px var(--vs-mono);color:var(--vs-muted)}.vs-link{display:grid;gap:5px;margin:0;padding:9px 13px;border-top:1px dashed var(--vs-border);background:var(--vs-bg);font-size:11px}
.vs-strip{display:flex;gap:6px;overflow-x:auto;padding:6px 2px 10px}.vs-cell{flex:none;width:112px;padding:0;border:1px solid var(--vs-border);border-radius:8px;background:var(--vs-card);text-align:left;overflow:hidden}.vs-cell[aria-pressed=true]{outline:2px solid var(--vs-accent);outline-offset:1px}.vs-cell .th{aspect-ratio:16/9;position:relative;background:var(--vs-bg)}.vs-cell .th img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.vs-cell .cap{padding:3px 6px 5px;font-size:10px;display:flex;justify-content:space-between;gap:4px}.vs-joint{flex:none;align-self:center;font-size:11px;color:var(--vs-muted);width:14px;text-align:center}
.vs-timeline{display:flex;align-items:stretch;height:54px;border:1px solid var(--vs-border);border-radius:8px;overflow:hidden;background:var(--vs-bg)}.vs-seg{border:0;border-right:1px solid var(--vs-border);padding:2px 3px;font-size:9px;text-align:left;overflow:hidden;color:var(--vs-text);min-width:0}.vs-seg[aria-pressed=true]{outline:2px solid var(--vs-accent);outline-offset:-2px}.vs-seg.s-ok{background:color-mix(in srgb,var(--vs-success) 16%,var(--vs-card))}.vs-seg.s-stale{background:color-mix(in srgb,var(--vs-warning) 22%,var(--vs-card))}.vs-seg.s-none{background:var(--vs-card)}.vs-mark{flex:none;width:16px;display:grid;place-items:center;font-size:10px;color:var(--vs-muted);background:var(--vs-bg)}.vs-legend{display:flex;gap:12px;flex-wrap:wrap;font-size:11px;color:var(--vs-muted);margin-top:6px}
.vs-panel{border:1px solid var(--vs-border);border-radius:12px;padding:14px;background:var(--vs-card);display:grid;gap:9px;margin-bottom:14px}.vs-panel h2{font:400 20px/1.3 var(--vs-serif);margin:0}.vs-calls{display:grid;gap:6px;margin:0;padding:0;list-style:none}.vs-calls li{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.4fr) minmax(0,1fr);gap:8px;align-items:center;border:1px solid var(--vs-border);border-radius:8px;padding:6px 8px;font-size:12px}.vs-calls input,.vs-panel input,.vs-panel textarea,.vs-panel select{width:100%;border:1px solid var(--vs-border);border-radius:7px;background:var(--vs-bg);padding:5px 7px;font-size:12px}
.vs-draw{position:relative;max-width:480px;aspect-ratio:16/9;border:1px solid var(--vs-border);border-radius:8px;overflow:hidden;background:var(--vs-bg);touch-action:none;cursor:crosshair}.vs-draw img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;pointer-events:none}.vs-draw .region{position:absolute;border:2px dashed var(--ps-warning);border-radius:3px;pointer-events:none}.vs-animatic{display:grid;gap:8px}.vs-animatic .vs-frame{max-width:640px}
@media(max-width:1020px){.vs-shell{grid-template-columns:1fr}.vs-sidebar{position:static;max-height:none}.vs-stagehead{grid-template-columns:1fr}}
`;


const arr = (value) => Array.isArray(value) ? value : [];
const obj = (value) => value && typeof value === "object" && !Array.isArray(value) ? value : {};
const str = (value) => typeof value === "string" ? value : "";
const pad = (value) => String(Number(value) || 0).padStart(2, "0");
const cap = (value) => value.charAt(0).toUpperCase() + value.slice(1);
const pctStyle = (region) => ({ left: region[0] * 100 + "%", top: region[1] * 100 + "%", width: region[2] * 100 + "%", height: region[3] * 100 + "%" });

/** Item ids exactly as contract R29-v1 names them (stale{} keys and the `item` of ops). */
export const itemIds = Object.freeze({
  frame: (frameId) => String(frameId),
  motion: (shotId) => shotId + ".motion",
  voice: (shotId) => shotId + ".voice",
  inBetween: (linkId) => linkId + ".in_between",
});

/** Reads the App Kit ApiError ({status, body: raw response text, message}). */
export function apiFailure(reason) {
  const source = obj(reason);
  let body = source.body;
  if (typeof body === "string") { try { body = JSON.parse(body); } catch { body = {}; } }
  body = obj(body);
  const status = Number(source.status) || 0;
  const message = str(body.detail) || str(body.error) || String((reason && reason.message) || reason || "The request failed.");
  return { status, code: str(body.error), body, message };
}

export function acceptStoryboard(value) {
  const board = obj(obj(value).storyboard);
  if (board.schema !== SCHEMA || !PROJECT_ID.test(str(board.project_id)) || !Number.isInteger(board.revision) || board.revision < 0) {
    throw new Error("The storyboard response was incomplete.");
  }
  return board;
}

export function indexBoard(board) {
  const b = obj(board);
  const scenes = arr(b.scenes).filter((scene) => scene && typeof scene.id === "string");
  const shots = obj(b.shots), frames = obj(b.frames), takes = obj(b.takes);
  const links = arr(b.links).filter((link) => link && typeof link.id === "string");
  const sceneById = new Map(scenes.map((scene) => [scene.id, scene]));
  const order = [];
  for (const scene of scenes) for (const shotId of arr(scene.shot_ids)) if (shots[shotId]) order.push(shotId);
  const grouped = new Set();
  const groups = arr(b.acts).filter((act) => act && typeof act.id === "string").map((act) => {
    const members = arr(act.scene_ids).map((id) => sceneById.get(id)).filter(Boolean);
    members.forEach((scene) => grouped.add(scene.id));
    return { id: act.id, title: str(act.title) || act.id, scenes: members };
  });
  const loose = scenes.filter((scene) => !grouped.has(scene.id));
  if (loose.length) groups.push({ id: "", title: groups.length ? "Not in an act" : "Scenes", scenes: loose });
  return { b, scenes, shots, frames, takes, links, groups, sceneById, order, stale: obj(b.stale), notes: arr(b.notes).filter((note) => note && typeof note.id === "string"), stages: obj(b.stages), models: obj(b.models), canvas: obj(b.canvas) };
}

export function shotLabel(ix, shotId) {
  const shot = obj(ix.shots[shotId]), scene = ix.sceneById.get(shot.scene_id);
  if (!scene) return String(shotId);
  return arr(scene.shot_ids).length > 1 ? pad(scene.number) + String.fromCharCode(97 + (Number(shot.index) || 0)) : pad(scene.number);
}
const linkLabel = (ix, link) => shotLabel(ix, link.from_shot) + "→" + shotLabel(ix, link.to_shot);
const stageState = (ix, stage) => str(obj(ix.stages[stage]).state) || "not_started";
const staleEntry = (ix, item) => (ix.stale[item] && typeof ix.stale[item] === "object" ? ix.stale[item] : null);
const takeOf = (ix, takeId) => (takeId && ix.takes[takeId] && typeof ix.takes[takeId] === "object" ? ix.takes[takeId] : null);
const isActive = (take) => !!take && ACTIVE.has(str(take.status));

export function holderFor(ix, item) {
  if (item.endsWith(".motion")) return obj(obj(ix.shots[item.slice(0, -7)]).motion);
  if (item.endsWith(".voice")) return obj(obj(ix.shots[item.slice(0, -6)]).voice);
  if (item.endsWith(".in_between")) return obj(obj(ix.links.find((link) => link.id === item.slice(0, -11))).in_between);
  return obj(ix.frames[item]);
}
const holderActive = (ix, holder) => arr(holder.take_ids).some((id) => isActive(takeOf(ix, id)));
export const boardHasActiveTakes = (board) => Object.values(obj(obj(board).takes)).some((take) => isActive(obj(take)));

/** Stage-order and lock reasons only; staleness is never decided here. */
export function stageWhy(ix, stage) {
  if (stageState(ix, stage) === "locked") return cap(STAGE_NAME[stage]) + " is locked. Unlock " + STAGE_NAME[stage] + " to change it.";
  const index = STAGE_ORDER.indexOf(stage);
  if (index > 0 && stageState(ix, STAGE_ORDER[index - 1]) !== "locked") return ORDER_WHY[stage];
  return null;
}

export function motionWhy(ix, shotId) {
  const shot = obj(ix.shots[shotId]), motion = obj(shot.motion);
  const why = stageWhy(ix, "motion");
  if (why) return why;
  if (motion.locked) return "This take is locked. Unlock it to animate again.";
  if (!obj(ix.frames[shot.start_frame]).picked || (shot.end_frame && !obj(ix.frames[shot.end_frame]).picked)) return "Frames are missing.";
  if (holderActive(ix, motion)) return "Already generating.";
  return null;
}

export function inBetweenWhy(ix, link) {
  if (link.mode === "continuous") return CONTINUOUS_WHY;
  if (link.mode !== "in_between") return CUT_WHY;
  const why = stageWhy(ix, "motion");
  if (why) return why;
  const bridge = obj(link.in_between);
  if (bridge.locked) return "This take is locked.";
  const from = obj(ix.shots[link.from_shot]);
  if (!from.end_frame || !obj(ix.frames[from.end_frame]).picked) return "Shot " + shotLabel(ix, link.from_shot) + " needs an end frame.";
  if (holderActive(ix, bridge)) return "Already generating.";
  return null;
}

/** Why "Compare models" cannot open for this item yet, or null. Only motion needs a picked start take. */
export function compareWhy(ix, item) {
  if (!String(item).endsWith(".motion")) return null;
  const shot = obj(ix.shots[String(item).slice(0, -7)]);
  const take = takeOf(ix, obj(ix.frames[shot.start_frame]).picked), output = obj(take && take.output);
  return take && take.status === "complete" && typeof take.run_id === "string" && typeof output.path === "string" && typeof output.sha256 === "string"
    ? null : "Pick a start frame take first: the compare starts from it.";
}

/** Prefill for the Compare tab: target, job, the item's own prompt and seed, and (motion) the picked start take. */
export function comparePrefill(ix, item) {
  if (compareWhy(ix, item)) return null;
  const target = { project: str(ix.b.project_id), item: String(item) };
  if (String(item).endsWith(".motion")) {
    const shot = obj(ix.shots[String(item).slice(0, -7)]), scene = obj(ix.sceneById.get(shot.scene_id));
    const take = takeOf(ix, obj(ix.frames[shot.start_frame]).picked), output = obj(take.output);
    const motionTake = takeOf(ix, obj(shot.motion).picked);
    return { target, job: "i2v", prompt: str(scene.what_moves), negative_prompt: "", seed: motionTake && Number.isInteger(motionTake.seed) ? motionTake.seed : null,
      reference: { run_id: take.run_id, path: output.path, sha256: output.sha256 }, referenceBytes: output.bytes,
      referenceLabel: "Start frame " + shot.start_frame + " · take " + take.id };
  }
  const frame = obj(ix.frames[item]);
  return { target, job: "t2i", prompt: str(frame.prompt), negative_prompt: str(frame.negative_prompt),
    seed: Number.isInteger(frame.seed) ? frame.seed : null, reference: null };
}

function sceneItems(ix, scene) {
  const items = [];
  for (const shotId of arr(scene.shot_ids)) {
    const shot = obj(ix.shots[shotId]);
    if (shot.start_frame) items.push(shot.start_frame);
    if (shot.end_frame) items.push(shot.end_frame);
    items.push(itemIds.motion(shotId), itemIds.voice(shotId));
    for (const link of ix.links) if (link.from_shot === shotId) items.push(itemIds.inBetween(link.id));
  }
  return items;
}
const sceneStaleCount = (ix, scene) => sceneItems(ix, scene).filter((item) => staleEntry(ix, item)).length;

export function sceneStatus(ix, scene) {
  if (sceneStaleCount(ix, scene)) return "stale";
  const shots = arr(scene.shot_ids).map((id) => obj(ix.shots[id]));
  if (sceneItems(ix, scene).some((item) => holderActive(ix, holderFor(ix, item)))) return "run";
  const animated = shots.filter((shot) => obj(shot.motion).picked).length;
  return shots.length && animated === shots.length ? "ok" : animated ? "part" : "none";
}
const STATUS_TEXT = { ok: "animated", stale: "stale", run: "generating", part: "part animated", none: "not animated" };
const STATUS_TONE = { ok: "ok", stale: "warn", run: "run", part: "", none: "" };
const linkMark = (link) => (link.mode === "continuous" ? "=" : link.mode === "in_between" ? "↔" : "|");
const linkModeText = (link) => (link.mode === "continuous" ? "continuous" : link.mode === "in_between" ? "in-between" : "cut");

export function formatSeconds(value) {
  const seconds = Math.max(0, Number(value) || 0);
  if (seconds < 90) return Math.round(seconds) + " s";
  const minutes = seconds / 60;
  return minutes < 90 ? Math.round(minutes) + " min" : (minutes / 60).toFixed(1) + " h";
}
function clock(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return "";
  const total = Math.max(0, Math.floor(Number(value)));
  const hours = Math.floor(total / 3600), minutes = Math.floor((total % 3600) / 60), rest = total % 60;
  return hours ? hours + "h " + String(minutes).padStart(2, "0") + "m" : String(minutes).padStart(2, "0") + ":" + String(rest).padStart(2, "0");
}
function takeElapsed(take) {
  if (take.elapsed_s !== null && take.elapsed_s !== undefined) return clock(take.elapsed_s);
  const started = Date.parse(str(take.created_at));
  return isActive(take) && Number.isFinite(started) ? clock((Date.now() - started) / 1000) : "";
}
function costText(cost) {
  const value = obj(cost);
  if (typeof value.amount === "number") return value.amount === 0 ? "$0 (local)" : "$" + value.amount.toFixed(2) + " " + (str(value.currency) || "USD") + (value.quote_required ? " · live quote at launch" : "");
  return value.quote_required ? "quote required at launch" : "not quoted";
}

/** One approval reference per paid call, validated with the page.mjs path rule; there is no approve-all. */
export function planApprovals(plan, references) {
  const out = {};
  for (const row of arr(obj(plan).approvals_required)) {
    const item = str(obj(row).item), provider = str(obj(row).provider);
    if (!item || item in out) throw new Error("Two paid calls name the same item " + (item || "(blank)") + "; one approval cannot be bound to each.");
    if (cloudProviders({ cloud_authority_required: true, cloud_providers: [provider] }) === null) throw new Error("No approval path rule exists for provider " + (provider || "(blank)") + " on " + item + ".");
    const reference = obj(obj(references)[item]);
    try { out[item] = cloudApprovalMap({ [provider]: { path: reference.path, sha256: reference.sha256 } }, [provider])[provider]; }
    catch (reason) { throw new Error(item + ": " + String((reason && reason.message) || reason)); }
  }
  return out;
}

function acceptPlan(value) {
  const plan = obj(value);
  if (typeof plan.plan_sha256 !== "string" || !Number.isInteger(plan.runs) || !Array.isArray(plan.basis) || !Array.isArray(plan.approvals_required)) {
    throw new Error("The estimate response was incomplete.");
  }
  return plan;
}
function acceptSubmission(value) {
  const result = obj(value);
  if (typeof result.batch_id !== "string" || result.status !== "submitted" || !Array.isArray(result.queued)) throw new Error("The generate response was incomplete.");
  return result;
}

const mediaKey = (take) => {
  const output = obj(take && take.output);
  return take && typeof take.run_id === "string" && typeof output.path === "string" && typeof output.sha256 === "string" ? take.run_id + "|" + output.path + "|" + output.sha256 : "";
};

/** Media only through the signed run-media resolver, verified against the take's own receipt. */
export function createMediaStore(getApi, notify) {
  const entries = new Map(), queue = [];
  let alive = true, running = 0;
  function pump() {
    while (alive && running < 3 && queue.length) {
      const job = queue.shift();
      running += 1;
      job().finally(() => { running -= 1; pump(); });
    }
  }
  async function load(take, key) {
    const output = obj(take.output);
    try {
      const query = "?run_id=" + encodeURIComponent(take.run_id) + "&path=" + encodeURIComponent(output.path) + "&sha256=" + encodeURIComponent(output.sha256);
      const preview = await verifiedPreviewBlob(await getApi().get(API + "/media-data" + query), output);
      if (!alive) return;
      entries.set(key, { state: "ready", url: URL.createObjectURL(preview.blob), mime: preview.mime });
    } catch (reason) {
      if (alive) entries.set(key, { state: "error", error: String((reason && reason.message) || reason) });
    }
    if (alive) notify();
  }
  return {
    get(take) {
      const key = mediaKey(take);
      if (!key || take.status !== "complete") return null;
      if (!entries.has(key)) {
        if (!Number.isSafeInteger(obj(take.output).bytes) || obj(take.output).bytes > PREVIEW_LIMIT) {
          entries.set(key, { state: "error", error: "Too large to preview here (over 8 MiB)." });
        } else {
          entries.set(key, { state: "loading" });
          queue.push(() => load(take, key));
          pump();
        }
      }
      return entries.get(key);
    },
    clear() {
      alive = false;
      queue.length = 0;
      for (const entry of entries.values()) if (entry.url) URL.revokeObjectURL(entry.url);
      entries.clear();
    },
  };
}


function StaleBadge({ ix, item }) {
  const entry = staleEntry(ix, item);
  if (!entry) return null;
  return h("span", { className: "vs-badge warn", title: str(entry.reason) }, (entry.locked === true ? "stale · locked" : "stale") + ": " + str(entry.reason));
}

function MediaBody({ ctx, take, alt }) {
  const entry = ctx.media.get(take);
  if (!entry) return h("div", { className: "empty" }, "No preview for this take");
  if (entry.state === "loading") return h("div", { className: "empty" }, "Loading preview…");
  if (entry.state === "error") return h("div", { className: "empty" }, "Preview unavailable: " + entry.error);
  if (entry.mime.startsWith("image/")) return h("img", { src: entry.url, alt });
  if (entry.mime.startsWith("video/")) return h("video", { src: entry.url, controls: true, preload: "metadata", "aria-label": alt });
  return h("audio", { src: entry.url, controls: true, preload: "metadata", "aria-label": alt });
}

function FrameTile({ ctx, frameId, role, extra }) {
  const { ix } = ctx;
  const frame = obj(ix.frames[frameId]), viewing = ctx.viewing[frameId];
  const shown = takeOf(ix, viewing || frame.picked), stale = staleEntry(ix, frameId), generating = holderActive(ix, frame);
  const regions = ix.notes.filter((note) => obj(note.target).item === frameId && note.status !== "resolved" && Array.isArray(note.region) && note.region.length === 4);
  return h("div", { className: "vs-frame" + (stale ? " stale" : ""), role: "group",
    "aria-label": role + " frame " + frameId + (frame.picked ? ", take " + frame.picked : ", not generated") + (stale ? ", stale" : "") + (frame.locked ? ", locked" : "") },
    shown && shown.status === "complete" ? h(MediaBody, { ctx, take: shown, alt: role + " frame " + frameId + ", take " + shown.id })
      : h("div", { className: "empty" }, generating ? "Generating…" : "No frame yet"),
    h("span", { className: "tag" }, role + (extra ? " · " + extra : "") + (frame.locked ? " · locked" : "") + (viewing ? " · showing " + viewing : "")),
    stale ? h("span", { className: "flag vs-badge warn" }, stale.locked === true ? "stale · locked" : "stale") : null,
    ...regions.map((note) => h("span", { key: note.id, className: "region", style: pctStyle(note.region), title: "Note " + note.id })));
}

function TakeList({ ctx, item, holder, label, why }) {
  const { ix, act, viewing, busy } = ctx;
  const ids = arr(holder.take_ids);
  if (!ids.length) return h("span", { className: "vs-small vs-muted" }, "No takes yet");
  const blocked = why || (holder.locked ? cap(label) + " is locked. Unlock it to pick another take." : null);
  return h("ul", { className: "vs-takes", "aria-label": label + " takes" }, ...ids.map((takeId) => {
    const take = takeOf(ix, takeId), picked = holder.picked === takeId;
    if (!take) return h("li", { key: takeId }, h("b", null, "Take " + takeId), h("span", { className: "vs-badge" }, (picked ? "picked · " : "") + "details not in this board"));
    const status = str(take.status) || "unknown", progress = obj(take.progress), time = takeElapsed(take);
    const tone = status === "complete" ? "ok" : status === "failed" ? "bad" : ACTIVE.has(status) ? "run" : "";
    const stepped = ACTIVE.has(status) && Number.isInteger(progress.step) && Number.isInteger(progress.steps) && progress.steps > 0;
    return h("li", { key: takeId, className: picked ? "picked" : "" },
      h("b", null, "Take " + takeId),
      h("span", { className: "vs-badge " + tone }, status),
      picked ? h("span", { className: "vs-badge accent" }, holder.locked ? "picked · locked" : "picked") : null,
      stepped ? h("span", { className: "vs-small" }, "step " + progress.step + "/" + progress.steps) : null,
      time ? h("span", { className: "vs-small vs-muted" }, (ACTIVE.has(status) ? "elapsed " : "took ") + time) : null,
      status === "failed" ? h("span", { className: "vs-small", role: "status" }, "Failed: " + (str(take.failure) ? redactFailureDetail(take.failure).slice(0, 200) : "no reason recorded.")) : null,
      str(take.prompt_delta) ? h("span", { className: "vs-small vs-muted" }, "Prompt delta: " + take.prompt_delta) : null,
      status === "complete" && mediaKey(take) ? h("button", { type: "button", className: "vs-btn", "aria-pressed": String(viewing[item] === takeId),
        "aria-label": "Show take " + takeId + " for " + label, onClick: () => act.view(item, viewing[item] === takeId ? null : takeId) }, "Show") : null,
      status === "complete" && !picked ? h("button", { type: "button", className: "vs-btn primary", disabled: !!blocked || busy, title: blocked || "",
        "data-run-control": "", "aria-label": "Pick take " + takeId + " for " + label, onClick: () => act.pick(item, takeId) }, "Pick") : null);
  }));
}

function LockButton({ ctx, item, holder, label, why }) {
  return h("button", { type: "button", className: "vs-btn", "aria-pressed": String(!!holder.locked), disabled: !holder.picked || !!why || ctx.busy, title: why || "",
    "data-run-control": "", "aria-label": (holder.locked ? "Unlock " : "Lock ") + label, onClick: () => ctx.act.lock(item, !holder.locked) }, holder.locked ? "Unlock" : "Lock");
}

function ViewedMedia({ ctx, item, label }) {
  const take = takeOf(ctx.ix, ctx.viewing[item]);
  if (!take) return null;
  return h("div", { className: "vs-frame" }, h(MediaBody, { ctx, take, alt: label + ", take " + take.id }), h("span", { className: "tag" }, "showing " + take.id));
}

/** A lock reason only: these edits are refused by the server only when the stage itself is locked. */
const lockWhy = (ix, stage) => (stageState(ix, stage) === "locked" ? stageWhy(ix, stage) : null);
const FRAME_FIELDS = [["prompt", "prompt", "area"], ["negative_prompt", "negative prompt", "area"], ["seed", "seed", "number"]];

function FrameFields({ ctx, frameId, shotId, which }) {
  const { ix, act } = ctx;
  const frame = obj(ix.frames[frameId]), why = lockWhy(ix, "frames");
  if (why) {
    return h("span", { className: "vs-small vs-muted" }, "Frame " + frameId + " prompt: " + (str(frame.prompt) || "(none)") + " · negative: "
      + (str(frame.negative_prompt) || "(none)") + " · seed " + (Number.isInteger(frame.seed) ? frame.seed : "—") + " · " + why);
  }
  return h("details", { className: "vs-small" }, h("summary", null, "Edit frame " + frameId + " prompt, negative prompt and seed"),
    ...FRAME_FIELDS.map(([field, text, kind]) => {
      const id = "sb-fr-" + field + "-" + frameId + "-" + shotId + "-" + which;
      const value = field === "seed" ? (Number.isInteger(frame.seed) ? String(frame.seed) : "") : str(frame[field]);
      const props = { id, key: id + ":" + value, defaultValue: value, readOnly: ctx.busy, onBlur: (event) => act.setFrame(frameId, field, event.target.value) };
      return h("label", { key: field, className: "vs-field", htmlFor: id }, "Frame " + frameId + " " + text,
        kind === "area" ? h("textarea", { ...props, rows: 2, maxLength: EDIT_TEXT_LIMIT }) : h("input", { ...props, type: "number", step: "1", min: "0" }));
    }));
}

function InBetweenFields({ ctx, link, label }) {
  const { ix, act } = ctx;
  const bridge = obj(link.in_between), why = lockWhy(ix, "motion");
  if (why) {
    return h("span", { id: "sb-ib-readonly-" + link.id, className: "vs-small vs-muted" }, "In-between prompt: " + (str(bridge.prompt) || "(none)") + " · "
      + (Number(bridge.duration_s) || 0).toFixed(1) + " s · " + why);
  }
  return h("div", { style: { display: "grid", gap: "5px" } },
    str(bridge.prompt).trim() ? null : h("span", { id: "sb-ib-empty-" + link.id, className: "vs-badge warn" }, "No prompt yet: the planner skips this in-between until it has one."),
    ...[["prompt", "prompt", "area"], ["duration_s", "duration (seconds)", "number"]].map(([field, text, kind]) => {
      const id = "sb-ib-" + field + "-" + link.id, value = field === "duration_s" ? String(bridge.duration_s ?? "") : str(bridge.prompt);
      const props = { id, key: id + ":" + value, defaultValue: value, readOnly: ctx.busy, onBlur: (event) => act.setInBetween(link.id, field, event.target.value) };
      return h("label", { key: field, className: "vs-field", htmlFor: id }, "In-between " + label + " " + text,
        kind === "area" ? h("textarea", { ...props, rows: 2, maxLength: EDIT_TEXT_LIMIT }) : h("input", { ...props, type: "number", step: "0.1", min: "0.1" }));
    }));
}

function FramesLine({ ctx, shot, which }) {
  const { ix, act, busy } = ctx;
  const frameId = which === "start" ? shot.start_frame : shot.end_frame, frame = obj(ix.frames[frameId]);
  const why = stageWhy(ix, "frames"), label = which + " frame " + frameId, used = arr(frame.used_by);
  const target = { scene: shot.scene_id, shot: shot.id, stage: "frames", item: frameId, take: frame.picked || null };
  return h("div", { className: "vs-line" },
    h("span", { className: "lbl" }, which === "start" ? "Start" : "End"),
    h("div", { style: { display: "grid", gap: "5px" } },
      used.length > 1 ? h("span", { className: "vs-small vs-muted" }, "Shared frame (Continuous): used by " + used.join(" and ")) : null,
      h(TakeList, { ctx, item: frameId, holder: frame, label, why }),
      h(FrameFields, { ctx, frameId, shotId: shot.id, which }),
      h("div", { className: "vs-actions" },
        h("button", { type: "button", className: "vs-btn", disabled: !!why || !!frame.locked || busy, title: why || (frame.locked ? "Frame is locked. Unlock it to retake." : ""),
          "data-run-control": "", "aria-label": "Retake " + label, onClick: () => act.retake(frameId, label) }, "Retake"),
        h("button", { type: "button", className: "vs-btn", disabled: busy, "aria-label": "Fix here on " + label, onClick: () => act.openFix(target, label) }, "Fix here"),
        h("button", { type: "button", className: "vs-btn", disabled: busy, "aria-label": "Compare models for " + label, onClick: () => act.compare(frameId) }, "Compare models"),
        h(LockButton, { ctx, item: frameId, holder: frame, label, why }),
        h(StaleBadge, { ix, item: frameId }))));
}

/** R31 T6 (S7 F15): a shot's asset chips, joined with the Assets library rows (GET /studio/assets).
 * `on` is the per-shot reference switch (F28): on = the asset's image is meant for the reference input,
 * off = text only. Both carry the asset's guidelines into the still's prompt. */
export function shotAssetChips(shot, library) {
  const rows = new Map(arr(library).filter((row) => row && typeof row.id === "string").map((row) => [row.id, row]));
  return arr(obj(shot).assets).map((chip) => {
    const id = str(obj(chip).asset), row = rows.get(id);
    return { asset: id, tag: "@" + id, name: row ? str(row.name) : "", kind: row ? str(row.kind) : "", on: obj(chip).use === "reference", missing: !row };
  });
}

export const boardHasShotAssets = (board) => Object.values(obj(obj(board).shots)).some((shot) => arr(obj(shot).assets).length > 0);

function ShotAssets({ ctx, shot }) {
  const { ix, act, busy } = ctx;
  const loaded = Array.isArray(ctx.assets), library = arr(ctx.assets), chips = shotAssetChips(shot, library);
  const why = stageWhy(ix, "frames"), label = shotLabel(ix, shot.id), selectId = "sb-asset-" + shot.id;
  const free = library.filter((row) => !chips.some((chip) => chip.asset === row.id));
  const onTitle = "On: the asset's image is meant for the reference input; its guidelines join the still's prompt.";
  const offTitle = "Off: text only; the asset's guidelines join the still's prompt.";
  return h("div", { className: "vs-line vs-assets", role: "group", "aria-label": "Assets on shot " + label },
    h("span", { className: "lbl" }, "Assets"),
    h("div", { style: { display: "grid", gap: "5px" } },
      chips.length ? h("div", { className: "vs-row" }, ...chips.map((chip) => h("span", { key: chip.asset, className: "vs-chip" + (chip.on ? " on" : "") },
        h("b", null, chip.tag),
        chip.missing ? h("span", { className: "vs-badge warn" }, "not in the asset library") : h("span", { className: "vs-small vs-muted" }, chip.name + " · " + chip.kind),
        h("button", { type: "button", className: "vs-btn", "data-run-control": "", "aria-pressed": String(chip.on), disabled: !!why || busy || chip.missing,
          title: why || (chip.missing ? "This asset is no longer in configs/assets." : chip.on ? onTitle : offTitle),
          "aria-label": "Reference " + chip.tag + " on shot " + label, onClick: () => act.setShotAsset(shot.id, chip.asset, chip.on ? "prompt" : "reference") },
          chip.on ? "Reference on" : "Reference off"),
        h("button", { type: "button", className: "vs-btn", "data-run-control": "", disabled: !!why || busy, title: why || "",
          "aria-label": "Remove " + chip.tag + " from shot " + label, onClick: () => act.setShotAsset(shot.id, chip.asset, "none") }, "Remove"))))
        : h("span", { className: "vs-small vs-muted" }, "No assets on this shot."),
      !loaded ? h("div", { className: "vs-row" }, h("button", { type: "button", className: "vs-btn", disabled: busy, "aria-label": "Show assets to add to shot " + label,
        onClick: () => act.loadAssets() }, "Add an asset")) : null,
      loaded && !library.length ? h("span", { className: "vs-small vs-muted" }, "No assets in configs/assets yet.") : null,
      free.length ? h("label", { className: "vs-field", htmlFor: selectId }, "Add an asset to shot " + label + " (text only until you turn its reference on)",
        h("select", { id: selectId, "data-run-control": "", value: "", disabled: !!why || busy, title: why || "",
          onChange: (event) => { const id = str(event.target.value); if (id) act.setShotAsset(shot.id, id, "prompt"); } },
          h("option", { value: "" }, "Choose an asset"),
          ...free.map((row) => h("option", { key: row.id, value: row.id }, "@" + row.id + " · " + str(row.name) + " (" + str(row.kind) + ")")))) : null,
      why ? h("span", { className: "vs-small vs-muted" }, why) : null));
}

function MotionLine({ ctx, shot }) {
  const { ix, act, busy } = ctx;
  const item = itemIds.motion(shot.id), motion = obj(shot.motion), label = "motion " + shotLabel(ix, shot.id);
  const block = motionWhy(ix, shot.id), generating = holderActive(ix, motion), picked = takeOf(ix, motion.picked);
  const target = { scene: shot.scene_id, shot: shot.id, stage: "motion", item, take: motion.picked || null };
  return h("div", { className: "vs-line" },
    h("span", { className: "lbl" }, "Motion"),
    h("div", { style: { display: "grid", gap: "5px" } },
      h("div", { className: "vs-row" },
        h("span", { className: "vs-badge " + (generating ? "run" : motion.picked ? "ok" : "") }, generating ? "generating" : motion.picked ? "take " + motion.picked + " picked" : "not animated"),
        h("span", { className: "vs-badge" }, shot.end_frame ? "first-last frame" : "image to video"),
        h("span", { className: "vs-badge " + (shot.approved ? "ok" : "") }, shot.approved ? "approved" : "not approved"),
        h(StaleBadge, { ix, item })),
      h(TakeList, { ctx, item, holder: motion, label, why: stageWhy(ix, "motion") }),
      h(ViewedMedia, { ctx, item, label }),
      h("div", { className: "vs-actions" },
        h("button", { type: "button", className: "vs-btn primary", disabled: !!block || busy, title: block || "", "aria-describedby": block ? "why-" + item : undefined,
          "data-run-control": "", "aria-label": (picked ? "Animate again " : "Animate ") + "shot " + shotLabel(ix, shot.id), onClick: () => act.animateShot(shot.id) }, picked ? "Animate again" : "Animate"),
        arr(motion.take_ids).length ? h("button", { "data-run-control": "", type: "button", className: "vs-btn", disabled: !!block || busy, title: block || "", "aria-label": "Retake " + label, onClick: () => act.retake(item, label) }, "Retake") : null,
        h("button", { type: "button", className: "vs-btn", disabled: !motion.picked || busy, "aria-label": "Fix here on " + label, onClick: () => act.openFix(target, label) }, "Fix here"),
        h("button", { type: "button", className: "vs-btn", disabled: !!compareWhy(ix, item) || busy, title: compareWhy(ix, item) || "",
          "aria-label": "Compare models for " + label, onClick: () => act.compare(item) }, "Compare models"),
        h(LockButton, { ctx, item, holder: motion, label, why: stageWhy(ix, "motion") })),
      block ? h("span", { id: "why-" + item, className: "vs-small vs-muted" }, block) : null));
}

function VoiceLine({ ctx, shot }) {
  const { ix } = ctx;
  const item = itemIds.voice(shot.id), voice = obj(shot.voice), label = "voice " + shotLabel(ix, shot.id);
  const kinds = [...new Set(arr(voice.take_ids).map((id) => str(obj(takeOf(ix, id)).kind)).filter(Boolean))];
  return h("div", { className: "vs-line" },
    h("span", { className: "lbl" }, "Voice"),
    h("div", { style: { display: "grid", gap: "5px" } },
      h("div", { className: "vs-row" }, ...kinds.map((kind) => h("span", { key: kind, className: "vs-badge" }, kind === "voice_scratch" ? "scratch voice" : "final voice")), h(StaleBadge, { ix, item })),
      h(TakeList, { ctx, item, holder: voice, label, why: stageWhy(ix, "voice") }),
      h(ViewedMedia, { ctx, item, label }),
      h("div", { className: "vs-actions" }, h(LockButton, { ctx, item, holder: voice, label, why: stageWhy(ix, "voice") }))));
}

function LinkBlock({ ctx, link }) {
  const { ix, act, gate, busy } = ctx;
  const a = shotLabel(ix, link.from_shot), z = shotLabel(ix, link.to_shot), why = stageWhy(ix, "frames");
  const item = itemIds.inBetween(link.id), bridge = obj(link.in_between), label = "in-between " + a + "→" + z;
  const box = [
    h("div", { key: "head", className: "vs-row vs-between" }, h("b", null, "Link " + a + " → " + z),
      h("span", { className: "vs-badge " + (link.mode === "continuous" ? "accent" : link.mode === "in_between" ? "run" : "") }, linkModeText(link))),
    h("div", { key: "modes", className: "vs-segmented", role: "group", "aria-label": "Link " + a + " to " + z + " mode" },
      ...[["cut", "Cut"], ["continuous", "Continuous"], ["in_between", "In-between"]].map(([mode, text]) => h("button", { key: mode, "data-run-control": "", type: "button",
        "aria-pressed": String(link.mode === mode), disabled: !!why || busy, title: why || "", onClick: () => act.setLinkMode(link.id, mode) }, text))),
  ];
  if (gate === "frames" && why) box.push(h("span", { key: "why", className: "vs-small vs-muted" }, why + " Link modes are a Frames-stage decision."));
  if (link.mode === "in_between") box.push(h(InBetweenFields, { key: "ib", ctx, link, label: a + "→" + z }));
  if (gate === "motion") {
    const reason = inBetweenWhy(ix, link);
    box.push(h("div", { key: "go", className: "vs-row" },
      h("button", { type: "button", className: "vs-btn", disabled: !!reason || busy, title: reason || "", "aria-describedby": reason ? "why-" + item : undefined,
        "data-run-control": "", onClick: () => act.animateLink(link) }, "Animate in-between " + a + "→" + z),
      h(StaleBadge, { ix, item })));
    if (reason) box.push(h("span", { key: "reason", id: "why-" + item, className: "vs-small vs-muted" }, reason));
    if (link.mode === "in_between") {
      const target = { scene: obj(ix.shots[link.from_shot]).scene_id, shot: link.from_shot, stage: "motion", item, take: bridge.picked || null };
      box.push(h(TakeList, { key: "takes", ctx, item, holder: bridge, label, why: stageWhy(ix, "motion") }), h(ViewedMedia, { key: "media", ctx, item, label }),
        h("div", { key: "acts", className: "vs-actions" },
          h(LockButton, { ctx, item, holder: bridge, label, why: stageWhy(ix, "motion") }),
          arr(bridge.take_ids).length ? h("button", { "data-run-control": "", type: "button", className: "vs-btn", disabled: !!reason || busy, "aria-label": "Retake " + label, onClick: () => act.retake(item, label) }, "Retake") : null,
          h("button", { type: "button", className: "vs-btn", disabled: !bridge.picked || busy, "aria-label": "Fix here on " + label, onClick: () => act.openFix(target, label) }, "Fix here")));
    }
  }
  return h("div", { className: "vs-link", role: "group", "aria-label": "Link " + a + " to " + z }, ...box);
}

const NOTE_ORDER = { open: 0, applied: 1, resolved: 2 };
function NotesList({ ctx, scene }) {
  const { ix, act, busy } = ctx;
  const notes = ix.notes.filter((note) => obj(note.target).scene === scene.id).sort((x, y) => (NOTE_ORDER[x.status] ?? 3) - (NOTE_ORDER[y.status] ?? 3));
  if (!notes.length) return null;
  return h("div", { style: { display: "grid", gap: "5px" }, "aria-label": "Notes on scene " + pad(scene.number) }, ...notes.map((note) => {
    const target = obj(note.target), status = str(note.status);
    const where = [note.id, "scene " + target.scene, str(target.stage), str(target.item)];
    if (target.take) where.push("take " + target.take);
    if (typeof note.time_s === "number") where.push("at " + note.time_s + " s");
    if (Array.isArray(note.region)) where.push("region box");
    const badge = status === "open" ? "open · next retake prompt delta" : status === "applied" ? "applied in take " + (str(note.applied_in_take) || "?") : status === "resolved" ? "resolved" : status;
    return h("div", { key: note.id, className: "vs-note" + (status === "resolved" ? " done" : "") },
      h("span", { className: "where" }, where.join(" · ")),
      h("span", null, str(note.text)),
      h("div", { className: "vs-row vs-between" },
        h("span", { className: "vs-badge " + (status === "open" ? "warn" : "ok") }, badge),
        status === "open" || status === "applied" ? h("button", { "data-run-control": "", type: "button", className: "vs-btn", disabled: busy, "aria-label": "Resolve note " + note.id, onClick: () => act.resolveNote(note.id) }, "Resolve") : null));
  }));
}

const STORY_FIELDS = [["title", "Title", "input"], ["description", "Scene (what we see)", "area"], ["what_moves", "What moves", "area"], ["narration", "Narration", "area"], ["duration_s", "Seconds", "number"]];
function StoryFields({ ctx, scene }) {
  const { ix, act } = ctx;
  const why = stageWhy(ix, "story");
  if (why) {
    return h("dl", { className: "vs-desc" }, h("dt", null, "Scene"), h("dd", null, str(scene.description)), h("dt", null, "What moves"), h("dd", null, str(scene.what_moves)),
      h("dt", null, "Narration"), h("dd", null, str(scene.narration)));
  }
  return h("div", { style: { display: "grid", gap: "6px" } }, ...STORY_FIELDS.map(([field, text, kind]) => {
    const id = "sb-" + field + "-" + scene.id, value = field === "duration_s" ? String(scene.duration_s ?? "") : str(scene[field]);
    const props = { id, key: id + ":" + value, defaultValue: value, readOnly: ctx.busy, onBlur: (event) => act.setScene(scene, field, event.target.value) };
    const control = kind === "area" ? h("textarea", { ...props, rows: 2 })
      : h("input", { ...props, type: kind === "number" ? "number" : "text", step: kind === "number" ? "0.1" : undefined, min: kind === "number" ? "0.1" : undefined, maxLength: field === "title" ? TITLE_LIMIT : undefined });
    return h("label", { key: field, className: "vs-field", htmlFor: id }, "Scene " + pad(scene.number) + " " + text.toLowerCase(), control);
  }));
}

function SceneCard({ ctx, scene }) {
  const { ix, act, gate, busy } = ctx;
  const selected = ctx.selected === scene.id;
  const shots = arr(scene.shot_ids).filter((id) => ix.shots[id]);
  const openNotes = ix.notes.filter((note) => obj(note.target).scene === scene.id && note.status === "open").length;
  const staleCount = sceneStaleCount(ix, scene);
  const parts = [h("div", { key: "head", className: "vs-scene-head vs-row vs-between" },
    h("h3", { id: "h-" + scene.id }, pad(scene.number) + " · " + str(scene.title)),
    h("span", { className: "vs-row" },
      shots.length > 1 ? h("span", { className: "vs-badge" }, shots.length + " shots") : null,
      openNotes ? h("span", { className: "vs-badge warn" }, openNotes + " open note" + (openNotes > 1 ? "s" : "")) : null,
      staleCount ? h("span", { className: "vs-badge warn" }, staleCount + " stale") : null,
      h("span", { className: "vs-badge" }, (Number(scene.duration_s) || 0).toFixed(1) + " s")))];
  for (const shotId of shots) {
    const shot = obj(ix.shots[shotId]);
    if (shots.length > 1) parts.push(h("p", { key: "k-" + shotId, className: "vs-kicker", style: { padding: "8px 13px 0" } }, "Shot " + shotLabel(ix, shotId)));
    if (gate !== "story") {
      const tiles = [h(FrameTile, { key: "start", ctx, frameId: shot.start_frame, role: "Start", extra: arr(obj(ix.frames[shot.start_frame]).used_by).length > 1 ? "shared" : "" })];
      if (shot.end_frame) tiles.push(h(FrameTile, { key: "end", ctx, frameId: shot.end_frame, role: "End", extra: arr(obj(ix.frames[shot.end_frame]).used_by).length > 1 ? "next start" : "" }));
      parts.push(h("div", { key: "f-" + shotId, className: "vs-frames" + (shot.end_frame ? "" : " single") }, ...tiles));
    }
    const body = [];
    if (gate === "story") {
      const why = stageWhy(ix, "story");
      body.push(h("div", { key: "split", className: "vs-row" }, h("button", { type: "button", className: "vs-btn", disabled: !!why || busy, title: why || "",
        "data-run-control": "", "aria-label": "Split shot " + shotLabel(ix, shotId) + " into shots", onClick: () => act.splitShot(shotId) }, "Split into shots")));
    } else if (gate === "frames") {
      body.push(h(FramesLine, { key: "start", ctx, shot, which: "start" }));
      if (shot.end_frame) body.push(h(FramesLine, { key: "end", ctx, shot, which: "end" }));
      body.push(h(ShotAssets, { key: "assets", ctx, shot }));
      const why = stageState(ix, "motion") === "locked" ? "Motion is locked. Unlock motion to change approvals." : null;
      body.push(h("div", { key: "approve", className: "vs-row" },
        h("button", { type: "button", className: "vs-btn", "aria-pressed": String(!!shot.approved), disabled: !!why || busy, title: why || "",
          "data-run-control": "", "aria-label": (shot.approved ? "Remove approval for shot " : "Approve shot ") + shotLabel(ix, shotId), onClick: () => act.approve(shotId, !shot.approved) }, shot.approved ? "Approved" : "Approve"),
        h("span", { className: "vs-small vs-muted" }, "Approve after the animatic; \"Animate all approved\" uses it.")));
    } else if (gate === "motion") body.push(h(MotionLine, { key: "motion", ctx, shot }));
    else body.push(h(VoiceLine, { key: "voice", ctx, shot }));
    parts.push(h("div", { key: "b-" + shotId, className: "vs-scene-body" }, ...body));
    const inner = ix.links.find((link) => link.from_shot === shotId && obj(ix.shots[link.to_shot]).scene_id === scene.id);
    if (inner && (gate === "frames" || gate === "motion")) parts.push(h(LinkBlock, { key: "l-" + inner.id, ctx, link: inner }));
  }
  const tail = [h(StoryFields, { key: "story", ctx, scene })];
  if (gate === "story") {
    const target = { scene: scene.id, shot: null, stage: "story", item: scene.id, take: null };
    tail.push(h("div", { key: "fix", className: "vs-row" }, h("button", { type: "button", className: "vs-btn", disabled: busy, "aria-label": "Fix here on scene " + pad(scene.number) + " text",
      onClick: () => act.openFix(target, "scene " + pad(scene.number) + " text") }, "Fix here")));
  }
  tail.push(h(NotesList, { key: "notes", ctx, scene }));
  parts.push(h("div", { key: "tail", className: "vs-scene-body" }, ...tail));
  const out = ix.links.find((link) => link.from_shot === shots[shots.length - 1] && obj(ix.shots[link.to_shot]).scene_id !== scene.id);
  if (out && (gate === "frames" || gate === "motion")) parts.push(h(LinkBlock, { key: "l-" + out.id, ctx, link: out }));
  return h("article", { className: "vs-card vs-scene" + (selected ? " is-selected" : ""), "aria-labelledby": "h-" + scene.id, "aria-current": selected ? "true" : undefined,
    tabIndex: selected ? 0 : -1, "data-scene": scene.id, onKeyDown: ctx.onArrow, onClick: () => { if (!selected) act.select(scene.id); } }, ...parts);
}


function Thumb({ ctx, take, alt }) {
  if (!take || take.status !== "complete") return null;
  const entry = ctx.media.get(take);
  return entry && entry.state === "ready" && entry.mime.startsWith("image/") ? h("img", { src: entry.url, alt }) : null;
}

function BoardView({ ctx }) {
  const out = [];
  for (const group of ctx.ix.groups) {
    out.push(h("div", { key: "a-" + group.id, className: "vs-act" }, h("h2", null, group.title), h("span", { className: "vs-small vs-muted" }, group.scenes.length + " scenes")));
    out.push(h("div", { key: "g-" + group.id, className: "vs-board" }, ...group.scenes.map((scene) => h(SceneCard, { key: scene.id, ctx, scene }))));
  }
  return h("div", { "aria-label": "Board" }, ...out);
}

function FilmstripView({ ctx }) {
  const { ix } = ctx, out = [];
  for (const group of ix.groups) {
    const items = [];
    group.scenes.forEach((scene, position) => {
      const status = sceneStatus(ix, scene), shotIds = arr(scene.shot_ids), first = obj(ix.shots[shotIds[0]]);
      const selected = ctx.selected === scene.id;
      items.push(h("button", { key: scene.id, type: "button", className: "vs-cell", "data-scene": scene.id, "aria-pressed": String(selected), tabIndex: selected ? 0 : -1,
        "aria-label": "Scene " + pad(scene.number) + ", " + str(scene.title) + ", " + STATUS_TEXT[status], onClick: () => ctx.act.select(scene.id), onKeyDown: ctx.onArrow },
        h("div", { className: "th" }, h(Thumb, { ctx, take: takeOf(ix, obj(ix.frames[first.start_frame]).picked), alt: "" })),
        h("span", { className: "cap" }, h("span", null, pad(scene.number)), h("span", { className: "vs-badge " + STATUS_TONE[status] }, STATUS_TEXT[status]))));
      const link = ix.links.find((item) => item.from_shot === shotIds[shotIds.length - 1]);
      if (link && position < group.scenes.length - 1) items.push(h("span", { key: "j-" + link.id, className: "vs-joint", title: linkModeText(link), "aria-label": "link " + linkModeText(link) }, linkMark(link)));
    });
    out.push(h("div", { key: "a-" + group.id, className: "vs-act" }, h("h2", null, group.title), h("span", { className: "vs-small vs-muted" }, group.scenes.length + " scenes")));
    out.push(h("div", { key: "s-" + group.id, className: "vs-strip", role: "group", "aria-label": group.title + " filmstrip" }, ...items));
  }
  return h("div", { "aria-label": "Filmstrip" }, ...out);
}

function shotStatus(ix, shot) {
  const items = [shot.start_frame, shot.end_frame, itemIds.motion(shot.id), itemIds.voice(shot.id)].filter(Boolean);
  if (items.some((item) => staleEntry(ix, item))) return "stale";
  if (items.some((item) => holderActive(ix, holderFor(ix, item)))) return "run";
  return obj(shot.motion).picked ? "ok" : "none";
}

function TimelineView({ ctx }) {
  const { ix } = ctx, out = [];
  for (const group of ix.groups) {
    const shotIds = group.scenes.flatMap((scene) => arr(scene.shot_ids).filter((id) => ix.shots[id]));
    const pieces = [];
    let total = 0;
    shotIds.forEach((shotId, position) => {
      const shot = obj(ix.shots[shotId]), scene = ix.sceneById.get(shot.scene_id) || {};
      const seconds = Number(shot.duration_s) || Number(scene.duration_s) || 0, status = shotStatus(ix, shot), selected = ctx.selected === scene.id;
      total += seconds;
      pieces.push(h("button", { key: shotId, type: "button", className: "vs-seg " + (status === "stale" ? "s-stale" : status === "ok" ? "s-ok" : "s-none"), "data-scene": scene.id,
        "aria-pressed": String(selected), tabIndex: selected && arr(scene.shot_ids)[0] === shotId ? 0 : -1, style: { flex: seconds.toFixed(3) + " 1 0" },
        "aria-label": "Shot " + shotLabel(ix, shotId) + ", " + seconds.toFixed(1) + " seconds, " + STATUS_TEXT[status], onClick: () => ctx.act.select(scene.id), onKeyDown: ctx.onArrow },
        shotLabel(ix, shotId)));
      const next = shotIds[position + 1], link = next ? ix.links.find((item) => item.from_shot === shotId && item.to_shot === next) : null;
      if (link) pieces.push(h("span", { key: "m-" + link.id, className: "vs-mark", title: "Link " + linkLabel(ix, link) + ": " + linkModeText(link), "aria-label": "link " + linkModeText(link) }, linkMark(link)));
    });
    out.push(h("div", { key: "a-" + group.id, className: "vs-act" }, h("h2", null, group.title), h("span", { className: "vs-small vs-muted" }, total.toFixed(1) + " s")));
    out.push(h("div", { key: "t-" + group.id, className: "vs-timeline", role: "group", "aria-label": group.title + " timeline" }, ...pieces));
  }
  out.push(h("div", { key: "legend", className: "vs-legend" }, h("span", null, "Width follows duration."), h("span", null, "| cut · = continuous · ↔ in-between"),
    h("span", null, "Green = animated · amber = stale · plain = not animated"), h("span", null, "Arrow keys, Home and End move the selection.")));
  return h("div", { "aria-label": "Timeline" }, ...out);
}

const PLAN_TITLE = { frames: "Frames", motion: "Motion", in_between: "In-between", voice_scratch: "Scratch voice", voice_final: "Final voice", music: "Music" };
function EstimatePanel({ ctx, estimate, onRef, onStart, onCancel }) {
  const { busy } = ctx;
  let valid = true, error = "";
  try { estimate.parts.forEach((part) => planApprovals(part.plan, estimate.refs)); } catch (reason) { valid = false; error = String((reason && reason.message) || reason); }
  const typed = Object.values(estimate.refs).some((ref) => str(obj(ref).path) || str(obj(ref).sha256));
  const nothing = estimate.parts.every((part) => !part.plan.runs);
  const sections = estimate.parts.map((part, index) => {
    const plan = part.plan, rows = arr(plan.approvals_required), seconds = obj(plan.seconds);
    return h("section", { key: part.stage + index, "aria-label": PLAN_TITLE[part.stage] + " estimate", style: { display: "grid", gap: "6px" } },
      h("p", { className: "vs-kicker" }, PLAN_TITLE[part.stage] + (part.scope.length ? " · " + part.scope.join(", ") : " · every eligible item")),
      h("div", { className: "vs-row" },
        h("span", null, "Runs: ", h("b", null, String(plan.runs))),
        h("span", null, "Nodes: ", h("b", null, String(Number(plan.nodes) || 0))),
        h("span", null, "Time: ", h("b", null, formatSeconds(seconds.low) + "–" + formatSeconds(seconds.high))),
        h("span", null, "Cost: ", h("b", null, costText(plan.cost)))),
      arr(plan.chunks).length ? h("ul", { className: "vs-small vs-muted", "aria-label": "Runs this batch compiles to" }, ...arr(plan.chunks).map((chunk) =>
        h("li", { key: String(obj(chunk).index) }, "Run " + (Number(obj(chunk).index) + 1) + " · " + (Number(obj(chunk).nodes) || 0) + " nodes · " + arr(obj(chunk).items).join(", ")))) : null,
      h("div", { className: "vs-small" }, h("b", null, "Basis"), h("ul", { "aria-label": "Estimate basis" }, ...arr(plan.basis).map((line, at) => h("li", { key: at }, String(line))))),
      arr(plan.skipped).length ? h("div", { className: "vs-small vs-muted" }, "Skipped", h("ul", { "aria-label": "Skipped items" }, ...arr(plan.skipped).map((row) =>
        h("li", { key: str(obj(row).item) }, str(obj(row).item) + " — " + str(obj(row).reason))))) : null,
      rows.length ? h("ul", { className: "vs-calls", "aria-label": "Paid calls, one approval each" }, ...rows.map((row) => {
        const item = str(obj(row).item), ref = obj(estimate.refs[item]);
        return h("li", { key: item, "data-approval": item },
          h("span", null, h("b", null, item), " · " + str(obj(row).provider) + " · " + str(obj(row).model)),
          h("input", { value: str(ref.path), placeholder: "workspace/private/…-approvals/….json", "aria-label": "Approval path for " + item, onChange: (event) => onRef(item, "path", event.target.value) }),
          h("input", { value: str(ref.sha256), placeholder: "sha256 (64 hex)", "aria-label": "Approval SHA-256 for " + item, onChange: (event) => onRef(item, "sha256", event.target.value) }));
      })) : null);
  });
  const paid = estimate.parts.reduce((count, part) => count + arr(part.plan.approvals_required).length, 0);
  return h("section", { className: "vs-panel", role: "region", "aria-label": "Estimate before this run" },
    h("h2", null, estimate.title),
    h("p", { className: "vs-kicker" }, "Before you run it · Estimate, not a countdown."),
    ...sections,
    paid ? h("div", { className: "vs-banner warn vs-small" }, paid + (paid === 1 ? " paid call needs" : " paid calls need") + " its own approval file. There is no \"approve all\": fill each row. Money spent cannot be refunded.") : null,
    paid && typed && !valid ? h("div", { className: "vs-banner bad vs-small", role: "alert" }, error) : null,
    paid && !typed ? h("div", { className: "vs-small vs-muted" }, "Fill every row to enable Start.") : null,
    nothing ? h("div", { className: "vs-banner vs-small" }, "Nothing to run: every item is fresh, locked or already generating.") : null,
    estimate.submitted ? h("div", { className: "vs-banner vs-small", role: "status" }, estimate.submitted) : null,
    h("div", { className: "vs-row", style: { justifyContent: "flex-end" } },
      h("button", { type: "button", className: "vs-btn", onClick: onCancel }, estimate.submitted ? "Close" : "Cancel"),
      estimate.submitted ? null : h("button", { type: "button", className: "vs-btn primary", disabled: !valid || nothing || busy, onClick: onStart,
        "data-run-control": "" }, estimate.mode === "retake" ? "Start retake" : "Start " + estimate.parts.reduce((count, part) => count + part.plan.runs, 0) + " run(s)")));
}

const clamp01 = (value) => Math.min(1, Math.max(0, Number(value) || 0));
function boxFrom(a, b) {
  const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]), w = Math.abs(a[0] - b[0]), hgt = Math.abs(a[1] - b[1]);
  return w < 0.01 || hgt < 0.01 ? null : [x, y, w, hgt].map((value) => Math.round(value * 10000) / 10000);
}
export function parseRegion(text) {
  const parts = String(text).split(/[\s,]+/).filter(Boolean).map(Number);
  if (parts.length !== 4 || parts.some((value) => !Number.isFinite(value) || value < 0 || value > 1) || parts[2] <= 0 || parts[3] <= 0
      || parts[0] + parts[2] > 1.0001 || parts[1] + parts[3] > 1.0001) return null;
  return parts;
}
export function noteDelta(ix, item, extra) {
  const texts = ix.notes.filter((note) => obj(note.target).item === item && note.status === "open").map((note) => str(note.text));
  if (extra) texts.push(extra);
  return texts.length ? "Fix: " + texts.join(" Also: ") : "(no open notes)";
}

function FixPanel({ ctx, fix, setFix, onSave, onCancel }) {
  const start = useRef(null);
  const { ix, busy } = ctx;
  const target = fix.target, take = takeOf(ix, target.take), still = target.stage === "frames";
  const video = target.stage === "motion";
  const point = (event) => {
    const rect = event.currentTarget.getBoundingClientRect();
    return [clamp01((event.clientX - rect.left) / rect.width), clamp01((event.clientY - rect.top) / rect.height)];
  };
  const setRegion = (region) => setFix((current) => ({ ...current, region, regionText: region ? region.join(", ") : "" }));
  const where = ["scene " + target.scene, target.stage, target.item].concat(target.take ? ["take " + target.take] : []).join(" · ");
  return h("section", { className: "vs-panel", role: "region", "aria-label": "Fix here" },
    h("h2", null, "Fix here"),
    h("p", { className: "vs-small vs-muted" }, "The note is pinned to ", h("code", null, where), ". Open notes become the next retake's prompt delta."),
    h("label", { className: "vs-field" }, "What is wrong, exactly",
      h("textarea", { value: fix.text, maxLength: NOTE_LIMIT, rows: 3, "aria-label": "What is wrong, exactly", onChange: (event) => { const text = event.target.value; setFix((current) => ({ ...current, text })); } })),
    still ? h("div", { className: "vs-field" },
      h("span", null, "Drag on the still to mark the area (optional)."),
      h("div", { className: "vs-draw", "data-draw": "region", "aria-label": "Draw a region box on the still",
        onPointerDown: (event) => { start.current = point(event); try { event.currentTarget.setPointerCapture(event.pointerId); } catch { /* optional */ } },
        onPointerMove: (event) => { if (start.current) setRegion(boxFrom(start.current, point(event))); },
        onPointerUp: (event) => { if (start.current) { setRegion(boxFrom(start.current, point(event))); start.current = null; } } },
        take && take.status === "complete" ? h(MediaBody, { ctx, take, alt: "Still for the note" }) : h("div", { className: "empty" }, "No still for this take"),
        fix.region ? h("span", { className: "region", style: pctStyle(fix.region) }) : null),
      h("div", { className: "vs-row" },
        h("input", { value: fix.regionText, "aria-label": "Region box as x, y, width, height from 0 to 1", placeholder: "x, y, width, height (0–1)",
          onChange: (event) => { const regionText = event.target.value; setFix((current) => ({ ...current, regionText, region: parseRegion(regionText) })); } }),
        h("button", { type: "button", className: "vs-btn", disabled: !fix.region, onClick: () => setRegion(null) }, "Clear box")),
      fix.regionText && !fix.region ? h("span", { className: "vs-small", role: "status" }, "Region needs four numbers from 0 to 1 that stay inside the frame.") : null) : null,
    video ? h("label", { className: "vs-field" }, "At (seconds into the clip, optional)",
      h("input", { type: "number", min: "0", step: "0.1", value: fix.time, "aria-label": "Time in the clip, seconds", onChange: (event) => { const time = event.target.value; setFix((current) => ({ ...current, time })); } })) : null,
    h("div", { className: "vs-field" }, h("span", null, "Prompt delta preview"), h("code", null, noteDelta(ix, target.item, fix.text.trim()))),
    h("div", { className: "vs-row", style: { justifyContent: "flex-end" } },
      h("button", { type: "button", className: "vs-btn", onClick: onCancel }, "Cancel"),
      h("button", { "data-run-control": "", type: "button", className: "vs-btn", disabled: busy || !fix.text.trim(), onClick: () => onSave(false) }, "Pin note"),
      target.stage === "story" ? null : h("button", { "data-run-control": "", type: "button", className: "vs-btn primary", disabled: busy || !fix.text.trim(), onClick: () => onSave(true) }, "Pin note and retake")));
}

function Animatic({ ctx, onStop }) {
  const { ix } = ctx;
  const [index, setIndex] = useState(0);
  const order = ix.order, count = order.length;
  const shotId = order[Math.min(index, Math.max(0, count - 1))], shot = obj(ix.shots[shotId]), scene = ix.sceneById.get(shot.scene_id) || {};
  const seconds = Number(shot.duration_s) || Number(scene.duration_s) || 1;
  useEffect(() => {
    if (!count) return undefined;
    const timer = setTimeout(() => setIndex((value) => (value + 1) % count), Math.max(100, seconds * 1000));
    return () => clearTimeout(timer);
  }, [index, count, seconds]);
  if (!count) return h("section", { className: "vs-panel", "aria-label": "Animatic" }, "No shots to play.", h("button", { type: "button", className: "vs-btn", onClick: onStop }, "Stop animatic"));
  const still = takeOf(ix, obj(ix.frames[shot.start_frame]).picked);
  const voice = takeOf(ix, obj(shot.voice).picked), voiceEntry = voice ? ctx.media.get(voice) : null;
  return h("section", { className: "vs-panel vs-animatic", role: "region", "aria-label": "Animatic" },
    h("div", { className: "vs-row vs-between" },
      h("b", { role: "status" }, "Animatic " + shotLabel(ix, shotId) + " · " + (index + 1) + "/" + count + " · " + seconds.toFixed(1) + " s"),
      h("button", { type: "button", className: "vs-btn", onClick: onStop }, "Stop animatic")),
    h("div", { className: "vs-frame" }, still && still.status === "complete" ? h(MediaBody, { ctx, take: still, alt: "Animatic still, shot " + shotLabel(ix, shotId) }) : h("div", { className: "empty" }, "No picked still")),
    h("div", { className: "vs-small vs-muted" }, "Scratch voice: “" + str(scene.narration) + "”"),
    voiceEntry && voiceEntry.state === "ready" ? h("audio", { key: "voice-" + index, src: voiceEntry.url, autoPlay: true, "aria-label": "Scratch voice, shot " + shotLabel(ix, shotId) })
      : h("div", { className: "vs-small vs-muted" }, voice ? "Voice " + (voiceEntry ? voiceEntry.state : "unavailable") + ": silent at the shot's duration." : "No scratch voice yet: silent at the shot's duration."));
}

function CreateForm({ busy, onCreate, onCancel }) {
  const [form, setForm] = useState({ project: "", title: "", kind: "empty", recipe: "", beats: "" });
  const [error, setError] = useState("");
  const update = (field) => (event) => { const value = event.target.value; setForm((current) => ({ ...current, [field]: value })); };
  function submit() {
    const project = form.project.trim(), title = form.title.trim();
    if (!PROJECT_ID.test(project)) return setError("Project id: lowercase letters, digits and hyphens, starting with a letter or digit, up to 64 characters.");
    if (!title || title.length > TITLE_LIMIT) return setError("Title: 1 to 200 characters.");
    let source = { kind: "empty" };
    if (form.kind === "recipe") {
      if (!form.recipe.trim()) return setError("Recipe id is required.");
      source = { kind: "recipe", recipe_id: form.recipe.trim() };
    } else if (form.kind === "decompose") {
      if (!form.beats.trim() || form.beats.length > BEATS_LIMIT) return setError("Beats: 1 to 20000 characters.");
      source = { kind: "decompose", beats: form.beats };
    }
    setError("");
    return onCreate(project, title, source);
  }
  return h("section", { className: "vs-panel", role: "region", "aria-label": "New board" },
    h("h2", null, "New board"),
    h("label", { className: "vs-field" }, "Project id", h("input", { value: form.project, "aria-label": "Project id", maxLength: 64, onChange: update("project") })),
    h("label", { className: "vs-field" }, "Title", h("input", { value: form.title, "aria-label": "Board title", maxLength: TITLE_LIMIT, onChange: update("title") })),
    h("div", { className: "vs-segmented", role: "group", "aria-label": "Start from" },
      ...[["empty", "Empty board"], ["recipe", "From a recipe"], ["decompose", "Decompose beats"]].map(([kind, text]) =>
        h("button", { key: kind, type: "button", "aria-pressed": String(form.kind === kind), onClick: () => setForm((current) => ({ ...current, kind })) }, text))),
    form.kind === "recipe" ? h("label", { className: "vs-field" }, "Recipe id", h("input", { value: form.recipe, "aria-label": "Recipe id", onChange: update("recipe") })) : null,
    form.kind === "decompose" ? h("label", { className: "vs-field" }, "Beats (the phase-B decomposer turns them into a scene list)",
      h("textarea", { value: form.beats, rows: 6, maxLength: BEATS_LIMIT, "aria-label": "Beats", onChange: update("beats") })) : null,
    error ? h("div", { className: "vs-banner bad vs-small", role: "alert" }, error) : null,
    h("div", { className: "vs-row", style: { justifyContent: "flex-end" } },
      h("button", { type: "button", className: "vs-btn", onClick: onCancel }, "Cancel"),
      h("button", { "data-run-control": "", type: "button", className: "vs-btn primary", disabled: busy, onClick: submit }, "Create board")));
}


const NO_MEDIA = { get: () => null };
const FIELD_NAME = { title: "title", description: "scene text", what_moves: "what moves", narration: "narration", duration_s: "duration" };
const NO_ROUTE = "No route for this in contract R29-v1 yet.";
const defaultGate = (ix) => (GATES.find((gate) => gate.stages.some((stage) => stageState(ix, stage) !== "locked")) || GATES[GATES.length - 1]).id;

function StageHead({ ctx, gateDef, gateMissing, playing, actions }) {
  const { ix, busy } = ctx;
  const left = [];
  for (const stage of gateDef.stages) {
    const state = stageState(ix, stage), at = STAGE_ORDER.indexOf(stage), previous = at > 0 ? STAGE_ORDER[at - 1] : null;
    const blocked = state !== "locked" && previous && stageState(ix, previous) !== "locked" ? ORDER_WHY[stage] : null;
    left.push(h("div", { key: stage, className: "vs-row" },
      h("span", { className: "vs-badge " + (state === "locked" ? "ok" : state === "open" ? "run" : "") }, cap(STAGE_NAME[stage]) + ": " + (state === "locked" ? "locked" : state === "open" ? "open" : "not started")),
      state === "locked"
        ? h("button", { "data-run-control": "", type: "button", className: "vs-btn", disabled: busy, onClick: () => actions.unlockStage(stage) }, "Unlock " + STAGE_NAME[stage])
        : h("button", { "data-run-control": "", type: "button", className: "vs-btn primary", disabled: busy || !!blocked, title: blocked || "", onClick: () => actions.lockStage(stage) }, LOCK_LABEL[stage]),
      h("span", { className: "vs-small vs-muted" }, state === "locked" ? "Unlocking re-opens the stage; it stales nothing by itself."
        : blocked || (stage === "story" ? "Locking makes the scratch voice, so the animatic plays at true length." : "The server checks the gate when you lock."))));
    if (gateMissing && gateMissing.stage === stage) {
      left.push(h("div", { key: stage + "-missing", className: "vs-banner warn", role: "alert" },
        h("b", null, "Cannot lock " + STAGE_NAME[stage] + " yet: " + gateMissing.missing.length + " left"),
        h("ul", { className: "vs-changes", "aria-label": "Missing before " + LOCK_LABEL[stage] }, ...gateMissing.missing.map((line, index) => h("li", { key: index }, line)))));
    }
  }
  for (const slot of GATE_SLOTS[gateDef.id]) {
    const current = str(ix.models[slot]), locked = stageState(ix, PLAN_STAGE[slot]) === "locked";
    left.push(h("div", { key: "m-" + slot, className: "vs-field" }, h("span", { className: "vs-kicker" }, MODEL_SLOTS[slot].label),
      locked ? h("span", { className: "vs-small" }, (current || "none") + " · stage locked")
        : h(ModelPicker, { key: slot + ":" + ix.b.project_id, kind: MODEL_SLOTS[slot].kind, current, onApply: (modelId) => actions.setModel(slot, modelId) })));
  }
  if (gateDef.id === "frames" || gateDef.id === "motion") {
    const canvas = ix.canvas;
    left.push(h("div", { key: "canvas", className: "vs-small vs-muted" }, "Canvas " + (Number(canvas.width) || "?") + "×" + (Number(canvas.height) || "?") + " · " + (Number(canvas.fps) || "?") + " fps · "
      + (canvas.set_by === "manual" ? "set by hand" : "set by the Motion model, so every frame already fits it (C4)")));
    if (arr(canvas.changes).length) left.push(h("div", { key: "changes", className: "vs-banner warn", role: "status" }, h("b", null, "Auto-configuration, last change"),
      h("ul", { className: "vs-changes" }, ...arr(canvas.changes).map((line, index) => h("li", { key: index }, String(line))))));
  }
  const right = [h("p", { key: "k", className: "vs-kicker" }, "Before you run it")];
  const button = (key, text, why, onClick, primary, extra) => h("button", { key, type: "button", className: "vs-btn" + (primary ? " primary" : ""), disabled: busy || !!why, title: why || "", onClick, ...(extra || {}) }, text);
  if (gateDef.id === "story") right.push(button("add", "Add scene", stageWhy(ix, "story"), actions.addScene, true, { "data-run-control": "" }));
  if (gateDef.id === "frames") right.push(button("gen", "Generate all frames", stageWhy(ix, "frames"), actions.generateFrames, true, { "data-run-control": "" }),
    h("button", { key: "play", type: "button", className: "vs-btn", "aria-pressed": String(playing), onClick: actions.toggleAnimatic }, playing ? "Stop animatic" : "Play animatic"));
  if (gateDef.id === "motion") right.push(button("all", "Animate all approved", stageWhy(ix, "motion"), actions.animateAll, true, { "data-run-control": "" }));
  if (gateDef.id === "finish") right.push(button("voice", "Generate final voice", stageWhy(ix, "voice"), () => actions.generateStage("voice_final", "Generate final voice"), true, { "data-run-control": "" }),
    button("music", "Add music", stageWhy(ix, "voice"), () => actions.generateStage("music", "Add music"), false, { "data-run-control": "" }),
    button("edit", "Rebuild edit", NO_ROUTE, null), button("qc", "Run delivery QC", NO_ROUTE, null));
  right.push(h("div", { key: "note", className: "vs-small vs-muted" }, "Every generate shows the estimate first: runs, nodes, time with its basis, cost, and one approval per paid call."));
  return h("section", { className: "vs-card vs-stagehead", "aria-label": "Stage controls" },
    h("div", { style: { display: "grid", gap: "10px" } }, ...left),
    h("div", { className: "vs-est" }, ...right));
}

export default function StoryboardPage({ pollMs = POLL_MS, onCompare } = {}) {
  const api = useAppApi();
  const apiRef = useRef(api);
  apiRef.current = api;
  const boardRef = useRef(null), busyRef = useRef(false), focusRef = useRef(null), mediaRef = useRef(null);
  const [projects, setProjects] = useState(null), [listError, setListError] = useState("");
  const [board, setBoardState] = useState(null), [gate, setGate] = useState(null), [layout, setLayout] = useState("board");
  const [selected, setSelected] = useState(null), [busy, setBusy] = useState(false), [message, setMessage] = useState("");
  const [gateMissing, setGateMissing] = useState(null), [estimate, setEstimate] = useState(null), [fix, setFix] = useState(null);
  const [viewing, setViewing] = useState({}), [playing, setPlaying] = useState(false), [creating, setCreating] = useState(false);
  const [, setMediaTick] = useState(0);
  const [assets, setAssets] = useState(null), assetsRef = useRef(false);
  const say = (text) => setMessage(text);

  // R31 T6: the asset library the shot chips name (GET /studio/assets, a signed read). Read once, and only when a
  // shot has chips or the user asks to add one, so a board without chips makes no extra request.
  async function loadAssets() {
    if (assetsRef.current) return;
    assetsRef.current = true;
    try { setAssets(arr(obj(await apiRef.current.get(API + "/assets")).assets).filter((row) => row && typeof row.id === "string")); }
    catch (reason) { setAssets([]); say("Assets unavailable: " + apiFailure(reason).message); }
  }
  useEffect(() => { if (board && boardHasShotAssets(board)) loadAssets(); }, [board]);

  useEffect(() => {
    const store = createMediaStore(() => apiRef.current, () => setMediaTick((value) => value + 1));
    mediaRef.current = store;
    setMediaTick((value) => value + 1);
    return () => { store.clear(); if (mediaRef.current === store) mediaRef.current = null; };
  }, []);

  function setBoard(next) {
    boardRef.current = next;
    setBoardState(next);
    if (!next) return;
    const ix = indexBoard(next);
    setSelected((current) => (current && ix.sceneById.has(current) ? current : (ix.scenes[0] || {}).id || null));
    setGate((current) => current || defaultGate(ix));
  }

  async function loadBoard(projectId, { fresh = false, quiet = false } = {}) {
    try {
      const next = acceptStoryboard(await apiRef.current.get(API + "/storyboard?project=" + encodeURIComponent(projectId)));
      if (next.project_id !== projectId) throw new Error("The server returned a different project.");
      if (!fresh && boardRef.current && boardRef.current.project_id !== projectId) return null;
      if (fresh) { setGate(null); setViewing({}); setEstimate(null); setFix(null); setGateMissing(null); setPlaying(false); }
      setBoard(next);
      return next;
    } catch (reason) {
      const failure = apiFailure(reason);
      if (!quiet) say(failure.status === 404 ? "Unknown project " + projectId + "." : failure.message);
      return null;
    }
  }

  async function loadProjects(selectId) {
    try {
      const list = arr(obj(await apiRef.current.get(API + "/storyboard")).projects).filter((row) => row && PROJECT_ID.test(str(row.project_id)));
      setProjects(list);
      setListError("");
      const wanted = selectId || (boardRef.current ? boardRef.current.project_id : null) || (list[0] ? list[0].project_id : null);
      if (wanted && (!boardRef.current || boardRef.current.project_id !== wanted)) await loadBoard(wanted, { fresh: true });
    } catch (reason) {
      setListError("Storyboards unavailable: " + apiFailure(reason).message);
      setProjects([]);
    }
  }
  useEffect(() => { loadProjects(); }, []);

  useEffect(() => {
    if (!board || !boardHasActiveTakes(board)) return undefined;
    const project = board.project_id;
    const timer = setTimeout(() => { loadBoard(project, { quiet: true }); }, pollMs);
    return () => clearTimeout(timer);
  }, [board, pollMs]);

  useEffect(() => {
    const id = focusRef.current;
    if (!id || typeof document === "undefined") return;
    focusRef.current = null;
    for (const element of document.querySelectorAll("[data-scene]")) {
      if (element.getAttribute("data-scene") === id && element.tabIndex === 0) { element.focus(); break; }
    }
  }, [selected, layout]);

  async function failed(reason, stage) {
    const failure = apiFailure(reason), current = boardRef.current;
    if (failure.status === 409 && failure.code === "revision_mismatch") {
      const reloaded = current ? await loadBoard(current.project_id, { quiet: true }) : null;
      say("The board changed elsewhere" + (Number.isInteger(failure.body.revision) ? " (now revision " + failure.body.revision + ")" : "") + ". Reloaded it"
        + (reloaded ? " at revision " + reloaded.revision : "") + "; your change was not applied, so make it again.");
    } else if (failure.status === 409 && failure.code === "gate_unmet") {
      const missing = arr(failure.body.missing).map(String);
      setGateMissing({ stage: stage || "", missing });
      say("Cannot lock " + (STAGE_NAME[stage] || "this stage") + " yet: " + missing.length + " left.");
    } else if (failure.status === 401) say("The request was not signed (401). Reload the app.");
    else if (failure.status === 404) say("Unknown project" + (current ? " " + current.project_id : "") + ".");
    else if (failure.status === 400 && failure.code === "invalid_op") say("The server refused the change: " + (str(failure.body.detail) || "invalid_op") + ".");
    else say(failure.message);
  }

  async function edit(ops, done, stage) {
    const current = boardRef.current;
    if (!current || busyRef.current) return null;
    busyRef.current = true;
    setBusy(true);
    try {
      const next = acceptStoryboard(await apiRef.current.post(API + "/storyboard/edit", { project: current.project_id, base_revision: current.revision, ops }));
      setBoard(next);
      setGateMissing(null);
      if (done) say(done + " Revision " + next.revision + ".");
      return next;
    } catch (reason) {
      await failed(reason, stage);
      return null;
    } finally { busyRef.current = false; setBusy(false); }
  }

  async function shotAsset(shot, asset, use) { // R31 T6: POST /storyboard/shot-asset, a gated storyboard write
    const current = boardRef.current;
    if (!current || busyRef.current) return null;
    busyRef.current = true;
    setBusy(true);
    try {
      const next = acceptStoryboard(await apiRef.current.post(API + "/storyboard/shot-asset", { project: current.project_id, base_revision: current.revision, shot, asset, use }));
      setBoard(next);
      setGateMissing(null);
      say((use === "none" ? "Removed @" + asset + " from shot " : use === "reference" ? "Reference on for @" + asset + " on shot " : "@" + asset + " is text only on shot ")
        + shot + ". Revision " + next.revision + ".");
      return next;
    } catch (reason) {
      await failed(reason, "frames");
      return null;
    } finally { busyRef.current = false; setBusy(false); }
  }

  async function openEstimate(title, parts, extra) {
    const current = boardRef.current;
    if (!current || busyRef.current) return null;
    setFix(null);
    busyRef.current = true;
    setBusy(true);
    let stage = parts[0].stage;
    try {
      const planned = [];
      for (const part of parts) {
        stage = part.stage;
        planned.push({ ...part, plan: acceptPlan(await apiRef.current.post(API + "/storyboard/plan", { project: current.project_id, stage: part.stage, scope: part.scope })) });
      }
      const next = { title, mode: "generate", item: null, parts: planned, refs: {}, submitted: "", ...(extra || {}) };
      setEstimate(next);
      return next;
    } catch (reason) {
      await failed(reason, PLAN_STAGE[stage]);
      return null;
    } finally { busyRef.current = false; setBusy(false); }
  }

  async function startEstimate(est) {
    if (!est || !boardRef.current || busyRef.current) return;
    let approvals;
    try { approvals = est.parts.map((part) => planApprovals(part.plan, est.refs)); }
    catch (reason) { say(String((reason && reason.message) || reason)); return; }
    busyRef.current = true;
    setBusy(true);
    const lines = [];
    let stage = est.parts[0].stage;
    try {
      for (let index = 0; index < est.parts.length; index += 1) {
        const part = est.parts[index], latest = boardRef.current;
        stage = part.stage;
        if (!part.plan.runs) { lines.push(PLAN_TITLE[part.stage] + ": nothing to run"); continue; }
        const body = est.mode === "retake" ? { project: latest.project_id, base_revision: latest.revision, item: est.item }
          : { project: latest.project_id, base_revision: latest.revision, plan_sha256: part.plan.plan_sha256 };
        if (Object.keys(approvals[index]).length) body.approvals = approvals[index];
        const result = acceptSubmission(await apiRef.current.post(API + (est.mode === "retake" ? "/storyboard/retake" : "/storyboard/generate"), body));
        lines.push(PLAN_TITLE[part.stage] + ": batch " + result.batch_id + " · " + result.queued.length + " take(s) queued");
        await loadBoard(latest.project_id, { quiet: true });
      }
      const text = "Submitted. " + lines.join("; ") + ".";
      setEstimate({ ...est, submitted: text });
      say(text);
    } catch (reason) {
      await failed(reason, PLAN_STAGE[stage]);
      if (lines.length) setMessage((current) => "Partly submitted: " + lines.join("; ") + ". " + current);
    } finally { busyRef.current = false; setBusy(false); }
  }

  function retake(item, label) {
    const stage = item.endsWith(".motion") ? "motion" : item.endsWith(".in_between") ? "in_between" : item.endsWith(".voice") ? "voice_final" : "frames";
    return openEstimate("Retake " + label, [{ stage, scope: [item] }], { mode: "retake", item });
  }

  async function lockStage(stage) {
    const next = await edit([{ op: "lock_stage", stage }], "Locked " + STAGE_NAME[stage] + ".", stage);
    if (!next || stage !== "story") return;
    // C3: locking the story makes the scratch voice, so the animatic plays at true length.
    const est = await openEstimate("Scratch voice — Lock story makes it", [{ stage: "voice_scratch", scope: [] }]);
    if (!est) return;
    if (est.parts.every((part) => !arr(part.plan.approvals_required).length)) await startEstimate(est);
    else say("Story locked. The scratch voice uses a paid model: approve each call to start it.");
  }

  async function saveFix(retakeAfter) {
    const current = fix;
    if (!current) return;
    const text = current.text.trim();
    if (!text) { say("Write what is wrong first."); return; }
    const op = { op: "add_note", target: current.target, text: text.slice(0, NOTE_LIMIT) };
    if (current.region) op.region = current.region;
    if (current.target.stage === "motion" && String(current.time).trim() !== "") {
      const seconds = Number(current.time);
      if (!Number.isFinite(seconds) || seconds < 0) { say("The time must be zero or more seconds."); return; }
      op.time_s = seconds;
    }
    const next = await edit([op], "Pinned a note to " + current.label + "; it stales nothing.");
    if (!next) return;
    setFix(null);
    if (retakeAfter) await retake(current.target.item, current.label);
  }

  function onArrow(event) {
    if (event.target !== event.currentTarget || !boardRef.current) return;
    const order = indexBoard(boardRef.current).groups.flatMap((group) => group.scenes.map((scene) => scene.id));
    const at = Math.max(0, order.indexOf(selected));
    let next = at;
    if (event.key === "ArrowRight" || event.key === "ArrowDown") next = Math.min(order.length - 1, at + 1);
    else if (event.key === "ArrowLeft" || event.key === "ArrowUp") next = Math.max(0, at - 1);
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = order.length - 1;
    else return;
    if (event.preventDefault) event.preventDefault();
    if (order[next]) { focusRef.current = order[next]; setSelected(order[next]); }
  }

  const ix = board ? indexBoard(board) : null;
  const act = {
    select: (id) => setSelected(id),
    view: (item, takeId) => setViewing((current) => ({ ...current, [item]: takeId || undefined })),
    setScene(scene, field, raw) {
      const before = field === "duration_s" ? Number(scene.duration_s) : str(scene[field]);
      let value = raw;
      if (field === "duration_s") {
        value = Number(raw);
        if (!Number.isFinite(value) || value <= 0) { say("Duration must be a positive number of seconds."); return null; }
      } else if (field === "title" && (!String(raw).trim() || String(raw).length > TITLE_LIMIT)) { say("Title: 1 to 200 characters."); return null; }
      if (value === before) return null;
      return edit([{ op: "set_scene", scene: scene.id, fields: { [field]: value } }], "Edited scene " + pad(scene.number) + " " + FIELD_NAME[field] + ".");
    },
    addScene() {
      const view = indexBoard(boardRef.current);
      const after = selected && view.sceneById.has(selected) ? selected : (view.scenes[view.scenes.length - 1] || {}).id || null;
      const actId = after ? str(view.sceneById.get(after).act_id) : ((view.groups.find((group) => group.id) || {}).id || "act-1");
      return edit([{ op: "add_scene", after, act: actId, fields: { title: "New scene" } }], "Added a scene" + (after ? " after " + after : "") + ".");
    },
    splitShot: (shot) => edit([{ op: "split_shot", shot }], "Split shot " + shot + "."),
    setFrame(frameId, field, raw) {
      const frame = obj(indexBoard(boardRef.current).frames[frameId]);
      let value = raw;
      if (field === "seed") {
        if (!/^[0-9]+$/.test(String(raw).trim()) || !Number.isSafeInteger(Number(raw))) { say("Seed must be a whole number from 0 to " + Number.MAX_SAFE_INTEGER + "."); return null; }
        value = Number(raw);
      } else if (String(raw).length > EDIT_TEXT_LIMIT) { say("Frame " + frameId + " text: at most " + EDIT_TEXT_LIMIT + " characters."); return null; }
      if (value === (field === "seed" ? frame.seed : str(frame[field]))) return null;
      return edit([{ op: "set_frame", frame: frameId, fields: { [field]: value } }], "Edited frame " + frameId + " " + field.replace("_", " ") + ".");
    },
    setInBetween(linkId, field, raw) {
      const view = indexBoard(boardRef.current), link = view.links.find((item) => item.id === linkId);
      if (!link || link.mode !== "in_between") return null;
      const bridge = obj(link.in_between);
      let value = raw;
      if (field === "duration_s") {
        value = Number(raw);
        if (!String(raw).trim() || !Number.isFinite(value) || value <= 0) { say("In-between duration must be a positive number of seconds."); return null; }
      } else if (String(raw).length > EDIT_TEXT_LIMIT) { say("In-between prompt: at most " + EDIT_TEXT_LIMIT + " characters."); return null; }
      if (value === (field === "duration_s" ? Number(bridge.duration_s) : str(bridge.prompt))) return null;
      return edit([{ op: "set_in_between", link: linkId, fields: { [field]: value } }], "Edited in-between " + linkLabel(view, link) + " " + (field === "prompt" ? "prompt" : "duration") + ".");
    },
    setLinkMode(link, mode) {
      const current = indexBoard(boardRef.current).links.find((item) => item.id === link);
      if (!current || current.mode === mode) return null;
      return edit([{ op: "set_link_mode", link, mode }], "Link " + link + " set to " + linkModeText({ mode }) + ".");
    },
    approve: (shot, approved) => edit([{ op: "approve_shot", shot, approved }], (approved ? "Approved shot " : "Removed approval for shot ") + shot + "."),
    pick: (item, take) => edit([{ op: "pick_take", item, take }], "Picked take " + take + " for " + item + "."),
    lock: (item, locked) => edit([{ op: "lock_item", item, locked }], (locked ? "Locked " + item + ". Batches skip it, even if it goes stale." : "Unlocked " + item + ".")),
    openFix(target, label) { setEstimate(null); setFix({ target, label, text: "", region: null, regionText: "", time: "" }); },
    resolveNote: (note) => edit([{ op: "resolve_note", note }], "Resolved note " + note + "."),
    setShotAsset: (shot, asset, use) => shotAsset(shot, asset, use),
    loadAssets,
    retake,
    animateShot: (shot) => openEstimate("Animate shot " + (ix ? shotLabel(ix, shot) : shot), [{ stage: "motion", scope: [itemIds.motion(shot)] }]),
    animateLink: (link) => openEstimate("Animate in-between " + (ix ? linkLabel(ix, link) : link.id), [{ stage: "in_between", scope: [itemIds.inBetween(link.id)] }]),
    compare(item) {
      const view = indexBoard(boardRef.current), prefill = comparePrefill(view, item);
      if (!prefill) { say(compareWhy(view, item) || "Nothing to compare for " + item + "."); return; }
      if (typeof onCompare === "function") onCompare(prefill);
      else say("Open the Compare tab to compare models for " + item + ".");
    },
  };
  const actions = {
    lockStage,
    unlockStage: (stage) => edit([{ op: "unlock_stage", stage }], "Unlocked " + STAGE_NAME[stage] + ". Unlocking stales nothing by itself.", stage),
    setModel: (slot, model) => edit([{ op: "set_model", slot, model }], "Picked " + model + " for " + slot.replace("_", " ") + "."),
    addScene: act.addScene,
    generateFrames: () => openEstimate("Generate all frames", [{ stage: "frames", scope: [] }]),
    generateStage: (stage, title) => openEstimate(title, [{ stage, scope: [] }]),
    animateAll() {
      const view = indexBoard(boardRef.current);
      const shots = view.order.filter((id) => obj(view.shots[id]).approved && !obj(obj(view.shots[id]).motion).locked).map(itemIds.motion);
      const links = view.links.filter((link) => link.mode === "in_between" && obj(view.shots[link.from_shot]).approved && obj(view.shots[link.to_shot]).approved
        && !obj(link.in_between).locked).map((link) => itemIds.inBetween(link.id));
      if (!shots.length && !links.length) { say("Nothing to animate: no approved, unlocked shot or in-between."); return null; }
      const parts = [];
      if (shots.length) parts.push({ stage: "motion", scope: shots });
      if (links.length) parts.push({ stage: "in_between", scope: links });
      return openEstimate("Animate all approved", parts);
    },
    toggleAnimatic: () => setPlaying((value) => !value),
  };

  async function createBoard(project, title, source) {
    if (busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    try {
      const next = acceptStoryboard(await apiRef.current.post(API + "/storyboard/create", { project, title, source }));
      setCreating(false);
      setGate(null);
      setBoard(next);
      say("Created board " + next.project_id + ".");
      busyRef.current = false;
      await loadProjects(next.project_id);
    } catch (reason) { await failed(reason); }
    finally { busyRef.current = false; setBusy(false); }
  }

  const gateId = ix ? gate || defaultGate(ix) : "story";
  const gateDef = GATES.find((item) => item.id === gateId) || GATES[0];
  const ctx = ix ? { ix, gate: gateId, selected, busy, act, viewing, media: mediaRef.current || NO_MEDIA, onArrow, assets } : null;
  const [kicker, title, lede] = COPY[gateId];
  const staleCount = ix ? Object.keys(ix.stale).length : 0;
  const selectedScene = ix ? ix.sceneById.get(selected) || ix.scenes[0] : null;

  const roveGates = tabListKeyDown(GATE_IDS, gateId, setGate);
  const gates = h("div", { className: "vs-gates", role: "tablist", "aria-label": "Stage gates", "aria-orientation": "vertical",
    onKeyDown: (event) => roveGates({ key: VERTICAL_KEY[event.key] || event.key, currentTarget: event.currentTarget,
      preventDefault: () => { if (event.preventDefault) event.preventDefault(); } }) },
    ...GATES.map((item) => {
      const states = ix ? item.stages.map((stage) => stageState(ix, stage)) : ["not_started"];
      const locked = states.every((state) => state === "locked"), open = states.some((state) => state === "open");
      return h("button", { key: item.id, type: "button", ...tabProps(item.id, gateId), "aria-controls": "vs-stage-view",
        className: "vs-gate" + (locked ? " locked" : ""), disabled: !ix, onClick: () => { setGate(item.id); setPlaying(false); } },
        h("span", { className: "num", "aria-hidden": "true" }, locked ? "✓" : String(item.n)),
        h("span", null, item.label, h("span", { className: "sub" }, locked ? "Locked" : open ? "Open" : "Not started")),
        h("span", { className: "vs-badge" + (locked ? " ok" : open ? " run" : "") }, locked ? "lock" : open ? "open" : "—"));
    }));

  const sidebar = h("aside", { className: "vs-sidebar", "aria-label": "Storyboard navigation" },
    h("div", { className: "vs-brand" }, "Storyboard"),
    h("div", { className: "vs-box" },
      h("label", { className: "vs-kicker", htmlFor: "vs-project" }, "Project"),
      h("select", { id: "vs-project", value: board ? board.project_id : "", disabled: busy || !projects || !projects.length,
        onChange: (event) => { if (event.target.value) loadBoard(event.target.value, { fresh: true }); } },
        h("option", { value: "" }, projects === null ? "Loading…" : projects.length ? "Choose a board" : "No boards yet"),
        ...arr(projects).map((row) => h("option", { key: row.project_id, value: row.project_id }, (str(row.title) || row.project_id) + " · rev " + (Number(row.revision) || 0)))),
      h("button", { type: "button", className: "vs-btn", "aria-pressed": String(creating), onClick: () => setCreating((value) => !value) }, "New board"),
      ix ? h("div", { className: "vs-small vs-muted" }, ix.scenes.length + " scenes · " + Object.keys(ix.shots).length + " shots · " + Object.keys(ix.frames).length + " frames · " + staleCount + " stale") : null),
    h("p", { className: "vs-kicker" }, "Stage gates"),
    gates,
    h("div", { className: "vs-sidefoot" }, "Runs happen on the Mac; a cloud model asks before each paid call. This PC only displays."));

  const content = [h("p", { key: "live", className: "vs-live", "aria-live": "polite", role: "status" }, message)];
  if (creating) content.push(h(CreateForm, { key: "create", busy, onCreate: createBoard, onCancel: () => setCreating(false) }));
  if (listError) content.push(h("div", { key: "list-error", className: "vs-banner bad", role: "alert" }, listError));
  if (!ix) {
    content.push(h("div", { key: "empty", className: "vs-card", style: { padding: "20px" } }, projects === null ? "Loading storyboards…"
      : projects.length ? "Choose a board." : "No storyboards yet. Create one with New board: empty, from a recipe, or decompose beats."));
  } else {
    content.push(
      h("p", { key: "kicker", className: "vs-kicker" }, kicker + " · " + ix.scenes.length + " scenes · " + ix.groups.length + " acts"),
      h("h1", { key: "title", className: "vs-title" }, title),
      h("p", { key: "lede", className: "vs-lede" }, lede),
      h(StageHead, { key: "head", ctx, gateDef, gateMissing, playing, actions }));
    if (fix) content.push(h(FixPanel, { key: "fix", ctx, fix, setFix, onSave: saveFix, onCancel: () => setFix(null) }));
    if (estimate) content.push(h(EstimatePanel, { key: "estimate", ctx, estimate,
      onRef: (item, field, value) => setEstimate((current) => (current ? { ...current, refs: { ...current.refs, [item]: { ...obj(current.refs[item]), [field]: value.trim() } } } : current)),
      onStart: () => startEstimate(estimate), onCancel: () => setEstimate(null) }));
    if (playing) content.push(h(Animatic, { key: "animatic", ctx, onStop: () => setPlaying(false) }));
    const view = layout === "filmstrip" ? h(FilmstripView, { ctx }) : layout === "timeline" ? h(TimelineView, { ctx }) : h(BoardView, { ctx });
    content.push(h("section", { key: "view", id: "vs-stage-view", "aria-label": "Scenes" }, view,
      layout !== "board" && selectedScene ? h("p", { className: "vs-kicker", style: { marginTop: "16px" } }, "Selected scene") : null,
      layout !== "board" && selectedScene ? h("div", { className: "vs-board" }, h(SceneCard, { ctx, scene: selectedScene })) : null));
  }

  return h("div", { className: "vs-studio", "data-appearance": "dark" },
    h("style", null, CSS),
    h("div", { className: "vs-shell" }, sidebar,
      h("div", { className: "vs-main" },
        h("header", { className: "vs-topbar" },
          h("div", { className: "vs-row vs-small vs-muted" }, h("span", null, "Storyboard"), h("span", { "aria-hidden": "true" }, "/"), h("b", null, gateDef.label),
            board ? h("span", { className: "vs-badge" }, "revision " + board.revision) : null),
          h("div", { className: "vs-segmented", role: "group", "aria-label": "Layout" },
            ...[["board", "Board"], ["filmstrip", "Filmstrip"], ["timeline", "Timeline"]].map(([id, text]) =>
              h("button", { key: id, type: "button", "aria-pressed": String(layout === id), onClick: () => setLayout(id) }, text)))),
        h("main", { className: "vs-content" }, ...content))));
}
