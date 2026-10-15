# Entry and money — getting in, and paying once inside

Two questions, both answered from authority rather than from a blog: what lets the
traveller in, and what works once they are standing in the town. Every line below is
recorded with a source and the day it was read (`references/provenance.md`), and any
rule that changes on a date carries `valid_from` / `valid_to`.

## Entry — where the answer comes from

| Question | Authority | Never |
|---|---|---|
| Does this passport need a visa, an e-visa or a pre-travel authorisation? | the destination's own immigration authority | a blog, a forum, an agency summary |
| What passport validity window, blank pages and supporting documents apply? | the destination's own immigration authority | the airline's help page |
| Is the traveller's own government saying anything to its citizens? | the traveller's own government (advisory and entry page) | — |

The airline applies a **second, separate rule** at check-in: the destination's
requirement plus the carrier's own document and onward-travel policy. Read both, record
both, and treat a disagreement as a boarding risk — the airline is the one that refuses.

## Entry — the checklist

| Item | Establish | Why it bites |
|---|---|---|
| Visa / ETA / e-visa | whether it exists, how it is applied for, processing lead time, entries and validity | approval is not instant; the lead time becomes a date in the pre-departure timeline |
| Passport validity window | the destination's demanded window of remaining validity, **and** the airline's separate window | the two are not the same, and not every country's is "six months" |
| Blank pages, machine-readable passport, ID for children | what is demanded per traveller | a full passport is a refusal at the counter |
| Onward or return ticket | whether it is required, and at which point | boarding can be refused; a one-way booking is a real risk |
| Proof of funds, proof of accommodation, insurance | amount, format, whether it is checked at the border | carried as documents, not described in prose |
| Transit-visa trap | whether the route connects through a third country, whether the traveller leaves the transit area, and that country's own rule | a cheap connection needing a visa the traveller does not hold |

## Rules that change on a date

Each such rule is stored with `valid_from` and `valid_to`, and the **traveller's dates**
decide which version applies — never today's date. A trip straddling a changeover shows
the rule for each side and names which leg falls where; a date falling outside every
version is a gap to report, never a silent fallback to the older rule.

## Tax refund — the mechanism in force for the traveller's dates

Refund mechanics switch between countries and over time, and each version is priced:

| Mechanism | How it works | What it costs at the airport | Check |
|---|---|---|---|
| Point-of-sale exemption | the tax is not charged, or is deducted at the till | nothing — but the passport is shown at purchase | minimum purchase, participating shops, the window in which the goods must leave |
| Refund at departure | the tax is paid, then claimed back at the airport or through an operator | queue time, a customs step before check-in when goods are inspected, an agency fee, a card fee | refund agent, minimum per invoice, unopened goods, deadline counted from the purchase or the departure |

The plan names the mechanism that applies on the traveller's departure date, its
effective date, and the realistic time the airport step costs. A refund that eats two
hours of a short connection is not a saving.

## Paying once inside

- **Cards and cash culture**: record acceptance (contactless, card minimums, cash-only
  venues, which schemes work) and the cash float the plan assumes. Even a card-first
  destination needs cash for the taxi and the corner shop.
- **ATMs**: which network is on the machine, the operator's own fee, per-withdrawal and
  daily limits, and which banks the traveller's own issuer prices as free.
- **Dynamic currency conversion**: the terminal or ATM offers to charge in the traveller's
  home currency. Refuse it locally — the rate is the machine's, not the market's, and the
  spread is invisible at the moment it is taken. Pay in the local currency and let the
  card issuer convert.
- **Tipping**: the expectation, whether it is optional or insulting, and whether a service
  or cover charge is already on the bill — from a national source, not a listicle.
- **Traveller's cheques**: treated as dead. The plan does not depend on them and does not
  list them as a fallback.

## Recording

Every entry and money rule is one line in `sources.jsonl` with its URL, its retrieval date
and its `valid_from` / `valid_to` where it has them. Anything past its freshness bound is
re-checked or labelled, never reused quietly. Venue facts in the same plan follow the
shared contract: [`../../../sops/venue-verification.md`](../../../sops/venue-verification.md).
