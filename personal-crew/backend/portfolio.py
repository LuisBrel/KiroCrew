"""Deterministic Projects & Goals Portfolio engine shared by panel routes and CLI.

All schema validation, WIP cap enforcement, cycle detection, timezone-pinned
weekly rollups, and atomic file I/O live here so the aiohttp gateway and the
agent CLI (skills/project-portfolio/scripts/portfolio.py) share one authority.
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from .core import APP_ROOT, PanelError, atomic_write, clean_rel, lock_for, resolve_inside

TZ = ZoneInfo("Europe/Madrid")
MAX_ACTIVE_SIDE_PROJECTS = 2
PROJECT_STATUSES = ("active", "queued", "waiting", "paused", "low-prio", "done")
GOAL_STATUSES = ("active", "queued", "paused", "done")
STEP_STATUSES = ("todo", "in_progress", "done", "blocked")
PRIORITIES = ("critical", "high", "medium", "low")
_PRIORITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}
_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
_MEMORY_MAX_PER_SECTION = 40


def _now_local() -> datetime:
    return datetime.now(TZ)


def _week_start_local(dt: datetime | None = None) -> datetime:
    cur = (dt or _now_local()).astimezone(TZ)
    monday = cur - timedelta(days=cur.weekday())
    return monday.replace(hour=0, minute=0, second=0, microsecond=0)


def _slugify(raw: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (raw or "").strip().lower()).strip("-")
    if not s or not _ID_RE.match(s[:64]):
        raise PanelError("bad_id", "Identifier must contain letters or digits.")
    return s[:64]


def _validate_id(val: str, label: str = "id") -> str:
    if not isinstance(val, str) or not _ID_RE.match(val):
        raise PanelError("bad_id", f"Invalid {label}: use lowercase letters, digits, and hyphens.")
    return val


def _seed_projects_doc(now_iso: str) -> dict[str, Any]:
    def p(pid: str, name: str, category: str, status: str, priority: str,
          budget: int, repo: str = "", ext: str = "", notes: str = "",
          goals: list[str] | None = None, steps: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        return {
            "id": pid,
            "name": name,
            "category": category,
            "status": status,
            "priority": priority,
            "repo_path": repo,
            "external_ref": ext,
            "weekly_budget_min": budget,
            "notes": notes,
            "linked_goals": goals or [],
            "steps": steps or [],
            "follow_ups": [],
            "updated_at": now_iso,
        }

    def s(sid: str, title: str, status: str = "todo", blocked_by: list[str] | None = None) -> dict[str, Any]:
        return {"id": sid, "title": title, "status": status, "blocked_by": blocked_by or [], "follow_up": "", "updated_at": now_iso}

    return {
        "schema_version": 1,
        "projects": [
            p("rsi-loops-bender-bench", "RSI Loops (Bender-Bench)", "research", "active", "high", 180,
              repo="~/Desktop/kirocrew_apps/bender-bench/engine",
              notes="Researching, benchmarking, consolidating, and publishing weight-space skill compilation & RSI results.",
              goals=["university-finish", "python-roadmap"],
              steps=[
                  s("audit-baselines", "Verify baseline benchmark artifacts & git SHAs", "in_progress"),
                  s("consolidate-pipeline", "Consolidate active RSI loop scripts and ledger", "todo"),
                  s("publish-results", "Prepare reproducible model card & empirical report", "todo"),
              ]),
            p("personal-ai-kirocrew", "Personal AI Kirocrew", "kirocrew", "active", "high", 120,
              repo="~/Desktop/kirocrew_apps/personal-crew",
              notes="Improving Personal Crew app: Life OS, Projects & Goals portfolio, briefings, and daily automation.",
              goals=["python-roadmap"],
              steps=[
                  s("portfolio-engine", "Ship Projects & Goals Portfolio engine + UI", "in_progress"),
                  s("daily-flow-check", "Verify daily Life OS + Portfolio check-in rhythm", "todo"),
              ]),
            p("harkness-rsi", "Harkness-RSI (CLI + macOS)", "engineering", "queued", "high", 180,
              repo="~/Desktop/Coding-Repositories/RSI-Harkness",
              ext="~/Desktop/Coding-Repositories/harkness-macos",
              notes="Own research-backed agent harness CLI; benchmark vs Claude Code; then mature macOS app.",
              goals=["python-roadmap"],
              steps=[
                  s("cli-core", "Harden Harkness CLI core execution & tool loop", "todo"),
                  s("cli-benchmark", "Run comparative CLI benchmark suite vs Claude Code", "todo", ["cli-core"]),
                  s("macos-app", "Advance harkness-macos UI once CLI benchmarks pass", "todo", ["cli-benchmark"]),
              ]),
            p("learning-hub", "Learning Hub Kirocrew App", "kirocrew", "queued", "high", 90,
              repo="~/Desktop/kirocrew_apps/learning-hub",
              notes="Improve, develop, and actively use Learning Hub for IU degree, Python, SQL, and German.",
              goals=["university-finish", "python-roadmap", "sql-roadmap", "german"],
              steps=[
                  s("sync-roadmaps", "Add/verify Python, SQL, and German study tracks", "todo"),
                  s("daily-study-use", "Run active IU Computer Vision module study inside Learning Hub", "todo"),
              ]),
            p("ai-research", "AI Research (Local Models)", "research", "queued", "medium", 90,
              repo="~/Desktop/kirocrew_apps/bender-bench",
              ext="Gemini AI Research Hub notebook",
              notes="Testing and improving local model performance on Apple Silicon MLX; linked to Bender-Bench.",
              goals=["university-finish"],
              steps=[
                  s("eval-local-models", "Compare latest local MLX candidates on standard evals", "todo"),
                  s("sync-notebook", "Log empirical findings to AI Research Hub notebook", "todo"),
              ]),
            p("esp32-kirocrew", "ESP32-Kirocrew", "hardware", "queued", "medium", 60,
              notes="ESP32 hardware companion integration with KiroCrew.",
              steps=[
                  s("hw-spec", "Define ESP32 firmware & serial/Wi-Fi protocol with KiroCrew", "todo"),
                  s("proto-flash", "Flash and test minimal telemetry/command loop", "todo", ["hw-spec"]),
              ]),
            p("alter", "Alter", "engineering", "queued", "medium", 90,
              repo="~/Desktop/Coding-Repositories/Alter",
              notes="Build Alter core assistant system.",
              steps=[
                  s("core-runtime", "Stabilize Alter core runtime & state loop", "todo"),
                  s("voice-hook", "Expose clean audio/event interface for Alter Voice", "todo", ["core-runtime"]),
              ]),
            p("alter-voice", "Alter Voice", "engineering", "queued", "medium", 60,
              repo="~/Desktop/Coding-Repositories/Agentic-Voice",
              notes="Custom voice synthesis/clone modeled from own voice with an Ultron-like timbre for Alter.",
              steps=[
                  s("voice-dataset", "Curate clean reference voice samples and target tone", "todo"),
                  s("tts-pipeline", "Train/tune local voice model and integrate with Alter", "todo", ["alter:core-runtime", "voice-dataset"]),
              ]),
            p("robot-grip-vision", "Robot Grip + Vision", "hardware", "queued", "low", 60,
              notes="Autonomous servo robot arm with computer vision for object grasping.",
              goals=["university-finish"],
              steps=[
                  s("bom-servos", "Finalize servo/arm BOM and camera mount spec", "todo"),
                  s("vision-loop", "Build camera calibration and grasp target detection", "todo", ["bom-servos"]),
              ]),
            p("automated-flows", "Automated Flows", "automation", "queued", "medium", 60,
              repo="~/Desktop/Coding-Repositories/career-ops",
              notes="Daily life automations: email triage, job search pipeline, and recurring operational checks.",
              goals=["aws-certification", "anthropic-certification"],
              steps=[
                  s("email-triage-audit", "Verify mail-triage rules & Apple/Gmail digests", "todo"),
                  s("job-search-flow", "Wire career-ops job search scan & filter flow", "todo"),
              ]),
            p("online-presence", "Online Presence Setup", "career", "queued", "medium", 60,
              repo="~/Desktop/Coding-Repositories/personal-page",
              notes="Personal website, LinkedIn empirical posts, and clean GitHub portfolio.",
              goals=["aws-certification", "anthropic-certification"],
              steps=[
                  s("site-refresh", "Audit personal-page content & project showcase", "todo"),
                  s("linkedin-cadence", "Draft and review next LinkedIn post via ego-browser desk", "todo"),
              ]),
            p("pictures-categorizer", "Pictures Categorizer", "automation", "low-prio", "low", 30,
              notes="Local vision model pipeline to scan, annotate, categorize, and analyze photo library.",
              steps=[
                  s("scan-proto", "Benchmark local VLM tagging accuracy on 50 sample photos", "todo"),
              ]),
            p("projector-custom-os", "Custom Projector Software", "hardware", "low-prio", "low", 30,
              repo="~/Desktop/Coding-Repositories/XIOMI L1 Ultimate-Free",
              notes="Replace/customize stock projector software.",
              steps=[
                  s("fw-inspect", "Document current bootloader/OS constraints and safe recovery path", "todo"),
              ]),
        ],
    }


def _seed_goals_doc(now_iso: str) -> dict[str, Any]:
    def g(gid: str, name: str, category: str, priority: str, status: str,
          source: str, budget: int, target_date: str = "", pct: int = 0,
          next_action: str = "", notes: str = "") -> dict[str, Any]:
        return {
            "id": gid,
            "name": name,
            "category": category,
            "priority": priority,
            "status": status,
            "source_of_truth": source,
            "weekly_budget_min": budget,
            "target_date": target_date,
            "progress_pct": pct,
            "next_action": next_action,
            "notes": notes,
            "updated_at": now_iso,
        }

    return {
        "schema_version": 1,
        "goals": [
            g("university-finish", "University Finish (IU B.Sc. Applied AI)", "education", "critical", "active",
              "life-os", 790, "2028-03-17", 17,
              "Complete current 14-day IU module sprint (DLBAIICV01) & book exam",
              "Top priority. Synced with data/life-os/sprint.json and learning-hub/data/degree/progress.json."),
            g("anthropic-certification", "Anthropic Certification (2 Exams)", "certification", "high", "active",
              "local", 120, "", 75,
              "Schedule and pass both pending Anthropic certification exams (courses already completed)",
              "Courses completed; only the two exams remain."),
            g("aws-certification", "AWS Certification", "certification", "high", "active",
              "local", 120, "", 20,
              "Select target AWS cert track, complete practice exams, and book test date",
              "High employability leverage."),
            g("workout-weight-loss", "Workout & Weight Loss", "health", "critical", "active",
              "life-os", 380, "", 35,
              "Hit daily 3.1 km walk, 4x/week home lift, 2,400 kcal / 200 g protein (goal: 90-92 kg, waist <92 cm)",
              "Synced with data/life-os daily KPIs."),
            g("german", "German Language", "skill", "high", "active",
              "life-os", 140, "", 25,
              "20 min/day (10 min Anki + 10 min DW Nicos Weg / Easy German + Learning Hub)",
              "Also counts toward IU 10-ECTS Foreign Language German (DLFSWG)."),
            g("violin", "Violin Practice", "skill", "medium", "active",
              "life-os", 175, "", 30,
              "25 min/day unmuted before 21:00 + Friday violin class",
              "Synced with data/life-os daily KPIs."),
            g("sql-roadmap", "SQL Roadmap", "career", "medium", "active",
              "learning-hub", 90, "", 15,
              "Complete core SQL querying, joins, window functions, and optimization drills in Learning Hub",
              "Unlocks data/analytics job opportunities."),
            g("python-roadmap", "Python Roadmap", "career", "medium", "active",
              "learning-hub", 120, "", 30,
              "Advance Python engineering & data structures in Learning Hub + apply in AI projects",
              "Supports employability and Bender-Bench/Harkness work."),
        ],
    }


def _default_memory() -> str:
    return (
        "# Projects & Goals Memory\n\n"
        "## Decisions\n"
        "- University Finish (IU B.Sc. Applied AI) and Life OS health targets outrank all side projects.\n"
        "- WIP cap is 2 active side projects at once; use `waiting` when blocked on hardware/external input.\n\n"
        "## Heuristics\n"
        "- Never start tinkering during an IU study block; capture ideas as queued steps instead.\n"
    )


class Portfolio:
    """Thread- and process-safe manager for data/projects-goals/."""

    def __init__(self, root: Path = APP_ROOT):
        self.root = Path(root)
        self.data_dir = self.root / "data" / "projects-goals"
        self.projects_path = self.data_dir / "projects.json"
        self.goals_path = self.data_dir / "goals.json"
        self.time_log_path = self.data_dir / "time_log.jsonl"
        self.memory_path = self.data_dir / "memory.md"
        self._lock_path = self.data_dir / ".portfolio.lock"

    def _ensure_seeded_locked(self) -> None:
        now_iso = _now_local().isoformat(timespec="seconds")
        if not self.projects_path.exists():
            self._write_json_locked(self.projects_path, _seed_projects_doc(now_iso))
        if not self.goals_path.exists():
            self._write_json_locked(self.goals_path, _seed_goals_doc(now_iso))
        if not self.memory_path.exists():
            atomic_write(self.root, self.memory_path, _default_memory().encode("utf-8"))

    def _read_json_locked(self, path: Path) -> dict[str, Any]:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise PanelError("not_found", f"Missing portfolio file: {path.name}", 404) from None
        except ValueError as exc:
            raise PanelError("corrupt_data", f"Invalid JSON in {path.name}: {exc}", 500) from None

    def _write_json_locked(self, path: Path, payload: dict[str, Any]) -> None:
        raw = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        atomic_write(self.root, path, raw)

    def _append_log_locked(self, record: dict[str, Any]) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        resolve_inside(self.root, clean_rel(self.time_log_path.relative_to(self.root).as_posix()))
        line = (json.dumps(record, ensure_ascii=False) + "\n").encode("utf-8")
        fd = os.open(self.time_log_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        try:
            os.write(fd, line)
            os.fsync(fd)
        finally:
            os.close(fd)

    def _read_logs_locked(self) -> list[dict[str, Any]]:
        if not self.time_log_path.exists():
            return []
        entries: list[dict[str, Any]] = []
        for raw_line in self.time_log_path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict) and (isinstance(obj.get("minutes"), (int, float)) or isinstance(obj.get("amount_eur"), (int, float))):
                    entries.append(obj)
            except ValueError:
                continue
        return entries

    # ------------------------------------------------- external read adapters
    def _read_lifeos_adapter(self) -> dict[str, Any]:
        out: dict[str, Any] = {"available": False, "sync_error": None}
        lifeos_dir = self.root / "data" / "life-os"
        sprint_file = lifeos_dir / "sprint.json"
        if not sprint_file.is_file():
            out["sync_error"] = "data/life-os/sprint.json not found"
            return out
        try:
            sprint = json.loads(sprint_file.read_text(encoding="utf-8"))
            out["available"] = True
            out["sprint"] = {
                "module": sprint.get("module"),
                "title": sprint.get("title"),
                "units_done": sprint.get("units_done"),
                "units_total": sprint.get("units_total"),
                "exam_date": sprint.get("exam_date"),
                "start_date": sprint.get("start_date"),
                "ects_done": sprint.get("ects_done"),
                "ects_total": sprint.get("ects_total"),
            }
            daily_dir = lifeos_dir / "daily"
            if daily_dir.is_dir():
                files = sorted(daily_dir.glob("*.json"))
                if files:
                    latest = json.loads(files[-1].read_text(encoding="utf-8"))
                    out["latest_day"] = {
                        "date": files[-1].stem,
                        "state": latest.get("state"),
                        "score": latest.get("score"),
                        "iu_min": latest.get("iu_min"),
                        "german_min": latest.get("german_min"),
                        "violin_min": latest.get("violin_min"),
                        "walk_km": latest.get("walk_km"),
                    }
        except Exception as exc:  # noqa: BLE001 - degrade gracefully
            out["sync_error"] = str(exc)
        return out

    def _read_learning_hub_adapter(self) -> dict[str, Any]:
        out: dict[str, Any] = {"available": False, "sync_error": None}
        lh_progress = self.root.parent / "learning-hub" / "data" / "degree" / "progress.json"
        if not lh_progress.is_file():
            out["sync_error"] = "learning-hub degree progress.json not found"
            return out
        try:
            doc = json.loads(lh_progress.read_text(encoding="utf-8"))
            modules = doc.get("modules") or []
            completed_ects = sum(int(m.get("credits") or 0) for m in modules if m.get("status") == "completed")
            total_ects = int((doc.get("program") or {}).get("total_credits") or 180)
            in_progress = [m.get("code") for m in modules if m.get("status") in ("active", "in_progress")]
            out.update({
                "available": True,
                "program": (doc.get("program") or {}).get("title"),
                "completed_ects": completed_ects,
                "total_ects": total_ects,
                "module_count": len(modules),
                "in_progress": in_progress,
            })
            guides_dir = self.root.parent / "learning-hub" / "data" / "guides"
            if guides_dir.is_dir():
                out["guides"] = sorted(d.name for d in guides_dir.iterdir() if d.is_dir() and not d.name.startswith("."))
        except Exception as exc:  # noqa: BLE001 - degrade gracefully
            out["sync_error"] = str(exc)
        return out

    # ------------------------------------------------- dependency & WIP logic
    @staticmethod
    def _resolve_dep_ref(ref: str, default_project_id: str) -> tuple[str, str]:
        if ":" in ref:
            pid, sid = ref.split(":", 1)
            return pid.strip(), sid.strip()
        return default_project_id, ref.strip()

    def _step_index(self, projects: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
        idx: dict[tuple[str, str], dict[str, Any]] = {}
        for proj in projects:
            pid = proj["id"]
            for st in proj.get("steps") or []:
                idx[(pid, st["id"])] = st
        return idx

    def _has_cycle(self, projects: list[dict[str, Any]], start_node: tuple[str, str]) -> bool:
        idx = self._step_index(projects)
        visiting: set[tuple[str, str]] = set()
        visited: set[tuple[str, str]] = set()

        def dfs(node: tuple[str, str]) -> bool:
            if node in visiting:
                return True
            if node in visited:
                return False
            visiting.add(node)
            st = idx.get(node)
            if st:
                for raw_dep in st.get("blocked_by") or []:
                    dep = self._resolve_dep_ref(raw_dep, node[0])
                    if dfs(dep):
                        return True
            visiting.remove(node)
            visited.add(node)
            return False

        return dfs(start_node)

    def _is_step_blocked(self, proj_id: str, step: dict[str, Any], idx: dict[tuple[str, str], dict[str, Any]]) -> list[str]:
        blockers: list[str] = []
        if step.get("status") == "blocked":
            blockers.append("manual_blocked")
        for raw_dep in step.get("blocked_by") or []:
            dep_key = self._resolve_dep_ref(raw_dep, proj_id)
            target = idx.get(dep_key)
            if target is None or target.get("status") != "done":
                blockers.append(f"{dep_key[0]}:{dep_key[1]}")
        return blockers

    def _aggregate_logs(self, logs: list[dict[str, Any]]) -> tuple[dict[str, int], dict[str, int], dict[str, float]]:
        week_start = _week_start_local()
        total_by_id: dict[str, int] = {}
        week_by_id: dict[str, int] = {}
        spent_by_id: dict[str, float] = {}
        for row in logs:
            item_id = str(row.get("id") or "")
            if not item_id:
                continue
            if row.get("entry_type") == "cost" or "amount_eur" in row:
                amt = float(row.get("amount_eur") or 0.0)
                if amt > 0:
                    spent_by_id[item_id] = round(spent_by_id.get(item_id, 0.0) + amt, 2)
                continue
            mins = int(row.get("minutes") or 0)
            if mins <= 0:
                continue
            total_by_id[item_id] = total_by_id.get(item_id, 0) + mins
            ts_raw = row.get("ts")
            in_week = False
            if isinstance(ts_raw, str):
                try:
                    dt = datetime.fromisoformat(ts_raw)
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=TZ)
                    in_week = dt.astimezone(TZ) >= week_start
                except ValueError:
                    in_week = False
            if in_week:
                week_by_id[item_id] = week_by_id.get(item_id, 0) + mins
        return total_by_id, week_by_id, spent_by_id

    def _compute_up_next(self, projects: list[dict[str, Any]], idx: dict[tuple[str, str], dict[str, Any]]) -> dict[str, Any] | None:
        active = [p for p in projects if p.get("status") == "active"]
        active.sort(key=lambda p: (_PRIORITY_RANK.get(p.get("priority", "medium"), 9), p["name"].lower()))
        for proj in active:
            for st in proj.get("steps") or []:
                if st.get("status") in ("in_progress", "todo"):
                    blockers = self._is_step_blocked(proj["id"], st, idx)
                    if not blockers:
                        return {
                            "project_id": proj["id"],
                            "project_name": proj["name"],
                            "step_id": st["id"],
                            "step_title": st["title"],
                            "step_status": st["status"],
                            "repo_path": proj.get("repo_path") or "",
                        }
        return None

    def _university_guardrail(self, lifeos: dict[str, Any], goals: list[dict[str, Any]], week_by_id: dict[str, int]) -> dict[str, Any]:
        uni_goal = next((g for g in goals if g["id"] == "university-finish"), None)
        uni_budget = int(uni_goal.get("weekly_budget_min", 790)) if uni_goal else 790
        uni_logged = week_by_id.get("university-finish", 0)
        now = _now_local()
        days_into_week = max(1, now.weekday() + 1)
        expected_by_today = round(uni_budget * (days_into_week / 7.0))
        latest_state = (lifeos.get("latest_day") or {}).get("state")
        behind = (uni_logged < expected_by_today * 0.6) if days_into_week >= 3 else False
        if latest_state == "RED":
            return {"status": "red_day", "dim_side_projects": True,
                    "message": "Life OS is in RED state — shrink today to mandatory IU + walk; pause side-project tinkering."}
        if behind:
            return {"status": "behind", "dim_side_projects": True,
                    "message": f"University weekly pace is behind ({uni_logged}/{expected_by_today} min by day {days_into_week}). Prioritize IU block first."}
        return {"status": "on_track", "dim_side_projects": False,
                "message": "University & Life OS pace allows scheduled side-project blocks."}

    # ------------------------------------------------------------------ reads
    def view(self) -> dict[str, Any]:
        with lock_for(self._lock_path):
            self._ensure_seeded_locked()
            p_doc = self._read_json_locked(self.projects_path)
            g_doc = self._read_json_locked(self.goals_path)
            logs = self._read_logs_locked()
            memory_txt = self.memory_path.read_text(encoding="utf-8") if self.memory_path.exists() else ""

        projects = p_doc.get("projects") or []
        goals = g_doc.get("goals") or []
        total_by_id, week_by_id, spent_by_id = self._aggregate_logs(logs)
        idx = self._step_index(projects)
        lifeos = self._read_lifeos_adapter()
        lh = self._read_learning_hub_adapter()

        enriched_projects = []
        active_projects = []
        for proj in projects:
            pid = proj["id"]
            steps = proj.get("steps") or []
            enriched_steps = []
            done_count = 0
            for st in steps:
                blockers = self._is_step_blocked(pid, st, idx)
                if st.get("status") == "done":
                    done_count += 1
                enriched_steps.append({**st, "unresolved_blockers": blockers})
            total_steps = len(steps)
            ep = {
                **proj,
                "steps": enriched_steps,
                "budget_eur": round(float(proj.get("budget_eur") or 0.0), 2),
                "spent_eur": spent_by_id.get(pid, 0.0),
                "total_logged_min": total_by_id.get(pid, 0),
                "week_logged_min": week_by_id.get(pid, 0),
                "progress_pct": round((done_count / total_steps) * 100) if total_steps else 0,
                "steps_done": done_count,
                "steps_total": total_steps,
            }
            enriched_projects.append(ep)
            if proj.get("status") == "active":
                active_projects.append({"id": pid, "name": proj["name"]})

        enriched_goals = []
        for g in goals:
            gid = g["id"]
            sync_error = None
            if g.get("source_of_truth") == "life-os" and lifeos.get("sync_error"):
                sync_error = lifeos["sync_error"]
            elif g.get("source_of_truth") == "learning-hub" and lh.get("sync_error"):
                sync_error = lh["sync_error"]
            eg = {
                **g,
                "budget_eur": round(float(g.get("budget_eur") or 0.0), 2),
                "spent_eur": spent_by_id.get(gid, 0.0),
                "total_logged_min": total_by_id.get(gid, 0),
                "week_logged_min": week_by_id.get(gid, 0),
                "sync_error": sync_error,
            }
            if gid == "university-finish" and lh.get("available"):
                eg["ects_completed"] = lh.get("completed_ects")
                eg["ects_total"] = lh.get("total_ects")
            enriched_goals.append(eg)

        proj_budget_week = sum(int(p.get("weekly_budget_min") or 0) for p in projects if p.get("status") in ("active", "queued"))
        proj_active_budget = sum(int(p.get("weekly_budget_min") or 0) for p in projects if p.get("status") == "active")
        proj_logged_week = sum(week_by_id.get(p["id"], 0) for p in projects)
        goal_budget_week = sum(int(g.get("weekly_budget_min") or 0) for g in goals if g.get("status") == "active")
        goal_logged_week = sum(week_by_id.get(g["id"], 0) for g in goals)
        total_budget_eur = round(sum(float(p.get("budget_eur") or 0.0) for p in projects) + sum(float(g.get("budget_eur") or 0.0) for g in goals), 2)
        total_spent_eur = round(sum(spent_by_id.get(p["id"], 0.0) for p in projects) + sum(spent_by_id.get(g["id"], 0.0) for g in goals), 2)

        return {
            "timezone": "Europe/Madrid",
            "week_start": _week_start_local().date().isoformat(),
            "summary": {
                "wip_active": len(active_projects),
                "wip_cap": MAX_ACTIVE_SIDE_PROJECTS,
                "active_projects": active_projects,
                "project_count": len(projects),
                "goal_count": len(goals),
                "project_active_budget_min": proj_active_budget,
                "project_pipeline_budget_min": proj_budget_week,
                "project_logged_week_min": proj_logged_week,
                "goal_budget_week_min": goal_budget_week,
                "goal_logged_week_min": goal_logged_week,
                "total_budget_eur": total_budget_eur,
                "total_spent_eur": total_spent_eur,
                "up_next": self._compute_up_next(projects, idx),
                "guardrail": self._university_guardrail(lifeos, goals, week_by_id),
            },
            "projects": enriched_projects,
            "goals": enriched_goals,
            "external": {"life_os": lifeos, "learning_hub": lh},
            "recent_logs": list(reversed(logs[-20:])),
            "memory": memory_txt,
        }

    # ----------------------------------------------------------------- writes
    def seed(self, force: bool = False) -> dict[str, Any]:
        with lock_for(self._lock_path):
            now_iso = _now_local().isoformat(timespec="seconds")
            if force or not self.projects_path.exists():
                self._write_json_locked(self.projects_path, _seed_projects_doc(now_iso))
            if force or not self.goals_path.exists():
                self._write_json_locked(self.goals_path, _seed_goals_doc(now_iso))
            if force or not self.memory_path.exists():
                atomic_write(self.root, self.memory_path, _default_memory().encode("utf-8"))
        return self.view()

    def add_project(self, *, name: str, category: str = "engineering", status: str = "queued",
                    priority: str = "medium", weekly_budget_min: int = 60, budget_eur: float = 0.0,
                    repo_path: str = "", external_ref: str = "", notes: str = "",
                    project_id: str | None = None, linked_goals: list[str] | None = None) -> dict[str, Any]:
        if not isinstance(name, str) or not name.strip():
            raise PanelError("bad_field", "Project name is required.")
        if status not in PROJECT_STATUSES:
            raise PanelError("bad_field", f"Status must be one of: {', '.join(PROJECT_STATUSES)}.")
        if priority not in PRIORITIES:
            raise PanelError("bad_field", f"Priority must be one of: {', '.join(PRIORITIES)}.")
        budget = max(0, int(weekly_budget_min))
        pid = _validate_id(project_id, "project_id") if project_id else _slugify(name)

        with lock_for(self._lock_path):
            self._ensure_seeded_locked()
            doc = self._read_json_locked(self.projects_path)
            projects = doc["projects"]
            if any(p["id"] == pid for p in projects):
                raise PanelError("duplicate", f"Project '{pid}' already exists.", 409)
            if status == "active":
                active_now = [p for p in projects if p.get("status") == "active"]
                if len(active_now) >= MAX_ACTIVE_SIDE_PROJECTS:
                    raise PanelError(
                        "wip_cap_reached",
                        f"WIP cap reached ({len(active_now)}/{MAX_ACTIVE_SIDE_PROJECTS} active). Pause or move an active project to waiting first.",
                        409,
                    )
            now_iso = _now_local().isoformat(timespec="seconds")
            projects.append({
                "id": pid,
                "name": name.strip(),
                "category": (category or "engineering").strip(),
                "status": status,
                "priority": priority,
                "repo_path": (repo_path or "").strip(),
                "external_ref": (external_ref or "").strip(),
                "weekly_budget_min": budget,
                "budget_eur": round(max(0.0, float(budget_eur)), 2),
                "notes": (notes or "").strip(),
                "linked_goals": list(linked_goals or []),
                "steps": [],
                "follow_ups": [],
                "updated_at": now_iso,
            })
            self._write_json_locked(self.projects_path, doc)
        return self.view()

    def update_project(self, project_id: str, **fields: Any) -> dict[str, Any]:
        pid = _validate_id(project_id, "project_id")
        with lock_for(self._lock_path):
            self._ensure_seeded_locked()
            doc = self._read_json_locked(self.projects_path)
            projects = doc["projects"]
            proj = next((p for p in projects if p["id"] == pid), None)
            if proj is None:
                raise PanelError("not_found", f"Project '{pid}' not found.", 404)

            if "status" in fields and fields["status"] is not None:
                new_status = fields["status"]
                if new_status not in PROJECT_STATUSES:
                    raise PanelError("bad_field", f"Invalid status '{new_status}'.")
                if new_status == "active" and proj.get("status") != "active":
                    active_now = [p for p in projects if p.get("status") == "active"]
                    if len(active_now) >= MAX_ACTIVE_SIDE_PROJECTS:
                        raise PanelError(
                            "wip_cap_reached",
                            f"WIP cap reached ({len(active_now)}/{MAX_ACTIVE_SIDE_PROJECTS} active). Swap or pause one first.",
                            409,
                        )
                proj["status"] = new_status

            if "priority" in fields and fields["priority"] is not None:
                if fields["priority"] not in PRIORITIES:
                    raise PanelError("bad_field", "Invalid priority.")
                proj["priority"] = fields["priority"]

            for key in ("name", "category", "repo_path", "external_ref", "notes"):
                if key in fields and fields[key] is not None:
                    val = str(fields[key]).strip()
                    if key == "name" and not val:
                        raise PanelError("bad_field", "Project name cannot be empty.")
                    proj[key] = val

            if "weekly_budget_min" in fields and fields["weekly_budget_min"] is not None:
                proj["weekly_budget_min"] = max(0, int(fields["weekly_budget_min"]))

            if "budget_eur" in fields and fields["budget_eur"] is not None:
                proj["budget_eur"] = round(max(0.0, float(fields["budget_eur"])), 2)

            proj["updated_at"] = _now_local().isoformat(timespec="seconds")
            self._write_json_locked(self.projects_path, doc)
        return self.view()

    def swap_projects(self, activate_id: str, pause_id: str, pause_to: str = "queued") -> dict[str, Any]:
        act_id = _validate_id(activate_id, "activate_id")
        pau_id = _validate_id(pause_id, "pause_id")
        if act_id == pau_id:
            raise PanelError("bad_field", "Choose two different projects to swap.")
        if pause_to not in ("queued", "waiting", "paused"):
            raise PanelError("bad_field", "pause_to must be queued, waiting, or paused.")

        with lock_for(self._lock_path):
            self._ensure_seeded_locked()
            doc = self._read_json_locked(self.projects_path)
            projects = doc["projects"]
            act = next((p for p in projects if p["id"] == act_id), None)
            pau = next((p for p in projects if p["id"] == pau_id), None)
            if act is None or pau is None:
                raise PanelError("not_found", "One or both projects were not found.", 404)
            if pau.get("status") != "active":
                raise PanelError("bad_field", f"'{pau_id}' is not currently active.")
            now_iso = _now_local().isoformat(timespec="seconds")
            pau["status"] = pause_to
            pau["updated_at"] = now_iso
            act["status"] = "active"
            act["updated_at"] = now_iso
            self._write_json_locked(self.projects_path, doc)
        return self.view()

    def add_step(self, project_id: str, title: str, step_id: str | None = None,
                 blocked_by: list[str] | None = None) -> dict[str, Any]:
        pid = _validate_id(project_id, "project_id")
        if not isinstance(title, str) or not title.strip():
            raise PanelError("bad_field", "Step title is required.")
        sid = _validate_id(step_id, "step_id") if step_id else _slugify(title)
        deps = [str(d).strip() for d in (blocked_by or []) if str(d).strip()]

        with lock_for(self._lock_path):
            self._ensure_seeded_locked()
            doc = self._read_json_locked(self.projects_path)
            projects = doc["projects"]
            proj = next((p for p in projects if p["id"] == pid), None)
            if proj is None:
                raise PanelError("not_found", f"Project '{pid}' not found.", 404)
            if any(st["id"] == sid for st in proj.get("steps") or []):
                raise PanelError("duplicate", f"Step '{sid}' already exists on '{pid}'.", 409)
            now_iso = _now_local().isoformat(timespec="seconds")
            proj.setdefault("steps", []).append({
                "id": sid,
                "title": title.strip(),
                "status": "todo",
                "blocked_by": deps,
                "follow_up": "",
                "updated_at": now_iso,
            })
            if self._has_cycle(projects, (pid, sid)):
                raise PanelError("cycle", "Dependency cycle detected in blocked_by.", 400)
            proj["updated_at"] = now_iso
            self._write_json_locked(self.projects_path, doc)
        return self.view()

    def set_step_status(self, project_id: str, step_id: str, status: str, follow_up: str | None = None) -> dict[str, Any]:
        pid = _validate_id(project_id, "project_id")
        sid = _validate_id(step_id, "step_id")
        if status not in STEP_STATUSES:
            raise PanelError("bad_field", f"Step status must be one of: {', '.join(STEP_STATUSES)}.")

        with lock_for(self._lock_path):
            self._ensure_seeded_locked()
            doc = self._read_json_locked(self.projects_path)
            projects = doc["projects"]
            proj = next((p for p in projects if p["id"] == pid), None)
            if proj is None:
                raise PanelError("not_found", f"Project '{pid}' not found.", 404)
            step = next((st for st in proj.get("steps") or [] if st["id"] == sid), None)
            if step is None:
                raise PanelError("not_found", f"Step '{sid}' not found.", 404)
            now_iso = _now_local().isoformat(timespec="seconds")
            step["status"] = status
            step["updated_at"] = now_iso
            if follow_up is not None and follow_up.strip():
                fu_text = follow_up.strip()
                step["follow_up"] = fu_text
                proj.setdefault("follow_ups", []).append({
                    "id": _slugify(f"{sid}-{int(_now_local().timestamp())}"),
                    "text": fu_text,
                    "done": False,
                    "created_at": now_iso,
                })
            proj["updated_at"] = now_iso
            self._write_json_locked(self.projects_path, doc)
        return self.view()

    def add_followup(self, project_id: str, text: str) -> dict[str, Any]:
        pid = _validate_id(project_id, "project_id")
        if not isinstance(text, str) or not text.strip():
            raise PanelError("bad_field", "Follow-up text is required.")
        with lock_for(self._lock_path):
            self._ensure_seeded_locked()
            doc = self._read_json_locked(self.projects_path)
            proj = next((p for p in doc["projects"] if p["id"] == pid), None)
            if proj is None:
                raise PanelError("not_found", f"Project '{pid}' not found.", 404)
            now_iso = _now_local().isoformat(timespec="seconds")
            proj.setdefault("follow_ups", []).append({
                "id": _slugify(f"fu-{len(proj.get('follow_ups', [])) + 1}-{int(_now_local().timestamp())}"),
                "text": text.strip(),
                "done": False,
                "created_at": now_iso,
            })
            proj["updated_at"] = now_iso
            self._write_json_locked(self.projects_path, doc)
        return self.view()

    def toggle_followup(self, project_id: str, followup_id: str, done: bool) -> dict[str, Any]:
        pid = _validate_id(project_id, "project_id")
        fid = _validate_id(followup_id, "followup_id")
        with lock_for(self._lock_path):
            self._ensure_seeded_locked()
            doc = self._read_json_locked(self.projects_path)
            proj = next((p for p in doc["projects"] if p["id"] == pid), None)
            if proj is None:
                raise PanelError("not_found", f"Project '{pid}' not found.", 404)
            fu = next((f for f in proj.get("follow_ups") or [] if f["id"] == fid), None)
            if fu is None:
                raise PanelError("not_found", f"Follow-up '{fid}' not found.", 404)
            fu["done"] = bool(done)
            proj["updated_at"] = _now_local().isoformat(timespec="seconds")
            self._write_json_locked(self.projects_path, doc)
        return self.view()

    def log_time(self, item_id: str, minutes: int, kind: str = "project",
                 step_id: str = "", note: str = "") -> dict[str, Any]:
        tid = _validate_id(item_id, "id")
        mins = int(minutes)
        if mins <= 0 or mins > 1440:
            raise PanelError("bad_field", "Minutes must be between 1 and 1440.")
        if kind not in ("project", "goal"):
            raise PanelError("bad_field", "kind must be 'project' or 'goal'.")

        with lock_for(self._lock_path):
            self._ensure_seeded_locked()
            if kind == "project":
                items = self._read_json_locked(self.projects_path)["projects"]
            else:
                items = self._read_json_locked(self.goals_path)["goals"]
            if not any(it["id"] == tid for it in items):
                raise PanelError("not_found", f"{kind.title()} '{tid}' not found.", 404)
            now = _now_local()
            self._append_log_locked({
                "ts": now.isoformat(timespec="seconds"),
                "date": now.date().isoformat(),
                "id": tid,
                "kind": kind,
                "step_id": (step_id or "").strip(),
                "minutes": mins,
                "note": (note or "").strip(),
            })
        return self.view()

    def log_cost(self, item_id: str, amount_eur: float, kind: str = "project", note: str = "") -> dict[str, Any]:
        tid = _validate_id(item_id, "id")
        amt = round(float(amount_eur), 2)
        if amt <= 0 or amt > 100000:
            raise PanelError("bad_field", "Amount (EUR) must be between 0.01 and 100000.")
        if kind not in ("project", "goal"):
            raise PanelError("bad_field", "kind must be 'project' or 'goal'.")

        with lock_for(self._lock_path):
            self._ensure_seeded_locked()
            items = self._read_json_locked(self.projects_path if kind == "project" else self.goals_path)[
                "projects" if kind == "project" else "goals"
            ]
            if not any(it["id"] == tid for it in items):
                raise PanelError("not_found", f"{kind.title()} '{tid}' not found.", 404)
            now = _now_local()
            self._append_log_locked({
                "ts": now.isoformat(timespec="seconds"),
                "date": now.date().isoformat(),
                "entry_type": "cost",
                "id": tid,
                "kind": kind,
                "amount_eur": amt,
                "note": (note or "").strip(),
            })
        return self.view()

    def add_goal(self, *, name: str, category: str = "career", priority: str = "medium",
                 weekly_budget_min: int = 90, budget_eur: float = 0.0, target_date: str = "",
                 next_action: str = "", notes: str = "", goal_id: str | None = None) -> dict[str, Any]:
        if not isinstance(name, str) or not name.strip():
            raise PanelError("bad_field", "Goal name is required.")
        if priority not in PRIORITIES:
            raise PanelError("bad_field", "Invalid priority.")
        gid = _validate_id(goal_id, "goal_id") if goal_id else _slugify(name)
        with lock_for(self._lock_path):
            self._ensure_seeded_locked()
            doc = self._read_json_locked(self.goals_path)
            if any(g["id"] == gid for g in doc["goals"]):
                raise PanelError("duplicate", f"Goal '{gid}' already exists.", 409)
            now_iso = _now_local().isoformat(timespec="seconds")
            doc["goals"].append({
                "id": gid,
                "name": name.strip(),
                "category": (category or "career").strip(),
                "priority": priority,
                "status": "active",
                "source_of_truth": "local",
                "weekly_budget_min": max(0, int(weekly_budget_min)),
                "budget_eur": round(max(0.0, float(budget_eur)), 2),
                "target_date": (target_date or "").strip(),
                "progress_pct": 0,
                "next_action": (next_action or "").strip(),
                "notes": (notes or "").strip(),
                "updated_at": now_iso,
            })
            self._write_json_locked(self.goals_path, doc)
        return self.view()

    def update_goal(self, goal_id: str, **fields: Any) -> dict[str, Any]:
        gid = _validate_id(goal_id, "goal_id")
        with lock_for(self._lock_path):
            self._ensure_seeded_locked()
            doc = self._read_json_locked(self.goals_path)
            goal = next((g for g in doc["goals"] if g["id"] == gid), None)
            if goal is None:
                raise PanelError("not_found", f"Goal '{gid}' not found.", 404)
            if "status" in fields and fields["status"] is not None:
                if fields["status"] not in GOAL_STATUSES:
                    raise PanelError("bad_field", "Invalid goal status.")
                goal["status"] = fields["status"]
            if "priority" in fields and fields["priority"] is not None:
                if fields["priority"] not in PRIORITIES:
                    raise PanelError("bad_field", "Invalid priority.")
                goal["priority"] = fields["priority"]
            if "progress_pct" in fields and fields["progress_pct"] is not None:
                goal["progress_pct"] = max(0, min(100, int(fields["progress_pct"])))
            if "weekly_budget_min" in fields and fields["weekly_budget_min"] is not None:
                goal["weekly_budget_min"] = max(0, int(fields["weekly_budget_min"]))
            if "budget_eur" in fields and fields["budget_eur"] is not None:
                goal["budget_eur"] = round(max(0.0, float(fields["budget_eur"])), 2)
            for key in ("name", "target_date", "next_action", "notes"):
                if key in fields and fields[key] is not None:
                    val = str(fields[key]).strip()
                    if key == "name" and not val:
                        raise PanelError("bad_field", "Goal name cannot be empty.")
                    goal[key] = val
            goal["updated_at"] = _now_local().isoformat(timespec="seconds")
            self._write_json_locked(self.goals_path, doc)
        return self.view()

    def learn(self, note: str, section: str = "Decisions") -> dict[str, Any]:
        if not isinstance(note, str) or not note.strip():
            raise PanelError("bad_field", "Memory note cannot be empty.")
        sec = "Heuristics" if section.lower().startswith("h") else "Decisions"
        clean_note = note.strip().replace("\n", " ")
        with lock_for(self._lock_path):
            self._ensure_seeded_locked()
            txt = self.memory_path.read_text(encoding="utf-8") if self.memory_path.exists() else _default_memory()
            sections: dict[str, list[str]] = {"Decisions": [], "Heuristics": []}
            cur: str | None = None
            for line in txt.splitlines():
                if line.strip() == "## Decisions":
                    cur = "Decisions"
                elif line.strip() == "## Heuristics":
                    cur = "Heuristics"
                elif cur and line.strip().startswith("- "):
                    sections[cur].append(line.strip())
            bullet = f"- [{_now_local().date().isoformat()}] {clean_note}"
            if bullet not in sections[sec]:
                sections[sec].append(bullet)
            sections[sec] = sections[sec][-_MEMORY_MAX_PER_SECTION:]
            rebuilt = (
                "# Projects & Goals Memory\n\n"
                "## Decisions\n" + "\n".join(sections["Decisions"]) + "\n\n"
                "## Heuristics\n" + "\n".join(sections["Heuristics"]) + "\n"
            )
            atomic_write(self.root, self.memory_path, rebuilt.encode("utf-8"))
        return self.view()
