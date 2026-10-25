# Design it twice

Use this when the user wants to compare different interfaces for a module picked for
deepening. It follows John Ousterhout's advice to design everything twice: the first idea
is rarely the best one. Terms come from [SKILL.md](SKILL.md): **module**, **interface**,
**seam**, **adapter**, **leverage**.

## Steps

### 1. Lay out the problem

Before any drafting, write the user a short account of the problem:

- the rules any new interface must keep
- what it will depend on, and the kind of each dependency (see [DEEPENING.md](DEEPENING.md))
- a rough code sketch that makes those rules concrete. It shows the problem; it is not a
  proposal.

Show it, then go straight on to step 2. The user can read while the drafts are made.

### 2. Draft in parallel

Start three or more sub-agents at once, each told to produce an interface that differs
sharply from the others. In an unattended cron run the cron profile forbids spawning, so
write the drafts one after another in the same session.

Give each sub-agent its own technical brief, separate from the account in step 1: file
paths, how the code is coupled, the dependency kinds from [DEEPENING.md](DEEPENING.md),
and what will sit behind the seam. Put the terms from [SKILL.md](SKILL.md) and the
project's glossary (`GLOSSARY.md`) in every brief, so all the
drafts use the same names. Give each one a different goal:

- Draft 1: the fewest entry points, one to three, each doing as much as it can.
- Draft 2: the widest reach, with many uses and room to grow.
- Draft 3: the easiest usual case, so the most common call is trivial.
- Draft 4, when it fits: ports and adapters for every dependency that crosses the seam.

Each draft returns:

1. the interface: types, methods and parameters, plus invariants, call order and failures
2. an example of a caller using it
3. what it hides behind the seam
4. how it handles dependencies, and which adapters it needs (see [DEEPENING.md](DEEPENING.md))
5. its trade-offs: where leverage is strong and where it is weak

### 3. Compare and recommend

Present the drafts one at a time so each can sink in, then compare them in prose on three
things: **depth**, meaning how much leverage each interface gives; **locality**, meaning
where future changes would land; and **seam placement**.

Then say which draft you would pick and why. If parts of two drafts fit together, propose
the mix. Take a clear position: the user wants a judgment, not a list.
