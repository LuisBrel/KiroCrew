# Opportunity alert message format

Messages are plain text because iMessage renders them consistently and the same
body can fall back to the dashboard without a second formatter.

## Shape

```text
✨ EVENT OPEN — Barcelona Jazz tickets
Barcelona · 12 Jun 2027 · 2 adults

• General admission — €95
  Now listed. Your target was €120.
  ↗ Open tickets: https://example.com/tickets

Checked 22 Oct · 17:42
No booking was made.
```

Watch state lives under `data/alerts/_state/`, not under the installed skill
tree, because an app update replaces `skills/` but preserves `data/`.

Keep the order:

1. One outcome line with a category emoji.
2. One context line: place, date, party.
3. One short block per changed option.
4. Direct HTTPS action link.
5. Check time.
6. "No booking was made." on opportunity messages.

## Outcomes

| Event | Heading |
|---|---|
| Ticket appeared | `🎟️ TICKETS FOUND — …` |
| Event appeared | `✨ EVENT OPEN — …` |
| Travel option appeared or target fare reached | `🧭 NEW OPTION — …` |
| Deal appeared or dropped | `💸 GOOD DEAL — …` |
| Option disappeared | `⚠️ GONE — …` |
| Check failed | `🔴 WATCH NEEDS ATTENTION — …` |
| Recovered | `✅ WATCH RECOVERED — …` |
| Scheduled checkpoint | `⏰ CHECK NOW — …` |
| Mixed update | `⚠️ WATCH UPDATE — …` |

## Copy rules

- Lead with what changed, not with process.
- Use one decimal separator style: `€1,485` or `SEK 4,422`; do not mix.
- Show old and new values for a move: `€120 → €95 (−€25, −20.8%)`.
- Say "now listed", "no longer listed", or "could not be read"; do not turn an
  unknown into a negative fact.
- Use a plain `•` for one option and `1.` only when sequence matters.
- Coalesce multiple transitions for the same option into one block; a price move
  that also crosses the target gets one link and the target line beneath it.
- Keep links on their own labelled line.
- No Markdown bold, tables, code fences, machine paths or stack traces.
- Cap a message at six option blocks, 24 lines and 3,500 characters. Keep the
  check time and "No booking was made." footer inside that budget. Put the
  summary first if an update is long.

## Examples

Price target:

```text
🧭 NEW OPTION — Stockholm → Narvik
4 Jan 2027 · 2 adults

• SJ overnight — SEK 3,890
  At or below your SEK 4,200 target.
  ↗ Open SJ: https://www.sj.se/example

Checked 22 Oct · 17:42
No booking was made.
```

Failure:

```text
🔴 WATCH NEEDS ATTENTION — Barcelona Jazz tickets

• General admission could not be read: page challenge.
  Last good result was kept; this is not "sold out".

Next retry: about 30 min
```
