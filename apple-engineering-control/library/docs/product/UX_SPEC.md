# UX specification
## Information architecture
Use a native tab or navigation structure: **Jobs**, **Templates** (Pro), **Settings**. Keep paid UI discoverable but never interrupt first report creation with a compulsory subscription screen. The draft must be useful offline before any sale.

Jobs has Active/Archived filtering, search and a clear Add Job control. A job screen shows its title, site label, date, ordered observations and a visible “Preview report” action. Editing an observation shows text first, then a horizontally/vertically adaptive photo grid with Before/Work/After labels. Reordering updates displayed numbering, not object IDs.

## States designers and agents must cover
- First run: explain local storage and how backups work, not “your data can never be lost.”
- Empty list: concise example and create action. A sample job is explicitly labeled and user-removable.
- Permission denied: explain how to change camera access; importing selected photos remains an alternative.
- Importing: progress, cancel, retry failed files, no frozen interaction. Do not imply completion while media only exists in temporary URLs.
- Low storage: preserve existing work and explain what was not saved. Never automatically delete originals.
- Missing/corrupt media: highlight affected observations; block a misleading complete report until the user removes/replaces or explicitly acknowledges omission.
- Exporting: snapshot is stable while the live job may change; offer cancel and retain last valid export.
- Restore: inspect archive summary, estimate space, explain merge/copy behavior and ask before modifications.
- Purchase: unavailable, awaiting approval, cancelled, verified success, restored and revoked; no error alert for ordinary cancellation.

## Visual approach
Use system typography, semantic colors, native controls, clear touch targets and a calm document-oriented hierarchy. Status is conveyed by text and symbols, not color alone. Large text can move secondary metadata below titles. No bespoke animation or gesture may be the only way to finish an essential task.

## Accessibility acceptance tasks
With VoiceOver and without seeing the screen: create a job, identify and reorder observations, label images, preview/export, restore a purchase and delete a selected job. At the largest supported text size: no truncated required controls, hidden prices or overlapping notes. Respect Reduce Motion; show Focus and keyboard navigation on iPad. Test RTL and long translated strings even if V1 ships one language. A34 provides design reference; do not advertise an accessibility label until tested (A24).

## App artwork
The app icon must be original and properly licensed. Design artwork to fill the entire square canvas; let the OS apply its corner mask. This kit deliberately supplies no final icon or fake finished-app screenshots. Both are release gates.
