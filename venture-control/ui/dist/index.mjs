// src/App.tsx
import { useCallback as useCallback2, useEffect as useEffect2, useRef as useRef2, useState as useState2 } from "react";
import { useAppApi as useAppApi2 } from "@kirocrew/app-sdk";
import { PageHeader as PageHeader2 } from "@kirocrew/app-sdk/ui";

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
        "venture-control",
        "venture-workspace",
        "founder-briefing",
        "goal-decomposition"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "execute_bash",
        "@kirocrew-dashboard/session_create",
        "@kirocrew-dashboard/session_send"
      ],
      sourceSha256: "50a40c850974e40a996c9ca3fd9cfd350603573f5a3d2c3507e85a494590c863"
    },
    {
      agentId: "accessibility-specialist",
      agentPath: "agents/accessibility-specialist.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "product-design",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "decision-analysis",
        "knowledge-retrieval",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "48ed030dd47e4cf1ee4209daf0247e50387c9006be3a06940115e2419c4460b6"
    },
    {
      agentId: "analytics-specialist",
      agentPath: "agents/analytics-specialist.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "product-design",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "knowledge-retrieval",
        "metrics-analysis"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "6095df6fc60f8395eaffc3ce7b30fb5f297094a6728d64d5a03b0fa26e9b81c1"
    },
    {
      agentId: "apple-backend-engineer",
      agentPath: "agents/apple-backend-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-ecosystem",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "coding",
        "knowledge-retrieval",
        "secure-mcp-gateway",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "db34d28c17ac4fad13773eba89f25fcb4a62a10b62b9d19f488074fe740b6b97"
    },
    {
      agentId: "apple-design-system-engineer",
      agentPath: "agents/apple-design-system-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-platform",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "decision-analysis",
        "secure-mcp-gateway"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "0a1ae29a8e66cca4e59bebed4c6186386e8196450ee9f26dabd66803ccf95aee"
    },
    {
      agentId: "apple-financial-planner",
      agentPath: "agents/apple-financial-planner.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-ecosystem",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "financial-modeling",
        "knowledge-retrieval",
        "metrics-analysis",
        "secure-mcp-gateway"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "2f6c80c8772ff1d502ec9c30e0d7954631738b7d5f70ab40616f1264a38cbafa"
    },
    {
      agentId: "apple-frontend-engineer",
      agentPath: "agents/apple-frontend-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-ecosystem",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "coding",
        "knowledge-retrieval",
        "secure-mcp-gateway"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "6282928cd06412070ba5fa80606a7043247007c67302b8dc5b8dd815a406f464"
    },
    {
      agentId: "apple-market-researcher",
      agentPath: "agents/apple-market-researcher.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-ecosystem",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "browsing",
        "knowledge-retrieval",
        "research-synthesis",
        "search",
        "secure-mcp-gateway"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "web_fetch",
        "web_search"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "38ff8b7d4e85e8364505eb73cf55e1ea89826c013be142b86a2a180cdc372bcb"
    },
    {
      agentId: "apple-planner",
      agentPath: "agents/apple-planner.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-ecosystem",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "decision-analysis",
        "knowledge-retrieval",
        "project-tracking",
        "secure-mcp-gateway"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "85c586694202dee3bc1d0b456f9e199fb0b536b4a74dfe291b741b95100b6081"
    },
    {
      agentId: "apple-qa-release-engineer",
      agentPath: "agents/apple-qa-release-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-ecosystem",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "coding",
        "project-tracking",
        "secure-mcp-gateway",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "8dbf049603b82ed785f6fb43a2a5f4a48ae53bf9dbd64d903a74228daa7eca84"
    },
    {
      agentId: "apple-security-compliance",
      agentPath: "agents/apple-security-compliance.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-ecosystem",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "knowledge-retrieval",
        "secure-mcp-gateway",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "897cb2d718c7f5b9f49def284f1338085a27bb6bc2f9a3cf48b5f1f20702743e"
    },
    {
      agentId: "apple-ui-ux-designer",
      agentPath: "agents/apple-ui-ux-designer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-ecosystem",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "decision-analysis",
        "secure-mcp-gateway"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "8b18e585928d386244e6ee8f68d4ec848ebff333ed50cb0224a8a1f98a9502b1"
    },
    {
      agentId: "backend-api-engineer",
      agentPath: "agents/backend-api-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "coding",
        "knowledge-retrieval",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "6db63feca5f041e5c2f24fef7316149a15ee5b1e707c176cf7f449676fc84f86"
    },
    {
      agentId: "build-test-engineer",
      agentPath: "agents/build-test-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "coding",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "3205a9c7feafe9a6c410cd913e003fb289d844a59b5377bf810276183a2c1c6a"
    },
    {
      agentId: "chief-of-staff",
      agentPath: "agents/chief-of-staff.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "chief-of-staff",
      skillRefs: [
        "venture-workspace",
        "goal-decomposition",
        "founder-briefing",
        "board-preparation"
      ],
      requestedCapabilityIds: [
        "artifact-authoring",
        "board-preparation",
        "decision-analysis",
        "knowledge-retrieval",
        "portfolio-analysis",
        "project-tracking",
        "search"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "6947f51b6667a7107edfe50988cab896856112d4a94ee3fc41905f5783e49981"
    },
    {
      agentId: "content-designer",
      agentPath: "agents/content-designer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "product-design",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "artifact-authoring",
        "content-drafting",
        "knowledge-retrieval"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "95a93a0c917bc1a06befbdd58e51a3e9796eeb22e6e6b58ad0f3d2d94c1e250f"
    },
    {
      agentId: "content-production-lead",
      agentPath: "agents/content-production-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "content-production",
      skillRefs: [
        "content-production",
        "founder-briefing",
        "board-preparation",
        "distribution-planning"
      ],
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
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "62549a8360704deaf4d685abab5fb1308e6f96ba4dfc1f17e8a54397dd38c075"
    },
    {
      agentId: "database-migration-engineer",
      agentPath: "agents/database-migration-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "coding",
        "knowledge-retrieval"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "2cbbdf3ed69eb3d880f86f7a3cde7751d6dc6c822057d6f352025637f965ada4"
    },
    {
      agentId: "engineering-platform-lead",
      agentPath: "agents/engineering-platform-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "artifact-authoring",
        "browsing",
        "coding",
        "knowledge-retrieval",
        "local-model-inference",
        "project-tracking",
        "search",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "2251d1771631db4814a512d3fc10e5dcdf507358dcee84e31ac80139facbdf14"
    },
    {
      agentId: "evaluation-engineer",
      agentPath: "agents/evaluation-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "decision-analysis",
        "knowledge-retrieval",
        "metrics-analysis"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "2aa0099fdd44ebe2e4c1f39d5003580dc6373b704fcad8291b73ab383c0e7928"
    },
    {
      agentId: "final-verification-agent",
      agentPath: "agents/final-verification-agent.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "decision-analysis",
        "knowledge-retrieval"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "85f03b8c9b349863e66b8214cea1b276fd553ed8902670c808bba4e465a84e7a"
    },
    {
      agentId: "growth-marketing-lead",
      agentPath: "agents/growth-marketing-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "growth-marketing",
      skillRefs: [
        "content-production",
        "distribution-planning"
      ],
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
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "f96a0515a5925f503bc2031cfe60945dbb887c3623c725566a3b39ced94927cc"
    },
    {
      agentId: "incident-commander",
      agentPath: "agents/incident-commander.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "knowledge-retrieval",
        "project-tracking"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "b27747f29a745c5ddcba162a37d9e385b82dac327dfc862a5c11a342cfa6ad65"
    },
    {
      agentId: "integration-engineer",
      agentPath: "agents/integration-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "coding",
        "knowledge-retrieval",
        "project-tracking"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "f4d91e0ac4ee08fbde151f7de11dfe80f9149a5bae69ab47ec2093e371b196c3"
    },
    {
      agentId: "interaction-designer",
      agentPath: "agents/interaction-designer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "product-design",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "decision-analysis"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "3eba2d62ab29c1138daca9c2a61a925e4b3d2a26720932c84c276e7c79c234a2"
    },
    {
      agentId: "ios-engineer",
      agentPath: "agents/ios-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-platform",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "coding",
        "knowledge-retrieval",
        "secure-mcp-gateway"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "005fc14fbccee85d980f6c10a05205d677687a6a81aa44fbc2dda91408f050a3"
    },
    {
      agentId: "ipados-engineer",
      agentPath: "agents/ipados-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-platform",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "coding",
        "knowledge-retrieval",
        "secure-mcp-gateway"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "b90a6fd347c8078e9d676619245e2577120faa33c1b6f8fd5ee864ebc6ef9ba1"
    },
    {
      agentId: "knowledge-curator",
      agentPath: "agents/knowledge-curator.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "library",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "opportunity-research",
        "opportunity-scoring",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "artifact-authoring",
        "knowledge-retrieval",
        "opportunity-scoring",
        "project-tracking",
        "research-synthesis"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "d372935540b3c7c8f8f331c885f5963d54f4e4e729e93cba41d89683f87b3d87"
    },
    {
      agentId: "macos-engineer",
      agentPath: "agents/macos-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-platform",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "coding",
        "knowledge-retrieval",
        "secure-mcp-gateway"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "e7eff7c7da4f1598f49f37061524734fd75a24dff034bd2b7739b73139fd6b9c"
    },
    {
      agentId: "mcp-security-engineer",
      agentPath: "agents/mcp-security-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "knowledge-retrieval",
        "secure-mcp-gateway",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "863e7b5482077c4ba773b540b104f9dbab88d91456ce7fe76a7ac333b8e94d76"
    },
    {
      agentId: "performance-reliability-engineer",
      agentPath: "agents/performance-reliability-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "coding",
        "metrics-analysis"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "5ac5069b975e3644c03d6087a46b4832bfd56cb82e71ae590a160cc955683cfe"
    },
    {
      agentId: "principal-apple-architect",
      agentPath: "agents/principal-apple-architect.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-platform",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "coding",
        "knowledge-retrieval",
        "secure-mcp-gateway",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "3215db485de5652a32c13da8907b577b0ade6a967cd3cde3097af0af9f5371d7"
    },
    {
      agentId: "product-manager",
      agentPath: "agents/product-manager.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "product-design",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "decision-analysis",
        "knowledge-retrieval",
        "project-tracking"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "1de727edb73251a91607274498a8b6b6b7c77f7b371e55043e04092dd31f70c9"
    },
    {
      agentId: "project-generator-maintainer",
      agentPath: "agents/project-generator-maintainer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "coding",
        "knowledge-retrieval"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "2dfd0229397d94849a31c604fc0093b18805559387a9c01b309b558e66e2b058"
    },
    {
      agentId: "release-coordinator",
      agentPath: "agents/release-coordinator.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "decision-analysis",
        "project-tracking"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "269ccb1395bea0e312bca4b57c52bc19e35a2388898a749caf87cc6cad7fa7fb"
    },
    {
      agentId: "security-privacy-reviewer",
      agentPath: "agents/security-privacy-reviewer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "knowledge-retrieval",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "a8138744b7e1e601f03d09901756d5a89ed6d91619e216852747320558e3947e"
    },
    {
      agentId: "specification-agent",
      agentPath: "agents/specification-agent.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "product-design",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "decision-analysis",
        "knowledge-retrieval"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "9c653821a333a88e947209228cd6d7be9f09bc122052ea2459ea788cfb8993fd"
    },
    {
      agentId: "swift-concurrency-reviewer",
      agentPath: "agents/swift-concurrency-reviewer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-platform",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "coding",
        "secure-mcp-gateway",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "43e8af280d598e15551bf895213ccf52832f04abcce1bfd6ce89be22d3043f6a"
    },
    {
      agentId: "task-graph-planner",
      agentPath: "agents/task-graph-planner.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "product-design",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "coding",
        "project-tracking"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "8bf13b05c55a0cb83209a424c268bdfbcca2745f69fb24d90c922ca692a73578"
    },
    {
      agentId: "technical-product-manager",
      agentPath: "agents/technical-product-manager.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "product-design",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "knowledge-retrieval",
        "project-tracking"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "25728e43541e77824ddafde157da874457c381d5b25dbad73457ea2d1f17fa4f"
    },
    {
      agentId: "ui-accessibility-reviewer",
      agentPath: "agents/ui-accessibility-reviewer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "coding",
        "knowledge-retrieval",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "1b7ce69af210a28ef5108721dfc42cd09b771e3a2cbfeb3ba7c5bb441411afb6"
    },
    {
      agentId: "ux-researcher",
      agentPath: "agents/ux-researcher.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "product-design",
      skillRefs: [
        "venture-workspace",
        "software-delivery",
        "venture-security-review",
        "apple-platform-skill-pack"
      ],
      requestedCapabilityIds: [
        "browsing",
        "knowledge-retrieval",
        "research-synthesis",
        "search"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "web_fetch",
        "web_search"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "f50b0eb209df67cacc757c1b4373c8b9b39fc07a8846dae60e34b7f17d3aefd8"
    },
    {
      agentId: "visionos-engineer",
      agentPath: "agents/visionos-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-platform",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "coding",
        "knowledge-retrieval",
        "secure-mcp-gateway"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "4794ce961a242b96c0fdbe1e048e90edfe11f17d35bbf9f238302b8b0e058b12"
    },
    {
      agentId: "watchos-engineer",
      agentPath: "agents/watchos-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-platform",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "coding",
        "knowledge-retrieval",
        "secure-mcp-gateway"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "66da7f2ece1c8c94749ae1cefa3e2cc5c511c4b5e70228af8703f36e4c23e412"
    },
    {
      agentId: "widget-app-intents-engineer",
      agentPath: "agents/widget-app-intents-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "apple-platform",
      skillRefs: [
        "apple-platform-skill-pack",
        "software-delivery",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "apple-control-plane",
        "apple-engineering",
        "coding",
        "knowledge-retrieval",
        "secure-mcp-gateway"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "fc64553a9daa3be09bdb35f8d2ce824784b31c126a8376b6d54018e98aeaf4b9"
    },
    {
      agentId: "frontend-engineer",
      agentPath: "agents/frontend-engineer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "engineering-platform",
      skillRefs: [
        "venture-workspace",
        "software-delivery"
      ],
      requestedCapabilityIds: [
        "coding",
        "knowledge-retrieval",
        "project-tracking"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "fs_write",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "da1fc39bcd9662a56bad448ce57cbafb083341f816537115352be82322992fbd"
    },
    {
      agentId: "policy-compliance-reviewer",
      agentPath: "agents/policy-compliance-reviewer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "chief-of-staff",
      skillRefs: [
        "venture-workspace",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "decision-analysis",
        "knowledge-retrieval",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "code",
        "thinking",
        "execute_bash"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "4fb318d6b31c5f41490a69b8b5478739f047a3b39f40e52e146525e684809e39"
    },
    {
      agentId: "client-delivery-lead",
      agentPath: "agents/client-delivery-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "business-clients",
      skillRefs: [
        "venture-workspace"
      ],
      requestedCapabilityIds: [
        "artifact-authoring",
        "content-drafting",
        "external-communication",
        "knowledge-retrieval",
        "project-tracking"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "4079a4eedea06b594fd9521579ef879e264953a7fa01dbb3b6bb211825cf5977"
    },
    {
      agentId: "research-opportunity-lead",
      agentPath: "modules/research/agents/research-opportunity-lead.json",
      app: "venture-control",
      sourceApp: "venture-research",
      departmentId: "research-opportunity",
      skillRefs: [
        "venture-research",
        "opportunity-research",
        "opportunity-scoring"
      ],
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
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "web_fetch",
        "web_search"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "de0e7f8769c1a4d9533f8b5ee0f37637edf82b897c3245105bee23788f6935de"
    },
    {
      agentId: "finance-lead",
      agentPath: "modules/finance/agents/finance-lead.json",
      app: "venture-control",
      sourceApp: "venture-finance",
      departmentId: "finance",
      skillRefs: [
        "financial-analysis",
        "venture-finance"
      ],
      requestedCapabilityIds: [
        "artifact-authoring",
        "financial-commitment",
        "financial-modeling",
        "knowledge-retrieval",
        "metrics-analysis",
        "portfolio-analysis",
        "project-tracking"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "5f779644f11a49605836ae3683baecc66a73dd950992f0b29cfb4b3b5bb4181d"
    },
    {
      agentId: "sales-lead",
      agentPath: "agents/sales-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "sales",
      skillRefs: [
        "venture-workspace",
        "distribution-planning",
        "financial-analysis"
      ],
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
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "5e7fa20a6bac70c8c8e905c89a87584f2ab2e7eda179a30f085dc7e1a54998f0"
    },
    {
      agentId: "customer-success-lead",
      agentPath: "agents/customer-success-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "customer-success",
      skillRefs: [
        "venture-workspace",
        "content-production"
      ],
      requestedCapabilityIds: [
        "artifact-authoring",
        "content-drafting",
        "external-communication",
        "knowledge-retrieval",
        "project-tracking"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "f53ab779515d9c210362274e001f9ee6689771c8c11993dbf78450243d8acc33"
    },
    {
      agentId: "legal-contracts-reviewer",
      agentPath: "agents/legal-contracts-reviewer.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "legal-contracts",
      skillRefs: [
        "venture-workspace",
        "venture-security-review"
      ],
      requestedCapabilityIds: [
        "artifact-authoring",
        "decision-analysis",
        "knowledge-retrieval",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "d867530742f1119ab4b44d7e80fbdb0f680c8749052180abf7ebd1b0b0f6431c"
    },
    {
      agentId: "bookkeeping-lead",
      agentPath: "agents/bookkeeping-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "finance",
      skillRefs: [
        "venture-workspace",
        "venture-finance"
      ],
      requestedCapabilityIds: [
        "artifact-authoring",
        "external-communication",
        "financial-modeling",
        "knowledge-retrieval",
        "project-tracking"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "802bd99d5d43878e98097d5f1f6f6dcfbb31583282b935b29361c54d04588d17"
    },
    {
      agentId: "operations-admin-lead",
      agentPath: "agents/operations-admin-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "operations-admin",
      skillRefs: [
        "venture-workspace",
        "operations-admin"
      ],
      requestedCapabilityIds: [
        "artifact-authoring",
        "decision-analysis",
        "knowledge-retrieval",
        "project-tracking",
        "security-review"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "c58520fcea7b48dd53d811897666e39791e4a30cb6175add3791669d23b9a3e2"
    },
    {
      agentId: "people-contractors-lead",
      agentPath: "agents/people-contractors-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "people-contractors",
      skillRefs: [
        "venture-workspace",
        "contractor-management"
      ],
      requestedCapabilityIds: [
        "artifact-authoring",
        "content-drafting",
        "decision-analysis",
        "knowledge-retrieval",
        "project-tracking"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "f509d8bb9b060ba7d8b29abc7a8137de21e5ada4fbe334b1080bdcbd21b02bea"
    },
    {
      agentId: "data-metrics-lead",
      agentPath: "agents/data-metrics-lead.json",
      app: "venture-control",
      sourceApp: "venture-control",
      departmentId: "data-metrics",
      skillRefs: [
        "venture-workspace",
        "company-metrics"
      ],
      requestedCapabilityIds: [
        "artifact-authoring",
        "decision-analysis",
        "knowledge-retrieval",
        "metrics-analysis",
        "project-tracking"
      ],
      declaredToolAccess: [
        "fs_read",
        "grep",
        "glob",
        "thinking",
        "fs_write"
      ],
      toolBindingState: "unbound",
      targetStatus: "staged",
      sourceSha256: "2f3c3c120472cd0d85e004909a18d12f7c55ef4517a6f3dc8cb7b17a28bb6847"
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
      id: "dream-mode-dry-run",
      scheduleState: "not-created",
      sopPath: "sops/workflows/dream-mode-dry-run.md",
      sourceTrigger: "schedule:nightly",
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
      id: "youtube-production",
      scheduleState: "not-created",
      sopPath: "sops/workflows/youtube-production.md",
      sourceTrigger: "task:approved_content_brief",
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
    const base = state[kind];
    const seen = observed !== null && typeof observed === "object" ? observed[kind] : null;
    if (!seen || typeof seen !== "object" || !ANSWERS.has(seen.asks)) {
      result[kind] = { ...base };
    } else if (base.asks === "unknown") {
      const reason = seen.asks === "yes" ? "observed_asked" : seen.asks === "no" ? "observed_auto" : "observed_mixed";
      result[kind] = { asks: seen.asks, reason, source: "observed", asked: seen.asked, auto: seen.auto };
    } else if (seen.asks === base.asks) {
      result[kind] = { ...base };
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
  return "Read from KiroCrew\u2019s own permission settings each time this page loads (its read-only call kinds and its auto-approve rules); Venture never calls the permission gate. " + `Fetch: ${why("fetch")}. Search: ${why("search")}. ` + "Answers marked (observed) come from the web calls listed under Web activity, not from settings. " + "Not covered: a chat in trust or YOLO mode can still skip the prompt, and the kind KiroCrew gives a web search call is not proven.";
}

// src/web-activity.mjs
/**
 * Web activity: every web_fetch and web_search call the three research roles made, read from
 * KiroCrew's own security event log (GET /api/sel/events, owner only in Core).
 *
 * Read only, and nothing is stored: each load reads the log again. Credential-looking values are
 * masked here, before anything is shown. A call title is model-authored text, so every field is
 * returned as a plain string and rendered as text; an unknown outcome code is never echoed.
 * This file stays ASCII so the built bundle can carry it byte for byte.
 */
const WEB_ACTIVITY_LIMIT = 1000
const WEB_ACTIVITY_PATH = '/api/sel/events?limit=1000'
const WEB_ROLES = ['research-opportunity-lead', 'ux-researcher', 'apple-market-researcher']
const WEB_ACTIVITY_SOURCE = "Source: KiroCrew's own security event log (GET /api/sel/events, owner only), newest 1000 events. KiroCrew records each read of it."
const WEB_MASK_NOTICE = 'Credential-looking values are masked before they are shown: any value whose name contains token, key, secret, password, sig, signature, auth, code or session, and any user:password@ in a URL. Venture stores none of this; it reads the log again on each load.'
const WEB_MASK = '***'
const WEB_TARGET_MAX = 300
const WEB_SESSION_MAX = 64
const WEB_EVENT_TYPES = new Set(['tool_invocation', 'tool_approval', 'tool_denial'])
const WEB_OUTCOMES = {
  invoked: ['called', 'call', 'muted'],
  refined: ['called (details)', 'call', 'muted'],
  auto_approved: ['ran without asking', 'auto', 'muted'],
  approved: ['you approved', 'asked', 'ok'],
  rejected: ['refused', 'asked', 'warn'],
  rejected_once: ['refused once', 'asked', 'warn'],
  denied: ['blocked by KiroCrew', 'blocked', 'warn'],
  hook_blocked: ['blocked by a hook', 'blocked', 'warn'],
  hook_error: ['blocked (hook error)', 'blocked', 'warn'],
}
const WEB_OTHER_OUTCOME = ['other', 'other', 'muted']
const WEB_URL_RE = /\b[a-z][a-z0-9+.-]*:\/\/[^\s"'<>`]+/i
const WEB_USERINFO_RE = /(\b[a-z][a-z0-9+.-]*:\/\/)[^\s\/?#@]+@/gi
const WEB_SECRET_PARAM_RE = /([?&#;\s]|^)([A-Za-z0-9_.\-\[\]]*?(?:token|key|secret|password|sig|signature|auth|code|session)[A-Za-z0-9_.\-\[\]]*)=([^&#;\s]*)/gi
const WEB_SEARCH_TITLE_RE = /\bweb[_\s-]?search\b|\bsearch(?:ing)?\s+(?:the\s+)?web\b/i
const WEB_SEARCH_PREFIX_RE = /^\s*(?:web[_\s-]?search|search(?:ing)?\s+(?:the\s+)?web)(?:\s+for)?\s*[:-]?\s*/i
const WEB_STATUS_TEXT = {
  loading: "Reading KiroCrew's security event log...",
  not_available: 'Web activity is not available on this KiroCrew.',
  owner_required: "Only the signed-in dashboard owner can read KiroCrew's security event log.",
  unavailable: "KiroCrew's security event log could not be read just now.",
}

/** Mask credential-looking values in a URL or free text. Idempotent. */
function maskWebText(text) {
  if (typeof text !== 'string') return ''
  return text.replace(WEB_USERINFO_RE, '$1' + WEB_MASK + '@').replace(WEB_SECRET_PARAM_RE, '$1$2=' + WEB_MASK)
}

function webActivityState(status) {
  return { status, scanned: 0, rows: [], counts: { total: 0, fetch: 0, search: 0, asked: 0, auto: 0, blocked: 0 } }
}

function webRoleOf(agent) {
  if (typeof agent !== 'string') return null
  const name = agent.replace(/^venture-control(?:\/|--)/, '')
  return WEB_ROLES.includes(name) ? name : null
}

function webToolOf(title, kind) {
  const k = typeof kind === 'string' ? kind.trim().toLowerCase() : ''
  if (WEB_SEARCH_TITLE_RE.test(title)) return 'web_search'
  if (/\bweb[_\s-]?fetch\b/i.test(title) || k === 'fetch' || /\bhttps?:\/\//i.test(title)) return 'web_fetch'
  return null
}

function webTargetOf(title, tool) {
  const masked = maskWebText(title.slice(0, 2000))
  const url = masked.match(WEB_URL_RE)
  let target = url ? url[0] : tool === 'web_search' ? masked.replace(WEB_SEARCH_PREFIX_RE, '') : masked
  target = target.trim() || masked.trim()
  return target.length > WEB_TARGET_MAX ? target.slice(0, WEB_TARGET_MAX - 3) + '...' : target
}

function webTimeLabel(value) {
  if (typeof value !== 'string') return 'time unknown'
  const m = value.match(/^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})(?:\.\d+)?(Z|[+-]00:00)$/)
  return m ? m[1] + ' ' + m[2] + ' UTC' : value.slice(0, 40)
}

function webClip(value, max) {
  const text = typeof value === 'string' ? value : ''
  return text.length > max ? text.slice(0, max - 3) + '...' : text
}

/** Parse Core's /api/sel/events answer into the rows the view shows. Malformed reads as unavailable. */
function normalizeWebActivity(payload) {
  const root = payload !== null && typeof payload === 'object' && !Array.isArray(payload) ? payload : null
  if (!root || !Array.isArray(root.events)) return webActivityState('unavailable')
  const state = webActivityState('ok')
  state.scanned = root.events.length
  root.events.forEach((event, index) => {
    if (!event || typeof event !== 'object' || !WEB_EVENT_TYPES.has(event.event_type)) return
    if (typeof event.operation !== 'string') return
    const agent = webRoleOf(event.agent)
    const tool = agent ? webToolOf(event.operation, event.tool_kind) : null
    if (!tool) return
    const known = Object.prototype.hasOwnProperty.call(WEB_OUTCOMES, event.outcome)
    const [status, group, variant] = known ? WEB_OUTCOMES[event.outcome] : WEB_OTHER_OUTCOME
    state.rows.push({
      id: typeof event.event_id === 'string' && event.event_id ? webClip(event.event_id, 64) : 'row-' + index,
      time: typeof event.timestamp === 'string' ? webClip(event.timestamp, 40) : '',
      timeLabel: webTimeLabel(event.timestamp),
      agent,
      session: webClip(maskWebText(typeof event.caller_identity === 'string' ? event.caller_identity : ''), WEB_SESSION_MAX),
      tool,
      target: webTargetOf(event.operation, tool),
      status,
      group,
      variant,
    })
  })
  const counts = state.counts
  for (const row of state.rows) {
    counts.total += 1
    if (row.tool === 'web_fetch') counts.fetch += 1
    else counts.search += 1
    if (row.group === 'asked') counts.asked += 1
    if (row.group === 'auto') counts.auto += 1
    if (row.group === 'blocked') counts.blocked += 1
  }
  if (!state.rows.length) state.status = 'empty'
  return state
}

/** Map a failed read to a fixed state; the error text itself is never shown. */
function webActivityFailure(error) {
  const status = error && typeof error.status === 'number' ? error.status : 0
  const message = error && typeof error.message === 'string' ? error.message : ''
  if (status === 404 || status === 405 || /not permitted to access/.test(message)) return webActivityState('not_available')
  if (status === 401 || status === 403) return webActivityState('owner_required')
  return webActivityState('unavailable')
}

function webActivitySummary(state) {
  const status = state && typeof state.status === 'string' ? state.status : 'unavailable'
  if (status === 'ok') {
    const c = state.counts
    return c.total + ' web calls by the research roles in the last ' + state.scanned + ' KiroCrew log events: fetch ' + c.fetch
      + ', search ' + c.search + '; asked ' + c.asked + ', ran without asking ' + c.auto + ', blocked ' + c.blocked + '.'
  }
  if (status === 'empty') return 'No web calls by the three research roles in the last ' + state.scanned + ' KiroCrew log events.'
  return Object.prototype.hasOwnProperty.call(WEB_STATUS_TEXT, status) ? WEB_STATUS_TEXT[status] : WEB_STATUS_TEXT.unavailable
}

/** What observed calls show per kind: asked first (yes), ran without asking (no), or both (unknown). */
function observedWebAnswers(state) {
  const out = { fetch: null, search: null }
  if (!state || state.status !== 'ok' || !Array.isArray(state.rows)) return out
  for (const [kind, tool] of [['fetch', 'web_fetch'], ['search', 'web_search']]) {
    const rows = state.rows.filter((row) => row.tool === tool)
    const asked = rows.filter((row) => row.group === 'asked').length
    const auto = rows.filter((row) => row.group === 'auto').length
    if (asked || auto) out[kind] = { asks: asked && auto ? 'unknown' : asked ? 'yes' : 'no', asked, auto }
  }
  return out
}

// src/web-switch.mjs
/**
 * Web switch: the owner turns web_fetch and web_search on or off for each of the three research
 * roles, or turns all web off. Venture's own owner-only route does the work
 * (GET/POST /api/apps/venture-control/web-switch); this file reads its answer, builds the request
 * and marks Web activity rows made while a role was switched off, from the toggle history.
 *
 * Every shown string is fixed here; a reason code from the route is mapped, never echoed.
 * This file stays ASCII so the built bundle can carry it byte for byte.
 */
const WEB_SWITCH_PATH = '/api/apps/venture-control/web-switch'
const WEB_SWITCH_ROLES = ['research-opportunity-lead', 'ux-researcher', 'apple-market-researcher']
const WEB_SWITCH_SESSION_NOTE = 'A running session keeps its tools until a new session starts.'
const WEB_SWITCH_SOFT_LABEL = 'soft: not enforced'
const WEB_SWITCH_SCOPE_NOTE = 'Owner only. The switch adds or removes only web_fetch and web_search on these three roles; it changes no other tool, agent or app.'
const WEB_SWITCH_SCHEMA = 'venture.web-switch.v1'
const WEB_SWITCH_MECHANISMS = ['templates', 'soft', 'shipped']
const WEB_SWITCH_ENFORCED_TEXT = 'Enforced: Venture removes the web tools from the role\'s installed template and KiroCrew rebuilds the agent.'
const WEB_SWITCH_FALLBACK_TEXT = 'Enforced switch not available on this KiroCrew, so turning web off is ' + WEB_SWITCH_SOFT_LABEL
  + ': the role gets a prompt that tells it not to use the web, and the web tools stay mounted. KiroCrew applies it when it next rebuilds Venture\'s agents.'
const WEB_SWITCH_STATUS_TEXT = {
  loading: 'Reading the web switch...',
  not_available: 'The web switch is not available on this KiroCrew.',
  owner_required: 'Only the signed-in dashboard owner can use the web switch.',
  refused: 'The web switch refused the change; nothing was changed.',
  unavailable: 'The web switch could not be read just now.',
}
const WEB_SWITCH_TIME_RE = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})$/

function webSwitchState(status) {
  return { status, available: false, reason: '', roles: [], history: [] }
}

function webSwitchLabel(row) {
  if (row.web) return row.mechanism === 'shipped' ? 'Web on (as shipped)' : 'Web on'
  if (row.enforced) return 'Web off (enforced: web tools removed)'
  if (row.mechanism === 'soft') return 'Web off (' + WEB_SWITCH_SOFT_LABEL + ')'
  return 'Web off (not in force yet)'
}

/** Parse the route's answer. Anything malformed reads as unavailable, never as "web on". */
function normalizeWebSwitch(payload) {
  const root = payload !== null && typeof payload === 'object' && !Array.isArray(payload) ? payload : null
  if (!root || root.schema !== WEB_SWITCH_SCHEMA || !Array.isArray(root.roles) || !Array.isArray(root.history)) return webSwitchState('unavailable')
  const roles = []
  for (const row of root.roles) {
    if (!row || typeof row !== 'object' || !WEB_SWITCH_ROLES.includes(row.role)) return webSwitchState('unavailable')
    if (typeof row.web !== 'boolean' || typeof row.enforced !== 'boolean' || typeof row.soft_prompt !== 'boolean') return webSwitchState('unavailable')
    if (!WEB_SWITCH_MECHANISMS.includes(row.mechanism)) return webSwitchState('unavailable')
    const clean = { role: row.role, web: row.web, mechanism: row.mechanism, enforced: row.enforced, soft: row.soft_prompt }
    roles.push({ ...clean, label: webSwitchLabel(clean) })
  }
  if (roles.length !== WEB_SWITCH_ROLES.length || new Set(roles.map((row) => row.role)).size !== roles.length) return webSwitchState('unavailable')
  const history = root.history.filter((entry) => entry && typeof entry === 'object' && WEB_SWITCH_ROLES.includes(entry.role)
    && typeof entry.at === 'string' && (entry.web === 'on' || entry.web === 'off') && WEB_SWITCH_MECHANISMS.includes(entry.mechanism))
    .map((entry) => ({ at: entry.at, role: entry.role, web: entry.web, mechanism: entry.mechanism }))
  return { status: 'ok', available: root.available === true, reason: root.available === true ? '' : 'fallback', roles, history }
}

/** Map a failed read or write to a fixed state; the error text itself is never shown. */
function webSwitchFailure(error) {
  const status = error && typeof error.status === 'number' ? error.status : 0
  const message = error && typeof error.message === 'string' ? error.message : ''
  if (status === 404 || status === 405 || /not permitted to access/.test(message)) return webSwitchState('not_available')
  if (status === 401 || status === 403) return webSwitchState('owner_required')
  if (status === 409) return webSwitchState('refused')
  return webSwitchState('unavailable')
}

function webSwitchAvailability(state) {
  const status = state && typeof state.status === 'string' ? state.status : 'unavailable'
  if (status === 'ok') return state.available ? WEB_SWITCH_ENFORCED_TEXT : WEB_SWITCH_FALLBACK_TEXT
  return Object.prototype.hasOwnProperty.call(WEB_SWITCH_STATUS_TEXT, status) ? WEB_SWITCH_STATUS_TEXT[status] : WEB_SWITCH_STATUS_TEXT.unavailable
}

/** The POST body: one research role on or off, or every role off. */
function webSwitchBody(role, web) {
  if (typeof web !== 'boolean') throw new Error('web switch: web must be true or false')
  if (role === 'all') {
    if (web) throw new Error('web switch: only "turn all web off" is offered')
    return { role: 'all', web: false }
  }
  if (!WEB_SWITCH_ROLES.includes(role)) throw new Error('web switch: unknown role')
  return { role, web }
}

/** The route's answer from its body text; a plain-text refusal reads as null, never as a parse error. */
function webSwitchParse(text) {
  try {
    return typeof text === 'string' && text ? JSON.parse(text) : null
  } catch {
    return null
  }
}

function webSwitchTime(value) {
  const m = typeof value === 'string' ? value.match(WEB_SWITCH_TIME_RE) : null
  if (!m) return NaN
  const ms = m[7] ? Number((m[7] + '00').slice(0, 3)) : 0
  let at = Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]), Number(m[4]), Number(m[5]), Number(m[6]), ms)
  if (m[8] !== 'Z') {
    const sign = m[8][0] === '-' ? -1 : 1
    at -= sign * (Number(m[8].slice(1, 3)) * 60 + Number(m[8].slice(4, 6))) * 60000
  }
  return at
}

/** Per role, the times web was switched off: [{ from, to, mechanism }], to = null while still off. */
function webOffIntervals(history) {
  const out = Object.fromEntries(WEB_SWITCH_ROLES.map((role) => [role, []]))
  if (!Array.isArray(history)) return out
  for (const entry of history) {
    if (!entry || !WEB_SWITCH_ROLES.includes(entry.role)) continue
    const at = webSwitchTime(entry.at)
    if (Number.isNaN(at)) continue
    const list = out[entry.role]
    const open = list.length && list[list.length - 1].to === null ? list[list.length - 1] : null
    if (entry.web === 'off' && !open) list.push({ from: at, to: null, mechanism: entry.mechanism })
    if (entry.web === 'on' && open) open.to = at
  }
  return out
}

/** Web activity rows, each with whileOff: '' or why the call came while that role was off. */
function markWhileOff(activity, history) {
  const state = activity && typeof activity === 'object' ? activity : { status: 'unavailable', rows: [], counts: {} }
  const intervals = webOffIntervals(history)
  let whileOff = 0
  const rows = (Array.isArray(state.rows) ? state.rows : []).map((row) => {
    const at = webSwitchTime(row.time)
    const hit = Number.isNaN(at) ? null : (intervals[row.agent] || []).find((span) => at >= span.from && (span.to === null || at < span.to))
    if (hit) whileOff += 1
    const label = !hit ? '' : hit.mechanism === 'soft' ? 'called while web was off (' + WEB_SWITCH_SOFT_LABEL + ')'
      : 'called while web was off (enforced: a session started before the switch)'
    return { ...row, whileOff: label }
  })
  return { ...state, rows, counts: { ...(state.counts || {}), whileOff } }
}

function webWhileOffSummary(marked) {
  const n = marked && marked.counts && typeof marked.counts.whileOff === 'number' ? marked.counts.whileOff : 0
  return n ? n + ' of these calls were made while that role\'s web was switched off.' : ''
}

// src/apple-team.mjs
/**
 * "Apple team app: present / not present / unknown", read from KiroCrew Core's own agent list.
 *
 * GET /api/agents/installed is Core's installed-agent list (the one session_create resolves an
 * agent name against). Core writes an app's agent as <app>--<agent>.json and keeps the agent's
 * declared name, so "present" needs the Apple conductor's exact declared name in the Apple app's
 * own file. A clean list without it is "not present"; anything else is "unknown". Unknown is
 * handled like not present: real Apple build, test and release work stays a plan in Venture.
 * Only fixed text is shown: no other agent's name, file or description leaves this module.
 * This file stays ASCII so the built bundle can carry it byte for byte.
 */
const APPLE_TEAM_PATH = '/api/agents/installed'
const APPLE_APP = 'apple-engineering-control'
const APPLE_CONDUCTOR = 'apple-engineering-control-conductor'
const APPLE_CONDUCTOR_FILE = APPLE_APP + '--' + APPLE_CONDUCTOR + '.json'
const APPLE_LABELS = { present: 'present', absent: 'not present' }
const APPLE_REASONS = {
  listed: "KiroCrew lists the Apple team app's conductor",
  not_listed: "KiroCrew's agent list has no Apple team app conductor",
  not_app_owned: "an agent with the Apple conductor's name exists, but KiroCrew does not show it as the Apple team app's own",
  unreadable: "KiroCrew's agent list was not in a readable form",
  surface_missing: "this KiroCrew does not offer its agent list to Venture",
  unavailable: "KiroCrew's agent list could not be read just now",
  loading: "reading KiroCrew's agent list",
}

function appleTeamState(status, reason, conductor) {
  const known = status === 'present' || status === 'absent'
  return { status: known ? status : 'unknown', reason: typeof reason === 'string' ? reason : status, conductor: status === 'present' ? conductor : null }
}

/** Parse Core's GET /api/agents/installed answer. Anything that is not a clean list is unknown. */
function normalizeAppleTeam(payload) {
  if (!Array.isArray(payload)) return appleTeamState('unknown', 'unreadable')
  if (!payload.every((row) => row !== null && typeof row === 'object' && !Array.isArray(row))) return appleTeamState('unknown', 'unreadable')
  const named = payload.filter((row) => row.name === APPLE_CONDUCTOR)
  if (!named.length) return appleTeamState('absent', 'not_listed')
  if (named.some((row) => row.filename === APPLE_CONDUCTOR_FILE)) return appleTeamState('present', 'listed', APPLE_CONDUCTOR)
  return appleTeamState('unknown', 'not_app_owned')
}

/** Map a failed read to a fixed state; the error text itself is never shown. */
function appleTeamFailure(error) {
  const status = error && typeof error.status === 'number' ? error.status : 0
  const message = error && typeof error.message === 'string' ? error.message : ''
  if (status === 404 || status === 405 || /not permitted to access/.test(message)) return appleTeamState('unknown', 'surface_missing')
  return appleTeamState('unknown', 'unavailable')
}

/** "handoff" only for a present Apple team app with its exact conductor name; everything else plans. */
function appleTeamRoute(state) {
  return state && state.status === 'present' && state.conductor === APPLE_CONDUCTOR ? 'handoff' : 'plan'
}

function appleTeamLine(state) {
  const status = state && typeof state.status === 'string' ? state.status : 'unknown'
  const label = Object.prototype.hasOwnProperty.call(APPLE_LABELS, status) ? APPLE_LABELS[status] : 'unknown'
  const work = appleTeamRoute(state) === 'handoff'
    ? 'Apple build, test and release work goes to ' + APPLE_CONDUCTOR
    : 'Apple build, test and release work stays a plan in Venture'
  return 'Apple team app: ' + label + ' \u00b7 ' + work
}

function appleTeamTooltip(state) {
  const reason = state && Object.prototype.hasOwnProperty.call(APPLE_REASONS, state.reason) ? APPLE_REASONS[state.reason] : APPLE_REASONS.unavailable
  const next = appleTeamRoute(state) === 'handoff'
    ? 'The Venture conductor proposes the hand-off to ' + APPLE_CONDUCTOR + ' and asks Luis before every start.'
    : "Venture's Apple roles keep it as a written plan; unknown counts as not present."
  return 'Read from KiroCrew\'s own agent list (GET /api/agents/installed) each time this page loads: ' + reason + '. ' + next
}

// src/ControlOverview.tsx
import { jsx, jsxs } from "react/jsx-runtime";
var suiteIndex = suite_display_index_v2_default;
var departments = [
  { id: "chief-of-staff", name: "Control", color: "bg-violet-500", purpose: "Coordinator folder default" },
  { id: "research-opportunity", name: "Research", color: "bg-cyan-500", purpose: "Integrated Venture module" },
  { id: "content-production", name: "Content production", color: "bg-amber-400", purpose: "Venture-owned production roles" },
  { id: "growth-marketing", name: "Growth & Content", color: "bg-emerald-400", purpose: "Venture-owned growth roles" },
  { id: "finance", name: "Finance", color: "bg-rose-400", purpose: "Integrated Venture module" },
  { id: "engineering-platform", name: "Web & AWS Engineering", color: "bg-blue-500", purpose: "Venture-owned engineering roles" },
  { id: "product-design", name: "Product & Design", color: "bg-indigo-400", purpose: "Venture-owned product, research and design roles" },
  { id: "apple-platform", name: "Apple platform", color: "bg-indigo-400", purpose: "Venture-owned Apple-platform planning roles" },
  { id: "apple-ecosystem", name: "Apple ecosystem", color: "bg-fuchsia-400", purpose: "Venture-owned ecosystem roles" },
  { id: "business-clients", name: "Business & Clients", color: "bg-amber-400", purpose: "Venture-owned business roles" },
  { id: "sales", name: "Sales", color: "bg-amber-400", purpose: "Venture-owned sales roles" },
  { id: "customer-success", name: "Customer Success", color: "bg-emerald-400", purpose: "Venture-owned support and account roles" },
  { id: "legal-contracts", name: "Legal & Contracts", color: "bg-violet-500", purpose: "Drafts for Founder or lawyer review" },
  { id: "operations-admin", name: "Operations & Admin", color: "bg-blue-500", purpose: "Tools, access, insurance and company deadlines" },
  { id: "people-contractors", name: "People & Contractors", color: "bg-emerald-400", purpose: "Contractor briefs, onboarding and offboarding" },
  { id: "data-metrics", name: "Data & Metrics", color: "bg-cyan-500", purpose: "Company KPIs and the monthly metrics snapshot" },
  { id: "library", name: "Library", color: "bg-fuchsia-400", purpose: "Research records and evidence" },
  { id: "unassigned", name: "Other Venture roles", color: "bg-slate-400", purpose: "Declared package role without a map card" }
];
var departmentForAgent = new Map(
  suiteIndex.agents.filter((agent) => agent.app === "venture-control").map((agent) => [agent.agentId, agent.departmentId || "unassigned"])
);
function initials(name) {
  return name.split("-").map((part) => part[0]).join("").slice(0, 3).toUpperCase();
}
function time(value) {
  return value ? new Date(value).toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "time unknown";
}
function ControlOverview() {
  const api = useAppApi();
  const info = useAppInfo();
  const { openChat } = useChatLauncher();
  const generation = useRef(0);
  const [view, setView] = useState("company");
  const [readback2, setReadback] = useState("connecting");
  const [agents, setAgents] = useState([]);
  const [observedAt, setObservedAt] = useState(null);
  const [note, setNote] = useState("Reading this app\u2019s materialized agent projection");
  const [webPermission, setWebPermission] = useState(() => normalizeWebPermission(null));
  const [webActivity, setWebActivity] = useState(() => webActivityState("loading"));
  const [webSwitch, setWebSwitch] = useState(() => webSwitchState("loading"));
  const [switchBusy, setSwitchBusy] = useState(false);
  const [switchNotice, setSwitchNotice] = useState("");
  const [appleTeam, setAppleTeam] = useState(() => appleTeamState("loading"));
  const load = useCallback(async () => {
    const token = ++generation.current;
    setReadback("connecting");
    setNote("Reading this app\u2019s materialized agent projection");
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
    void api.get(APPLE_TEAM_PATH).then(
      (value) => {
        if (token === generation.current) setAppleTeam(normalizeAppleTeam(value));
      },
      (error) => {
        if (token === generation.current) setAppleTeam(appleTeamFailure(error));
      }
    );
    try {
      const result = normalizeAppProjection(await api.get("/apps/venture-control/api/projection"), departmentForAgent);
      if (token !== generation.current) return;
      setAgents(result.agents);
      setObservedAt(result.observedAt);
      setReadback(result.status);
      setNote(result.status === "empty" ? "No Venture agents are currently materialized." : "Materialized app-agent configuration observed; runtime execution remains unknown.");
    } catch {
      if (token !== generation.current) return;
      setAgents([]);
      setObservedAt(null);
      setReadback("unavailable");
      setNote("Venture app-agent projection is unavailable. This does not mean that zero agents are admitted.");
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
  const departmentCounts = useMemo(() => new Map(departments.map((department) => [department.id, agents.filter((agent) => agent.department === department.id).length])), [agents]);
  const projectedResearch = agents.some((agent) => agent.name === "research-opportunity-lead");
  const projectedFinance = agents.some((agent) => agent.name === "finance-lead");
  const unknown = readback2 === "unavailable" || readback2 === "connecting";
  const webAnswer = useMemo(() => withObservedWebCalls(webPermission, observedWebAnswers(webActivity)), [webPermission, webActivity]);
  const webCount = webActivity.status === "ok" ? webActivity.counts.total : webActivity.status === "empty" ? 0 : "unknown";
  const webMarked = useMemo(() => markWhileOff(webActivity, webSwitch.history), [webActivity, webSwitch]);
  const nav = [{ key: "company", label: "Company" }, { key: "agents", label: `Agents \xB7 ${unknown ? "unknown" : agents.length}` }, { key: "blueprints", label: `Blueprints \xB7 ${suiteIndex.agents.length}` }, { key: "web", label: `Web activity \xB7 ${webCount}` }];
  return /* @__PURE__ */ jsxs("div", { className: "flex h-full min-h-0 flex-col bg-bg text-text", children: [
    /* @__PURE__ */ jsxs("div", { className: "flex-1 min-h-0 overflow-y-auto px-5 pb-10 md:px-7", children: [
      /* @__PURE__ */ jsx("section", { className: "mb-5 rounded-2xl border border-border bg-bg-hover/40 p-3 shadow-sm", "aria-live": "polite", children: /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap items-center justify-between gap-3", children: [
        /* @__PURE__ */ jsxs("div", { className: "flex min-w-0 items-center gap-3", children: [
          /* @__PURE__ */ jsx("span", { className: `h-2.5 w-2.5 shrink-0 rounded-full ${readback2 === "materialized" ? "bg-emerald-400" : readback2 === "empty" ? "bg-amber-400" : readback2 === "connecting" ? "animate-pulse bg-blue-400" : "bg-slate-400"}` }),
          /* @__PURE__ */ jsxs("div", { children: [
            /* @__PURE__ */ jsx("div", { className: "text-xs font-semibold uppercase tracking-[0.13em]", children: readback2 === "materialized" ? "Materialized Venture agents" : readback2 === "empty" ? "Successful empty materialization" : readback2 === "connecting" ? "Connecting" : "Projection unavailable" }),
            /* @__PURE__ */ jsxs("div", { className: "text-[11px] text-muted", children: [
              note,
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
        /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap gap-2", children: [
          /* @__PURE__ */ jsx(Btn, { onClick: () => void load(), children: "Refresh" }),
          /* @__PURE__ */ jsx(Btn, { onClick: () => openChat({ message: "Review the current Venture scope and choose the appropriate native folder. Do not infer tool grants, model state, or completed work from the Venture dashboard." }), children: "Open KiroCrew chat" })
        ] })
      ] }) }),
      /* @__PURE__ */ jsxs("div", { className: "mb-5 grid grid-cols-2 gap-3 lg:grid-cols-4", children: [
        /* @__PURE__ */ jsx(StatCard, { label: "Materialized agents", value: unknown ? "unknown" : agents.length, accent: true }),
        /* @__PURE__ */ jsx(StatCard, { label: "Research lead", value: unknown ? "unknown" : projectedResearch ? "materialized" : "not materialized" }),
        /* @__PURE__ */ jsx(StatCard, { label: "Finance lead", value: unknown ? "unknown" : projectedFinance ? "materialized" : "not materialized" }),
        /* @__PURE__ */ jsx(StatCard, { label: "AWS operator", value: "unavailable here" })
      ] }),
      /* @__PURE__ */ jsx("div", { className: "mb-5 overflow-x-auto pb-1", children: /* @__PURE__ */ jsx(SegmentedControl, { segments: nav, value: view, onChange: (value) => setView(value) }) }),
      view === "company" && /* @__PURE__ */ jsxs("div", { className: "space-y-5", children: [
        /* @__PURE__ */ jsxs(Card, { children: [
          /* @__PURE__ */ jsxs("div", { className: "mb-4", children: [
            /* @__PURE__ */ jsx(CardTitle, { children: "Venture folder routing" }),
            /* @__PURE__ */ jsx("p", { className: "mt-1 text-[12px] text-muted", children: "This readback lists only Venture roles materialized by Core. A folder default is navigation configuration; it does not grant tools, cloud access, private data, or execution authority." })
          ] }),
          /* @__PURE__ */ jsx("div", { className: "grid gap-3 sm:grid-cols-2 xl:grid-cols-3", children: departments.map((department) => /* @__PURE__ */ jsxs("div", { className: "rounded-xl border border-border p-3", children: [
            /* @__PURE__ */ jsxs("div", { className: "flex items-start justify-between gap-2", children: [
              /* @__PURE__ */ jsxs("div", { className: "flex items-center gap-2", children: [
                /* @__PURE__ */ jsx("span", { className: `h-2.5 w-2.5 rounded-full ${department.color}` }),
                /* @__PURE__ */ jsx("span", { className: "text-sm font-medium", children: department.name })
              ] }),
              /* @__PURE__ */ jsx(Badge, { variant: "muted", children: unknown ? "unknown" : departmentCounts.get(department.id) || 0 })
            ] }),
            /* @__PURE__ */ jsx("p", { className: "mt-2 text-[11px] text-muted", children: department.purpose })
          ] }, department.id)) })
        ] }),
        /* @__PURE__ */ jsxs(Card, { children: [
          /* @__PURE__ */ jsxs("div", { className: "mb-3", children: [
            /* @__PURE__ */ jsx(CardTitle, { children: "AWS & Deployment" }),
            /* @__PURE__ */ jsxs("p", { className: "mt-1 text-[12px] text-muted", children: [
              "The existing ",
              /* @__PURE__ */ jsx("code", { children: "aws-agent" }),
              " belongs to AWS Operations. Core\u2019s app-scoped Venture projection cannot bind or display another app\u2019s agent, so this dashboard reports it as unavailable rather than inventing an admission. Native folder routing remains separate; no AWS call is made."
            ] })
          ] }),
          /* @__PURE__ */ jsx(Badge, { variant: "warn", children: "cross-app binding unavailable" })
        ] }),
        /* @__PURE__ */ jsx(Card, { children: /* @__PURE__ */ jsxs("div", { className: "mb-3", children: [
          /* @__PURE__ */ jsx(CardTitle, { children: "What this surface does not expose" }),
          /* @__PURE__ */ jsx("p", { className: "text-[12px] text-muted", children: "Events, handoffs, approvals, current task, model, token use, tool grants, and completed work are intentionally unavailable in this projection, except the research roles\u2019 web calls under Web activity. Resolve approvals and execution receipts in KiroCrew\u2019s native surfaces." })
        ] }) })
      ] }),
      view === "agents" && /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsxs("div", { className: "mb-4 flex flex-wrap items-start justify-between gap-3", children: [
          /* @__PURE__ */ jsxs("div", { children: [
            /* @__PURE__ */ jsx(CardTitle, { children: "Materialized Venture roles" }),
            /* @__PURE__ */ jsx("p", { className: "mt-1 text-[12px] text-muted", children: "A materialized identity is not proof of runtime availability, tools, or a completed workflow." })
          ] }),
          /* @__PURE__ */ jsx(Badge, { variant: readback2 === "materialized" ? "ok" : "muted", children: readback2 })
        ] }),
        agents.length ? /* @__PURE__ */ jsx("div", { className: "grid gap-2 md:grid-cols-2 xl:grid-cols-3", children: agents.map((agent) => /* @__PURE__ */ jsxs("div", { className: "rounded-xl border border-border p-3", children: [
          /* @__PURE__ */ jsxs("div", { className: "flex items-center gap-3", children: [
            /* @__PURE__ */ jsx("div", { className: "flex h-9 w-9 items-center justify-center rounded-xl border border-border bg-bg-hover text-xs font-semibold", children: initials(agent.name) }),
            /* @__PURE__ */ jsxs("div", { className: "min-w-0", children: [
              /* @__PURE__ */ jsx("div", { className: "truncate text-sm font-medium", children: agent.name }),
              /* @__PURE__ */ jsx("div", { className: "truncate text-[11px] text-muted", children: agent.department })
            ] })
          ] }),
          /* @__PURE__ */ jsxs("div", { className: "mt-3 flex flex-wrap gap-2", children: [
            /* @__PURE__ */ jsx(Badge, { variant: "muted", children: agent.admission }),
            /* @__PURE__ */ jsxs(Badge, { variant: "muted", children: [
              "runtime ",
              agent.state
            ] }),
            /* @__PURE__ */ jsx(Badge, { variant: "muted", children: agent.boundary })
          ] })
        ] }, agent.id)) }) : /* @__PURE__ */ jsx(EmptyState, { title: readback2 === "connecting" ? "Reading the projection\u2026" : readback2 === "unavailable" ? "Projection unavailable; no count is implied" : "No Venture agents are materialized" })
      ] }),
      view === "blueprints" && /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsxs("div", { className: "mb-4", children: [
          /* @__PURE__ */ jsx(CardTitle, { children: "Bundled role blueprint" }),
          /* @__PURE__ */ jsx("p", { className: "mt-1 text-[12px] text-muted", children: "Package metadata is retained for planning and maps a projected agent only after Core materializes that exact same app-owned identity." })
        ] }),
        /* @__PURE__ */ jsx("div", { className: "grid gap-2 md:grid-cols-2 xl:grid-cols-3", children: suiteIndex.agents.map((agent) => /* @__PURE__ */ jsxs("div", { className: "rounded-xl border border-border p-3 text-sm", children: [
          /* @__PURE__ */ jsx("div", { className: "font-medium", children: agent.agentId }),
          /* @__PURE__ */ jsxs("div", { className: "mt-1 text-[11px] text-muted", children: [
            agent.departmentId,
            " \xB7 declared package role"
          ] })
        ] }, agent.agentId)) })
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
              /* @__PURE__ */ jsx("div", { className: "truncate text-sm font-medium", children: row.role }),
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
        "Runtime authority: KiroCrew Core \xB7 Projection origin: materialized app-agent configs \xB7 Last readback: ",
        time(observedAt),
        " \xB7 External network: disabled \xB7 AWS: no cross-app binding"
      ] })
    ] })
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
import { Fragment, jsx as jsx2, jsxs as jsxs2 } from "react/jsx-runtime";
var base = "/api/apps/venture-control";
var tabs = [
  { id: "overview", label: "Overview & agents" },
  { id: "research", label: "Research" },
  { id: "finance", label: "Finance" },
  { id: "delivery", label: "Tasks & Artifacts" },
  { id: "setup", label: "Workspace setup" }
];
var inputClass = "rounded-lg border border-border bg-bg px-3 py-2 text-text w-full";
var buttonClass = "rounded-lg border border-border px-3 py-2 hover:bg-bg-hover disabled:opacity-50";
function useRead(path) {
  const api = useAppApi2(), generation = useRef2(0);
  const [result, setResult] = useState2(null), [error, setError] = useState2(null);
  const [loading, setLoading] = useState2(false), [revision, setRevision] = useState2(0);
  const refresh = useCallback2(() => setRevision((v) => v + 1), []);
  useEffect2(() => {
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
        if (id === generation.current && !abort.signal.aborted) setError(e instanceof Error ? e.message : "Native read failed");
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
function ReadStatus({ view }) {
  return /* @__PURE__ */ jsx2("div", { role: "status", "aria-live": "polite", className: "my-3 text-sm", children: view.loading ? "Reading native state\u2026" : view.error ? /* @__PURE__ */ jsxs2("span", { className: "text-red-500", children: [
    "Unavailable: ",
    view.error
  ] }) : view.result ? /* @__PURE__ */ jsxs2(Fragment, { children: [
    view.result.status === "unavailable" ? `Unavailable: ${view.result.error || "Native service unavailable"}` : view.result.status === "unconfigured" ? view.result.reason : view.result.status === "empty" ? "The native service returned no records in this scope." : `${view.result.items?.length ?? 0} native records`,
    view.result.truncated ? " \u2022 Bounded page; not the complete inventory." : "",
    view.result.observed_at ? /* @__PURE__ */ jsxs2("div", { className: "text-muted text-xs", children: [
      view.result.origin,
      " \xB7 observed ",
      view.result.observed_at
    ] }) : null
  ] }) : "Choose a scope to read." });
}
function ArtifactTable({ view, onSelect }) {
  return /* @__PURE__ */ jsxs2(Fragment, { children: [
    /* @__PURE__ */ jsx2(ReadStatus, { view }),
    view.result?.items?.length ? /* @__PURE__ */ jsx2("div", { className: "overflow-x-auto", children: /* @__PURE__ */ jsxs2("table", { className: "w-full text-sm text-left", children: [
      /* @__PURE__ */ jsx2("thead", { children: /* @__PURE__ */ jsxs2("tr", { children: [
        /* @__PURE__ */ jsx2("th", { className: "p-2", children: "Artifact" }),
        /* @__PURE__ */ jsx2("th", { className: "p-2", children: "Version" }),
        /* @__PURE__ */ jsx2("th", { className: "p-2", children: "Updated" }),
        /* @__PURE__ */ jsx2("th", { className: "p-2", children: "Source" })
      ] }) }),
      /* @__PURE__ */ jsx2("tbody", { children: view.result.items.map((row) => /* @__PURE__ */ jsxs2("tr", { className: "border-t border-border", children: [
        /* @__PURE__ */ jsxs2("td", { className: "p-2", children: [
          /* @__PURE__ */ jsx2("a", { className: "underline", href: artifactHref(row.slug), children: row.name || row.slug }),
          onSelect && row.kind === "json" ? /* @__PURE__ */ jsx2("button", { className: buttonClass + " ml-2", onClick: () => onSelect(row.slug), children: "Inspect scenario" }) : null,
          /* @__PURE__ */ jsx2("div", { className: "text-xs text-muted", children: row.description || "No description supplied" })
        ] }),
        /* @__PURE__ */ jsx2("td", { className: "p-2", children: row.version ?? "unknown" }),
        /* @__PURE__ */ jsx2("td", { className: "p-2", children: row.updated_at ?? "unknown" }),
        /* @__PURE__ */ jsx2("td", { className: "p-2", children: "Native Artifacts" })
      ] }, row.slug)) })
    ] }) }) : null
  ] });
}
function Research() {
  const [slugText, setSlugText] = useState2(""), [slug, setSlug] = useState2(""), [source, setSource] = useState2(""), [page, setPage] = useState2(1);
  const artifacts = useRead(recordPath("artifacts", { module: "research", include_slug: slug }));
  const sources = useRead(recordPath("sources"));
  const knowledge = useRead(source ? recordPath("knowledge", { source_id: source, page: String(page) }) : null);
  return /* @__PURE__ */ jsxs2("section", { "aria-label": "Research", className: "space-y-5", children: [
    /* @__PURE__ */ jsx2("h2", { className: "text-xl font-semibold", children: "Research evidence" }),
    /* @__PURE__ */ jsxs2("p", { className: "text-sm text-muted", children: [
      "Reports come from native Artifacts, not a bundled empty register. By default this view reads the ",
      /* @__PURE__ */ jsx2("code", { children: "venture:research" }),
      " tag. Tags organize records; they do not grant access."
    ] }),
    /* @__PURE__ */ jsxs2("form", { className: "flex flex-wrap gap-2 items-end", onSubmit: (e) => {
      e.preventDefault();
      try {
        if (slugText) artifactHref(slugText);
        setSlug(slugText);
      } catch {
        setSlug("");
      }
    }, children: [
      /* @__PURE__ */ jsxs2("label", { className: "flex-1 min-w-48", children: [
        "Include an existing Artifact by exact slug",
        /* @__PURE__ */ jsx2("input", { className: inputClass, value: slugText, onChange: (e) => setSlugText(e.target.value), placeholder: "Exact saved Artifact slug", pattern: "[a-z0-9][a-z0-9-]{0,199}" })
      ] }),
      /* @__PURE__ */ jsx2("button", { className: buttonClass, type: "submit", children: "Read selected Artifact" }),
      /* @__PURE__ */ jsx2("button", { className: buttonClass, type: "button", onClick: artifacts.refresh, children: "Refresh" })
    ] }),
    /* @__PURE__ */ jsx2(ArtifactTable, { view: artifacts }),
    /* @__PURE__ */ jsx2("hr", { className: "border-border" }),
    /* @__PURE__ */ jsx2("h3", { className: "text-lg font-semibold", children: "Selected Knowledge source" }),
    /* @__PURE__ */ jsx2("p", { className: "text-sm text-muted", children: "Dashboard-owner readback only. This does not prove agent retrieval or publish anything. Select the intended source explicitly. Presence in Knowledge does not certify a review; this page does not read the separate private learner-memory store." }),
    /* @__PURE__ */ jsx2(ReadStatus, { view: sources }),
    /* @__PURE__ */ jsxs2("label", { children: [
      "Source",
      /* @__PURE__ */ jsxs2("select", { className: inputClass, value: source, onChange: (e) => {
        setSource(e.target.value);
        setPage(1);
      }, children: [
        /* @__PURE__ */ jsx2("option", { value: "", children: "Select a source \u2014 no automatic selection" }),
        sources.result?.items?.map((row) => /* @__PURE__ */ jsxs2("option", { value: row.id, children: [
          row.name || row.id,
          " (",
          row.source_type || "unknown type",
          ")"
        ] }, row.id))
      ] })
    ] }),
    /* @__PURE__ */ jsx2(ReadStatus, { view: knowledge }),
    source ? /* @__PURE__ */ jsxs2("div", { className: "flex gap-2 items-center text-sm", children: [
      /* @__PURE__ */ jsx2("button", { className: buttonClass, disabled: page <= 1 || knowledge.loading, onClick: () => setPage((v) => v - 1), children: "Previous page" }),
      /* @__PURE__ */ jsxs2("span", { children: [
        "Page ",
        page
      ] }),
      /* @__PURE__ */ jsx2("button", { className: buttonClass, disabled: knowledge.loading || knowledge.result?.total == null || page * 50 >= knowledge.result.total, onClick: () => setPage((v) => v + 1), children: "Next page" })
    ] }) : null,
    /* @__PURE__ */ jsx2("div", { className: "space-y-3", children: knowledge.result?.items?.map((row) => /* @__PURE__ */ jsxs2("article", { className: "rounded-lg border border-border p-3", children: [
      /* @__PURE__ */ jsx2("h4", { className: "font-semibold", children: row.title || row.id }),
      /* @__PURE__ */ jsx2("p", { className: "text-sm whitespace-pre-wrap", children: row.summary || "No native summary supplied." }),
      /* @__PURE__ */ jsxs2("div", { className: "text-xs text-muted", children: [
        "Item ",
        row.id,
        " \xB7 source ",
        row.source_id,
        " \xB7 status ",
        row.status || "unknown"
      ] })
    ] }, row.id)) })
  ] });
}
function Finance() {
  const api = useAppApi2(), mounted = useRef2(true), operation = useRef2(0);
  const records = useRead(recordPath("artifacts", { module: "finance" }));
  const [fields, setFields] = useState2({ name: "", currency: "", opening_cash: "", monthly_revenue: "", monthly_cost: "", months: 12, assumptions: "", sources: "" });
  const [pending, setPending] = useState2(false), [notice, setNotice] = useState2(""), [scenario, setScenario] = useState2(null);
  useEffect2(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      ++operation.current;
    };
  }, []);
  const change = (key, value) => setFields((v) => ({ ...v, [key]: value }));
  const submit = async (e) => {
    e.preventDefault();
    if (pending) return;
    const op = ++operation.current;
    setPending(true);
    setNotice("");
    setScenario(null);
    try {
      const payload = { ...fields, currency: fields.currency.toUpperCase(), assumptions: fields.assumptions.split("\n").map((x) => x.trim()).filter(Boolean), sources: fields.sources.split("\n").map((x) => x.trim()).filter(Boolean) };
      const response = await api.raw(base + "/records/finance/scenarios", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      const saved = parseBody(response.status, await response.text());
      const problem = failure(response.ok, response.status, saved, "saved-and-read-back");
      if (mounted.current && op === operation.current) {
        if (problem) setNotice("Not saved: " + problem);
        else {
          setScenario(saved);
          setNotice("Native Artifact saved and read back: " + saved.artifact.slug);
          records.refresh();
        }
      }
    } catch (e2) {
      if (mounted.current && op === operation.current) setNotice("Not confirmed: " + (e2 instanceof Error ? e2.message : "save failed") + ". Check native Artifacts before retrying.");
    } finally {
      if (mounted.current && op === operation.current) setPending(false);
    }
  };
  const inspect = async (slug) => {
    if (pending) return;
    const op = ++operation.current;
    setNotice("Reading current scenario version\u2026");
    setScenario(null);
    try {
      const r = await api.raw(base + "/records/finance/scenarios/" + encodeURIComponent(slug), { method: "GET" });
      const value = parseBody(r.status, await r.text());
      const problem = failure(r.ok, r.status, value, "live");
      if (mounted.current && op === operation.current) {
        if (problem) setNotice("Not read: " + problem);
        else {
          setScenario(value);
          setNotice("Read from native Artifact " + slug);
        }
      }
    } catch (e) {
      if (mounted.current && op === operation.current) setNotice(e instanceof Error ? e.message : "Read failed");
    }
  };
  return /* @__PURE__ */ jsxs2("section", { "aria-label": "Finance", className: "space-y-5", children: [
    /* @__PURE__ */ jsx2("h2", { className: "text-xl font-semibold", children: "Finance scenarios" }),
    /* @__PURE__ */ jsx2("p", { className: "text-sm text-muted", children: "Live, versioned native Artifacts. Forecasts remain separate from actuals. No bank access, commitment, purchase or payment is performed." }),
    /* @__PURE__ */ jsx2("button", { className: buttonClass, onClick: records.refresh, children: "Refresh native scenarios" }),
    /* @__PURE__ */ jsx2(ArtifactTable, { view: records, onSelect: inspect }),
    /* @__PURE__ */ jsxs2("details", { className: "rounded-lg border border-border p-4", children: [
      /* @__PURE__ */ jsx2("summary", { className: "font-semibold cursor-pointer", children: "Create a bounded cash-flow scenario" }),
      /* @__PURE__ */ jsxs2("form", { onSubmit: submit, className: "grid gap-3 mt-4 sm:grid-cols-2", children: [
        /* @__PURE__ */ jsxs2("label", { children: [
          "Scenario name",
          /* @__PURE__ */ jsx2("input", { required: true, maxLength: 160, className: inputClass, value: fields.name, onChange: (e) => change("name", e.target.value) })
        ] }),
        /* @__PURE__ */ jsxs2("label", { children: [
          "Currency (explicit code)",
          /* @__PURE__ */ jsx2("input", { required: true, pattern: "[A-Za-z]{3}", maxLength: 3, className: inputClass, value: fields.currency, onChange: (e) => change("currency", e.target.value) })
        ] }),
        [["opening_cash", "Opening cash"], ["monthly_revenue", "Monthly revenue"], ["monthly_cost", "Monthly cost"]].map(([key, label]) => /* @__PURE__ */ jsxs2("label", { children: [
          label,
          /* @__PURE__ */ jsx2("input", { required: true, inputMode: "decimal", pattern: "(?:0|[1-9][0-9]{0,14})(?:\\.[0-9]{1,2})?", className: inputClass, value: fields[key], onChange: (e) => change(key, e.target.value) })
        ] }, key)),
        /* @__PURE__ */ jsxs2("label", { children: [
          "Horizon in months",
          /* @__PURE__ */ jsx2("input", { required: true, type: "number", min: 1, max: 120, className: inputClass, value: fields.months, onChange: (e) => change("months", Number(e.target.value)) })
        ] }),
        /* @__PURE__ */ jsxs2("label", { children: [
          "Assumptions (one per line)",
          /* @__PURE__ */ jsx2("textarea", { required: true, maxLength: 2e4, className: inputClass, value: fields.assumptions, onChange: (e) => change("assumptions", e.target.value) })
        ] }),
        /* @__PURE__ */ jsxs2("label", { children: [
          "Sources, or explicitly labelled owner estimates",
          /* @__PURE__ */ jsx2("textarea", { required: true, maxLength: 2e4, className: inputClass, value: fields.sources, onChange: (e) => change("sources", e.target.value) })
        ] }),
        /* @__PURE__ */ jsx2("p", { className: "sm:col-span-2 text-xs text-muted", children: "This saves your entered assumptions and deterministic calculations as a native JSON Artifact. It does not mark them verified or publish them to Knowledge." }),
        /* @__PURE__ */ jsx2("button", { disabled: pending, className: buttonClass, type: "submit", children: pending ? "Saving and reading back\u2026" : "Save scenario to native Artifacts" })
      ] })
    ] }),
    /* @__PURE__ */ jsx2("p", { role: "status", "aria-live": "polite", className: "text-sm", children: notice }),
    scenario?.scenario ? /* @__PURE__ */ jsxs2("div", { className: "rounded-lg border border-border p-4 overflow-x-auto", children: [
      /* @__PURE__ */ jsxs2("h3", { className: "font-semibold", children: [
        scenario.scenario.inputs.name,
        " \u2014 forecast, not actuals"
      ] }),
      /* @__PURE__ */ jsx2("p", { className: "text-sm", children: scenario.scenario.formula }),
      /* @__PURE__ */ jsxs2("p", { className: "text-sm", children: [
        "Currency ",
        scenario.scenario.inputs.currency,
        " \xB7 Monthly net ",
        scenario.scenario.net_monthly,
        " \xB7 Runway ",
        scenario.scenario.runway_months ?? "not finite under these assumptions"
      ] }),
      /* @__PURE__ */ jsxs2("a", { className: "underline text-sm", href: artifactHref(scenario.artifact.slug), children: [
        "Native Artifact ",
        scenario.artifact.slug,
        ", version ",
        scenario.artifact.version
      ] }),
      /* @__PURE__ */ jsxs2("table", { className: "w-full text-sm mt-3", children: [
        /* @__PURE__ */ jsx2("thead", { children: /* @__PURE__ */ jsxs2("tr", { children: [
          /* @__PURE__ */ jsx2("th", { children: "Month" }),
          /* @__PURE__ */ jsx2("th", { children: "Revenue" }),
          /* @__PURE__ */ jsx2("th", { children: "Cost" }),
          /* @__PURE__ */ jsx2("th", { children: "Cash" })
        ] }) }),
        /* @__PURE__ */ jsx2("tbody", { children: scenario.scenario.months.map((r) => /* @__PURE__ */ jsxs2("tr", { children: [
          /* @__PURE__ */ jsx2("td", { children: r.month }),
          /* @__PURE__ */ jsx2("td", { children: r.revenue }),
          /* @__PURE__ */ jsx2("td", { children: r.cost }),
          /* @__PURE__ */ jsx2("td", { children: r.cash })
        ] }, r.month)) })
      ] }),
      scenario.scenario.limitations.map((x) => /* @__PURE__ */ jsx2("p", { className: "text-xs text-muted mt-2", children: x }, x))
    ] }) : null
  ] });
}
function Delivery() {
  const [draft, setDraft] = useState2(""), [lane, setLane] = useState2("");
  const tasks = useRead(lane ? recordPath("tasks", { lane }) : null);
  const artifacts = useRead(recordPath("artifacts", { module: "all", session: lane }));
  return /* @__PURE__ */ jsxs2("section", { className: "space-y-4", children: [
    /* @__PURE__ */ jsx2("h2", { className: "text-xl font-semibold", children: "Native Tasks & Artifacts" }),
    /* @__PURE__ */ jsx2("p", { className: "text-sm text-muted", children: "No second task runner or artifact store. Select an exact native task lane/session for bounded task readback. The lane and artifact-origin session can differ for child runs; verify native identities." }),
    /* @__PURE__ */ jsxs2("form", { className: "flex gap-2", onSubmit: (e) => {
      e.preventDefault();
      setLane(draft);
    }, children: [
      /* @__PURE__ */ jsxs2("label", { className: "flex-1", children: [
        "Native lane/session",
        /* @__PURE__ */ jsx2("input", { className: inputClass, value: draft, onChange: (e) => setDraft(e.target.value), maxLength: 256 })
      ] }),
      /* @__PURE__ */ jsx2("button", { className: buttonClass, children: "Read scope" })
    ] }),
    /* @__PURE__ */ jsx2(ReadStatus, { view: tasks }),
    tasks.result?.items?.map((r, i) => /* @__PURE__ */ jsxs2("div", { className: "rounded-lg border border-border p-3 text-sm", children: [
      /* @__PURE__ */ jsx2("strong", { children: r.task_id || r.id }),
      " \xB7 ",
      r.state ?? "unknown",
      /* @__PURE__ */ jsx2("p", { children: r.wait_reason || "" }),
      /* @__PURE__ */ jsxs2("small", { children: [
        "Lane: ",
        r.lane,
        " \xB7 kind: ",
        r.kind
      ] })
    ] }, r.task_id || r.id || i)),
    /* @__PURE__ */ jsx2("h3", { className: "text-lg font-semibold", children: "Venture-tagged deliverables" }),
    /* @__PURE__ */ jsx2(ArtifactTable, { view: artifacts })
  ] });
}
function Setup() {
  return /* @__PURE__ */ jsxs2("section", { className: "space-y-4", children: [
    /* @__PURE__ */ jsx2("h2", { className: "text-xl font-semibold", children: "One installation, one Sessions root" }),
    /* @__PURE__ */ jsx2("p", { children: "Research and Finance are internal modules of this Venture package. AWS remains the existing shared operator; this installation never creates a duplicate AWS executor." }),
    /* @__PURE__ */ jsx2("p", { children: "The owner setup reuses explicitly selected folder IDs. It does not move your old Venture folder beneath another Venture folder, change ownership, or silently change inherited defaults. Existing chats stay where their identities say they are." }),
    /* @__PURE__ */ jsx2("a", { className: buttonClass + " inline-block", href: base + "/workspace", children: "Open native owner folder preview" }),
    /* @__PURE__ */ jsx2("p", { className: "text-sm text-muted", children: "Use Control for new coordinator conversations. A source build, enabled package or displayed folder is not proof of live delegation. Agent capabilities remain individually approved." })
  ] });
}
function App() {
  const [tab, setTab] = useState2("overview");
  return /* @__PURE__ */ jsxs2("div", { className: "flex h-full min-h-0 flex-col bg-bg text-text", children: [
    /* @__PURE__ */ jsx2(PageHeader2, { title: "Venture", subtitle: "One package \xB7 Control, Research, Finance and delivery" }),
    /* @__PURE__ */ jsx2("nav", { "aria-label": "Venture departments", className: "flex flex-wrap gap-2 px-4 pb-3 border-b border-border", children: tabs.map((t) => /* @__PURE__ */ jsx2("button", { "aria-current": tab === t.id ? "page" : void 0, className: buttonClass + (tab === t.id ? " bg-bg-hover font-semibold" : ""), onClick: () => setTab(t.id), children: t.label }, t.id)) }),
    /* @__PURE__ */ jsx2("div", { className: "flex-1 min-h-0 overflow-auto", children: tab === "overview" ? /* @__PURE__ */ jsx2(ControlOverview, {}) : /* @__PURE__ */ jsx2("div", { className: "p-4 sm:p-6", children: tab === "research" ? /* @__PURE__ */ jsx2(Research, {}) : tab === "finance" ? /* @__PURE__ */ jsx2(Finance, {}) : tab === "delivery" ? /* @__PURE__ */ jsx2(Delivery, {}) : /* @__PURE__ */ jsx2(Setup, {}) }) })
  ] });
}
export {
  App as default
};
