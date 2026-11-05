"""Keyless fetchers: the facts a trip needs that no page has to be driven for.

Public holidays and climate normals both have free, keyless, worldwide endpoints, and
both are the kind of fact a plan must not guess:

* a holiday decides whether a museum, a market or a pharmacy is open, and which week
  is expensive;
* a monthly normal decides whether the walking city works in that month at all.

Three more join them, each verified reachable without a key on 2026-10-15: exchange
rates (the ECB's published daily reference set), a Wikivoyage summary for a place, and
OpenStreetMap points of interest through Overpass — the last one carrying ODbL
attribution, because that is the licence the data ships under.

The discipline is the app's own (the briefing fetchers set it): a browser-like
User-Agent, a hard timeout, at most two retries, spacing between requests, and a stop
after a second 429. The opener is injectable, so the tests never touch the network and
a failure is reported rather than swallowed.
"""

from __future__ import annotations

import datetime as _dt
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

HOLIDAYS = "https://date.nager.at/api/v3/PublicHolidays/{year}/{country}"
CLIMATE = ("https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}"
           "&start_date={start}&end_date={end}"
           "&daily=temperature_2m_mean,precipitation_sum&timezone=auto")
FX = "https://api.frankfurter.app/latest?from={base}&to={symbols}"
WIKIVOYAGE = "https://{lang}.wikivoyage.org/api/rest_v1/page/summary/{title}"
OVERPASS = "https://overpass-api.de/api/interpreter?data={query}"
POI_QUERY = '[out:json][timeout:25];node["{key}"="{value}"]({south},{west},{north},{east});out {limit};'
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
# Overpass answers HTTP 406 to a browser-like agent (measured 2026-10-15): it wants a
# caller that identifies itself. A page fetch wants the opposite. So the agent is
# chosen per endpoint rather than set once.
OVERPASS_UA = "personal-crew-tripdesk/0.1 (personal trip planning; one request per trip)"
TIMEOUT = 30
SLOW_TIMEOUT = 60          # Overpass is slow by design, not by failure
MAX_RETRIES = 2
INTER_REQUEST_DELAY = 2.5
RETRY_STATUSES = {429, 502, 503, 504}
# No endpoint here answers with more than a few hundred kilobytes. A cap turns "this
# server sent 20 MB into memory and then `json.loads`" into a refusal, and the deadline
# turns "this server is dripping one byte every 600 ms" into one too — urllib's timeout
# is per socket read, not a wall clock, so `timeout=1` once returned after 2.4 s.
MAX_BYTES = 8 * 1024 * 1024
CHUNK = 64 * 1024


class FetchError(RuntimeError):
    """A read that failed, with the reason kept intact."""


def user_agent_for(url: str) -> str:
    """The agent this endpoint will accept."""
    return OVERPASS_UA if "overpass" in url else UA


def validate_url(url: str) -> None:
    """Refuse a URL the guard will not fetch, with the reason it gave.

    The guard is the app's own (`lib/sloplib`): syntax, scheme against an allow-list, DNS
    answers that must all be globally routable, and a per-domain rate limit. `fetch` did
    not use it, so the documented "URLGuard validates every URL" was not true on this
    path.
    """
    from .paths import use_agent_core  # noqa: PLC0415

    use_agent_core()
    from sloplib.url_guard import URLGuard  # noqa: PLC0415

    verdict = URLGuard().validate(url)
    if not verdict.allowed:
        raise FetchError(f"{url}: refused by the URL guard — {verdict.reason}")


class _GuardedRedirectHandler(urllib.request.HTTPRedirectHandler):
    """A redirect target is validated like any other URL, never followed on trust."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001, ARG002
        from .paths import use_agent_core  # noqa: PLC0415

        use_agent_core()
        from sloplib.url_guard import URLGuard  # noqa: PLC0415

        verdict = URLGuard().validate_redirect(req.full_url, newurl)
        if not verdict.allowed:
            raise FetchError(f"redirect to {newurl} refused by the URL guard — {verdict.reason}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _default_opener(url: str, timeout: int = TIMEOUT,
                    validate: Callable[[str], None] | None = None) -> tuple[int, bytes]:
    # `validate` is injectable so the size cap and the deadline can be exercised against a
    # local server: the real guard refuses loopback, which is the point of it.
    (validate or validate_url)(url)
    request = urllib.request.Request(url, headers={"User-Agent": user_agent_for(url)})
    opener = urllib.request.build_opener(_GuardedRedirectHandler)
    with opener.open(request, timeout=timeout) as response:
        declared = response.headers.get("Content-Length")
        if declared and declared.isdigit() and int(declared) > MAX_BYTES:
            raise FetchError(f"{url}: {declared} bytes declared, over the {MAX_BYTES} byte cap")
        deadline = time.monotonic() + timeout
        chunks: list[bytes] = []
        total = 0
        # `read(n)` blocks until n bytes arrive or the connection closes, and a socket that
        # receives one byte every 600 ms never trips urllib's per-recv timeout — measured:
        # `timeout=1` returned after 60.7 s, when the server itself gave up. `read1` returns
        # what is available, so the deadline below is checked while the answer arrives.
        reader = getattr(response, "read1", None) or response.read
        while True:
            chunk = reader(CHUNK)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_BYTES:
                raise FetchError(f"{url}: answer passed the {MAX_BYTES} byte cap — refused rather than buffered")
            if time.monotonic() > deadline:
                raise FetchError(f"{url}: still arriving after {timeout}s — a read is not a wall clock")
            chunks.append(chunk)
        return response.status, b"".join(chunks)


def get_json(url: str, *, opener: Callable[[str], tuple[int, bytes]] | None = None,
             sleep: Callable[[float], None] = time.sleep, timeout: int = TIMEOUT) -> Any:
    """Fetch and parse JSON, retrying a rate-limit twice and then stopping."""
    opener = opener or (lambda target: _default_opener(target, timeout))
    attempts = 0
    while True:
        attempts += 1
        try:
            status, body = opener(url)
        except urllib.error.HTTPError as exc:  # noqa: PERF203 - the status decides
            if exc.code in RETRY_STATUSES and attempts <= MAX_RETRIES:
                sleep(INTER_REQUEST_DELAY)
                continue
            raise FetchError(f"HTTP {exc.code} from {url}") from exc
        except TimeoutError as exc:
            # A slow read is worth one more try; a service that stays silent is not.
            if attempts <= MAX_RETRIES:
                sleep(INTER_REQUEST_DELAY)
                continue
            raise FetchError(f"timed out after {attempts} attempts: {url}") from exc
        except Exception as exc:  # noqa: BLE001 - the caller decides what to do
            raise FetchError(f"{type(exc).__name__} from {url}: {exc}") from exc
        if status in RETRY_STATUSES:
            if attempts <= MAX_RETRIES:
                sleep(INTER_REQUEST_DELAY)
                continue
            raise FetchError(f"HTTP {status} from {url} after {attempts} attempts")
        try:
            return json.loads(body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise FetchError(f"unreadable JSON from {url}") from exc


def holidays(country: str, year: int, *, opener=None, sleep=time.sleep) -> list[dict]:
    """Public holidays for a country and year, as the endpoint states them."""
    if not (2 <= len(country) <= 3):
        raise FetchError(f"bad country code: {country!r}")
    payload = get_json(HOLIDAYS.format(year=int(year), country=country.upper()), opener=opener, sleep=sleep)
    if not isinstance(payload, list):
        raise FetchError("the holidays endpoint did not return a list")
    return [
        {"date": item.get("date"), "name": item.get("localName") or item.get("name"),
         "national": item.get("global"), "counties": item.get("counties")}
        for item in payload if isinstance(item, dict)
    ]


#: The archive trails the calendar by several days and answers HTTP 400 for any
#: window reaching past its newest day, so a request is clamped to this lag.
ARCHIVE_LAG_DAYS = 7


def clamp_archive_window(start: str, end: str, *, today: _dt.date | None = None) -> tuple[str, str]:
    """Clamp ``end`` to the newest day the archive can serve.

    A future window (e.g. normals for next year's May) is a normal request; the
    caller wants a historical baseline, so ask for the observed past instead of
    letting the archive refuse the whole call.
    """
    newest = (today or _dt.date.today()) - _dt.timedelta(days=ARCHIVE_LAG_DAYS)
    try:
        last = _dt.date.fromisoformat(str(end))
        first = _dt.date.fromisoformat(str(start))
    except ValueError as exc:
        raise FetchError(f"climate window needs ISO dates: {exc}") from exc
    if first > newest:
        raise FetchError(
            f"climate window starts {start}, after the newest archive day {newest}; "
            "use a past window for normals"
        )
    return start, min(last, newest).isoformat()


def climate_normals(latitude: float, longitude: float, start: str, end: str, *,
                    opener=None, sleep=time.sleep) -> dict:
    """Monthly normals aggregated from the archive's daily observations.

    ``end`` is clamped to the newest archive day (see :func:`clamp_archive_window`).

    Open-Meteo's monthly archive vocabulary rejects `precipitation_sum`, while
    its daily endpoint provides both variables. Aggregate here so callers keep
    the documented monthly shape.
    """
    start, end = clamp_archive_window(start, end)
    payload = get_json(
        CLIMATE.format(lat=float(latitude), lon=float(longitude), start=start, end=end),
        opener=opener, sleep=sleep,
    )
    if not isinstance(payload, dict) or not isinstance(payload.get("daily"), dict):
        raise FetchError("the climate endpoint did not return daily data")
    daily = payload["daily"]
    times = daily.get("time") or []
    temperatures = daily.get("temperature_2m_mean") or []
    precipitation = daily.get("precipitation_sum") or []
    if len(times) != len(temperatures) or len(times) != len(precipitation):
        raise FetchError("the climate endpoint returned daily arrays of different lengths")

    grouped: dict[str, dict[str, list[float]]] = {}
    for index, stamp in enumerate(times):
        month = str(stamp)[:7]
        if len(month) != 7:
            raise FetchError(f"the climate endpoint returned an invalid date: {stamp!r}")
        bucket = grouped.setdefault(month, {"temperature": [], "precipitation": []})
        temperature = temperatures[index]
        rain = precipitation[index]
        if temperature is not None:
            bucket["temperature"].append(float(temperature))
        if rain is not None:
            bucket["precipitation"].append(float(rain))

    months = []
    mean_temperature = []
    monthly_precipitation = []
    for month in sorted(grouped):
        bucket = grouped[month]
        if not bucket["temperature"]:
            continue
        months.append(month)
        mean_temperature.append(
            round(sum(bucket["temperature"]) / len(bucket["temperature"]), 2)
        )
        monthly_precipitation.append(
            round(sum(bucket["precipitation"]), 2)
            if bucket["precipitation"] else None
        )
    if not months:
        raise FetchError("the climate endpoint returned no usable daily observations")

    daily_units = payload.get("daily_units") or {}
    return {
        "units": {
            "temperature_2m_mean": daily_units.get("temperature_2m_mean"),
            "precipitation_sum": daily_units.get("precipitation_sum"),
        },
        "months": months,
        "mean_temperature": mean_temperature,
        "precipitation": monthly_precipitation,
        "window": {"start": start, "end": end},
    }


def month_summary(normals: dict, month: int) -> dict:
    """Normal temperature and normal monthly precipitation for one calendar month."""
    times = normals.get("months") or []
    temps = normals.get("mean_temperature") or []
    rain = normals.get("precipitation") or []
    picked = [(temps[i], rain[i]) for i, stamp in enumerate(times)
              if len(str(stamp)) >= 7 and str(stamp)[5:7] == f"{month:02d}" and i < len(temps)]
    if not picked:
        return {"month": month, "samples": 0, "mean_temperature": None, "precipitation_total": None}
    warm = [p[0] for p in picked if p[0] is not None]
    wet = [p[1] for p in picked if p[1] is not None]
    return {
        "month": month,
        "samples": len(picked),
        "mean_temperature": round(sum(warm) / len(warm), 1) if warm else None,
        "precipitation_total": round(sum(wet) / len(wet), 1) if wet else None,
    }


def fx_rates(base: str = "EUR", symbols: tuple[str, ...] = ("USD",), *, opener=None,
             sleep=time.sleep) -> dict:
    """Published reference rates for one day, with the date the publisher states."""
    if not base or len(base) != 3:
        raise FetchError(f"bad base currency: {base!r}")
    wanted = [s.upper() for s in symbols if s]
    if not wanted:
        raise FetchError("no target currencies asked for")
    payload = get_json(FX.format(base=base.upper(), symbols=",".join(wanted)), opener=opener, sleep=sleep)
    if not isinstance(payload, dict) or "rates" not in payload:
        raise FetchError("the rates endpoint did not return a rate table")
    return {"base": payload.get("base"), "date": payload.get("date"), "rates": payload.get("rates") or {}}


def wikivoyage_summary(title: str, *, lang: str = "en", opener=None, sleep=time.sleep) -> dict:
    """The travel-guide summary of a place: context, never a source for a price or an hour."""
    if not str(title or "").strip():
        raise FetchError("a summary needs a title")
    payload = get_json(
        WIKIVOYAGE.format(lang=lang, title=urllib.parse.quote(str(title).strip().replace(" ", "_"), safe="")),
        opener=opener, sleep=sleep,
    )
    if not isinstance(payload, dict) or not payload.get("extract"):
        raise FetchError("the summary endpoint returned no extract")
    return {
        "title": payload.get("title"),
        "extract": payload.get("extract"),
        "url": ((payload.get("content_urls") or {}).get("desktop") or {}).get("page"),
        "licence": "Wikivoyage text is CC BY-SA — attribute it, and never use it for a price or an hour",
    }


def _bbox(latitude: float, longitude: float, radius_m: int) -> tuple[float, float, float, float]:
    dlat = radius_m / 111_320.0
    dlon = radius_m / (111_320.0 * max(math.cos(math.radians(latitude)), 0.01))
    return latitude - dlat, longitude - dlon, latitude + dlat, longitude + dlon


def pois(latitude: float, longitude: float, *, radius_m: int = 800, key: str = "tourism",
         value: str = "museum", limit: int = 20, opener=None, sleep=time.sleep) -> list[dict]:
    """Points of interest near a coordinate, from OpenStreetMap via Overpass.

    ODbL: the records come back with their licence and the attribution the data
    requires, so a plan cannot print a POI without it.
    """
    if not (1 <= int(limit) <= 100):
        raise FetchError("limit must be 1-100: Overpass is a shared service")
    if not (1 <= int(radius_m) <= 5000):
        raise FetchError("radius must be 1-5000 m")
    south, west, north, east = _bbox(float(latitude), float(longitude), int(radius_m))
    query = POI_QUERY.format(key=key, value=value, south=south, west=west, north=north, east=east, limit=int(limit))
    payload = get_json(OVERPASS.format(query=urllib.parse.quote(query)), opener=opener, sleep=sleep,
                       timeout=SLOW_TIMEOUT)
    if not isinstance(payload, dict) or "elements" not in payload:
        raise FetchError("Overpass did not return elements")
    out = []
    for element in payload["elements"][: int(limit)]:
        tags = element.get("tags") or {}
        name = tags.get("name") or tags.get("name:en")
        if not name:
            continue
        out.append({
            "name": name,
            "kind": f"{tags.get('tourism') or tags.get('amenity') or key}",
            "latitude": element.get("lat"),
            "longitude": element.get("lon"),
            "attribution": "© OpenStreetMap contributors (ODbL)",
        })
    return out
