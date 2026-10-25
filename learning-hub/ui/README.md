# Learning Hub UI

**Zero-build ES modules. There is nothing to install or build: the files in this folder
are what KiroCrew loads. `app.json` `ui.entry` is `index.mjs`.** Full description, routes,
stored keys, known issues and NOT CHECKED items: [`../docs/GUI.md`](../docs/GUI.md).

## Layout

- `index.mjs`: the KiroCrew adapter. It is the only module with bare imports (`react` and
  `@kirocrew/app-sdk`, both from the host import map). It injects `app/lh.css` and mounts
  the app with `useAppApi()` as the transport, following `useTheme()`.
- `app/main.mjs`: `mountLearningHub(el, {api, host, timeoutMs})`, framework-free DOM.
- `app/{shell,router,store,api,theme,dom,icons}.mjs`, `app/lh.css`: frame, hash routes
  (`#/<course>/<unit>/<section>/<view>`), state, the one path module, `--lh-*` tokens.
- `app/views/*.mjs`: home, study, tutor, notes, sources, practice, progress, library,
  owner; `app/content-studio.mjs` is the Content studio view. The registry is
  `app/views/index.mjs`.
- `app/{render-client,chat,quiz,flashcards,timer}.mjs`, `app/artifacts/*.mjs`: the server
  renderer client, tutor chat model, practice popups, focus timer and the five learning
  widgets (fraction, worked steps, concept map, retrieval, visual story).
- `icon.svg`, `icon-dark.svg`: the app icon.

## Rules for changes

- No bundler, no `package.json`, no TypeScript: keep every file valid as served.
  `node --check` must pass on each `.mjs`.
- `ui/app/**` imports only relative paths. React and the SDK reach the app only through
  `index.mjs`.
- Do not render untrusted text as HTML. Tutor replies, notes and sources go through
  `POST /render` (the backend's escape-first renderer), and the client sanitizes the
  result again; everything else is built with DOM calls.
- Every route is built in `app/api.mjs`; ids are validated there before any request.
- Do not name anything under `app/` `data`, `output` or `preview`: the install
  candidate drops those names.
- UTF-8, LF, no BOM.

## Tests (from `learning-hub/`)

```bash
python -m pytest tests/ui -q -p no:cacheprovider
```

This runs the pure-module checks under `node` and the browser checks in Chromium through
Python Playwright: the A2/B4/C2 suites over `file://` with the in-page fixture API in
`tests/ui/harness/`, and the D1 end-to-end journey against a real `backend/server.py` on a
temp root. Set `LH_UI_SHOTS=<dir>` to keep screenshots. Without node or Chromium the
affected tests skip with a reason.

`tests/ui/test_mobile_responsive.py` is the device-width contract. It opens every view,
the course drawer, a native dialog, a Tutor popover and a quiz from 320 px through an
iPad landscape pane, asserting contained scrolling, touch-sized controls and focus return.
