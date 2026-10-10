"""Deterministic source-tree and installed-runtime validation."""
from __future__ import annotations

import json
import py_compile
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


@dataclass
class ValidationCheck:
    name: str
    status: str
    detail: str


@dataclass
class ValidationReport:
    root: str
    passed: bool
    checks: list[dict[str, Any]]
    catalogs: dict[str, int]

    def as_dict(self):
        return asdict(self)


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_runtime_install(root) -> ValidationReport:
    root = Path(root).resolve()
    checks: list[ValidationCheck] = []
    catalogs: dict[str, int] = {}

    def add(name, ok, detail):
        checks.append(ValidationCheck(name, "PASS" if ok else "FAIL", detail))

    required_configs = [
        "config/agents.json",
        "config/skills.json",
        "config/tools.json",
        "config/agent_grants.json",
        "config/agent_access.json",
        "config/model_providers.json",
        "config/research_providers.json",
        "config/scholarly_status_providers.json",
        "config/scholarly_breakthrough_portfolio.json",
        "config/product_identity.json",
        "config/agent_execution_boundaries.json",
        "config/scholarly_automation.json",
        "config/calendar_providers.json",
        "config/skill_portfolio.json",
    ]
    payloads = {}
    for rel in required_configs:
        try:
            payloads[rel] = _load(root / rel)
            add("json:" + rel, True, "valid JSON")
        except Exception as exc:
            add("json:" + rel, False, f"{type(exc).__name__}: {exc}")

    portfolio = payloads.get("config/scholarly_breakthrough_portfolio.json")
    portfolio_ok = (
        isinstance(portfolio, dict)
        and portfolio.get("version") == 1
        and isinstance(portfolio.get("portfolio_id"), str)
        and bool(portfolio.get("watchlists"))
        and all(
            isinstance(item, dict)
            and isinstance(item.get("id"), str)
            and item.get("tier") in {1, 2, 3}
            and isinstance(item.get("enabled"), bool)
            for item in portfolio.get("watchlists", [])
        )
    )
    archive = (portfolio or {}).get("paper_archive") if isinstance(portfolio, dict) else None
    portfolio_ok = portfolio_ok and isinstance(archive, dict) and bool(archive.get("archive_root")) and bool(archive.get("allowed_hosts"))
    add(
        "scholarly_breakthrough_portfolio",
        portfolio_ok,
        "versioned portfolio with typed watchlist entries" if portfolio_ok else "invalid portfolio registry",
    )

    try:
        boundary_config = payloads["config/agent_execution_boundaries.json"]
        agents = payloads["config/agents.json"]["agents"]
        research_skill_ids = {
            "research_fetch", "search_sources", "discover_scholarly_updates",
            "refresh_scholarly_watchlist", "refresh_scholarly_status",
            "verify_sources", "verify_claim_support",
        }
        research_agents = {
            item["id"] for item in agents
            if research_skill_ids.intersection(item.get("allowed_skills", []))
        }
        bindings = boundary_config.get("agent_bindings", {})
        profile = boundary_config.get("profiles", {}).get("tainted_research_reader", {})
        forbidden = {
            "shell_access": False,
            "filesystem_access": False,
            "browser_access": False,
            "arbitrary_tool_access": False,
            "connector_execution": False,
            "model_tool_calls": False,
            "write_exports": False,
            "read_local_files": False,
        }
        boundary_ok = (
            boundary_config.get("version") == 1
            and research_agents == set(bindings)
            and all(item.get("profile") == "tainted_research_reader" for item in bindings.values())
            and all(profile.get(key) == value for key, value in forbidden.items())
            and profile.get("network_access") == "research_gateway_only"
            and profile.get("allowed_capabilities") == [
                "research_gateway.search", "research_gateway.fetch"
            ]
            and isinstance(profile.get("operation_by_skill"), dict)
            and profile.get("operation_by_skill", {}).get("search_sources") == "search"
            and profile.get("operation_by_skill", {}).get("research_fetch") == "fetch"
            and all(
                operation in {"search", "fetch", "scholarly_discovery", "status_review"}
                for operation in profile.get("operation_by_skill", {}).values()
            )
        )
        add(
            "research_agent_execution_boundary",
            boundary_ok,
            f"agents={sorted(research_agents)}; shell/filesystem/browser/connectors/arbitrary_tools=disabled",
        )
    except Exception as exc:
        add("research_agent_execution_boundary", False, f"{type(exc).__name__}: {exc}")

    try:
        automation = payloads["config/scholarly_automation.json"]
        automation_ok = (
            automation.get("version") == 1
            and automation.get("job_id") == "protocol-scholarly-radar-daily-scan"
            and automation.get("runner") == "local_codex_automation"
            and automation.get("schedule", {}).get("frequency") == "daily"
            and automation.get("command", {}).get("grant_id_env") == "PROTOCOL_SCHOLARLY_GRANT_ID"
            and automation.get("safety", {}).get("paper_agents_have_no_shell_or_arbitrary_tools") is True
            and automation.get("safety", {}).get("archive_requires_explicit_user_approval") is True
            and automation.get("safety", {}).get("buzz_publication_requires_reviewed_digest") is True
        )
        add("scholarly_automation_policy", automation_ok, "daily encrypted scan; review and archive gates retained")
    except Exception as exc:
        add("scholarly_automation_policy", False, f"{type(exc).__name__}: {exc}")

    research_contract_paths = sorted((root / "schemas" / "research_ingress").glob("*.json"))
    research_contract_errors = []
    for path in research_contract_paths:
        try:
            Draft202012Validator.check_schema(_load(path))
        except Exception as exc:
            research_contract_errors.append(f"{path.name}: {exc}")
    add(
        "research_ingress_contracts",
        bool(research_contract_paths) and not research_contract_errors,
        f"{len(research_contract_paths)} contracts; errors={research_contract_errors[:5]}",
    )

    schema_paths = sorted((root / "schemas").glob("*.schema.json"))
    schema_errors = []
    for path in schema_paths:
        try:
            Draft202012Validator.check_schema(_load(path))
        except Exception as exc:
            schema_errors.append(f"{path.name}: {exc}")
    add(
        "schema_catalog",
        bool(schema_paths) and not schema_errors,
        f"{len(schema_paths)} schemas; errors={schema_errors[:5]}",
    )

    model_contract_paths = sorted((root / "schemas" / "model_outputs").glob("*.json"))
    model_contract_errors = []
    for path in model_contract_paths:
        try:
            Draft202012Validator.check_schema(_load(path))
        except Exception as exc:
            model_contract_errors.append(f"{path.name}: {exc}")
    add(
        "model_output_contracts",
        bool(model_contract_paths) and not model_contract_errors,
        f"{len(model_contract_paths)} contracts; errors={model_contract_errors[:5]}",
    )

    command_contract_paths = sorted((root / "schemas" / "commands").glob("*.json"))
    command_contract_errors = []
    for path in command_contract_paths:
        try:
            Draft202012Validator.check_schema(_load(path))
        except Exception as exc:
            command_contract_errors.append(f"{path.name}: {exc}")
    add(
        "user_command_contracts",
        bool(command_contract_paths) and not command_contract_errors,
        f"{len(command_contract_paths)} contracts; errors={command_contract_errors[:5]}",
    )

    try:
        providers_config = payloads["config/model_providers.json"]
        required_provider_keys = {
            "provider_id",
            "model_id",
            "status",
            "offline",
            "structured_output",
            "json_schema",
            "max_input_tokens",
            "max_output_tokens",
            "input_usd_per_million",
            "output_usd_per_million",
            "timeout_seconds",
            "max_retries",
            "secret_ref",
        }
        expected_top = {
            "version",
            "default_provider",
            "fallback_provider",
            "default_budget",
            "providers",
        }
        providers = providers_config["providers"]
        provider_ids = [item["provider_id"] for item in providers]
        default_budget = providers_config["default_budget"]
        budget_keys = {
            "max_input_tokens",
            "max_output_tokens",
            "max_total_tokens",
            "max_cost_usd",
            "max_attempts",
            "allow_offline_fallback",
        }
        provider_ok = (
            set(providers_config) == expected_top
            and providers_config.get("version") == 1
            and bool(providers)
            and len(provider_ids) == len(set(provider_ids))
            and all(set(item) == required_provider_keys for item in providers)
            and all(item.get("structured_output") is True for item in providers)
            and all(item.get("json_schema") is True for item in providers)
            and all(item.get("status") in {"disabled", "sandbox", "configured"} for item in providers)
            and providers_config.get("default_provider") in set(provider_ids)
            and (
                providers_config.get("fallback_provider") is None
                or providers_config.get("fallback_provider") in set(provider_ids)
            )
            and set(default_budget) == budget_keys
            and default_budget.get("allow_offline_fallback") is False
            and next(
                item for item in providers
                if item["provider_id"] == providers_config.get("default_provider")
            ).get("status") == "disabled"
        )
        add(
            "model_provider_configuration",
            provider_ok,
            f"providers={provider_ids}; default={providers_config.get('default_provider')}; "
            f"fallback={providers_config.get('fallback_provider')}",
        )
    except Exception as exc:
        providers = []
        add("model_provider_configuration", False, f"{type(exc).__name__}: {exc}")

    try:
        research_config = payloads["config/research_providers.json"]
        from .research import ResearchGateway
        ResearchGateway._validate_config(research_config)
        research_providers = research_config["providers"]
        research_ok = (
            next(item for item in research_providers if item["provider_id"] == research_config["default_provider"])["status"] == "disabled"
            and all(item["read_only"] is True for item in research_providers)
            and all(item["redirects"] is False for item in research_providers)
            and not any(item["network_access"] for item in research_providers if item["status"] == "disabled")
        )
        add(
            "research_provider_configuration",
            research_ok,
            f"providers={[item['provider_id'] for item in research_providers]}; default={research_config['default_provider']}",
        )
    except Exception as exc:
        research_providers = []
        add("research_provider_configuration", False, f"{type(exc).__name__}: {exc}")

    try:
        scholarly_config = payloads["config/scholarly_status_providers.json"]
        expected_top = {"default_provider", "providers"}
        expected_provider_keys = {
            "id", "mode", "status", "network_access", "research_provider_id",
            "base_url", "authority", "description",
        }
        scholarly_providers = scholarly_config["providers"]
        scholarly_ids = [item["id"] for item in scholarly_providers]
        research_provider_ids = {item["provider_id"] for item in research_providers}
        default_id = scholarly_config.get("default_provider")
        scholarly_ok = (
            set(scholarly_config) == expected_top
            and bool(scholarly_providers)
            and len(scholarly_ids) == len(set(scholarly_ids))
            and all(set(item) == expected_provider_keys for item in scholarly_providers)
            and all(item["mode"] in {"doi_status", "arxiv_publications"} for item in scholarly_providers)
            and all(item["status"] in {"disabled", "available"} for item in scholarly_providers)
            and all(item["research_provider_id"] in research_provider_ids for item in scholarly_providers)
            and all(
                (
                    item["mode"] == "doi_status"
                    and str(item["base_url"]).startswith("https://api.crossref.org/v1/works/")
                )
                or (
                    item["mode"] == "arxiv_publications"
                    and str(item["base_url"]).rstrip("/") == "https://export.arxiv.org/api/query"
                )
                for item in scholarly_providers
            )
            and default_id in set(scholarly_ids)
            and next(item for item in scholarly_providers if item["id"] == default_id)["status"] == "disabled"
            and all(
                item["status"] == "disabled"
                for item in scholarly_providers if item["network_access"]
            )
        )
        add(
            "scholarly_status_provider_configuration",
            scholarly_ok,
            f"providers={scholarly_ids}; default={default_id}",
        )
    except Exception as exc:
        scholarly_providers = []
        add("scholarly_status_provider_configuration", False, f"{type(exc).__name__}: {exc}")

    try:
        calendar_config = payloads["config/calendar_providers.json"]
        from .calendar_connector import CalendarGateway
        CalendarGateway._validate_config(calendar_config)
        calendar_providers = calendar_config["providers"]
        default_calendar = next(
            item for item in calendar_providers
            if item["provider_id"] == calendar_config["default_provider"]
        )
        calendar_ok = (
            default_calendar["status"] == "disabled"
            and default_calendar["network_access"] is False
            and all(item["read_only"] is True for item in calendar_providers)
            and all(item["network_access"] is False for item in calendar_providers)
            and all(item["status"] != "configured" for item in calendar_providers)
        )
        add(
            "calendar_provider_configuration",
            calendar_ok,
            f"providers={[item['provider_id'] for item in calendar_providers]}; "
            f"default={calendar_config['default_provider']}; all_source_network_disabled={calendar_ok}",
        )
    except Exception as exc:
        calendar_providers = []
        add("calendar_provider_configuration", False, f"{type(exc).__name__}: {exc}")

    try:
        from .skill_portfolio import SkillPortfolio
        portfolio = SkillPortfolio(root)
        portfolio_summary = portfolio.summary().as_dict()
        portfolio_ok = (
            portfolio_summary["audited"] == 112
            and sum(
                portfolio_summary[key]
                for key in ("implement", "merge", "retire", "defer")
            ) == portfolio_summary["audited"]
            and portfolio_summary["actionable_backlog"] == portfolio_summary["defer"]
        )
        add("skill_portfolio", portfolio_ok, str(portfolio_summary))
    except Exception as exc:
        portfolio_summary = {}
        add("skill_portfolio", False, f"{type(exc).__name__}: {exc}")

    try:
        agents = payloads["config/agents.json"]["agents"]
        skills = payloads["config/skills.json"]["skills"]
        tools = payloads["config/tools.json"]["tools"]
        grants = payloads["config/agent_grants.json"]["grants"]
        profiles = payloads["config/agent_access.json"]["profiles"]
        agent_ids = {item["id"] for item in agents}
        skill_ids = {item["id"] for item in skills}
        implemented = {item["id"] for item in skills if item.get("status") == "implemented"}
        unavailable = {item["id"] for item in skills if item.get("status") == "unavailable"}
        malformed_states = skill_ids - implemented - unavailable
        grant_skill_ids = {
            skill
            for grant in grants.values()
            for skill in grant.get("skills", [])
        }
        from .services import LifeOSServices
        missing_handlers = [
            item["id"]
            for item in skills
            if item.get("status") == "implemented"
            and not hasattr(LifeOSServices, item.get("handler", ""))
        ]
        ok = len(agent_ids) == len(agents) and len(skill_ids) == len(skills)
        ok = ok and set(grants) == agent_ids
        ok = ok and grant_skill_ids <= implemented
        ok = ok and all(agent.get("access_profile") in profiles for agent in agents)
        ok = ok and not malformed_states and not missing_handlers
        ok = ok and all(
            grant.get("action_ceiling") == next(a for a in agents if a["id"] == aid).get("action_ceiling")
            for aid, grant in grants.items()
        )
        ok = ok and all(
            set(next(a for a in agents if a["id"] == aid).get("allowed_skills", []))
            == set(grant.get("skills", []))
            for aid, grant in grants.items()
        )
        catalogs = {
            "agents": len(agents),
            "skills": len(skills),
            "implemented_skills": len(implemented),
            "unavailable_skills": len(unavailable),
            "tools": len(tools),
            "access_profiles": len(profiles),
            "schemas": len(schema_paths),
            "model_output_contracts": len(model_contract_paths),
            "user_command_contracts": len(command_contract_paths),
            "model_providers": len(providers),
            "research_providers": len(research_providers),
            "scholarly_status_providers": len(scholarly_providers),
            "calendar_providers": len(calendar_providers),
            "skill_portfolio_entries": int(portfolio_summary.get("audited", 0)),
            "research_ingress_contracts": len(research_contract_paths),
        }
        add(
            "catalog_cross_references",
            ok,
            f"{catalogs}; malformed_states={sorted(malformed_states)}; missing_handlers={missing_handlers}",
        )
    except Exception as exc:
        add("catalog_cross_references", False, f"{type(exc).__name__}: {exc}")

    return ValidationReport(
        str(root),
        all(item.status == "PASS" for item in checks),
        [asdict(item) for item in checks],
        catalogs,
    )


def validate_repository(root) -> ValidationReport:
    root = Path(root).resolve()
    base = validate_runtime_install(root)
    checks = [ValidationCheck(**item) for item in base.checks]

    def add(name, ok, detail):
        checks.append(ValidationCheck(name, "PASS" if ok else "FAIL", detail))

    required = [
        "README.md",
        "PROJECT_CHECKPOINT.md",
        "REQUIREMENTS_MATRIX.json",
        "pyproject.toml",
        "runtime/store.py",
        "runtime/migrations.py",
        "runtime/encryption.py",
        "runtime/encrypted_store.py",
        "runtime/model_provider.py",
        "config/model_providers.json",
        "runtime/research.py",
        "config/research_providers.json",
        "runtime/curriculum.py",
        "runtime/scholarly_status.py",
        "runtime/scholarly_portfolio.py",
        "runtime/scholarly_archive.py",
        "config/scholarly_status_providers.json",
        "config/scholarly_breakthrough_portfolio.json",
        "runtime/calendar_connector.py",
        "runtime/google_calendar.py",
        "runtime/skill_portfolio.py",
        "config/calendar_providers.json",
        "config/skill_portfolio.json",
        "schemas/calendar_grant.schema.json",
        "schemas/calendar_request_record.schema.json",
        "schemas/knowledge_curriculum.schema.json",
        "schemas/curriculum_node.schema.json",
        "schemas/scholarly_status_observation.schema.json",
        "schemas/scholarly_portfolio_run.schema.json",
        "schemas/scholarly_opportunity_card.schema.json",
        "schemas/scholarly_buzz_publication.schema.json",
        "schemas/scholarly_paper_archive.schema.json",
        "config/agent_execution_boundaries.json",
        "config/scholarly_automation.json",
        "runtime/command_layer.py",
        "schemas/command_receipt.schema.json",
        "schemas/consent_grant.schema.json",
        "runtime/cli.py",
        "runtime/release.py",
    ]
    missing = [rel for rel in required if not (root / rel).is_file()]
    add("required_files", not missing, "missing=" + str(missing))

    compile_errors = []
    # Validation must not dirty the source tree with __pycache__ or bytecode
    # artifacts. Compile into a disposable directory outside the repository.
    with tempfile.TemporaryDirectory(prefix="lifeos-compile-") as compile_dir:
        compiled = 0
        for directory in ["runtime", "scripts", "tools"]:
            for path in sorted((root / directory).glob("*.py")):
                try:
                    py_compile.compile(
                        str(path),
                        cfile=str(Path(compile_dir) / f"{compiled}.pyc"),
                        doraise=True,
                    )
                    compiled += 1
                except Exception as exc:
                    compile_errors.append(f"{path.relative_to(root)}: {exc}")
    add(
        "python_compile",
        not compile_errors,
        "compiled" if not compile_errors else "; ".join(compile_errors),
    )

    try:
        matrix = _load(root / "REQUIREMENTS_MATRIX.json")["requirements"]
        ids = [item["id"] for item in matrix]
        valid_status = all(
            item.get("status") in {"implemented", "validated", "deferred", "blocked"}
            for item in matrix
        )
        add(
            "requirements_matrix",
            bool(ids) and len(ids) == len(set(ids)) and valid_status,
            f"{len(ids)} requirements",
        )
    except Exception as exc:
        add("requirements_matrix", False, str(exc))

    live = []
    for path in root.rglob("*"):
        if (
            path.is_file()
            and (path.suffix in {".db", ".sqlite", ".sqlite3"} or path.name.endswith(".log"))
            and not any(part in {".pytest_cache", "build", "dist", "reports"} for part in path.parts)
        ):
            live.append(path.relative_to(root).as_posix())
    add("no_live_state_in_source", not live, "live artifacts=" + str(live))

    try:
        agents = _load(root / "config/agents.json")["agents"]
        skills = _load(root / "config/skills.json")["skills"]
        agent_files = {
            path.stem
            for path in (root / "agents").glob("*.md")
            if path.name != "COMMON_CONTRACT.md"
        }
        skill_files = {path.stem for path in (root / "skills").glob("*.md")}
        expected_agents = {item["id"] for item in agents}
        expected_skills = {item["id"] for item in skills}
        add(
            "agent_skill_documents",
            agent_files == expected_agents and skill_files == expected_skills,
            f"agent_docs={len(agent_files)}, skill_docs={len(skill_files)}",
        )
    except Exception as exc:
        add("agent_skill_documents", False, str(exc))

    failures = []
    for path in sorted((root / "policies").glob("*.json")):
        try:
            _load(path)
        except Exception as exc:
            failures.append(f"{path.name}:{exc}")
    add(
        "policies_json",
        not failures,
        f"{len(list((root / 'policies').glob('*.json')))} files; failures={failures}",
    )

    return ValidationReport(
        str(root),
        all(item.status == "PASS" for item in checks),
        [asdict(item) for item in checks],
        base.catalogs,
    )
