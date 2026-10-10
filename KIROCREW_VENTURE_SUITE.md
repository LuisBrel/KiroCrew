# Venture — one installable package

Install/update **`venture-control`** (display name **Venture**) once. It contains
Control, Research, Finance, business, product and web-engineering departments.
Research and Finance live in `venture-control/modules/`, not separate apps.

KiroCrew Core retains agents, sessions, models, Tasks, Artifacts, Knowledge,
permissions, approvals, schedules and audit authority. Internal modules do not
introduce a second runtime. Existing AWS Operations supplies the one canonical
AWS operator; Apple Engineering and Learning retain their established ownership.

There is one Venture dashboard entry with internal tabs, and one Sessions root
with explicitly selected existing IDs. Existing user-owned roots remain user-owned.
Changing navigation neither grants tools nor rewrites old conversations.

Read [the migration and acceptance contract](docs/SINGLE_VENTURE_MIGRATION.md)
before updating an existing installation. Source packages and test doubles do not
prove installed operation. Unavailable native data is shown as unavailable rather
than replaced by fixture telemetry.
