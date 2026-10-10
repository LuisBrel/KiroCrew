# Concurrency budget — how these desks fan out without exhausting the machine

Read this before writing any `Agent`, `parallel()`, or `pipeline()` call in a
desk skill. It is short on purpose.

---

## 1. The actual failure being prevented

Each subagent is a separate model context. Every one holds its own conversation
history, tool schemas, and file excerpts. Sixteen agents that have each read a
few large files is gigabytes of resident context plus sixteen concurrent
in-flight requests. On a laptop the symptoms arrive in this order:

1. Tool calls start timing out, and agents retry — which *increases* load.
2. The orchestrator's own context balloons, because every returned result is
   appended to it. **This is the part people miss:** you do not OOM from running
   agents, you OOM from collecting their output.
3. The process is killed, and every unreturned agent's work is lost with no
   partial result, because nothing was written to disk.

So the budget below limits three separate things, not one: **how many run at
once**, **how much each returns**, and **how much total work a desk may start.**

---

## 2. Hard limits for every desk in this collection

| Limit | Value | Why this number |
|---|---|---|
| Concurrent agents per fan-out | **≤ 5** | Well under the runtime cap; leaves the machine responsive and keeps the orchestrator's inbound merge small. |
| Concurrent agents, whole session, all desks | **≤ 8** | Two desks can be mid-flight (a brief sweeping while email triages) without either starving. |
| Total agents per desk invocation | **≤ 12** | A brief or a design review is done well inside this. Exceeding it means the decomposition is wrong, not that the budget is too small. |
| Agent nesting depth | **1 — subagents never spawn subagents** | Depth-2 makes the count multiplicative and untraceable: five agents each spawning five is twenty-five live contexts from one call. Orchestration lives in the top level only. |
| Bytes returned per agent | **≤ ~4 KB** (roughly 40 lines / 800 words) | The orchestrator accumulates every return. This is the single most effective limit here. |
| Files a research agent may read in full | **≤ 3** | Beyond that it must excerpt. Whole-file reads are how one agent becomes 100 K tokens. |

**Environment note.** The runtime's own default is 20 concurrent and 200 per
session, and an ultracode session lifts the concurrency cap entirely. Treat that
as headroom, not as permission: these desks run on a personal machine alongside
a browser and an IDE, and the limits above are chosen for *that* machine. Never
raise them inside a skill. If a desk genuinely needs more, it says so and asks.

---

## 3. Return contracts, not prose

Every spawned agent is given an explicit output schema and told its final text
*is* the return value. This is what keeps returns at 4 KB.

Good — bounded, structured, no narration:

> Return JSON only: `{"items":[{"title","url","why_it_matters","as_of"}]}`.
> Maximum 5 items. `why_it_matters` ≤ 240 characters, and must name a concrete
> consequence, not an adjective. No preamble, no summary, no explanation of
> your process.

Bad — unbounded, and it will return 30 KB:

> Research what's happening in AI this week and report back what you find.

**Cap the list, cap each field, forbid narration.** All three, every time.

---

## 4. Write to disk, return a pointer

When an agent produces something large — a full draft, a spec, a transcript —
it **writes the file and returns the path plus a one-line summary.** The
orchestrator reads the file only if it needs the contents.

```
Write your spec to state/specs/<slug>.md. Return only:
{"path": "...", "summary": "<=200 chars", "open_questions": ["..."]}
```

This turns a 20 KB return into a 200-byte one, and it survives a crash — the
work is on disk even if the orchestrator dies. It is the single most valuable
pattern in this file.

---

## 5. Pipeline, do not barrier

`parallel()` is a barrier: nothing proceeds until the slowest agent finishes, and
all results land in the orchestrator at the same instant — the worst case for
both latency and peak memory.

`pipeline()` streams each item through its stages independently. Peak concurrency
is the same, but results arrive spread out and each item's intermediate result is
consumed before the next arrives.

Use a barrier only when a stage genuinely needs *all* prior results at once:
deduplicating across the whole set, or an early exit on zero findings. "I need to
flatten the list first" is not a reason — do that inside a stage.

---

## 6. Choosing the fan-out size

Fan out by **independent source or dimension**, never by "let's use five agents".

| Situation | Agents |
|---|---|
| One topic, one source, needs reading | **0** — do it inline. A subagent for a single fetch is pure overhead. |
| 2–5 genuinely independent sources or lenses | 1 per source, capped at 5 |
| More than 5 sources | Rank them, take the top 5, and **`log()` what was dropped.** Silent truncation reads as "covered everything". |
| A claim that would embarrass the user if wrong | +1 refuter, prompted to disprove it |
| Anything a script can check | **0** — run the script |

The last row is the one that saves the most: a linter is a hundred times cheaper
and more reliable than an agent asked to check formatting.

---

## 7. Per-desk budgets

These are the declared budgets. A desk exceeding its own budget is a bug.

| Desk | Typical | Peak | Where fan-out is allowed |
|---|---|---|---|
| `email` | 0 | 3 | Triage and drafting are inline — they need the user's full context and the whole thread. Fan out only to research an unfamiliar sender/topic across independent sources. Never one agent per email; batch them. |
| `briefing` | 3–4 | 5 | One agent per **source family** (research, releases, industry, local/work state). This is the canonical good fan-out: the families are genuinely independent and each returns a capped list. |
| `ui-designer` | 0–2 | 5 | Spec and code are inline (they need continuity). Fan out for critique: one agent per review lens — accessibility, interaction states, visual system, responsive/perf. Lenses must differ; five identical reviewers is waste. |
| `date-planner` | 0–3 | 4 | One agent per **venue category** under consideration (dinner / activity / walk-and-view). Never one per candidate venue. |

This file lives in the Personal Crew app at `skills/briefing/references/CONCURRENCY.md`
(moved from the agents repository's `skills/` on 2026-10-01). `briefing` and
`date-planner` are Personal Crew skills; `ui-designer` is in the software-engineering-control
app (`software-engineering-control/skills/ui-designer`). The budgets above apply to each.

---

## 8. Before you write the fan-out, answer these

1. Would inline work? (Usually yes. Then do that.)
2. What is each agent's **capped** return schema?
3. Does it write large output to disk and return a path?
4. Is this pipeline, or does it truly need a barrier?
5. What is the total agent count, and is it under the desk's peak?
6. Does anything here need to *verify* rather than *generate* — and if so, is the
   verifier prompted adversarially?
7. What happens if an agent returns `null`? (It can. `.filter(Boolean)` and
   report the gap rather than pretending coverage was complete.)

If you cannot answer 2 and 5, do not spawn anything.
