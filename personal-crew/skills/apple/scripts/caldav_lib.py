#!/usr/bin/env python3
"""CalDAV backend for Calendar + Reminders on iCloud.

Why this exists: reaching Calendar/Reminders through the macOS apps needs a
human to approve an Automation permission, and that approval cannot be
scripted. The same iCloud account + app-specific password that already
authenticates mail also speaks CalDAV, so this module talks to
caldav.icloud.com directly. Result: no macOS permission, no dialogs, works
headless and remotely, and survives restarts.

Safety invariants (same family as the rest of the skill):
- No hard DELETE is exposed anywhere in this module. `cancel` writes
  STATUS:CANCELLED (reversible with `restore`); permanent removal stays
  impossible.
- Writes are one item at a time and gated by --confirm in the CLI layer.
- Credentials come from the Keychain (shared with mail); nothing is printed.
"""

from __future__ import annotations

import base64
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid
import xml.etree.ElementTree as ET  # noqa: F401  (kept for callers)
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python < 3.9
    ZoneInfo = None  # type: ignore

import apple_lib as L

CALDAV_BASE = "https://caldav.icloud.com/"
PRODID = "-//KiroCrew//apple-skill//EN"
HTTP_TIMEOUT = 35.0
MAX_ICS_BYTES = 2_000_000


class CalDAVError(L.SkillError):
    """CalDAV transport / protocol failure (stable category)."""


# ---------------------------------------------------------------------------
# HTTP layer
# ---------------------------------------------------------------------------

def _auth_header() -> str:
    if not L.IS_MACOS:
        raise CalDAVError("macos_required")
    user = L.mail_username()
    password = L.mail_password()
    if not user or not password:
        raise CalDAVError("calendar_credentials_missing")
    token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
    return "Basic " + token


def request(method: str, url: str, body: str | None = None,
            depth: str | None = None, content_type: str | None = None,
            extra_headers: dict[str, str] | None = None) -> tuple[int, str, dict]:
    """One CalDAV request. Returns (status, text, headers). Raises CalDAVError."""
    if not url.startswith("https://"):
        raise CalDAVError("caldav_insecure_url")
    headers = {
        "Authorization": _auth_header(),
        "User-Agent": "kirocrew-apple-skill/3 (CalDAV)",
        "Accept": "application/xml, text/calendar, */*",
    }
    if depth is not None:
        headers["Depth"] = depth
    if content_type is not None:
        headers["Content-Type"] = content_type
    if extra_headers:
        headers.update(extra_headers)
    data = body.encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
            raw = resp.read(MAX_ICS_BYTES + 1)
            if len(raw) > MAX_ICS_BYTES:
                # A cut multistatus would silently drop items (and make a write
                # report event_not_found): refuse instead.
                raise CalDAVError("caldav_response_too_large")
            return resp.status, raw.decode("utf-8", "replace"), dict(resp.headers)
    except urllib.error.HTTPError as exc:
        raw = exc.read(MAX_ICS_BYTES) if hasattr(exc, "read") else b""
        text = raw.decode("utf-8", "replace")
        if exc.code == 401:
            raise CalDAVError("calendar_auth_failed") from None
        if exc.code == 403:
            raise CalDAVError("calendar_forbidden") from None
        if exc.code == 404:
            raise CalDAVError("caldav_not_found") from None
        if exc.code in (412,):
            raise CalDAVError("caldav_precondition_failed") from None
        raise CalDAVError(f"caldav_http_{exc.code}") from None
    except urllib.error.URLError:
        raise CalDAVError("caldav_unreachable") from None
    except (TimeoutError, OSError):
        raise CalDAVError("caldav_network_error") from None


# ---------------------------------------------------------------------------
# Multistatus + ICS parsing (namespace-prefix agnostic)
# ---------------------------------------------------------------------------

def _text_of(block: str, *names: str) -> str | None:
    for name in names:
        pattern = rf"<[A-Za-z0-9]*:?{name}\b[^>]*>(.*?)</[A-Za-z0-9]*:?{name}>"
        match = re.search(pattern, block, re.S | re.I)
        if match:
            return _xml_unescape(match.group(1)).strip()
    return None


def _xml_unescape(value: str) -> str:
    """Decode one XML text node, including a CDATA-wrapped one.

    iCloud sometimes returns ``calendar-data`` inside ``<![CDATA[ ... ]]>``
    (seen 2026-11-11 on a freshly created event). The old parser kept the
    wrapper, so the first line read ``<![CDATA[BEGIN:VCALENDAR`` and every
    cancel/restore/update failed with caldav_component_not_found while the read
    paths kept working. CDATA is literal: no entity decoding inside it.
    """
    if "<![CDATA[" in value:
        parts = re.findall(r"<!\[CDATA\[(.*?)\]\]>", value, re.S)
        if parts:
            return "".join(parts)
    return (value.replace("&lt;", "<").replace("&gt;", ">")
                 .replace("&quot;", '"').replace("&apos;", "'")
                 .replace("&#13;", "").replace("&amp;", "&"))


def _responses(multistatus: str) -> list[str]:
    return re.findall(r"<[A-Za-z0-9]*:?response\b[^>]*>(.*?)</[A-Za-z0-9]*:?response>",
                      multistatus, re.S | re.I)


def _href_of(block: str) -> str:
    href = _text_of(block, "href") or ""
    return _xml_unescape(href).strip()


def _is_calendar(block: str) -> bool:
    rt = _text_of(block, "resourcetype") or ""
    return bool(re.search(r"<[A-Za-z0-9]*:?calendar\b", rt, re.I)) or "calendar" in rt.lower()


def _components(block: str) -> list[str]:
    """Component names from supported-calendar-component-set.

    Attribute quoting varies by server: iCloud emits name='VTODO' with single
    quotes in some responses, so both styles must match.
    """
    return [c.upper() for c in re.findall(
        r"<[A-Za-z0-9]*:?comp\b[^>]*\bname\s*=\s*[\"\']([A-Za-z]+)[\"\']", block, re.I)]


def unfold(raw: str) -> list[str]:
    """RFC 5545 line unfolding."""
    lines: list[str] = []
    for line in re.split(r"\r\n|\r|\n", raw):
        if line[:1] in (" ", "\t") and lines:
            lines[-1] += line[1:]
        else:
            lines.append(line)
    return lines


def _unescape_text(value: str) -> str:
    return (value.replace("\\n", "\n").replace("\\N", "\n")
                 .replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\"))


def escape_text(value: str) -> str:
    return (value.replace("\\", "\\\\").replace(";", "\\;")
                 .replace(",", "\\,").replace("\r\n", "\\n")
                 .replace("\n", "\\n"))


def parse_components(raw: str) -> list[dict]:
    """Return the VCALENDAR child components (VEVENT/VTODO) with raw lines kept.

    Nesting-aware: a VTODO's VALARM (how iCloud Reminders stores its alert) is
    parsed as a child component whose raw lines are ALSO kept inside the
    parent, so reading, updating and re-PUTting an item keeps its alarm intact.
    """
    comps: list[dict] = []
    stack: list[dict] = []
    for line in unfold(raw):
        upper = line.upper()
        if upper.startswith("BEGIN:"):
            name = line.split(":", 1)[1].strip().upper()
            if name == "VCALENDAR":
                continue
            for parent in stack:
                parent["lines"].append(line)
            stack.append({"name": name, "props": {}, "lines": [line]})
            continue
        if upper.startswith("END:"):
            name = line.split(":", 1)[1].strip().upper()
            if stack and stack[-1]["name"] == name:
                for parent in stack:
                    parent["lines"].append(line)
                comp = stack.pop()
                if not stack:
                    comps.append(comp)
            continue
        if not stack:
            continue
        for parent in stack:
            parent["lines"].append(line)
        if len(stack) == 1:
            key, _, value = line.partition(":")
            prop, _, params = key.partition(";")
            stack[-1]["props"].setdefault(prop.upper(), []).append((params, value))
    return comps


def comp_prop(comp: dict, name: str) -> tuple[str, str] | None:
    values = comp["props"].get(name.upper())
    return values[0] if values else None


def comp_text(comp: dict, name: str) -> str:
    found = comp_prop(comp, name)
    return _unescape_text(found[1]) if found else ""


def parse_dt(params: str, value: str) -> tuple[date | datetime | None, bool]:
    """Parse a DTSTART/DTEND/DUE value. Returns (value, is_all_day)."""
    value = value.strip()
    if re.search(r"VALUE=DATE(?![T-])", params, re.I) or (len(value) == 8 and value.isdigit()):
        try:
            return date(int(value[0:4]), int(value[4:6]), int(value[6:8])), True
        except ValueError:
            return None, True
    if len(value) < 15 or "T" not in value:
        return None, False
    try:
        naive = datetime.strptime(value[:15], "%Y%m%dT%H%M%S")
    except ValueError:
        return None, False
    if value.endswith("Z"):
        return naive.replace(tzinfo=timezone.utc), False
    match = re.search(r"TZID=([^;:]+)", params, re.I)
    if match and ZoneInfo is not None:
        tzid = match.group(1).strip('"')
        try:
            return naive.replace(tzinfo=ZoneInfo(tzid)), False
        except Exception:
            pass
    return naive, False


def local_str(value: date | datetime | None, all_day: bool) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            value = value.astimezone()
        return value.strftime("%Y-%m-%dT%H:%M")
    return value.strftime("%Y-%m-%d")


def now_utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def utc_stamp(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.astimezone()
    return value.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


# ---------------------------------------------------------------------------
# Discovery (principal -> calendar home -> collections)
# ---------------------------------------------------------------------------

_PROPFIND_BODY = """<?xml version="1.0" encoding="utf-8"?>
<D:propfind xmlns:D="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">
  <D:prop>
    <D:displayname/>
    <D:resourcetype/>
    <D:current-user-principal/>
    <C:calendar-home-set/>
    <C:supported-calendar-component-set/>
  </D:prop>
</D:propfind>"""


def principal_url() -> str:
    env = L.__dict__.get("CALDAV_PRINCIPAL")  # optional override
    if env:
        return str(env)
    status, text, _ = request("PROPFIND", CALDAV_BASE, _PROPFIND_BODY, depth="0",
                              content_type="application/xml; charset=utf-8")
    if status not in (200, 207):
        raise CalDAVError(f"caldav_discovery_failed_{status}")
    principal = _text_of(text, "current-user-principal") or ""
    href = _text_of(principal, "href") or ""
    if not href:
        raise CalDAVError("caldav_principal_missing")
    return urllib.parse.urljoin(CALDAV_BASE, href.strip())


_HOME_URL: str | None = None


def home_url() -> str:
    """Calendar-home URL. iCloud answers with a per-account shard host."""
    global _HOME_URL
    if _HOME_URL:
        return _HOME_URL
    principal = principal_url()
    status, text, _ = request("PROPFIND", principal, _PROPFIND_BODY, depth="0",
                              content_type="application/xml; charset=utf-8")
    if status not in (200, 207):
        raise CalDAVError(f"caldav_discovery_failed_{status}")
    home = _text_of(text, "calendar-home-set") or ""
    href = _text_of(home, "href") or ""
    if not href:
        raise CalDAVError("caldav_home_missing")
    _HOME_URL = urllib.parse.urljoin(CALDAV_BASE, href.strip())
    return _HOME_URL


def _absolute(href: str) -> str:
    """Resolve a DAV href against the calendar home (correct shard host)."""
    base = _HOME_URL or home_url()
    return urllib.parse.urljoin(base, href.strip())


class Collection:
    __slots__ = ("href", "name", "comps")

    def __init__(self, href: str, name: str, comps: list[str]):
        self.href, self.name, self.comps = href, name, comps

    @property
    def is_reminders(self) -> bool:
        return "VTODO" in self.comps and "VEVENT" not in self.comps

    @property
    def is_events(self) -> bool:
        return "VEVENT" in self.comps

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Collection {self.name!r} {self.comps} {self.href}>"


_HOME_CACHE: dict[str, list[Collection]] = {}


def collections(force: bool = False) -> list[Collection]:
    """List the user's calendars + reminder lists (one PROPFIND, cached)."""
    home = home_url()
    if not force and home in _HOME_CACHE:
        return _HOME_CACHE[home]
    status, text, _ = request("PROPFIND", home, _PROPFIND_BODY, depth="1",
                              content_type="application/xml; charset=utf-8")
    if status not in (200, 207):
        raise CalDAVError(f"caldav_listing_failed_{status}")
    found: list[Collection] = []
    for block in _responses(text):
        href = _href_of(block)
        if not href or not _is_calendar(block):
            continue
        name = _text_of(block, "displayname") or ""
        comps = _components(block)
        if not name and href.rstrip("/").endswith(("inbox", "outbox", "notification")):
            continue  # iCloud plumbing, not a user collection
        if href.rstrip("/") == home.rstrip("/"):
            continue  # the calendar-home itself
        found.append(Collection(urllib.parse.urljoin(home, href), name, comps))
    # Collections with no declared components: classify by probing once.
    for coll in found:
        if not coll.comps:
            coll.comps = _probe_components(coll.href)
    found.sort(key=lambda c: (c.name or "").lower())
    _HOME_CACHE[home] = found
    return found


def _probe_components(href: str) -> list[str]:
    for comp in ("VEVENT", "VTODO"):
        try:
            if _query(href, comp):
                return [comp]
        except CalDAVError:
            continue
    try:
        status, text, _ = request("PROPFIND", href, _PROPFIND_BODY, depth="0",
                                  content_type="application/xml; charset=utf-8")
        for block in _responses(text):
            comps = _components(block)
            if comps:
                return comps
    except CalDAVError:
        pass
    return ["VEVENT"]


def event_calendars() -> list[Collection]:
    return [c for c in collections() if not c.is_reminders]


def reminder_lists() -> list[Collection]:
    return [c for c in collections() if c.is_reminders]


def resolve_calendar(name: str | None, lists: list[Collection], kind: str,
                     exact: bool = False) -> Collection:
    """Resolve a calendar/reminder-list by name (case-insensitive).

    Reads accept a unique partial match; writes pass exact=True, so "Work"
    never lands in "Homework".
    """
    if not lists:
        raise CalDAVError(f"no_{kind}_collections")
    if name:
        wanted = name.strip().lower()
        for coll in lists:
            if coll.name.strip().lower() == wanted:
                return coll
        if exact:
            raise CalDAVError(f"{kind}_not_found")
        partial = [c for c in lists if wanted in c.name.strip().lower()]
        if len(partial) == 1:
            return partial[0]
        if not partial:
            raise CalDAVError(f"{kind}_not_found")
        raise CalDAVError(f"{kind}_name_ambiguous")
    if len(lists) == 1:
        return lists[0]
    raise CalDAVError(f"{kind}_name_required")


# ---------------------------------------------------------------------------
# Queries
# ---------------------------------------------------------------------------

def _query(href: str, comp: str, start: datetime | None = None,
           end: datetime | None = None, expand: bool = False) -> list[dict]:
    """calendar-query REPORT. Returns [{href, etag, ics}].

    expand=True asks the server to expand recurrences into individual
    instances (what a display read wants). Leave it off when the result will
    be written back: an expanded instance carries RECURRENCE-ID and no RRULE,
    so re-uploading it would damage the series.
    """
    time_range = ""
    if start is not None and end is not None:
        time_range = (f'<C:time-range start="{utc_stamp(start)}" '
                      f'end="{utc_stamp(end)}"/>')
    if expand and start is not None and end is not None:
        calendar_data = (f'<C:calendar-data><C:expand '
                         f'start="{utc_stamp(start)}" end="{utc_stamp(end)}"/>'
                         f'</C:calendar-data>')
    else:
        calendar_data = "<C:calendar-data/>"
    body = f"""<?xml version="1.0" encoding="utf-8"?>
<C:calendar-query xmlns:D="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">
  <D:prop><D:getetag/>{calendar_data}</D:prop>
  <C:filter><C:comp-filter name="VCALENDAR">
    <C:comp-filter name="{comp}">{time_range}</C:comp-filter>
  </C:comp-filter></C:filter>
</C:calendar-query>"""
    status, text, _ = request("REPORT", href, body, depth="1",
                              content_type="application/xml; charset=utf-8")
    if status not in (200, 207):
        raise CalDAVError(f"caldav_query_failed_{status}")
    items: list[dict] = []
    for block in _responses(text):
        href_text = _href_of(block)
        ics = _text_of(block, "calendar-data")
        if not href_text or not ics:
            continue
        items.append({
            "href": _absolute(href_text),
            "etag": (_text_of(block, "getetag") or "").strip('"'),
            "ics": ics,
        })
    return items


def events(start: datetime, end: datetime, calendar: str | None = None) -> list[dict]:
    """Events starting inside [start, end). One item per (event, calendar)."""
    targets = ([resolve_calendar(calendar, event_calendars(), "calendar")]
               if calendar else event_calendars())
    out: list[dict] = []
    for coll in targets:
        for item in _query(coll.href, "VEVENT", start, end, expand=True):
            for comp in parse_components(item["ics"]):
                if comp["name"] != "VEVENT":
                    continue
                begin = comp_prop(comp, "DTSTART")
                start_val, start_all_day = parse_dt(*begin) if begin else (None, False)
                finish = comp_prop(comp, "DTEND") or comp_prop(comp, "DURATION")
                end_val, _ = parse_dt(*finish) if finish else (None, False)
                out.append({
                    "uid": comp_text(comp, "UID"),
                    "calendar": coll.name,
                    "title": comp_text(comp, "SUMMARY"),
                    "start": local_str(start_val, start_all_day),
                    "end": local_str(end_val, start_all_day),
                    "all_day": start_all_day,
                    "location": comp_text(comp, "LOCATION"),
                    "status": (comp_text(comp, "STATUS") or "CONFIRMED").upper(),
                    "recurring": bool(comp_prop(comp, "RECURRENCE-ID")),
                    "notes": comp_text(comp, "DESCRIPTION")[:500],
                    "href": item["href"],
                    "etag": item["etag"],
                })
    def sort_key(ev: dict):
        return (ev.get("start") or "")
    out.sort(key=sort_key)
    return out[: L.MAX_EVENT_RESULTS]


def todos(list_name: str | None = None, include_completed: bool = False) -> list[dict]:
    """Open reminders (VTODOs). include_completed also returns DONE/CANCELLED."""
    targets = ([resolve_calendar(list_name, reminder_lists(), "list")]
               if list_name else reminder_lists())
    out: list[dict] = []
    for coll in targets:
        for item in _query(coll.href, "VTODO"):
            for comp in parse_components(item["ics"]):
                if comp["name"] != "VTODO":
                    continue
                status = (comp_text(comp, "STATUS") or "NEEDS-ACTION").upper()
                due_prop = comp_prop(comp, "DUE")
                due_val, due_all_day = parse_dt(*due_prop) if due_prop else (None, True)
                if not include_completed and status in ("COMPLETED", "CANCELLED"):
                    continue
                out.append({
                    "id": comp_text(comp, "UID"),
                    "uid": comp_text(comp, "UID"),
                    "list": coll.name,
                    "title": comp_text(comp, "SUMMARY"),
                    "due": local_str(due_val, due_all_day),
                    "due_all_day": due_all_day,
                    "status": status,
                    "priority": comp_text(comp, "PRIORITY"),
                    "notes": comp_text(comp, "DESCRIPTION")[:300],
                    "href": item["href"],
                    "etag": item["etag"],
                })
    out.sort(key=lambda r: (r.get("due") is None, r.get("due") or ""))
    return out[: L.MAX_REMINDER_RESULTS]


def find_item(uid: str, comp: str) -> dict:
    """Locate one event/reminder by UID (either id form)."""
    kinds = [(comp, event_calendars())] if comp == "VEVENT" else [(comp, reminder_lists())]
    for target_comp, colls in kinds:
        for coll in colls:
            for item in _query(coll.href, target_comp):
                matches = [(index, parsed) for index, parsed in enumerate(parse_components(item["ics"]))
                           if parsed["name"] == target_comp
                           and comp_text(parsed, "UID").strip() == uid.strip()]
                if matches:
                    # The master (no RECURRENCE-ID) carries the RRULE; an override
                    # is one moved or edited instance of the same series.
                    index, parsed = next(((i, p) for i, p in matches if not comp_prop(p, "RECURRENCE-ID")),
                                         matches[0])
                    parsed["index"] = index
                    item["collection"] = coll
                    item["component"] = parsed
                    return item
    raise CalDAVError("event_not_found" if comp == "VEVENT" else "reminder_not_found")


# ---------------------------------------------------------------------------
# Writes
# ---------------------------------------------------------------------------

def _put(href: str, ics: str, etag: str | None = None) -> None:
    headers = {"If-None-Match": "*"} if not etag else {"If-Match": f'"{etag}"'}
    status, _, _ = request("PUT", href, ics, content_type="text/calendar; charset=utf-8",
                           extra_headers=headers)
    if status not in (200, 201, 204):
        raise CalDAVError(f"caldav_write_failed_{status}")


def _wrap(body: str) -> str:
    """Wrap component lines in a VCALENDAR with strict CRLF line endings.

    Normalising first matters: a body that already uses CRLF must not become
    CRCRLF, which iCloud rejects with HTTP 400.
    """
    normalised = body.replace("\r\n", "\n").replace("\r", "\n")
    return ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:" + PRODID + "\r\n"
            + normalised.replace("\n", "\r\n") + "END:VCALENDAR\r\n")


def create_event(coll: Collection, *, title: str, start: datetime, end: datetime,
                 all_day: bool = False, location: str = "", notes: str = "") -> dict:
    uid = f"{uuid.uuid4()}".upper()
    lines = ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{now_utc_stamp()}"]
    if all_day:
        lines.append(f"DTSTART;VALUE=DATE:{start.strftime('%Y%m%d')}")
        lines.append(f"DTEND;VALUE=DATE:{end.strftime('%Y%m%d')}")
    else:
        lines.append(f"DTSTART:{utc_stamp(start)}")
        lines.append(f"DTEND:{utc_stamp(end)}")
    lines.append(f"SUMMARY:{escape_text(title)}")
    if location:
        lines.append(f"LOCATION:{escape_text(location)}")
    if notes:
        lines.append(f"DESCRIPTION:{escape_text(notes)}")
    lines.append("END:VEVENT")
    href = coll.href.rstrip("/") + f"/{uid}.ics"
    _put(href, _wrap("\r\n".join(lines) + "\r\n"))
    return {"uid": uid, "calendar": coll.name, "title": title, "href": href}


def create_reminder(coll: Collection, *, title: str, due: datetime | None = None,
                    due_all_day: bool = True, notes: str = "") -> dict:
    uid = f"{uuid.uuid4()}".upper()
    lines = ["BEGIN:VTODO", f"UID:{uid}", f"DTSTAMP:{now_utc_stamp()}",
             "STATUS:NEEDS-ACTION", "PERCENT-COMPLETE:0"]
    if due is not None:
        if due_all_day:
            lines.append(f"DUE;VALUE=DATE:{due.strftime('%Y%m%d')}")
        else:
            lines.append(f"DUE:{utc_stamp(due)}")
    lines.append(f"SUMMARY:{escape_text(title)}")
    if notes:
        lines.append(f"DESCRIPTION:{escape_text(notes)}")
    if due is not None and not due_all_day:
        # Apple Reminders alerts from the VALARM, not from DUE: a timed
        # reminder written without one shows its due time but never notifies.
        lines += ["BEGIN:VALARM", f"UID:{uid}-ALARM",
                  f"TRIGGER;VALUE=DATE-TIME:{utc_stamp(due)}",
                  "ACTION:DISPLAY", "DESCRIPTION:Reminder", "END:VALARM"]
    lines.append("END:VTODO")
    href = coll.href.rstrip("/") + f"/{uid}.ics"
    _put(href, _wrap("\r\n".join(lines) + "\r\n"))
    return {"id": uid, "uid": uid, "list": coll.name, "title": title, "href": href}


def _set_prop(comp: dict, name: str, value: str | None) -> None:
    """Replace (or drop, when value is None) one property of the component itself.

    Lines inside a nested child (a VALARM keeps its own DESCRIPTION and TRIGGER)
    are left alone, and a new property goes before the first child.
    """
    pattern = re.compile(rf"^{re.escape(name)}(;|:)", re.I)
    lines = comp["lines"]
    last = len(lines) - 1
    out, replaced, depth, first_child = [], False, 0, None
    for idx, line in enumerate(lines):
        inner = 0 < idx < last
        upper = line.upper()
        if inner and upper.startswith("BEGIN:"):
            if depth == 0 and first_child is None:
                first_child = len(out)
            depth += 1
            out.append(line)
            continue
        if inner and upper.startswith("END:"):
            depth = max(depth - 1, 0)
            out.append(line)
            continue
        if inner and depth == 0 and pattern.match(line):
            if not replaced and value is not None:
                out.append(value)
                replaced = True
            continue  # a repeated property collapses to one
        out.append(line)
    if value is not None and not replaced:
        out.insert(first_child if first_child is not None else len(out) - 1, value)
    comp["lines"] = out


def _splice(raw: str, index: int, lines: list[str]) -> str:
    """The whole VCALENDAR resource with only its index-th child component replaced.

    Everything else in the resource (VTIMEZONE, the other instances of a
    recurring series, VCALENDAR properties) is written back unchanged.
    """
    src = [line for line in unfold(raw) if line.strip()]
    depth, seen, start, end = 0, -1, None, None
    for n, line in enumerate(src):
        upper = line.upper()
        if upper.startswith(("BEGIN:", "END:")) and line.split(":", 1)[1].strip().upper() == "VCALENDAR":
            continue
        if upper.startswith("BEGIN:"):
            depth += 1
            if depth == 1:
                seen += 1
                if seen == index:
                    start = n
        elif upper.startswith("END:"):
            if depth == 1 and seen == index and start is not None and end is None:
                end = n
            depth = max(depth - 1, 0)
    if start is None or end is None or not any(l.upper() == "BEGIN:VCALENDAR" for l in src):
        raise CalDAVError("caldav_component_not_found")
    return "\r\n".join(src[:start] + lines + src[end + 1:]) + "\r\n"


def update_item(item: dict, changes: dict[str, str | None]) -> dict:
    """Apply property changes to an existing item and PUT it back.

    Unknown properties (RRULE, VALARM alarms, attendees) are preserved: only
    the named properties are touched.
    """
    comp = item["component"]
    for name, value in changes.items():
        _set_prop(comp, name, value)
    _set_prop(comp, "DTSTAMP", f"DTSTAMP:{now_utc_stamp()}")
    if item.get("ics") and "index" in comp:
        # Splice into the resource as fetched: a lone component would drop the
        # VTIMEZONE and every other instance of a recurring series.
        ics = _splice(item["ics"], comp["index"], comp["lines"])
    else:
        ics = _wrap("\r\n".join(comp["lines"]) + "\r\n")
    _put(item["href"], ics, etag=item.get("etag") or None)
    return {"href": item["href"], "changed": list(changes)}


def cancel_item(item: dict) -> dict:
    return update_item(item, {"STATUS": "STATUS:CANCELLED"})


def restore_item(item: dict, kind: str) -> dict:
    status = "STATUS:CONFIRMED" if kind == "VEVENT" else "STATUS:NEEDS-ACTION"
    changes = {"STATUS": status}
    if kind == "VTODO":
        changes["PERCENT-COMPLETE"] = "PERCENT-COMPLETE:0"
        changes["COMPLETED"] = None
    return update_item(item, changes)


def complete_item(item: dict) -> dict:
    return update_item(item, {
        "STATUS": "STATUS:COMPLETED",
        "PERCENT-COMPLETE": "PERCENT-COMPLETE:100",
        "COMPLETED": f"COMPLETED:{now_utc_stamp()}",
    })


def parse_due_arg(value: str) -> tuple[datetime, bool]:
    """Parse a --due value: date-only -> all-day; ISO datetime -> timed."""
    value = value.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        day = datetime.strptime(value, "%Y-%m-%d")
        return day, True
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        raise CalDAVError("invalid_due_timestamp") from None
    return parsed, False


def day_bounds(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min).astimezone()
    return start, start + timedelta(days=1)


def iso_day(value: str | None, default: date) -> date:
    if not value:
        return default
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise CalDAVError("invalid_date") from None

