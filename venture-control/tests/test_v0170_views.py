"""Venture 0.17.0: the four views (PLAN 13.6, decided by Luis on 2026-11-08).

A pipeline board, an approvals inbox, a calendar and a library viewer. They read the person's Business folder (the
work folder of the Venture chat folder) through six owner-only routes under /api/apps/venture-control/views and keep
no copy of business data. The only writes are the person's own marks (approvals.json beside a draft) and one line
in the client's sent log. There is no send, mail or scraping endpoint. The web switch keeps its three roles.
These pins were written from the plan before the first run of the suite.

Venture 0.18.0 (2026-11-08): the newest release test pins the version and the counts
(test_v0180_tags.py).
"""

import asyncio
import hashlib
import importlib
import importlib.util
import json
import re
import shutil
import sys
import types
from datetime import date
from pathlib import Path

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

ROOT = Path(__file__).resolve().parents[1]


def load_views(name="venture_views_v0170"):
    """The views package under a name of its own, so no other package called views can stand in for it."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, ROOT / "views" / "__init__.py",
                                                      submodule_search_locations=[str(ROOT / "views")])
        package = importlib.util.module_from_spec(spec)
        sys.modules[name] = package
        spec.loader.exec_module(package)
    return importlib.import_module(name + ".routes"), importlib.import_module(name + ".business")


R, B = load_views()

VERSION = "0.17.0"
COUNTS = {"agents": 23, "skills": 30, "sops": 34}
APP = "venture-control"
VIEWS_API = "/api/apps/venture-control/views"
ROUTES = [("GET", "/views/pipeline"), ("GET", "/views/calendar"), ("GET", "/views/library"),
          ("GET", "/views/approvals"), ("GET", "/views/approvals/draft"), ("POST", "/views/approvals/mark")]
TODAY = date(2026, 11, 8)
DRAFT = "Clients/zeta/03-communication/2026-11-08_status_v1.md"
WEB_ROLES = {"research-opportunity-lead", "ux-researcher", "lead-researcher"}
TABS = ("Pipeline", "Approvals", "Calendar", "Library")


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def flat(s):
    return " ".join(s.split())


def manifest():
    return read("app.json")


def specs():
    return {read(rel)["name"]: read(rel) for rel in manifest()["agents"]}


def front(rel):
    return text(rel).split("---\n", 2)[1]


def run(coro):
    return asyncio.run(coro)


def write(root, rel, data):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8", newline="")


def business(tmp_path):
    """A small Business folder: one lead, one client with a project, an invoice and a draft, two calendars, a
    library entry and its watch list."""
    root = tmp_path / "Business"
    probe = tmp_path
    while probe.parent != probe:
        if (probe / ".git").exists():
            pytest.skip("the test folder sits inside a code repository, where the views refuse to read")
        probe = probe.parent
    write(root, "Pipeline/leads/acme-bakery.json", {
        "lead": "acme-bakery", "business_name": "Acme Bakery", "country": "DE", "stage": "contacted",
        "tasks": [{"task": "follow up", "due": "2026-11-01", "done": None}, {"task": "call", "due": "2026-11-20", "done": None}],
        "last_contact": "2026-10-30", "delete_after": "2027-04-30"})
    write(root, "Pipeline/leads/broken.json", "{not json")
    write(root, "Clients/zeta/client.json", {"client": "zeta", "legal_name": "Zeta GmbH", "country": "DE", "status": "active"})
    write(root, "Clients/zeta/04-projects/shop/project.json", {"project": "shop", "title": "Shop", "status": "active",
                                                              "target_date": "2026-11-05"})
    write(root, "Clients/zeta/05-finance/invoice-register.json",
          {"invoices": [{"number": "2026-001", "status": "sent", "due_date": "2026-11-02"}]})
    write(root, DRAFT, "Draft. Not sent.\n\n# Weekly status\n\nDone: the shop pages.\n")
    write(root, "Clients/zeta/04-projects/shop/swe/notes.md", "Draft. Not sent.\nAn engineering file, never an inbox item.\n")
    write(root, "Growth/post.md", "Not a draft: no first line.\n")
    write(root, "Company/tax-calendar.json", {"deadlines": [
        {"country": "DE", "form": "ESt", "what": "income tax prepayment", "due_date": "2026-12-10"},
        {"country": "DE", "form": "UStVA", "what": "VAT pre-return", "due_date": "2027-01-10"}]})
    write(root, "Library/DE/de-x.yaml", 'id: de-x\ncountry: DE\ntopic: x\nrule: "r"\nofficial:\n  - "https://example.org/a"\n'
                                       'checked: 2026-10-01\nnext_check: 2026-11-01\nstatus: in-force\n')
    write(root, "Library/watch-list.md", "| Item | Entry |\n|---|---|\n| A | `de-x` |\n")
    return root


def tree(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


class State:
    def __init__(self, rows):
        self.rows = rows

    async def read_folders(self, fn):
        return fn(self.rows)


def row(project_dir):
    return {"id": "f1", "name": "Venture", "workspace_key": "venture", "workspace_schema": B.LAYOUT_SCHEMA,
            "project_dir": str(project_dir)}


def stub(monkeypatch, name, **attrs):
    module = types.ModuleType(name)
    module.__dict__.update(attrs)
    monkeypatch.setitem(sys.modules, name, module)
    return module


@pytest.fixture
def server(monkeypatch):
    for name in ("kiro_crew", "kiro_crew.apps", "kiro_crew.dashboard", "kiro_crew.dashboard.handlers"):
        stub(monkeypatch, name, __path__=[])
    flags = {"enabled": True, "origin": True, "operations": []}
    stub(monkeypatch, "kiro_crew.apps.manager", is_app_enabled=lambda _name: flags["enabled"])
    stub(monkeypatch, "kiro_crew.apps.route_registry", AppRoute=lambda *x: x)
    stub(monkeypatch, "kiro_crew.dashboard.origin",
         check_origin=lambda request, require=False, fallback_header=None: flags["origin"])

    async def require_owner(request, operation):
        flags["operations"].append(operation)
        return None if request.get("user") == "test-owner" else web.json_response({"error": "owner"}, status=403)

    stub(monkeypatch, "kiro_crew.dashboard.handlers._shared", require_owner_dashboard_request=require_owner)
    monkeypatch.setattr(R, "_today", lambda: TODAY)

    @web.middleware
    async def claims(request, handler):
        kind = request.headers.get("X-Test-Caller", "owner")
        if kind != "anonymous":
            request["user"] = "someone-else" if kind == "other-user" else "test-owner"
        if kind == "app":
            request["app"] = APP
        if kind == "internal":
            request["internal_auth"] = True
        return await handler(request)

    def app(rows):
        result = web.Application(middlewares=[claims])
        result["state"] = State(rows)
        for method, path, handler in R.register_routes():
            result.router.add_route(method, path, handler)
        return result

    async def call(rows, *requests):
        out = []
        async with TestClient(TestServer(app(rows))) as client:
            for method, path, kwargs in requests:
                response = await client.request(method, path, **kwargs)
                body = await response.text()
                out.append((response.status, response.headers.get("Cache-Control"), body))
        return out

    return types.SimpleNamespace(call=lambda rows, *requests: run(call(rows, *requests)), flags=flags)


def get(path, **kwargs):
    return ("GET", path, kwargs)


def post(body, **kwargs):
    return ("POST", "/views/approvals/mark", {"json": body, **kwargs})


# -- version and counts ----------------------------------------------------------------


def test_changelog_keeps_the_0170_entry():
    assert VERSION in re.findall(r"^## (\S+)", text("CHANGELOG.md"), re.M)


def test_counts_are_unchanged():
    m = manifest()
    assert {k: len(m[k]) for k in COUNTS} == COUNTS
    head = flat(text("README.md").split("## Agents", 1)[0])
    assert "ships 23 agents" in head and "30 skills" in head and "and 34 SOP documents" in head
    row = [l for l in (ROOT.parent / "README.md").read_text(encoding="utf-8").splitlines()
           if l.startswith("| [venture-control](venture-control/README.md)")]
    # The version in this row is the newest release test's pin (test_v0180_tags.py).
    assert len(row) == 1 and "23 agents" in row[0] and "30 skills, 34 SOPs" in row[0]


# -- manifest, hook and routes ---------------------------------------------------------


def test_manifest_adds_only_the_views_namespace():
    p = manifest()["permissions"]
    assert VIEWS_API in p["api"] and len(p["api"]) == len(set(p["api"])) == 9
    assert [a for a in p["api"] if "/views" in a] == [VIEWS_API]
    assert all(p[k] is False for k in ("spawn", "cron", "storage")) and p["network"] is True
    assert p["mcpTools"] == ["chat_tag_assign", "chat_tag_create", "session_create", "session_send"] and p["events"] == []  # Venture 0.18.2
    assert manifest()["backend"]["hooks"] == {"routes": "suite_routes:register_routes", "on_startup": "suite_routes:on_startup"}


def test_the_route_hook_adds_the_views():
    source = text("suite_routes.py")
    assert "from .views.routes import register_routes as view_routes" in source
    assert "+ view_routes(ctx)" in source


def test_six_routes_five_reads_and_one_mark(monkeypatch):
    stub(monkeypatch, "kiro_crew", __path__=[])
    stub(monkeypatch, "kiro_crew.apps", __path__=[])
    stub(monkeypatch, "kiro_crew.apps.route_registry", AppRoute=lambda *x: x)
    assert [r[:2] for r in R.register_routes()] == ROUTES
    for method, path in ROUTES:
        assert re.search(r"send|mail|scrape|fetch|post", path.replace("/views/", "/")) is None, path


def test_the_views_open_no_connection_and_start_nothing():
    banned = ("smtplib", "imaplib", "urllib", "http.client", "requests", "ClientSession", "socket", "subprocess",
              "webbrowser", "os.system", "Popen", "asyncio.create_subprocess", "web-switch", "web_switch",
              "refresh_app_agents", "agent_mcp_policy", "session_create", "session_send")
    for path in sorted((ROOT / "views").glob("*.py")):
        body = path.read_text(encoding="utf-8")
        for word in banned:
            assert word not in body, f"{path.name}: {word}"
        assert "\r" not in body and "\u2014" not in body and "\u2013" not in body, path.name
    ui = text("ui/src/business-views.mjs") + text("ui/src/BusinessViews.tsx")
    assert "fetch(" not in ui and "XMLHttpRequest" not in ui and "mailto:" not in ui
    assert text("ui/src/business-views.mjs").isascii()


def test_owner_reads_every_view_without_cache(server, tmp_path):
    root = business(tmp_path)
    before = tree(root)
    got = server.call([row(root)], get("/views/pipeline"), get("/views/calendar?days=90"), get("/views/library"),
                      get("/views/approvals"), get("/views/approvals/draft?file=" + DRAFT))
    assert [(status, cache) for status, cache, _ in got] == [(200, "no-store")] * 5
    bodies = [json.loads(b) for _, _, b in got]
    assert {b["schema"] for b in bodies} == {"venture.views.v1"} and all(b["sends"] is False for b in bodies)
    assert set(server.flags["operations"]) == {"venture_views"}
    pipeline, calendar, library, approvals, draft = bodies
    assert {s["stage"]: len(s["leads"]) for s in pipeline["stages"]}["contacted"] == 1
    assert [c["stage"] for c in pipeline["clients"]] == ["invoiced"]
    assert sorted(o["kind"] for o in pipeline["overdue"]) == ["invoice", "lead-task", "project"]
    assert pipeline["problems"] == [{"file": "Pipeline/leads/broken.json", "problem": "not valid JSON"}]
    kinds = {(i["date"], i["kind"]) for i in calendar["items"]}
    assert ("2026-12-10", "tax") in kinds and ("2026-11-20", "follow-up") in kinds and ("2026-11-05", "deadline") in kinds
    assert library["source"] == "business" and [(e["id"], e["health"]) for e in library["entries"]] == [("de-x", "check-due")]
    assert [(d["file"], d["state"]) for d in approvals["drafts"]] == [(DRAFT, "waiting")]
    assert draft["file"] == DRAFT and draft["text"].startswith("Draft. Not sent.")
    assert tree(root) == before
    for body in got:
        assert str(tmp_path) not in body[2] and "\\\\" not in body[2]


def test_the_shipped_library_shows_every_entry_before_the_business_one_exists(server, tmp_path):
    root = business(tmp_path)
    shutil.rmtree(root / "Library")
    status, _, body = server.call([row(root)], get("/views/library"))[0]
    body = json.loads(body)
    shipped = ROOT / "skills/country-rules/library"
    files = [p for layer in ("DE", "ES", "EU") for p in (shipped / layer).glob("*.yaml")]
    assert status == 200 and body["source"] == "shipped" and body["source_note"]
    assert len(body["entries"]) == len(files) and body["problems"] == []
    assert all(e["health"] in {"link-broken", "changed", "never-checked", "check-due", "pending", "no-official",
                               "announced", "ok"} for e in body["entries"])


def test_mark_flow_approved_then_sent_writes_the_mark_and_one_sent_log_line(server, tmp_path):
    root = business(tmp_path)
    digest = hashlib.sha256((root / DRAFT).read_bytes()).hexdigest()
    sent = {"file": DRAFT, "sha256": digest, "mark": "sent", "channel": "email"}
    got = server.call([row(root)], post(sent), post({"file": DRAFT, "sha256": digest, "mark": "approved"}), post(sent),
                      post(sent))
    assert [status for status, _, _ in got] == [409, 200, 200, 409]
    assert "approved first" in json.loads(got[0][2])["reason"]
    assert json.loads(got[2][2])["sent_by_venture"] is False and json.loads(got[2][2])["sent_log_line"] is True
    marks = json.loads((root / "Clients/zeta/03-communication/approvals.json").read_text(encoding="utf-8"))
    assert marks["schema"] == "venture.approvals.v1" and len(marks["marks"]) == 1
    entry = marks["marks"][0]
    assert entry["sha256"] == digest and entry["channel"] == "email" and entry["approved_on"] and entry["sent_on"]
    log = (root / "Clients/zeta/03-communication/sent-log.md").read_text(encoding="utf-8").splitlines()
    lines = [l for l in log if l.startswith("- ")]
    assert len(lines) == 1 and lines[0].endswith("| email | Weekly status | 03-communication/2026-11-08_status_v1.md | "
                                                  + digest[:12])
    status, _, body = server.call([row(root)], get("/views/approvals?sent=yes"))[0]
    assert status == 200 and json.loads(body)["counts"]["sent"] == 1


def test_a_draft_changed_after_approval_must_be_approved_again(server, tmp_path):
    root = business(tmp_path)
    digest = hashlib.sha256((root / DRAFT).read_bytes()).hexdigest()
    assert server.call([row(root)], post({"file": DRAFT, "sha256": digest, "mark": "approved"}))[0][0] == 200
    write(root, DRAFT, "Draft. Not sent.\n\n# Weekly status\n\nDone: the shop pages and the cart.\n")
    status, _, body = server.call([row(root)], get("/views/approvals"))[0]
    assert status == 200 and [d["state"] for d in json.loads(body)["drafts"]] == ["changed"]
    got = server.call([row(root)], post({"file": DRAFT, "sha256": digest, "mark": "sent", "channel": "email"}))
    assert got[0][0] == 409 and not (root / "Clients/zeta/03-communication/sent-log.md").exists()


def test_a_sent_log_too_large_to_add_to_leaves_the_draft_approved(server, tmp_path):
    # Venture 0.18.0 chain review: the sent-log checks run before approvals.json is written, so a refused line
    # writes nothing and the person can retry once the log is archived.
    root = business(tmp_path)
    digest = hashlib.sha256((root / DRAFT).read_bytes()).hexdigest()
    assert server.call([row(root)], post({"file": DRAFT, "sha256": digest, "mark": "approved"}))[0][0] == 200
    log = "Clients/zeta/03-communication/sent-log.md"
    write(root, log, "# Sent log\n\n" + "- x\n" * B.MAX_TEXT)
    before = tree(root)
    sent = {"file": DRAFT, "sha256": digest, "mark": "sent", "channel": "email"}
    status, _, body = server.call([row(root)], post(sent))[0]
    assert status == 409 and "too large" in json.loads(body)["reason"]
    assert tree(root) == before
    write(root, log, "# Sent log\n\n")
    status, _, body = server.call([row(root)], post(sent))[0]
    assert status == 200 and json.loads(body)["sent_log_line"] is True


@pytest.mark.parametrize("body", [
    {"file": "../outside.md", "sha256": "0" * 64, "mark": "approved"},
    {"file": "Clients/zeta/04-projects/shop/swe/notes.md", "sha256": "0" * 64, "mark": "approved"},
    {"file": "C:/outside.md", "sha256": "0" * 64, "mark": "approved"},
    {"file": "Clients\\zeta\\x.md", "sha256": "0" * 64, "mark": "approved"},
    {"file": DRAFT, "sha256": "0" * 64, "mark": "sent"},
    {"file": DRAFT, "sha256": "0" * 64, "mark": "sent", "channel": "fax"},
    {"file": DRAFT, "sha256": "0" * 64, "mark": "deleted"},
    {"file": DRAFT, "sha256": "0" * 64, "mark": "approved", "send": True},
])
def test_bad_marks_are_refused_and_nothing_is_written(server, tmp_path, body):
    root = business(tmp_path)
    before = tree(root)
    status, _, text_ = server.call([row(root)], post(body))[0]
    assert status == 400 and json.loads(text_)["status"] == "rejected"
    assert tree(root) == before


@pytest.mark.parametrize("kind,status", [("anonymous", 401), ("app", 403), ("internal", 403), ("other-user", 403)])
def test_non_owners_are_refused(server, tmp_path, kind, status):
    root = business(tmp_path)
    before = tree(root)
    digest = hashlib.sha256((root / DRAFT).read_bytes()).hexdigest()
    got = server.call([row(root)], get("/views/pipeline", headers={"X-Test-Caller": kind}),
                      post({"file": DRAFT, "sha256": digest, "mark": "approved"}, headers={"X-Test-Caller": kind}))
    assert [g[0] for g in got] == [status, status] and tree(root) == before


@pytest.mark.parametrize("header,value", [("X-Session-Key", "chat-1"), ("X-Internal-Secret", "x")])
def test_agent_sessions_and_internal_callers_are_refused(server, tmp_path, header, value):
    root = business(tmp_path)
    assert server.call([row(root)], get("/views/approvals", headers={header: value}))[0][0] == 403


def test_a_mark_needs_the_native_origin_and_an_enabled_app(server, tmp_path):
    root = business(tmp_path)
    before = tree(root)
    digest = hashlib.sha256((root / DRAFT).read_bytes()).hexdigest()
    server.flags["origin"] = False
    assert server.call([row(root)], post({"file": DRAFT, "sha256": digest, "mark": "approved"}))[0][0] == 403
    assert server.call([row(root)], get("/views/pipeline"))[0][0] == 200
    server.flags["origin"], server.flags["enabled"] = True, False
    assert server.call([row(root)], get("/views/pipeline"))[0][0] == 403
    assert tree(root) == before


def test_a_mark_body_is_json_and_small(server, tmp_path):
    root = business(tmp_path)
    got = server.call([row(root)],
                      ("POST", "/views/approvals/mark", {"data": "mark=approved", "headers": {"Content-Type": "text/plain"}}),
                      ("POST", "/views/approvals/mark", {"data": "x" * 5000, "headers": {"Content-Type": "application/json"}}))
    assert [g[0] for g in got] == [415, 413]


def test_queries_are_bounded(server, tmp_path):
    root = business(tmp_path)
    got = server.call([row(root)], get("/views/calendar?days=3"), get("/views/calendar?days=400"),
                      get("/views/pipeline?x=1"), get("/views/approvals?sent=maybe"))
    assert [g[0] for g in got] == [400, 400, 400, 400]


def test_unset_and_unsafe_business_folders(server, tmp_path):
    root = business(tmp_path)
    unset = server.call([], get("/views/pipeline"))[0]
    assert unset[0] == 200 and json.loads(unset[2])["status"] == "unconfigured"
    blank = server.call([{**row(root), "project_dir": ""}], get("/views/approvals"))[0]
    assert blank[0] == 200 and json.loads(blank[2])["status"] == "unconfigured"
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    (repo / "Business").mkdir()
    blocked = server.call([row(repo / "Business")], get("/views/pipeline"))[0]
    assert blocked[0] == 409 and "code repository" in json.loads(blocked[2])["reason"]
    app_folder = server.call([row(ROOT)], get("/views/pipeline"))[0]
    assert app_folder[0] == 409
    twice = server.call([row(root), {**row(root), "id": "f2"}], get("/views/pipeline"))[0]
    assert twice[0] == 409
    library = server.call([], get("/views/library"))[0]
    assert library[0] == 200 and json.loads(library[2])["source"] == "shipped"


# -- page, docs and prompts ------------------------------------------------------------


def test_the_page_has_the_four_tabs_and_keeps_the_old_ones():
    app = text("ui/src/App.tsx")
    assert "from './BusinessViews'" in app
    for label in TABS + ("Overview & agents", "Research", "Finance", "Tasks & Artifacts", "Workspace setup"):
        assert f"label: '{label}'" in app, label
    views = text("ui/src/business-views.mjs")
    assert "export const VIEWS_BASE = '/api/apps/venture-control/views'" in views
    assert "Venture sends nothing." in views


def test_docs_name_the_views():
    change = flat(text("CHANGELOG.md").split("\n## 0.16.0", 1)[0])
    for needle in ("Source only", "Pipeline:", "Approvals:", "Calendar:", "Library:", "no send, mail or scraping endpoint",
                   "Counts unchanged: 23 agents, 30 skills, 34 SOPs."):
        assert needle in change, needle
    readme = flat(text("README.md"))
    assert "The browser calls eight surfaces." in readme and "`/api/apps/venture-control/views/*`" in readme
    assert "the Pipeline, Approvals, Calendar and Library tabs read your Business folder" in readme
    assert "Venture 0.17.0 adds one more of its own" in (ROOT.parent / "README.md").read_text(encoding="utf-8")


def test_client_communication_names_the_inbox_line():
    assert re.search(r"^version: 1\.1\.0$", front("skills/client-communication/SKILL.md"), re.M)
    body = flat(text("skills/client-communication/SKILL.md"))
    assert "the app adds that line itself" in body and "no agent writes, edits or deletes it" in body
    setup = flat(text("skills/venture-workspace/SKILL.md"))
    assert "set it as the work folder of the `Venture` chat folder" in setup
    assert "outside every code repository" in setup


def test_conductor_and_chief_of_staff_know_the_views():
    s = specs()
    conductor = s["venture-control-conductor"]["prompt"]
    assert "with nine tabs." in conductor and "with five tabs." not in conductor
    assert "Pipeline, Approvals, Calendar and Library read the files of the person's Business folder" in conductor
    assert "the app sends nothing" in conductor
    chief = s["chief-of-staff"]["prompt"]
    lines = [l for l in chief.split("\n") if l.startswith("Approvals:")]
    assert len(lines) == 1 and chief.index(lines[0]) < chief.index("Code of conduct:")
    assert "never write it" in lines[0]


def test_web_roles_are_unchanged_and_no_writer_gained_a_web_tool():
    for name, spec in specs().items():
        web_tools = {"web_fetch", "web_search"} & set(spec["tools"])
        if name in WEB_ROLES:
            assert web_tools and not {"fs_write", "execute_bash", "code"} & set(spec["tools"]), name
        else:
            assert not web_tools, name
