# OWASP lists as review lenses

Read this when a request names an OWASP category or an ASVS requirement, when a
report must cite one, or when the target sends text to a language model or lets
one call tools. It maps the public lists onto the nine required lenses, so the
review stays attack-path first. A category name labels a finding; it is never
the finding.

Names and identifiers below are as OWASP publishes them. This file holds no
requirement text: confirm an ID in the standard itself before you quote it.

## Web: OWASP Top 10 (2025) by lens

| ID | Category | Lens | What to trace |
|---|---|---|---|
| A01 | Broken Access Control | authentication-authorization | an object or function reached with no ownership or role check on the server |
| A02 | Security Misconfiguration | dependencies-configuration | debug modes, default accounts, open admin routes, verbose errors, wide CORS |
| A03 | Software Supply Chain Failures | dependencies-configuration | unpinned or unverified packages, build scripts, CI inputs, release provenance |
| A04 | Cryptographic Failures | cryptography-session | home-made or weak primitives, fixed keys or nonces, plain HTTP, fast password hashes |
| A05 | Injection | injection | untrusted data reaching a query, shell, template, path or interpreter with no boundary |
| A06 | Insecure Design | business-logic | a control the design never planned: rate limits, step order, quotas |
| A07 | Authentication Failures | authentication-authorization, cryptography-session | guessable or reused tokens, no throttling, sessions that outlive logout |
| A08 | Software or Data Integrity Failures | dependencies-configuration, input-validation | unsigned updates, unsafe deserialization, client-side state trusted as truth |
| A09 | Security Logging and Alerting Failures | data-exposure, business-logic | security events not recorded, secrets written to logs, log injection |
| A10 | Mishandling of Exceptional Conditions | business-logic, data-exposure | error paths that fail open, leak internals or leave a half-done change |

## Language models and agents

When untrusted text reaches a model, or a model can call tools, add these
questions to the lenses named. The OWASP GenAI project publishes a Top 10 for
LLM applications (2025, `LLM01`-`LLM10`) and one for agentic applications
(2026, `ASI01`-`ASI10`); quote their IDs only after checking them there.

- **injection:** can text the attacker controls (a web page, a file, a mail, a
  tool result) change what the model is told to do? Instructions and data must
  travel apart. A warning sentence in the prompt is not a boundary.
- **injection:** is model output treated as untrusted before it reaches a query,
  a shell, HTML or a tool call? Parse it into a fixed shape, check it against an
  allowlist, then pass it as parameters.
- **authentication-authorization:** does a tool run with more rights than the
  person who asked? Scope each tool to the caller, and put a person's yes in
  front of every destructive or outbound action.
- **secrets, data-exposure:** can the prompt, retrieved context or stored memory
  leak a secret or another user's data? Assume the system prompt can be read
  back, and filter retrieval by the caller's rights and tenant.
- **dependencies-configuration:** are models, plugins and tool servers pinned,
  from a known source, and reviewed before install (`skill-review.md`)?
- **business-logic:** are tokens, tool calls, run time and spend capped per
  request and per user? Can one agent's failure spread to the others?
- **input-validation:** can one user write into memory or a retrieval index that
  later steers another user's answers?

## ASVS

- Quote requirement IDs from ASVS 5.0 only. Version 5.0 renumbered the chapters,
  so a 4.0 ID now points at a different requirement or at none.
- Levels: L1 is the small baseline, L2 is the usual target, L3 is for systems
  that need the most assurance. Ask which level the owner wants before you rate
  a gap against it.
- ASVS is a verification list, not a threat model: a missing requirement is a
  finding only when a reachable path makes it matter (Gate 3).

## Sinks by language

Start here when tracing the injection and input-validation lenses. Each sink is
dangerous only when untrusted data reaches it.

| Language | Look for |
|---|---|
| Python | `eval`, `exec`, `pickle.loads`, `yaml.load` without a safe loader, `subprocess` with `shell=True`, `os.system`, SQL built with f-strings, archive extraction with no path check |
| JavaScript, TypeScript | `eval`, `new Function`, `innerHTML`, `dangerouslySetInnerHTML`, `child_process.exec`, template strings in SQL, object merges that let `__proto__` through |
| Java, Kotlin | `ObjectInputStream`, XML parsers with external entities on, `Runtime.exec`, string-built SQL or JPQL, reflection on names from input |
| C# | `BinaryFormatter`, `Process.Start` through a shell, string-built SQL, XML resolvers left on |
| Go | `os/exec` through `sh -c`, `text/template` used for HTML, string-built SQL, `filepath.Join` on input with no root check |
| PHP | `unserialize`, `include` or `require` of an input path, `system`, `exec`, string-built SQL |
| Ruby | `Marshal.load`, unsafe `YAML.load`, `send` or `public_send` with an input name, `eval`, mass assignment |
| C, C++ | unbounded copies (`strcpy`, `sprintf`, `gets`), format strings from input, size arithmetic that overflows, use after free |

For a language not listed: find its native deserializer, its shell call, its
string-built query and its template engine, then check what feeds each one.

## What a remediation names

A finding's remediation names the boundary, not a library brand:

- parameters for every query and an argument list for every process, never a
  string built from input;
- a slow, salted hash made for passwords, never a fast digest;
- a deny-by-default check on the server for every object and every function;
- a security check that errors refuses; it never grants;
- an error tells the caller little and logs the detail under an id;
- secrets come from the environment or a secret store, never from source, URLs
  or logs.
