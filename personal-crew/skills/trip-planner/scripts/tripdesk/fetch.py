"""Keyless fetchers: two facts a trip needs that no page has to be driven for.

Public holidays and climate normals both have free, keyless, worldwide endpoints, and
both are the kind of fact a plan must not guess:

* a holiday decides whether a museum, a market or a pharmacy is open, and which week
  is expensive;
* a monthly normal decides whether the walking city works in that month at all.

The discipline is the app's own (the briefing fetchers set it): a browser-like
User-Agent, a hard timeout, at most two retries, spacing between requests, and a stop
after a second 429. The opener is injectable, so the tests never touch the network and
a failure is reported rather than swallowed.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any, Callable

HOLIDAYS = "https://date.nager.at/api/v3/PublicHolidays/{year}/{country}"
CLIMATE = ("https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}"
           "&start_date={start}&end_date={end}&monthly=temperature_2m_mean,precipitation_sum&timezone=auto")
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
TIMEOUT = 30
MAX_RETRIES = 2
INTER_REQUEST_DELAY = 2.5
RETRY_STATUSES = {429, 503}


class FetchError(RuntimeError):
    """A read that failed, with the reason kept intact."""


def _default_opener(url: str) -> tuple[int, bytes]:
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return response.status, response.read()


def get_json(url: str, *, opener: Callable[[str], tuple[int, bytes]] | None = None,
             sleep: Callable[[float], None] = time.sleep) -> Any:
    """Fetch and parse JSON, retrying a rate-limit twice and then stopping."""
    opener = opener or _default_opener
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


def climate_normals(latitude: float, longitude: float, start: str, end: str, *,
                    opener=None, sleep=time.sleep) -> dict:
    """Monthly means over the years asked for. A normal, not a forecast."""
    payload = get_json(
        CLIMATE.format(lat=float(latitude), lon=float(longitude), start=start, end=end),
        opener=opener, sleep=sleep,
    )
    if not isinstance(payload, dict) or "monthly" not in payload:
        raise FetchError("the climate endpoint did not return monthly data")
    monthly = payload["monthly"]
    return {
        "units": {k: payload.get(k + "_units") for k in ("temperature_2m_mean", "precipitation_sum")},
        "months": monthly.get("time") or [],
        "mean_temperature": monthly.get("temperature_2m_mean") or [],
        "precipitation": monthly.get("precipitation_sum") or [],
        "window": {"start": start, "end": end},
    }


def month_summary(normals: dict, month: int) -> dict:
    """Mean temperature and total precipitation for one calendar month."""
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
        "precipitation_total": round(sum(wet), 1) if wet else None,
    }
