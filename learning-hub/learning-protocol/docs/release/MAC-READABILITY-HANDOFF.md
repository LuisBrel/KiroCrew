# Readability update: main-to-Mac handoff

## Delivery boundary

The owner requested final source consolidation on GitHub and will sync/build on
Mac later. This is a source handoff, not an all-course release approval.

The shared implementation is commit `562c5a2301e8cf4f0bc80fdf7050422f8b8177db`;
`ff0aa32d92024fd39a5e4af2de0ca413bbb55ca2` records the unsuccessful build retry.
The final handoff aligns the older coding-agent prompts and portable procedural
reference with the unified renderer. It removes obsolete four-document defaults
and fixed-length compression instructions, without changing course contracts,
source evidence, learner progress, app settings or registrations.

Read [the finalisation record](READABILITY-FINALISATION-20260923.md),
[the validation history](READABILITY-20260923.md),
[canonical build/release](../BUILD_AND_RELEASE.md) and
[structured reading](../design/structured-reading-standard.md).
The coding-agent entry point is [CLAUDE.md](../../CLAUDE.md).

## Branch accounting

The temporary `study-guide-readability-20260923` branch contains only the creation
and removal of a short-lived review workflow. Its tip
`793cc8285dbf514a67e9eb24a2bc208fdea467c8` has the exact same source tree as its
baseline `7fa98f65d342ec62d007c1062933f0b27062bf92`. The handoff merge retains current
main and includes that temporary tip as a second parent, so no readability work
is left unmerged and the temporary workflow is not restored.

The remote branch name may still exist: the connected GitHub actions expose no
branch-delete operation, and no desktop was connected during finalisation. A
merged branch name is not pending source work. Section 5 below removes only this
known branch after verifying its unchanged tip and merged ancestry.

The unrelated `fix/apple-reminders-bridge` branch and PR #49 were left untouched.
This handoff is not approval to merge or discard unrelated Apple work.

## 1. Preserve the local workspace

Use the existing `nibelung-vault/agents` checkout containing the original source
files. Preserve the old Computer Vision guide for before/after review. Keep source
originals, ignored output assets and personal copies; never use `git clean`, a hard
reset or a force-pull to obtain the update. The build preserves earlier generated
editions under assets/previous_builds and refuses protected personal copies.

A clean Git worktree does not prove that local source files or external assets are
present. Missing dependencies, source references, qualified rendering tools and
existing evidence must still pass their ordinary checks.

## 2. Sync main without overwriting local work

Run from inside the existing agents checkout. The block stops for local changes,
an unexpected remote, divergent history or local-only commits on main.

```bash
(
  set -eu
  cd "$(git rev-parse --show-toplevel)"
  case "$(git remote get-url origin)" in
    https://github.com/nibelung-vault/agents|https://github.com/nibelung-vault/agents.git|git@github.com:nibelung-vault/agents.git|ssh://git@github.com/nibelung-vault/agents.git) ;;
    *) echo "Stop: origin is not the expected agents repository." >&2; exit 1 ;;
  esac
  if [ -n "$(git status --porcelain)" ]; then
    echo "Stop: preserve and reconcile local changes before syncing." >&2
    exit 1
  fi
  git fetch --prune origin
  git switch main
  git merge --ff-only refs/remotes/origin/main
  if [ "$(git rev-parse HEAD)" != "$(git rev-parse refs/remotes/origin/main)" ]; then
    echo "Stop: local main contains commits not on origin/main." >&2
    exit 1
  fi
  git merge-base --is-ancestor 562c5a2301e8cf4f0bc80fdf7050422f8b8177db HEAD
  git log -3 --oneline
)
```

## 3. Build and check all available authored courses

Use the versions pinned in the repository; do not change lockfiles to bypass a
qualification failure. The conventional LibreOffice path below must point to the
owner-approved installation. Adjust only that path when installed elsewhere.
Run from inside the same checkout after a successful sync.

```bash
(
  set -eu
  cd "$(git rev-parse --show-toplevel)/learning-protocol"
  command -v uv >/dev/null
  uv sync --locked
  uv lock --check
  export LEARNING_OFFICE="/Applications/LibreOffice.app/Contents/MacOS/soffice"
  test -x "$LEARNING_OFFICE"
  uv run --locked python tools/build_doctor.py --office "$LEARNING_OFFICE"
  uv run --locked python scripts/check_build.py \
    --reproduce --all-courses --office "$LEARNING_OFFICE"
)
```

The combined command already runs the reading-layout audit, core and portable
suites, catalogue/package checks, maintained examples/studios, reproducibility,
all-authored-course build/render and portable sync-drift checks. Do not run an
extra regeneration merely to duplicate this work. Read errors in the stage logs;
do not weaken validation, invent missing sources or run historical reconstruction
scripts over the reviewed input contracts.

## 4. Inspect the actual outputs and record acceptance

| Evidence | Location under learning-protocol/ | Acceptance |
|---|---|---|
| Combined checks | output/_checks/check-report.json | passed is true; no portable drift; every requested stage succeeded |
| Readability/repetition | output/_checks/reading-layout.log | No layout-preservation errors; repeated passages reviewed in context |
| Batch builds | output/_batch/assets/rebuild_report.json | Every selected authored course passed; unauthored configurations disclosed |
| Learner document | output/<course>/Study_Guide.docx | Complete text, questions/answers, examples and working internal links |
| Per-course reports | output/<course>/assets/ | Current contract, readability, repetition and matching render evidence |

Inspect every final page before claiming visual approval. Pay particular attention
to the Computer Vision first-unit transition, concise navigation versus lesson
teaching, the three separated questions, selective term emphasis, studio content,
condition/action guidance, equations and diagram placement. Check German connected
reading and vocabulary, Python code and outputs, and full quantitative working.

“All courses” means the available input/*/study_package.json contracts. A folder
without an authored contract is not a finished course. Repetition candidates are
review suggestions, not automatic deletion instructions; preserve purposeful
retrieval, glossary lookup and question restatement in answer keys.

A successful build/render is not factual re-verification, final Word typography
acceptance or learner mastery. Record reviewer coverage against the exact DOCX/PDF
hashes through the existing release workflow, without fabricating approval.
Rebuilds do not update Learning Hub source registrations or publish learner state.
Commit reviewed source fixes and concise validation records only. Generated guides,
render caches, original copyrighted sources, credentials and learner data stay out
of the tracked source tree; use the existing reviewed export workflow for delivery.

## 5. Remove the already-merged temporary branch name

This operation is not needed to build. Run after syncing; it refuses an unexpected
remote, a changed branch tip, or a tip not contained in current origin/main.
The explicit lease protects against another push between review and deletion.
It does not force-update main or touch the unrelated Apple branch.

```bash
(
  set -eu
  cd "$(git rev-parse --show-toplevel)"
  case "$(git remote get-url origin)" in
    https://github.com/nibelung-vault/agents|https://github.com/nibelung-vault/agents.git|git@github.com:nibelung-vault/agents.git|ssh://git@github.com/nibelung-vault/agents.git) ;;
    *) echo "Stop: unexpected origin." >&2; exit 1 ;;
  esac
  branch=study-guide-readability-20260923
  expected=793cc8285dbf514a67e9eb24a2bc208fdea467c8
  remote_line=$(git ls-remote --heads origin "refs/heads/$branch")
  if [ -z "$remote_line" ]; then
    echo "Temporary remote branch is already absent."
    exit 0
  fi
  actual=${remote_line%%[[:space:]]*}
  if [ "$actual" != "$expected" ]; then
    echo "Stop: the temporary branch changed; review before deleting." >&2
    exit 1
  fi
  git fetch origin main
  git merge-base --is-ancestor "$expected" refs/remotes/origin/main
  git push --force-with-lease="refs/heads/$branch:$expected" origin ":refs/heads/$branch"
  git fetch --prune origin
)
```

## Validation status at handoff

The earlier implementation record documents 115 targeted component tests and a
five-page component visual review, not the full production suite. The finalisation
passed eight documentation-contract tests (including syntax checks of all three
shell examples) and five offline Git cleanup fixtures. This does not run
the course build. Full locked integration, all-course builds and page-by-page
acceptance are intentionally reserved for the owner's later Mac run. No green
GitHub Actions result or bug-free guarantee is asserted.
