# Defects agent-written code makes more often

Read this before reviewing a large agent-written change, or a sweep for duplication or dead code. Each item is
a pattern to look for; report one only after you opened the file and can quote the line.

| # | Pattern | What to check |
|---|---|---|
| 1 | A new helper beside an existing one | Search the repository for the concept before accepting a new function. Two copies drift. |
| 2 | Comments that state what the code does not do | Read the comment against the code. A wrong comment is worse than none. |
| 3 | Invented APIs | Every called member, flag and parameter must exist in the installed version. An empty search for the name means it does not. |
| 4 | Error handling that hides the error | `except Exception: pass`, a log-and-continue, a default value on failure. Ask what the caller sees when it fails. |
| 5 | Speculative abstraction | An interface, option or config key with one user. |
| 6 | Dead code from abandoned attempts | A function, flag or file nothing reaches. Prove "nothing" with a search that finds a known caller first. |
| 7 | Tests that assert the implementation | A test that mocks the unit's own collaborators or recomputes the expected value the way the code does. |
| 8 | Scope creep | Renames, reformatting or refactors outside the asked change. |
| 9 | Concurrency that looks right | A timed lock whose return value is ignored; a lock that covers one path of a state change but not the others; an idempotency claim that rests on a decorator nobody traced. |
| 10 | Security defaults quietly loosened | A check turned off, a wider permission, a verification flag set to false, a secret in code "for now". |

## Rules

- When a sweep finds many items, do not list them all in chat. Lead with the worst one and why, and put the
  ranked list in the findings file.
- When a sweep finds nothing above the bar, do not invent findings. One line says so.
- When a finding needs a fix, do not edit the code as the reviewer. Write the proposed patch as text.
