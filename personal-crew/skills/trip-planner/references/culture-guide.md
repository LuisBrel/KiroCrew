# On-location cultural field notes

The plan must work when the traveller is standing in the place, not only when they
are comparing costs. Every selected overnight base and named day trip gets a
`plan.culture_guides` card with enough context to notice the small things, explain
why they matter and start a thoughtful conversation.

The guide is not an encyclopedia. Prefer six precise, memorable observations over
a long history summary.

## Shape

```json
{
  "place": "Kanazawa",
  "kind": "city",
  "url": "https://www.japan.travel/en/destinations/hokuriku-shinetsu/ishikawa/kanazawa-and-around/",
  "intro": "A former castle town whose craft culture is still part of ordinary city life.",
  "history": "The Maeda domain made Kanazawa a cultural centre in the Edo period.",
  "people_and_customs": "Tea, Noh and craft patronage shaped local civic identity.",
  "daily_life": "Look for gold-leaf workshops and family businesses outside the headline sights.",
  "food_and_craft": "Gold leaf, Kaga cuisine, lacquer and silk are living local trades.",
  "small_details": [
    "Gold leaf is thinner than a human hair.",
    "The lattice fronts of teahouses signal the historic entertainment districts."
  ],
  "stories": [
    {
      "title": "Why the Maeda invested in culture",
      "type": "fact",
      "text": "Cultural patronage demonstrated wealth without presenting a political threat.",
      "evidence": ["src_0001"]
    }
  ],
  "phrases": [
    {
      "phrase": "おいしい",
      "pronunciation": "oishii",
      "meaning": "delicious"
    }
  ],
  "respect": [
    "Ask before photographing people, performers or shop displays."
  ],
  "talking_points": [
    "The city treats craft as ordinary work rather than a museum exhibit.",
    "Notice how tea and performance connect the castle, merchants and artisans."
  ],
  "micro_places": [
    {
      "name": "Higashi Chaya",
      "why": "A preserved teahouse district best understood as a working cultural landscape.",
      "url": "https://www.japan.travel/en/spot/1405/",
      "evidence": ["src_0001"]
    }
  ],
  "tell_it_in_60_seconds": "A compact explanation to say aloud while walking.",
  "evidence": ["src_0001"]
}
```

## Rules

- Required text: `place`, `intro`, `history`, `people_and_customs`,
  `daily_life`, `food_and_craft` and `tell_it_in_60_seconds`.
- `small_details` needs at least two concrete observations. Treat each entry as a
  "look for this" prompt, not a standalone factual claim. Avoid adjectives that
  could describe any city.
- `talking_points` needs at least two ideas that help the traveller talk about the
  place with a companion. They are conversation prompts or interpretations, not
  additional evidence claims.
- `respect` records at least one local boundary: photography, shrines, geisha
  districts, eating while walking, quiet trains, queues or similar.
- Every factual claim carries an official or reputable source id. A date, number,
  attribution, contested historical claim, or specific local story belongs in a
  `stories` entry with its own `evidence`; keep it out of an observation prompt.
  Mark oral tradition as `legend`, interpretation as `interpretation`, and
  first-person or community memory as `local_story`; never turn a story into a
  certain fact.
- `phrases` are optional. Use short local phrases with a plain pronunciation,
  not a phrasebook dump.
- `micro_places` are optional small stops, details or side streets. Each needs a
  source and an HTTPS link when one exists.
- A missing official URL is allowed: the renderer supplies a clearly usable map
  search link for navigation. Never invent a venue domain.
- Do not flood every card with WWII or general national history. Explain what is
  visible at this place and how it connects to the people who live there now.
- Keep the friendly, curious tone. The traveller may read the card aloud to a
  partner; avoid lecturing and avoid claims of authenticity.

## Coverage

For a full holiday, cover the selected route’s overnight stops and every named
day trip. The checker warns with `culture guide missing for …`; final approval
treats that warning as unresolved.
