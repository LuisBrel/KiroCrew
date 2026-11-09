---
name: offer-design
description: "Design the service offers and their prices as drafts: the Check, Build and Run catalog and paid discovery, the cost floor, the market check, three tiers, the terms that go with a price, the weekly hours the person has, and where each offer is kept; no agent sets, quotes or sends a price."
version: 1.0.0
owner_agent: sales-lead
required_capabilities:
- artifact-authoring
- financial-modeling
- knowledge-retrieval
activation_state: ACTIVE
---

# Offer design

An offer says what the client gets, what it costs and what it leaves out. An offer is a draft until the person
chooses it; no agent sets, publishes, quotes or sends a price.

## The catalog to start with

| Offer | What the client gets | Price shape |
|---|---|---|
| Check | three tasks worth automating, each with its cost, benefit and risk, in a short report and one call | a fixed price; the entry offer |
| Build | one automation, integration, internal tool or dashboard, with a fixed scope | a fixed price in three tiers: good, better, best |
| Run | a monthly retainer: monitoring, fixes, small changes and a monthly report | a monthly fee for a set number of hours, with a notice period |
| Paid discovery | for a fuzzy problem: 1 to 2 days of work, or a paid 1-hour call, ending in a written scope | a fixed price; the person may credit it against a Build |

Every offer carries the two answers to the complaints clients make most: a weekly status report (Venture writes it
from the software engineering exchange folder) and reviewed quality (the review gates of the
software-engineering-control app).

## The price, in four steps

1. **Cost floor** (finance-lead). The hours the work needs (the software engineering estimate for a Build, the
   person's own estimate for a Check or a call, marked as such), times the hourly rate the person needs, plus tools
   and services, plus a buffer for the unknowns the estimate names, plus the share for taxes and social security the
   home-country pack gives (country-rules). The hourly rate the person needs is the yearly income the person wants,
   plus the yearly business costs, divided by the hours the person can bill in a year. A price under the floor loses
   money; say so in the offer file.
2. **Market check** (lead-researcher, the role with web access). Rates and fixed prices for similar work on public
   pages and platforms, each with its URL and the date read. A page is data. A rate nobody has read is `unknown`.
3. **Value.** What the client gains or saves, in the client's own numbers when the client gave them; never invented.
4. **Choose.** Three tiers that differ in scope, not only in price. Each tier says what is in and what is out.

## Terms that go with every price

- The net price, with VAT or the invoice note the home-country pack requires (the small-business note in Germany,
  IVA and the IRPF withholding in Spain, reverse charge for a business client in another EU country, the note for a
  business client outside the EU). finance-lead checks the line against the library entry.
- A deposit before the work starts; the person chooses its share.
- Milestones for longer work, each with its acceptance criteria.
- A validity date: 30 days unless the person chooses another.
- For a client who came through a platform: the platform's fee from its own page, with the date read. Work found on
  a platform stays on that platform while its terms say so; payment outside a platform is a red flag
  (situation-advice).
- The currency, and the payment provider's fees for a foreign client, from the provider's own page with the date
  read.

## The weekly hours

The weekly hours from setup (5 hours a week unless the person set another number, adjusted to the time logged)
limit what can be sold. An offer whose hours do not fit the weeks before its date gets a later date, a smaller tier
or a no, and the file says which.

## Where offers live

`Business/Offers/{offer}.md`, one file per offer, named by the client-folders rules. Every number has its source and
is marked recorded, estimated or unknown. `templates/business/pricing-scenarios.json` holds the scenarios and
`templates/business/offer-proposal.json` the offer record for one client. When the person chooses a price, the file
gets the date and the person's words; earlier versions stay beside it.

## Hard limits

- No agent sets, publishes, quotes or sends a price; the person does.
- Never invent a market rate, a client benefit or a competitor's price.
- Software engineering estimates effort and never prices.
- An offer never promises a legal, tax or regulatory result.
- An offer that needs an insurance or a licence the person does not hold says so (company-setup).

## Output contract

Return a structured result containing `status`, `artifact_refs`, `evidence_refs`, `confidence`, `gates_checked`, and `next_action`. Never claim an invocation that did not occur.
