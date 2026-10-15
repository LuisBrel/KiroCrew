# Budget — the money model, and which numbers are quotes

One number per line, one label per number, no silent conversion. The budget is built
after the skeleton, so each leg and night already has a source (`references/provenance.md`).

## Four views of the same money

| View | Definition | Where it misleads |
|---|---|---|
| Total | everything, all travellers, whole trip | hides the per-person bite in a group |
| Per person | the total divided by the party, with the uneven lines named | a shared room does not divide evenly |
| Per day | the total over the days the trip consumes, travel days included | spreads a one-off cost (insurance, a visa) over days that do not carry it |
| Per category | the lines below | invites double counting a cost already inside a package |

State the basis of the user's budget — total or per person — and label every figure
with the basis it is in. A total and a per-person amount are different trips.

## The lines

| Line | Includes | Commonly missing |
|---|---|---|
| Transport to and from | the journey to the departure airport or station, and parking or a taxi at both ends | the return leg's last usable service, and the night it costs |
| Inter-city legs | each leg at total cost of the journey (`references/transport-and-passes.md`) | baggage, seat reservation, transfer at both ends |
| Lodging | the all-in stay total (`references/lodging.md`) | city tax collected at the property, and any late-arrival fee |
| Food | the plan's chosen meals at sourced prices | the third meal of a long day, and the drinks after dinner |
| Activities and entries | tickets for the specific things on the plan | timed-entry supplements, audio guide, an exhibition inside the museum |
| Local transit | fares for the days as planned | the taxi taken when the last service has gone |
| Provisions | water, supermarket runs, sunscreen, a SIM or eSIM, pharmacy basics | the arrival-day shop, when everything is expensive |
| Insurance | the policy that covers the plan's activities | an activity the policy excludes |
| Visas and fees | visa or pre-travel authorisation, entry fees, the paperwork itself | the photograph, courier or appointment fee |
| Contingency | a stated allowance for the plan's known risks | treated as leftover instead of reserved |

## Estimate or quote — the label is the point

Every line is labelled, and the label survives into the total:

- `quote` — a source stated a price for this specific thing, on these dates, with a
  URL and a read date (freshness per `references/provenance.md`);
- `estimate` — a computed band, a per-day allowance, or a comparable price used as a
  stand-in, with its base and reasoning written beside it.

The total reports the split rather than one unlabelled figure — for example "≈ €2,410,
of which €1,530 quoted and €880 estimated", as a format. An estimate that loses its
label inherits an authority it did not earn; a budget of estimates is a band.

## Unknown spend

A named line for what cannot be known from here:

- the card's FX spread, which is the issuer's rate rather than the published one;
- ATM fees, in and out of network, and any per-withdrawal charge;
- tips, where the custom varies by server, day or neighbourhood;
- à la carte against the set menu, when the order is not known in advance;
- schedule changes, and the rebooking they force.

Give each a sourced range where one exists, otherwise an allowance with the reason,
and keep the line visible in the total rather than hidden inside contingency.

## Currency

Show the local amount and the EUR amount, with the rate, its date and its source.
Never convert silently, never round a conversion away, and never mix currencies in one
total. A rate from last month is a lead, not a rate.

## Cook or eat out

The switch is arithmetic, and the plan states it as arithmetic:

- meals cooked replace meals bought, at the sourced supermarket price for the party
  against the sourced restaurant price for the same party;
- a kitchen raises the lodging line and lowers the food line, so both movements are
  shown together, never one alone;
- one cooked dinner consumes an evening, which changes the day's shape;
- a hotel breakfast already inside the room rate is not counted again as food.

Show both sides for the days that decide it, then let the traveller choose.

## Groups

Party total first, then per person, then the lines that are not shared: a single
supplement, a room that takes a third person at no extra charge, a child on a reduced
or free entry, a non-drinker in a drinks line. A per-person figure produced by
dividing a party total is an average, and is labelled as one.

## The comparability rule

A price without what it includes is not comparable. Two entries at the same amount
are not the same line when one includes the transfer, the bag or the guide and the
other does not. Every line names its scope before it is summed, and a line that
cannot be scoped is written as an estimate with the scope it is missing.
