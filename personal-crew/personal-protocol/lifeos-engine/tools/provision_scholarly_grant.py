#!/usr/bin/env python3
"""Create or reuse the bounded Source Verifier grant for scholarly scans.

The database passphrase must be injected through ``LIFEOS_DB_PASSPHRASE`` by
the deployment secret manager.  This command never accepts a passphrase or a
grant ID as a value on the command line.  It only prints the resulting grant
ID, which the operator may enroll separately in the deployment secret manager.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from runtime.app import RuntimeConfigurationError, build_runtime
from runtime.paths import default_data_dir


PROVIDERS = ["https_pdf_readonly", "https_readonly"]
DOMAINS = ["arxiv.org", "export.arxiv.org"]
GRANT_BUDGET = {
    "max_requests_total": 100,
    "max_requests_per_minute": 10,
    "max_response_bytes": 26_214_400,
    "max_cost_usd": 0.0,
    "cache_ttl_seconds": 86_400,
    "max_stale_seconds": 604_800,
    "allow_offline_fallback": False,
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create or reuse the encrypted, arXiv-only scholarly grant."
    )
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument(
        "--db",
        default=str(default_data_dir(ROOT) / "state" / "lifeos.db.enc"),
        help="encrypted database path; never a passphrase value",
    )
    parser.add_argument(
        "--confirm-source-verifier-grant",
        action="store_true",
        help="required explicit confirmation for creating/reusing this grant",
    )
    return parser


def provision(root: Path, db: Path, *, confirmed: bool) -> str:
    if not confirmed:
        raise SystemExit(
            "refusing grant provisioning: pass --confirm-source-verifier-grant"
        )
    with build_runtime(
        root,
        db,
        storage_backend="encrypted_memory",
        passphrase_env="LIFEOS_DB_PASSPHRASE",
    ) as runtime:
        now = datetime.now(timezone.utc)
        for row in runtime.store.query(
            ["research_grant"],
            max_sensitivity="private",
            privacy_modes=("private",),
            limit=1000,
        ):
            payload = row["payload"]
            expires_at = payload.get("expires_at")
            if (
                payload.get("grantee") == "source_verifier"
                and payload.get("status") == "active"
                and sorted(payload.get("provider_ids", [])) == sorted(PROVIDERS)
                and sorted(payload.get("allowed_domains", [])) == sorted(DOMAINS)
                and all(payload.get(key) == value for key, value in GRANT_BUDGET.items())
                and (not expires_at or str(expires_at) > now.isoformat())
            ):
                return str(row["id"])

        return runtime.services.create_research_grant(
            "source_verifier",
            PROVIDERS,
            DOMAINS,
            principal="user",
            actor="user",
            expires_at=(now + timedelta(days=90)).isoformat(),
            **GRANT_BUDGET,
        )


def main() -> int:
    args = _parser().parse_args()
    try:
        grant_id = provision(
            Path(args.root).expanduser().resolve(),
            Path(args.db).expanduser().resolve(),
            confirmed=args.confirm_source_verifier_grant,
        )
    except RuntimeConfigurationError as exc:
        raise SystemExit(f"refusing grant provisioning: {exc}") from None
    print(grant_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
