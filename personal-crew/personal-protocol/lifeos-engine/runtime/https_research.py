"""Reviewed HTTPS-only, read-only research transport.

The transport is deliberately narrow: HTTPS on port 443, no redirects, no
proxy environment, no cookies, no authentication, public DNS addresses only,
and a single DNS resolution whose validated numeric address is pinned for the
TLS connection while certificate verification and SNI use the original host.
"""
from __future__ import annotations

import io
import ipaddress
import re
import socket
import ssl
from dataclasses import dataclass
from typing import Any, BinaryIO, Callable, Iterable, Sequence
from urllib.parse import urlsplit

from .research import (
    BackendResearchResponse,
    ResearchBackend,
    ResearchBudgetExceeded,
    ResearchPolicyError,
    ResearchProviderUnavailable,
    normalize_research_url,
)

MAX_STATUS_LINE = 4096
MAX_HEADER_LINE = 8192
MAX_HEADER_BYTES = 32768
MAX_HEADER_COUNT = 64
MAX_CHUNK_LINE = 128
ALLOWED_CHARSETS = {"utf-8", "utf8", "us-ascii", "ascii", "iso-8859-1", "latin-1"}
ALLOWED_MEDIA_TYPES = {"text/plain", "text/html", "application/json"}
MAX_HTTPS_RESPONSE_BYTES = 26_214_400


class HTTPSResearchError(ResearchProviderUnavailable):
    pass


def _public_ip(value: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    try:
        address = ipaddress.ip_address(value)
    except ValueError as exc:
        raise ResearchPolicyError("DNS returned a malformed address") from exc
    # is_global is deliberately stricter than checking only private/loopback.
    if not address.is_global:
        raise ResearchPolicyError("research DNS resolved to a non-public address")
    return address


def validate_resolved_addresses(values: Iterable[str]) -> tuple[str, ...]:
    addresses=[]
    seen=set()
    for value in values:
        address=_public_ip(str(value))
        normalized=address.compressed
        if normalized not in seen:
            seen.add(normalized); addresses.append(address)
    if not addresses:
        raise ResearchPolicyError("research DNS returned no usable address")
    # Deterministic selection aids audit and testing; all answers were validated.
    addresses.sort(key=lambda item: (item.version, item.packed))
    return tuple(item.compressed for item in addresses)


def resolve_public_addresses(
    host: str,
    *,
    resolver: Callable[..., Sequence[tuple[Any, ...]]] | None = None,
) -> tuple[str, ...]:
    resolve = resolver or socket.getaddrinfo
    try:
        answers = resolve(
            host, 443, family=socket.AF_UNSPEC,
            type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP,
        )
    except (OSError, socket.gaierror) as exc:
        raise HTTPSResearchError("research DNS resolution failed") from exc
    values=[]
    for answer in answers:
        if not isinstance(answer, tuple) or len(answer) < 5:
            raise ResearchPolicyError("research DNS returned a malformed answer")
        sockaddr=answer[4]
        if not isinstance(sockaddr, tuple) or not sockaddr:
            raise ResearchPolicyError("research DNS returned a malformed socket address")
        values.append(str(sockaddr[0]))
    return validate_resolved_addresses(values)


def _readline(stream: BinaryIO, limit: int, label: str) -> bytes:
    line=stream.readline(limit+1)
    if len(line)>limit:
        raise ResearchBudgetExceeded(f"research {label} exceeds its byte limit")
    if not line:
        raise HTTPSResearchError(f"unexpected end of research {label}")
    if not line.endswith(b"\n"):
        raise HTTPSResearchError(f"unterminated research {label}")
    return line


def _read_exact(stream: BinaryIO, length: int) -> bytes:
    remaining=length; parts=[]
    while remaining:
        chunk=stream.read(remaining)
        if not chunk:
            raise HTTPSResearchError("truncated research response body")
        parts.append(chunk); remaining-=len(chunk)
    return b"".join(parts)


def _read_bounded_to_eof(stream: BinaryIO, max_bytes: int) -> bytes:
    parts=[]; total=0
    while True:
        chunk=stream.read(min(65536, max_bytes-total+1))
        if not chunk: break
        total+=len(chunk)
        if total>max_bytes:
            raise ResearchBudgetExceeded("research response exceeds byte budget")
        parts.append(chunk)
    return b"".join(parts)


def _read_chunked(stream: BinaryIO, max_bytes: int) -> bytes:
    parts=[]; total=0
    while True:
        line=_readline(stream,MAX_CHUNK_LINE,"chunk header").strip()
        raw_size=line.split(b";",1)[0].strip()
        if not raw_size or not re.fullmatch(rb"[0-9A-Fa-f]+",raw_size):
            raise HTTPSResearchError("invalid research chunk size")
        size=int(raw_size,16)
        if size==0:
            # Consume bounded trailers. They are ignored and never trusted.
            count=0; total_headers=0
            while True:
                trailer=_readline(stream,MAX_HEADER_LINE,"trailer")
                total_headers+=len(trailer); count+=1
                if total_headers>MAX_HEADER_BYTES or count>MAX_HEADER_COUNT:
                    raise ResearchBudgetExceeded("research trailers exceed limits")
                if trailer in {b"\r\n",b"\n"}: break
                if trailer[:1] in {b" ",b"\t"} or b":" not in trailer:
                    raise HTTPSResearchError("malformed research trailer")
            break
        total+=size
        if total>max_bytes:
            raise ResearchBudgetExceeded("research response exceeds byte budget")
        parts.append(_read_exact(stream,size))
        ending=_read_exact(stream,2)
        if ending!=b"\r\n":
            raise HTTPSResearchError("malformed research chunk terminator")
    return b"".join(parts)


def parse_https_response(
    stream: BinaryIO,
    *,
    max_bytes: int,
    allowed_media_types: Sequence[str] = tuple(ALLOWED_MEDIA_TYPES),
    decode_text: bool = True,
) -> tuple[bytes, str, int]:
    if not 1<=int(max_bytes)<=MAX_HTTPS_RESPONSE_BYTES:
        raise ResearchPolicyError("invalid HTTPS response byte budget")
    status_line=_readline(stream,MAX_STATUS_LINE,"status line").decode("iso-8859-1").strip()
    match=re.fullmatch(r"HTTP/(?:1\.0|1\.1) ([0-9]{3})(?: .*)?",status_line)
    if not match:
        raise HTTPSResearchError("malformed research HTTP status line")
    status=int(match.group(1))
    headers: dict[str,list[str]]={}; count=0; total=0
    while True:
        line=_readline(stream,MAX_HEADER_LINE,"header")
        total+=len(line); count+=1
        if total>MAX_HEADER_BYTES or count>MAX_HEADER_COUNT:
            raise ResearchBudgetExceeded("research response headers exceed limits")
        if line in {b"\r\n",b"\n"}: break
        if line[:1] in {b" ",b"\t"} or b":" not in line:
            raise HTTPSResearchError("malformed research response header")
        name,value=line.split(b":",1)
        try:
            key=name.decode("ascii").strip().lower()
            text=value.decode("iso-8859-1").strip()
        except UnicodeError as exc:
            raise HTTPSResearchError("invalid research response header encoding") from exc
        if not re.fullmatch(r"[a-z0-9!#$%&'*+.^_`|~-]+",key):
            raise HTTPSResearchError("invalid research response header name")
        if any(ord(ch)<32 and ch!="\t" for ch in text):
            raise HTTPSResearchError("invalid research response header value")
        headers.setdefault(key,[]).append(text)
    if 300<=status<=399:
        raise ResearchPolicyError("research redirects are disabled")
    if status!=200:
        raise HTTPSResearchError("research provider returned a non-success status")
    if "content-encoding" in headers:
        enc=",".join(headers["content-encoding"]).strip().lower()
        if enc not in {"", "identity"}:
            raise ResearchPolicyError("compressed research responses are disabled")
    content_types=headers.get("content-type",["text/plain"])
    if len(content_types)!=1:
        raise HTTPSResearchError("ambiguous research content type")
    pieces=[piece.strip() for piece in content_types[0].split(";")]
    media_type=pieces[0].lower()
    if media_type not in set(allowed_media_types):
        raise ResearchPolicyError("research media type is not allowed")
    charset="utf-8"
    for parameter in pieces[1:]:
        if parameter.lower().startswith("charset="):
            charset=parameter.split("=",1)[1].strip().strip('"').lower()
    if charset not in ALLOWED_CHARSETS:
        raise ResearchPolicyError("research response charset is not allowed")
    lengths=headers.get("content-length",[])
    if lengths:
        try:
            parsed_lengths={int(value) for value in lengths}
        except ValueError as exc:
            raise HTTPSResearchError("invalid research content length") from exc
        if len(parsed_lengths)!=1:
            raise HTTPSResearchError("conflicting research content lengths")
        length=parsed_lengths.pop()
        if length<0 or length>max_bytes:
            raise ResearchBudgetExceeded("research response exceeds byte budget")
    else:
        length=None
    transfer=",".join(headers.get("transfer-encoding",[])).strip().lower()
    if transfer and transfer!="chunked":
        raise ResearchPolicyError("unsupported research transfer encoding")
    if transfer and length is not None:
        raise HTTPSResearchError("ambiguous research response framing")
    if transfer=="chunked":
        body=_read_chunked(stream,max_bytes)
    elif length is not None:
        body=_read_exact(stream,length)
    else:
        body=_read_bounded_to_eof(stream,max_bytes)
    if not decode_text:
        return body, media_type, status
    try:
        text=body.decode(charset)
    except UnicodeDecodeError as exc:
        raise HTTPSResearchError("research response text decoding failed") from exc
    return text.replace("\x00","").encode("utf-8"), media_type, status


class HTTPSReadOnlyBackend(ResearchBackend):
    """Public-address-pinned HTTPS GET backend; disabled unless runtime-enabled."""

    def __init__(
        self,
        *,
        resolver: Callable[..., Sequence[tuple[Any, ...]]] | None = None,
        timeout_seconds: float = 10.0,
        ssl_context: ssl.SSLContext | None = None,
        allowed_media_types: Sequence[str] = tuple(ALLOWED_MEDIA_TYPES),
        decode_text: bool = True,
    ) -> None:
        if not 0.1<=float(timeout_seconds)<=30.0:
            raise ValueError("HTTPS research timeout is outside safe bounds")
        self.resolver=resolver
        self.timeout_seconds=float(timeout_seconds)
        self.allowed_media_types=tuple(str(item).lower() for item in allowed_media_types)
        if not self.allowed_media_types:
            raise ValueError("HTTPS research requires at least one allowed media type")
        self.decode_text=bool(decode_text)
        context=ssl_context or ssl.create_default_context()
        context.check_hostname=True
        context.verify_mode=ssl.CERT_REQUIRED
        if hasattr(ssl,"TLSVersion"):
            context.minimum_version=ssl.TLSVersion.TLSv1_2
        self.ssl_context=context

    def _fetch_pinned(
        self, *, host: str, address: str, target: str, max_bytes: int,
    ) -> tuple[bytes,str,int]:
        parsed=ipaddress.ip_address(address)
        family=socket.AF_INET6 if parsed.version==6 else socket.AF_INET
        raw=socket.socket(family,socket.SOCK_STREAM,socket.IPPROTO_TCP)
        raw.settimeout(self.timeout_seconds)
        try:
            destination=(address,443,0,0) if parsed.version==6 else (address,443)
            raw.connect(destination)
            tls=self.ssl_context.wrap_socket(raw,server_hostname=host)
            raw=None
            try:
                request=(
                    f"GET {target} HTTP/1.1\r\n"
                    f"Host: {host}\r\n"
                    "User-Agent: Protocol-Research/1.0\r\n"
                    f"Accept: {', '.join(self.allowed_media_types)}\r\n"
                    "Accept-Encoding: identity\r\n"
                    "Connection: close\r\n\r\n"
                ).encode("ascii")
                tls.sendall(request)
                with tls.makefile("rb") as stream:
                    return parse_https_response(
                        stream,
                        max_bytes=max_bytes,
                        allowed_media_types=self.allowed_media_types,
                        decode_text=self.decode_text,
                    )
            finally:
                tls.close()
        except (ResearchPolicyError,ResearchBudgetExceeded,HTTPSResearchError):
            raise
        except (OSError,ssl.SSLError) as exc:
            raise HTTPSResearchError("HTTPS research transport failed") from exc
        finally:
            if raw is not None: raw.close()

    def fetch(self, canonical_url: str, *, max_bytes: int) -> BackendResearchResponse:
        canonical,host=normalize_research_url(canonical_url)
        parsed=urlsplit(canonical)
        target=parsed.path or "/"
        if parsed.query: target+="?"+parsed.query
        addresses=resolve_public_addresses(host,resolver=self.resolver)
        # One validated address is selected and passed numerically to the socket;
        # no second DNS lookup occurs in the transport.
        content,media_type,status=self._fetch_pinned(
            host=host,address=addresses[0],target=target,max_bytes=max_bytes,
        )
        return BackendResearchResponse(
            content=content,media_type=media_type,final_url=canonical,
            trust_class="untrusted",source_type="web_document",
            status_code=status,cost_usd=0.0,
        )


__all__=[
    "HTTPSReadOnlyBackend","HTTPSResearchError","parse_https_response",
    "resolve_public_addresses","validate_resolved_addresses",
]
