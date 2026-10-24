# Private finance data model

One ledger lives at `data/finance/ledger.json`. Imported rows are upserted by `id`;
re-importing the same id replaces that row. Every import stores a SHA-256 receipt,
not the original file by default.

## Minimal provider

```json
{
  "providers": [
    {
      "id": "pepe",
      "name": "Pepe Energy",
      "kind": "electricity",
      "account_ref": "masked:4721"
    }
  ]
}
```

`account_ref` must be masked. Never store a full account number, CUPS login,
IBAN, card number or password.

## Bill, usage and absence example

```json
{
  "currency": "EUR",
  "providers": [
    {"id": "pepe", "name": "Pepe Energy", "kind": "electricity"}
  ],
  "bills": [
    {
      "id": "pepe-2027-03",
      "provider_id": "pepe",
      "period_start": "2027-02-01",
      "period_end": "2027-02-28",
      "issue_date": "2027-03-03",
      "due_date": "2027-03-20",
      "amount": 94.20,
      "currency": "EUR",
      "usage_kwh": 180.5,
      "estimated": false,
      "line_items": [
        {"label": "Power capacity", "amount": 20.10},
        {"label": "Energy", "amount": 52.80},
        {"label": "Taxes", "amount": 21.30}
      ],
      "source": "owner-supplied invoice"
    }
  ],
  "usage": [
    {
      "id": "pepe-usage-2027-02-12-00",
      "provider_id": "pepe",
      "start": "2027-02-12T00:00:00+01:00",
      "end": "2027-02-12T01:00:00+01:00",
      "kwh": 1.8,
      "cost": 0.51,
      "currency": "EUR",
      "resolution": "hour",
      "source": "owner-exported consumption CSV"
    }
  ],
  "absences": [
    {
      "id": "away-2027-02",
      "label": "Away for seven days",
      "start": "2027-02-10T18:00:00+01:00",
      "end": "2027-02-17T10:00:00+01:00",
      "source": "owner statement"
    }
  ],
  "protection_events": [
    {
      "id": "breakers-off-2027-03-10",
      "provider_id": "pepe",
      "start": "2027-03-10T18:00:00+01:00",
      "end": "2027-03-10T21:00:00+01:00",
      "kind": "breakers-off",
      "note": "Owner observed all protections off.",
      "source": "owner observation"
    }
  ]
}
```

If a source only provides daily kWh, omit `end`, use a date-only `start`, and the
ledger records one full-day aggregate. Daily-only data is used for daily/monthly
totals but is never spread across hours or described as an hourly peak.

Monthly provider totals use `resolution: "month"` and stay monthly. They are not
spread across days or hours. `price_period` records P1/P2/P3 when the provider
supplies that split.

Partially covered absence or protection-off windows carry `coverage: partial`
and a percentage. A window with no observed interval has `kwh: null`; it is
unavailable, never zero.

Exact duplicate energy intervals with different ids are excluded from totals and
reported as `duplicate_usage_interval`. Unresolved partial overlaps in the same
provider/price-period scope block aggregate totals instead of silently
double-counting; the conflict ids remain in the anomaly record.

## Tariff, provider messages and hourly profile

```json
{
  "service_terms": [
    {
      "id": "pepe-term",
      "provider_id": "pepe",
      "effective_from": "2026-01-01",
      "tariff": "Provider tariff name",
      "access_tariff": "2.0TD",
      "commercial_product": "Provider commercial product",
      "contracted_power_kw": null,
      "contracted_power_p1_kw": 4.6,
      "contracted_power_p2_kw": 4.6,
      "meter_serial": "M-SYNTHETIC",
      "billing_frequency": "monthly",
      "source": "private contract"
    }
  ],
  "provider_messages": [
    {
      "id": "response-1",
      "provider_id": "pepe",
      "date": "2027-04-10",
      "kind": "response",
      "reference": "masked-claim-reference",
      "summary": "Provider response summary.",
      "response": "Complete local response text.",
      "source": "provider page"
    }
  ],
  "consumption_profiles": [
    {
      "id": "provider-hourly-august",
      "provider_id": "pepe",
      "from": "2027-08-01",
      "to": "2027-08-31",
      "hourly_average": [0.1, 0.1, 0.2, 0.2, 0.3, 0.4, 0.5, 0.5, 0.4, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.4, 0.5, 0.6, 0.7, 0.6, 0.4, 0.2],
      "weekday_hourly_average": [],
      "source": "provider aggregate"
    }
  ]
}
```

A provider hourly profile is an aggregate view. It is not added to the recorded
kWh total and is not evidence of an individual interval.

## Expenses, recurring commitments, debt and budget

```json
{
  "currency": "EUR",
  "expenses": [
    {"id": "groceries-2027-03-01", "date": "2027-03-01", "category": "food", "amount": 42.18, "description": "Market"}
  ],
  "recurring": [
    {"id": "phone", "name": "Mobile plan", "category": "phone", "amount": 18, "currency": "EUR", "cadence": "monthly", "next_due": "2027-03-15"}
  ],
  "obligations": [
    {
      "id": "laptop-plan",
      "name": "Laptop instalment plan",
      "kind": "instalment_plan",
      "currency": "EUR",
      "remaining_principal": 640,
      "installment_amount": 80,
      "annual_rate_percent": 0,
      "next_due": "2027-03-28",
      "remaining_installments": 8,
      "cadence": "monthly",
      "payment_plan": "eight monthly payments",
      "status": "active"
    }
  ],
  "budgets": [
    {"id": "food-2027-03", "category": "food", "period_start": "2027-03-01", "period_end": "2027-03-31", "amount": 350, "currency": "EUR"}
  ]
}
```

## CSV

`import-csv` supports:

- `usage`: start/timestamp, optional end, kwh/consumo, cost/importe, cups,
  provider_id. A date-only start without end is a daily aggregate.
- `bills`: period_start, period_end, amount, usage_kwh, issue/due dates,
  optional base_charge, energy_charge, taxes and other_charge columns.
- `expenses`: date, category, description, amount.

Spanish decimal commas and `DD/MM/YYYY` dates are accepted. For maximum clarity,
use ISO dates and a decimal point.

## Artifact layout

`data/finance/artifacts/` holds paired JSON and Markdown reviews plus
`index.jsonl`. The filenames include UTC timestamps and are never overwritten.
`data/finance/disputes/` holds paired dispute packets.

`data/finance/documents/` holds source bills, contracts, consumption exports and
provider replies attached with `finance.py attach`. Files are stored by SHA-256,
mode 0600, and their metadata is recorded in `ledger.json`. `attach` refuses by
default because a source document can contain an IBAN, card number or other
identifier; it runs only with `--confirm-sensitive` after the owner approves that
exact file.

`data/finance/sources/` and `data/finance/ocr/` hold locally extracted source
copies, page text and review drafts. They are never committed. See
[`ocr-and-artifact.md`](ocr-and-artifact.md).

`data/finance/import-previews/` holds value-bearing private previews that have
not changed the ledger. Promotion requires an explicit reviewed preview id.
Receipts printed to chat omit those values.

`data/finance/artifacts/dashboard/` holds the single stable
`personal-finance-overview.html` and its version state. KiroCrew stores the
owner-only HTML artifact history under the same stable slug.
