# FieldBrief design contract

**Premium means a reliable, legible, deliberate tool—not a layer of transparent cards.**
This folder is the canonical machine-readable contract. Values are our starting design decisions, not verbatim Apple standards.

- [Tokens](tokens.json): semantic roles and dimensions. Run `python3 scripts/generate_design_tokens.py` after an approved edit.
- [Screen contracts](screen-contracts.json): target states versus actual implementation; never present planned states as delivered.
- [Review matrix](review-matrix.json): evidence to collect from a candidate on real Apple runtimes.

Read the [design brief](../docs/design/DESIGN_BRIEF.md), [component rules](../docs/design/DESIGN_SYSTEM.md), [Liquid Glass guidance](../docs/design/LIQUID_GLASS.md), and [review runbook](../docs/design/VISUAL_REVIEW.md).

Static checks can find omissions. They cannot certify aesthetics, real contrast over moving photos, VoiceOver usability, performance, or App Review approval. The Debug gallery is a synthetic inspection harness, not a finished product screenshot.
