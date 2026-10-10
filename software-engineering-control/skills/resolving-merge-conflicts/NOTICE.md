# Notice: resolving-merge-conflicts

Derived from mattpocock/skills (https://github.com/mattpocock/skills), MIT licence.

- Original upstream path: `skills/engineering/resolving-merge-conflicts` (verified present at the base commit on 2026-10-08; upstream deleted this skill in v1.3.0 (absent from `skills/engineering/` at v1.3.0 and v1.3.1, and not moved to `skills/deprecated/` at v1.3.1)).
- Base: commit 3cca18b368ae95cdbdebbff572ccafa662551015 (the merge of PR #1025; it is NOT tag v1.2.3, which peels to 6acc160e4e0cd062dbbbd7a1b26ae92855edf07e).
- Reviewed against v1.3.1 (24fe0ef7737efae15c87225755e9f6f5965e4888) on 2026-10-08.
- Maintained in this app from 2026-10-08; not refreshed from upstream automatically.
- Upstream copyright: Copyright (c) 2026 Matt Pocock.

## Local changes

- Locally maintained derivative since 2026-09-24: the agents repository rewrote
  routing, dependencies, safety, evidence and approval contracts and kept some
  upstream reference templates. The per-file delta against upstream is **not
  recorded**; the detailed import record is the agents repository's git history
  at `c9e726aeb86e709033b5483028b2f64c85cc30c5`.
- Added `LICENSE` and this `UPSTREAM.md` (2026-10-01).
- 2026-10-08: converted to a native skill maintained in this app. The upstream
  `UPSTREAM.md` and `LICENSE` files were replaced by this `NOTICE.md`, which
  carries the upstream licence text verbatim below.
- 2026-10-08: upstream deleted this skill in v1.3.0, so there is no newer upstream to review against. Kept as-is as a native skill.
- Local `SKILL.md` already differs from upstream's base version: upstream said "Always resolve; never `--abort`" and "Stage everything and commit"; the local version preserves unknown work, treats continue/abort as explicit decisions, and stages only the exact resolved files or hunks.

## Upstream licence

MIT License

Copyright (c) 2026 Matt Pocock

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
