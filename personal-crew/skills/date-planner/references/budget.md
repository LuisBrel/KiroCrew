# Budget — the money

This file owns cost estimation and where money should go. It is loaded during
Mode D (compose) and again before presenting, because the budget check is part of
Gate 3. `scripts/plan.py` adds a 10% tip on food and drink and checks the total
against the stated budget with a 10% tolerance.

Currency is written as the user's, not converted. Bands below are relative on
purpose — "moderate" means different numbers in Lisbon and Zurich.

---

## 1. The rule: a budget that ignores the tail is not a budget

Six things people forget, and every one of them is real money:

| Forgotten | Typical size |
|---|---|
| Tips | 10% of food and drink, where customary |
| Transit, **both ways** | two fares, or one taxi home when the metro has stopped |
| The second drink | often 30–40% of the drinks line |
| Cover, coat check, bread, water | small individually, 5–10% together |
| The dessert nobody planned | one line item |
| Getting home after last service | the single biggest surprise |

`plan.py check` adds the tip automatically and takes transit from
`--transit-cost`. It cannot know about the second drink — that goes in the stop's
`--cost`.

**The estimate is per-plan, not per-person, unless the plan says otherwise.**
State which. "€100" and "€100 each" are different evenings.

---

## 2. The estimate, worked

An evening: drinks, dinner, dessert, two people, tips customary, metro both ways.

| Line | Amount |
|---|---|
| Bar — two glasses | 12 |
| Dinner — two mains, one bottle | 58 |
| Dessert stop | 9 |
| Food and drink subtotal | 79 |
| Tip at 10% | 7.90 |
| Transit — two fares each way | 6 |
| **Estimated total** | **92.90** |

Against a stated budget of 100: passes. Against 90: a WARN (3.2% over, inside the
10% tolerance). Against 80: an ERROR (16% over).

The lesson a weaker model needs: **a plan whose stops sum to exactly the budget is
over budget.** Leave 10–15% for the tail before you start.

---

## 3. Bands — what changes structurally

Not "how much", but what the evening becomes.

**Minimal.** One paid stop at most; the rest is free. Free means a park, a
viewpoint, a market, a walk, a free museum hour, a beach. Structure: two stops,
one of them free. The trap: making the free part feel like a compromise. It is
only a compromise if you present it as one — a viewpoint at sunset is not a
downgrade from a bar.

**Moderate.** One real meal or one real activity, plus something cheap either side.
Structure: the classic three-stop arc. This is where most plans live. The trap:
spreading the money evenly across three stops so nothing is memorable.

**Generous.** One genuinely good thing — a tasting menu, tickets, a boat — plus a
cheap opener and an optional close. Structure: the anchor takes 70% of the budget.
The trap: adding a second expensive stop, which makes it a schedule
(`references/plan-craft.md` — one anchor only).

**No real limit.** The constraint is now time and attention, not money. Structure:
fewer stops, longer at each. The trap: overproduction. Four remarkable things in
one evening is less memorable than one, because nothing gets to land.

---

## 4. Where to spend

**One good thing beats three mediocre ones.** This is the whole of budget strategy.

Worth paying for:

1. **A table you can talk at.** Quiet, not crammed, not next to the kitchen door.
   This is the single highest-return spend on any date, and it is usually free —
   it costs a request when booking, not money.
2. **A view or a room worth being in.** Atmosphere you cannot manufacture.
3. **One genuinely good course** rather than three average ones.
4. **Not being rushed.** A venue that turns tables in 75 minutes will rush you.
   Ask, or pick somewhere that does not.

Not worth paying for:

1. **A cocktail over about 15 units** when the second one will be the same price.
2. **A tasting menu on a first date** — three hours seated with a stranger.
3. **A taxi to save 8 minutes of walking**, when the walk is where the
   conversation happens.
4. **The "experience" upsell** (a photo package, a signature plate) — it is priced
   for the occasion, not the value.
5. **A view that requires a minimum spend** you would not otherwise make.

---

## 5. Cheap that is genuinely good

Twelve ideas that are not "go for a walk". Each needs something — say which, and
verify it like any other stop.

1. **Sunset at a specific high point**, with something bought on the way. Needs:
   the actual sunset time for that date, and a spot that is not a tourist queue.
2. **A market at opening**, not lunchtime. Needs: the market's actual day. Most
   are closed Mondays and best before 10:00.
3. **A free museum hour.** Needs: the specific hour, which is often Sunday
   afternoon or a weekday evening, and a last-entry time that is earlier.
4. **A cheap concert in a church or a conservatory.** Needs: a listings check.
   Often 5–10 units, and the room is better than any bar.
5. **Cooking one good thing at home**, with the shopping as part of the date.
   Needs: a market that is open, and a dish that does not need forty minutes of
   unsupervised work.
6. **A public pool or a lido** in summer. Needs: opening hours and whether a cap
   is required, which is the detail that ruins it.
7. **A long bus or tram route ridden end to end**, deliberately. Needs: a route
   that goes somewhere with a view, and a fare that allows it.
8. **A bookshop with a rule**: each picks a book for the other, under a set
   amount. Needs: a bookshop open in the evening.
9. **The last hour of a botanical garden**, when it empties. Needs: closing time,
   and the fact that "closes 20:00" often means last entry 19:00.
10. **A neighbourhood you have both never walked**, with one thing to find. Needs:
    a reason to go — a bakery, a mural, a shop — or it is just walking.
11. **A picnic with three good things instead of eight adequate ones.** Needs: a
    place to sit that is not a slope, and a plan for rain.
12. **A film at an old cinema** rather than a multiplex. Needs: the showing time,
    and whether they take cards.

**What makes these work is the specific**, not the thrift. "Sunset at Miradouro X
at 20:15, with pastries from Y bought at 19:50" is a plan. "Watch the sunset
somewhere" is not.

---

## 6. Cheap that reads as cheap

Six to avoid, without snobbery about any of them:

1. **A chain anywhere** — not because it is bad, but because it says no choice was
   made.
2. **A venue chosen only because it is nearest.** The other person can tell.
3. **Splitting a single main** to fit a budget. Order a cheaper place instead.
4. **A plan that ends because the money ran out**, mid-evening. Plan the end.
5. **Anything requiring a voucher performance** at the table.
6. **A "free" thing with a hidden cost** — a museum with a paid special exhibition
   that is the only part worth seeing.

---

## 7. Who pays

Four conventions. Pick one **before** the evening and write it in the plan.

| Convention | When it fits |
|---|---|
| Split evenly | most cases, most stages |
| One pays, alternating | established couples, over many dates |
| Whoever invited pays | a specific invitation to a specific thing |
| Split by stop | one buys drinks, the other dinner — reads as easy, not transactional |

Rules that matter more than the convention:

- **Decide in advance.** The negotiation at the table is the problem, not the money.
- **Offer once and mean it.** Offering three times is pressure.
- **Never plan something the other person cannot afford to reciprocate or
  decline** (`references/ethics.md` §7). If the budgets are asymmetric, plan to the
  lower one and spend your surplus on the parts that are not visible — the better
  table, the booking, the taxi.
- **A first date is split by default** unless the user says otherwise.

---

## 8. Currency, tipping and local norms

Tipping is not universal and getting it wrong is expensive in both directions.
**Check the local convention rather than assuming** — verify it the same way you
verify hours.

```bash
python scripts/plan.py new ... --no-tips     # tipping not customary here
```

`--no-tips` removes the 10% from the estimate. Use it where service is included or
tipping is not the practice, and say so in the plan so the user does not add it.

Where a service charge is already on the bill, do not add a tip on top in the
estimate — that is double-counting, and it makes the plan look more expensive than
it is.

---

## 9. Going over budget

Three cuts, in order of preference:

1. **Drop the third stop.** Two stops is a complete plan; three is a preference.
2. **Downgrade the opener, not the anchor.** A cheaper first drink costs the
   evening almost nothing. A cheaper anchor changes what the evening is.
3. **Move the anchor to a cheaper night or an earlier sitting.** Many places have
   a set menu at 19:00 that is not available at 21:00.

**Tell the user.** Do not quietly downgrade the anchor and present the plan as if
it were the one they asked for. Say: "at €70 rather than €100 this becomes two
stops instead of three — here is that version." The choice is theirs
(`references/output-format.md` §4, the alternative line).

If the budget genuinely cannot fit the mood, say that plainly. A celebratory
evening on a minimal budget is possible, but it will be one good thing and a
viewpoint, not a tasting menu — and the user should know that before Friday.

---

## 10. Checklist

- [ ] Every stop has a cost (0 is a valid answer, blank is not)
- [ ] Tips included, or `--no-tips` set deliberately
- [ ] Transit both ways in `--transit-cost`
- [ ] The way home after last service is costed
- [ ] Total is at or under the stated budget, tail included
- [ ] The budget states per-plan or per-person
- [ ] Who pays is decided and written in the plan
- [ ] If over budget: the user was told, not quietly downgraded
