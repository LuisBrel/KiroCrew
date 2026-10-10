# CLI instructions

Keep commands thin: validation and behavior belong in `apple_agents_core`.
Read commands support `--json`; mutations support `--dry-run` when the action
can be previewed. Preserve structured errors and stable exit codes. Test with
`tests/test_cli.py` and include exact command output in the handoff.
