---
name: venue-verification
description: The venue-verification contract shared by the date-planner and trip-planner skills — the five facts, the source ladder, the recording rule, the unverified label and the no-override rule. Both skills link here, and each keeps its own craft (worked examples, error codes, adapter ladders) rather than a second set of rules; the label wording is repeated where a plan prints it, and a test asserts every copy matches this file character for character.
---

# Venue verification — the shared contract

Two skills in this app name places a person will actually turn up at: `date-planner`
(dates and outings) and `trip-planner` (trip days, restaurants, museums, activities,
tours). Both are bound by this file. The craft, worked examples, error codes and
adapter ladders stay in each skill; **the rules below live here once.**

A venue reaches a user only when it was checked against a current source, or it
carries the unverified label. There is **no override** — not for a small plan, not
for a hurry, not for a famous place, not for a trip the user has already paid for.

## 1. The five facts

A venue is verified when all five are known. Four of five is not verified: it is a
venue with a known hole, and the hole gets the label in §4.

| # | Fact | Verified means | Not verified |
|---|---|---|---|
| 1 | It exists, at that address, and is not permanently closed | A current source shows it at the street address you will print; the address on the venue's own site matches; no closure notice | The name appears somewhere. A three-year-old review. A "permanently closed" flag you scrolled past |
| 2 | Hours for **that weekday and that date**, including kitchen close and last entry | You read the line for that specific weekday and checked the date is not a holiday or closure period | "Open late". A weekly range that skips the day you need. Today's hours used for a Sunday |
| 3 | Reservation reality and lead time | You know whether it takes bookings, through what route, by when, and whether it charges for a no-show | "Probably fine to walk in". A booking platform showing a full night as a closed night |
| 4 | Price for **the specific thing** you are suggesting | A number from a current menu or price page for that thing — two glasses of wine, two adult tickets, a tasting menu | A price band symbol. "Mid-range." Last year's menu. The tasting-menu price when you suggested à la carte |
| 5 | The intake constraint met, in the user's own words | The venue's own material, or a named person, answers the recorded constraint verbatim ("vegetarian: 4 mains") | "Veggie options". A guess dressed as advice ("should be able to") |

## 2. Where a fact may come from

Ordered, best first, **for hours specifically**:

| Tier | Source | Why it is worse than the tier above |
|---|---|---|
| 1 | The venue's own site (hours/menu page) and its phone | — Best available. For tonight, the phone beats the page: a page is written once a year, a person knows about the private party on Friday |
| 2 | A map/listing entry the venue itself can edit | Hours are a cached copy that can lag weeks, and closure flags are partly crowd-sourced, so they miss real closures and flag open venues |
| 3 | Aggregators, booking platforms, city guides, "best of" lists | They copy each other, so three agreeing is one source agreeing with itself. Booking platforms show **bookable slots**, which is not opening hours |
| 4 | Reviews, user photos, comment threads | The hours are those of the day that person visited, possibly years ago; the post date is not the visit date |

- A search snippet is not a source. Open the page.
- A dated post by the venue announcing a closure **outranks its own hours page**.
- Two sources disagree → **call**. Never average them and never prefer the friendlier one.

## 3. Recording it

Verification that is not recorded does not exist. Every fact carries **both**:

- a **source** — the URL you read, or `phone <ISO date>`; and
- a **retrieval date** — the day you actually looked, ISO format.

Either one missing is an error (date-planner: `VERIFY001`). Never write a retrieval
date in the future and never reuse yesterday's date for today's check.

**Freshness, and the tighter bound wins per fact type.** Venue facts (existence,
hours, price) expire after 14 days. Trip Desk additionally holds fetched prices to
24 hours, owner-read prices to 72 hours and government advisories to 7 days. A fact
older than its bound is re-checked or labelled; it is never quietly reused.

**Known limit, and it is on the reader.** A script can only check that a source and a
date are *present*. It cannot tell that hours were omitted or invented. Four of the
five facts are unenforceable by code: a green check is not evidence that anything was
verified, and exit 0 is not permission.

## 4. The unverified label

Exact wording, character for character:

```
⚠ unverified — call first
```

Both places, every time:

1. **Inline, on the item's own line**, immediately after the address — the mandatory
   one, so a reader skimming hits it at the moment they read the venue.
2. **In the fallback/unverified block**, with the phone number or the page to check,
   and the specific fallback if the venue is shut.

No unverified item may be the anchor of a day, and no itinerary may depend on one.

## 5. When nothing can be verified

State it and produce a **call list**: venue, phone, what to ask, and what changes if
the answer is no. A labelled list of ideas is an acceptable output. A confident
timeline built on unchecked facts is not.

Two strings, both exact. Per venue, on the venue's own line: `⚠ unverified — call
first`. When *every* venue in a plan is unverified, the banner over the list is `⚠
every venue unverified — call first`. Both are the label in §4 with the same glyph and
the same em dash; neither is paraphrased, abbreviated or hyphenated.

## 6. What this contract does not cover

Source *access* is not authority: a source being reachable grants nothing to install,
sign in, register or replace a provider. Travel legs (flights, rail, transit) follow
this contract for times and prices, and Trip Desk's own provenance rules for
`fetched` / `owner-read` pricing.
