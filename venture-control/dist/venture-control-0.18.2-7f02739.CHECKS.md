# CHECKS for venture-control-0.18.2-7f02739.zip

- Zip: `venture-control-0.18.2-7f02739.zip`, SHA-256 `6ed703e4883b5675e7cd1823b9aa6339bd76a8fceb6100508e71c3ec5ac859d2`, 497 files (the tracked `venture-control` tree,
  made with `git archive`; checked: no caches, no node_modules, no test output, app.json version 0.18.2).
- Commit: `7f027393d47e7ed2d10560226cedba251cdfe0b4` (local `kirocrew_apps` main; not pushed).
- Status: reviewed release candidate, not production ready (see `venture-control/docs/RELEASE_STATUS.md`).
- Not installed. No live use was tested. The new page was checked offline only (below), not in a running install.

## Test runs

Run serially in a separate worktree of this exact tree, RAM checked before each step (a step under 8 GiB, or
with an unreadable RAM value, is skipped and listed as SKIPPED, which is missing coverage, not a pass).

runs1-light ran every step whose files this change touches, while a CLU release build was running on the same
host (light, single-process steps only, agreed not to start heavy work beside it). A stand-in zip and CHECKS file
sat in `venture-control/dist/` during the run, as they do in the main checkout.

| Step | Result | Last summary line of its log |
|---|---|---|
| runs1-light/01-root | rc=0 22:04:42Z-22:06:05Z ram_before=23GiB | 152 passed, 2 skipped, 138 subtests passed in 77.34s (0:01:17) |
| runs1-light/02-gate-validate_kit | rc=0 22:06:08Z-22:06:08Z ram_before=23GiB | PASS personas=28 skills=66 persona_docs=28 neighbour_teams=3 domains=69 status=active app.json=yes ui=no |
| runs1-light/02-gate-check_agent_system_drift | rc=0 22:06:10Z-22:06:10Z ram_before=24GiB | agent-system drift: ok |
| runs1-light/02-gate-gen_deny_rules | rc=0 22:06:12Z-22:06:46Z ram_before=24GiB | agents differing: 0 (shell patterns 8624 in 144 rules; deniedPaths 315) |
| runs1-light/02-gate-library_seal | rc=0 22:06:48Z-22:06:50Z ram_before=23GiB | checksums_current true, capture_current true, mirror_drift [], mirror_missing [] |
| runs1-light/02-gate-export_app | rc=0 22:06:51Z-22:06:57Z ram_before=23GiB | clean: the shippable tree names no host detail |
| runs1-light/02-gate-agent_groups | rc=0 22:06:59Z-22:06:59Z ram_before=23GiB | agent groups: clean |
| runs1-light/03a-swe-venture-readers | rc=0 22:07:00Z-22:07:13Z ram_before=24GiB | 80 passed, 293 subtests passed in 11.35s |
| runs1-light/04-venture-full | rc=0 22:07:14Z-22:08:57Z ram_before=24GiB | 2164 passed, 50 skipped, 185 warnings, 138 subtests passed in 99.52s (0:01:39) |
| runs1-light/05-venture-ui | rc=0 22:08:59Z-22:08:59Z ram_before=25GiB | tests 107, pass 107, fail 0, skipped 0 |
| runs1-light/06-venture-preview | rc=0 22:09:01Z-22:09:08Z ram_before=25GiB | 140 Chromium checks passed; no JavaScript errors; no network requests. |
| runs1-light/10-venture-verifier | rc=0 22:09:09Z-22:09:10Z ram_before=25GiB | version 0.18.2, agents 23, skills 30, sops 34, built_entry_checked true; installed_acceptance false, agent_permissions_proven false, native_source_contract_checked false |

A non-zero rc is a failed check. Read the step's own log in the test-logs folder beside this file.

### Not rerun on this commit

The rest of the Software Engineering suite (03-swe-suite apart from `test_app_package.py` and
`test_kit_structure.py`), 07 research-studio, 08 pipeline-studio and 09 voice bridge were not run on this
commit. This change touches no file they read (checked by search); they last passed on the base commit
`9c5472d` (0.18.1 CHECKS: runs2/03 1434 passed, runs3/07 445 passed, runs3/08 864 passed, runs2/09 rc 0 with
9 BLOCKED live items). They are missing coverage for this commit, not passes. Run the full ten-step
sequence (as in the 0.18.1 CHECKS) on this commit when the host is free to close this gap.

### Other checks on this tree

- `npm ci` and `npm run check` in `venture-control/ui`: rc 0; the reviewer rebuilt the bundle in memory with
  esbuild 0.24.2 and got a byte-identical `ui/dist/index.mjs` (SHA-256 `b72a6db6...30cf08`, 143209 bytes).
- Every class name in `ui/src/*.tsx` exists in KiroCrew 0.12.0.9's built stylesheet (120 tokens; `overdue` is a
  data key, not a class).
- Offline page harness (fixtures, stand-in SDK, the real built bundle, the host stylesheet): light and dark, 1280
  and 390 pixels, every tab plus the no-Business-folder and agent-list-unreadable states: 54 checks passed,
  0 failed; no network request; unknown is never shown as zero. The host stylesheet's fonts do not load from disk
  (relative font path), which is a harness limit.

## Review

An independent reviewer (akisa, read only) reviewed the 0.18.2 fix pass (PASS with 6 should-fix items, all fixed;
re-check PASS, 2 nits fixed), then the page rework (PASS with notes: 3 nits, all fixed; re-check PASS). One item
can only be seen in a running install: the folder-setup link now opens in a new tab; check that it opens
`/api/apps/venture-control/workspace` signed in.
Read afterwards in the running KiroCrew 0.12.0.9 source (not seen live): app pages load into the dashboard's own
page through its import map, with no sandboxed frame, and dashboard sign-in is a SameSite=Lax cookie
(`mc_token_<port>`) that a same-origin new tab sends, so the link should open signed in. The workspace page
checks the owner on every call and the origin on every change (`workspace/routes.py` `_admit`). The old
same-frame link would have replaced the whole dashboard.
