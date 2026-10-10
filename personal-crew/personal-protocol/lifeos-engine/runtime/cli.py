"""Local LifeOS command-line interface."""
from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
from pathlib import Path

from .app import build_runtime
from .evaluation import AdversarialEvaluator
from .migrations import MigrationManager
from .paths import default_data_dir, default_db_path, default_root
from .release import create_recovery_archive, run_preflight, write_readiness
from .repository_validation import validate_repository, validate_runtime_install


def _secret(env_name, prompt="LifeOS artifact passphrase: "):
    if env_name:
        if "=" in env_name:
            raise ValueError("secret reference must be an environment-variable name")
        value = os.environ.get(env_name)
        if not value:
            raise ValueError(
                "LifeOS never accepts passphrases as command-line values; "
                "the requested environment variable is unset"
            )
        return value
    return getpass.getpass(prompt)


def parser():
    ap = argparse.ArgumentParser(prog="lifeos")
    ap.add_argument("--root", default=None)
    ap.add_argument("--db", default=None)
    ap.add_argument(
        "--storage-backend",
        default=os.environ.get("LIFEOS_STORAGE_BACKEND", "plaintext"),
        choices=["plaintext", "encrypted_memory"],
    )
    ap.add_argument(
        "--db-passphrase-env",
        default=os.environ.get("LIFEOS_DB_PASSPHRASE_ENV"),
        help="name of an environment variable, never a passphrase value",
    )
    ap.add_argument(
        "--allow-live-research-network",
        action="store_true",
        default=os.environ.get("LIFEOS_ALLOW_LIVE_RESEARCH_NETWORK") == "1",
        help="explicit deployment switch for reviewed read-only research providers",
    )
    ap.add_argument(
        "--enable-research-provider",
        dest="enabled_research_providers",
        action="append",
        default=None,
        help="explicitly activate a reviewed research provider; may be repeated",
    )
    ap.add_argument(
        "--enable-scholarly-provider",
        dest="enabled_scholarly_providers",
        action="append",
        default=None,
        help="explicitly activate a reviewed scholarly provider; may be repeated",
    )
    subparsers = ap.add_subparsers(dest="command", required=True)
    subparsers.add_parser("status")
    subparsers.add_parser("models")
    subparsers.add_parser("validate")
    scholarly = subparsers.add_parser("scholarly")
    scholarly_subparsers = scholarly.add_subparsers(dest="scholarly_command", required=True)
    scholarly_subparsers.add_parser("portfolio-status")
    portfolio_refresh = scholarly_subparsers.add_parser("portfolio-refresh")
    portfolio_refresh.add_argument("--grant-id", required=True)
    portfolio_refresh.add_argument("--provider-id", default=None)
    portfolio_refresh.add_argument("--group-id", action="append", default=None)
    portfolio_refresh.add_argument("--from-submitted-at", default=None)
    portfolio_refresh.add_argument("--until-submitted-at", default=None)
    portfolio_refresh.add_argument("--force", action="store_true")
    scheduled_scan = scholarly_subparsers.add_parser("scheduled-scan")
    scheduled_scan.add_argument(
        "--grant-id", default=os.environ.get("PROTOCOL_SCHOLARLY_GRANT_ID"),
    )
    scheduled_scan.add_argument(
        "--provider-id", default=os.environ.get("PROTOCOL_SCHOLARLY_PROVIDER_ID", "fixture_arxiv"),
    )
    scheduled_scan.add_argument("--group-id", action="append", default=None)
    scheduled_scan.add_argument("--force", action="store_true")
    scholarly_subparsers.add_parser("automation-status")
    card_review = scholarly_subparsers.add_parser("card-review")
    card_review.add_argument("card_id")
    card_review.add_argument("decision", choices=["triage", "second-look", "reproduce", "prototype", "monitor", "defer", "discard", "human-review", "publish"])
    card_review.add_argument("--note", default=None)
    card_assess = scholarly_subparsers.add_parser("card-assess")
    card_assess.add_argument("card_id")
    card_assess.add_argument("--capability-delta", required=True)
    card_assess.add_argument("--why-now", default="")
    card_assess.add_argument("--confidence", default="low", choices=["low", "medium", "high"])
    card_assess.add_argument("--scoring-json", default=None)
    card_assess.add_argument("--scientific-outcome", action="append", default=None)
    card_assess.add_argument("--business-outcome", action="append", default=None)
    card_assess.add_argument("--limitation", action="append", default=None)
    digest_publish = scholarly_subparsers.add_parser("digest-publish")
    digest_publish.add_argument("--card-id", action="append", default=None)
    digest_publish.add_argument("--title", default="Scholarly Breakthrough Digest")
    digest_publish.add_argument(
        "--confirm-reviewed-sha256",
        default=None,
        help="required for enabled external Buzz delivery; must match the exact reviewed Markdown digest hash",
    )
    paper_archive = scholarly_subparsers.add_parser("paper-archive")
    paper_archive.add_argument("card_id")
    paper_archive.add_argument("--grant-id", required=True)
    paper_archive.add_argument("--why", required=True, dest="why_archived")
    paper_archive.add_argument("--provider-id", default=None)
    scholarly_subparsers.add_parser("paper-archives")
    journal = subparsers.add_parser("journal")
    journal_subparsers = journal.add_subparsers(
        dest="journal_command", required=True
    )
    add = journal_subparsers.add_parser("add")
    add.add_argument("text")
    add.add_argument(
        "--privacy",
        default="temporary",
        choices=["temporary", "normal", "private", "restricted", "sealed"],
    )
    evaluate = subparsers.add_parser("evaluate")
    evaluate.add_argument("--case", default=None)
    migrate = subparsers.add_parser("migrate")
    migrate.add_argument("--target", type=int, default=None)
    migrate.add_argument("--backup-dir", default=None)
    secure = subparsers.add_parser("secure")
    secure_subparsers = secure.add_subparsers(dest="secure_command", required=True)
    for name in ["backup", "export"]:
        command = secure_subparsers.add_parser(name)
        command.add_argument("path")
        command.add_argument("--passphrase-env", default=None)
    restore = secure_subparsers.add_parser("restore")
    restore.add_argument("source")
    restore.add_argument("target")
    restore.add_argument("--passphrase-env", default=None)
    restore.add_argument("--overwrite", action="store_true")
    decrypt_export = secure_subparsers.add_parser("decrypt-export")
    decrypt_export.add_argument("source")
    decrypt_export.add_argument("target")
    decrypt_export.add_argument("--passphrase-env", default=None)
    decrypt_export.add_argument("--overwrite", action="store_true")
    release = subparsers.add_parser("release")
    release_subparsers = release.add_subparsers(
        dest="release_command", required=True
    )
    release_subparsers.add_parser("preflight")
    archive = release_subparsers.add_parser("recovery-archive")
    archive.add_argument("path")
    return ap


def _db_path(args, root: Path) -> Path:
    if args.db:
        return Path(args.db).expanduser().resolve()
    if args.storage_backend == "encrypted_memory":
        return default_data_dir(root) / "state" / "lifeos.db.enc"
    return default_db_path(root)


def main(argv=None):
    args = parser().parse_args(argv)
    root = default_root(args.root)
    db = _db_path(args, root)
    try:
        if args.command == "validate":
            report = (
                validate_repository(root)
                if (root / "pyproject.toml").exists()
                else validate_runtime_install(root)
            )
            print(json.dumps(report.as_dict(), ensure_ascii=False))
            return 0 if report.passed else 1
        if args.command == "evaluate":
            result = AdversarialEvaluator(root).run(args.case)
            print(json.dumps(result, ensure_ascii=False))
            return 0 if result["status"] == "PASS" else 1
        if args.command == "scholarly" and args.scholarly_command == "automation-status":
            config = json.loads(
                (root / "config" / "scholarly_automation.json").read_text(encoding="utf-8")
            )
            print(json.dumps(config, ensure_ascii=False))
            return 0
        if args.command == "release":
            if args.release_command == "preflight":
                preflight = run_preflight(root)
                path = write_readiness(root, preflight)
                payload = preflight.as_dict()
                payload["readiness_path"] = str(path)
                print(json.dumps(payload, ensure_ascii=False))
                return 0 if preflight.status == "PASS" else 1
            report = create_recovery_archive(root, args.path)
            print(json.dumps(report, ensure_ascii=False))
            return 0
        db_secret = None
        if args.storage_backend == "encrypted_memory":
            db_secret = _secret(
                args.db_passphrase_env,
                "LifeOS canonical database passphrase: ",
            )
        enabled_research_providers = args.enabled_research_providers
        if enabled_research_providers is None:
            enabled_research_providers = [
                item.strip()
                for item in os.environ.get("LIFEOS_ENABLED_RESEARCH_PROVIDERS", "").split(",")
                if item.strip()
            ]
        enabled_scholarly_providers = args.enabled_scholarly_providers
        if enabled_scholarly_providers is None:
            enabled_scholarly_providers = [
                item.strip()
                for item in os.environ.get("LIFEOS_ENABLED_SCHOLARLY_PROVIDERS", "").split(",")
                if item.strip()
            ]
        runtime = build_runtime(
            root,
            db,
            storage_backend=args.storage_backend,
            passphrase=db_secret,
            allow_live_research_network=args.allow_live_research_network,
            enabled_research_providers=enabled_research_providers,
            enabled_scholarly_providers=enabled_scholarly_providers,
        )
        try:
            if args.command == "models":
                print(json.dumps(runtime.services.model_status(), ensure_ascii=False))
                return 0
            if args.command == "scholarly":
                if args.scholarly_command == "portfolio-status":
                    print(json.dumps(runtime.services.scholarly_portfolio_status(), ensure_ascii=False))
                    return 0
                if args.scholarly_command == "portfolio-refresh":
                    result = runtime.services.refresh_scholarly_portfolio(
                        args.grant_id,
                        provider_id=args.provider_id,
                        group_ids=args.group_id,
                        force=args.force,
                        from_submitted_at=args.from_submitted_at,
                        until_submitted_at=args.until_submitted_at,
                    )
                    print(json.dumps(result, ensure_ascii=False))
                    return 0
                if args.scholarly_command == "scheduled-scan":
                    if args.storage_backend != "encrypted_memory":
                        raise ValueError(
                            "scheduled scholarly scans require --storage-backend encrypted_memory"
                        )
                    if not args.grant_id:
                        raise ValueError(
                            "scheduled scholarly scans require --grant-id or PROTOCOL_SCHOLARLY_GRANT_ID"
                        )
                    result = runtime.services.refresh_scholarly_portfolio(
                        args.grant_id,
                        provider_id=args.provider_id,
                        group_ids=args.group_id,
                        force=args.force,
                    )
                    result["publication_status"] = "human_review_required"
                    result["archive_status"] = "explicit_user_approval_required"
                    print(json.dumps(result, ensure_ascii=False))
                    return 0
                if args.scholarly_command == "card-review":
                    result = runtime.services.review_scholarly_opportunity(
                        args.card_id, args.decision, principal="user", notes=args.note,
                    )
                    print(json.dumps(result, ensure_ascii=False))
                    return 0
                if args.scholarly_command == "card-assess":
                    scoring = json.loads(args.scoring_json) if args.scoring_json else None
                    result = runtime.services.assess_scholarly_opportunity(
                        args.card_id,
                        principal="user",
                        capability_delta=args.capability_delta,
                        why_now=args.why_now,
                        confidence=args.confidence,
                        scoring=scoring,
                        scientific_outcomes=args.scientific_outcome,
                        business_outcomes=args.business_outcome,
                        limitations=args.limitation,
                    )
                    print(json.dumps(result, ensure_ascii=False))
                    return 0
                if args.scholarly_command == "paper-archive":
                    result = runtime.services.archive_scholarly_paper(
                        args.card_id,
                        principal="user",
                        why_archived=args.why_archived,
                        grant_id=args.grant_id,
                        provider_id=args.provider_id,
                    )
                    print(json.dumps(result, ensure_ascii=False))
                    return 0
                if args.scholarly_command == "paper-archives":
                    print(json.dumps(runtime.services.scholarly_paper_archives(), ensure_ascii=False))
                    return 0
                result = runtime.services.publish_scholarly_digest(
                    principal="user",
                    card_ids=args.card_id,
                    title=args.title,
                    external_approval_sha256=args.confirm_reviewed_sha256,
                )
                print(json.dumps(result, ensure_ascii=False))
                return 0
            if args.command == "status":
                data = runtime.services.system_health()
                if hasattr(runtime.store, "storage_status"):
                    data["storage"] = runtime.store.storage_status()
                else:
                    data["storage"] = {
                        "backend": "plaintext",
                        "encrypted_at_rest": False,
                        "path": str(runtime.store.path),
                    }
                data.update(
                    {
                        "agents": len(
                            json.loads(
                                (root / "config/agents.json").read_text()
                            )["agents"]
                        ),
                        "skills": len(
                            json.loads(
                                (root / "config/skills.json").read_text()
                            )["skills"]
                        ),
                        "schemas": len(
                            list((root / "schemas").glob("*.schema.json"))
                        ),
                    }
                )
                print(json.dumps(data, ensure_ascii=False))
                return 0
            if args.command == "journal":
                print(
                    json.dumps(
                        runtime.services.journal_add(args.text, privacy=args.privacy),
                        ensure_ascii=False,
                    )
                )
                return 0
            if args.command == "migrate":
                print(
                    json.dumps(
                        MigrationManager(runtime.store, root).migrate(
                            target=args.target, backup_dir=args.backup_dir
                        ),
                        ensure_ascii=False,
                    )
                )
                return 0
            if args.command == "secure":
                secret = _secret(args.passphrase_env)
                if args.secure_command == "backup":
                    result = runtime.services.backup_state_encrypted(
                        args.path, secret, principal="user"
                    )
                elif args.secure_command == "export":
                    result = runtime.services.export_state_encrypted(
                        args.path, secret, principal="user"
                    )
                elif args.secure_command == "restore":
                    result = runtime.services.restore_state_encrypted(
                        args.source,
                        args.target,
                        secret,
                        principal="user",
                        overwrite=args.overwrite,
                    )
                else:
                    result = runtime.services.decrypt_state_export(
                        args.source,
                        args.target,
                        secret,
                        principal="user",
                        overwrite=args.overwrite,
                    )
                print(json.dumps(result, ensure_ascii=False))
                return 0
        finally:
            runtime.close()
    except Exception as exc:
        print(
            json.dumps(
                {
                    "status": "ERROR",
                    "error": type(exc).__name__,
                    "message": str(exc),
                },
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 2


def entrypoint():
    raise SystemExit(main())


if __name__ == "__main__":
    entrypoint()
