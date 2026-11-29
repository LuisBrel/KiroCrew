// src/App.tsx
import { useAppApi as useAppApi7, useChatLauncher } from "@kirocrew/app-sdk";
import { Badge as Badge6, Btn as Btn7, Card as Card6, EmptyState as EmptyState6, PageHeader, SegmentedControl as SegmentedControl2 } from "@kirocrew/app-sdk/ui";
import { useCallback as useCallback6, useEffect as useEffect7, useRef as useRef7, useState as useState9 } from "react";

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
.bb-root,
.bb-root *,
.bb-root *::before,
.bb-root *::after {
  box-sizing: border-box;
}
.bb-root {
  --bb-bg: #f7f6f2;
  --bb-card: #ffffff;
  --bb-surface: #eeede7;
  --bb-text: #242824;
  --bb-muted: #5c635a;
  --bb-border: rgba(36, 40, 36, 0.14);
  --bb-sage: #dce3d4;
  --bb-accent: #506344;
  --bb-accent-ink: #f7f6f2;
  --bb-info: #4a6785;
  --bb-warn: #b8623b;
  --bb-code-bg: #20251f;
  --bb-code-ink: #f4f4e9;
  --bb-shadow: 0 12px 36px rgba(36, 40, 36, 0.14);
  --accent: #506344;

  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 16px;
  width: 100%;
  max-width: 100%;
  min-width: 0;
  padding: clamp(10px, 1.8vw, 20px);
  border-radius: 14px;
  background: var(--bb-bg);
  color: var(--bb-text);
  overflow-x: clip;
  font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif;
}
.bb-root[data-theme="night"] {
  --bb-bg: #20251f;
  --bb-card: #262c25;
  --bb-surface: #181c17;
  --bb-text: #f4f4e9;
  --bb-muted: #a6afa2;
  --bb-border: rgba(244, 244, 233, 0.14);
  --bb-sage: rgba(140, 168, 122, 0.2);
  --bb-accent: #7f9e6b;
  --bb-accent-ink: #161a15;
  --bb-info: #8bb0d4;
  --bb-warn: #e08d67;
  --bb-code-bg: #141813;
  --bb-code-ink: #f4f4e9;
  --bb-shadow: 0 16px 44px rgba(0, 0, 0, 0.45);
  --accent: #7f9e6b;
}
/* Permanently single-column shell: slide-over drawer never compresses or clips main UI */
.bb-shell {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  width: 100%;
  max-width: 100%;
  min-width: 0;
}
.bb-main {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 16px;
  width: 100%;
  min-width: 0;
  max-width: 100%;
}
.bb-root > *,
.bb-main > *,
.bb-stack > *,
.bb-split > *,
.bb-grid-2 > *,
.bb-grid-4 > *,
.bb-root [class*="card"] {
  min-width: 0;
  max-width: 100%;
}
.bb-serif {
  font-family: Georgia, 'Iowan Old Style', 'Times New Roman', serif;
  letter-spacing: -0.015em;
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
  min-width: 0;
  max-width: 100%;
}
.bb-between {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  min-width: 0;
  max-width: 100%;
}
.bb-grid-4 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 160px), 1fr));
  gap: 12px;
  min-width: 0;
}
.bb-grid-2 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr));
  gap: 14px;
  min-width: 0;
}
.bb-split {
  display: grid;
  grid-template-columns: minmax(250px, 330px) minmax(0, 1fr);
  gap: 14px;
  min-width: 0;
}
@media (max-width: 860px) {
  .bb-split {
    grid-template-columns: minmax(0, 1fr);
  }
}
.bb-muted {
  font-size: 12px;
  color: var(--bb-muted);
}
.bb-table-wrap {
  width: 100%;
  max-width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  border: 1px solid var(--bb-border);
  border-radius: 10px;
  background: var(--bb-card);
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
  border-bottom: 1px solid var(--bb-border);
  vertical-align: top;
}
.bb-table th {
  position: sticky;
  top: 0;
  z-index: 1;
  background: var(--bb-surface);
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--bb-muted);
}
.bb-input,
.bb-select {
  min-width: 0;
  max-width: 100%;
  padding: 7px 10px;
  border-radius: 8px;
  border: 1px solid var(--bb-border);
  background: var(--bb-card);
  color: var(--bb-text);
  font-size: 12.5px;
  overflow: hidden;
  text-overflow: ellipsis;
}
.bb-input {
  width: min(260px, 100%);
  flex: 1 1 160px;
}
@media (max-width: 768px) {
  .bb-input,
  .bb-select {
    font-size: 16px;
    min-height: 44px;
  }
}
.bb-pre {
  margin: 0;
  padding: 12px;
  border-radius: 10px;
  border: 1px solid var(--bb-border);
  background: var(--bb-code-bg);
  color: var(--bb-code-ink);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 12px;
  line-height: 1.55;
  overflow: auto;
  max-width: 100%;
  max-height: 520px;
  white-space: pre-wrap;
  word-break: break-word;
}
.bb-list-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  width: 100%;
  min-width: 0;
  text-align: left;
  padding: 10px;
  border: none;
  border-bottom: 1px solid var(--bb-border);
  background: transparent;
  color: inherit;
  cursor: pointer;
}
.bb-list-item:hover {
  background: rgba(80, 99, 68, 0.08);
}
.bb-list-item.active {
  background: var(--bb-sage);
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
  background: var(--bb-accent);
}
.bb-stack {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 14px;
  min-width: 0;
  max-width: 100%;
}
.bb-link {
  color: var(--bb-info);
  font-size: 12px;
  font-weight: 600;
  text-decoration: none;
}
.bb-link:hover {
  text-decoration: underline;
}
.bb-status-grid {
  display: grid;
  gap: 9px;
  margin-top: 12px;
}
.bb-pipeline {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 120px), 1fr));
  gap: 8px;
  margin-top: 12px;
}
.bb-pipeline-stage,
.bb-notice {
  padding: 10px;
  border: 1px solid var(--bb-border);
  border-radius: 10px;
  background: var(--bb-surface);
  overflow-wrap: anywhere;
  min-width: 0;
}
.bb-pipeline-stage strong {
  display: block;
  margin-bottom: 5px;
}
.bb-warning {
  color: var(--bb-warn);
  font-weight: 600;
}
.bb-chip-rail,
.bb-preset-rail {
  display: flex;
  flex-wrap: nowrap;
  align-items: center;
  gap: 6px;
  min-width: 0;
  max-width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  scrollbar-width: none;
  padding-bottom: 2px;
}
.bb-chip-rail::-webkit-scrollbar,
.bb-preset-rail::-webkit-scrollbar {
  display: none;
}
.bb-chip {
  flex: 0 0 auto;
  border: 1px solid var(--bb-border);
  border-radius: 999px;
  padding: 6px 12px;
  background: var(--bb-card);
  color: var(--bb-text);
  cursor: pointer;
  font-size: 12px;
  font-weight: 500;
  white-space: nowrap;
}
.bb-chip.active {
  background: var(--bb-accent);
  border-color: var(--bb-accent);
  color: var(--bb-accent-ink);
}
.bb-chip:focus-visible,
.bb-link:focus-visible,
.bb-list-item:focus-visible,
.bb-drawer-close:focus-visible,
.bb-send-btn:focus-visible {
  outline: 2px solid var(--bb-accent);
  outline-offset: 2px;
}
.bb-document-list {
  max-height: 540px;
  overflow-y: auto;
  margin-top: 8px;
}
.bb-pagination {
  margin-top: 10px;
}
.bb-memory {
  height: 14px;
  border-radius: 999px;
  overflow: hidden;
  background: rgba(128, 128, 128, 0.22);
  margin: 14px 0 8px;
}
.bb-memory-fill {
  height: 100%;
  background: var(--bb-accent);
}
.bb-tabs-scroll {
  width: 100%;
  max-width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  scrollbar-width: none;
}
.bb-tabs-scroll::-webkit-scrollbar {
  display: none;
}

/* Editorial Markdown Reader */
.bb-md-surface {
  padding: 16px 18px;
  border-radius: 12px;
  border: 1px solid var(--bb-border);
  background: #f7f6f2;
  color: #242824;
  max-height: 620px;
  overflow-y: auto;
  overflow-x: hidden;
  line-height: 1.65;
  font-size: 14px;
  overflow-wrap: anywhere;
}
.bb-md-surface.night {
  background: #20251f;
  color: #f4f4e9;
  border-color: #3a4238;
}
.bb-md-surface h1,
.bb-md-surface h2,
.bb-md-surface h3,
.bb-md-surface h4 {
  font-family: Georgia, 'Iowan Old Style', 'Times New Roman', serif;
  margin: 1.1em 0 0.45em;
  line-height: 1.25;
}
.bb-md-surface h1:first-child,
.bb-md-surface h2:first-child {
  margin-top: 0;
}
.bb-md-surface p {
  margin: 0 0 0.8em;
}
.bb-md-surface ul,
.bb-md-surface ol {
  margin: 0 0 0.85em;
  padding-left: 1.4em;
}
.bb-md-surface blockquote {
  margin: 0.7em 0;
  padding: 6px 12px;
  border-left: 3px solid var(--bb-accent);
  background: rgba(80, 99, 68, 0.08);
  border-radius: 0 8px 8px 0;
}
.bb-md-surface code {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.88em;
  padding: 1px 5px;
  border-radius: 5px;
  background: rgba(128, 128, 128, 0.16);
}
.bb-md-code {
  margin: 0.8em 0;
  padding: 12px;
  border-radius: 10px;
  background: var(--bb-code-bg);
  color: var(--bb-code-ink);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 12px;
  line-height: 1.5;
  overflow-x: auto;
  max-width: 100%;
}
.bb-md-code code {
  background: transparent;
  padding: 0;
  font-size: inherit;
}
.bb-visibility-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 8px;
  font-size: 11.5px;
  font-weight: 600;
  margin-bottom: 10px;
}
.bb-visibility-banner.safe {
  background: var(--bb-sage);
  color: var(--bb-accent);
  border: 1px solid rgba(80, 99, 68, 0.35);
}
.bb-visibility-banner.internal {
  background: rgba(184, 98, 59, 0.12);
  color: var(--bb-warn);
  border: 1px solid rgba(184, 98, 59, 0.32);
}

/* Fixed Slide-Over Harkness Drawer (zero layout reflow/clipping) */
.bb-path {
  overflow-wrap: anywhere;
  word-break: break-word;
  min-width: 0;
  max-width: 100%;
}
.bb-drawer-backdrop {
  position: fixed;
  inset: 0;
  z-index: 9998;
  background: rgba(24, 28, 23, 0.28);
}
.bb-cli-drawer,
.bb-cli-drawer *,
.bb-cli-drawer *::before,
.bb-cli-drawer *::after {
  box-sizing: border-box;
}
.bb-cli-drawer {
  position: fixed;
  top: 12px;
  right: 16px;
  bottom: 12px;
  width: min(490px, calc(100vw - 32px));
  max-height: calc(100dvh - 24px);
  z-index: 9999;
  display: grid;
  grid-template-rows: auto auto minmax(0, 1fr) auto auto;
  gap: 8px;
  padding: 14px;
  border-radius: 16px;
  --hd-bg: #0f0d16;
  --hd-card: #191625;
  --hd-surface: #14111e;
  --hd-text: #ede9f8;
  --hd-muted: #a69ec0;
  --hd-border: rgba(168, 127, 251, 0.25);
  --hd-accent: #a87ffb;
  --hd-accent-ink: #130f1e;
  --hd-sage: rgba(168, 127, 251, 0.16);
  border: 1px solid var(--hd-border);
  background: radial-gradient(circle at top center, rgba(168, 127, 251, 0.12), transparent 60%), var(--hd-bg);
  color: var(--hd-text);
  box-shadow: 0 18px 48px rgba(0, 0, 0, 0.52);
  min-width: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif;
}
.bb-slash-menu {
  display: grid;
  gap: 4px;
  max-height: 210px;
  overflow-y: auto;
  padding: 6px;
  border-radius: 10px;
  background: var(--hd-card);
  border: 1px solid var(--hd-border);
}
.bb-slash-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 7px 10px;
  border: none;
  border-radius: 7px;
  background: transparent;
  color: var(--hd-text);
  font-size: 12px;
  text-align: left;
  cursor: pointer;
}
.bb-slash-item:hover {
  background: var(--hd-sage);
}
.bb-cli-drawer[data-hd-theme="grimoire"] {
  --hd-bg: #f7f6f2;
  --hd-card: #ffffff;
  --hd-surface: #eeede7;
  --hd-text: #242824;
  --hd-muted: #5c635a;
  --hd-border: rgba(36, 40, 36, 0.16);
  --hd-accent: #506344;
  --hd-accent-ink: #f7f6f2;
  --hd-sage: #dce3d4;
  background: var(--hd-bg);
  box-shadow: 0 14px 38px rgba(36, 40, 36, 0.16);
}
.bb-cli-drawer .bb-muted {
  color: var(--hd-muted);
}
.bb-cli-drawer .bb-chip {
  background: var(--hd-card);
  color: var(--hd-text);
  border-color: var(--hd-border);
}
.bb-cli-drawer .bb-input {
  background: var(--hd-card);
  color: var(--hd-text);
  border-color: var(--hd-border);
}
.bb-drawer-close,
.bb-send-btn {
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px solid var(--hd-border);
  background: var(--hd-card);
  color: var(--hd-text);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.bb-send-btn.primary {
  background: var(--hd-accent);
  border-color: var(--hd-accent);
  color: var(--hd-accent-ink);
}
.bb-send-btn:disabled,
.bb-drawer-close:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.bb-chat-feed {
  overflow-y: auto;
  display: grid;
  align-content: start;
  gap: 10px;
  padding: 10px;
  border-radius: 12px;
  background: var(--hd-surface);
  border: 1px solid var(--hd-border);
  min-height: 0;
}
.bb-msg {
  padding: 10px 12px;
  border-radius: 10px;
  font-size: 12.5px;
  line-height: 1.55;
  white-space: pre-wrap;
  word-break: break-word;
}
.bb-msg.user {
  justify-self: end;
  max-width: 88%;
  background: var(--hd-sage);
  color: var(--hd-text);
  border: 1px solid var(--hd-border);
}
.bb-msg.assistant {
  justify-self: stretch;
  background: var(--hd-card);
  color: var(--hd-text);
  border: 1px solid var(--hd-border);
}
.bb-msg-meta {
  font-size: 10.5px;
  color: var(--hd-muted);
  margin-bottom: 4px;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}
@media (max-width: 768px) {
  .bb-cli-drawer {
    left: 0;
    right: 0;
    top: auto;
    bottom: 0;
    width: 100%;
    height: 82dvh;
    max-height: 82dvh;
    border-radius: 20px 20px 0 0;
    padding-bottom: calc(14px + env(safe-area-inset-bottom, 0px));
  }
  .bb-drawer-close,
  .bb-send-btn,
  .bb-chip {
    min-height: 40px;
  }
  .bb-hide-mobile {
    display: none !important;
  }
}
@media (min-width: 769px) {
  .bb-mobile-only {
    display: none !important;
  }
}
`;

// src/components/HarknessDrawer.tsx
import { useAppApi } from "@kirocrew/app-sdk";
import { useEffect, useMemo, useRef, useState as useState2 } from "react";
import { createPortal } from "react-dom";

// src/components/MarkdownRenderer.tsx
import { Fragment, useState } from "react";
import { jsx, jsxs } from "react/jsx-runtime";
function CodeBlock({ lang, code }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1400);
    } catch {
    }
  }
  return /* @__PURE__ */ jsxs("div", { style: { margin: "8px 0", borderRadius: 8, overflow: "hidden", border: "1px solid var(--hd-border, rgba(128,128,128,0.25))", background: "#141813" }, children: [
    /* @__PURE__ */ jsxs("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", padding: "4px 10px", fontSize: 10.5, color: "#a6afa2", background: "rgba(255,255,255,0.04)", fontFamily: "ui-monospace, monospace" }, children: [
      /* @__PURE__ */ jsx("span", { children: lang || "text" }),
      /* @__PURE__ */ jsx("button", { type: "button", onClick: () => void copy(), style: { background: "transparent", border: "none", color: "#dce3d4", cursor: "pointer", fontSize: 10.5 }, children: copied ? "Copied" : "Copy" })
    ] }),
    /* @__PURE__ */ jsx("pre", { style: { margin: 0, padding: "8px 10px", overflowX: "auto", fontSize: 11.5, lineHeight: 1.45, color: "#f4f4e9", fontFamily: "ui-monospace, monospace" }, children: /* @__PURE__ */ jsx("code", { children: code }) })
  ] });
}
function renderInline(text) {
  const tokens = [];
  const re = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[([^\]]+)\]\((https?:\/\/[^)\s]+)\))/g;
  let last = 0;
  let k = 0;
  for (const m of text.matchAll(re)) {
    const start = m.index ?? 0;
    if (start > last) tokens.push(text.slice(last, start));
    const raw = m[0];
    if (raw.startsWith("`")) {
      tokens.push(
        /* @__PURE__ */ jsx("code", { style: { padding: "1px 4px", borderRadius: 4, background: "rgba(128,128,128,0.2)", fontFamily: "ui-monospace, monospace", fontSize: "0.9em" }, children: raw.slice(1, -1) }, k++)
      );
    } else if (raw.startsWith("**")) {
      tokens.push(/* @__PURE__ */ jsx("strong", { children: raw.slice(2, -2) }, k++));
    } else if (raw.startsWith("*")) {
      tokens.push(/* @__PURE__ */ jsx("em", { children: raw.slice(1, -1) }, k++));
    } else if (m[2] && m[3]) {
      tokens.push(
        /* @__PURE__ */ jsx("a", { href: m[3], target: "_blank", rel: "noopener noreferrer", style: { color: "var(--hd-accent, #7f9e6b)", textDecoration: "underline" }, children: m[2] }, k++)
      );
    }
    last = start + raw.length;
  }
  if (last < text.length) tokens.push(text.slice(last));
  return tokens;
}
function MarkdownRenderer({ text }) {
  const lines = text.replace(/\r\n/g, "\n").split("\n");
  const blocks = [];
  let i = 0;
  let key = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) {
      i++;
      continue;
    }
    if (line.trim().startsWith("```")) {
      const lang = line.trim().slice(3).trim();
      const codeLines = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        codeLines.push(lines[i]);
        i++;
      }
      if (i < lines.length) i++;
      blocks.push(/* @__PURE__ */ jsx(CodeBlock, { lang, code: codeLines.join("\n") }, key++));
      continue;
    }
    const hm = line.match(/^(#{1,4})\s+(.*)$/);
    if (hm) {
      const sz = hm[1].length === 1 ? 15 : hm[1].length === 2 ? 14 : 13;
      blocks.push(/* @__PURE__ */ jsx("div", { style: { fontWeight: 700, fontSize: sz, margin: "6px 0 3px", fontFamily: "Georgia, serif" }, children: renderInline(hm[2]) }, key++));
      i++;
      continue;
    }
    if (/^\s*[-*+]\s+/.test(line)) {
      const items = [];
      while (i < lines.length && /^\s*[-*+]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*[-*+]\s+/, ""));
        i++;
      }
      blocks.push(/* @__PURE__ */ jsx("ul", { style: { margin: "4px 0 6px", paddingLeft: 18 }, children: items.map((it, idx) => /* @__PURE__ */ jsx("li", { children: renderInline(it) }, idx)) }, key++));
      continue;
    }
    blocks.push(
      /* @__PURE__ */ jsx("div", { style: { marginBottom: 4 }, children: /* @__PURE__ */ jsx(Fragment, { children: renderInline(line) }) }, key++)
    );
    i++;
  }
  return /* @__PURE__ */ jsx("div", { style: { display: "grid", gap: 2, minWidth: 0 }, children: blocks });
}

// src/components/HarknessDrawer.tsx
import { Fragment as Fragment2, jsx as jsx2, jsxs as jsxs2 } from "react/jsx-runtime";
var SLASH_COMMANDS = [
  { cmd: "/help", desc: "Show all Harkness slash commands", autoRun: true },
  { cmd: "/doctor", desc: "Host RAM, SSD, model & endpoint diagnostics", autoRun: true },
  { cmd: "/mlx list", desc: "List local MLX models", autoRun: true },
  { cmd: "/mlx memory", desc: "Show 128 GB unified memory breakdown", autoRun: true },
  { cmd: "/mlx slots", desc: "Inspect active MLX KV cache slots", autoRun: true },
  { cmd: "/briefs", desc: "Regenerate research briefs from receipts", autoRun: true },
  { cmd: "/sync-check", desc: "Dry-run Google Drive & NotebookLM sync", autoRun: true },
  { cmd: "/plan ", desc: "Read-only architectural plan prompt", autoRun: false },
  { cmd: "/act ", desc: "Actionable implementation steps prompt", autoRun: false },
  { cmd: "/ask ", desc: "Direct natural-language query", autoRun: false }
];
var CLI_PRESETS = [
  { label: "/doctor", cmd: "/doctor" },
  { label: "/mlx memory", cmd: "/mlx memory" },
  { label: "/mlx list", cmd: "/mlx list" },
  { label: "/briefs", cmd: "/briefs" },
  { label: "/sync-check", cmd: "/sync-check" }
];
var CHAT_STARTERS = [
  "/help",
  "Summarize active campaign & latest receipts",
  "What are our open research blockers?"
];
function HarknessDrawer({ open, activeProject, onClose }) {
  const api = useAppApi();
  const apiRef = useRef(api);
  apiRef.current = api;
  const [mode, setMode] = useState2("chat");
  const [hdTheme, setHdTheme] = useState2("nocturne");
  const [studioOnline, setStudioOnline] = useState2(null);
  const [omlxOnline, setOmlxOnline] = useState2(null);
  const [models, setModels] = useState2([]);
  const [model, setModel] = useState2("");
  const [effort, setEffort] = useState2("medium");
  const [agentMode, setAgentMode] = useState2("ask");
  const [sessions, setSessions] = useState2([]);
  const [activeSessionId, setActiveSessionId] = useState2("");
  const [lastTelemetry, setLastTelemetry] = useState2("Ready");
  const [input, setInput] = useState2("");
  const [busy, setBusy] = useState2(false);
  const inFlightRef = useRef(false);
  const feedEndRef = useRef(null);
  const [messages, setMessages] = useState2([
    {
      role: "assistant",
      meta: "Harkness \xB7 TUI/Studio Parity",
      text: "Connected via host auth (no token prompt). Select **Model**, **Effort**, and **Mode** above, type `/` for **slash commands**, or query your grounded **Notebook**."
    }
  ]);
  useEffect(() => {
    if (!open) return;
    void apiRef.current.get(`${API}/fusion/harkness/sessions`).then((res) => {
      setStudioOnline(Boolean(res?.studio_online));
      setOmlxOnline(Boolean(res?.omlx_online));
      if (Array.isArray(res?.models) && res.models.length > 0) {
        setModels(res.models);
        if (!model) setModel(String(res.default_model || res.models[0]));
      }
      setSessions(Array.isArray(res?.sessions) ? res.sessions : []);
      if (res?.active_session_id && !activeSessionId) setActiveSessionId(String(res.active_session_id));
    }).catch(() => setStudioOnline(false));
  }, [open, activeSessionId, model]);
  useEffect(() => {
    feedEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, open]);
  useEffect(() => {
    if (!open) return;
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);
  const slashMatches = useMemo(() => {
    const trimmed = input.trimStart();
    if (!trimmed.startsWith("/")) return [];
    const q = trimmed.toLowerCase();
    return SLASH_COMMANDS.filter((c) => c.cmd.toLowerCase().startsWith(q) || q === "/");
  }, [input]);
  if (!open) return null;
  async function newSession() {
    try {
      const res = await api.post(`${API}/fusion/harkness/sessions`, {});
      const sid = res?.session?.id;
      if (sid) {
        setActiveSessionId(String(sid));
        setSessions((prev) => [res.session, ...prev]);
        setMessages([{ role: "assistant", meta: `Session ${String(sid).slice(0, 8)}`, text: "Started a fresh Harkness session." }]);
      }
    } catch {
    }
  }
  async function dispatch(textOverride, forcedMode) {
    const activeMode = forcedMode ?? mode;
    const raw = (textOverride ?? input).trim();
    if (!raw || inFlightRef.current) return;
    inFlightRef.current = true;
    setBusy(true);
    if (!textOverride) setInput("");
    setMessages((prev) => [...prev, { role: "user", meta: `${activeMode.toUpperCase()} \xB7 ${agentMode}/${effort}`, text: raw }]);
    try {
      if (activeMode === "notebook") {
        const res = await api.post(`${API}/fusion/pipeline/notebook/ask`, {
          question: raw,
          experiment_id: activeProject
        });
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            meta: `NotebookLM \xB7 ${res.mode || "grounded"}`,
            text: res.answer || res.error || "No response from grounded notebook.",
            citations: Array.isArray(res.citations) ? res.citations : []
          }
        ]);
      } else {
        const res = await api.post(`${API}/fusion/harkness/command`, {
          mode: activeMode,
          command: activeMode === "cli" || raw.startsWith("/") ? raw : "",
          prompt: activeMode === "chat" && !raw.startsWith("/") ? raw : "",
          experiment_id: activeProject,
          model: model || void 0,
          effort,
          agent_mode: agentMode,
          session_id: activeSessionId || void 0
        });
        const dur = res.duration_ms != null ? `${res.duration_ms}ms` : "";
        const tok = res.usage?.total_tokens ? `${res.usage.total_tokens} tok` : "";
        setLastTelemetry([res.model || model || "local", res.effort || effort, res.agent_mode || agentMode, tok, dur].filter(Boolean).join(" \xB7 "));
        const tag = res.routed_as === "slash_help" ? "Harkness \xB7 Slash Help" : res.routed_as === "omlx_chat" ? `Harkness \xB7 ${res.model || model} (${res.effort || effort})` : `CLI \xB7 exit ${res.returncode ?? 0}${dur ? ` \xB7 ${dur}` : ""}`;
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            meta: tag,
            text: res.output || res.error || "(no output)",
            reasoning: res.reasoning || null,
            tool_calls: Array.isArray(res.tool_calls) ? res.tool_calls : void 0
          }
        ]);
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          meta: "Error",
          text: err instanceof Error ? err.message : String(err)
        }
      ]);
    } finally {
      inFlightRef.current = false;
      setBusy(false);
    }
  }
  const selectStyle = {
    padding: "4px 6px",
    borderRadius: 6,
    border: "1px solid var(--hd-border)",
    background: "var(--hd-card)",
    color: "var(--hd-text)",
    fontSize: 11,
    minWidth: 0,
    maxWidth: "100%"
  };
  const drawerNode = /* @__PURE__ */ jsxs2(Fragment2, { children: [
    /* @__PURE__ */ jsx2("div", { className: "bb-drawer-backdrop", onClick: onClose, "aria-hidden": "true" }),
    /* @__PURE__ */ jsxs2("aside", { className: "bb-cli-drawer", "data-hd-theme": hdTheme, "aria-label": "Harkness TUI & Studio Drawer", children: [
      /* @__PURE__ */ jsxs2("div", { style: { display: "grid", gap: 6 }, children: [
        /* @__PURE__ */ jsxs2("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }, children: [
          /* @__PURE__ */ jsxs2("div", { style: { minWidth: 0 }, children: [
            /* @__PURE__ */ jsxs2("strong", { style: { fontFamily: "Georgia, serif", fontSize: 15 }, children: [
              "\u2726 Harkness ",
              studioOnline ? "\xB7 Studio" : "",
              " ",
              omlxOnline ? "\xB7 MLX" : ""
            ] }),
            /* @__PURE__ */ jsxs2("div", { style: { fontSize: 11, color: "var(--hd-muted)" }, children: [
              activeProject ? `Campaign: ${activeProject}` : "Workspace",
              " \xB7 ",
              sessions.length,
              " sessions"
            ] })
          ] }),
          /* @__PURE__ */ jsxs2("div", { style: { display: "flex", gap: 6, flexShrink: 0 }, children: [
            /* @__PURE__ */ jsx2("button", { type: "button", className: "bb-drawer-close", onClick: () => void newSession(), children: "+ New" }),
            /* @__PURE__ */ jsx2(
              "button",
              {
                type: "button",
                className: "bb-drawer-close",
                onClick: () => setHdTheme((t) => t === "nocturne" ? "grimoire" : "nocturne"),
                children: hdTheme === "nocturne" ? "Grimoire" : "Nocturne"
              }
            ),
            /* @__PURE__ */ jsx2("button", { type: "button", className: "bb-drawer-close", onClick: onClose, children: "Close" })
          ] })
        ] }),
        /* @__PURE__ */ jsxs2("div", { style: { display: "grid", gridTemplateColumns: "minmax(0, 1.4fr) auto auto", gap: 6 }, children: [
          /* @__PURE__ */ jsx2("select", { "aria-label": "Model", style: selectStyle, value: model, onChange: (e) => setModel(e.target.value), children: models.length === 0 ? /* @__PURE__ */ jsx2("option", { value: "", children: "auto-select" }) : models.map((m) => /* @__PURE__ */ jsx2("option", { value: m, children: m }, m)) }),
          /* @__PURE__ */ jsxs2("select", { "aria-label": "Effort", style: selectStyle, value: effort, onChange: (e) => setEffort(e.target.value), children: [
            /* @__PURE__ */ jsx2("option", { value: "low", children: "Effort: Low" }),
            /* @__PURE__ */ jsx2("option", { value: "medium", children: "Effort: Med" }),
            /* @__PURE__ */ jsx2("option", { value: "high", children: "Effort: High" })
          ] }),
          /* @__PURE__ */ jsxs2("select", { "aria-label": "Agent Mode", style: selectStyle, value: agentMode, onChange: (e) => setAgentMode(e.target.value), children: [
            /* @__PURE__ */ jsx2("option", { value: "ask", children: "ask" }),
            /* @__PURE__ */ jsx2("option", { value: "plan", children: "plan" }),
            /* @__PURE__ */ jsx2("option", { value: "act", children: "act" }),
            /* @__PURE__ */ jsx2("option", { value: "auto", children: "auto" })
          ] })
        ] }),
        /* @__PURE__ */ jsx2("div", { style: { display: "flex", gap: 6 }, children: ["chat", "cli", "notebook"].map((m) => /* @__PURE__ */ jsx2(
          "button",
          {
            type: "button",
            className: "bb-chip",
            onClick: () => setMode(m),
            "aria-pressed": mode === m,
            style: {
              flex: 1,
              textAlign: "center",
              ...mode === m ? { background: "var(--hd-accent)", color: "var(--hd-accent-ink)", borderColor: "var(--hd-accent)" } : {}
            },
            children: m === "chat" ? "Chat" : m === "cli" ? "CLI" : "Notebook"
          },
          m
        )) })
      ] }),
      mode === "cli" ? /* @__PURE__ */ jsx2("div", { className: "bb-preset-rail", children: CLI_PRESETS.map((p) => /* @__PURE__ */ jsx2("button", { type: "button", className: "bb-chip", disabled: busy, onClick: () => void dispatch(p.cmd, "cli"), children: p.label }, p.cmd)) }) : mode === "chat" ? /* @__PURE__ */ jsx2("div", { className: "bb-preset-rail", children: CHAT_STARTERS.map((s) => /* @__PURE__ */ jsx2("button", { type: "button", className: "bb-chip", disabled: busy, onClick: () => void dispatch(s, "chat"), children: s }, s)) }) : /* @__PURE__ */ jsxs2("div", { style: { fontSize: 12, color: "var(--hd-muted)" }, children: [
        "Grounded Q&A over ",
        /* @__PURE__ */ jsx2("strong", { children: "AI Research (Gemini Hub)" }),
        " & local verified receipts."
      ] }),
      /* @__PURE__ */ jsxs2("div", { className: "bb-chat-feed", role: "log", "aria-live": "polite", children: [
        messages.map((m, idx) => /* @__PURE__ */ jsxs2("div", { className: `bb-msg ${m.role}`, children: [
          /* @__PURE__ */ jsx2("div", { className: "bb-msg-meta", children: m.meta }),
          m.reasoning && /* @__PURE__ */ jsxs2("details", { style: { marginBottom: 6, fontSize: 11.5, color: "var(--hd-muted)" }, children: [
            /* @__PURE__ */ jsx2("summary", { style: { cursor: "pointer" }, children: "Thinking trace" }),
            /* @__PURE__ */ jsx2("div", { style: { marginTop: 4, whiteSpace: "pre-wrap" }, children: m.reasoning })
          ] }),
          m.tool_calls && m.tool_calls.length > 0 && /* @__PURE__ */ jsx2("div", { style: { display: "grid", gap: 4, marginBottom: 6 }, children: m.tool_calls.map((tc, ti) => /* @__PURE__ */ jsxs2("details", { style: { border: "1px solid var(--hd-border)", borderRadius: 7, padding: "4px 8px", fontSize: 11 }, children: [
            /* @__PURE__ */ jsxs2("summary", { style: { cursor: "pointer", fontFamily: "ui-monospace, monospace" }, children: [
              tc.status === "ok" ? "\u2713" : "\u2717",
              " ",
              tc.name,
              " ",
              tc.duration_ms != null ? `(${tc.duration_ms}ms)` : ""
            ] }),
            tc.output && /* @__PURE__ */ jsx2("pre", { style: { margin: "6px 0 0", overflowX: "auto", fontSize: 11, whiteSpace: "pre-wrap" }, children: tc.output })
          ] }, tc.id || ti)) }),
          m.role === "assistant" ? /* @__PURE__ */ jsx2(MarkdownRenderer, { text: m.text }) : /* @__PURE__ */ jsx2("div", { children: m.text }),
          m.citations && m.citations.length > 0 && /* @__PURE__ */ jsxs2("div", { style: { marginTop: 8, paddingTop: 6, borderTop: "1px solid var(--hd-border)", fontSize: 11.5 }, children: [
            /* @__PURE__ */ jsx2("strong", { children: "Sources:" }),
            " ",
            m.citations.join(" \xB7 ")
          ] })
        ] }, idx)),
        /* @__PURE__ */ jsx2("div", { ref: feedEndRef })
      ] }),
      /* @__PURE__ */ jsxs2("div", { style: { display: "grid", gap: 6 }, children: [
        slashMatches.length > 0 && /* @__PURE__ */ jsx2("div", { className: "bb-slash-menu", role: "listbox", "aria-label": "Harkness Slash Commands", children: slashMatches.map((item) => /* @__PURE__ */ jsxs2(
          "button",
          {
            type: "button",
            className: "bb-slash-item",
            onClick: () => {
              if (item.autoRun) {
                setInput("");
                void dispatch(item.cmd, "cli");
              } else {
                setInput(item.cmd);
              }
            },
            children: [
              /* @__PURE__ */ jsx2("strong", { style: { fontFamily: "ui-monospace, monospace" }, children: item.cmd.trim() }),
              /* @__PURE__ */ jsx2("span", { style: { color: "var(--hd-muted)" }, children: item.desc })
            ]
          },
          item.cmd
        )) }),
        /* @__PURE__ */ jsxs2(
          "form",
          {
            style: { display: "flex", gap: 8, alignItems: "center" },
            onSubmit: (e) => {
              e.preventDefault();
              void dispatch();
            },
            children: [
              /* @__PURE__ */ jsx2(
                "input",
                {
                  className: `bb-input ${mode === "cli" ? "bb-mono" : ""}`,
                  style: { flex: 1, minWidth: 0, padding: "8px 10px", borderRadius: 8, border: "1px solid var(--hd-border)", background: "var(--hd-card)", color: "var(--hd-text)" },
                  placeholder: mode === "chat" ? "Type / for slash commands, or chat naturally\u2026" : mode === "cli" ? "/doctor | /mlx memory | /briefs\u2026" : "Ask grounded AI Research Notebook\u2026",
                  value: input,
                  onChange: (e) => setInput(e.target.value)
                }
              ),
              /* @__PURE__ */ jsx2("button", { type: "submit", className: "bb-send-btn primary", disabled: busy || !input.trim(), children: busy ? "Sending\u2026" : mode === "cli" ? "Run" : "Send" })
            ]
          }
        )
      ] }),
      /* @__PURE__ */ jsxs2("div", { style: { display: "flex", justifyContent: "space-between", fontSize: 10.5, color: "var(--hd-muted)", fontFamily: "ui-monospace, monospace" }, children: [
        /* @__PURE__ */ jsx2("span", { children: lastTelemetry }),
        /* @__PURE__ */ jsxs2("span", { children: [
          ":8420 ",
          studioOnline ? "up" : "down",
          " \xB7 :8199 ",
          omlxOnline ? "up" : "down"
        ] })
      ] })
    ] })
  ] });
  return typeof document !== "undefined" ? createPortal(drawerNode, document.body) : drawerNode;
}

// src/views/BenchmarksTab.tsx
import { useAppApi as useAppApi2 } from "@kirocrew/app-sdk";
import { Badge, Btn, Card, CardTitle, EmptyState, SegmentedControl } from "@kirocrew/app-sdk/ui";
import { useCallback, useEffect as useEffect2, useRef as useRef2, useState as useState3 } from "react";
import { jsx as jsx3, jsxs as jsxs3 } from "react/jsx-runtime";
function BenchmarksTab({ activeProject, workerOnline }) {
  const api = useAppApi2();
  const apiRef = useRef2(api);
  apiRef.current = api;
  const [track, setTrack] = useState3("all");
  const [offset, setOffset] = useState3(0);
  const [ledger, setLedger] = useState3(null);
  const [ledgerError, setLedgerError] = useState3(null);
  const [sub, setSub] = useState3("matrix");
  const [comparison, setComparison] = useState3(null);
  const [suites, setSuites] = useState3([]);
  const [traces, setTraces] = useState3([]);
  const [pelican, setPelican] = useState3(null);
  const [suite, setSuite] = useState3("gsm8k");
  const [candidate, setCandidate] = useState3(activeProject || "qwen2-0.5b-abliterated");
  const [limit, setLimit] = useState3(10);
  useEffect2(() => {
    if (activeProject) setCandidate(activeProject);
  }, [activeProject]);
  const [liveEval, setLiveEval] = useState3(false);
  const [running, setRunning] = useState3(false);
  const [runResult, setRunResult] = useState3(null);
  const [error, setError] = useState3(null);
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
  useEffect2(() => {
    void load();
  }, [load]);
  useEffect2(() => {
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
  return /* @__PURE__ */ jsxs3("div", { className: "bb-stack", children: [
    /* @__PURE__ */ jsxs3(Card, { children: [
      /* @__PURE__ */ jsxs3("div", { className: "bb-between", children: [
        /* @__PURE__ */ jsxs3("div", { children: [
          /* @__PURE__ */ jsx3(CardTitle, { children: "Evaluation Receipt Ledger" }),
          /* @__PURE__ */ jsx3("div", { className: "bb-muted bb-mono", children: "eval_receipt_v1.jsonl \xB7 paired McNemar gate \xB7 n=150" })
        ] }),
        /* @__PURE__ */ jsx3(SegmentedControl, { value: track, onChange: (v) => {
          setTrack(v);
          setOffset(0);
        }, segments: [{ key: "all", label: "All" }, { key: "agent", label: "Agent Track" }, { key: "weight", label: "Weight Track" }] })
      ] }),
      ledgerError ? /* @__PURE__ */ jsxs3("p", { className: "bb-muted", children: [
        "Ledger unavailable: ",
        ledgerError
      ] }) : !ledger ? /* @__PURE__ */ jsx3("p", { className: "bb-muted", children: "Loading ledger\u2026" }) : ledger.status !== "available" ? /* @__PURE__ */ jsxs3("p", { className: "bb-muted", children: [
        "Ledger status: ",
        ledger.status
      ] }) : ledger.receipts.length === 0 ? /* @__PURE__ */ jsx3(EmptyState, { title: "No receipts found" }) : /* @__PURE__ */ jsx3("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs3("table", { className: "bb-table", children: [
        /* @__PURE__ */ jsx3("thead", { children: /* @__PURE__ */ jsxs3("tr", { children: [
          /* @__PURE__ */ jsx3("th", { children: "Receipt" }),
          /* @__PURE__ */ jsx3("th", { children: "Track" }),
          /* @__PURE__ */ jsx3("th", { children: "McNemar Gate \xB7 n=150" }),
          /* @__PURE__ */ jsx3("th", { children: "Provenance" })
        ] }) }),
        /* @__PURE__ */ jsx3("tbody", { children: ledger.receipts.map((r, i) => /* @__PURE__ */ jsxs3("tr", { children: [
          /* @__PURE__ */ jsx3("td", { children: String(r.run_id ?? r.id ?? r.timestamp ?? `Receipt ${offset + i + 1}`) }),
          /* @__PURE__ */ jsx3("td", { children: /* @__PURE__ */ jsx3(Badge, { variant: "muted", children: String(r.track ?? "unknown") }) }),
          /* @__PURE__ */ jsx3("td", { children: /* @__PURE__ */ jsxs3(Badge, { variant: "muted", children: [
            String(r.mcnemar_verdict ?? r.mcnemar_gate ?? "unknown"),
            " \xB7 n=",
            String(r.n ?? r.sample_size ?? "unknown")
          ] }) }),
          /* @__PURE__ */ jsx3("td", { children: /* @__PURE__ */ jsxs3("details", { children: [
            /* @__PURE__ */ jsx3("summary", { children: "View provenance" }),
            /* @__PURE__ */ jsxs3("div", { className: "bb-mono", children: [
              "git_sha: ",
              String(r.git_sha ?? "unknown"),
              /* @__PURE__ */ jsx3("br", {}),
              "occamy_verdict: ",
              String(r.occamy_verdict ?? "unknown")
            ] })
          ] }) })
        ] }, offset + i)) })
      ] }) }),
      ledger?.status === "available" && /* @__PURE__ */ jsxs3("div", { className: "bb-between bb-pagination", children: [
        /* @__PURE__ */ jsx3("span", { className: "bb-muted", children: ledger.total ? `${offset + 1}\u2013${Math.min(offset + ledger.receipts.length, ledger.total)} of ${ledger.total}` : "0 receipts" }),
        /* @__PURE__ */ jsxs3("div", { className: "bb-row", children: [
          /* @__PURE__ */ jsx3(Btn, { disabled: offset === 0, onClick: () => setOffset(Math.max(0, offset - 20)), children: "Previous" }),
          /* @__PURE__ */ jsx3(Btn, { disabled: offset + 20 >= ledger.total, onClick: () => setOffset(offset + 20), children: "Next" })
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsxs3("div", { className: "bb-between", children: [
      /* @__PURE__ */ jsx3(
        SegmentedControl,
        {
          value: sub,
          onChange: (v) => setSub(v),
          segments: [
            { key: "matrix", label: "Scorecard Matrix" },
            { key: "runner", label: `Suite Runner (${suites.length})` },
            { key: "traces", label: `Traces (${traces.length}) & Pelican` }
          ]
        }
      ),
      /* @__PURE__ */ jsx3(Btn, { onClick: () => void load(), children: "Refresh" })
    ] }),
    error && /* @__PURE__ */ jsxs3(Card, { children: [
      /* @__PURE__ */ jsx3(Badge, { variant: "warn", children: "error" }),
      " ",
      error
    ] }),
    sub === "matrix" && /* @__PURE__ */ jsxs3(Card, { children: [
      /* @__PURE__ */ jsx3("div", { className: "bb-between", style: { marginBottom: 10 }, children: /* @__PURE__ */ jsxs3("div", { children: [
        /* @__PURE__ */ jsxs3(CardTitle, { children: [
          "Scorecard Matrix \xB7 ",
          activeProject
        ] }),
        /* @__PURE__ */ jsxs3("div", { className: "bb-muted", children: [
          "n/suite: ",
          comparison?.n_per_suite ?? "unknown",
          " \xB7 Baseline: ",
          comparison?.has_baseline ? "Same-Class Present" : "absent",
          " \xB7 Head-to-Head: ",
          comparison?.has_head_to_head ? "present" : "absent"
        ] })
      ] }) }),
      rows.length === 0 ? /* @__PURE__ */ jsx3(EmptyState, { title: "No comparison scorecard on disk for this project" }) : /* @__PURE__ */ jsx3("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs3("table", { className: "bb-table", children: [
        /* @__PURE__ */ jsx3("thead", { children: /* @__PURE__ */ jsxs3("tr", { children: [
          /* @__PURE__ */ jsx3("th", { children: "Suite" }),
          /* @__PURE__ */ jsx3("th", { children: "Category" }),
          /* @__PURE__ */ jsx3("th", { children: "Base" }),
          /* @__PURE__ */ jsx3("th", { children: "Champion" }),
          /* @__PURE__ */ jsx3("th", { children: "Delta" }),
          /* @__PURE__ */ jsx3("th", { children: "McNemar Gate" })
        ] }) }),
        /* @__PURE__ */ jsx3("tbody", { children: rows.map((r) => /* @__PURE__ */ jsxs3("tr", { children: [
          /* @__PURE__ */ jsx3("td", { children: r.suite }),
          /* @__PURE__ */ jsx3("td", { className: "bb-mono", children: r.category }),
          /* @__PURE__ */ jsx3("td", { className: "bb-mono", children: fmtPct(r.base) }),
          /* @__PURE__ */ jsx3("td", { className: "bb-mono", children: fmtPct(r.champion) }),
          /* @__PURE__ */ jsx3("td", { className: "bb-mono", children: r.delta != null ? `${Number(r.delta) >= 0 ? "+" : ""}${Number(r.delta).toFixed(1)}%` : "unknown" }),
          /* @__PURE__ */ jsx3("td", { className: "bb-mono", children: /* @__PURE__ */ jsx3(Badge, { variant: r.mcnemar_p != null && Number(r.mcnemar_p) < 0.05 ? "ok" : "muted", children: r.mcnemar_p != null ? `p=${Number(r.mcnemar_p).toFixed(4)}` : "untested" }) })
        ] }, r.suite)) })
      ] }) })
    ] }),
    sub === "runner" && /* @__PURE__ */ jsxs3("div", { className: "bb-split", children: [
      /* @__PURE__ */ jsxs3(Card, { children: [
        /* @__PURE__ */ jsx3(CardTitle, { children: "Ground-Truth Flight Runner" }),
        /* @__PURE__ */ jsx3("div", { className: "bb-muted", style: { marginBottom: 12 }, children: "Requires the MLX Worker online. Uncached suites return explicit cache_miss (zero synthetic samples)." }),
        /* @__PURE__ */ jsxs3("div", { style: { display: "grid", gap: 10 }, children: [
          /* @__PURE__ */ jsxs3("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Candidate",
            /* @__PURE__ */ jsxs3("select", { className: "bb-select", value: candidate, onChange: (e) => setCandidate(e.target.value), children: [
              /* @__PURE__ */ jsxs3("option", { value: activeProject, children: [
                activeProject,
                " (active campaign)"
              ] }),
              /* @__PURE__ */ jsx3("option", { value: "qwen2-0.5b-abliterated", children: "qwen2-0.5b-abliterated" }),
              /* @__PURE__ */ jsx3("option", { value: "gemma4_base", children: "gemma4_base" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs3("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Benchmark Suite",
            /* @__PURE__ */ jsx3("select", { className: "bb-select", value: suite, onChange: (e) => setSuite(e.target.value), children: suites.map((s) => /* @__PURE__ */ jsxs3("option", { value: s.id, children: [
              s.name,
              " (",
              s.category,
              ")"
            ] }, s.id)) })
          ] }),
          /* @__PURE__ */ jsxs3("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Sample Limit",
            /* @__PURE__ */ jsx3(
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
          /* @__PURE__ */ jsxs3("label", { className: "bb-row", style: { fontSize: 12 }, children: [
            /* @__PURE__ */ jsx3(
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
          /* @__PURE__ */ jsx3(Btn, { primary: true, disabled: running || !workerOnline, onClick: () => void runFlight(), children: running ? "Evaluating\u2026" : workerOnline ? "Run Verification Flight" : "Start MLX Worker in Overview" })
        ] }),
        runResult && /* @__PURE__ */ jsxs3("div", { style: { marginTop: 12 }, children: [
          /* @__PURE__ */ jsx3(Badge, { variant: runResult.status === "ok" ? "ok" : "warn", children: runResult.status }),
          /* @__PURE__ */ jsx3("div", { className: "bb-mono", style: { marginTop: 6, fontSize: 12 }, children: runResult.status === "ok" ? `${fmtPct(runResult.accuracy)} (${runResult.passed_samples}/${runResult.evaluated_samples})${runResult.latency_ms != null ? ` \xB7 ${runResult.latency_ms} ms` : ""}${runResult.source ? ` \xB7 ${runResult.source}` : ""}` : runResult.message || runResult.error || "No cached samples" })
        ] })
      ] }),
      /* @__PURE__ */ jsxs3(Card, { children: [
        /* @__PURE__ */ jsx3(CardTitle, { children: "15 Integrated Evaluation Suites" }),
        /* @__PURE__ */ jsx3("div", { className: "bb-grid-4", style: { marginTop: 10 }, children: suites.map((s) => /* @__PURE__ */ jsxs3(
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
              /* @__PURE__ */ jsxs3("div", { className: "bb-between", children: [
                /* @__PURE__ */ jsx3("strong", { style: { fontSize: 13 }, children: s.name }),
                /* @__PURE__ */ jsxs3(Badge, { variant: "muted", children: [
                  s.default_samples,
                  "n"
                ] })
              ] }),
              /* @__PURE__ */ jsx3("div", { className: "bb-muted", children: s.category }),
              /* @__PURE__ */ jsx3(Btn, { onClick: () => setSuite(s.id), children: "Select" })
            ]
          },
          s.id
        )) })
      ] })
    ] }),
    sub === "traces" && /* @__PURE__ */ jsxs3("div", { className: "bb-grid-2", children: [
      /* @__PURE__ */ jsxs3(Card, { children: [
        /* @__PURE__ */ jsxs3(CardTitle, { children: [
          "Raw .jsonl Evaluation Traces (",
          traces.length,
          ")"
        ] }),
        traces.length === 0 ? /* @__PURE__ */ jsx3(EmptyState, { title: "No .jsonl sample traces found" }) : /* @__PURE__ */ jsx3("div", { className: "bb-table-wrap", style: { marginTop: 10 }, children: /* @__PURE__ */ jsxs3("table", { className: "bb-table", children: [
          /* @__PURE__ */ jsx3("thead", { children: /* @__PURE__ */ jsxs3("tr", { children: [
            /* @__PURE__ */ jsx3("th", { children: "Suite" }),
            /* @__PURE__ */ jsx3("th", { children: "Prompt" }),
            /* @__PURE__ */ jsx3("th", { children: "Expected" }),
            /* @__PURE__ */ jsx3("th", { children: "Result" })
          ] }) }),
          /* @__PURE__ */ jsx3("tbody", { children: traces.slice(0, 25).map((t, i) => /* @__PURE__ */ jsxs3("tr", { children: [
            /* @__PURE__ */ jsx3("td", { className: "bb-mono", children: t.suite || "unknown" }),
            /* @__PURE__ */ jsx3("td", { children: String(t.prompt || "").slice(0, 90) }),
            /* @__PURE__ */ jsx3("td", { className: "bb-mono", children: String(t.expected || "").slice(0, 30) }),
            /* @__PURE__ */ jsx3("td", { children: /* @__PURE__ */ jsx3(Badge, { variant: t.passed ? "ok" : "warn", children: t.passed ? "PASS" : "FAIL" }) })
          ] }, i)) })
        ] }) })
      ] }),
      /* @__PURE__ */ jsxs3(Card, { children: [
        /* @__PURE__ */ jsx3(CardTitle, { children: "Pelican Spatial Geometry Showcase" }),
        pelicanModels.length === 0 ? /* @__PURE__ */ jsx3(EmptyState, { title: "No Pelican showcase reports found" }) : /* @__PURE__ */ jsx3("div", { className: "bb-table-wrap", style: { marginTop: 10 }, children: /* @__PURE__ */ jsxs3("table", { className: "bb-table", children: [
          /* @__PURE__ */ jsx3("thead", { children: /* @__PURE__ */ jsxs3("tr", { children: [
            /* @__PURE__ */ jsx3("th", { children: "Model" }),
            /* @__PURE__ */ jsx3("th", { children: "Structural" }),
            /* @__PURE__ */ jsx3("th", { children: "Perceptual" }),
            /* @__PURE__ */ jsx3("th", { children: "Rigor" })
          ] }) }),
          /* @__PURE__ */ jsx3("tbody", { children: pelicanModels.map((m, i) => /* @__PURE__ */ jsxs3("tr", { children: [
            /* @__PURE__ */ jsx3("td", { children: m.model || m.model_name || `Model ${i + 1}` }),
            /* @__PURE__ */ jsx3("td", { className: "bb-mono", children: m.structural_score ?? "unknown" }),
            /* @__PURE__ */ jsx3("td", { className: "bb-mono", children: m.perceptual_score ?? "unknown" }),
            /* @__PURE__ */ jsx3("td", { className: "bb-mono", children: m.visual_rigor_score ?? "unknown" })
          ] }, i)) })
        ] }) })
      ] })
    ] })
  ] });
}

// src/views/LibraryTab.tsx
import { useAppApi as useAppApi3 } from "@kirocrew/app-sdk";
import { Badge as Badge2, Btn as Btn3, Card as Card2, CardTitle as CardTitle2, EmptyState as EmptyState2 } from "@kirocrew/app-sdk/ui";
import { useCallback as useCallback2, useEffect as useEffect3, useMemo as useMemo2, useRef as useRef3, useState as useState5 } from "react";

// src/components/MarkdownReader.tsx
import { Btn as Btn2 } from "@kirocrew/app-sdk/ui";
import { Fragment as Fragment3, useState as useState4 } from "react";
import { Fragment as Fragment4, jsx as jsx4, jsxs as jsxs4 } from "react/jsx-runtime";
function renderInline2(text) {
  const tokens = [];
  const re = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[([^\]]+)\]\((https?:\/\/[^)\s]+)\))/g;
  let last = 0;
  let idx = 0;
  for (const m of text.matchAll(re)) {
    const start = m.index ?? 0;
    if (start > last) tokens.push(text.slice(last, start));
    const raw = m[0];
    if (raw.startsWith("`")) {
      tokens.push(/* @__PURE__ */ jsx4("code", { children: raw.slice(1, -1) }, idx++));
    } else if (raw.startsWith("**")) {
      tokens.push(/* @__PURE__ */ jsx4("strong", { children: raw.slice(2, -2) }, idx++));
    } else if (raw.startsWith("*")) {
      tokens.push(/* @__PURE__ */ jsx4("em", { children: raw.slice(1, -1) }, idx++));
    } else if (m[2] && m[3]) {
      tokens.push(
        /* @__PURE__ */ jsx4("a", { className: "bb-link", href: m[3], target: "_blank", rel: "noopener noreferrer", children: m[2] }, idx++)
      );
    }
    last = start + raw.length;
  }
  if (last < text.length) tokens.push(text.slice(last));
  return tokens;
}
function splitTableRow(line) {
  const trimmed = line.trim().replace(/^\|/, "").replace(/\|$/, "");
  return trimmed.split("|").map((c) => c.trim());
}
function isTableSep(line) {
  const t = line.trim();
  return t.includes("|") && /^\|?[\s:|-]+\|?$/.test(t) && t.includes("-");
}
function isHr(line) {
  return /^(\*{3,}|-{3,}|_{3,})\s*$/.test(line.trim());
}
function renderMarkdownBlocks(md) {
  const lines = md.replace(/\r\n/g, "\n").split("\n");
  const out = [];
  let i = 0;
  let k = 0;
  while (i < lines.length) {
    const prevI = i;
    const line = lines[i];
    if (!line.trim()) {
      i++;
      continue;
    }
    if (line.trim().startsWith("```")) {
      const codeLines = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        codeLines.push(lines[i]);
        i++;
      }
      if (i < lines.length) i++;
      out.push(
        /* @__PURE__ */ jsx4("pre", { className: "bb-md-code", children: /* @__PURE__ */ jsx4("code", { children: codeLines.join("\n") }) }, k++)
      );
      continue;
    }
    const hm = line.match(/^(#{1,6})\s*(.*)$/);
    if (hm) {
      const lvl = Math.min(4, hm[1].length);
      const inner = renderInline2(hm[2] || "");
      if (lvl === 1) out.push(/* @__PURE__ */ jsx4("h1", { children: inner }, k++));
      else if (lvl === 2) out.push(/* @__PURE__ */ jsx4("h2", { children: inner }, k++));
      else if (lvl === 3) out.push(/* @__PURE__ */ jsx4("h3", { children: inner }, k++));
      else out.push(/* @__PURE__ */ jsx4("h4", { children: inner }, k++));
      i++;
      continue;
    }
    if (isHr(line)) {
      out.push(/* @__PURE__ */ jsx4("hr", { style: { border: "none", borderTop: "1px solid var(--bb-border)", margin: "12px 0" } }, k++));
      i++;
      continue;
    }
    if (line.includes("|") && i + 1 < lines.length && isTableSep(lines[i + 1])) {
      const headers = splitTableRow(line);
      i += 2;
      const rows = [];
      while (i < lines.length && lines[i].includes("|") && lines[i].trim() !== "") {
        rows.push(splitTableRow(lines[i]));
        i++;
      }
      out.push(
        /* @__PURE__ */ jsx4("div", { className: "bb-table-wrap", style: { margin: "10px 0" }, children: /* @__PURE__ */ jsxs4("table", { className: "bb-table", children: [
          /* @__PURE__ */ jsx4("thead", { children: /* @__PURE__ */ jsx4("tr", { children: headers.map((h, ci) => /* @__PURE__ */ jsx4("th", { children: renderInline2(h) }, ci)) }) }),
          /* @__PURE__ */ jsx4("tbody", { children: rows.map((r, ri) => /* @__PURE__ */ jsx4("tr", { children: headers.map((_, ci) => /* @__PURE__ */ jsx4("td", { children: renderInline2(r[ci] ?? "") }, ci)) }, ri)) })
        ] }) }, k++)
      );
      continue;
    }
    if (line.trim().startsWith(">")) {
      const qLines = [];
      while (i < lines.length && lines[i].trim().startsWith(">")) {
        qLines.push(lines[i].replace(/^\s*>\s?/, ""));
        i++;
      }
      out.push(/* @__PURE__ */ jsx4("blockquote", { children: renderInline2(qLines.join(" ")) }, k++));
      continue;
    }
    if (/^\s*[-*+]\s+/.test(line)) {
      const items = [];
      while (i < lines.length && /^\s*[-*+]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*[-*+]\s+/, ""));
        i++;
      }
      out.push(/* @__PURE__ */ jsx4("ul", { children: items.map((it, idx) => /* @__PURE__ */ jsx4("li", { children: renderInline2(it) }, idx)) }, k++));
      continue;
    }
    if (/^\s*\d+\.\s+/.test(line)) {
      const items = [];
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*\d+\.\s+/, ""));
        i++;
      }
      out.push(/* @__PURE__ */ jsx4("ol", { children: items.map((it, idx) => /* @__PURE__ */ jsx4("li", { children: renderInline2(it) }, idx)) }, k++));
      continue;
    }
    const pLines = [];
    while (i < lines.length && lines[i].trim() !== "" && !lines[i].trim().startsWith("```") && !/^#{1,6}\s*/.test(lines[i]) && !isHr(lines[i]) && !lines[i].trim().startsWith(">") && !/^\s*[-*+]\s+/.test(lines[i]) && !/^\s*\d+\.\s+/.test(lines[i]) && !(lines[i].includes("|") && i + 1 < lines.length && isTableSep(lines[i + 1]))) {
      pLines.push(lines[i]);
      i++;
    }
    if (i === prevI) {
      pLines.push(lines[i]);
      i++;
    }
    out.push(
      /* @__PURE__ */ jsx4("p", { children: pLines.map((pl, idx) => /* @__PURE__ */ jsxs4(Fragment3, { children: [
        idx > 0 && " ",
        renderInline2(pl)
      ] }, idx)) }, k++)
    );
  }
  return out;
}
function MarkdownReader({ content, relPath, publicSafe, onSyncNotebook, onStageExport, pipelineBusy }) {
  const [rawMode, setRawMode] = useState4(false);
  const [night, setNight] = useState4(false);
  const [copyStatus, setCopyStatus] = useState4("idle");
  const [exportTarget, setExportTarget] = useState4("hf");
  const isMarkdown = !relPath || /\.(md|mdx|txt)$/i.test(relPath);
  async function copyContent() {
    try {
      await navigator.clipboard.writeText(content);
      setCopyStatus("copied");
    } catch {
      setCopyStatus("failed");
    }
    window.setTimeout(() => setCopyStatus("idle"), 1800);
  }
  return /* @__PURE__ */ jsxs4("div", { className: "bb-stack", style: { gap: 10 }, children: [
    /* @__PURE__ */ jsxs4("div", { className: `bb-visibility-banner ${publicSafe ? "safe" : "internal"}`, children: [
      /* @__PURE__ */ jsx4("span", { children: publicSafe ? "PUBLIC-SAFE REDACTED PREVIEW" : "INTERNAL ONLY \u2014 VERIFY BEFORE SHARING" }),
      /* @__PURE__ */ jsxs4("div", { className: "bb-row", children: [
        isMarkdown && /* @__PURE__ */ jsx4("button", { type: "button", className: `bb-chip ${rawMode ? "active" : ""}`, onClick: () => setRawMode((v) => !v), children: rawMode ? "Raw" : "Formatted" }),
        /* @__PURE__ */ jsx4("button", { type: "button", className: `bb-chip ${night ? "active" : ""}`, onClick: () => setNight((v) => !v), children: night ? "Night" : "Pearl" }),
        /* @__PURE__ */ jsx4(Btn2, { onClick: () => void copyContent(), children: copyStatus === "copied" ? "Copied" : copyStatus === "failed" ? "Clipboard blocked" : "Copy" }),
        onSyncNotebook && /* @__PURE__ */ jsx4(Btn2, { disabled: !!pipelineBusy, onClick: onSyncNotebook, children: pipelineBusy === "notebook-sync" ? "Syncing\u2026" : "Sync Notebook" }),
        onStageExport && /* @__PURE__ */ jsxs4(Fragment4, { children: [
          /* @__PURE__ */ jsxs4(
            "select",
            {
              className: "bb-select",
              "aria-label": "Reader export target",
              value: exportTarget,
              onChange: (e) => setExportTarget(e.target.value),
              children: [
                /* @__PURE__ */ jsx4("option", { value: "hf", children: "HF" }),
                /* @__PURE__ */ jsx4("option", { value: "paper", children: "Paper" }),
                /* @__PURE__ */ jsx4("option", { value: "linkedin", children: "LinkedIn" })
              ]
            }
          ),
          /* @__PURE__ */ jsx4(Btn2, { disabled: !!pipelineBusy, onClick: () => onStageExport(exportTarget), children: pipelineBusy?.startsWith("export-") ? "Staging\u2026" : "Stage Export" })
        ] })
      ] })
    ] }),
    rawMode || !isMarkdown ? /* @__PURE__ */ jsx4("pre", { className: "bb-pre", children: content }) : /* @__PURE__ */ jsx4("div", { className: `bb-md-surface ${night ? "night" : ""}`, children: renderMarkdownBlocks(content) })
  ] });
}

// src/views/LibraryTab.tsx
import { jsx as jsx5, jsxs as jsxs5 } from "react/jsx-runtime";
var SOURCE_LABELS = {
  all: "All",
  platform_atlas: "Platform Atlas",
  harkness_notebook: "Harness Notebooks",
  research_notes: "Research Notes",
  briefs: "Auto-Briefs",
  scorecards: "Scorecards",
  papers: "Papers"
};
function LibraryTab({ activeProject }) {
  const api = useAppApi3();
  const apiRef = useRef3(api);
  apiRef.current = api;
  const requestId = useRef3(0);
  const [source, setSource] = useState5("all");
  const [query, setQuery] = useState5("");
  const [items, setItems] = useState5([]);
  const [selected, setSelected] = useState5(null);
  const [publicSafePreview, setPublicSafePreview] = useState5(false);
  const [content, setContent] = useState5(null);
  const [loading, setLoading] = useState5(false);
  const [error, setError] = useState5(null);
  const [pipelineBusy, setPipelineBusy] = useState5("");
  const [pipelineNotice, setPipelineNotice] = useState5(null);
  const load = useCallback2(async () => {
    const [vault, legacy] = await Promise.allSettled([
      apiRef.current.get(`${API}/fusion/vault`),
      apiRef.current.get(`${API}/library`)
    ]);
    const documents = vault.status === "fulfilled" ? vault.value.items ?? [] : [];
    const scorecards = legacy.status === "fulfilled" ? (legacy.value.items ?? []).filter((item) => /scorecard/i.test(String(item.rel_path))).map((item) => ({
      ...item,
      id: item.id || `legacy:${item.rel_path}`,
      source: "scorecards",
      visibility: "Internal Only",
      legacy: true
    })) : [];
    setItems([...documents, ...scorecards]);
    setError(
      [
        vault.status === "rejected" ? "Federated vault unavailable" : "",
        legacy.status === "rejected" ? "Scorecards unavailable" : ""
      ].filter(Boolean).join(" \xB7 ") || null
    );
  }, []);
  useEffect3(() => {
    void load();
  }, [load]);
  const availableSources = useMemo2(() => {
    const keys = /* @__PURE__ */ new Set(["all"]);
    for (const it of items) keys.add(it.source);
    return Array.from(keys).map((k) => [k, SOURCE_LABELS[k] ?? k]);
  }, [items]);
  const filtered = useMemo2(
    () => items.filter(
      (item) => (source === "all" || item.source === source) && `${item.title} ${item.rel_path} ${item.source}`.toLowerCase().includes(query.trim().toLowerCase())
    ),
    [items, source, query]
  );
  async function inspect(item, redacted = publicSafePreview) {
    const id = ++requestId.current;
    setSelected(item);
    setLoading(true);
    setContent(null);
    try {
      let preview;
      if (item.legacy) {
        const res = await api.get(`${API}/reports/content?path=${encodeURIComponent(item.rel_path)}`);
        const rawText = res.content ?? res.note ?? "Content unavailable";
        preview = redacted ? rawText.replace(/\/Users\/[^\s`'"]+/g, "~/<workspace>").replace(/\b(?:100|192\.168)\.\d{1,3}\.\d{1,3}(?:\.\d{1,3})?\b/g, "[REDACTED]") : rawText;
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
  async function syncNotebook() {
    setPipelineBusy("notebook-sync");
    setPipelineNotice(null);
    try {
      const res = await api.post(`${API}/fusion/pipeline/notebook/sync`, {
        experiment_id: activeProject
      });
      setPipelineNotice(res.message || "Synced primary NotebookLM & Drive corpus.");
    } catch (err) {
      setPipelineNotice(`Sync error: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setPipelineBusy("");
    }
  }
  async function stageExport(target) {
    setPipelineBusy(`export-${target}`);
    setPipelineNotice(null);
    try {
      const res = await api.post(`${API}/fusion/pipeline/export`, {
        target,
        experiment_id: activeProject,
        rel_path: selected?.rel_path
      });
      setPipelineNotice(res.message || `Staged ${target.toUpperCase()} bundle at ${res.staged_path ?? "staging"}.`);
    } catch (err) {
      setPipelineNotice(`Export error: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setPipelineBusy("");
    }
  }
  return /* @__PURE__ */ jsxs5("div", { className: "bb-stack", children: [
    /* @__PURE__ */ jsxs5("div", { className: "bb-between", children: [
      /* @__PURE__ */ jsx5("div", { className: "bb-chip-rail", children: availableSources.map(([key, label]) => /* @__PURE__ */ jsx5(
        "button",
        {
          type: "button",
          className: `bb-chip ${source === key ? "active" : ""}`,
          "aria-pressed": source === key,
          onClick: () => setSource(key),
          children: label
        },
        key
      )) }),
      /* @__PURE__ */ jsxs5("div", { className: "bb-row", children: [
        /* @__PURE__ */ jsx5(
          "input",
          {
            className: "bb-input",
            "aria-label": "Search library",
            placeholder: "Search all sources\u2026",
            value: query,
            onChange: (e) => setQuery(e.target.value)
          }
        ),
        /* @__PURE__ */ jsx5(Btn3, { onClick: () => void load(), children: "Refresh" })
      ] })
    ] }),
    error && /* @__PURE__ */ jsxs5(Card2, { children: [
      /* @__PURE__ */ jsx5(Badge2, { variant: "warn", children: "unavailable" }),
      " ",
      error
    ] }),
    pipelineNotice && /* @__PURE__ */ jsxs5(Card2, { children: [
      /* @__PURE__ */ jsx5(Badge2, { variant: /error/i.test(pipelineNotice) ? "warn" : "ok", children: "pipeline" }),
      " ",
      pipelineNotice
    ] }),
    /* @__PURE__ */ jsxs5("div", { className: "bb-split", children: [
      /* @__PURE__ */ jsx5("div", { className: selected ? "bb-hide-mobile" : "", children: /* @__PURE__ */ jsxs5(Card2, { children: [
        /* @__PURE__ */ jsxs5(CardTitle2, { children: [
          "Documents (",
          filtered.length,
          ")"
        ] }),
        /* @__PURE__ */ jsx5("div", { className: "bb-document-list", children: filtered.map((item) => /* @__PURE__ */ jsxs5(
          "button",
          {
            type: "button",
            className: `bb-list-item ${selected?.id === item.id ? "active" : ""}`,
            onClick: () => void inspect(item),
            children: [
              /* @__PURE__ */ jsxs5("div", { style: { minWidth: 0 }, children: [
                /* @__PURE__ */ jsxs5("div", { className: "bb-mono bb-muted", children: [
                  SOURCE_LABELS[item.source] ?? item.source,
                  " \xB7 ",
                  item.type
                ] }),
                /* @__PURE__ */ jsx5("strong", { style: { overflowWrap: "anywhere" }, children: item.title })
              ] }),
              /* @__PURE__ */ jsxs5("div", { className: "bb-row", style: { flexShrink: 0 }, children: [
                /* @__PURE__ */ jsx5(Badge2, { variant: item.visibility === "Public-Safe" ? "ok" : "warn", children: item.visibility }),
                /* @__PURE__ */ jsx5(Badge2, { variant: "muted", children: fmtBytes(item.size_bytes) })
              ] })
            ]
          },
          item.id
        )) }),
        filtered.length === 0 && /* @__PURE__ */ jsx5(EmptyState2, { title: "No matching documents" })
      ] }) }),
      /* @__PURE__ */ jsxs5(Card2, { children: [
        /* @__PURE__ */ jsxs5("div", { className: "bb-between", style: { marginBottom: 8 }, children: [
          /* @__PURE__ */ jsxs5("div", { className: "bb-row", children: [
            selected && /* @__PURE__ */ jsx5("span", { className: "bb-mobile-only", children: /* @__PURE__ */ jsxs5(Btn3, { onClick: () => setSelected(null), children: [
              "\u2190 Documents (",
              filtered.length,
              ")"
            ] }) }),
            /* @__PURE__ */ jsx5(CardTitle2, { children: selected?.title ?? "Document Reader" })
          ] }),
          /* @__PURE__ */ jsx5(
            "button",
            {
              type: "button",
              className: `bb-chip ${publicSafePreview ? "active" : ""}`,
              "aria-pressed": publicSafePreview,
              onClick: togglePreview,
              children: "Public-Safe Preview"
            }
          )
        ] }),
        selected && /* @__PURE__ */ jsx5("div", { className: "bb-mono bb-muted", style: { marginBottom: 8, overflowWrap: "anywhere" }, children: selected.rel_path }),
        !selected ? /* @__PURE__ */ jsx5(EmptyState2, { title: "Select a document", description: "Choose any note, brief, scorecard, or atlas entry to view formatted Markdown." }) : loading ? /* @__PURE__ */ jsx5("p", { className: "bb-muted", children: "Loading document\u2026" }) : /* @__PURE__ */ jsx5(
          MarkdownReader,
          {
            content: content ?? "",
            relPath: selected.rel_path,
            publicSafe: publicSafePreview || selected.visibility === "Public-Safe",
            onSyncNotebook: () => void syncNotebook(),
            onStageExport: (t) => void stageExport(t),
            pipelineBusy
          }
        )
      ] })
    ] })
  ] });
}

// src/views/OverviewTab.tsx
import { Badge as Badge3, Btn as Btn4, Card as Card3, CardTitle as CardTitle3, EmptyState as EmptyState3, StatCard } from "@kirocrew/app-sdk/ui";
import { useCallback as useCallback3, useEffect as useEffect4, useRef as useRef4, useState as useState6 } from "react";
import { useAppApi as useAppApi4 } from "@kirocrew/app-sdk";
import { jsx as jsx6, jsxs as jsxs6 } from "react/jsx-runtime";
function OverviewTab({ data, fusion, busy, onSelectProject, onWorkerAction, onSwarmAction }) {
  const api = useAppApi4();
  const apiRef = useRef4(api);
  apiRef.current = api;
  const [adapters, setAdapters] = useState6(null);
  const loadAdapters = useCallback3(async () => {
    try {
      setAdapters(await apiRef.current.get(`${API}/fusion/adapters`));
    } catch {
      setAdapters(null);
    }
  }, []);
  useEffect4(() => {
    void loadAdapters();
  }, [loadAdapters]);
  const [showLogs, setShowLogs] = useState6(false);
  const [showQuarantine, setShowQuarantine] = useState6(false);
  const [showAllRuns, setShowAllRuns] = useState6(false);
  const [pipeBusy, setPipeBusy] = useState6("");
  const [pipeResult, setPipeResult] = useState6(null);
  const [exportTarget, setExportTarget] = useState6("hf");
  async function runPipeline(action, path, payload = {}) {
    setPipeBusy(action);
    setPipeResult(null);
    try {
      const res = await apiRef.current.post(`${API}${path}`, {
        experiment_id: data.active_project,
        ...payload
      });
      setPipeResult(res.message || JSON.stringify(res).slice(0, 260));
    } catch (err) {
      setPipeResult(`Pipeline error: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setPipeBusy("");
    }
  }
  const swarm = data.live_swarm;
  const workerOnline = data.worker.state === "online";
  const genVal = swarm.current_generation != null && swarm.total_generations != null ? `${swarm.current_generation} / ${swarm.total_generations}` : `${data.generations.length} logged`;
  const tokVal = swarm.tokens_processed != null ? `${Number(swarm.tokens_processed).toLocaleString()} (${fmtNum(swarm.tokens_per_second)} tok/s)` : "unknown";
  const hwVal = swarm.m4_max_watts != null || swarm.peak_memory_mb != null ? `${fmtNum(swarm.m4_max_watts)} W \xB7 ${swarm.peak_memory_mb != null ? (swarm.peak_memory_mb / 1024).toFixed(1) : "unknown"} GB` : "unknown";
  return /* @__PURE__ */ jsxs6("div", { className: "bb-stack", children: [
    /* @__PURE__ */ jsxs6(Card3, { children: [
      /* @__PURE__ */ jsxs6("div", { className: "bb-between", children: [
        /* @__PURE__ */ jsx6(CardTitle3, { children: "Adapter Promotion Pipeline" }),
        /* @__PURE__ */ jsx6(Btn4, { onClick: () => void loadAdapters(), children: "Refresh" })
      ] }),
      /* @__PURE__ */ jsxs6("div", { className: "bb-pipeline", children: [
        /* @__PURE__ */ jsxs6("div", { className: "bb-pipeline-stage", children: [
          /* @__PURE__ */ jsx6("strong", { children: "_staging" }),
          /* @__PURE__ */ jsx6("div", { className: "bb-mono bb-muted", children: adapters?.staging == null ? "unknown" : adapters.staging.length ? `${adapters.staging.length} staged` : "empty" })
        ] }),
        /* @__PURE__ */ jsxs6("div", { className: "bb-pipeline-stage", children: [
          /* @__PURE__ */ jsx6("strong", { children: "ACTIVE" }),
          /* @__PURE__ */ jsx6("div", { className: "bb-mono bb-muted", children: adapters?.active == null ? "none" : typeof adapters.active === "object" ? adapters.active.adapter_name || "active" : String(adapters.active) })
        ] }),
        /* @__PURE__ */ jsxs6("div", { className: "bb-pipeline-stage", children: [
          /* @__PURE__ */ jsx6("strong", { children: "_quarantine" }),
          /* @__PURE__ */ jsxs6("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsx6("span", { className: "bb-mono bb-muted", children: adapters?.quarantine == null ? "unknown" : `${adapters.quarantine.length} quarantined` }),
            Array.isArray(adapters?.quarantine) && adapters.quarantine.length > 0 && /* @__PURE__ */ jsx6("button", { type: "button", className: "bb-chip", onClick: () => setShowQuarantine((v) => !v), children: showQuarantine ? "Hide" : "List" })
          ] })
        ] })
      ] }),
      showQuarantine && Array.isArray(adapters?.quarantine) && /* @__PURE__ */ jsx6("div", { className: "bb-notice bb-mono bb-muted", style: { marginTop: 8 }, children: adapters.quarantine.join(" \xB7 ") }),
      adapters?.serving_candidate && /* @__PURE__ */ jsx6("div", { style: { marginTop: 10, display: "grid", gap: 4 }, children: /* @__PURE__ */ jsxs6("div", { className: "bb-row", children: [
        /* @__PURE__ */ jsx6(Badge3, { variant: "ok", children: "Serving Candidate Ready" }),
        /* @__PURE__ */ jsxs6("span", { className: "bb-mono bb-muted", style: { fontSize: 12 }, children: [
          adapters.serving_candidate.adapter_name ?? "unknown",
          " \xB7 ",
          adapters.serving_candidate.base_model ?? "unknown"
        ] })
      ] }) })
    ] }),
    /* @__PURE__ */ jsxs6(Card3, { children: [
      /* @__PURE__ */ jsxs6("div", { className: "bb-between", children: [
        /* @__PURE__ */ jsxs6("div", { children: [
          /* @__PURE__ */ jsx6(CardTitle3, { children: "End-to-End Research & Publishing Pipeline" }),
          /* @__PURE__ */ jsx6("div", { className: "bb-muted", children: "Automates briefs, NotebookLM & Drive sync, heavy-file GDrive offload (>50 MB), Gemini Neon High audit packs, and HF / Paper / LinkedIn staging." })
        ] }),
        /* @__PURE__ */ jsxs6("div", { className: "bb-row", children: [
          /* @__PURE__ */ jsx6(Btn4, { disabled: !!pipeBusy, onClick: () => void runPipeline("briefs", "/fusion/pipeline/briefs"), children: pipeBusy === "briefs" ? "Generating\u2026" : "Generate Briefs" }),
          /* @__PURE__ */ jsx6(Btn4, { disabled: !!pipeBusy, onClick: () => void runPipeline("sync", "/fusion/pipeline/notebook/sync"), children: pipeBusy === "sync" ? "Syncing\u2026" : "Sync NotebookLM" }),
          /* @__PURE__ */ jsx6(Btn4, { disabled: !!pipeBusy, onClick: () => void runPipeline("offload", "/fusion/pipeline/offload", { dry_run: true }), children: pipeBusy === "offload" ? "Scanning\u2026" : "Scan Heavy Files" }),
          /* @__PURE__ */ jsx6(Btn4, { disabled: !!pipeBusy, onClick: () => void runPipeline("audit", "/fusion/pipeline/audit"), children: pipeBusy === "audit" ? "Building\u2026" : "Gemini Review Pack" }),
          /* @__PURE__ */ jsxs6(
            "select",
            {
              className: "bb-select",
              "aria-label": "Export target",
              value: exportTarget,
              onChange: (e) => setExportTarget(e.target.value),
              children: [
                /* @__PURE__ */ jsx6("option", { value: "hf", children: "Hugging Face Card" }),
                /* @__PURE__ */ jsx6("option", { value: "paper", children: "Academic Paper (LaTeX)" }),
                /* @__PURE__ */ jsx6("option", { value: "linkedin", children: "LinkedIn Editorial Pack" })
              ]
            }
          ),
          /* @__PURE__ */ jsx6(Btn4, { primary: true, disabled: !!pipeBusy, onClick: () => void runPipeline("export", "/fusion/pipeline/export", { target: exportTarget }), children: pipeBusy === "export" ? "Staging\u2026" : "Stage Export" })
        ] })
      ] }),
      pipeResult && /* @__PURE__ */ jsx6("div", { className: "bb-notice", style: { marginTop: 10 }, children: pipeResult })
    ] }),
    /* @__PURE__ */ jsx6(Card3, { children: /* @__PURE__ */ jsxs6("div", { className: "bb-between", children: [
      /* @__PURE__ */ jsxs6("div", { children: [
        /* @__PURE__ */ jsx6(CardTitle3, { children: "Campaign & MLX Worker Controls" }),
        /* @__PURE__ */ jsxs6("div", { className: "bb-muted", children: [
          "Architecture: ",
          data.project?.base_architecture || "unknown",
          " \xB7 Disk views run offline; start MLX Worker (:",
          data.worker.port,
          ") for live Metal kernels & swarm runs."
        ] })
      ] }),
      /* @__PURE__ */ jsxs6("div", { className: "bb-row", children: [
        /* @__PURE__ */ jsx6(
          "select",
          {
            className: "bb-select",
            "aria-label": "Select campaign project",
            value: data.active_project,
            onChange: (e) => onSelectProject(e.target.value),
            disabled: !!busy,
            children: data.projects.map((p) => /* @__PURE__ */ jsxs6("option", { value: p.id, children: [
              p.name,
              " (",
              p.scorecards_count,
              " scorecards)"
            ] }, p.id))
          }
        ),
        workerOnline ? /* @__PURE__ */ jsx6(Btn4, { disabled: !!busy, onClick: () => onWorkerAction("stop"), children: busy === "worker:stop" ? "Stopping\u2026" : "Stop MLX Worker" }) : /* @__PURE__ */ jsx6(Btn4, { primary: true, disabled: !!busy || !data.worker.mlx_python_exists, onClick: () => onWorkerAction("start"), children: busy === "worker:start" ? "Starting\u2026" : "Start MLX Worker" }),
        workerOnline && (swarm.is_running ? /* @__PURE__ */ jsx6(Btn4, { disabled: !!busy, onClick: () => onSwarmAction("stop"), children: "Stop Swarm" }) : /* @__PURE__ */ jsx6(Btn4, { disabled: !!busy, onClick: () => onSwarmAction("start"), children: "Launch Swarm" }))
      ] })
    ] }) }),
    /* @__PURE__ */ jsxs6("div", { className: "bb-grid-4", children: [
      /* @__PURE__ */ jsx6(StatCard, { label: "Generations", value: genVal, accent: true }),
      /* @__PURE__ */ jsx6(StatCard, { label: "MLX Worker", value: `${data.worker.state} \xB7 :${data.worker.port}` }),
      /* @__PURE__ */ jsx6(StatCard, { label: "Swarm Telemetry", value: swarm.telemetry_available ? tokVal : "unknown" }),
      /* @__PURE__ */ jsx6(StatCard, { label: "Silicon / Runs", value: `${hwVal} \xB7 ${data.runs_count} runs` })
    ] }),
    /* @__PURE__ */ jsxs6(Card3, { children: [
      /* @__PURE__ */ jsxs6("div", { className: "bb-between", style: { marginBottom: 10 }, children: [
        /* @__PURE__ */ jsxs6("div", { children: [
          /* @__PURE__ */ jsx6(CardTitle3, { children: "Iteration & Promotion Ledger" }),
          /* @__PURE__ */ jsxs6("div", { className: "bb-muted", children: [
            "Disk-verified scorecards from outputs/",
            data.active_project,
            "/02_findings_and_evaluations/ \xB7 Gate: promoted vs retained (0.0% regression)"
          ] })
        ] }),
        /* @__PURE__ */ jsxs6(Badge3, { variant: "muted", children: [
          data.generations.length,
          " generations"
        ] })
      ] }),
      data.generations.length === 0 ? /* @__PURE__ */ jsx6(EmptyState3, { title: "No generation scorecards found", description: "Select another campaign or run an evaluation." }) : /* @__PURE__ */ jsx6("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs6("table", { className: "bb-table", children: [
        /* @__PURE__ */ jsx6("thead", { children: /* @__PURE__ */ jsxs6("tr", { children: [
          /* @__PURE__ */ jsx6("th", { children: "Gen" }),
          /* @__PURE__ */ jsx6("th", { children: "Suite" }),
          /* @__PURE__ */ jsx6("th", { children: "Candidate" }),
          /* @__PURE__ */ jsx6("th", { children: "Cohort" }),
          /* @__PURE__ */ jsx6("th", { children: "Base \u2192 Champ" }),
          /* @__PURE__ */ jsx6("th", { children: "Gate" })
        ] }) }),
        /* @__PURE__ */ jsx6("tbody", { children: data.generations.map((g) => /* @__PURE__ */ jsxs6("tr", { children: [
          /* @__PURE__ */ jsxs6("td", { className: "bb-mono", children: [
            "Gen ",
            g.generation
          ] }),
          /* @__PURE__ */ jsx6("td", { className: "bb-mono", children: String(g.target_suite).toUpperCase() }),
          /* @__PURE__ */ jsx6("td", { children: g.winning_candidate }),
          /* @__PURE__ */ jsx6("td", { className: "bb-mono", children: g.winning_cohort }),
          /* @__PURE__ */ jsxs6("td", { className: "bb-mono", children: [
            fmtPct(g.baseline_score),
            " \u2192 ",
            fmtPct(g.champion_score)
          ] }),
          /* @__PURE__ */ jsx6("td", { children: /* @__PURE__ */ jsx6(Badge3, { variant: g.promoted ? "ok" : "muted", children: g.promoted ? "promoted" : "retained" }) })
        ] }, String(g.generation))) })
      ] }) })
    ] }),
    /* @__PURE__ */ jsxs6("div", { className: "bb-grid-2", children: [
      /* @__PURE__ */ jsxs6(Card3, { children: [
        /* @__PURE__ */ jsxs6("div", { className: "bb-between", style: { marginBottom: 10 }, children: [
          /* @__PURE__ */ jsxs6(CardTitle3, { children: [
            "Verified Flight Runs (",
            data.runs_count,
            ")"
          ] }),
          data.recent_runs.length > 5 && /* @__PURE__ */ jsx6(Btn4, { onClick: () => setShowAllRuns((v) => !v), children: showAllRuns ? "Top 5" : `Show all (${data.recent_runs.length})` })
        ] }),
        data.recent_runs.length === 0 ? /* @__PURE__ */ jsx6(EmptyState3, { title: "No recorded flight runs" }) : /* @__PURE__ */ jsx6("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs6("table", { className: "bb-table", children: [
          /* @__PURE__ */ jsx6("thead", { children: /* @__PURE__ */ jsxs6("tr", { children: [
            /* @__PURE__ */ jsx6("th", { children: "Run" }),
            /* @__PURE__ */ jsx6("th", { children: "Type" }),
            /* @__PURE__ */ jsx6("th", { children: "Status" })
          ] }) }),
          /* @__PURE__ */ jsx6("tbody", { children: (showAllRuns ? data.recent_runs : data.recent_runs.slice(0, 5)).map((r) => /* @__PURE__ */ jsxs6("tr", { children: [
            /* @__PURE__ */ jsxs6("td", { children: [
              /* @__PURE__ */ jsx6("div", { children: r.name || r.run_id }),
              /* @__PURE__ */ jsx6("div", { className: "bb-mono bb-muted", children: r.run_id })
            ] }),
            /* @__PURE__ */ jsx6("td", { className: "bb-mono", children: r.type || "unknown" }),
            /* @__PURE__ */ jsx6("td", { children: /* @__PURE__ */ jsx6(Badge3, { variant: r.status === "COMPLETED" || r.status === "PROMOTED" ? "ok" : "muted", children: r.status || "unknown" }) })
          ] }, String(r.run_id))) })
        ] }) })
      ] }),
      /* @__PURE__ */ jsxs6(Card3, { children: [
        /* @__PURE__ */ jsxs6("div", { className: "bb-between", style: { marginBottom: 10 }, children: [
          /* @__PURE__ */ jsx6(CardTitle3, { children: "Live Activity Log" }),
          /* @__PURE__ */ jsx6(Btn4, { onClick: () => setShowLogs((v) => !v), children: showLogs ? "Hide" : "Show" })
        ] }),
        showLogs && /* @__PURE__ */ jsx6("pre", { className: "bb-pre", children: data.logs.length > 0 ? data.logs.slice(-40).join("\n") : "No active log lines recorded." })
      ] })
    ] })
  ] });
}

// src/views/StorageTab.tsx
import { useAppApi as useAppApi5 } from "@kirocrew/app-sdk";
import { Badge as Badge4, Btn as Btn5, Card as Card4, CardTitle as CardTitle4, EmptyState as EmptyState4 } from "@kirocrew/app-sdk/ui";
import { useCallback as useCallback4, useEffect as useEffect5, useRef as useRef5, useState as useState7 } from "react";
import { Fragment as Fragment5, jsx as jsx7, jsxs as jsxs7 } from "react/jsx-runtime";
function StorageTab() {
  const api = useAppApi5();
  const apiRef = useRef5(api);
  apiRef.current = api;
  const [fusion, setFusion] = useState7(null);
  const [harness, setHarness] = useState7(null);
  const [leaseMessage, setLeaseMessage] = useState7(null);
  const [unloadResult, setUnloadResult] = useState7(null);
  const [unloadError, setUnloadError] = useState7(null);
  const [breakdown, setBreakdown] = useState7(null);
  const [diag, setDiag] = useState7(null);
  const [dryRunResult, setDryRunResult] = useState7(null);
  const [busy, setBusy] = useState7(false);
  const [confirmAction, setConfirmAction] = useState7(null);
  const [error, setError] = useState7(null);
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
  useEffect5(() => {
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
    setConfirmAction(null);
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
    setConfirmAction(null);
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
  return /* @__PURE__ */ jsxs7("div", { className: "bb-stack", children: [
    error && /* @__PURE__ */ jsxs7(Card4, { children: [
      /* @__PURE__ */ jsx7(Badge4, { variant: "warn", children: "error" }),
      " ",
      error
    ] }),
    /* @__PURE__ */ jsxs7("div", { className: "bb-grid-2", children: [
      /* @__PURE__ */ jsxs7(Card4, { children: [
        /* @__PURE__ */ jsx7(CardTitle4, { children: "128 GB Unified Memory Co-Residency" }),
        /* @__PURE__ */ jsx7("div", { className: "bb-muted", children: "Plane 2 active Metal memory and oMLX resident memory each shown against 128 GB. Other processes and available headroom are unknown." }),
        [["Plane 2 active", active], ["oMLX :8199 resident", resident]].map(([label, value]) => /* @__PURE__ */ jsxs7("div", { children: [
          /* @__PURE__ */ jsxs7("div", { className: "bb-mono", style: { marginTop: 10 }, children: [
            label,
            ": ",
            value == null ? "unknown" : `${fmtNum(Number(value), 2)} GB`,
            " / 128 GB"
          ] }),
          /* @__PURE__ */ jsx7("div", { className: "bb-memory", role: "img", "aria-label": `${label}: ${value == null ? "unknown" : `${value} GB`} out of 128 GB`, style: { margin: "5px 0 8px" }, children: /* @__PURE__ */ jsx7("div", { className: "bb-memory-fill", style: { width: `${value == null ? 0 : Math.min(100, Math.max(0, Number(value) / 128 * 100))}%` } }) })
        ] }, String(label))),
        /* @__PURE__ */ jsxs7("div", { className: "bb-mono bb-muted", children: [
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
        resident != null && resident > 40 && /* @__PURE__ */ jsx7("div", { className: "bb-warning", style: { marginTop: 10 }, children: "oMLX resident memory exceeds 40 GB. Check memory before heavy MLX runs." }),
        /* @__PURE__ */ jsxs7("div", { style: { marginTop: 12 }, children: [
          /* @__PURE__ */ jsx7("strong", { children: "Loaded :8199 routes" }),
          routes == null ? /* @__PURE__ */ jsx7("div", { className: "bb-muted", children: "unknown" }) : routes.length === 0 ? /* @__PURE__ */ jsx7("div", { className: "bb-muted", children: "No resident routes" }) : /* @__PURE__ */ jsx7("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs7("table", { className: "bb-table", children: [
            /* @__PURE__ */ jsx7("thead", { children: /* @__PURE__ */ jsxs7("tr", { children: [
              /* @__PURE__ */ jsx7("th", { children: "Route" }),
              /* @__PURE__ */ jsx7("th", { children: "Size" }),
              /* @__PURE__ */ jsx7("th", { children: "Active requests" })
            ] }) }),
            /* @__PURE__ */ jsx7("tbody", { children: routes.map((route) => /* @__PURE__ */ jsxs7("tr", { children: [
              /* @__PURE__ */ jsx7("td", { className: "bb-mono", children: route.id }),
              /* @__PURE__ */ jsx7("td", { children: route.size_gb == null ? "unknown" : `${fmtNum(route.size_gb, 2)} GB` }),
              /* @__PURE__ */ jsx7("td", { children: route.active_requests ?? "unknown" })
            ] }, route.id)) })
          ] }) })
        ] }),
        /* @__PURE__ */ jsxs7("div", { className: "bb-row", style: { marginTop: 12 }, children: [
          /* @__PURE__ */ jsx7("a", { className: "bb-link", href: "/apps/local-models", children: "Open Local Models \u2197" }),
          confirmAction === "unload" ? /* @__PURE__ */ jsxs7(Fragment5, { children: [
            /* @__PURE__ */ jsx7(Btn5, { primary: true, disabled: busy, onClick: () => void unloadIdle(), children: "Confirm Unload" }),
            /* @__PURE__ */ jsx7(Btn5, { disabled: busy, onClick: () => setConfirmAction(null), children: "Cancel" })
          ] }) : /* @__PURE__ */ jsx7(Btn5, { disabled: busy, onClick: () => setConfirmAction("unload"), children: "Unload Idle oMLX Routes\u2026" })
        ] }),
        unloadResult && /* @__PURE__ */ jsxs7("div", { role: "status", className: "bb-muted", style: { marginTop: 10 }, children: [
          unloadResult.ok ? "Unload request completed." : "Unload request reported errors.",
          " Unloaded: ",
          unloadResult.unloaded.length ? unloadResult.unloaded.join(", ") : "none",
          " \xB7 Skipped busy: ",
          unloadResult.skipped_busy.length ? unloadResult.skipped_busy.join(", ") : "none",
          unloadResult.errors.length > 0 && /* @__PURE__ */ jsxs7(Fragment5, { children: [
            " \xB7 Errors: ",
            JSON.stringify(unloadResult.errors)
          ] })
        ] }),
        unloadError && /* @__PURE__ */ jsx7("div", { role: "alert", className: "bb-warning", style: { marginTop: 10 }, children: unloadError })
      ] }),
      /* @__PURE__ */ jsxs7(Card4, { children: [
        /* @__PURE__ */ jsxs7("div", { className: "bb-between", children: [
          /* @__PURE__ */ jsx7(CardTitle4, { children: "metal_lease.json Inspector" }),
          confirmAction === "lease" ? /* @__PURE__ */ jsxs7("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsx7(Btn5, { primary: true, disabled: busy, onClick: () => void releaseLease(), children: "Confirm Release" }),
            /* @__PURE__ */ jsx7(Btn5, { disabled: busy, onClick: () => setConfirmAction(null), children: "Cancel" })
          ] }) : /* @__PURE__ */ jsx7(Btn5, { disabled: busy || !fusion?.metal_lease, onClick: () => setConfirmAction("lease"), children: "Release Stale Lease\u2026" })
        ] }),
        /* @__PURE__ */ jsx7("div", { className: "bb-muted", children: "The gateway verifies staleness before release." }),
        /* @__PURE__ */ jsx7("pre", { className: "bb-pre", children: fusion === null ? "unknown" : fusion.metal_lease ? JSON.stringify(fusion.metal_lease, null, 2) : "idle (no active lease)" }),
        leaseMessage && /* @__PURE__ */ jsx7("div", { role: "status", className: "bb-muted", children: leaseMessage })
      ] })
    ] }),
    /* @__PURE__ */ jsxs7("div", { className: "bb-grid-2", children: [
      /* @__PURE__ */ jsxs7(Card4, { children: [
        /* @__PURE__ */ jsx7(CardTitle4, { children: "~/.harness/ Storage \xB7 Read Only" }),
        !harness ? /* @__PURE__ */ jsx7(EmptyState4, { title: "Harness storage unavailable" }) : /* @__PURE__ */ jsx7("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs7("table", { className: "bb-table", children: [
          /* @__PURE__ */ jsx7("thead", { children: /* @__PURE__ */ jsxs7("tr", { children: [
            /* @__PURE__ */ jsx7("th", { children: "Entry" }),
            /* @__PURE__ */ jsx7("th", { children: "Status" }),
            /* @__PURE__ */ jsx7("th", { children: "Entries" }),
            /* @__PURE__ */ jsx7("th", { children: "Size" })
          ] }) }),
          /* @__PURE__ */ jsx7("tbody", { children: harness.entries.map((entry) => /* @__PURE__ */ jsxs7("tr", { children: [
            /* @__PURE__ */ jsx7("td", { className: "bb-mono", children: entry.name }),
            /* @__PURE__ */ jsx7("td", { children: entry.status }),
            /* @__PURE__ */ jsx7("td", { children: entry.entry_count ?? "unknown" }),
            /* @__PURE__ */ jsx7("td", { children: fmtBytes(entry.size_bytes) })
          ] }, entry.name)) })
        ] }) })
      ] }),
      /* @__PURE__ */ jsxs7(Card4, { children: [
        /* @__PURE__ */ jsxs7("div", { className: "bb-between", style: { marginBottom: 10 }, children: [
          /* @__PURE__ */ jsxs7("div", { children: [
            /* @__PURE__ */ jsx7(CardTitle4, { children: "Engine Disk Footprint" }),
            /* @__PURE__ */ jsxs7("div", { className: "bb-mono bb-muted", children: [
              "Total: ",
              fmtBytes(breakdown?.total_bytes)
            ] })
          ] }),
          /* @__PURE__ */ jsx7(Btn5, { onClick: () => void load(), children: "Refresh" })
        ] }),
        dirs.length === 0 ? /* @__PURE__ */ jsx7(EmptyState4, { title: "Storage breakdown unavailable" }) : /* @__PURE__ */ jsx7("div", { style: { display: "grid", gap: 8 }, children: dirs.map((d) => /* @__PURE__ */ jsxs7("div", { style: { display: "grid", gap: 4 }, children: [
          /* @__PURE__ */ jsxs7("div", { className: "bb-between", style: { fontSize: 12 }, children: [
            /* @__PURE__ */ jsxs7("span", { className: "bb-mono", children: [
              d.name,
              "/ ",
              d.is_symlink ? "(symlink)" : ""
            ] }),
            /* @__PURE__ */ jsx7("span", { className: "bb-mono", children: fmtBytes(d.size_bytes) })
          ] }),
          /* @__PURE__ */ jsx7("div", { className: "bb-bar-track", children: /* @__PURE__ */ jsx7(
            "div",
            {
              className: "bb-bar-fill",
              style: { width: `${Math.max(2, Number(d.size_bytes || 0) / totalBytes * 100)}%` }
            }
          ) })
        ] }, d.name)) })
      ] }),
      /* @__PURE__ */ jsxs7("div", { style: { display: "grid", gap: 14 }, children: [
        /* @__PURE__ */ jsxs7(Card4, { children: [
          /* @__PURE__ */ jsx7(CardTitle4, { children: "Safe Prune (Caches & Temp Only)" }),
          /* @__PURE__ */ jsx7("div", { className: "bb-muted", style: { margin: "6px 0 12px" }, children: "Targets __pycache__, .pytest_cache, and outputs/tmp*. Never deletes models, papers, ledger, or docs." }),
          /* @__PURE__ */ jsxs7("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsx7(Btn5, { disabled: busy, onClick: () => void runPrune(true), children: "Preview Dry-Run" }),
            /* @__PURE__ */ jsx7(
              Btn5,
              {
                primary: true,
                disabled: busy || !dryRunResult || dryRunResult.count === 0 || !dryRunResult.dry_run,
                onClick: () => void runPrune(false),
                children: "Confirm Prune"
              }
            )
          ] }),
          dryRunResult && /* @__PURE__ */ jsxs7("div", { className: "bb-mono", style: { marginTop: 10, fontSize: 12 }, children: [
            dryRunResult.dry_run ? "Preview: " : "Pruned: ",
            dryRunResult.count,
            " items (",
            fmtBytes(dryRunResult.reclaimable_bytes),
            ")"
          ] })
        ] }),
        /* @__PURE__ */ jsxs7(Card4, { children: [
          /* @__PURE__ */ jsx7(CardTitle4, { children: "Runtime Diagnostics" }),
          !diag ? /* @__PURE__ */ jsx7(EmptyState4, { title: "Diagnostics unavailable" }) : /* @__PURE__ */ jsxs7("div", { style: { display: "grid", gap: 6, marginTop: 8, fontSize: 12 }, children: [
            /* @__PURE__ */ jsxs7("div", { children: [
              /* @__PURE__ */ jsx7("strong", { children: "Engine root:" }),
              " ",
              /* @__PURE__ */ jsx7("span", { className: "bb-mono", children: diag.engine_root }),
              " (",
              diag.engine_root_exists ? "ok" : "missing",
              ")"
            ] }),
            /* @__PURE__ */ jsxs7("div", { children: [
              /* @__PURE__ */ jsx7("strong", { children: "MLX Python:" }),
              " ",
              /* @__PURE__ */ jsx7("span", { className: "bb-mono", children: diag.mlx_python || "unknown" }),
              " (",
              diag.mlx_python_exists ? "ok" : "missing",
              ")"
            ] }),
            /* @__PURE__ */ jsxs7("div", { children: [
              /* @__PURE__ */ jsx7("strong", { children: "Worker target:" }),
              " ",
              /* @__PURE__ */ jsxs7("span", { className: "bb-mono", children: [
                diag.worker_host,
                ":",
                diag.worker_port
              ] }),
              " (",
              diag.worker?.state || "unknown",
              diag.worker?.pid ? ` \xB7 PID ${diag.worker.pid}` : "",
              ")"
            ] }),
            diag.worker?.state === "online" && diag.worker?.detail && /* @__PURE__ */ jsxs7("div", { className: "bb-mono bb-muted", children: [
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
            /* @__PURE__ */ jsxs7("div", { children: [
              /* @__PURE__ */ jsx7("strong", { children: "Config source:" }),
              " ",
              /* @__PURE__ */ jsx7("span", { className: "bb-mono", children: diag.config_source })
            ] }),
            /* @__PURE__ */ jsx7("div", { className: "bb-muted", children: "Precedence: env vars > data/config.json > ~/.config/bender-bench/config.json > bundled ./engine" })
          ] })
        ] })
      ] })
    ] })
  ] });
}

// src/views/WeightLabTab.tsx
import { useAppApi as useAppApi6 } from "@kirocrew/app-sdk";
import { Badge as Badge5, Btn as Btn6, Card as Card5, CardTitle as CardTitle5, EmptyState as EmptyState5 } from "@kirocrew/app-sdk/ui";
import { useCallback as useCallback5, useEffect as useEffect6, useRef as useRef6, useState as useState8 } from "react";
import { jsx as jsx8, jsxs as jsxs8 } from "react/jsx-runtime";
var COHORT_HINTS = {
  pure_svd: "Truncates the plastic tail of the SVD spectrum with Smooth Tanh windowing.",
  pure_dual: "Bilinear Procrustes (Q = U V^T) alignment across attention and MLP circuits.",
  pure_graft: "128-neuron Sinkhorn Optimal Transport skill graft onto the target basis.",
  hybrid: "Nullspace-projected hybrid crossover preserving anchor orthogonal directions."
};
function WeightLabTab({ workerOnline, onOpenStorage }) {
  const api = useAppApi6();
  const apiRef = useRef6(api);
  apiRef.current = api;
  const [models, setModels] = useState8([]);
  const [project, setProject] = useState8("qwen2");
  const [cohort, setCohort] = useState8("pure_svd");
  const [layer, setLayer] = useState8(7);
  const [moduleName, setModuleName] = useState8("mlp.down_proj");
  const [alpha, setAlpha] = useState8(5e-4);
  const [rank, setRank] = useState8(16);
  const [nullspace, setNullspace] = useState8(true);
  const [storageMode, setStorageMode] = useState8("bf16_residual");
  const [busyOp, setBusyOp] = useState8(null);
  const busy = busyOp !== null;
  const [preflight, setPreflight] = useState8(null);
  const [result, setResult] = useState8(null);
  const [error, setError] = useState8(null);
  const loadModels = useCallback5(async () => {
    try {
      const res = await apiRef.current.get(`${API}/models`);
      setModels(res?.models ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }, []);
  useEffect6(() => {
    void loadModels();
  }, [loadModels]);
  async function runPreflight() {
    setBusyOp("preflight");
    setError(null);
    setPreflight(null);
    try {
      const selected2 = models.find((m) => m.resolved_path === project);
      setPreflight(await api.post(`${API}/preflight/safetensors`, { model_id: selected2?.id ?? project, model_path: selected2?.resolved_path }));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusyOp(null);
    }
  }
  async function executeKernel() {
    setBusyOp("kernel");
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
      setBusyOp(null);
    }
  }
  const selected = models.find((m) => m.resolved_path === project);
  const headroom = preflight?.headroom_gb;
  const estimate = preflight?.estimated_metal_gb ?? selected?.estimated_metal_gb;
  const sv = result?.top_singular_values ?? [];
  const maxSv = Math.max(...sv, 1e-6);
  return /* @__PURE__ */ jsxs8("div", { className: "bb-stack", children: [
    /* @__PURE__ */ jsxs8(Card5, { children: [
      /* @__PURE__ */ jsxs8("div", { className: "bb-between", style: { marginBottom: 10 }, children: [
        /* @__PURE__ */ jsxs8(CardTitle5, { children: [
          "Local Model Store Inventory (",
          models.length,
          ")"
        ] }),
        /* @__PURE__ */ jsx8(Btn6, { onClick: () => void loadModels(), children: "Refresh" })
      ] }),
      models.length === 0 ? /* @__PURE__ */ jsx8(EmptyState5, { title: "No local model directories found" }) : /* @__PURE__ */ jsx8("div", { className: "bb-grid-2", children: models.map((m) => /* @__PURE__ */ jsxs8(
        "div",
        {
          style: {
            border: "1px solid var(--bb-border)",
            borderRadius: 10,
            padding: 12,
            display: "grid",
            gap: 6,
            minWidth: 0,
            maxWidth: "100%"
          },
          children: [
            /* @__PURE__ */ jsxs8("div", { className: "bb-between", children: [
              /* @__PURE__ */ jsx8("strong", { className: "bb-path", children: m.id }),
              /* @__PURE__ */ jsxs8("div", { className: "bb-row", children: [
                /* @__PURE__ */ jsx8(Badge5, { variant: "muted", children: m.architecture ?? "unknown" }),
                /* @__PURE__ */ jsx8(Badge5, { variant: "muted", children: m.quantized == null ? "quantization unknown" : m.quantized ? "quantized" : "unquantized" }),
                /* @__PURE__ */ jsx8(Badge5, { variant: m.weights_status === "weights_ready" ? "ok" : "warn", children: m.weights_status })
              ] })
            ] }),
            /* @__PURE__ */ jsxs8("div", { className: "bb-mono bb-muted bb-path", children: [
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
            /* @__PURE__ */ jsx8("div", { className: "bb-mono bb-muted bb-path", children: m.resolved_path })
          ]
        },
        m.resolved_path
      )) })
    ] }),
    /* @__PURE__ */ jsxs8("div", { className: "bb-split", children: [
      /* @__PURE__ */ jsxs8(Card5, { children: [
        /* @__PURE__ */ jsx8(CardTitle5, { children: "Physical Tensor Kernel Runner" }),
        /* @__PURE__ */ jsx8("div", { className: "bb-muted", style: { marginBottom: 12 }, children: "Slices physical safetensors shards on Apple Silicon Metal. Returns HTTP 422 if weights are absent on disk." }),
        /* @__PURE__ */ jsxs8("div", { style: { display: "grid", gap: 10 }, children: [
          /* @__PURE__ */ jsxs8("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Target Weight Source",
            /* @__PURE__ */ jsxs8("select", { className: "bb-select", value: project, onChange: (e) => {
              setProject(e.target.value);
              setPreflight(null);
              setResult(null);
              setError(null);
            }, children: [
              /* @__PURE__ */ jsx8("option", { value: "qwen2", children: "Worker Default Checkpoint" }),
              models.map((m) => /* @__PURE__ */ jsxs8("option", { value: m.resolved_path, children: [
                m.id,
                " \xB7 ",
                m.source,
                " \xB7 ",
                m.weights_status
              ] }, m.resolved_path))
            ] })
          ] }),
          /* @__PURE__ */ jsxs8("div", { className: "bb-notice", children: [
            "Estimated Metal: ",
            fmtNum(estimate, 2),
            " GB \xB7 Headroom: ",
            fmtNum(headroom, 2),
            " GB ",
            /* @__PURE__ */ jsx8("span", { className: "bb-muted", children: "(serialized weights baseline; excludes runtime overhead)" }),
            estimate != null && headroom != null && estimate > headroom && /* @__PURE__ */ jsx8("div", { className: "bb-warning", children: "Estimated footprint exceeds reported headroom." })
          ] }),
          /* @__PURE__ */ jsx8(Btn6, { disabled: busy || !workerOnline, onClick: () => void runPreflight(), children: "Preflight Check" }),
          preflight && /* @__PURE__ */ jsxs8("div", { className: "bb-notice", children: [
            /* @__PURE__ */ jsxs8("div", { className: "bb-between", children: [
              /* @__PURE__ */ jsxs8(Badge5, { variant: preflight.ok ? "ok" : "warn", children: [
                "Preflight \xB7 ",
                preflight.status ?? "unknown"
              ] }),
              !preflight.ok && onOpenStorage && /* @__PURE__ */ jsx8(Btn6, { onClick: onOpenStorage, children: "Open Storage & Health" })
            ] }),
            !preflight.ok && /* @__PURE__ */ jsx8("p", { className: "bb-muted", children: "Inspect the model shards and memory headroom before running a kernel." }),
            /* @__PURE__ */ jsx8("pre", { className: "bb-pre", children: JSON.stringify(preflight, null, 2) })
          ] }),
          /* @__PURE__ */ jsxs8("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Operator Cohort",
            /* @__PURE__ */ jsxs8("select", { className: "bb-select", value: cohort, onChange: (e) => setCohort(e.target.value), children: [
              /* @__PURE__ */ jsx8("option", { value: "pure_svd", children: "Cohort 1: Plastic Tail SVD" }),
              /* @__PURE__ */ jsx8("option", { value: "pure_dual", children: "Cohort 2: Bilinear Procrustes" }),
              /* @__PURE__ */ jsx8("option", { value: "pure_graft", children: "Cohort 3: Subspace Blue \xB7 Optimal Transport Graft" }),
              /* @__PURE__ */ jsx8("option", { value: "hybrid", children: "Cohort 4: Hybrid Nullspace" })
            ] }),
            /* @__PURE__ */ jsx8("span", { className: "bb-muted", children: COHORT_HINTS[cohort] })
          ] }),
          /* @__PURE__ */ jsxs8("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsxs8("label", { style: { display: "grid", gap: 4, fontSize: 12, flex: 1 }, children: [
              "Layer",
              /* @__PURE__ */ jsx8(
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
            /* @__PURE__ */ jsxs8("label", { style: { display: "grid", gap: 4, fontSize: 12, flex: 1 }, children: [
              "Rank k",
              /* @__PURE__ */ jsx8(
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
          /* @__PURE__ */ jsxs8("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Module",
            /* @__PURE__ */ jsxs8("select", { className: "bb-select", value: moduleName, onChange: (e) => setModuleName(e.target.value), children: [
              /* @__PURE__ */ jsx8("option", { value: "mlp.down_proj", children: "mlp.down_proj" }),
              /* @__PURE__ */ jsx8("option", { value: "self_attn.o_proj", children: "self_attn.o_proj" }),
              /* @__PURE__ */ jsx8("option", { value: "mixer.shared_experts.down_proj", children: "mixer.shared_experts.down_proj" }),
              /* @__PURE__ */ jsx8("option", { value: "mixer.o_proj", children: "mixer.o_proj" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs8("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Alpha (",
            alpha,
            ")",
            /* @__PURE__ */ jsx8(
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
            /* @__PURE__ */ jsxs8("div", { className: "bb-row", children: [
              /* @__PURE__ */ jsx8(Btn6, { onClick: () => setAlpha(5e-4), children: "0.0005 Conservative" }),
              /* @__PURE__ */ jsx8(Btn6, { onClick: () => setAlpha(2e-3), children: "0.002 Balanced" }),
              /* @__PURE__ */ jsx8(Btn6, { onClick: () => setAlpha(8e-3), children: "0.008 Aggressive" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs8("label", { className: "bb-row", style: { fontSize: 12 }, children: [
            /* @__PURE__ */ jsx8("input", { type: "checkbox", checked: nullspace, onChange: (e) => setNullspace(e.target.checked) }),
            "Orthogonal Nullspace Projection"
          ] }),
          /* @__PURE__ */ jsxs8("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Storage Mode",
            /* @__PURE__ */ jsxs8("select", { className: "bb-select", value: storageMode, onChange: (e) => setStorageMode(e.target.value), children: [
              /* @__PURE__ */ jsx8("option", { value: "bf16_residual", children: "BF16 Residual Adapter (Recommended)" }),
              /* @__PURE__ */ jsx8("option", { value: "bf16_lowrank_residual", children: "BF16 Low-Rank Residual (Compact)" }),
              /* @__PURE__ */ jsx8("option", { value: "baked_bf16", children: "Baked BF16" }),
              /* @__PURE__ */ jsx8("option", { value: "requant_4bit", children: "4-Bit Requantized" })
            ] })
          ] }),
          /* @__PURE__ */ jsx8(Btn6, { primary: true, disabled: busy || !workerOnline, onClick: () => void executeKernel(), children: busyOp === "kernel" ? "Computing SVD\u2026" : workerOnline ? "Execute Physical MLX Kernel" : "Start MLX Worker in Overview" })
        ] })
      ] }),
      /* @__PURE__ */ jsxs8(Card5, { children: [
        /* @__PURE__ */ jsx8(CardTitle5, { children: "Singular Spectrum & Tensor Readout" }),
        error && /* @__PURE__ */ jsxs8(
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
              /* @__PURE__ */ jsxs8("div", { className: "bb-between", children: [
                /* @__PURE__ */ jsx8(Badge5, { variant: "warn", children: error.includes("409") || error.includes("kernel_busy") ? "409 \xB7 Resource busy" : error.includes("422") || error.includes("weights_unavailable") || error.includes("non_finite") ? "422 \xB7 Preflight or weights" : "Request error" }),
                onOpenStorage && /* @__PURE__ */ jsx8(Btn6, { onClick: onOpenStorage, children: "Open Storage & Health" })
              ] }),
              /* @__PURE__ */ jsx8("div", { className: "bb-mono", style: { fontSize: 12 }, children: error }),
              /* @__PURE__ */ jsx8("div", { className: "bb-muted", children: "Check model shards and available memory; if a lease is blocking work, inspect its holder in Storage & Health." })
            ]
          }
        ),
        !result && !error && /* @__PURE__ */ jsx8(
          EmptyState5,
          {
            title: workerOnline ? "Ready to slice physical weights" : "MLX Worker offline",
            description: workerOnline ? "Run a kernel on qwen2-0.5b-abliterated or another local checkpoint." : "Start the MLX Worker from Overview to slice tensors on Metal."
          }
        ),
        result && /* @__PURE__ */ jsxs8("div", { style: { display: "grid", gap: 12, marginTop: 10 }, children: [
          /* @__PURE__ */ jsxs8("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsxs8(Badge5, { variant: "ok", children: [
              fmtNum(result.latency_ms, 2),
              " ms"
            ] }),
            /* @__PURE__ */ jsxs8(Badge5, { variant: "muted", children: [
              "Shape [",
              (result.tensor_shape || []).join(" \xD7 "),
              "]"
            ] }),
            /* @__PURE__ */ jsxs8(Badge5, { variant: "muted", children: [
              "\u2016\u0394W\u2016_F ",
              fmtNum(result.frobenius_norm, 6)
            ] }),
            /* @__PURE__ */ jsxs8(Badge5, { variant: "muted", children: [
              "Retained ",
              fmtNum(result.retained_energy_pct, 2),
              "%"
            ] }),
            /* @__PURE__ */ jsxs8(Badge5, { variant: "muted", children: [
              "BF16 drift ",
              result.bf16_drift_pct == null ? "unknown" : `${fmtNum(result.bf16_drift_pct, 6)}%`
            ] }),
            /* @__PURE__ */ jsxs8(Badge5, { variant: "muted", children: [
              "Adapter overhead ",
              result.adapter_overhead_kb == null ? "unknown" : `${fmtNum(result.adapter_overhead_kb, 2)} KB`
            ] }),
            /* @__PURE__ */ jsxs8(Badge5, { variant: "muted", children: [
              "Compression ratio ",
              result.compression_ratio == null ? "unknown" : fmtNum(result.compression_ratio, 2)
            ] }),
            /* @__PURE__ */ jsxs8(Badge5, { variant: "muted", children: [
              "Signal survival cosine ",
              fmtNum(result.signal_survival_cos, 6)
            ] }),
            /* @__PURE__ */ jsxs8(Badge5, { variant: "muted", children: [
              "Predicted anchor drift ",
              fmtNum(result.predicted_anchor_drift_pct, 6),
              "%"
            ] }),
            result.rank_preserved != null && /* @__PURE__ */ jsxs8(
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
          /* @__PURE__ */ jsx8("div", { style: { display: "grid", gap: 6 }, children: sv.map((val, idx) => /* @__PURE__ */ jsxs8("div", { className: "bb-row", style: { gap: 10 }, children: [
            /* @__PURE__ */ jsxs8("span", { className: "bb-mono", style: { width: 34, fontSize: 11.5 }, children: [
              "\u03C3",
              idx + 1
            ] }),
            /* @__PURE__ */ jsx8("div", { className: "bb-bar-track", style: { flex: 1 }, children: /* @__PURE__ */ jsx8("div", { className: "bb-bar-fill", style: { width: `${Math.max(4, val / maxSv * 100)}%` } }) }),
            /* @__PURE__ */ jsx8("span", { className: "bb-mono", style: { width: 72, textAlign: "right", fontSize: 11.5 }, children: val.toFixed(2) })
          ] }, idx)) }),
          /* @__PURE__ */ jsx8("pre", { className: "bb-pre", children: JSON.stringify(result, null, 2) })
        ] })
      ] })
    ] })
  ] });
}

// src/App.tsx
import { Fragment as Fragment6, jsx as jsx9, jsxs as jsxs9 } from "react/jsx-runtime";
function AIResearchBench() {
  const api = useAppApi7();
  const apiRef = useRef7(api);
  apiRef.current = api;
  const { openChat } = useChatLauncher();
  const [tab, setTab] = useState9("overview");
  const [overview, setOverview] = useState9(null);
  const [fusion, setFusion] = useState9(null);
  const [lastSynced, setLastSynced] = useState9("");
  const [busy, setBusy] = useState9("");
  const [error, setError] = useState9(null);
  const [cliOpen, setCliOpen] = useState9(false);
  const [healthOpen, setHealthOpen] = useState9(false);
  const [theme, setTheme] = useState9(() => {
    try {
      return localStorage.getItem("arb_theme") === "night" ? "night" : "pearl";
    } catch {
      return "pearl";
    }
  });
  function toggleTheme() {
    setTheme((prev) => {
      const next = prev === "pearl" ? "night" : "pearl";
      try {
        localStorage.setItem("arb_theme", next);
      } catch {
      }
      return next;
    });
  }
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
  useEffect7(() => {
    void refresh();
    const timer = window.setInterval(() => {
      if (!document.hidden) void refresh();
    }, 5e3);
    return () => window.clearInterval(timer);
  }, [refresh]);
  useEffect7(() => {
    function onKey(e) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "j") {
        e.preventDefault();
        setCliOpen((v) => !v);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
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
  const leaseLabel = fusion === null ? "unknown" : fusion.metal_lease ? "held" : "idle";
  const studioStatus = fusion?.services?.harkness_studio?.status ?? "unknown";
  const mlxDaemonStatus = fusion?.services?.mlx_daemon?.status ?? "unknown";
  const omlxStatus = fusion?.local_models?.status ?? "unknown";
  const subtitle = overview?.project?.name ? `Campaign: ${overview.project.name}` : "Apple Silicon MLX Weight Surgery, Self-Improvement & Research Hub";
  return /* @__PURE__ */ jsxs9("div", { className: "bb-root", "data-theme": theme, children: [
    /* @__PURE__ */ jsx9("style", { children: BENDER_CSS }),
    /* @__PURE__ */ jsxs9("div", { className: "bb-shell", children: [
      /* @__PURE__ */ jsxs9("div", { className: "bb-main", children: [
        /* @__PURE__ */ jsx9(
          PageHeader,
          {
            title: "AI Research Bench",
            subtitle,
            actions: /* @__PURE__ */ jsxs9("div", { className: "bb-row", children: [
              /* @__PURE__ */ jsxs9(
                "button",
                {
                  type: "button",
                  className: `bb-chip ${healthOpen ? "active" : ""}`,
                  onClick: () => setHealthOpen((v) => !v),
                  "aria-expanded": healthOpen,
                  children: [
                    workerOnline ? "MLX :8437 Ready" : "Disk Mode",
                    " \xB7 Metal ",
                    leaseLabel,
                    " ",
                    healthOpen ? "\u25B4" : "\u25BE"
                  ]
                }
              ),
              /* @__PURE__ */ jsx9(Btn7, { onClick: toggleTheme, children: theme === "pearl" ? "Night" : "Pearl" }),
              /* @__PURE__ */ jsx9(Btn7, { onClick: () => void refresh(), disabled: !!busy, children: "Refresh" }),
              /* @__PURE__ */ jsx9(Btn7, { onClick: () => setCliOpen((v) => !v), children: cliOpen ? "Hide Harkness" : "\u2726 Harkness" }),
              /* @__PURE__ */ jsx9(
                Btn7,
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
        healthOpen && /* @__PURE__ */ jsxs9(Card6, { children: [
          /* @__PURE__ */ jsxs9("div", { className: "bb-between", style: { marginBottom: 8 }, children: [
            /* @__PURE__ */ jsx9("strong", { children: "Platform Services & Leases" }),
            lastSynced && /* @__PURE__ */ jsxs9("span", { className: "bb-mono bb-muted", children: [
              "Synced ",
              lastSynced
            ] })
          ] }),
          /* @__PURE__ */ jsxs9("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsxs9(Badge6, { variant: workerOnline ? "ok" : "muted", children: [
              "MLX Worker :8437 \xB7 ",
              overview?.worker?.state ?? "unknown"
            ] }),
            /* @__PURE__ */ jsxs9(Badge6, { variant: lockBusy ? "warn" : "muted", children: [
              "Kernel \xB7 ",
              lockBusy ? "busy" : "idle"
            ] }),
            /* @__PURE__ */ jsxs9(Badge6, { variant: fusion?.metal_lease ? "warn" : fusion ? "ok" : "muted", children: [
              "Metal Lease \xB7 ",
              leaseLabel
            ] }),
            /* @__PURE__ */ jsxs9(Badge6, { variant: studioStatus === "online" ? "ok" : "muted", children: [
              "Harkness :8420 \xB7 ",
              studioStatus
            ] }),
            /* @__PURE__ */ jsxs9(Badge6, { variant: omlxStatus === "online" ? "ok" : "muted", children: [
              "oMLX :8199 \xB7 ",
              omlxStatus
            ] }),
            /* @__PURE__ */ jsxs9(Badge6, { variant: mlxDaemonStatus === "online" ? "ok" : mlxDaemonStatus === "port_conflict" ? "warn" : "muted", children: [
              "MLX Daemon :8000 \xB7 ",
              mlxDaemonStatus === "port_conflict" ? "port in use (ComfyUI)" : mlxDaemonStatus
            ] })
          ] })
        ] }),
        error && /* @__PURE__ */ jsxs9(Card6, { children: [
          /* @__PURE__ */ jsx9(Badge6, { variant: "warn", children: "error" }),
          " ",
          error
        ] }),
        /* @__PURE__ */ jsx9("div", { className: "bb-tabs-scroll", children: /* @__PURE__ */ jsx9(
          SegmentedControl2,
          {
            value: tab,
            onChange: (v) => setTab(v),
            segments: [
              { key: "overview", label: "Overview & Pipelines" },
              { key: "benchmarks", label: "Benchmarks & Traces" },
              { key: "weightlab", label: "Weight Lab" },
              { key: "library", label: "Library & Reports" },
              { key: "storage", label: "Storage & Health" }
            ]
          }
        ) }),
        !overview ? /* @__PURE__ */ jsx9(
          EmptyState6,
          {
            title: "Loading AI Research Bench workspace",
            description: "Reading consolidated engine state via KiroCrew gateway."
          }
        ) : /* @__PURE__ */ jsxs9(Fragment6, { children: [
          tab === "overview" && /* @__PURE__ */ jsx9(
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
          tab === "benchmarks" && /* @__PURE__ */ jsx9(BenchmarksTab, { activeProject: overview.active_project, workerOnline }),
          tab === "weightlab" && /* @__PURE__ */ jsx9(WeightLabTab, { workerOnline, onOpenStorage: () => setTab("storage") }),
          tab === "library" && /* @__PURE__ */ jsx9(LibraryTab, { activeProject: overview.active_project }),
          tab === "storage" && /* @__PURE__ */ jsx9(StorageTab, {})
        ] })
      ] }),
      /* @__PURE__ */ jsx9(
        HarknessDrawer,
        {
          open: cliOpen,
          activeProject: overview?.active_project,
          onClose: () => setCliOpen(false)
        }
      )
    ] })
  ] });
}
export {
  AIResearchBench as default
};
