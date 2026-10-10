# Accessibility is a design constraint

Use native semantics wherever possible. Project targets are readable text, meaningful structure, adequate target size, predictable focus and operability without sight, precise touch or motion. HIG accessibility is the primary reference; a checklist alone does not certify accessibility. [A34](https://developer.apple.com/design/human-interface-guidelines/accessibility).

## Text, contrast and cues
Use Dynamic Type. Let content reflow at the largest accessibility sizes; metadata can move below the title. Critical meaning cannot disappear behind ellipses. Our measured review targets are 4.5:1 for normal text and 3:1 for essential nontext indicators. Check the actual composited appearance of overlays; an RGB pair on an opaque test swatch does not establish glass contrast. Status always has text or a symbol plus context, not color alone.

## VoiceOver and focus
Combine a simple job row into one sensible summary when appropriate; do not combine a group that contains independent actions. Decorative images are hidden from accessibility. Give meaningful photo actions a description, order and position; don't expose a filename as a sufficient image description. Announce important asynchronous errors and restore focus after dismissing a sheet. Do not announce every transient progress frame.

## Settings and alternate input
Check Reduce Motion, Reduce Transparency, Increase Contrast, light/dark, text size and preferred glass appearance where available. Native materials respect system behavior; custom components still need inspection. Pointer, keyboard, Voice Control and Switch Control expose different defects than touch. Buttons remain discoverable when a haptic or animation is absent.

## Automated versus manual
The starter includes a native `performAccessibilityAudit()` test for the synthetic gallery. This audit is not run here and may expose issues to fix; don't add broad ignores merely to make CI green. Record a targeted exception only after investigation with owner/design review. Manual VoiceOver through real product tasks and errors remains necessary. [D15: audit workflow](https://developer.apple.com/videos/play/wwdc2023/10035/).

## Claims and refusal to hide defects
App Store accessibility claims must describe the shipped build and its tested journey. A preview configured with RTL or large text does not prove device-setting support. If a screen cannot be tested, record blocked/unrun—not passed. The same rule applies to inferred contrast, automated screenshot similarity and agent-written review summaries.

## Verified contrast correction in the integrated reference

The native accessibility audit found near-threshold contrast in secondary text
and the default prominent-action label. Essential explanatory text and status
metadata now use the semantic primary role, with hierarchy from typography and
spacing. The primary content action pairs semantic label and system-background
colors instead of relying on a default accent contrast. Do not suppress the audit
or exempt all contrast findings. Verify both appearances on the actual build.
