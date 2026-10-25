---
name: codebase-design
description: Terms and rules for shaping modules that hide a lot behind a small interface. Use when designing or reshaping a module's interface, looking for modules worth deepening, choosing where a seam goes, making code easier to test or for an agent to find its way around, or when another skill needs these terms.
---

# Codebase design

Aim for **deep modules**: a small interface that hides a lot of work, sitting at a clear
seam and tested through that interface. Callers learn little and get a lot, maintainers
find each change in one place, and tests stay stable.

## Terms

Use these words, not stand-ins such as "component", "service", "API" or "boundary". The
value is that everyone means the same thing.

**Module**: any unit with an interface and an implementation, at any size, from one
function or class up to a package or a cross-tier slice. _Not_: unit, component, service.

**Interface**: all a caller has to know to use the module correctly. That is the type
signature plus its invariants, the order calls must come in, how it fails, the settings it
needs and how fast it is. _Not_: API or signature, which cover only the types.

**Implementation**: the code inside the module. Keep it apart from **adapter**: an adapter
names the slot a thing fills, the implementation is what is inside it, and the two vary
on their own. A SQL repository is a thin adapter over a lot of code; an in-memory fake can
offer many methods over very little. Say "adapter" when the seam is the subject.

**Depth**: how much behaviour a caller or a test can reach for each piece of interface it
must learn. **Deep**: a lot behind a little. **Shallow**: the interface is about as
complex as what it hides.

**Seam** _(Michael Feathers' term)_: a point where behaviour can change without editing the
code at that point. It is where the interface sits. Choosing the seam is a separate
decision from choosing what goes behind it. _Not_: boundary, which clashes with DDD's
bounded context.

**Adapter**: something concrete that fulfils an interface at a seam. The word names a
role, not contents.

**Leverage**: the caller's gain from depth. More capability for each thing learned, and
one implementation serving many call sites and many tests.

**Locality**: the maintainer's gain from depth. Changes, bugs, knowledge and checks gather
in one module instead of spreading through its callers. One fix covers every caller.

## Deep and shallow

| | Interface | Behind it |
|---|---|---|
| Deep (aim for this) | few entry points, plain parameters | most of the logic |
| Shallow (avoid) | many entry points, many options | little more than a pass-through |

To deepen an interface, try to drop a method, simplify a parameter, or move a decision from
the caller into the module.

## Rules

- **Judge depth at the interface.** Inside, a deep module may be built from small parts that
  can be faked or swapped; they just do not show through. It may have **internal seams**
  that only its own tests use, besides the **external seam** where its interface sits.
- **Try deleting it.** If removing a module makes the complexity vanish, it was only
  passing calls through. If the same complexity would come back in every caller, it earns
  its place.
- **Test where callers call.** The interface is the test surface. Needing to test behind it
  means the module has the wrong shape.
- **A seam needs two adapters.** With one adapter it is a guess that adds indirection. Add a
  seam when something really varies across it, usually production and test.

## Making code testable

1. **Take dependencies in; do not build them inside.**

   ```python
   # Testable: the store is passed in
   def renew_subscription(sub, billing_store): ...

   # Hard to test: the store is built inside
   def renew_subscription(sub):
       store = BillingStore(os.environ["DB_URL"])
   ```

2. **Return a value instead of changing state somewhere else.**

   ```python
   # Testable: the caller gets the new price back
   def renewal_price(sub) -> Money: ...

   # Hard to test: the change is buried in the object
   def apply_renewal(sub) -> None:
       sub.price = sub.price * 1.05
   ```

3. **Keep the surface small.** Each method means more tests, and each parameter more setup.

## How the terms connect

- A **module** has one **interface**: what callers and tests see.
- **Depth** belongs to a module and is measured at its interface.
- A **seam** is where that interface sits.
- An **adapter** sits at a seam and fulfils the interface.
- Depth gives callers **leverage** and maintainers **locality**.

## Readings we do not use

- **Depth as lines of implementation per line of interface** (Ousterhout's ratio): it
  rewards bloated code. Here depth means leverage.
- **Interface as the `interface` keyword, or as a class's public methods**: too narrow. Here
  it covers every fact a caller needs.
- **"Boundary"**: clashes with DDD's bounded context. Say seam or interface.

## More

- [DEEPENING.md](DEEPENING.md): how to fold shallow modules into a deep one according to what
  they depend on, when a seam pays off, and why old tests are replaced rather than kept.
- [DESIGN-IT-TWICE.md](DESIGN-IT-TWICE.md): draft several very different interfaces in
  parallel, then compare them on depth, locality and seam placement.
