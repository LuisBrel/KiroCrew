# Apple Protocol integration contract

This directory is the Apple App Engineering capability module, not a second team.
The parent `agent-system/CORE_CONTRACT.md`, canonical role/skill/source registries,
and the explicit selected product profile govern all tasks.

## Roots and ownership

`PROTOCOL_ROOT` is the parent kit directory; `APP_KIT_ROOT` is this directory.
Paths within the 34 entry-point skill cards and their linked guides are relative
to APP_KIT_ROOT. The 97 retained specialist references use PROTOCOL_ROOT paths.
`REPO_ROOT` is the explicitly selected customer application's repository.
Never infer that a source archive, template, account example or screenshot grants
permission to execute an external action or change a customer's project scope.

## One canonical system

The parent skill registry supplies role routing, entry skills, companion skills
and specialist references. The nested `.agents/registry.json` is a generated view.
The parent source catalog is authoritative; `research/sources.json` and the older
YAML source list are generated views. Record updates in the parent catalog and
regenerate, not in two independently maintained source inventories.
The app-kit `compliance/release-gates.json` is the canonical Apple-release catalog;
parent quality procedures supply evidence to it, not a competing release decision.

## Product and execution separation

FieldBrief is an included starter/example product profile. Its local-only V1,
pricing hypotheses and iOS deployment minimum are not rules for every future app.
Select the FieldBrief profile explicitly before applying those product decisions.
General skills can be used for other iOS, iPadOS or macOS apps. Backend, accounts,
cloud AI, subscriptions, social content and extra platforms are conditional.
The Python control-plane engine remains a clearly labeled simulator. Real code
changes use a supervised coding client with its actual sandbox/permissions and
source-bound command/test evidence; adding this library does not activate it.

## Premium frontend

Use design-system, swiftui-frontend, accessibility-localization and visual-quality
for screen work. Add liquid-glass for material/navigation changes. Native controls,
readable content, available-window adaptation and appropriate motion come before
decoration. Inspect rendered output and accessibility; a gallery/test receipt is
not an independent visual approval. Never invent saved, purchased or synced state.

## Discovery has one location

Canonical skill source cards are in `skills/`, not a nested `.agents/skills`.
Only the parent `kit/.agents/skills` exposes the 34 entry skills to the coding
client. This prevents duplicate skill names when launching within the module.
The nested `.agents/registry.json` and routes are data projections, not another
auto-discovered skill tree. Old 97 cards remain explicitly routed references.
