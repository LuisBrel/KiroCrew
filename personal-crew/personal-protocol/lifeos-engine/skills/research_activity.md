# Inspect Redacted Research Activity

- **Category:** research

- **Status:** implemented

## Purpose

Return bounded audit metadata for read-only research attempts without exposing
raw queries, URL paths/query strings, snippets, fetched content, credentials, or
model-facing text.

## Inputs

- optional result limit.

## Output

Canonical request/search/fetch identifiers plus provider, grant, outcome,
hashes, domain/hostname, taint, size, cost, cache, persistence flags, and timing
metadata. Full URLs and raw external content are never returned.

## Authority

A0 inspection only. The skill cannot create or widen a grant, access the
network, fetch a document, register a KCE source, or modify Luis-B.