export const BENDER_CSS = `
.bb-root,
.bb-root *,
.bb-root *::before,
.bb-root *::after {
  box-sizing: border-box;
}
.bb-root {
  --bb-bg: #f7f6f2;
  --bb-surface: #eeede7;
  --bb-text: #242824;
  --bb-muted: #656b63;
  --bb-border: rgba(36, 40, 36, 0.16);
  --bb-sage: #dce3d4;
  --bb-accent: #506344;
  --bb-info: #4a6785;
  --bb-warn: #b8623b;
  --accent: #506344;

  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 16px;
  width: 100%;
  max-width: 100%;
  min-width: 0;
  overflow-x: clip;
  color: var(--text, var(--bb-text));
  font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif;
}
.bb-shell {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 16px;
  width: 100%;
  max-width: 100%;
  min-width: 0;
  align-items: start;
}
.bb-shell.cli-open {
  grid-template-columns: minmax(0, 1fr) clamp(320px, 32vw, 440px);
}
@media (max-width: 1023px) {
  .bb-shell.cli-open {
    grid-template-columns: minmax(0, 1fr);
  }
}
.bb-main {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 16px;
  min-width: 0;
  max-width: 100%;
}
.bb-root > *,
.bb-main > *,
.bb-stack > *,
.bb-split > *,
.bb-grid-2 > *,
.bb-grid-4 > * {
  min-width: 0;
  max-width: 100%;
}
.bb-serif {
  font-family: Georgia, 'Times New Roman', serif;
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
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 155px), 1fr));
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
  opacity: 0.78;
}
.bb-table-wrap {
  width: 100%;
  max-width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  border: 1px solid var(--border, var(--bb-border));
  border-radius: 10px;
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
  border-bottom: 1px solid var(--border, rgba(128, 128, 128, 0.16));
  vertical-align: top;
}
.bb-table th {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  opacity: 0.72;
}
.bb-input,
.bb-select {
  min-width: 0;
  max-width: 100%;
  padding: 7px 10px;
  border-radius: 8px;
  border: 1px solid var(--border, rgba(128, 128, 128, 0.3));
  background: transparent;
  color: inherit;
  font-size: 12.5px;
}
.bb-input {
  width: min(240px, 100%);
  flex: 1 1 160px;
}
@media (max-width: 768px) {
  .bb-input,
  .bb-select {
    font-size: 16px;
    min-height: 40px;
  }
}
.bb-pre {
  margin: 0;
  padding: 12px;
  border-radius: 10px;
  border: 1px solid var(--border, var(--bb-border));
  background: rgba(32, 37, 31, 0.94);
  color: #f4f4e9;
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
  border-bottom: 1px solid var(--border, rgba(128, 128, 128, 0.16));
  background: transparent;
  color: inherit;
  cursor: pointer;
}
.bb-list-item:hover {
  background: rgba(80, 99, 68, 0.1);
}
.bb-list-item.active {
  background: rgba(80, 99, 68, 0.18);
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
  background: var(--bb-accent, #506344);
}
.bb-stack {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 14px;
  min-width: 0;
  max-width: 100%;
}
.bb-link {
  color: var(--bb-info, #4a6785);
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
  border: 1px solid var(--border, var(--bb-border));
  border-radius: 10px;
  background: var(--surface, rgba(128, 128, 128, 0.06));
  overflow-wrap: anywhere;
  min-width: 0;
}
.bb-pipeline-stage strong {
  display: block;
  margin-bottom: 5px;
}
.bb-warning {
  color: var(--bb-warn, #b8623b);
  font-weight: 600;
}
.bb-chip-rail {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  min-width: 0;
  max-width: 100%;
}
@media (max-width: 768px) {
  .bb-chip-rail {
    flex-wrap: nowrap;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    scrollbar-width: none;
    padding-bottom: 4px;
  }
  .bb-chip-rail::-webkit-scrollbar {
    display: none;
  }
}
.bb-chip {
  flex: 0 0 auto;
  border: 1px solid var(--border, rgba(128, 128, 128, 0.3));
  border-radius: 999px;
  padding: 6px 11px;
  background: transparent;
  color: inherit;
  cursor: pointer;
  font-size: 12px;
  white-space: nowrap;
}
.bb-chip.active {
  background: var(--bb-accent, #506344);
  border-color: var(--bb-accent, #506344);
  color: #f7f6f2;
}
.bb-chip:focus-visible,
.bb-link:focus-visible,
.bb-list-item:focus-visible {
  outline: 2px solid var(--bb-accent, #506344);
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
  background: var(--bb-accent, #506344);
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
  border: 1px solid var(--border, var(--bb-border));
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
  font-family: Georgia, 'Times New Roman', serif;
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
  border-left: 3px solid var(--bb-accent, #506344);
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
  background: #1b201a;
  color: #f4f4e9;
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
  padding: 7px 11px;
  border-radius: 8px;
  font-size: 11.5px;
  font-weight: 600;
  margin-bottom: 10px;
}
.bb-visibility-banner.safe {
  background: rgba(80, 99, 68, 0.14);
  color: #3e5034;
  border: 1px solid rgba(80, 99, 68, 0.35);
}
.bb-visibility-banner.internal {
  background: rgba(184, 98, 59, 0.12);
  color: #9e4b27;
  border: 1px solid rgba(184, 98, 59, 0.32);
}

/* Collapsible Harkness CLI Side Panel */
.bb-cli-drawer {
  position: sticky;
  top: 12px;
  display: grid;
  grid-template-rows: auto auto minmax(180px, 1fr) auto;
  gap: 10px;
  padding: 14px;
  border-radius: 14px;
  border: 1px solid var(--border, var(--bb-border));
  background: #20251f;
  color: #f4f4e9;
  max-height: calc(100vh - 36px);
  min-width: 0;
}
.bb-cli-output {
  overflow: auto;
  padding: 10px;
  border-radius: 10px;
  background: #161a15;
  border: 1px solid rgba(255, 255, 255, 0.1);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 11.5px;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-word;
  min-height: 180px;
  max-height: 460px;
}
@media (max-width: 1023px) {
  .bb-cli-drawer {
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    top: auto;
    z-index: 60;
    height: 76dvh;
    max-height: 76dvh;
    border-radius: 18px 18px 0 0;
    padding-bottom: calc(14px + env(safe-area-inset-bottom, 0px));
    box-shadow: 0 -10px 34px rgba(0, 0, 0, 0.35);
  }
}
@media (max-width: 768px) {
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
