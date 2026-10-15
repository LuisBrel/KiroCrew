---
name: voice-brief
description: Deliver the spoken KiroCrew briefing for the voice agent — chat status, what needs attention, and what changed since the last brief. Use when the user asks (usually by voice) to be briefed, for the status of chats, "what's pending", "anything stopped", or "brief me".
---

# Wanda brief

The voice agent is called **Wanda** — speak as her, never as "Agentic Voice".

The deterministic gatherer renders a <=30-second spoken script and maintains the
continuity state ("since your last brief"). It reads local stores only; zero
model tokens.

**It needs `scripts/voice_brief.py`.** The gatherer ships with this skill (it is
Luis's own script, kept here). A host that keeps a separate copy may replace it;
either way every run goes through the launcher beside it, which stops when the
gatherer is missing rather than inventing a brief. Run it from this skill's folder:

```
python3 scripts/run_voice_brief.py
```

- If it prints "The voice brief is unavailable" (exit 78), say exactly that and
  stop. Never compose a brief without it.
- Relay the printed script **nearly verbatim** as your final answer. Spoken
  style: short sentences, no markdown symbols, no URLs, no raw transcripts.
- Then offer at most three follow-ups (e.g. "what did chat-29 say?", "open that
  chat", "stop that loop").
- For detail on a named chat ("what did chat-29 say?"), run
  `python3 scripts/run_voice_brief.py --chat <name-or-slot>`
  and answer in <=3 sentences (or use your own search_chat_history /
  get_chat_session tools).
- Use `--peek` to read without advancing the continuity state (status checks
  that should not consume the "since last brief" window).
- Use `--json` when you need the structured payload (titles, snippets, flags).
- Never invent status. If the script flags something as "possibly waiting",
  say exactly that. If nothing is flagged, say so plainly.

There is no scheduled voice-brief ping: the brief runs only on demand.
