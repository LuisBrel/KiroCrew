# W00 — Install and Health Check

## Trigger

The package has just been extracted, moved, upgraded, or installed on a new machine.

## Participants

User, local scripts, optional Skill Engineer.

## Inputs

Package directory, intended Agent Skills root, intended learning workspace, optional host installation.

## Steps

1. Verify `VERSION`, `LICENSE`, and package directory permissions.
2. Run `python3 scripts/validate_package.py`.
3. Run `python3 -m unittest discover -s tests -v`.
4. Install skills with `scripts/install.sh` or `scripts/install.ps1`.
5. Initialize a workspace with `scripts/init_workspace.py`.
6. Run `python3 scripts/doctor.py --workspace <path> --skills-root <path>`.
7. In your Agent Skills host, register the Skills root and create the all-in-one assistant.
8. Run three smoke prompts: routing, state read, and a domain lesson trigger.
9. Record package version and installation paths in the workspace configuration.

## Outputs

Validated package, installed skill folders, initialized workspace, doctor report, and manual host configuration checklist.

## Completion gate

No validator/test errors; the host discovers the expected skills; the assistant can read the workspace and routes a lesson to the correct domain skill.
