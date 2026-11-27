export const BENDER_CSS = `
.bb-root {
  display: grid;
  gap: 16px;
  color: var(--text, #242824);
  font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif;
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
}
.bb-between {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.bb-grid-4 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 12px;
}
.bb-grid-2 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
  gap: 14px;
}
.bb-split {
  display: grid;
  grid-template-columns: minmax(260px, 340px) minmax(0, 1fr);
  gap: 14px;
}
@media (max-width: 860px) {
  .bb-split {
    grid-template-columns: 1fr;
  }
}
.bb-muted {
  font-size: 12px;
  opacity: 0.76;
}
.bb-table-wrap {
  overflow-x: auto;
  border: 1px solid var(--border, rgba(128, 128, 128, 0.22));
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
  padding: 7px 10px;
  border-radius: 8px;
  border: 1px solid var(--border, rgba(128, 128, 128, 0.3));
  background: transparent;
  color: inherit;
  font-size: 12.5px;
}
.bb-pre {
  margin: 0;
  padding: 12px;
  border-radius: 10px;
  border: 1px solid var(--border, rgba(128, 128, 128, 0.22));
  background: rgba(32, 37, 31, 0.92);
  color: #dce3d4;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 11.5px;
  line-height: 1.5;
  overflow: auto;
  max-height: 360px;
  white-space: pre-wrap;
  word-break: break-word;
}
.bb-list-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  width: 100%;
  text-align: left;
  padding: 8px 10px;
  border: none;
  border-bottom: 1px solid var(--border, rgba(128, 128, 128, 0.16));
  background: transparent;
  color: inherit;
  cursor: pointer;
}
.bb-list-item:hover {
  background: rgba(80, 99, 68, 0.12);
}
.bb-list-item.active {
  background: rgba(80, 99, 68, 0.2);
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
  background: var(--ok, #506344);
}

.bb-stack { display: grid; gap: 14px; }
.bb-link { color: var(--accent, #526b7a); font-size: 12px; font-weight: 600; text-decoration: none; }
.bb-link:hover { text-decoration: underline; }
.bb-status-grid { display: grid; gap: 9px; margin-top: 12px; }
.bb-pipeline { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 8px; margin-top: 12px; }
.bb-pipeline-stage, .bb-notice { padding: 10px; border: 1px solid var(--border, rgba(128,128,128,.25)); border-radius: 10px; background: var(--surface, rgba(128,128,128,.06)); overflow-wrap: anywhere; }
.bb-pipeline-stage strong { display: block; margin-bottom: 5px; }
.bb-warning { color: var(--warning, #b66b3f); font-weight: 600; }
.bb-chip { border: 1px solid var(--border, rgba(128,128,128,.3)); border-radius: 999px; padding: 6px 10px; background: transparent; color: inherit; cursor: pointer; font-size: 12px; }
.bb-chip.active { background: var(--accent, #526b7a); border-color: var(--accent, #526b7a); color: #fff; }
.bb-chip:focus-visible, .bb-link:focus-visible, .bb-list-item:focus-visible { outline: 2px solid var(--accent, #526b7a); outline-offset: 2px; }
.bb-document-list { max-height: 520px; overflow-y: auto; margin-top: 8px; }
.bb-pagination { margin-top: 10px; }
.bb-memory { height: 14px; border-radius: 999px; overflow: hidden; background: rgba(128,128,128,.22); margin: 14px 0 8px; }
.bb-memory-fill { height: 100%; background: var(--accent, #526b7a); }
`
