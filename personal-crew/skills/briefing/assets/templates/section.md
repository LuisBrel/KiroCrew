# Adding a section — the Mode B conversation

A brief is a list of sections declared in `state/config.json`. Adding a capability
is a config change, not a code change. That is what lets this skill grow into
whatever the user wants later.

Full schema and the eleven providers in `references/registry.md`.

---

## The rule that keeps briefs readable

**Every new section displaces an old one.** The word budget is fixed — morning 400,
afternoon 200, night 350 — so a new section takes room from an existing one.
`brief.py validate` fails a registry that promises more items than the budget can
render, which is the mechanism, not a suggestion.

So the conversation is always: what goes in, **and what comes out.**

---

## The five questions

1. **What do you want to see?** In your words, one sentence.
2. **Which brief?** Morning (plan the day), afternoon (what changed), night
   (what happened, what tomorrow needs).
3. **How many items, at most?** 2–3 is usual. More than 5 makes it a newsletter.
4. **How important?** If the brief is over budget, does this survive or get cut?
5. **What should it displace?** Name the section that gets smaller or turned off.

---

## The declaration

```json
{
  "id": "chips",
  "title": "Silicon",
  "provider": "industry",
  "briefs": ["morning"],
  "max_items": 2,
  "weight": 4,
  "enabled": true,
  "params": {"topics": ["accelerators", "memory bandwidth", "packaging"]}
}
```

| Field | Rule |
|---|---|
| `id` | lowercase-with-hyphens, unique |
| `title` | sentence case, short, what the reader sees |
| `provider` | one of the eleven, exactly |
| `briefs` | one or more of `morning`, `afternoon`, `night` |
| `max_items` | 1–8. This is the cap that stops one noisy provider crowding the rest |
| `weight` | 0–10. Sets reading order. 9–10 must-see · 6–8 substantive · 3–5 useful · 0–2 optional |
| `params` | provider-specific. `custom-prompt` requires `question` |

## The command

```bash
python scripts/brief.py add-section --id chips --title "Silicon" \
    --provider industry --briefs morning --max-items 2 --weight 4 \
    --params '{"topics":["accelerators","memory bandwidth"]}'
```

It validates the declaration, then reports the displacement cost — how many
sections and items that brief now has against its word budget. Read that output
back to the user; it is the honest answer to "can I also have…".

---

## The eleven providers

| Provider | Pulls | Needs |
|---|---|---|
| `research` | papers, preprints, peer-review venues | web access |
| `releases` | repo releases, model cards, changelogs | web access |
| `industry` | pricing, launches, policy | web access |
| `mail` | inbox delta, what needs a reply | a mail adapter |
| `calendar` | today's meetings, prep needed | a calendar adapter |
| `tasks` | task tracker or local todos | a tracker or local files |
| `repos` | local git activity, unfinished work | local filesystem |
| `learning` | a queued paper, talk, or chapter | a local list |
| `health-habits` | whatever the user tracks | a local file or an adapter |
| `custom-prompt` | a user-written question | web access; `params.question` |
| `manual` | text the user maintains | nothing |

The last two are the escape hatches. Before writing a new provider, check whether
`custom-prompt` already does it — usually it does.

## Degradation is per-section

If a provider has no adapter this session, its section prints one line and the
brief still ships:

```
Needs a reply
- no mail access this session (Rung 3)
```

A brief that fails because one source is down is a brief the user stops trusting.
The linter's `STATE001` rule requires the gap note when a section is missing.

---

## Turning things off

```bash
python scripts/brief.py disable-section --id chips
python scripts/brief.py feedback --section research --signal less --note "too many papers"
python scripts/brief.py feedback --section industry --signal off
```

`feedback` edits the registry immediately — `less` lowers the cap and weight, `off`
disables. The default outcome of a good monthly review is a **smaller** brief
(`references/review.md`): a section that has produced no action in four weeks gets
disabled, not defended.
