// src/App.tsx
import { useMemo, useState } from "react";

// src/generated.ts
var AGENTS = ["agents/software-engineering-lead-swe.json", "agents/code-reviewer-swe.json", "agents/debugging-engineer-swe.json", "agents/documentation-engineer-swe.json", "agents/implementation-engineer-swe.json", "agents/refactoring-engineer-swe.json", "agents/repo-maintainer-swe.json", "agents/security-reviewer-swe.json", "agents/software-architect-swe.json", "agents/test-engineer-swe.json", "agents/ui-engineer-swe.json", "aws/agents/aws-reader-swe.json", "aws/agents/aws-operator-swe.json", "apple/agents/architect-ap.json", "apple/agents/platform-engineer-ap.json", "apple/agents/backend-engineer-ap.json", "apple/agents/designer-ap.json", "apple/agents/builder-ap.json", "apple/agents/reviewer-ap.json", "apple/agents/product-release-ap.json"];
var SKILLS = ["skills/software-engineering-control", "skills/accessibility-review", "skills/agent-tool-security", "skills/ai-evaluation", "skills/code-review", "skills/codebase-design", "skills/coding-lessons", "skills/database", "skills/diagnosing-bugs", "skills/diagram-design", "skills/documentation", "skills/estimate", "skills/grilling", "skills/handoff", "skills/handover", "skills/implement", "skills/integrations", "skills/licence-check", "skills/project-scaffolding", "skills/release-coordination", "skills/reliability", "skills/repo-audit", "skills/repo-hygiene", "skills/resolving-merge-conflicts", "skills/security-review", "skills/spec-exchange", "skills/tdd", "skills/ui-designer", "skills/vulnerability-handling", "skills/wait-what", "skills/wizard", "skills/writing-for-agents", "setup/session-folders", "aws/skills/aws-cli", "apple/skills/apple-engineering", "apple/library/skills/apple-accessibility-localization", "apple/library/skills/apple-agent-orchestration", "apple/library/skills/apple-appstore-marketing", "apple/library/skills/apple-appstore-release", "apple/library/skills/apple-auth-and-sync", "apple/library/skills/apple-backend-api", "apple/library/skills/apple-backup-restore", "apple/library/skills/apple-dependency-supply-chain", "apple/library/skills/apple-design-system", "apple/library/skills/apple-engineering-loop", "apple/library/skills/apple-evidence-traceability", "apple/library/skills/apple-liquid-glass", "apple/library/skills/apple-macos-distribution", "apple/library/skills/apple-market-validation", "apple/library/skills/apple-media-capture", "apple/library/skills/apple-optional-ai", "apple/library/skills/apple-pdf-reporting", "apple/library/skills/apple-performance-energy", "apple/library/skills/apple-persistence-migrations", "apple/library/skills/apple-privacy-compliance", "apple/library/skills/apple-product-specification", "apple/library/skills/apple-project-configuration", "apple/library/skills/apple-qa-testing", "apple/library/skills/apple-release-account-setup", "apple/library/skills/apple-repo-bootstrap", "apple/library/skills/apple-security-review", "apple/library/skills/apple-signing-ci", "apple/library/skills/apple-source-maintenance", "apple/library/skills/apple-storekit-commerce", "apple/library/skills/apple-support-operations", "apple/library/skills/apple-swift-architecture", "apple/library/skills/apple-swiftui-frontend", "apple/library/skills/apple-visual-quality", "apple/library/skills/apple-xcodebuildmcp"];

// src/App.tsx
import { jsx, jsxs } from "react/jsx-runtime";
var basename = (p) => p.split("/").pop()?.replace(/\.json$/, "") ?? p;
function SoftwareEngineeringControl() {
  const [query, setQuery] = useState("");
  const agents = useMemo(() => AGENTS.filter((a) => a.toLowerCase().includes(query.toLowerCase())), [query]);
  const roleCount = AGENTS.filter((a) => /-swe\.json$/.test(a)).length;
  return /* @__PURE__ */ jsxs("div", { style: { padding: 24, fontFamily: "Arial, Helvetica, sans-serif", color: "#242824", background: "#f7f6f2", minHeight: "100%" }, children: [
    /* @__PURE__ */ jsxs("header", { style: { marginBottom: 20 }, children: [
      /* @__PURE__ */ jsx("h1", { style: { margin: 0, fontFamily: "Georgia, serif", fontSize: 28 }, children: "Software Engineering Control" }),
      /* @__PURE__ */ jsxs("p", { style: { margin: "6px 0 0", color: "#656b63", fontSize: 14 }, children: [
        roleCount,
        " engineering roles \xB7 ",
        AGENTS.length,
        " agents \xB7 ",
        SKILLS.length,
        " skills. This pack ships no dashboard of its own, so this page lists what it registers with Kiro Crew."
      ] })
    ] }),
    /* @__PURE__ */ jsx(
      "input",
      {
        value: query,
        onChange: (e) => setQuery(e.target.value),
        placeholder: "Filter agents\u2026",
        "aria-label": "Filter agents",
        style: { width: "100%", maxWidth: 420, padding: "10px 14px", borderRadius: 99, border: "1px solid #dadcd3", background: "#fff", fontSize: 14 }
      }
    ),
    /* @__PURE__ */ jsx("section", { style: { display: "grid", gap: 12, gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))", marginTop: 20 }, children: agents.map((agent) => /* @__PURE__ */ jsxs("article", { style: { background: "#fff", border: "1px solid #dadcd3", borderRadius: 12, padding: 14 }, children: [
      /* @__PURE__ */ jsx("div", { style: { fontFamily: "monospace", fontSize: 12, color: "#506344" }, children: basename(agent) }),
      /* @__PURE__ */ jsx("div", { style: { marginTop: 6, fontSize: 13, color: "#656b63", wordBreak: "break-all" }, children: agent })
    ] }, agent)) }),
    agents.length === 0 && /* @__PURE__ */ jsxs("p", { style: { marginTop: 20, color: "#656b63" }, children: [
      "No agents match \u201C",
      query,
      "\u201D."
    ] })
  ] });
}
export {
  SoftwareEngineeringControl as default
};
