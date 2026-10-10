"""Reviewed, disabled-by-default OpenAI Responses structured-output backend.

The transport is intentionally narrow.  It supports one exact HTTPS endpoint,
no redirects, no proxy environment, no cookies, no tools, no streaming, no
background mode, no conversation continuation, and no provider-side response
storage.  Model output remains proposal data and is validated again by the
provider-neutral LifeOS gateway before reaching deterministic services.
"""
from __future__ import annotations

import email.utils
import ipaddress
import json
import re
import socket
import ssl
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, BinaryIO, Callable, Iterable, Mapping, Sequence
from urllib.parse import urlsplit

from .model_provider import (
    BackendResponse,
    ModelBackend,
    ModelBudgetError,
    ModelProtocolError,
    ModelRefusalError,
    ModelRequest,
    ProviderPolicyError,
    ProviderUnavailable,
    RetryableModelError,
)

OPENAI_RESPONSES_ENDPOINT = "https://api.openai.com/v1/responses"
MAX_STATUS_LINE = 4096
MAX_HEADER_LINE = 8192
MAX_HEADER_BYTES = 32768
MAX_HEADER_COUNT = 64
MAX_CHUNK_LINE = 128
MAX_ERROR_BODY_BYTES = 262_144
MAX_RETRY_AFTER_SECONDS = 30.0


class LiveModelTransportError(ProviderUnavailable):
    pass


@dataclass(frozen=True)
class HTTPSJSONResponse:
    status_code: int
    headers: Mapping[str, str]
    body: bytes


@dataclass(frozen=True)
class OpenAIResponsesPolicy:
    provider_id: str
    model_id: str
    endpoint: str
    allowed_contracts: tuple[str, ...]
    pricing_verified_at: str
    max_response_bytes: int = 2 * 1024 * 1024
    safety_identifier: str | None = None

    def __post_init__(self) -> None:
        if self.provider_id != "openai_responses":
            raise ProviderPolicyError("unsupported reviewed live-model provider")
        if not self.model_id or self.model_id == "deployment-required":
            raise ProviderPolicyError("live model identifier must be deployment supplied")
        normalize_openai_endpoint(self.endpoint)
        if not self.allowed_contracts or len(set(self.allowed_contracts)) != len(
            self.allowed_contracts
        ):
            raise ProviderPolicyError("live-model contract allow-list is invalid")
        if not 1024 <= int(self.max_response_bytes) <= 10_485_760:
            raise ProviderPolicyError("live-model response byte limit is outside safe bounds")
        try:
            reviewed = datetime.fromisoformat(
                str(self.pricing_verified_at).replace("Z", "+00:00")
            )
        except Exception as exc:
            raise ProviderPolicyError("invalid live-model pricing verification timestamp") from exc
        if reviewed.tzinfo is None:
            reviewed = reviewed.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        age = (now - reviewed.astimezone(timezone.utc)).total_seconds()
        if age < -300:
            raise ProviderPolicyError("live-model pricing verification is future dated")
        if age > 90 * 86400:
            raise ProviderPolicyError("live-model pricing verification is stale")
        if self.safety_identifier is not None and not re.fullmatch(
            r"[0-9a-f]{64}", self.safety_identifier
        ):
            raise ProviderPolicyError(
                "safety_identifier must be a deployment-owned SHA-256 value"
            )


def normalize_openai_endpoint(value: str) -> tuple[str, str, str]:
    raw = str(value).strip()
    try:
        parsed = urlsplit(raw)
    except ValueError as exc:
        raise ProviderPolicyError("invalid live-model endpoint") from exc
    if parsed.scheme.lower() != "https":
        raise ProviderPolicyError("live-model endpoint must use HTTPS")
    if parsed.username is not None or parsed.password is not None:
        raise ProviderPolicyError("userinfo is forbidden in live-model endpoints")
    if parsed.query or parsed.fragment:
        raise ProviderPolicyError("query strings and fragments are forbidden in endpoints")
    if parsed.hostname != "api.openai.com":
        raise ProviderPolicyError("live-model endpoint is outside the reviewed allow-list")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ProviderPolicyError("invalid live-model endpoint port") from exc
    if port not in {None, 443}:
        raise ProviderPolicyError("only the default HTTPS port is allowed")
    if parsed.path != "/v1/responses":
        raise ProviderPolicyError("live-model endpoint path is not reviewed")
    canonical = OPENAI_RESPONSES_ENDPOINT
    if raw != canonical:
        raise ProviderPolicyError("live-model endpoint must match the reviewed canonical URL")
    return canonical, "api.openai.com", "/v1/responses"


def _public_ip(value: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    try:
        address = ipaddress.ip_address(value)
    except ValueError as exc:
        raise ProviderPolicyError("live-model DNS returned a malformed address") from exc
    if not address.is_global:
        raise ProviderPolicyError("live-model DNS resolved to a non-public address")
    return address


def validate_resolved_addresses(values: Iterable[str]) -> tuple[str, ...]:
    addresses: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = []
    seen: set[str] = set()
    for value in values:
        address = _public_ip(str(value))
        normalized = address.compressed
        if normalized not in seen:
            seen.add(normalized)
            addresses.append(address)
    if not addresses:
        raise ProviderPolicyError("live-model DNS returned no usable address")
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
            host,
            443,
            family=socket.AF_UNSPEC,
            type=socket.SOCK_STREAM,
            proto=socket.IPPROTO_TCP,
        )
    except (OSError, socket.gaierror) as exc:
        raise LiveModelTransportError("live-model DNS resolution failed") from exc
    values = []
    for answer in answers:
        if not isinstance(answer, tuple) or len(answer) < 5:
            raise ProviderPolicyError("live-model DNS returned a malformed answer")
        sockaddr = answer[4]
        if not isinstance(sockaddr, tuple) or not sockaddr:
            raise ProviderPolicyError("live-model DNS returned a malformed socket address")
        values.append(str(sockaddr[0]))
    return validate_resolved_addresses(values)


def _readline(stream: BinaryIO, limit: int, label: str) -> bytes:
    line = stream.readline(limit + 1)
    if len(line) > limit:
        raise ModelBudgetError(f"live-model {label} exceeds its byte limit")
    if not line:
        raise LiveModelTransportError(f"unexpected end of live-model {label}")
    if not line.endswith(b"\n"):
        raise LiveModelTransportError(f"unterminated live-model {label}")
    return line


def _read_exact(stream: BinaryIO, length: int) -> bytes:
    remaining = length
    parts = []
    while remaining:
        chunk = stream.read(remaining)
        if not chunk:
            raise LiveModelTransportError("truncated live-model response body")
        parts.append(chunk)
        remaining -= len(chunk)
    return b"".join(parts)


def _read_bounded_to_eof(stream: BinaryIO, max_bytes: int) -> bytes:
    parts = []
    total = 0
    while True:
        chunk = stream.read(min(65_536, max_bytes - total + 1))
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise ModelBudgetError("live-model response exceeds byte budget")
        parts.append(chunk)
    return b"".join(parts)


def _read_chunked(stream: BinaryIO, max_bytes: int) -> bytes:
    parts = []
    total = 0
    while True:
        line = _readline(stream, MAX_CHUNK_LINE, "chunk header").strip()
        raw_size = line.split(b";", 1)[0].strip()
        if not raw_size or not re.fullmatch(rb"[0-9A-Fa-f]+", raw_size):
            raise LiveModelTransportError("invalid live-model chunk size")
        size = int(raw_size, 16)
        if size == 0:
            count = 0
            total_headers = 0
            while True:
                trailer = _readline(stream, MAX_HEADER_LINE, "trailer")
                total_headers += len(trailer)
                count += 1
                if total_headers > MAX_HEADER_BYTES or count > MAX_HEADER_COUNT:
                    raise ModelBudgetError("live-model trailers exceed limits")
                if trailer in {b"\r\n", b"\n"}:
                    break
                if trailer[:1] in {b" ", b"\t"} or b":" not in trailer:
                    raise LiveModelTransportError("malformed live-model trailer")
            break
        total += size
        if total > max_bytes:
            raise ModelBudgetError("live-model response exceeds byte budget")
        parts.append(_read_exact(stream, size))
        if _read_exact(stream, 2) != b"\r\n":
            raise LiveModelTransportError("malformed live-model chunk terminator")
    return b"".join(parts)


def parse_https_json_response(
    stream: BinaryIO,
    *,
    max_bytes: int,
) -> HTTPSJSONResponse:
    if not 1024 <= int(max_bytes) <= 10_485_760:
        raise ProviderPolicyError("invalid live-model response byte budget")
    status_line = _readline(stream, MAX_STATUS_LINE, "status line").decode(
        "iso-8859-1"
    ).strip()
    match = re.fullmatch(r"HTTP/(?:1\.0|1\.1) ([0-9]{3})(?: .*)?", status_line)
    if not match:
        raise LiveModelTransportError("malformed live-model HTTP status line")
    status = int(match.group(1))
    headers: dict[str, list[str]] = {}
    count = 0
    total = 0
    while True:
        line = _readline(stream, MAX_HEADER_LINE, "header")
        total += len(line)
        count += 1
        if total > MAX_HEADER_BYTES or count > MAX_HEADER_COUNT:
            raise ModelBudgetError("live-model response headers exceed limits")
        if line in {b"\r\n", b"\n"}:
            break
        if line[:1] in {b" ", b"\t"} or b":" not in line:
            raise LiveModelTransportError("malformed live-model response header")
        name, value = line.split(b":", 1)
        try:
            key = name.decode("ascii").strip().lower()
            text = value.decode("iso-8859-1").strip()
        except UnicodeError as exc:
            raise LiveModelTransportError("invalid live-model header encoding") from exc
        if not re.fullmatch(r"[a-z0-9!#$%&'*+.^_`|~-]+", key):
            raise LiveModelTransportError("invalid live-model header name")
        if any(ord(ch) < 32 and ch != "\t" for ch in text):
            raise LiveModelTransportError("invalid live-model header value")
        headers.setdefault(key, []).append(text)
    if 300 <= status <= 399:
        raise ProviderPolicyError("live-model redirects are disabled")
    encodings = headers.get("content-encoding", [])
    if encodings and ",".join(encodings).strip().lower() not in {"", "identity"}:
        raise ProviderPolicyError("compressed live-model responses are disabled")
    content_types = headers.get("content-type", [])
    if len(content_types) != 1:
        raise LiveModelTransportError("live-model response requires one content type")
    media_type = content_types[0].split(";", 1)[0].strip().lower()
    if media_type != "application/json":
        raise ProviderPolicyError("live-model response must be application/json")
    lengths = headers.get("content-length", [])
    length: int | None
    if lengths:
        try:
            parsed_lengths = {int(value) for value in lengths}
        except ValueError as exc:
            raise LiveModelTransportError("invalid live-model content length") from exc
        if len(parsed_lengths) != 1:
            raise LiveModelTransportError("conflicting live-model content lengths")
        length = parsed_lengths.pop()
        if length < 0 or length > max_bytes:
            raise ModelBudgetError("live-model response exceeds byte budget")
    else:
        length = None
    transfer = ",".join(headers.get("transfer-encoding", [])).strip().lower()
    if transfer and transfer != "chunked":
        raise ProviderPolicyError("unsupported live-model transfer encoding")
    if transfer and length is not None:
        raise LiveModelTransportError("ambiguous live-model response framing")
    if transfer == "chunked":
        body = _read_chunked(stream, max_bytes)
    elif length is not None:
        body = _read_exact(stream, length)
    else:
        body = _read_bounded_to_eof(stream, max_bytes)
    flat_headers = {}
    for key, values in headers.items():
        if key in {"x-request-id", "retry-after", "content-type", "content-length"}:
            if len(values) != 1:
                raise LiveModelTransportError(f"ambiguous live-model {key} header")
            flat_headers[key] = values[0]
    return HTTPSJSONResponse(status_code=status, headers=flat_headers, body=body)


class PinnedHTTPSJSONTransport:
    """Public-address-pinned HTTPS POST transport for one reviewed endpoint."""

    def __init__(
        self,
        *,
        resolver: Callable[..., Sequence[tuple[Any, ...]]] | None = None,
        ssl_context: ssl.SSLContext | None = None,
    ) -> None:
        self.resolver = resolver
        context = ssl_context or ssl.create_default_context()
        context.check_hostname = True
        context.verify_mode = ssl.CERT_REQUIRED
        if hasattr(ssl, "TLSVersion"):
            context.minimum_version = ssl.TLSVersion.TLSv1_2
        self.ssl_context = context

    def post_json(
        self,
        endpoint: str,
        *,
        headers: Mapping[str, str],
        body: bytes,
        timeout_seconds: float,
        max_response_bytes: int,
    ) -> HTTPSJSONResponse:
        _canonical, host, target = normalize_openai_endpoint(endpoint)
        if not 0.1 <= float(timeout_seconds) <= 120.0:
            raise ProviderPolicyError("live-model timeout is outside safe bounds")
        if len(body) > 2 * 1024 * 1024:
            raise ModelBudgetError("live-model request body exceeds byte budget")
        addresses = resolve_public_addresses(host, resolver=self.resolver)
        address = addresses[0]
        parsed = ipaddress.ip_address(address)
        family = socket.AF_INET6 if parsed.version == 6 else socket.AF_INET
        raw = socket.socket(family, socket.SOCK_STREAM, socket.IPPROTO_TCP)
        raw.settimeout(float(timeout_seconds))
        try:
            destination = (address, 443, 0, 0) if parsed.version == 6 else (address, 443)
            raw.connect(destination)
            tls = self.ssl_context.wrap_socket(raw, server_hostname=host)
            raw = None
            try:
                header_lines = [
                    f"POST {target} HTTP/1.1",
                    f"Host: {host}",
                ]
                forbidden = {"host", "content-length", "connection", "accept-encoding"}
                for name, value in headers.items():
                    lower = str(name).lower()
                    if lower in forbidden:
                        raise ProviderPolicyError("live-model transport received a forbidden header")
                    if not re.fullmatch(r"[A-Za-z0-9-]+", str(name)):
                        raise ProviderPolicyError("invalid live-model request header name")
                    text = str(value)
                    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
                        raise ProviderPolicyError("invalid live-model request header value")
                    header_lines.append(f"{name}: {text}")
                header_lines.extend(
                    [
                        "Accept-Encoding: identity",
                        "Connection: close",
                        f"Content-Length: {len(body)}",
                        "",
                        "",
                    ]
                )
                request = "\r\n".join(header_lines).encode("ascii") + body
                tls.sendall(request)
                with tls.makefile("rb") as stream:
                    return parse_https_json_response(
                        stream, max_bytes=int(max_response_bytes)
                    )
            finally:
                tls.close()
        except (
            ModelBudgetError,
            ProviderPolicyError,
            LiveModelTransportError,
        ):
            raise
        except (OSError, ssl.SSLError) as exc:
            raise LiveModelTransportError("live-model HTTPS transport failed") from exc
        finally:
            if raw is not None:
                raw.close()


def _parse_retry_after(value: str | None) -> float | None:
    if not value:
        return None
    text = str(value).strip()
    try:
        seconds = float(text)
    except ValueError:
        try:
            parsed = email.utils.parsedate_to_datetime(text)
        except Exception:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        seconds = (parsed.astimezone(timezone.utc) - datetime.now(timezone.utc)).total_seconds()
    return max(0.0, min(MAX_RETRY_AFTER_SECONDS, seconds))


def _safe_error_identity(body: bytes) -> tuple[str | None, str | None]:
    if len(body) > MAX_ERROR_BODY_BYTES:
        return None, None
    try:
        parsed = json.loads(body.decode("utf-8"))
    except Exception:
        return None, None
    error = parsed.get("error") if isinstance(parsed, dict) else None
    if not isinstance(error, dict):
        return None, None
    error_type = error.get("type")
    code = error.get("code")
    safe = re.compile(r"^[A-Za-z0-9_.:-]{1,120}$")
    return (
        str(error_type) if isinstance(error_type, str) and safe.fullmatch(error_type) else None,
        str(code) if isinstance(code, str) and safe.fullmatch(code) else None,
    )


def _classify_http_error(response: HTTPSJSONResponse) -> None:
    status = int(response.status_code)
    error_type, code = _safe_error_identity(response.body)
    identity = code or error_type or f"http_{status}"
    spend_codes = {
        "credit_balance_exhausted",
        "organization_spend_limit_exceeded",
        "project_spend_limit_exceeded",
        "organization_usage_limit_exceeded",
        "insufficient_quota",
        "billing_hard_limit_reached",
    }
    if status == 429 and identity not in spend_codes:
        raise RetryableModelError(
            "live-model provider rate limited the request",
            retry_after_seconds=_parse_retry_after(response.headers.get("retry-after")),
        )
    if status in {408, 409, 500, 502, 503, 504}:
        raise RetryableModelError(
            "live-model provider is temporarily unavailable",
            retry_after_seconds=_parse_retry_after(response.headers.get("retry-after")),
        )
    if status in {401, 403} or identity in spend_codes:
        raise ProviderPolicyError(f"live-model provider rejected deployment authorization: {identity}")
    if status in {400, 404, 405, 413, 415, 422}:
        raise ModelProtocolError(f"live-model request was rejected: {identity}")
    raise ProviderUnavailable(f"live-model provider returned HTTP {status}")


def _json_object(body: bytes) -> dict[str, Any]:
    try:
        parsed = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ModelProtocolError("live-model response is not valid JSON") from exc
    if not isinstance(parsed, dict):
        raise ModelProtocolError("live-model response root must be an object")
    return parsed


def _extract_output(response: Mapping[str, Any]) -> tuple[str, int, int, str | None, str | None]:
    error_object = response.get("error")
    if error_object is not None and error_object != {}:
        raise ModelProtocolError("live-model response contains an error object")
    status = response.get("status")
    if status == "incomplete":
        details = response.get("incomplete_details")
        reason = details.get("reason") if isinstance(details, dict) else None
        if reason == "max_output_tokens":
            raise ModelBudgetError("live-model response was truncated by output budget")
        if reason == "content_filter":
            raise ModelRefusalError("live-model response was blocked by a safety filter")
        raise ModelProtocolError("live-model response is incomplete")
    if status != "completed":
        raise ModelProtocolError("live-model response did not complete")
    outputs = response.get("output")
    if not isinstance(outputs, list) or len(outputs) != 1:
        raise ModelProtocolError("live-model response must contain exactly one output message")
    message = outputs[0]
    if not isinstance(message, dict) or message.get("type") != "message":
        raise ModelProtocolError("live-model tool or non-message output is forbidden")
    if message.get("role") != "assistant":
        raise ModelProtocolError("live-model output role is invalid")
    content = message.get("content")
    if not isinstance(content, list) or not content:
        raise ModelProtocolError("live-model message content is missing")
    output_texts: list[str] = []
    for item in content:
        if not isinstance(item, dict):
            raise ModelProtocolError("live-model content item is malformed")
        item_type = item.get("type")
        if item_type == "refusal":
            raise ModelRefusalError("live-model provider refused the request")
        if item_type != "output_text":
            raise ModelProtocolError("live-model returned a forbidden content item")
        text = item.get("text")
        if not isinstance(text, str) or not text:
            raise ModelProtocolError("live-model output text is empty")
        output_texts.append(text)
    if len(output_texts) != 1:
        raise ModelProtocolError("live-model response must contain one output_text item")
    usage = response.get("usage")
    if not isinstance(usage, dict):
        raise ModelProtocolError("live-model usage metadata is missing")
    try:
        input_tokens = int(usage["input_tokens"])
        output_tokens = int(usage["output_tokens"])
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ModelProtocolError("live-model usage metadata is invalid") from exc
    if input_tokens < 0 or output_tokens < 0:
        raise ModelProtocolError("live-model usage cannot be negative")
    response_id = response.get("id")
    message_id = message.get("id")
    safe_id = re.compile(r"^[A-Za-z0-9_.:-]{1,200}$")
    return (
        output_texts[0],
        input_tokens,
        output_tokens,
        str(response_id) if isinstance(response_id, str) and safe_id.fullmatch(response_id) else None,
        str(message_id) if isinstance(message_id, str) and safe_id.fullmatch(message_id) else None,
    )


class OpenAIResponsesBackend(ModelBackend):
    """Strict Responses API backend.  It has no canonical write authority."""

    def __init__(
        self,
        policy: OpenAIResponsesPolicy,
        *,
        transport: Any | None = None,
    ) -> None:
        self.policy = policy
        self.transport = transport or PinnedHTTPSJSONTransport()

    def generate(self, request: ModelRequest, *, secret: str | None) -> BackendResponse:
        if not secret:
            raise ProviderPolicyError("live-model credential is unavailable")
        if request.contract not in set(self.policy.allowed_contracts):
            raise ProviderPolicyError("model contract is outside the deployment allow-list")
        if not isinstance(request.output_schema, Mapping):
            raise ModelProtocolError("live-model request lacks a strict output schema")
        client_request_id = request.client_request_id or str(uuid.uuid4())
        if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,512}", client_request_id):
            raise ProviderPolicyError("invalid live-model client request identifier")
        context_text = json.dumps(
            dict(request.context),
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        body: dict[str, Any] = {
            "model": self.policy.model_id,
            "instructions": request.prompt,
            "input": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": context_text,
                        }
                    ],
                }
            ],
            "max_output_tokens": int(request.max_output_tokens),
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": request.contract,
                    "strict": True,
                    "schema": dict(request.output_schema),
                }
            },
            "store": False,
            "stream": False,
            "background": False,
        }
        if self.policy.safety_identifier:
            body["safety_identifier"] = self.policy.safety_identifier
        encoded = json.dumps(
            body,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        response = self.transport.post_json(
            self.policy.endpoint,
            headers={
                "Authorization": f"Bearer {secret}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "LifeOS-Luis-B/0.11",
                "X-Client-Request-Id": client_request_id,
            },
            body=encoded,
            timeout_seconds=float(request.timeout_seconds),
            max_response_bytes=int(self.policy.max_response_bytes),
        )
        if not isinstance(response, HTTPSJSONResponse):
            raise ModelProtocolError("live-model transport returned an invalid response")
        if response.status_code < 200 or response.status_code >= 300:
            _classify_http_error(response)
        parsed = _json_object(response.body)
        output_text, input_tokens, output_tokens, response_id, message_id = _extract_output(parsed)
        provider_request_id = response.headers.get("x-request-id")
        if provider_request_id and not re.fullmatch(
            r"[A-Za-z0-9_.:-]{1,200}", provider_request_id
        ):
            provider_request_id = None
        return BackendResponse(
            payload=output_text,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=None,
            client_request_id=client_request_id,
            provider_request_id=provider_request_id,
            provider_response_id=response_id,
            provider_message_id=message_id,
            provider_status="completed",
        )


__all__ = [
    "HTTPSJSONResponse",
    "LiveModelTransportError",
    "OpenAIResponsesBackend",
    "OpenAIResponsesPolicy",
    "PinnedHTTPSJSONTransport",
    "normalize_openai_endpoint",
    "parse_https_json_response",
    "resolve_public_addresses",
    "validate_resolved_addresses",
]
