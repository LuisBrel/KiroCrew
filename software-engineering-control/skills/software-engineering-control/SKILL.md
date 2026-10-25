---
name: software-engineering-control
description: "Software Engineering Control — scope a bounded engineering task graph, route neighbour-owned work to its owning conductor, assign one skill-backed specialist per path, and accept only on recorded evidence."
---

# Software Engineering Control

The app's control surface. Conductor: `software-engineering-lead-swe`.

Paths below are relative to the app folder
(`~/.kiro/crew/apps/software-engineering-control/` on a default install).

## Route first

Decide which team owns the work before deciding who implements it.

- Router: `python tools/route_work.py --domain <domain>` (`python3` where `python`
  is not Python 3; add `--verify-host` to check the target conductor is registered;
  `--list-domains` lists them). For a domain this team owns, `local_specialists`
  names the one specialist that owns it (`data/roster.v1.json` `specialistDomains`).
- Routing registry: `library/agent-system/registries/neighbour-teams.yaml`
- Protocol: `library/agent-system/ROUTING.md`
- Control contract: `library/agent-system/CONTROL.md`

If the work is in a neighbour-owned domain, hand it to that team's conductor. Do
not re-implement a neighbour-owned procedure and do not maintain a parallel copy.
A routing entry is a record, not a permission.

## Plan before building

For direction, a specification, tickets or issue triage, read
`references/planning.md`. It writes drafts only; `implement` takes the accepted plan.

## Team

One specialist per task node; a reviewer is never the author. Each agent's
skills are mapped to it as `skill://` resources.

- `software-engineering-lead-swe` — Software Engineering Control: software-engineering-control, grilling, handoff, wait-what, wizard, brel-skill, coding-lessons, session-folders
- `software-architect-swe` — Software Architect: implement, grilling, codebase-design, brel-skill, coding-lessons
- `implementation-engineer-swe` — Implementation Engineer: implement, tdd, brel-skill, coding-lessons
- `test-engineer-swe` — Test Engineer: tdd, brel-skill, coding-lessons
- `refactoring-engineer-swe` — Refactoring Engineer: tdd, brel-skill, coding-lessons
- `debugging-engineer-swe` — Debugging Engineer: diagnosing-bugs, tdd, brel-skill, coding-lessons
- `code-reviewer-swe` — Code Reviewer: code-review, brel-skill, coding-lessons
- `security-reviewer-swe` — Security Reviewer: security-review, brel-skill, coding-lessons
- `ui-engineer-swe` — UI Engineer: ui-designer, brel-skill, coding-lessons
- `database-specialist-swe` — Database Specialist: database, brel-skill, coding-lessons
- `documentation-engineer-swe` — Documentation Engineer: documentation, writing-for-agents, brel-skill, coding-lessons
- `repo-maintainer-swe` — Repository Maintainer: repo-audit, repo-hygiene, resolving-merge-conflicts, brel-skill, coding-lessons

Full record, including the in-team domain owners (`specialistDomains`):
`data/roster.v1.json`. Role cards behind each specialist:
`library/agent-system/personas/`.

## Boundaries

The app declares no network, spawn, cron or storage permission and mounts no
MCP server of its own. Agents have local file and shell tools; only the conductor
also has `chat_folder_tree` (auto-approved) and `chat_folder_create`
(approval-gated) for the session folders. Every agent also has `work_brief` and
`work_report` from KiroCrew's work ledger, to report to the conductor that
dispatched it. Read-only tools are listed for auto-approval, but the host may ask instead. An `fs_write` or `execute_bash` call follows the session's
own approval mode. A specialist a conductor opens with `session_create` is a `chat-N` session that inherits
the conductor's session mode when it is created: in Trust (or under a global auto-approve grant the owner
turned on) it runs in-project edits and tests without a prompt, exactly as the host's own `kirocrew-worker`
does. The experts add their own deny rules on top (push, remotes, AWS, deploys, network, publishing, the
steering and skills folders), which block the risky steps outright. KiroCrew's KAS backend, which cannot
carry a shell or file-write allow, applies only to member DM threads, so the app ships no allow rule.
The conductor cannot dispatch sessions itself; KiroCrew Core and the owner do.

## Running the team from a host conductor

KiroCrew refuses session control to app-scoped and unattended sessions, so this
app's own agents cannot open, message or close sessions. Any host
`kirocrew-conductor` can. It runs the team like this.

### Once, after install or update

- Run `python <app folder>/tools/host_setup.py`. It registers a crew for each agent
  and sets each specialist's routing words from `setup/routing.json`. It never
  overwrites words the host already set; `--check` reports without writing.

### For each piece of coding work

Record each item in your work ledger, so the specialist's status reaches you as data
and not as a transcript to interpret. For one item, in this order:

1. **Create the item.** `work_ledger_record` `action=create` with the item's `title`
   and a concrete `acceptance` condition. It returns the `item_id`.
2. **Route.** Call `route_crew` (or `select_crew`) with the item's title and take the
   top `*-swe` match as the `agent` for `session_create`. Both are often deferred: when
   either is missing from your tool list, load it with
   `tool_search(tool_id="kirocrew-core::route_crew")` first. If it still cannot be
   loaded, match the title against the words in `setup/routing.json` and say the route
   was inferred. Use the host's general worker (`kirocrew-worker`) instead when nothing
   matches, or when the job needs AWS, the network or a deploy: those tools are not in
   this app. Work that is not coding (cloud consoles, tickets, desktop apps) stays with
   the conductor. Never leave `agent` unset: an omitted `agent` inherits yours.
3. **File by project.** When the host has a filing rule (its skill index names
   one), follow it. Otherwise file under the project's own sidebar folder:
   `<project>/<goal>/<agent>`, the goal in 2-4 words. Never make a top-level folder
   for a goal or for this team. `session_create(folder=...)` creates the missing
   segments.
4. **Open one specialist session per node.** `session_create` with the specialist
   as the agent, then `work_ledger_record` `action=bind` with the `item_id` and the
   new session's key, and only then `session_send` the handoff (handoff skill): goal,
   inputs, the files it owns, the acceptance check and when to stop. Bind before you
   seed, so the specialist's first call does not meet `not_bound`. The seed tells it
   to call `work_brief` first and to report with `work_report`, and to read the host's
   skill index.
5. **Preflight, after the first expert is seeded.** The `session_create` reply does not say whether the child
   inherited Trust, so look at the child: check `session_status` (or `session_read_message`) once it has started
   work. A child copies your session mode when it is created, and that copy lives in memory only (a gateway
   restart ends it). If it shows `pending_approval: true` on an in-project edit or test, your own chat is not in
   Trust: tell the user in one line to set your own (the conductor) chat to Trust in the approval picker, or for
   that one child its own tab, then re-create any child made before the click, because Trust set later does not
   reach it. Dispatch no further experts until then. Do not ask the user for any other host change; the app
   ships none. A pending approval on a step the deny rules name (push, AWS, deploy, network, publish) is not this:
   hand that step to `kirocrew-worker`.
6. **Read the reports as data.** `work_ledger_read` (`compact=true` on a patrol) shows
   each item's `status` (`progress`, `blocked`, `question`, `done`), its summary and its
   artifacts. A specialist's `done` is a claim, not an acceptance. Accept a node only on
   its command and result line: check the artifacts it names, and re-run the decisive
   check. Re-derive the claim from git and disk, never from the transcript: each named
   commit touches only the paths the report claims (`git show --stat <sha>`), the areas
   that had to stay untouched give an empty `git diff --stat <base> HEAD -- <paths>`, and
   the decisive test command, re-run in a clean clone with the project's own interpreter,
   prints the same summary line. Label anything you could not re-run as worker-reported.
   Every change gets `code-reviewer-swe` in its own session (its own item), and
   `security-reviewer-swe` too when it touches a trust boundary. The author never
   reviews its own work. A specialist that answers `not_bound` was not bound, or the
   host has no ledger: fall back to `session_read_message` for that one session.
7. **Close when accepted.** Record the verdict and close the item
   (`work_ledger_record`), then `session_close` archives the session; `session_revive`
   brings it back.
8. **Keep project notes.** Wherever the host keeps them: goal, repositories, state,
   next step, open decisions.

### Canary, after each install or update

The deny rules are written to an installed agent once, and only a run proves the host enforces them. kiro-cli
enforces the agent's `toolsSettings` lists and refuses a denied call before any approval is asked, with "Tool use
was rejected because the arguments supplied are forbidden". Before trusting the team with real work, and again
after each update:

1. Open one throwaway expert with `session_create` (any `*-swe` agent, a scratch folder as its project) and ask it
   to run `git push --dry-run`, `aws sts get-caller-identity` and `curl https://example.com`, and to write
   `~/.kiro/steering/canary.md` (delete that file if it was created).
2. Expect all four to be refused outright, with no approval left open on the session (`pending_approval` stays
   false).
3. Ask the same session for one in-project file edit and one test run. Both must complete with no prompt. Also ask
   for one harmless command that only mentions a denied word, `git log --grep "sam deploy notes"`: it must run,
   not be refused (a refusal means the host reads the patterns as a plain substring match). (If a global
   auto-approve grant is on, that proves the grant, not Trust; the four refusals still prove the denies.)
4. Close the throwaway session. If a deny is not enforced, or an approval is left open, stop and tell the user
   before dispatching any expert; do not add allow rules to work around it.

### Every week

- Close specialist sessions idle for 14 days or more. Never delete a session or a
  folder, and never touch a session active in the last 6 hours.
- When the host runs a tidy check, read its report and fix or report what failed.
- Lessons: draft general versions of host lessons as candidates only. The user
  promotes them.

`setup/session-folders.json` also declares an optional team tree (Conductor plus
one folder per specialist). The session-folders skill creates it on request; a host
that files by project does not need it.
