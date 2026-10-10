# google-workspace: setup, wiring and lifecycle

Moved verbatim from `../SKILL.md` on 2026-10-02 (round 14, R13-Q-D6), when SKILL.md
became a router. The hard rules (secret safety, write-path gates, `--confirm` policy)
stay in `../SKILL.md`; read them first.

## What's wired (sweeps 2026-09-17: full verb sweep + coverage build-out + scope expansion)

| Service | State | Verified verbs (2026-09-17 sweep) |
|---|---|---|
| Gmail | OK | list+search, get (full text + attachment ids), attach (download), labels, label-create, modify (add/remove labels), send, draft, drafts, draft-send (gated), filters, vacation (read + gated set, round-tripped live) |
| Drive | OK | about, ls, info, mkdir, upload, download, cp, move, rename, share (--user and --anyone, both gated), perms, unshare (gated), trash |
| Calendar | OK | calendars, events, get, create (+ attendee invites, gated), update (gated unless --notify none), quick, delete (gated), create-calendar (verified live + cleaned up), acl (verified) |
| Tasks | OK | lists, list, add, edit (title/notes/due/status), done |
| Docs | OK | get (full text), create (+ initial text), append |
| Sheets | OK | create, tabs, add-tab, rename-tab, get (ranges), update (gated), append |
| Slides | OK | create, add-slide (--title/--layout), replace (find -> replace), thumb (PNG url), get |
| Forms | OK | create, add-question (text/paragraph/choice/checkbox), accepting on/off, get (items), get --responses |
| YouTube | OK | search, video (+ stats), channel, playlists, playlist-create, playlist-add, rate (gated), captions (verified), upload (verified live: private 2s test clip, then removed) |
| raw | OK | any discovery method; non-GET gated (see below) |
| Contacts | OK | list, search, add, update; `other` verified live (5 other contacts) |
| YouTube Analytics | OK | `analytics` (--metrics / --dimensions / --sort / --max-results / --filters, `--days`) |
| Postmaster | v2 wired | `postmaster domains` -- Google RETIRED v1/v1beta1 (HTTP 429); the verb now targets **v2** and needs `postmaster.traffic.readonly` at the NEXT consent (see below) |

The 2026-09-17 sweep recorded the listed APIs enabled in project `<your-project-number>`. The 18-scope
consent ran 2026-09-17; six new capabilities were verified live the same hour.

## Layout & lifecycle

| Thing | Where |
|---|---|
| CLI shim | `$HOME/.local/bin/gapi` -> the `gapi.py` beside the `google-connect.sh` that installed it: this skill's `scripts/gapi.py` once the app's copy has been run (an older install points at `$HOME/.local/share/kiro-google-auth/gapi.py`; `head -3 ~/.local/bin/gapi` shows which) |
| venv (python 3.13, google-api-python-client) | `$HOME/.local/share/kiro-google-auth/.venv` |
| Re-authorize (browser consent) | `bash scripts/google-auth-setup.sh` (this skill's folder; it writes only to the macOS Keychain backend) |
| Reinstall libs + launcher + live verify | `bash scripts/google-connect.sh`, run from this skill's folder in the installed app |
| Keychain item | service `io.kirocrew.google`: `oauth-client` (client config) + `oauth-authorized` (credentials + refresh token) |

If `gapi` is not on PATH (cron, minimal shell, other sandbox), call it absolutely:

```bash
"$HOME/.local/share/kiro-google-auth/.venv/bin/python" scripts/gapi.py status   # from this skill's folder
```

**Historical token configuration (2026-09-17)**: the OAuth app was in "Testing"
mode. The observed configuration expired the
refresh token every ~7 days. When `gapi status` reports a refresh failure,
re-run `google-auth-setup.sh` (no file picker: the client config comes from the
Keychain) and complete the browser consent. To stop the weekly re-consent,
publish the app (OAuth consent screen -> Publish) in project `<your-project-number>`.

**Scope state (2026-09-17)**: the token holds **18 scopes**; the six added in
the evening expansion (gmail.settings.basic, contacts.other.readonly,
youtube.upload, youtube.force-ssl, full `calendar`, postmaster.readonly) were
verified live. Exception: Google **retired Postmaster v1/v1beta1** mid-race, so
the Postmaster verb targets v2 and its scope (`postmaster.traffic.readonly`,
which replaces the dead v1 scope in both files) takes effect at the NEXT
consent -- the weekly token expiry will trigger it anyway, or run the script
sooner. `gapi` refreshes with the TOKEN's granted scopes, so the desired-set
change never breaks existing calls.
