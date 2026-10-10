"""Open-Meteo weather client (keyless, free — PLAN §4).

Provides hourly forecast with rain-window detection.
Tests use recorded fixture payloads; no live calls in tests.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

# Barcelona default (PLAN §1)
DEFAULT_LAT = 41.39
DEFAULT_LON = 2.17


@dataclass
class HourlyWeather:
    time: str  # ISO 8601
    temperature_c: float
    precipitation_mm: float
    weather_code: int
    wind_speed_kmh: float

    @property
    def is_rain(self) -> bool:
        return self.precipitation_mm > 0.1


@dataclass
class RainWindow:
    start: str
    end: str
    max_precipitation_mm: float


@dataclass
class WeatherReport:
    location: str
    current_temp_c: float
    current_weather: str
    high_c: float
    low_c: float
    rain_windows: list[RainWindow] = field(default_factory=list)
    hourly: list[HourlyWeather] = field(default_factory=list)

    @property
    def one_liner(self) -> str:
        rain = (
            f"Rain {self.rain_windows[0].start[11:16]}–{self.rain_windows[0].end[11:16]}"
            if self.rain_windows
            else "No rain"
        )
        return f"{self.current_weather} {self.current_temp_c:.0f}°C (H:{self.high_c:.0f}° L:{self.low_c:.0f}°) · {rain}"


@dataclass(frozen=True)
class NamedWeatherReport:
    """Weather report paired with the human-facing place name."""

    city: str
    report: WeatherReport


def _parse_open_meteo(
    data: dict[str, Any], lat: float = DEFAULT_LAT, lon: float = DEFAULT_LON
) -> WeatherReport:
    """Parse Open-Meteo JSON response into a WeatherReport."""
    hourly_data = data.get("hourly", {})
    times = hourly_data.get("time", [])
    temps = hourly_data.get("temperature_2m", [])
    precips = hourly_data.get("precipitation", [])
    codes = hourly_data.get("weather_code", [])
    winds = hourly_data.get("wind_speed_10m", [])

    n = min(len(times), len(temps), len(precips), len(codes), 48)
    hourly: list[HourlyWeather] = []
    for i in range(n):
        hourly.append(
            HourlyWeather(
                time=times[i],
                temperature_c=float(temps[i]) if i < len(temps) else 0.0,
                precipitation_mm=float(precips[i]) if i < len(precips) else 0.0,
                weather_code=int(codes[i]) if i < len(codes) else 0,
                wind_speed_kmh=float(winds[i]) if i < len(winds) else 0.0,
            )
        )

    # Current conditions: prefer Open-Meteo's real-time `current` block (updated
    # every ~15 min). Falling back to hourly[0] is wrong for live use — hourly[0]
    # is 00:00 (midnight) of today, so it reported the overnight low as "now".
    current_block = data.get("current")
    if isinstance(current_block, dict) and current_block.get("temperature_2m") is not None:
        current = HourlyWeather(
            time=str(current_block.get("time") or datetime.now(UTC).isoformat()),
            temperature_c=float(current_block["temperature_2m"]),
            precipitation_mm=float(current_block.get("precipitation") or 0.0),
            weather_code=int(current_block.get("weather_code") or 0),
            wind_speed_kmh=float(current_block.get("wind_speed_10m") or 0.0),
        )
    elif hourly:
        current = hourly[0]
    else:
        current = HourlyWeather(
            time=datetime.now(UTC).isoformat(),
            temperature_c=0.0,
            precipitation_mm=0.0,
            weather_code=0,
            wind_speed_kmh=0.0,
        )

    temps_list = [h.temperature_c for h in hourly]
    high = max(temps_list) if temps_list else current.temperature_c
    low = min(temps_list) if temps_list else current.temperature_c

    # Detect rain windows (consecutive hours with precipitation)
    rain_windows: list[RainWindow] = []
    window_start: str | None = None
    window_max: float = 0.0
    for h in hourly:
        if h.is_rain:
            if window_start is None:
                window_start = h.time
            window_max = max(window_max, h.precipitation_mm)
        elif window_start is not None:
            rain_windows.append(
                RainWindow(
                    start=window_start,
                    end=h.time,
                    max_precipitation_mm=window_max,
                )
            )
            window_start = None
            window_max = 0.0
    # Close any open window
    if window_start is not None and hourly:
        rain_windows.append(
            RainWindow(
                start=window_start,
                end=hourly[-1].time,
                max_precipitation_mm=window_max,
            )
        )

    return WeatherReport(
        location=f"{lat:.2f},{lon:.2f}",
        current_temp_c=current.temperature_c,
        current_weather=_weather_code_to_text(current.weather_code),
        high_c=high,
        low_c=low,
        rain_windows=rain_windows,
        hourly=hourly,
    )


def fetch_weather_from_json(json_text: str) -> WeatherReport:
    """Parse weather from recorded JSON fixture (offline path)."""
    return _parse_open_meteo(json.loads(json_text))


async def fetch_weather_live(
    lat: float = DEFAULT_LAT,
    lon: float = DEFAULT_LON,
) -> WeatherReport:
    """Fetch live weather from Open-Meteo (requires network — not called in tests)."""
    from urllib.parse import urlencode

    import httpx

    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,precipitation,weather_code,wind_speed_10m",
        "hourly": "temperature_2m,precipitation,weather_code,wind_speed_10m",
        "timezone": "Europe/Madrid",
        "forecast_days": 2,
    }
    url = f"{OPEN_METEO_URL}?{urlencode(params)}"
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        return _parse_open_meteo(resp.json(), lat, lon)


def _weather_code_to_text(code: int) -> str:
    """Map WMO weather code to human-readable text."""
    mapping: dict[int, str] = {
        0: "Clear",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Slight snow",
        73: "Moderate snow",
        75: "Heavy snow",
        80: "Slight showers",
        81: "Moderate showers",
        82: "Violent showers",
        95: "Thunderstorm",
        96: "T-storm + slight hail",
        99: "T-storm + heavy hail",
    }
    return mapping.get(code, f"Code {code}")
