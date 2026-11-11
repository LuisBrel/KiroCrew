# Travel path: open gaps (audit 2026-11-11)

Summary of the whole pass: [CONSOLIDATION_20261111.md](CONSOLIDATION_20261111.md).

Read-only audit of `personal-crew`'s travel path, done while fixing mail. Line
numbers are from 2026-11-11 and will drift. "Fixed" means it changed in v0.17.0
and is covered by a test; "open" means it still stands.

## Fixed in 0.17.0-0.17.1

| Gap | Evidence | Change |
|---|---|---|
| A page showing "taxes + fees for 1 adult" was reported as the party total | `travel_scan.py` clicked "Add adult"/"Done" and discarded the result; the pack requires a read-back | `finalise_rows()` fails the row with `stage: traveller_basis` when the stated adult count differs from `--adults` |
| Zero rows on a site counted as success | `ok = all(not row.get("blocked"))`, so a blank or consent page passed with exit 0 | `finalise_rows()` returns `stage: no_results` and names the sites |
| `trip.py advance` could not record the steps the router names | `tripdesk/limits.py` has 8 tokens; SKILL.md listed 9 steps with no mapping | SKILL.md now maps every step to a token; a parity test asserts each token appears |
| The full-route comparison gate could not be turned on from the CLI | `full_comparison.is_full()` reads `request.comparison_mode`; only a test wrote it | `trip.py init --comparison-mode full_routes` seeds it (documented in SKILL.md) |
| Region, property type, children and currency were never passed to the builders | `travel_scan.py` passed only destination/dates/adults/rooms/currency | `--region`, `--property-type`, `--children` added and threaded; `--currency` now reaches Google Flights and Booking |
| One union blocked-regex contained a bare `robot` | A robots.txt mention read as blocked on every site | Per-site `BLOCKED` map |
| Dry runs never preflighted Ego Lite | `scan()` returned before the preflight | Dry runs preflight and report `preflight`/`warning` |
| One slow site discarded the whole run | every site ran in one unguarded async chain; a throw aborted the pass | per-site try/catch + `stage: site_error`; the surviving rows are returned |

## Open

0. **The Ego Lite preflight fails (2026-11-11), but the app's runner still works.**
   `run_ego.py` was driven live through the app's own tree, so the recipe path is
   usable; the preflight is about *skill routing* (an agent loading another copy
   bypasses the app's router), not about the runner being broken.
   Three unmanaged ego-browser copies exist at `~/.agents/skills`, `~/.claude/skills`
   and `~/.kiro/skills` (vendor 2.2.0, while the app ships 2.1.0), and the router
   refuses while they can be loaded. Moving them aside needs the owner's yes; the
   app's own copy can then be refreshed with
   `python3 tools/refresh_ego_browser.py --from <path>`. Until then every live
   scan and every browser handoff from `mailctl.py` stops at the preflight - by
   design, and now honestly reported instead of promised.

1. **Traveller basis on other sites is unproven.** Only Google Flights states the
   adult count in a parseable way. Skyscanner/Booking/Airbnb rows carry no basis,
   so `finalise_rows` treats them as unknown, not correct.
2. **Opodo has no currency parameter at all**, so `--currency USD` still reads
   EUR there (Google Flights, Skyscanner and Booking now honour it).
3. **A run still has one overall timeout**, so a very slow sweep can be cut off;
   each site is now isolated, but there is no incremental output while it runs.
4. **`browser-unavailable` now has a named owner**: the skill says the Conductor
   renders with the flag and the travel worker only reports it (0.17.6).
5. **Pinned model loadability is unverified.** `local-models/nemotron-3.5-bolt-74b-a9b`
   is advertised in `~/.kiro/crew/config.json`; whether it loads for a spawn is not
   recorded in `render.json`.
6. **`datetime.UTC` needs Python 3.11+**, while the documented fallback is
   `python3` (3.9 on macOS). Every tripdesk module fails to import there.
7. **Duplicated rule text** that can diverge: the ten research lanes appear in
   both `full_comparison.py` and `render_trip_artifact.py`; freshness bounds are
   stated with different counts in `provenance.md` and SKILL.md; "three complete
   plans" is "2–4" in the legacy schema note.

## Test coverage that hides these

`tests/test_travel_scan.py` asserts site order, three literal UI strings, marker
parsing and session filing - never the traveller read-back, a zero-row page,
currency or region. `tests/test_trip_agnostic_destination.py` rewrites workspace
JSON and never exercises the scanner. Both are worth extending before trusting a
live run.
