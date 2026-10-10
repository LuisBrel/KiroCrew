"""Learning Hub content backends.

Narration, a two-voice podcast, image explainers (a Pruna-optimised Qwen-Image
checkpoint), narrated slides and "explain it differently" variants, all local.
``content.api`` is the only surface routes and MCP tools call (frozen F6).
Importing this package loads nothing else, so ``import content.api`` stays cheap.
"""
