# Finance threshold watcher

The watcher is infrastructure, not an installed schedule. No config exists until
the owner supplies exact thresholds, a check interval and an owner-only delivery
target. `app.json` registers no finance cron.

Write a private config under `data/finance/alerts/budget-watch/config.json`.
Do not infer a threshold from history.

```json
{
  "schema": 1,
  "slug": "budget-watch",
  "enabled": false,
  "owner_confirmed": false,
  "schedule": {"every_minutes": 1440},
  "delivery": {"mode": "owner-imessage", "cooldown_minutes": 1440},
  "thresholds": {
    "budget_usage_percent": [
      {"budget_id": "OWNER-BUDGET-ID", "threshold_percent": "OWNER-VALUE"}
    ],
    "bill_increase_percent": [
      {"provider_id": "pepe", "threshold_percent": "OWNER-VALUE"}
    ],
    "unusual_consumption": {"minimum_kwh": "OWNER-VALUE"},
    "upcoming_installments": {"days_before": "OWNER-VALUE"},
    "overdue_payments": true,
    "savings_opportunities": {"minimum_monthly_amount": "OWNER-VALUE"}
  }
}
```

The placeholders above are not valid values. Include only rules the owner has
approved.

Validation/installation:

```bash
finance.py watch-install --file /private/watch.json
finance.py watch-check
```

`watch-install` always stores the config disabled, even if the input says enabled.
It backs up a prior config only after an explicit `--replace`. `watch-check`
returns only enabled/quiet/ready status, pending count and event kinds; it never
logs ledger values.

The host runner is `crons/finance_watch.py:main`, source-only and unregistered.
Only after showing the exact config and schedule and receiving a fresh owner yes
may an operator register that one bounded zero-model script job. Delivery tries
the owner iMessage route, then the signed bridge, then dashboard notification.
State preserves deduplication, cooldown, last-good analysis and failure status.
Short-lived delivery claims are serialized under one watcher lock, so overlapping
runs cannot both deliver the same event; a failed delivery releases its claim.
Routine checks stay silent. No model call is needed.
