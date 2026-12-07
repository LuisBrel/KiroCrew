// src/App.tsx
import { useCallback as useCallback4, useEffect as useEffect4, useRef as useRef3, useState as useState4 } from "react";
import { useAppApi as useAppApi4 } from "@kirocrew/app-sdk";
import { Badge as Badge4, PageHeader } from "@kirocrew/app-sdk/ui";

// src/ControlOverview.tsx
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useAppApi, useAppInfo, useChatLauncher } from "@kirocrew/app-sdk";
import { Badge, Btn, Card, CardTitle, EmptyState, SegmentedControl, StatCard } from "@kirocrew/app-sdk/ui";

// ../company/suite-display-index.v2.json
var suite_display_index_v2_default = {
  schema: "venture.current-roster.v2",
  status: "source-declared-not-runtime",
  agents: [
    {
      agentId: "venture-control-conductor",
      agentPath: "agents/venture-control-conductor.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "chief-of-staff",
      requestedCapabilityIds: [],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-control",
        "venture-workspace",
        "weekly-rituals",
        "goal-decomposition",
        "situation-advice",
        "rules-library",
        "client-folders"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "execute_bash",
        "@kirocrew-dashboard/session_create",
        "@kirocrew-dashboard/session_send",
        "@kirocrew-dashboard/chat_tag_assign",
        "@kirocrew-dashboard/chat_tag_create"
      ],
      sourceSha256: "7a23f8a396d8f3fa3e228f00660a839577b4752ec30ecc5979d08d88800a1fab"
    },
    {
      agentId: "chief-of-staff",
      agentPath: "agents/chief-of-staff.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "chief-of-staff",
      requestedCapabilityIds: [
        "artifact-authoring",
        "board-preparation",
        "decision-analysis",
        "knowledge-retrieval",
        "portfolio-analysis",
        "project-tracking",
        "search"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "goal-decomposition",
        "weekly-rituals",
        "situation-advice",
        "rules-library",
        "client-folders"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking"
      ],
      sourceSha256: "3cc192b5dff238c99db3ca54a571273902db9d685a8e7a5f029b52a5aa0790b8"
    },
    {
      agentId: "content-production-lead",
      agentPath: "agents/content-production-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "content-production",
      requestedCapabilityIds: [
        "artifact-authoring",
        "board-preparation",
        "browsing",
        "content-drafting",
        "distribution-planning",
        "knowledge-retrieval",
        "ocr",
        "project-tracking",
        "research-synthesis",
        "search"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "content-production",
        "weekly-rituals",
        "outreach-planning"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      sourceSha256: "746a08f01ad4b723fe0d0bf1210e89d218986e673a06391b76fc2086cf249403"
    },
    {
      agentId: "final-verification-agent",
      agentPath: "agents/final-verification-agent.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "quality-risk",
      requestedCapabilityIds: [
        "decision-analysis",
        "knowledge-retrieval"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "rules-library",
        "situation-advice",
        "swe-handoff",
        "venture-security-review",
        "proposal-writing",
        "contracts-and-ndas"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      sourceSha256: "5ace9f1bc46c31a37301c37ee4479fe17f71cdf8ca03f6a67efe94b9a4ce1cee"
    },
    {
      agentId: "growth-marketing-lead",
      agentPath: "agents/growth-marketing-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "growth-marketing",
      requestedCapabilityIds: [
        "browsing",
        "content-drafting",
        "distribution-planning",
        "external-communication",
        "external-publish",
        "knowledge-retrieval",
        "metrics-analysis",
        "project-tracking",
        "research-synthesis",
        "search"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "content-production",
        "outreach-planning"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking"
      ],
      sourceSha256: "06015a86cd1ff599fd470937ae8021f01eea9ff4ea9a4d21a75bac29353f6a4d"
    },
    {
      agentId: "incident-commander",
      agentPath: "agents/incident-commander.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "quality-risk",
      requestedCapabilityIds: [
        "knowledge-retrieval",
        "project-tracking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "situation-advice",
        "swe-handoff",
        "venture-security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      sourceSha256: "f263e6db11a0ec272d0a263ff5f3bfafed395f669e7dbc2092e3d7ac65977522"
    },
    {
      agentId: "knowledge-curator",
      agentPath: "agents/knowledge-curator.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "library",
      requestedCapabilityIds: [
        "artifact-authoring",
        "knowledge-retrieval",
        "opportunity-scoring",
        "project-tracking",
        "research-synthesis"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "rules-library",
        "country-rules",
        "opportunity-research",
        "opportunity-scoring"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      sourceSha256: "63cc45c819d724fd79c849953aaa6da55359585c7236fe88c8419314a9723a8b"
    },
    {
      agentId: "security-privacy-reviewer",
      agentPath: "agents/security-privacy-reviewer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "quality-risk",
      requestedCapabilityIds: [
        "knowledge-retrieval",
        "security-review"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "rules-library",
        "client-folders",
        "swe-handoff",
        "venture-security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      sourceSha256: "0414cfb58aa0bdf2df81e66149993d6f00e34cd3b06406057e06700c694e8eb6"
    },
    {
      agentId: "ux-researcher",
      agentPath: "agents/ux-researcher.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "product-design",
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "browsing",
        "knowledge-retrieval",
        "research-synthesis",
        "search",
        "secure-mcp-gateway"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "swe-handoff",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "web_fetch",
        "web_search"
      ],
      sourceSha256: "727cb9e74cdf2d3c7179a380b0a2c9e2f06e9166d47979867474e867e6774db0"
    },
    {
      agentId: "policy-compliance-reviewer",
      agentPath: "agents/policy-compliance-reviewer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "chief-of-staff",
      requestedCapabilityIds: [
        "decision-analysis",
        "knowledge-retrieval",
        "security-review"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "venture-security-review",
        "rules-library",
        "country-rules",
        "situation-advice",
        "client-checks",
        "outreach-planning"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      sourceSha256: "4b82ec637a9a733b8ab98ed4fed8ad3763be5abbf42ac95fc6f9733fcbc66037"
    },
    {
      agentId: "client-delivery-lead",
      agentPath: "agents/client-delivery-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "business-clients",
      requestedCapabilityIds: [
        "artifact-authoring",
        "content-drafting",
        "external-communication",
        "knowledge-retrieval",
        "project-tracking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "client-folders",
        "contracts-and-ndas",
        "client-communication",
        "invoicing-and-collections"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      sourceSha256: "b6ec7b4a22bbdec85d204d8d48ebd6e3e603ad29df376f24ae33a38c12ca3d14"
    },
    {
      agentId: "research-opportunity-lead",
      agentPath: "modules/research/agents/research-opportunity-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "research-opportunity",
      requestedCapabilityIds: [
        "artifact-authoring",
        "browsing",
        "knowledge-retrieval",
        "ocr",
        "opportunity-scoring",
        "project-tracking",
        "research-synthesis",
        "search"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-research",
        "opportunity-research",
        "opportunity-scoring",
        "rules-library"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "web_fetch",
        "web_search"
      ],
      sourceSha256: "bf01d93cce88796d44095a444752e2e0668d891cdc5aa07b34252a5c55b0604c"
    },
    {
      agentId: "finance-lead",
      agentPath: "modules/finance/agents/finance-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "finance",
      requestedCapabilityIds: [
        "artifact-authoring",
        "financial-commitment",
        "financial-modeling",
        "knowledge-retrieval",
        "metrics-analysis",
        "portfolio-analysis",
        "project-tracking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "financial-analysis",
        "venture-finance",
        "rules-library",
        "country-rules",
        "situation-advice",
        "offer-design",
        "invoicing-and-collections"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking"
      ],
      sourceSha256: "86e0c00adcce2460771c495d3e143d2f49d9ed4e5d05dc9294258aca92e7e02e"
    },
    {
      agentId: "sales-lead",
      agentPath: "agents/sales-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "sales",
      requestedCapabilityIds: [
        "artifact-authoring",
        "content-drafting",
        "distribution-planning",
        "external-communication",
        "financial-modeling",
        "knowledge-retrieval",
        "metrics-analysis",
        "project-tracking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "outreach-planning",
        "financial-analysis",
        "client-folders",
        "offer-design",
        "proposal-writing",
        "contracts-and-ndas",
        "client-checks",
        "client-communication",
        "lead-finding"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      sourceSha256: "c1964afabe99966179d4c84d565a2dc726803f88882b9db04042593d1c4b946a"
    },
    {
      agentId: "customer-success-lead",
      agentPath: "agents/customer-success-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "customer-success",
      requestedCapabilityIds: [
        "artifact-authoring",
        "content-drafting",
        "external-communication",
        "knowledge-retrieval",
        "project-tracking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "content-production",
        "client-folders",
        "client-communication",
        "invoicing-and-collections"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      sourceSha256: "11ef09b49118ea73032e28cf4e26fff79073aafeb6954c22a544c6240b40bd8d"
    },
    {
      agentId: "legal-contracts-reviewer",
      agentPath: "agents/legal-contracts-reviewer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "legal-contracts",
      requestedCapabilityIds: [
        "artifact-authoring",
        "decision-analysis",
        "knowledge-retrieval",
        "security-review"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "venture-security-review",
        "rules-library",
        "country-rules",
        "situation-advice",
        "contracts-and-ndas"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      sourceSha256: "d593a845d9c03a30fd462b081bb45d9e87babc349509bf3ad53adac97687579d"
    },
    {
      agentId: "bookkeeping-lead",
      agentPath: "agents/bookkeeping-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "finance",
      requestedCapabilityIds: [
        "artifact-authoring",
        "external-communication",
        "financial-modeling",
        "knowledge-retrieval",
        "project-tracking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "venture-finance",
        "rules-library",
        "country-rules",
        "client-folders",
        "invoicing-and-collections"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      sourceSha256: "bf5b5eff8df68de84e755457ee9998037ad1ccc79480157762064ff98d8b0e46"
    },
    {
      agentId: "operations-admin-lead",
      agentPath: "agents/operations-admin-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "operations-admin",
      requestedCapabilityIds: [
        "artifact-authoring",
        "decision-analysis",
        "knowledge-retrieval",
        "project-tracking",
        "security-review"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "company-setup",
        "rules-library",
        "country-rules",
        "invoicing-and-collections"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      sourceSha256: "2dd96248d6a53f3e4ab3122ea095ffaad1f601e7318f11e3c216291c1b92ec14"
    },
    {
      agentId: "people-contractors-lead",
      agentPath: "agents/people-contractors-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "people-contractors",
      requestedCapabilityIds: [
        "artifact-authoring",
        "content-drafting",
        "decision-analysis",
        "knowledge-retrieval",
        "project-tracking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "contractor-management",
        "contracts-and-ndas"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      sourceSha256: "ec9523678af06c19641f3b93c1385774e30a5478b4ceb7daf045dbea278aa00d"
    },
    {
      agentId: "data-metrics-lead",
      agentPath: "agents/data-metrics-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "data-metrics",
      requestedCapabilityIds: [
        "artifact-authoring",
        "decision-analysis",
        "knowledge-retrieval",
        "metrics-analysis",
        "project-tracking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "company-metrics"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      sourceSha256: "0ccdff986f879071bdc5e380960f8df29259e17695ccc391b76661b1acd9d9d0"
    },
    {
      agentId: "product-lead",
      agentPath: "agents/product-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "product-design",
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "decision-analysis",
        "knowledge-retrieval",
        "project-tracking",
        "secure-mcp-gateway"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "swe-handoff",
        "venture-security-review",
        "client-folders",
        "proposal-writing",
        "apple-platform-skill-pack"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      sourceSha256: "ae8339232c6c34d9a26559d8fe2044032270345b4bcee9fc443e479502600ccd"
    },
    {
      agentId: "product-designer",
      agentPath: "agents/product-designer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "product-design",
      requestedCapabilityIds: [
        "artifact-authoring",
        "content-drafting",
        "decision-analysis",
        "knowledge-retrieval",
        "security-review"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "swe-handoff",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      sourceSha256: "66f35f01100fc5f54486096ae81c50dfc8992742bf624a0bc352ee5f2fef66f8"
    },
    {
      agentId: "lead-researcher",
      agentPath: "agents/lead-researcher.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "sales",
      requestedCapabilityIds: [
        "browsing",
        "knowledge-retrieval",
        "research-synthesis",
        "search"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      skillRefs: [
        "code-of-conduct",
        "venture-workspace",
        "outreach-planning",
        "venture-security-review",
        "offer-design",
        "client-checks",
        "lead-finding"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "web_fetch",
        "web_search"
      ],
      sourceSha256: "ce7a9762492c2a3bbb617b8d38d85703a9e732d003ee12700a1af975419859c9"
    }
  ],
  workflows: [
    {
      app: "venture-control",
      id: "daily-operations",
      scheduleState: "not-created",
      sopPath: "sops/workflows/daily-operations.md",
      sourceTrigger: "schedule:daily",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "linkedin-publishing",
      scheduleState: "not-created",
      sopPath: "sops/workflows/linkedin-publishing.md",
      sourceTrigger: "task:approved_post_brief",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "ritual:incident-escalation",
      scheduleState: "not-created",
      sopPath: "sops/rituals/incident-escalation.md",
      sourceTrigger: "manual-founder-or-approved-task",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "ritual:morning-brief",
      scheduleState: "not-created",
      sopPath: "sops/rituals/morning-brief.md",
      sourceTrigger: "manual-founder-or-approved-task",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "sales-pipeline",
      scheduleState: "not-created",
      sopPath: "sops/workflows/sales-pipeline.md",
      sourceTrigger: "task:approved_offer_work",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "weekly-board",
      scheduleState: "not-created",
      sopPath: "sops/workflows/weekly-board.md",
      sourceTrigger: "schedule:weekly",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "customer-support",
      scheduleState: "not-created",
      sopPath: "sops/workflows/customer-support.md",
      sourceTrigger: "task:support_request",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "contract-review",
      scheduleState: "not-created",
      sopPath: "sops/workflows/contract-review.md",
      sourceTrigger: "task:contract_review_request",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "data-subject-request",
      scheduleState: "not-created",
      sopPath: "sops/workflows/data-subject-request.md",
      sourceTrigger: "task:data_subject_request",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "vendor-review",
      scheduleState: "not-created",
      sopPath: "sops/workflows/vendor-review.md",
      sourceTrigger: "schedule:quarterly",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "opportunity-discovery",
      scheduleState: "not-created",
      sopPath: "modules/research/sops/workflows/opportunity-discovery.md",
      sourceTrigger: "schedule:weekly_or_founder_request",
      targetStatus: "staged",
      sourceApp: "venture-research"
    },
    {
      app: "venture-control",
      id: "research-brief",
      scheduleState: "not-created",
      sopPath: "modules/research/sops/workflows/research-brief.md",
      sourceTrigger: "task:research_request",
      targetStatus: "staged",
      sourceApp: "venture-research"
    },
    {
      app: "venture-control",
      id: "venture-experiment",
      scheduleState: "not-created",
      sopPath: "modules/research/sops/workflows/venture-experiment.md",
      sourceTrigger: "task:approved_experiment",
      targetStatus: "staged",
      sourceApp: "venture-research"
    },
    {
      app: "venture-control",
      id: "monthly-close",
      scheduleState: "not-created",
      sopPath: "sops/workflows/monthly-close.md",
      sourceTrigger: "schedule:monthly",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "client-delivery",
      scheduleState: "not-created",
      sopPath: "sops/workflows/client-delivery.md",
      sourceTrigger: "task:client_engagement",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "operations-review",
      scheduleState: "not-created",
      sopPath: "sops/workflows/operations-review.md",
      sourceTrigger: "schedule:monthly",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "contractor-engagement",
      scheduleState: "not-created",
      sopPath: "sops/workflows/contractor-engagement.md",
      sourceTrigger: "task:contractor_engagement",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "metrics-review",
      scheduleState: "not-created",
      sopPath: "sops/workflows/metrics-review.md",
      sourceTrigger: "schedule:monthly",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "situation-advice",
      scheduleState: "not-created",
      sopPath: "sops/workflows/situation-advice.md",
      sourceTrigger: "task:situation_advice",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "library-refresh",
      scheduleState: "not-created",
      sopPath: "sops/workflows/library-refresh.md",
      sourceTrigger: "schedule:monthly",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "company-setup",
      scheduleState: "not-created",
      sopPath: "sops/workflows/company-setup.md",
      sourceTrigger: "task:company_setup",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "offer-design",
      scheduleState: "not-created",
      sopPath: "sops/workflows/offer-design.md",
      sourceTrigger: "task:offer_design",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "discovery-call",
      scheduleState: "not-created",
      sopPath: "sops/workflows/discovery-call.md",
      sourceTrigger: "task:discovery_call",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "proposal",
      scheduleState: "not-created",
      sopPath: "sops/workflows/proposal.md",
      sourceTrigger: "task:proposal",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "nda",
      scheduleState: "not-created",
      sopPath: "sops/workflows/nda.md",
      sourceTrigger: "task:nda_request",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "client-onboarding",
      scheduleState: "not-created",
      sopPath: "sops/workflows/client-onboarding.md",
      sourceTrigger: "task:client_onboarding",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "change-request",
      scheduleState: "not-created",
      sopPath: "sops/workflows/change-request.md",
      sourceTrigger: "task:change_request",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "lead-finding",
      scheduleState: "not-created",
      sopPath: "sops/workflows/lead-finding.md",
      sourceTrigger: "task:lead_finding",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "outreach-campaign",
      scheduleState: "not-created",
      sopPath: "sops/workflows/outreach-campaign.md",
      sourceTrigger: "task:outreach_campaign",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "tax-calendar",
      scheduleState: "not-created",
      sopPath: "sops/workflows/tax-calendar.md",
      sourceTrigger: "schedule:monthly",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "acceptance-and-invoice",
      scheduleState: "not-created",
      sopPath: "sops/workflows/acceptance-and-invoice.md",
      sourceTrigger: "task:acceptance_and_invoice",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "collections",
      scheduleState: "not-created",
      sopPath: "sops/workflows/collections.md",
      sourceTrigger: "schedule:weekly",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "retainers-and-referrals",
      scheduleState: "not-created",
      sopPath: "sops/workflows/retainers-and-referrals.md",
      sourceTrigger: "schedule:monthly",
      targetStatus: "staged",
      sourceApp: "venture-control"
    },
    {
      app: "venture-control",
      id: "client-offboarding",
      scheduleState: "not-created",
      sopPath: "sops/workflows/client-offboarding.md",
      sourceTrigger: "task:client_offboarding",
      targetStatus: "staged",
      sourceApp: "venture-control"
    }
  ],
  runtimeStateSource: "KiroCrew native team readback"
};

// src/app-projection.mjs
var APP = "venture-control";
var SCHEMA = "kirocrew.app-agent-projection.v1";
var NAME = /^[a-z0-9][a-z0-9-]{0,127}$/;
function object(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value) ? value : null;
}
function normalizeAppProjection(payload, declaredDepartments) {
  const root = object(payload);
  if (!root || root.schema_version !== SCHEMA || root.app !== APP) throw new Error("Invalid app projection");
  if (root.status !== "materialized" && root.status !== "empty") throw new Error("Invalid projection status");
  if (root.origin !== "materialized-app-agent-configs" || typeof root.observed_at !== "string" || !Number.isFinite(Date.parse(root.observed_at))) throw new Error("Missing projection provenance");
  const team = object(root.team);
  if (!team || team.slot !== `app:${APP}` || typeof team.label !== "string" || !Array.isArray(team.agents)) throw new Error("Invalid app projection team");
  const seen = /* @__PURE__ */ new Set();
  const agents = team.agents.map((row) => {
    const agent = object(row);
    if (!agent || typeof agent.name !== "string" || !NAME.test(agent.name) || seen.has(agent.name)) throw new Error("Invalid projected agent");
    if (agent.id !== `app:${APP}:${agent.name}` || agent.admission !== "materialized" || agent.state !== "unknown" || agent.boundary !== "internal" || agent.effect !== "unknown") throw new Error("Invalid projected agent state");
    const department = declaredDepartments.get(agent.name);
    if (typeof department !== "string" || !department) throw new Error("Undeclared projected agent");
    seen.add(agent.name);
    return { id: agent.id, name: agent.name, department, admission: agent.admission, state: agent.state, boundary: agent.boundary, effect: agent.effect };
  });
  if (root.status === "empty" !== (agents.length === 0)) throw new Error("Contradictory projection status");
  return { status: root.status, origin: root.origin, observedAt: root.observed_at, agents };
}

// src/web-permission.mjs
var WEB_PERMISSION_PATH = "/api/apps/venture-control/permission-probe";
var SCHEMA2 = "venture.web-permission-probe.v1";
var KINDS = ["fetch", "search"];
var ANSWERS = /* @__PURE__ */ new Set(["yes", "no", "unknown"]);
var REASONS = {
  kind_auto_approved: "KiroCrew lists this kind as read-only, so it runs without asking",
  kind_asks: "not on KiroCrew\u2019s read-only list and no auto-approve rule is set, so KiroCrew asks",
  rules_present: "auto-approve rules are set, and Venture cannot tell if one covers this call",
  subagent_auto_approve_on: "subagent tools are set to auto-approve",
  rules_unavailable: "KiroCrew\u2019s live auto-approve rules could not be read",
  rules_malformed: "KiroCrew\u2019s auto-approve rules were not in a readable form",
  kinds_unavailable: "KiroCrew\u2019s read-only kind list was not found",
  kinds_malformed: "KiroCrew\u2019s read-only kind list was not in a readable form",
  kind_unproven: "KiroCrew does not document which kind a web search call carries, so whether it asks depends on that kind or, with none, on the call's title",
  observed_mixed: "observed calls both asked first and ran without asking",
  settings_observed_disagree: "KiroCrew's settings and the observed calls disagree"
};
var UNREAD = "Venture could not read an answer";
function unknownAnswer() {
  return { fetch: { asks: "unknown", reason: "" }, search: { asks: "unknown", reason: "" }, observedAt: null };
}
function normalizeWebPermission(payload) {
  const root = payload !== null && typeof payload === "object" && !Array.isArray(payload) ? payload : null;
  if (!root || root.schema !== SCHEMA2 || root.app !== "venture-control" || !Array.isArray(root.kinds)) return unknownAnswer();
  const result = unknownAnswer();
  for (const kind of KINDS) {
    const rows = root.kinds.filter((row) => row && typeof row === "object" && row.kind === kind);
    if (rows.length !== 1 || !ANSWERS.has(rows[0].asks)) return unknownAnswer();
    result[kind] = { asks: rows[0].asks, reason: typeof rows[0].reason === "string" ? rows[0].reason : "" };
  }
  result.observedAt = typeof root.observed_at === "string" ? root.observed_at : null;
  return result;
}
function webPermissionLine(state) {
  const shown = (kind) => state[kind].asks + (state[kind].source === "observed" ? " (observed)" : "");
  return `KiroCrew asks before each web call: fetch ${shown("fetch")} \xB7 search ${shown("search")}`;
}
function callCount(n) {
  const count = Number.isInteger(n) && n > 0 ? n : 0;
  return count + (count === 1 ? " call" : " calls");
}
function withObservedWebCalls(state, observed) {
  const result = { ...state };
  for (const kind of KINDS) {
    const base2 = state[kind];
    const seen = observed !== null && typeof observed === "object" ? observed[kind] : null;
    if (!seen || typeof seen !== "object" || !ANSWERS.has(seen.asks)) {
      result[kind] = { ...base2 };
    } else if (base2.asks === "unknown") {
      const reason = seen.asks === "yes" ? "observed_asked" : seen.asks === "no" ? "observed_auto" : "observed_mixed";
      result[kind] = { asks: seen.asks, reason, source: "observed", asked: seen.asked, auto: seen.auto };
    } else if (seen.asks === base2.asks) {
      result[kind] = { ...base2 };
    } else {
      result[kind] = { asks: "unknown", reason: "settings_observed_disagree", source: "observed" };
    }
  }
  return result;
}
function webPermissionTooltip(state) {
  const why = (kind) => {
    const { reason } = state[kind];
    if (reason === "observed_asked") return "observed " + callCount(state[kind].asked) + " that asked first";
    if (reason === "observed_auto") return "observed " + callCount(state[kind].auto) + " that ran without asking";
    return Object.prototype.hasOwnProperty.call(REASONS, reason) ? REASONS[reason] : UNREAD;
  };
  return `Read from KiroCrew\u2019s own permission settings each time this page loads (its read-only call kinds and its auto-approve rules); Venture never calls the permission gate. Fetch: ${why("fetch")}. Search: ${why("search")}. Answers marked (observed) come from the web calls listed under Web activity, not from settings. Not covered: a chat in trust or YOLO mode can still skip the prompt, and the kind KiroCrew gives a web search call is not proven.`;
}

// src/web-activity.mjs
var WEB_ACTIVITY_PATH = "/api/sel/events?limit=1000";
var WEB_ROLES = ["research-opportunity-lead", "ux-researcher", "lead-researcher"];
var WEB_ACTIVITY_SOURCE = "Source: KiroCrew's own security event log (GET /api/sel/events, owner only), newest 1000 events. KiroCrew records each read of it.";
var WEB_MASK_NOTICE = "Credential-looking values are masked before they are shown: any value whose name contains token, key, secret, password, sig, signature, auth, code or session, and any user:password@ in a URL. Venture stores none of this; it reads the log again on each load.";
var WEB_MASK = "***";
var WEB_TARGET_MAX = 300;
var WEB_SESSION_MAX = 64;
var WEB_EVENT_TYPES = /* @__PURE__ */ new Set(["tool_invocation", "tool_approval", "tool_denial"]);
var WEB_OUTCOMES = {
  invoked: ["called", "call", "muted"],
  refined: ["called (details)", "call", "muted"],
  auto_approved: ["ran without asking", "auto", "muted"],
  approved: ["you approved", "asked", "ok"],
  rejected: ["refused", "asked", "warn"],
  rejected_once: ["refused once", "asked", "warn"],
  denied: ["blocked by KiroCrew", "blocked", "warn"],
  hook_blocked: ["blocked by a hook", "blocked", "warn"],
  hook_error: ["blocked (hook error)", "blocked", "warn"]
};
var WEB_OTHER_OUTCOME = ["other", "other", "muted"];
var WEB_URL_RE = /\b[a-z][a-z0-9+.-]*:\/\/[^\s"'<>`]+/i;
var WEB_USERINFO_RE = /(\b[a-z][a-z0-9+.-]*:\/\/)[^\s\/?#@]+@/gi;
var WEB_SECRET_PARAM_RE = /([?&#;\s]|^)([A-Za-z0-9_.\-\[\]]*?(?:token|key|secret|password|sig|signature|auth|code|session)[A-Za-z0-9_.\-\[\]]*)=([^&#;\s]*)/gi;
var WEB_SEARCH_TITLE_RE = /\bweb[_\s-]?search\b|\bsearch(?:ing)?\s+(?:the\s+)?web\b/i;
var WEB_SEARCH_PREFIX_RE = /^\s*(?:web[_\s-]?search|search(?:ing)?\s+(?:the\s+)?web)(?:\s+for)?\s*[:-]?\s*/i;
var WEB_STATUS_TEXT = {
  loading: "Reading KiroCrew's security event log...",
  not_available: "Web activity is not available on this KiroCrew.",
  owner_required: "Only the signed-in dashboard owner can read KiroCrew's security event log.",
  unavailable: "KiroCrew's security event log could not be read just now."
};
function maskWebText(text) {
  if (typeof text !== "string") return "";
  return text.replace(WEB_USERINFO_RE, "$1" + WEB_MASK + "@").replace(WEB_SECRET_PARAM_RE, "$1$2=" + WEB_MASK);
}
function webActivityState(status) {
  return { status, scanned: 0, rows: [], counts: { total: 0, fetch: 0, search: 0, asked: 0, auto: 0, blocked: 0 } };
}
function webRoleOf(agent) {
  if (typeof agent !== "string") return null;
  const name = agent.replace(/^venture-control(?:\/|--)/, "");
  return WEB_ROLES.includes(name) ? name : null;
}
function webToolOf(title, kind) {
  const k = typeof kind === "string" ? kind.trim().toLowerCase() : "";
  if (WEB_SEARCH_TITLE_RE.test(title)) return "web_search";
  if (/\bweb[_\s-]?fetch\b/i.test(title) || k === "fetch" || /\bhttps?:\/\//i.test(title)) return "web_fetch";
  return null;
}
function webTargetOf(title, tool) {
  const masked = maskWebText(title.slice(0, 2e3));
  const url = masked.match(WEB_URL_RE);
  let target = url ? url[0] : tool === "web_search" ? masked.replace(WEB_SEARCH_PREFIX_RE, "") : masked;
  target = target.trim() || masked.trim();
  return target.length > WEB_TARGET_MAX ? target.slice(0, WEB_TARGET_MAX - 3) + "..." : target;
}
function webTimeLabel(value) {
  if (typeof value !== "string") return "time unknown";
  const m = value.match(/^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})(?:\.\d+)?(Z|[+-]00:00)$/);
  return m ? m[1] + " " + m[2] + " UTC" : value.slice(0, 40);
}
function webClip(value, max) {
  const text = typeof value === "string" ? value : "";
  return text.length > max ? text.slice(0, max - 3) + "..." : text;
}
function normalizeWebActivity(payload) {
  const root = payload !== null && typeof payload === "object" && !Array.isArray(payload) ? payload : null;
  if (!root || !Array.isArray(root.events)) return webActivityState("unavailable");
  const state = webActivityState("ok");
  state.scanned = root.events.length;
  root.events.forEach((event, index) => {
    if (!event || typeof event !== "object" || !WEB_EVENT_TYPES.has(event.event_type)) return;
    if (typeof event.operation !== "string") return;
    const agent = webRoleOf(event.agent);
    const tool = agent ? webToolOf(event.operation, event.tool_kind) : null;
    if (!tool) return;
    const known = Object.prototype.hasOwnProperty.call(WEB_OUTCOMES, event.outcome);
    const [status, group, variant] = known ? WEB_OUTCOMES[event.outcome] : WEB_OTHER_OUTCOME;
    state.rows.push({
      id: typeof event.event_id === "string" && event.event_id ? webClip(event.event_id, 64) : "row-" + index,
      time: typeof event.timestamp === "string" ? webClip(event.timestamp, 40) : "",
      timeLabel: webTimeLabel(event.timestamp),
      agent,
      session: webClip(maskWebText(typeof event.caller_identity === "string" ? event.caller_identity : ""), WEB_SESSION_MAX),
      tool,
      target: webTargetOf(event.operation, tool),
      status,
      group,
      variant
    });
  });
  const counts = state.counts;
  for (const row of state.rows) {
    counts.total += 1;
    if (row.tool === "web_fetch") counts.fetch += 1;
    else counts.search += 1;
    if (row.group === "asked") counts.asked += 1;
    if (row.group === "auto") counts.auto += 1;
    if (row.group === "blocked") counts.blocked += 1;
  }
  if (!state.rows.length) state.status = "empty";
  return state;
}
function webActivityFailure(error) {
  const status = error && typeof error.status === "number" ? error.status : 0;
  const message = error && typeof error.message === "string" ? error.message : "";
  if (status === 404 || status === 405 || /not permitted to access/.test(message)) return webActivityState("not_available");
  if (status === 401 || status === 403) return webActivityState("owner_required");
  return webActivityState("unavailable");
}
function webActivitySummary(state) {
  const status = state && typeof state.status === "string" ? state.status : "unavailable";
  if (status === "ok") {
    const c = state.counts;
    return c.total + " web calls by the research roles in the last " + state.scanned + " KiroCrew log events: fetch " + c.fetch + ", search " + c.search + "; asked " + c.asked + ", ran without asking " + c.auto + ", blocked " + c.blocked + ".";
  }
  if (status === "empty") return "No web calls by the three research roles in the last " + state.scanned + " KiroCrew log events.";
  return Object.prototype.hasOwnProperty.call(WEB_STATUS_TEXT, status) ? WEB_STATUS_TEXT[status] : WEB_STATUS_TEXT.unavailable;
}
function observedWebAnswers(state) {
  const out = { fetch: null, search: null };
  if (!state || state.status !== "ok" || !Array.isArray(state.rows)) return out;
  for (const [kind, tool] of [["fetch", "web_fetch"], ["search", "web_search"]]) {
    const rows = state.rows.filter((row) => row.tool === tool);
    const asked = rows.filter((row) => row.group === "asked").length;
    const auto = rows.filter((row) => row.group === "auto").length;
    if (asked || auto) out[kind] = { asks: asked && auto ? "unknown" : asked ? "yes" : "no", asked, auto };
  }
  return out;
}

// src/apple-team.mjs
var APPLE_TEAM_PATH = "/api/agents/installed";
var APPLE_APP = "software-engineering-control";
var APPLE_CONDUCTOR = "software-engineering-lead-swe";
var APPLE_AGENTS = Object.freeze([
  "architect-ap",
  "platform-engineer-ap",
  "backend-engineer-ap",
  "designer-ap",
  "builder-ap",
  "reviewer-ap",
  "product-release-ap"
]);
var APPLE_LABELS = { present: "present", absent: "not present" };
var APPLE_REASONS = {
  listed: "KiroCrew lists the Apple team's conductor and all seven -ap agents",
  not_listed: "KiroCrew's agent list has no Apple team conductor",
  agents_missing: "KiroCrew lists the Apple team's conductor but not all seven -ap agents, so its Apple group is off",
  not_app_owned: "an agent with an Apple team name exists, but KiroCrew does not show it as that app's own",
  unreadable: "KiroCrew's agent list was not in a readable form",
  surface_missing: "this KiroCrew does not offer its agent list to Venture",
  unavailable: "KiroCrew's agent list could not be read just now",
  loading: "reading KiroCrew's agent list"
};
function appleTeamState(status, reason, conductor) {
  const known = status === "present" || status === "absent";
  return { status: known ? status : "unknown", reason: typeof reason === "string" ? reason : status, conductor: status === "present" ? conductor : null };
}
function appleTeamStanding(payload, name) {
  const named = payload.filter((row) => row.name === name);
  if (!named.length) return "none";
  return named.some((row) => row.filename === APPLE_APP + "--" + name + ".json") ? "own" : "other";
}
function normalizeAppleTeam(payload) {
  if (!Array.isArray(payload)) return appleTeamState("unknown", "unreadable");
  if (!payload.every((row) => row !== null && typeof row === "object" && !Array.isArray(row))) return appleTeamState("unknown", "unreadable");
  const lead = appleTeamStanding(payload, APPLE_CONDUCTOR);
  if (lead === "none") return appleTeamState("absent", "not_listed");
  if (lead === "other") return appleTeamState("unknown", "not_app_owned");
  const agents = APPLE_AGENTS.map((name) => appleTeamStanding(payload, name));
  if (agents.includes("other")) return appleTeamState("unknown", "not_app_owned");
  if (agents.includes("none")) return appleTeamState("absent", "agents_missing");
  return appleTeamState("present", "listed", APPLE_CONDUCTOR);
}
function appleTeamFailure(error) {
  const status = error && typeof error.status === "number" ? error.status : 0;
  const message = error && typeof error.message === "string" ? error.message : "";
  if (status === 404 || status === 405 || /not permitted to access/.test(message)) return appleTeamState("unknown", "surface_missing");
  return appleTeamState("unknown", "unavailable");
}
function appleTeamRoute(state) {
  return state && state.status === "present" && state.conductor === APPLE_CONDUCTOR ? "handoff" : "plan";
}
function appleTeamLine(state) {
  const status = state && typeof state.status === "string" ? state.status : "unknown";
  const label = Object.prototype.hasOwnProperty.call(APPLE_LABELS, status) ? APPLE_LABELS[status] : "unknown";
  const work = appleTeamRoute(state) === "handoff" ? "Apple build, test and release preparation goes to " + APPLE_CONDUCTOR : "Apple build, test and release work stays a plan in Venture";
  return "Apple team: " + label + " \xB7 " + work;
}
function appleTeamTooltip(state) {
  const reason = state && Object.prototype.hasOwnProperty.call(APPLE_REASONS, state.reason) ? APPLE_REASONS[state.reason] : APPLE_REASONS.unavailable;
  const next = appleTeamRoute(state) === "handoff" ? "The Venture conductor proposes the hand-off to " + APPLE_CONDUCTOR + " and asks Luis before every start; signing and submission stay his." : "Venture's Apple roles keep it as a written plan; unknown counts as not present.";
  return "Read from KiroCrew's own agent list (GET /api/agents/installed) each time this page loads: " + reason + ". " + next;
}

// src/web-switch.mjs
var WEB_SWITCH_PATH = "/api/apps/venture-control/web-switch";
var WEB_SWITCH_ROLES = ["research-opportunity-lead", "ux-researcher", "lead-researcher"];
var WEB_SWITCH_SESSION_NOTE = "A running session keeps its tools until a new session starts.";
var WEB_SWITCH_SOFT_LABEL = "soft: not enforced";
var WEB_SWITCH_SCOPE_NOTE = "Owner only. The switch adds or removes only web_fetch and web_search on these three roles; it changes no other tool, agent or app.";
var WEB_SWITCH_SCHEMA = "venture.web-switch.v1";
var WEB_SWITCH_MECHANISMS = ["templates", "soft", "shipped"];
var WEB_SWITCH_ENFORCED_TEXT = "Enforced: Venture removes the web tools from the role's installed template and KiroCrew rebuilds the agent.";
var WEB_SWITCH_FALLBACK_TEXT = "Enforced switch not available on this KiroCrew, so turning web off is " + WEB_SWITCH_SOFT_LABEL + ": the role gets a prompt that tells it not to use the web, and the web tools stay mounted. KiroCrew applies it when it next rebuilds Venture's agents.";
var WEB_SWITCH_STATUS_TEXT = {
  loading: "Reading the web switch...",
  not_available: "The web switch is not available on this KiroCrew.",
  owner_required: "Only the signed-in dashboard owner can use the web switch.",
  refused: "The web switch refused the change; nothing was changed.",
  unavailable: "The web switch could not be read just now."
};
var WEB_SWITCH_TIME_RE = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})$/;
function webSwitchState(status) {
  return { status, available: false, reason: "", roles: [], history: [] };
}
function webSwitchLabel(row) {
  if (row.web) return row.mechanism === "shipped" ? "Web on (as shipped)" : "Web on";
  if (row.enforced) return "Web off (enforced: web tools removed)";
  if (row.mechanism === "soft") return "Web off (" + WEB_SWITCH_SOFT_LABEL + ")";
  return "Web off (not in force yet)";
}
function normalizeWebSwitch(payload) {
  const root = payload !== null && typeof payload === "object" && !Array.isArray(payload) ? payload : null;
  if (!root || root.schema !== WEB_SWITCH_SCHEMA || !Array.isArray(root.roles) || !Array.isArray(root.history)) return webSwitchState("unavailable");
  const roles = [];
  for (const row of root.roles) {
    if (!row || typeof row !== "object" || !WEB_SWITCH_ROLES.includes(row.role)) return webSwitchState("unavailable");
    if (typeof row.web !== "boolean" || typeof row.enforced !== "boolean" || typeof row.soft_prompt !== "boolean") return webSwitchState("unavailable");
    if (!WEB_SWITCH_MECHANISMS.includes(row.mechanism)) return webSwitchState("unavailable");
    const clean = { role: row.role, web: row.web, mechanism: row.mechanism, enforced: row.enforced, soft: row.soft_prompt };
    roles.push({ ...clean, label: webSwitchLabel(clean) });
  }
  if (roles.length !== WEB_SWITCH_ROLES.length || new Set(roles.map((row) => row.role)).size !== roles.length) return webSwitchState("unavailable");
  const history = root.history.filter((entry) => entry && typeof entry === "object" && WEB_SWITCH_ROLES.includes(entry.role) && typeof entry.at === "string" && (entry.web === "on" || entry.web === "off") && WEB_SWITCH_MECHANISMS.includes(entry.mechanism)).map((entry) => ({ at: entry.at, role: entry.role, web: entry.web, mechanism: entry.mechanism }));
  return { status: "ok", available: root.available === true, reason: root.available === true ? "" : "fallback", roles, history };
}
function webSwitchFailure(error) {
  const status = error && typeof error.status === "number" ? error.status : 0;
  const message = error && typeof error.message === "string" ? error.message : "";
  if (status === 404 || status === 405 || /not permitted to access/.test(message)) return webSwitchState("not_available");
  if (status === 401 || status === 403) return webSwitchState("owner_required");
  if (status === 409) return webSwitchState("refused");
  return webSwitchState("unavailable");
}
function webSwitchAvailability(state) {
  const status = state && typeof state.status === "string" ? state.status : "unavailable";
  if (status === "ok") return state.available ? WEB_SWITCH_ENFORCED_TEXT : WEB_SWITCH_FALLBACK_TEXT;
  return Object.prototype.hasOwnProperty.call(WEB_SWITCH_STATUS_TEXT, status) ? WEB_SWITCH_STATUS_TEXT[status] : WEB_SWITCH_STATUS_TEXT.unavailable;
}
function webSwitchBody(role, web) {
  if (typeof web !== "boolean") throw new Error("web switch: web must be true or false");
  if (role === "all") {
    if (web) throw new Error('web switch: only "turn all web off" is offered');
    return { role: "all", web: false };
  }
  if (!WEB_SWITCH_ROLES.includes(role)) throw new Error("web switch: unknown role");
  return { role, web };
}
function webSwitchParse(text) {
  try {
    return typeof text === "string" && text ? JSON.parse(text) : null;
  } catch {
    return null;
  }
}
function webSwitchTime(value) {
  const m = typeof value === "string" ? value.match(WEB_SWITCH_TIME_RE) : null;
  if (!m) return NaN;
  const ms = m[7] ? Number((m[7] + "00").slice(0, 3)) : 0;
  let at = Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]), Number(m[4]), Number(m[5]), Number(m[6]), ms);
  if (m[8] !== "Z") {
    const sign = m[8][0] === "-" ? -1 : 1;
    at -= sign * (Number(m[8].slice(1, 3)) * 60 + Number(m[8].slice(4, 6))) * 6e4;
  }
  return at;
}
function webOffIntervals(history) {
  const out = Object.fromEntries(WEB_SWITCH_ROLES.map((role) => [role, []]));
  if (!Array.isArray(history)) return out;
  for (const entry of history) {
    if (!entry || !WEB_SWITCH_ROLES.includes(entry.role)) continue;
    const at = webSwitchTime(entry.at);
    if (Number.isNaN(at)) continue;
    const list = out[entry.role];
    const open = list.length && list[list.length - 1].to === null ? list[list.length - 1] : null;
    if (entry.web === "off" && !open) list.push({ from: at, to: null, mechanism: entry.mechanism });
    if (entry.web === "on" && open) open.to = at;
  }
  return out;
}
function markWhileOff(activity, history) {
  const state = activity && typeof activity === "object" ? activity : { status: "unavailable", rows: [], counts: {} };
  const intervals = webOffIntervals(history);
  let whileOff = 0;
  const rows = (Array.isArray(state.rows) ? state.rows : []).map((row) => {
    const at = webSwitchTime(row.time);
    const hit = Number.isNaN(at) ? null : (intervals[row.agent] || []).find((span) => at >= span.from && (span.to === null || at < span.to));
    if (hit) whileOff += 1;
    const label = !hit ? "" : hit.mechanism === "soft" ? "called while web was off (" + WEB_SWITCH_SOFT_LABEL + ")" : "called while web was off (enforced: a session started before the switch)";
    return { ...row, whileOff: label };
  });
  return { ...state, rows, counts: { ...state.counts || {}, whileOff } };
}
function webWhileOffSummary(marked) {
  const n = marked && marked.counts && typeof marked.counts.whileOff === "number" ? marked.counts.whileOff : 0;
  return n ? n + " of these calls were made while that role's web was switched off." : "";
}

// src/ControlOverview.tsx
import { jsx, jsxs } from "react/jsx-runtime";
var suiteIndex = suite_display_index_v2_default;
var ventureAgents = suiteIndex.agents.filter((agent) => agent.app === "venture-control");
var TOTAL_AGENTS = ventureAgents.length;
var departments = [
  { id: "chief-of-staff", name: "Control", color: "#8b5cf6", purpose: "The conductor and the coordinator: plan the work and route it" },
  { id: "research-opportunity", name: "Research", color: "#06b6d4", purpose: "Find and score opportunities, with evidence" },
  { id: "content-production", name: "Content production", color: "#f59e0b", purpose: "Content and production drafts for your review" },
  { id: "growth-marketing", name: "Growth & Content", color: "#10b981", purpose: "Channels and marketing tests; you approve anything public" },
  { id: "finance", name: "Finance", color: "#f43f5e", purpose: "Runway, prices and bookkeeping drafts for your accountant" },
  { id: "quality-risk", name: "Quality & Risk", color: "#3b82f6", purpose: "Draft checks, business incidents, security and privacy; building goes to Software Engineering" },
  { id: "product-design", name: "Product & Design", color: "#6366f1", purpose: "Product goals, user research and design; Apple targets included" },
  { id: "business-clients", name: "Business & Clients", color: "#f97316", purpose: "Client work from scope to handover; contracts and prices stay yours" },
  { id: "sales", name: "Sales", color: "#eab308", purpose: "Qualify leads and draft offers; you set prices and promises" },
  { id: "customer-success", name: "Customer Success", color: "#14b8a6", purpose: "Support replies, help content and account health, as drafts" },
  { id: "legal-contracts", name: "Legal & Contracts", color: "#a855f7", purpose: "Contract drafts for you or a lawyer; never signs or sends" },
  { id: "operations-admin", name: "Operations & Admin", color: "#0ea5e9", purpose: "Tools, access, insurance and company deadlines" },
  { id: "people-contractors", name: "People & Contractors", color: "#84cc16", purpose: "Contractor briefs, onboarding and offboarding" },
  { id: "data-metrics", name: "Data & Metrics", color: "#ec4899", purpose: "Company KPIs and the monthly metrics snapshot" },
  { id: "library", name: "Library", color: "#d946ef", purpose: "The rules library, research records and evidence" },
  { id: "unassigned", name: "Other Venture roles", color: "#94a3b8", purpose: "A role with no department card" }
];
var departmentForAgent = new Map(ventureAgents.map((agent) => [agent.agentId, agent.departmentId || "unassigned"]));
var PROJECTION_PATH = "/apps/venture-control/api/projection";
async function readAgents(api) {
  return normalizeAppProjection(await api.get(PROJECTION_PATH), departmentForAgent);
}
function ventureAgentsFromInstalled(installed) {
  if (!Array.isArray(installed)) throw new Error("Invalid installed agent list");
  const seen = /* @__PURE__ */ new Set();
  const agents = [];
  for (const row of installed) {
    if (!row || typeof row !== "object" || Array.isArray(row)) continue;
    const r = row;
    if (typeof r.filename !== "string" || !r.filename.startsWith("venture-control--")) continue;
    if (typeof r.name !== "string" || seen.has(r.name)) continue;
    const department = departmentForAgent.get(r.name) ?? "unassigned";
    seen.add(r.name);
    agents.push({ id: `app:venture-control:${r.name}`, name: r.name, department, admission: "materialized", state: "unknown", boundary: "internal", effect: "unknown" });
  }
  return { status: agents.length ? "materialized" : "empty", observedAt: (/* @__PURE__ */ new Date()).toISOString(), agents };
}
var ROLE_NAMES = { "venture-control-conductor": "Venture conductor", "ux-researcher": "UX researcher" };
function roleName(id) {
  if (ROLE_NAMES[id]) return ROLE_NAMES[id];
  const text = id.split("-").join(" ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}
function initials(name) {
  return name.split("-").map((part) => part[0]).join("").slice(0, 3).toUpperCase();
}
function time(value) {
  return value ? new Date(value).toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "time unknown";
}
function Dot({ color, pulse }) {
  return /* @__PURE__ */ jsx("span", { "aria-hidden": "true", className: "inline-block h-2.5 w-2.5 shrink-0 rounded-full" + (pulse ? " animate-pulse" : ""), style: { backgroundColor: color } });
}
var NOTES = {
  connecting: "Reading the agents KiroCrew has set up for this app",
  materialized: "KiroCrew has set these agents up. Whether one is running right now is not shown here.",
  empty: "KiroCrew has not set up any Venture agent yet. Workspace setup says what to do.",
  unavailable: "The agent list could not be read just now. That does not mean there are none."
};
var TITLES = {
  connecting: "Checking the team\u2026",
  materialized: "Venture agents installed",
  empty: "No Venture agents installed yet",
  unavailable: "Agent list not available"
};
var STATUS_DOT = { connecting: "var(--info)", materialized: "var(--ok)", empty: "var(--warn)", unavailable: "var(--muted)" };
function ControlOverview() {
  const api = useAppApi();
  const info = useAppInfo();
  const { openChat } = useChatLauncher();
  const generation = useRef(0);
  const [view, setView] = useState("company");
  const [readback2, setReadback] = useState("connecting");
  const [agents, setAgents] = useState([]);
  const [observedAt, setObservedAt] = useState(null);
  const [webPermission, setWebPermission] = useState(() => normalizeWebPermission(null));
  const [webActivity, setWebActivity] = useState(() => webActivityState("loading"));
  const [webSwitch, setWebSwitch] = useState(() => webSwitchState("loading"));
  const [switchBusy, setSwitchBusy] = useState(false);
  const [switchNotice, setSwitchNotice] = useState("");
  const [appleTeam, setAppleTeam] = useState(() => appleTeamState("loading"));
  const load = useCallback(async () => {
    const token = ++generation.current;
    setReadback("connecting");
    setWebPermission(normalizeWebPermission(null));
    void api.get(WEB_PERMISSION_PATH).then(
      (value) => {
        if (token === generation.current) setWebPermission(normalizeWebPermission(value));
      },
      () => {
        if (token === generation.current) setWebPermission(normalizeWebPermission(null));
      }
    );
    setWebActivity(webActivityState("loading"));
    void api.get(WEB_ACTIVITY_PATH).then(
      (value) => {
        if (token === generation.current) setWebActivity(normalizeWebActivity(value));
      },
      (error) => {
        if (token === generation.current) setWebActivity(webActivityFailure(error));
      }
    );
    setWebSwitch(webSwitchState("loading"));
    void api.get(WEB_SWITCH_PATH).then(
      (value) => {
        if (token === generation.current) setWebSwitch(normalizeWebSwitch(value));
      },
      (error) => {
        if (token === generation.current) setWebSwitch(webSwitchFailure(error));
      }
    );
    setAppleTeam(appleTeamState("loading"));
    const installedPromise = api.get(APPLE_TEAM_PATH);
    void installedPromise.then(
      (value) => {
        if (token === generation.current) setAppleTeam(normalizeAppleTeam(value));
      },
      (error) => {
        if (token === generation.current) setAppleTeam(appleTeamFailure(error));
      }
    );
    try {
      const result = await readAgents(api);
      if (token !== generation.current) return;
      setAgents(result.agents);
      setObservedAt(result.observedAt);
      setReadback(result.status in NOTES ? result.status : "unavailable");
    } catch {
      try {
        const fallback = ventureAgentsFromInstalled(await installedPromise);
        if (token !== generation.current) return;
        setAgents(fallback.agents);
        setObservedAt(fallback.observedAt);
        setReadback(fallback.status);
      } catch {
        if (token !== generation.current) return;
        setAgents([]);
        setObservedAt(null);
        setReadback("unavailable");
      }
    }
  }, [api]);
  useEffect(() => {
    void load();
    return () => {
      ++generation.current;
    };
  }, [load]);
  const toggleWeb = useCallback(async (role, web) => {
    setSwitchBusy(true);
    setSwitchNotice("");
    try {
      const response = await api.raw(WEB_SWITCH_PATH, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(webSwitchBody(role, web)) });
      const value = webSwitchParse(await response.text());
      if (response.ok) setWebSwitch(normalizeWebSwitch(value));
      else setSwitchNotice(webSwitchAvailability(webSwitchFailure({ status: response.status })));
    } catch (error) {
      setSwitchNotice(webSwitchAvailability(webSwitchFailure(error)));
    } finally {
      setSwitchBusy(false);
    }
  }, [api]);
  const unknown = readback2 === "unavailable" || readback2 === "connecting";
  const installed = useMemo(() => new Set(agents.map((agent) => agent.name)), [agents]);
  const departmentCounts = useMemo(() => new Map(departments.map((department) => [department.id, agents.filter((agent) => agent.department === department.id).length])), [agents]);
  const team = useMemo(() => departments.map((department) => ({
    department,
    roles: ventureAgents.filter((agent) => (agent.departmentId || "unassigned") === department.id).map((agent) => agent.agentId)
  })).filter((group) => group.roles.length > 0), []);
  const staffed = team.filter((group) => group.roles.some((role) => installed.has(role))).length;
  const webAnswer = useMemo(() => withObservedWebCalls(webPermission, observedWebAnswers(webActivity)), [webPermission, webActivity]);
  const webCount = webActivity.status === "ok" ? webActivity.counts.total : webActivity.status === "empty" ? 0 : "unknown";
  const webMarked = useMemo(() => markWhileOff(webActivity, webSwitch.history), [webActivity, webSwitch]);
  const webOn = webSwitch.status === "ok" ? `${webSwitch.roles.filter((row) => row.web).length} of ${webSwitch.roles.length} on` : webSwitch.status === "loading" ? "checking" : "unknown";
  const apple = appleTeam.status === "present" ? "present" : appleTeam.status === "absent" ? "not present" : appleTeam.reason === "loading" ? "checking" : "unknown";
  const agentCount = unknown ? "unknown" : `${agents.length} of ${TOTAL_AGENTS}`;
  const short = readback2 === "materialized" && agents.length < TOTAL_AGENTS;
  const nav = [{ key: "company", label: "Company" }, { key: "team", label: `Team \xB7 ${agentCount}` }, { key: "web", label: `Web activity \xB7 ${webCount}` }];
  return /* @__PURE__ */ jsx("div", { className: "flex h-full min-h-0 flex-col bg-bg text-text", children: /* @__PURE__ */ jsxs("div", { className: "flex-1 min-h-0 overflow-y-auto px-5 pb-8 pt-4 md:px-6", children: [
    /* @__PURE__ */ jsx("section", { className: "mb-5 rounded-2xl border border-border bg-bg-hover/40 p-3 shadow-sm", "aria-live": "polite", children: /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap items-center justify-between gap-3", children: [
      /* @__PURE__ */ jsxs("div", { className: "flex min-w-0 items-start gap-3", children: [
        /* @__PURE__ */ jsx("span", { className: "mt-1.5", children: /* @__PURE__ */ jsx(Dot, { color: short ? "var(--warn)" : STATUS_DOT[readback2], pulse: readback2 === "connecting" }) }),
        /* @__PURE__ */ jsxs("div", { className: "min-w-0", children: [
          /* @__PURE__ */ jsx("div", { className: "text-sm font-semibold", children: readback2 === "materialized" ? `${agents.length} of ${TOTAL_AGENTS} ` + TITLES.materialized : TITLES[readback2] }),
          /* @__PURE__ */ jsxs("div", { className: "text-[11px] text-muted", children: [
            NOTES[readback2],
            " \xB7 ",
            info.name,
            " v",
            info.version
          ] }),
          /* @__PURE__ */ jsxs("div", { className: "text-[11px] text-muted", title: webPermissionTooltip(webAnswer), children: [
            webPermissionLine(webAnswer),
            /* @__PURE__ */ jsxs("span", { className: "sr-only", children: [
              " ",
              webPermissionTooltip(webAnswer)
            ] })
          ] }),
          /* @__PURE__ */ jsxs("div", { className: "text-[11px] text-muted", title: appleTeamTooltip(appleTeam), children: [
            appleTeamLine(appleTeam),
            /* @__PURE__ */ jsxs("span", { className: "sr-only", children: [
              " ",
              appleTeamTooltip(appleTeam)
            ] })
          ] })
        ] })
      ] }),
      /* @__PURE__ */ jsxs("div", { className: "flex flex-col items-end gap-1", children: [
        /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap gap-2", children: [
          /* @__PURE__ */ jsx(Btn, { onClick: () => void load(), children: "Refresh" }),
          /* @__PURE__ */ jsx(Btn, { onClick: () => openChat({}), children: "Open chat" })
        ] }),
        /* @__PURE__ */ jsx("div", { className: "text-[11px] text-muted", children: "For the Venture conductor, open a chat in the Venture/Conductor folder." })
      ] })
    ] }) }),
    /* @__PURE__ */ jsxs("div", { className: "mb-5 grid grid-cols-2 gap-3 md:grid-cols-4", children: [
      /* @__PURE__ */ jsx(StatCard, { label: "Agents installed", value: agentCount, accent: true }),
      /* @__PURE__ */ jsx(StatCard, { label: "Research web", value: webOn }),
      /* @__PURE__ */ jsx(StatCard, { label: "Apple team", value: apple }),
      /* @__PURE__ */ jsx(StatCard, { label: "Departments staffed", value: unknown ? "unknown" : `${staffed} of ${team.length}` })
    ] }),
    /* @__PURE__ */ jsx("div", { className: "mb-5 overflow-x-auto pb-1", children: /* @__PURE__ */ jsx(SegmentedControl, { segments: nav, value: view, onChange: (value) => setView(value) }) }),
    view === "company" && /* @__PURE__ */ jsxs("div", { className: "space-y-5", children: [
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsxs("div", { className: "mb-4", children: [
          /* @__PURE__ */ jsx(CardTitle, { children: "Departments" }),
          /* @__PURE__ */ jsx("p", { className: "mt-1 text-[12px] text-muted", children: "Each Venture role belongs to one department. The badge counts how many of its roles KiroCrew has set up." })
        ] }),
        /* @__PURE__ */ jsx("div", { className: "grid gap-3 sm:grid-cols-2 xl:grid-cols-3", children: team.map(({ department, roles }) => /* @__PURE__ */ jsxs("div", { className: "rounded-xl border border-border p-3", children: [
          /* @__PURE__ */ jsxs("div", { className: "flex items-start justify-between gap-2", children: [
            /* @__PURE__ */ jsxs("div", { className: "flex items-center gap-2", children: [
              /* @__PURE__ */ jsx(Dot, { color: department.color }),
              /* @__PURE__ */ jsx("span", { className: "text-sm font-medium", children: department.name })
            ] }),
            /* @__PURE__ */ jsx(Badge, { variant: "muted", children: unknown ? "unknown" : `${departmentCounts.get(department.id) || 0} of ${roles.length}` })
          ] }),
          /* @__PURE__ */ jsx("p", { className: "mt-2 text-[11px] text-muted", children: department.purpose })
        ] }, department.id)) })
      ] }),
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsx(CardTitle, { children: "Good to know" }),
        /* @__PURE__ */ jsxs("ul", { className: "mt-2 list-disc space-y-1 pl-5 text-[12px] text-muted", children: [
          /* @__PURE__ */ jsx("li", { children: "AWS and code work go to the Software Engineering app; Venture keeps the business side." }),
          /* @__PURE__ */ jsx("li", { children: "Apple builds go to that app's Apple team when it is present. Signing, notarization, App Store submission and TestFlight stay yours." }),
          /* @__PURE__ */ jsx("li", { children: "Not shown here: running sessions, model, token use, tool grants, approvals and finished work. KiroCrew shows those on its own pages. The one exception is the research roles' web calls, under Web activity." }),
          /* @__PURE__ */ jsx("li", { children: "Chat folders sort your chats. They never grant tools, cloud access or private data." })
        ] })
      ] })
    ] }),
    view === "team" && /* @__PURE__ */ jsxs(Card, { children: [
      /* @__PURE__ */ jsxs("div", { className: "mb-4 flex flex-wrap items-start justify-between gap-3", children: [
        /* @__PURE__ */ jsxs("div", { children: [
          /* @__PURE__ */ jsx(CardTitle, { children: "Team" }),
          /* @__PURE__ */ jsx("p", { className: "mt-1 text-[12px] text-muted", children: "Every role in this package, by department. Installed means KiroCrew has set the agent up; it does not mean it is running now." })
        ] }),
        /* @__PURE__ */ jsxs(Badge, { variant: short ? "warn" : readback2 === "materialized" ? "ok" : "muted", children: [
          agentCount,
          " installed"
        ] })
      ] }),
      readback2 === "unavailable" ? /* @__PURE__ */ jsx("p", { className: "mb-3 text-[12px] text-muted", role: "note", children: "The agent list could not be read, so no role is marked installed or not installed." }) : null,
      /* @__PURE__ */ jsx("div", { className: "space-y-5", children: team.map(({ department, roles }) => /* @__PURE__ */ jsxs("div", { children: [
        /* @__PURE__ */ jsxs("div", { className: "mb-2", children: [
          /* @__PURE__ */ jsxs("div", { className: "flex items-center gap-2", children: [
            /* @__PURE__ */ jsx(Dot, { color: department.color }),
            /* @__PURE__ */ jsx("h3", { className: "text-sm font-semibold", children: department.name })
          ] }),
          /* @__PURE__ */ jsx("p", { className: "mt-1 text-[11px] text-muted", children: department.purpose })
        ] }),
        /* @__PURE__ */ jsx("ul", { className: "grid gap-2 md:grid-cols-2 xl:grid-cols-3", children: roles.map((role) => /* @__PURE__ */ jsxs("li", { className: "flex items-center gap-3 rounded-xl border border-border p-3", children: [
          /* @__PURE__ */ jsx("div", { "aria-hidden": "true", className: "flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-border bg-bg-hover text-xs font-semibold", children: initials(role) }),
          /* @__PURE__ */ jsxs("div", { className: "min-w-0 flex-1", children: [
            /* @__PURE__ */ jsx("div", { className: "truncate text-sm font-medium", children: roleName(role) }),
            /* @__PURE__ */ jsx("div", { className: "truncate font-mono text-[11px] text-muted", children: role })
          ] }),
          /* @__PURE__ */ jsx(Badge, { variant: unknown ? "muted" : installed.has(role) ? "ok" : "warn", children: unknown ? "unknown" : installed.has(role) ? "installed" : "not installed" })
        ] }, role)) })
      ] }, department.id)) })
    ] }),
    view === "web" && /* @__PURE__ */ jsx("div", { className: "mb-5", children: /* @__PURE__ */ jsxs(Card, { children: [
      /* @__PURE__ */ jsxs("div", { className: "mb-3 flex flex-wrap items-start justify-between gap-3", children: [
        /* @__PURE__ */ jsxs("div", { children: [
          /* @__PURE__ */ jsx(CardTitle, { children: "Web switch" }),
          /* @__PURE__ */ jsx("p", { className: "mt-1 text-[12px] text-muted", children: WEB_SWITCH_SCOPE_NOTE })
        ] }),
        /* @__PURE__ */ jsx(Badge, { variant: webSwitch.status === "ok" ? webSwitch.available ? "ok" : "warn" : webSwitch.status === "loading" ? "muted" : "warn", children: webSwitch.status === "ok" ? webSwitch.available ? "enforced" : "soft fallback" : webSwitch.status.replace("_", " ") })
      ] }),
      /* @__PURE__ */ jsx("p", { className: "mb-1 text-[11px] font-medium", role: "note", children: WEB_SWITCH_SESSION_NOTE }),
      /* @__PURE__ */ jsx("p", { className: "mb-3 text-[11px] text-muted", children: webSwitchAvailability(webSwitch) }),
      webSwitch.status === "ok" ? /* @__PURE__ */ jsxs("div", { className: "space-y-2", children: [
        webSwitch.roles.map((row) => /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border p-2", children: [
          /* @__PURE__ */ jsxs("div", { className: "min-w-0", children: [
            /* @__PURE__ */ jsx("div", { className: "truncate text-sm font-medium", children: roleName(row.role) }),
            /* @__PURE__ */ jsx("div", { className: "text-[11px] text-muted", children: row.label })
          ] }),
          /* @__PURE__ */ jsx(Btn, { disabled: switchBusy, "aria-label": `${row.web ? "Turn web off" : "Turn web on"} for ${row.role}`, onClick: () => void toggleWeb(row.role, !row.web), children: row.web ? "Turn web off" : "Turn web on" })
        ] }, row.role)),
        /* @__PURE__ */ jsx("div", { className: "pt-1", children: /* @__PURE__ */ jsx(Btn, { disabled: switchBusy || webSwitch.roles.every((row) => !row.web), onClick: () => void toggleWeb("all", false), children: "Turn all web off" }) })
      ] }) : /* @__PURE__ */ jsx(EmptyState, { title: webSwitchAvailability(webSwitch) }),
      switchNotice && /* @__PURE__ */ jsx("p", { className: "mt-2 text-[11px] text-muted", role: "status", children: switchNotice })
    ] }) }),
    view === "web" && /* @__PURE__ */ jsxs(Card, { children: [
      /* @__PURE__ */ jsxs("div", { className: "mb-3 flex flex-wrap items-start justify-between gap-3", children: [
        /* @__PURE__ */ jsxs("div", { children: [
          /* @__PURE__ */ jsx(CardTitle, { children: "Web activity" }),
          /* @__PURE__ */ jsx("p", { className: "mt-1 text-[12px] text-muted", children: webActivitySummary(webActivity) }),
          webWhileOffSummary(webMarked) && /* @__PURE__ */ jsx("p", { className: "mt-1 text-[12px] font-medium", children: webWhileOffSummary(webMarked) })
        ] }),
        /* @__PURE__ */ jsx(Badge, { variant: webActivity.status === "ok" ? "ok" : webActivity.status === "empty" || webActivity.status === "loading" ? "muted" : "warn", children: webActivity.status === "ok" ? "read" : webActivity.status.replace("_", " ") })
      ] }),
      /* @__PURE__ */ jsx("p", { className: "mb-1 text-[11px] text-muted", children: WEB_ACTIVITY_SOURCE }),
      /* @__PURE__ */ jsx("p", { className: "mb-3 text-[11px] text-muted", role: "note", children: WEB_MASK_NOTICE }),
      webMarked.rows.length ? /* @__PURE__ */ jsx("div", { className: "overflow-x-auto", children: /* @__PURE__ */ jsxs("table", { className: "w-full text-left text-[12px]", children: [
        /* @__PURE__ */ jsx("caption", { className: "sr-only", children: "Web calls by the three research roles, newest first" }),
        /* @__PURE__ */ jsx("thead", { children: /* @__PURE__ */ jsxs("tr", { className: "border-b border-border text-[11px] uppercase tracking-wide text-muted", children: [
          /* @__PURE__ */ jsx("th", { scope: "col", className: "py-2 pr-3 font-medium", children: "Time" }),
          /* @__PURE__ */ jsx("th", { scope: "col", className: "py-2 pr-3 font-medium", children: "Agent" }),
          /* @__PURE__ */ jsx("th", { scope: "col", className: "py-2 pr-3 font-medium", children: "Session" }),
          /* @__PURE__ */ jsx("th", { scope: "col", className: "py-2 pr-3 font-medium", children: "Tool" }),
          /* @__PURE__ */ jsx("th", { scope: "col", className: "py-2 pr-3 font-medium", children: "URL or query" }),
          /* @__PURE__ */ jsx("th", { scope: "col", className: "py-2 font-medium", children: "Result" })
        ] }) }),
        /* @__PURE__ */ jsx("tbody", { children: webMarked.rows.map((row) => /* @__PURE__ */ jsxs("tr", { className: "border-b border-border align-top", children: [
          /* @__PURE__ */ jsx("td", { className: "whitespace-nowrap py-2 pr-3", children: row.timeLabel }),
          /* @__PURE__ */ jsx("td", { className: "py-2 pr-3", children: row.agent }),
          /* @__PURE__ */ jsx("td", { className: "break-all py-2 pr-3 font-mono text-[11px]", children: row.session }),
          /* @__PURE__ */ jsx("td", { className: "py-2 pr-3 font-mono text-[11px]", children: row.tool }),
          /* @__PURE__ */ jsx("td", { className: "break-all py-2 pr-3 font-mono text-[11px]", children: row.target }),
          /* @__PURE__ */ jsxs("td", { className: "py-2", children: [
            /* @__PURE__ */ jsx(Badge, { variant: row.variant, children: row.status }),
            row.whileOff && /* @__PURE__ */ jsx("div", { className: "mt-1", children: /* @__PURE__ */ jsx(Badge, { variant: "warn", children: row.whileOff }) })
          ] })
        ] }, row.id)) })
      ] }) }) : /* @__PURE__ */ jsx(EmptyState, { title: webActivitySummary(webActivity) })
    ] }),
    /* @__PURE__ */ jsxs("footer", { className: "mt-5 border-t border-border pt-3 text-[10px] text-muted", children: [
      observedAt ? `Agent list read at ${time(observedAt)}` : "Agent list not read yet",
      " \xB7 This page: no outbound calls"
    ] })
  ] }) });
}

// src/BusinessViews.tsx
import { useCallback as useCallback2, useEffect as useEffect2, useRef as useRef2, useState as useState2 } from "react";
import { useAppApi as useAppApi2, useChatLauncher as useChatLauncher2 } from "@kirocrew/app-sdk";
import { Badge as Badge2 } from "@kirocrew/app-sdk/ui";

// src/business-views.mjs
var VIEWS_BASE = "/api/apps/venture-control/views";
var VIEW_PATHS = {
  pipeline: VIEWS_BASE + "/pipeline",
  approvals: VIEWS_BASE + "/approvals",
  calendar: VIEWS_BASE + "/calendar",
  library: VIEWS_BASE + "/library"
};
var DRAFT_PATH = VIEWS_BASE + "/approvals/draft";
var MARK_PATH = VIEWS_BASE + "/approvals/mark";
var SEND_NOTE = "Venture sends nothing. Read the draft, mark it approved, send it yourself from your own e-mail, the platform's messages or the post, then mark it sent.";
var FILES_NOTE = "Read from the files in your Business folder each time you open or refresh this view; nothing is stored twice.";
var CHANNELS = ["email", "platform", "post", "phone", "in-person"];
var CHANNEL_LABELS = { email: "E-mail", platform: "The platform's messages", post: "Post", phone: "Phone", "in-person": "In person" };
var DRAFT_STATE_LABELS = {
  waiting: "Waiting for you",
  approved: "Approved, not sent yet",
  changed: "Changed since you approved it: read it again",
  sent: "Sent"
};
var HEALTH_LABELS = {
  "link-broken": "Link broken",
  changed: "Page changed",
  "never-checked": "Never checked",
  "check-due": "Check due",
  pending: "Pending",
  "no-official": "Explainer only",
  announced: "Announced",
  ok: "OK"
};
var KIND_LABELS = { tax: "Tax", "follow-up": "Follow-up", deadline: "Deadline", deletion: "Deletion" };
var STAGE_LABELS = {
  found: "Found",
  verified: "Verified",
  checked: "Checked",
  route_chosen: "Route chosen",
  contacted: "Contacted",
  replied: "Replied",
  call: "Call",
  proposal: "Proposal",
  won: "Won",
  lost: "Lost",
  onboarded: "Onboarded",
  delivered: "Delivered",
  invoiced: "Invoiced",
  paid: "Paid"
};
var EMPTY_TEXT = {
  pipeline: "No leads or clients in the Business folder yet.",
  approvals: "No drafts are waiting for you.",
  calendar: "Nothing is due in this window.",
  library: "No library entries were found."
};
var CALENDAR_WINDOWS = [30, 90, 180, 366];
var SCHEMA3 = "venture.views.v1";
var REASON_STATES = ["unconfigured", "blocked", "rejected", "unavailable"];
var STATUS_TEXT = {
  loading: "Reading your Business folder...",
  not_available: "These views are not available on this install.",
  owner_required: "Only the signed-in dashboard owner can open these views.",
  unavailable: "The Business folder could not be read just now.",
  unconfigured: "Set the work folder of the Venture chat folder to your Business folder, then refresh.",
  blocked: "The Business folder cannot be read as it is set up.",
  rejected: "That request was refused; nothing was changed."
};
var LISTS = {
  pipeline: ["stages", "clients", "overdue"],
  approvals: ["drafts"],
  calendar: ["items"],
  library: ["entries"],
  draft: [],
  mark: []
};
function viewState(status, extra) {
  return { status, reason: "", data: null, ...extra || {} };
}
function viewPath(view, fields) {
  if (!Object.prototype.hasOwnProperty.call(VIEW_PATHS, view)) throw new Error("views: unknown view");
  const q = new URLSearchParams();
  const f = fields || {};
  if (view === "calendar" && f.days !== void 0) {
    if (!CALENDAR_WINDOWS.includes(f.days)) throw new Error("views: unknown calendar window");
    q.set("days", String(f.days));
  }
  if (view === "approvals" && f.sent !== void 0) {
    if (typeof f.sent !== "boolean") throw new Error("views: sent is true or false");
    q.set("sent", f.sent ? "yes" : "no");
  }
  const query = q.toString();
  return VIEW_PATHS[view] + (query ? "?" + query : "");
}
function safeRel(file) {
  return typeof file === "string" && file.length > 3 && file.length <= 600 && file.endsWith(".md") && !file.startsWith("/") && !/[\\:\x00-\x1f]/.test(file) && file.split("/").every((p) => p && p !== "." && p !== "..");
}
function draftPath(file) {
  if (!safeRel(file)) throw new Error("views: invalid draft path");
  return DRAFT_PATH + "?file=" + encodeURIComponent(file);
}
function markBody(file, sha256, mark, channel) {
  if (!safeRel(file)) throw new Error("views: invalid draft path");
  if (typeof sha256 !== "string" || !/^[0-9a-f]{64}$/.test(sha256)) throw new Error("views: invalid draft fingerprint");
  if (mark === "approved") return { file, sha256, mark };
  if (mark !== "sent") throw new Error("views: the mark is approved or sent");
  if (!CHANNELS.includes(channel)) throw new Error("views: say how it was sent");
  return { file, sha256, mark, channel };
}
function parseView(text) {
  try {
    return typeof text === "string" && text ? JSON.parse(text) : null;
  } catch {
    return null;
  }
}
function normalizeView(view, payload) {
  const root = payload !== null && typeof payload === "object" && !Array.isArray(payload) ? payload : null;
  if (!root || root.schema !== SCHEMA3 || root.view !== view || root.sends !== false) return viewState("unavailable");
  if (REASON_STATES.includes(root.status)) {
    return viewState(root.status, { reason: typeof root.reason === "string" ? root.reason.slice(0, 400) : "" });
  }
  const ok = view === "mark" ? root.status === "marked" : ["live", "empty"].includes(root.status);
  if (!ok || !Object.prototype.hasOwnProperty.call(LISTS, view)) return viewState("unavailable");
  for (const key of LISTS[view]) if (!Array.isArray(root[key])) return viewState("unavailable");
  if (view === "draft" && (typeof root.text !== "string" || typeof root.sha256 !== "string")) return viewState("unavailable");
  if (view === "mark" && root.sent_by_venture !== false) return viewState("unavailable");
  return { status: root.status, reason: "", data: root };
}
function viewFailure(error) {
  const status = error && typeof error.status === "number" ? error.status : 0;
  const message = error && typeof error.message === "string" ? error.message : "";
  if (status === 404 || status === 405 || /not permitted to access/.test(message)) return viewState("not_available");
  if (status === 401 || status === 403) return viewState("owner_required");
  return viewState("unavailable");
}
function viewText(view, state) {
  const status = state && typeof state.status === "string" ? state.status : "unavailable";
  if (status === "empty") return EMPTY_TEXT[view] || "";
  if (status === "live") return "";
  if (REASON_STATES.includes(status) && state.reason) return state.reason;
  return Object.prototype.hasOwnProperty.call(STATUS_TEXT, status) ? STATUS_TEXT[status] : STATUS_TEXT.unavailable;
}
function linkHref(url) {
  return typeof url === "string" && url.length <= 500 && /^https?:\/\/[^\s"'<>\\]+$/.test(url) ? url : null;
}
function healthVariant(health) {
  if (health === "ok") return "ok";
  if (health === "announced" || health === "no-official") return "muted";
  return "warn";
}
function byDate(items) {
  const groups = [];
  for (const item of Array.isArray(items) ? items : []) {
    if (!item || typeof item.date !== "string") continue;
    const last = groups[groups.length - 1];
    if (last && last.date === item.date) last.items.push(item);
    else groups.push({ date: item.date, items: [item] });
  }
  return groups;
}
function summaryLine(view, data) {
  if (!data || typeof data !== "object") return "";
  if (view === "pipeline") {
    const leads = (data.stages || []).reduce((n, s) => n + (Array.isArray(s.leads) ? s.leads.length : 0), 0);
    return leads + " leads, " + (data.clients || []).length + " clients, " + (data.overdue || []).length + " overdue";
  }
  if (view === "approvals") {
    const c = data.counts || {};
    return (c.waiting || 0) + " waiting, " + (c.changed || 0) + " changed since approval, " + (c.approved || 0) + " approved and not sent";
  }
  if (view === "calendar") return (data.items || []).length + " dates in the next " + data.days + " days, " + (data.overdue || 0) + " overdue, " + (data.later || 0) + " later";
  if (view === "library") {
    const c = data.health_counts || {};
    const warn = Object.keys(c).filter((k) => healthVariant(k) === "warn").reduce((n, k) => n + c[k], 0);
    return (data.entries || []).length + " entries, " + warn + " need a look";
  }
  return "";
}
var VENTURES_PATH = VIEWS_BASE + "/ventures";
var VENTURE_SUBVIEWS = ["command", "growth", "compute"];
function ventureViewPath(subview, slug) {
  if (!VENTURE_SUBVIEWS.includes(subview)) throw new Error("views: unknown venture subview");
  if (typeof slug !== "string" || !/^[a-z0-9][a-z0-9-]{0,39}$/.test(slug)) throw new Error("views: invalid venture slug");
  return VENTURES_PATH + "/" + subview + "?venture=" + encodeURIComponent(slug);
}

// src/BusinessViews.tsx
import { Fragment, jsx as jsx2, jsxs as jsxs2 } from "react/jsx-runtime";
var buttonClass = "rounded-lg border border-border px-3 py-2 hover:bg-bg-hover disabled:opacity-50";
var inputClass = "rounded-lg border border-border bg-bg px-3 py-2 text-text";
var NOT_READY = ["unconfigured", "blocked"];
async function readView(api, view, path, init) {
  try {
    const response = await api.raw(path, { method: "GET", cache: "no-store", ...init || {} });
    const value = parseView(await response.text());
    return value === null ? viewFailure({ status: response.status }) : normalizeView(view, value);
  } catch (error) {
    return viewFailure(error);
  }
}
function useView(view, path) {
  const api = useAppApi2(), generation = useRef2(0);
  const [state, setState] = useState2(() => viewState("loading"));
  const [revision, setRevision] = useState2(0);
  const refresh = useCallback2(() => setRevision((v) => v + 1), []);
  useEffect2(() => {
    const id = ++generation.current;
    setState(viewState("loading"));
    void readView(api, view, path).then((value) => {
      if (id === generation.current) setState(value);
    });
    return () => {
      ++generation.current;
    };
  }, [api, view, path, revision]);
  return { state, refresh };
}
function NotReady({ text, onSetup }) {
  return /* @__PURE__ */ jsxs2("div", { className: "space-y-2 rounded-lg border border-warn p-4 text-sm", role: "status", children: [
    /* @__PURE__ */ jsx2("p", { className: "font-medium", children: text }),
    /* @__PURE__ */ jsxs2("ol", { className: "list-decimal space-y-1 pl-5 text-muted", children: [
      /* @__PURE__ */ jsx2("li", { children: "Make a folder for your business files, outside every code repository." }),
      /* @__PURE__ */ jsx2("li", { children: "In KiroCrew's chat folders, set it as the work folder of the Venture folder." }),
      /* @__PURE__ */ jsx2("li", { children: "Come back here and press Refresh." })
    ] }),
    onSetup ? /* @__PURE__ */ jsx2("button", { type: "button", className: buttonClass, onClick: onSetup, children: "Go to Workspace setup" }) : null
  ] });
}
function Head({ title, view, state, refresh, onSetup, children }) {
  const text = viewText(view, state);
  const notReady = NOT_READY.includes(state.status);
  return /* @__PURE__ */ jsxs2("div", { className: "space-y-2", children: [
    /* @__PURE__ */ jsxs2("div", { className: "flex flex-wrap items-center justify-between gap-2", children: [
      /* @__PURE__ */ jsx2("h2", { className: "text-xl font-semibold", children: title }),
      /* @__PURE__ */ jsxs2("div", { className: "flex flex-wrap items-center gap-2", children: [
        children,
        /* @__PURE__ */ jsx2("button", { type: "button", className: buttonClass, onClick: refresh, children: "Refresh" })
      ] })
    ] }),
    /* @__PURE__ */ jsx2("p", { className: "text-sm text-muted", children: FILES_NOTE }),
    notReady ? /* @__PURE__ */ jsx2(NotReady, { text, onSetup }) : /* @__PURE__ */ jsx2("div", { role: "status", "aria-live": "polite", className: "text-sm", children: state.status === "live" ? summaryLine(view, state.data) : text }),
    state.data?.problems?.length ? /* @__PURE__ */ jsxs2("details", { className: "text-xs text-muted", children: [
      /* @__PURE__ */ jsxs2("summary", { className: "cursor-pointer", children: [
        state.data.problems.length,
        " files could not be read"
      ] }),
      /* @__PURE__ */ jsx2("ul", { className: "mt-1 space-y-0.5", children: state.data.problems.map((p, i) => /* @__PURE__ */ jsxs2("li", { children: [
        /* @__PURE__ */ jsx2("code", { children: p.file }),
        ": ",
        p.problem
      ] }, i)) })
    ] }) : null,
    state.data?.truncated ? /* @__PURE__ */ jsx2("p", { className: "text-xs text-muted", children: "Not every file was read: the folder is larger than one read allows." }) : null
  ] });
}
function PipelineView({ onSetup }) {
  const { openChat } = useChatLauncher2();
  const { state, refresh } = useView("pipeline", viewPath("pipeline"));
  const data = state.data;
  return /* @__PURE__ */ jsxs2("section", { "aria-label": "Pipeline board", className: "space-y-5", children: [
    /* @__PURE__ */ jsx2(Head, { title: "Pipeline", view: "pipeline", state, refresh, onSetup, children: /* @__PURE__ */ jsx2("button", { type: "button", className: buttonClass, onClick: () => openChat({
      agent: "venture-control-conductor",
      folder: "Venture/Conductor",
      prompt: "Help me find or triage leads into ~/Business/Pipeline/leads/ using lead-finding and sales-pipeline."
    }), children: "Find / triage leads in chat" }) }),
    data?.overdue?.length ? /* @__PURE__ */ jsxs2("div", { className: "rounded-lg border border-warn p-3", children: [
      /* @__PURE__ */ jsx2("h3", { className: "font-semibold", children: "Overdue" }),
      /* @__PURE__ */ jsx2("ul", { className: "mt-2 space-y-1 text-sm", children: data.overdue.map((o, i) => /* @__PURE__ */ jsxs2("li", { children: [
        /* @__PURE__ */ jsx2("span", { className: "font-mono text-xs", children: o.date }),
        " ",
        o.what,
        " ",
        /* @__PURE__ */ jsxs2("span", { className: "text-xs text-muted", children: [
          "(",
          o.file,
          ")"
        ] })
      ] }, i)) })
    ] }) : null,
    data ? /* @__PURE__ */ jsx2("div", { className: "overflow-x-auto", children: /* @__PURE__ */ jsx2("div", { className: "flex gap-3 pb-2", children: data.stages.map((column) => /* @__PURE__ */ jsxs2("div", { className: "w-56 shrink-0 rounded-lg border border-border p-2", children: [
      /* @__PURE__ */ jsxs2("div", { className: "mb-2 flex items-center justify-between text-sm font-semibold", children: [
        /* @__PURE__ */ jsx2("span", { children: STAGE_LABELS[column.stage] || column.stage }),
        /* @__PURE__ */ jsx2("span", { className: "text-muted", children: column.leads.length })
      ] }),
      /* @__PURE__ */ jsx2("div", { className: "space-y-2", children: column.leads.map((lead) => /* @__PURE__ */ jsxs2("div", { className: "rounded-md border border-border p-2 text-xs", children: [
        /* @__PURE__ */ jsx2("div", { className: "font-medium", children: lead.business_name || lead.lead }),
        /* @__PURE__ */ jsx2("div", { className: "text-muted", children: [lead.country, lead.sector, lead.score != null ? "score " + lead.score : null].filter(Boolean).join(" \xB7 ") }),
        lead.next_task ? /* @__PURE__ */ jsxs2("div", { className: "mt-1", children: [
          "Next: ",
          lead.next_task.task || "task",
          " by ",
          lead.next_task.due
        ] }) : null,
        lead.overdue_tasks ? /* @__PURE__ */ jsx2("div", { className: "mt-1", children: /* @__PURE__ */ jsxs2(Badge2, { variant: "warn", children: [
          lead.overdue_tasks,
          " overdue"
        ] }) }) : null,
        lead.delete_after ? /* @__PURE__ */ jsxs2("div", { className: "mt-1 text-muted", children: [
          "Delete after ",
          lead.delete_after,
          lead.delete_due ? /* @__PURE__ */ jsxs2(Fragment, { children: [
            " ",
            /* @__PURE__ */ jsx2(Badge2, { variant: "warn", children: "due" })
          ] }) : null
        ] }) : null
      ] }, lead.file)) })
    ] }, column.stage)) }) }) : null,
    data ? /* @__PURE__ */ jsxs2("div", { children: [
      /* @__PURE__ */ jsx2("h3", { className: "text-lg font-semibold", children: "Clients" }),
      /* @__PURE__ */ jsx2("p", { className: "text-xs text-muted", children: data.stage_note }),
      /* @__PURE__ */ jsx2("div", { className: "mt-2 grid gap-2 md:grid-cols-2", children: data.clients.map((c) => /* @__PURE__ */ jsxs2("div", { className: "rounded-lg border border-border p-3 text-sm", children: [
        /* @__PURE__ */ jsxs2("div", { className: "flex items-center justify-between gap-2", children: [
          /* @__PURE__ */ jsx2("span", { className: "font-medium", children: c.name || c.client }),
          /* @__PURE__ */ jsx2(Badge2, { variant: "muted", children: c.stage ? STAGE_LABELS[c.stage] || c.stage : "no client.json" })
        ] }),
        /* @__PURE__ */ jsx2("div", { className: "text-xs text-muted", children: [c.client, c.country, c.status].filter(Boolean).join(" \xB7 ") }),
        /* @__PURE__ */ jsx2("ul", { className: "mt-2 space-y-0.5 text-xs", children: c.projects.map((p) => /* @__PURE__ */ jsxs2("li", { children: [
          p.title || p.project,
          ": ",
          p.status || "status unknown",
          p.target_date ? ", target " + p.target_date : "",
          p.overdue ? /* @__PURE__ */ jsxs2(Fragment, { children: [
            " ",
            /* @__PURE__ */ jsx2(Badge2, { variant: "warn", children: "overdue" })
          ] }) : null
        ] }, p.project)) }),
        /* @__PURE__ */ jsxs2("div", { className: "mt-2 text-xs", children: [
          c.open_invoices,
          " open invoices",
          c.overdue_invoices.length ? ", " + c.overdue_invoices.length + " overdue" : ""
        ] })
      ] }, c.client)) })
    ] }) : null
  ] });
}
function ApprovalsView({ onSetup }) {
  const api = useAppApi2();
  const [sent, setSent] = useState2(false);
  const { state, refresh } = useView("approvals", viewPath("approvals", { sent }));
  const [open, setOpen] = useState2(null);
  const [channel, setChannel] = useState2("email");
  const [busy, setBusy] = useState2(false), [notice, setNotice] = useState2("");
  const show = useCallback2(async (file) => {
    setNotice("");
    setOpen(viewState("loading"));
    setOpen(await readView(api, "draft", draftPath(file)));
  }, [api]);
  const setMark = useCallback2(async (mark) => {
    const draft2 = open?.data;
    if (!draft2 || busy) return;
    setBusy(true);
    setNotice("");
    try {
      const body = markBody(draft2.file, draft2.sha256, mark, mark === "sent" ? channel : void 0);
      const result = await readView(api, "mark", MARK_PATH, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      if (result.status === "marked") {
        setNotice(mark === "sent" ? "Marked sent" + (result.data?.sent_log_line ? ", and one line added to the client's sent log." : ".") : "Marked approved. Send it yourself, then mark it sent.");
        refresh();
        setOpen(await readView(api, "draft", draftPath(draft2.file)));
      } else setNotice("Not marked: " + viewText("mark", result));
    } catch (error) {
      setNotice("Not marked: " + (error instanceof Error ? error.message : "the request failed"));
    } finally {
      setBusy(false);
    }
  }, [api, open, channel, busy, refresh]);
  const data = state.data, draft = open?.data;
  return /* @__PURE__ */ jsxs2("section", { "aria-label": "Approvals inbox", className: "space-y-5", children: [
    /* @__PURE__ */ jsx2(Head, { title: "Approvals", view: "approvals", state, refresh, onSetup, children: /* @__PURE__ */ jsxs2("label", { className: "flex items-center gap-2 text-sm", children: [
      /* @__PURE__ */ jsx2("input", { type: "checkbox", checked: sent, onChange: (e) => setSent(e.target.checked) }),
      "Show sent"
    ] }) }),
    /* @__PURE__ */ jsx2("p", { className: "text-sm font-medium", role: "note", children: SEND_NOTE }),
    data?.drafts?.length ? /* @__PURE__ */ jsx2("div", { className: "overflow-x-auto", children: /* @__PURE__ */ jsxs2("table", { className: "w-full text-left text-sm", children: [
      /* @__PURE__ */ jsx2("caption", { className: "sr-only", children: "Drafts in the Business folder" }),
      /* @__PURE__ */ jsx2("thead", { children: /* @__PURE__ */ jsxs2("tr", { className: "border-b border-border text-xs text-muted", children: [
        /* @__PURE__ */ jsx2("th", { scope: "col", className: "p-2", children: "Draft" }),
        /* @__PURE__ */ jsx2("th", { scope: "col", className: "p-2", children: "Where" }),
        /* @__PURE__ */ jsx2("th", { scope: "col", className: "p-2", children: "State" }),
        /* @__PURE__ */ jsx2("th", { scope: "col", className: "p-2", children: /* @__PURE__ */ jsx2("span", { className: "sr-only", children: "Open" }) })
      ] }) }),
      /* @__PURE__ */ jsx2("tbody", { children: data.drafts.map((d) => /* @__PURE__ */ jsxs2("tr", { className: "border-b border-border align-top", children: [
        /* @__PURE__ */ jsxs2("td", { className: "p-2", children: [
          /* @__PURE__ */ jsx2("div", { className: "font-medium", children: d.title }),
          /* @__PURE__ */ jsx2("div", { className: "text-xs text-muted", children: d.first_line })
        ] }),
        /* @__PURE__ */ jsxs2("td", { className: "p-2 text-xs", children: [
          /* @__PURE__ */ jsx2("div", { children: d.area }),
          /* @__PURE__ */ jsx2("div", { className: "break-all text-muted", children: d.name })
        ] }),
        /* @__PURE__ */ jsxs2("td", { className: "p-2", children: [
          /* @__PURE__ */ jsx2(Badge2, { variant: d.state === "changed" ? "warn" : d.state === "approved" ? "ok" : "muted", children: DRAFT_STATE_LABELS[d.state] || d.state }),
          d.approved_on ? /* @__PURE__ */ jsxs2("div", { className: "text-xs text-muted", children: [
            "approved ",
            d.approved_on
          ] }) : null,
          d.sent_on ? /* @__PURE__ */ jsxs2("div", { className: "text-xs text-muted", children: [
            "sent ",
            d.sent_on,
            " (",
            CHANNEL_LABELS[d.channel] || d.channel,
            ")"
          ] }) : null,
          d.edited_after_sent ? /* @__PURE__ */ jsx2("div", { children: /* @__PURE__ */ jsx2(Badge2, { variant: "warn", children: "edited after it was sent" }) }) : null
        ] }),
        /* @__PURE__ */ jsx2("td", { className: "p-2", children: /* @__PURE__ */ jsx2("button", { type: "button", className: buttonClass, "aria-label": "Read " + d.title, onClick: () => void show(d.file), children: "Read" }) })
      ] }, d.file)) })
    ] }) }) : null,
    open ? /* @__PURE__ */ jsxs2("div", { className: "space-y-3 rounded-lg border border-border p-4", children: [
      draft ? /* @__PURE__ */ jsxs2(Fragment, { children: [
        /* @__PURE__ */ jsxs2("div", { className: "flex flex-wrap items-center justify-between gap-2", children: [
          /* @__PURE__ */ jsx2("h3", { className: "font-semibold", children: draft.title }),
          /* @__PURE__ */ jsx2(Badge2, { variant: "muted", children: DRAFT_STATE_LABELS[draft.state] || draft.state })
        ] }),
        /* @__PURE__ */ jsxs2("div", { className: "break-all text-xs text-muted", children: [
          draft.file,
          " \xB7 fingerprint ",
          draft.sha256.slice(0, 12)
        ] }),
        /* @__PURE__ */ jsx2("pre", { className: "max-h-96 overflow-auto whitespace-pre-wrap rounded-md border border-border p-3 text-sm", children: draft.text }),
        /* @__PURE__ */ jsxs2("div", { className: "flex flex-wrap items-center gap-2", children: [
          draft.state === "waiting" || draft.state === "changed" ? /* @__PURE__ */ jsx2("button", { type: "button", className: buttonClass, disabled: busy, onClick: () => void setMark("approved"), children: "Mark approved" }) : null,
          draft.state === "approved" ? /* @__PURE__ */ jsxs2(Fragment, { children: [
            /* @__PURE__ */ jsxs2("label", { className: "text-sm", children: [
              "Sent by ",
              /* @__PURE__ */ jsx2("select", { className: inputClass, value: channel, onChange: (e) => setChannel(e.target.value), children: CHANNELS.map((c) => /* @__PURE__ */ jsx2("option", { value: c, children: CHANNEL_LABELS[c] }, c)) })
            ] }),
            /* @__PURE__ */ jsx2("button", { type: "button", className: buttonClass, disabled: busy, onClick: () => void setMark("sent"), children: "I sent it: mark sent" })
          ] }) : null,
          /* @__PURE__ */ jsx2("button", { type: "button", className: buttonClass, onClick: () => setOpen(null), children: "Close" })
        ] })
      ] }) : /* @__PURE__ */ jsx2("p", { role: "status", className: "text-sm", children: viewText("draft", open) }),
      notice ? /* @__PURE__ */ jsx2("p", { role: "status", "aria-live": "polite", className: "text-sm", children: notice }) : null
    ] }) : null
  ] });
}
function CalendarView({ onSetup }) {
  const [days, setDays] = useState2(90);
  const { state, refresh } = useView("calendar", viewPath("calendar", { days }));
  const data = state.data;
  return /* @__PURE__ */ jsxs2("section", { "aria-label": "Calendar", className: "space-y-5", children: [
    /* @__PURE__ */ jsx2(Head, { title: "Calendar", view: "calendar", state, refresh, onSetup, children: /* @__PURE__ */ jsxs2("label", { className: "text-sm", children: [
      "Window ",
      /* @__PURE__ */ jsx2("select", { className: inputClass, value: days, onChange: (e) => setDays(Number(e.target.value)), children: CALENDAR_WINDOWS.map((d) => /* @__PURE__ */ jsxs2("option", { value: d, children: [
        d,
        " days"
      ] }, d)) })
    ] }) }),
    data ? /* @__PURE__ */ jsx2("div", { className: "space-y-3", children: byDate(data.items).map((group) => /* @__PURE__ */ jsxs2("div", { className: "rounded-lg border border-border p-3", children: [
      /* @__PURE__ */ jsx2("div", { className: "font-mono text-sm font-semibold", children: group.date }),
      /* @__PURE__ */ jsx2("ul", { className: "mt-1 space-y-1 text-sm", children: group.items.map((item, i) => /* @__PURE__ */ jsxs2("li", { className: "flex flex-wrap items-center gap-2", children: [
        /* @__PURE__ */ jsxs2(Badge2, { variant: item.overdue ? "warn" : "muted", children: [
          KIND_LABELS[item.kind] || item.kind,
          item.overdue ? ", overdue" : ""
        ] }),
        /* @__PURE__ */ jsx2("span", { children: item.what }),
        item.rule ? /* @__PURE__ */ jsxs2("span", { className: "text-xs text-muted", children: [
          "rule ",
          item.rule
        ] }) : null,
        /* @__PURE__ */ jsx2("span", { className: "break-all text-xs text-muted", children: item.file })
      ] }, i)) })
    ] }, group.date)) }) : null
  ] });
}
function LibraryView({ onSetup }) {
  const { state, refresh } = useView("library", viewPath("library"));
  const data = state.data;
  return /* @__PURE__ */ jsxs2("section", { "aria-label": "Library viewer", className: "space-y-5", children: [
    /* @__PURE__ */ jsx2(Head, { title: "Library", view: "library", state, refresh, onSetup }),
    data?.source_note ? /* @__PURE__ */ jsx2("p", { className: "text-sm font-medium", role: "note", children: data.source_note }) : null,
    data?.business_folder ? /* @__PURE__ */ jsx2("p", { className: "text-xs text-muted", children: data.business_folder }) : null,
    data ? /* @__PURE__ */ jsx2("p", { className: "text-xs text-muted", children: data.check_note }) : null,
    data?.entries?.length ? /* @__PURE__ */ jsx2("div", { className: "overflow-x-auto", children: /* @__PURE__ */ jsxs2("table", { className: "w-full text-left text-sm", children: [
      /* @__PURE__ */ jsx2("caption", { className: "sr-only", children: "Rules library entries" }),
      /* @__PURE__ */ jsx2("thead", { children: /* @__PURE__ */ jsxs2("tr", { className: "border-b border-border text-xs text-muted", children: [
        /* @__PURE__ */ jsx2("th", { scope: "col", className: "p-2", children: "Entry" }),
        /* @__PURE__ */ jsx2("th", { scope: "col", className: "p-2", children: "Status" }),
        /* @__PURE__ */ jsx2("th", { scope: "col", className: "p-2", children: "Checked" }),
        /* @__PURE__ */ jsx2("th", { scope: "col", className: "p-2", children: "Next check" }),
        /* @__PURE__ */ jsx2("th", { scope: "col", className: "p-2", children: "Link health" }),
        /* @__PURE__ */ jsx2("th", { scope: "col", className: "p-2", children: "Official" })
      ] }) }),
      /* @__PURE__ */ jsx2("tbody", { children: data.entries.map((e) => /* @__PURE__ */ jsxs2("tr", { className: "border-b border-border align-top", children: [
        /* @__PURE__ */ jsxs2("td", { className: "p-2", children: [
          /* @__PURE__ */ jsx2("div", { className: "font-mono text-xs", children: e.id }),
          /* @__PURE__ */ jsxs2("div", { className: "text-xs text-muted", children: [
            e.layer,
            " \xB7 ",
            e.topic
          ] }),
          /* @__PURE__ */ jsxs2("details", { className: "text-xs", children: [
            /* @__PURE__ */ jsx2("summary", { className: "cursor-pointer", children: "Rule" }),
            /* @__PURE__ */ jsx2("p", { className: "mt-1", children: e.rule }),
            e.ask_a_professional ? /* @__PURE__ */ jsxs2("p", { className: "mt-1 text-muted", children: [
              "Ask a professional: ",
              e.ask_a_professional
            ] }) : null
          ] })
        ] }),
        /* @__PURE__ */ jsx2("td", { className: "p-2 text-xs", children: e.status }),
        /* @__PURE__ */ jsx2("td", { className: "p-2 font-mono text-xs", children: e.checked || "never" }),
        /* @__PURE__ */ jsx2("td", { className: "p-2 font-mono text-xs", children: e.next_check || "none" }),
        /* @__PURE__ */ jsxs2("td", { className: "p-2", children: [
          /* @__PURE__ */ jsx2(Badge2, { variant: healthVariant(e.health), children: HEALTH_LABELS[e.health] || e.health }),
          /* @__PURE__ */ jsx2("div", { className: "text-xs text-muted", children: e.health_text })
        ] }),
        /* @__PURE__ */ jsxs2("td", { className: "p-2 text-xs", children: [
          e.official.length ? e.official.map((u) => /* @__PURE__ */ jsx2("div", { children: linkHref(u) ? /* @__PURE__ */ jsx2("a", { className: "break-all underline", href: linkHref(u), target: "_blank", rel: "noopener noreferrer", children: u }) : /* @__PURE__ */ jsx2("span", { className: "break-all", children: u }) }, u)) : "none",
          e.to_verify ? /* @__PURE__ */ jsxs2("div", { className: "text-muted", children: [
            e.to_verify,
            " to verify"
          ] }) : null
        ] })
      ] }, e.file)) })
    ] }) }) : null,
    data?.watch_list?.rows?.length ? /* @__PURE__ */ jsxs2("div", { children: [
      /* @__PURE__ */ jsx2("h3", { className: "text-lg font-semibold", children: "Watch list" }),
      /* @__PURE__ */ jsx2("div", { className: "overflow-x-auto", children: /* @__PURE__ */ jsxs2("table", { className: "w-full text-left text-xs", children: [
        /* @__PURE__ */ jsx2("thead", { children: /* @__PURE__ */ jsx2("tr", { className: "border-b border-border text-muted", children: data.watch_list.header.map((h, i) => /* @__PURE__ */ jsx2("th", { scope: "col", className: "p-2", children: h }, i)) }) }),
        /* @__PURE__ */ jsx2("tbody", { children: data.watch_list.rows.map((row, i) => /* @__PURE__ */ jsx2("tr", { className: "border-b border-border align-top", children: row.map((cell, j) => /* @__PURE__ */ jsx2("td", { className: "p-2", children: cell }, j)) }, i)) })
      ] }) })
    ] }) : null
  ] });
}

// src/VentureViews.tsx
import { useCallback as useCallback3, useEffect as useEffect3, useState as useState3 } from "react";
import { useAppApi as useAppApi3, useChatLauncher as useChatLauncher3 } from "@kirocrew/app-sdk";
import { Badge as Badge3 } from "@kirocrew/app-sdk/ui";
import { jsx as jsx3, jsxs as jsxs3 } from "react/jsx-runtime";
var buttonClass2 = "rounded-lg border border-border px-3 py-2 hover:bg-bg-hover disabled:opacity-50 text-sm";
var miniButtonClass = "rounded border border-border px-2 py-1 hover:bg-bg-hover text-xs";
var cardClass = "rounded-lg border border-border p-4 space-y-2";
function useVentureFetch(path) {
  const api = useAppApi3();
  const [data, setData] = useState3(null);
  const [loading, setLoading] = useState3(false);
  const [error, setError] = useState3(null);
  const [rev, setRev] = useState3(0);
  const refresh = useCallback3(() => setRev((v) => v + 1), []);
  useEffect3(() => {
    if (!path) {
      setData(null);
      return;
    }
    const abort = new AbortController();
    setLoading(true);
    setError(null);
    (async () => {
      try {
        const res = await api.raw(path, { method: "GET", signal: abort.signal, cache: "no-store" });
        const body = JSON.parse(await res.text() || "{}");
        if (!res.ok) throw new Error(body.reason || body.error || `HTTP ${res.status}`);
        if (!abort.signal.aborted) setData(body);
      } catch (e) {
        if (!abort.signal.aborted) setError(e instanceof Error ? e.message : "Read failed");
      } finally {
        if (!abort.signal.aborted) setLoading(false);
      }
    })();
    return () => abort.abort();
  }, [api, path, rev]);
  return { data, loading, error, refresh };
}
function VentureBar({ slug, onSelect, onSetup }) {
  const { data, loading, error, refresh } = useVentureFetch(VENTURES_PATH);
  const ventures = data?.ventures || [];
  useEffect3(() => {
    if (ventures.length && !ventures.some((v) => v.slug === slug)) {
      onSelect(ventures[0].slug);
    }
  }, [ventures, slug, onSelect]);
  return /* @__PURE__ */ jsxs3("div", { className: "rounded-lg border border-border p-3 space-y-2", children: [
    /* @__PURE__ */ jsxs3("div", { className: "flex flex-wrap items-center justify-between gap-2", children: [
      /* @__PURE__ */ jsxs3("div", { className: "text-sm font-semibold", children: [
        "Ventures (",
        ventures.length,
        ")"
      ] }),
      /* @__PURE__ */ jsxs3("div", { className: "flex gap-2", children: [
        /* @__PURE__ */ jsx3("button", { type: "button", className: buttonClass2, onClick: refresh, children: "Refresh" }),
        data?.status === "unconfigured" ? /* @__PURE__ */ jsx3("button", { type: "button", className: buttonClass2, onClick: onSetup, children: "Workspace setup" }) : null
      ] })
    ] }),
    loading ? /* @__PURE__ */ jsx3("div", { role: "status", "aria-live": "polite", className: "text-xs text-muted", children: "Reading ~/Business/Ventures/..." }) : null,
    error ? /* @__PURE__ */ jsx3("div", { role: "status", "aria-live": "polite", className: "text-xs text-danger", children: error }) : null,
    data?.reason ? /* @__PURE__ */ jsx3("div", { role: "status", "aria-live": "polite", className: "text-xs text-muted", children: data.reason }) : null,
    data?.truncated ? /* @__PURE__ */ jsx3("div", { role: "status", className: "text-xs text-muted", children: "Showing first 100 items (list truncated)." }) : null,
    /* @__PURE__ */ jsx3("div", { className: "flex flex-wrap gap-2", children: ventures.map((v) => /* @__PURE__ */ jsxs3(
      "button",
      {
        type: "button",
        onClick: () => onSelect(v.slug),
        className: buttonClass2 + (v.slug === slug ? " border-accent bg-bg-hover font-semibold text-accent" : ""),
        children: [
          v.name || v.slug,
          v.open_blockers ? /* @__PURE__ */ jsxs3("span", { className: "ml-2 text-xs text-danger", children: [
            "(",
            v.open_blockers,
            " blockers)"
          ] }) : null,
          v.pending_decisions ? /* @__PURE__ */ jsxs3("span", { className: "ml-1 text-xs text-muted", children: [
            "\xB7 ",
            v.pending_decisions,
            " Q"
          ] }) : null
        ]
      },
      v.slug
    )) }),
    /* @__PURE__ */ jsx3("div", { className: "text-xs text-muted", children: FILES_NOTE })
  ] });
}
function VentureCommandView({ slug, onSelect, onSetup }) {
  const { openChat } = useChatLauncher3();
  const path = slug ? ventureViewPath("command", slug) : null;
  const { data, loading, error, refresh } = useVentureFetch(path);
  const v = data?.venture || {};
  const st = data?.latest_status || {};
  const apps = data?.apps || [];
  const milestones = data?.milestones || [];
  const blockers = data?.blockers || [];
  const decisions = data?.decisions || [];
  const ventureName = v.name || slug;
  const openVentureConductor = (prompt) => openChat({ agent: "venture-control-conductor", folder: "Venture/Conductor", prompt });
  const openConductorMode = (prompt) => openChat({ agent: "kirocrew-conductor", prompt });
  return /* @__PURE__ */ jsxs3("section", { "aria-label": "Venture command", className: "space-y-4", children: [
    /* @__PURE__ */ jsxs3("div", { className: "flex flex-wrap items-center justify-between gap-2", children: [
      /* @__PURE__ */ jsx3("h2", { className: "text-xl font-semibold", children: "Venture Command" }),
      /* @__PURE__ */ jsxs3("div", { className: "flex flex-wrap gap-2", children: [
        /* @__PURE__ */ jsx3("button", { type: "button", className: buttonClass2, onClick: () => openVentureConductor(
          `Review venture "${ventureName}" (~/Business/Ventures/${slug}/). Status: ${st.summary || v.summary || "unknown"}. Help me resolve its ${blockers.length} blockers and ${decisions.filter((d) => d.status === "waiting").length} waiting decisions.`
        ), children: "Ask Venture Conductor" }),
        /* @__PURE__ */ jsx3("button", { type: "button", className: buttonClass2, onClick: () => openConductorMode(
          `Work on venture "${ventureName}" (~/Business/Ventures/${slug}/). Current status: ${st.summary || v.summary || "unknown"}. Propose the next concrete steps across Venture and SWE and ask before any external or irreversible action.`
        ), children: "Open in Conductor Mode" }),
        /* @__PURE__ */ jsx3("button", { type: "button", className: buttonClass2, onClick: refresh, children: "Reload" })
      ] })
    ] }),
    /* @__PURE__ */ jsx3(VentureBar, { slug, onSelect, onSetup }),
    loading ? /* @__PURE__ */ jsx3("div", { role: "status", "aria-live": "polite", className: "text-sm text-muted", children: "Loading venture command..." }) : null,
    error ? /* @__PURE__ */ jsx3("div", { role: "status", "aria-live": "polite", className: "text-sm text-danger", children: error }) : null,
    data?.truncated ? /* @__PURE__ */ jsx3("div", { role: "status", className: "text-xs text-muted", children: "Showing first 100 items per list (truncated)." }) : null,
    data && data.status === "live" ? /* @__PURE__ */ jsxs3("div", { className: "grid gap-4 md:grid-cols-2", children: [
      /* @__PURE__ */ jsxs3("div", { className: cardClass, children: [
        /* @__PURE__ */ jsxs3("div", { className: "flex items-center justify-between", children: [
          /* @__PURE__ */ jsx3("h3", { className: "font-semibold", children: ventureName }),
          /* @__PURE__ */ jsx3(Badge3, { variant: v.status === "active" ? "ok" : "muted", children: v.status || "unknown" })
        ] }),
        /* @__PURE__ */ jsx3("p", { className: "text-sm", children: st.summary || v.summary || "unknown" }),
        /* @__PURE__ */ jsxs3("div", { className: "text-xs text-muted", children: [
          "Last updated: ",
          st.last_updated || v.updated_at || "unknown"
        ] })
      ] }),
      /* @__PURE__ */ jsxs3("div", { className: cardClass, children: [
        /* @__PURE__ */ jsxs3("h3", { className: "font-semibold", children: [
          "Pending Questions & Decisions (",
          decisions.filter((d) => d.status === "waiting").length,
          " waiting / ",
          decisions.length,
          " total)"
        ] }),
        decisions.length ? /* @__PURE__ */ jsx3("ul", { className: "space-y-2 text-sm", children: decisions.map((d, i) => /* @__PURE__ */ jsxs3("li", { className: "flex flex-wrap items-center justify-between gap-2 border-b border-border pb-1 last:border-0", children: [
          /* @__PURE__ */ jsxs3("div", { children: [
            /* @__PURE__ */ jsx3(Badge3, { variant: d.status === "waiting" ? "warn" : "ok", children: d.status || "unknown" }),
            " ",
            /* @__PURE__ */ jsx3("span", { children: d.question })
          ] }),
          /* @__PURE__ */ jsx3("button", { type: "button", className: miniButtonClass, onClick: () => openVentureConductor(
            `For venture "${ventureName}" (${slug}), help me decide on: "${d.question}". Update ~/Business/Ventures/${slug}/decisions.json once I confirm.`
          ), children: "Decide in chat" })
        ] }, d.id || i)) }) : /* @__PURE__ */ jsx3("div", { className: "text-sm text-muted", children: "No pending questions." })
      ] }),
      /* @__PURE__ */ jsxs3("div", { className: cardClass, children: [
        /* @__PURE__ */ jsxs3("h3", { className: "font-semibold", children: [
          "Apps & Projects (",
          apps.length,
          ")"
        ] }),
        apps.length ? /* @__PURE__ */ jsx3("ul", { className: "space-y-2 text-sm", children: apps.map((a, i) => /* @__PURE__ */ jsxs3("li", { className: "rounded border border-border p-2 space-y-1", children: [
          /* @__PURE__ */ jsxs3("div", { className: "flex flex-wrap items-center justify-between gap-2", children: [
            /* @__PURE__ */ jsx3("span", { className: "font-medium", children: a.name || a.slug }),
            /* @__PURE__ */ jsxs3("div", { className: "flex items-center gap-2", children: [
              /* @__PURE__ */ jsx3(Badge3, { variant: "muted", children: a.stage || "unknown" }),
              /* @__PURE__ */ jsx3("button", { type: "button", className: miniButtonClass, onClick: () => openConductorMode(
                `Work on app "${a.name || a.slug}" (platform: ${a.platform || "unknown"}, stage: ${a.stage || "unknown"}) under venture "${ventureName}". Next step: ${a.next_step || "review status"}.${a.blocker ? " Blocker: " + a.blocker : ""}`
              ), children: "Open in Conductor" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs3("div", { className: "text-xs text-muted", children: [
            "Platform: ",
            a.platform || "unknown",
            " \xB7 Next: ",
            a.next_step || "unknown"
          ] }),
          a.privacy_manifest ? /* @__PURE__ */ jsxs3("div", { className: "text-xs text-muted", children: [
            "PrivacyInfo: ",
            a.privacy_manifest,
            " \xB7 TestFlight: ",
            a.testflight || "unknown"
          ] }) : null,
          a.blocker ? /* @__PURE__ */ jsxs3("div", { className: "text-xs text-danger", children: [
            "Blocker: ",
            a.blocker
          ] }) : null
        ] }, a.slug || i)) }) : /* @__PURE__ */ jsx3("div", { className: "text-sm text-muted", children: "No app projects tracked in this venture yet." })
      ] }),
      /* @__PURE__ */ jsxs3("div", { className: cardClass, children: [
        /* @__PURE__ */ jsxs3("h3", { className: "font-semibold", children: [
          "Blockers & Missing Steps (",
          blockers.length,
          ")"
        ] }),
        blockers.length ? /* @__PURE__ */ jsx3("ul", { className: "space-y-2 text-sm", children: blockers.map((b, i) => /* @__PURE__ */ jsxs3("li", { className: "rounded border border-border p-2 space-y-1", children: [
          /* @__PURE__ */ jsxs3("div", { className: "flex flex-wrap items-center justify-between gap-2", children: [
            /* @__PURE__ */ jsx3("span", { className: "font-medium", children: b.title }),
            /* @__PURE__ */ jsxs3("div", { className: "flex items-center gap-2", children: [
              /* @__PURE__ */ jsx3(Badge3, { variant: b.severity === "high" ? "warn" : "muted", children: b.severity || "unknown" }),
              /* @__PURE__ */ jsx3("button", { type: "button", className: miniButtonClass, onClick: () => openConductorMode(
                `Help resolve blocker "${b.title}" for venture "${ventureName}" (${slug}).${Array.isArray(b.missing_steps) && b.missing_steps.length ? " Missing steps: " + b.missing_steps.join("; ") : ""}`
              ), children: "Resolve in chat" })
            ] })
          ] }),
          Array.isArray(b.missing_steps) && b.missing_steps.length ? /* @__PURE__ */ jsx3("ul", { className: "list-disc pl-4 text-xs text-muted", children: b.missing_steps.map((s, j) => /* @__PURE__ */ jsx3("li", { children: s }, j)) }) : null
        ] }, b.id || i)) }) : /* @__PURE__ */ jsx3("div", { className: "text-sm text-muted", children: "No blockers listed." })
      ] }),
      /* @__PURE__ */ jsxs3("div", { className: cardClass + " md:col-span-2", style: { gridColumn: "1 / -1" }, children: [
        /* @__PURE__ */ jsxs3("h3", { className: "font-semibold", children: [
          "Milestones (",
          milestones.length,
          ")"
        ] }),
        milestones.length ? /* @__PURE__ */ jsx3("div", { className: "overflow-x-auto", children: /* @__PURE__ */ jsxs3("table", { className: "w-full text-left text-sm", children: [
          /* @__PURE__ */ jsx3("thead", { children: /* @__PURE__ */ jsxs3("tr", { className: "border-b border-border text-xs text-muted", children: [
            /* @__PURE__ */ jsx3("th", { className: "p-2", children: "Milestone" }),
            /* @__PURE__ */ jsx3("th", { className: "p-2", children: "Target" }),
            /* @__PURE__ */ jsx3("th", { className: "p-2", children: "Status" }),
            /* @__PURE__ */ jsx3("th", { className: "p-2", children: "Evidence" })
          ] }) }),
          /* @__PURE__ */ jsx3("tbody", { children: milestones.map((m, i) => /* @__PURE__ */ jsxs3("tr", { className: "border-b border-border", children: [
            /* @__PURE__ */ jsx3("td", { className: "p-2", children: m.title }),
            /* @__PURE__ */ jsx3("td", { className: "p-2 text-xs text-muted", children: m.target || "unknown" }),
            /* @__PURE__ */ jsx3("td", { className: "p-2", children: /* @__PURE__ */ jsx3(Badge3, { variant: m.status === "done" ? "ok" : "muted", children: m.status || "unknown" }) }),
            /* @__PURE__ */ jsx3("td", { className: "p-2 text-xs text-muted", children: m.evidence || "\u2014" })
          ] }, m.id || i)) })
        ] }) }) : /* @__PURE__ */ jsx3("div", { className: "text-sm text-muted", children: "No milestones yet." })
      ] })
    ] }) : null
  ] });
}
function VentureGrowthView({ slug, onSelect, onSetup }) {
  const { openChat } = useChatLauncher3();
  const path = slug ? ventureViewPath("growth", slug) : null;
  const { data, loading, error, refresh } = useVentureFetch(path);
  const channels = data?.channels || [];
  return /* @__PURE__ */ jsxs3("section", { "aria-label": "Growth and presence", className: "space-y-4", children: [
    /* @__PURE__ */ jsxs3("div", { className: "flex flex-wrap items-center justify-between gap-2", children: [
      /* @__PURE__ */ jsx3("h2", { className: "text-xl font-semibold", children: "Online Presence & Growth" }),
      /* @__PURE__ */ jsxs3("div", { className: "flex flex-wrap items-center gap-2", children: [
        /* @__PURE__ */ jsxs3(Badge3, { variant: "muted", children: [
          "Live telemetry: ",
          data?.telemetry_status || "unknown"
        ] }),
        /* @__PURE__ */ jsx3("button", { type: "button", className: buttonClass2, onClick: () => openChat({
          agent: "venture-control-conductor",
          folder: "Venture/Conductor",
          prompt: `Review growth channels for venture "${slug}" (~/Business/Ventures/${slug}/growth.json) and draft the next high-leverage action for LinkedIn, Hugging Face, GitHub OSS, or luismachado.dev (drafts only; ask before anything public).`
        }), children: "Plan growth in chat" }),
        /* @__PURE__ */ jsx3("button", { type: "button", className: buttonClass2, onClick: refresh, children: "Reload" })
      ] })
    ] }),
    /* @__PURE__ */ jsx3(VentureBar, { slug, onSelect, onSetup }),
    loading ? /* @__PURE__ */ jsx3("div", { role: "status", "aria-live": "polite", className: "text-sm text-muted", children: "Loading growth channels..." }) : null,
    error ? /* @__PURE__ */ jsx3("div", { role: "status", "aria-live": "polite", className: "text-sm text-danger", children: error }) : null,
    /* @__PURE__ */ jsx3("div", { className: "grid gap-4 md:grid-cols-2", children: channels.map((c, i) => /* @__PURE__ */ jsxs3("div", { className: cardClass, children: [
      /* @__PURE__ */ jsxs3("div", { className: "flex items-center justify-between", children: [
        /* @__PURE__ */ jsx3("h3", { className: "font-semibold", children: c.channel }),
        /* @__PURE__ */ jsx3(Badge3, { variant: c.status === "active" ? "ok" : "muted", children: c.status || "unknown" })
      ] }),
      /* @__PURE__ */ jsx3("p", { className: "text-sm", children: c.goal || "unknown" }),
      /* @__PURE__ */ jsxs3("div", { className: "text-xs text-muted", children: [
        "Snapshot: ",
        c.metric || "unknown"
      ] }),
      /* @__PURE__ */ jsxs3("div", { className: "text-xs", children: [
        "Next: ",
        c.next_action || "unknown"
      ] })
    ] }, c.channel || i)) }),
    !loading && data && !channels.length ? /* @__PURE__ */ jsxs3("div", { role: "status", className: "text-sm text-muted", children: [
      "No growth channels configured for ",
      slug,
      "."
    ] }) : null
  ] });
}
function VentureComputeView({ slug, onSelect, onSetup }) {
  const { openChat } = useChatLauncher3();
  const path = slug ? ventureViewPath("compute", slug) : null;
  const { data, loading, error, refresh } = useVentureFetch(path);
  const local = data?.local || {};
  const cloud = data?.cloud || [];
  return /* @__PURE__ */ jsxs3("section", { "aria-label": "Compute and quotas", className: "space-y-4", children: [
    /* @__PURE__ */ jsxs3("div", { className: "flex flex-wrap items-center justify-between gap-2", children: [
      /* @__PURE__ */ jsx3("h2", { className: "text-xl font-semibold", children: "Compute & Quota Budgets" }),
      /* @__PURE__ */ jsxs3("div", { className: "flex flex-wrap items-center gap-2", children: [
        /* @__PURE__ */ jsxs3(Badge3, { variant: "muted", children: [
          "Live host telemetry: ",
          data?.telemetry_status || "unknown"
        ] }),
        /* @__PURE__ */ jsx3("button", { type: "button", className: buttonClass2, onClick: () => openChat({
          agent: "kirocrew-conductor",
          prompt: `Review compute & quota allocation for venture "${slug}" (~/Business/Ventures/${slug}/compute-budget.json) and suggest which tasks should run on local oMLX vs cloud IDE quotas.`
        }), children: "Optimize in Conductor" }),
        /* @__PURE__ */ jsx3("button", { type: "button", className: buttonClass2, onClick: refresh, children: "Reload" })
      ] })
    ] }),
    /* @__PURE__ */ jsx3(VentureBar, { slug, onSelect, onSetup }),
    loading ? /* @__PURE__ */ jsx3("div", { role: "status", "aria-live": "polite", className: "text-sm text-muted", children: "Loading compute budgets..." }) : null,
    error ? /* @__PURE__ */ jsx3("div", { role: "status", "aria-live": "polite", className: "text-sm text-danger", children: error }) : null,
    data ? /* @__PURE__ */ jsxs3("div", { className: "grid gap-4 md:grid-cols-2", children: [
      /* @__PURE__ */ jsxs3("div", { className: cardClass, children: [
        /* @__PURE__ */ jsxs3("div", { className: "flex items-center justify-between", children: [
          /* @__PURE__ */ jsxs3("h3", { className: "font-semibold", children: [
            "Local Compute (",
            data.period || "unknown",
            ")"
          ] }),
          /* @__PURE__ */ jsx3(Badge3, { variant: "muted", children: "Budget file" })
        ] }),
        /* @__PURE__ */ jsxs3("div", { className: "text-sm", children: [
          "Provider: ",
          local.provider || "unknown"
        ] }),
        /* @__PURE__ */ jsxs3("div", { className: "text-sm", children: [
          "Budgeted hours: ",
          local.allocated_hours ?? "unknown"
        ] }),
        /* @__PURE__ */ jsxs3("div", { className: "text-xs text-muted", children: [
          "Live host telemetry: ",
          data.telemetry_status || "unknown"
        ] }),
        local.note ? /* @__PURE__ */ jsx3("div", { className: "text-xs text-muted", children: local.note }) : null
      ] }),
      /* @__PURE__ */ jsxs3("div", { className: cardClass, children: [
        /* @__PURE__ */ jsxs3("div", { className: "flex items-center justify-between", children: [
          /* @__PURE__ */ jsxs3("h3", { className: "font-semibold", children: [
            "Cloud / IDE Quotas (",
            data.period || "unknown",
            ")"
          ] }),
          /* @__PURE__ */ jsx3(Badge3, { variant: "muted", children: "Budget file" })
        ] }),
        cloud.length ? /* @__PURE__ */ jsx3("ul", { className: "space-y-2 text-sm", children: cloud.map((c, i) => /* @__PURE__ */ jsxs3("li", { className: "border-b border-border pb-1 last:border-0", children: [
          /* @__PURE__ */ jsxs3("div", { className: "font-medium", children: [
            c.provider,
            ": ",
            c.allocated ?? "unknown",
            " ",
            c.unit || "",
            " (budgeted)"
          ] }),
          /* @__PURE__ */ jsxs3("div", { className: "text-xs text-muted", children: [
            "Live telemetry: ",
            data.telemetry_status || "unknown",
            c.note ? " \xB7 " + c.note : ""
          ] })
        ] }, c.provider || i)) }) : /* @__PURE__ */ jsx3("div", { role: "status", className: "text-sm text-muted", children: "No cloud quotas configured." })
      ] })
    ] }) : null
  ] });
}

// src/native-records.mjs
function readback(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) throw new Error("Invalid native response");
  const allowed = /* @__PURE__ */ new Set(["live", "empty", "unavailable", "unconfigured"]);
  if (!allowed.has(value.status)) throw new Error("Missing native readback status");
  if (value.status === "live" || value.status === "empty") {
    if (!Array.isArray(value.items)) throw new Error("Native response is missing items");
    if (value.status === "empty" !== (value.items.length === 0)) throw new Error("Contradictory native result");
    if (typeof value.origin !== "string" || !value.origin || typeof value.observed_at !== "string" || !Number.isFinite(Date.parse(value.observed_at))) throw new Error("Missing native provenance");
  } else if (value.items !== null) throw new Error("Unavailable data must not be represented as an empty success");
  return value;
}
function artifactHref(slug) {
  if (typeof slug !== "string" || !/^[a-z0-9][a-z0-9-]{0,199}$/.test(slug)) throw new Error("Invalid artifact identity");
  return "/artifacts/" + encodeURIComponent(slug);
}
function recordPath(path, fields = {}) {
  const permitted = /* @__PURE__ */ new Set(["artifacts", "tasks", "sources", "knowledge"]);
  if (!permitted.has(path)) throw new Error("Unknown native record view");
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(fields)) if (v !== null && v !== void 0 && v !== "") {
    if (typeof v !== "string" || v.length > 512 || /[\x00-\x1f]/.test(v)) throw new Error("Invalid scope value");
    q.set(k, v);
  }
  return "/api/apps/venture-control/records/" + path + (q.size ? "?" + q.toString() : "");
}
function parseBody(status, text) {
  if (typeof text !== "string" || !text.trim()) throw new Error(`HTTP ${status}: empty response`);
  try {
    return JSON.parse(text);
  } catch {
    throw new Error(`HTTP ${status}: ${text.trim().slice(0, 200)}`);
  }
}
function failure(ok, status, value, expected) {
  if (ok && value && typeof value === "object" && value.status === expected) return null;
  return value && typeof value === "object" && typeof value.error === "string" && value.error ? value.error : `HTTP ${status}`;
}

// src/App.tsx
import { Fragment as Fragment2, jsx as jsx4, jsxs as jsxs4 } from "react/jsx-runtime";
var base = "/api/apps/venture-control";
var tabs = [
  { id: "overview", label: "Overview & agents" },
  { id: "command", label: "Command" },
  { id: "pipeline", label: "Pipeline" },
  { id: "approvals", label: "Approvals" },
  { id: "calendar", label: "Calendar" },
  { id: "library", label: "Library" },
  { id: "growth", label: "Growth" },
  { id: "compute", label: "Compute" },
  { id: "research", label: "Research" },
  { id: "finance", label: "Finance" },
  { id: "delivery", label: "Tasks & Artifacts" },
  { id: "setup", label: "Workspace setup" }
];
var inputClass2 = "mt-1 rounded-lg border border-border bg-bg px-3 py-2 text-text w-full";
var buttonClass3 = "rounded-lg border border-border px-3 py-2 hover:bg-bg-hover disabled:opacity-50";
var KNOWLEDGE_PAGE = 50;
function when(value) {
  if (typeof value !== "string" || !value) return "unknown";
  const date = new Date(value);
  return Number.isFinite(date.getTime()) ? date.toLocaleString() : value;
}
function hrefFor(slug) {
  try {
    return artifactHref(slug);
  } catch {
    return null;
  }
}
function useRead(path) {
  const api = useAppApi4(), generation = useRef3(0);
  const [result, setResult] = useState4(null), [error, setError] = useState4(null);
  const [loading, setLoading] = useState4(false), [revision, setRevision] = useState4(0);
  const refresh = useCallback4(() => setRevision((v) => v + 1), []);
  useEffect4(() => {
    const id = ++generation.current, abort = new AbortController();
    setResult(null);
    setError(null);
    setLoading(Boolean(path));
    if (path) (async () => {
      try {
        const response = await api.raw(path, { method: "GET", signal: abort.signal, cache: "no-store" });
        const body = parseBody(response.status, await response.text());
        if (body && body.status === "rejected") throw new Error(body.error || "Request rejected");
        const value = readback(body);
        if (id === generation.current && !abort.signal.aborted) setResult(value);
      } catch (e) {
        if (id === generation.current && !abort.signal.aborted) setError(e instanceof Error ? e.message : "The read failed");
      } finally {
        if (id === generation.current && !abort.signal.aborted) setLoading(false);
      }
    })();
    return () => {
      ++generation.current;
      abort.abort();
    };
  }, [api, path, revision]);
  return { result, error, loading, refresh };
}
function ReadStatus({ view, empty }) {
  const r = view.result;
  let text = "";
  if (view.loading) text = "Reading from KiroCrew\u2026";
  else if (view.error) text = /* @__PURE__ */ jsxs4("span", { className: "text-danger", children: [
    "Could not read: ",
    view.error
  ] });
  else if (r) {
    if (r.status === "unavailable") text = /* @__PURE__ */ jsxs4("span", { className: "text-danger", children: [
      "Not available: ",
      r.error || "KiroCrew did not answer"
    ] });
    else if (r.status === "unconfigured") text = r.reason || "Not set up yet.";
    else if (r.status === "empty") text = empty;
    else {
      const shown = r.items?.length ?? 0;
      text = typeof r.total === "number" && r.total > shown ? `${r.total} in all, ${shown} shown here` : `${shown} found` + (r.truncated ? ", first page only" : "");
    }
  }
  return /* @__PURE__ */ jsxs4("div", { role: "status", "aria-live": "polite", className: "my-3 text-sm", children: [
    text,
    r?.observed_at && !view.loading ? /* @__PURE__ */ jsxs4("div", { className: "text-xs text-muted", children: [
      "Read at ",
      when(r.observed_at)
    ] }) : null
  ] });
}
function ArtifactTable({ view, empty, onOpen }) {
  const rows = view.result?.items || [];
  return /* @__PURE__ */ jsxs4(Fragment2, { children: [
    /* @__PURE__ */ jsx4(ReadStatus, { view, empty }),
    rows.length ? /* @__PURE__ */ jsx4("div", { className: "overflow-x-auto", children: /* @__PURE__ */ jsxs4("table", { className: "w-full text-left text-sm", children: [
      /* @__PURE__ */ jsx4("caption", { className: "sr-only", children: "Saved Artifacts" }),
      /* @__PURE__ */ jsx4("thead", { children: /* @__PURE__ */ jsxs4("tr", { className: "border-b border-border text-xs text-muted", children: [
        /* @__PURE__ */ jsx4("th", { scope: "col", className: "p-2", children: "Name" }),
        /* @__PURE__ */ jsx4("th", { scope: "col", className: "p-2", children: "Version" }),
        /* @__PURE__ */ jsx4("th", { scope: "col", className: "p-2", children: "Updated" })
      ] }) }),
      /* @__PURE__ */ jsx4("tbody", { children: rows.map((row) => /* @__PURE__ */ jsxs4("tr", { className: "border-b border-border align-top", children: [
        /* @__PURE__ */ jsxs4("td", { className: "p-2", children: [
          hrefFor(row.slug) ? /* @__PURE__ */ jsx4("a", { className: "underline", href: hrefFor(row.slug), children: row.name || row.slug }) : /* @__PURE__ */ jsx4("span", { children: row.name || row.slug }),
          onOpen && row.kind === "json" ? /* @__PURE__ */ jsx4("button", { type: "button", className: buttonClass3 + " ml-2", onClick: () => onOpen(row.slug), children: "Open scenario" }) : null,
          /* @__PURE__ */ jsx4("div", { className: "text-xs text-muted", children: row.description || "No description" })
        ] }),
        /* @__PURE__ */ jsx4("td", { className: "p-2", children: row.version ?? "unknown" }),
        /* @__PURE__ */ jsx4("td", { className: "whitespace-nowrap p-2", children: when(row.updated_at) })
      ] }, row.slug)) })
    ] }) }) : null
  ] });
}
function Intro({ children }) {
  return /* @__PURE__ */ jsx4("p", { className: "max-w-3xl text-sm text-muted", children });
}
function Research() {
  const [slugText, setSlugText] = useState4(""), [slug, setSlug] = useState4(""), [slugNote, setSlugNote] = useState4("");
  const [source, setSource] = useState4(""), [page, setPage] = useState4(1);
  const artifacts = useRead(recordPath("artifacts", { module: "research", include_slug: slug }));
  const sources = useRead(recordPath("sources"));
  const knowledge = useRead(source ? recordPath("knowledge", { source_id: source, page: String(page) }) : null);
  const total = knowledge.result?.total;
  const include = (e) => {
    e.preventDefault();
    const value = slugText.trim();
    if (value && !hrefFor(value)) {
      setSlugNote("That is not a valid Artifact name. Use lower-case letters, digits and dashes.");
      return;
    }
    setSlugNote("");
    setSlug(value);
  };
  return /* @__PURE__ */ jsxs4("section", { "aria-label": "Research", className: "space-y-5", children: [
    /* @__PURE__ */ jsx4("h2", { className: "text-xl font-semibold", children: "Research" }),
    /* @__PURE__ */ jsxs4(Intro, { children: [
      "Venture's research roles write their reports as files in your Business folder. This list shows the research Artifacts saved in KiroCrew with the ",
      /* @__PURE__ */ jsx4("code", { children: "venture:research" }),
      " tag. On this KiroCrew agents cannot save Artifacts, so these are the ones you saved. A tag only sorts records; it gives no one access."
    ] }),
    /* @__PURE__ */ jsxs4("form", { className: "flex flex-wrap items-end gap-2", onSubmit: include, children: [
      /* @__PURE__ */ jsxs4("label", { className: "min-w-48 flex-1 text-sm", children: [
        "Also show one Artifact by its exact name",
        /* @__PURE__ */ jsx4("input", { className: inputClass2, value: slugText, onChange: (e) => setSlugText(e.target.value), placeholder: "for example market-scan-2026-11", maxLength: 200 })
      ] }),
      /* @__PURE__ */ jsx4("button", { className: buttonClass3, type: "submit", children: "Show it" }),
      /* @__PURE__ */ jsx4("button", { className: buttonClass3, type: "button", onClick: artifacts.refresh, children: "Refresh" })
    ] }),
    slugNote ? /* @__PURE__ */ jsx4("p", { role: "alert", className: "text-sm text-danger", children: slugNote }) : null,
    /* @__PURE__ */ jsx4(ArtifactTable, { view: artifacts, empty: "No research Artifacts are saved yet." }),
    /* @__PURE__ */ jsx4("hr", { className: "border-border" }),
    /* @__PURE__ */ jsx4("h3", { className: "text-lg font-semibold", children: "Knowledge sources" }),
    /* @__PURE__ */ jsx4(Intro, { children: "Pick one of your KiroCrew Knowledge sources to read its items here. You see what the owner sees: this does not show what an agent can find, and an item being in Knowledge does not mean anyone reviewed it." }),
    /* @__PURE__ */ jsx4(ReadStatus, { view: sources, empty: "You have no Knowledge sources yet." }),
    /* @__PURE__ */ jsxs4("label", { className: "block max-w-xl text-sm", children: [
      "Source",
      /* @__PURE__ */ jsxs4("select", { className: inputClass2, value: source, onChange: (e) => {
        setSource(e.target.value);
        setPage(1);
      }, children: [
        /* @__PURE__ */ jsx4("option", { value: "", children: "Choose a source" }),
        sources.result?.items?.map((row) => /* @__PURE__ */ jsxs4("option", { value: row.id, children: [
          row.name || row.id,
          " (",
          row.source_type || "unknown type",
          ")"
        ] }, row.id))
      ] })
    ] }),
    source ? /* @__PURE__ */ jsxs4(Fragment2, { children: [
      /* @__PURE__ */ jsx4(ReadStatus, { view: knowledge, empty: "This source has no items." }),
      /* @__PURE__ */ jsxs4("div", { className: "flex items-center gap-2 text-sm", children: [
        /* @__PURE__ */ jsx4("button", { type: "button", className: buttonClass3, disabled: page <= 1 || knowledge.loading, onClick: () => setPage((v) => v - 1), children: "Previous page" }),
        /* @__PURE__ */ jsxs4("span", { children: [
          "Page ",
          page,
          total != null ? ` of ${Math.max(1, Math.ceil(total / KNOWLEDGE_PAGE))}` : ""
        ] }),
        /* @__PURE__ */ jsx4("button", { type: "button", className: buttonClass3, disabled: knowledge.loading || total == null || page * KNOWLEDGE_PAGE >= total, onClick: () => setPage((v) => v + 1), children: "Next page" })
      ] }),
      /* @__PURE__ */ jsx4("div", { className: "space-y-3", children: knowledge.result?.items?.map((row) => /* @__PURE__ */ jsxs4("article", { className: "rounded-lg border border-border p-3", children: [
        /* @__PURE__ */ jsx4("h4", { className: "font-semibold", children: row.title || row.id }),
        /* @__PURE__ */ jsx4("p", { className: "whitespace-pre-wrap text-sm", children: row.summary || "No summary." }),
        /* @__PURE__ */ jsxs4("div", { className: "text-xs text-muted", children: [
          "Status: ",
          row.status || "unknown"
        ] })
      ] }, row.id)) })
    ] }) : null
  ] });
}
var MONEY_FIELDS = [["opening_cash", "Cash today"], ["monthly_revenue", "Revenue per month"], ["monthly_cost", "Costs per month"]];
function ScenarioResult({ saved }) {
  const s = saved.scenario;
  const link = hrefFor(saved.artifact?.slug);
  const cell = "p-2 text-right tabular-nums";
  return /* @__PURE__ */ jsxs4("div", { className: "space-y-3 overflow-x-auto rounded-lg border border-border p-4", children: [
    /* @__PURE__ */ jsxs4("h3", { className: "font-semibold", children: [
      s.inputs.name,
      ": forecast, not actuals"
    ] }),
    /* @__PURE__ */ jsxs4("dl", { className: "grid gap-3 text-sm sm:grid-cols-3", children: [
      /* @__PURE__ */ jsxs4("div", { children: [
        /* @__PURE__ */ jsx4("dt", { className: "text-xs text-muted", children: "Net per month" }),
        /* @__PURE__ */ jsxs4("dd", { className: "tabular-nums", children: [
          s.inputs.currency,
          " ",
          s.net_monthly
        ] })
      ] }),
      /* @__PURE__ */ jsxs4("div", { children: [
        /* @__PURE__ */ jsx4("dt", { className: "text-xs text-muted", children: "Runway" }),
        /* @__PURE__ */ jsx4("dd", { children: s.runway_months != null ? `${s.runway_months} months` : "Cash does not run out under these assumptions" })
      ] }),
      /* @__PURE__ */ jsxs4("div", { children: [
        /* @__PURE__ */ jsx4("dt", { className: "text-xs text-muted", children: "Saved as" }),
        /* @__PURE__ */ jsxs4("dd", { children: [
          link ? /* @__PURE__ */ jsx4("a", { className: "underline", href: link, children: saved.artifact.slug }) : saved.artifact?.slug,
          ", version ",
          saved.artifact?.version
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsxs4("p", { className: "text-xs text-muted", children: [
      "How it is worked out: ",
      s.formula
    ] }),
    /* @__PURE__ */ jsxs4("table", { className: "w-full text-sm", children: [
      /* @__PURE__ */ jsx4("caption", { className: "sr-only", children: "Cash by month" }),
      /* @__PURE__ */ jsx4("thead", { children: /* @__PURE__ */ jsxs4("tr", { className: "border-b border-border text-xs text-muted", children: [
        /* @__PURE__ */ jsx4("th", { scope: "col", className: "p-2 text-left", children: "Month" }),
        /* @__PURE__ */ jsx4("th", { scope: "col", className: cell, children: "Revenue" }),
        /* @__PURE__ */ jsx4("th", { scope: "col", className: cell, children: "Costs" }),
        /* @__PURE__ */ jsx4("th", { scope: "col", className: cell, children: "Cash" })
      ] }) }),
      /* @__PURE__ */ jsx4("tbody", { children: s.months.map((r) => /* @__PURE__ */ jsxs4("tr", { className: "border-b border-border", children: [
        /* @__PURE__ */ jsx4("td", { className: "p-2", children: r.month }),
        /* @__PURE__ */ jsx4("td", { className: cell, children: r.revenue }),
        /* @__PURE__ */ jsx4("td", { className: cell, children: r.cost }),
        /* @__PURE__ */ jsx4("td", { className: cell, children: r.cash })
      ] }, r.month)) })
    ] }),
    s.limitations.map((x) => /* @__PURE__ */ jsx4("p", { className: "text-xs text-muted", children: x }, x))
  ] });
}
function SubscriptionLedgerResult({ saved }) {
  const l = saved.ledger, cur = l.inputs.currency;
  return /* @__PURE__ */ jsxs4("div", { className: "space-y-3 rounded-lg border border-border p-4", children: [
    /* @__PURE__ */ jsx4("h3", { className: "font-semibold", children: l.inputs.name }),
    /* @__PURE__ */ jsxs4("p", { className: "text-xs text-muted", children: [
      l.classification,
      " \xB7 ",
      l.active_count,
      " active \xB7 ",
      l.limited_count,
      " limited \xB7 financial commitment authorized: no"
    ] }),
    /* @__PURE__ */ jsxs4("div", { className: "grid gap-2 text-sm sm:grid-cols-4", children: [
      /* @__PURE__ */ jsxs4("div", { className: "rounded border border-border p-2", children: [
        /* @__PURE__ */ jsx4("div", { className: "text-xs text-muted", children: "Monthly actual" }),
        /* @__PURE__ */ jsxs4("div", { className: "font-semibold", children: [
          cur,
          " ",
          l.monthly_actual_total
        ] })
      ] }),
      /* @__PURE__ */ jsxs4("div", { className: "rounded border border-border p-2", children: [
        /* @__PURE__ */ jsx4("div", { className: "text-xs text-muted", children: "Monthly standard" }),
        /* @__PURE__ */ jsxs4("div", { children: [
          cur,
          " ",
          l.monthly_standard_total
        ] })
      ] }),
      /* @__PURE__ */ jsxs4("div", { className: "rounded border border-border p-2", children: [
        /* @__PURE__ */ jsx4("div", { className: "text-xs text-muted", children: "Monthly savings" }),
        /* @__PURE__ */ jsxs4("div", { className: "font-semibold", children: [
          cur,
          " ",
          l.monthly_savings
        ] })
      ] }),
      /* @__PURE__ */ jsxs4("div", { className: "rounded border border-border p-2", children: [
        /* @__PURE__ */ jsx4("div", { className: "text-xs text-muted", children: "Annual actual" }),
        /* @__PURE__ */ jsxs4("div", { children: [
          cur,
          " ",
          l.annual_actual_total
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsxs4("table", { className: "w-full border-collapse text-left text-xs", children: [
      /* @__PURE__ */ jsx4("thead", { children: /* @__PURE__ */ jsxs4("tr", { className: "border-b border-border", children: [
        /* @__PURE__ */ jsx4("th", { className: "p-2", children: "Service" }),
        /* @__PURE__ */ jsx4("th", { className: "p-2", children: "Cycle" }),
        /* @__PURE__ */ jsx4("th", { className: "p-2", children: "Actual" }),
        /* @__PURE__ */ jsx4("th", { className: "p-2", children: "Monthly eq." }),
        /* @__PURE__ */ jsx4("th", { className: "p-2", children: "Status" }),
        /* @__PURE__ */ jsx4("th", { className: "p-2", children: "Discount / limit" }),
        /* @__PURE__ */ jsx4("th", { className: "p-2", children: "Renewal" })
      ] }) }),
      /* @__PURE__ */ jsx4("tbody", { children: l.items.map((it, i) => /* @__PURE__ */ jsxs4("tr", { className: "border-b border-border", children: [
        /* @__PURE__ */ jsx4("td", { className: "p-2 font-medium", children: it.service }),
        /* @__PURE__ */ jsx4("td", { className: "p-2", children: it.billing_cycle }),
        /* @__PURE__ */ jsxs4("td", { className: "p-2", children: [
          cur,
          " ",
          it.actual_cost
        ] }),
        /* @__PURE__ */ jsxs4("td", { className: "p-2", children: [
          cur,
          " ",
          it.monthly_actual
        ] }),
        /* @__PURE__ */ jsx4("td", { className: "p-2", children: it.status }),
        /* @__PURE__ */ jsx4("td", { className: "p-2", children: it.discount_note }),
        /* @__PURE__ */ jsx4("td", { className: "p-2", children: it.renewal_date })
      ] }, i)) })
    ] })
  ] });
}
var EMPTY_SUB_ITEM = { service: "", billing_cycle: "monthly", standard_cost: "0.00", actual_cost: "0.00", status: "active", discount_note: "", renewal_date: "" };
var STARTER_SUB_ITEMS = [
  { service: "AWS Route 53 Hosted Zone (luismachado.dev)", billing_cycle: "monthly", standard_cost: "0.50", actual_cost: "0.50", status: "active", discount_note: "fixed DNS zone", renewal_date: "monthly" },
  { service: "AWS Route 53 Domain (luismachado.dev)", billing_cycle: "annual", standard_cost: "17.00", actual_cost: "17.00", status: "active", discount_note: "auto-renew", renewal_date: "2027-12-03" },
  { service: "Google AI / Gemini Student Deal", billing_cycle: "monthly", standard_cost: "19.99", actual_cost: "0.00", status: "active", discount_note: "student discount (verify expiry)", renewal_date: "unknown" },
  { service: "Limited AI / IDE Subscription", billing_cycle: "monthly", standard_cost: "0.00", actual_cost: "0.00", status: "limited", discount_note: "limited tier \u2014 enter actual price", renewal_date: "unknown" }
];
function Finance() {
  const api = useAppApi4(), mounted = useRef3(true), operation = useRef3(0);
  const records = useRead(recordPath("artifacts", { module: "finance" }));
  const [fields, setFields] = useState4({ name: "", currency: "", opening_cash: "", monthly_revenue: "", monthly_cost: "", months: 12, assumptions: "", sources: "" });
  const [subName, setSubName] = useState4(""), [subCurrency, setSubCurrency] = useState4("USD"), [subNotes, setSubNotes] = useState4("");
  const [subItems, setSubItems] = useState4([{ ...EMPTY_SUB_ITEM }]);
  const [pending, setPending] = useState4(false), [notice, setNotice] = useState4(""), [scenario, setScenario] = useState4(null), [ledger, setLedger] = useState4(null);
  useEffect4(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      ++operation.current;
    };
  }, []);
  const change = (key, value) => setFields((v) => ({ ...v, [key]: value }));
  const lines = (text) => text.split("\n").map((x) => x.trim()).filter(Boolean);
  const updateSubItem = (idx, key, value) => setSubItems((list) => list.map((it, i) => i === idx ? { ...it, [key]: value } : it));
  const loadStarter = () => {
    setSubName("Infra & Subscriptions Ledger");
    setSubCurrency("USD");
    setSubNotes("Owner-entered draft; verify actual billing amounts in AWS & provider consoles.");
    setSubItems(STARTER_SUB_ITEMS.map((x) => ({ ...x })));
  };
  const submit = async (e) => {
    e.preventDefault();
    if (pending) return;
    const op = ++operation.current;
    setPending(true);
    setNotice("");
    setScenario(null);
    setLedger(null);
    try {
      const payload = { ...fields, currency: fields.currency.toUpperCase(), assumptions: lines(fields.assumptions), sources: lines(fields.sources) };
      const response = await api.raw(base + "/records/finance/scenarios", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      const saved = parseBody(response.status, await response.text());
      const problem = failure(response.ok, response.status, saved, "saved-and-read-back");
      if (mounted.current && op === operation.current) {
        if (problem) setNotice("Not saved: " + problem);
        else {
          setScenario(saved);
          setNotice("Saved and read back: " + saved.artifact.slug);
          records.refresh();
        }
      }
    } catch (e2) {
      if (mounted.current && op === operation.current) setNotice("Not confirmed: " + (e2 instanceof Error ? e2.message : "the save failed") + ". Check KiroCrew's Artifacts before you save again.");
    } finally {
      if (mounted.current && op === operation.current) setPending(false);
    }
  };
  const submitSubscriptions = async (e) => {
    e.preventDefault();
    if (pending) return;
    const op = ++operation.current;
    setPending(true);
    setNotice("");
    setScenario(null);
    setLedger(null);
    try {
      const payload = { name: subName, currency: subCurrency.toUpperCase(), items: subItems, notes: lines(subNotes) };
      const response = await api.raw(base + "/records/finance/subscriptions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      const saved = parseBody(response.status, await response.text());
      const problem = failure(response.ok, response.status, saved, "saved-and-read-back");
      if (mounted.current && op === operation.current) {
        if (problem) setNotice("Not saved: " + problem);
        else {
          setLedger(saved);
          setNotice("Saved and read back: " + saved.artifact.slug);
          records.refresh();
        }
      }
    } catch (e2) {
      if (mounted.current && op === operation.current) setNotice("Not confirmed: " + (e2 instanceof Error ? e2.message : "the save failed"));
    } finally {
      if (mounted.current && op === operation.current) setPending(false);
    }
  };
  const inspect = async (slug) => {
    if (pending) return;
    const op = ++operation.current;
    setNotice("Reading the latest version\u2026");
    setScenario(null);
    setLedger(null);
    try {
      const endpoint = slug.startsWith("venture-finance-subs-") ? "/records/finance/subscriptions/" : "/records/finance/scenarios/";
      const r = await api.raw(base + endpoint + encodeURIComponent(slug), { method: "GET" });
      const value = parseBody(r.status, await r.text());
      const problem = failure(r.ok, r.status, value, "live");
      if (mounted.current && op === operation.current) {
        if (problem) setNotice("Not read: " + problem);
        else {
          if (value?.ledger) setLedger(value);
          else setScenario(value);
          setNotice("Showing Artifact " + slug);
        }
      }
    } catch (e) {
      if (mounted.current && op === operation.current) setNotice(e instanceof Error ? e.message : "The read failed");
    }
  };
  return /* @__PURE__ */ jsxs4("section", { "aria-label": "Finance", className: "space-y-5", children: [
    /* @__PURE__ */ jsxs4("div", { className: "flex flex-wrap items-center justify-between gap-2", children: [
      /* @__PURE__ */ jsx4("h2", { className: "text-xl font-semibold", children: "Finance, costs & subscriptions" }),
      /* @__PURE__ */ jsx4("button", { type: "button", className: buttonClass3, onClick: records.refresh, children: "Refresh" })
    ] }),
    /* @__PURE__ */ jsx4(Intro, { children: "Cash-flow forecasts and recurring cost ledgers saved here are kept as versioned KiroCrew Artifacts. They are owner-entered records, not live bank feeds. Venture never connects to a bank, and never buys or pays for anything." }),
    /* @__PURE__ */ jsx4(ArtifactTable, { view: records, empty: "No finance artifacts are saved yet.", onOpen: inspect }),
    /* @__PURE__ */ jsxs4("details", { className: "rounded-lg border border-border p-4", children: [
      /* @__PURE__ */ jsx4("summary", { className: "cursor-pointer font-semibold", children: "Recurring costs & subscriptions ledger" }),
      /* @__PURE__ */ jsxs4("form", { onSubmit: submitSubscriptions, className: "mt-4 space-y-3", children: [
        /* @__PURE__ */ jsxs4("div", { className: "flex flex-wrap items-end gap-3", children: [
          /* @__PURE__ */ jsxs4("label", { className: "text-sm flex-1 min-w-48", children: [
            "Ledger name",
            /* @__PURE__ */ jsx4("input", { required: true, maxLength: 160, className: inputClass2, value: subName, onChange: (e) => setSubName(e.target.value) })
          ] }),
          /* @__PURE__ */ jsxs4("label", { className: "text-sm w-28", children: [
            "Currency",
            /* @__PURE__ */ jsx4("input", { required: true, pattern: "[A-Za-z]{3}", maxLength: 3, className: inputClass2, value: subCurrency, onChange: (e) => setSubCurrency(e.target.value) })
          ] }),
          /* @__PURE__ */ jsx4("button", { type: "button", className: buttonClass3, onClick: loadStarter, children: "Load starter draft" })
        ] }),
        subItems.map((it, idx) => /* @__PURE__ */ jsxs4("div", { className: "grid gap-2 rounded border border-border p-3 sm:grid-cols-4", children: [
          /* @__PURE__ */ jsxs4("label", { className: "text-xs sm:col-span-2", children: [
            "Service / domain",
            /* @__PURE__ */ jsx4("input", { required: true, maxLength: 160, className: inputClass2, value: it.service, onChange: (e) => updateSubItem(idx, "service", e.target.value) })
          ] }),
          /* @__PURE__ */ jsxs4("label", { className: "text-xs", children: [
            "Cycle",
            /* @__PURE__ */ jsxs4("select", { className: inputClass2, value: it.billing_cycle, onChange: (e) => updateSubItem(idx, "billing_cycle", e.target.value), children: [
              /* @__PURE__ */ jsx4("option", { value: "monthly", children: "monthly" }),
              /* @__PURE__ */ jsx4("option", { value: "annual", children: "annual" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs4("label", { className: "text-xs", children: [
            "Status",
            /* @__PURE__ */ jsxs4("select", { className: inputClass2, value: it.status, onChange: (e) => updateSubItem(idx, "status", e.target.value), children: [
              /* @__PURE__ */ jsx4("option", { value: "active", children: "active" }),
              /* @__PURE__ */ jsx4("option", { value: "limited", children: "limited" }),
              /* @__PURE__ */ jsx4("option", { value: "paused", children: "paused" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs4("label", { className: "text-xs", children: [
            "Standard price",
            /* @__PURE__ */ jsx4("input", { required: true, inputMode: "decimal", pattern: "(?:0|[1-9][0-9]{0,14})(?:\\.[0-9]{1,2})?", className: inputClass2, value: it.standard_cost, onChange: (e) => updateSubItem(idx, "standard_cost", e.target.value) })
          ] }),
          /* @__PURE__ */ jsxs4("label", { className: "text-xs", children: [
            "Your actual cost",
            /* @__PURE__ */ jsx4("input", { required: true, inputMode: "decimal", pattern: "(?:0|[1-9][0-9]{0,14})(?:\\.[0-9]{1,2})?", className: inputClass2, value: it.actual_cost, onChange: (e) => updateSubItem(idx, "actual_cost", e.target.value) })
          ] }),
          /* @__PURE__ */ jsxs4("label", { className: "text-xs", children: [
            "Discount / limit note",
            /* @__PURE__ */ jsx4("input", { maxLength: 300, className: inputClass2, value: it.discount_note, onChange: (e) => updateSubItem(idx, "discount_note", e.target.value) })
          ] }),
          /* @__PURE__ */ jsxs4("label", { className: "text-xs", children: [
            "Renewal / expiry",
            /* @__PURE__ */ jsx4("input", { maxLength: 64, className: inputClass2, value: it.renewal_date, onChange: (e) => updateSubItem(idx, "renewal_date", e.target.value) })
          ] })
        ] }, idx)),
        /* @__PURE__ */ jsxs4("div", { className: "flex flex-wrap gap-2", children: [
          /* @__PURE__ */ jsx4("button", { type: "button", className: buttonClass3, onClick: () => setSubItems((l) => [...l, { ...EMPTY_SUB_ITEM }]), children: "Add item" }),
          /* @__PURE__ */ jsx4("button", { disabled: pending, className: buttonClass3, type: "submit", children: pending ? "Saving\u2026" : "Save cost ledger" })
        ] }),
        /* @__PURE__ */ jsxs4("label", { className: "block text-xs", children: [
          "Notes, one per line",
          /* @__PURE__ */ jsx4("textarea", { rows: 2, maxLength: 5e3, className: inputClass2, value: subNotes, onChange: (e) => setSubNotes(e.target.value) })
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsxs4("details", { className: "rounded-lg border border-border p-4", children: [
      /* @__PURE__ */ jsx4("summary", { className: "cursor-pointer font-semibold", children: "New cash-flow scenario" }),
      /* @__PURE__ */ jsxs4("form", { onSubmit: submit, className: "mt-4 grid gap-3 sm:grid-cols-2", children: [
        /* @__PURE__ */ jsxs4("label", { className: "text-sm", children: [
          "Scenario name",
          /* @__PURE__ */ jsx4("input", { required: true, maxLength: 160, className: inputClass2, value: fields.name, onChange: (e) => change("name", e.target.value) })
        ] }),
        /* @__PURE__ */ jsxs4("label", { className: "text-sm", children: [
          "Currency, as a 3-letter code (for example EUR)",
          /* @__PURE__ */ jsx4("input", { required: true, pattern: "[A-Za-z]{3}", maxLength: 3, className: inputClass2, value: fields.currency, onChange: (e) => change("currency", e.target.value) })
        ] }),
        MONEY_FIELDS.map(([key, label]) => /* @__PURE__ */ jsxs4("label", { className: "text-sm", children: [
          label,
          /* @__PURE__ */ jsx4("input", { required: true, inputMode: "decimal", pattern: "(?:0|[1-9][0-9]{0,14})(?:\\.[0-9]{1,2})?", title: "A number with up to two decimals, for example 1500 or 1500.50", className: inputClass2, value: fields[key], onChange: (e) => change(key, e.target.value) })
        ] }, key)),
        /* @__PURE__ */ jsxs4("label", { className: "text-sm", children: [
          "Months to forecast (1 to 120)",
          /* @__PURE__ */ jsx4("input", { required: true, type: "number", min: 1, max: 120, className: inputClass2, value: fields.months, onChange: (e) => change("months", Number(e.target.value)) })
        ] }),
        /* @__PURE__ */ jsxs4("label", { className: "text-sm", children: [
          "Assumptions, one per line",
          /* @__PURE__ */ jsx4("textarea", { required: true, maxLength: 2e4, rows: 4, className: inputClass2, value: fields.assumptions, onChange: (e) => change("assumptions", e.target.value) })
        ] }),
        /* @__PURE__ */ jsxs4("label", { className: "text-sm", children: [
          'Sources, one per line (write "owner estimate" where you are guessing)',
          /* @__PURE__ */ jsx4("textarea", { required: true, maxLength: 2e4, rows: 4, className: inputClass2, value: fields.sources, onChange: (e) => change("sources", e.target.value) })
        ] }),
        /* @__PURE__ */ jsx4("p", { className: "text-xs text-muted sm:col-span-2", children: "Saved as a JSON Artifact with your inputs and the month-by-month result. It is not marked verified and is not published to Knowledge." }),
        /* @__PURE__ */ jsx4("div", { className: "sm:col-span-2", children: /* @__PURE__ */ jsx4("button", { disabled: pending, className: buttonClass3, type: "submit", children: pending ? "Saving and reading back\u2026" : "Save scenario" }) })
      ] })
    ] }),
    /* @__PURE__ */ jsx4("p", { role: "status", "aria-live": "polite", className: "text-sm", children: notice }),
    scenario?.scenario ? /* @__PURE__ */ jsx4(ScenarioResult, { saved: scenario }) : null,
    ledger?.ledger ? /* @__PURE__ */ jsx4(SubscriptionLedgerResult, { saved: ledger }) : null
  ] });
}
function Delivery() {
  const [draft, setDraft] = useState4(""), [lane, setLane] = useState4("");
  const tasks = useRead(lane ? recordPath("tasks", { lane }) : null);
  const artifacts = useRead(recordPath("artifacts", { module: "all", session: lane }));
  return /* @__PURE__ */ jsxs4("section", { "aria-label": "Tasks and Artifacts", className: "space-y-4", children: [
    /* @__PURE__ */ jsx4("h2", { className: "text-xl font-semibold", children: "Tasks & Artifacts" }),
    /* @__PURE__ */ jsx4(Intro, { children: "KiroCrew keeps task runs and Artifacts in its own Tasks & Artifacts tab; this tab only reads them. On this KiroCrew, Venture agents cannot start task runs or save Artifacts: they write files in your Business folder, and you start runs and save Artifacts yourself." }),
    /* @__PURE__ */ jsxs4("form", { className: "flex flex-wrap items-end gap-2", onSubmit: (e) => {
      e.preventDefault();
      setLane(draft.trim());
    }, children: [
      /* @__PURE__ */ jsxs4("label", { className: "min-w-48 flex-1 text-sm", children: [
        "Lane or session id",
        /* @__PURE__ */ jsx4("input", { className: inputClass2, value: draft, onChange: (e) => setDraft(e.target.value), maxLength: 256, "aria-describedby": "venture-lane-hint" })
      ] }),
      /* @__PURE__ */ jsx4("button", { className: buttonClass3, type: "submit", children: "Show tasks" }),
      lane ? /* @__PURE__ */ jsx4("button", { className: buttonClass3, type: "button", onClick: () => {
        setDraft("");
        setLane("");
      }, children: "Clear" }) : null
    ] }),
    /* @__PURE__ */ jsx4("p", { id: "venture-lane-hint", className: "text-xs text-muted", children: "Copy it from KiroCrew's Tasks & Artifacts tab. A child run can have a different lane from the session that saved its Artifacts." }),
    lane ? /* @__PURE__ */ jsxs4(Fragment2, { children: [
      /* @__PURE__ */ jsx4(ReadStatus, { view: tasks, empty: "No tasks in this lane." }),
      /* @__PURE__ */ jsx4("div", { className: "space-y-2", children: tasks.result?.items?.map((r, i) => /* @__PURE__ */ jsxs4("div", { className: "rounded-lg border border-border p-3 text-sm", children: [
        /* @__PURE__ */ jsxs4("div", { className: "flex flex-wrap items-center gap-2", children: [
          /* @__PURE__ */ jsx4("strong", { className: "break-all", children: r.task_id || r.id }),
          /* @__PURE__ */ jsx4(Badge4, { variant: "muted", children: r.state ?? "unknown" })
        ] }),
        r.wait_reason ? /* @__PURE__ */ jsx4("p", { className: "mt-1", children: r.wait_reason }) : null,
        /* @__PURE__ */ jsxs4("div", { className: "mt-1 text-xs text-muted", children: [
          "Lane ",
          r.lane,
          " \xB7 ",
          r.kind
        ] })
      ] }, r.task_id || r.id || i)) })
    ] }) : null,
    /* @__PURE__ */ jsxs4("h3", { className: "text-lg font-semibold", children: [
      "Venture Artifacts",
      lane ? " from this session" : ""
    ] }),
    /* @__PURE__ */ jsx4(ArtifactTable, { view: artifacts, empty: lane ? "No Venture Artifacts from this session." : "No Venture Artifacts are saved yet." })
  ] });
}
var CHECK_BADGE = {
  done: ["ok", "Done"],
  todo: ["warn", "To do"],
  unknown: ["muted", "Not known"],
  loading: ["muted", "Checking"],
  manual: ["muted", "You do this"]
};
var checking = { state: "loading", text: "Checking\u2026" };
function useSetupChecks() {
  const api = useAppApi4();
  const [agents, setAgents] = useState4(checking), [folder, setFolder] = useState4(checking);
  const [revision, setRevision] = useState4(0);
  useEffect4(() => {
    let live = true;
    setAgents(checking);
    setFolder(checking);
    readAgents(api).then(
      (result) => {
        if (!live) return;
        const n = result.agents.length;
        setAgents({ state: n === TOTAL_AGENTS ? "done" : "todo", text: `KiroCrew has set up ${n} of ${TOTAL_AGENTS} Venture agents.` });
      },
      () => {
        if (live) setAgents({ state: "unknown", text: "The agent list could not be read just now." });
      }
    );
    void readView(api, "pipeline", viewPath("pipeline")).then((state) => {
      if (!live) return;
      if (state.status === "live" || state.status === "empty") setFolder({ state: "done", text: "Venture can read your Business folder." });
      else setFolder({ state: state.status === "unconfigured" || state.status === "blocked" ? "todo" : "unknown", text: viewText("pipeline", state) });
    });
    return () => {
      live = false;
    };
  }, [api, revision]);
  return { agents, folder, refresh: () => setRevision((v) => v + 1) };
}
function Step({ n, title, check, children }) {
  const [variant, label] = CHECK_BADGE[check.state];
  return /* @__PURE__ */ jsxs4("li", { className: "rounded-lg border border-border p-4", children: [
    /* @__PURE__ */ jsxs4("div", { className: "flex flex-wrap items-center justify-between gap-2", children: [
      /* @__PURE__ */ jsxs4("h3", { className: "font-semibold", children: [
        n,
        ". ",
        title
      ] }),
      /* @__PURE__ */ jsx4(Badge4, { variant, children: label })
    ] }),
    check.state !== "manual" ? /* @__PURE__ */ jsx4("p", { className: "mt-1 text-sm", role: "status", children: check.text }) : null,
    /* @__PURE__ */ jsx4("div", { className: "mt-2 space-y-2 text-sm text-muted", children })
  ] });
}
function Setup() {
  const { agents, folder, refresh } = useSetupChecks();
  const manual = { state: "manual", text: "" };
  return /* @__PURE__ */ jsxs4("section", { "aria-label": "Workspace setup", className: "space-y-4", children: [
    /* @__PURE__ */ jsxs4("div", { className: "flex flex-wrap items-center justify-between gap-2", children: [
      /* @__PURE__ */ jsx4("h2", { className: "text-xl font-semibold", children: "Workspace setup" }),
      /* @__PURE__ */ jsx4("button", { type: "button", className: buttonClass3, onClick: refresh, children: "Check again" })
    ] }),
    /* @__PURE__ */ jsx4(Intro, { children: "First use, in order. The checks only read; nothing on this tab changes anything until you apply the folder plan yourself." }),
    /* @__PURE__ */ jsxs4("ol", { className: "space-y-3", children: [
      /* @__PURE__ */ jsx4(Step, { n: 1, title: "Agents", check: agents, children: /* @__PURE__ */ jsxs4("p", { children: [
        "Enabling the app does not register its agents. Register each one with ",
        /* @__PURE__ */ jsx4("code", { children: "kirocrew agent create --name <agent> --kiro-agent <agent>" }),
        ", then check ",
        /* @__PURE__ */ jsx4("code", { children: "kirocrew agent list" }),
        ". The Team view on the first tab shows which roles KiroCrew has set up."
      ] }) }),
      /* @__PURE__ */ jsxs4(Step, { n: 2, title: "Folder plan", check: manual, children: [
        /* @__PURE__ */ jsx4("p", { children: "The folder setup page reuses folders you already have and adds Venture and Venture/Conductor where they are missing. It keeps your existing folders, names and chat history, and moves nothing you did not pick. Read the plan, then apply it." }),
        /* @__PURE__ */ jsx4("a", { className: buttonClass3 + " inline-block text-text", href: base + "/workspace", target: "_blank", rel: "noopener noreferrer", children: "Open folder setup (new tab)" })
      ] }),
      /* @__PURE__ */ jsx4(Step, { n: 3, title: "Business folder", check: folder, children: /* @__PURE__ */ jsx4("p", { children: "Make a folder for your business files, outside every code repository. In KiroCrew's chat folders, set it as the work folder of the Venture folder. The Pipeline, Approvals, Calendar and Library tabs read it; it needs the folder plan from step 2." }) }),
      /* @__PURE__ */ jsx4(Step, { n: 4, title: "Talk to the conductor", check: manual, children: /* @__PURE__ */ jsxs4("p", { children: [
        "Open a normal chat in the Venture/Conductor folder and ask for company setup. The conductor suggests starting ",
        /* @__PURE__ */ jsx4("code", { children: "operations-admin-lead" }),
        " in Venture/Company for the company-setup checklist, which asks its questions once."
      ] }) }),
      /* @__PURE__ */ jsx4(Step, { n: 5, title: "Reviews before real use", check: manual, children: /* @__PURE__ */ jsxs4("p", { children: [
        "Before the first real client message, contract or invoice, have a lawyer, a native speaker and an adviser check the drafts listed in the release notes (",
        /* @__PURE__ */ jsx4("code", { children: "docs/RELEASE_STATUS.md" }),
        ")."
      ] }) })
    ] })
  ] });
}
function App() {
  const [tab, setTab] = useState4("overview");
  const [ventureSlug, setVentureSlug] = useState4("client-services");
  const buttons = useRef3({});
  const openSetup = useCallback4(() => setTab("setup"), []);
  const onKey = (event) => {
    const index = tabs.findIndex((t) => t.id === tab);
    const next = event.key === "ArrowRight" ? (index + 1) % tabs.length : event.key === "ArrowLeft" ? (index - 1 + tabs.length) % tabs.length : event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1 : -1;
    if (next < 0) return;
    event.preventDefault();
    setTab(tabs[next].id);
    buttons.current[tabs[next].id]?.focus();
  };
  const panel = tab === "command" ? /* @__PURE__ */ jsx4(VentureCommandView, { slug: ventureSlug, onSelect: setVentureSlug, onSetup: openSetup }) : tab === "growth" ? /* @__PURE__ */ jsx4(VentureGrowthView, { slug: ventureSlug, onSelect: setVentureSlug, onSetup: openSetup }) : tab === "compute" ? /* @__PURE__ */ jsx4(VentureComputeView, { slug: ventureSlug, onSelect: setVentureSlug, onSetup: openSetup }) : tab === "pipeline" ? /* @__PURE__ */ jsx4(PipelineView, { onSetup: openSetup }) : tab === "approvals" ? /* @__PURE__ */ jsx4(ApprovalsView, { onSetup: openSetup }) : tab === "calendar" ? /* @__PURE__ */ jsx4(CalendarView, { onSetup: openSetup }) : tab === "library" ? /* @__PURE__ */ jsx4(LibraryView, { onSetup: openSetup }) : tab === "research" ? /* @__PURE__ */ jsx4(Research, {}) : tab === "finance" ? /* @__PURE__ */ jsx4(Finance, {}) : tab === "delivery" ? /* @__PURE__ */ jsx4(Delivery, {}) : /* @__PURE__ */ jsx4(Setup, {});
  return /* @__PURE__ */ jsxs4("div", { className: "flex h-full min-h-0 flex-col bg-bg text-text", children: [
    /* @__PURE__ */ jsx4(PageHeader, { title: "Venture", subtitle: "Your company: leads, drafts, deadlines, research, money and the team" }),
    /* @__PURE__ */ jsx4("div", { role: "tablist", "aria-label": "Venture sections", onKeyDown: onKey, className: "flex flex-wrap gap-2 border-b border-border px-4 pb-3", children: tabs.map((t) => /* @__PURE__ */ jsx4(
      "button",
      {
        type: "button",
        role: "tab",
        id: "venture-tab-" + t.id,
        "aria-selected": tab === t.id,
        "aria-controls": "venture-panel",
        tabIndex: tab === t.id ? 0 : -1,
        ref: (node) => {
          buttons.current[t.id] = node;
        },
        onClick: () => setTab(t.id),
        className: buttonClass3 + (tab === t.id ? " border-accent bg-bg-hover font-semibold text-accent" : ""),
        children: t.label
      },
      t.id
    )) }),
    /* @__PURE__ */ jsx4("div", { id: "venture-panel", role: "tabpanel", tabIndex: 0, "aria-labelledby": "venture-tab-" + tab, className: "flex-1 min-h-0 overflow-auto", children: tab === "overview" ? /* @__PURE__ */ jsx4(ControlOverview, {}) : /* @__PURE__ */ jsx4("div", { className: "p-4 sm:p-6", children: panel }) })
  ] });
}
export {
  App as default
};
