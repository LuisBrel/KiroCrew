"""Pipeline board and calendar (0.17.0): read from the files in the Business folder, never stored.

Pipeline: the lead records in ``Pipeline/leads/`` by stage, the clients in ``Clients/`` with the furthest stage
their files show, and every overdue task. Calendar: tax dates, follow-ups, deadlines and deletion dates.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from .business import SLUG, Reader, day, number, short

LEAD_STAGES = ("found", "verified", "checked", "route_chosen", "contacted", "replied", "call", "proposal", "won", "lost")
CLIENT_STAGES = ("onboarded", "delivered", "invoiced", "paid")
OPEN_INVOICE = ("sent", "part paid")
DONE_WORDS = ("done", "filed", "paid", "submitted", "closed", "cancelled")
PROJECT_OPEN = ("proposed", "active", "paused")
KINDS = ("tax", "follow-up", "deadline", "deletion")
STAGE_NOTE = ("A client's stage is the furthest one its files show (client.json, a project accepted or closed, an "
              "invoice sent, every sent invoice paid). Referral asks are in the client's 03-communication folder.")


def _done(value: Any) -> bool:
    if value is None or value is False:
        return False
    if isinstance(value, str):
        return bool(value.strip()) and value.strip().lower() not in ("no", "false", "open", "not done")
    return bool(value)


def _tasks(record: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    tasks = record.get("tasks")
    for task in tasks[:100] if isinstance(tasks, list) else []:
        if isinstance(task, dict):
            out.append({"task": short(task.get("task"), 200), "due": day(task.get("due")), "done": _done(task.get("done"))})
    return out


def leads(reader: Reader) -> list[tuple[str, dict[str, Any]]]:
    found = []
    for name in reader.entries("Pipeline/leads", dirs=False, suffix=".json"):
        rel = "Pipeline/leads/" + name
        record = reader.record(rel)
        if record is not None:
            found.append((rel, record))
    return found


def clients(reader: Reader) -> list[dict[str, Any]]:
    out = []
    for slug in reader.entries("Clients", dirs=True):
        if not SLUG.fullmatch(slug):
            reader.problem("Clients/" + slug, "not a client slug (lower case, letters, digits and hyphens); not read")
            continue
        base = "Clients/" + slug + "/"
        record = reader.record(base + "client.json")
        if record is None and reader.path(base + "client.json") is None:
            reader.problem(base + "client.json", "missing; the client folder has no record yet")
        projects = []
        for project in reader.entries(base + "04-projects", dirs=True):
            rel = base + "04-projects/" + project + "/project.json"
            data = reader.record(rel)
            if data is not None:
                projects.append((rel, project, data))
        register_rel = base + "05-finance/invoice-register.json"
        register = reader.record(register_rel)
        invoices = reader.rows(register, "invoices", register_rel) if register else []
        retention_rel = base + "retention.json"
        retention = reader.record(retention_rel)
        out.append({"slug": slug, "base": base, "record": record, "projects": projects,
                    "invoices": (register_rel, invoices), "retention": (retention_rel, retention)})
    return out


def _stage(client: dict[str, Any]) -> str | None:
    if client["record"] is None:
        return None
    stage = "onboarded"
    if any(p[2].get("status") in ("accepted", "closed") for p in client["projects"]):
        stage = "delivered"
    sent = [i for i in client["invoices"][1] if i.get("status") in OPEN_INVOICE + ("paid",)]
    if sent:
        stage = "invoiced"
        if all(i.get("status") == "paid" for i in sent):
            stage = "paid"
    return stage


def pipeline_view(reader: Reader, today: date) -> dict[str, Any]:
    stages: dict[str, list[dict[str, Any]]] = {stage: [] for stage in LEAD_STAGES}
    overdue: list[dict[str, Any]] = []
    for rel, record in leads(reader):
        stage = record.get("stage")
        if stage not in LEAD_STAGES:
            reader.problem(rel, "unknown stage; a lead stage is one of " + ", ".join(LEAD_STAGES))
            continue
        tasks = _tasks(record)
        open_tasks = sorted((t for t in tasks if not t["done"] and t["due"]), key=lambda t: t["due"])
        late = [t for t in open_tasks if t["due"] < today]
        name = short(record.get("lead"), 60) or rel.rsplit("/", 1)[1][:-5]
        for task in late:
            overdue.append({"date": task["due"].isoformat(), "kind": "lead-task", "file": rel,
                            "what": (task["task"] or "task") + " (" + name + ")"})
        deletion, contact = day(record.get("delete_after")), day(record.get("last_contact"))
        score = record.get("score")
        stages[stage].append({
            "lead": name, "file": rel, "business_name": short(record.get("business_name"), 200),
            "country": short(record.get("country"), 8), "sector": short(record.get("sector"), 80),
            "score": number(score.get("total")) if isinstance(score, dict) else None,
            "next_task": {"task": open_tasks[0]["task"], "due": open_tasks[0]["due"].isoformat()} if open_tasks else None,
            "overdue_tasks": len(late), "last_contact": contact.isoformat() if contact else None,
            "delete_after": deletion.isoformat() if deletion else None, "delete_due": bool(deletion and deletion <= today)})
    client_rows = []
    for client in clients(reader):
        record = client["record"] or {}
        projects = []
        for rel, slug, data in client["projects"]:
            target = day(data.get("target_date"))
            late = bool(target and target < today and data.get("status") == "active")
            if late:
                overdue.append({"date": target.isoformat(), "kind": "project", "file": rel,
                                "what": "Target date passed: " + (short(data.get("title"), 120) or slug) + " (" + client["slug"] + ")"})
            projects.append({"project": slug, "file": rel, "title": short(data.get("title"), 200),
                             "status": short(data.get("status"), 20), "target_date": target.isoformat() if target else None,
                             "overdue": late})
        register_rel, invoices = client["invoices"]
        open_count, late_invoices = 0, []
        for invoice in invoices:
            if invoice.get("status") not in OPEN_INVOICE:
                continue
            open_count += 1
            due = day(invoice.get("due_date"))
            if due and due < today:
                what = "Payment overdue: invoice " + (short(str(invoice.get("number")), 40) or "?") + " (" + client["slug"] + ")"
                late_invoices.append({"number": short(str(invoice.get("number")), 40), "due_date": due.isoformat()})
                overdue.append({"date": due.isoformat(), "kind": "invoice", "file": register_rel, "what": what})
        client_rows.append({"client": client["slug"], "file": client["base"] + "client.json",
                            "name": short(record.get("trading_name"), 200) or short(record.get("legal_name"), 200),
                            "country": short(record.get("country"), 8), "status": short(record.get("status"), 20),
                            "stage": _stage(client), "projects": projects, "open_invoices": open_count,
                            "overdue_invoices": late_invoices})
    overdue.sort(key=lambda row: (row["date"], row["kind"], row["file"]))
    count = sum(len(v) for v in stages.values()) + len(client_rows)
    return {"lead_stages": list(LEAD_STAGES), "client_stages": list(CLIENT_STAGES),
            "stages": [{"stage": s, "leads": stages[s]} for s in LEAD_STAGES], "clients": client_rows,
            "overdue": overdue, "stage_note": STAGE_NOTE, "count": count,
            "problems": reader.problems, "truncated": reader.truncated}


def _item(when: date | None, kind: str, what: str, rel: str, today: date, *, done: bool = False,
          rule: Any = None) -> dict[str, Any] | None:
    if when is None:
        return None
    return {"date": when.isoformat(), "kind": kind, "what": what[:300], "file": rel,
            "rule": short(rule, 80), "done": done, "overdue": (not done) and when < today}


def calendar_items(reader: Reader, today: date) -> list[dict[str, Any]]:
    items: list[dict[str, Any] | None] = []
    rel = "Company/tax-calendar.json"
    tax = reader.record(rel)
    for row in reader.rows(tax, "deadlines", rel) if tax else []:
        done = str(row.get("status") or "").strip().lower() in DONE_WORDS
        label = " ".join(x for x in (short(row.get("country"), 8), short(row.get("form"), 40)) if x)
        what = (label + ": " if label else "") + (short(row.get("what"), 160) or "tax date")
        if short(row.get("period"), 40):
            what += " (" + short(row.get("period"), 40) + ")"
        due, pay = day(row.get("due_date")), day(row.get("payment_due"))
        items.append(_item(due, "tax", what, rel, today, done=done, rule=row.get("library_entry")))
        if pay and pay != due:
            items.append(_item(pay, "tax", "Payment: " + what, rel, today, done=done, rule=row.get("library_entry")))
    rel = "Company/compliance-calendar.json"
    compliance = reader.record(rel)
    for row in reader.rows(compliance, "deadlines", rel) if compliance else []:
        done = str(row.get("status") or "").strip().lower() in DONE_WORDS
        what = short(row.get("item"), 160) or "deadline"
        if short(row.get("authority_or_vendor"), 80):
            what += " (" + short(row.get("authority_or_vendor"), 80) + ")"
        items.append(_item(day(row.get("due_date")), "deadline", what, rel, today, done=done))
    for rel, record in leads(reader):
        name = short(record.get("lead"), 60) or rel.rsplit("/", 1)[1][:-5]
        for task in _tasks(record):
            items.append(_item(task["due"], "follow-up", (task["task"] or "task") + " (" + name + ")", rel, today,
                               done=task["done"]))
        items.append(_item(day(record.get("delete_after")), "deletion", "Delete the lead record " + name, rel, today))
    for client in clients(reader):
        slug = client["slug"]
        for rel, project, data in client["projects"]:
            closed = data.get("status") not in PROJECT_OPEN
            items.append(_item(day(data.get("target_date")), "deadline",
                               "Project target date: " + (short(data.get("title"), 120) or project) + " (" + slug + ")",
                               rel, today, done=closed))
        register_rel, invoices = client["invoices"]
        for invoice in invoices:
            if invoice.get("status") in OPEN_INVOICE:
                items.append(_item(day(invoice.get("due_date")), "follow-up",
                                   "Payment due: invoice " + (short(str(invoice.get("number")), 40) or "?") + " (" + slug + ")",
                                   register_rel, today))
        rel, retention = client["retention"]
        for row in reader.rows(retention, "rows", rel) if retention else []:
            if row.get("status") not in (None, "keep"):
                continue
            items.append(_item(day(row.get("keep_until")), "deletion",
                               "Delete " + (short(row.get("document_type"), 80) or "documents") + " of " + slug,
                               rel, today, rule=row.get("rule_id")))
    found = [item for item in items if item is not None]
    found.sort(key=lambda row: (row["date"], KINDS.index(row["kind"]), row["what"]))
    return found


def calendar_view(reader: Reader, today: date, days: int = 90) -> dict[str, Any]:
    items = calendar_items(reader, today)
    end = today + timedelta(days=days)
    shown = [i for i in items if (i["overdue"]) or (today.isoformat() <= i["date"] <= end.isoformat() and not i["done"])]
    later = sum(1 for i in items if i["date"] > end.isoformat() and not i["done"])
    counts = {kind: sum(1 for i in shown if i["kind"] == kind) for kind in KINDS}
    return {"days": days, "until": end.isoformat(), "items": shown, "later": later, "kinds": list(KINDS),
            "counts": counts, "overdue": sum(1 for i in shown if i["overdue"]),
            "problems": reader.problems, "truncated": reader.truncated}
