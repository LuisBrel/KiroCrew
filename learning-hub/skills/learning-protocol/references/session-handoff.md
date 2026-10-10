# External tutor handoff

Generate the tutor prompt from current files, require the strict close-session
JSON, store it first as a proposal, review it, confirm accurate evidence, and
regenerate the dashboard. Never paste a free-form chat summary directly into
progress state.

```bash
python scripts/tutor_handoff.py --workspace <ws> start-prompt --program <id> --output <prompt.md>
python scripts/tutor_handoff.py --workspace <ws> import-report --report <report.json>
python scripts/tutor_handoff.py --workspace <ws> import-report --report <report.json> --confirm
python scripts/render_learning_dashboard.py --workspace <ws> --output-dir output/status
```
