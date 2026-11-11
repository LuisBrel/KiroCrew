# Drive: which tool, and why

Three surfaces touch Drive. Use the first that fits, and do not add a fourth.

1. **The browser site pack**
   (`vendor-skills/ego-browser/references/sites/google-drive-docs.md`) for
   anything Luis would do in the UI: browsing, previewing, the sharing dialog,
   drag-and-drop. Browser first is his standing choice.
2. **`gapi drive`** for scripted work: `ls`, `info`, `download --format`,
   `upload`, `update`, `cp`, `move`, `rename`, `trash`, `untrash`, `share`,
   `perms`, `revisions`, `comments`. Credentials stay in the macOS Keychain, one
   store, no second sign-in.
3. **The external `gdrive` CLI** (`~/.gemini/config/plugins/gdrive`, a Gemini
   plugin that puts `gdrive` on PATH) when it is already installed and Luis asks
   for something it covers better: recursive `tree`, `search`, `count`,
   `shared-drives`, `audit-permissions`, `watch`, `list-comments` and
   `add-comment`. Treat it as a **reference, never a copy**: do not vendor it into
   this app, do not install it on his behalf, and never copy its `auth.json` -
   that is a second credential store, and this app keeps its Google secrets in
   the Keychain only. If it is absent, `gapi` above covers the same jobs for the
   files this app needs.

Revisions and comments exist only in the Drive **v2** surface; `gapi` asks v2 for
those two and v3 for everything else. Export of Google-native files is
`drive download --format pdf|docx|xlsx|pptx|csv|tsv|txt|md|html`; there is no
second export command.
