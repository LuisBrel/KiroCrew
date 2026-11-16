# Check-ins and schedules

Four agent-mode jobs. They cost one model turn each and are the only automation
this skill asks for. `permissions.cron` stays `false` in the manifest — these are
registered on the host, on purpose, with the exact commands below, so an app update
can never create a scheduled job silently.

| Job | When | Cron |
|---|---|---|
| `life-os-launch` | 08:00 Mon–Fri | `0 8 * * MON-FRI` |
| `life-os-golden` | 17:05 Mon–Fri | `5 17 * * MON-FRI` |
| `life-os-shutdown` | 21:40 every day | `40 21 * * *` |
| `life-os-review` | 17:30 Sunday | `30 17 * * SUN` |

Register them with the agent named `life-os`, timezone `Europe/Madrid`:

```bash
kirocrew cron add life-os-launch \
  "Life OS launch. Ask exactly three things: hours slept, stress 1-10, morning weight. Log them with lifeos.py log, then run lifeos.py status and reply with the state, the clock window of the next action, and one line of why. Send it to iMessage." \
  --cron "0 8 * * MON-FRI" --timezone Europe/Madrid --agent life-os

kirocrew cron add life-os-golden \
  "Life OS golden block. Confirm Meal 3 was eaten, tell him to close work and AI tabs, name the current module and unit and the days-per-unit figure from lifeos.py status, then start the 50 minutes of worked examples." \
  --cron "5 17 * * MON-FRI" --timezone Europe/Madrid --agent life-os

kirocrew cron add life-os-shutdown \
  "Life OS shutdown. Collect the missing KPIs in one question, log them with lifeos.py log, remind him to dock the phone and that lights are 21:30. If clean is 0, run the 60-second functional analysis once and stop." \
  --cron "40 21 * * *" --timezone Europe/Madrid --agent life-os

kirocrew cron add life-os-review \
  "Life OS weekly review. Run lifeos.py review, name one cause and one change for next week, append one lifeos.py learn line, and state the ECTS pace against 17 March 2028." \
  --cron "30 17 * * SUN" --timezone Europe/Madrid --agent life-os
```

## Rules for a check-in

- **One question batch, never a drip.** Three numbers maximum, in a single message.
- **Never fire a check-in you cannot make useful.** If the day has no log and no
  answer, say so in one line instead of inventing a state.
- **iMessage, not the dashboard.** `send_message` with `session="imessage"`; the
  dashboard bell (`send_notification`) is the fallback. If neither is mounted, say
  that plainly.
- **No duplicate nudges.** One message per trigger. If he already logged the day,
  the shutdown asks for the gaps only.
- **The 17:05 job names a unit, not a subject.** "Unit 3, Harris corners, five
  worked examples" beats "study computer vision".

## Pausing them

`kirocrew cron list`, then `kirocrew cron pause <id>`. Pause all four during travel
or illness; the state machine still works on demand, and the log does not care who
wrote the row.
