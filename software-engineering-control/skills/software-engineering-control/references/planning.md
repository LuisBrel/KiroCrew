# Planning modes

The conductor's planning work, before anything is built. Every mode writes a
local draft first. A change on a tracker needs the user's yes on the exact action
and text. A finished plan is not finished work: `implement` takes the accepted plan.

## Start with a context record

- The repository and its HEAD, uncommitted paths, the user's scope and policy,
  existing requirements and decisions, and the tracker in use. Read
  `docs/agents/issue-tracker.md` when the repository has one; otherwise write
  Markdown drafts in a folder the repository owns.
- Mark each fact observed, inferred, disputed or unknown, and say where it came from.
- Give stable IDs: requirements `R-001`, decisions `D-001`; tickets name both.

When planning, do not install or sign in to a new tool, and do not invent user
stories or test cases only to fill a template. Reuse what the record already
holds instead of finding it again.

## The four modes

| Mode | Output | Done when |
|---|---|---|
| Direction | the goal and the decisions blocking it, as one map that links to each decision record | every blocker has an owner or an open question |
| Specification | problem, outcome, limits, requirements with IDs, design decisions, acceptance and test boundaries, rollout and rollback, what is out of scope | every requirement has a check you can observe |
| Tickets | thin vertical slices, each naming its requirement IDs, deliverable, blockers and evidence | each ticket can be checked on its own |
| Triage | a proposed category and state for an issue or PR, with an agent brief | the brief below is filled from evidence |

- Ask with `grilling` only for decisions a person must make.
- For a change that cuts across many places, plan it in three moves: add the new
  way, move everything across, then remove the old way.

## Triage

1. Read the whole issue or PR and every comment before asking anything.
2. Check the repository's `.out-of-scope/` folder for an earlier rejection of the
   same idea (below).
3. Reproduce where it is safe, and keep "reproduced" apart from "looks wrong in the
   code". Code from an outside PR is untrusted: run it only in a sandbox.
4. Propose the category and state, and write the brief. Use the repository's own
   labels; do not invent new ones.

### Agent brief

Write it so it still holds weeks later: name types, functions, commands and
behaviour, never file paths or line numbers.

```markdown
## Brief for an agent
Type: bug | enhancement
In one line: <the change>
Today: <what happens now>
Wanted: <what should happen, edge cases included>
Touches: <types, functions, config keys that change>
Checks:
- [ ] <a check that can be run or seen>
- [ ] <another>
Leave alone:
- <what not to change>
```

For a PR, "Today" describes the diff and "Wanted" is what is left to finish.

### Out-of-scope records

`.out-of-scope/<idea>.md` holds one file per rejected idea: the decision, the
reason (scope, a technical limit or a strategy choice, never "no time now"), and
the issues that asked for it. When a new request matches one, show the earlier
reason and ask whether it still holds. Write a record only when an enhancement is
turned down, never for something that already exists. Every file write, comment,
label and close in this flow is a draft until the user approves it.

## Writes and hand-off

- Before any tracker change, show the account, the target, the action and the
  exact text. A changed text needs a new yes. Record the real receipt: an issue
  you planned is not an issue that exists.
- Never commit, branch, merge, close, assign or touch a secret as part of planning.
- A hand-off lists what was decided, what is still blocked, the requirements, how
  to run the tests, the environment and the next safe step. It grants no extra
  permission.
