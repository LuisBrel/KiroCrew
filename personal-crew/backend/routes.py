"""KiroCrew route hook: ``backend.hooks.routes = "backend.routes:register_routes"``.

Routes are served by the gateway's in-process RouteRegistry at
``/api/apps/personal-crew/<path>`` (kiro_crew.apps.route_registry, catch-all
``/api/apps/{app_name}/{path:.*}``). That path is behind the dashboard's token
middleware (it is not in its bypass list), and every handler here additionally
calls ``require_dashboard_user``: the middleware sets ``request["app"] = ""``
only for a positively identified dashboard user, a non-empty value for an app
token, and leaves it absent for internal (agent/loopback) callers. Only the
first is accepted, so agents and other apps cannot drive this page's writes.
"""
from __future__ import annotations

import asyncio
import json
import logging

from .core import MAX_BODY, PanelError
from .panel import Panel

log = logging.getLogger("personal-crew.panel")
NO_STORE = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}


def require_dashboard_user(request) -> None:
    if request.get("app") != "" or request.get("is_dashboard_user") is False:
        raise PanelError("human_required", "Only the signed-in dashboard user can use this page.", 403)


async def read_json(request, allowed: set[str], required: set[str] = frozenset()) -> dict:
    ctype = (request.headers.get("Content-Type") or "").split(";")[0].strip().lower()
    if ctype != "application/json":
        raise PanelError("bad_type", "Send JSON (Content-Type: application/json).", 415)
    if request.content_length is not None and request.content_length > MAX_BODY:
        raise PanelError("too_large", "The request is too large.", 413)
    raw = b""
    while len(raw) <= MAX_BODY:  # read(n) returns as soon as ANY bytes are buffered
        chunk = await request.content.read(MAX_BODY + 1 - len(raw))
        if not chunk:
            break
        raw += chunk
    if len(raw) > MAX_BODY:
        raise PanelError("too_large", "The request is too large.", 413)
    try:
        body = json.loads(raw.decode("utf-8"), parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
    except (UnicodeDecodeError, ValueError):
        raise PanelError("bad_json", "The request is not valid JSON.") from None
    if not isinstance(body, dict):
        raise PanelError("bad_json", "Expected a JSON object.")
    extra = set(body) - allowed
    if extra:
        raise PanelError("bad_field", "Unknown fields: " + ", ".join(sorted(extra)))
    missing = required - set(body)
    if missing:
        raise PanelError("bad_field", "Missing fields: " + ", ".join(sorted(missing)))
    return body


def _ops(panel: Panel):
    """(method, path, async fn(request) -> result)."""
    t = asyncio.to_thread

    async def file_get(r):
        return await t(panel.skills.read, r.query.get("path", ""))

    async def brief_get(r):
        return await t(panel.brief, r.query.get("file") or None)

    async def article_get(r):
        rel = r.query.get("file")
        story_id = r.query.get("story")
        if not rel or not story_id:
            raise PanelError("bad_field", "Choose a stored brief and one of its stories.", 400)
        return await t(panel.read_article, rel, story_id)

    async def brief_run(r):
        b = await read_json(r, {"slot"}, {"slot"})
        return await t(panel.run_brief, b["slot"])

    async def ch_add(r):
        b = await read_json(r, {"input", "name"}, {"input"})
        return await t(panel.channels.add, b["input"], b.get("name"))

    async def ch_remove(r):
        b = await read_json(r, {"key"}, {"key"})
        return await t(panel.channels.remove, b["key"])

    async def ch_enabled(r):
        b = await read_json(r, {"key", "enabled"}, {"key", "enabled"})
        return await t(panel.channels.set_enabled, b["key"], b["enabled"])

    async def src_toggle(r):
        b = await read_json(r, {"id", "on"}, {"id", "on"})
        return await t(panel.sources.set_toggle, b["id"], b["on"])

    async def src_add(r):
        b = await read_json(r, {"name", "url", "category", "kind"}, {"url", "category"})
        return await t(panel.sources.add, b.get("name"), b["url"], b["category"], b.get("kind"))

    async def src_remove(r):
        b = await read_json(r, {"id"}, {"id"})
        return await t(panel.sources.remove, b["id"])

    async def src_added_on(r):
        b = await read_json(r, {"id", "on"}, {"id", "on"})
        return await t(panel.sources.set_added_enabled, b["id"], b["on"])

    async def disc_accept(r):
        b = await read_json(r, {"file", "url", "category", "name"}, {"file", "url"})
        return await t(panel.accept, b["file"], b["url"], b.get("category"), b.get("name"))

    async def file_preview(r):
        b = await read_json(r, {"path", "content", "base_sha"}, {"path", "content", "base_sha"})
        return await t(panel.skills.preview, b["path"], b["content"], b["base_sha"])

    async def file_save(r):
        b = await read_json(r, {"path", "content", "base_sha"}, {"path", "content", "base_sha"})
        return await t(panel.skills.save, b["path"], b["content"], b["base_sha"])

    async def p_preview(r):
        b = await read_json(r, {"id", "value", "base_sha"}, {"id", "value"})
        return await t(panel.params.preview, b["id"], b["value"], b.get("base_sha"))

    async def p_save(r):
        b = await read_json(r, {"id", "value", "base_sha"}, {"id", "value"})
        return await t(panel.params.save, b["id"], b["value"], b.get("base_sha"))

    async def pf_proj_add(r):
        b = await read_json(r, {"name", "category", "status", "priority", "weekly_budget_min", "budget_eur",
                                "repo_path", "external_ref", "notes", "project_id", "linked_goals"}, {"name"})
        return await t(panel.portfolio.add_project, **b)

    async def pf_proj_update(r):
        b = await read_json(r, {"id", "name", "category", "status", "priority", "weekly_budget_min", "budget_eur",
                                "repo_path", "external_ref", "notes"}, {"id"})
        pid = b.pop("id")
        return await t(panel.portfolio.update_project, pid, **b)

    async def pf_proj_swap(r):
        b = await read_json(r, {"activate_id", "pause_id", "pause_to"}, {"activate_id", "pause_id"})
        return await t(panel.portfolio.swap_projects, b["activate_id"], b["pause_id"], b.get("pause_to", "queued"))

    async def pf_step_add(r):
        b = await read_json(r, {"project_id", "title", "step_id", "blocked_by"}, {"project_id", "title"})
        return await t(panel.portfolio.add_step, b["project_id"], b["title"], b.get("step_id"), b.get("blocked_by"))

    async def pf_step_status(r):
        b = await read_json(r, {"project_id", "step_id", "status", "follow_up"}, {"project_id", "step_id", "status"})
        return await t(panel.portfolio.set_step_status, b["project_id"], b["step_id"], b["status"], b.get("follow_up"))

    async def pf_fu_add(r):
        b = await read_json(r, {"project_id", "text"}, {"project_id", "text"})
        return await t(panel.portfolio.add_followup, b["project_id"], b["text"])

    async def pf_fu_toggle(r):
        b = await read_json(r, {"project_id", "followup_id", "done"}, {"project_id", "followup_id", "done"})
        return await t(panel.portfolio.toggle_followup, b["project_id"], b["followup_id"], b["done"])

    async def pf_log_time(r):
        b = await read_json(r, {"id", "minutes", "kind", "step_id", "note"}, {"id", "minutes"})
        return await t(panel.portfolio.log_time, b["id"], b["minutes"], b.get("kind", "project"),
                       b.get("step_id", ""), b.get("note", ""))

    async def pf_log_cost(r):
        b = await read_json(r, {"id", "amount_eur", "kind", "note"}, {"id", "amount_eur"})
        return await t(panel.portfolio.log_cost, b["id"], b["amount_eur"], b.get("kind", "project"), b.get("note", ""))

    async def pf_goal_add(r):
        b = await read_json(r, {"name", "category", "priority", "weekly_budget_min", "budget_eur",
                                "target_date", "next_action", "notes", "goal_id"}, {"name"})
        return await t(panel.portfolio.add_goal, **b)

    async def pf_goal_update(r):
        b = await read_json(r, {"id", "name", "status", "priority", "progress_pct",
                                "weekly_budget_min", "budget_eur", "target_date", "next_action", "notes"}, {"id"})
        gid = b.pop("id")
        return await t(panel.portfolio.update_goal, gid, **b)

    async def pf_learn(r):
        b = await read_json(r, {"note", "section"}, {"note"})
        return await t(panel.portfolio.learn, b["note"], b.get("section", "Decisions"))

    async def fin_artifact_get(r):
        return await t(panel.finance.read_artifact, r.query.get("id") or None)

    async def radar_report(r):
        return await t(panel.radar_report, r.query.get("file", ""))

    async def radar_tracking(r):
        b = await read_json(r, {"key", "tracked", "name"}, {"key", "tracked"})
        return await t(panel.radar.tracking, b["key"], b["tracked"], b.get("name", ""))

    async def radar_group(r):
        b = await read_json(r, {"key", "group"}, {"key", "group"})
        return await t(panel.radar.group, b["key"], b["group"])

    async def radar_mute(r):
        b = await read_json(r, {"kind", "target", "title", "reason"}, {"kind", "target"})
        return await t(panel.radar.mute, b["kind"], b["target"], b.get("title", ""), b.get("reason", ""))

    async def radar_unmute(r):
        b = await read_json(r, {"kind", "target"}, {"kind", "target"})
        return await t(panel.radar.unmute, b["kind"], b["target"])

    async def radar_filter(r):
        b = await read_json(r, {"name", "filters"}, {"name", "filters"})
        return await t(panel.radar.save_filter, b["name"], b["filters"])

    async def radar_filter_delete(r):
        b = await read_json(r, {"id"}, {"id"})
        return await t(panel.radar.delete_filter, b["id"])

    async def radar_discovery_dismiss(r):
        b = await read_json(r, {"key"}, {"key"})
        return await t(panel.radar.dismiss_discovery, b["key"])

    async def radar_upload_review(r):
        b = await read_json(r, {"video_id", "status"}, {"video_id", "status"})
        return await t(panel.radar.review_upload_alert, b["video_id"], b["status"])

    async def radar_feedback(r):
        b = await read_json(r, {"kind", "target", "action", "proposed"}, {"kind", "target", "action"})
        return await t(panel.radar.review_feedback, b["kind"], b["target"], b["action"], b.get("proposed", True))

    async def radar_person_decision(r):
        b = await read_json(r, {"id", "decision"}, {"id", "decision"})
        return await t(panel.radar.person_decision, b["id"], b["decision"])

    async def radar_people_archive(r):
        b = await read_json(r, {"ids"}, {"ids"})
        return await t(panel.radar.archive_people, b["ids"])

    async def radar_job_artifact(r):
        return await t(panel.radar.job_artifact, r.query.get("lane", ""), r.query.get("run_id", ""))

    async def radar_job_approve(r):
        b = await read_json(r, {"lane", "run_id", "note"}, {"lane", "run_id"})
        return await t(panel.radar.approve_lane, b["lane"], b["run_id"], b.get("note", ""))

    async def radar_transcript_import(r):
        b = await read_json(r, {"video_id", "title", "language", "provenance", "source_coverage", "segments", "summary", "replace"},
                            {"video_id", "language", "provenance", "segments"})
        return await t(panel.radar_transcript_import, b)

    async def radar_transcript_summarize(r):
        b = await read_json(r, {"video_id", "language"}, {"video_id", "language"})
        return await t(panel.radar_transcript_summarize, b["video_id"], b["language"])

    async def radar_transcript_delete(r):
        b = await read_json(r, {"id"}, {"id"})
        return await t(panel.radar.delete_transcript, b["id"])

    async def radar_transcript_search(r):
        return await t(panel.radar.transcript_search, r.query.get("video_id", ""), r.query.get("q", ""), r.query.get("language"))

    async def radar_transcript_get(r):
        return await t(panel.radar.transcript, r.query.get("video_id", ""), r.query.get("language"))

    async def radar_youtube_ego(r):
        b = await read_json(r, {"action", "args", "apply"}, {"action"})
        if not isinstance(b["action"], str):
            raise PanelError("bad_input", "action must be text.")
        if "apply" in b and not isinstance(b["apply"], bool):
            raise PanelError("bad_input", "apply must be true or false.")
        if "args" in b and not isinstance(b["args"], dict):
            raise PanelError("bad_input", "args must be an object.")
        return await t(panel.radar_youtube_ego, b["action"], b.get("args", {}), b.get("apply", False))

    async def radar_youtube_action_review(r):
        b = await read_json(r, {"id", "status"}, {"id", "status"})
        if not isinstance(b["id"], str) or not isinstance(b["status"], str):
            raise PanelError("bad_input", "id and status must be text.")
        return await t(panel.radar_youtube_action_review, b["id"], b["status"])

    async def radar_youtube_native_preview(r):
        b = await read_json(r, {"action", "args"}, {"action", "args"})
        if not isinstance(b["action"], str) or not isinstance(b["args"], dict):
            raise PanelError("bad_input", "Provide an action and its exact arguments.")
        return await t(panel.radar_youtube_native_preview, b["action"], b["args"])

    async def radar_youtube_native_apply(r):
        b = await read_json(r, {"id", "digest"}, {"id", "digest"})
        if not isinstance(b["id"], str) or not isinstance(b["digest"], str):
            raise PanelError("bad_input", "Provide the reviewed action identifier and digest.")
        return await t(panel.radar_youtube_native_apply, b["id"], b["digest"])

    async def radar_youtube_native_reconcile(r):
        b = await read_json(r, {"id"}, {"id"})
        if not isinstance(b["id"], str):
            raise PanelError("bad_input", "Provide the uncertain action identifier.")
        return await t(panel.radar_youtube_native_reconcile, b["id"])

    async def radar_youtube_native_continue(r):
        b = await read_json(r, {"id", "digest"}, {"id", "digest"})
        if not isinstance(b["id"], str) or not isinstance(b["digest"], str):
            raise PanelError("bad_input", "Provide the reviewed move identifier and digest.")
        return await t(panel.radar_youtube_native_continue, b["id"], b["digest"])

    async def radar_youtube_native_keep_copy(r):
        b = await read_json(r, {"id", "digest"}, {"id", "digest"})
        if not isinstance(b["id"], str) or not isinstance(b["digest"], str):
            raise PanelError("bad_input", "Provide the reviewed move identifier and digest.")
        return await t(panel.radar_youtube_native_keep_copy, b["id"], b["digest"])

    def by_id(fn):
        async def go(r):
            b = await read_json(r, {"id"}, {"id"})
            return await t(fn, b["id"])
        return go

    def by_path(fn):
        async def go(r):
            b = await read_json(r, {"path"}, {"path"})
            return await t(fn, b["path"])
        return go

    def plain(fn):
        async def go(_r):
            return await t(fn)
        return go

    from . import status as S
    root = panel.root
    return [
        ("GET", "/overview", plain(panel.overview)),
        ("GET", "/briefing/brief", brief_get),
        ("GET", "/briefing/article", article_get),
        ("GET", "/briefing/run/status", plain(panel.brief_run_status)),
        ("POST", "/briefing/run", brief_run),
        ("GET", "/briefing/channels", plain(panel.channels.view)),
        ("POST", "/briefing/channels", ch_add),
        ("POST", "/briefing/channels/remove", ch_remove),
        ("POST", "/briefing/channels/enabled", ch_enabled),
        ("GET", "/briefing/sources", plain(panel.sources.view)),
        ("POST", "/briefing/sources", src_add),
        ("POST", "/briefing/sources/toggle", src_toggle),
        ("POST", "/briefing/sources/remove", src_remove),
        ("POST", "/briefing/sources/enabled", src_added_on),
        ("GET", "/briefing/discover", plain(panel.discover)),
        ("POST", "/briefing/discover/accept", disc_accept),
        ("GET", "/briefing/health", plain(lambda: S.health(root))),
        ("GET", "/skills", plain(panel.skills.list)),
        ("GET", "/skills/file", file_get),
        ("POST", "/skills/file/preview", file_preview),
        ("POST", "/skills/file/save", file_save),
        ("GET", "/params", plain(panel.params_view)),
        ("POST", "/params/preview", p_preview),
        ("POST", "/params/save", p_save),
        ("GET", "/linkedin", plain(lambda: S.linkedin(root))),
        ("GET", "/status", plain(lambda: S.mail_browser(root))),
        ("GET", "/edits", plain(panel.journal.overview)),
        ("GET", "/edits/summary", plain(lambda: {"pending": panel.journal.pending_count()})),
        ("POST", "/edits/reapply", by_id(panel.reapply)),
        ("POST", "/edits/discard", by_id(panel.discard)),
        ("POST", "/edits/undo", by_path(panel.undo)),
        ("POST", "/edits/revert", by_path(panel.revert)),
        ("GET", "/portfolio", plain(panel.portfolio.view)),
        ("POST", "/portfolio/project/add", pf_proj_add),
        ("POST", "/portfolio/project/update", pf_proj_update),
        ("POST", "/portfolio/project/swap", pf_proj_swap),
        ("POST", "/portfolio/step/add", pf_step_add),
        ("POST", "/portfolio/step/status", pf_step_status),
        ("POST", "/portfolio/followup/add", pf_fu_add),
        ("POST", "/portfolio/followup/toggle", pf_fu_toggle),
        ("POST", "/portfolio/log-time", pf_log_time),
        ("POST", "/portfolio/log-cost", pf_log_cost),
        ("POST", "/portfolio/goal/add", pf_goal_add),
        ("POST", "/portfolio/goal/update", pf_goal_update),
        ("POST", "/portfolio/learn", pf_learn),
        ("GET", "/finance", plain(panel.finance.overview)),
        ("GET", "/finance/artifact", fin_artifact_get),
        ("POST", "/finance/refresh", plain(panel.finance.refresh_artifact)),
        ("GET", "/radar/research", plain(panel.radar_research)),
        ("GET", "/radar/research/report", radar_report),
        ("GET", "/radar/youtube", plain(panel.radar_youtube)),
        ("POST", "/radar/youtube/tracking", radar_tracking),
        ("POST", "/radar/youtube/group", radar_group),
        ("POST", "/radar/youtube/mute", radar_mute),
        ("POST", "/radar/youtube/unmute", radar_unmute),
        ("POST", "/radar/youtube/filter", radar_filter),
        ("POST", "/radar/youtube/filter/delete", radar_filter_delete),
        ("POST", "/radar/youtube/discovery/dismiss", radar_discovery_dismiss),
        ("POST", "/radar/youtube/upload/review", radar_upload_review),
        ("POST", "/radar/youtube/feedback", radar_feedback),
        ("POST", "/radar/youtube/ego", radar_youtube_ego),
        ("POST", "/radar/youtube/native-preview", radar_youtube_native_preview),
        ("POST", "/radar/youtube/native-apply", radar_youtube_native_apply),
        ("POST", "/radar/youtube/native-reconcile", radar_youtube_native_reconcile),
        ("POST", "/radar/youtube/native-continue", radar_youtube_native_continue),
        ("POST", "/radar/youtube/native-keep-copy", radar_youtube_native_keep_copy),
        ("POST", "/radar/youtube/action/review", radar_youtube_action_review),
        ("GET", "/radar/people", plain(panel.radar_people)),
        ("POST", "/radar/people/decision", radar_person_decision),
        ("POST", "/radar/people/archive", radar_people_archive),
        ("GET", "/radar/jobs/artifact", radar_job_artifact),
        ("POST", "/radar/jobs/approve", radar_job_approve),
        ("POST", "/radar/transcripts/import", radar_transcript_import),
        ("POST", "/radar/transcripts/delete", radar_transcript_delete),
        ("POST", "/radar/transcripts/summarize", radar_transcript_summarize),
        ("GET", "/radar/transcripts/search", radar_transcript_search),
        ("GET", "/radar/transcripts/item", radar_transcript_get),
    ]


def wrap(fn):
    from aiohttp import web

    async def handler(request, ctx=None):
        try:
            require_dashboard_user(request)
            result = await fn(request)
            return web.json_response(result, headers=NO_STORE, dumps=lambda o: json.dumps(o, ensure_ascii=False))
        except PanelError as e:
            return web.json_response({"error": e.message, "code": e.code}, status=e.status, headers=NO_STORE)
        except Exception:  # noqa: BLE001 - never leak a traceback to the page
            log.exception("personal-crew panel route failed")
            return web.json_response({"error": "The operation failed; nothing was reported as saved. See the gateway log.",
                                      "code": "internal_error"}, status=500, headers=NO_STORE)
    return handler


def build_routes(panel: Panel | None = None):
    """[(method, path, handler)] — used by register_routes and by the tests."""
    panel = panel or Panel()
    return [(m, p, wrap(fn)) for m, p, fn in _ops(panel)]


def register_routes(ctx):
    from kiro_crew.apps.route_registry import AppRoute  # noqa: PLC0415 - only exists inside the gateway
    return [AppRoute(m, p, h) for m, p, h in build_routes()]
