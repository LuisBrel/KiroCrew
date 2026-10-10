# Acceptance Criteria

1. A user can add, edit, or remove a due date and optional reminder from task detail.
2. The UI distinguishes no due date, scheduled, overdue, completed, notification denied, offline queued, and server-conflict states.
3. Dates render in the user locale/time zone; persisted instants remain unambiguous.
4. Reminder permission is requested only after user intent and has a settings recovery path.
5. Offline edits survive relaunch and replay idempotently; conflicting remote edits require explicit resolution.
6. VoiceOver, keyboard, Dynamic Type, RTL, Reduced Motion, and Increased Contrast critical flows pass.
7. Analytics records coarse action outcomes without task title, notes, project name, exact timestamp, or notification content.
