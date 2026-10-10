from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from runtime.calendar_connector import CalendarIntegrityError, CalendarPolicyError
from runtime.google_calendar import GoogleCalendarReadOnlyBackend


def public_resolver(*args, **kwargs):
    return [(2, 1, 6, "", ("142.250.72.10", 443))]


def test_google_backend_uses_exact_get_endpoints_and_minimal_fields() -> None:
    calls = []

    def requester(**kwargs):
        calls.append(kwargs)
        if kwargs["target"].startswith("/calendar/v3/users/me/calendarList?"):
            return {
                "items": [{
                    "id": "owner@example.com", "summary": "Primary",
                    "timeZone": "Europe/Madrid", "primary": True,
                    "selected": True, "hidden": False, "accessRole": "owner",
                }]
            }
        return {
            "items": [{
                "id": "event-1", "status": "confirmed", "summary": "Review",
                "description": "must be discarded", "attendees": [{"email": "x@example.com"}],
                "start": {"dateTime": "2026-08-16T08:00:00+00:00"},
                "end": {"dateTime": "2026-08-16T09:00:00+00:00"},
                "eventType": "default", "updated": "2026-08-15T09:00:00Z",
            }]
        }

    backend = GoogleCalendarReadOnlyBackend(resolver=public_resolver, requester=requester)
    calendars = backend.list_calendars(access_token="x" * 32, max_results=10, max_bytes=100000)
    events = backend.list_events(
        "owner@example.com", access_token="x" * 32,
        time_min="2026-08-16T00:00:00+00:00",
        time_max="2026-08-17T00:00:00+00:00",
        max_results=10, max_bytes=100000,
    )
    assert calendars.calendars[0].calendar_id == "owner@example.com"
    assert events.events[0].summary == "Review"
    assert not hasattr(events.events[0], "description")
    assert all(call["method"] == "GET" for call in calls)
    assert all(call["host"] == "www.googleapis.com" for call in calls)
    assert all(call["headers"]["Accept-Encoding"] == "identity" for call in calls)
    assert all(call["headers"]["Authorization"] == "Bearer " + "x" * 32 for call in calls)
    assert calls[0]["target"].startswith("/calendar/v3/users/me/calendarList?")
    assert calls[1]["target"].startswith("/calendar/v3/calendars/owner%40example.com/events?")
    query = parse_qs(urlsplit(calls[1]["target"]).query)
    assert query["singleEvents"] == ["true"]
    assert query["orderBy"] == ["startTime"]
    assert query["showDeleted"] == ["false"]
    assert "description" not in query["fields"][0]
    assert "attendees" not in query["fields"][0]


def test_google_backend_rejects_nonpublic_dns_and_malformed_event_time() -> None:
    def private_resolver(*args, **kwargs):
        return [(2, 1, 6, "", ("127.0.0.1", 443))]

    backend = GoogleCalendarReadOnlyBackend(
        resolver=private_resolver,
        requester=lambda **kwargs: {"items": []},
    )
    with pytest.raises(CalendarPolicyError):
        backend.list_calendars(access_token="x" * 32, max_results=10, max_bytes=10000)

    backend = GoogleCalendarReadOnlyBackend(
        resolver=public_resolver,
        requester=lambda **kwargs: {
            "items": [{
                "id": "e", "start": {"date": "2026-08-16", "dateTime": "2026-08-16T00:00:00Z"},
                "end": {"date": "2026-08-17"},
            }]
        },
    )
    with pytest.raises(CalendarIntegrityError):
        backend.list_events(
            "primary", access_token="x" * 32,
            time_min="2026-08-16T00:00:00+00:00",
            time_max="2026-08-17T00:00:00+00:00",
            max_results=10, max_bytes=10000,
        )


def test_google_backend_has_no_mutation_methods() -> None:
    backend = GoogleCalendarReadOnlyBackend(resolver=public_resolver, requester=lambda **kwargs: {})
    for name in ("insert", "create_event", "update_event", "patch_event", "delete_event", "move_event"):
        assert not hasattr(backend, name)
