# Architecture glossary

The shared vocabulary for `codebase-design` and its reference files. Use these
words exactly; a project's own domain terms live in its `GLOSSARY.md`, not here.

- **Module** — anything with an interface and an implementation: a function, a
  class, a package, or a slice of a service.
- **Interface** — everything a caller must know to use a module correctly: types,
  methods and parameters, plus invariants, ordering rules, error modes and
  configuration. It is wider than a signature.
- **Implementation** — the code behind the interface; what callers never see.
- **Depth** — how much behaviour a module hides relative to the size of its
  interface. A **deep** module puts a lot of behaviour behind a small interface; a
  **shallow** module's interface is nearly as large as its implementation.
- **Seam** — a place where behaviour can be swapped without editing the code at
  that place; where an interface sits and adapters plug in. A module can have
  internal seams (used by its own tests) besides the external seam at its
  interface.
- **Port** — the interface defined at a seam for a dependency.
- **Adapter** — a concrete implementation plugged into a port, such as an HTTP
  adapter in production and an in-memory adapter in tests. One adapter means a
  hypothetical seam; two adapters make it real.
- **Leverage** — what callers gain per unit of interface: one interface, many call
  sites.
- **Locality** — where change and bugs concentrate. Good locality means a change
  touches one module and can be tested through its interface.
