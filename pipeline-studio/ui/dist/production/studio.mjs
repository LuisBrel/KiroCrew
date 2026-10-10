import * as React from "react";
import VideoPipelineControlPage from "./page.mjs";
import HistoryWorkflowPage from "./history.mjs";
import StoryboardPage from "./storyboard.mjs";
import ComparePage from "./compare.mjs";
import GatesReviewPage from "./gates_review.mjs";
import PublishPage from "./publish.mjs";
import AnalyticsPage from "./analytics.mjs";
import { tabListKeyDown, tabProps } from "./tabs.mjs";

const h = React.createElement;
const NAV_CSS = `
.vps-shell{min-height:100vh;background:var(--ps-bg);color:var(--ps-text);font:13px/1.48 Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
.vps-nav{position:sticky;top:0;z-index:20;display:flex;align-items:center;justify-content:space-between;gap:18px;padding:12px 20px;border-bottom:1px solid color-mix(in srgb,var(--ps-muted) 18%,transparent);background:color-mix(in srgb,var(--ps-bg) 94%,transparent);backdrop-filter:blur(16px)}
.vps-brand{display:flex;align-items:center;gap:11px;min-width:190px}.vps-name{font-size:14px;font-weight:760;letter-spacing:-.02em}.vps-hint{color:var(--ps-muted);font-size:10px}.vps-tabs{display:flex;gap:5px;padding:4px;border:1px solid var(--ps-border);border-radius:12px;background:var(--ps-card)}.vps-tab{min-height:34px;padding:7px 12px;border:1px solid transparent;border-radius:9px;background:transparent;color:var(--ps-muted);font-family:inherit;font-size:11px;font-weight:650;line-height:1.2;cursor:pointer}.vps-tab:hover{background:var(--ps-soft);color:var(--ps-text)}.vps-tab[aria-selected="true"]{border-color:color-mix(in srgb,var(--ps-accent) 25%,transparent);background:color-mix(in srgb,var(--ps-accent) 13%,transparent);color:var(--ps-accent)}.vps-tab:focus-visible{outline:2px solid var(--ps-accent);outline-offset:2px}
@media(max-width:620px){.vps-nav{align-items:flex-start;flex-direction:column;padding:11px 13px}.vps-tabs{width:100%}.vps-tab{flex:1;padding-inline:6px}}
`;
const TABS = [["workflows", "Creative workflows"], ["history", "History & biography"], ["storyboard", "Storyboard"], ["compare", "Compare"],
  ["review", "Gates & review"], ["publish", "Publish"],
  ["analytics", "Analytics"]];  // R31 L11: exports Luis provides (G29)
const TAB_IDS = TABS.map(([id]) => id);

export default function VideoStudioPage() {
  const [tab, setTab] = React.useState("workflows");
  const [prefill, setPrefill] = React.useState(null);
  const opened = React.useRef(0);
  // "Compare models" on a storyboard item opens Compare prefilled; each open remounts the form with that item.
  const openCompare = (value) => { opened.current += 1; setPrefill({ ...value, opened: opened.current }); setTab("compare"); };
  return h("div", { className: "vps-shell" },
    h("style", null, NAV_CSS),
    h("nav", { className: "vps-nav", "aria-label": "Production workspaces" },
      h("div", { className: "vps-brand" },
        h("div", null, h("div", { className: "vps-name" }, "Production studio"),
          h("div", { className: "vps-hint" }, "One workspace · model-first creation and researched stories"))),
      h("div", { className: "vps-tabs", role: "tablist", "aria-label": "Production workspace", onKeyDown: tabListKeyDown(TAB_IDS, tab, setTab) },
        ...TABS.map(([id, label]) =>
          h("button", { key: id, type: "button", ...tabProps(id, tab), className: "vps-tab", onClick: () => setTab(id) }, label)))),
    tab === "compare" ? h(ComparePage, { key: "compare-" + (prefill ? prefill.opened : 0), prefill })
      : tab === "storyboard" ? h(StoryboardPage, { onCompare: openCompare })
        : tab === "review" ? h(GatesReviewPage)
        : tab === "publish" ? h(PublishPage)
        : tab === "analytics" ? h(AnalyticsPage, null)
          : h(tab === "history" ? HistoryWorkflowPage : VideoPipelineControlPage)
  );
}
