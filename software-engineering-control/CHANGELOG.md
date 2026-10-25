# Change log

This is the Software Engineering Control app's change log, built from the
consolidation round reports. How the 0.1.0 package's skill list grew (6, then 19,
then 22 skills) is described in r3-software-engineering.md, r5-engineering-skills.md
and r11-agents-cleanup.md, not here.

## 0.9.13: approval wording matches the host contract (2026-10-25)

No agent, permission, deny rule or skill folder changed.

- **Read-only approval:** the manifest and conductor instructions now say
  read-only and work-ledger tools are *listed for* auto-approval, not that every
  host must grant it. KiroCrew 0.10 correctly stripped the app-provided
  auto-approval in a live `read_file` canary and asked for approval instead.
- **Runtime boundary:** the hard deny lists remain a kiro-cli enforcement layer.
  Other agent engines use KiroCrew Core's own approval and PreToolUse policy;
  the app does not claim those engines provide the same deny matcher.

## 0.9.12: setup help cannot change the host (2026-10-25)

No agent, permission, deny rule or skill changed. This is the local repository
intake of the exported 0.9.11 package with one safety fix found during its
pre-install audit.

- **host setup:** `python tools/host_setup.py --help` now prints usage and exits
  without loading, planning or changing the host. Unknown arguments are refused
  with exit 2 before any crew query or write. The previous script treated any
  argument it did not recognise, including `--help`, as a request to configure
  every agent.
- **tests:** the setup suite now pins both read-only help and refusal of unknown
  arguments, including an assertion that the command runner is never called.

## 0.9.11: the 0.9.10 note corrected; internal/ resynced (2026-10-24)

No agent, permission, deny rule or skill changed
(`internal/tools/gen_deny_rules.py --check`: 0 agents differing).

- **0.9.10 note:** it said no shipped skill changed; it now says 10 shipped skills gained a reference.
- **internal/ (host-only, never exported):** the overlay test fails on a retired skill name inside a path
  (`skills/<name>/`) and checks both pointer forms; the mirror was resynced after the host's own skill edits
  (`mirror_skills.py --check`: 11 SAME).

## 0.9.10: general lessons in twelve new references; internal/ follows the host's merged skills (2026-10-24)

No agent, permission or deny rule changed, and no skill folder was added; 10 shipped skills gained a reference
(`internal/tools/gen_deny_rules.py --check`: 0 agents differing).

- **New references, in this app's own words, no host detail** (one pointer line in each skill):
  `security-review` `references/internet-perimeter.md` (no unauthenticated internet route, no full request
  logging when requests carry a bearer header, judge routes from the deployed definition);
  `implement` `references/shared-checkout.md` (worktree per round, pathspec commits, rebase then fast-forward
  only, never stash) and `references/bulk-writes-and-bundles.md` (dry run under a write tripwire, whole-scope
  before/after snapshots, clean-interpreter import check for a function bundle);
  `ui-designer` `references/review-screens.md`; `coding-lessons` `references/windows-powershell.md`;
  `tdd` `red-base.md` (no new failures, by failing names) and `e2e-hard-safe.md`;
  `database` `references/reconcile-two-numbers.md`; `code-review` `references/agent-defects.md`;
  `repo-hygiene` `references/recoverable-tidy.md`; `documentation` `references/docs-vs-disk.md`;
  `writing-for-agents` `references/rule-banks.md`.
- **internal/ (host-only, never exported):** the host merged its live skills into 11 routers, so the mirror
  moved the same way with `git mv` (history kept) and was resynced: `mirror_skills.py --check` reports
  11 SAME. The host overlay, the internal README and the internal tests name the new skills; a test now
  fails when the overlay names a retired skill or a reference file that does not exist.

## 0.9.9: the skill mirror never follows a link (2026-10-24)

No agent, permission, deny rule or shipped skill folder was added or changed
(`internal/tools/gen_deny_rules.py --check`: 0 agents differing).

- **internal/ mirror:** `mirror_skills.py` no longer follows a directory junction or symlink on either side. A link
  inside a live skill is listed as LINKED and never copied, so `--check` no longer calls the files it points at
  added. A link inside `internal/` (or an `internal/<skill>` that is itself a link) is UNSAFE: `--check` fails, and
  `--resync` refuses (exit 2, nothing written) any copy or delete whose real path is outside `internal/<skill>`.
  A git failure now prints one line and exits 2 instead of a traceback.
- Tidy-ups from the same review: a stale docstring and `.gitignore` comment, a dead test value, and one shared
  list of the `internal/` folders that are not skills.

## 0.9.8: host skills in internal/ are a checked one-way mirror (2026-10-24)

No agent, permission, deny rule or shipped skill folder was added or changed
(`internal/tools/gen_deny_rules.py --check`: 0 agents differing).

- **internal/:** a host that keeps copies of its live skills folder in `internal/` now treats them as a one-way
  mirror: the live folder stays the source. `internal/tools/mirror_skills.py --check` reports each skill as SAME,
  CHANGED (with the files), NEW or MISSING, skips what git ignores and line-ending-only differences, and lists a
  live copy of a shipped skill (`brel-skill`) as the app's own with its known front matter difference.
  `--resync` copies live into `internal/` only, never commits, and refuses while `internal/` has uncommitted edits.
- **SWE tidy:** new `skill_mirror` check; a mismatch fails the run with a one-line fix.

## 0.9.7: acting on a review as the author; the host keeps its own skills in internal/ (2026-10-23)

No agent, permission, deny rule or shipped skill folder was added or changed
(`internal/tools/gen_deny_rules.py --check`: 0 agents differing).

- **code-review:** new section for the author who receives a review: give every comment a verdict (fix, reply or
  ask) before editing, ask when a comment is unclear, reply with a reason and evidence when you disagree, split a
  fix that outgrows its comment, re-run the checks and ask for a second review with one line per comment; no
  comment is silently ignored. Written in this app's own words (`PROVENANCE.md`).
- **internal/:** a host may keep its own skills here, one folder each, beside its rules and lessons. They are
  never exported (the zip still holds no `internal/` entry) and nothing shipped points at them.

## 0.9.6: OWASP lenses, three gap fills, lessons from 29 auto-drafted skills (2026-10-23)

Merges reusable methods into the skills that own each job. No skill folder, agent, permission or deny rule was
added or changed (`internal/tools/gen_deny_rules.py --check`: 0 agents differing).

- **security-review:** new `references/owasp.md` maps the OWASP Top 10 (2025) onto the nine required lenses, adds
  questions for features that call a language model or run agents (the GenAI LLM and agentic lists), ASVS 5.0
  notes and a sink table by language; new Standards mode row and triggers. Written in this app's own words: the
  OWASP-themed skill it replaces had no identifiable upstream or licence, so none of its text was used (checked:
  no shared run of 8 or more words; `PROVENANCE.md`).
- **tdd:** new `pytest.md` (fixtures, isolation, parametrize, errors and warnings, markers, exit codes; checked
  against pytest 9.0.2), a mutation-run hang trap (a thread-method timeout does not fire in a blocked teardown),
  stray home folders from a test that clears the profile variables, and a full suite that cannot finish
  (find the watchdog's culprit, `--ignore` the whole file in both trees, split at the same files).
- **diagnosing-bugs:** two special cases, order pollution (shrink the earlier files, probe module identity, fix
  test-side, guard the class) and a serverless function that times out with no error text.
- **documentation:** new Write mode and `references/writing-docs.md` for a README, a CHANGELOG entry and decision
  records (`PROVENANCE.md`).
- **repo-hygiene:** removing git worktrees safely: read-only pre-check, plain `worktree remove`, checks after each,
  an undo that restores tracked files only.
- **software-engineering-control:** a worker's `done` is re-derived from git and disk before acceptance.
- **coding-lessons:** seven lessons: snapshot inputs, scripts that change live state, judging a model or prompt
  change, re-locking hash-pinned dependencies, finding and retiring configuration ids, proving a logged error is
  fixed in the shipped release, scanning what ships for addresses.
- Source: 29 auto-drafted skill candidates, each promoted (general or host-only) or dropped. The host-only ones,
  and one contributing guide, went to `internal/`, which is never exported.

## 0.9.5: no false blocks on source files, `.env` templates or host skill scripts; file denies outside the session folder (2026-10-23)

Addresses the FIX-FIRST re-check of 0.9.4. The block is written to an install once, so these false blocks would
have been permanent.

- **Blocker — credential files by exact name.** `fs_write.deniedPaths` `**/*credentials*` refused ordinary source
  such as `backend/auth/startup_credentials.py` and `tests/test_secrets_no_aws_credentials.py`. The deny is now the
  credential-store names only: `credentials`, `credentials.json`, `credentials.csv`, `.git-credentials`
  (`~/.aws/credentials` stays covered by the `.aws` dir glob). The KAS `permissions` file rule changed the same way.
- **High — host skill scripts run.** 0.9.4 denied any shell command that named `.kiro\skills`, `.kiro\steering`,
  `.aws\`, `.ssh\` or `.midway\`, so `python ...\.kiro\skills\<skill>\scripts\<x>.py`, `Get-Content` of a skill and
  `Test-Path ~\.aws\config` were refused. Such a command is now denied only when it also writes, moves or deletes:
  `Set-Content`, `Add-Content`, `Out-File`, `New-Item`, `Copy-Item`, `Move-Item`, `Remove-Item`, `Rename-Item`,
  `Tee-Object`, `cp`, `copy`, `mv`, `move`, `rm`, `del`, `erase`, `ren`, `rmdir`, `rd`, `tee`, PowerShell's aliases
  (`sc`, `ac`, `ni`, `cpi`, `mi`, `ri`, `rni`), a `>`/`>>` redirect, `[IO.File]::WriteAll*`/`AppendAll*`,
  `open(...)` with a write mode, `shutil.`, `os.remove|unlink|rename|replace`, `write_text`/`write_bytes`,
  `robocopy`, `xcopy`. Each pair is written in both orders (the regex engine has no lookahead), case-folded with
  the same `[aA]` classes; a redirect after the dir counts only behind a separator, so `python <skill script> > log`
  and `2>&1` run. `mklink` and `New-Item -ItemType Junction|SymbolicLink|HardLink` stay denied everywhere.
- **Medium — `.env` templates are writable.** `.env.example`, `.env.sample` and `.env.template` (also as
  `<name>.env.example`) are carved out of the `.env.*` deny with globset `[!c]` classes; every other `.env.<x>`,
  including near misses such as `.env.examples` or `.env.example.local`, stays denied. kiro-cli only: the KAS block
  cannot express it and still refuses them in member DM threads.
- **Low — `cmd /c aws` with no arguments** is denied (a bare command word behind a shell wrapper).
- **High — file writes outside the session's folder (found by the live probe).** kiro-cli matches a relative
  `**/x` `deniedPaths` glob only under the session's folder, so from a session working in a repo a write to
  `~/.aws/...` or `~/.kiro/skills/...` ran after approval; 0.9.3 and 0.9.4 behave the same. Every path glob now
  also ships as `/**/x` (any absolute path) and `~/**/x` (the home); both refused a write outside the folder live,
  and neither refused an ordinary file there.
- Tests (`tests/test_agent_permissions.py`): must-allow rows for those source files and templates, must-run rows
  for the host skill scripts and reads, must-deny rows for every write primitive in both orders and any case, and
  writes outside the session's folder; the path stand-in now reads `[!x]`, `?`, absolute and `~/` globs, and
  matches a relative glob only under the session's folder, the way kiro-cli does.
- **Still open:** a protected dir named without a trailing slash (`cd ~\.ssh; rm config`), a write primitive
  inside a script block (`% { rm $_ }` is caught, `{rm $_}` is not), `ln -s`, `sed -i` and other writers not listed;
  `git branch -d` is still refused (case folding makes it `-D`; `git branch --delete` runs); the `deniedPaths`
  file patterns stay case-sensitive; and everything 0.9.4 listed as not regex-closable.

## 0.9.4: case-insensitive denies, more download tools, shell writes to protected dirs (2026-10-23)

Addresses the FIX-FIRST security review of 0.9.3. All findings closed, verified live on kiro-cli 2.27.1 over ACP.

- **Blocker — case-insensitive commands.** 0.9.3's `deniedCommands` were case-sensitive, so `AWS --version`,
  `SAM deploy`, `Curl.EXE`, `TERRAFORM apply` and the like ran on this case-insensitive host. Every command deny
  is now case-insensitive. The review proposed a leading `(?i)`; a live probe showed `(?i)` makes kiro-cli's Rust
  regex Unicode-case-fold the whole 3,969-alternative set and compile a ~100x slower matcher (~100s per shell call
  vs instant), and `(?i-u)` fails closed (false-blocks everything). So case folding is built from explicit ASCII
  character classes instead (`aws` -> `[aA][wW][sS]`), which both Python `re` and the Rust regex crate read alike.
- **Blocker — case-insensitive `deniedPaths`.** Probed live: kiro-cli's globset is case-sensitive (a lowercase
  glob let `PCASE` through) but honours a character class and folds it. The five protected-dir globs are now
  case-proofed the same way (`.aws` -> `.[aA][wW][sS]`, etc.), so a mixed-case `.AWS\config`, `.Kiro\Steering\x`,
  `.KIRO\SKILLS\x` write is refused. The file-pattern globs (`.env`, `*credentials*`, `*.pem`, ...) stay
  case-sensitive — see Still open.
- **High — more download / creds tools.** Added `certutil` and `bitsadmin` (Windows download LOLBins), broadened
  `ada` from `ada credentials`/`ada profile` to a bare command word, added `Invoke-Expression`/`iex` (string eval),
  `python -m awscli` (any python/py launcher), and best-effort `Start-BitsTransfer` and the .NET download/socket
  types `Net.WebClient`, `System.Net.Http`, `Net.Sockets.TcpClient`.
- **Structural — shell writes to protected dirs.** `deniedPaths` guards the `fs_write` tool only, so a shell
  `Set-Content`, redirect or `[IO.File]::WriteAllText` into a protected dir slipped through. A command whose text
  names `.kiro\skills`, `.kiro\steering`, `.aws\`, `.ssh\` or `.midway\` (either slash, any case, `~` or full path)
  is now denied — but NOT `.kiro\crew\skills`, where this app's own skills live. Junction/link creation
  (`mklink`, `New-Item -ItemType Junction|SymbolicLink|HardLink`) is denied so a write cannot be routed through a
  link that carries no protected name. This is a **guardrail, not a sandbox**: obfuscation (backticks, string
  concatenation, env-var indirection) and shell write primitives the regex cannot name are out of reach — the host
  approval floor and the one-writer-per-path persona rule remain the real boundary.
- The false-block list still runs, confirmed live: `git commit -m "confirm fix"`, `git log --grep "sam deploy
  notes"`, `python -m pytest`, `pip install -r requirements.txt`, `echo aws`, `rg "curl" src`, `npm test`,
  `python --version`, a read under `.kiro/crew/skills/...`, and an in-project write.
- Tests (`tests/test_agent_permissions.py`): new cases pin case-insensitivity on commands and paths, the new tools,
  the shell-names-a-protected-dir denies, the `.kiro/crew/skills` exclusion, and the item-5 false-block list;
  `internal/tools/gen_deny_rules.py` folds case with ASCII classes in both blocks.
- **Still open (regex cannot close):** command-text obfuscation (backtick splitting, string concatenation, env-var
  indirection, base64/`-EncodedCommand`); the `deniedPaths` FILE patterns (`.env`, `*credentials*`, `*.pem`) remain
  case-sensitive; `deniedPaths` governs `fs_write` only (shell write primitives are covered only by the command-name
  deny); the `permissions` KAS block stays case-sensitive (member DM threads, not the kiro-cli path); and `iex`/`ada`
  as command words collide with Elixir's `iex` and the Ada toolchain (not present on this Windows host).

## 0.9.3: a deny list kiro-cli really enforces (2026-10-23)

- Fixed: the 0.9.0-0.9.2 deny block was never enforced where the experts run. A live canary on 0.9.2 saw `aws
  --version` and `curl --version` run and a file write into `~/.kiro/skills` succeed in a `session_create` expert;
  only `git push` was refused, by KiroCrew's own host policy. Cause: kiro-cli ignores `permissions` (KiroCrew's KAS
  backend reads it, for member DM threads only). kiro-cli reads `toolsSettings`.
- Every agent now also ships `toolsSettings`, generated from the same list as the `permissions` shell rules:
  `execute_bash.deniedCommands` (55 regexes, the same 3,300 command-anchored patterns as 0.9.2, so `git commit -m
  "confirm fix"` and `git log --grep "sam deploy notes"` still run) and `fs_write.deniedPaths` (20 globs: `.aws`,
  `.ssh`, `.midway`, `.kiro/steering`, `.kiro/skills`, `.env` and `.env.*`, `*.env`, `*credentials*`, `*.pem`, `*.pfx`,
  `*.p12`, `id_rsa`, `id_ed25519`). The PowerShell network commands `curl`, `wget`, `iwr`, `irm`, `Invoke-WebRequest`,
  `Invoke-RestMethod` and `curl.exe` are in it (PowerShell 5.1 aliases `curl` and `wget` to `Invoke-WebRequest`).
  `toolsSettings` carries those two deny keys and nothing that grants. `permissions` is unchanged, for KAS.
- Proved live before the change, on kiro-cli 2.27.1 (the binary KiroCrew runs) driven over ACP the way KiroCrew
  drives it, with every permission request approved (Trust): `aws`, `curl.exe`, `iwr`, `Invoke-RestMethod`, `wget`,
  `cd x; aws` and `git push --dry-run` were refused, and so were writes to `.kiro/skills`, `.kiro/steering`, `.ssh`,
  `.aws/credentials`, `.env` and `*.pem`, each before any approval was asked ("Tool use was rejected because the
  arguments supplied are forbidden"). `python --version`, `echo confirm fix`, `git commit -m "confirm fix"`, `git log
  --grep "sam deploy notes"` and an in-project write ran. Under `kiro-cli chat --trust-all-tools` the lists are
  skipped; KiroCrew does not pass that flag.
- An install updated from 0.9.2 or earlier gains `toolsSettings` on the update: KiroCrew keeps a key already on
  disk and writes one that is not. Like `permissions`, the block is then written once; a later change needs a new key
  or a reinstall. Run the playbook's canary after the update.
- Tests (`tests/test_agent_permissions.py`): every 0.9.2 behaviour case now runs against both blocks (the
  `permissions` globs and the `toolsSettings` regexes, matched as kiro-cli does, as `\A<entry>\z`); new cases pin the
  PowerShell network commands, the I2 innocent commands, the denied write paths as absolute Windows and POSIX paths
  under both readings of `*`, and a regex subset Python and Rust read alike. `internal/tools/gen_deny_rules.py`
  writes both blocks.
- Not checked: KAS's own matcher (member DM threads), and whether the deny lists apply to a channel-agent turn.

## 0.9.2: the shell denies fire only on commands (2026-10-22)

- Fixed a flaw in the 0.9.0 and 0.9.1 deny block. Patterns such as `*irm *`, `*iwr *`, `*sam *`, `*aws *`,
  `*ada credentials*` and `*git push*` began with a bare `*`, so they also matched ordinary text:
  `confirm x` (ends in `irm`), `git commit -m "confirm fix"`, `docker build -t sam .`, `rg "curl docs" README.md`,
  `git log --grep "sam deploy notes"`. The block is written to an installed agent once and a later edit never
  reaches an install that already has one, so it had to be right before the first install.
- Every shell deny is now anchored. It fires when the word is a command: at the start of the text, after `;`, `&`
  (`&&`), `|` (`||`), `(` or a new line (with or without a space), behind a wrapper that runs it (`sudo`, `time`,
  `nohup`, `wsl`, `xargs`, `env`, `powershell|pwsh -Command|-c`, `cmd /c`, `bash|sh -c`), or as a path (`...\curl.exe`,
  `/usr/bin/curl`). Short words (`aws`, `sam`, `ssh`, `scp`, `sftp`, `saps`, `curl`, `wget`, `irm`, `iwr`) must be
  followed by a space or the end of the text. `--force` is a flag and needs a space before it. `rmtree(` and
  `urlopen(` are denied only inside `python -c` / `py -c`. `npx cdk` and `python -m twine upload` are named
  because the old substring match caught them by accident.
- The same commands stay denied as in 0.9.1 (every 0.9.1 test still passes). Known gaps, by design: a command behind
  a wrapper not listed above (`env X=1 aws`, `if x; then aws ..`, `uvx twine upload`), and the text `-c "aws ..`
  inside `python -c`. A path form such as `cd ~/proj/sam && ls` (a folder named like a command, then a space) is
  still denied. `git rm -r --cached build` is no longer denied (it is a tracked-file removal, recoverable from git).
- `agents/*.json` carry only the changed `permissions` block (about 3,300 shell patterns in 55 rules per agent,
  all `deny`; the file-write denies are unchanged). It is generated by `internal/tools/gen_deny_rules.py`
  (`--check` reports drift); the tests pin behaviour, not the generator.
- Tests (`tests/test_agent_permissions.py`, every agent): about 30 ordinary commands that mention a denied word
  must run; every command word is denied in 13 command shapes, 9 path shapes and 16 wrapper shapes; every denied
  phrase is denied in each shape and not when only quoted or echoed; shell patterns use only `*` (Kiro documents
  no `?`, `**` or character classes for shell patterns); a leading `*` must be followed by a separator, a path
  character, ` --` or a named wrapper.
- Playbook canary step 3 now also runs `git log --grep "sam deploy notes"`: a refusal there means the host reads
  the patterns as a plain substring match.
- Not run here: whether the installed kiro-cli reads these globs as `fnmatch` does (the tests use `fnmatch` as a
  stand-in; Kiro's V3 docs say `*` is the only shell wildcard and that compound commands are split before
  matching). Nothing was installed.

## 0.9.1: the final deny list, a Trust preflight and a canary, and the corrected hands-off story (2026-10-22)

- Correction to 0.9.0. It said experts run on KiroCrew's KAS backend, so shell and file writes could not be made
  prompt-free from the app. That holds only for member DM threads. A `session_create(agent=<x>-swe)` child is a
  `chat-N` session on kiro-cli and inherits the creator conductor's session mode when it is created (in memory
  only; the `session_create` reply does not echo it). The hands-off posture is the conductor's own mode, Trust or
  a global auto-approve grant the owner turned on, the same as for the host's `kirocrew-worker`; the experts add
  their deny block on top. The app therefore needs no allow rule, no `permissions.sessionApproval` and no
  `autoApprove`, and ships none. The 0.9.0 entry below, the README, the playbook and every agent's approval
  sentence are corrected.
- The deny block is widened and final: it is written to an installed agent once, and a later edit does not reach an
  install that already has one. Added to the 0.9.0 list: `gh pr create|merge`, `gh release create`, `gh repo
  create|delete`, `gh api`, `npm|yarn|pnpm|cargo publish`, `twine upload`, `docker push|login`,
  `terraform apply|destroy`, `kubectl apply|delete`, `helm install|upgrade|uninstall`, `curl.exe`, `Start-Process`
  (and `saps`), and `git remote add|set-url|rename|remove`. `Invoke-RestMethod`, `irm` and `iwr` were already denied
  and are now pinned by name. `tests/test_agent_permissions.py` pins each new command denied and routine
  neighbours (`gh pr view`, `git remote -v`, `docker build`, `npm install`, `terraform plan`) not caught.
- Host-conductor playbook: a preflight after the first seed (the reply does not say whether the child inherited
  Trust, so if the expert shows `pending_approval: true` on an in-project edit or test via `session_status` or
  `session_read_message`, the conductor tells the user in one line to put the conductor chat in Trust, re-creates
  any child made before the click and dispatches no further experts until then) and a canary after each install (a throwaway expert must be refused on `git push
  --dry-run`, `aws sts get-caller-identity`, `curl https://example.com` and a write to the steering folder, while
  an in-project edit and a test run complete with no prompt). The 0.9.0 routing and bind-before-seed order stay.
- `tools` and `allowedTools` are unchanged, and so are the `work_brief` and `work_report` mounts.
  `tests/test_hands_off.py` pins the corrected story, the preflight and the canary.

## 0.9.0: every agent reports to the conductor that dispatched it, and ships hard denies (2026-10-22)

- All 12 agents mount `@kirocrew-work/work_brief` and `@kirocrew-work/work_report` (KiroCrew's work-ledger
  worker pair) in `tools` and `allowedTools`, the same two verbs with the same auto-approval as the host's own
  `kirocrew-worker`. The host loader mounts the `kirocrew-work` server from those refs, the way it mounts
  `kirocrew-dashboard` for the conductor. `app.json` `mcpTools` discloses them beside the two folder tools, and
  `data/roster.v1.json` lists them per role. The conductor verbs (`work_ledger_*`) and the whole server are not granted.
- Every agent prompt gets one rule: when a conductor dispatched you, call `work_brief` first (its title and
  acceptance are the definition of done, its `decision` field the only instruction), report at each milestone
  with `work_report`, and finish with `done` plus evidence; on `not_bound` finish as usual. The approval rule
  now says "no MCP tools except the work-ledger pair and, for the conductor, its two folder tools".
- The host-conductor playbook creates the ledger item first, routes the item title with `route_crew` and passes
  the top `*-swe` match as `session_create` `agent` (the general worker when nothing matches or the job needs AWS,
  the network or a deploy), binds before it seeds, and reads reports with `work_ledger_read`. A `done` is a claim:
  the conductor checks the artifacts it names.
- Unchanged: `fs_write` and `execute_bash` follow the session's approval mode, and no network, spawn, cron or storage permission
  is declared. A host that governs an auto-approval may strip it; the call then asks for approval.
- Hard denies: every agent ships the same `permissions` block of `deny` rules for the commands and paths a
  routine job never needs: `git push`, `git reset --hard`, `git clean`, `git branch -D`, `--force`, recursive
  deletes, `aws`, `sam`, `cdk deploy|destroy`, `curl`, `wget`, `Invoke-WebRequest`, `ssh`, `mwinit`, `ada`, and writes
  to `.aws`, `.ssh`, `.midway`, `.env*`, credential files, `.kiro/steering` and `.kiro/skills`. They are denied,
  not prompted. No allow rule ships (0.9.1 corrects the reason: a conductor-opened expert inherits the
  conductor's Trust, so none is needed). `tests/test_agent_permissions.py` pins that no agent allows a denied
  pattern or an unbounded write path, that the deny patterns match what they name, and that ordinary dev commands
  (`git status`, `pytest`, `git commit`) are not caught. Needs kiro-cli 2.23 or newer.
- `tests/test_app_package.py` pins the grants, the disclosure and the prompt rule; `tests/test_round2_skills.py`
  pins the playbook steps and the version.

## 0.8.0: the coding skills ship again, and every agent is told to read the lessons (2026-10-22)

- `tdd`, `code-review`, `codebase-design` and `diagnosing-bugs` ship with the app again, each in this app's
  own words with its `PROVENANCE.md`: `tdd` is mapped to the test, implementation, refactoring and debugging
  engineers, `code-review` to the code reviewer, `codebase-design` to the architect, `diagnosing-bugs` to the
  debugging engineer. This supersedes the 0.7.0 host delegation. 17 skills become 21. The shipped `tdd` is
  general: its lines about sign-in helpers in tests and a cloud data-store fake were rewritten without the
  host's names and the specifics stay in the host's own notes.
- Every agent prompt now ends its host-skills paragraph with "Before you write, fix, test or review code, read
  brel-skill and then coding-lessons; both are mapped to you." Until now nothing told an agent to read
  `coding-lessons`.
- `security-reviewer-swe` now loads `brel-skill` and `coding-lessons`, the only specialist that did not.
  `code-reviewer-swe` no longer loads `security-review`: its prompt never named it, and the security reviewer
  owns it.
- The conductor prompt states the real skill count (it said 20; it is 21) and the new tests read it from
  `app.json`.
- `coding-lessons` gains 13 owner-approved general lessons (git untrack through a temporary index, editable
  installs after a script move, sandbox profiles, one-process test baselines, aborted baselines, scratch
  clones under the temp folder, stale module re-imports, SHA ticks last, and four review habits) and loses the
  chat, round and issue ids from four older ones.
- Routing words (`setup/routing.json`) for six specialists, so 16 sample tasks no longer reach nobody or tie:
  the word `backend` is gone from the implementation engineer.
- `security-review` no longer points at a reference that needs an app this package does not ship; the
  documentation and UI skills lose their last mentions of it. `tests/test_routing_words.py` pins the routing.

## 0.7.1: one description per skill (2026-10-22)

- `database`, `documentation`, `repo-audit` and `security-review` no longer ship
  `agents/openai.yaml`. It repeated each skill's description in another tool's format,
  and nothing in KiroCrew reads it. `tests/test_app_package.py` pins that no skill ships one.

## 0.7.0: every skill in our own words (2026-10-21)

- The four third-party skills are gone, and with them `github-public-skills/`. Their ideas were
  rewritten in this app's own words: `prototype` is now `implement`'s prototype mode
  (`references/prototype.md`), `wayfinder` is the conductor skill's planning modes
  (`references/planning.md`), `skill-inspector` is `security-review`'s install review
  (`references/skill-review.md`, a scanner only if one is already installed), and
  `writing-for-agents` is an own skill that writes rules as "When X, do not Y". 20 skills become 17.
- `grilling`, `handoff`, `implement`, `wait-what`, `wizard` and `resolving-merge-conflicts` were
  rewritten in this app's own words; their `NOTICE.md` and upstream `agents/openai.yaml` files are gone,
  and each now has a `PROVENANCE.md`. A check against the replaced text found no shared run of 8 or
  more words. `tests/test_round2_skills.py` pins the result.
- `software-architect-swe` now loads `implement` for prototype mode. The upstream registry
  entries `mattpocock-skills` and `nvidia-skillspector` were removed.

## 0.6.5: README matches the package (2026-10-21)

- A live `code-reviewer-swe` review found the README's expected enable output still saying 23 skills; the
  manifest has 20. Fixed, and the Layout table now names `setup/routing.json`, `tools/host_setup.py` and
  `tools/export_app.py`. `tests/test_app_package.py` now checks the README's counts, version and setup files
  against the package.

## 0.6.4: seven more general lessons (2026-10-21)

- `skills/coding-lessons` gains 7 owner-approved lessons, rewritten from host lessons without host detail: synthetic identities in fixtures, landing on a moving shared main, bounded mutation runs, checking a PID on Windows, calling the right bash on Windows, memory-capped suite runs, and like-for-like baseline comparisons. Guarded by `tests/test_internal_split.py`.

## 0.6.3: routing tool load step (2026-10-21)

- Playbook step 1 now says how to load `route_crew` when it is deferred (a live conductor check found it missing from the tool list), with `setup/routing.json` as the fallback. Guarded by `tests/test_host_setup.py`.

## 0.6.2: a copied app passes its own checks (2026-10-21)

- A copy of the app on its own (the zip, unpacked anywhere) now passes `tools/validate_kit.py` and `tools/check_agent_system_drift.py`: the neighbour-conductor and Apple-kit checks report "not checked" when NO neighbour app sits beside the app, and stay strict inside the kirocrew_apps checkout. The tests that need the neighbour apps skip with that reason in a lone copy. `tests/test_internal_split.py` exports a copy and runs both checks in it.

## 0.6.1: ready to copy (2026-10-21)

- `tools/export_app.py --zip FILE` packs the export (one top folder, no `internal/`, no caches) and refuses to overwrite or to pack a copy that names a host detail. Tested in `tests/test_internal_split.py`.
- README: version line corrected, new "Copy the app to another machine" steps. `app.json` setup text now names `tools/host_setup.py` and the host-conductor route.

## 0.6.0: any host conductor runs the team (2026-10-21)

- New `tools/host_setup.py` and `setup/routing.json`: after install, one command registers a crew per agent and gives each specialist its routing words. It never overwrites the host's own words; `--check` writes nothing. `tests/test_host_setup.py` covers a fresh host, a second run and a host override.
- The conductor skill's host-conductor section is now a full playbook: route, file sessions by project, open one specialist session per node, accept on evidence, close when accepted, weekly clean-up.
- The lead's prompt points users and nodes at that playbook.

## 0.5.0: general knowledge ships, host knowledge stays home (2026-10-21)

- New `coding-lessons` skill: general lessons learned in real work, loaded by every agent that loads `brel-skill`.
- New optional `internal/` folder for host-only rules, lessons, project notes and leak words. Nothing shipped points at it; the host wires it in.
- New `tools/export_app.py`: exports the app without `internal/` and fails on any host detail (generic home paths plus the host's `internal/leak-terms.txt`). `tests/test_internal_split.py` guards both.
- The conductor prompt's skill inventory is corrected (20 skills; four third-party ones remain) and gains the knowledge and lesson-candidate rules. The conductor skill documents how a host conductor runs the team.
- The brel-skill host-word test reads host words from `internal/leak-terms.txt` instead of naming them in a shipped file.

## 0.4.0: brel-skill and host-delegated skills (2026-10-21)

- `coding-discipline` is replaced by `brel-skill`, the owner's single coding rule set, kept byte-identical to the host copy and free of host specifics.
- `tdd`, `code-review`, `codebase-design` and `diagnosing-bugs` are no longer vendored: every agent reads the host's versions through the host skill index, with `brel-skill` as the fallback. This supersedes the round 3 decision below.
- Every agent prompt gains a `Host skills:` paragraph: host skills and the host's *-swe overlay may tighten the work, never widen tools, permissions or approvals.

## Unreleased: round 3 (2026-10-08)

- `tdd` in this app is canonical for the app. The host's personal copy at `~/.kiro/skills/tdd` is independent and is left untouched; the two are not reconciled (decided 2026-10-08).

## 0.3.0: skills absorbed, re-pinned and ported to upstream v1.3.1

- Round 2 of the 2026-10-08 apps audit. (source: kirocrew-apps-audit/round2/software-engineering-control.md)
- Six mattpocock skills are now maintained here under `skills/`: `grilling`, `handoff`, `implement`, `wait-what`, `wizard` and `resolving-merge-conflicts` (deleted upstream in `v1.3.0`). Each keeps upstream's MIT copyright and licence text in `NOTICE.md`; their `github-public-skills/` copies are removed.
- `wizard` is platform-neutral and never writes a secret: its bash `template.sh` (which ran `gh secret set` and wrote `.env`) is replaced by a Markdown checklist the human follows.
- `karpathy-guidelines` is replaced by `coding-discipline`, a clean-room rewrite: upstream publishes no LICENSE file, so its text could not be kept. All eight agents that loaded it, and three more, now load `coding-discipline`.
- The seven remaining mattpocock skills are hand-ported to `v1.3.1` (`24fe0ef`). The old pin `3cca18b` is recorded as what it is, the merge of PR #1025, not tag `v1.2.3` (`6acc160e`). The glossary file is `GLOSSARY.md`; a legacy `CONTEXT.md` is still read.
- `skill-inspector` no longer hardcodes `~/.local/bin` or `/tmp` paths; `codebase-design`'s HTML report loads no CDN script by default.
- Routing: `data/roster.v1.json` gains `specialistDomains` (one specialist per in-team domain) and `tools/route_work.py` reports it as `local_specialists`. The conductor's roster names each specialist's skills, its own team rule routes neighbour work instead of handing it back to itself, and the conductor skill's Team lines match the roster (including `session-folders`).
- Agents gain obvious missing skills: `code-reviewer-swe` adds `tdd` and `security-review`; `ui-engineer-swe` and `database-specialist-swe` add `diagnosing-bugs`; `database-specialist-swe`, `documentation-engineer-swe` and `repo-maintainer-swe` add `coding-discipline`.

## 0.2.1: every neighbour lane routes to that app's own conductor

- Round 24; the report is dated 2026-10-05. (source: integration-r10.md R22-F5a-2, r24 A23)
- `library/agent-system/registries/neighbour-teams.yaml` routes venture-control, aws-operations, research-studio and agentic-voice-crew-bridge to each app's own conductor (`venture-control-conductor`, `aws-operations-conductor`, `research-studio-conductor`, `agentic-voice-crew-bridge-conductor`), each `declared` in its app.json. They routed to `engineering-platform-lead`, `aws-agent` and `rs-supervisor` (all `chosen`), and voice was `no-target`. (source: integration-r10.md R22-F5a-2)
- `voice-runtime-operations` now routes (exit 0) instead of escalating (exit 3). Tests pin all six neighbour conductors exactly and still cover exit 3 and exit 5 with a built registry. ROUTING.md and README.md match. (source: r24 A23)

## 0.2.0: one tree, a conductor and eleven skill-backed specialists

- Rounds 13 and 14; the reports date both 2026-10-02. (source: integration-r10.md)
- The separate `software-engineering/` source tree is folded into this app, which is now the only copy. `tools/import_software_engineering.py` is retired. (source: r13-se-unified.md)
- The 29 persona wrappers are replaced by a conductor, `software-engineering-lead-swe`, and eleven skill-backed specialists, each with minimal local tools and its skills as `skill://` resources. Only reads are auto-approved; every file write and shell command asks. (source: r13-se-unified.md)
- Upgrading from 0.1.0 drops the 27 retired persona agents; `software-architect-swe` keeps its name with a new definition. (source: README.md)
- `app.json` goes from 0.1.0 to 0.2.0: 12 agents, 23 skills (adds `setup/session-folders`), and `mcpTools` declares only the two folder tools. (source: r13-se-unified.md)
- `setup/session-folders.json` declares the 13-folder Software Engineering tree. The conductor creates only the missing folders with `chat_folder_create`, one approved call at a time. The vendored checker accepts `software-engineering-lead-swe` as this app's conductor, and the planner can read the folder tree from stdin (`--existing -`). (source: r13-se-unified.md, r13-session-folders.md, r14-apple-se.md, r14-polish.md)
- 30 bugs fixed in `route_work.py`, `validate_kit.py`, the drift check, the source index, the dashboard helper (proxies ignored, `..` paths refused) and the skills' hygiene and report validators. (source: r13-se-unified.md)
- `dashboard_api.py` and its test moved out of the app to the repository's own `tools/` and `tests/`. (source: r13-session-folders.md)
- The skills' validators were hardened: SQL row-cap, `EXPLAIN ANALYSE` and `TABLE` bypasses are blocked, four-part versions are accepted, a drive-relative path is rejected, and bad input exits 2 instead of crashing. Three validators moved from CRLF to LF. (source: r14-apple-se.md)
- The 15 `github-public-skills/*/UPSTREAM.md` "Refreshing" paragraphs point at `tools/upstream_skill_check.py` instead of the retired importer. (source: r14-apple-se.md)
- Apple and learning work routes to those apps' own conductors. (source: r14-apple-se.md)

## 0.1.0: generated persona package

- Generated by `tools/import_software_engineering.py` from the separate `software-engineering/` source tree. (source: r3-software-engineering.md, r13-se-unified.md)
- 29 persona agents with no tools and no installed skill, and 22 skills. (source: r13-se-unified.md)
