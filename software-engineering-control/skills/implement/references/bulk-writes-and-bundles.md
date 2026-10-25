# Bulk writes and function bundles

Read this before running a script that writes many rows or cells into a shared store, and before handing over
code that ships as a serverless function bundle with layers.

## A bulk write

- When a script has a dry-run flag, do not take the flag as proof that it writes nothing. In a fresh process,
  before the script imports anything, replace every write call it can reach with one that raises and counts (a
  tripwire). Make each replacement fire once in a self-test first, then run the dry run and report
  `fired=0` and how many reads happened.
- When the dry run prints only totals, do not copy its planning logic into your own report script. Import the
  planning function and call it unchanged, under the same tripwire, and write one line per planned change.
- When the approved write is about to run, do not snapshot only the planned rows. Snapshot every row the script
  can reach, before and after, and require: changed cells equal planned cells, and nothing else changed (minus
  columns the store updates on every write, which you list).
- Prove the verifier can fail: give it the before snapshot twice; it must report every planned cell as missing.
- When a fresh dry run just before the write plans fewer changes than the approved one, do not write. Someone
  already did; find out who.
- When the real write fails, times out or ends unclear, do not run it again. Take the after snapshot and let
  the readback say what landed.

## A function bundle

- When you change code that ships as a function bundle, do not hand it over on green unit tests alone. Build the
  bundle, then import the handler in a clean interpreter whose path holds only the bundle, the layers' contents
  and the standard library, plus a short allow-list of what the runtime provides. That is the only check that
  copies a cold start.
- Prove that check is not empty: delete one bundled module, then add an import nothing ships. Both must fail.
- When a test checks that imports are bundled, do not let it compare only the top package name. A sub-module
  import is satisfied only by that sub-module.
- When you patch one file into a deployed bundle, do not stop at "the module imports". Check that every name it
  imports exists in the deployed copy of that module: a refactor that moves code changes both sides.
- When you build from a tree other people also write, take the source from your own commit, not the working
  tree.
- When you compare a built bundle with the deployed one, do not compare archive hashes. Archive tools write their
  own fields, so equal files give different hashes. Compare file by file.
- When you need a library, do not judge what a layer ships from its name. List what the layer really contains,
  and do not add a second copy of a package a layer already ships.
