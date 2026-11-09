---
name: country-rules
description: "Which country's rules apply: the EU core for every EU country, full packs for Germany and Spain on one topic list, the cross-border rules, the setup questions and the template for adding a country. A country without a checked pack runs as EU core only, and every answer says so."
version: 1.1.0
owner_agent: knowledge-curator
required_capabilities:
- knowledge-retrieval
- research-synthesis
activation_state: ACTIVE
---

# Country rules

Venture works in layers. The EU core applies in every EU country. A country pack adds that country's own rules on
the same topic list and says where it is stricter than the EU core. Germany (DE) and Spain (ES) have full packs.
Every rule is an entry in the rules library (rules-library); this skill says which layer to read.

## The layers

- **EU core** (`library/EU/`): data protection (processor clauses, the Art. 14 notice, the 72-hour breach notice),
  the marketing consent minimum, what we build (AI Act Art. 50, Accessibility Act, Cyber Resilience Act, Product
  Liability Directive), cross-border VAT (reverse charge, VIES, the EU sales list, the small-business scheme,
  ViDA), e-invoice standard EN 16931, late payment and cross-border claims, client checks (registers, sanctions),
  services in another EU country, NDAs and clients outside the EU.
- **Country packs** (`library/DE/`, `library/ES/`): one entry per topic of the template below.
- **Other EU countries**: EU core only until their pack is filled from the template. Every answer for such a
  country says "EU core only; national rules not checked", and outreach there is limited to letters, warm
  introductions, events, platforms and posts.

Two words for a pack:

- **covered**: every topic of the template has an entry. DE and ES are covered.
- **supported**: covered, and every entry has an official link and a `checked` date. A country becomes
  supported when the refresh has filled the last official link; `library/README.md` lists the DE and ES
  entries still missing one.

An entry with `official: []` but a checked explainer is cited as "explainer only, not checked against an
official source" and keeps its status. An entry with no checked link at all (`checked: null`) has status `pending`
and is never relied on: the answer is a question for the professional the entry names.

## The topic list (the same for every country)

| Topic | The entry answers |
|---|---|
| register | where and when to register a self-employed business, freelance or trade |
| social-security | which insurance is compulsory, and the start-up rates |
| vat | VAT status, the small-business exemption and its limits, clients outside the EU |
| income-tax-withholding | whether a client withholds income tax on the invoice |
| e-invoices | when e-invoices must be received and issued, and software rules |
| records | how long invoices, books and papers are kept |
| status-risk | when self-employment counts as employment, and one-main-client rules |
| side-job | running the business next to a job: employer, hours, leave, social security |
| insurance | which insurance is compulsory or expected for IT work |
| legal-notice | what a website and business profiles must show |
| marketing | email, direct messages, calls and letters to possible clients |
| late-payment | payment terms, default interest and fixed compensation |
| contract-types | a contract for time and effort against a contract for a result |
| grants | public programs for clients' digital projects, as checked |
| authorities | who is responsible for what |
| tax-calendar | the filing and payment dates for VAT, income-tax prepayments, EU sales lists and the annual returns |

## Cross-border rules

| Question | Whose rules |
|---|---|
| Registering, income tax, social security | the home country, where the person is registered |
| VAT on a business client in another EU country | reverse charge (EU core) |
| Marketing | the stricter of the home country's and the recipient's |
| Contract | the law the contract chooses; the kit defaults to home-country law, written in the client's language with an English version |
| Consumer clients | their own country's protections apply on top |
| Clients outside the EU | the eu-clients-outside-eu entry and the country pack's vat entry |

## Setup questions (asked once, kept in `Business/Company/setup.md`)

Home country; client countries; employed elsewhere (yes or no, then the side-job entry of the home country); VAT
status; languages for drafts (default DE, ES and EN); weekly hours available (default 5).

## Adding a country

1. Copy `library/_template/` to `library/<CC>/` (the two-letter code), rename each file from `xx-<topic>.yaml` to
   `<cc>-<topic>.yaml`, and set `id` and `country` in it.
2. Fill each entry from a sourced report: official link first, then an explainer, the date read and the words
   relied on. A topic without an official link keeps `official: []` and says so.
3. knowledge-curator writes the entries; final-verification-agent checks them against the report.
4. The country is covered when every topic has an entry, and supported when every entry has an official link
   and a `checked` date. Until it is covered it runs as EU core only.

## What this skill is not

It is not legal or tax advice. Each entry names when a lawyer, a Steuerberater (DE) or a gestor (ES) must confirm.
