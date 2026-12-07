export const CAMPAIGN_CSS = `
.bb-campaign { min-width: 0; display: grid; gap: 10px; }
.bb-campaign-heading { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
.bb-campaign-picker { min-width: 0; flex: 1 1 400px; border: 1px solid var(--bb-border); background: var(--bb-card); border-radius: 12px; }
.bb-campaign-picker > summary { min-height: 52px; display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 8px 14px; cursor: pointer; list-style: none; }
.bb-campaign-picker > summary::-webkit-details-marker { display: none; }
.bb-campaign-picker > summary:focus-visible, .bb-campaign-option:focus-visible, .bb-campaign-check:focus-within { outline: 2px solid var(--bb-accent); outline-offset: 1px; }
.bb-campaign-picker > summary > span { min-width: 0; }
.bb-campaign-label { display: block; color: var(--bb-muted); font-size: 11px; }
.bb-campaign-title { gap:12px; }
.bb-campaign-title > svg { color:var(--bb-accent); flex-shrink:0; }
.bb-campaign-picker strong, .bb-campaign-compare-card h3 { overflow-wrap: anywhere; }
.bb-campaign-trigger { font-size: 12px; font-weight: 600; color: var(--bb-accent); text-align: end; }
.bb-campaign-menu { padding: 10px 14px 14px; display: grid; gap: 10px; border-top: 1px solid var(--bb-border); }
.bb-campaign-group-title { margin:6px 0; font-size:12px; color:var(--bb-muted); }
.bb-campaign-menu .bb-input { max-width: 100%; }
.bb-campaign-choices { display: grid; gap: 4px; list-style: none; margin: 0; padding: 0; }
.bb-campaign-choices li { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 8px; }
.bb-campaign-option { width: 100%; min-height: 44px; display: grid; justify-items: start; gap: 2px; padding: 7px 9px; border: none; border-radius: 8px; background: transparent; color: var(--bb-text); font: inherit; text-align: start; cursor: pointer; }
.bb-campaign-option:hover, .bb-campaign-option[aria-current] { background: var(--bb-sage); }
.bb-campaign-option[disabled] { cursor: default; }
.bb-campaign-option span, .bb-campaign-check { font-size: 12px; }
.bb-campaign-check { display: flex; align-items: center; gap: 5px; min-height: 44px; padding: 0 5px; color: var(--bb-muted); }
.bb-campaign-check input { accent-color: var(--bb-accent); }
.bb-campaign-comparison { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr)); align-items: start; gap: 9px; }
.bb-campaign-compare-card { padding: 14px; border: 1px solid var(--bb-border); border-radius: 11px; background: var(--bb-card); }
.bb-campaign-compare-card h3 { margin: 0 0 8px; font-size: 15px; }
.bb-campaign-compare-card p { margin: 8px 0 0; overflow-wrap: anywhere; }
.bb-campaign-compare-card details { margin-top: 8px; }
.bb-campaign-compare-card summary { cursor: pointer; }
.bb-campaign-compare-card dl { display: grid; gap: 4px; }
.bb-campaign-compare-card dl > div { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 7px; }
.bb-campaign-compare-card dd { margin: 0; font-variant-numeric: tabular-nums; }
.bb-library-item { display: grid; grid-template-columns: minmax(0, 1fr); gap: 6px; }
.bb-library-item .bb-row { flex-wrap: wrap; }
.bb-library-item strong { overflow-wrap: anywhere; }
.bb-campaign-receipt-list { display: none; }
@media (max-width: 620px) {
  .bb-campaign-heading { display:flex; }
  .bb-campaign-picker { flex-basis:100%; }
  .bb-campaign-heading > button { justify-self: start; }
  .bb-campaign-receipt-table { display: none; }
  .bb-campaign-receipt-list { display: grid; gap: 9px; margin: 10px 0 0; padding: 0; list-style: none; }
  .bb-campaign-receipt-list > li { min-width: 0; padding: 10px; border: 1px solid var(--bb-border); border-radius: 9px; }
  .bb-campaign-receipt-list strong, .bb-campaign-receipt-list p { overflow-wrap: anywhere; }
}
`
