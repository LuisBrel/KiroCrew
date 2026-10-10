# Design research notes — v2.2

Research label: 7 September 2026, Europe/Madrid. Timestamped semantic records use UTC. Primary source URLs and exact reviewed scope are in `sources.json` (D01–D15 plus A34). These are original synthesis and product decisions, not full copies of Apple's documentation.

## Findings applied
Apple's material guidance distinguishes the functional layer from content; the kit therefore does not fill every card with glass. Current API availability requires explicit runtime guards without unnecessarily raising the product minimum. Native buttons carry familiar behavior; project components concentrate on evidence readability and truthful state. Typography, semantic colors, resizing, assistive input and measured performance are part of the quality contract, not optional cleanup. Branding guidance supports distinctive content without replacing familiar platform structure.

WWDC26 design/prototyping sessions were used for principles and workflow, not as permission to introduce beta-only APIs. iOS 26 code is still subject to actual Mac compilation and runtime verification.

## Review closures and limitations
A27 App Sandbox, A28 notarization and A34 accessibility were read through their official structured documentation. This resolves their former page-review gap, not native implementation/testing. Eight retained references remain incomplete: six detailed API/privacy pages (A11,A12,A16,A17,A33,A36) and two competitor listings (M05,M07). Relevant earlier WWDC companion material is retained, but is not mislabeled as a full current symbol reference.

The container's public network cannot resolve the source domains; web-tool research and container HTTP baselines are separate transports. No hash was invented from a search excerpt. The new DocC mechanism has fixture coverage; exact live endpoints must still be observed on the target network and deliberately reviewed before establishing comparison baselines.
