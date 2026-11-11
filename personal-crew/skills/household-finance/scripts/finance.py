#!/usr/bin/env python3
"""Private local finance and energy ledger CLI.

Deterministic commands are offline. ``review-local`` uses only the fixed IPv4
loopback oMLX route and returns a value-free receipt plus a private artifact.
Nothing here reads credentials, makes a payment or contacts the internet.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

# The CLIs import modules that use `datetime.UTC` and 3.11+ typing. macOS
# /usr/bin/python3 is 3.9, so a fallback needs a clear message, not a traceback.
if sys.version_info < (3, 11):
    sys.stderr.write(
        "ERROR: %s needs Python 3.11 or newer (found %d.%d). Run it with "
        "\"${KIROCREW_RUNTIME_PYTHON:-python3}\" from a KiroCrew session.\n"
        % ("finance.py", sys.version_info[0], sys.version_info[1])
    )
    raise SystemExit(2)

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import local_explainer
from financebook import (
    artifact,
    core,
    energy,
    ocr,
    pepe,
    risk,
    watch,
)


def emit(value) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="finance.py", description=__doc__)
    ap.add_argument("--data-dir", help="private finance data directory")
    sub = ap.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="create the private finance ledger")
    init.add_argument("--currency", default="EUR")

    imp = sub.add_parser("import", help="import a JSON ledger fragment")
    imp.add_argument("--file", required=True)
    imp.add_argument("--keep-source", action="store_true")

    preview_imp = sub.add_parser(
        "preview-import",
        help="validate a JSON import and write a private reviewable preview",
    )
    preview_imp.add_argument("--file", required=True)

    preview_pepe = sub.add_parser(
        "preview-pepe",
        help="normalize a private Pepe read-only API baseline into an import preview",
    )
    preview_pepe.add_argument("--file", required=True)
    preview_pepe.add_argument(
        "--with-ocr",
        action="store_true",
        help="enrich matching API rows from private local OCR drafts",
    )

    preview_csv = sub.add_parser(
        "preview-csv",
        help="validate CSV and write a private reviewable import preview",
    )
    preview_csv.add_argument(
        "--kind", required=True, choices=("usage", "bills", "expenses")
    )
    preview_csv.add_argument("--file", required=True)
    preview_csv.add_argument("--provider-id", default="")
    preview_csv.add_argument("--currency", default="")

    promote_imp = sub.add_parser(
        "promote-import",
        help="apply a reviewed private import preview",
    )
    promote_imp.add_argument("preview_id")
    promote_imp.add_argument(
        "--confirm-promote",
        action="store_true",
        help="execution latch after the private preview was reviewed",
    )

    csv_imp = sub.add_parser(
        "import-csv", help="import usage, bills or expenses from CSV"
    )
    csv_imp.add_argument(
        "--kind", required=True, choices=("usage", "bills", "expenses")
    )
    csv_imp.add_argument("--file", required=True)
    csv_imp.add_argument("--provider-id", default="")
    csv_imp.add_argument("--currency", default="")

    attach = sub.add_parser(
        "attach",
        help="store a private bill, contract, consumption export or provider reply",
    )
    attach.add_argument("--file", required=True)
    attach.add_argument("--label", required=True)
    attach.add_argument(
        "--kind",
        default="bill",
        choices=(
            "bill",
            "consumption",
            "contract",
            "payment-plan",
            "dispute-response",
            "other",
        ),
    )

    scan = sub.add_parser(
        "ocr",
        help="extract a local PDF/image into a private reviewable draft",
    )
    scan.add_argument("--file", required=True)
    scan.add_argument("--provider-id", default="")
    scan.add_argument("--page-limit", type=int, default=60)
    scan.add_argument(
        "--confirm-sensitive",
        action="store_true",
        help="confirm the owner approved storing this exact source privately",
    )

    promote_draft = sub.add_parser(
        "promote-draft",
        help="import a reviewed private OCR draft",
    )
    promote_draft.add_argument("draft_id")
    promote_draft.add_argument(
        "--confirm-import",
        action="store_true",
        help="execution latch after the private draft was reviewed",
    )
    attach.add_argument("--provider-id", default="")
    attach.add_argument("--period-start", default="")
    attach.add_argument("--period-end", default="")
    attach.add_argument(
        "--confirm-sensitive",
        action="store_true",
        help="confirm the owner approved storing this raw file after it was reviewed",
    )

    analyze = sub.add_parser("analyze", help="calculate and version a finance review")
    analyze.add_argument(
        "--as-of", help="ISO timestamp for deterministic tests or backfills"
    )

    review = sub.add_parser(
        "review-local",
        help="calculate and explain the review only on the pinned loopback model",
    )
    review.add_argument(
        "--as-of", help="ISO timestamp for deterministic tests or backfills"
    )
    review.add_argument("--language", choices=("en", "es"), default="en")
    review.add_argument("--timeout", type=float, default=180.0)

    sub.add_parser("status", help="show ledger counts and recent artifacts")

    dashboard = sub.add_parser(
        "artifact",
        help="render the stable private HTML finance dashboard",
    )
    dashboard.add_argument("--as-of", help="ISO timestamp for deterministic refresh")

    sub.add_parser(
        "publish-artifact",
        help="update the stable owner-only KiroCrew HTML artifact",
    )

    sub.add_parser(
        "risk-policy",
        help="show the fail-closed high-risk action boundary",
    )

    watch_install = sub.add_parser(
        "watch-install",
        help="validate and install a disabled finance watcher config",
    )
    watch_install.add_argument("--file", required=True)
    watch_install.add_argument("--replace", action="store_true")

    sub.add_parser(
        "watch-check",
        help="preview configured thresholds without delivering or logging values",
    )

    show = sub.add_parser("show", help="read one versioned financial artifact")
    show.add_argument("artifact")

    dispute = sub.add_parser(
        "energy-dispute", help="create a versioned Spanish electricity dispute packet"
    )
    dispute.add_argument(
        "--input", help="optional JSON facts/observations for the packet"
    )
    dispute.add_argument("--as-of", help="ISO timestamp for deterministic tests")
    return ap


def _find_artifact(root: Path, artifact: str) -> Path:
    if "/" in artifact or "\\" in artifact or artifact.startswith("."):
        raise core.FinanceError("artifact must be a bare id or filename")
    candidates = []
    for directory in (root / "artifacts", root / "disputes"):
        if not directory.is_dir():
            continue
        for suffix in (".json", ".md"):
            candidate = directory / (
                artifact if artifact.endswith(suffix) else artifact + suffix
            )
            if candidate.is_file():
                candidates.append(candidate)
    if len(candidates) != 1:
        raise core.FinanceError("artifact not found or ambiguous")
    return candidates[0]


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    root = Path(args.data_dir).expanduser() if args.data_dir else None
    try:
        if args.command == "init":
            ledger = core.init_ledger(root, args.currency)
            emit(
                {
                    "ok": True,
                    "ledger": "$DATA/finance/ledger.json",
                    "schema": ledger["schema"],
                    "currency": ledger["currency"],
                }
            )
            return 0
        if args.command == "import":
            emit(core.import_bundle(root, args.file, keep_source=args.keep_source))
            return 0
        if args.command == "preview-import":
            emit(core.create_import_preview(root, args.file))
            return 0
        if args.command == "preview-pepe":
            emit(
                pepe.preview_file(
                    root,
                    args.file,
                    with_ocr=args.with_ocr,
                )
            )
            return 0
        if args.command == "preview-csv":
            emit(
                core.create_csv_preview(
                    root,
                    args.file,
                    kind=args.kind,
                    provider_id=args.provider_id,
                    currency=args.currency,
                )
            )
            return 0
        if args.command == "promote-import":
            emit(
                core.promote_import_preview(
                    root,
                    args.preview_id,
                    confirm=args.confirm_promote,
                )
            )
            return 0
        if args.command == "import-csv":
            emit(
                core.import_csv(
                    root,
                    args.file,
                    kind=args.kind,
                    provider_id=args.provider_id,
                    currency=args.currency,
                )
            )
            return 0
        if args.command == "attach":
            emit(
                core.attach_document(
                    root,
                    args.file,
                    label=args.label,
                    kind=args.kind,
                    provider_id=args.provider_id,
                    period_start=args.period_start,
                    period_end=args.period_end,
                    confirm_sensitive=args.confirm_sensitive,
                )
            )
            return 0
        if args.command == "ocr":
            emit(
                ocr.scan_document(
                    root,
                    args.file,
                    confirm_sensitive=args.confirm_sensitive,
                    provider_id=args.provider_id,
                    page_limit=args.page_limit,
                )
            )
            return 0
        if args.command == "promote-draft":
            emit(
                ocr.promote_draft(
                    root,
                    args.draft_id,
                    confirm_import=args.confirm_import,
                )
            )
            return 0
        if args.command == "analyze":
            ledger = core.load_ledger(root)
            as_of = (
                datetime.fromisoformat(args.as_of.replace("Z", "+00:00"))
                if args.as_of
                else None
            )
            result = core.analyze(ledger, as_of=as_of)
            emit(core.write_analysis(root, result))
            return 0
        if args.command == "review-local":
            as_of = (
                datetime.fromisoformat(args.as_of.replace("Z", "+00:00"))
                if args.as_of
                else None
            )
            emit(
                local_explainer.review(
                    root,
                    as_of=as_of,
                    language=args.language,
                    timeout=args.timeout,
                )
            )
            return 0
        if args.command == "status":
            emit(core.ledger_status(root))
            return 0
        if args.command == "artifact":
            as_of = (
                datetime.fromisoformat(args.as_of.replace("Z", "+00:00"))
                if args.as_of
                else None
            )
            emit(artifact.refresh(root, as_of=as_of))
            return 0
        if args.command == "publish-artifact":
            emit(artifact.publish(root))
            return 0
        if args.command == "risk-policy":
            emit(risk.policy())
            return 0
        if args.command == "watch-install":
            emit(watch.install_config(root, args.file, replace=args.replace))
            return 0
        if args.command == "watch-check":
            result = watch.check(root, preview=True)
            pending = result.pop("pending", [])
            result["pending_count"] = len(pending)
            result["event_kinds"] = sorted(
                {str(row.get("kind") or "unknown") for row in pending}
            )
            emit(result)
            return 0
        if args.command == "show":
            artifact_file = _find_artifact(core.data_root(root), args.artifact)
            if artifact_file.suffix == ".json":
                emit(json.loads(artifact_file.read_text(encoding="utf-8")))
            else:
                sys.stdout.write(artifact_file.read_text(encoding="utf-8"))
            return 0
        if args.command == "energy-dispute":
            as_of = (
                datetime.fromisoformat(args.as_of.replace("Z", "+00:00"))
                if args.as_of
                else None
            )
            emit(energy.create_dispute(root, source=args.input, as_of=as_of))
            return 0
    except (
        core.FinanceError,
        energy.DisputeError,
        local_explainer.LocalModelError,
        OSError,
    ) as exc:
        emit({"ok": False, "error": str(exc)})
        return 2
    emit({"ok": False, "error": "unsupported command"})
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
