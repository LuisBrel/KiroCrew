export const HARKNESS_WORKBENCH_CSS = `
.bb-cli-drawer[data-hd-view] {
  --hd-gutter: clamp(14px, 2vw, 22px);
  width: min(516px, calc(100vw - 32px)); padding: 0; gap: 0; overflow: hidden;
  font-family: inherit;
}
.bb-cli-drawer[data-hd-view]:focus { outline: none; }
.bb-cli-drawer[data-hd-view] button { font-family: inherit; }
.bb-cli-drawer[data-hd-view] :where(button, select, textarea, a, summary):focus-visible {
  outline: 2px solid var(--hd-accent); outline-offset: -2px;
}
.bb-cli-drawer[data-hd-view] button:disabled { opacity: .48; cursor: not-allowed; }
.bb-cli-drawer svg { flex: 0 0 auto; vertical-align: middle; }
.bb-cli-drawer[data-hd-view] .bb-drawer-header { gap: 0; }
.bb-cli-drawer .bb-drawer-heading { flex-wrap: nowrap; gap: 12px; padding: 18px var(--hd-gutter) 16px; }
.bb-hw-mark, .bb-hw-view-icon { display: grid; place-items: center; flex: 0 0 auto; background: var(--hd-sage); color: var(--hd-accent); }
.bb-hw-mark { width: 40px; height: 40px; border-radius: 12px; }
.bb-hw-identity { flex: 1; min-width: 0; }
.bb-hw-identity h2 { margin: 0; color: var(--hd-text); font: 500 23px/1.1 Georgia, serif; letter-spacing: -.035em; }
.bb-cli-drawer .bb-drawer-caption { display: flex; align-items: center; gap: 5px; margin-top: 3px; font-size: 11.5px; line-height: 1.4; }
.bb-drawer-actions { flex: 0 0 auto; }
.bb-cli-drawer :is(.bb-hw-icon, .bb-hw-tab, .bb-hw-shortcut, .bb-hw-text-button) {
  appearance: none; display: inline-flex; align-items: center; justify-content: center; gap: 7px;
  min-width: 0; border: 0; background: transparent; color: var(--hd-muted); cursor: pointer; font-size: 13px;
}
.bb-cli-drawer .bb-hw-icon { width: 33px; height: 33px; padding: 0; border-radius: 8px; }
.bb-cli-drawer :is(.bb-hw-icon,.bb-hw-text-button,.bb-hw-tab):hover:not(:disabled) { background: var(--hd-sage); color: var(--hd-text); }
.bb-cli-drawer[data-hd-view] .bb-drawer-modes {
  display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 2px; padding: 0 var(--hd-gutter); border-bottom: 1px solid var(--hd-border);
}
.bb-cli-drawer .bb-hw-tab { position: relative; min-height: 42px; padding: 4px 2px; border-radius: 6px 6px 0 0; font-size: 12.5px; font-weight: 500; }
.bb-cli-drawer .bb-hw-tab[aria-pressed="true"] { color: var(--hd-text); }
.bb-hw-tab[aria-pressed="true"]::after { content: ''; position: absolute; inset: auto 8px -1px; border-bottom: 2px solid var(--hd-accent); }
.bb-cli-drawer .bb-drawer-session { flex-wrap: nowrap; gap: 5px; padding: 5px var(--hd-gutter); border-bottom: 1px solid var(--hd-border); color: var(--hd-muted); }
.bb-cli-drawer .bb-drawer-session select { flex: 1 1 0; min-height: 33px; border: 0; background: transparent; white-space: nowrap; text-overflow: ellipsis; }
.bb-cli-drawer select option, .bb-cli-drawer select optgroup { background: var(--hd-card); color: var(--hd-text); }
.bb-cli-drawer .bb-chat-feed {
  align-content: start; gap: 12px; padding: 17px var(--hd-gutter); border: 0; border-radius: 0; background: var(--hd-bg);
  min-width: 0; min-height: 0; overscroll-behavior: contain; scrollbar-width: thin; scrollbar-color: var(--hd-border) transparent;
}
.bb-cli-drawer .bb-drawer-empty { padding: clamp(8px, 4vh, 34px) 2px 6px; min-width: 0; }
.bb-hw-view-icon { width: 44px; height: 44px; border-radius: 13px; margin-bottom: 15px; }
.bb-drawer-empty h3 { margin: 0; color: var(--hd-text); font: 500 clamp(23px, 3vw, 28px)/1.16 Georgia, serif; letter-spacing: -.035em; }
.bb-cli-drawer .bb-drawer-empty p { max-width: 42ch; margin: 8px 0 18px; font-size: 13px; line-height: 1.55; }
.bb-hw-shortcuts { display: flex; flex-wrap: wrap; gap: 6px; }
.bb-cli-drawer .bb-hw-shortcut { justify-content: flex-start; min-height: 35px; padding: 6px 10px; border: 1px solid var(--hd-border); border-radius: 8px; color: var(--hd-text); background: var(--hd-card); font-size: 12px; }
.bb-cli-drawer .bb-hw-shortcut:hover { border-color: var(--hd-accent); }
.bb-hw-shortcut svg { color: var(--hd-accent); }
.bb-cli-drawer .bb-hw-text-button { min-height: 32px; padding: 5px 7px; border-radius: 7px; font-size: 12px; }
.bb-drawer-empty .bb-hw-text-button { margin-top: 10px; }
.bb-cli-drawer .bb-msg { min-width: 0; font-size: 13.5px; padding: 10px 12px; }
.bb-cli-drawer .bb-msg.assistant { border: 0; padding-inline: 1px; background: transparent; }
.bb-cli-drawer .bb-msg-meta { margin-bottom: 5px; font: inherit; font-size: 11px; font-weight: 600; line-height: 1.4; }
.bb-hw-note { margin: 0; color: var(--hd-muted); font-size: 12px; line-height: 1.45; }
.bb-hw-toolbar { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.bb-hw-toolbar > strong { margin-right: auto; }
.bb-hw-tools, .bb-hw-approval, .bb-hw-run {
  display: grid; gap: 8px; min-width: 0; padding: 11px 13px; border: 1px solid var(--hd-border); border-radius: 10px; background: var(--hd-card); font-size: 13px;
}
.bb-hw-tools[open] > summary { margin-bottom: 8px; }
.bb-hw-tools summary, .bb-hw-approval summary { cursor: pointer; overflow-wrap: anywhere; }
.bb-hw-tools summary span, .bb-hw-run > p { color: var(--hd-muted); }
.bb-hw-tools summary span { margin-left: 6px; font-variant-numeric: tabular-nums; }
.bb-hw-run p { margin: 0; overflow-wrap: anywhere; white-space: pre-wrap; }
.bb-hw-run-title { display: inline-flex; align-items: center; gap: 7px; }
.bb-hw-dot, .bb-hw-health i { display: inline-block; flex: 0 0 auto; width: 6px; height: 6px; border-radius: 50%; background: var(--hd-accent); }
.bb-hw-approval { border-color: var(--hd-accent); }
.bb-hw-approval pre, .bb-hw-activity pre { max-height: 180px; margin: 0; padding: 6px; overflow: auto; white-space: pre-wrap; overflow-wrap: anywhere; border-radius: 7px; background: var(--hd-surface); font: 12px/1.5 ui-monospace, monospace; }
.bb-hw-activity { display: grid; gap: 6px; margin: 0; padding: 0 0 0 19px; }
.bb-hw-activity li > strong { display: block; margin-bottom: 4px; }
.bb-hw-toolbar :is(.bb-send-btn,.bb-drawer-close) { display: inline-flex; align-items: center; gap: 6px; width: auto; min-width: 0; min-height: 32px; }
.bb-cli-drawer[data-hd-view] .bb-drawer-composer { padding: 6px var(--hd-gutter) 0; background: var(--hd-bg); }
.bb-cli-drawer .bb-drawer-composer form {
  display: grid; min-width: 0; gap: 0; padding: 4px; border: 1px solid var(--hd-border); border-radius: 15px; background: var(--hd-card);
}
.bb-cli-drawer .bb-drawer-composer form:focus-within { border-color: var(--hd-accent); }
.bb-cli-drawer .bb-drawer-composer textarea { width: 100%; min-height: 47px; max-height: min(105px, 15dvh); padding: 10px; border: 0; border-radius: 10px; background: transparent; color: var(--hd-text); font-family: inherit; font-size: 14px; line-height: 1.5; }
.bb-cli-drawer .bb-drawer-composer textarea::placeholder { color: var(--hd-muted); opacity: 1; }
.bb-hw-composer-bar { display: flex; align-items: center; gap: 8px; padding: 3px 4px; min-width: 0; }
.bb-hw-controls { flex: 1; min-width: 0; display: flex; align-items: end; gap: 5px; }
.bb-cli-drawer .bb-hw-controls label { display: grid; min-width: 0; gap: 1px; color: var(--hd-muted); font-weight: 500; line-height: 1.3; font-size: 10px; padding: 3px 4px; }
.bb-cli-drawer .bb-hw-controls .bb-hw-model { flex: 1; }
.bb-cli-drawer .bb-hw-controls select { cursor: pointer; min-width: 0; width: 100%; max-width: 100%; margin: 0; border: 0; border-radius: 4px; background: transparent; color: var(--hd-text); font: inherit; font-size: 12px; min-height: 25px; padding: 1px 0; text-overflow: ellipsis; }
.bb-cli-drawer .bb-hw-controls select:focus-visible { outline: 2px solid var(--hd-accent); outline-offset: 1px; }
.bb-cli-drawer .bb-hw-controls label:focus-within, .bb-cli-drawer .bb-hw-controls label:hover { background: var(--hd-sage); border-radius: 6px; }
.bb-hw-context { margin: 0 2px 2px; display: flex; align-items: center; gap: 5px; font-size: 11px; color: var(--hd-muted); overflow-wrap: anywhere; }
.bb-cli-drawer .bb-hw-send { display: grid; place-items: center; flex-shrink: 0; width: 34px; min-width: 34px; height: 34px; margin-left: auto; padding: 0; border-radius: 9px; }
.bb-hw-notice { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 5px 8px 5px 10px; max-height: 17dvh; overflow-y: auto; background: var(--hd-sage); color: var(--hd-text); border-radius: 8px; overflow-wrap: anywhere; font-size: 12px; }
.bb-cli-drawer .bb-slash-menu { left: var(--hd-gutter); right: var(--hd-gutter); width: auto; max-height: min(215px, 35dvh); }
.bb-cli-drawer .bb-drawer-footer { padding: 4px var(--hd-gutter) max(6px, env(safe-area-inset-bottom)); gap: 2px 8px; font-size: 11px; }
.bb-hw-receipt:empty { display: none; }
.bb-hw-services { margin-left: auto; display: flex; gap: 10px; align-items: center; }
.bb-hw-health, .bb-hw-health a { display: inline-flex; align-items: center; gap: 4px; color: var(--hd-muted); }
.bb-hw-health[data-online="true"] i { background: var(--hd-accent); }
.bb-hw-health:not([data-online="true"]) i { border: 1px solid var(--hd-muted); background: transparent; }
.bb-cli-drawer .bb-drawer-footer .bb-hw-icon { width: 29px; height: 29px; }
.bb-cli-drawer[data-hd-view="terminal"] { width: min(900px, calc(100vw - 32px)); grid-template-rows: auto minmax(0, 1fr) auto; }
.bb-hw-terminal { display: grid; grid-template-rows: auto minmax(0, 1fr) auto; gap: 8px; min-width: 0; min-height: 0; padding: 12px var(--hd-gutter) 4px; }
.bb-hw-terminal-bar > strong { display: inline-flex; align-items: center; gap: 7px; font-size: 13px; }
.bb-hw-terminal-screen { position: relative; min-width: 0; min-height: 0; }
.bb-hw-terminal-viewport { height: 100%; overflow: hidden; border: 1px solid var(--hd-border); border-radius: 10px; background: var(--hd-bg); padding: 5px; }
.bb-hw-terminal-viewport > .xterm { height: 100%; }
.bb-hw-terminal-viewport:focus-within { border-color: var(--hd-accent); }
.bb-hw-terminal-empty { position: absolute; inset: 1px; border-radius: 9px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; pointer-events: none; color: var(--hd-muted); background: var(--hd-surface); font: 12px/1.4 ui-monospace, monospace; }
@media (max-width: 768px) {
  .bb-cli-drawer[data-hd-view] { top: 0; left: 0; right: 0; bottom: 0; width: 100%; height: 100dvh; max-height: 100dvh; border: 0; border-radius: 0; padding-top: env(safe-area-inset-top); }
  .bb-cli-drawer .bb-hw-icon, .bb-cli-drawer .bb-drawer-footer .bb-hw-icon, .bb-cli-drawer .bb-hw-send { min-width: 44px; min-height: 44px; }
  .bb-cli-drawer :is(.bb-hw-tab,.bb-hw-shortcut,.bb-hw-text-button,.bb-hw-toolbar button) { min-height: 44px; }
}
@media (max-width: 460px) {
  .bb-cli-drawer .bb-hw-tab { gap: 4px; font-size: 11.5px; }
  .bb-cli-drawer .bb-drawer-heading { padding-block: 10px; gap: 8px; }
  .bb-drawer-actions { gap: 0; }
}
@media (max-height: 520px) {
  .bb-cli-drawer .bb-drawer-heading { padding-block: 4px; }
  .bb-cli-drawer .bb-drawer-session { padding-block: 1px; }
}

.bb-shell[data-assistant-open="true"] { grid-template-columns: minmax(0, 1fr) auto; gap: 12px; align-items: start; }
.bb-main { container-type: inline-size; container-name: bench-main; align-content: start; }
@container bench-main (max-width: 760px) {
  .bb-split, .bb-research-layout, .bb-research-phases { grid-template-columns: minmax(0, 1fr); }
}
.bb-cli-drawer.bb-assistant-panel[data-hd-view] {
  position: sticky; inset: 12px auto auto; z-index: 4; width: var(--panel-width); height: calc(100dvh - var(--panel-headroom, 42px));
  max-height: calc(100dvh - 12px); grid-template-rows: auto minmax(0, 1fr); border: 1px solid var(--hd-border); border-radius: 14px;
  box-shadow: none; overflow: visible; min-width: 0; align-self: start; container: bench-assistant / inline-size; animation: none;
}
.bb-cli-drawer.bb-assistant-panel[hidden] { display: none; }
.bb-cli-drawer.bb-assistant-panel[data-narrow="true"] {
  position: fixed; inset: auto auto 0 var(--panel-mobile-left); width: var(--panel-mobile-width); height: min(80dvh, 760px); max-height: 100dvh; border-radius: 16px 16px 0 0;
  z-index: 50; box-shadow: 0 -3px 14px #14171316; padding-bottom: env(safe-area-inset-bottom);
}
.bb-cli-drawer.bb-assistant-panel[data-narrow="true"] .bb-panel-handle { display: none; }
.bb-shell:has(.bb-assistant-panel[data-narrow="true"]) { grid-template-columns: minmax(0, 1fr); gap: 0; }
.bb-panel-handle { position: absolute; inset: 8px auto 8px -7px; width: 13px; z-index: 2; cursor: col-resize; touch-action: none; }
.bb-panel-handle::after { content: ''; position: absolute; top: calc(50% - 19px); left: 5px; width: 3px; height: 38px; border-radius: 3px; background: var(--hd-border); }
.bb-panel-handle:is(:hover,:focus-visible)::after { background: var(--hd-accent); }
.bb-assistant-panel > .bb-drawer-heading { border-bottom: 1px solid var(--hd-border); padding: 13px var(--hd-gutter); overflow: hidden; }
.bb-panel-provider { display: inline-flex; align-items: center; position: relative; max-width: 100%; }
.bb-cli-drawer .bb-panel-provider select { appearance: none; margin: 0; padding: 2px 22px 2px 0; width: auto; min-height: 31px; border: 0; background: none; font: 500 21px/1.1 Georgia, serif; cursor: pointer; }
.bb-panel-provider select { max-width:100%; text-overflow:ellipsis; }
.bb-assistant-panel .bb-drawer-caption span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.bb-panel-provider svg { position: absolute; right: 3px; pointer-events: none; color: var(--hd-muted); }
.bb-hw-body { min-height: 0; min-width: 0; overflow: hidden; display: grid; grid-template-rows: auto minmax(0,1fr) auto auto; }
.bb-assistant-panel > [hidden] { display: none; }
.bb-cli-drawer .bb-hw-icon[aria-pressed="true"] { color: var(--hd-text); background: var(--hd-sage); }
.bb-hw-body.bb-notebook-workbench { grid-template-rows: minmax(0,1fr) auto auto; }
.bb-notebook-exchange { display: grid; gap: 8px; }
.bb-hw-body[data-mode="terminal"] { grid-template-rows: auto minmax(0,1fr) auto; }
.bb-hw-workspace { display: flex; align-items: center; gap: 5px; padding: 7px var(--hd-gutter) 0; font-size: 11px; color: var(--hd-muted); overflow-wrap: anywhere; }
.bb-hw-body .bb-drawer-session { min-width: 0; }
.bb-hw-body .bb-msg { overflow-wrap: anywhere; }
.bb-cli-drawer .bb-notebook-answer { min-width: 0; margin: 0; max-height: none; overflow: visible; padding: 0; border: 0; background: transparent; color: var(--hd-text); font-size: 13.5px; }
.bb-notebook-answer .bb-table-wrap { max-width: 100%; overflow-x: auto; }
.bb-notebook-answer .bb-table td { color: var(--hd-text); }
.bb-notebook-workbench .bb-hw-services { flex-wrap: wrap; column-gap: 10px; row-gap: 4px; }
.bb-notebook-workbench .bb-hw-services a { white-space: nowrap; }
.bb-notebook-sources { display: grid; gap: 6px; margin-top: 12px; color: var(--hd-muted); font-size: 12px; }
.bb-notebook-sources small { display: block; margin-block: 4px; overflow-wrap: anywhere; }
.bb-notebook-sources ul { padding-left: 1.2em; margin: 0; }
.bb-conductor { display: flex; flex-direction: column; min-height: 0; min-width: 0; overflow: hidden; border-radius: 0 0 14px 14px; }
.bb-conductor .bb-conductor-start { overflow: auto; padding: 24px var(--hd-gutter); }
@container bench-assistant (max-width: 370px) {
  .bb-assistant-panel .bb-hw-mark { display:none; }
  .bb-assistant-panel .bb-drawer-heading { gap:6px; padding-inline:12px; }
  .bb-assistant-panel .bb-panel-provider select { font-size:18px; }
  .bb-assistant-panel .bb-drawer-modes { padding-inline:5px; }
  .bb-assistant-panel .bb-hw-tab { flex-direction:column; gap:3px; font-size:11.5px; line-height:1.2; min-height:46px; }
}
.bb-conductor .bb-conductor-feedback { flex-wrap: wrap; }
.bb-conductor a.bb-hw-shortcut { text-decoration: none; }
.bb-conductor .bb-hw-notice { margin: 8px var(--hd-gutter); flex-shrink: 0; }
`
