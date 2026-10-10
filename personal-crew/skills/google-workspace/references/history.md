# google-workspace: history

Moved verbatim from `../SKILL.md` on 2026-10-02 (round 14, R13-Q-D6), when SKILL.md
became a router. The hard rules (secret safety, write-path gates, `--confirm` policy)
stay in `../SKILL.md`; read them first.

## History

- 2026-09-17: built (CLI + installer + saved auth script) on top of the
  Keychain entries Luis created; verified live across Gmail/Drive/Calendar/
  Tasks/Docs/Sheets/Slides/Forms/YouTube; fixed Drive v1 -> v3 discovery bug.
- 2026-09-17 (full sweep, second pass): exercised EVERY enabled verb live;
  hardened `raw` with a non-GET `--confirm` gate; nothing left behind.
- 2026-09-17 (versioning): SKILL.md + `scripts/` copies merged into
  `nibelung-vault/agents` main at `skills/google-workspace/`.
- 2026-09-17 (third/fourth/fifth passes): People + YouTube Analytics enabled,
  then a 345-method discovery audit shipped ~30 create/edit verbs, API-COVERAGE.md
  and the full live-test sweep with cleanup.
- 2026-09-17 (sixth pass, scope expansion): 18-scope consent scripted (no file
  picker -- client config from the Keychain) + 7 new verbs.
- 2026-09-17 (seventh pass, post-consent verification): consent approved; the
  six capabilities verified live -- `contacts other` (5 entries), `cal acl`,
  `cal create-calendar` (test calendar created then removed), `gmail vacation`
  (set -> verified -> unset), `yt captions`, `yt upload` (private 2-second clip
  uploaded, then deleted). Found Google had RETIRED Postmaster v1/v1beta1
  mid-race (429): the verb now targets **v2** and both scope lists carry
  `postmaster.traffic.readonly` for the next consent. All test artifacts
  removed; account state back to baseline (3 calendars, 20 playlists).
- 2026-09-30: moved into the Personal Crew app (`kirocrew_apps/personal-crew`);
  `drive share --anyone` now previews unless `--confirm`.
- 2026-10-01 (round 13): `gapi`, `google-auth-setup.sh` and `google-connect.sh`
  use the macOS Keychain backend itself, never keyring's configured default (which
  can be a plaintext file backend), and stop on any other OS; `google-connect.sh`
  points the launcher at the `gapi.py` beside it; `gmail vacation` and `yt upload`
  previews no longer build a client; `tasks add` takes the title positionally.
- 2026-10-02 (round 14): `drive share --user`, `cal create --attendees` and a
  notifying `cal update` preview unless `--confirm` (R13-Q-D1); SKILL.md became a
  router, with the detail moved verbatim into `references/` (R13-Q-D6).
