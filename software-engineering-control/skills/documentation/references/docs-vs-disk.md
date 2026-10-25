# Docs against disk

Read this for a version bump in a multi-app repository, or a sweep that checks what the docs say against what
is on disk.

## A version bump

- When you bump a version, do not search for one spelling only. List every hit of the old and the new version,
  digit-bounded (`0.2.0` must not match `0.20`), in the dotted, escaped-dot, underscore, hyphen and tuple forms.
- Classify each hit before editing: a carrier (manifest, package version, code constant, UI label, README
  header, test expectation), content (sample data) or history (older changelog entries, saved reports). Change
  only carriers.
- Write the consistency test first: one assertion per carrier against the manifest version, plus "the first
  changelog heading equals the manifest version". See it fail, then edit.
- When a derived file depends on the version (checksums, screenshots, generated manifests), do not edit it by
  hand. Regenerate it with the project's own tool, last.

## A docs sweep

- When docs and code disagree, do not change the code to match the docs. Code and manifests are the truth; fix
  the docs.
- When a doc states a count or a path (agents, skills, tests, commands), do not keep it unchecked. Count it on
  disk, and fix it with an exact old-to-new edit.
- When a changelog is missing, do not write it from memory. Build it only from recorded history, and leave out a
  date no source states.
- When a search says a doc is unreferenced, do not delete it on that alone. Manifests, link checks, navigation
  tests and code that builds paths can still use it.
- When a doc is a dated record, do not rewrite it. Move it to a history folder unchanged.
- When counts match between two test runs, do not call the suite unchanged. Compare failure names.
