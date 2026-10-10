# Brief Feature

## Purpose

Build the brief from quarantined current or fixture inputs and planner
recommendations. `scripts/run_brief.py` writes the JSON and composes the
morning, afternoon or night markdown from it (`scripts/compose_brief.py`).

## Data Flow

1. Fixture mode remains offline/deterministic. `RUN_LIVE=1` fetches current
   configured RSS, Hacker News, arXiv, and Open-Meteo data.
2. Each news item is converted into a quarantine card before ranking. Flagged cards are excluded from the brief.
3. The ranker deduplicates and scores clean cards against `interests.yaml`; `RUN_LIVE=1` uses the local EMBED slot.
4. The planner writes day recommendations from safe weather/news summaries; `RUN_LIVE=1` uses the local ORCH slot.
5. Forum threads (Reddit, Hacker News discussion pages, Lobsters threads) and
   feeds marked `lead: true` are quarantined but never ranked or cited: they
   are returned under `leads` (`leads.py`, `references/sources.md` §3.9).
6. `scripts/run_brief.py` curates "why it matters" with the local model when it
   is reachable, else picks the consequence sentence from the source's own
   summary, then writes `data/briefs/<date>-<slot>.md` per
   `references/formatting.md`. Nothing is delivered or sent.

The old `composer.py`, `papers.py` and `weather_tool.py` were deleted on
2026-10-01 (R12-B-D5): none had a caller.

## Config Keys

- `SEND_MODE`: defaults to `dry`; live sends require explicit human setup and approvals.
- `BRIEF_DELIVERY_TARGET`: iMessage handle for the live delivery path once H-008 is complete.
- `ORCH_BASE_URL`, `ORCH_MODEL`: live planner slot when `RUN_LIVE=1`.
- `EMBED_BASE_URL`, `EMBED_MODEL`: live embedding slot when `RUN_LIVE=1`.
- `QUAR_BASE_URL`, `QUAR_MODEL`: reserved for future live quarantine paths.
- `DB_PATH`: SQLite path for persisted brief records when callers use the database-backed path.

## Failure Modes

- Fetch or parse failures are reported by exception type only so raw untrusted content is not leaked.
- Flagged quarantine cards are omitted from ranked news.
- Planner failures are reported by exception type only and do not block the rest of the brief.
- `SEND_MODE=dry` renders/skips delivery and never sends a real message.
- Live input failures are sanitized by source and exception type; other brief
  sections continue when one provider fails.
