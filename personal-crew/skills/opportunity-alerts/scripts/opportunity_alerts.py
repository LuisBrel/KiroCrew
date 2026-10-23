#!/usr/bin/env python3
"""Deterministic, event-only opportunity watches for Personal Crew.

The module owns the watch contract, page reading, transition detection,
deduplication, state and message rendering. The host cron owns delivery through
KiroCrew's native iMessage owner-DM route, with the dashboard notification as its
fallback.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
from html.parser import HTMLParser
import ipaddress
import json
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager
from typing import Any, Callable

SCHEMA = 1
KINDS = {"travel", "ticket", "event", "deal", "custom"}
FIELDS = {"price", "presence"}
MAX_OPTIONS = 8
MAX_CHECKPOINTS = 8
MAX_URL_CHARS = 2_048
MAX_BODY_BYTES = 2_000_000
MAX_PAGE_TEXT = 250_000
MAX_MESSAGE_EVENTS = 6
MAX_MESSAGE_LINES = 24
MAX_MESSAGE_CHARS = 3_500
MAX_HISTORY_LINES = 1_000
HISTORY_KEEP_DAYS = 90
DEFAULT_APP_ROOT = pathlib.Path(__file__).resolve().parents[3]
USER_AGENT = "PersonalCrew-OpportunityWatch/0.5 (+local KiroCrew app)"
_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+){0,12}$")
_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
_CURRENCY_CODES = ("EUR", "SEK", "NOK", "DKK", "USD", "GBP", "CHF", "JPY")
_CURRENCY_SYMBOLS = {"€": "EUR", "£": "GBP"}
_PRICE_PATTERNS = (
    re.compile(
        r"(?P<pre>" + "|".join(_CURRENCY_CODES) + r"|€|£)"
        r"\s*(?P<amount>\d[\d\s.,]*)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?P<amount>\d[\d\s.,]*)\s*"
        r"(?P<post>" + "|".join(_CURRENCY_CODES) + r"|€|£)",
        re.IGNORECASE,
    ),
)
_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_WATCH_KEYS = {
    "schema", "slug", "kind", "title", "subtitle", "enabled", "expires_at",
    "schedule", "delivery", "failure_notice_after", "notify_recovery",
    "options", "checkpoints",
}
_OPTION_KEYS = {
    "id", "label", "url", "lane", "fields", "match", "require_text",
    "price_currency", "price_strategy", "wait_ms", "trigger", "action_label",
}
_CHECKPOINT_KEYS = {"id", "label", "at", "url"}


class WatchError(ValueError):
    """A watch cannot be used safely."""


def _reject_unknown(value: dict[str, Any], allowed: set[str], label: str) -> None:
    unknown = sorted(set(value) - allowed)
    if unknown:
        raise WatchError(f"{label} has unknown key(s): {', '.join(unknown)}")


def _strict_bool(value: object, label: str) -> bool:
    if not isinstance(value, bool):
        raise WatchError(f"{label} must be true or false")
    return value


@contextmanager
def _watch_lock(state_dir: pathlib.Path):
    """Serialize state writes for one watch when run by multiple processes."""
    state_dir.mkdir(parents=True, exist_ok=True)
    handle = (state_dir / ".lock").open("a+", encoding="utf-8")
    try:
        try:
            import fcntl
        except ImportError:
            yield
            return
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        yield
    finally:
        try:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        except (ImportError, OSError):
            pass
        handle.close()


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def iso(value: dt.datetime | None) -> str | None:
    return value.astimezone(dt.timezone.utc).isoformat(timespec="seconds") if value else None


def parse_when(value: object, label: str) -> dt.datetime:
    try:
        parsed = dt.datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise WatchError(f"{label} must be an ISO timestamp") from None
    if parsed.tzinfo is None:
        parsed = parsed.astimezone()
    return parsed


def clean_text(value: object, limit: int) -> str:
    text = _CTRL_RE.sub("", str(value or "")).strip()
    return text[:limit]


def clean_message_line(value: object, limit: int) -> str:
    """Keep intentional two-space indents while dropping invisible control text."""
    text = _CTRL_RE.sub("", str(value or "")).rstrip()
    return text[:limit]


def normalize_https_url(raw: object) -> str:
    text = str(raw or "").strip()
    if len(text) > MAX_URL_CHARS:
        raise WatchError(f"URL must be at most {MAX_URL_CHARS} characters")
    try:
        parsed = urllib.parse.urlsplit(text)
        _ = parsed.port
    except ValueError:
        raise WatchError("URL is malformed") from None
    if parsed.scheme.lower() != "https":
        raise WatchError("only public HTTPS URLs are allowed")
    if not parsed.hostname or parsed.username or parsed.password:
        raise WatchError("URL must name a public host with no credentials")
    if parsed.port:
        raise WatchError("URLs with an explicit port are refused")
    try:
        literal = ipaddress.ip_address(parsed.hostname)
    except ValueError:
        literal = None
    if literal is not None and not literal.is_global:
        raise WatchError("local and private-network URLs are refused")
    return urllib.parse.urlunsplit(
        (parsed.scheme.lower(), parsed.netloc.lower(), parsed.path or "/", parsed.query, "")
    )


def _public_host(host: str) -> None:
    try:
        records = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise WatchError(f"host cannot be resolved ({type(exc).__name__})") from None
    addresses = {record[4][0] for record in records}
    if not addresses:
        raise WatchError("host cannot be resolved")
    for address in addresses:
        try:
            parsed = ipaddress.ip_address(address.split("%", 1)[0])
        except ValueError:
            raise WatchError("host resolved to an unreadable address") from None
        if not parsed.is_global:
            raise WatchError("host resolves to a local or private address")


def _money(value: dict[str, Any]) -> str:
    amount = float(value["amount"])
    currency = str(value.get("currency") or "")
    if currency in ("EUR", "USD", "GBP"):
        prefix = {"EUR": "€", "USD": "$", "GBP": "£"}[currency]
        body = f"{amount:,.0f}" if amount.is_integer() else f"{amount:,.2f}"
        return prefix + body
    body = f"{amount:,.0f}" if amount.is_integer() else f"{amount:,.2f}"
    return f"{currency} {body}".strip()


def _signed_money(amount: float, currency: str) -> str:
    sign = "+" if amount > 0 else "−"
    return sign + _money({"amount": abs(amount), "currency": currency})


def _number_text(value: object, label: str, *, minimum: float, maximum: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise WatchError(f"{label} must be a number") from None
    if not minimum <= number <= maximum:
        raise WatchError(f"{label} must be between {minimum:g} and {maximum:g}")
    return number


def _normalize_trigger(raw: object, option_id: str) -> dict[str, Any]:
    trigger = raw if raw is not None else {}
    if not isinstance(trigger, dict):
        raise WatchError(f"option {option_id!r}: trigger must be an object")
    allowed = {
        "presence",
        "price_direction",
        "price_delta_percent",
        "price_delta_amount",
        "max_price",
        "notify_on_first",
    }
    extra = sorted(set(trigger) - allowed)
    if extra:
        raise WatchError(f"option {option_id!r}: unknown trigger keys: {', '.join(extra)}")
    out = {
        "presence": str(trigger.get("presence") or "appear").lower(),
        "price_direction": str(trigger.get("price_direction") or "down").lower(),
        "notify_on_first": bool(trigger.get("notify_on_first", False)),
    }
    if out["presence"] not in {"appear", "disappear", "both"}:
        raise WatchError(f"option {option_id!r}: trigger.presence must be appear, disappear or both")
    if out["price_direction"] not in {"down", "up", "both"}:
        raise WatchError(f"option {option_id!r}: trigger.price_direction must be down, up or both")
    if "price_delta_percent" in trigger:
        out["price_delta_percent"] = _number_text(
            trigger["price_delta_percent"],
            f"option {option_id!r}: trigger.price_delta_percent",
            minimum=0.1,
            maximum=100,
        )
    if "price_delta_amount" in trigger:
        value = trigger["price_delta_amount"]
        if not isinstance(value, dict):
            raise WatchError(f"option {option_id!r}: trigger.price_delta_amount must be an object")
        amount = _number_text(
            value.get("amount"),
            f"option {option_id!r}: trigger.price_delta_amount.amount",
            minimum=0,
            maximum=1_000_000_000,
        )
        currency = clean_text(value.get("currency"), 3).upper()
        if currency not in _CURRENCY_CODES:
            raise WatchError(f"option {option_id!r}: price_delta_amount needs an ISO currency")
        out["price_delta_amount"] = {"amount": amount, "currency": currency}
    if "max_price" in trigger:
        value = trigger["max_price"]
        if not isinstance(value, dict):
            raise WatchError(f"option {option_id!r}: trigger.max_price must be an object")
        amount = _number_text(
            value.get("amount"),
            f"option {option_id!r}: trigger.max_price.amount",
            minimum=0,
            maximum=1_000_000_000,
        )
        currency = clean_text(value.get("currency"), 3).upper()
        if currency not in _CURRENCY_CODES:
            raise WatchError(f"option {option_id!r}: max_price needs an ISO currency")
        out["max_price"] = {"amount": amount, "currency": currency}
    return out


def validate_watch(raw: object) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise WatchError("watch must be a JSON object")
    _reject_unknown(raw, _WATCH_KEYS, "watch")
    if raw.get("schema") != SCHEMA:
        raise WatchError(f"schema must be {SCHEMA}")
    slug = clean_text(raw.get("slug"), 64)
    if not _SLUG_RE.fullmatch(slug):
        raise WatchError("slug must be lowercase kebab-case, 2-64 characters")
    kind = clean_text(raw.get("kind"), 16).lower()
    if kind not in KINDS:
        raise WatchError("kind must be travel, ticket, event, deal or custom")
    title = clean_text(raw.get("title"), 120)
    if len(title) < 2:
        raise WatchError("title is required")
    subtitle = clean_text(raw.get("subtitle"), 180)
    expires_at = parse_when(raw.get("expires_at"), "expires_at")
    enabled = _strict_bool(raw.get("enabled", True), "enabled")

    schedule = raw.get("schedule") or {}
    if not isinstance(schedule, dict):
        raise WatchError("schedule must be an object")
    _reject_unknown(schedule, {"every_minutes"}, "schedule")
    every_minutes = int(_number_text(
        schedule.get("every_minutes", 30),
        "schedule.every_minutes",
        minimum=5,
        maximum=1440,
    ))

    delivery = raw.get("delivery") or {}
    if not isinstance(delivery, dict):
        raise WatchError("delivery must be an object")
    _reject_unknown(delivery, {"mode", "cooldown_minutes"}, "delivery")
    mode = clean_text(delivery.get("mode") or "owner-imessage", 32).lower()
    if mode != "owner-imessage":
        raise WatchError("delivery.mode must be owner-imessage")
    cooldown = int(_number_text(
        delivery.get("cooldown_minutes", 360),
        "delivery.cooldown_minutes",
        minimum=0,
        maximum=10080,
    ))

    failure_after = int(_number_text(
        raw.get("failure_notice_after", 2),
        "failure_notice_after",
        minimum=1,
        maximum=10,
    ))
    notify_recovery = _strict_bool(raw.get("notify_recovery", False), "notify_recovery")

    options_in = raw.get("options")
    if not isinstance(options_in, list) or not 1 <= len(options_in) <= MAX_OPTIONS:
        raise WatchError(f"options must contain 1-{MAX_OPTIONS} entries")
    options: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, item in enumerate(options_in):
        if not isinstance(item, dict):
            raise WatchError(f"options[{index}] must be an object")
        _reject_unknown(item, _OPTION_KEYS, f"options[{index}]")
        option_id = clean_text(item.get("id"), 64).lower()
        if not _ID_RE.fullmatch(option_id):
            raise WatchError(f"options[{index}].id must be lowercase kebab-case")
        if option_id in seen:
            raise WatchError(f"option id {option_id!r} appears twice")
        seen.add(option_id)
        label = clean_text(item.get("label"), 120)
        if not label:
            raise WatchError(f"option {option_id!r}: label is required")
        url = normalize_https_url(item.get("url"))
        lane = clean_text(item.get("lane") or "http", 16).lower()
        if lane not in {"http", "browser"}:
            raise WatchError(f"option {option_id!r}: lane must be http or browser")
        fields = item.get("fields")
        if not isinstance(fields, list) or not fields:
            raise WatchError(f"option {option_id!r}: fields must be a non-empty list")
        fields = [clean_text(value, 16).lower() for value in fields]
        if len(set(fields)) != len(fields) or not set(fields) <= FIELDS:
            raise WatchError(f"option {option_id!r}: fields must be unique values from {sorted(FIELDS)}")
        match = clean_text(item.get("match"), 200)
        if not match:
            # The literal is the subject boundary for both presence and price.
            # Scanning every currency token on an unrelated page is how a watch
            # invents a "deal", so a price-only page must still state the item.
            raise WatchError(f"option {option_id!r}: match is required")
        price_currency = clean_text(item.get("price_currency"), 3).upper()
        if price_currency and price_currency not in _CURRENCY_CODES:
            raise WatchError(f"option {option_id!r}: price_currency must be an ISO code")
        price_strategy = clean_text(item.get("price_strategy") or "lowest", 16).lower()
        if price_strategy not in {"lowest", "first"}:
            raise WatchError(f"option {option_id!r}: price_strategy must be lowest or first")
        wait_ms = int(_number_text(
            item.get("wait_ms", 7000),
            f"option {option_id!r}: wait_ms",
            minimum=1000,
            maximum=30000,
        ))
        trigger = _normalize_trigger(item.get("trigger"), option_id)
        if "price" in fields:
            if not (
                "price_delta_percent" in trigger
                or "price_delta_amount" in trigger
                or "max_price" in trigger
                or trigger["notify_on_first"]
            ):
                raise WatchError(
                    f"option {option_id!r}: price needs a delta or max_price trigger"
                )
        options.append({
            "id": option_id,
            "label": label,
            "url": url,
            "lane": lane,
            "fields": fields,
            "match": match,
            "require_text": clean_text(item.get("require_text"), 300),
            "price_currency": price_currency,
            "price_strategy": price_strategy,
            "wait_ms": wait_ms,
            "trigger": trigger,
            "action_label": clean_text(item.get("action_label") or "Open page", 60),
        })

    checkpoints_in = raw.get("checkpoints") or []
    if not isinstance(checkpoints_in, list) or len(checkpoints_in) > MAX_CHECKPOINTS:
        raise WatchError(f"checkpoints must be a list of at most {MAX_CHECKPOINTS}")
    checkpoints: list[dict[str, Any]] = []
    checkpoint_ids: set[str] = set()
    for index, item in enumerate(checkpoints_in):
        if not isinstance(item, dict):
            raise WatchError(f"checkpoints[{index}] must be an object")
        _reject_unknown(item, _CHECKPOINT_KEYS, f"checkpoints[{index}]")
        checkpoint_id = clean_text(item.get("id"), 64).lower()
        if not _ID_RE.fullmatch(checkpoint_id) or checkpoint_id in checkpoint_ids:
            raise WatchError(f"checkpoints[{index}].id must be unique lowercase kebab-case")
        checkpoint_ids.add(checkpoint_id)
        checkpoints.append({
            "id": checkpoint_id,
            "label": clean_text(item.get("label") or "Scheduled check", 120),
            "at": parse_when(item.get("at"), f"checkpoints[{index}].at"),
            "url": normalize_https_url(item.get("url")) if item.get("url") else "",
        })

    return {
        "schema": SCHEMA,
        "slug": slug,
        "kind": kind,
        "title": title,
        "subtitle": subtitle,
        "enabled": enabled,
        "expires_at": expires_at,
        "schedule": {"every_minutes": every_minutes},
        "delivery": {"mode": mode, "cooldown_minutes": cooldown},
        "failure_notice_after": failure_after,
        "notify_recovery": notify_recovery,
        "options": options,
        "checkpoints": checkpoints,
    }


class _PageText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in {"script", "style", "noscript", "svg"}:
            self.skip += 1
        elif not self.skip and tag.lower() in {"br", "p", "li", "tr", "h1", "h2", "h3", "div"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"script", "style", "noscript", "svg"} and self.skip:
            self.skip -= 1

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.parts.append(data)


def html_to_text(raw: str) -> str:
    parser = _PageText()
    try:
        parser.feed(raw[:MAX_BODY_BYTES])
        parser.close()
    except Exception:
        return clean_text(html.unescape(raw), MAX_PAGE_TEXT)
    text = html.unescape(" ".join(parser.parts))
    return clean_text(re.sub(r"\s+", " ", text), MAX_PAGE_TEXT)


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        safe = normalize_https_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, safe)


def fetch_page(url: str, *, timeout: float = 25.0) -> dict[str, Any]:
    safe_url = normalize_https_url(url)
    parsed = urllib.parse.urlsplit(safe_url)
    _public_host(parsed.hostname or "")
    request = urllib.request.Request(
        safe_url,
        headers={"User-Agent": USER_AGENT, "Accept": "text/html,text/plain,application/xhtml+xml"},
    )
    opener = urllib.request.build_opener(_SafeRedirect())
    try:
        with opener.open(request, timeout=timeout) as response:
            final = normalize_https_url(response.geturl())
            if urllib.parse.urlsplit(final).hostname != parsed.hostname:
                raise WatchError("redirect changed host")
            content_type = str(response.headers.get("Content-Type") or "").lower()
            if content_type and not any(
                token in content_type
                for token in ("text/html", "text/plain", "application/xhtml+xml", "application/json")
            ):
                return {"ok": False, "status": getattr(response, "status", None),
                        "blocked": f"unsupported_content_type:{content_type[:60]}", "text": ""}
            data = response.read(MAX_BODY_BYTES + 1)
            if len(data) > MAX_BODY_BYTES:
                return {"ok": False, "status": getattr(response, "status", None),
                        "blocked": "body_too_large", "text": ""}
            charset = response.headers.get_content_charset() or "utf-8"
            decoded = data.decode(charset, errors="replace")
            return {"ok": True, "status": getattr(response, "status", 200), "blocked": None,
                    "text": decoded}
    except WatchError as exc:
        return {"ok": False, "status": None, "blocked": str(exc), "text": ""}
    except urllib.error.HTTPError as exc:
        return {"ok": False, "status": exc.code, "blocked": f"http_{exc.code}", "text": ""}
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {"ok": False, "status": None, "blocked": f"fetch_failed:{type(exc).__name__}", "text": ""}


def _browser_script(url: str, wait_ms: int, slug: str) -> str:
    return (
        f'const task = await taskSpace("opportunity-alerts {slug}");\n'
        'const page = (await task.pages())[0] || task.page("p1");\n'
        f"await reuseOrGoto(page, {json.dumps(url)});\n"
        f"await page.waitForTimeout({int(wait_ms)});\n"
        'const data = await page.evaluate("({ text: (document.body && document.body.innerText || \'\').slice(0, 250000) })");\n'
        'console.log("OPPORTUNITY_ALERT " + JSON.stringify(data));\n'
        "await task.finish({ keep: [] });\n"
    )


def browser_read(
    option: dict[str, Any],
    *,
    app_root: pathlib.Path,
    slug: str,
    runner: Callable[[pathlib.Path, str, float], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    runner = runner or _run_ego
    script = _browser_script(option["url"], option["wait_ms"], slug)
    result = runner(app_root, script, max(60.0, option["wait_ms"] / 1000.0 + 45.0))
    if not result.get("ok"):
        return {"ok": False, "status": None,
                "blocked": f"browser:{result.get('reason') or 'failed'}", "text": ""}
    data = result.get("data") or {}
    text = data.get("text") if isinstance(data, dict) else ""
    if not isinstance(text, str) or not text.strip():
        return {"ok": False, "status": None, "blocked": "browser:page_text_empty", "text": ""}
    return {"ok": True, "status": 200, "blocked": None, "text": text[:MAX_PAGE_TEXT]}


def _run_ego(app_root: pathlib.Path, script: str, timeout: float) -> dict[str, Any]:
    runner = app_root / "vendor-skills" / "ego-browser" / "tools" / "run_ego.py"
    if not runner.is_file():
        return {"ok": False, "reason": "ego_runner_not_found"}
    try:
        done = subprocess.run(
            [sys.executable, "-B", str(runner), "--helpers", "--timeout", str(int(timeout))],
            input=script,
            capture_output=True,
            text=True,
            timeout=timeout + 20,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "reason": "ego_timeout"}
    except OSError as exc:
        return {"ok": False, "reason": f"ego_unavailable:{type(exc).__name__}"}
    if done.returncode:
        tail = ((done.stderr or done.stdout or "").strip().splitlines() or [""])[-1]
        return {"ok": False, "reason": f"ego_exit_{done.returncode}:{clean_text(tail, 100)}"}
    marker = "OPPORTUNITY_ALERT "
    for stream in (done.stderr or "", done.stdout or ""):
        for line in reversed(stream.splitlines()):
            at = line.find(marker)
            if at < 0:
                continue
            try:
                return {"ok": True, "data": json.loads(line[at + len(marker):].strip())}
            except ValueError:
                return {"ok": False, "reason": "unreadable_browser_output"}
    return {"ok": False, "reason": "no_browser_output"}


def normalize_amount(raw: str) -> float | None:
    text = re.sub(r"[\s\u00a0]", "", raw)
    if not text or not re.search(r"\d", text):
        return None
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        parts = text.split(",")
        text = text.replace(",", "") if len(parts[-1]) == 3 else text.replace(",", ".")
    elif "." in text:
        parts = text.split(".")
        if len(parts) > 2 or (len(parts[-1]) == 3 and len("".join(parts[:-1])) <= 3):
            text = "".join(parts)
    try:
        return float(text)
    except ValueError:
        return None


def parse_prices(text: str) -> dict[str, Any]:
    found: list[dict[str, Any]] = []
    for pattern in _PRICE_PATTERNS:
        for match in pattern.finditer(text or ""):
            token = match.groupdict().get("pre") or match.groupdict().get("post") or ""
            currency = _CURRENCY_SYMBOLS.get(token, token.upper())
            amount = normalize_amount(match.group("amount"))
            if amount is not None:
                found.append({
                    "amount": amount,
                    "currency": currency,
                    "raw": match.group(0).strip(),
                    "start": match.start(),
                })
    currencies = {item["currency"] for item in found}
    if not found:
        return {"ok": False, "reason": "price_not_stated"}
    if len(currencies) > 1:
        return {"ok": False, "reason": "multiple_currencies:" + ",".join(sorted(currencies))}
    return {"ok": True, "prices": found, "currency": next(iter(currencies))}


def _matching_windows(text: str, needle: str, *, radius: int = 350,
                      limit: int = 8) -> list[tuple[int, int, int]]:
    """Bounded windows and match positions around the watched literal."""
    if not text or not needle:
        return []
    lowered = text.casefold()
    target = needle.casefold()
    spans: list[tuple[int, int, int]] = []
    start = 0
    while len(spans) < limit:
        at = lowered.find(target, start)
        if at < 0:
            break
        spans.append((max(0, at - radius), min(len(text), at + len(target) + radius), at))
        start = at + max(1, len(target))
    return spans


def _price_for_option(text: str, option: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    windows = _matching_windows(text, option["match"])
    if not windows:
        return None, "matched_item_not_stated"
    candidates: list[tuple[int, dict[str, Any]]] = []
    failures: list[str] = []
    for left, right, at in windows:
        parsed = parse_prices(text[left:right])
        if not parsed["ok"]:
            failures.append(parsed["reason"])
            continue
        for item in parsed["prices"]:
            distance = abs((left + item["start"]) - at)
            candidates.append((distance, item))
    if not candidates:
        return None, failures[0] if failures else "matched_item_price_not_stated"
    wanted = option["price_currency"]
    selected = [item for _, item in sorted(candidates, key=lambda row: row[0])]
    if wanted:
        selected = [item for item in selected if item["currency"] == wanted]
    if not selected:
        return None, f"price_currency_not_stated:{wanted or 'any'}"
    if len({item["currency"] for item in selected}) != 1:
        return None, "multiple_currencies"
    value = selected[0] if option["price_strategy"] == "first" else min(selected, key=lambda x: x["amount"])
    return {"amount": value["amount"], "currency": value["currency"], "raw": value["raw"]}, None


def read_option(
    option: dict[str, Any],
    *,
    app_root: pathlib.Path,
    slug: str,
    fetch: Callable[[str], dict[str, Any]] = fetch_page,
    browser: Callable[..., dict[str, Any]] = browser_read,
) -> dict[str, Any]:
    raw = browser(option, app_root=app_root, slug=slug) if option["lane"] == "browser" else fetch(option["url"])
    if not raw.get("ok"):
        return {"id": option["id"], "label": option["label"], "status": "blocked",
                "reason": clean_text(raw.get("blocked") or "unreadable", 180), "values": {}}
    text = raw.get("text") or ""
    marker = option.get("require_text") or ""
    if marker and marker.casefold() not in text.casefold():
        return {"id": option["id"], "label": option["label"], "status": "blocked",
                "reason": "page_marker_missing", "values": {}}
    values: dict[str, Any] = {}
    has_presence = "presence" in option["fields"]
    presence_now = False
    ordered_fields = sorted(
        option["fields"],
        key=lambda field: {"presence": 0, "price": 1}.get(field, 2),
    )
    for field in ordered_fields:
        if field == "presence":
            needle = option["match"]
            occurrences = text.casefold().count(needle.casefold())
            presence_now = occurrences > 0
            values["presence"] = {"present": presence_now, "match": needle, "occurrences": occurrences}
        elif field == "price":
            price, reason = _price_for_option(text, option)
            if reason:
                if has_presence and not presence_now:
                    continue
                return {"id": option["id"], "label": option["label"], "status": "blocked",
                        "reason": reason, "values": {}}
            values["price"] = price
    return {"id": option["id"], "label": option["label"], "status": "ok",
            "reason": None, "values": values}


def _event_key(event: dict[str, Any]) -> str:
    parts = [event["type"], event.get("option", "")]
    for key in ("from", "to", "value", "present", "checkpoint", "episode"):
        value = event.get(key)
        if isinstance(value, dict):
            parts.append(f"{value.get('amount', value.get('value', value.get('present')))}:"
                         f"{value.get('currency', '')}")
        elif value is not None:
            parts.append(str(value))
    return "|".join(parts)


def _family(event: dict[str, Any]) -> str:
    return f"{event['type']}|{event.get('option', '')}"


def _price_move(option: dict[str, Any], old: dict[str, Any], new: dict[str, Any]) -> dict[str, Any] | None:
    if old.get("currency") != new.get("currency"):
        return None
    delta = float(new["amount"]) - float(old["amount"])
    if old["amount"]:
        percent = abs(delta) / float(old["amount"]) * 100
    else:
        percent = None
    trigger = option["trigger"]
    by_percent = (
        "price_delta_percent" in trigger
        and percent is not None
        and percent >= trigger["price_delta_percent"]
    )
    amount_trigger = trigger.get("price_delta_amount")
    by_amount = bool(
        amount_trigger
        and new["currency"] == amount_trigger["currency"]
        and abs(delta) >= amount_trigger["amount"]
    )
    if not (by_percent or by_amount):
        return None
    if delta < 0 and trigger["price_direction"] in {"down", "both"}:
        event_type = "price_drop"
    elif delta > 0 and trigger["price_direction"] in {"up", "both"}:
        event_type = "price_rise"
    else:
        return None
    return {
        "type": event_type,
        "option": option["id"],
        "label": option["label"],
        "from": old,
        "to": new,
        "delta": round(delta, 2),
        "percent": round(percent, 2) if percent is not None else None,
        "url": option["url"],
        "action_label": option["action_label"],
    }


def _first_read_events(option: dict[str, Any], values: dict[str, Any]) -> list[dict[str, Any]]:
    trigger = option["trigger"]
    if not trigger["notify_on_first"]:
        return []
    events: list[dict[str, Any]] = []
    presence = values.get("presence")
    if presence and presence["present"] and trigger["presence"] in {"appear", "both"}:
        events.append({
            "type": "presence_found", "option": option["id"], "label": option["label"],
            "to": presence, "url": option["url"], "action_label": option["action_label"],
        })
    price = values.get("price")
    target = trigger.get("max_price")
    if price and target and price["currency"] == target["currency"] and price["amount"] <= target["amount"]:
        events.append({
            "type": "price_target", "option": option["id"], "label": option["label"],
            "to": price, "target": target, "url": option["url"],
            "action_label": option["action_label"],
        })
    return events


def detect_events(
    watch: dict[str, Any],
    records: list[dict[str, Any]],
    previous: dict[str, Any],
    now: dt.datetime,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    previous_reads = previous.get("reads") or {}
    previous_failures = previous.get("failures") or {}
    failures: dict[str, int] = {}
    events: list[dict[str, Any]] = []
    alerts = previous.get("alerted") or []
    alerted_keys = {entry.get("key") for entry in alerts if isinstance(entry, dict)}
    cooldown_seconds = float(watch["delivery"]["cooldown_minutes"]) * 60
    last_family: dict[str, dt.datetime] = {}
    for entry in alerts:
        if not isinstance(entry, dict):
            continue
        try:
            at = dt.datetime.fromisoformat(str(entry.get("at")))
        except (TypeError, ValueError):
            continue
        family = str(entry.get("family") or "")
        if family and (family not in last_family or at > last_family[family]):
            last_family[family] = at

    def accepted(event: dict[str, Any]) -> bool:
        key = _event_key(event)
        if key in alerted_keys:
            return False
        if cooldown_seconds:
            last = last_family.get(_family(event))
            if last and (now - last).total_seconds() < cooldown_seconds:
                return False
        event["key"] = key
        event["family"] = _family(event)
        alerted_keys.add(key)
        last_family[event["family"]] = now
        return True

    for record in records:
        option = next(item for item in watch["options"] if item["id"] == record["id"])
        before = previous_reads.get(record["id"]) or {}
        if record["status"] != "ok":
            streak = int(previous_failures.get(record["id"], 0)) + 1
            failures[record["id"]] = streak
            if streak == watch["failure_notice_after"]:
                candidate = {
                    "type": "check_failed", "option": record["id"], "label": record["label"],
                    "reason": record["reason"], "last_good": before.get("values") or {},
                    "streak": streak, "episode": before.get("at") or "",
                    "url": option["url"],
                }
                if accepted(candidate):
                    events.append(candidate)
            continue
        failures[record["id"]] = 0
        current = record["values"]
        old_values = before.get("values") or {}
        if before.get("status") == "blocked" and watch["notify_recovery"]:
            candidate = {
                "type": "recovered", "option": record["id"], "label": record["label"],
                "url": option["url"],
            }
            if accepted(candidate):
                events.append(candidate)
        if not old_values:
            for candidate in _first_read_events(option, current):
                if accepted(candidate):
                    events.append(candidate)
            continue
        old_presence = old_values.get("presence")
        new_presence = current.get("presence")
        if old_presence is not None and new_presence is not None:
            if new_presence["present"] and not old_presence["present"] and option["trigger"]["presence"] in {"appear", "both"}:
                candidate = {
                    "type": "presence_found", "option": record["id"], "label": record["label"],
                    "from": old_presence, "to": new_presence, "url": option["url"],
                    "action_label": option["action_label"],
                }
                if accepted(candidate):
                    events.append(candidate)
            if old_presence["present"] and not new_presence["present"] and option["trigger"]["presence"] in {"disappear", "both"}:
                candidate = {
                    "type": "presence_gone", "option": record["id"], "label": record["label"],
                    "from": old_presence, "to": new_presence, "url": option["url"],
                }
                if accepted(candidate):
                    events.append(candidate)
        old_price = old_values.get("price")
        new_price = current.get("price")
        if old_price and new_price:
            candidate = _price_move(option, old_price, new_price)
            if candidate and accepted(candidate):
                events.append(candidate)
            target = option["trigger"].get("max_price")
            if (
                target
                and old_price["currency"] == target["currency"]
                and new_price["currency"] == target["currency"]
                and old_price["amount"] > target["amount"]
                and new_price["amount"] <= target["amount"]
            ):
                candidate = {
                    "type": "price_target", "option": record["id"], "label": record["label"],
                    "from": old_price, "to": new_price, "target": target,
                    "url": option["url"], "action_label": option["action_label"],
                }
                if accepted(candidate):
                    events.append(candidate)

    fired = set(previous.get("checkpoints_fired") or [])
    for checkpoint in watch["checkpoints"]:
        if checkpoint["id"] in fired or now < checkpoint["at"]:
            continue
        candidate = {
            "type": "checkpoint", "checkpoint": checkpoint["id"],
            "label": checkpoint["label"], "at": checkpoint["at"].isoformat(),
            "url": checkpoint.get("url") or "",
        }
        if accepted(candidate):
            events.append(candidate)
            fired.add(checkpoint["id"])
    return events, {
        "failures": failures,
        "checkpoints_fired": sorted(fired),
        "alerted": alerts,
    }


_HEADINGS = {
    "travel": ("🧭", "NEW OPTION"),
    "ticket": ("🎟️", "TICKETS FOUND"),
    "event": ("✨", "EVENT OPEN"),
    "deal": ("💸", "GOOD DEAL"),
    "custom": ("✨", "FOUND"),
}
_OPPORTUNITY_TYPES = {"presence_found", "price_drop", "price_target"}


def _heading(watch: dict[str, Any], events: list[dict[str, Any]]) -> str:
    types = {event["type"] for event in events}
    if types <= {"check_failed"}:
        return f"🔴 WATCH NEEDS ATTENTION — {watch['title']}"
    if types <= {"checkpoint"}:
        return f"⏰ CHECK NOW — {watch['title']}"
    if types <= {"presence_gone"}:
        return f"⚠️ GONE — {watch['title']}"
    if types <= {"recovered"}:
        return f"✅ WATCH RECOVERED — {watch['title']}"
    if types <= _OPPORTUNITY_TYPES:
        emoji, label = _HEADINGS[watch["kind"]]
        return f"{emoji} {label} — {watch['title']}"
    return f"⚠️ WATCH UPDATE — {watch['title']}"


def _single_event_lines(event: dict[str, Any]) -> list[str]:
    event_type = event["type"]
    label = event.get("label") or "Watch"
    lines: list[str] = []
    if event_type == "presence_found":
        lines.append(f"• {label} is available now.")
    elif event_type == "presence_gone":
        lines.append(f"• {label} is no longer listed.")
    elif event_type in {"price_drop", "price_rise"}:
        old, new = event["from"], event["to"]
        move = _signed_money(float(event["delta"]), new["currency"])
        if event.get("percent") is None:
            percent = ""
        else:
            sign = "−" if event_type == "price_drop" else "+"
            percent = f", {sign}{abs(float(event['percent'])):.1f}%"
        lines.append(f"• {label}: {_money(old)} → {_money(new)} ({move}{percent})")
    elif event_type == "price_target":
        lines.append(f"• {label}: {_money(event['to'])}, at or below your {_money(event['target'])} target.")
    elif event_type == "check_failed":
        lines.append(f"• {label} could not be read: {event.get('reason') or 'unreadable'}.")
        if event.get("last_good"):
            lines.append("  Last good result was kept; this is not a negative finding.")
    elif event_type == "recovered":
        lines.append(f"• {label} is readable again.")
    elif event_type == "checkpoint":
        lines.append(f"• {label}.")
    return lines


def _event_lines(events: list[dict[str, Any]]) -> list[str]:
    """One option block, even when several transitions fired for that option."""
    lines: list[str] = []
    moved = any(event["type"] in {"price_drop", "price_rise"} for event in events)
    for event in events:
        if event["type"] == "price_target" and moved:
            lines.append(
                f"  At or below your {_money(event['target'])} target."
            )
        else:
            lines.extend(_single_event_lines(event))
    url = next((str(event.get("url") or "") for event in events if event.get("url")), "")
    if url:
        action_event = next(
            (
                event for event in events
                if event["type"] in _OPPORTUNITY_TYPES and event.get("action_label")
            ),
            {},
        )
        action = action_event.get("action_label") if action_event else "Open"
        lines.append(f"  ↗ {action or 'Open'}: {url}")
    return lines


def _event_groups(events: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Group transitions for the same listing without changing first-seen order."""
    groups: list[list[dict[str, Any]]] = []
    positions: dict[str, int] = {}
    for index, event in enumerate(events):
        key = str(
            event.get("option")
            or event.get("label")
            or f"{event['type']}:{index}"
        )
        if key not in positions:
            positions[key] = len(groups)
            groups.append([])
        groups[positions[key]].append(event)
    return groups


def render_message(
    watch: dict[str, Any],
    events: list[dict[str, Any]],
    checked_at: dt.datetime,
) -> str:
    if not events:
        return ""
    local = checked_at.astimezone()
    base_lines = [_heading(watch, events)]
    if watch["subtitle"]:
        base_lines.append(watch["subtitle"])
    base_lines.append("")
    types = {event["type"] for event in events}
    if types <= {"check_failed"}:
        footer = ["", f"Next retry: about {watch['schedule']['every_minutes']} min"]
    else:
        footer = ["", f"Checked {local.strftime('%d %b · %H:%M')}"]
        if types & _OPPORTUNITY_TYPES:
            footer.append("No booking was made.")

    def compose(shown_groups: list[list[dict[str, Any]]]) -> str:
        lines = list(base_lines)
        for index, group in enumerate(shown_groups):
            if index:
                lines.append("")
            lines.extend(_event_lines(group))
        shown_updates = sum(len(group) for group in shown_groups)
        omitted = len(events) - shown_updates
        if omitted:
            lines += ["", f"Plus {omitted} more update(s) saved in watch state."]
        lines += footer
        return "\n".join(
            clean_message_line(
                line,
                MAX_URL_CHARS if line.lstrip().startswith("↗") else 500,
            )
            for line in lines
        ).strip()

    # Keep whole option blocks together. Choose by both line and character budget
    # so an overlong update cannot truncate the action link or booking footer.
    groups = _event_groups(events)
    candidates = groups[:MAX_MESSAGE_EVENTS]
    shown_groups: list[list[dict[str, Any]]] = []
    text = compose(shown_groups)
    for group in candidates:
        trial = compose(shown_groups + [group])
        if len(trial.splitlines()) > MAX_MESSAGE_LINES or len(trial) > MAX_MESSAGE_CHARS:
            break
        shown_groups.append(group)
        text = trial
    return text


def watch_path(app_root: pathlib.Path, slug: str) -> pathlib.Path:
    if not _SLUG_RE.fullmatch(slug):
        raise WatchError("slug must be lowercase kebab-case, 2-64 characters")
    return pathlib.Path(app_root) / "data" / "alerts" / slug / "watch.json"


def default_state_root(app_root: pathlib.Path) -> pathlib.Path:
    """State belongs under data/, the only app tree an update preserves."""
    return pathlib.Path(app_root) / "data" / "alerts" / "_state"


def state_path(state_root: pathlib.Path, slug: str) -> pathlib.Path:
    if not _SLUG_RE.fullmatch(slug):
        raise WatchError("slug must be lowercase kebab-case, 2-64 characters")
    return pathlib.Path(state_root) / slug


def load_watch(app_root: pathlib.Path, slug: str) -> dict[str, Any]:
    path = watch_path(app_root, slug)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise WatchError(f"no watch named {slug!r}") from None
    except (OSError, ValueError) as exc:
        raise WatchError(f"watch is unreadable ({type(exc).__name__})") from None
    watch = validate_watch(raw)
    if watch["slug"] != slug:
        raise WatchError("watch slug does not match its folder")
    return watch


def _read_state(path: pathlib.Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def _atomic_json(path: pathlib.Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def _append_history(path: pathlib.Path, entry: dict[str, Any], now: dt.datetime) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    keep: list[str] = []
    cutoff = now - dt.timedelta(days=HISTORY_KEEP_DAYS)
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                item = json.loads(line)
                at = dt.datetime.fromisoformat(str(item.get("at")))
            except (ValueError, TypeError):
                continue
            if at >= cutoff:
                keep.append(json.dumps(item, sort_keys=True))
    except OSError:
        pass
    keep.append(json.dumps(entry, sort_keys=True))
    path.write_text("\n".join(keep[-MAX_HISTORY_LINES:]) + "\n", encoding="utf-8")


def _run_watch_unlocked(
    *,
    app_root: pathlib.Path,
    slug: str,
    state_root: pathlib.Path,
    now: dt.datetime | None = None,
    dry: bool = False,
    fetch: Callable[[str], dict[str, Any]] = fetch_page,
    browser: Callable[..., dict[str, Any]] = browser_read,
    deliver: Callable[[str], tuple[bool, str]] | None = None,
    write_state: bool = True,
) -> tuple[dict[str, Any], int]:
    watch = load_watch(app_root, slug)
    now = now or utc_now()
    state_dir = state_path(state_root, slug)
    state = _read_state(state_dir / "last.json")
    if now >= watch["expires_at"]:
        return {"ok": True, "slug": slug, "expired": True, "alerts": [],
                "delivered": None, "message": ""}, 0
    records = [
        read_option(option, app_root=app_root, slug=slug, fetch=fetch, browser=browser)
        for option in watch["options"] if watch["enabled"]
    ]
    if not watch["enabled"]:
        return {"ok": True, "slug": slug, "disabled": True, "alerts": [],
                "delivered": None, "message": ""}, 0
    events, derived = detect_events(watch, records, state, now)
    pending = [event for event in state.get("pending_events") or [] if isinstance(event, dict)]
    all_events = pending + [event for event in events if event.get("key") not in {p.get("key") for p in pending}]
    message = render_message(watch, all_events, now)
    delivered: bool | None = None
    delivery_detail = ""
    exit_code = 0
    if message and not dry:
        if deliver is None:
            raise WatchError("live run needs a delivery function")
        try:
            delivered, delivery_detail = deliver(message)
        except Exception as exc:
            delivered, delivery_detail = False, f"delivery_error:{type(exc).__name__}"
        if not delivered:
            exit_code = 1
    if dry:
        delivery_detail = "dry"

    blocked = [record["id"] for record in records if record["status"] != "ok"]
    if records and len(blocked) == len(records):
        exit_code = 1
    if write_state and not dry:
        reads = dict(state.get("reads") or {})
        for record in records:
            previous = reads.get(record["id"]) or {}
            reads[record["id"]] = {
                "status": record["status"],
                "values": record["values"] if record["status"] == "ok" else previous.get("values") or {},
                "reason": record["reason"],
                "at": iso(now),
            }
        alerted = list(derived["alerted"])
        if delivered:
            alerted.extend({
                "key": event.get("key"),
                "family": event.get("family"),
                "at": iso(now),
            } for event in all_events if event.get("key"))
            alerted = [item for item in alerted if item.get("key")][-300:]
        pending_after = [] if delivered else all_events
        new_state = {
            "schema": 1,
            "slug": slug,
            "reads": reads,
            "failures": derived["failures"],
            "checkpoints_fired": derived["checkpoints_fired"],
            "alerted": alerted,
            "pending_events": pending_after,
            "last_run_at": iso(now),
            "last_ok_at": iso(now) if blocked != [o["id"] for o in watch["options"]] else state.get("last_ok_at"),
            "last_delivery": {"ok": delivered, "detail": delivery_detail, "at": iso(now)} if message else state.get("last_delivery"),
        }
        _atomic_json(state_dir / "last.json", new_state)
        _append_history(state_dir / "history.jsonl", {
            "at": iso(now), "slug": slug, "dry": False,
            "options": {record["id"]: record["status"] for record in records},
            "events": [event["type"] for event in all_events],
            "delivered": delivered, "delivery_detail": delivery_detail,
        }, now)
    summary = {
        "ok": exit_code == 0,
        "slug": slug,
        "checked_at": iso(now),
        "dry": dry,
        "options": {
            record["id"]: {
                "status": record["status"],
                "reason": record["reason"],
                "values": record["values"],
            } for record in records
        },
        "alerts": [event["type"] for event in all_events],
        "delivered": delivered,
        "delivery_detail": delivery_detail,
        "message": message,
    }
    return summary, exit_code


def run_watch(
    *,
    app_root: pathlib.Path,
    slug: str,
    state_root: pathlib.Path,
    now: dt.datetime | None = None,
    dry: bool = False,
    fetch: Callable[[str], dict[str, Any]] = fetch_page,
    browser: Callable[..., dict[str, Any]] = browser_read,
    deliver: Callable[[str], tuple[bool, str]] | None = None,
    write_state: bool = True,
    force: bool = True,
) -> tuple[dict[str, Any], int]:
    """Run one watch; live state writes are serialized per watch.

    ``force`` is for an explicit check. The due-scan passes ``False`` so two
    overlapping schedulers cannot both run the same watch and send twice.
    """
    now = now or utc_now()
    state_dir = state_path(state_root, slug)
    if dry or not write_state:
        return _run_watch_unlocked(
            app_root=app_root, slug=slug, state_root=state_root, now=now,
            dry=dry, fetch=fetch, browser=browser, deliver=deliver,
            write_state=write_state,
        )
    with _watch_lock(state_dir):
        if not force:
            watch = load_watch(app_root, slug)
            state = _read_state(state_dir / "last.json")
            last = state.get("last_run_at")
            if last:
                try:
                    last_at = dt.datetime.fromisoformat(str(last))
                except ValueError:
                    last_at = None
                if last_at and (now - last_at).total_seconds() < watch["schedule"]["every_minutes"] * 60:
                    return {
                        "ok": True, "slug": slug, "skipped": "not_due",
                        "expired": False, "alerts": [], "delivered": None,
                        "message": "",
                    }, 0
        return _run_watch_unlocked(
            app_root=app_root, slug=slug, state_root=state_root, now=now,
            dry=False, fetch=fetch, browser=browser, deliver=deliver,
            write_state=True,
        )


def list_watches(app_root: pathlib.Path) -> list[dict[str, Any]]:
    root = pathlib.Path(app_root) / "data" / "alerts"
    if not root.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for path in sorted(root.glob("*/watch.json")):
        slug = path.parent.name
        try:
            watch = load_watch(app_root, slug)
            out.append({
                "slug": slug, "kind": watch["kind"], "title": watch["title"],
                "enabled": watch["enabled"], "expires_at": iso(watch["expires_at"]),
                "every_minutes": watch["schedule"]["every_minutes"],
            })
        except WatchError as exc:
            out.append({"slug": slug, "error": str(exc)})
    return out


def install_watch(app_root: pathlib.Path, watch_file: pathlib.Path, *, replace: bool = False) -> dict[str, Any]:
    try:
        raw = json.loads(pathlib.Path(watch_file).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise WatchError(f"watch file is unreadable ({type(exc).__name__})") from None
    watch = validate_watch(raw)
    path = watch_path(app_root, watch["slug"])
    with _watch_lock(path.parent):
        if path.exists() and not replace:
            raise WatchError("watch already exists; pass --replace after reviewing the new config")
        canonical = dict(raw)
        canonical.update({
            "slug": watch["slug"],
            "kind": watch["kind"],
            "title": watch["title"],
            "subtitle": watch["subtitle"],
            "enabled": watch["enabled"],
            "expires_at": watch["expires_at"].isoformat(),
            "schedule": watch["schedule"],
            "delivery": watch["delivery"],
            "failure_notice_after": watch["failure_notice_after"],
            "notify_recovery": watch["notify_recovery"],
        })
        if path.exists():
            stamp = utc_now().strftime("%Y%m%dT%H%M%SZ")
            backup = path.with_name(f"watch.json.superseded-{stamp}")
            counter = 2
            while backup.exists():
                backup = path.with_name(f"watch.json.superseded-{stamp}-{counter}")
                counter += 1
            shutil.copy2(path, backup)
        _atomic_json(path, canonical)
    return {"ok": True, "slug": watch["slug"], "path": str(path)}


def set_enabled(app_root: pathlib.Path, slug: str, enabled: bool) -> dict[str, Any]:
    path = watch_path(app_root, slug)
    with _watch_lock(path.parent):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise WatchError(f"no watch named {slug!r}") from None
        except (OSError, ValueError) as exc:
            raise WatchError(f"watch is unreadable ({type(exc).__name__})") from None
        if not isinstance(raw, dict):
            raise WatchError("watch must be a JSON object")
        raw["enabled"] = bool(enabled)
        watch = validate_watch(raw)
        _atomic_json(path, raw)
    return {"ok": True, "slug": watch["slug"], "enabled": watch["enabled"]}


def run_due(
    *,
    app_root: pathlib.Path,
    state_root: pathlib.Path,
    now: dt.datetime | None = None,
    dry: bool = False,
    deliver: Callable[[str], tuple[bool, str]] | None = None,
    fetch: Callable[[str], dict[str, Any]] = fetch_page,
    browser: Callable[..., dict[str, Any]] = browser_read,
    max_watches: int = 6,
    budget_seconds: float = 45.0,
) -> dict[str, Any]:
    now = now or utc_now()
    started = time.monotonic()
    results: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    checked = 0
    for path in sorted((pathlib.Path(app_root) / "data" / "alerts").glob("*/watch.json")):
        slug = path.parent.name
        try:
            watch = load_watch(app_root, slug)
            if not watch["enabled"] or now >= watch["expires_at"]:
                continue
            state = _read_state(state_path(state_root, slug) / "last.json")
            last = state.get("last_run_at")
            if last:
                try:
                    last_at = dt.datetime.fromisoformat(str(last))
                except ValueError:
                    last_at = None
                if last_at and (now - last_at).total_seconds() < watch["schedule"]["every_minutes"] * 60:
                    continue
            if checked >= max_watches or time.monotonic() - started >= budget_seconds:
                errors.append({"slug": slug, "error": "deferred by run budget"})
                break
            summary, _ = run_watch(
                app_root=app_root, slug=slug, state_root=state_root,
                now=now, dry=dry, fetch=fetch, browser=browser,
                deliver=deliver, write_state=not dry, force=False,
            )
            if summary.get("message") or dry:
                results.append(summary)
            checked += 1
        except WatchError as exc:
            errors.append({"slug": slug, "error": clean_text(exc, 240)})
        except Exception as exc:
            errors.append({"slug": slug, "error": f"{type(exc).__name__}: {clean_text(exc, 200)}"})
    return {"ok": not errors, "checked": checked, "results": results, "errors": errors}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="opportunity_alerts.py", description=__doc__)
    parser.add_argument("--app-root", type=pathlib.Path, default=DEFAULT_APP_ROOT)
    parser.add_argument("--state-root", type=pathlib.Path,
                        help="default: <app-root>/data/alerts/_state")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate")
    validate.add_argument("--watch", type=pathlib.Path, required=True)
    install = sub.add_parser("install")
    install.add_argument("--watch", type=pathlib.Path, required=True)
    install.add_argument("--replace", action="store_true")
    sub.add_parser("list")
    enable = sub.add_parser("enable")
    enable.add_argument("--slug", required=True)
    disable = sub.add_parser("disable")
    disable.add_argument("--slug", required=True)
    run = sub.add_parser("run")
    run.add_argument("--slug", required=True)
    run.add_argument("--dry", action="store_true")
    due = sub.add_parser("run-due")
    due.add_argument("--dry", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    app_root = args.app_root.resolve()
    state_root = args.state_root or default_state_root(app_root)
    try:
        if args.command == "validate":
            raw = json.loads(args.watch.read_text(encoding="utf-8"))
            watch = validate_watch(raw)
            out = {"ok": True, "slug": watch["slug"], "kind": watch["kind"],
                   "options": [option["id"] for option in watch["options"]],
                   "expires_at": iso(watch["expires_at"])}
            code = 0
        elif args.command == "install":
            out, code = install_watch(app_root, args.watch, replace=args.replace), 0
        elif args.command == "list":
            out, code = {"ok": True, "watches": list_watches(app_root)}, 0
        elif args.command == "enable":
            out, code = set_enabled(app_root, args.slug, True), 0
        elif args.command == "disable":
            out, code = set_enabled(app_root, args.slug, False), 0
        elif args.command == "run":
            if not args.dry:
                raise WatchError("CLI runs are preview-only; use the host cron for delivery")
            out, code = run_watch(app_root=app_root, slug=args.slug,
                                  state_root=state_root, dry=True, write_state=False)
        else:
            out, code = run_due(app_root=app_root, state_root=state_root,
                                dry=args.dry, deliver=None), 0
            if not args.dry:
                raise WatchError("CLI runs are preview-only; use the host cron for delivery")
    except (WatchError, OSError, ValueError) as exc:
        out, code = {"ok": False, "error": str(exc)}, 2
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
