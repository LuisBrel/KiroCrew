"""Content fetchers: RSS, Hacker News, arXiv, GitHub, YouTube, Reddit.

Every fetched item goes through the quarantine pipeline (SI-1).
Live network calls are behind httpx; tests use recorded fixtures only.

YouTube reads the Data API through the existing read-only ``gapi`` grant (its
public Atom feed stays the fallback — YouTube's feed endpoint has answered 404
to every channel since 2026-10-13); Reddit still reads the provider's own
public Atom feed. YouTube watch pages are a client-rendered app, so both
sources are accepted as ``verified_provider_feed`` — membership in the
provider's feed is the evidence, and it is labelled distinctly rather than
passed off as a page-verified claim.
"""
