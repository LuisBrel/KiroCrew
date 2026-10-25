# Deepening

How to fold a group of shallow modules into one deep module without losing a safe way to
test it. Uses the terms from [SKILL.md](SKILL.md): **module**, **interface**, **seam**,
**adapter**.

## Sort the dependencies first

Before deepening, put each dependency of the group into one of four kinds. The kind
decides how the new module is tested at its seam.

### 1. Same process

Pure logic or memory only, no I/O. Always safe: merge the modules and test the new
interface directly. No adapter is needed.

### 2. Has a local stand-in

Something with a substitute that runs inside the test suite: SQLite or an embedded
Postgres for a database, a temporary folder for files. Safe when the stand-in exists.
Tests run against it, the seam stays inside the module, and the external interface gets
no port.

### 3. Remote, but yours

Your own services across the network. Put a **port** (an interface) at the seam. The
module keeps the logic and receives the transport as an **adapter**: tests pass an
in-memory one, production passes the HTTP, gRPC or queue one.

Phrase the advice like this: *"Keep the logic in one deep module even though it runs
across the network. Give it a port at the seam; production plugs in a network adapter,
and tests plug in one that lives in memory."*

### 4. Someone else's service

A vendor API you do not control, such as a payments or SMS provider. The module receives
it through a port, and tests hand it a fake adapter.

## When a seam is worth it

- **Two adapters make a seam real.** Add a port only when at least two adapters are
  justified, usually production and test. A port with one adapter is extra indirection
  and nothing else.
- **Keep internal seams internal.** A deep module may use seams inside itself for its own
  tests. Do not lift them into the interface just because the tests use them.

## Replace the tests; do not add a layer

- Once tests at the new interface exist, the old unit tests on the shallow modules are
  waste. Delete them.
- Write the new tests at the deep module's interface, because that is where callers stand.
- Check results a caller can see, never internal state.
- A test that must change when only the implementation changes is reaching past the
  interface.
