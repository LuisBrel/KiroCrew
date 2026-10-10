# Integrated repository selection

Within Apple Protocol, use the parent `scripts/prepare_task.py` with an explicit
repo, role, product profile, owned paths and criteria. This is a read-only task
packet; it does not install agents or overwrite the application’s instructions.
In the KiroCrew app package, where that parent script is not shipped, the app's
Conductor folder and `templates/TASK_HANDOFF.md` take its place.
The generic standalone procedure below applies only to a separately distributed
standalone kit. Do not run its bootstrap on this integrated capability module.

## Retained standalone procedure

# Select, create, or attach a repository


**Trigger:** starting a project, changing repository, or adopting this kit in an existing application.
**Load:** `repo-bootstrap`, `project-configuration`, `agent-orchestration`. Read the [bootstrap contract](../docs/steering/BOOTSTRAP_CONTRACT.md).

## Inputs and authority
Obtain an explicit absolute local target path and intended mode. A GitHub URL alone is not a local checkout. Record the remote URL without credentials, current branch/commit, project candidates, owner of existing instructions, and repository trust decision. Dirty state is recorded only after trusted status inspection in a local copy of `config/repo-target.example.json`. Do not guess a repo from the most recently opened folder. Cloning, installing tools and executing build scripts are separate trust decisions.

## Procedure
1. Inspect metadata without invoking status or build code:
   ```sh
   python3 scripts/inspect_repo.py /absolute/path/to/repo
   ```
   After reviewing Git configuration and helper/filter commands, `--trust-repo` permits status inspection. Until then, dirty state is unknown rather than assumed clean.
2. For a new repository, preview `python3 scripts/bootstrap_repo.py new --target /absolute/path/to/new-app`. The destination must be absent or empty. After approving the file plan, repeat with `--apply`. This copies files; it does not initialize Git, configure an account, clone, or create a remote repository.
3. To attach, preview `python3 scripts/bootstrap_repo.py attach --target /absolute/path/to/existing-repo`; review, then repeat with `--apply`. The kit lives in `.apple-kit/`; application files stay where they are. Existing root `AGENTS.md` is preserved. Read the generated `APPLE_KIT_BOOTSTRAP.md` and deliberately merge its pointer into the existing root instructions. Without that integration, automatic steering discovery is not guaranteed.
4. Inspect new files and relative skill symlinks. Do not overwrite another skill or flatten unrelated instructions. Conflict means stop and resolve manually.
5. For Claude, preview then apply `scripts/install_client_skills.py --client claude --repo /absolute/path/to/repo`. Codex/Cursor use the canonical `.agents/skills` tree. Client versions vary: start a new session and ask the agent to enumerate applicable skills and explain where they were read. Record G090 evidence. Presence on disk is not proof of discovery.
6. Reinspect project candidates. If no Xcode project exists, choose **either** the existing XcodeGen scaffold after pinning/reviewing XcodeGen **or** an Xcode-generated project with manually wired package/resources. Do not generate competing projects. No generator is invoked automatically.
7. Record the selected `.xcodeproj` or `.xcworkspace`, shared scheme, minimum deployment OS, target simulator, package paths and build commands. The SDK used to compile and the minimum supported device OS are different decisions.
8. Run kit checks first, then the [Mac configuration workflow](02_MAC_CONFIGURATION.md). Review before any Git initialization/commit/push. Remote creation/publishing remains owner-authorized.

**Output:** inspected target, adopted steering, proven skill discovery, explicit project/scheme, conflict-free copy plan.
**Stop:** dirty/conflicting unrelated work, symlinked write target, missing authority, multiple unselected projects, or absent Xcode on the machine that must build.
**Acceptance:** existing files unchanged except explicitly agreed integration; no fabricated repository URL or signing identity. Gate G086/G090 remain pending until real evidence exists.
