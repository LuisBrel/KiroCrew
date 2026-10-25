# Throwaway prototypes

A prototype answers one design question cheaply, and is then thrown away or
rebuilt properly. Write the question down first, in one or two sentences, where
the person judging the prototype will see it.

## Pick the shape

| The question is about | Build |
|---|---|
| rules, states or data shape ("can it ever reach X after Y?") | a logic demo |
| how a screen should look or be laid out | UI variants |

## Logic demo

1. Put the logic in one small pure module: a reducer, a state machine or a few
   functions over plain data, whichever fits the question. It must not touch the
   page, the DOM or the network, so it can move into real code later.
2. Wrap it in one self-contained HTML file with no build step and no server, so
   anyone can open it with a double-click and pass it on.
3. Show the current state as labelled fields that redraw after every action, one
   button per action, and a few scripted scenarios: the normal path, an awkward
   edge case, and something that should be refused. Each scenario starts from the
   same known state.
4. Label everything in the words of the business, not the code. Keep the styling
   plain: one accent colour, no animation.

When a logic demo seems to need tests, a framework or a database, stop: it has
become real code, so build it through `implement`'s steps instead.

## UI variants

1. Put 3 variants (5 at most) on the page where the feature will live, picked by
   a `?variant=` URL parameter, so they sit among real data and real layout. Make
   a new throwaway route only when no page could host them, and put `prototype`
   in its name.
2. Make the variants differ in structure (layout, hierarchy, the main action),
   not only in colour or wording.
3. Add a small switcher bar (previous, current label, next; the arrow keys too,
   except while typing in a field). Hide it in production builds.
4. Point any variant that would change data at a stub.

## Finish

Write down the winning option and the reason, together with the question, the
assumptions and the limits. The winner is rebuilt through `implement`'s steps, which
also delete the other variants, the switcher bar and any throwaway route. The pure module from a
logic demo is the part worth carrying over.
