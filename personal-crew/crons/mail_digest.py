#!/usr/bin/env python3
"""Cron: important-mail iMessage digest (local model only, no tools).

Reads the latest mail-triage plan (sender/subject/snippet only, never body),
keeps attention items, asks LOCAL LFM2.5 (:8199) for ONE short line per email,
then renders a clean grouped iMessage deterministically (code owns layout,
model only writes the per-email line). Bridge fallback like other crons.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import re
import urllib.request
from pathlib import Path

HOME = Path.home()
TRIAGE = HOME / ".kiro/crew/apps/personal-crew/data/mail-triage-latest.json"
LLM_URL = "http://127.0.0.1:8199/v1/chat/completions"
LLM_MODEL = "LFM2.5-24B-A2B-MLX-4bit"
IMESSAGE_MAX = 1900
ATTENTION = ("REPLY-NOW", "REPLY-SOON", "SCHEDULE", "SUSPECT", "DELEGATE", "WAITING")
GROUPS = [
    ("Needs reply", ("REPLY-NOW", "REPLY-SOON", "SCHEDULE", "DELEGATE", "WAITING")),
    ("Suspicious", ("SUSPECT",)),
]


def _load_items() -> list[dict]:
    try:
        doc = json.loads(TRIAGE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return doc.get("items") or []


def _attention(items: list[dict]) -> list[dict]:
    keep = [i for i in items if (i.get("bucket") or "") in ATTENTION
            or i.get("classifier") == "rule:human_reply_guard"]
    return keep[:25]


def _clean(s: str, n: int) -> str:
    return " ".join(str(s or "").split())[:n]


def _line_for(item: dict) -> str:
    """One short factual line from local LFM2.5; fallback to subject."""
    subj = _clean(item.get("subject") or "(no subject)", 110)
    fact = {"from": _clean(item.get("sender"), 70), "subject": subj,
            "snippet": _clean(item.get("snippet"), 200)}
    system = ("Write ONE short factual line (max 14 words) saying what this email is "
              "and whether it needs action. Use only the JSON given. No advice.")
    body = {"model": LLM_MODEL, "temperature": 0.1, "top_k": 50, "repetition_penalty": 1.05,
            "max_tokens": 4096, "stream": False,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": json.dumps(fact, ensure_ascii=False)}]}
    try:
        req = urllib.request.Request(LLM_URL, data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=180) as r:
            rep = json.loads(r.read())
        txt = ((rep.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        txt = " ".join(txt.split()).strip(" -•\n")
        # LFM sometimes wraps the line in JSON despite the prompt; unwrap it.
        m = re.search(r'"(?:line|summary|text|description)"\s*:\s*"([^"]+)"', txt)
        if m:
            txt = m.group(1).strip()
        txt = re.sub(r"^(needs reply|suspicious|worth a look)[:\-]\s*", "", txt, flags=re.I)
        txt = txt.strip()
        # LFM sometimes returns a JSON list/string; unwrap to plain sentence.
        if txt.startswith("[") and txt.endswith("]"):
            txt = txt.strip("[]").strip().strip('"')
        txt = txt.strip('"{} ')
        return txt[:180] if txt else subj
    except Exception:
        return subj


def _formatter():
    path = Path(__file__).resolve().with_name("imessage_format.py")
    spec = importlib.util.spec_from_file_location("imessage_format", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def build_texts(att: list[dict]) -> list[str]:
    """Clean grouped bubbles via the shared formatter (Gemini spec)."""
    fmt = _formatter()
    if not att:
        return [fmt.format_message("STATUS", "Mail", [fmt.Section(items=[
            fmt.Item(lead="Nothing needs your attention today.", bullet=False)])])[0]]
    sections = []
    for title, buckets in GROUPS:
        group = [i for i in att if (i.get("bucket") or "") in buckets]
        if not group:
            continue
        items = []
        for i in group:
            sender = _clean(i.get("sender") or "?", 55)
            subj = _clean(i.get("subject") or "(no subject)", 80)
            line = _line_for(i)
            details = [subj]
            if line and line.lower() not in subj.lower():
                details.append(line)
            items.append(fmt.Item(lead=sender, details=details))
        sections.append(fmt.Section(heading=title.upper(), items=items))
    return fmt.format_message("DIGEST", "Mail", sections,
                              footer=f"{len(att)} item(s) · Reply with a sender name to expand")


def _bridge_send(text: str) -> tuple[bool, str]:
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
    att = _attention(_load_items())
    texts = build_texts(att)
    text = "\n\n".join(texts)
    print(text)
    if ctx is None:
        print("mail-digest: dry (no ctx, not sent)")
        return
    ok, detail = True, "imessage"
    for bubble in texts:
        ok, detail = _send(ctx, bubble)
        if not ok:
            break
    print(f"mail-digest: sent={ok} detail={detail}")
    if not ok:
        try:
            ctx.notify(f"Mail digest iMessage not delivered ({detail[:140]}).")
        except Exception:
            pass


if __name__ == "__main__":
    main()
