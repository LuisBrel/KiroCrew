#!/usr/bin/env python3
"""Cron: daily OpenRouter free-model watch.

Fetches OpenRouter's public model list (no key), keeps the models whose prompt AND
completion price are both zero, diffs them against the last earlier snapshot, asks
the local LFM2.5-24B-A2B (via the Local Models supervisor) for a short, vetted
commentary, then:

  * saves a versioned HTML report as the KiroCrew artifact "OpenRouter Free Models
    Watch" (artifact_update; artifact_save on first run), plus dated JSON/Markdown
    copies on disk,
  * posts the summary to this job's KiroCrew chat,
  * sends a short iMessage to the owner's own handle (native transport, then the
    signed Messages bridge). It never contacts anyone else.

Facts (ids, prices, context, dates) come only from the API. The model writes the
commentary only; any commentary that names an unknown model id, leaks template
tokens, is cut off, or is empty is dropped and the report says so. Third-party text
(model names) is sanitised before it reaches the model, the HTML, or the phone.

Registers as: crons/openrouter_free_watch.py:main
Zero cloud tokens. State: ~/.kiro/crew/workspace/openrouter-free-watch/
Env (testing): OPENROUTER_WATCH_HOME, _API, _LLM_URL, _DRY=1, _NO_IMESSAGE=1, _FORCE=1.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import importlib.util
import json
import math
import os
import pathlib
import re
import time
import unicodedata
import urllib.request
from typing import Any
from zoneinfo import ZoneInfo

try:  # POSIX only; the job runs on macOS
    import fcntl
except ImportError:  # pragma: no cover
    fcntl = None  # type: ignore[assignment]

TZ = ZoneInfo("Europe/Madrid")
LLM_MODEL = "LFM2.5-24B-A2B-MLX-4bit"
ARTIFACT_SLUG = "openrouter-free-models-watch"
ARTIFACT_NAME = "OpenRouter Free Models Watch"
SOURCE_URL = "https://openrouter.ai/api/v1/models"
# Owner-excluded from sent messages (chat + iMessage) only. Snapshots, diffs,
# markdown/HTML artifact reports still track the full free list.
MESSAGE_EXCLUDE_IDS = frozenset({
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "nvidia/nemotron-3.5-lightning:free",
    "nvidia/nemotron-3.5-super-vl:free",
    "scaledown/toolcall:free",
    "google/gemma-4-26b-a4b-it:free",
    "google/gemma-4-31b-it:free",
    "liquid/lfm-3-1.7b:free",
    "recursive/flint-v1.1:free",
    "~recursive/flint-latest:free",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
})
MAX_BYTES = 30_000_000
KEEP_SNAPSHOTS = 120
EXPIRY_WINDOW_DAYS = 7
IMESSAGE_MAX = 2000
CHAT_MAX = 2400
COMMENTARY_MAX = 900

_CTRL = re.compile(r"[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
_URL = re.compile(r"(?i)\b(?:https?://|www\.)\S+")
_ID = re.compile(r"^[A-Za-z0-9~][A-Za-z0-9._~:/+-]{0,119}$")
_DATE_FILE = re.compile(r"^(\d{4}-\d{2}-\d{2})\.json$")
_ID_LIKE = re.compile(r"[A-Za-z0-9~][A-Za-z0-9._~:+-]*/[A-Za-z0-9._~:/+-]+")


class WatchError(RuntimeError):
    """A hard failure: recorded, reported once, and re-raised so history shows it."""


def _paths() -> dict[str, pathlib.Path]:
    home = os.environ.get("OPENROUTER_WATCH_HOME", "").strip()
    root = pathlib.Path(home).expanduser() if home else (
        pathlib.Path.home() / ".kiro" / "crew" / "workspace" / "openrouter-free-watch")
    return {"root": root, "snaps": root / "snapshots", "reports": root / "reports",
            "state": root / "state.json", "runs": root / "runs.jsonl", "lock": root / ".lock"}


def _api_url() -> str:
    return os.environ.get("OPENROUTER_WATCH_API", "").strip() or SOURCE_URL


def _llm_url() -> str:
    return (os.environ.get("OPENROUTER_WATCH_LLM_URL", "").strip()
            or "http://127.0.0.1:8199/v1/chat/completions")


# ----------------------------------------------------------------- sanitising
def clean(value: Any, limit: int = 80) -> str:
    text = unicodedata.normalize("NFKC", "" if value is None else str(value))
    text = _CTRL.sub(" ", text)
    text = _URL.sub("[link]", text)
    return " ".join(text.split())[:limit]


def _num(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _short(exc: BaseException) -> str:
    return (" ".join(str(exc).split()) or type(exc).__name__)[:160]


# --------------------------------------------------------------------- fetch
def _http_get_json(url: str, timeout: int = 30) -> Any:
    request = urllib.request.Request(url, headers={
        "User-Agent": "kirocrew-openrouter-free-watch/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - fixed https URL
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("response larger than the safety cap")
    return json.loads(raw.decode("utf-8"))


def fetch_models() -> list[dict[str, Any]]:
    last: BaseException | None = None
    for attempt in range(3):
        try:
            data = _http_get_json(_api_url())
            models = data.get("data") if isinstance(data, dict) else None
            if not isinstance(models, list) or not models:
                raise ValueError("response has no model list")
            return [m for m in models if isinstance(m, dict)]
        except Exception as exc:  # noqa: BLE001 - retried, then reported
            last = exc
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
    raise WatchError(f"OpenRouter model list unavailable: {_short(last or RuntimeError('unknown'))}")


# ----------------------------------------------------------------- normalise
def _modalities(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return sorted({clean(v, 12).lower() for v in value if isinstance(v, str) and clean(v, 12)})[:6]


def _expiry(value: Any) -> str | None:
    try:
        return dt.date.fromisoformat(str(value)[:10]).isoformat() if value else None
    except ValueError:
        return None


def normalise(models: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """Free models only (prompt and completion price exactly zero) plus anomalies."""
    free: dict[str, dict[str, Any]] = {}
    notes: list[str] = []
    for model in models:
        model_id = model.get("id")
        if not isinstance(model_id, str) or not _ID.match(model_id):
            notes.append("skipped a model with a missing or odd id")
            continue
        pricing = model.get("pricing") if isinstance(model.get("pricing"), dict) else {}
        is_free = _num(pricing.get("prompt")) == 0 and _num(pricing.get("completion")) == 0
        if model_id.endswith(":free") and not is_free:
            notes.append(f"{model_id} is labelled :free but is not priced at zero (not counted)")
        if not is_free or model_id in free:
            continue
        fees = sorted(k for k, v in pricing.items()
                      if k not in ("prompt", "completion") and (_num(v) or 0) > 0)[:4]
        arch = model.get("architecture") if isinstance(model.get("architecture"), dict) else {}
        params = model.get("supported_parameters")
        ctx = _num(model.get("context_length"))
        free[model_id] = {
            "id": model_id,
            "name": clean(model.get("name"), 70) or model_id,
            "ctx": int(ctx) if ctx and ctx > 0 else 0,
            "tools": isinstance(params, list) and "tools" in params,
            "in": _modalities(arch.get("input_modalities")),
            "out": _modalities(arch.get("output_modalities")),
            "expires": _expiry(model.get("expiration_date")),
            "fees": [clean(f, 20) for f in fees],
        }
    return sorted(free.values(), key=lambda m: (-m["ctx"], m["id"])), notes[:10]


# ------------------------------------------------------------------ snapshots
def _atomic_write(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + f".tmp{os.getpid()}")
    temp.write_text(text, encoding="utf-8")
    temp.replace(path)


def _read_json(path: pathlib.Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _valid_snapshot(data: Any) -> bool:
    return (isinstance(data, dict) and isinstance(data.get("free"), list)
            and isinstance(data.get("total"), int)
            and all(isinstance(m, dict) and isinstance(m.get("id"), str) for m in data["free"]))


def load_baseline(snaps: pathlib.Path, today: dt.date) -> dict[str, Any] | None:
    """Newest valid snapshot strictly before today; corrupt files are set aside."""
    if not snaps.is_dir():
        return None
    dated = sorted(((m.group(1), p) for p in snaps.iterdir()
                    if (m := _DATE_FILE.match(p.name)) and m.group(1) < today.isoformat()),
                   reverse=True)
    for _, path in dated:
        try:
            data = _read_json(path)
            if _valid_snapshot(data):
                return data
            raise ValueError("invalid snapshot structure")
        except (OSError, ValueError):
            try:
                path.replace(path.with_name(path.name + f".corrupt-{int(time.time())}"))
            except OSError:
                pass
    return None


def prune(snaps: pathlib.Path) -> None:
    files = sorted(p for p in snaps.iterdir() if _DATE_FILE.match(p.name)) if snaps.is_dir() else []
    for old in files[:-KEEP_SNAPSHOTS]:
        try:
            old.unlink()
        except OSError:
            pass


# ----------------------------------------------------------------------- diff
def diff(prev: dict[str, Any] | None, free: list[dict[str, Any]]) -> dict[str, Any]:
    if prev is None:
        return {"first": True, "added": [], "removed": [], "changed": []}
    before = {m["id"]: m for m in prev["free"]}
    now = {m["id"]: m for m in free}
    changed = []
    for model_id in sorted(set(before) & set(now)):
        for field in ("ctx", "tools", "expires", "in", "out", "fees"):
            if before[model_id].get(field) != now[model_id].get(field):
                changed.append({"id": model_id, "field": field,
                                "old": before[model_id].get(field), "new": now[model_id].get(field)})
    return {"first": False,
            "added": [now[i] for i in sorted(set(now) - set(before))],
            "removed": [before[i] for i in sorted(set(before) - set(now))],
            "changed": changed}


def expiring(free: list[dict[str, Any]], today: dt.date) -> list[dict[str, Any]]:
    out = []
    for model in free:
        if model["expires"]:
            days = (dt.date.fromisoformat(model["expires"]) - today).days
            if days <= EXPIRY_WINDOW_DAYS:
                out.append({**model, "days": days})
    return sorted(out, key=lambda m: m["days"])


def suspicious(prev: dict[str, Any] | None, total: int, free_count: int) -> str:
    if total < 20:
        return f"only {total} models returned"
    if prev and prev["total"] >= 100 and total < prev["total"] * 0.5:
        return f"model count fell from {prev['total']} to {total}"
    if prev and len(prev["free"]) >= 5 and free_count == 0:
        return f"free models fell from {len(prev['free'])} to 0"
    return ""


# ------------------------------------------------------------------ LLM notes
def _post_json(url: str, body: dict[str, Any], timeout: int) -> dict[str, Any]:
    request = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - loopback URL
        return json.loads(response.read(4_000_000).decode("utf-8"))


_FREE_TOKEN = re.compile(r"[A-Za-z0-9._~/+-]+:free")


def _vet(text: str, known_ids: set[str]) -> tuple[str, str]:
    """(safe commentary, reason). Empty text means it must be dropped."""
    text = re.sub(r"(?s)<think>.*?</think>", "", text or "")
    if "<|" in text or "</think>" in text or "<think>" in text:
        return "", "leaked-template-tokens"
    text = _URL.sub("", text).replace("<", "").replace(">", "")  # no markup ever reaches chat or HTML
    lines = [clean(line, 400) for line in text.splitlines()]
    text = "\n".join(line for line in lines if line)[:COMMENTARY_MAX * 2]
    if not text:
        return "", "empty"
    prefixes = {i.split("/", 1)[0] for i in known_ids if "/" in i}
    for token in _ID_LIKE.findall(text) + _FREE_TOKEN.findall(text):
        token = token.rstrip(".,;:)")
        if (token.endswith(":free") or token.split("/", 1)[0] in prefixes) and token not in known_ids:
            return "", f"bad-id:{token[:60]}"
    if len(text) > COMMENTARY_MAX:
        cut = text[:COMMENTARY_MAX]
        end = max(cut.rfind(". "), cut.rfind("\n"))
        text = cut[:end + 1] if end > 200 else cut.rsplit(" ", 1)[0] + "…"
    return text, ""


def vet_commentary(text: str, known_ids: set[str]) -> str:
    return _vet(text, known_ids)[0]


def commentary(free: list[dict[str, Any]], delta: dict[str, Any], soon: list[dict[str, Any]],
               today: dt.date) -> tuple[str, str]:
    """(text, status). Skipped when there is nothing new to say."""
    if delta["first"]:
        return "", "skipped:first-report"
    if not (delta["added"] or delta["removed"] or delta["changed"] or soon):
        return "", "skipped:no-changes"
    brief = lambda m: {"id": m["id"], "ctx": m["ctx"], "tools": m["tools"], "in": m["in"], "out": m["out"]}  # noqa: E731
    payload = {
        "date": today.isoformat(), "first_report": delta["first"], "free_count": len(free),
        "added": [brief(m) for m in delta["added"][:12]],
        "removed": [m["id"] for m in delta["removed"][:12]],
        "changed": delta["changed"][:10],
        "expiring_within_7_days": [{"id": m["id"], "days": m["days"]} for m in soon[:8]],
        "largest_context": [brief(m) for m in free[:5]],
        "tool_capable_count": sum(m["tools"] for m in free),
    }
    system = (
        "You are a concise analyst. You receive JSON about OpenRouter models that are "
        "currently free to use, with what changed since the last report. Write 2 to 4 short "
        "bullet points, under 90 words in total, saying what changed: for each new model give "
        "its context length, whether it supports tools, and its input and output modalities; "
        "for removed or expiring models say so. Use only the fields given. Copy every model id "
        "EXACTLY as given, including the provider prefix (for example vendor/name:free), never "
        "a shortened form. Give no opinions, rankings or recommendations: the data has no "
        "quality information. Never invent models, numbers, limits or availability. No links.")
    known = {m["id"] for m in free} | {m["id"] for m in delta["removed"]}
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=True)}]
    reason = "empty"
    for attempt in range(2):  # one corrective retry for wrong ids only
        body = {"model": LLM_MODEL, "temperature": 0.1, "max_tokens": 8000, "stream": False,
                "messages": messages}
        try:
            reply = _post_json(_llm_url(), body, timeout=300)
            choice = (reply.get("choices") or [{}])[0]
            if choice.get("finish_reason") != "stop":
                return "", f"dropped:finish={choice.get('finish_reason')}"
            raw = (choice.get("message") or {}).get("content") or ""
        except Exception as exc:  # noqa: BLE001 - the deterministic report still ships
            return "", f"unavailable:{_short(exc)[:80]}"
        vetted, reason = _vet(raw, known)
        if vetted:
            return vetted, "ok" if attempt == 0 else "ok:after-retry"
        if not reason.startswith("bad-id") or attempt == 1:
            break
        exact = sorted({m["id"] for m in delta["added"][:12]} | {m["id"] for m in free[:5]})
        messages = messages + [
            {"role": "assistant", "content": clean(raw, 600)},
            {"role": "user", "content": f"Problem: {reason}. Rewrite it, using only these exact ids "
                                        f"when you name a model: {json.dumps(exact)}."}]
    return "", f"dropped:{reason[:60]}"


# ------------------------------------------------------------------ rendering
def _fmt_ctx(n: int) -> str:
    if n >= 1_000_000:
        return f"{round(n / 1_000_000, 2):g}M"
    return f"{n // 1000}K" if n >= 1000 else str(n)


def _line(m: dict[str, Any]) -> str:
    flags = ["tools" if m["tools"] else "no tools", "→".join(["+".join(m["in"]) or "?", "+".join(m["out"]) or "?"])]
    if m["fees"]:
        flags.append("extra fees: " + ",".join(m["fees"]))
    if m["expires"]:
        flags.append("expires " + m["expires"])
    return f"{m['id']}  ({_fmt_ctx(m['ctx'])} ctx, {', '.join(flags)})"


def build_markdown(today, prev, free, delta, soon, notes, comment, comment_status) -> str:
    out = [f"# OpenRouter free models: {today.isoformat()}", "",
           f"{len(free)} models are free (prompt and completion price both 0). "
           + ("First report: no earlier snapshot to compare with." if delta["first"] else
              f"Compared with {prev['date']}: +{len(delta['added'])} new, "
              f"-{len(delta['removed'])} gone, {len(delta['changed'])} changed."), ""]
    if comment:
        out += ["## Commentary (local LFM2.5, unverified)", comment, ""]
    elif comment_status.startswith(("unavailable", "dropped")):
        out += [f"_Commentary unavailable today ({comment_status})._", ""]
    for title, items in (("New", delta["added"]), ("Gone", delta["removed"])):
        if items:
            out += [f"## {title}"] + [f"- {_line(m)}" for m in items] + [""]
    if delta["changed"]:
        out += ["## Changed"] + [f"- {c['id']}: {c['field']} {c['old']} → {c['new']}" for c in delta["changed"]] + [""]
    if soon:
        out += [f"## Expiring within {EXPIRY_WINDOW_DAYS} days"] + [
            f"- {m['id']}: {m['expires']} ({m['days']} days)" for m in soon] + [""]
    out += ["## All free models, largest context first"] + [f"- {_line(m)}" for m in free] + [""]
    if notes:
        out += ["## Data notes"] + [f"- {n}" for n in notes] + [""]
    out += ["Free models are rate-limited and each host has its own data policy. Check it before sending "
            "anything private, and never send client data.", f"Source: {SOURCE_URL}"]
    return "\n".join(out)


_CSS = """
:root{--bg:#f7f6f2;--card:#eeede7;--fg:#242824;--mut:#656b63;--line:#dadcd3;--pill:#dce3d4;--acc:#506344}
#dk:checked~.page{--bg:#20251f;--card:#2a302a;--fg:#f4f4e9;--mut:#b4baa9;--line:#3a413a;--pill:#34402f;--acc:#63725b}
@media(prefers-color-scheme:dark){.page{--bg:#20251f;--card:#2a302a;--fg:#f4f4e9;--mut:#b4baa9;--line:#3a413a;--pill:#34402f;--acc:#63725b}}
body{margin:0;background:#f7f6f2}#dk{position:absolute;opacity:0}
.page{background:var(--bg);color:var(--fg);font:15px/1.5 Arial,Helvetica,-apple-system,sans-serif;padding:28px;min-height:100vh}
h1{font:normal 28px/1.2 Georgia,serif;margin:0 0 4px}h2{font:normal 19px Georgia,serif;margin:26px 0 8px}
.mut{color:var(--mut)}.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 18px;margin:10px 0}
.pill{display:inline-block;background:var(--pill);border-radius:99px;padding:2px 11px;margin:0 6px 4px 0;font-size:13px}
table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
td.n,.mono{font-family:Menlo,Consolas,monospace;font-size:13px}label{cursor:pointer;float:right;border:1px solid var(--line);border-radius:99px;padding:3px 12px;color:var(--mut);font-size:13px}
.warn{border-left:4px solid var(--acc)}
"""


def build_html(today, prev, free, delta, soon, notes, comment, comment_status) -> str:
    e = html.escape
    pills = lambda m: "".join(f'<span class="pill">{e(x)}</span>' for x in (  # noqa: E731
        ["tools" if m["tools"] else "no tools", "→".join(["+".join(m["in"]) or "?", "+".join(m["out"]) or "?"])]
        + (["fees: " + ",".join(m["fees"])] if m["fees"] else []) + (["expires " + m["expires"]] if m["expires"] else [])))
    head = (f"{len(free)} free models" + ("" if delta["first"] else
            f": +{len(delta['added'])} new, −{len(delta['removed'])} gone, {len(delta['changed'])} changed since {e(prev['date'])}"))
    parts = [f"<!doctype html><meta charset=utf-8><title>{e(ARTIFACT_NAME)}</title><style>{_CSS}</style>",
             '<input type=checkbox id=dk><div class=page><label for=dk>Light / Night</label>',
             f"<h1>{e(ARTIFACT_NAME)}</h1><p class=mut>{e(today.isoformat())} · {head}"
             + (" · first report, no earlier snapshot" if delta["first"] else "") + "</p>"]
    if comment:
        parts.append(f'<div class=card><b>Commentary</b> <span class=mut>(local LFM2.5, unverified)</span><br>{e(comment).replace(chr(10), "<br>")}</div>')
    elif comment_status.startswith(("unavailable", "dropped")):
        parts.append(f'<p class=mut>Commentary unavailable today ({e(comment_status)}).</p>')
    for title, items in (("New", delta["added"]), ("Gone", delta["removed"])):
        if items:
            parts.append(f"<h2>{title}</h2>" + "".join(
                f'<div class=card><span class=mono>{e(m["id"])}</span> <span class=mut>{e(_fmt_ctx(m["ctx"]))} ctx</span><br>{pills(m)}</div>' for m in items))
    if delta["changed"]:
        parts.append("<h2>Changed</h2><div class=card>" + "<br>".join(
            f'<span class=mono>{e(c["id"])}</span>: {e(c["field"])} {e(str(c["old"]))} → {e(str(c["new"]))}' for c in delta["changed"]) + "</div>")
    if soon:
        parts.append(f"<h2>Expiring within {EXPIRY_WINDOW_DAYS} days</h2><div class='card warn'>" + "<br>".join(
            f'<span class=mono>{e(m["id"])}</span>: {e(m["expires"])} ({m["days"]} days)' for m in soon) + "</div>")
    rows = "".join(f'<tr><td class=mono>{e(m["id"])}</td><td class=n>{e(_fmt_ctx(m["ctx"]))}</td><td>{pills(m)}</td></tr>' for m in free)
    parts.append(f"<h2>All free models</h2><table><tr><th>Model id</th><th>Context</th><th>Details</th></tr>{rows}</table>")
    if notes:
        parts.append("<h2>Data notes</h2><div class=card>" + "<br>".join(e(n) for n in notes) + "</div>")
    parts.append(f'<p class=mut>Free models are rate-limited and each host has its own data policy. Check it before sending '
                 f'anything private, and never send client data.<br>Source: {e(SOURCE_URL)}</p></div>')
    return "".join(parts)


def _featured(free: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    """Largest-context free models that take tools and return text (facts only, no ranking)."""
    return [m for m in free if m["tools"] and "text" in m["out"]][:limit]


def _message_view(free, delta, soon):
    """Sent-message view: owner-excluded ids removed from list + delta blocks."""
    vis_free = [m for m in free if m["id"] not in MESSAGE_EXCLUDE_IDS]
    vis_delta = dict(delta)
    for key in ("added", "removed"):
        vis_delta[key] = [m for m in delta.get(key, []) if m["id"] not in MESSAGE_EXCLUDE_IDS]
    vis_delta["changed"] = [c for c in delta.get("changed", []) if c.get("id") not in MESSAGE_EXCLUDE_IDS]
    vis_soon = [m for m in soon if m["id"] not in MESSAGE_EXCLUDE_IDS]
    return vis_free, vis_delta, vis_soon


def build_chat(today, free, delta, soon, comment, artifact_note) -> str:
    free, delta, soon = _message_view(free, delta, soon)
    lines = [f"**OpenRouter free models, {today.isoformat()}**: {len(free)} free"
             + ("" if delta["first"] else f" (+{len(delta['added'])} new, -{len(delta['removed'])} gone, {len(delta['changed'])} changed)")
             + (" · first report" if delta["first"] else "")]
    for label, items in (("New", delta["added"]), ("Gone", delta["removed"])):
        for m in items[:6]:
            lines.append(f"- {label}: `{m['id']}` ({_fmt_ctx(m['ctx'])} ctx{', tools' if m['tools'] else ''})")
        if len(items) > 6:
            lines.append(f"- {label}: +{len(items) - 6} more")
    for m in soon[:4]:
        lines.append(f"- Expiring: `{m['id']}` on {m['expires']}")
    lines += ["", "**Free model IDs (copy-paste)**"]
    lines += [f"- `{m['id']}`" for m in free]
    if comment:
        lines += ["", comment]
    lines += ["", artifact_note]
    return "\n".join(lines)[:CHAT_MAX]


def _row(m: dict[str, Any]) -> str:
    return " · ".join([m["id"], f"{_fmt_ctx(m['ctx'])} ctx"] + (["tools"] if m["tools"] else []))


def _change_row(c: dict[str, Any]) -> str:
    if c["field"] == "ctx":
        return f"{c['id']} · context {_fmt_ctx(int(c['old'] or 0))} → {_fmt_ctx(int(c['new'] or 0))}"
    return clean(f"{c['id']} · {c['field']}: {c['old']} → {c['new']}", 120)


def build_imessage(today, free, delta, soon, artifact_note) -> str:
    # Shared formatter (WATCH kind) when available; falls through to legacy below.
    try:
        import importlib.util as _ilu
        _spec = _ilu.spec_from_file_location(
            "imessage_format", pathlib.Path(__file__).resolve().with_name("imessage_format.py"))
        _fmt = _ilu.module_from_spec(_spec)
        import sys as _sys
        _sys.modules[_spec.name] = _fmt
        _spec.loader.exec_module(_fmt)
        _free, _delta, _soon = _message_view(free, delta, soon)
        _sections = []
        _items = [_fmt.Item(lead=m["id"], details=[f"{_fmt_ctx(m['ctx'])} ctx" + (" · tools" if m["tools"] else "")])
                  for m in _free]
        if _items:
            _sections.append(_fmt.Section(heading="FREE MODELS", items=_items))
        _new = [_fmt.Item(lead=f"NEW {m['id']}", details=[f"{_fmt_ctx(m['ctx'])} ctx"])
                for m in _delta.get("added", [])[:5]]
        if _new:
            _sections.append(_fmt.Section(heading="NEW", items=_new))
        _gone = [_fmt.Item(lead=f"GONE {m['id']}") for m in _delta.get("removed", [])[:5]]
        if _gone:
            _sections.append(_fmt.Section(heading="GONE", items=_gone))
        _title = f"Free models · {today.strftime('%d %b')}"
        _msgs = _fmt.format_message("WATCH", _title, _sections, footer=artifact_note)
        return "\n\n".join(_msgs)[:IMESSAGE_MAX]
    except Exception:
        pass
    """Plain-text bulleted message (iMessage does not render markdown).

    The full free-model id list is the centrepiece: bare ids, one per bullet,
    ready to copy-paste into model pickers and configs. Delta blocks shrink
    first; only pathological lineups truncate the id list itself.
    """
    free, delta, soon = _message_view(free, delta, soon)
    summary = f"{len(free)} free · first report" if delta["first"] else (
        f"{len(free)} free · +{len(delta['added'])} new · −{len(delta['removed'])} gone"
        + (f" · {len(delta['changed'])} changed" if delta["changed"] else ""))

    def block(title: str, rows: list[str], cap) -> list[str]:
        if not rows or (cap is not None and cap <= 0):
            return []
        shown = rows if cap is None else rows[:cap]
        out = [title] + [f"• {r}" for r in shown]
        if cap is not None and len(rows) > cap:
            out.append(f"• +{len(rows) - cap} more")
        return out

    def render(delta_cap, id_cap) -> str:
        blocks = [[f"OpenRouter free models · {today.strftime('%d %b')}", summary]]
        blocks.append(block("Free model IDs", [m["id"] for m in free], id_cap))
        blocks.append(block("New", [_row(m) for m in delta["added"]], delta_cap))
        blocks.append(block("Gone", [m["id"] for m in delta["removed"]], delta_cap))
        blocks.append(block("Changed", [_change_row(c) for c in delta["changed"]], delta_cap and min(delta_cap, 3)))
        blocks.append(block("Expiring soon", [f"{m['id']} · {m['expires']}" for m in soon], delta_cap and min(delta_cap, 3)))
        blocks.append([artifact_note])
        return "\n\n".join("\n".join(b) for b in blocks if b)

    for delta_cap, id_cap in ((5, None), (3, None), (2, None), (1, None), (0, None),
                              (0, 60), (0, 30), (0, 15), (0, 8)):
        text = render(delta_cap, id_cap)
        if len(text) <= IMESSAGE_MAX:
            return text
    return text[:IMESSAGE_MAX - 1].rsplit("\n", 1)[0] + "\n…"


# -------------------------------------------------------------------- delivery
def _bridge_sender():
    path = pathlib.Path(__file__).resolve().with_name("opportunity_watch.py")
    if not path.is_file():
        return None
    try:
        spec = importlib.util.spec_from_file_location("owatch_bridge", path)
        module = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
        spec.loader.exec_module(module)  # type: ignore[union-attr]
        return getattr(module, "_send_via_bridge", None)
    except Exception:  # noqa: BLE001 - the bridge is optional
        return None


def send_imessage(ctx: Any, text: str) -> tuple[bool, str]:
    """Owner DM only: native transport first, then the signed Messages bridge."""
    try:
        result = ctx.notify(text, session="imessage")
        destination = str(result.get("delivered_to") or "") if isinstance(result, dict) else ""
        if not destination or destination == "imessage":
            return True, "imessage"
        native = f"native-{destination}"
    except Exception as exc:  # noqa: BLE001
        native = f"native-error:{_short(exc)[:60]}"
    sender = _bridge_sender()
    if sender is None:
        return False, f"{native};bridge-missing"
    try:
        ok, detail = sender(text)
    except Exception as exc:  # noqa: BLE001
        ok, detail = False, f"bridge-error:{_short(exc)[:60]}"
    return (True, detail) if ok else (False, f"{native};{detail}")


def publish_artifact(ctx: Any, content: str, description: str) -> tuple[str, str]:
    """artifact_update keeps the version history; artifact_save bootstraps the first run."""
    try:
        reply = ctx.call_tool("kirocrew-core", "artifact_update", {
            "slug": ARTIFACT_SLUG, "content": content, "name": ARTIFACT_NAME, "description": description})
        if str(reply).startswith("Error:"):
            raise RuntimeError(str(reply)[:160])
        return "updated", str(reply)
    except Exception as first:  # noqa: BLE001 - fall back to creating it
        try:
            reply = ctx.call_tool("kirocrew-core", "artifact_save", {
                "slug": ARTIFACT_SLUG, "name": ARTIFACT_NAME, "kind": "html", "content": content,
                "folder": "Briefings", "description": description,
                "tags": ["openrouter", "free-models", "daily", "local-model"]})
            if str(reply).startswith("Error:"):
                raise RuntimeError(str(reply)[:160])
            return "saved", str(reply)
        except Exception as second:  # noqa: BLE001
            raise WatchError(f"artifact not written: {_short(first)} / {_short(second)}") from second


# ------------------------------------------------------------------------ run
def _lock(path: pathlib.Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(path, "w")  # noqa: SIM115 - held for the whole run
    if fcntl is not None:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return None
    return handle


def _state(path: pathlib.Path) -> dict[str, Any]:
    try:
        data = _read_json(path)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _log_run(path: pathlib.Path, record: dict[str, Any]) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.stat().st_size > 1_000_000:
            path.replace(path.with_name("runs.1.jsonl"))
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        pass


def run(ctx: Any, now: dt.datetime | None = None) -> dict[str, Any]:
    p = _paths()
    dry = ctx is None or os.environ.get("OPENROUTER_WATCH_DRY") == "1"
    force = os.environ.get("OPENROUTER_WATCH_FORCE") == "1"
    now = now or dt.datetime.now(TZ)
    today = now.astimezone(TZ).date()
    record: dict[str, Any] = {"at": now.isoformat(timespec="seconds"), "date": today.isoformat(), "dry": dry}
    try:
        models = fetch_models()
        free, notes = normalise(models)
        prev = load_baseline(p["snaps"], today)
        problem = suspicious(prev, len(models), len(free))
        if problem:
            raise WatchError(f"data looks wrong, snapshot not updated ({problem})")
        delta = diff(prev, free)
        soon = expiring(free, today)
        comment, comment_status = commentary(free, delta, soon, today)
        record.update(free=len(free), total=len(models), added=len(delta["added"]),
                      removed=len(delta["removed"]), changed=len(delta["changed"]), llm=comment_status)

        markdown = build_markdown(today, prev, free, delta, soon, notes, comment, comment_status)
        page = build_html(today, prev, free, delta, soon, notes, comment, comment_status)
        digest = hashlib.sha256((markdown + page).encode("utf-8")).hexdigest()[:16]
        state = _state(p["state"])
        unchanged = state.get("last_report_hash") == digest and state.get("last_date") == today.isoformat()

        if dry:
            print(markdown)
            record["status"] = "dry"
            return record

        snapshot = {"date": today.isoformat(), "fetched_at": now.isoformat(timespec="seconds"),
                    "source": SOURCE_URL, "total": len(models), "free": free}
        _atomic_write(p["snaps"] / f"{today.isoformat()}.json", json.dumps(snapshot, indent=1, ensure_ascii=False) + "\n")
        _atomic_write(p["reports"] / f"{today.isoformat()}.md", markdown + "\n")
        prune(p["snaps"])

        if unchanged and not force:
            record["status"] = "skipped:identical-rerun"
            return record

        label, reply = publish_artifact(ctx, page, f"{today.isoformat()}: {len(free)} free models")
        version = re.search(r"\bversion=(\d+)\b", reply) or re.search(r"\bv(\d+)\b", reply)
        artifact_note = (f"Full report: KiroCrew artifact \"{ARTIFACT_NAME}\""
                         + (f" v{version.group(1)}." if version else "."))
        record["artifact"] = f"{label}{':v' + version.group(1) if version else ''}"
        record["artifact_reply"] = " ".join(reply.split())[:120]

        chat_ok = True
        try:
            ctx.notify(build_chat(today, free, delta, soon, comment, artifact_note))
        except Exception as exc:  # noqa: BLE001
            chat_ok = False
            record["chat_error"] = _short(exc)
        if os.environ.get("OPENROUTER_WATCH_NO_IMESSAGE") == "1":
            sent, detail = False, "disabled"
        else:
            sent, detail = send_imessage(ctx, build_imessage(today, free, delta, soon, artifact_note))
        record.update(imessage=detail, imessage_ok=sent, chat_ok=chat_ok)
        if not sent and detail != "disabled":
            try:
                ctx.notify(f"iMessage was not delivered ({detail[:140]}). The report above is complete.")
            except Exception:  # noqa: BLE001
                pass
        state.update(last_report_hash=digest, last_date=today.isoformat(), last_status="ok",
                     imessage_failures=0 if sent else int(state.get("imessage_failures", 0)) + 1)
        _atomic_write(p["state"], json.dumps(state, indent=1) + "\n")
        record["status"] = "ok"
        return record
    except Exception as exc:  # noqa: BLE001 - recorded, reported once, then re-raised
        record.update(status="error", error=f"{type(exc).__name__}: {exc}"[:200])
        if not dry:
            state = _state(p["state"])
            state.update(last_status="error", last_error=record["error"], last_error_at=record["at"])
            try:
                _atomic_write(p["state"], json.dumps(state, indent=1) + "\n")
            except OSError:
                pass
            try:
                ctx.notify(f"**OpenRouter free-models watch failed:** {record['error']}")
            except Exception:  # noqa: BLE001
                pass
        raise
    finally:
        if not dry:
            _log_run(p["runs"], record)


def main(ctx: Any) -> None:
    handle = _lock(_paths()["lock"])
    if handle is None:
        print("openrouter-free-watch: another run is active; skipped")
        return
    try:
        result = run(ctx)
        print("openrouter-free-watch:", json.dumps(result, ensure_ascii=False))
    finally:
        handle.close()


if __name__ == "__main__":
    main(None)
