# Rule banks: who adds, what loads, what retires

Read this before adding a rule to a file every session loads, or before pruning a bank of lessons.

## Rules

- When an agent finds a trap on its own, do not let it promote its own rule. It proposes a candidate with the
  evidence; a person promotes it. On large measured rule sets, rules a person curated helped; rules an agent
  wrote for itself added nothing.
- When a rule is a standing order for every session, keep it in the small always-loaded tier. When it is a
  finding about one topic or one repository, do not put it there: put it where it loads only for that topic
  (a skill, or a rule scoped to that repository).
- When the always-loaded tier is full, do not raise the cap. Move the least general rule out to a topic skill.
- When a rule names a version, a build number or a tool's current quirk, do not keep it always-on. It goes stale,
  and a stale rule that still loads is worse than no rule.
- When a rule was replaced, do not keep both. Retire the old one and keep a short history line where the reason
  is needed.
- When copying a rule into a pointer file, do not copy its body. Point at the one file that holds it.
