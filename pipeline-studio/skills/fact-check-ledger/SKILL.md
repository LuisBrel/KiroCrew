---
name: fact-check-ledger
description: The claim-by-claim fact-check ledger that gates G2 Script lock for history and documentary work. Use when checking a script against its sources.
---

# Fact-check ledger

The ledger mirrors the repository's `configs/content-briefs/*.sources.json` sidecars, so
it can become one later without reshaping.

## One row per claim

| Field | Content |
|---|---|
| `claim_id` | `c01`, `c02`, in script order |
| `script_line` | the exact line or beat id |
| `claim` | the factual statement, in your words |
| `source_url` | the primary source, or `none` |
| `quote` | the sentence the claim rests on |
| `date_read` | ISO date |
| `confidence` | high, medium or low |
| `status` | verified, contested, unverified, removed |
| `contradiction` | what disagrees, and where |

## Rules

1. Every number, date, name and quote in the script is a claim.
2. An unverified or contested claim blocks the lock: the writer rewords, hedges on screen
   ("records disagree"), or cuts it. You never edit the script yourself.
3. Generated reconstructions are labelled as such (genai-ethics-nonfiction).
4. Sign-off: when no row is unverified or contested, write `ledger: clear` with the date
   in your hand-off and report `done`. The script lock itself is G2 Script lock, Luis's.
