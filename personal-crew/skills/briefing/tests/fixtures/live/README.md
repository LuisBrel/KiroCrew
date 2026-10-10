# Live captures for the registry collectors

One file per collector source in `config/source-registry.yaml`, named
`<id>.<ext>` (`json`, `xml` or `html`), with `<id>.meta.json` beside it.

They are written ONLY by `scripts/capture_live_fixture.py capture <id> --approved "<Luis's words>"`,
run on the Mac with Luis present (runbook step R13-F.4). A source with a
`collector` may become `status: enabled` only after its capture is here and
`tests/test_live_fixtures.py` passes; `tests/test_source_registry.py` enforces it.

Empty on 2026-10-01: no collector source has been captured, so none is enabled.
