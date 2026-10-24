---
name: household-finance
description: >-
  Private household finance and energy oversight: import bills, consumption,
  payments, expenses, debts, instalments, recurring commitments and budgets;
  calculate bill changes and anomalous usage deterministically; keep versioned
  KiroCrew artifacts; prepare written Spanish electricity complaints; and use
  only a verified local model for sensitive interpretation. Never scans an
  account or pays anything without a separate exact approval.
---

# Household Finance and Energy

Help Luis understand money already spent or promised, without turning private
financial data into cloud context. The deterministic CLI performs every
calculation. A local model may explain the result; it never invents missing data.

## Route the request

| Need | Read next |
|---|---|
| Ledger fields and import examples | [`references/data-model.md`](references/data-model.md) |
| Electricity complaint, Pepe Energy, distributor or meter dispute | [`references/energy-dispute-es.md`](references/energy-dispute-es.md) |
| Local-model, privacy and evidence rules | [`references/analysis-contract.md`](references/analysis-contract.md) |
| Read-only utility export through Ego Lite, after explicit approval | [`references/ego-utility-import.md`](references/ego-utility-import.md) |
| Private PDF/image extraction, import preview and HTML artifact refresh | [`references/ocr-and-artifact.md`](references/ocr-and-artifact.md) |
| Disabled-by-default finance threshold watcher | [`references/finance-watch.md`](references/finance-watch.md) |

## Standard run

1. **Intake.** Identify the question, period, provider and records available.
   Ask only for missing evidence. Do not access an account during intake.
2. **Import local evidence.** Use a JSON bundle or CSV supplied by Luis. Preserve
   source hashes; keep the original file only when he explicitly asks.
3. **Calculate and interpret locally.** Run `finance.py review-local`. It performs
   the deterministic analysis, verifies the fixed loopback oMLX catalog, sends the
   analysis only to the pinned local model, and writes a private Markdown review.
   Do not ask a cloud model to add, average, annualize or reconcile amounts.
4. **Keep the cloud Conductor blind to values.** `review-local` returns only the
   requested and served model, analysis id, artifact hash and private file path.
   The Conductor may report that receipt and link the file; it must not read the
   ledger JSON or detailed Markdown into its cloud context.
5. **Review.** Return a short chat summary with the artifact path. Keep detailed
   tables and reasoning in the versioned artifact.
6. **External action.** Sending a complaint, downloading statements, changing a
   tariff, making a payment or opening an account remains a separate exact yes.

## Commands

Run from the installed Personal Crew app with the KiroCrew runtime:

```bash
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" init --currency EUR
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" import --file /path/to/local-bundle.json
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" import-csv --kind usage --file /path/to/usage.csv --provider-id pepe
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" preview-import --file /path/to/local-bundle.json
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" preview-csv --kind usage --file /path/to/usage.csv --provider-id pepe
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" promote-import preview-ID --confirm-promote
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" ocr --file /path/to/invoice.pdf --provider-id pepe --confirm-sensitive
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" preview-pepe --file /private/api-baseline.json --with-ocr
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" attach --file /path/to/invoice.pdf --label "March invoice" --kind bill --provider-id pepe --confirm-sensitive
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" analyze
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" review-local
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" artifact
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" publish-artifact
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" risk-policy
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" watch-install --file /private/watch.json
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" watch-check
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" status
"${KIROCREW_RUNTIME_PYTHON:-python3}" skills/household-finance/scripts/finance.py --data-dir "$HOME/.kiro/crew/apps/personal-crew/data/finance" energy-dispute
```

The `--data-dir` may be omitted when the default app data root is correct. Do not
put financial records in a repository, Desktop scratch folder or chat message when
a private file can be used.

## What it calculates

- The latest invoice versus the previous comparable median.
- Which charge lines explain a bill change.
- Usage by day, month, hour and peak window when interval data exists.
- Consumption recorded during periods Luis reported being away.
- Bill-period overlap, line-item mismatch, estimated reads and unusual daily use.
- Expenses by month and category.
- Recurring monthly-equivalent commitments.
- Remaining debt, overdue payments and the next 90 days of instalments.
- Budget spend and remaining amount.
- Ranked areas worth reviewing for savings. These are candidates, not promises.
- Local native-text extraction and macOS Vision OCR for scanned pages, with a
  private review draft before ledger promotion.
- The stable `personal-finance-overview` HTML artifact on mobile, with its private
  version history; the artifact never becomes a public share.

## Electricity complaint workflow

Use [`references/energy-dispute-es.md`](references/energy-dispute-es.md). The
packet is a draft, not a sent complaint and not legal advice.

The minimum evidence is:

- the disputed invoice and complete fee breakdown;
- metered consumption for the same period;
- meter serial, reading type and previous/current readings;
- power increase date and the contract/tariff before and after;
- dated photos or video of the breaker panel with protections off;
- exact times the protections tripped and what was connected;
- travel dates and app screenshots showing consumption while away;
- the provider's written response and any proposed inspection charge.

Before accepting an inspection fee, ask for the exact amount, complete breakdown,
who ordered the work, the legal/contractual basis for charging it, and what happens
if a measurement or supply-point fault is found. Ask for the claim reference and
all answers in writing. Do not refuse every payment blindly; keep or reserve the
undisputed amount and ask for a payment plan if needed.

The possible charge is not automatically illegal: BOE measurement rules assign the
verification cost to the requester if the meter is correct and to its owner if it
is faulty. The exact facts control. CNMC guidance says the company must issue a
claim reference and answer within 15 business days; distributor complaints below
15 kW about measurement, invoices or cuts have a published five-business-day limit.
After a late or unsatisfactory answer, the route can move to consumer ADR and the
regional consumer authority.

## Local-model rule

Sensitive finance analysis is local-only. `finance.py review-local` pins the
advertised oMLX alias `qwen3.8-27b-solstice-oq4e`, asks the fixed localhost
supervisor to resolve it, verifies the served owner model in the live `127.0.0.1`
catalog, and then calls only `127.0.0.1:8095`. If any check fails, stop and leave
the deterministic artifact unread by a model. Never fall back to DeepSeek,
OpenRouter, Codex cloud or another remote provider for actual analysis.

## Optional later account access

No utility scan is part of setup. If Luis later asks for one:

1. Use `ego-browser` with the signed-in Ego Lite profile.
2. Show the exact site, pages and fields to read.
3. Get one exact approval for that read-only session.
4. Never read or store the password, cookie, token or full account number.
5. Prefer a downloaded CSV/PDF or visible table over fragile screen scraping.
6. Save the raw export only when requested, under `data/finance/imports/`, mode 0600.
7. Record unavailable pages as blocked; never infer zero consumption.

Raw PDFs, images and provider letters may themselves contain an IBAN, a card
number or other identifier. `attach` refuses by default; it stores an original
only after the owner approves that exact file and the agent adds
`--confirm-sensitive`. Prefer importing the reviewed fields when the original is
not needed.

Do not create a recurring finance or energy watcher from this skill. A monitoring
request belongs to `opportunity-alerts` and needs its own shown config and approval.

## Hard rules

1. Deterministic commands perform no network access. `review-local` may contact only
   the two fixed IPv4 loopback endpoints in `local_explainer.py`.
2. No credentials, card numbers, IBANs, CVVs, security codes or full account numbers
   in the structured ledger. Raw PDFs or images may themselves contain identifiers;
   store them only with exact owner approval and `--confirm-sensitive`.
3. No payment, credit application, tariff switch, cancellation or complaint sent.
4. No cloud model for actual sensitive values; verify local before interpretation.
5. No invented consumption, tariff, invoice line, deadline or legal conclusion.
6. Use exact dates, currencies and units; never mix currencies.
7. Calculations are deterministic and versioned. Explain the method in the artifact.
8. Incomplete records produce a warning, not a zero.
9. Financial and legal findings are not advice; identify decisions for Luis.
10. Keep private state under `data/finance/` with directory mode 0700 and files 0600.
11. A `--confirm`, `--confirm-promote` or `--confirm-import` flag is an execution
    latch, not owner approval. Payments, complaints or inspection acceptance,
    tariff or power changes, debt/credit applications and bank changes always need
    a separate exact owner approval immediately before that action; this engine
    implements none of those external actions.
12. Do not enable a finance threshold watcher without showing its exact thresholds,
    schedule and owner-only destination and obtaining fresh approval.
