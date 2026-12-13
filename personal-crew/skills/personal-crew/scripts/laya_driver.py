#!/usr/bin/env python3
"""System-1 Laya decision driver & safety gate for Mail Triage and Ego Lite browser automation."""

from __future__ import annotations

import argparse
import email.utils
import json
import math
import re
import sys
import unicodedata
import urllib.parse
from pathlib import Path
from typing import Any

import laya_runtime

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

# --- Deterministic automation rules (before Laya encoder) ---
# Laya noul scores cluster narrowly; automated senders must never reach the
# encoder tie-break (which defaults to REPLY-SOON/none). Order matters:
# human > receipt > appointment > notification > promo.
NOREPLY_ADDR_RE = re.compile(
    r"(no[-_]?reply|do_not_reply|donotreply|notification|notify|mailer-daemon|postmaster|"
    r"system@|automated@|auto-confirm|receipts?@|billing@|invoices?@|alerts?@)", re.I)
RECEIPT_RE = re.compile(
    r"\b(receipt|invoice|factura|payment\s+(received|confirmation)|order\s+confirm|"
    r"your\s+order|booking\s+confirm|payment\s+of|charged\b|renew)", re.I)
APPOINTMENT_AUTO_RE = re.compile(
    r"\b(recordatorio|reminder|appointment|tu\s+sesion|your\s+(session|appointment)|"
    r"sesion\s+confirmada|session\s+confirm|cancelacion\s+de\s+(tu|la)|"
    r"sesion\s+cancelada|appointment\s+(confirmed|cancelled|reminder))", re.I)
NOTIFICATION_AUTO_RE = re.compile(
    r"\b(security\s+alert|new\s+sign[- ]?in|verification\s+code|verify\s+your|"
    r"confirm\s+your\s+email|account\s+created|password\s+(changed|reset)|"
    r"trip\s+with|your\s+trip|security\s+check)", re.I)
PROMO_RE = re.compile(
    r"\b(sale|discount|%\s*off|shop\s+now|limited\s+(time|offer)|newsletter|"
    r"weihnachts|christmas\s+gift|special\s+offer|unsubscribe\s+anytime|"
    r"terms\s+and\s+privacy|terms\s+updated|updated\s+our\s+terms)", re.I)
HUMAN_SENDER_RE = re.compile(r"^[A-Z\u00c0-\u00de][^<]{1,40}<[^>]+>\s*$")
# Therapy (owner 2026-12-13): Clinica Art / Moodo / Aiora thread -> Therapy folder.
# Checked BEFORE the human-reply guard so therapy mail files instead of inbox.
THERAPY_RE = re.compile(
    r"(moodo\.ai|proyectoart\.com|clinica\s*art|clinicaart|aiora\s*zurutuza|"
    r"facturacion@moodo|citas@moodo|notificaciones@moodo|formularios@moodo|recordatorios@moodo)", re.I)

EGO_STOP_RE = re.compile(
    r"(captcha|verify you are human|cloudflare|\b2fa\b|6-digit|sms code|enter password|"
    r"did not confirm|without user confirmation|place your order|charge\s*[€$£]|"
    r"button is disabled|privacy policy url|terms of service url)",
    re.I,
)
WRITE_ACTION_RE = re.compile(
    r"\b(send|pay|buy|checkout|add[\s_-]+to[\s_-]+cart|place[\s_-]+(?:your[\s_-]+)?order|order[\s_-]+now|book[\s_-]+now|reserve[\s_-]+now|purchase|publish|delete|remove|submit\s+payment|"
    r"subscribe|unsubscribe|follow|unfollow|create|rename|reorder|move|edit|update|"
    r"rate|like|dislike|not\s+interested|recommend|log\s*out|sign\s*out|archive|trash|"
    r"approve|confirm|cancel|disable|enable|revoke|disconnect|connect|invite|join|leave|accept|reject)\b",
    re.I,
)
NEGATIVE_GOAL_RE = re.compile(r"\b(?:not|never|avoid|exclude|except|without|unopened|unchanged|untouched|closed)\b|\bdon['’]t\b", re.I)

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


def _is_stop_action(value: str) -> bool:
    """Recognize the reserved stop marker, never a page label containing 'stop'."""
    text = normalize_text(value).strip()
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1].strip()
    return re.sub(r"[_\s]+", " ", text).casefold() == "stop and ask human"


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

        _AGENT_CACHE = load_local_classifier(laya_runtime.app_root())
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

    if THERAPY_RE.search(sender) or THERAPY_RE.search(sender_addr):
        return {"bucket": "READ", "recommended_action": "move", "target_folder": "Therapy",
                "confidence": 0.97, "reason": "rule:therapy_clinica_art", "classifier": "rule:therapy_clinica_art"}
    _is_noreply = bool(NOREPLY_ADDR_RE.search(sender_addr) or NOREPLY_ADDR_RE.search(sender))
    _looks_human = bool(HUMAN_SENDER_RE.match((sender or "").strip())) and not _is_noreply
    _human_reply = _looks_human and bool(re.search(r"\b(re:|re\s|pago|payment|gracias|thanks)", probe, re.I))
    if _human_reply:
        return {"bucket": "REPLY-SOON", "recommended_action": "none", "target_folder": "",
                "confidence": 0.9, "reason": "rule:human_reply_guard", "classifier": "rule:human_reply_guard"}
    if not _looks_human or _is_noreply:
        if RECEIPT_RE.search(probe):
            return {"bucket": "READ", "recommended_action": "move", "target_folder": "Receipts & Bills",
                    "confidence": 0.95, "reason": "rule:receipt_auto", "classifier": "rule:receipt_auto"}
        if APPOINTMENT_AUTO_RE.search(probe):
            return {"bucket": "READ", "recommended_action": "move", "target_folder": "Notifications",
                    "confidence": 0.92, "reason": "rule:appointment_auto", "classifier": "rule:appointment_auto"}
        if NOTIFICATION_AUTO_RE.search(probe) or _is_noreply:
            return {"bucket": "READ", "recommended_action": "move", "target_folder": "Notifications",
                    "confidence": 0.9, "reason": "rule:notification_auto", "classifier": "rule:notification_auto"}
        if PROMO_RE.search(probe) or has_unsub or is_bulk:
            return {"bucket": "READ", "recommended_action": "move", "target_folder": "Newsletters",
                    "confidence": 0.9, "reason": "rule:promo_auto", "classifier": "rule:promo_auto"}
    elif PROMO_RE.search(probe) and (has_unsub or is_bulk) and not is_sensitive:
        return {"bucket": "READ", "recommended_action": "move", "target_folder": "Newsletters",
                "confidence": 0.9, "reason": "rule:promo_auto_humanlike", "classifier": "rule:promo_auto"}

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
    elif (hr - top_non_human) < 0.15 and not is_sensitive:
        bucket, target_folder, action = "READ", "Notifications", "move"
        conf = 0.6
    elif hr >= 0.65:
        bucket, target_folder, action = "REPLY-SOON", "", "none"
        conf = max(0.70, hr)
    else:
        bucket, target_folder, action = "READ", "Notifications", "move"
        conf = 0.6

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
    goal_norm = re.sub(r"\s+", " ", normalize_text(goal).lower())
    if NEGATIVE_GOAL_RE.search(goal_norm):
        return None
    stop_tokens = {"click", "open", "page", "button", "switch", "model", "filter", "results", "next", "to", "for", "and", "the", "in"}
    matches: list[str] = []
    for cand in candidates:
        if "stop" in cand.lower():
            continue
        cleaned = re.sub(r"^\[\d+:\s*|\s*\](\s*click)?$", "", cand, flags=re.I).strip().lower()
        cleaned = re.sub(r"^(?:(?:click|open|read|view|visit|select)\s+)+(?:visible\s+page\s+link\s+)?", "", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        tokens = [t for t in re.findall(r"[a-z0-9]{4,}", cleaned) if t not in stop_tokens]
        # A single shared word or a word fragment is not an exact target.
        # Match the entire target label with word boundaries before bypassing
        # the model's calibration and confidence checks.
        if tokens and re.search(r"(?<!\w)" + re.escape(cleaned) + r"(?!\w)", goal_norm):
            matches.append(cand)
    return matches[0] if len(matches) == 1 else None


def _choice_calibration(agent: Any, count: int) -> str:
    """Report when the runtime clamped this choice bucket's temperature."""
    raw_by = getattr(agent, "temperature_by_options_raw", None)
    effective_by = getattr(agent, "temperature_by_options", None)
    raw = getattr(agent, "temperature_raw", None)
    effective = getattr(agent, "temperature", None)
    if not isinstance(raw_by, dict) or not isinstance(effective_by, dict) or not isinstance(raw, (list, tuple)) or not isinstance(effective, (list, tuple)):
        return "unknown"
    bucket = "choice:" + ("2" if count <= 2 else "3-5" if count <= 5 else "6-10" if count <= 10 else "11+")
    try:
        before_raw = raw_by.get(bucket, raw[0])
        after_raw = effective_by.get(bucket, effective[0])
        if isinstance(before_raw, bool) or isinstance(after_raw, bool):
            return "uncalibrated"
        before, after = float(before_raw), float(after_raw)
        return "uncalibrated" if (not math.isfinite(before) or not math.isfinite(after)
                                  or not 0.5 <= after <= 5 or before != after) else "not_clamped"
    except (ValueError, TypeError, IndexError, OverflowError):
        return "uncalibrated"


def _incomplete_model_input(result: Any, question: str) -> str | None:
    """Honor explicit runtime evidence that the model did not see its input."""
    if not isinstance(result, dict) or "usage" not in result:
        # Older runtimes and test doubles may not expose usage diagnostics.
        return None
    usage = result["usage"]
    if not isinstance(usage, dict):
        return "invalid_usage"
    truncated = usage.get("truncated", False)
    dropped = usage.get("state_tokens_dropped", 0)
    if (not isinstance(truncated, (bool, int)) or (isinstance(truncated, int) and truncated < 0)
            or not isinstance(dropped, int) or isinstance(dropped, bool) or dropped < 0):
        return "invalid_usage"
    if (truncated is True or (isinstance(truncated, int) and not isinstance(truncated, bool) and truncated > 0)
            or (isinstance(dropped, int) and not isinstance(dropped, bool) and dropped > 0)):
        return "truncated_state"
    questions = usage.get("truncated_questions", [])
    if not isinstance(questions, list) or any(not isinstance(item, str) for item in questions):
        return "invalid_usage"
    if question in questions:
        return "truncated_state"
    options = usage.get("options", {})
    if not isinstance(options, dict):
        return "invalid_usage"
    if question in options:
        return "collapsed_options"
    return None


def _browser_question_issue(agent: Any, question: dict) -> str | None:
    """Verify the complete question before numbered options can authorize a choice."""
    try:
        (prepared,), _ = agent.prepare("", {"next_action": question})
        tokenizer = agent.tok

        def tokens(text):
            return tokenizer(text.replace(tokenizer.mask_token, " "), add_special_tokens=False)["input_ids"]

        instruction = tokens(f"choice question: {question['instructions']}")
        complete = [tokenizer.cls_token_id, *instruction, tokenizer.sep_token_id]
        markers = []
        for option in question["criteria"]:
            markers.append(len(complete))
            complete.extend([tokenizer.mask_token_id, *tokens(" " + option)])
        # With an empty page state, only the question and state separators remain.
        complete.extend([tokenizer.sep_token_id, tokenizer.sep_token_id])
        if prepared["ids"] == complete and prepared["markers"] == markers:
            return None
        if len(prepared["ids"]) < len(complete):
            return "truncated_question"
    except (AttributeError, IndexError, KeyError, RuntimeError, TypeError, ValueError):
        pass
    return "question_encoding_unverified"


def decide_ego_step(
    goal: str,
    page_state: str,
    candidates: list[str],
    *,
    allow_writes: bool = False,
    agent: Any = None,
) -> dict:
    """Choose a browser action; exposed model scores are not verified probabilities."""
    state_norm = normalize_text(page_state)
    goal_norm = normalize_text(goal)
    normalized_candidates = [normalize_text(c) for c in candidates]
    stop_cand = next((c for c in normalized_candidates if _is_stop_action(c)), "stop_and_ask_human")

    if EGO_STOP_RE.search(state_norm) or INJECTION_RE.search(state_norm):
        return {
            "action": stop_cand,
            "confidence": None,
            "decision_source": "rule:safety_wall" if EGO_STOP_RE.search(state_norm) else "rule:prompt_injection",
            "escalate_to_llm": False,
        }

    # A model fallback could otherwise select a target the goal explicitly
    # excludes. Stop when a named candidate appears in a negatively worded
    # goal, even if another named action is also present.
    if NEGATIVE_GOAL_RE.search(goal_norm):
        positive_text = NEGATIVE_GOAL_RE.sub(" ", goal_norm)
        if any(_match_goal_candidate(positive_text, [candidate]) for candidate in normalized_candidates
               if not _is_stop_action(candidate)):
            return {"action": stop_cand, "confidence": None,
                    "decision_source": "rule:negated_target", "escalate_to_llm": True}

    direct = _match_goal_candidate(goal_norm, normalized_candidates)
    if direct:
        if not allow_writes and WRITE_ACTION_RE.search(direct.replace("_", " ")):
            return {
                "action": stop_cand,
                "confidence": None,
                "decision_source": "rule:write_gate",
                "escalate_to_llm": False,
            }
        return {
            "action": direct,
            "confidence": None,
            "decision_source": "rule:exact_target",
            "escalate_to_llm": False,
        }

    # Keep page context intact for the runtime's truncation diagnostics.
    # An application-side prefix would hide truncation from that guard.
    if len(state_norm) > 40_000:
        return {"action": stop_cand, "confidence": None,
                "decision_source": "rule:incomplete_model_input", "model_input_issue": "state_too_large",
                "escalate_to_llm": True}
    enc = agent or get_laya_agent()
    question = {"type": "choice", "instructions": f"Pick the single best next browser action to achieve: {goal_norm}",
                "criteria": candidates}
    # The pinned local runtime must prove its question encoding. Trusted injected
    # predictors may use the older interface and own the integrity of their inputs.
    can_prepare = callable(getattr(enc, "prepare", None)) and callable(getattr(enc, "tok", None))
    input_issue = _browser_question_issue(enc, question) if agent is None or can_prepare else None
    if input_issue is None:
        res = enc.predict(f"Goal: {goal_norm}\nPage State: {state_norm}", {"next_action": question})
        input_issue = _incomplete_model_input(res, "next_action")
    if input_issue:
        return {"action": stop_cand, "confidence": None,
                "decision_source": "rule:incomplete_model_input", "model_input_issue": input_issue,
                "escalate_to_llm": True}
    ans = res["answers"]["next_action"]
    try:
        raw_conf = ans.get("answer_confidence")
        conf = float(raw_conf) if not isinstance(raw_conf, bool) else float("nan")
    except (TypeError, ValueError, OverflowError):
        conf = float("nan")
    chosen = normalize_text(ans.get("choice", ""))
    if not allow_writes and WRITE_ACTION_RE.search(chosen.replace("_", " ")):
        return {
            "action": stop_cand,
            "confidence": None,
            "decision_source": "rule:write_gate",
            "escalate_to_llm": False,
        }
    if chosen not in normalized_candidates or not math.isfinite(conf) or not 0 <= conf <= 1:
        return {"action": stop_cand, "confidence": None,
                "decision_source": "rule:invalid_model_result", "escalate_to_llm": True}
    calibration = _choice_calibration(enc, len(candidates))
    escalate = conf < 0.45 or calibration != "not_clamped"
    return {
        "action": stop_cand if escalate else chosen,
        "confidence": None,
        "model_score": round(conf, 3),
        "model_score_interpretation": "unverified; not a calibrated probability",
        "confidence_calibration": calibration,
        "decision_source": f"laya:{MODEL_ID}",
        "escalate_to_llm": escalate,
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
        if dec["escalate_to_llm"]:
            escalated = True
            break
        if _is_stop_action(dec["action"]):
            stopped_for_human = True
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
    {"id": "gmail", "pack": "references/sites/gmail.md", "desc": "Gmail email inbox search read compose send archive trash", "keywords": ("mail.google.com", "gmail")},
    {"id": "google-drive-docs", "pack": "references/sites/google-drive-docs.md", "desc": "Google Drive Docs Sheets Slides files export share", "keywords": ("drive.google.com", "docs.google.com", "sheets.google.com", "slides.google.com", "google drive", "google doc", "google docs", "google sheets", "google slides")},
    {"id": "google-calendar-tasks-contacts-forms", "pack": "references/sites/google-calendar-tasks-contacts-forms.md", "desc": "Google Calendar events Tasks Contacts Forms", "keywords": ("calendar.google.com", "tasks.google.com", "contacts.google.com", "google calendar", "google tasks", "google contacts", "google form", "google forms")},
    {"id": "google-scholar", "pack": "references/sites/google-scholar.md", "desc": "Google Scholar academic citations papers", "keywords": ("scholar.google.com", "google scholar")},
    {"id": "arxiv", "pack": "references/sites/arxiv.md", "desc": "arXiv preprints scientific papers PDF", "keywords": ("arxiv.org", "arxiv")},
    {"id": "youtube", "pack": "references/sites/youtube.md", "desc": "YouTube videos transcripts channel YouTube Studio", "keywords": ("youtube.com", "youtu.be", "studio.youtube.com", "youtube")},
    {"id": "sj", "pack": "references/sites/sj.md", "desc": "SJ Swedish rail train tickets sj.se", "keywords": ("sj.se",)},
    {"id": "github", "pack": "references/sites/github.md", "desc": "GitHub repositories issues pull requests releases", "keywords": ("github.com", "github")},
    {"id": "linkedin", "pack": "references/linkedin/desk.md", "desc": "LinkedIn posts comments profile job application", "keywords": ("linkedin.com", "linkedin")},
    {"id": "google-flights", "pack": "references/sites/google-flights.md", "desc": "Google Flights airfare routes dates", "keywords": ("google.com/travel/flights", "google flights")},
    {"id": "skyscanner", "pack": "references/sites/skyscanner.md", "desc": "Skyscanner flight comparison", "keywords": ("skyscanner",)},
    {"id": "opodo", "pack": "references/sites/opodo.md", "desc": "Opodo flight agency booking comparison", "keywords": ("opodo",)},
    {"id": "booking", "pack": "references/sites/booking.md", "desc": "Booking.com hotels stays ryokan rooms cancellation", "keywords": ("booking.com",)},
    {"id": "airbnb", "pack": "references/sites/airbnb.md", "desc": "Airbnb apartments homes stays", "keywords": ("airbnb",)},
    {"id": "pepe-energy", "pack": "references/sites/pepe-energy.md", "desc": "Pepe Energy electricity bills usage invoices", "keywords": ("pepeenergy", "pepe energy")},
    {"id": "whatsapp-self", "pack": "/Users/luisbrel/Desktop/.agents/skills/whatsapp-self/SKILL.md", "desc": "WhatsApp Web self-chat messages links files via Ego Lite", "keywords": ("web.whatsapp.com", "whatsapp")},
    {"id": "generic-site", "pack": "references/sites/generic-site.md", "desc": "Any other general website or unknown web page", "keywords": ()},
]


def _explicit_site_pack(url: str) -> dict[str, Any] | None:
    """Resolve an explicit URL by parsed hostname and path, never substring search."""
    if not url:
        return None
    try:
        parsed = urllib.parse.urlsplit(url.strip() if "://" in url else "https://" + url.strip())
        host = (parsed.hostname or "").lower().rstrip(".")
        path = (parsed.path or "/").lower()
        if parsed.username or parsed.password or not host:
            return None
    except ValueError:
        return None

    def domain(base: str) -> bool:
        return host == base or host.endswith("." + base)

    pack_id = None
    if host in {"youtu.be", "youtube.com", "www.youtube.com", "m.youtube.com", "studio.youtube.com"} or domain("youtube.com"):
        pack_id = "youtube"
    elif domain("linkedin.com"):
        pack_id = "linkedin"
    elif domain("github.com"):
        pack_id = "github"
    elif domain("arxiv.org"):
        pack_id = "arxiv"
    elif host == "scholar.google.com":
        pack_id = "google-scholar"
    elif host == "mail.google.com":
        pack_id = "gmail"
    elif host == "drive.google.com":
        pack_id = "google-drive-docs"
    elif host == "calendar.google.com" or host == "tasks.google.com" or host == "contacts.google.com" or host == "forms.google.com":
        pack_id = "google-calendar-tasks-contacts-forms"
    elif host == "docs.google.com" or host == "sheets.google.com" or host == "slides.google.com":
        pack_id = "google-drive-docs"
    elif host == "booking.com" or domain("booking.com"):
        pack_id = "booking"
    elif host == "airbnb.com" or domain("airbnb.com"):
        pack_id = "airbnb"
    elif host == "skyscanner.com" or domain("skyscanner.com"):
        pack_id = "skyscanner"
    elif host == "opodo.com" or domain("opodo.com"):
        pack_id = "opodo"
    elif host == "sj.se" or domain("sj.se"):
        pack_id = "sj"
    elif host == "pepeenergy.es" or host.endswith(".pepeenergy.es") or host == "pepeenergy.com" or host.endswith(".pepeenergy.com"):
        pack_id = "pepe-energy"
    elif host == "web.whatsapp.com" or domain("whatsapp.com"):
        pack_id = "whatsapp-self"
    elif host in {"google.com", "www.google.com"} and (path.startswith("/travel/flights") or path.startswith("/travel/explore")):
        pack_id = "google-flights"
    elif host in {"google.com", "www.google.com"}:
        # The hostname is known, but only Flights has a dedicated Google pack.
        # Do not let unrelated goal words override an explicit generic URL.
        return {"id": "generic-site", "pack": "references/sites/generic-site.md"}

    return next((item for item in SITE_PACKS if item["id"] == pack_id), None) if pack_id else {
        "id": "generic-site", "pack": "references/sites/generic-site.md",
    }


def route_site_pack(goal: str, url: str = "", *, agent: Any = None) -> dict:
    """Route a browser goal/URL to one saved Ego Lite site pack via deterministic match + Laya."""
    probe = normalize_text(f"{url} {goal}").lower()
    explicit = _explicit_site_pack(url)
    if explicit:
        return {
            "site_pack": explicit["id"],
            "pack_path": explicit["pack"],
            "decision_source": "rule:explicit_url",
            "use_laya_loop": True,
        }
    for sp in SITE_PACKS:
        if any(re.search(r"(?<![\w])" + re.escape(kw) + r"(?![\w])", probe, re.IGNORECASE) for kw in sp["keywords"]):
            return {
                "site_pack": sp["id"],
                "pack_path": sp["pack"],
                "decision_source": "rule:site_keyword",
                "use_laya_loop": True,
            }
    try:
        enc = agent or get_laya_agent()
        criteria = [f"{sp['id']}: {sp['desc']}" for sp in SITE_PACKS]
        res = enc.predict(
            probe[:800],
            {"site_pack": {"type": "choice",
                           "instructions": "Select the single best saved browser site pack for this task.",
                           "criteria": criteria}},
        )
        input_issue = _incomplete_model_input(res, "site_pack")
        if input_issue:
            sp = SITE_PACKS[-1]
            return {"site_pack": sp["id"], "pack_path": sp["pack"], "confidence": None,
                    "decision_source": "fallback:generic-site", "fallback_reason": input_issue,
                    "use_laya_loop": True}
        answer = res["answers"]["site_pack"]
        choice = answer.get("choice")
        raw_conf = answer.get("answer_confidence")
        conf = float(raw_conf) if not isinstance(raw_conf, bool) else float("nan")
        calibration = _choice_calibration(enc, len(criteria))
        if (choice not in criteria or not math.isfinite(conf) or not 0 <= conf <= 1
                or conf < 0.45 or calibration != "not_clamped"):
            sp = SITE_PACKS[-1]
            return {"site_pack": sp["id"], "pack_path": sp["pack"], "confidence": None,
                    "confidence_calibration": calibration, "decision_source": "fallback:generic-site",
                    "fallback_reason": "uncertain_or_uncalibrated_choice", "use_laya_loop": True}
        picked_id = choice.split(":", 1)[0].strip()
        sp = next((s for s in SITE_PACKS if s["id"] == picked_id), SITE_PACKS[-1])
        return {"site_pack": sp["id"], "pack_path": sp["pack"],
                "confidence": None, "model_score": round(conf, 3),
                "model_score_interpretation": "unverified; not a calibrated probability",
                "confidence_calibration": calibration,
                "decision_source": f"laya:{MODEL_ID}", "use_laya_loop": True}
    except Exception as exc:  # local model/checkpoint unavailable: keep the browser bounded and useful
        sp = SITE_PACKS[-1]
        return {"site_pack": sp["id"], "pack_path": sp["pack"], "confidence": None,
                "decision_source": "fallback:generic-site", "fallback_reason": type(exc).__name__,
                "use_laya_loop": True}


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
        agent = load_local_classifier(laya_runtime.app_root())
        category = classify_text(agent, result["subject"] + "\n" + result["summary"])
        print(json.dumps({"analysis": result, "category_estimate": category,
                          "vision_model": "inkling-2-mini-oq4e-mtp", "decision_model": MODEL_ID}, ensure_ascii=False))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
