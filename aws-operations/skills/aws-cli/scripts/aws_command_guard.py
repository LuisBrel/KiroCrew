#!/usr/bin/env python3
"""Code-enforced gate for every AWS CLI call an agent makes.

Agents call the AWS CLI only through this script:

    python aws_command_guard.py check|run [guard flags] -- <service> <operation> [aws args...]

The arguments after ``--`` leave out the leading ``aws`` token; the guard adds the
binary itself. ``check`` prints a JSON verdict. ``run`` executes the command only
when the verdict is ``allow``.

What it enforces (rule letters match the refusal reasons it prints):

A. Local commands (``--version``, ``help``, ``configure list-profiles``,
   ``configure list --profile P``) need no profile. Every other ``configure``
   subcommand is refused because it reads or writes credentials.
B. Every other command carries exactly one named ``--profile``. ``default`` is
   refused, and a read may not use a profile whose name contains ``admin``.
C. ``--region`` is required unless the service is global.
D. Operations that emit credentials or secrets are always refused, whatever the
   approval flags say, as are arguments that carry a key ID or a secret flag.
E. Forbidden regardless of approval: enabling API Gateway data tracing, and
   creating unauthenticated endpoints (``NONE`` authorization), including when
   either is set inside a template or input file named on the command line.
F. Anything not on the read allowlist is a write.
G. A write needs ``--approve-write`` and ``--account``. An account is production
   unless it is listed as non-production, and a production write also needs
   ``--confirm-production`` equal to ``--account``. Before a write runs, the
   profile's identity must resolve to ``--account``.
H. The service and operation must be plain lowercase tokens, and nothing but a
   known global option may appear before the operation.

``run`` strips credential and profile variables from the child environment and
redacts key IDs and secret values from everything the CLI prints.

This is a deny-list over parsed arguments. It cannot stop every obfuscated
shell call that bypasses it, a template fetched from a URL, or a secret the CLI
prints under a field name it does not know. The human approval prompt remains
the backstop. The guard never reads ``~/.aws`` and never contacts AWS on its own;
``run`` invokes only the AWS CLI.

Standard library only; Python 3.10+ on Windows, macOS and Linux.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from typing import Any, Callable, Sequence

ACCOUNT_RE = re.compile(r"^[0-9]{12}$")
TOKEN_RE = re.compile(r"^[a-z0-9-]+$")
KEY_ID_RE = re.compile(r"(?<![A-Z0-9])(?:AKIA|ASIA)[A-Z0-9]{16}(?![A-Z0-9])")

DEFAULT_TIMEOUT = 120
MAX_TIMEOUT = 900
FILE_SCAN_CAP_BYTES = 5 * 1024 * 1024
CONFIG_CAP_BYTES = 1024 * 1024

ENV_DATA_DIR = "AWS_OPERATIONS_DATA_DIR"
ENV_PRODUCTION = "AWS_OPERATIONS_PRODUCTION_ACCOUNTS"
ENV_NON_PRODUCTION = "AWS_OPERATIONS_NON_PRODUCTION_ACCOUNTS"

STRIPPED_ENV = frozenset({
    "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN",
    "AWS_SECURITY_TOKEN", "AWS_PROFILE", "AWS_DEFAULT_PROFILE",
})

GLOBAL_SERVICES = frozenset({
    "iam", "organizations", "route53", "route53domains", "cloudfront", "account", "sts",
})

# AWS CLI global options, the only options allowed before the operation.
GLOBAL_VALUE_OPTIONS = frozenset({
    "--profile", "--region", "--output", "--query", "--endpoint-url", "--ca-bundle",
    "--cli-read-timeout", "--cli-connect-timeout", "--color", "--cli-binary-format",
})
GLOBAL_FLAG_OPTIONS = frozenset({
    "--debug", "--no-verify-ssl", "--no-paginate", "--no-sign-request", "--no-cli-pager",
    "--cli-auto-prompt", "--no-cli-auto-prompt", "--version",
})

CREDENTIAL_OPERATIONS: dict[str, frozenset[str]] = {
    "sts": frozenset({"get-session-token", "assume-role", "assume-role-with-saml",
                      "assume-role-with-web-identity", "get-federation-token"}),
    "ecr": frozenset({"get-login-password", "get-authorization-token"}),
    "ecr-public": frozenset({"get-login-password", "get-authorization-token"}),
    "codeartifact": frozenset({"get-authorization-token"}),
    "iam": frozenset({"create-access-key", "create-service-specific-credential",
                      "reset-service-specific-credential", "create-login-profile",
                      "update-login-profile"}),
    "rds": frozenset({"generate-db-auth-token"}),
    "eks": frozenset({"get-token"}),
    "secretsmanager": frozenset({"get-secret-value", "batch-get-secret-value"}),
    "cognito-idp": frozenset({"initiate-auth", "admin-initiate-auth"}),
    "sso": frozenset({"get-role-credentials"}),
    "s3": frozenset({"presign"}),
    # Beyond the base list: these also return credentials or passwords in their output.
    "cognito-identity": frozenset({"get-credentials-for-identity", "get-open-id-token",
                                   "get-open-id-token-for-developer-identity"}),
    "redshift": frozenset({"get-cluster-credentials", "get-cluster-credentials-with-iam"}),
    "redshift-serverless": frozenset({"get-credentials"}),
    "lightsail": frozenset({"get-instance-access-details",
                            "get-relational-database-master-user-password"}),
    "gamelift": frozenset({"get-instance-access"}),
}
SSM_DECRYPT_OPERATIONS = frozenset({
    "get-parameter", "get-parameters", "get-parameters-by-path", "get-parameter-history",
})
QUERY_REQUIRED_OPERATIONS = frozenset({
    ("lambda", "get-function"), ("lambda", "get-function-configuration"),
    ("ecs", "describe-task-definition"),
})
SECRET_FLAGS = ("--password", "--secret-access-key", "--session-token")

READ_PREFIXES = ("get-", "list-", "describe-", "batch-get-", "lookup-", "search-")
READ_OPERATIONS = frozenset({
    ("apigatewayv2", "export-api"), ("sts", "get-caller-identity"),
    ("cloudformation", "validate-template"), ("s3", "ls"),
    ("s3api", "head-bucket"), ("s3api", "head-object"),
})

_Q = "[\"']?"
_SEP = r"\s*[:=]\s*"
_KEY_START = r"(?<![A-Za-z0-9_])"
_WORD_END = r"(?![A-Za-z0-9_])"


def _patch_re(path_pattern: str, value_pattern: str) -> re.Pattern[str]:
    """Match a patch operation setting ``path`` to ``value``, in shorthand or JSON, either order."""
    path = _KEY_START + _Q + "path" + _Q + _SEP + _Q + path_pattern + _WORD_END + _Q
    value = _KEY_START + _Q + "value" + _Q + _SEP + _Q + value_pattern + _WORD_END + _Q
    op = "(?:" + _KEY_START + _Q + "op" + _Q + _SEP + _Q + "[A-Za-z]+" + _Q + r"\s*,\s*)?"
    return re.compile(
        path + r"\s*,\s*" + op + value + "|" + value + r"\s*,\s*" + op + path,
        re.IGNORECASE,
    )


DATATRACE_PATCH_RE = _patch_re("[^,\"'\\s]*logging/datatrace", "true")
DATATRACE_FIELD_RE = re.compile(
    _KEY_START + "datatraceenabled" + _Q + _SEP + _Q + "true" + _WORD_END, re.IGNORECASE)
AUTH_PATCH_RE = _patch_re("/authorizationtype", "none")
AUTH_NONE_FIELD_RE = re.compile(
    "(?:authorization|auth)type" + _Q + _SEP + _Q + "none" + _WORD_END, re.IGNORECASE)

_SECRET_KEYS = ("(?:SecretAccessKey|SessionToken|aws_secret_access_key|aws_session_token"
                "|Password|SecretString)")
_JSON_SECRET_RE = re.compile(r'("' + _SECRET_KEYS + r'"\s*:\s*)"(?:[^"\\]|\\.)*"', re.IGNORECASE)
_INI_SECRET_RE = re.compile(
    r"^([ \t]*" + _SECRET_KEYS + r"(?:[ \t]+=[ \t]*|=[ \t]+))(?!\[REDACTED\])(\S[^\r\n]*)",
    re.IGNORECASE | re.MULTILINE)
_KV_SECRET_RE = re.compile(
    _KEY_START + "(" + _SECRET_KEYS + "=)(?!\\[REDACTED\\])([^\\s,;&\"']+)", re.IGNORECASE)

USAGE = ("usage: aws_command_guard.py {check,run} [--approve-write] [--account ID] "
         "[--confirm-production ID] [--config PATH] [--timeout SECONDS] "
         "-- <service> <operation> [aws args...]")


# ---------------------------------------------------------------- helpers

def redact(text: str) -> str:
    """Mask AWS key IDs and replace secret values with ``[REDACTED]``."""
    if not text:
        return text
    text = _JSON_SECRET_RE.sub(r'\1"[REDACTED]"', text)
    text = _INI_SECRET_RE.sub(r"\1[REDACTED]", text)
    text = _KV_SECRET_RE.sub(r"\1[REDACTED]", text)
    return KEY_ID_RE.sub(lambda m: m.group(0)[:4] + "..." + m.group(0)[-4:], text)


def _account_set(value: Any) -> set[str]:
    if isinstance(value, str):
        items: Sequence[Any] = value.split(",")
    elif isinstance(value, (list, tuple)):
        items = value
    else:
        return set()
    return {item.strip() for item in items
            if isinstance(item, str) and ACCOUNT_RE.match(item.strip())}


def _read_text(path: str, cap: int) -> str | None:
    try:
        with open(path, "rb") as handle:
            return handle.read(cap).decode("utf-8-sig", errors="replace")
    except (OSError, ValueError):
        return None


def load_classification(config_path: str | None) -> tuple[frozenset[str], frozenset[str]]:
    """Return ``(production_accounts, non_production_accounts)`` from config file and env."""
    production: set[str] = set()
    non_production: set[str] = set()
    path = config_path
    if path is None and os.environ.get(ENV_DATA_DIR):
        path = os.path.join(os.environ[ENV_DATA_DIR], "config.json")
    if path:
        text = _read_text(path, CONFIG_CAP_BYTES)
        try:
            data = json.loads(text) if text else None
        except ValueError:
            data = None
        if isinstance(data, dict):
            production |= _account_set(data.get("productionAccounts"))
            non_production |= _account_set(data.get("nonProductionAccounts"))
    production |= _account_set(os.environ.get(ENV_PRODUCTION, ""))
    non_production |= _account_set(os.environ.get(ENV_NON_PRODUCTION, ""))
    return frozenset(production), frozenset(non_production - production)


def _parse(args: list[str]) -> tuple[str | None, str | None, list[str], list[str]]:
    """Return (service, operation, args after the operation, unknown options before it)."""
    positions: list[int] = []
    unknown: list[str] = []
    i = 0
    while i < len(args) and len(positions) < 2:
        token = args[i]
        if token.startswith("-"):
            name = token.split("=", 1)[0]
            if name in GLOBAL_VALUE_OPTIONS:
                i += 1 if "=" in token else 2
                continue
            if name in GLOBAL_FLAG_OPTIONS and "=" not in token:
                i += 1
                continue
            unknown.append(token)
            i += 1
            continue
        positions.append(i)
        i += 1
    service = args[positions[0]] if positions else None
    operation = args[positions[1]] if len(positions) > 1 else None
    rest = args[positions[1] + 1:] if len(positions) > 1 else []
    return service, operation, rest, unknown


def _values(args: list[str], name: str) -> list[str]:
    out = []
    for i, token in enumerate(args):
        if token == name:
            out.append(args[i + 1] if i + 1 < len(args) else "")
        elif token.startswith(name + "="):
            out.append(token[len(name) + 1:])
    return out


def _has(args: list[str], name: str) -> bool:
    return any(token == name or token.startswith(name + "=") for token in args)


def _referenced_files(args: list[str]) -> list[str]:
    paths: list[str] = []
    for i, token in enumerate(args):
        if token == "--template-file" and i + 1 < len(args):
            paths.append(args[i + 1])
        elif token.startswith("--template-file="):
            paths.append(token.split("=", 1)[1])
        if token.startswith("file://"):
            paths.append(token[len("file://"):])
        elif "=file://" in token:
            paths.append(token.split("=file://", 1)[1])
    return list(dict.fromkeys(p for p in paths if p))


def _is_websocket_non_connect(route_key: str) -> bool:
    return route_key == "$disconnect" or (" " not in route_key and not route_key.startswith("$"))


def _bare(value: str) -> str:
    return value.strip().strip("\"'").upper()


def _forbidden_reasons(service: str, operation: str, args: list[str]) -> list[str]:
    reasons: list[str] = []
    texts = list(args)
    texts += [t for t in (_read_text(p, FILE_SCAN_CAP_BYTES) for p in _referenced_files(args)) if t]

    if any(DATATRACE_PATCH_RE.search(t) or DATATRACE_FIELD_RE.search(t) for t in texts):
        reasons.append("Rule E1: this enables API Gateway data tracing (dataTrace true), which logs "
                       "full requests including bearer tokens. It is forbidden; set it to false.")

    auth_types = [_bare(v) for v in _values(args, "--authorization-type")]
    http_methods = [_bare(v) for v in _values(args, "--http-method")]
    route_keys = [v.strip() for v in _values(args, "--route-key")]
    options_exempt = (service == "apigateway" and operation in {"put-method", "update-method"}
                      and http_methods == ["OPTIONS"])
    websocket_exempt = (service == "apigatewayv2" and operation in {"create-route", "update-route"}
                        and len(route_keys) == 1 and _is_websocket_non_connect(route_keys[0]))
    unauth = "Rule E2: this creates an unauthenticated endpoint ({}). It is forbidden; attach an authorizer."
    if "NONE" in auth_types and not (options_exempt or websocket_exempt):
        reasons.append(unauth.format("--authorization-type NONE"))
    if not options_exempt and any(AUTH_PATCH_RE.search(t) for t in texts):
        reasons.append(unauth.format("patch /authorizationType to NONE"))
    if (service == "apigatewayv2" and operation == "create-route" and not auth_types
            and any(" " in k or k == "$default" for k in route_keys)):
        reasons.append(unauth.format("an HTTP API route with no --authorization-type defaults to NONE"))
    if service == "apigatewayv2" and operation == "create-api" and _has(args, "--target"):
        reasons.append(unauth.format("create-api --target quick-creates a $default route with no authorizer"))
    for flag in ("--auth-type", "--function-url-auth-type"):
        if "NONE" in (_bare(v) for v in _values(args, flag)):
            reasons.append(unauth.format(flag + " NONE"))
    if any(AUTH_NONE_FIELD_RE.search(t) for t in texts):
        reasons.append(unauth.format("AuthorizationType or AuthType NONE in the command or a referenced file"))
    return reasons


def _credential_reasons(service: str, operation: str, args: list[str]) -> list[str]:
    reasons: list[str] = []
    name = f"{service} {operation}"
    if operation in CREDENTIAL_OPERATIONS.get(service, frozenset()):
        reasons.append(f"Rule D: {name} emits credentials or secrets and is always refused.")
    if service == "ssm" and operation in SSM_DECRYPT_OPERATIONS and _has(args, "--with-decryption"):
        reasons.append(f"Rule D: {name} --with-decryption prints decrypted secret values and is refused.")
    if (service, operation) in QUERY_REQUIRED_OPERATIONS:
        queries = _values(args, "--query")
        if not queries:
            reasons.append(f"Rule D: {name} prints environment variables; add a --query that leaves them out.")
        elif any("environment" in q.lower() for q in queries):
            reasons.append(f"Rule D: the --query on {name} selects environment variables; leave them out.")
    if any(KEY_ID_RE.search(token) for token in args):
        reasons.append("Rule D: an argument contains an AWS access key ID; never pass credentials on the command line.")
    for flag in SECRET_FLAGS:
        if _has(args, flag):
            reasons.append(f"Rule D: the {flag} flag passes a secret on the command line and is refused.")
    if _has(args, "--debug"):
        reasons.append("Rule D: --debug prints request headers including the session token and is refused.")
    return reasons


def _classify(service: str, operation: str) -> str:
    if service == "s3":
        return "read" if operation == "ls" else "write"
    if (service, operation) in READ_OPERATIONS or operation.startswith(READ_PREFIXES):
        return "read"
    return "write"


def _profile_check(args: list[str], result: dict[str, Any]) -> None:
    profiles = _values(args, "--profile")
    reasons = result["reasons"]
    if not profiles:
        reasons.append("Rule B: --profile is required; name the profile to use explicitly.")
    elif len(profiles) > 1:
        reasons.append("Rule B: --profile is given more than once; give exactly one.")
    else:
        profile = profiles[0].strip()
        if not profile or profile.startswith("-"):
            reasons.append("Rule B: --profile has no profile name.")
        elif profile.lower() == "default":
            reasons.append("Rule B: the 'default' profile is refused; name an explicit profile.")
        else:
            result["profile"] = profile


# ---------------------------------------------------------------- public API

def evaluate(aws_args: list[str], *, approve_write: bool = False, account: str | None = None,
             confirm_production: str | None = None, config: str | None = None) -> dict:
    """Classify an AWS CLI command (without the leading ``aws``) and decide allow or refuse."""
    args = [str(a) for a in aws_args]
    result: dict[str, Any] = {
        "verdict": "refuse", "class": "write", "reasons": [], "profile": None, "region": None,
        "service": None, "operation": None, "environment": None,
    }
    reasons: list[str] = result["reasons"]

    def finish() -> dict:
        result["verdict"] = "refuse" if reasons else "allow"
        return result

    if not args:
        reasons.append("Rule H: no AWS CLI arguments were given.")
        return finish()
    service, operation, rest, unknown = _parse(args)
    result["service"], result["operation"] = service, operation

    if service is None:
        if "--version" in args and not unknown:
            result["class"] = "local"
        else:
            reasons.append("Rule H: no AWS service is named.")
        return finish()
    for label, token in (("service", service), ("operation", operation)):
        if token is not None and not TOKEN_RE.match(token):
            reasons.append(f"Rule H: the {label} {token!r} is not lowercase letters, digits and hyphens.")
    if unknown:
        reasons.append(f"Rule H: {unknown[0]!r} appears before the operation and is not an AWS CLI global option.")
    if reasons:
        return finish()

    # Rule A: local commands.
    if service == "help" or operation == "help" or rest == ["help"]:
        result["class"] = "local"
        return finish()
    if service == "configure":
        if operation == "list-profiles":
            result["class"] = "local"
        elif operation == "list":
            result["class"] = "local"
            _profile_check(args, result)
        else:
            result["class"] = "credential"
            command = f"configure {operation}" if operation else "configure"
            reasons.append(f"Rule A: '{command}' reads or writes credentials; only 'configure "
                           "list-profiles' and 'configure list --profile P' are allowed.")
        return finish()
    if operation is None:
        reasons.append(f"Rule F: no operation is named for service {service!r}.")
        return finish()

    # Rules B and C.
    _profile_check(args, result)
    regions = _values(args, "--region")
    if len(regions) > 1:
        reasons.append("Rule C: --region is given more than once; give exactly one.")
    elif regions and regions[0].strip() and not regions[0].strip().startswith("-"):
        result["region"] = regions[0].strip()
    elif service not in GLOBAL_SERVICES:
        reasons.append(f"Rule C: --region is required for {service}.")

    forbidden = _forbidden_reasons(service, operation, args)
    credential = _credential_reasons(service, operation, args)
    reasons.extend(forbidden)
    reasons.extend(credential)
    if forbidden:
        result["class"] = "forbidden"
    elif credential:
        result["class"] = "credential"
    else:
        result["class"] = _classify(service, operation)

    account_id = None if account is None else str(account).strip()
    account_ok = account_id is not None and bool(ACCOUNT_RE.match(account_id))
    if account_id is not None and not account_ok:
        reasons.append("Rule G: --account must be a 12-digit AWS account ID.")

    if result["class"] == "read":
        profile = result["profile"]
        if profile and "admin" in profile.lower():
            reasons.append("Rule B: reads must use a read-only profile; an admin profile is allowed "
                           "only for approved writes.")
    if result["class"] in ("read", "write") and account_ok:
        production, non_production = load_classification(config)
        is_production = account_id in production or account_id not in non_production
        result["environment"] = "production" if is_production else "non-production"
    if result["class"] == "write":
        if not approve_write:
            reasons.append(f"Rule G: {service} {operation} is a write; it needs --approve-write.")
        if account_id is None:
            reasons.append("Rule G: a write needs --account with the 12-digit target account ID.")
        if account_ok:
            confirm = None if confirm_production is None else str(confirm_production).strip()
            if confirm is not None and confirm != account_id:
                reasons.append("Rule G: --confirm-production does not match --account.")
            elif result["environment"] == "production" and confirm is None:
                reasons.append(f"Rule G: account {account_id} is production (unlisted accounts count as "
                               "production); a write also needs --confirm-production equal to --account.")
    return finish()


def _emit(stream: Any, text: str) -> None:
    if not text:
        return
    try:
        stream.write(text)
    except UnicodeEncodeError:
        encoding = getattr(stream, "encoding", None) or "utf-8"
        stream.write(text.encode(encoding, errors="replace").decode(encoding, errors="replace"))
    stream.flush()


def _print_verdict(verdict: dict) -> None:
    _emit(sys.stdout, json.dumps(verdict, indent=2) + "\n")


def _child_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k.upper() not in STRIPPED_ENV}
    env["AWS_PAGER"] = ""
    return env


def _identity_account(proc: Any) -> str | None:
    if getattr(proc, "returncode", 1) != 0:
        return None
    try:
        data = json.loads(proc.stdout or "")
    except (TypeError, ValueError):
        return None
    value = data.get("Account") if isinstance(data, dict) else None
    return value if isinstance(value, str) else None


def run(aws_args: list[str], *, approve_write: bool = False, account: str | None = None,
        confirm_production: str | None = None, config: str | None = None,
        timeout: float = DEFAULT_TIMEOUT, runner: Callable[..., Any] = subprocess.run,
        aws_binary: str | None = None) -> int:
    """Evaluate, then execute the command through the AWS CLI with redacted output."""
    args = [str(a) for a in aws_args]
    verdict = evaluate(args, approve_write=approve_write, account=account,
                       confirm_production=confirm_production, config=config)
    if verdict["verdict"] != "allow":
        _print_verdict(verdict)
        return 2
    aws = aws_binary or shutil.which("aws")
    if not aws:
        _emit(sys.stderr, "aws_command_guard: the AWS CLI ('aws') was not found on PATH.\n")
        return 2
    try:
        timeout = float(timeout)
    except (TypeError, ValueError):
        timeout = -1.0
    if not 0 < timeout <= MAX_TIMEOUT:
        _emit(sys.stderr, f"aws_command_guard: --timeout must be between 1 and {MAX_TIMEOUT} seconds.\n")
        return 2
    kwargs = {"capture_output": True, "text": True, "errors": "replace",
              "stdin": subprocess.DEVNULL, "timeout": timeout, "env": _child_env()}

    if verdict["class"] == "write":
        profile = verdict["profile"]
        identity_cmd = [aws, "sts", "get-caller-identity", "--profile", profile,
                        "--region", verdict["region"] or "us-east-1", "--output", "json", "--no-cli-pager"]
        try:
            actual = _identity_account(runner(identity_cmd, **kwargs))
            failure = None if actual is not None else "the identity check failed or returned no account"
        except subprocess.TimeoutExpired:
            actual, failure = None, "the identity check timed out"
        except OSError:
            actual, failure = None, "the identity check could not start the AWS CLI"
        expected = str(account).strip()
        if actual != expected:
            if failure:
                reason = (f"Rule G: {failure} for profile {profile}, so it is not confirmed to be "
                          f"account {expected}; the write was not run.")
            else:
                reason = (f"Rule G: account mismatch -- profile {profile} resolves to a different "
                          f"account than --account {expected}; the write was not run.")
            _print_verdict(dict(verdict, verdict="refuse", reasons=[reason]))
            return 2

    try:
        proc = runner([aws, *args], **kwargs)
    except subprocess.TimeoutExpired:
        _emit(sys.stderr, f"aws_command_guard: the AWS CLI did not finish within {timeout:g} seconds.\n")
        return 124
    except OSError as exc:
        _emit(sys.stderr, f"aws_command_guard: could not start the AWS CLI: {exc.strerror or exc}\n")
        return 2
    _emit(sys.stdout, redact(proc.stdout or ""))
    _emit(sys.stderr, redact(proc.stderr or ""))
    return int(proc.returncode)


class _UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> Any:  # type: ignore[override]
        raise _UsageError(message)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in argv:
        _emit(sys.stderr, "aws_command_guard: missing '--' before the AWS command.\n" + USAGE + "\n")
        return 2
    split = argv.index("--")
    guard_args, aws_args = argv[:split], argv[split + 1:]
    if not aws_args:
        _emit(sys.stderr, "aws_command_guard: no AWS command after '--'.\n" + USAGE + "\n")
        return 2
    parser = _Parser(prog="aws_command_guard.py", add_help=False, allow_abbrev=False)
    parser.add_argument("mode", choices=("check", "run"))
    parser.add_argument("--approve-write", action="store_true")
    parser.add_argument("--account")
    parser.add_argument("--confirm-production")
    parser.add_argument("--config")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    try:
        ns = parser.parse_args(guard_args)
    except _UsageError as exc:
        _emit(sys.stderr, f"aws_command_guard: {exc}\n{USAGE}\n")
        return 2
    if not 0 < ns.timeout <= MAX_TIMEOUT:
        _emit(sys.stderr, f"aws_command_guard: --timeout must be between 1 and {MAX_TIMEOUT} seconds.\n{USAGE}\n")
        return 2
    options = {"approve_write": ns.approve_write, "account": ns.account,
               "confirm_production": ns.confirm_production, "config": ns.config}
    if ns.mode == "check":
        verdict = evaluate(aws_args, **options)
        _print_verdict(verdict)
        return 0 if verdict["verdict"] == "allow" else 2
    return run(aws_args, timeout=ns.timeout, **options)


if __name__ == "__main__":
    sys.exit(main())
