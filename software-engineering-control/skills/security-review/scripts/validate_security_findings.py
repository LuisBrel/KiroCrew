#!/usr/bin/env python3
"""Validate threat-model coverage and security finding quality."""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import re
import sys
from pathlib import Path, PurePosixPath


RULES = {
    "SEC001": (
        "ERROR", "Security ledger must be a JSON object with required fields.",
        "Scope, threat model, coverage, findings, and limitations form one review record.",
        "Use assets/templates/security-findings.json and fill the named field.",
    ),
    "SEC002": (
        "ERROR", "Review timestamp or target metadata is invalid.",
        "Findings must map to an identified repository revision and non-empty scope.",
        "Record a timezone-aware timestamp, repository, refs, and scoped paths.",
    ),
    "THR001": (
        "ERROR", "Threat model is incomplete.",
        "Assets, attackers, entry points, and trust boundaries determine reachability.",
        "Add at least one concrete entry to every required threat-model list.",
    ),
    "COV001": (
        "ERROR", "Required review-lens coverage is missing, invalid, or duplicated.",
        "A threat-focused review must explicitly address all nine lenses.",
        "Record each required lens once with status and concrete evidence.",
    ),
    "COV002": (
        "ERROR", "Blocked coverage is not named in limitations.",
        "A blocked lens is a material review boundary, not an implicit pass.",
        "Add a limitation naming the blocked lens and unavailable evidence.",
    ),
    "FND001": (
        "ERROR", "Finding metadata is missing, invalid, or duplicated.",
        "Stable IDs, severity, confidence, status, title, and CWE make findings triageable.",
        "Complete the finding using the defined enums and ID formats.",
    ),
    "LOC001": (
        "ERROR", "Finding file or line range is invalid.",
        "Code-review findings need repository-relative evidence at a real positive line range.",
        "Use a relative path with line_start >=1 and line_end >= line_start.",
    ),
    "EVD001": (
        "ERROR", "Finding evidence or attacker precondition is too vague.",
        "A reportable vulnerability identifies the missing control and realistic attacker capability.",
        "State the concrete code behavior and attacker-controlled input/capability.",
    ),
    "QUAL001": (
        "ERROR", "Attack path, impact, remediation, or verification is incomplete.",
        "A useful finding must be reachable, consequential, fixable, and testable.",
        "Provide at least two attack steps and concrete impact, control, and regression test.",
    ),
    "QUAL002": (
        "ERROR", "Critical/high finding has low confidence.",
        "Low-confidence candidates are review questions, not confirmed high-impact findings.",
        "Confirm reachability or lower/reframe the candidate until evidence improves.",
    ),
    "ORD001": (
        "ERROR", "Findings are not ordered by severity.",
        "Security reports lead with the highest credible risk.",
        "Order critical, high, medium, low, then info.",
    ),
    "NOF001": (
        "ERROR", "Result and findings/no-findings rationale are inconsistent.",
        "No-findings requires zero findings, complete coverage, and a concrete review rationale.",
        "Use result findings with entries, or no-findings with rationale and no entries.",
    ),
}

REQUIRED_LENSES = (
    "input-validation",
    "authentication-authorization",
    "secrets",
    "data-exposure",
    "injection",
    "cryptography-session",
    "file-network-boundaries",
    "business-logic",
    "dependencies-configuration",
)
COVERAGE_STATUS = {"checked", "not-applicable", "blocked"}
SEVERITIES = {"critical", "high", "medium", "low", "info"}
SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
CONFIDENCE = {"high", "medium", "low"}
FINDING_STATUS = {"open", "fixed", "accepted-risk", "false-positive"}
CWE = re.compile(r"^(?:CWE-\d+|none)$")
FINDING_ID = re.compile(r"^SEC-\d{3,}$")
DRIVE_PATH = re.compile(r"^[A-Za-z]:[\\/]")


def parse_timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def finding(rule, message):
    severity, _, _, fix = RULES[rule]
    return (severity, rule, 1, 1, message, fix)


def nonempty_list(value):
    return (
        isinstance(value, list) and bool(value)
        and all(isinstance(item, str) and item.strip() for item in value)
    )


def relative_repo_path(value):
    if not isinstance(value, str) or not value.strip():
        return False
    normalized = value.replace("\\", "/")
    path = PurePosixPath(normalized)
    return (
        not normalized.startswith("/")
        and not DRIVE_PATH.match(value)
        and ".." not in path.parts
        and "\x00" not in value
    )


def normalize_repo_path(value):
    return str(PurePosixPath(value.replace("\\", "/")))


def path_in_scope(value, scope):
    if not relative_repo_path(value):
        return False
    candidate = normalize_repo_path(value)
    for entry in scope:
        if not relative_repo_path(entry):
            continue
        root = normalize_repo_path(entry).rstrip("/")
        if root == "." or candidate == root or candidate.startswith(root + "/"):
            return True
    return False


def validate(ledger):
    out = []
    if not isinstance(ledger, dict):
        return [finding("SEC001", "top-level value is not an object")]
    for key in ("title", "reviewed_at", "result", "target", "threat_model",
                "coverage", "findings", "no_findings_rationale", "limitations"):
        if key not in ledger or ledger.get(key) is None or (
            key == "title" and not ledger.get(key)
        ):
            out.append(finding("SEC001", "missing or empty field: %s" % key))

    if parse_timestamp(ledger.get("reviewed_at")) is None:
        out.append(finding("SEC002", "reviewed_at must include an ISO timezone"))
    target = ledger.get("target")
    if not isinstance(target, dict):
        out.append(finding("SEC002", "target must be an object"))
        target = {}
    for key in ("repository", "base_ref", "head_ref"):
        if not isinstance(target.get(key), str) or not target.get(key).strip():
            out.append(finding("SEC002", "target.%s is empty" % key))
    target_scope = target.get("scope")
    if (not nonempty_list(target_scope)
            or any(not relative_repo_path(path) for path in target_scope)
            or (isinstance(target_scope, list)
                and len({normalize_repo_path(path) for path in target_scope})
                != len(target_scope))):
        out.append(finding(
            "SEC002", "target.scope must contain unique repository-relative paths"))
        target_scope = []

    threat = ledger.get("threat_model")
    if not isinstance(threat, dict):
        out.append(finding("THR001", "threat_model must be an object"))
        threat = {}
    for key in ("assets", "attackers", "entry_points", "trust_boundaries"):
        if not nonempty_list(threat.get(key)):
            out.append(finding("THR001", "threat_model.%s is empty or invalid" % key))
    out_of_scope = threat.get("out_of_scope")
    if (not isinstance(out_of_scope, list)
            or any(not isinstance(item, str) or not item.strip()
                   for item in out_of_scope)):
        out.append(finding("THR001", "threat_model.out_of_scope must be a list"))

    coverage = ledger.get("coverage")
    if not isinstance(coverage, list):
        out.append(finding("COV001", "coverage must be a list"))
        coverage = []
    coverage_by_lens = {}
    for index, item in enumerate(coverage, 1):
        if not isinstance(item, dict):
            out.append(finding("COV001", "coverage %d is not an object" % index))
            continue
        lens = item.get("lens")
        status = item.get("status")
        evidence = item.get("evidence")
        if (lens not in REQUIRED_LENSES or lens in coverage_by_lens
                or status not in COVERAGE_STATUS
                or not isinstance(evidence, str) or len(evidence.strip()) < 20):
            out.append(finding("COV001", "coverage %d has invalid metadata" % index))
        if isinstance(lens, str) and lens not in coverage_by_lens:
            coverage_by_lens[lens] = item
    for lens in REQUIRED_LENSES:
        if lens not in coverage_by_lens:
            out.append(finding("COV001", "missing coverage lens %s" % lens))

    limitations = ledger.get("limitations")
    if (not isinstance(limitations, list)
            or any(not isinstance(item, str) or not item.strip()
                   for item in limitations)):
        out.append(finding("SEC001", "limitations must be a string list"))
        limitations = []
    limitation_text = " ".join(
        item for item in limitations if isinstance(item, str)
    ).lower()
    for lens, item in coverage_by_lens.items():
        if item.get("status") == "blocked" and lens not in limitation_text:
            out.append(finding("COV002", "blocked lens %s absent from limitations" %
                               lens))

    findings = ledger.get("findings")
    if not isinstance(findings, list):
        out.append(finding("FND001", "findings must be a list"))
        findings = []
    ids = set()
    ranks = []
    for index, item in enumerate(findings, 1):
        if not isinstance(item, dict):
            out.append(finding("FND001", "finding %d is not an object" % index))
            continue
        fid = item.get("id")
        severity = item.get("severity")
        confidence = item.get("confidence")
        invalid = (
            not isinstance(fid, str) or not FINDING_ID.match(fid) or fid in ids
            or severity not in SEVERITIES or confidence not in CONFIDENCE
            or item.get("status") not in FINDING_STATUS
            or not isinstance(item.get("title"), str) or not item.get("title").strip()
            or not isinstance(item.get("cwe"), str) or not CWE.match(item.get("cwe"))
        )
        if invalid:
            out.append(finding("FND001", "finding %d has invalid metadata" % index))
        if isinstance(fid, str):
            ids.add(fid)
        if severity in SEVERITY_RANK:
            ranks.append(SEVERITY_RANK[severity])

        line_start = item.get("line_start")
        line_end = item.get("line_end")
        file_value = item.get("file")
        if (not relative_repo_path(file_value)
                or not path_in_scope(file_value, target_scope)
                or type(line_start) is not int or line_start < 1
                or type(line_end) is not int or line_end < line_start):
            out.append(finding("LOC001", "%s has invalid file/line range" %
                               (fid or index)))

        evidence = item.get("evidence")
        attacker = item.get("attacker")
        if (not isinstance(evidence, str) or len(evidence.strip()) < 40
                or not isinstance(attacker, str) or len(attacker.strip()) < 20):
            out.append(finding("EVD001", "%s evidence/attacker is too vague" %
                               (fid or index)))

        attack_path = item.get("attack_path")
        impact = item.get("impact")
        remediation = item.get("remediation")
        verification = item.get("verification")
        if (not isinstance(attack_path, list) or len(attack_path) < 2
                or any(not isinstance(step, str) or len(step.strip()) < 10
                       for step in attack_path)
                or not isinstance(impact, str) or len(impact.strip()) < 20
                or not isinstance(remediation, str) or len(remediation.strip()) < 30
                or not isinstance(verification, str) or len(verification.strip()) < 30):
            out.append(finding("QUAL001", "%s quality fields are incomplete" %
                               (fid or index)))
        if severity in {"critical", "high"} and confidence == "low":
            out.append(finding("QUAL002", "%s is %s with low confidence" %
                               (fid or index, severity)))

    if ranks != sorted(ranks):
        out.append(finding("ORD001", "finding severities are not descending"))

    result = ledger.get("result")
    rationale = ledger.get("no_findings_rationale")
    if result not in {"findings", "no-findings"}:
        out.append(finding("NOF001", "invalid result %r" % result))
    elif result == "findings" and not findings:
        out.append(finding("NOF001", "result=findings but findings is empty"))
    elif result == "no-findings":
        if findings:
            out.append(finding("NOF001", "result=no-findings but findings exist"))
        if not isinstance(rationale, str) or len(rationale.strip()) < 40:
            out.append(finding("NOF001", "no-findings rationale is too short"))
        if any(item.get("status") == "blocked" for item in coverage_by_lens.values()):
            out.append(finding("NOF001", "no-findings cannot have blocked coverage"))
        if not any(item.get("status") == "checked"
                   for item in coverage_by_lens.values()):
            out.append(finding("NOF001", "no-findings requires at least one checked lens"))
    return out


def print_findings(findings):
    for severity, rule, line, col, message, fix in findings:
        print("%s  %s  %d:%d  %s" % (severity, rule, line, col, message))
        print("  fix: %s" % fix)


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise ValueError("cannot read %s: %s" % (path, exc))
    except json.JSONDecodeError as exc:
        raise ValueError("invalid JSON at %d:%d: %s" %
                         (exc.lineno, exc.colno, exc.msg))


def valid_coverage():
    return [
        {"lens": lens, "status": "checked",
         "evidence": "Reviewed the relevant source, callers, configuration, and negative paths."}
        for lens in REQUIRED_LENSES
    ]


VALID = {
    "title": "Authorization review",
    "reviewed_at": "2026-07-29T11:00:00+02:00",
    "result": "findings",
    "target": {
        "repository": "example/billing", "base_ref": "abc1234",
        "head_ref": "def5678", "scope": ["src/routes/export.py"],
    },
    "threat_model": {
        "assets": ["Tenant invoice PDFs"],
        "attackers": ["Authenticated user in another tenant"],
        "entry_points": ["GET /exports/{invoice_id}"],
        "trust_boundaries": ["Tenant route to object storage key"],
        "out_of_scope": ["Compromised storage administrator"],
    },
    "coverage": valid_coverage(),
    "findings": [
        {"id": "SEC-001", "title": "Missing tenant ownership check",
         "severity": "high", "confidence": "high", "status": "open",
         "cwe": "CWE-639", "file": "src/routes/export.py",
         "line_start": 88, "line_end": 92,
         "evidence": "The route loads invoice_id globally and returns its storage key without comparing the record tenant to the authenticated tenant.",
         "attacker": "Authenticated ordinary user in a different tenant.",
         "attack_path": [
             "Authenticate in tenant A and submit a valid tenant B invoice ID.",
             "The global lookup resolves tenant B and returns that invoice PDF.",
         ],
         "impact": "Cross-tenant invoice and billing address disclosure.",
         "remediation": "Load by authenticated tenant_id plus invoice_id and use a uniform not-found response.",
         "verification": "Integration test with tenant A session and tenant B ID returns 404 without a storage fetch."}
    ],
    "no_findings_rationale": "",
    "limitations": ["Storage bucket policy was not available."],
}


def self_test():
    passed = 0
    failed = 0

    def check(name, condition, detail=""):
        nonlocal passed, failed
        if condition:
            passed += 1
            print("PASS  %s" % name)
        else:
            failed += 1
            print("FAIL  %s%s" % (name, ": " + detail if detail else ""))

    def rules_of(value):
        return {item[1] for item in validate(value)}

    check("valid ledger passes", not validate(copy.deepcopy(VALID)),
          str(validate(copy.deepcopy(VALID))))
    check("non-object fires SEC001", "SEC001" in rules_of([]))
    cases = []
    bad = copy.deepcopy(VALID); bad["reviewed_at"] = "today"; cases.append(("target", bad, "SEC002"))
    bad = copy.deepcopy(VALID); bad["threat_model"]["assets"] = []; cases.append(("threat", bad, "THR001"))
    bad = copy.deepcopy(VALID); bad["coverage"].pop(); cases.append(("coverage", bad, "COV001"))
    bad = copy.deepcopy(VALID); bad["coverage"][0]["status"] = "blocked"; bad["limitations"] = []; cases.append(("blocked", bad, "COV002"))
    bad = copy.deepcopy(VALID); bad["findings"][0]["cwe"] = "SQLI"; cases.append(("finding", bad, "FND001"))
    bad = copy.deepcopy(VALID); bad["findings"][0]["file"] = "../secret.py"; cases.append(("location", bad, "LOC001"))
    bad = copy.deepcopy(VALID); bad["findings"][0]["evidence"] = "suspicious"; cases.append(("evidence", bad, "EVD001"))
    bad = copy.deepcopy(VALID); bad["findings"][0]["attack_path"] = []; cases.append(("quality", bad, "QUAL001"))
    bad = copy.deepcopy(VALID); bad["findings"][0]["confidence"] = "low"; cases.append(("confidence", bad, "QUAL002"))
    for name, value, rule in cases:
        got = rules_of(value)
        check(name + " fires " + rule, rule in got, str(sorted(got)))

    unordered = copy.deepcopy(VALID)
    low = copy.deepcopy(unordered["findings"][0])
    low.update(id="SEC-002", severity="low")
    critical = copy.deepcopy(unordered["findings"][0])
    critical.update(id="SEC-003", severity="critical")
    unordered["findings"] = [low, critical]
    check("severity order fires ORD001", "ORD001" in rules_of(unordered))

    no_findings = copy.deepcopy(VALID)
    no_findings.update(
        result="no-findings", findings=[],
        no_findings_rationale=(
            "All required lenses were reviewed in the stated source scope; "
            "no reachable security boundary failure was established."
        ),
    )
    check("complete no-findings report passes", not validate(no_findings),
          str(validate(no_findings)))
    bad = copy.deepcopy(no_findings)
    bad["no_findings_rationale"] = ""
    check("empty rationale fires NOF001", "NOF001" in rules_of(bad))

    bad = copy.deepcopy(VALID); bad["target"]["scope"] = ["C:/repo/src"]
    check("absolute target scope is rejected", "SEC002" in rules_of(bad))
    bad = copy.deepcopy(VALID); bad["findings"][0]["file"] = "tests/export_test.py"
    check("finding outside declared scope is rejected", "LOC001" in rules_of(bad))
    bad = copy.deepcopy(VALID); bad["findings"][0]["line_start"] = True
    check("boolean line number is rejected", "LOC001" in rules_of(bad))
    scoped = copy.deepcopy(VALID); scoped["target"]["scope"] = ["src/routes"]
    check("finding under scoped directory passes location gate",
          "LOC001" not in rules_of(scoped), str(validate(scoped)))
    bad = copy.deepcopy(no_findings)
    for coverage_item in bad["coverage"]:
        coverage_item["status"] = "not-applicable"
    check("all-not-applicable no-findings result is rejected",
          "NOF001" in rules_of(bad))

    total = passed + failed
    print("\n%d cases, %d passed, %d failed" % (total, passed, failed))
    print("RESULT: %s" % ("PASS" if failed == 0 else "FAIL"))
    return 0 if failed == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Validate security review coverage and finding quality.")
    parser.add_argument("ledger", nargs="?")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--list-rules", action="store_true")
    parser.add_argument("--explain", metavar="RULE_ID")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.list_rules:
        for rule in sorted(RULES):
            print("%s  %s  %s" % (RULES[rule][0], rule, RULES[rule][1]))
        return 0
    if args.explain:
        if args.explain not in RULES:
            print("error: unknown rule %s" % args.explain, file=sys.stderr)
            return 2
        severity, summary, rationale, fix = RULES[args.explain]
        print("%s %s\n%s\nFix: %s" % (severity, summary, rationale, fix))
        return 0
    if not args.ledger:
        parser.print_usage(sys.stderr)
        return 2
    try:
        ledger = load_json(args.ledger)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    try:
        findings = validate(ledger)
    except (TypeError, AttributeError, UnicodeError) as exc:
        # A wrong JSON type (a list where a string belongs) is invalid input, not a gate verdict.
        print("error: invalid input shape: %s" % exc, file=sys.stderr)
        return 2
    print_findings(findings)
    if findings:
        print("RESULT: FAIL (%d finding%s)" %
              (len(findings), "" if len(findings) == 1 else "s"))
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
