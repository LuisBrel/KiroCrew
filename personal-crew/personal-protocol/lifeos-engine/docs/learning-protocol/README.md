# Learning Protocol Redirect

The local LifeOS learning-session and evaluation engine was formally retired
in Phase 2. The authoritative replacement is:

`/Users/luisbrel/Desktop/agents/learning-protocol`

The local engine remains responsible for the non-session KCE surface: reviewed
knowledge units and digests, capability evidence, curriculum graphs and the
capability review scheduler. `runtime/curriculum.py` is retained because the
KCE dashboard and curriculum validation depend on it. `runtime/review.py` is
retained because digest creation, capability assessment and transfer workflows
schedule shared KCE reviews.

Old session skill IDs and `kce.learning.*` commands fail closed with a
redirect to the replacement path. Their local service, dispatcher, schemas,
skills, tests and session-only documentation have been removed.
