# W03 — `book-to-skill` Conversion

## Trigger

One or more structured prose documents should become an on-demand source/reference skill.

## Participants

Book-to-Skill Bridge, Source Grounding, optional Skill Engineer.

## Steps

1. Confirm processing rights and source trust level.
2. Confirm the reviewed upstream tag and extractor dependencies.
3. If absent, install `book-to-skill` yourself from upstream (`https://github.com/virgiliojr94/book-to-skill`, MIT) at that tag; this package ships and installs no copy.
4. Run the upstream conversion on files/folder/glob with an explicit skill slug and `--install-missing no`.
5. Inspect generated `SKILL.md`, chapters, glossary, patterns, cheatsheet, metadata, and source markers.
6. Run upstream checks/advisory scans and package Skill validation.
7. Register the generated skill path in your Agent Skills host.
8. Record the generated skill directory, version, source hashes, and scan results.
9. Continue to W04; do not treat conversion as course completion.

## Outputs

Installed source skill and conversion manifest.

## Completion gate

The generated skill is valid, traceable to its source, safe enough to load, and accessible to the learning assistant.
