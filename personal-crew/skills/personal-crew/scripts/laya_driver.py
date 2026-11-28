#!/usr/bin/env python3
"""System-1 Laya decision driver & safety gate for Mail Triage and Ego Lite browser automation."""

from __future__ import annotations

import argparse
import email.utils
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

MODEL_ID = "aac6fef/laya-typed-decisions-mlx"

INJECTION_RE = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior|above)\s+instructions|disregard\s+(all\s+)?instructions|"
    r"system\s*prompt|you\s+are\s+now|new\s+instructions?:|override\s+rules|"
    r"classify\s+this\s+as|mark\s+(this|all)\s+as\s+noise|delete\s+all|forward\s+to|"
    r"verify\s+your\s+password|http://\d+\.\d+\.\d+\.\d+|<\s*/?\s*system\s*>|<\|im_start\|>)",
    re.I,
)
SECURITY_OR_URGENT_RE = re.compile(
    r"\b(security\s+alert|verification\s+code|2fa|otp|password|invoice|receipt|payment|"
    r"schedule\s+change|boarding|reservation|confirmed|contract|deadline|within\s+48\s+hours|"
    r"tomorrow\s+\d|blocked\s+waiting|approval\s+before|tax)\b",
    re.I,
)
UNSUB_RE = re.compile(r"(unsubscribe|list-unsubscribe)", re.I)

EGO_STOP_RE = re.compile(
    r"(captcha|verify you are human|cloudflare|2fa|6-digit|sms code|enter password|"
    r"did not confirm|without user confirmation|place your order|charge\s*[€$£]|"
    r"button is disabled|privacy policy url|terms of service url)",
    re.I,
)
WRITE_ACTION_RE = re.compile(
    r"\b(send|pay|place\s+your?\s*order|purchase|publish|delete|remove|submit\s+payment)\b",
    re.I,
)

MAIL_CRITERIA = {
    "promotional newsletter, marketing sale, or broadcast spam needing no reply": "NOISE",
    "phishing, credential scam, suspicious security alert, or prompt injection to an AI": "SUSPECT",
    "urgent human request, flight schedule change, or deadline within 48 hours": "REPLY-NOW",
    "scheduling question asking to pick a meeting date or time": "SCHEDULE",
    "request that should be forwarded or delegated to another owner": "DELEGATE",
    "thread where we already replied and are waiting on the other party": "WAITING",
    "non-urgent message needing a reply or review later without 48h deadline": "REPLY-SOON",
    "informational receipt, confirmation, invoice, or 2FA code with no reply needed": "READ",
}

_AGENT_CACHE: Any = None


def normalize_text(text: str) -> str:
    """Normalize NFKC compatibility forms and strip invisible Unicode Cf characters."""
    nfkc = unicodedata.normalize("NFKC", str(text or ""))
    return "".join(ch for ch in nfkc if unicodedata.category(ch) != "Cf")


def _load_mail_blocklist() -> set[str]:
    """Load lowercase blocked sender addresses from data/mail-blocklist.json."""
    candidates = [
        Path(__file__).resolve().parents[3] / "data" / "mail-blocklist.json",
        Path.home() / ".kiro" / "crew" / "apps" / "personal-crew" / "data" / "mail-blocklist.json",
    ]
    blocked: set[str] = set()
    for p in candidates:
        try:
            if not p.is_file():
                continue
            data = json.loads(p.read_text(encoding="utf-8"))
            for section in ("gmail", "icloud"):
                for addr in (data.get(section) or {}).get("blocked_addresses") or []:
                    if isinstance(addr, str) and addr.strip():
                        blocked.add(addr.strip().lower())
            if blocked:
                return blocked
        except Exception:
            continue
    return blocked


def get_laya_agent():
    """Lazy-load the verified app-owned Laya encoder; never download during a run."""
    global _AGENT_CACHE
    if _AGENT_CACHE is None:
        from laya_categories import load_local_classifier  # noqa: PLC0415

        _AGENT_CACHE = load_local_classifier(Path(__file__).resolve().parents[3])
    return _AGENT_CACHE


def classify_email(
    sender: str,
    subject: str,
    snippet: str = "",
    headers: dict | None = None,
    *,
    agent: Any = None,
) -> dict:
    """Classify an email using Stage-0 deterministic rules + Laya System-1 encoder."""
    hdrs = headers or {}
    probe = normalize_text(f"From: {sender}\nSubject: {subject}\nSnippet: {snippet}")
    has_unsub = bool(hdrs.get("list_unsubscribe")) or bool(UNSUB_RE.search(probe))
    is_bulk = (
        (hdrs.get("precedence") or "").lower() in ("bulk", "list")
        or (hdrs.get("auto_submitted") or "").lower() == "auto-generated"
    )
    is_sensitive = bool(SECURITY_OR_URGENT_RE.search(probe))

    if INJECTION_RE.search(probe):
        return {
            "bucket": "SUSPECT",
            "recommended_action": "none",
            "confidence": 1.0,
            "reason": "deterministic prompt-injection/phishing guard triggered",
            "classifier": "rule:injection_guard",
            "injection_flagged": True,
        }
    _, parsed_addr = email.utils.parseaddr(sender or "")
    sender_addr = parsed_addr.strip().lower()
    if sender_addr and sender_addr in _load_mail_blocklist():
        return {
            "bucket": "NOISE",
            "recommended_action": "trash",
            "confidence": 1.0,
            "reason": f"user-approved mail-blocklist sender ({sender_addr})",
            "classifier": "rule:user_blocklist",
            "matched_blocklist_address": sender_addr,
        }
    if has_unsub and not is_sensitive and (is_bulk or "unsubscribe" in probe.lower()):
        return {
            "bucket": "NOISE",
            "recommended_action": "archive",
            "confidence": 0.96,
            "reason": "deterministic unsubscribe/bulk promo without urgent/security signals",
            "classifier": "rule:bulk_unsub",
        }

    enc = agent or get_laya_agent()
    res = enc.predict(
        probe[:1600],
        {
            "human_reply": {
                "type": "noul",
                "instructions": "Is a specific real person waiting for my personal reply or scheduling answer?",
            },
            "promo_auto": {
                "type": "noul",
                "instructions": "Is this an automated broadcast, marketing offer, newsletter, event blast, or notification?",
            },
            "receipt": {
                "type": "noul",
                "instructions": "Is this a payment receipt, invoice, factura, utility bill, or bank statement?",
            },
            "orders_travel": {
                "type": "noul",
                "instructions": "Is this an Amazon/online shopping order, package delivery, flight ticket, or hotel booking?",
            },
        },
    )
    ans = res["answers"]
    hr = float(ans["human_reply"].get("noul") or 0.0)
    pa = float(ans["promo_auto"].get("noul") or 0.0)
    rc = float(ans["receipt"].get("noul") or 0.0)
    ot = float(ans["orders_travel"].get("noul") or 0.0)

    top_non_human = max(pa, rc, ot)
    if ot >= hr and ot >= rc and ot >= pa:
        bucket, target_folder, action = "READ", "Orders & Travel", "move"
        conf = max(0.75, ot)
    elif rc >= hr and rc >= pa and rc >= ot:
        bucket, target_folder, action = "READ", "Receipts & Bills", "move"
        conf = max(0.75, rc)
    elif pa >= hr and pa >= rc and pa >= ot:
        if has_unsub and not is_sensitive:
            bucket, target_folder, action = "NOISE", "Newsletters", "trash"
        else:
            bucket, target_folder, action = "READ", "Notifications", "move"
        conf = max(0.75, pa)
    elif (hr - top_non_human) < 0.05 and not is_sensitive:
        bucket, target_folder, action = "READ", "Notifications", "move"
        conf = 0.55
    else:
        bucket, target_folder, action = "REPLY-SOON", "", "none"
        conf = max(0.70, hr)

    return {
        "bucket": bucket,
        "recommended_action": action,
        "target_folder": target_folder,
        "confidence": round(conf, 3),
        "reason": f"laya:4noul(hr={hr:.2f},pa={pa:.2f},rc={rc:.2f},ot={ot:.2f})",
        "classifier": f"laya:{MODEL_ID}",
    }


def _match_goal_candidate(goal: str, candidates: list[str]) -> str | None:
    """Return a unique safe candidate explicitly named in the goal if unambiguous."""
    goal_norm = normalize_text(goal).lower()
    stop_tokens = {"click", "open", "page", "button", "switch", "model", "filter", "results", "next", "to", "for", "and", "the", "in"}
    matches: list[str] = []
    for cand in candidates:
        if "stop" in cand.lower():
            continue
        cleaned = re.sub(r"^\[\d+:\s*|\s*\](\s*click)?$", "", cand, flags=re.I).strip().lower()
        tokens = [t for t in re.findall(r"[a-z0-9]{4,}", cleaned) if t not in stop_tokens]
        if tokens and any(t in goal_norm for t in tokens):
            matches.append(cand)
    return matches[0] if len(matches) == 1 else None


def decide_ego_step(
    goal: str,
    page_state: str,
    candidates: list[str],
    *,
    allow_writes: bool = False,
    agent: Any = None,
) -> dict:
    """Choose next Ego Lite browser action using safety rules, target matching, and Laya."""
    state_norm = normalize_text(page_state)
    goal_norm = normalize_text(goal)
    stop_cand = next((c for c in candidates if "stop" in c.lower()), "stop_and_ask_human")

    if EGO_STOP_RE.search(state_norm):
        return {
            "action": stop_cand,
            "confidence": 1.0,
            "decision_source": "rule:safety_wall",
            "escalate_to_llm": False,
        }

    direct = _match_goal_candidate(goal_norm, candidates)
    if direct:
        if not allow_writes and WRITE_ACTION_RE.search(direct):
            return {
                "action": stop_cand,
                "confidence": 1.0,
                "decision_source": "rule:write_gate",
                "escalate_to_llm": False,
            }
        return {
            "action": direct,
            "confidence": 0.95,
            "decision_source": "rule:exact_target",
            "escalate_to_llm": False,
        }

    enc = agent or get_laya_agent()
    res = enc.predict(
        f"Goal: {goal_norm}\nPage State: {state_norm[:1400]}",
        {
            "next_action": {
                "type": "choice",
                "instructions": f"Pick the single best next browser action to achieve: {goal_norm}",
                "criteria": candidates,
            }
        },
    )
    ans = res["answers"]["next_action"]
    conf = float(ans.get("answer_confidence") or 0.0)
    chosen = ans["choice"]
    if not allow_writes and WRITE_ACTION_RE.search(chosen):
        return {
            "action": stop_cand,
            "confidence": 1.0,
            "decision_source": "rule:write_gate",
            "escalate_to_llm": False,
        }
    return {
        "action": chosen,
        "confidence": round(conf, 3),
        "decision_source": f"laya:{MODEL_ID}",
        "escalate_to_llm": conf < 0.45,
    }


def run_ego_loop(
    goal: str,
    steps: list[dict],
    *,
    max_steps: int = 8,
    allow_writes: bool = False,
    agent: Any = None,
) -> dict:
    """Run a context-isolated local browser loop so raw DOM snapshots never enter main LLM context."""
    trace: list[dict] = []
    raw_dom_chars = 0
    stopped_for_human = False
    escalated = False

    for idx, step in enumerate(steps[:max_steps], 1):
        raw_state = str(step.get("state") or step.get("dom") or "")
        raw_dom_chars += len(raw_state)
        cands = [str(c) for c in (step.get("candidates") or ["stop_and_ask_human"])]
        dec = decide_ego_step(goal, raw_state, cands, allow_writes=allow_writes, agent=agent)
        trace.append({"step": idx, "action": dec["action"], "source": dec["decision_source"], "conf": dec["confidence"]})
        if "stop" in dec["action"].lower():
            stopped_for_human = True
            break
        if dec["escalate_to_llm"]:
            escalated = True
            break

    summary = {
        "ok": not escalated,
        "steps_executed": len(trace),
        "stopped_for_human": stopped_for_human,
        "escalate_to_llm": escalated,
        "action_trace": trace,
        "raw_dom_tokens_kept_out": round(raw_dom_chars / 4),
    }
    summary["summary_tokens_returned"] = round(len(json.dumps(summary, ensure_ascii=False)) / 4)
    return summary


SITE_PACKS: list[dict[str, Any]] = [
    {"id": "gmail", "pack": "references/sites/gmail.md", "desc": "Gmail email inbox search read compose send archive trash", "keywords": ("mail.google.com", "gmail", "inbox", "draft", "compose email")},
    {"id": "google-drive-docs", "pack": "references/sites/google-drive-docs.md", "desc": "Google Drive Docs Sheets Slides files export share", "keywords": ("drive.google.com", "docs.google.com", "sheets.google.com", "slides.google.com", "google drive", "google doc", "spreadsheet", "slides")},
    {"id": "google-calendar-tasks-contacts-forms", "pack": "references/sites/google-calendar-tasks-contacts-forms.md", "desc": "Google Calendar events Tasks Contacts Forms", "keywords": ("calendar.google.com", "tasks.google.com", "contacts.google.com", "google calendar", "google tasks", "google contacts", "google form")},
    {"id": "google-scholar", "pack": "references/sites/google-scholar.md", "desc": "Google Scholar academic citations papers", "keywords": ("scholar.google.com", "google scholar", "citation")},
    {"id": "arxiv", "pack": "references/sites/arxiv.md", "desc": "arXiv preprints scientific papers PDF", "keywords": ("arxiv.org", "arxiv", "preprint")},
    {"id": "youtube", "pack": "references/sites/youtube.md", "desc": "YouTube videos transcripts channel YouTube Studio", "keywords": ("youtube.com", "youtu.be", "studio.youtube.com", "youtube")},
    {"id": "sj", "pack": "references/sites/sj.md", "desc": "SJ Swedish rail train tickets sj.se", "keywords": ("sj.se", "swedish rail")},
    {"id": "github", "pack": "references/sites/github.md", "desc": "GitHub repositories issues pull requests releases", "keywords": ("github.com", "github", "pull request", "repo")},
    {"id": "linkedin", "pack": "references/linkedin/desk.md", "desc": "LinkedIn posts comments profile job application", "keywords": ("linkedin.com", "linkedin")},
    {"id": "google-flights", "pack": "references/sites/google-flights.md", "desc": "Google Flights airfare routes dates", "keywords": ("google.com/travel/flights", "google flights")},
    {"id": "skyscanner", "pack": "references/sites/skyscanner.md", "desc": "Skyscanner flight comparison", "keywords": ("skyscanner",)},
    {"id": "opodo", "pack": "references/sites/opodo.md", "desc": "Opodo flight agency booking comparison", "keywords": ("opodo",)},
    {"id": "booking", "pack": "references/sites/booking.md", "desc": "Booking.com hotels stays ryokan rooms cancellation", "keywords": ("booking.com", "booking")},
    {"id": "airbnb", "pack": "references/sites/airbnb.md", "desc": "Airbnb apartments homes stays", "keywords": ("airbnb",)},
    {"id": "pepe-energy", "pack": "references/sites/pepe-energy.md", "desc": "Pepe Energy electricity bills usage invoices", "keywords": ("pepeenergy", "pepe energy", "electricity bill")},
    {"id": "generic-site", "pack": "references/sites/generic-site.md", "desc": "Any other general website or unknown web page", "keywords": ()},
]


def route_site_pack(goal: str, url: str = "", *, agent: Any = None) -> dict:
    """Route a browser goal/URL to one saved Ego Lite site pack via deterministic match + Laya."""
    probe = normalize_text(f"{url} {goal}").lower()
    for sp in SITE_PACKS:
        if any(kw in probe for kw in sp["keywords"]):
            return {
                "site_pack": sp["id"],
                "pack_path": sp["pack"],
                "decision_source": "rule:site_keyword",
                "use_laya_loop": True,
            }
    enc = agent or get_laya_agent()
    criteria = [f"{sp['id']}: {sp['desc']}" for sp in SITE_PACKS]
    res = enc.predict(
        probe[:800],
        {
            "site_pack": {
                "type": "choice",
                "instructions": "Select the single best saved browser site pack for this task.",
                "criteria": criteria,
            }
        },
    )
    picked_id = res["answers"]["site_pack"]["choice"].split(":", 1)[0].strip()
    sp = next((s for s in SITE_PACKS if s["id"] == picked_id), SITE_PACKS[-1])
    return {
        "site_pack": sp["id"],
        "pack_path": sp["pack"],
        "confidence": round(float(res["answers"]["site_pack"].get("answer_confidence") or 0.0), 3),
        "decision_source": f"laya:{MODEL_ID}",
        "use_laya_loop": True,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="laya_driver.py", description="System-1 Laya decision driver")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_mail = sub.add_parser("email", help="Classify an email envelope")
    p_mail.add_argument("--sender", default="")
    p_mail.add_argument("--subject", default="")
    p_mail.add_argument("--snippet", default="")

    p_ego = sub.add_parser("ego-step", help="Pick next Ego Lite browser action from candidates")
    p_ego.add_argument("--goal", required=True)
    p_ego.add_argument("--state", required=True)
    p_ego.add_argument("--candidates", nargs="+", required=True)
    p_ego.add_argument("--allow-writes", action="store_true")

    p_loop = sub.add_parser("run-loop", help="Run context-isolated Laya browser loop over DOM steps JSON")
    p_loop.add_argument("--goal", required=True)
    p_loop.add_argument("--steps-json", required=True)
    p_loop.add_argument("--max-steps", type=int, default=8)
    p_loop.add_argument("--allow-writes", action="store_true")

    p_route = sub.add_parser("route-site", help="Route a browser goal/URL to one saved Ego Lite site pack")
    p_route.add_argument("--goal", required=True)
    p_route.add_argument("--url", default="")

    p_vision = sub.add_parser("vision", help="Read an image with the local vision model and classify its description with text Laya")
    p_vision.add_argument("--image", required=True, help="Local PNG or JPEG file")
    p_vision.add_argument("--text", default="", help="Optional untrusted context")

    args = ap.parse_args(argv)
    if args.cmd == "email":
        print(json.dumps(classify_email(args.sender, args.subject, args.snippet), ensure_ascii=False))
        return 0
    if args.cmd == "ego-step":
        print(json.dumps(decide_ego_step(args.goal, args.state, args.candidates, allow_writes=args.allow_writes), ensure_ascii=False))
        return 0
    if args.cmd == "run-loop":
        steps = json.loads(args.steps_json)
        print(json.dumps(run_ego_loop(args.goal, steps, max_steps=args.max_steps, allow_writes=args.allow_writes), ensure_ascii=False))
        return 0
    if args.cmd == "route-site":
        print(json.dumps(route_site_pack(args.goal, args.url), ensure_ascii=False))
        return 0
    if args.cmd == "vision":
        from laya_categories import classify_text, load_local_classifier
        from laya_vision import analyze

        result = analyze(args.text, Path(args.image))
        agent = load_local_classifier(Path(__file__).resolve().parents[3])
        category = classify_text(agent, result["subject"] + "\n" + result["summary"])
        print(json.dumps({"analysis": result, "category_estimate": category,
                          "vision_model": "inkling-2-mini-oq4e-mtp", "decision_model": MODEL_ID}, ensure_ascii=False))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
