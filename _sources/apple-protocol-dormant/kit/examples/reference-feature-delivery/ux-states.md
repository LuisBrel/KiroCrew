# UX States

- Loading: retain task shell and mark fields unavailable rather than shifting layout.
- Empty: “No due date” with an Add action.
- Scheduled: localized due date, reminder offset, and edit/remove actions.
- Overdue: semantic status text and icon; color is supplementary.
- Permission denied: explain local effect and offer system Settings, without repeated prompts.
- Offline queued: display pending sync state and preserve local values.
- Conflict: compare local and server due/reminder values and require a choice.
- Validation error: prevent a reminder after the due instant and focus the error.
- Server error: retain edits, explain retry, and avoid duplicate notification scheduling.
