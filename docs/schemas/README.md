# Schemas

- [app-manifest.schema.json](app-manifest.schema.json) describes `<app>/app.json`, from [manifest-reference.md](../kirocrew-app-kit/manifest-reference.md) and the keys the apps here use. Documentation only: no repo test runs it, so check it by hand with the command below.
- [agent.schema.json](agent.schema.json) describes the agent files an app lists in `app.json` `agents` (kiro-cli agent config; how KiroCrew copies and refreshes them is in [app-kit-platform.md](../kirocrew-specs/app-kit-platform.md), section 3). Documentation only, checked by hand with the same command.
- [session-folders.schema.json](session-folders.schema.json) is the contract for `<app>/setup/session-folders.json`, enforced in code by [session_folders.py](../kirocrew-app-kit/session-folders/session_folders.py) and read by [tests/test_session_folders.py](../../tests/test_session_folders.py).

Both documentation schemas refuse an unknown top-level key, which Core would accept and preserve, so a typo is caught. When an app adopts a new key, add it to the schema.

Check, from the repo root (needs the `jsonschema` package):

```
python -c "import json,pathlib as p,jsonschema as j;L=lambda f:json.loads(p.Path(f).read_text(encoding='utf-8'));M=j.Draft202012Validator(L('docs/schemas/app-manifest.schema.json'));A=j.Draft202012Validator(L('docs/schemas/agent.schema.json'));ms=sorted(p.Path('.').glob('*/app.json'));ag=[m.parent/a for m in ms for a in L(m).get('agents',[])];bad=[(str(f),e.message) for v,fs in((M,ms),(A,ag)) for f in fs for e in v.iter_errors(L(f))];print(len(ms),'manifests',len(ag),'agents',len(bad),'errors');[print(*b) for b in bad]"
```

Last run, 2026-10-08 (after the round-2 app changes): `9 manifests 144 agents 0 errors`.
