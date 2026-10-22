---
name: opportunity-alerts
description: >-
  Watch a public page for a ticket, event, travel or deal opportunity and send a
  clean, event-only alert only when availability or a meaningful price changes.
  Use when Luis asks to watch a release, get notified about tickets or good
  fares, track a sold-out listing, or reuse the Narvik train-watch workflow for
  another recurring check.
---

# Opportunity Alerts

Turn a request such as "tell me when these tickets appear" or "watch this train
fare" into a small, deterministic watch. Routine checks are silent. One clean
iMessage is sent only when there is news.

## Before creating a watch

Confirm the exact thing to watch, the page, the condition that counts as an
opportunity, the check interval, and when the watch should expire. Show the
proposed watch config and ask for Luis's yes before installing or enabling it.
Never infer a spend limit, invent an availability result, or describe a dry run
as delivery.

Read [`references/watch-schema.md`](references/watch-schema.md) for the complete
JSON contract and [`references/message-format.md`](references/message-format.md)
for the message rules.

## Commands

Run from the installed Personal Crew app:

```sh
python3 skills/opportunity-alerts/scripts/opportunity_alerts.py validate --watch /path/to/watch.json
python3 skills/opportunity-alerts/scripts/opportunity_alerts.py install --watch /path/to/watch.json
python3 skills/opportunity-alerts/scripts/opportunity_alerts.py list
python3 skills/opportunity-alerts/scripts/opportunity_alerts.py run --slug <slug> --dry
python3 skills/opportunity-alerts/scripts/opportunity_alerts.py run-due --dry
python3 skills/opportunity-alerts/scripts/opportunity_alerts.py disable --slug <slug>
python3 skills/opportunity-alerts/scripts/opportunity_alerts.py enable --slug <slug>
```

`install` writes only under `data/alerts/<slug>/watch.json`. `--dry` performs no
delivery and does not advance saved state. It is the normal first test.

## Delivery

The installed host runner is `crons/opportunity_watch.py`. It first tries the
gateway's iMessage owner-DM route (`ctx.notify(..., session="imessage")`). If
that route is disconnected, it tries the signed AppleScript Shortcuts bridge to
the one configured owner handle. The dashboard notification is the final
fallback. State records the actual destination. A failed delivery remains
pending and is never reported as sent.

For a one-off alert created by an agent, use the host `send_message` tool with
`session="imessage"`. Use `send_notification` only for the dashboard centre.
If the requested tool is not mounted, say that plainly and do not imitate either
route.

## Hard rules

1. Event-only: no "still unchanged" messages.
2. One alert per transition. Persist a stable key and suppress duplicates.
3. Keep the last good value when a page is blocked; never turn a failed read into
   "gone", "sold out", or a price.
4. Never convert currencies. Compare only values in the currency the page states.
5. Never solve a CAPTCHA, bypass a login, rotate proxies, or use stealth.
6. Public HTTPS pages only. Refuse local, private-network and non-HTTPS targets.
7. Do not include credentials, account identifiers, cookies or machine paths in
   a message.
8. Do not book, hold, purchase or enter payment details. The link is for Luis.
9. Expire by the stated time. An expired watch does not keep polling.
10. Routine checks should cost no model turn. Use the host script cron; use an
    agent cron only when judgement is genuinely required.

## What to report after setting one up

State the page, the exact trigger, the interval, expiry, destination, and the
dry-run result. Then distinguish configured, scheduled and live-delivered. A
successful config or dry run is not live delivery.
