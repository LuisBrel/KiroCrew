#!/usr/bin/env python3
"""Cron: important-mail iMessage digest (local model only, no tools).

Reads the latest mail-triage plan (sender/subject/snippet only, never body),
keeps attention items (REPLY-SOON/REPLY-NOW/SCHEDULE/SUSPECT + human mail),
summarises with LOCAL LFM2.5 on :8199 (facts-only prompt, max_tokens>=4096),
sends ONE clean iMessage via ctx.notify(session="imessage") with the same
signed bridge fallback as the other crons. Deterministic fallback text if
the model is unavailable. Never contacts anyone else.
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

HOME = Path.home()
TRIAGE = HOME / ".kiro/crew/apps/personal-crew/data/mail-triage-latest.json"
LLM_URL = "http://127.0.0.1:8199/v1/chat/completions"
LLM_MODEL = "LFM2.5-24B-A2B-MLX-4bit"
IMESSAGE_MAX = 1900
ATTENTION = ("REPLY-NOW", "REPLY-SOON", "SCHEDULE", "SUSPECT", "DELEGATE", "WAITING")


def _load_items() -> list[dict]:
    try:
        doc = json.loads(TRIAGE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return doc.get("items") or []


def _attention(items: list[dict]) -> list[dict]:
    keep = [i for i in items if (i.get("bucket") or "") in ATTENTION
            or i.get("classifier") == "rule:human_reply_guard"]
    # newest first when dates parse, else keep order; cap for prompt size
    return keep[:25]


def _facts(items: list[dict]) -> list[dict]:
    out = []
    for i in items:
        out.append({
            "from": str(i.get("sender") or "")[:80],
            "subject": str(i.get("subject") or "")[:120],
            "snippet": str(i.get("snippet") or "")[:220],
            "bucket": i.get("bucket") or "",
            "provider": i.get("provider") or "",
            "date": str(i.get("date") or "")[:16],
        })
    return out


def _summarise(facts: list[dict]) -> str:
    """Local LFM2.5 only. Returns '' on any failure (caller uses fallback)."""
    if not facts:
        return ""
    system = (
        "You write a short phone digest of important emails. Use ONLY the JSON facts given. "
        "Copy sender names and subjects accurately. Group into: Needs reply, Suspicious, "
        "Worth a look. Max 8 bullets total, each under 18 words. No advice, no invented "
        "details, no links. If nothing truly needs action, say so in one line."
    )
    body = {"model": LLM_MODEL, "temperature": 0.1, "top_k": 50, "repetition_penalty": 1.05,
            "max_tokens": 4096, "stream": False,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": json.dumps(facts, ensure_ascii=False)}]}
    try:
        req = urllib.request.Request(LLM_URL, data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=240) as r:
            rep = json.loads(r.read())
        txt = ((rep.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        return " ".join(txt.split())[:1500]
    except Exception:
        return ""


def _fallback_text(items: list[dict]) -> str:
    lines = [f"• {i.get('sender','?')[:45]} — {(i.get('subject') or '')[:70]}" for i in items[:8]]
    return "\n".join(lines)


def _bridge_send(text: str) -> tuple[bool, str]:
    """Signed Messages bridge fallback (same as opportunity_watch)."""
    import importlib.util
    path = HOME / ".kiro/crew/crons/opportunity_watch.py"
    try:
        spec = importlib.util.spec_from_file_location("owatch", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        fn = getattr(mod, "_send_via_bridge", None)
        return fn(text) if fn else (False, "bridge-missing")
    except Exception as exc:
        return False, f"bridge-error:{exc}"[:120]


def _send(ctx, text: str) -> tuple[bool, str]:
    try:
        result = ctx.notify(text, session="imessage") if ctx is not None else None
        dest = str(result.get("delivered_to") or "") if isinstance(result, dict) else ""
        if not dest or dest == "imessage":
            return True, "imessage"
        native = f"native-{dest}"
    except Exception as exc:
        native = f"native-error:{exc}"[:80]
    ok, detail = _bridge_send(text)
    return (True, detail) if ok else (False, f"{native};{detail}")


def main(ctx=None) -> None:
    items = _load_items()
    att = _attention(items)
    if not att:
        text = "📬 Mail digest: nothing needs your attention today."
        print(text)
        return
    summary = _summarise(_facts(att))
    body = summary if summary else _fallback_text(att)
    text = f"📬 Important mail ({len(att)})\n\n{body}"[:IMESSAGE_MAX]
    print(text)
    if ctx is None:
        print("mail-digest: dry (no ctx, not sent)")
        return
    ok, detail = _send(ctx, text)
    print(f"mail-digest: sent={ok} detail={detail}")
    if not ok:
        try:
            ctx.notify(f"Mail digest iMessage not delivered ({detail[:140]}).")
        except Exception:
            pass


if __name__ == "__main__":
    main()
