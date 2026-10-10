# Routing reference

| Intent | Canonical owner |
|---|---|
| Sources to curriculum, roadmap, documents, and mastery system | `learning-protocol/`, W04/W31/W34 |
| New course or study guide from sources (any folder) | `course-factory` skill (portable route: `$study-pack` runtime) |
| German A1-B2 knowledge | `learning-protocol/knowledge/german-a1-b2/` |
| Python through production AI | `learning-protocol/knowledge/python-zero-to-ai/` |
| External AI session | `scripts/tutor_handoff.py`, W39 |
| Living status document and maps | `scripts/render_learning_dashboard.py` |
| Learner evidence and mastery | governed ledger, `progress-memory`, `mastery-assessment` |
| Deterministic/privileged tool operation | separately registered and accepted MCP runtime |

Validation entrypoint:

```bash
cd learning-protocol
python tools/build_learning_extensions.py --publish
python tools/validate_learning_extensions.py --published
```
