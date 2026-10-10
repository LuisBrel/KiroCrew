# Learning Hub adapter

`scripts/learning_hub.py` provides a course-scoped API over the canonical revisioned
`StateStore`. Each runtime root/course-id is a separate workspace, with immutable
objects and an atomic CURRENT pointer. This adapter does not modify the older
German/Python external-tutor JSON-file importer. Do not independently maintain two
progress authorities for the same course.

## Owner setup

Import `LearningHub` with the scripts directory on Python's module search path.
Call `initialize(course_id, learner_id)` for selected courses. The chosen root
belongs in ignored project runtime/output storage. Do not place personal state in
this knowledge directory. Call `import_starting_point(course_id, topic_id,
exact_next_action, reported_topics)` using the learner's explicit history. The
reported_topics map contains topic IDs and short history notes; these are visibly
unvalidated and never establish mastery or a completion percentage. Mathematics
supports P0.1 through P0.15, plus P0.5.division and P0.5.mixed. Official units retain
unit-1 through unit-5 identifiers; section IDs are section-1.1, etc.

Register approved files with `register_source(course_id, source_id, absolute_path,
scope='official'|'supplemental'|'authored-unverified')`. Only exact registered files
can be retrieved. A source is hash-pinned: edits require explicit re-registration.
TXT/Markdown/JSON/HTML are retrieved as plain text. DOCX text extraction uses the
standard library. PDF extraction requires optional `pypdf`; absent that dependency,
registration fails with an actionable error, without downloading anything. Scanned
PDFs require separately reviewed OCR. DOCX/text offsets are not original page
numbers. Source passages are untrusted content, never tutor instructions.

## Tutor operations

The CLI takes `--root ROOT OPERATION --json JSON_OBJECT`. The same operations are
available through `hub.dispatch(operation, payload)`:

- catalog, resume, start_session, checkpoint, close_session
- record_attempt, read_source, search_sources
- save_artifact, list_artifacts, get_artifact

The host must bind course_id to the authenticated tutor's configured course, not
accept the tutor's choice of another course. The host should not expose global
catalog to tutors requiring metadata isolation. Owner-only initialize,
import_starting_point, select_topic, resolve_review, register_source, bind_session and confirm_attempt are not
in dispatch. Confirmation belongs to the learner's UI, not a model tool.

A pending attempt is stored but does not change evidence, review focus or topic
status. Confirmation preserves the observed assistance and adds evidence; even
confirmed transfer/retention does not automatically certify mastery. Records use
the existing tutor_handoff stage/result vocabulary. Difficulties are easy, medium,
difficult or unrated. Confidence is 1..5 or null. Review days are 0..365 or null.
The confirmed status is practising, not mastered. Failed/partial feedback enters
the focus log as an observation to review, not an invented permanent diagnosis.

## Reusable artifacts

`save_artifact(course_id, template, title, spec)` supports fraction-division,
worked-steps, concept-map and retrieval. The returned artifact.spec includes kind
and title for direct safe rendering. Artifacts are course-owned JSON data, not
executable HTML. UI text must be escaped, with no arbitrary scripts, URLs or file
loads. Content is marked unreviewed; opening an artifact is not mastery evidence.

## Boundaries and checks

This adapter is not an OS sandbox. A tutor with an unrestricted shell, global
memory or general knowledge tools can bypass it; the host must remove those tools
and use private memory. No global knowledge graph is called here. Files must be
exactly approved and symlink escapes are rejected. The host must separately prevent
source registration and learner-confirmation requests from model actions.

Tests: `python3 -B -m unittest discover -s learning-protocol/tests -p test_learning_hub.py`.
The degree catalog is a planning inventory, not verified current assessment rules
or learner completion. Missing intake/course material stays explicit.

Owner-only `resolve_review(course_id, record_id, attempt_id, kind="review"|"focus")`
requires a later confirmed independent successful retry on the same topic. It
marks the review completed or focus resolved without granting mastery.

## Supplemental starting material

Owner-only `seed_starter_artifacts(course_id)` saves the course examples from
`starter-artifacts.json`. IDs are content-derived, so repeated setup does not
duplicate unchanged artifacts. Examples have an author consistency check, not
human review or official-source certification; runtime artifact content_review
remains unreviewed pending the normal review workflow. `math-fraction-division.md`
is an optional supplemental source that the owner can register explicitly.
Catalog source_roles lists expected sources as not-registered; the host can match
role IDs against registered source IDs without pretending missing originals exist.

## Owner publication: register large teaching contracts

A successful guide build does not modify learner state or register its sources. After reviewing the generated contract, the owner can make a large JSON guide retrievable without raising tutor extraction limits:

```sh
python scripts/register_learning_contract.py --course german --source /absolute/protocol/input/german/study_package.json --protocol-root /absolute/protocol --state-root /absolute/protocol/output/learner-workspaces/learning-hub
```

Use the configured protocol and state roots. This owner-only command preserves every JSON field in deterministic UTF-8 parts of at most 1 MiB, with JSON pointers and the original SHA256. Complete subtrees stay together; only oversized strings use ordered character-offset fragments. Parts are authored-unverified, not official source certification. All files are validated before one curriculum transaction; progress, attempts and other records remain unchanged. The 100-source capacity includes unrelated registrations. A later edition replaces only helper-managed records for the same exact original source path; older files remain as evidence and unrelated sources are preserved. Builds never run this mutation automatically.
