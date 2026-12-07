export const BENDER_CSS = `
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
  --bb-warn: #99502f;
  --bb-code-bg: #20251f;
  --bb-code-ink: #f4f4e9;
  --bb-shadow: 0 12px 36px rgba(36, 40, 36, 0.14);
  --accent: var(--bb-accent);

  /* The App Kit reads host tokens. Scope its primitives to the workspace palette. */
  --bg: var(--bb-bg);
  --bg-elevated: var(--bb-card);
  --bg-accent: var(--bb-surface);
  --bg-hover: var(--bb-surface);
  --card: var(--bb-card);
  --card-fg: var(--bb-text);
  --card-hl: transparent;
  --text: var(--bb-text);
  --text-strong: var(--bb-text);
  --muted: var(--bb-muted);
  --muted-strong: var(--bb-muted);
  --border: var(--bb-border);
  --border-strong: var(--bb-accent);
  --ring: var(--bb-accent);
  --chrome: var(--bb-surface);
  --muted-fg: var(--bb-text);
  --accent-subtle: var(--bb-sage);
  --info: var(--bb-info);
  --info-text: var(--bb-info);
  --ok: var(--bb-accent);
  --warn: var(--bb-warn);
  --danger: var(--bb-warn);
  --danger-text: var(--bb-warn);
  --danger-subtle: var(--warn-subtle);
  --accent-fg: var(--bb-accent-ink);
  --accent-hover: var(--bb-accent);
  --accent-glow: transparent;
  --ok-text: var(--bb-accent);
  --ok-subtle: var(--bb-sage);
  --warn-text: var(--bb-warn);
  --warn-subtle: color-mix(in srgb, var(--bb-warn) 15%, var(--bb-card));
  color-scheme: light;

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
  color-scheme: dark;
  --bb-bg: #1c201c;
  --bb-card: #262c25;
  --bb-surface: #30362e;
  --bb-text: #f4f4e9;
  --bb-muted: #a6afa2;
  --bb-border: rgba(244, 244, 233, 0.14);
  --bb-sage: rgba(140, 168, 122, 0.2);
  --bb-accent: #bad1a8;
  --bb-accent-ink: #161a15;
  --bb-info: #8bb0d4;
  --bb-warn: #e08d67;
  --bb-code-bg: #141813;
  --bb-code-ink: #f4f4e9;
  --bb-shadow: 0 16px 44px rgba(0, 0, 0, 0.45);
}
/* The assistant adds its docked column while open. */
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
.bb-tab-panel {
  min-width: 0;
  animation: bb-tab-enter 160ms cubic-bezier(0.22, 1, 0.36, 1);
}
@keyframes bb-tab-enter {
  from { opacity: 0.72; transform: translateY(3px); }
}
.bb-overview-state { margin-top: 8px; }
.bb-overview-state .bb-muted { font-size: 12px; }
.bb-receipt-reason { margin-top: 3px; font-size: 13px; }
.bb-overview-disclosure {
  min-width: 0;
  border: 1px solid var(--bb-border);
  border-radius: 12px;
  background: var(--bb-card);
}
.bb-overview-disclosure summary {
  padding: 13px 16px;
  cursor: pointer;
  font-weight: 600;
  min-height: 44px;
}
.bb-overview-disclosure summary span { margin-inline-start: 8px; font-size: 13px; color: var(--bb-muted); font-weight: 400; }
.bb-overview-disclosure summary:focus-visible { outline: 2px solid var(--bb-accent); outline-offset: 2px; border-radius: 10px; }
.bb-disclosure-content { min-width: 0; padding: 0 16px 16px; }
.bb-storage-heading { margin: 4px 0 0; font-size: 20px; font-weight: 650; }
.bb-storage-scope { margin: 4px 0 0; }
.bb-storage-feedback { padding: 10px 12px; background: var(--bb-bg); border: 1px solid var(--bb-border); border-radius: 8px; }
.bb-storage-path { margin-top: 3px; font-size: 12px; overflow-wrap: anywhere; }
.bb-storage-primary { min-height: 44px; padding: 7px 13px; background: var(--bb-accent); color: var(--bb-accent-ink); border: 1px solid var(--bb-accent); border-radius: 8px; font: inherit; cursor: pointer; }
.bb-storage-primary:disabled { opacity: 0.55; cursor: default; }
.bb-storage-primary:focus-visible, .bb-storage-feedback:focus-visible { outline: 2px solid var(--bb-accent); outline-offset: 2px; }
.bb-overview-receipts {
  display: grid;
  gap: 8px;
  list-style: none;
  margin: 8px 0 0;
  padding: 0;
}
.bb-overview-receipts li {
  padding: 8px 0;
  border-block-start: 1px solid var(--bb-border);
  overflow-wrap: anywhere;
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
  margin: 5px 0 8px;
}
.bb-memory-reading { margin-block: 12px; }
.bb-memory-fill {
  height: 100%;
  background: var(--bb-accent);
}
.bb-section-nav {
  display: flex;
  flex-wrap: wrap;
  width: fit-content;
  max-width: 100%;
  min-width: 0;
  gap: 3px;
  padding: 3px;
  border: 1px solid var(--bb-border);
  background: var(--bb-card);
  border-radius: 11px;
}
.bb-section-nav button {
  flex: 0 1 auto;
  padding: 6px 10px;
  min-height: 32px;
  color: var(--bb-muted);
  background: transparent;
  border: 1px solid transparent;
  border-radius: 8px;
  font: inherit;
  font-size: 12px;
  font-weight: 500;
  text-align: center;
  cursor: pointer;
}
.bb-section-nav button:hover { background: var(--bb-surface); color: var(--bb-text); }
.bb-section-nav button[aria-current], .bb-section-nav button[aria-pressed="true"] {
  color: var(--bb-text);
  background: var(--bb-sage);
  border-color: var(--bb-border);
}
.bb-section-nav button:focus-visible { outline: 2px solid var(--bb-accent); outline-offset: 1px; }
@media (max-width: 560px) {
  .bb-section-nav button { min-height: 44px; }
  .bb-overview-disclosure summary span { display: block; margin: 2px 0 0; }
}

/* Research Bench navigation and document surfaces */
.bb-root .bb-app-header, .bb-workspace-bar, .bb-reader-tools {
  display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px;
}
.bb-app-header { padding:2px 0 14px; border-bottom:1px solid var(--bb-border); }
.bb-brand, .bb-app-mark, .bb-tool, .bb-chip, .bb-file-meta, .bb-campaign-trigger, .bb-campaign-title {
  display:inline-flex; align-items:center; gap:7px;
}
.bb-brand { gap:12px; }
.bb-brand h1 { margin:0; color:var(--bb-text); font:normal clamp(23px, 2.3vw, 33px)/1.15 Georgia, serif; letter-spacing:-.04em; }
.bb-app-mark { justify-content:center; width:38px; height:38px; border-radius:11px; background:var(--bb-sage); color:var(--bb-accent); }
.bb-tool, .bb-workspace-nav button, .bb-view-nav button {
  min-height:36px; border:1px solid transparent; border-radius:7px; padding:6px 10px;
  background:transparent; color:var(--bb-text); font:inherit; font-size:13px; font-weight:550; cursor:pointer;
}
.bb-tool { border-color:var(--bb-border); justify-content:center; }
.bb-icon-tool { padding:6px; width:36px; }
.bb-tool:hover, .bb-workspace-nav button:hover, .bb-view-nav button:hover { background:var(--bb-surface); }
.bb-primary-tool, .bb-primary-tool:hover { border-color:var(--bb-accent); color:var(--bb-accent-ink); background:var(--bb-accent); }
.bb-utility-group { display:inline-flex; align-items:center; gap:1px; border:1px solid var(--bb-border); border-radius:8px; padding:2px; }
.bb-utility-group .bb-tool { min-height:30px; border:0; border-radius:5px; }
.bb-utility-group .bb-icon-tool { width:32px; }
.bb-utility-group .bb-tool[aria-expanded="true"] { background:var(--bb-sage); color:var(--bb-accent); }
.bb-tool:disabled, .bb-chip:disabled { opacity:.6; cursor:default; }
.bb-root :where(button, summary, select, input, a):focus-visible { outline:2px solid var(--bb-accent); outline-offset:2px; }
.bb-workspace-bar { border-bottom:1px solid var(--bb-border); padding-bottom:9px; gap:8px; }
.bb-workspace-nav, .bb-view-nav { display:flex; align-items:center; flex-wrap:wrap; gap:4px; }
.bb-workspace-nav button { display:flex; align-items:center; justify-content:center; gap:7px; }
.bb-workspace-nav button[aria-current] { color:var(--bb-accent); background:var(--bb-sage); }
.bb-view-nav { gap:2px; }
.bb-view-nav button { font-size:12px; color:var(--bb-muted); }
.bb-view-nav button[aria-current] { color:var(--bb-text); text-decoration:underline; text-decoration-color:var(--bb-accent); text-underline-offset:5px; }
.bb-operator-grid > div { align-self:stretch; }
.bb-operator-grid .bb-between { align-items:flex-start; }
.bb-main :is(.card-glow,.stat-accent) { background:var(--bb-card); color:var(--bb-text); border-color:var(--bb-border); border-radius:12px; transition-property:box-shadow, transform; }
.bb-main :is(.card-glow,.stat-accent).animate-rise { animation:none; }
.bb-main .card-glow { padding:clamp(14px,1.3vw,20px); margin-block-end:0; }
.bb-checkpoint { margin-top:8px; color:var(--bb-muted); font-size:12px; }
.bb-checkpoint summary { cursor:pointer; padding-block:4px; }
.bb-checkpoint p { margin:5px 0; overflow-wrap:anywhere; }
.bb-main :is(.card-glow,.stat-accent)::before { pointer-events:none; }
.bb-main .bb-feedback, .bb-manage { padding:12px 14px; border:1px solid var(--bb-border); border-radius:10px; background:var(--bb-card); overflow-wrap:anywhere; }
.bb-feedback[role="alert"] { border-inline-start:3px solid var(--bb-warn); }
.bb-feedback code { display:block; font-size:12px; margin-block-start:4px; }
.bb-feedback details { margin-top:6px; }
.bb-feedback summary { cursor:pointer; }
.bb-manage { display:flex; flex-wrap:wrap; align-items:center; gap:10px 20px; }
.bb-manage h3, .bb-manage p { margin:0; }
.bb-manage h3 { font-size:14px; }
.bb-manage p { font-size:13px; color:var(--bb-muted); flex:1 1 270px; }
.bb-file-meta { font-size:12px; margin-bottom:2px; }
.bb-library-empty { display:grid; justify-items:center; margin:30px 0; color:var(--bb-muted); }
.bb-reader-tools { padding-block:5px 12px; border-bottom:1px solid var(--bb-border); }
.bb-reader-tools .bb-select { min-height:32px; }
.bb-json-view { min-width:0; max-height:620px; overflow:auto; padding:12px; border-radius:9px; background:var(--bb-bg); border:1px solid var(--bb-border); }
.bb-json-heading { margin-bottom:6px; font-weight:600; }
.bb-json-entries { font:12px/1.6 ui-monospace, SFMono-Regular, Menlo, monospace; overflow-wrap:anywhere; }
.bb-json-entries .bb-json-entries { padding-left:12px; margin-left:6px; border-left:1px solid var(--bb-border); }
.bb-json-field, .bb-json-entries summary { padding:4px 3px; border-bottom:1px solid var(--bb-border); }
.bb-json-field { display:flex; align-items:baseline; flex-wrap:wrap; gap:3px 12px; }
.bb-json-field code { white-space:pre-wrap; color:var(--bb-text); }
.bb-json-key { color:var(--bb-accent); font-weight:600; }
.bb-json-entries summary { cursor:pointer; }
.bb-json-entries summary span + span { margin-left:10px; }
@container bench-main (max-width:660px) {
  .bb-header-tools { gap:6px; }
  .bb-utility-group .bb-tool { min-height:40px; }
  .bb-utility-group .bb-icon-tool { width:40px; }
  .bb-tool, .bb-view-nav button, .bb-workspace-nav button { min-height:44px; }
  .bb-workspace-nav { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); width:100%; }
  .bb-view-nav { padding-inline:2px; }
  .bb-workspace-nav button { flex-direction:column; gap:3px; padding:4px 2px; font-size:12px; }
}

@container bench-main (max-width:380px) {
  .bb-utility-group .bb-services-label { display:none; }
}

/* Editorial Markdown Reader */
.bb-md-surface {
  padding: 16px 18px;
  border-radius: 12px;
  border: 1px solid var(--bb-border);
  background: var(--bb-card);
  color: var(--bb-text);
  max-height: 620px;
  overflow-y: auto;
  overflow-x: hidden;
  line-height: 1.65;
  font-size: 14px;
  overflow-wrap: anywhere;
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
/* Fixed Slide-Over Harkness Drawer (zero layout reflow/clipping) */
.bb-path {
  overflow-wrap: anywhere;
  word-break: break-word;
  min-width: 0;
  max-width: 100%;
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
  grid-template-rows: auto minmax(0, 1fr) auto auto;
  gap: 8px;
  padding: 14px;
  border-radius: 16px;
  --hd-bg: var(--bb-bg);
  --hd-card: var(--bb-card);
  --hd-surface: var(--bb-surface);
  --hd-text: var(--bb-text);
  --hd-muted: var(--bb-muted);
  --hd-border: var(--bb-border);
  --hd-accent: var(--bb-accent);
  --hd-accent-ink: var(--bb-accent-ink);
  --hd-sage: var(--bb-sage);
  border: 1px solid var(--hd-border);
  background: var(--hd-bg);
  color: var(--hd-text);
  box-shadow: 0 18px 48px rgba(0, 0, 0, 0.52);
  min-width: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif;
  animation: bb-drawer-enter 280ms cubic-bezier(0.22, 1, 0.36, 1);
}
@keyframes bb-drawer-enter { from { opacity: 0.72; transform: translateX(12px); } }
.bb-drawer-header, .bb-drawer-composer { display: grid; gap: 6px; min-width: 0; }
.bb-drawer-composer { position: relative; }
.bb-drawer-composer form { display: flex; align-items: flex-end; gap: 8px; }
.bb-drawer-composer textarea {
  flex: 1 1 0;
  min-width: 0;
  min-height: 42px;
  max-height: 112px;
  padding: 10px;
  line-height: 1.4;
  resize: none;
  field-sizing: content;
  overflow-y: auto;
}
.bb-drawer-heading, .bb-drawer-session, .bb-drawer-actions, .bb-drawer-footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  min-width: 0;
  gap: 6px 8px;
}
.bb-drawer-heading, .bb-drawer-footer { justify-content: space-between; }
.bb-drawer-session select { flex: 1 1 0; }
.bb-cli-drawer select {
  min-width: 0;
  max-width: 100%;
  min-height: 36px;
  padding: 4px 8px;
  border: 1px solid var(--hd-border);
  border-radius: 8px;
  background: var(--hd-card);
  color: var(--hd-text);
  font: inherit;
  font-size: 13px;
}
.bb-drawer-modes {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 5px;
}
.bb-drawer-modes .bb-chip { text-align: center; }
.bb-drawer-modes .bb-chip[aria-pressed="true"] {
  color: var(--hd-accent-ink);
  background: var(--hd-accent);
  border-color: var(--hd-accent);
}
.bb-drawer-settings {
  padding-inline: 8px;
  border: 1px solid var(--hd-border);
  border-radius: 8px;
  font-size: 13px;
}
.bb-drawer-settings summary { cursor: pointer; min-height: 36px; padding-block: 8px; }
.bb-drawer-settings summary span { margin-inline-start: 6px; color: var(--hd-muted); font-size: 12px; }
.bb-drawer-model-settings {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 8px;
  padding-bottom: 8px;
}
.bb-drawer-model-settings label { display: grid; gap: 3px; min-width: 0; }
.bb-drawer-model-settings label:first-child { grid-column: 1 / -1; }
.bb-drawer-empty {
  padding: 12px;
  font-size: 13px;
  line-height: 1.5;
  color: var(--hd-muted);
}
.bb-drawer-empty strong { font-family: Georgia, serif; color: var(--hd-text); font-size: 19px; }
.bb-drawer-empty p { margin: 6px 0 12px; }
.bb-drawer-shortcuts { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.bb-drawer-caption, .bb-drawer-footer {
  color: var(--hd-muted);
  font-size: 12px;
  overflow-wrap: anywhere;
}
.bb-drawer-footer a { color: var(--hd-accent); text-decoration: underline; }
.bb-cli-drawer :where(button, textarea, select, a, summary):focus-visible {
  outline: 2px solid var(--hd-accent);
  outline-offset: 2px;
}
.bb-slash-menu {
  position: absolute;
  z-index: 1;
  bottom: calc(100% + 4px);
  width: 100%;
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
.bb-slash-item:hover, .bb-slash-item[aria-selected="true"] {
  background: var(--hd-sage);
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
    animation-name: bb-drawer-rise;
  }
  .bb-drawer-close,
  .bb-send-btn,
  .bb-drawer-composer textarea,
  .bb-cli-drawer select,
  .bb-drawer-settings summary,
  .bb-chip {
    min-height: 44px;
  }
  .bb-hide-mobile {
    display: none !important;
  }
}
@keyframes bb-drawer-rise { from { opacity: 0.72; transform: translateY(12px); } }
@media (prefers-reduced-motion: reduce) {
  .bb-tab-panel, .bb-cli-drawer { animation: none; }
}
@media (min-width: 769px) {
  .bb-mobile-only {
    display: none !important;
  }
}
`;
