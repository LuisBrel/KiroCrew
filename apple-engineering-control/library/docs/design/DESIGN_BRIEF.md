# FieldBrief: premium frontend brief

## Product promise and design posture
Help a maintenance professional document completed work and send a useful report. The interface should feel calm, precise and trustworthy in a busy environment. Prioritize finding the correct job, recognizing its evidence, editing an observation and knowing whether the work was saved. Visual ornament must not compete with a damaged hinge, a meter reading, a caption or a missing-photo warning.

**Our hierarchy:** real work first; actions second; brand detail third. A successful screen communicates its purpose, current state and next action without tutorial copy. These are project decisions inspired by Apple's design and branding guidance, not a promise that a certain visual style improves sales. [D11: principles](https://developer.apple.com/videos/play/wwdc2026/250/) · [D12: brand](https://developer.apple.com/videos/play/wwdc2026/251/).

## What distinguishes it
Use consistent information density, useful photo ordering, careful captions, editorially restrained typography, dependable system interactions and readable reports. Let recognizable job content and document quality establish identity. No gradients behind every form, enormous marketing headers inside a working screen, repetitive pill badges, fake activity graphs, decorative dashboard numbers or generic AI imagery.

Use one primary action for the current state. Secondary actions belong in contextual menus or clear supporting positions. Destruction stays discoverable but does not compete with creation. Do not add tabs merely because consumer apps have tabs; the initial hierarchy is jobs → job → observation/report, plus data/settings.

## First-session experience
Let the user see what a job and report mean before asking for optional permissions or a purchase. If a synthetic sample is used, identify it explicitly and make its removal easy. The current prototype is different: it MUST show that changes are not saved. Never camouflage that warning as tiny gray legal text to make screenshots prettier.

## Scope versus reference gallery
The bundled gallery demonstrates tokens, content cards, errors, status and native controls using artificial text. It does not implement photo capture, PDF, storage or commerce. The target screen contract in `design/screen-contracts.json` includes states still to build. Reviewers must evaluate the actual candidate, not approve the whole app after inspecting the gallery.

## Brand deliverables requiring approval
Working name and logo clearance, accent direction, final icon, support tone, report template and screenshot copy remain owner/design decisions. Default to native tint and system typography until those are approved. Brand cannot excuse breaking native Back, menus, sheets, keyboard, accessibility or data export.

**Design acceptance:** can a new user understand what is real, what is saved, what is happening, and what to do next? A visually attractive screen that fails this is rejected.
