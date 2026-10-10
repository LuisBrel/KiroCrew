"""Free-plan-safe, read-only AWS posture scan for the Attention panel.

The scanner has two deliberately narrow trust boundaries:

* it runs only through the profile named in the app's settings (``settings.py``;
  there is no default account, Region or profile) and only when STS proves that
  profile is an assumed role for the configured account;
* every AWS CLI operation is present in ``_READ_OPERATIONS``.  Adding a write
  verb cannot accidentally turn the daily scan into an account mutation.

It never calls Cost Explorer, S3 object or data APIs, CloudWatch Logs Insights,
or an API that enables a security service.  Results are an operational signal,
not a claim that every AWS configuration is secure.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from typing import Any

try:
    from . import settings as scan_settings
except ImportError:  # run as a script from the backend directory
    import settings as scan_settings  # type: ignore[no-redef]

_CACHE_TTL_SECONDS = 24 * 60 * 60
APP_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("AWS_OPERATIONS_DATA_DIR") or APP_ROOT / "data")
CACHE_PATH = DATA_DIR / "last-report.json"
CONFIG_PATH = DATA_DIR / "config.json"
# Bounds that keep one scan short: the per-bucket and per-service loops stop here
# and the report says so, rather than running for an unbounded time.
MAX_BUCKETS = 50
MAX_ECS_CLUSTERS = 20
MAX_ANALYZER_FINDINGS = 50
_cache_lock = threading.RLock()

# Ambient credential sources the scanner must never use. An explicit --profile
# already outranks most of them in the AWS CLI; removing them makes "only the
# configured audit profile" a property of the subprocess environment instead of
# a consequence of CLI precedence rules.
_STRIPPED_ENV = frozenset(
    {
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_SESSION_TOKEN",
        "AWS_SECURITY_TOKEN",
        "AWS_PROFILE",
        "AWS_DEFAULT_PROFILE",
        "AWS_CONTAINER_CREDENTIALS_RELATIVE_URI",
        "AWS_CONTAINER_CREDENTIALS_FULL_URI",
        "AWS_CONTAINER_AUTHORIZATION_TOKEN",
        "AWS_CONTAINER_AUTHORIZATION_TOKEN_FILE",
        "AWS_WEB_IDENTITY_TOKEN_FILE",
        "AWS_ROLE_ARN",
        "AWS_ROLE_SESSION_NAME",
    }
)

# An explicit allowlist is safer than trying to recognize every possible AWS
# write verb.  These calls read control-plane metadata only.
_READ_OPERATIONS: dict[str, frozenset[str]] = {
    "iam": frozenset(
        {"get-account-summary", "get-account-password-policy", "list-users", "list-access-keys"}
    ),
    "freetier": frozenset({"get-account-plan-state"}),
    "budgets": frozenset(
        {
            "describe-budgets",
            "describe-notifications-for-budget",
            "describe-subscribers-for-notification",
        }
    ),
    "s3control": frozenset({"get-public-access-block"}),
    # Bucket control-plane metadata only; no object is listed or read.
    "s3api": frozenset({"list-buckets", "get-bucket-policy-status", "get-public-access-block"}),
    "ec2": frozenset(
        {
            "get-ebs-encryption-by-default",
            "get-snapshot-block-public-access-state",
            "get-instance-metadata-defaults",
            "describe-instances",
            "describe-security-groups",
        }
    ),
    "apigateway": frozenset({"get-rest-apis", "get-resources", "get-stages", "get-export"}),
    "apigatewayv2": frozenset({"get-apis", "get-routes", "get-stages", "export-api"}),
    "lambda": frozenset({"list-functions", "list-function-url-configs"}),
    "ecs": frozenset({"list-clusters", "list-services", "describe-services"}),
    "elbv2": frozenset({"describe-load-balancers"}),
    "elb": frozenset({"describe-load-balancers"}),
    "rds": frozenset({"describe-db-instances", "describe-db-clusters"}),
    "redshift": frozenset({"describe-clusters"}),
    "eks": frozenset({"list-clusters", "describe-cluster"}),
    "opensearch": frozenset({"list-domain-names", "describe-domain"}),
    "cloudfront": frozenset({"list-distributions"}),
    "cloudformation": frozenset({"describe-stacks"}),
    "cloudtrail": frozenset({"describe-trails", "get-trail-status", "lookup-events"}),
    "guardduty": frozenset({"list-detectors"}),
    "securityhub": frozenset({"describe-hub"}),
    "inspector2": frozenset({"batch-get-account-status"}),
    "configservice": frozenset({"describe-configuration-recorders"}),
    "accessanalyzer": frozenset({"list-analyzers", "list-findings-v2"}),
}

# list-functions returns each function's environment variables. This query keeps
# them inside the AWS CLI process, so they never reach the backend's memory.
_LAMBDA_NAMES_QUERY = "{Functions: Functions[].{FunctionName: FunctionName}}"
# describe-stacks returns Outputs and Parameters, which can hold values; only the
# posture fields are kept.
_STACK_POSTURE_QUERY = (
    "{Stacks: Stacks[].{StackName: StackName, StackStatus: StackStatus, "
    "EnableTerminationProtection: EnableTerminationProtection, ParentId: ParentId}}"
)


class AuditProfileRequired(RuntimeError):
    """The dedicated temporary-credential profile is absent or unsafe."""


def _aws_binary() -> str:
    binary = shutil.which("aws")
    if not binary and sys.platform == "darwin":
        # Packaged macOS backends may inherit launchd's restricted PATH rather
        # than the owner's shell PATH. Search only standard Homebrew locations.
        binary = shutil.which("aws", path="/opt/homebrew/bin:/usr/local/bin")
    if not binary:
        raise AuditProfileRequired("AWS CLI is not installed or is not available on PATH")
    return binary


def _audit_env() -> dict[str, str]:
    """Subprocess environment that refuses file, ambient and instance credentials."""
    env = {key: value for key, value in os.environ.items() if key not in _STRIPPED_ENV}
    # os.devnull is "/dev/null" on macOS/Linux and "nul" on Windows.
    env["AWS_SHARED_CREDENTIALS_FILE"] = os.devnull
    env["AWS_EC2_METADATA_DISABLED"] = "true"
    return env


def _run_aws(
    command: list[str], profile: str, timeout: int = 30, region: str | None = None
) -> tuple[int, str, str]:
    """Run one bounded AWS CLI command without accepting file-based credentials."""
    env = _audit_env()
    if region:
        env["AWS_DEFAULT_REGION"] = region
    try:
        result = subprocess.run(
            [_aws_binary(), *command, "--profile", profile],
            capture_output=True,
            check=False,
            env=env,
            stdin=subprocess.DEVNULL,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return 124, "", "AWS CLI request timed out"
    return result.returncode, result.stdout, result.stderr


def _iso_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _parse_time(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError, AttributeError):
        return None


def _safe_name(value: Any, *, fallback: str = "AWS resource") -> str:
    """Keep display names bounded and free of control characters."""
    cleaned = "".join(ch for ch in str(value or "") if ch.isprintable()).strip()
    return cleaned[:100] or fallback


_KEY_ID = re.compile(r"^(AKIA|ASIA)[A-Z0-9]{16}$")


def _mask_key_id(value: str) -> str:
    """Show an access-key ID by prefix and last four only; it is an identifier,
    not a secret, but it has no place in a stored report."""
    return value[:4] + "..." + value[-4:] if _KEY_ID.match(value) else value


def _disabled_error(stderr: str) -> bool:
    lower = stderr.lower()
    return any(
        token in lower
        for token in (
            "invalidaccessexception",
            "subscriptionrequiredexception",
            "optinrequired",
            "resourcenotfoundexception",
            "nosuchentity",
            "nosuchpublicaccessblockconfiguration",
            "nosuchbucketpolicy",
            "not subscribed",
            "needs a subscription",
            "is not enabled",
            "has not enabled",
        )
    )


_HTTP_METHODS = frozenset(
    {"get", "put", "post", "delete", "options", "head", "patch", "trace", "x-amazon-apigateway-any-method"}
)


def _authenticating(schemes: dict[str, Any], requirement: dict[str, Any]) -> bool:
    """True when one security alternative names a real authorizer.

    API Gateway exports an IAM, Cognito or Lambda authorizer as a scheme with
    ``x-amazon-apigateway-authtype`` or ``x-amazon-apigateway-authorizer``, and a
    JWT authorizer as ``oauth2``/``openIdConnect``. A plain ``apiKey`` scheme
    (``x-api-key``) identifies a caller but does not authenticate one, and a
    name with no defined scheme (``NONE``) proves nothing, so neither counts.
    """
    for name in requirement:
        scheme = schemes.get(name)
        if not isinstance(scheme, dict):
            continue
        if scheme.get("x-amazon-apigateway-authtype") or scheme.get("x-amazon-apigateway-authorizer"):
            return True
        if str(scheme.get("type", "")).lower() in {"oauth2", "openidconnect"}:
            return True
    return False


def _unauthenticated_operations(document: dict[str, Any]) -> list[tuple[str, str, bool]]:
    """Return (method, path, is_mock_preflight) for every operation with no auth.

    OpenAPI ``security`` is a list of alternatives, so one empty alternative
    (``{}``) makes the operation anonymous. An operation with no requirement of
    its own inherits the document's; with neither it is unauthenticated.
    An API key alone is not authentication (see ``_authenticating``).
    """
    root = document.get("security")
    components = document.get("components")
    schemes = components.get("securitySchemes") if isinstance(components, dict) else None
    schemes = schemes if isinstance(schemes, dict) else {}
    paths = document.get("paths")
    found: list[tuple[str, str, bool]] = []
    if not isinstance(paths, dict):
        return found
    for path, item in paths.items():
        if not isinstance(item, dict):
            continue
        for method, operation in item.items():
            key = str(method).lower()
            if key not in _HTTP_METHODS or not isinstance(operation, dict):
                continue
            security = operation.get("security", root)
            if isinstance(security, list) and security and all(
                isinstance(rule, dict) and _authenticating(schemes, rule) for rule in security
            ):
                continue
            integration = operation.get("x-amazon-apigateway-integration")
            mock = isinstance(integration, dict) and str(integration.get("type", "")).lower() == "mock"
            label = "ANY" if key == "x-amazon-apigateway-any-method" else key.upper()
            found.append((label, _safe_name(path, fallback="/"), key == "options" and mock))
    return found


class _Scan:
    def __init__(self, account: str, profile: str, region: str) -> None:
        self.account = account
        self.profile = profile
        self.region = region
        self.findings: list[dict[str, Any]] = []
        self.inventory: dict[str, int] = {}
        self.coverage: dict[str, str] = {}
        self.plan: dict[str, Any] | None = None
        self.budgets: list[dict[str, Any]] = []
        self.access_keys: list[dict[str, Any]] = []
        self.recent_events: list[dict[str, Any]] = []
        self._unavailable: set[str] = set()
        self.truncated: list[str] = []
        # None until scan_guardrails reads it; bucket-level checks only matter
        # when the account-level block is not already complete.
        self.account_public_block_complete: bool | None = None

    def finding(
        self,
        finding_id: str,
        severity: str,
        service: str,
        title: str,
        detail: str,
        resource: str = "",
    ) -> None:
        self.findings.append(
            {
                "id": finding_id,
                "severity": severity,
                "service": service,
                "title": title,
                "detail": detail,
                "resource": _safe_name(resource, fallback="") if resource else "",
            }
        )

    def read(
        self,
        service: str,
        operation: str,
        *args: str,
        disabled_is_empty: bool = False,
        empty_status: str = "disabled",
        region: str | None = None,
    ) -> dict[str, Any] | None:
        if operation not in _READ_OPERATIONS.get(service, frozenset()):
            raise RuntimeError(f"AWS audit operation is not read-allowlisted: {service} {operation}")
        command = [
            service,
            operation,
            *args,
            "--region",
            region or self.region,
            "--output",
            "json",
            "--no-cli-pager",
        ]
        rc, stdout, stderr = _run_aws(command, self.profile, 30)
        if rc != 0:
            if disabled_is_empty and _disabled_error(stderr):
                if self.coverage.get(service) != "unavailable":
                    self.coverage[service] = empty_status
                return {}
            self._unavailable.add(service)
            self.coverage[service] = "unavailable"
            return None
        try:
            payload = json.loads(stdout or "{}")
        except json.JSONDecodeError:
            self._unavailable.add(service)
            self.coverage[service] = "unavailable"
            return None
        self.coverage.setdefault(service, "checked")
        return payload if isinstance(payload, dict) else {}

    def scan_iam(self) -> None:
        summary = self.read("iam", "get-account-summary")
        if summary is not None:
            values = summary.get("SummaryMap", {})
            if int(values.get("AccountMFAEnabled", 0) or 0) != 1:
                self.finding(
                    "root_mfa_missing", "critical", "IAM", "Root MFA is not enabled",
                    "Enable phishing-resistant MFA for the root user and keep root credentials offline.",
                )
            if int(values.get("AccountAccessKeysPresent", 0) or 0) > 0:
                self.finding(
                    "root_access_key_present", "critical", "IAM", "Root access key exists",
                    "Remove root access keys after confirming they are unused; use temporary role sessions instead.",
                )

        policy = self.read(
            "iam", "get-account-password-policy", disabled_is_empty=True, empty_status="checked"
        )
        if policy == {}:
            self.finding(
                "password_policy_missing", "medium", "IAM", "No IAM password policy",
                "Add a strong password policy if IAM users can sign in to the console.",
            )

        users = self.read("iam", "list-users")
        rows = users.get("Users", []) if users else []
        self.inventory["iamUsers"] = len(rows)
        now = datetime.now(timezone.utc)
        for user in rows:
            name = str(user.get("UserName", ""))
            if not name:
                continue
            keys = self.read("iam", "list-access-keys", f"--user-name={name}")
            for key in (keys or {}).get("AccessKeyMetadata", []):
                created = _parse_time(str(key.get("CreateDate", "")))
                age = (now - created).days if created else None
                self.access_keys.append(
                    {
                        "user": _safe_name(name),
                        "status": _safe_name(key.get("Status", "Unknown")),
                        "createdAt": str(key.get("CreateDate", "")) or None,
                        "ageDays": age,
                    }
                )
                if str(key.get("Status", "")) == "Active" and age is not None and age >= 90:
                    self.finding(
                        "stale_access_key", "high", "IAM", "Long-lived access key is at least 90 days old",
                        f"Rotate or replace the active key for IAM user {_safe_name(name)} with temporary credentials.",
                        _safe_name(name),
                    )

    def scan_financial_boundary(self) -> None:
        plan = self.read(
            "freetier", "get-account-plan-state", region="us-east-1"
        )
        if plan is not None:
            credits = plan.get("accountPlanRemainingCredits", {})
            try:
                remaining = float(credits.get("amount", 0) or 0)
            except (TypeError, ValueError):
                remaining = 0.0
            self.plan = {
                "type": _safe_name(plan.get("accountPlanType", "Unknown")),
                "status": _safe_name(plan.get("accountPlanStatus", "Unknown")),
                "remainingAmount": remaining,
                "unit": _safe_name(credits.get("unit", "USD")),
                "expirationDate": str(plan.get("accountPlanExpirationDate", "")) or None,
            }
            if self.plan["type"] != "FREE" or self.plan["status"] != "ACTIVE":
                self.finding(
                    "free_plan_not_active", "critical", "Billing",
                    "AWS Free Plan is not active",
                    "Stop automated changes and review the account plan before using AWS services.",
                )
            elif remaining <= 10:
                self.finding(
                    "free_plan_credits_low", "high", "Billing",
                    "AWS Free Plan credits are low",
                    f"Only {remaining:.2f} {self.plan['unit']} remains. Stop deployments and review active resources.",
                )

        budget_payload = self.read(
            "budgets", "describe-budgets", "--account-id", self.account,
            region="us-east-1",
        )
        rows = (budget_payload or {}).get("Budgets", [])
        self.inventory["costBudgets"] = len(rows)
        for budget in rows:
            name = str(budget.get("BudgetName", ""))
            if not name:
                continue
            limit = budget.get("BudgetLimit", {})
            actual = budget.get("CalculatedSpend", {}).get("ActualSpend", {})
            try:
                limit_amount = float(limit.get("Amount", 0) or 0)
            except (TypeError, ValueError):
                limit_amount = 0.0
            try:
                actual_amount = float(actual.get("Amount", 0) or 0)
            except (TypeError, ValueError):
                actual_amount = 0.0
            notifications_payload = self.read(
                "budgets", "describe-notifications-for-budget",
                "--account-id", self.account, f"--budget-name={name}",
                region="us-east-1",
            )
            notifications: list[dict[str, Any]] = []
            subscriber_count = 0
            unreadable = notifications_payload is None
            for notification in (notifications_payload or {}).get("Notifications", []):
                subscribers = self.read(
                    "budgets", "describe-subscribers-for-notification",
                    "--account-id", self.account,
                    f"--budget-name={name}",
                    "--notification=" + json.dumps(notification, separators=(",", ":")),
                    region="us-east-1",
                )
                unreadable = unreadable or subscribers is None
                subscriber_rows = (subscribers or {}).get("Subscribers", [])
                subscriber_count += len(subscriber_rows)
                notifications.append(
                    {
                        "type": _safe_name(notification.get("NotificationType", "Unknown")),
                        "comparison": _safe_name(notification.get("ComparisonOperator", "Unknown")),
                        "threshold": notification.get("Threshold"),
                        "thresholdType": _safe_name(notification.get("ThresholdType", "PERCENTAGE")),
                        "state": _safe_name(notification.get("NotificationState", "Unknown")),
                        "subscriberCount": None if subscribers is None else len(subscriber_rows),
                    }
                )
            unit = _safe_name(limit.get("Unit") or actual.get("Unit") or "USD")
            # Usage budgets count GB or hours, not money, so they stay out of the
            # money view and its totals; their recipients are still checked below.
            if re.fullmatch(r"[A-Z]{3}", unit):
                self.budgets.append(
                    {
                        "name": _safe_name(name),
                        "type": _safe_name(budget.get("BudgetType", "Unknown")),
                        "timeUnit": _safe_name(budget.get("TimeUnit", "Unknown")),
                        "limitAmount": limit_amount,
                        "actualAmount": actual_amount,
                        "unit": unit,
                        "percentUsed": round((actual_amount / limit_amount) * 100, 2) if limit_amount > 0 else None,
                        "notifications": notifications,
                        "subscriberCount": None if unreadable else subscriber_count,
                    }
                )
            # When the notification data could not be read, the coverage gap says so.
            if not unreadable and (not notifications or subscriber_count == 0):
                self.finding(
                    "budget_notification_missing", "high", "Budgets",
                    "Cost budget has no effective notification recipient",
                    "Add a direct email notification after confirming the intended recipient.",
                    name,
                )
        if len(self.budgets) > 1:
            self.finding(
                "multiple_cost_budgets", "medium", "Budgets",
                "Multiple monthly cost budgets need review",
                "Review thresholds and ownership, then keep one intentional budget before deleting any duplicate.",
            )

    def scan_recent_activity(self) -> None:
        payload = self.read(
            "cloudtrail", "lookup-events", "--max-results", "20", "--no-paginate"
        )
        for event in (payload or {}).get("Events", []):
            raw: dict[str, Any] = {}
            try:
                parsed = json.loads(str(event.get("CloudTrailEvent", "{}")))
                if isinstance(parsed, dict):
                    raw = parsed
            except json.JSONDecodeError:
                pass
            identity = raw.get("userIdentity", {}) if isinstance(raw.get("userIdentity"), dict) else {}
            resources = [
                _mask_key_id(_safe_name(item.get("ResourceName", ""), fallback=""))
                for item in event.get("Resources", [])[:2]
                if isinstance(item, dict) and item.get("ResourceName")
            ]
            self.recent_events.append(
                {
                    "time": str(event.get("EventTime", "")) or None,
                    "name": _safe_name(event.get("EventName", "Unknown event")),
                    "source": _safe_name(event.get("EventSource", "Unknown service")),
                    "user": _safe_name(event.get("Username") or identity.get("userName") or identity.get("type") or "Unknown"),
                    "identityType": _safe_name(identity.get("type", "Unknown")),
                    "readOnly": raw.get("readOnly"),
                    "resources": resources,
                }
            )

    def scan_guardrails(self) -> None:
        self.scan_account_guardrails()
        self.scan_regional_guardrails()

    def scan_account_guardrails(self) -> None:
        block = self.read(
            "s3control", "get-public-access-block", "--account-id", self.account,
            disabled_is_empty=True, empty_status="checked",
        )
        config = (block or {}).get("PublicAccessBlockConfiguration", {})
        expected = ("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets")
        if block is not None:
            self.account_public_block_complete = all(config.get(key) is True for key in expected)
        if block is not None and not self.account_public_block_complete:
            self.finding(
                "s3_account_public_block_incomplete", "high", "S3",
                "Account-level S3 public-access block is incomplete",
                "Enable all four account-level S3 Block Public Access settings before creating buckets.",
            )

    def scan_regional_guardrails(self) -> None:
        encryption = self.read("ec2", "get-ebs-encryption-by-default")
        if encryption is not None and encryption.get("EbsEncryptionByDefault") is not True:
            self.finding(
                "ebs_default_encryption_off", "high", "EC2", "EBS encryption by default is off",
                "Enable EBS encryption by default in this Region before launching compute.",
            )
        snapshots = self.read("ec2", "get-snapshot-block-public-access-state")
        if snapshots is not None and snapshots.get("State") != "block-all-sharing":
            self.finding(
                "public_snapshot_block_incomplete", "high", "EC2", "Public EBS snapshot sharing is not fully blocked",
                "Set the Region to block all public snapshot sharing.",
            )
        metadata = self.read("ec2", "get-instance-metadata-defaults")
        metadata_defaults = (metadata or {}).get("AccountLevel", metadata or {})
        if metadata is not None and metadata_defaults.get("HttpTokens") != "required":
            self.finding(
                "imdsv2_default_not_required", "high", "EC2", "IMDSv2 is not required by default",
                "Require IMDSv2 for new instances and review existing instance metadata options.",
            )

    def scan_compute_and_network(self) -> None:
        instances = self.read("ec2", "describe-instances")
        instance_rows = [
            item
            for reservation in (instances or {}).get("Reservations", [])
            for item in reservation.get("Instances", [])
            if (item.get("State") or {}).get("Name") not in {"terminated", "shutting-down"}
        ]
        self.inventory["ec2Instances"] = len(instance_rows)
        for instance in instance_rows:
            label = next(
                (tag.get("Value") for tag in instance.get("Tags", []) if tag.get("Key") == "Name"),
                "EC2 instance",
            )
            if instance.get("PublicIpAddress"):
                self.finding(
                    "ec2_public_ip", "medium", "EC2", "EC2 instance has a public IPv4 address",
                    "Confirm direct internet exposure is required; prefer private subnets and an approved ingress path.",
                    label,
                )
            if instance.get("MetadataOptions", {}).get("HttpTokens") != "required":
                self.finding(
                    "ec2_instance_imdsv1_allowed", "high", "EC2", "EC2 instance permits IMDSv1",
                    "Change the instance metadata options to require IMDSv2 after compatibility review.",
                    label,
                )

        groups = self.read("ec2", "describe-security-groups")
        group_rows = (groups or {}).get("SecurityGroups", [])
        self.inventory["securityGroups"] = len(group_rows)
        for group in group_rows:
            for permission in group.get("IpPermissions", []):
                public = any(item.get("CidrIp") == "0.0.0.0/0" for item in permission.get("IpRanges", []))
                public = public or any(item.get("CidrIpv6") == "::/0" for item in permission.get("Ipv6Ranges", []))
                if not public:
                    continue
                start = permission.get("FromPort")
                end = permission.get("ToPort")
                severe = start is None or end is None or not ({22, 3389}.isdisjoint(range(int(start), int(end) + 1)))
                self.finding(
                    "security_group_public_ingress", "high" if severe else "medium", "EC2",
                    "Security group allows public ingress",
                    f"Review the public inbound rule for ports {start if start is not None else 'all'}-{end if end is not None else 'all'}.",
                    group.get("GroupName", "Security group"),
                )

        functions = self.read("lambda", "list-functions", "--query", _LAMBDA_NAMES_QUERY)
        function_rows = (functions or {}).get("Functions", [])
        self.inventory["lambdaFunctions"] = len(function_rows)
        for function in function_rows:
            name = str(function.get("FunctionName", ""))
            if not name:
                continue
            # Lists the unqualified URL and every alias URL; get-function-url-config
            # without --qualifier sees only the first.
            urls = self.read(
                "lambda", "list-function-url-configs", f"--function-name={name}",
                disabled_is_empty=True, empty_status="checked",
            )
            configs = [row for row in (urls or {}).get("FunctionUrlConfigs", []) if isinstance(row, dict)]
            if any(row.get("AuthType") == "NONE" for row in configs):
                self.finding(
                    "lambda_url_unauthenticated", "critical", "Lambda", "Lambda Function URL allows unauthenticated access",
                    "AuthType NONE is an unauthenticated public route. Require AWS_IAM or put an authenticated edge in front; application-layer checks and health probes are not an exception.",
                    name,
                )

    def _export(self, service: str, operation: str, *args: str) -> dict[str, Any] | None:
        """Read one deployed-stage OpenAPI export through a private temporary file.

        The CLI writes the document to a positional outfile. It lands in a
        directory that is removed before this returns, so integration and
        authorizer details are never kept on disk or copied into the report.
        """
        document: Any = None
        with tempfile.TemporaryDirectory(prefix="aws-operations-export-") as directory:
            target = os.path.join(directory, "export.json")
            if self.read(service, operation, *args, target) is None:
                return None
            try:
                with open(target, encoding="utf-8") as handle:
                    document = json.load(handle)
            except (OSError, json.JSONDecodeError):
                document = None
        if not isinstance(document, dict):
            self._unavailable.add(service)
            self.coverage[service] = "unavailable"
            return None
        return document

    def _route_findings(
        self, document: dict[str, Any], api_name: str, stage: str, finding_id: str, severity: str = "critical"
    ) -> None:
        for method, path, preflight in _unauthenticated_operations(document):
            if preflight:
                self.finding(
                    "api_gateway_cors_preflight_open", "info", "API Gateway",
                    "Unauthenticated CORS preflight with a MOCK integration",
                    f"OPTIONS {path} on stage {_safe_name(stage)} answers without auth through a MOCK integration, the only accepted exception.",
                    api_name,
                )
                continue
            self.finding(
                finding_id, severity, "API Gateway",
                "Deployed API route has no authorizer",
                f"{method} {path} on stage {_safe_name(stage)} has no authorizer in the deployed export (an API key alone is not authentication). Health checks are not an exception: add the authorizer, redeploy, and re-check the export.",
                api_name,
            )

    def _stage_findings(self, api_name: str, stage: str, data_trace: bool, access_log: bool) -> None:
        label = _safe_name(stage, fallback="stage")
        if data_trace:
            self.finding(
                "api_gateway_data_trace_enabled", "critical", "API Gateway",
                "Stage logs full request and response data",
                f"Stage {label} has data tracing on, so request headers, including bearer tokens, are written to CloudWatch Logs. Turn it off and review who can read that log group.",
                api_name,
            )
        if not access_log:
            self.finding(
                "api_gateway_access_logs_off", "medium", "API Gateway",
                "Stage has no access logging",
                f"Stage {label} writes no access log, so use of the API cannot be reviewed. Enable access logging with $context fields only, never a request header.",
                api_name,
            )
        if stage == "Stage":
            self.finding(
                "api_gateway_implicit_sam_stage", "medium", "API Gateway",
                "Unexpected stage named Stage",
                "SAM creates a stage named Stage when OpenApiVersion is not set, and it serves the same routes. Set OpenApiVersion, confirm the stage is unused, then remove it.",
                api_name,
            )

    def scan_api_gateway(self) -> None:
        rest = self.read("apigateway", "get-rest-apis")
        rest_rows = (rest or {}).get("items", [])
        self.inventory["apiGatewayRestApis"] = len(rest_rows)
        for api in rest_rows:
            api_id = str(api.get("id", ""))
            name = _safe_name(api.get("name"), fallback="REST API")
            if not api_id:
                continue
            types = (api.get("endpointConfiguration") or {}).get("types") or []
            # A PRIVATE API is reachable only through a VPC endpoint, not the internet.
            severity = "medium" if list(types) == ["PRIVATE"] else "critical"
            stages = self.read("apigateway", "get-stages", "--rest-api-id", api_id)
            stage_rows = [row for row in (stages or {}).get("item", []) if isinstance(row, dict)]
            if not stage_rows:
                continue
            export_missing = False
            for stage in stage_rows:
                stage_name = str(stage.get("stageName", ""))
                settings = stage.get("methodSettings") if isinstance(stage.get("methodSettings"), dict) else {}
                self._stage_findings(
                    name,
                    stage_name,
                    any(isinstance(item, dict) and item.get("dataTraceEnabled") is True for item in settings.values()),
                    bool((stage.get("accessLogSettings") or {}).get("destinationArn")),
                )
                if not stage_name:
                    continue
                document = self._export(
                    "apigateway", "get-export", "--rest-api-id", api_id, f"--stage-name={stage_name}",
                    "--export-type", "oas30", "--parameters", "extensions=apigateway",
                    "--accepts", "application/json",
                )
                if document is None:
                    export_missing = True
                    continue
                self._route_findings(document, name, stage_name, "api_gateway_unauthenticated_route", severity)
            if not export_missing:
                continue
            # The deployed export could not be read, which is already a coverage gap.
            # The API's current resource tree is the best remaining signal, but it can
            # differ from what a stage serves, so the finding says so.
            resources = self.read("apigateway", "get-resources", "--rest-api-id", api_id, "--embed", "methods")
            for resource in (resources or {}).get("items", []):
                for method, spec in (resource.get("resourceMethods") or {}).items():
                    if not isinstance(spec, dict) or spec.get("authorizationType") != "NONE":
                        continue
                    integration = spec.get("methodIntegration") or {}
                    if str(method).upper() == "OPTIONS" and str(integration.get("type", "")).upper() == "MOCK":
                        continue
                    self.finding(
                        "api_gateway_unauthenticated_route", severity, "API Gateway",
                        "API route has no authorizer",
                        f"{method} {_safe_name(resource.get('path'), fallback='/')} has authorizationType NONE in the API's current resource tree. The deployed export could not be read; confirm each stage with get-export.",
                        name,
                    )

        http = self.read("apigatewayv2", "get-apis")
        http_rows = (http or {}).get("Items", [])
        self.inventory["apiGatewayV2Apis"] = len(http_rows)
        for api in http_rows:
            api_id = str(api.get("ApiId", ""))
            name = _safe_name(api.get("Name"), fallback="HTTP API")
            if not api_id:
                continue
            websocket = str(api.get("ProtocolType", "HTTP")).upper() == "WEBSOCKET"
            stages = self.read("apigatewayv2", "get-stages", "--api-id", api_id)
            stage_rows = [row for row in (stages or {}).get("Items", []) if isinstance(row, dict)]
            if not stage_rows:
                continue
            # WebSocket APIs cannot be exported; their routes are read directly.
            export_missing = websocket
            for stage in stage_rows:
                stage_name = str(stage.get("StageName", ""))
                route_settings = [stage.get("DefaultRouteSettings"), *(stage.get("RouteSettings") or {}).values()]
                self._stage_findings(
                    name,
                    stage_name,
                    any(isinstance(item, dict) and item.get("DataTraceEnabled") is True for item in route_settings),
                    bool((stage.get("AccessLogSettings") or {}).get("DestinationArn")),
                )
                if websocket or not stage_name:
                    continue
                document = self._export(
                    "apigatewayv2", "export-api", "--api-id", api_id, f"--stage-name={stage_name}",
                    "--specification", "OAS30", "--output-type", "JSON", "--include-extensions",
                )
                if document is None:
                    export_missing = True
                    continue
                self._route_findings(document, name, stage_name, "api_gateway_v2_unauthenticated_route")
            if not export_missing:
                continue
            routes = self.read("apigatewayv2", "get-routes", "--api-id", api_id)
            route_rows = [row for row in (routes or {}).get("Items", []) if isinstance(row, dict)]
            if websocket and routes is not None and not any(row.get("RouteKey") == "$connect" for row in route_rows):
                self.finding(
                    "api_gateway_v2_unauthenticated_route", "critical", "API Gateway",
                    "WebSocket API has no $connect route",
                    "Without a $connect route no authorizer can run, so any client can connect. Add a $connect route with an authorizer and redeploy.",
                    name,
                )
            for route in route_rows:
                key = str(route.get("RouteKey", "route"))
                # Only $connect can carry an authorizer on a WebSocket API.
                if route.get("AuthorizationType") != "NONE" or (websocket and key != "$connect"):
                    continue
                self.finding(
                    "api_gateway_v2_unauthenticated_route", "critical", "API Gateway",
                    "API route has no authorizer",
                    f"Route {_safe_name(key)} has AuthorizationType NONE. Health checks are not an exception: add an authorizer and redeploy.",
                    name,
                )

    def scan_data_and_edges(self) -> None:
        v2 = self.read("elbv2", "describe-load-balancers")
        classic = self.read("elb", "describe-load-balancers")
        load_balancers = (v2 or {}).get("LoadBalancers", [])
        classic_rows = (classic or {}).get("LoadBalancerDescriptions", [])
        self.inventory["loadBalancers"] = len(load_balancers) + len(classic_rows)
        for row in [*load_balancers, *classic_rows]:
            if row.get("Scheme") == "internet-facing":
                self.finding(
                    "internet_facing_load_balancer", "medium", "Elastic Load Balancing",
                    "Load balancer is internet-facing",
                    "Confirm listeners, TLS policy, target exposure, authentication, and logging match the website threat model.",
                    row.get("LoadBalancerName", "Load balancer"),
                )

        dbs = self.read("rds", "describe-db-instances")
        clusters = self.read("rds", "describe-db-clusters")
        db_rows = (dbs or {}).get("DBInstances", [])
        cluster_rows = (clusters or {}).get("DBClusters", [])
        self.inventory["rdsDatabases"] = len(db_rows) + len(cluster_rows)
        for row in [*db_rows, *cluster_rows]:
            if row.get("PubliclyAccessible") is True:
                self.finding(
                    "rds_public", "high", "RDS", "Database is publicly accessible",
                    "Move the database behind private networking unless public reachability is explicitly required and constrained.",
                    row.get("DBInstanceIdentifier") or row.get("DBClusterIdentifier") or "Database",
                )

        redshift = self.read(
            "redshift", "describe-clusters", disabled_is_empty=True
        )
        redshift_rows = (redshift or {}).get("Clusters", [])
        self.inventory["redshiftClusters"] = len(redshift_rows)
        for row in redshift_rows:
            if row.get("PubliclyAccessible") is True:
                self.finding(
                    "redshift_public", "high", "Redshift", "Redshift cluster is publicly accessible",
                    "Use private connectivity unless this exposure was explicitly reviewed.",
                    row.get("ClusterIdentifier", "Redshift cluster"),
                )

        eks = self.read("eks", "list-clusters")
        cluster_names = (eks or {}).get("clusters", [])
        self.inventory["eksClusters"] = len(cluster_names)
        for name in cluster_names:
            detail = self.read("eks", "describe-cluster", f"--name={name}")
            network = (detail or {}).get("cluster", {}).get("resourcesVpcConfig", {})
            cidrs = network.get("publicAccessCidrs", [])
            if network.get("endpointPublicAccess") and any(cidr in {"0.0.0.0/0", "::/0"} for cidr in cidrs):
                self.finding(
                    "eks_public_endpoint_unrestricted", "high", "EKS", "EKS public API endpoint is unrestricted",
                    "Restrict public endpoint CIDRs or use private endpoint access.",
                    name,
                )

        domains = self.read("opensearch", "list-domain-names")
        domain_rows = (domains or {}).get("DomainNames", [])
        self.inventory["openSearchDomains"] = len(domain_rows)
        for row in domain_rows:
            name = str(row.get("DomainName", ""))
            if not name:
                continue
            detail = self.read("opensearch", "describe-domain", f"--domain-name={name}")
            status = (detail or {}).get("DomainStatus", {})
            if status and not status.get("VPCOptions"):
                self.finding(
                    "opensearch_public_endpoint", "high", "OpenSearch", "OpenSearch domain uses a public endpoint",
                    "Review the access policy, fine-grained access control, TLS enforcement, and whether VPC placement is appropriate.",
                    name,
                )

    def scan_s3_buckets(self) -> None:
        """Bucket-level exposure: policy status and bucket Block Public Access.

        Control-plane metadata only; no object is listed or read. Each bucket is
        read in its own Region, which list-buckets reports.
        """
        listing = self.read("s3api", "list-buckets")
        buckets = [row for row in (listing or {}).get("Buckets", []) if isinstance(row, dict) and row.get("Name")]
        self.inventory["s3Buckets"] = len(buckets)
        if len(buckets) > MAX_BUCKETS:
            self.truncated.append(f"S3 bucket checks stopped after {MAX_BUCKETS} of {len(buckets)} buckets.")
        expected = ("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets")
        for bucket in buckets[:MAX_BUCKETS]:
            name = _safe_name(bucket.get("Name"))
            bucket_region = str(bucket.get("BucketRegion") or "") or self.region
            status = self.read(
                "s3api", "get-bucket-policy-status", f"--bucket={name}",
                disabled_is_empty=True, empty_status="checked", region=bucket_region,
            )
            if (status or {}).get("PolicyStatus", {}).get("IsPublic") is True:
                self.finding(
                    "s3_bucket_policy_public", "critical", "S3", "Bucket policy makes the bucket public",
                    "Remove the public statement or put the bucket behind CloudFront origin access control, then turn on Block Public Access.",
                    name,
                )
            if self.account_public_block_complete:
                continue  # the account-level block already overrides every bucket
            block = self.read(
                "s3api", "get-public-access-block", f"--bucket={name}",
                disabled_is_empty=True, empty_status="checked", region=bucket_region,
            )
            config = (block or {}).get("PublicAccessBlockConfiguration", {})
            if block is not None and not all(config.get(key) is True for key in expected):
                self.finding(
                    "s3_bucket_public_block_incomplete", "medium", "S3",
                    "Bucket Block Public Access is incomplete",
                    "Neither the account nor this bucket blocks all public access. Enable all four settings unless the bucket is meant to be public.",
                    name,
                )

    def scan_ecs(self) -> None:
        clusters = self.read("ecs", "list-clusters")
        arns = [str(arn) for arn in (clusters or {}).get("clusterArns", []) if arn]
        self.inventory["ecsClusters"] = len(arns)
        if len(arns) > MAX_ECS_CLUSTERS:
            self.truncated.append(f"ECS checks stopped after {MAX_ECS_CLUSTERS} of {len(arns)} clusters.")
        service_count = 0
        for cluster in arns[:MAX_ECS_CLUSTERS]:
            services = self.read("ecs", "list-services", f"--cluster={cluster}")
            service_arns = [str(arn) for arn in (services or {}).get("serviceArns", []) if arn]
            service_count += len(service_arns)
            for start in range(0, len(service_arns), 10):  # describe-services takes at most 10
                detail = self.read(
                    "ecs", "describe-services", f"--cluster={cluster}", "--services", *service_arns[start:start + 10]
                )
                for service in (detail or {}).get("services", []):
                    network = ((service.get("networkConfiguration") or {}).get("awsvpcConfiguration") or {})
                    if network.get("assignPublicIp") == "ENABLED":
                        self.finding(
                            "ecs_service_public_ip", "medium", "ECS", "ECS service tasks get public IP addresses",
                            "Run tasks in private subnets behind a load balancer unless direct internet exposure is required.",
                            service.get("serviceName", "ECS service"),
                        )
        self.inventory["ecsServices"] = service_count

    def scan_cloudfront(self) -> None:
        """CloudFront is global; its API is served from us-east-1."""
        payload = self.read("cloudfront", "list-distributions", region="us-east-1")
        items = ((payload or {}).get("DistributionList") or {}).get("Items") or []
        self.inventory["cloudFrontDistributions"] = len(items)
        weak_tls = {"SSLv3", "TLSv1", "TLSv1_2016", "TLSv1.1_2016"}
        for row in items:
            if not isinstance(row, dict):
                continue
            label = row.get("Id") or row.get("DomainName") or "CloudFront distribution"
            behavior = row.get("DefaultCacheBehavior") or {}
            if behavior.get("ViewerProtocolPolicy") == "allow-all":
                self.finding(
                    "cloudfront_http_allowed", "medium", "CloudFront", "Distribution serves plain HTTP",
                    "Set the viewer protocol policy to redirect-to-https or https-only.",
                    label,
                )
            certificate = row.get("ViewerCertificate") or {}
            if not certificate.get("CloudFrontDefaultCertificate") and certificate.get("MinimumProtocolVersion") in weak_tls:
                self.finding(
                    "cloudfront_weak_tls", "medium", "CloudFront", "Distribution accepts outdated TLS",
                    "Use a TLSv1.2_2021 (or newer) security policy.",
                    label,
                )
            origins = ((row.get("Origins") or {}).get("Items")) or []
            for origin in origins:
                domain = str((origin or {}).get("DomainName", ""))
                s3_origin = ".s3." in domain or domain.endswith(".s3.amazonaws.com")
                website = ".s3-website" in domain
                oai = ((origin.get("S3OriginConfig") or {}).get("OriginAccessIdentity") or "")
                if s3_origin and not website and not origin.get("OriginAccessControlId") and not oai:
                    self.finding(
                        "cloudfront_s3_origin_without_oac", "high", "CloudFront",
                        "S3 origin has no origin access control",
                        "Without origin access control the bucket must allow public reads. Add OAC and make the bucket private.",
                        label,
                    )
            if not row.get("WebACLId"):
                self.finding(
                    "cloudfront_no_waf", "info", "CloudFront", "Distribution has no AWS WAF web ACL",
                    "Consider a web ACL for public sites; AWS WAF is billed per ACL and request.",
                    label,
                )

    def scan_cloudformation(self) -> None:
        payload = self.read("cloudformation", "describe-stacks", "--query", _STACK_POSTURE_QUERY)
        stacks = [row for row in (payload or {}).get("Stacks") or [] if isinstance(row, dict)]
        self.inventory["cloudFormationStacks"] = len(stacks)
        failed = {
            "CREATE_FAILED", "ROLLBACK_COMPLETE", "ROLLBACK_FAILED", "DELETE_FAILED",
            "UPDATE_ROLLBACK_FAILED", "IMPORT_ROLLBACK_FAILED",
        }
        for stack in stacks:
            name = stack.get("StackName", "CloudFormation stack")
            if stack.get("StackStatus") in failed:
                self.finding(
                    "cloudformation_stack_failed", "medium", "CloudFormation", "Stack is in a failed state",
                    f"Status {_safe_name(stack.get('StackStatus'))}: review the stack events before the next deploy.",
                    name,
                )
            if not stack.get("ParentId") and stack.get("EnableTerminationProtection") is not True:
                self.finding(
                    "cloudformation_termination_protection_off", "low", "CloudFormation",
                    "Stack has no termination protection",
                    "Enable termination protection on stacks that hold data or public endpoints.",
                    name,
                )

    def scan_access_analyzer_findings(self, analyzers: list[dict[str, Any]]) -> None:
        active = [row for row in analyzers if isinstance(row, dict) and row.get("status") == "ACTIVE" and row.get("arn")]
        if not active:
            self.finding(
                "access_analyzer_missing", "info", "IAM Access Analyzer", "No active IAM Access Analyzer in this Region",
                "The account-level external-access analyzer is free and reports public or cross-account S3, KMS, SQS, SNS, Secrets Manager, Lambda and IAM role access.",
            )
            return
        for analyzer in active:
            payload = self.read(
                "accessanalyzer", "list-findings-v2", "--analyzer-arn", str(analyzer["arn"]),
                "--filter", '{"status":{"eq":["ACTIVE"]}}', "--max-items", str(MAX_ANALYZER_FINDINGS),
            )
            for row in (payload or {}).get("findings", []):
                if not isinstance(row, dict):
                    continue
                kind = str(row.get("findingType") or "ExternalAccess")
                external = kind == "ExternalAccess"
                self.finding(
                    "access_analyzer_external_access" if external else "access_analyzer_unused_access",
                    "high" if external else "low",
                    "IAM Access Analyzer",
                    "Resource is reachable from outside the account" if external else "Unused access was found",
                    f"{_safe_name(row.get('resourceType'), fallback='Resource')} finding {_safe_name(kind)}: review it in IAM Access Analyzer and remove access that is not intended.",
                    row.get("resource", ""),
                )
            if (payload or {}).get("NextToken"):
                self.truncated.append(f"Access Analyzer findings stopped after {MAX_ANALYZER_FINDINGS} per analyzer.")

    def scan_audit_services(self) -> None:
        trails = self.read("cloudtrail", "describe-trails", "--include-shadow-trails")
        trail_rows = (trails or {}).get("trailList", [])
        self.inventory["cloudTrailTrails"] = len(trail_rows)
        if trails is not None and not trail_rows:
            self.finding(
                "cloudtrail_no_trail", "info", "CloudTrail", "No account trail is configured",
                "CloudTrail Event History still provides 90 days of management events; a stored trail adds retention and storage cost.",
            )
        for trail in trail_rows:
            arn = str(trail.get("TrailARN", ""))
            if not arn:
                continue
            status = self.read("cloudtrail", "get-trail-status", "--name", arn)
            if status is not None and status.get("IsLogging") is not True:
                self.finding(
                    "cloudtrail_not_logging", "high", "CloudTrail", "Configured CloudTrail trail is not logging",
                    "Investigate the trail delivery error before relying on its stored audit history.",
                    trail.get("Name", "CloudTrail trail"),
                )
            if trail.get("LogFileValidationEnabled") is not True:
                self.finding(
                    "cloudtrail_validation_off", "medium", "CloudTrail", "CloudTrail log-file validation is off",
                    "Enable digest validation after reviewing the trail's storage cost and retention design.",
                    trail.get("Name", "CloudTrail trail"),
                )

        guardduty = self.read("guardduty", "list-detectors", disabled_is_empty=True)
        self.inventory["guardDutyDetectors"] = len((guardduty or {}).get("DetectorIds", []))
        security_hub = self.read("securityhub", "describe-hub", disabled_is_empty=True)
        self.inventory["securityHubEnabled"] = 1 if security_hub else 0
        inspector = self.read("inspector2", "batch-get-account-status", disabled_is_empty=True)
        statuses = (inspector or {}).get("accounts", [])
        self.inventory["inspectorAccountsEnabled"] = sum(
            1 for item in statuses if isinstance(item, dict) and (item.get("state") or {}).get("status") == "ENABLED"
        )
        config = self.read("configservice", "describe-configuration-recorders", disabled_is_empty=True)
        self.inventory["configRecorders"] = len((config or {}).get("ConfigurationRecorders", []))
        analyzers = self.read("accessanalyzer", "list-analyzers", disabled_is_empty=True)
        analyzer_rows = (analyzers or {}).get("analyzers", [])
        self.inventory["accessAnalyzers"] = len(analyzer_rows)
        if analyzers is not None:
            self.scan_access_analyzer_findings(analyzer_rows)

    def report(self) -> dict[str, Any]:
        if self._unavailable:
            self.finding(
                "audit_coverage_incomplete", "medium", "Audit", "Security scan coverage is incomplete",
                "The audit role could not read: " + ", ".join(sorted(self._unavailable)) + ". Review its read-only permissions.",
            )
        order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
        self.findings.sort(key=lambda item: (order.get(item["severity"], 9), item["service"], item["id"]))
        return {
            "state": "current",
            "account": self.account,
            "profile": self.profile,
            "region": self.region,
            "generatedAt": _iso_now(),
            "attentionCount": sum(item["severity"] != "info" for item in self.findings),
            "findings": self.findings,
            "inventory": self.inventory,
            "plan": self.plan,
            "budgets": self.budgets,
            "accessKeys": sorted(
                self.access_keys,
                key=lambda item: item.get("ageDays") if item.get("ageDays") is not None else -1,
                reverse=True,
            ),
            "recentEvents": self.recent_events,
            "coverage": [
                {"service": service, "status": status}
                for service, status in sorted(self.coverage.items())
            ],
            "limitations": [
                "Read-only control-plane metadata checks are not a complete security assessment.",
                "This scan does not read S3 objects, Cost Explorer, or CloudWatch Logs Insights.",
                "Disabled paid security services are reported but never enabled.",
                "Regional resources are scanned only in the configured Region list; CloudFront is read from its global endpoint.",
                "Budget data uses AWS Budgets metadata only; subscriber addresses are never returned.",
                "Recent activity is limited to 20 sanitized regional CloudTrail management events.",
                "API route authentication is read from each stage's deployed OpenAPI export; an API key alone is not counted as authentication.",
                "WebSocket APIs are checked on their $connect route only, the one route that can carry an authorizer.",
                *self.truncated,
            ],
        }


def _merge_region(primary: _Scan, regional: _Scan) -> None:
    """Fold one extra Region's results into the primary scan, labelled by Region."""
    for item in regional.findings:
        item["region"] = regional.region
        primary.findings.append(item)
    for key, value in regional.inventory.items():
        primary.inventory[key] = primary.inventory.get(key, 0) + value
    for service, status in regional.coverage.items():
        primary.coverage[f"{service}@{regional.region}"] = status
    primary._unavailable.update(f"{service} ({regional.region})" for service in regional._unavailable)
    primary.truncated.extend(f"{regional.region}: {note}" for note in regional.truncated)


def _scan_sync(
    account: str,
    profile: str,
    region: str,
    extra_regions: tuple[str, ...] = (),
    environment: str = "production",
) -> dict[str, Any]:
    scan = _Scan(account, profile, region)
    scan.scan_iam()
    scan.scan_financial_boundary()
    scan.scan_guardrails()
    scan.scan_s3_buckets()
    scan.scan_compute_and_network()
    scan.scan_ecs()
    scan.scan_api_gateway()
    scan.scan_data_and_edges()
    scan.scan_cloudfront()
    scan.scan_cloudformation()
    scan.scan_audit_services()
    scan.scan_recent_activity()
    for item in scan.findings:
        item.setdefault("region", region)
    for extra in extra_regions:
        regional = _Scan(account, profile, extra)
        regional.scan_regional_guardrails()
        regional.scan_compute_and_network()
        regional.scan_ecs()
        regional.scan_api_gateway()
        regional.scan_data_and_edges()
        regional.scan_cloudformation()
        regional.scan_audit_services()
        _merge_region(scan, regional)
    report = scan.report()
    report["regions"] = [region, *extra_regions]
    report["environment"] = environment
    return report


def _load_settings() -> scan_settings.ScanSettings:
    """The configured scan scope, or AuditProfileRequired naming what to configure."""
    try:
        return scan_settings.load(CONFIG_PATH)
    except scan_settings.ScanNotConfigured as exc:
        raise AuditProfileRequired(str(exc)) from exc


def display_scope() -> dict[str, str | None]:
    """Account, Region and profile to show on an empty or setup page. Never raises."""
    return scan_settings.peek(CONFIG_PATH)


def _configured_region(config: scan_settings.ScanSettings) -> str:
    # No AWS_DEFAULT_REGION here: the check must read the profile's own setting.
    env = _audit_env()
    try:
        result = subprocess.run(
            [_aws_binary(), "configure", "get", "region", "--profile", config.profile],
            capture_output=True,
            check=False,
            env=env,
            stdin=subprocess.DEVNULL,
            text=True,
            timeout=10,
        )
    except subprocess.TimeoutExpired as exc:
        raise AuditProfileRequired("AWS profile lookup timed out") from exc
    configured = result.stdout.strip()
    if result.returncode == 0 and configured and configured != config.region:
        raise AuditProfileRequired(
            f"{config.profile} must use {config.region}; configured region is {configured}"
        )
    return config.region


def _resolve_profile(config: scan_settings.ScanSettings) -> tuple[str, str, str]:
    region = _configured_region(config)
    rc, stdout, _stderr = _run_aws(
        ["sts", "get-caller-identity", "--region", region, "--output", "json", "--no-cli-pager"],
        config.profile,
        region=region,
    )
    if rc != 0:
        raise AuditProfileRequired(
            f"configure and authenticate the dedicated read-only profile {config.profile}; "
            "admin profiles are never used"
        )
    try:
        identity = json.loads(stdout)
    except json.JSONDecodeError as exc:
        raise AuditProfileRequired(f"{config.profile} returned an invalid identity response") from exc
    account = str(identity.get("Account", ""))
    arn = str(identity.get("Arn", ""))
    if not (account.isdigit() and len(account) == 12):
        raise AuditProfileRequired(f"{config.profile} did not resolve to a 12-digit AWS account")
    if account != config.account:
        raise AuditProfileRequired(
            f"{config.profile} resolved to an account outside this app's approved scope "
            f"(the settings approve {config.account})"
        )
    if ":assumed-role/" not in arn:
        raise AuditProfileRequired(f"{config.profile} must use temporary STS assumed-role credentials")
    return account, config.profile, region


def get_cached_report() -> dict[str, Any] | None:
    """Read the last report without checking credentials or contacting AWS.

    A report is shown only while it matches the configured account, profile and
    Region; after the settings change or are cleared, the old report is hidden.
    """
    try:
        config = _load_settings()
    except AuditProfileRequired:
        return None
    try:
        report = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(report, dict):
        return None
    generated = _parse_time(report.get("generatedAt"))
    if (
        not generated
        or report.get("account") != config.account
        or report.get("profile") != config.profile
        or report.get("region") != config.region
        or not isinstance(report.get("limitations"), list)
    ):
        return None
    stale = (datetime.now(timezone.utc) - generated).total_seconds() >= _CACHE_TTL_SECONDS
    visible = dict(report)
    visible.pop("nextAutomaticScanAfterSeconds", None)
    visible["state"] = "stale" if stale else "current"
    if stale:
        visible["limitations"] = [
            *report.get("limitations", []),
            "This saved report is older than 24 hours. Select Scan now for a fresh check.",
        ]
    return visible


def _store_report(report: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary = CACHE_PATH.with_suffix(".tmp")
    temporary.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, CACHE_PATH)


def run_scan() -> dict[str, Any]:
    """Verify the configured profile and perform one owner-requested scan."""
    config = _load_settings()
    try:
        scan_settings.require_scan_allowed(config)
    except scan_settings.ScanNotConfigured as exc:
        raise AuditProfileRequired(str(exc)) from exc
    account, profile, region = _resolve_profile(config)
    with _cache_lock:
        report = _scan_sync(account, profile, region, config.extra_regions, config.environment)
        _store_report(report)
        return report
