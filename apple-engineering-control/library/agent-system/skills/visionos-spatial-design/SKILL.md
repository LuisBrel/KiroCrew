---
name: visionos-spatial-design
description: "Design and review visionOS spatial experiences: choosing windows, volumes or immersive spaces, ornaments, comfortable placement and depth, eye and hand input, motion comfort and shared-space manners."
---

> Reference card for the `design-system` entry skill, loaded directly by the agents that need it.

# visionOS Spatial Design

## Purpose

In visionOS the room is part of the interface. A good spatial app starts in a window, earns more space only when the
content needs it, keeps people comfortable, and never surprises them with motion or sudden immersion.

## Required inputs

Follow the **Required inputs** section of `agent-system/CORE_CONTRACT.md`. In addition you need: the scenes the app
declares (windows, volumes, immersive spaces), the content that genuinely needs depth, and whether a Vision Pro
device or only the simulator is available (device-only checks are NOT RUN on the simulator).

## Procedure

1. Pick the container: a window for most UI; a volume for a bounded 3D object people walk around; an immersive space
   only for experiences that need the whole surrounding, entered by an explicit user action and always exitable.
2. Start in the shared space: the app opens as a window next to other apps; full immersion is opt-in, with a clear
   way back.
3. Placement and comfort: keep primary content in front of the user at a comfortable distance and height; avoid
   content that forces head turns or looking up for long; never attach content rigidly to the head.
4. Ornaments and controls: put toolbars and tab bars in ornaments attached to the window edge; keep controls large
   enough for eye targeting, spaced apart, with a visible hover effect on every interactive element.
5. Input: every action works with look-and-pinch; direct touch and hardware keyboards are extras, not requirements.
   Do not rely on precise gaze dwelling.
6. Materials and depth: use the system glass material for windows so they stay legible in any room; use depth to show
   hierarchy, not decoration; keep text on flat, legible surfaces.
7. Motion and sound: no sudden camera-like movement of the world; fade and scale transitions respect Reduce Motion;
   spatial audio supports, never replaces, visual feedback.
8. Accessibility: VoiceOver, Dwell Control and Pointer Control reach every action; text scales with Dynamic Type.

## Validation

- Simulator captures of each scene type, plus a device run for comfort and placement, or that run marked NOT RUN.
- Entering and leaving every immersive space works from the UI alone.
- Every interactive element shows a hover effect and responds to look-and-pinch.

## Stop conditions

Follow the **Stop conditions** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill. Also stop and
hand back when the check needs a device, simulator or Xcode run this host cannot do: record it as
`NOT_RUN_ENVIRONMENT_UNAVAILABLE` with the exact Mac step.

## Output

Follow the **Output** section of `agent-system/CORE_CONTRACT.md`, loaded with this skill.

## References

- Apple Human Interface Guidelines (the current page for each topic below; re-read it at implementation time,
  this card summarizes the review in our own words and does not reproduce Apple text):
  https://developer.apple.com/design/human-interface-guidelines
- `agent-system/registries/skills-index.yaml` - owner, triggers and replacement entry skill.

Last verified: 2026-10-08
Verification status: written for the KiroCrew package; platform behavior still depends on the declared host toolchain.
Responsible persona: `visionos-engineer`
Required recheck interval: 90 days.
