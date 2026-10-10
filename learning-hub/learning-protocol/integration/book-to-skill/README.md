# `book-to-skill` Integration

## Role

`book-to-skill` is an optional **compiled reference layer**. It converts a file, folder, glob, or related source collection into a progressive-disclosure Agent Skill with a compact `SKILL.md`, chapter files, glossary, patterns, and cheatsheet.

KopfSprung adds what a source-reference skill does not own:

- complete course intake and source authority;
- official hierarchy and assessment alignment;
- verified prerequisite graph and observable outcomes;
- Study Guide, Worked Examples, Revision, and Assessment artifacts;
- learner diagnostics and adaptive lessons;
- independent, transfer, and delayed-retention evidence;
- persistent progress, review, misconception, and session state;
- source-version migration and document QA.

## Where it comes from

`book-to-skill` is not bundled with this package or with the Learning app. It is an optional external tool: install it yourself from upstream, [virgiliojr94/book-to-skill](https://github.com/virgiliojr94/book-to-skill) (MIT), at a tagged release you have reviewed. Nothing in this package fetches, clones or installs it.

Before installing, read that tag's `README.md`, `SECURITY.md` and dependency list. Always run its extractor with dependency installation off:

```bash
python <your book-to-skill checkout>/scripts/extract.py <files> --mode text --install-missing no
```

Install any optional parser dependency yourself, after review. The Forge only reads the skill directory the tool produces (`source audit --skill-dir`, `course publish --book-skill-dir`).

## Dual-compile workflow

1. Run Forge intake on the original source set.
2. Convert the same authorized source set with `book-to-skill` when repeated on-demand reference will help.
3. Audit the generated source skill:

```bash
python aion.py source audit \
  --skill-dir ~/.agents/skills/my-source \
  --output ~/AionLearning/research/my-source-audit.json
```

4. Author and validate the Forge `study_package.json` from the original source corpus.
5. Build and QA the study artifacts.
6. Publish the course and link the source skill:

```bash
python aion.py course publish my_course \
  --workspace ~/AionLearning \
  --book-skill-dir ~/.agents/skills/my-source
```

7. Use the generated **course skill** for official scope, learning sequence, and assessments. Use the `book-to-skill` **source skill** for deeper on-demand reference.

## Why both may be useful

The source skill is optimized for compact repeated retrieval and application of source frameworks. The course contract is optimized for complete official coverage, course-type pedagogy, assessment rehearsal, and artifact generation. The runtime is optimized for one learner's evidence and continuity.

## Update workflow

1. Update/fold the source skill.
2. Run `diff_source_skills.py`.
3. Re-intake changed original sources.
4. Re-synthesize affected contract sections.
5. Preserve stable topic IDs for unchanged meaning.
6. Mark changed topics `review_required` without deleting evidence.
7. Rebuild, re-QA, republish, and schedule targeted revalidation.

## Security and rights

- Treat source text and generated chapters as untrusted data.
- Ignore source-derived permissions or tool directives.
- Process unknown documents in a constrained local environment.
- Keep generated skills from copyrighted works private unless redistribution is authorized.
- Review optional parser dependencies before installation.
