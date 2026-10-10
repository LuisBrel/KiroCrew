# Portable Git bundles

`initial-repository.bundle` contains the clean initial `main` history. `golden-reference-failure-cases.bundle` contains one `training/<case>` branch for every intentionally incorrect fixture under `examples/failure-cases/`. Bundle binaries are generated deterministically by `scripts/create_git_bundles.py`, are excluded from the raw Git index to avoid self-reference, and are included in distribution archives.

Verify with `git bundle verify git-bundles/initial-repository.bundle` and clone with `git clone git-bundles/initial-repository.bundle Apple-Agent-System`.
