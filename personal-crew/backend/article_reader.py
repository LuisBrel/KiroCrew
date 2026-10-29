"""Bounded public-web reader for stories already selected into a stored brief."""
from __future__ import annotations

import http.client
import ipaddress
import re
import socket
import ssl
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

from .core import PanelError
from .status import BriefError, brief_detail

MAX_BYTES = 768_000
MAX_BLOCKS = 160
MAX_TEXT = 32_000
TIMEOUT_SECONDS = 15
MAX_REDIRECTS = 5
NOISE_TAGS = {"script", "style", "nav", "header", "footer", "aside", "form", "button", "noscript", "svg"}
BLOCK_TAGS = {"p", "h1", "h2", "h3", "h4", "blockquote", "li"}
READABLE_TYPES = {"text/html", "application/xhtml+xml"}
REDIRECT_STATUSES = {301, 302, 303, 307, 308}


class ReadError(ValueError):
    """The source is unavailable or does not yield safe readable text."""


def _public_target(raw: str) -> tuple[str, str, int, tuple[str, ...]]:
    url = str(raw or "").strip()
    try:
        parsed = urlsplit(url)
    except ValueError as exc:
        raise ReadError("The source address is not valid.") from exc
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ReadError("Only public HTTP(S) source pages can be opened.")
    if parsed.username or parsed.password:
        raise ReadError("Source addresses with credentials are refused.")
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError as exc:
        raise ReadError("The source port is not valid.") from exc
    if port not in (80, 443):
        raise ReadError("Only standard HTTP and HTTPS ports are allowed.")
    host = parsed.hostname.rstrip(".").lower()
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal", ".lan", ".home.arpa")):
        raise ReadError("Private and local source pages are refused.")
    try:
        ascii_host = host.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise ReadError("The source hostname is not valid.") from exc
    try:
        addresses = tuple(dict.fromkeys(
            item[4][0].split("%", 1)[0]
            for item in socket.getaddrinfo(ascii_host, port, type=socket.SOCK_STREAM)
        ))
    except OSError as exc:
        raise ReadError("The source hostname could not be resolved.") from exc
    if not addresses:
        raise ReadError("The source hostname did not resolve.")
    for address in addresses:
        try:
            public = ipaddress.ip_address(address).is_global
        except ValueError:
            public = False
        if not public:
            raise ReadError("Private or non-public source addresses are refused.")
    safe_url = urlunsplit((parsed.scheme, parsed.netloc, parsed.path or "/", parsed.query, ""))
    return safe_url, ascii_host, port, addresses


class _PinnedHTTPConnection(http.client.HTTPConnection):
    """Connect to the address that passed the URL check, not a second DNS answer."""

    def __init__(self, host: str, port: int, address: str, timeout: int):
        super().__init__(host, port, timeout=timeout)
        self._pinned_address = address

    def connect(self):
        self.sock = socket.create_connection(
            (self._pinned_address, self.port), self.timeout, self.source_address,
        )
        if self._tunnel_host:
            self._tunnel()


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    """As above, with TLS verification against the original hostname."""

    def __init__(self, host: str, port: int, address: str, timeout: int, context: ssl.SSLContext):
        super().__init__(host, port, timeout=timeout, context=context)
        self._pinned_address = address

    def connect(self):
        sock = socket.create_connection(
            (self._pinned_address, self.port), self.timeout, self.source_address,
        )
        if self._tunnel_host:
            self._tunnel()
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


def _fetch_once(url: str) -> tuple[str, str, bytes, str | None]:
    safe_url, host, port, addresses = _public_target(url)
    parsed = urlsplit(safe_url)
    context = ssl.create_default_context()
    failure = None
    response = None
    connection = None
    host_header = f"[{host}]" if ":" in host else host
    default_port = 443 if parsed.scheme == "https" else 80
    if port != default_port:
        host_header += f":{port}"
    for address in addresses:
        cls = _PinnedHTTPSConnection if parsed.scheme == "https" else _PinnedHTTPConnection
        extra = (context,) if parsed.scheme == "https" else ()
        connection = cls(host, port, address, TIMEOUT_SECONDS, *extra)
        try:
            connection.request(
                "GET",
                urlunsplit(("", "", parsed.path or "/", parsed.query, "")),
                headers={
                    "Host": host_header,
                    "User-Agent": "KiroCrew-PersonalCrewReader/1.0",
                    "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9",
                    "Accept-Encoding": "identity",
                    "Connection": "close",
                },
            )
            response = connection.getresponse()
            break
        except (OSError, http.client.HTTPException) as exc:
            failure = exc
            connection.close()
    if response is None:
        raise ReadError("The source page could not be reached.") from failure
    try:
        status = response.status
        location = response.getheader("Location")
        content_type_full = response.getheader("Content-Type") or ""
        content_encoding = (response.getheader("Content-Encoding") or "").strip().lower()
        if status not in REDIRECT_STATUSES:
            if not 200 <= status < 300:
                raise ReadError(f"The source returned HTTP {status}.")
            content_type = content_type_full.split(";", 1)[0].strip().lower()
            if content_type not in READABLE_TYPES:
                raise ReadError("The source did not return a readable web page.")
            if content_encoding not in ("", "identity"):
                raise ReadError("The source returned a compressed page the reader does not open.")
            data = response.read(MAX_BYTES + 1)
        else:
            data = b""
    except ReadError:
        raise
    except (OSError, http.client.HTTPException) as exc:
        raise ReadError("The source page could not be reached.") from exc
    finally:
        connection.close()
    if status in REDIRECT_STATUSES:
        if not location:
            raise ReadError("The source redirect did not name a destination.")
        return "", safe_url, b"", urljoin(safe_url, location)
    if len(data) > MAX_BYTES:
        raise ReadError("The source page is too large for the in-app reader.")
    charset = "utf-8"
    match = re.search(r"charset=([A-Za-z0-9._-]+)", content_type_full, re.IGNORECASE)
    if match:
        charset = match.group(1)
    try:
        return data.decode(charset, "replace"), safe_url, data, None
    except LookupError:
        return data.decode("utf-8", "replace"), safe_url, data, None


def _fetch(url: str) -> tuple[str, str, bytes]:
    current = url
    redirects = 0
    while True:
        text, final_url, data, redirect_url = _fetch_once(current)
        if redirect_url is None:
            return text, final_url, data
        redirects += 1
        if redirects > MAX_REDIRECTS:
            raise ReadError("The source redirected too many times.")
        current = _public_target(redirect_url)[0]


class _ReaderParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip_depth = 0
        self.article_depth = 0
        self.main_depth = 0
        self.body_depth = 0
        self.current = None
        self.article_blocks = []
        self.main_blocks = []
        self.body_blocks = []
        self.title_parts = []
        self.in_title = False
        self.byline = ""
        self.published = ""
        self._meta_name = ""
        self._meta_content = ""

    @staticmethod
    def _clean(value: str) -> str:
        return re.sub(r"\s+", " ", value or "").strip()

    def _flush(self):
        if not self.current:
            return
        text = self._clean("".join(self.current["parts"]))
        if len(text) >= 2:
            block = {"type": self.current["type"], "text": text[:4000]}
            if self.article_depth:
                self.article_blocks.append(block)
            elif self.main_depth:
                self.main_blocks.append(block)
            elif self.body_depth:
                self.body_blocks.append(block)
        self.current = None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        values = {str(k).lower(): str(v or "") for k, v in attrs}
        if tag == "meta":
            name = (values.get("name") or values.get("property") or "").lower()
            content = self._clean(values.get("content"))
            if name in {"author", "article:author", "parsely-author"} and content and not self.byline:
                self.byline = content[:240]
            if name in {"article:published_time", "date", "pubdate", "datepublished"} and content and not self.published:
                self.published = content[:80]
        if tag == "title":
            self.in_title = True
        if tag in NOISE_TAGS:
            self.skip_depth += 1
        if self.skip_depth:
            return
        if tag == "article":
            self.article_depth += 1
        elif tag == "main":
            self.main_depth += 1
        elif tag == "body":
            self.body_depth += 1
        elif tag in BLOCK_TAGS:
            self._flush()
            self.current = {"type": "heading" if tag.startswith("h") else "list" if tag == "li" else "paragraph",
                            "parts": []}
        elif tag == "br" and self.current:
            self.current["parts"].append(" ")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in BLOCK_TAGS:
            self._flush()
        if tag == "title":
            self.in_title = False
        if tag in NOISE_TAGS and self.skip_depth:
            self.skip_depth -= 1
            return
        if self.skip_depth:
            return
        if tag == "article" and self.article_depth:
            self.article_depth -= 1
        elif tag == "main" and self.main_depth:
            self.main_depth -= 1
        elif tag == "body" and self.body_depth:
            self.body_depth -= 1

    def handle_data(self, data):
        if self.in_title and not self.skip_depth:
            self.title_parts.append(data)
        if not self.skip_depth and self.current:
            self.current["parts"].append(data)

    def result(self) -> dict:
        self._flush()
        candidates = (self.article_blocks, self.main_blocks, self.body_blocks)
        sizes = [sum(len(item["text"]) for item in blocks) for blocks in candidates]
        priority = self.article_blocks if sizes[0] >= 300 else max(candidates, key=lambda blocks: sum(
            len(item["text"]) for item in blocks
        ))
        blocks = []
        used = 0
        for block in priority:
            if len(blocks) >= MAX_BLOCKS or used >= MAX_TEXT:
                break
            text = block["text"][:min(4000, MAX_TEXT - used)]
            if not text:
                break
            blocks.append({"type": block["type"], "text": text})
            used += len(text)
        return {
            "title": self._clean("".join(self.title_parts))[:300],
            "byline": self.byline,
            "published_at": self.published,
            "blocks": blocks,
            "chars": used,
        }


class ArticleReader:
    def __init__(self, root: Path, fetch=None):
        self.root = root
        self.fetch = fetch or _fetch

    def read(self, rel: str, story_id: str) -> dict:
        try:
            brief = brief_detail(self.root, rel)
        except BriefError as exc:
            raise PanelError("brief_unavailable", str(exc), 404) from None
        story = next((item for item in brief.get("stories", []) if item.get("id") == story_id), None)
        if story is None:
            raise PanelError("story_not_found", "That story is not in the selected brief.", 404)
        source_url = story.get("source_ref")
        if not source_url:
            raise PanelError("source_missing", "This story has no source page to open.", 409)
        try:
            html_text, final_url, data = self.fetch(source_url)
        except ReadError as exc:
            raise PanelError("reader_unavailable", str(exc), 502) from None
        parser = _ReaderParser()
        try:
            parser.feed(html_text)
            parsed = parser.result()
        except Exception as exc:
            raise PanelError("reader_unavailable", "The source page could not be parsed.", 502) from exc
        if not parsed["blocks"]:
            raise PanelError("reader_unavailable", "The page contains no readable article text.", 502)
        return {
            "available": True,
            "source_url": final_url,
            "title": parsed["title"] or story.get("title"),
            "byline": parsed["byline"],
            "published_at": parsed["published_at"] or story.get("published_at"),
            "blocks": parsed["blocks"],
            "chars": parsed["chars"],
            "bytes": len(data),
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }
