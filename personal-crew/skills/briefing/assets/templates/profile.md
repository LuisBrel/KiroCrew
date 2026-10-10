# Brief profile — the five questions

Copy this to `state/profile.md` and fill it before the first brief. A brief tuned
to nobody is a newsletter, and the user already has too many of those.

Ask the five questions in one message. If the user will not answer, assume the
defaults below, **say that you assumed them**, and correct after the first brief.

---

## The five questions, verbatim

1. **What do you work on?** One sentence — enough that I can tell whether a paper
   about inference cost is relevant to you or not.
2. **What are your top three interests on this beat**, in order? Ranked, not a
   set — rank feeds the scoring.
3. **What are you actually building right now?** Name the projects. A project name
   turns a generic item into a relevant one.
4. **What is noise to you?** What should never appear — funding rounds, hiring
   news, blog posts about blog posts, anything without a number?
5. **How deep?** A headline, a one-line consequence, or a short paragraph per
   item. And do I assume you know the jargon?

Then, once: **timezone and working hours.** Times in a brief are useless without
them.

---

## The file to write

```markdown
# Brief profile

## Who
role:              staff engineer on LLM serving infrastructure
timezone:          Europe/Lisbon
working hours:     09:00-18:00

## Interests, most important first
1. inference cost and latency at scale
2. agent evaluation and where benchmarks mislead
3. robotics manipulation — following, not building

## Current projects
- serving-migration: moving to a new inference stack. News = anything about
  throughput, KV cache behaviour, or pricing on the candidates.
- eval-harness: internal agent evals. News = published eval methodology.

## Noise — never show these
- funding rounds
- hiring and org announcements
- benchmark claims with no methodology link
- anything that is a summary of something else

## Depth
default:           one-line consequence
technical level:   assume expert, no term explanations
```

## Defaults if the user will not answer

| Field | Default |
|---|---|
| interests | inference, agents, evals, robotics |
| depth | one-line consequence |
| technical level | assume expert |
| noise | funding rounds, hiring news, unsourced claims |
| working hours | 09:00–18:00 local |

State the assumption in the first brief's header: `assuming: expert level,
one-line depth, no funding news. Say if that is wrong.`

---

## Feedback goes into the config, not the conversation

When the user says "stop showing me funding rounds", run it:

```bash
python scripts/brief.py feedback --section industry --signal less \
    --note "no funding rounds"
```

`--signal off` disables the section, `less` lowers its item cap and weight, `more`
raises them. The command edits `state/config.json` immediately. Feedback that
lives only in a conversation is feedback that gets ignored tomorrow.
