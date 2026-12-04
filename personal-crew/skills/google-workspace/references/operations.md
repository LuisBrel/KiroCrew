# google-workspace: quirks, working notes, troubleshooting

Moved verbatim from `../SKILL.md` on 2026-10-02 (round 14, R13-Q-D6), when SKILL.md
became a router. The hard rules (secret safety, write-path gates, `--confirm` policy)
stay in `../SKILL.md`; read them first.

### Known quirks & scope limits (learned live, 2026-09-17)

- `--sort=-views` needs the equals form; `--sort -views` is parsed as a flag.
- Google retired **Postmaster Tools v1/v1beta1** (HTTP 429); v2 is current and
  needs `postmaster.traffic.readonly`. The verb targets v2 already; the scope
  arrives at the next consent (weekly expiry will trigger it, or run the script).
- A freshly created contact can lag in `contacts search` (People search
  indexing); `contacts list` sees it immediately.
- Forms `setPublishSettings` requires BOTH `isPublished` and
  `isAcceptingResponses` in the update mask -- `forms accepting` handles that.
- Drive `--user` sharing emails the recipient unless `--quiet`; `--anyone` never
  emails but makes the file public, so it previews unless `--confirm`. `unshare`
  revokes a single permission id from `drive perms`. Since round 14 `--user`
  previews unless `--confirm` too, `--quiet` or not.
- Expanding the `SCOPES` constant once broke token refresh (`invalid_scope`);
  the CLI now refreshes with the TOKEN's granted scopes, so growing the desired
  set is safe.
- The full API coverage matrix (345 methods across 11 APIs: curated vs
  raw-only vs deliberately excluded) lives in `API-COVERAGE.md` in the skill
  folder (`../API-COVERAGE.md` from this file).

## Working notes for agents

- Pipe through `python3 -c 'import json,sys; ...'` when you need to extract
  fields; never scrape with regex on truncated output.
- Bound large reads: `--max`, specific ranges, `head -c 2000`.
- Downloads default to the CURRENT WORKING DIRECTORY -- always pass `--out`
  into `$KIROCREW_SCRATCH` or a path the user named.
- Historical scope set (consented 2026-09-17): `gmail.modify`,
  `gmail.settings.basic`, `drive`, `drive.activity.readonly`, `documents`,
  `spreadsheets`, `presentations`, `calendar` (full), `tasks`, `contacts`,
  `contacts.other.readonly`, `forms.body`, `forms.responses.readonly`,
  `postmaster.readonly` (v1, now dead; **`postmaster.traffic.readonly`** is the
  v2 replacement and lands at the next consent). If a task needs a scope that
  is NOT currently granted, report it and obtain explicit owner approval before
  changing the desired scopes or initiating consent.
- YouTube is excluded from all `gapi` routes and current OAuth scopes. Use Ego
  Lite through Laya; if that path is unavailable, stop rather than using an API,
  feed, direct HTTP fetch or downloader.
- Google Docs/Slides have no delete API -- retire them with `drive trash`.
- Apple/iCloud mail and Notes stay on the separate Apple path (the `apple`
  skill's scripts). This skill is exclusively Google.
- Unattended use (crons, workers): the 2026-09-17 setup recorded a Keychain ACL
  for that venv Python. This does not prove authorization for a current binary
  or scheduled job. A new consent or ACL change requires explicit owner action;
  do not broaden access to make a scheduled task pass.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `token refresh failed` | refresh token expired (Testing-mode app: 7 days) | re-run `google-auth-setup.sh`, complete consent |
| `Keychain read failed` / null creds | item missing or ACL reset | re-run `google-auth-setup.sh` |
| `HTTP 403: ... has not been used in project` | API not enabled in Cloud project | enable it via the console link printed in the error (all 11 APIs were enabled and verified 2026-09-17) |
| `HTTP 403: Request had insufficient authentication scopes` | the feature needs a scope the token lacks | for Postmaster v2 (`postmaster.traffic.readonly`) it lands at the next consent; otherwise re-run `google-auth-setup.sh` |
| `HTTP 429: This version of the Postmaster Tools API is no longer supported` | Google retired Postmaster v1/v1beta1 | the verb already targets v2 -- consent `postmaster.traffic.readonly` |
| `raw` prints `"mode": "preview"` instead of acting | method is non-GET | add `--confirm` after showing the user what will run |
| `UnknownApiNameOrVersion` | wrong API version for a service | versions are centralized in `_DEFAULT_VERSIONS` in `gapi.py`; add the service there (static discovery falls back to live discovery automatically) |
| macOS dialog "python3 wants to use..." | Keychain access not established for this binary | verify binary identity and obtain owner authorization; do not grant persistent access automatically |
| `missing dependency` | venv was rebuilt without the libs | `bash google-connect.sh` |
