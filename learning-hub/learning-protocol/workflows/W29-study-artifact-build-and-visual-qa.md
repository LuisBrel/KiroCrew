# W29 — Study Artifact Build and Visual QA

## Trigger

A validated content contract exists.

## Participants

Study Pack Publisher, Document QA Engineer, Verification Engineer, Accessibility Adapter, Quality Auditor.

Review the authoring asset choices against `docs/design/teaching-asset-selection.md`. Changed diagrams, parameters and narration require renewed review; preserve complete text explanations and accessible controls.

## Steps

1. Build one comprehensive `Study_Guide.docx`, including full solutions, practice, explanatory answers and revision. Separate component exports require an explicit request.
2. Build the static course roadmap and generation report.
3. Verify course identity, hierarchy, complete unit routes, glossary groups, repeated answer-key questions, example IDs and navigation.
4. Run the no-renderer OOXML scan.
5. Render every document page with the available engine.
6. Inspect every page at 100 percent for equations, tables, figures, clipping, spacing, hierarchy, links, and accessibility.
7. Record defects by document and page.
8. Repair the contract or renderer source; rebuild rather than relying on untracked final-file edits.
9. Re-render and inspect all affected pages.
10. Issue a PASS/BLOCKED release decision.

## Outputs

One unified learner guide, optional roadmap, build report, render report, page images, defect log, and QA verdict.

## Completion gate

Latest content and render evidence passes with no blocker/high defects and no raw pseudo-LaTeX or leaked internal paths.

## Owner rule: model-generated animation only

For all character, scene and animated concept video, read `docs/learning-media/VIDEO_MODEL_ONLY.md`. Never use hand/script drawing, SVG/canvas puppets or deterministic scene animation as a fallback. Exact overlays and static mathematical representations are separate. The prior local drawing-video routes are retired; an unavailable model route must report unavailable. This owner decision overrides older skill/workflow suggestions.
