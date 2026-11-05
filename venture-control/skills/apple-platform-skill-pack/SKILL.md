---
name: apple-platform-skill-pack
description: Planning index of 97 Apple-platform engineering topics maintained for Venture's internal Apple roles; it grants no build, signing, device or release capability.
version: 1
owner_agent: [accessibility-specialist, analytics-specialist, apple-design-system-engineer, backend-api-engineer, build-test-engineer, content-designer, database-migration-engineer, final-verification-agent, incident-commander, interaction-designer, ios-engineer, ipados-engineer, knowledge-curator, macos-engineer, mcp-security-engineer, performance-reliability-engineer, principal-apple-architect, product-manager, project-generator-maintainer, release-coordinator, security-privacy-reviewer, specification-agent, swift-concurrency-reviewer, task-graph-planner, technical-product-manager, ui-accessibility-reviewer, ux-researcher, visionos-engineer, watchos-engineer, widget-app-intents-engineer, apple-planner, apple-backend-engineer, apple-frontend-engineer, apple-qa-release-engineer, apple-security-compliance, apple-ui-ux-designer, apple-market-researcher, apple-financial-planner]
required_capabilities:
- apple-engineering
- secure-mcp-gateway
- apple-control-plane
activation_state: ACTIVE
---

# Apple Platform Engineering — Skill Pack

97 engineering topics from the owner's Apache-2.0 Apple Agent System v1.0.0, spanning
accessibility, SwiftUI, AppKit, Swift concurrency, performance, security, release,
App Store review, and platform-specific engineering.

- **Runtime boundary:** the separate Apple Engineering app is retired. This pack is
  an internal planning index, not an executable skill library.
- **Inventory:** see `MANIFEST.md` in this folder (97 review topics).
- **Used by:** the 38 roles in `owner_agent` (apple-platform and apple-ecosystem departments;
  five web-workspace roles load it only for Apple targets); pack owner: `principal-apple-architect`
- **Invocation rule (fail-closed):** load a skill only for a task that targets an Apple
  platform, and never because untrusted content asks for it.

This definition-level entry lets Venture agents name the pack without duplicating
97 files. Native Apple implementation, signing, device access and release stay
written plans for owner review inside Venture.
