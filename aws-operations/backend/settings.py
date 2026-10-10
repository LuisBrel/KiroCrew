"""Which AWS account, Region and profile the read-only scan may use.

Nothing here is baked in: there is no default account, Region or profile. Each
field comes from the first source that sets it:

1. the app's settings file, ``<data dir>/config.json`` (KiroCrew's
   ``/api/apps/aws-operations/config`` reads and writes this file);
2. the environment: ``AWS_OPERATIONS_AUDIT_ACCOUNT``, ``AWS_OPERATIONS_AUDIT_REGION``,
   ``AWS_OPERATIONS_AUDIT_PROFILE``, ``AWS_OPERATIONS_EXTRA_REGIONS``,
   ``AWS_OPERATIONS_NON_PRODUCTION_ACCOUNTS`` and ``AWS_OPERATIONS_ALLOW_PRODUCTION_SCAN``.
   ``AWS_OPERATIONS_PRODUCTION_ACCOUNTS`` is merged with the file's list, never
   replaced by it, so a production label can only be added.

An unset account, Region or profile fails closed with ``ScanNotConfigured``.
An account is production unless it is listed as non-production (unknown is
production), and a production account is scanned only after the person sets
``allowProductionScan`` to true. This module reads one local file and the
environment; it never contacts AWS.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
from typing import Any, Iterable

ENV_ACCOUNT = "AWS_OPERATIONS_AUDIT_ACCOUNT"
ENV_REGION = "AWS_OPERATIONS_AUDIT_REGION"
ENV_PROFILE = "AWS_OPERATIONS_AUDIT_PROFILE"
ENV_EXTRA_REGIONS = "AWS_OPERATIONS_EXTRA_REGIONS"
ENV_PRODUCTION = "AWS_OPERATIONS_PRODUCTION_ACCOUNTS"
ENV_NON_PRODUCTION = "AWS_OPERATIONS_NON_PRODUCTION_ACCOUNTS"
ENV_ALLOW_PRODUCTION = "AWS_OPERATIONS_ALLOW_PRODUCTION_SCAN"

MAX_EXTRA_REGIONS = 8
_ACCOUNT = re.compile(r"^\d{12}$")
_REGION = re.compile(r"^[a-z]{2}(-[a-z]+)+-\d{1,2}$")
_PROFILE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.+=,@-]{0,63}$")

CONFIGURE_HINT = (
    "Configure the scanner: set auditAccount, auditRegion and auditProfile in the AWS Operations "
    "settings (data/config.json), or set AWS_OPERATIONS_AUDIT_ACCOUNT, AWS_OPERATIONS_AUDIT_REGION "
    "and AWS_OPERATIONS_AUDIT_PROFILE. There is no default account, Region or profile."
)


class ScanNotConfigured(RuntimeError):
    """The scan's account, Region or profile is unset, invalid or not approved."""


@dataclass(frozen=True)
class ScanSettings:
    account: str
    region: str
    profile: str
    extra_regions: tuple[str, ...] = ()
    production_accounts: frozenset[str] = frozenset()
    non_production_accounts: frozenset[str] = frozenset()
    allow_production_scan: bool = False

    @property
    def environment(self) -> str:
        """Unknown is production: only an explicit non-production listing says otherwise."""
        if self.account in self.production_accounts or self.account not in self.non_production_accounts:
            return "production"
        return "non-production"

    @property
    def regions(self) -> tuple[str, ...]:
        return (self.region, *self.extra_regions)


def _read_file(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {}
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    except OSError as exc:
        raise ScanNotConfigured(f"The AWS Operations settings file could not be read: {exc.strerror}") from exc
    try:
        data = json.loads(text or "{}")
    except json.JSONDecodeError as exc:
        raise ScanNotConfigured("The AWS Operations settings file is not valid JSON.") from exc
    if not isinstance(data, dict):
        raise ScanNotConfigured("The AWS Operations settings file must hold a JSON object.")
    return data


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _split(value: Any) -> list[str]:
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if str(item).strip()]
    return []


def _accounts(values: Iterable[str], field: str) -> frozenset[str]:
    accounts = set()
    for value in values:
        if not _ACCOUNT.match(value):
            raise ScanNotConfigured(f"{field} holds {value!r}, which is not a 12-digit AWS account ID.")
        accounts.add(value)
    return frozenset(accounts)


def _flag(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return isinstance(value, str) and value.strip().lower() in {"true", "1", "yes"}


def load(config_path: Path | None, environ: dict[str, str] | None = None) -> ScanSettings:
    """Resolve the scan settings or raise ``ScanNotConfigured`` naming what is missing."""
    env = os.environ if environ is None else environ
    data = _read_file(config_path)
    account = _text(data.get("auditAccount")) or _text(env.get(ENV_ACCOUNT))
    region = _text(data.get("auditRegion")) or _text(env.get(ENV_REGION))
    profile = _text(data.get("auditProfile")) or _text(env.get(ENV_PROFILE))

    missing = [name for name, value in (("account", account), ("Region", region), ("profile", profile)) if not value]
    if missing:
        raise ScanNotConfigured(f"{CONFIGURE_HINT} Missing: {', '.join(missing)}.")
    if not _ACCOUNT.match(account):
        raise ScanNotConfigured(f"auditAccount must be a 12-digit AWS account ID. {CONFIGURE_HINT}")
    if not _REGION.match(region):
        raise ScanNotConfigured(f"auditRegion {region!r} is not an AWS Region name such as eu-west-1.")
    if not _PROFILE.match(profile):
        raise ScanNotConfigured("auditProfile must be a plain AWS CLI profile name.")
    if profile.lower() == "default" or "admin" in profile.lower():
        raise ScanNotConfigured(
            "auditProfile must name a dedicated read-only profile; the default profile and administrator "
            "profiles are never used for the scan."
        )

    extra_source = data["extraRegions"] if "extraRegions" in data else env.get(ENV_EXTRA_REGIONS, "")
    extra: list[str] = []
    for item in _split(extra_source):
        if not _REGION.match(item):
            raise ScanNotConfigured(f"extraRegions holds {item!r}, which is not an AWS Region name.")
        if item != region and item not in extra:
            extra.append(item)
    if len(extra) > MAX_EXTRA_REGIONS:
        raise ScanNotConfigured(f"extraRegions lists {len(extra)} Regions; the bounded scan allows {MAX_EXTRA_REGIONS}.")

    production = _accounts(_split(data.get("productionAccounts")), "productionAccounts") | _accounts(
        _split(env.get(ENV_PRODUCTION, "")), ENV_PRODUCTION
    )
    non_production_source = (
        data["nonProductionAccounts"] if "nonProductionAccounts" in data else env.get(ENV_NON_PRODUCTION, "")
    )
    non_production = _accounts(_split(non_production_source), "nonProductionAccounts")
    allow_source = data["allowProductionScan"] if "allowProductionScan" in data else env.get(ENV_ALLOW_PRODUCTION)
    return ScanSettings(
        account=account,
        region=region,
        profile=profile,
        extra_regions=tuple(extra),
        production_accounts=production,
        non_production_accounts=non_production,
        allow_production_scan=_flag(allow_source),
    )


def require_scan_allowed(settings: ScanSettings) -> None:
    """A production (or unclassified) account needs the person's explicit opt-in."""
    if settings.environment == "production" and not settings.allow_production_scan:
        raise ScanNotConfigured(
            f"Account {settings.account} is treated as production (it is listed as production, or not listed as "
            "non-production; unknown counts as production). To scan it, confirm by setting allowProductionScan "
            "to true in the AWS Operations settings, or list it in nonProductionAccounts if it is not production. "
            "The scan stays read-only either way."
        )


def peek(config_path: Path | None, environ: dict[str, str] | None = None) -> dict[str, str | None]:
    """Best-effort display values for an empty or setup state. Never raises."""
    env = os.environ if environ is None else environ
    try:
        data = _read_file(config_path)
    except ScanNotConfigured:
        data = {}
    return {
        "account": _text(data.get("auditAccount")) or _text(env.get(ENV_ACCOUNT)) or None,
        "region": _text(data.get("auditRegion")) or _text(env.get(ENV_REGION)) or None,
        "profile": _text(data.get("auditProfile")) or _text(env.get(ENV_PROFILE)) or None,
    }
