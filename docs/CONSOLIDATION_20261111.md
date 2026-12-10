# Personal Crew consolidation — findings and evidence (2026-11-11)

One page for the whole pass: what was broken, what changed, how each claim was
verified, and what is still open. Deeper detail lives in
[MAIL_WRITE_PATH.md](MAIL_WRITE_PATH.md) and
[TRAVEL_GAPS_20261111.md](TRAVEL_GAPS_20261111.md).

Shipped as Personal Crew **0.17.12**, deployed with
`kirocrew app update personal-crew --source <checkout>`.

One command answers "does it work here": `python3
skills/personal-crew/scripts/doctor.py` reads Python, iCloud IMAP and CalDAV, the
Google surfaces, the Ego Lite preflight, the briefing runtime and the finance
ledger mode, prints `ok` / `degraded` / `missing` / `unknown` with the next step,
and exits 1 when anything is missing. The conductor runs it before explaining a
failure.

## 1. Why the mail writes "always failed"

| Symptom | Real cause | Fix | Verified by |
|---|---|---|---|
| Every Gmail call failed after the cached token expired | The Keychain blob stores `access_token` (not `token`) and one space-delimited `scopes` string; google-auth iterated it per character → `invalid_scope` | `gapi._normalize_credential_blob` accepts both shapes | reproduced the error, then `gapi status` green |
| Deleting a Gmail message meant hand-writing `gapi raw …` | No curated trash/archive/label verbs | `gmail trash/untrash/archive/batch`; `delete` refused | live trash → untrash; archive; label apply/remove |
| iCloud subject search returned "0 messages" for a subject that exists | The server answers `SUBJECT`/`HEADER Subject` with nothing | `mail_search.py` uses TEXT candidates and confirms the subject locally (2.3 s, was 95 s) | live search found the message |
| Trash → restore failed with `message_not_found` | A MOVE assigns a new UID in the destination | `new_uid` in every single-message move; `restore` + read-only `trash-name` | live cycle 26391 → 26659 → 26392 |
| One failing message aborted a bulk action | Single-UID calls only | `--uids` (≤25) with per-message results, exit 1 on partial | unit tests + live |
| No single entry point | Two CLIs, two vocabularies, no fallback contract | `skills/personal-crew/scripts/mailctl.py` | 25 unit tests + live runs |

## 2. Calendar and Drive

| Bug | Fix | Verified by |
|---|---|---|
| Apple `cancel`/`restore`/`update` failed with `caldav_component_not_found` | iCloud sometimes returns `calendar-data` in `<![CDATA[…]]>`; the wrapper survived parsing so the first line was `<![CDATA[BEGIN:VCALENDAR`. Now unwrapped, without entity-decoding CDATA content | live create → cancel → restore → cancel |
| Drive trash had no way back | `gapi drive untrash` (`trashed: false`) | live mkdir → trash → untrash → trash |
| Two renderers used PEP 701 syntax (backslash / nested quote inside an f-string) so they failed to compile on Python 3.11 — the documented minimum | literals hoisted out of the expressions | `python3.11 -m compileall` over the whole tree, enforced by a test |

## 3. The browser fallback: what is real and what is not

Real, live: `run_ego.py` drives Ego Lite; a search page loads; a conversation row
is found by snapshot ref and opened.

Not real, measured twice:

- `page.click("<ref: Archive button>")` → `Invalid selector`. The packs' angle
  notation is agent shorthand, not a selector.
- The toolbar buttons carry `title="Archive"` / `title="Delete"`, so
  `[title="Archive"]` resolves to one visible 20×20 node — and the click reports
  success while the message keeps `INBOX`. Same with a snapshot-ref click
  (`@68`) and with `[title="Mark as unread"]`.

So `mailctl.py browser` emits a **recipe that stops before acting**, and
`--execute` refuses with `browser_action_unverified`. The complement is
`mailctl.py verify <id> --expect inbox|trash|archived`, so no agent can report a
browser action as done on the strength of a click.

## 4. One definition per rule

- The trip renderer imports the ten research lanes from
  `tripdesk/full_comparison.py`; its own copy had already drifted.
- The freshness gate lists all five windows the engine enforces (24 h / 72 h /
  7 d / 14 d / 30 d background).
- Plans wording matches the gate: three by default, 3–4 accepted, legacy 2–4 named.
- `trip.py advance` has eight tokens; the skill now maps each run step to one.
- Parity tests fail when a second copy of any of these reappears.

## 5. Travel scanner honesty

| Was | Now |
|---|---|
| A "1 adult" fare could be reported as the party total | `stage: traveller_basis` fails the row |
| A blank or consent page counted as success | `stage: no_results` with `failed_sites` |
| One slow site discarded the whole run | per-site try/catch → `stage: site_error`, surviving rows kept |
| `--currency`, `--region`, `--property-type`, `--children` never reached the builders | threaded; verified in the generated URLs |
| Dry runs never preflighted Ego Lite | they preflight and report `preflight` + `warning` |

## 6. Residual decisions (each needs the owner, not code)

1. **Automatic browser execution** — blocked by the click reality above, not by
   missing code. Unblocking needs per-layout selectors verified against a live
   page, or a different transport for the action. The delivered shape is: detect,
   hand off to the exact site pack, emit an executable recipe that stops before
   acting, and `verify` the real state afterwards.
2. **Unmanaged `ego-browser` copies** at `~/.agents/skills`, `~/.claude/skills`,
   `~/.kiro/skills` (vendor 2.2.0 vs the app's 2.1.0). The preflight refuses while
   they exist, so `travel_scan.py` will not run a live sweep; moving them aside
   needs the owner's yes, then `tools/refresh_ego_browser.py`.
3. **Opodo has no currency parameter**, so `--currency USD` still reads EUR there.
4. **One overall scan timeout** remains; sites are isolated, but there is no
   incremental output while a sweep runs.
5. **Traveller basis is proven only on Google Flights**; other sites carry no
   parseable statement, so their rows are "unknown", not "correct".
6. **Pinned model loadability** (`local-models/nemotron-3.5-bolt-74b-a9b`) is
   advertised in `~/.kiro/crew/config.json`; whether it loads for a spawn is not
   recorded in `render.json`.

## 7. How to check any of this

```sh
cd personal-crew  # from the kirocrew_apps checkout root
python3 skills/personal-crew/scripts/doctor.py  # every capability, with the exact next step
python3 -m pytest tests -q                     # 1,143 pass; panel/browser need aiohttp+Playwright
python3 skills/personal-crew/scripts/mailctl.py capabilities
python3 skills/personal-crew/scripts/mailctl.py verify <id> --expect inbox
gapi status                                    # every Google surface green
```

The panel and browser suites fail on this host only because `aiohttp` and
Playwright are absent from the interpreter used; every non-panel test passes.

Note on the host: KiroCrew's gateway is not installed as a service
(`dev.kirocrew.gateway.plist.off`), so it runs only while the desktop app or a
terminal `kirocrew gateway` keeps it alive. The app is deployed at 0.17.12; it
loads whenever the gateway starts.
