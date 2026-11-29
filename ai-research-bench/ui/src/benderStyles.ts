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
