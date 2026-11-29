#!/usr/bin/env python3
"""Validate every configured course content contract and emit one aggregate report."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.gen_utils import get_assets_dir, get_output_dir
from tools.validate_study_package import validate


def _provenance_status(course_dir: Path, package: dict, manifest: Path) -> dict:
    """Report whether a contract can be rebuilt from sources shipped locally.

    Structural validity and source reproducibility are deliberately separate.  A
    user-supplied contract may be useful and schema-valid even when its original
    proprietary coursebook is not redistributed in this repository.
    """
    generated = [str(item) for item in package.get("meta", {}).get("generated_from", [])]
    local = []
    web_references = []
    for source in generated:
        if source.startswith(("https://", "http://")):
            try:
                is_web_reference = bool(urlsplit(source).hostname)
            except ValueError:
                is_web_reference = False
            if is_web_reference:
                web_references.append(source)
                continue
        local.append(source)
    missing = [relative for relative in local if not (course_dir / relative).exists()]
    if manifest.is_file():
        status = "intake_manifest"
        grounded = True
    elif local and not missing:
        status = "local_sources_complete"
        grounded = True
    else:
        status = "contract_only"
        grounded = False
    return {
        "provenance_status": status,
        "reproducibly_grounded": grounded,
        "generated_source_count": len(generated),
        "web_source_references": web_references,
        "missing_generated_sources": missing,
    }


def audit_course(course_dir: Path) -> dict:
    slug = course_dir.name
    package_path = course_dir / "study_package.json"
    if not package_path.is_file():
        return {
            "slug": slug,
            "status": "missing_contract",
            "valid": False,
            "errors": [f"Missing {package_path.relative_to(ROOT)}"],
            "warnings": [],
            "stats": {},
        }
    try:
        package = json.loads(package_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {
            "slug": slug,
            "status": "invalid_json",
            "valid": False,
            "errors": [str(exc)],
            "warnings": [],
            "stats": {},
        }
    assets = Path(get_assets_dir(slug))
    output_dir = Path(get_output_dir(slug))
    manifest = assets / "intake" / "manifest.json"
    figure_bases = [course_dir, output_dir, assets, assets / "figures", course_dir / "figures"]
    result = validate(
        package,
        course_dir=course_dir,
        manifest_path=manifest if manifest.is_file() else None,
        figure_base_dirs=figure_bases,
        portable_visuals=True,
    )
    provenance = _provenance_status(course_dir, package, manifest)
    warnings = list(result.get("warnings", []))
    if not provenance["reproducibly_grounded"]:
        warnings.append(
            "Contract is structurally valid. Source-reproducible regeneration "
            "requires a local source set or an intake manifest."
        )
    result = {**result, "warnings": warnings}
    return {
        "slug": slug,
        "course_name": package.get("meta", {}).get("course_name", slug),
        "course_type": package.get("meta", {}).get("course_type"),
        "status": "valid" if result["valid"] else "invalid",
        **provenance,
        **result,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-root", type=Path, default=ROOT / "input")
    parser.add_argument("--report", type=Path)
    parser.add_argument(
        "--include-missing",
        action="store_true",
        help="Treat course folders without study_package.json as audited failures. By default they are reported as pending synthesis.",
    )
    parser.add_argument("--json", action="store_true", help="Print the full JSON report")
    args = parser.parse_args()

    input_root = args.input_root.expanduser().resolve()
    if not input_root.is_dir():
        print(f"Input root not found: {input_root}", file=sys.stderr)
        return 2

    results = []
    pending = []
    for course_dir in sorted(p for p in input_root.iterdir() if p.is_dir()):
        if not (course_dir / "study_package.json").is_file() and not args.include_missing:
            pending.append(course_dir.name)
            continue
        results.append(audit_course(course_dir))

    valid = sum(1 for row in results if row["valid"])
    invalid = sum(1 for row in results if not row["valid"])
    warnings = sum(len(row.get("warnings", [])) for row in results)
    grounded = sum(1 for row in results if row.get("reproducibly_grounded"))
    contract_only = sum(1 for row in results if row.get("provenance_status") == "contract_only")
    report = {
        "schema_version": "1.1",
        "input_root": str(input_root),
        "summary": {
            "audited": len(results),
            "valid": valid,
            "invalid": invalid,
            "structurally_valid": valid,
            "reproducibly_grounded": grounded,
            "contract_only": contract_only,
            "warnings": warnings,
            "pending_synthesis": len(pending),
        },
        "pending_synthesis": pending,
        "courses": results,
    }

    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    if args.report:
        report_path = args.report.expanduser().resolve()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(rendered + "\n", encoding="utf-8")
    if args.json:
        print(rendered)
    else:
        print(
            f"Course contracts: {valid}/{len(results)} structurally valid; "
            f"{grounded}/{len(results)} source-reproducible; {invalid} invalid; "
            f"{warnings} warnings; {len(pending)} pending synthesis."
        )
        for row in results:
            state = "PASS" if row["valid"] else "FAIL"
            print(
                f"  {state:<4} {row['slug']:<24} "
                f"provenance={row.get('provenance_status', 'unknown'):<22} "
                f"errors={len(row.get('errors', [])):<3} warnings={len(row.get('warnings', []))}"
            )
        for slug in pending:
            print(f"  WAIT {slug:<24} content contract not yet authored")
    return 0 if invalid == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
