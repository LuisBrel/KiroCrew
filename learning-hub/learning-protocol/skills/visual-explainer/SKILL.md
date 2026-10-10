---
name: visual-explainer
description: "Use when a diagram, graph, geometric representation, timeline, concept map, flowchart, table, animation plan, or other visual would materially improve understanding or reveal structure that prose alone obscures."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: teaching
---

# Visual Explainer

Read `docs/design/teaching-asset-selection.md`: reuse a suitable asset, adapt a fitting template, or create a new supported asset when the learning question requires it. Check source fit and changed bytes; keep the learner action and text alternative.

## Procedure

1. Identify the learning decision the visual must support.
2. Choose the appropriate form: number line, graph, geometry, process flow, dependency graph, timeline, comparison table, system diagram, state machine, or annotated screenshot.
3. Define every visual encoding: axes, units, symbols, arrows, colors, and scale.
4. Remove decorative elements that do not carry meaning.
5. Pair the visual with a guided reading sequence.
6. Ask the learner to predict, label, trace, or reconstruct part of it.
7. Provide a text alternative and preserve source/provenance for data visuals.
8. Verify graph values or geometry with a tool when possible.

## Quality gates

- visual answers a specific question
- labels and units are complete
- scale is not misleading
- no hidden color-only distinction
- mathematical/data correctness verified
- learner performs an action with the visual

## References

Load `references/visual-selection.md` and `references/accessibility.md`.

## Owner rule: model-generated animation only

For all character, scene and animated concept video, read `docs/learning-media/VIDEO_MODEL_ONLY.md`. Never use hand/script drawing, SVG/canvas puppets or deterministic scene animation as a fallback. Exact overlays and static mathematical representations are separate. The prior local drawing-video routes are retired; an unavailable model route must report unavailable. This owner decision overrides older skill/workflow suggestions.
