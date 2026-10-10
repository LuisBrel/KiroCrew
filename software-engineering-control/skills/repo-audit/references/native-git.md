# Native Git read-only inspection

## Safe baseline

Use existing native Git. Start with:

```text
git rev-parse --show-toplevel
git status --short --branch
git rev-parse HEAD
git branch --verbose --verbose
git log --oneline --decorate -n 20
git remote --verbose
```

These commands read local state. Narrow later commands to the requested paths
and commits.

## Staleness

`origin/main` is a local remote-tracking ref. It is current only as of the last
fetch. Record the ref timestamp when it matters. Do not fetch silently; a fetch
uses the network and changes local refs/configured metadata.

## Dirty worktree protocol

- Record changed/untracked paths.
- Do not assume changes are disposable.
- Do not reset, clean, checkout, switch, stash, or overwrite.
- Read changed content only when needed and allowed by confidentiality scope.
- Work with user changes when implementing an explicitly requested change.

## Additional read-only checks

Use as needed:

- `git diff --stat` and scoped `git diff -- <path>`;
- `git diff --cached --stat`;
- `git show --stat <commit>`;
- `git tag --list --sort=-creatordate`;
- `git for-each-ref` for machine-readable branch/ref data;
- existing test/CI configuration and release notes.

Do not run hooks or repository scripts merely to inspect health.

## Good and bad local claims

Good:

> Worktree dirty: two tracked files and one untracked fixture as of 10:20.
> No cleanup was performed.

Bad:

> Repository clean after I reset the unrelated files.
