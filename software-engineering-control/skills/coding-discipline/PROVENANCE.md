# Provenance: coding-discipline

Written for this app on 2026-10-08 as a clean-room replacement for the vendored
`github-public-skills/karpathy-guidelines` (multica-ai/andrej-karpathy-skills,
pinned `64723a49ea6117894304eb491f0d32a60570bf45`).

Why: that upstream declares MIT in its README and front matter but publishes no
`LICENSE` file and names no copyright holder, so it failed this repository's
licence gate (only MIT, Apache-2.0, BSD-2-Clause and BSD-3-Clause text with a
licence file may be copied in). The owner approved a clean-room rewrite.

How: the text was written from the behaviour the old skill asked of an agent
(state assumptions, prefer the smallest sufficient change, keep edits focused,
verify with a check that was run). No sentence, heading or list was copied, and
the structure differs. It is maintained here and is not refreshed from any
upstream.

The vendored folder was removed in the same change; every agent that loaded
`karpathy-guidelines` now loads `coding-discipline`.
