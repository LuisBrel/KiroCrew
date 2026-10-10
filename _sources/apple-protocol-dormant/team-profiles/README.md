# Apple Platform Engineering team-profile artifacts (dormant)

Moved here on 2026-09-27 from `nibelung-vault/agents`
(`integrations/team-profiles/`), together with the Apple Protocol source they
describe. They are **retained source, not an activation mechanism**.

| File | Origin |
|---|---|
| `templates/apple-platform-engineering-active-team.json` | `agents/integrations/team-profiles/templates/` |
| `compiled/apple-platform-engineering-active-team.json` | `agents/integrations/team-profiles/compiled/` |
| `kiro-runtime-bindings.apple-team.json` | `teams.apple-platform-engineering` extracted from `agents/integrations/team-profiles/kiro-runtime-bindings.json` |

## Status

- `external_effects: none`; every binding remains disabled / fail-closed.
- **Not applied.** The KiroCrew team applier (`apply_kiro_teams.py`) and the agents
  repository's team profiles were deleted on 2026-10-01; no applier remains.
  Do not run an applier against these files without a separate explicit request.
- The compiled snapshot is a historical artifact. Before it could be applied it
  would have to be regenerated with the current compiler against this source
  location; the `agents` repository records that regeneration as an open,
  owner-gated item, and nothing here claims it was performed.

The canonical roster, personas and skill bodies remain owned by `../kit/`. This
directory only carries the derived team declaration and its extracted bindings.
