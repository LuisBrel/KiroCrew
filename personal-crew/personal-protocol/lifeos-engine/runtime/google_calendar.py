"""Reviewed Google Calendar v3 GET-only transport.

Only calendar-list and event-list endpoints are implemented. OAuth acquisition,
refresh tokens, mutation endpoints, redirects, proxies, cookies, compression,
streaming and persistent provider payloads are deliberately absent.
"""
from __future__ import annotations

import ipaddress
import json
import socket
import ssl
from typing import Any, BinaryIO, Callable, Mapping, Sequence
from urllib.parse import quote, urlencode

from .calendar_connector import (
    BackendCalendar,
    BackendCalendarResponse,
    BackendEvent,
    BackendEventResponse,
    CalendarBackend,
    CalendarBudgetExceeded,
    CalendarIntegrityError,
    CalendarPolicyError,
    CalendarProviderUnavailable,
)
from .https_research import parse_https_response, resolve_public_addresses
from .research import ResearchBudgetExceeded, ResearchPolicyError, ResearchProviderUnavailable


GOOGLE_CALENDAR_HOST = "www.googleapis.com"
GOOGLE_CALENDAR_LIST_PATH = "/calendar/v3/users/me/calendarList"
GOOGLE_CALENDAR_EVENTS_PREFIX = "/calendar/v3/calendars/"


class GoogleCalendarTransportError(CalendarProviderUnavailable):
    pass


def _bounded_string(value: Any, *, maximum: int, field: str) -> str | None:
    if value is None:
        return None
    text = str(value).replace("\x00", "").strip()
    if len(text) > maximum:
        raise CalendarIntegrityError(f"Google Calendar {field} exceeds its limit")
    return text or None


def _bool(value: Any, default: bool = False) -> bool:
    return bool(value) if value is not None else default


class GoogleCalendarReadOnlyBackend(CalendarBackend):
    """Public-address-pinned, hostname-verified, GET-only backend."""

    def __init__(
        self,
        *,
        resolver: Callable[..., Sequence[tuple[Any, ...]]] | None = None,
        timeout_seconds: float = 10.0,
        ssl_context: ssl.SSLContext | None = None,
        requester: Callable[..., Mapping[str, Any] | bytes | str] | None = None,
    ) -> None:
        if not 0.1 <= float(timeout_seconds) <= 30.0:
            raise ValueError("Google Calendar timeout is outside safe bounds")
        self.resolver = resolver
        self.timeout_seconds = float(timeout_seconds)
        self.requester = requester
        context = ssl_context or ssl.create_default_context()
        context.check_hostname = True
        context.verify_mode = ssl.CERT_REQUIRED
        if hasattr(ssl, "TLSVersion"):
            context.minimum_version = ssl.TLSVersion.TLSv1_2
        self.ssl_context = context

    @staticmethod
    def _token(value: str | None) -> str:
        if value is None:
            raise CalendarProviderUnavailable("Google Calendar access token is unavailable")
        token = str(value)
        if any(ch in token for ch in "\r\n") or not 16 <= len(token) <= 8192:
            raise CalendarPolicyError("Google Calendar access token is malformed")
        return token

    def _request_pinned(
        self,
        *,
        host: str,
        address: str,
        target: str,
        token: str,
        max_bytes: int,
    ) -> bytes:
        parsed = ipaddress.ip_address(address)
        family = socket.AF_INET6 if parsed.version == 6 else socket.AF_INET
        raw = socket.socket(family, socket.SOCK_STREAM, socket.IPPROTO_TCP)
        raw.settimeout(self.timeout_seconds)
        try:
            destination = (address, 443, 0, 0) if parsed.version == 6 else (address, 443)
            raw.connect(destination)
            tls = self.ssl_context.wrap_socket(raw, server_hostname=host)
            raw = None
            try:
                request = (
                    f"GET {target} HTTP/1.1\r\n"
                    f"Host: {host}\r\n"
                    "User-Agent: LifeOS-Calendar/0.12\r\n"
                    "Accept: application/json\r\n"
                    "Accept-Encoding: identity\r\n"
                    f"Authorization: Bearer {token}\r\n"
                    "Connection: close\r\n\r\n"
                ).encode("ascii")
                tls.sendall(request)
                with tls.makefile("rb") as stream:
                    body, media_type, _status = parse_https_response(
                        stream,
                        max_bytes=max_bytes,
                        allowed_media_types=("application/json",),
                    )
                if media_type != "application/json":
                    raise GoogleCalendarTransportError("Google Calendar returned non-JSON content")
                return body
            finally:
                tls.close()
        except (CalendarPolicyError, CalendarBudgetExceeded, GoogleCalendarTransportError):
            raise
        except ResearchPolicyError as exc:
            raise CalendarPolicyError(str(exc)) from exc
        except ResearchBudgetExceeded as exc:
            raise CalendarBudgetExceeded(str(exc)) from exc
        except ResearchProviderUnavailable as exc:
            raise GoogleCalendarTransportError(str(exc)) from exc
        except (OSError, ssl.SSLError) as exc:
            raise GoogleCalendarTransportError("Google Calendar transport failed") from exc
        finally:
            if raw is not None:
                raw.close()

    def _json(
        self, target: str, *, access_token: str | None, max_bytes: int
    ) -> tuple[dict[str, Any], int]:
        if not target.startswith("/calendar/v3/") or any(ch in target for ch in "\r\n"):
            raise CalendarPolicyError("Google Calendar request target is not allowed")
        if len(target) > 8192:
            raise CalendarPolicyError("Google Calendar request target is too long")
        token = self._token(access_token)
        try:
            addresses = resolve_public_addresses(GOOGLE_CALENDAR_HOST, resolver=self.resolver)
        except ResearchPolicyError as exc:
            raise CalendarPolicyError(str(exc)) from exc
        except ResearchProviderUnavailable as exc:
            raise GoogleCalendarTransportError(str(exc)) from exc
        headers = {
            "Host": GOOGLE_CALENDAR_HOST,
            "Authorization": "Bearer " + token,
            "Accept": "application/json",
            "Accept-Encoding": "identity",
        }
        if self.requester is not None:
            response = self.requester(
                method="GET", host=GOOGLE_CALENDAR_HOST, address=addresses[0],
                target=target, headers=headers, max_bytes=max_bytes,
            )
            if isinstance(response, Mapping):
                encoded = json.dumps(response, ensure_ascii=False, sort_keys=True).encode("utf-8")
                payload = dict(response)
            else:
                encoded = response.encode("utf-8") if isinstance(response, str) else bytes(response)
                try:
                    payload = json.loads(encoded.decode("utf-8"))
                except Exception as exc:
                    raise GoogleCalendarTransportError("Google Calendar returned malformed JSON") from exc
        else:
            encoded = self._request_pinned(
                host=GOOGLE_CALENDAR_HOST, address=addresses[0], target=target,
                token=token, max_bytes=max_bytes,
            )
            try:
                payload = json.loads(encoded.decode("utf-8"))
            except Exception as exc:
                raise GoogleCalendarTransportError("Google Calendar returned malformed JSON") from exc
        if len(encoded) > max_bytes:
            raise CalendarBudgetExceeded("Google Calendar response exceeds byte budget")
        if not isinstance(payload, dict):
            raise CalendarIntegrityError("Google Calendar response must be an object")
        return payload, len(encoded)

    def list_calendars(
        self, *, access_token: str | None, max_results: int, max_bytes: int
    ) -> BackendCalendarResponse:
        limit = int(max_results)
        if not 1 <= limit <= 250:
            raise CalendarPolicyError("Google Calendar list limit is outside safe bounds")
        fields = (
            "nextPageToken,items(id,summary,summaryOverride,timeZone,primary,selected,hidden,accessRole)"
        )
        target = GOOGLE_CALENDAR_LIST_PATH + "?" + urlencode(
            {"maxResults": limit, "showHidden": "false", "fields": fields}
        )
        payload, size = self._json(target, access_token=access_token, max_bytes=max_bytes)
        items = payload.get("items", [])
        if not isinstance(items, list) or len(items) > limit:
            raise CalendarIntegrityError("Google Calendar calendar-list result is malformed")
        rows: list[BackendCalendar] = []
        for item in items:
            if not isinstance(item, Mapping):
                raise CalendarIntegrityError("Google Calendar calendar item is malformed")
            calendar_id = _bounded_string(item.get("id"), maximum=1024, field="calendar id")
            if not calendar_id:
                raise CalendarIntegrityError("Google Calendar item lacks an id")
            rows.append(
                BackendCalendar(
                    calendar_id=calendar_id,
                    summary=_bounded_string(
                        item.get("summaryOverride") or item.get("summary"),
                        maximum=300, field="calendar summary",
                    ),
                    time_zone=_bounded_string(item.get("timeZone"), maximum=100, field="time zone"),
                    primary=_bool(item.get("primary")), selected=_bool(item.get("selected"), True),
                    hidden=_bool(item.get("hidden")),
                    access_role=_bounded_string(item.get("accessRole"), maximum=40, field="access role") or "reader",
                )
            )
        return BackendCalendarResponse(
            tuple(rows), has_more=bool(payload.get("nextPageToken")), response_bytes=size
        )

    @staticmethod
    def _event_time(value: Any, *, field: str) -> tuple[str, bool]:
        if not isinstance(value, Mapping):
            raise CalendarIntegrityError(f"Google Calendar event {field} is malformed")
        has_date_time = "dateTime" in value
        has_date = "date" in value
        if has_date_time == has_date:
            raise CalendarIntegrityError(f"Google Calendar event {field} must contain exactly one time representation")
        raw = value.get("dateTime" if has_date_time else "date")
        text = _bounded_string(raw, maximum=80, field=f"event {field}")
        if not text:
            raise CalendarIntegrityError(f"Google Calendar event {field} is empty")
        return text, has_date

    def list_events(
        self,
        calendar_id: str,
        *,
        access_token: str | None,
        time_min: str,
        time_max: str,
        max_results: int,
        max_bytes: int,
    ) -> BackendEventResponse:
        limit = int(max_results)
        if not 1 <= limit <= 250:
            raise CalendarPolicyError("Google Calendar event limit is outside safe bounds")
        encoded_calendar = quote(str(calendar_id), safe="")
        if not encoded_calendar or len(encoded_calendar) > 4096:
            raise CalendarPolicyError("Google Calendar identifier is invalid")
        fields = (
            "nextPageToken,items(id,status,summary,start,end,transparency,eventType,updated,recurringEventId)"
        )
        query = urlencode(
            {
                "timeMin": time_min,
                "timeMax": time_max,
                "maxResults": limit,
                "singleEvents": "true",
                "orderBy": "startTime",
                "showDeleted": "false",
                "fields": fields,
            }
        )
        target = GOOGLE_CALENDAR_EVENTS_PREFIX + encoded_calendar + "/events?" + query
        payload, size = self._json(target, access_token=access_token, max_bytes=max_bytes)
        items = payload.get("items", [])
        if not isinstance(items, list) or len(items) > limit:
            raise CalendarIntegrityError("Google Calendar event-list result is malformed")
        rows: list[BackendEvent] = []
        for item in items:
            if not isinstance(item, Mapping):
                raise CalendarIntegrityError("Google Calendar event item is malformed")
            event_id = _bounded_string(item.get("id"), maximum=1024, field="event id")
            if not event_id:
                raise CalendarIntegrityError("Google Calendar event lacks an id")
            start, start_all_day = self._event_time(item.get("start"), field="start")
            end, end_all_day = self._event_time(item.get("end"), field="end")
            if start_all_day != end_all_day:
                raise CalendarIntegrityError("Google Calendar event time representations conflict")
            rows.append(
                BackendEvent(
                    event_id=event_id, calendar_id=str(calendar_id), start=start, end=end,
                    all_day=start_all_day,
                    status=_bounded_string(item.get("status"), maximum=40, field="event status") or "confirmed",
                    transparency=_bounded_string(item.get("transparency"), maximum=40, field="event transparency") or "opaque",
                    event_type=_bounded_string(item.get("eventType"), maximum=80, field="event type") or "default",
                    summary=_bounded_string(item.get("summary"), maximum=500, field="event summary"),
                    updated_at=_bounded_string(item.get("updated"), maximum=80, field="event updated time"),
                    recurring=bool(item.get("recurringEventId")),
                )
            )
        return BackendEventResponse(
            tuple(rows), has_more=bool(payload.get("nextPageToken")), response_bytes=size
        )


__all__ = [
    "GOOGLE_CALENDAR_EVENTS_PREFIX", "GOOGLE_CALENDAR_HOST",
    "GOOGLE_CALENDAR_LIST_PATH", "GoogleCalendarReadOnlyBackend",
    "GoogleCalendarTransportError",
]
