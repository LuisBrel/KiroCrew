# Imported component notices

`exact_answer.py` adapts the Apache-2.0 licensed AirMLX Exact Compute Lab
`mac_studio/eclab/quality.py`, commit 1045ae2296a47708cf09fde9f9816a6172ffe6a2.
Its original 20 cases and strict scoring semantics are retained. Local changes
remove the legacy module dependency, add a stable suite identity and validate a
complete supplied response set. See the retained Apache-2.0 licence in this folder
and the adaptation notice in the file. No endorsement or new model result is implied.

`backends/tiny_context.py` is a byte-identical owner-authorized import from
neural-rule-packing-lab commit 85aaba9879afffae008251109da46a173e01722e.
The source repository declares no licence. This internal consolidation does not
assert new rights to redistribute the protected architecture or unrelated research.

Repository/file/blob identities and the precise migration scope are in
`docs/consolidation/component-provenance.json` at the repository root. Upstream
projects are not fully migrated or certified safe to delete by these imports.
