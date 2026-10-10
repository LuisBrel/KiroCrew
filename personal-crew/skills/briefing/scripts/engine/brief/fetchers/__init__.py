"""Content fetchers: RSS, Hacker News, arXiv, GitHub, YouTube, Reddit.

Every fetched item goes through the quarantine pipeline (SI-1).
Live network calls are behind httpx; tests use recorded fixtures only.

YouTube and Reddit read the providers' own public Atom feeds (no API key, no
cookies). YouTube watch pages are a client-rendered app, so those two sources
are accepted as ``verified_provider_feed`` — membership in the provider's feed
is the evidence, and it is labelled distinctly rather than passed off as a
page-verified claim.
"""
