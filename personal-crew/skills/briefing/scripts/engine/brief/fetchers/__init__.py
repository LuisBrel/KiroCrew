"""Content fetchers: RSS, Hacker News, arXiv, GitHub, YouTube, Reddit.

Every fetched item goes through the quarantine pipeline (SI-1).
Live network calls are behind httpx; tests use recorded fixtures only.

YouTube reads use Ego Lite through Laya and are limited to visible rows from the
verified current browser page. No YouTube API, feed, direct scraper or caption
downloader fallback exists. Reddit still reads the provider's own public feed.
"""
