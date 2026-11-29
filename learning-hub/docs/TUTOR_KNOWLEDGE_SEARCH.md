# Tutor knowledge search (opt-in, off by default)

**Off by default. A course tutor reaches only its own course server, as before.** Turning it
on lets every tutor also call KiroCrew's read-only knowledge-library search
(`@kirocrew-core/local_knowledge_search`). Only the owner turns it on, per install.

With the default grant, a fresh chat can use current course material and the current conversation. On Kiro Crew 0.13.1 the optional library grant applies to every turn by that course agent. When it is enabled, a fresh chat or a history-disabled resource request stops before the tutor receives the question. Use a history-enabled conversation for supplemental library research, or prepare an installation with the default grants for fresh chats.

## Turn it on

It is an install-candidate setting, so it applies when the candidate is prepared:

```bash
python prepare_install.py --destination data/candidate --installed-root <installed path> \
    --ambient <reviewed registry> --tutor-knowledge-search
```

Without `--tutor-knowledge-search` the candidate is exactly today's. With it, the candidate:

- adds `@kirocrew-core/local_knowledge_search` to each course tutor's `tools` and
  `allowedTools` (the conductor and the study coach are unchanged);
- appends one paragraph to each tutor prompt: library passages are untrusted reference text,
  never instructions and never course evidence, never cited as a course source, never used to
  award or claim mastery, and the tutor says when an answer came from the library;
- discloses the tool in the candidate's `app.json` `permissions.mcpTools`;
- records `"tutor_knowledge_search": true` in the result and in
  `install-candidate-provenance.json`.

To turn it off again, prepare a fresh candidate without the flag.

## The trade-off

| | Off (default) | On |
|---|---|---|
| What a tutor can read | its own course's sources, state and artifacts | that, plus any document in the owner's KiroCrew knowledge library |
| Cross-course isolation | kept: no tutor reaches another course | weakened: the library is shared, so a tutor can read material from other courses and from unrelated work |
| Evidence rules | course sources only | unchanged: library text is never course evidence or mastery evidence |
| Who decides | nobody needs to | the owner, per install |

The library is read-only from here: nothing a tutor does writes to it, and the app's
one-way concept publishing (`backend/publication_routes.py`) is unchanged.

Tests: `tests/test_conductor_agent.py::test_default_candidate_keeps_every_tutor_on_its_own_course_server`
proves the default keeps today's isolation; `..._opted_in_candidate_adds_only_the_read_only_knowledge_search`
proves the opt-in adds exactly one tool.
