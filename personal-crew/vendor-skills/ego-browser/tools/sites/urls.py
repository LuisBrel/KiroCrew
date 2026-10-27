"""Deep-link builders for the ego-browser site packs (references/sites/).

Offline and stdlib only: this module builds strings and never opens a URL.

Usage:
  python3 tools/sites/urls.py BUILDER [ARG ...] [key=value ...]
  python3 tools/sites/urls.py --list

Examples:
  python3 tools/sites/urls.py gmail_search "is:unread newer_than:2d"
  python3 tools/sites/urls.py arxiv_abs 2401.01234v2
  python3 tools/sites/urls.py calendar_new_event "Review" start=20261002T100000 end=20261002T103000 ctz=Europe/Madrid

Every builder validates its ids and refuses anything else with ValueError (exit 2
on the command line), so a pasted URL, a path or a newline can never reach a page.
List-valued arguments (to, cc, bcc, guests) take commas on the command line.
"""

from __future__ import annotations

import inspect
import re
import sys
from urllib.parse import quote, quote_plus, urlencode

# --- validation ---------------------------------------------------------------------

DRIVE_ID = re.compile(r"[A-Za-z0-9_-]{10,200}")
GMAIL_ID = re.compile(r"[A-Za-z0-9]{8,80}")
YT_VIDEO = re.compile(r"[A-Za-z0-9_-]{11}")
YT_LIST = re.compile(r"[A-Za-z0-9_-]{2,64}")
YT_HANDLE = re.compile(r"[A-Za-z0-9._-]{3,30}")
ARXIV_NEW = re.compile(r"\d{4}\.\d{4,5}(?:v\d{1,3})?")
ARXIV_OLD = re.compile(r"[a-z]+(?:-[a-z]+)?(?:\.[A-Z]{2})?/\d{7}(?:v\d{1,3})?")
ARXIV_CAT = re.compile(r"[a-z]+(?:-[a-z]+)?(?:\.[A-Za-z]{2,5}(?:-[A-Za-z]{2,5})?)?")
SCHOLAR_NUM = re.compile(r"\d{1,25}")
SCHOLAR_USER = re.compile(r"[A-Za-z0-9_-]{12}")
CAL_STAMP = re.compile(r"\d{8}(?:T\d{6}Z?)?")
TZ = re.compile(r"[A-Za-z]+(?:/[A-Za-z0-9_+-]+){0,2}")
EMAIL = re.compile(r"[^\s@,<>\"']+@[^\s@,<>\"']+\.[^\s@,<>\"']+")


def _check(value, pattern: re.Pattern, what: str) -> str:
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise ValueError(f"not a valid {what}: {value!r}")
    return value


def _text(value, what: str, limit: int = 2000) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{what} must be text")
    if any(ch in value for ch in "\r\n\x00") and what not in ("body", "details"):
        raise ValueError(f"{what} must be one line")
    if len(value) > limit:
        raise ValueError(f"{what} is longer than {limit} characters")
    return value


def _path_text(value, what: str, limit: int = 80) -> str:
    """A free-text value that becomes one path segment.

    `quote()` is not validation: it leaves `.` and `..` alone, so a station called ".."
    produced `/choose-journey/../../2026-01-01`, which a browser resolves to a different
    page entirely — and an empty value produced a double slash. Both are refused, because
    the pack promises a link to the page it names.
    """
    text = _text(value, what, limit).strip()
    if not text:
        raise ValueError(f"{what} must not be empty")
    if text in (".", ".."):
        raise ValueError(f"{what} must not be a path segment like {text!r}")
    return quote(text, safe="")


def _account(account) -> int:
    n = int(account)
    if not 0 <= n <= 9:
        raise ValueError(f"account index must be 0-9, got {account!r}")
    return n


def _emails(values, what: str) -> str:
    if isinstance(values, str):
        values = [v for v in values.split(",") if v.strip()]
    out = [_check(v.strip(), EMAIL, f"{what} address") for v in values or ()]
    return ",".join(out)


def _query(params: dict) -> str:
    return urlencode({k: v for k, v in params.items() if v not in (None, "")}, quote_via=quote)


# --- Gmail ----------------------------------------------------------------------------

GMAIL = "https://mail.google.com/mail/u/{account}/"
GMAIL_VIEWS = ("inbox", "starred", "snoozed", "imp", "sent", "scheduled", "drafts", "all", "spam", "trash")
GMAIL_SETTINGS = ("general", "labels", "inbox", "accounts", "filters", "fwdandpop", "addons", "chat", "advanced",
                  "offline", "oldthemes")


def gmail_view(view: str = "inbox", account: int = 0) -> str:
    if view not in GMAIL_VIEWS:
        raise ValueError(f"unknown Gmail view {view!r}; one of {', '.join(GMAIL_VIEWS)}")
    return GMAIL.format(account=_account(account)) + "#" + view


def gmail_search(query: str, account: int = 0) -> str:
    """Gmail search box as a URL: spaces become '+', every operator character is encoded."""
    return GMAIL.format(account=_account(account)) + "#search/" + quote_plus(_text(query, "query", 1000), safe="")


def gmail_label(label: str, account: int = 0) -> str:
    """A label view; a nested label 'Parent/Child' keeps its slash encoded as %2F."""
    return GMAIL.format(account=_account(account)) + "#label/" + quote_plus(_text(label, "label", 225), safe="")


def gmail_thread(thread_id: str, view: str = "all", account: int = 0) -> str:
    if view not in GMAIL_VIEWS:
        raise ValueError(f"unknown Gmail view {view!r}")
    return GMAIL.format(account=_account(account)) + f"#{view}/" + _check(thread_id, GMAIL_ID, "Gmail thread id")


def gmail_compose(to=(), cc=(), bcc=(), subject: str = "", body: str = "", account: int = 0) -> str:
    """Opens a full-screen compose window pre-filled. Opening it sends nothing; Gmail autosaves a draft."""
    params = {"view": "cm", "fs": "1", "to": _emails(to, "to"), "cc": _emails(cc, "cc"),
              "bcc": _emails(bcc, "bcc"), "su": _text(subject, "subject", 998), "body": _text(body, "body", 20000)}
    return GMAIL.format(account=_account(account)) + "?" + _query(params)


def gmail_settings(section: str = "general", account: int = 0) -> str:
    if section not in GMAIL_SETTINGS:
        raise ValueError(f"unknown Gmail settings tab {section!r}")
    return GMAIL.format(account=_account(account)) + "#settings/" + section


# --- Drive, Docs, Sheets, Slides, Forms -----------------------------------------------

DRIVE_VIEWS = {"my-drive": "my-drive", "home": "home", "recent": "recent", "shared": "shared-with-me",
               "starred": "starred", "trash": "trash", "computers": "computers"}
DOC_KINDS = {"doc": "document", "sheet": "spreadsheets", "slides": "presentation", "form": "forms"}
DOC_MODES = ("edit", "view", "preview", "copy", "viewform")
EXPORTS = {
    "doc": ("pdf", "docx", "odt", "rtf", "txt", "html", "epub", "md"),
    "sheet": ("xlsx", "ods", "pdf", "csv", "tsv", "html"),
    "slides": ("pdf", "pptx", "odp", "txt", "jpeg", "png", "svg"),
}
NEW_SHORTCUTS = {"doc": "https://docs.new", "sheet": "https://sheets.new", "slides": "https://slides.new",
                 "form": "https://forms.new"}


def drive_view(view: str = "my-drive", account: int = 0) -> str:
    if view not in DRIVE_VIEWS:
        raise ValueError(f"unknown Drive view {view!r}; one of {', '.join(DRIVE_VIEWS)}")
    return f"https://drive.google.com/drive/u/{_account(account)}/{DRIVE_VIEWS[view]}"


def drive_search(query: str, account: int = 0) -> str:
    return f"https://drive.google.com/drive/u/{_account(account)}/search?q=" + quote(_text(query, "query", 500), safe="")


def drive_folder(folder_id: str, account: int = 0) -> str:
    return f"https://drive.google.com/drive/u/{_account(account)}/folders/" + _check(folder_id, DRIVE_ID, "Drive folder id")


def drive_file(file_id: str) -> str:
    return "https://drive.google.com/file/d/" + _check(file_id, DRIVE_ID, "Drive file id") + "/view"


def doc_url(kind: str, file_id: str, mode: str = "edit") -> str:
    if kind not in DOC_KINDS:
        raise ValueError(f"unknown kind {kind!r}; one of {', '.join(DOC_KINDS)}")
    if mode not in DOC_MODES or (mode == "viewform" and kind != "form"):
        raise ValueError(f"mode {mode!r} does not apply to {kind!r}")
    return f"https://docs.google.com/{DOC_KINDS[kind]}/d/" + _check(file_id, DRIVE_ID, "file id") + "/" + mode


def doc_export(kind: str, file_id: str, fmt: str, gid: str | None = None) -> str:
    """Export link (a download). Undocumented convention: if it fails, use File > Download."""
    if kind not in EXPORTS:
        raise ValueError(f"export applies to {', '.join(EXPORTS)}, not {kind!r}")
    if fmt not in EXPORTS[kind]:
        raise ValueError(f"{kind} cannot export as {fmt!r}; one of {', '.join(EXPORTS[kind])}")
    base = f"https://docs.google.com/{DOC_KINDS[kind]}/d/" + _check(file_id, DRIVE_ID, "file id")
    if kind == "slides":
        return f"{base}/export/{fmt}"
    query = {"format": fmt}
    if gid is not None:
        if kind != "sheet":
            raise ValueError("gid applies to sheets only")
        query["gid"] = _check(str(gid), re.compile(r"\d{1,12}"), "sheet gid")
    return f"{base}/export?" + _query(query)


def doc_new(kind: str) -> str:
    if kind not in NEW_SHORTCUTS:
        raise ValueError(f"unknown kind {kind!r}")
    return NEW_SHORTCUTS[kind]


def form_responses(form_id: str) -> str:
    return doc_url("form", form_id, "edit") + "#responses"


# --- Calendar, Tasks, Contacts ---------------------------------------------------------

CAL_VIEWS = ("day", "week", "month", "year", "agenda")


def calendar_view(view: str = "week", date: str | None = None, account: int = 0) -> str:
    """date is YYYY-MM-DD; omitted means today."""
    if view not in CAL_VIEWS:
        raise ValueError(f"unknown Calendar view {view!r}; one of {', '.join(CAL_VIEWS)}")
    url = f"https://calendar.google.com/calendar/u/{_account(account)}/r/{view}"
    if date:
        y, m, d = _check(date, re.compile(r"\d{4}-\d{2}-\d{2}"), "date YYYY-MM-DD").split("-")
        url += f"/{int(y)}/{int(m)}/{int(d)}"
    return url


def calendar_search(query: str, account: int = 0) -> str:
    return f"https://calendar.google.com/calendar/u/{_account(account)}/r/search?q=" + quote(_text(query, "query", 500), safe="")


def calendar_new_event(title: str, start: str, end: str, details: str = "", location: str = "",
                       guests=(), ctz: str = "", account: int = 0) -> str:
    """Pre-filled event editor. Nothing is created until Save; guests make Save send invitations.

    start/end: YYYYMMDD (all-day, end exclusive) or YYYYMMDDTHHMMSS[Z].
    """
    s, e = _check(start, CAL_STAMP, "start stamp"), _check(end, CAL_STAMP, "end stamp")
    if len(s) != len(e) or e <= s:
        raise ValueError("start and end must be the same form and end must be after start")
    params = {"action": "TEMPLATE", "text": _text(title, "title", 1024), "dates": f"{s}/{e}",
              "details": _text(details, "details", 8000), "location": _text(location, "location", 1024),
              "add": _emails(guests, "guest"), "ctz": _check(ctz, TZ, "time zone") if ctz else ""}
    return f"https://calendar.google.com/calendar/u/{_account(account)}/render?" + _query(params)


def tasks_home(account: int = 0) -> str:
    """Tasks on the web is 'Tasks in Calendar' (support.google.com/tasks/answer/7675772)."""
    return f"https://calendar.google.com/calendar/u/{_account(account)}/r/tasks"


def contacts_url(view: str = "home", value: str = "", account: int = 0) -> str:
    base = f"https://contacts.google.com/u/{_account(account)}"
    if view == "home":
        return base + "/"
    if view == "search":
        return base + "/search/" + _path_text(value, "query", 300)
    if view == "person":
        return base + "/person/" + _check(value, re.compile(r"[A-Za-z0-9_-]{6,64}"), "contact id")
    if view in ("new", "frequent", "directory", "trash", "merge"):
        return base + "/" + view
    raise ValueError(f"unknown Contacts view {view!r}")


# --- Google Scholar ---------------------------------------------------------------------

SCHOLAR = "https://scholar.google.com"


def scholar_search(query: str, ylo: str | None = None, yhi: str | None = None, by_date: bool = False,
                   start: int = 0, hl: str = "en") -> str:
    """One results page. Paging is human-paced (references/sites/google-scholar.md)."""
    year = re.compile(r"\d{4}")
    start = int(start)
    if start < 0 or start % 10 or start > 90:
        raise ValueError("start must be 0, 10, ... 90: never page deeper than 10 pages")
    params = {"hl": _check(hl, re.compile(r"[a-z]{2}(?:-[A-Z]{2})?"), "language"),
              "q": _text(query, "query", 256),
              "as_ylo": _check(str(ylo), year, "year") if ylo else None,
              "as_yhi": _check(str(yhi), year, "year") if yhi else None,
              "scisbd": "1" if str(by_date).lower() in ("1", "true", "yes") else None,
              "start": str(start) if start else None}
    return f"{SCHOLAR}/scholar?" + _query(params)


def scholar_cited_by(cites_id: str, hl: str = "en") -> str:
    return f"{SCHOLAR}/scholar?" + _query({"cites": _check(cites_id, SCHOLAR_NUM, "cites id"), "hl": hl})


def scholar_versions(cluster_id: str, hl: str = "en") -> str:
    return f"{SCHOLAR}/scholar?" + _query({"cluster": _check(cluster_id, SCHOLAR_NUM, "cluster id"), "hl": hl})


def scholar_author(user_id: str, hl: str = "en") -> str:
    return f"{SCHOLAR}/citations?" + _query({"user": _check(user_id, SCHOLAR_USER, "profile id"), "hl": hl})


def scholar_page(page: str) -> str:
    pages = {"library": "/scholar?scilib=1", "alerts": "/scholar_alerts?view_op=list_alerts",
             "settings": "/scholar_settings", "profile": "/citations", "home": "/"}
    if page not in pages:
        raise ValueError(f"unknown Scholar page {page!r}; one of {', '.join(pages)}")
    return SCHOLAR + pages[page]


# --- arXiv ------------------------------------------------------------------------------

ARXIV = "https://arxiv.org"
ARXIV_LISTS = re.compile(r"new|\d{4}|\d{4}-\d{2}")
ARXIV_SIZES = ("25", "50", "100", "200")
ARXIV_FIELDS = ("all", "title", "author", "abstract", "comments", "journal_ref", "acm_class", "msc_class",
                "report_num", "paper_id", "doi", "orcid", "author_id")


def arxiv_id(paper_id: str) -> str:
    paper_id = paper_id.strip()
    if paper_id.lower().startswith("arxiv:"):
        paper_id = paper_id[6:]
    if ARXIV_NEW.fullmatch(paper_id) or ARXIV_OLD.fullmatch(paper_id):
        return paper_id
    raise ValueError(f"not an arXiv identifier: {paper_id!r}")


def arxiv_abs(paper_id: str) -> str:
    return f"{ARXIV}/abs/{arxiv_id(paper_id)}"


def arxiv_pdf(paper_id: str) -> str:
    return f"{ARXIV}/pdf/{arxiv_id(paper_id)}"


def arxiv_html(paper_id: str) -> str:
    return f"{ARXIV}/html/{arxiv_id(paper_id)}"


def arxiv_bibtex(paper_id: str) -> str:
    return f"{ARXIV}/bibtex/{arxiv_id(paper_id)}"


def arxiv_listing(category: str, when: str = "new", skip: int = 0, show: int = 50) -> str:
    _check(category, ARXIV_CAT, "arXiv category")
    _check(when, ARXIV_LISTS, "listing (new, YYYY or YYYY-MM)")
    url = f"{ARXIV}/list/{category}/{when}"
    # Validated whenever either is passed, not only for a dated listing: `show=7` on the
    # default `new` was accepted and silently dropped, so a caller asking for 200 results
    # got 50 with no signal — while the same bad value was refused for a year listing.
    if skip or show != 50:
        if str(show) not in ARXIV_SIZES:
            raise ValueError("show must be 25, 50, 100 or 200")
        if int(skip) < 0:
            raise ValueError("skip must be >= 0")
        url += "?" + _query({"skip": str(int(skip)), "show": str(show)})
    return url


def arxiv_search(query: str, field: str = "all", size: int = 50, newest_first: bool = False) -> str:
    if field not in ARXIV_FIELDS:
        raise ValueError(f"unknown arXiv search field {field!r}")
    if str(size) not in ARXIV_SIZES:
        raise ValueError("size must be 25, 50, 100 or 200")
    order = "-announced_date_first" if str(newest_first).lower() in ("1", "true", "yes") else ""
    return f"{ARXIV}/search/?" + _query({"query": _text(query, "query", 500), "searchtype": field,
                                         "abstracts": "show", "order": order, "size": str(size)})


# --- YouTube and Studio -----------------------------------------------------------------

YT = "https://www.youtube.com"
YT_FEEDS = {"home": "/", "subscriptions": "/feed/subscriptions", "history": "/feed/history",
            "playlists": "/feed/playlists", "library": "/feed/you", "watch_later": "/playlist?list=WL",
            "liked": "/playlist?list=LL"}
STUDIO = "https://studio.youtube.com"


def yt_search(query: str) -> str:
    return f"{YT}/results?search_query=" + quote_plus(_text(query, "query", 300), safe="")


def yt_watch(video_id: str, t: int | None = None, playlist: str | None = None, index: int | None = None) -> str:
    params = {"v": _check(video_id, YT_VIDEO, "YouTube video id")}
    if playlist:
        params["list"] = _check(playlist, YT_LIST, "playlist id")
        if index is not None:
            params["index"] = str(max(1, int(index)))
    if t is not None:
        if int(t) < 0:
            raise ValueError("t must be >= 0 seconds")
        params["t"] = f"{int(t)}s"
    return f"{YT}/watch?" + _query(params)


def yt_playlist(playlist: str) -> str:
    return f"{YT}/playlist?list=" + _check(playlist, YT_LIST, "playlist id")


def yt_channel(handle: str, tab: str = "") -> str:
    handle = handle[1:] if handle.startswith("@") else handle
    tabs = ("", "videos", "shorts", "streams", "playlists", "community", "about")
    if tab not in tabs:
        raise ValueError(f"unknown channel tab {tab!r}")
    return f"{YT}/@" + _check(handle, YT_HANDLE, "channel handle") + (f"/{tab}" if tab else "")


def yt_feed(name: str) -> str:
    if name not in YT_FEEDS:
        raise ValueError(f"unknown feed {name!r}; one of {', '.join(YT_FEEDS)}")
    return YT + YT_FEEDS[name]


def studio_url(view: str = "dashboard", video_id: str = "") -> str:
    if view == "dashboard":
        return STUDIO + "/"
    if view in ("edit", "analytics", "comments", "editor", "translations"):
        return f"{STUDIO}/video/" + _check(video_id, YT_VIDEO, "YouTube video id") + "/" + view
    if view == "upload":
        return YT + "/upload"
    raise ValueError(f"unknown Studio view {view!r}")


# --- command line -----------------------------------------------------------------------

SJ = "https://www.sj.se"
SJ_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def sj_journey(origin: str, destination: str, date: str) -> str:
    """SJ journey search for one date (travellers are app state, not URL state)."""
    _check(date, SJ_DATE, "date (YYYY-MM-DD)")
    return (f"{SJ}/en/search-journey/choose-journey/"
            + _path_text(origin, "origin") + "/"
            + _path_text(destination, "destination") + f"/{date}")


# --- GitHub ----------------------------------------------------------------------------

GITHUB = "https://github.com"
GITHUB_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")
GITHUB_SEARCH_TYPES = ("repositories", "issues", "pullrequests", "users")


def github_repo(owner: str, repo: str) -> str:
    """GitHub repository page (owner/repo)."""
    return (f"{GITHUB}/" + _check(owner, GITHUB_NAME, "owner")
            + "/" + _check(repo, GITHUB_NAME, "repository"))


def github_issues(owner: str, repo: str) -> str:
    """Open issues list of a repository."""
    return github_repo(owner, repo) + "/issues"


def github_pulls(owner: str, repo: str) -> str:
    """Open pull requests list of a repository."""
    return github_repo(owner, repo) + "/pulls"


def github_search(query: str, kind: str = "repositories") -> str:
    """GitHub search; kind: repositories, issues, pullrequests or users."""
    if not isinstance(kind, str) or kind not in GITHUB_SEARCH_TYPES:
        raise ValueError(f"kind must be one of {', '.join(GITHUB_SEARCH_TYPES)}: {kind!r}")
    return GITHUB + "/search?" + _query({"q": _text(query, "query", 200), "type": kind})


# --- Travel: flights, comparison search, lodging ----------------------------------------

GOOGLE_FLIGHTS = "https://www.google.com/travel/flights"
SKYSCANNER = "https://www.skyscanner.net"
OPODO = "https://www.opodo.es/travel/#results"
BOOKING = "https://www.booking.com"
AIRBNB = "https://www.airbnb.com"
IATA = re.compile(r"[A-Z]{3}")
ISO_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
CUR = re.compile(r"[A-Z]{3}")
# A language tag, not free text: `lang` was the one Booking parameter that reached the
# query unvalidated while every other builder checks its arguments.
LANG = re.compile(r"[a-z]{2}(?:-[a-z]{2})?")
# Verified on 2026-10-15 by reading the filtered pages: 203 returns hostels and 201
# returns apartments. Other Booking property-type ids exist but were not verified here.
BOOKING_PROPERTY_TYPES = {"hostels": "203", "apartments": "201"}


def _iso_to_sky(date: str) -> str:
    """Skyscanner's path form: YYYY-MM-DD -> YYMMDD."""
    _check(date, ISO_DAY, "date (YYYY-MM-DD)")
    return date[2:4] + date[5:7] + date[8:10]


def google_flights_search(origin: str, destination: str, depart: str, ret: str | None = None,
                          currency: str = "EUR") -> str:
    """Google Flights natural-language search.

    Travellers are deliberately absent from the URL: probed 2026-10-15, adding
    "for 2 adults" to the query left the traveller control reading 1 passenger and
    the prices on the one-adult round trip. Apply them in the page (the pack's
    `passengers` action) before reading any total.
    """
    _check(depart, ISO_DAY, "depart (YYYY-MM-DD)")
    if ret is not None:
        _check(ret, ISO_DAY, "ret (YYYY-MM-DD)")
        if ret < depart:
            raise ValueError("ret must not be before depart")
    _check(currency, CUR, "currency")
    origin_code = _check(_text(origin, "origin", 40).upper(), IATA, "origin (IATA code)")
    dest_code = _check(_text(destination, "destination", 40).upper(), IATA, "destination (IATA code)")
    phrase = f"Flights from {origin_code} to {dest_code} on {depart}"
    if ret:
        phrase += f" through {ret}"
    return GOOGLE_FLIGHTS + "?" + _query({"q": phrase, "curr": currency, "hl": "en"})


def skyscanner_search(origin: str, destination: str, depart: str, ret: str | None = None,
                      adults: int = 1, currency: str = "EUR", market: str = "ES",
                      locale: str = "en-GB") -> str:
    """Skyscanner search. Travellers and dates ARE URL state here (verified 2026-10-15).

    The `.net` host redirects to the reader's market domain and carries a session
    handoff in the query; the pack's recipe reads the final URL rather than
    re-navigating.
    """
    origin_code = _check(_text(origin, "origin", 40).upper(), IATA, "origin (IATA code)")
    dest_code = _check(_text(destination, "destination", 40).upper(), IATA, "destination (IATA code)")
    path = f"/transport/flights/{origin_code.lower()}/{dest_code.lower()}/{_iso_to_sky(depart)}"
    if ret:
        if ret < depart:
            raise ValueError("ret must not be before depart")
        path += f"/{_iso_to_sky(ret)}"
    if not 1 <= int(adults) <= 9:
        raise ValueError("adults must be 1-9")
    _check(currency, CUR, "currency")
    return SKYSCANNER + path + "/?" + _query({
        "adultsv2": int(adults), "cabinclass": "economy", "currency": currency,
        "locale": locale, "market": market,
    })


def opodo_flights_search(origin: str, destination: str, depart: str, ret: str | None = None,
                         adults: int = 1) -> str:
    """Opodo Spain flight results. Route, dates and adults are URL state (verified 2026-10-27).

    The results app is under `/travel/#results/`; both airport codes and Opodo's
    internal numeric airport ids work in `from` and `to`. This builder deliberately
    uses the stable IATA codes. Opodo's displayed headline can be a Prime/member
    price and is per passenger, so the site pack reads both prices and the basis.
    """
    _check(depart, ISO_DAY, "depart (YYYY-MM-DD)")
    if ret is not None:
        _check(ret, ISO_DAY, "ret (YYYY-MM-DD)")
        if ret < depart:
            raise ValueError("ret must not be before depart")
    origin_code = _check(_text(origin, "origin", 40).upper(), IATA, "origin (IATA code)")
    dest_code = _check(_text(destination, "destination", 40).upper(), IATA, "destination (IATA code)")
    if not 1 <= int(adults) <= 9:
        raise ValueError("adults must be 1-9")
    parts = [
        f"type={'R' if ret else 'O'}",
        f"from={origin_code}",
        f"to={dest_code}",
        f"dep={depart}",
    ]
    if ret:
        parts.append(f"ret={ret}")
    parts.extend([
        f"adults={int(adults)}",
        "buyPath=FLIGHTS_HOME_SEARCH_FORM",
        "internalSearch=true",
    ])
    return OPODO + "/" + ";".join(parts)


def booking_search(destination: str, checkin: str, checkout: str, adults: int = 2,
                   rooms: int = 1, children: int = 0, currency: str = "EUR",
                   lang: str = "en-us", property_type: str | None = None) -> str:
    """Booking.com search-results page — no account, no login (verified 2026-10-15).

    `property_type` narrows to a kind of stay: `hostels` or `apartments` (the two ids
    verified here). Anything else is refused rather than guessed, because an invented
    filter id silently returns the unfiltered search.
    """
    _check(checkin, ISO_DAY, "checkin (YYYY-MM-DD)")
    _check(checkout, ISO_DAY, "checkout (YYYY-MM-DD)")
    if checkout <= checkin:
        raise ValueError("checkout must be after checkin")
    _check(currency, CUR, "currency")
    _check(lang, LANG, "lang (e.g. en-us)")
    # Bounded at both ends, like the Skyscanner and Airbnb builders: a nonsense occupancy
    # reached the live search page instead of refusing.
    if not 1 <= int(adults) <= 30:
        raise ValueError("adults must be 1-30")
    if not 0 <= int(children) <= 20:
        raise ValueError("children must be 0-20")
    if not 1 <= int(rooms) <= 10:
        raise ValueError("rooms must be 1-10")
    query = {
        "ss": _text(destination, "destination", 120), "checkin": checkin, "checkout": checkout,
        "group_adults": int(adults), "no_rooms": int(rooms), "group_children": int(children),
        "selected_currency": currency, "lang": lang,
    }
    if property_type is not None:
        if property_type not in BOOKING_PROPERTY_TYPES:
            raise ValueError(
                f"property_type must be one of {', '.join(sorted(BOOKING_PROPERTY_TYPES))} "
                f"or omitted; {property_type!r} is not a verified filter")
        query["nflt"] = "ht_id=" + BOOKING_PROPERTY_TYPES[property_type]
    return BOOKING + "/searchresults.html?" + _query(query)


def airbnb_search(city: str, country: str, checkin: str, checkout: str, adults: int = 1,
                  region: str | None = None) -> str:
    """Airbnb homes search for a city (verified 2026-10-15: the path is City--Country).

    The page states a total for the stay on each card, and the cleaning and service
    fees are separate from what the card shows — read them before comparing.
    Supply a region when the city name is ambiguous: Kanazawa needs
    ``region="Ishikawa"`` or Airbnb resolves it to a same-named place in Tokushima.
    """
    _check(checkin, ISO_DAY, "checkin (YYYY-MM-DD)")
    _check(checkout, ISO_DAY, "checkout (YYYY-MM-DD)")
    if checkout <= checkin:
        raise ValueError("checkout must be after checkin")
    if not 1 <= int(adults) <= 16:
        raise ValueError("adults must be 1-16")
    def slug(value: str, label: str) -> str:
        text = _text(value, label, 80).strip()
        if not text:
            raise ValueError(f"{label} must not be empty")
        return quote(text.replace(" ", "-"), safe="-")

    place = [slug(city, "city")]
    if region is not None:
        place.append(slug(region, "region"))
    place.append(slug(country, "country"))
    return (f"{AIRBNB}/s/{'--'.join(place)}/homes?"
            + _query({"checkin": checkin, "checkout": checkout, "adults": int(adults)}))


BUILDERS = {name: fn for name, fn in sorted(globals().items())
            if inspect.isfunction(fn) and not name.startswith("_") and fn.__module__ == __name__
            and name not in ("main", "arxiv_id")}
LIST_ARGS = {"to", "cc", "bcc", "guests"}


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    if argv[0] == "--list":
        for name, fn in BUILDERS.items():
            print(f"{name}{inspect.signature(fn)}")
        return 0
    name, rest = argv[0], argv[1:]
    if name not in BUILDERS:
        print(f"urls: unknown builder {name!r}; run with --list", file=sys.stderr)
        return 2
    args, kwargs = [], {}
    for item in rest:
        key, sep, value = item.partition("=")
        if sep and re.fullmatch(r"[a-z_]+", key):
            kwargs[key] = value.split(",") if key in LIST_ARGS else value
        else:
            args.append(item)
    try:
        print(BUILDERS[name](*args, **kwargs))
    except (TypeError, ValueError) as exc:
        print(f"urls: refused: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
