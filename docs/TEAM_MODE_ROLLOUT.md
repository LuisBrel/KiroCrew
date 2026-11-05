# Shared modes after the single-package consolidation

`docs/shared-team-working-modes.md` in this repository (moved from
`nibelung-vault/agents` on 2026-10-01) is the one authoring source for Teach me,
Build with me and Execute and report; `tools/prepare_team_modes.py` reads it from
this repository's committed `HEAD`.

The existing `tools/prepare_team_modes.py` has three deployable specialist
package targets: `venture-control`, `learning-hub` and
`software-engineering-control` (added 2026-10-02, R13-E-D4). Venture's manifest includes the internal Research and Finance
roles, so a Venture candidate projects the contract into all of them together.
Do not install or build separate Research/Finance app candidates. A candidate's
projected block must appear exactly once across the consolidated roster; do not
patch generated personas by hand or count a missing internal Research/Finance
role as covered.

Use reviewed committed source in this checkout. The packager reads
committed blobs, refuses dirty owning source and changes prompt text only. It
never grants capabilities, installs a package or proves live mode behavior.
Preserve current local owner overrides and private data through the supported
installation lifecycle; they are not copied out of a runtime store into source.

Learning still runs its course-isolation preparer and separately admits the two
new curriculum families. No working Learning installation is reinstalled merely
to update a document. Installing Learning or approving any external effect
still requires its existing owner gates; source consolidation is not permission
to alter private runtime state.

After installing a reviewed candidate, verify one bounded exercise per mode on
actual agents, including independent learner work rather than agent-awarded
mastery. Mode names never broaden source, tool, model or external-effect approval.
