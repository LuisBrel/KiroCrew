# Version resolution

## Resolution order

Use the strongest available evidence:

1. **Lockfile** - exact resolved version for the relevant workspace/package.
2. **User-supplied runtime or installed-package output** - exact version, but
   record the environment it came from.
3. **Manifest** - a declaration or constraint, not proof of the installed
   version. Fill `version_caveat` with the exact limitation that installed
   runtime resolution was not verified.
4. **Explicit user statement** - valid for a planned target or isolated question.
5. **Unknown** - stop and ask, or give clearly separated alternatives.

Do not execute an installer, package manager update, Docker pull, or setup
script. Read existing files only.

## Package identity

Record:

- ecosystem (`npm`, `pypi`, `crates`, `maven`, `nuget`, `go`, or `other`);
- canonical package name;
- module/import name when it differs;
- workspace or environment whose version was resolved; and
- the exact file, command output, or user statement used as evidence.

Monorepos can contain several versions. Resolve the one used by the requested
target, not the first matching lockfile entry.

## Compatibility rules

For a resolved `4.2.3`, prefer documentation explicitly labeled `4.2.3`, then
`4.2`, then a stable version-agnostic specification. Documentation for `4.3`,
`5.x`, `main`, or `latest` does not prove behavior in `4.2.3`.

Migration guidance records:

- source version and source-version documentation;
- target version and target-version documentation;
- added, changed, deprecated, and removed behavior; and
- the point at which the change took effect.

## Good and bad resolution

Good:

> `uv.lock` resolves `httpx` 0.27.2 for the API workspace. Use the 0.27
> reference and 0.27.2 release notes.

Bad:

> `pyproject.toml` says `httpx>=0.24`, so I used the latest docs.

The manifest range does not identify what is installed, and latest may have
different defaults.
