# Observe and test the native application


**Load:** `xcodebuildmcp`, `swiftui-frontend`, `qa-testing`, `accessibility-localization`, `performance-energy`.

1. Confirm exact repo/worktree, scheme, build configuration, app bundle ID and simulator ID. Discover actual available tools; do not reuse tool names or session defaults from another project.
2. Acquire exclusive use of that simulator. Start from a documented dataset: synthetic customer, non-sensitive images and explicit permission state. Preserve a separate upgrade/migration dataset; reinstalling on every test hides persistence defects.
3. Build, install and launch the intended bundle. Inspect logs/crashes before interacting. Record version/build and destination. MCP success is not a waiver of native signing or build errors.
4. Exercise the complete path: create job → select photos → edit/reorder notes → relaunch → export report → back up → restore. Include denied/limited permission, canceled photo selection, missing media, no space, long text, many photos and interrupted export.
5. Prefer accessibility identifiers and semantic UI queries. Screenshots supplement assertions; coordinate taps alone are brittle. Inspect Dynamic Type, VoiceOver reading order, contrast, reduced motion, keyboard and iPad resizing where supported.
6. Save redacted screenshots/logs and `.xcresult` or native test artifacts. Do not capture real customer documents in a cloud coding-agent session without explicit authority.
7. Independently run `xcodebuild` without unreviewed macro/plugin bypasses. Retain native test evidence. Investigate a pass discrepancy rather than choosing the more favorable tool.
8. Repeat hardware-dependent scenarios on a real device, only after the owner's explicit yes for the device and build (installing on hardware needs a development signature, so the owner runs that install): camera, photo permissions, file sharing, offline relaunch, interruption, memory, performance and actual purchase sandbox. Simulator evidence cannot replace these checks.

**Stop:** a host without macOS and Xcode (record every step NOT RUN with the reason and hand it back as a Mac step), simulator allocated to another agent, inaccessible tools, visual-only test asserted as functional, or native build not verified. Do not erase all simulators or disable OS protections as troubleshooting shortcuts.
**Output:** test scenario/result matrix tied to build and commit, failures with reproduction steps, screenshots plus automated assertions. Sources T02–T10, A19/A32/A33/A34.
