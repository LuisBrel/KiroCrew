# Opportunity watch schema

One watch is one JSON object. The app stores it at
`data/alerts/<slug>/watch.json`; state stays separately under
`data/alerts/_state/<slug>/` and survives app updates.

## Minimal example: event tickets

```json
{
  "schema": 1,
  "slug": "barcelona-jazz-2027",
  "kind": "event",
  "title": "Barcelona Jazz tickets",
  "subtitle": "Barcelona · 12 Jun 2027 · 2 adults",
  "enabled": true,
  "expires_at": "2027-06-12T22:00:00+02:00",
  "schedule": {"every_minutes": 30},
  "delivery": {"mode": "owner-imessage", "cooldown_minutes": 360},
  "failure_notice_after": 2,
  "notify_recovery": true,
  "options": [
    {
      "id": "general",
      "label": "General admission",
      "url": "https://example.com/tickets",
      "lane": "browser",
      "wait_ms": 6000,
      "require_text": "Official tickets",
      "fields": ["presence", "price"],
      "match": "General admission",
      "price_currency": "EUR",
      "trigger": {
        "presence": "appear",
        "max_price": {"amount": 120, "currency": "EUR"},
        "price_direction": "down",
        "price_delta_percent": 8
      },
      "action_label": "Open tickets"
    }
  ],
  "checkpoints": [
    {
      "id": "final-check",
      "label": "Final ticket check",
      "at": "2027-06-11T18:00:00+02:00",
      "url": "https://example.com/tickets"
    }
  ]
}
```

## Top-level fields

| Field | Required | Rule |
|---|---|---|
| `schema` | yes | `1` |
| `slug` | yes | lowercase kebab-case, 2–64 characters |
| `kind` | yes | `travel`, `ticket`, `event`, `deal` or `custom` |
| `title` | yes | short headline, at most 120 characters |
| `subtitle` | no | date, place and party in one compact line |
| `enabled` | no | default `true` |
| `expires_at` | yes | ISO timestamp; no checks after this |
| `schedule.every_minutes` | no | default `30`, range 5–1440 |
| `delivery.mode` | no | only `owner-imessage` in this version |
| `delivery.cooldown_minutes` | no | default `360`, range 0–10080 |
| `failure_notice_after` | no | default `2`, range 1–10 |
| `notify_recovery` | no | default `false` |
| `options` | yes | 1–8 independent checks |
| `checkpoints` | no | at most 8 one-shot check times |

## Option fields

| Field | Required | Rule |
|---|---|---|
| `id` | yes | unique within the watch |
| `label` | yes | user-facing name |
| `url` | yes | public HTTPS URL |
| `fields` | yes | subset of `price`, `presence` |
| `lane` | no | `http` by default or `browser` |
| `wait_ms` | browser only | 1000–30000 |
| `require_text` | recommended | page marker; absence is a blocked read |
| `match` | yes | literal text identifying the exact item, at most 200 characters |
| `price_currency` | price | explicit ISO code such as `EUR` or `SEK` |
| `price_strategy` | no | `lowest` by default; `first` for one price block |
| `action_label` | no | label for the link in the message |
| `trigger` | no | rules below |

## Trigger rules

- `presence`: `appear` (default), `disappear`, or `both`.
- `price_direction`: `down` (default), `up`, or `both`.
- `price_delta_percent`: a minimum percentage move, 0.1–100.
- `price_delta_amount`: `{amount, currency}` for an absolute move.
- `max_price`: `{amount, currency}`; alert when the price first crosses to or
  below this target.
- `notify_on_first`: false by default. When true, a currently matching
  opportunity is announced on the first successful read.

Presence baselines are silent: a page that already contains the event when the
watch is created does not produce "found" later unless `notify_on_first` is true.

`match` is mandatory even for a price-only watch. The price scanner examines
only bounded text windows around the matching item; it never picks the cheapest
currency token from an otherwise unrelated page. A price outside those windows
is reported as `matched_item_not_stated`, not guessed.

## Lanes

`http` reads a server-rendered page directly. It is lower-cost and should be the
default.

`browser` reads the rendered page through the installed Ego Lite runner. It is
for client-rendered pages or pages that need the signed-in browser. It still
obeys the same refusal rule: a challenge or login wall is reported as blocked.
No user-supplied JavaScript is executed.

## State and deduplication

The runner keeps:

- the last good values;
- consecutive failures per option;
- one-shot checkpoint state;
- a bounded alert ledger;
- messages that could not be delivered.

An alert key includes the option, event kind and old/new values. A family
cooldown stops rapid flip-flopping from becoming a stream of messages. A failed
read does not replace a last good value.
