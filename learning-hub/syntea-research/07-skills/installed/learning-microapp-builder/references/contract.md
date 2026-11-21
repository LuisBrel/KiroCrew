# Microapp Contract

## Manifest

```json
{
  "manifestVersion": 1,
  "elementName": "learning-quiz-app",
  "bundleVersion": "commit-or-content-digest",
  "entry": "app.js",
  "supportedSizes": ["nano", "micro", "macro"],
  "statePersistence": {
    "enabled": true,
    "schemaVersion": 1
  },
  "tools": {}
}
```

Validate element names, versions, entry paths, tool names, JSON Schema, and
restoration-state compatibility before loading.

## Host-to-app messages

- `mount(context)`
- `restore(state)`
- `execute({callId, procedure, arguments})`
- `theme.change({mode, tokens})`
- `close()`

## App-to-host messages

- `ready({manifestVersion})`
- `completion({message, result})`
- `context.donate({reference, data})`
- `state.push({schemaVersion, data})`
- `state.replace({restorationPointId, schemaVersion, data})`
- `navigate({kind, target})`
- `telemetry({name, properties})`
- `rpc.response({callId, result})`

## Security

- Use `sandbox` without `allow-same-origin` where possible.
- Do not expose bearer tokens to app JavaScript.
- Parent proxies permitted API calls.
- Validate origin, app identity, thread, course, and capability scope.
- Reject context donations that reference inaccessible sources.
- Strip answer content and PII from telemetry.
- Set CSP and dependency integrity controls.
- Treat manifests and app messages as untrusted input.

## Restoration

Persist:

- app ID and bundle version;
- state schema version;
- selected item/unit/page;
- non-sensitive UI preferences;
- thread association.

Do not persist:

- access tokens;
- hidden answer keys;
- microphone data;
- arbitrary uploaded file bytes;
- server-only authorization flags.

On restore, verify that the mounted panel has a visible size. If it does not,
show the app card and an explicit reopen action rather than claiming the panel is
open.

Also verify intersection with the viewport. An element with nonzero dimensions
but positioned outside the visible viewport is not an open side panel.

## Performance

- shell: load only registry metadata;
- first app use: load manifest, entry, and required assets;
- audio/PDF workers: load with their app;
- measure decoded bytes and first-interactive time;
- enforce per-app bundle budgets.
