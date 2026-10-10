# Branch and acceptance audit — 2026-09-18

> Archived 2026-10-08 (moved from `docs/` to `docs/archive/`): a dated record, not current
> instructions. Current state: [`../../README.md`](../../README.md); archive index: [`README.md`](README.md).

## Scope and actual outcome

Audited the three existing repositories, not every repository in the account.
No branch was created, deleted or force-pushed during this audit. The available
GitHub connector supports source commits and PR state changes, but exposes no
branch-ref deletion or tag-creation action; device discovery returned no connected
computer. Therefore the repositories are NOT yet branch-free. No alternate
credential, workflow or hidden deletion mechanism was used.

The three feature PRs from this project remain resolved: agents#47 and
kirocrew_apps#47 merged; KiroCrew#57 closed as superseded without merging its redundant
automatic folder lifecycle. Existing Venture Control remains the only Venture
entry dashboard. Research, Finance and AWS ownership remains separate.

## Pinned baseline

- agents/main: `8f94b7e12d192d0256a417198441c9435ed6bb5c`
- kirocrew_apps/main before this fix: `2ff13fa73086943fe9cd28a1cd62060f334cb22f`
- KiroCrew/main: `09f5f0d2f71378ff4c2f2c72b957f8303d2a36f0`

Branch listings with per_page=100 returned 2, 2 and 10 rows respectively,
including main: **11 non-main branch refs**. Commit ancestry was checked through
GitHub compare, not inferred from branch names or a closed-PR label.

## Five fully merged refs

| Repository | Branch | Observed head | Ancestry result |
|---|---|---|---|
| agents | feature/web-cloud-business-learning-modes | 52e31f114f000b68b0933fa39cdc55ca8c38eb95 | ancestor of main; zero unique commits |
| kirocrew_apps | feature/unified-web-aws-business-learning | 8a2c72a83f3647a8c4f2ea3c1fd0c68567980adf | ancestor of main; zero unique commits |
| KiroCrew | feat/embed-composer-and-drag-fix | 07a0a2a48b5c6056ef26de5c947bc93fc0894796 | ancestor of main; zero unique commits |
| KiroCrew | fix/desktop-voice-csp-public-host | 04ad96c1fdd7e5593b057481f3978234e3141e59 | ancestor of main; zero unique commits |
| KiroCrew | fix/private-member-nested-seatbelt-409 | a95fc5e754f49a14f0a813cf454a9247409db507 | ancestor of main; zero unique commits |

These refs can be removed after rechecking their exact tips and current main.
Their commits are already reachable from main. Ref deletion was NOT performed.
A moved branch requires a new comparison, not reuse of this dated decision.

## One superseded, unmerged prototype

`KiroCrew/feature/app-chat-folder-blueprints` at
`0fc4953c98da6e154bff3d0fc64878cddeac5d2b` has six unique commits and is 420 commits
behind the pinned main. PR57 is closed as superseded. Its six changed files retain
the rejected generic folder lifecycle, tests and documentation. Do not reintroduce
that mechanism simply to obtain a merged label. Preserve the tip in a verified
archive tag or durable Git bundle before deleting the branch. Recording a SHA in
this document is NOT equivalent to creating a retention ref or archive.

## Five unmerged dependency PRs

All five touch GitHub Actions workflows only. Their proposals remain preserved
and open, not silently discarded or described as tested merges.

| PR | KiroCrew branch | Observed head | Relative to pinned main |
|---|---|---|---|
| 52 | dependabot/github_actions/astral-sh/setup-uv-10.1.0 | 51b8c46de742e889e71dd9884934b936e5c6e12e | ahead 1, behind 0 |
| 53 | dependabot/github_actions/anthropics/claude-code-action-1.0.226 | bb98b26914cf3086ddcd1c56da9caadd5fe13dae | ahead 1, behind 420 |
| 54 | dependabot/github_actions/aws-actions/configure-aws-credentials-6.3.0 | 60e47655eeae9af29073a3c65e92eafb9d27fc25 | ahead 1, behind 420 |
| 55 | dependabot/github_actions/docker/setup-qemu-action-4.4.0 | b1a95b8f63c56f4f62a20e2a8262b7686db4cb48 | ahead 1, behind 420 |
| 56 | dependabot/github_actions/docker/build-push-action-7.4.0 | 596d3f41e141587d6f0d719b63b5427f10eeabb4 | ahead 1, behind 420 |

Four need reconciliation against substantial main changes; setup-uv is a major
version proposal. Review current exact upstream pins and compatibility before
merging. Do not close these merely to hide pending work. GitHub Actions were not
re-enabled, modified or dispatched by this continuation; the standing disabled
policy remains. No dependency update or AWS credential change was applied.

## Newly fixed acceptance issue

The actual old Learning preparer was reproduced following a source symlink and
copying an external synthetic private file into a candidate. The fix validates a
bounded source snapshot and all tutor identities before output; refuses symlinks,
special files and missing ambient registry; excludes environment/private material;
adds output evidence hashes and a visible incomplete-build marker.

See `../learning-hub/docs/INSTALL_CANDIDATE_BOUNDARY.md` for exact source identities
and the **49 passing tests** from this run. This is targeted filesystem and
8-course candidate testing, not a full repository suite or live deployment.

## Still blocked / not accepted

- Branch deletion: no supported delete-ref action and no connected authenticated
  machine. Eleven refs still existed at the audit; no zero-branch claim is made.
- Full repository checks and complete app/UI builds: current complete checkouts
  and the required dependency/host environment were not available here. Do not
  equate the targeted 49-test result with these broader checks.
- Live KiroCrew: no device connected. Installed revisions, real folder migration,
  private member memory, tool availability and conductor-to-specialist dispatch
  remain unverified. No installed app or learner record was modified.
- Read-only AWS audit: no admitted account identity/profile/Region on a connected
  device. No live resources were inventoried or assessed; no AWS request was made.

The next operational step requires the authorized KiroCrew computer: verify its
checkout identities, preserve unique refs, remove only freshly verified obsolete
branches, build/install through existing App Kit controls, run native acceptance,
and collect the separately scoped read-only AWS inventory. Do not substitute an
administrator/default profile for the approved least-privilege audit profile.
