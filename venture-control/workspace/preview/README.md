# Venture interactive HTML preview

Open `index.html` locally in a browser. It is a self-contained, offline mockup,
not the installed KiroCrew application and not an AWS management interface.
No fonts, scripts, images or services are loaded from external hosts.

The embedded data is generated from the owning workspace's `layout.v1.json`
and `coverage.v1.json`; their hashes are retained in the preview. Since Venture
0.18.0 the layout has two nodes, the Venture root and its Conductor folder; the
work folders are made by the conductor, so the mock tree is short. The page includes folder search/expansion, five tabs, coverage filters,
three working modes and an illustrative change-routing dialog. Every actual
control starts NOT RUN; the dialog cannot authorize or dispatch work.

## Rebuild and verify

From the repository root, using the existing development environment:

```bash
python venture-control/workspace/preview/build.py
python venture-control/workspace/preview/build.py --check
python venture-control/workspace/preview/test_browser.py
```

The browser script requires Playwright and Chromium. It uses
`CHROMIUM_EXECUTABLE` when explicitly set, then an installed `chromium`, then
Playwright's bundled browser. It does not install dependencies or download a
browser automatically. Screenshots and JSON evidence go only into ignored
`test-output/`.

Verification on 2026-09-18: 144 Chromium assertions passed at widths from 320
through 2560 pixels. Checks cover DOM overflow and tab visibility, folder
ancestry, preserved focus, keyboard interaction, dialog closure/focus return,
mode selection, owner labels, filters and explicit not-run evidence. The run
recorded no JavaScript errors or network requests. Chromium: 144.0.7559.96.
The tests use `page.set_content`, not an installed gateway; they are not a full
WCAG, screen-reader, multi-browser or OS-sandbox acceptance audit.

The preview deliberately does not mutate the real folder store. For live,
owner-authorized grouping use the existing native workspace setup described in
`../README.md`, after verifying the installed source and app registration.
The separate old Core/Learning draft PRs and repair bundle are not silently
merged or represented here as live capabilities.
