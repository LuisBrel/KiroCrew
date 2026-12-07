export const RESEARCH_STYLES = `
.bb-research :where(h2,h3,p,ul,dl,dd) { margin: 0; }
.bb-research h2 { font-size: 21px; font-weight: 650; }
.bb-research h3 { font-size: 17px; }
.bb-research-intro, .bb-research-controls { display: flex; align-items: center; flex-wrap: wrap; justify-content: space-between; gap: 10px; }
.bb-research-intro, .bb-research-detail, .bb-research-sync { padding: 16px; border: 1px solid var(--bb-border); border-radius: 12px; background: var(--bb-card); min-width: 0; }
.bb-research-intro .bb-muted, .bb-research-sync .bb-muted { margin-top: 4px; }
.bb-research-layout { display: grid; grid-template-columns: minmax(185px, .64fr) minmax(0, 1.6fr); align-items: start; gap: 12px; }
.bb-research-list { display: grid; gap: 4px; padding: 6px; list-style: none; border: 1px solid var(--bb-border); border-radius: 12px; background: var(--bb-card); min-width: 0; }
.bb-research-item { width: 100%; min-height: 50px; padding: 8px 10px; border: 1px solid transparent; border-radius: 7px; text-align: start; color: var(--bb-text); background: transparent; display: grid; gap: 2px; font: inherit; cursor: pointer; }
.bb-research-item:hover { background: var(--bb-surface); }
.bb-research-item[aria-pressed=true] { background: var(--bb-sage); border-color: var(--bb-border); }
.bb-research-item .bb-muted { font-size: 12px; }
.bb-research-detail, .bb-research-sync, .bb-research-document { display: grid; gap: 12px; min-width: 0; }
.bb-research-findings { display: grid; gap: 8px; }
.bb-research-findings > div { display: grid; gap: 3px; padding-block: 7px; border-block-start: 1px solid var(--bb-border); }
.bb-research :where(dt,summary) { font-weight: 600; }
.bb-research-findings dd { line-height: 1.5; }
.bb-research-evidence { border: 1px solid var(--bb-border); border-radius: 8px; padding-inline: 10px; }
.bb-research-evidence summary { min-height: 44px; padding-block: 11px; cursor: pointer; }
.bb-research-evidence-list { display: grid; gap: 8px; padding: 0 0 8px; list-style: none; }
.bb-research-evidence-list li { display: grid; min-width: 0; overflow-wrap: anywhere; }
.bb-research-receipt { padding: 0 0 8px; }
.bb-research-receipt-id { display: block; overflow-wrap: anywhere; }
.bb-research-document { background: var(--bb-surface); border-radius: 8px; padding: 9px; }
.bb-research-button { padding: 7px 10px; border: 1px solid var(--bb-border); border-radius: 7px; min-height: 36px; display: inline-flex; align-items: center; text-decoration: none; font: inherit; color: var(--bb-text); background: var(--bb-card); cursor: pointer; }
.bb-research-button:hover { background: var(--bb-surface); }
.bb-research-button:disabled { cursor: default; opacity: .6; }
.bb-research-evidence-link { width: fit-content; appearance: none; border: 0; padding: 0; font: inherit; text-align: start; background: none; }
.bb-research :where(button, summary, a):focus-visible { outline: 2px solid var(--bb-accent); outline-offset: 2px; }
.bb-research-phases { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: 8px; }
.bb-research-phases > div { border-radius: 8px; padding: 8px; background: var(--bb-surface); display: grid; gap: 2px; align-content: start; }
.bb-desk-fields { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,210px),1fr)); gap: 12px; align-items: end; }
.bb-desk-field { display: grid; gap: 5px; font-size: 13px; font-weight: 600; min-width: 0; }
.bb-desk-field :is(input,select) { width: 100%; min-width: 0; min-height: 36px; border: 1px solid var(--bb-border); background: var(--bb-card); color: var(--bb-text); border-radius: 6px; padding: 5px 8px; font: inherit; }
.bb-desk-list { max-height: 34rem; overflow: auto; }
.bb-desk-table { overflow-x: auto; }
.bb-desk-table table { width: 100%; border-collapse: collapse; }
.bb-desk-table :is(td,th) { text-align: start; padding: 6px; border-bottom: 1px solid var(--bb-border); }
.bb-research :where(code,small,dd) { overflow-wrap: anywhere; }
@media (max-width: 660px) {
  .bb-research-layout, .bb-research-phases { grid-template-columns: minmax(0,1fr); }
  .bb-research-list { max-height: 220px; overflow: auto; }
  .bb-research-button { min-height: 44px; }
}

.bb-architecture-layers button { background:var(--bb-card); color:inherit; border:1px solid var(--bb-border); border-radius:8px; padding:6px 10px; cursor:pointer; }
.bb-architecture-layers button[aria-pressed=true] { border-color:currentColor; font-weight:650; }
.bb-architecture-layers { display:flex; flex-wrap:wrap; gap:4px; margin:10px 0; }
.bb-architecture-layers button { min-width:30px; }
.bb-research code { overflow-wrap:anywhere; }
`
