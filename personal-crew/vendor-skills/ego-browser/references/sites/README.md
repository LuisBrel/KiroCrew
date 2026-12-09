# Site packs: index

Browser coverage, loaded on demand: read `references/sites/common.md` once (tiers,
preview, read-back, stops, pacing), then only the pack for the site you need.
Browser first is Luis's choice (2026-10-01); for Google sites the `google-workspace`
skill's `gapi` CLI is the fallback, or the path when he asks for the API.

| Site | Pack | Fallback |
|---|---|---|
| Gmail | `references/sites/gmail.md` | `gapi gmail` |
| Drive, Docs, Sheets, Slides | `references/sites/google-drive-docs.md` | `gapi drive`, `docs`, `sheets`, `slides` |
| Calendar, Tasks, Contacts, Forms | `references/sites/google-calendar-tasks-contacts-forms.md` | `gapi cal`, `tasks`, `contacts`, `forms` |
| Google Scholar | `references/sites/google-scholar.md` | none: Scholar has no API |
| arXiv | `references/sites/arxiv.md` | arXiv API or RSS, 1 request per 3 s |
| YouTube and YouTube Studio | `references/sites/youtube.md` (`youtube.recommendation-feedback`) | Ego Lite via Laya only; no API fallback |
| SJ (Swedish rail, sj.se) | `references/sites/sj.md` | none offered: browse the site |
| GitHub | `references/sites/github.md` | `gh` CLI (in a session) |
| LinkedIn | the desk, not a sites pack: `references/linkedin/desk.md` (browser steps: `references/linkedin/browser-ops.md`) | none: the desk's own gates |
| Google Flights | `references/sites/google-flights.md` | none offered: the page is the source |
| Skyscanner | `references/sites/skyscanner.md` | none offered: read the page |
| Opodo | `references/sites/opodo.md` | none offered: read the page |
| Booking.com | `references/sites/booking.md` | none offered: no public API without a partner contract |
| Airbnb | `references/sites/airbnb.md` | none offered: read the page |
| Pepe Energy | `references/sites/pepe-energy.md` | private API responses observed in the signed-in page; no public API |
| Gemini Web (generated-file / zip downloads) | `references/sites/gemini-web.md` | `gemini-consultant/scripts/gemini_download_files.sh` |
| Any other site | `references/sites/generic-site.md` | the site's own API, RSS or a plain fetch |

Tools, all offline:

- `tools/sites/urls.py`: deep-link builders (`--list` prints them).
- `tools/sites/tiers.py` and `tools/sites/tiers.json`: the T0/T1/T2 table and the gate.
- `tools/sites/readback.py`: the read-back check after a T1 or T2 action.
- `tools/autopost.py`: the "post for me" switch, default OFF (`references/autopost.md`).
- `tools/sites/lint_pack.py --all`: checks every pack (tiers, recipes, calls in `references/api.md`, the index rows).
- `tools/sites/new_pack.py`: scaffolds a new pack, its tier entry and its index row, then lints.
