---
name: packaging-and-metadata
description: Build the click package: three titles and three thumbnails for YouTube's native test, plus description, chapters and tags. Use once the fine cut exists.
---

# Packaging and metadata

Reference only: the repository's `multi_agents/agents/market/metadata_agent.py`.

## Package

1. **Titles**: three, each under 70 characters, each a different angle on the same hook.
   No claim the video does not support.
2. **Thumbnails**: three image prompts in the look bible's style, rendered by the generation
   operator. Exact text is added in the editorial layer, never asked of an image model.
3. **Test**: YouTube's native test compares up to three titles and thumbnails and picks the
   one with the highest watch time (YouTube Help, read 2026-10-05). Pair them as the test
   will show them.
4. **Description**: the hook, sources (from the fact-check ledger), the generative-tools
   statement and the disclosure line from the disclosure sheet.
5. **Chapters**: from the edit's chapter marks, first at 0:00.
6. **Tags**: 5-15, specific.

The package is part of G7 Publish.
