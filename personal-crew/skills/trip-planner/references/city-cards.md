# City cards — the hook, the reason, and the practical links

Every stop in a full-route comparison gets a city card. The card answers four
questions without turning the artifact into a guidebook:

1. **What is this place known for?** Three or more concrete cues, not slogans.
2. **Why is it in this route?** A plan-specific hook and pitch.
3. **What would we actually do?** At least two researched activity or venue links.
4. **What does it look like?** A licensed embedded image with credit, or a clearly
   labelled public source link when no embeddable image is available.
5. **What is around it?** Name credible day trips and nearby places that add range
   without another hotel change.

The card is for choosing and navigating. The fuller on-location history, people,
customs, small details and talking points belong in
[`culture-guide.md`](culture-guide.md) so the two jobs stay readable.

The same schema works for a city, town, island, region or multi-country stop.
The gallery prints `day_trips` as **Nearby days**, making it clear that places such
as Sintra, Nara or Kamakura are excursions, not extra hotel changes or guaranteed
services.

The city and nearby-place names are clickable. A verified page is preferred; an
explicitly labelled map search is the fallback when no safe page exists.

When several alternatives share a city, the hook and best-for statement may be
shared, but each pitch must explain that plan's own role and number of nights.
Do not copy “four base days” into a three-night route. The renderer prints a common
hook and best-for statement once, then keeps each genuinely different pitch beside
its plan.

## Shape

```json
{
  "name": "Lisbon",
  "nights": 4,
  "hook": "Seven hills, tiled facades and a river at the end of the street",
  "pitch": "Use Lisbon as the walkable opening city, with Sintra as the outdoor day trip.",
  "best_for": "A first visit that wants food, viewpoints and short walking days",
  "known_for": ["tram 28", "miradouros", "pastéis de nata"],
  "day_trips": ["Sintra", "Cascais"],
  "nearby": [
    {
      "name": "Sintra",
      "why": "Palaces and gardens in a cooler hill town; choose the short palace route and check the train",
      "url": "https://www.visitlisboa.com/",
      "evidence": ["src_0012"]
    }
  ],
  "image": {
    "file": "lisbon.jpg",
    "source_url": "https://commons.wikimedia.org/wiki/File:...",
    "alt": "Lisbon rooftops and the Tagus river"
  },
  "activities": [
    {
      "name": "Alfama and the castle hill",
      "why": "Historic streets and a viewpoint on the same walk",
      "url": "https://www.visitlisboa.com/",
      "evidence": ["src_0012"]
    },
    {
      "name": "Time Out Market",
      "why": "A low-commitment food stop in bad weather",
      "url": "https://www.timeoutmarket.com/lisboa/en/",
      "evidence": ["src_0013"]
    }
  ]
}
```

## Image rules

- `file` names a file already admitted through `trip.py media`; the artifact embeds
  its bytes as a data URI.
- `source_url` is still required so the image can be audited.
- When no embeddable file exists, omit `file` and keep `source_url`. The page shows a
  generated visual fallback and a **View city photo and licensing source** link.
- `alt` is mandatory. Never hotlink an unknown image into the self-contained page.

## Research boundary

The hook is a useful summary, not a claim that the city has one identity. Every
specific fact or activity in the card carries an evidence id. “Known for” cues are
selection aids and are not presented as an exhaustive cultural inventory.
