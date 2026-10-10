#!/usr/bin/env python3
"""Validate repository health evidence and exact action approvals."""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path


RULES = {
    "REP001": (
        "ERROR", "Repository report must be a JSON object with required fields.",
        "Repository state, coverage, evidence, actions, and limitations form one audit record.",
        "Use assets/templates/repo-report.json and fill the named field.",
    ),
    "REP002": (
        "ERROR", "Capture time, adapter, or rung is invalid.",
        "Repository state changes quickly and tool coverage must be explicit.",
        "Use a timezone-aware ISO timestamp, supported adapter, and rung 1..4.",
    ),
    "GIT001": (
        "ERROR", "Local Git snapshot metadata is invalid.",
        "Branch, HEAD, worktree, upstream, and ahead/behind identify the inspected state.",
        "Record the native Git snapshot without modifying the worktree.",
    ),
    "COV001": (
        "ERROR", "Coverage map is incomplete or invalid.",
        "Git, issues, pull requests, CI, and releases must each disclose checked/unavailable/not-applicable.",
        "Complete every coverage dimension.",
    ),
    "COV002": (
        "ERROR", "Unavailable coverage is not named in limitations.",
        "Silent gaps read as healthy systems rather than unobserved systems.",
        "Add a limitation naming each unavailable dimension.",
    ),
    "COV003": (
        "ERROR", "Checked coverage lacks timestamped evidence.",
        "A checked label without an observation can hide stale or invented coverage.",
        "Add at least one valid coverage_evidence record for every checked dimension.",
    ),
    "FND001": (
        "ERROR", "Finding metadata is missing, invalid, or duplicated.",
        "A finding needs category, severity, status, summary, impact, action, and evidence.",
        "Complete the finding with one actionable condition.",
    ),
    "EVD001": (
        "ERROR", "Finding evidence is missing or invalid.",
        "Commands, paths, or URLs with timestamps make repository claims reproducible.",
        "Add at least one timestamped evidence record.",
    ),
    "ACT001": (
        "ERROR", "Action envelope metadata is missing, invalid, or duplicated.",
        "Every mutation must bind one action kind, target, exact payload, and scope.",
        "Complete assets/templates/action-envelope.json.",
    ),
    "ACT002": (
        "ERROR", "Executed action lacks prior exact approval.",
        "Approval is mandatory before repository mutation and applies only once.",
        "Do not execute; obtain approval for this exact target and payload.",
    ),
    "ACT003": (
        "ERROR", "Action payload SHA-256 does not match exact_payload.",
        "The hash is what invalidates approval after any edit.",
        "Recompute SHA-256 and request approval again if content changed.",
    ),
    "ACT004": (
        "ERROR", "Approved/executed action timestamps or result are incomplete.",
        "The record must prove approval preceded one execution and identify its result.",
        "Record timezone-aware approved_at/executed_at and the execution result.",
    ),
    "ACT005": (
        "ERROR", "Action is a manual-only history or policy mutation.",
        "Force pushes, history rewriting, protection changes, and secret changes exceed this desk's execution boundary.",
        "Remove the action envelope and provide explicit manual instructions outside this skill.",
    ),
}

ADAPTERS = {"native-git", "github-mcp", "existing-github-client", "manual"}
COVERAGE = {"checked", "unavailable", "not-applicable"}
WORKTREE = {"clean", "dirty", "unavailable"}
CATEGORIES = {
    "worktree", "branches", "issues", "pull-requests", "ci", "releases",
    "security", "dependencies", "history", "other",
}
SEVERITIES = {"critical", "high", "medium", "low", "info"}
STATUSES = {"open", "blocked", "resolved", "accepted-risk"}
EVIDENCE_TYPES = {"command", "path", "url", "log", "manual"}
SCOPES = {"local", "remote"}
ACTION_KINDS = {
    "commit", "amend", "rebase", "reset", "stash", "switch", "fetch", "pull",
    "push", "tag", "release", "create-issue", "edit-issue", "comment", "close",
    "create-pr", "edit-pr", "review-pr", "merge", "rerun-ci", "cancel-ci",
    "delete-branch", "other",
}
HEAD = re.compile(r"^[0-9a-f]{7,64}$", re.IGNORECASE)
SHA256 = re.compile(r"^[0-9a-f]{64}$", re.IGNORECASE)
UNSUPPORTED_ACTION_KINDS = {"amend", "rebase", "reset"}
UNSUPPORTED_ACTION = re.compile(
    r"(?:\bforce(?:d)?[- ]push\b|\bhistory rewrite\b|\brewrite history\b|"
    r"\bgit\s+(?:filter-branch|filter-repo)\b|\bgit\s+reflog\s+expire\b|"
    r"\bgit\s+push\b[^\r\n]*(?:--force(?:-with-lease)?\b|(?<!\S)-f(?!\S)|"
    r"(?:^|\s)\+\S)|\bbranch protection\b|\brepository secret\b|"
    r"\bgit\s+(?:reset|rebase)\b|\bgit\s+commit\b[^\r\n]*--amend\b|"
    r"\bgit\s+push\b[^\r\n]*--mirror\b)",
    re.IGNORECASE,
)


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


def valid_evidence_record(value, captured_at):
    if not isinstance(value, dict):
        return False
    observed_at = parse_timestamp(value.get("observed_at"))
    return (
        value.get("type") in EVIDENCE_TYPES
        and isinstance(value.get("source"), str)
        and bool(value.get("source").strip())
        and observed_at is not None
        and (captured_at is None or observed_at <= captured_at)
        and isinstance(value.get("detail"), str)
        and bool(value.get("detail").strip())
    )


def validate(report):
    out = []
    if not isinstance(report, dict):
        return [finding("REP001", "top-level value is not an object")]
    for key in ("repository", "captured_at", "adapter", "local", "coverage",
                "coverage_evidence", "findings", "actions", "limitations"):
        if key not in report or report.get(key) is None or (
            key == "repository" and not report.get(key)
        ):
            out.append(finding("REP001", "missing or empty field: %s" % key))

    if (not isinstance(report.get("repository"), str)
            or not report.get("repository").strip()):
        out.append(finding("REP001", "repository must be a non-empty string"))
    captured_at = parse_timestamp(report.get("captured_at"))
    if captured_at is None:
        out.append(finding("REP002", "captured_at must include an ISO timezone"))
    if report.get("adapter") not in ADAPTERS:
        out.append(finding("REP002", "invalid adapter %r" % report.get("adapter")))
    adapter_rung = report.get("adapter_rung")
    if type(adapter_rung) is not int or adapter_rung not in (1, 2, 3, 4):
        out.append(finding("REP002", "adapter_rung must be 1..4"))

    local = report.get("local")
    if not isinstance(local, dict):
        out.append(finding("GIT001", "local must be an object"))
        local = {}
    for key in ("path", "branch", "upstream"):
        if not isinstance(local.get(key), str) or not local.get(key).strip():
            out.append(finding("GIT001", "local.%s is empty" % key))
    if local.get("worktree") not in WORKTREE:
        out.append(finding("GIT001", "invalid worktree %r" %
                           local.get("worktree")))
    if not HEAD.match(str(local.get("head", ""))) and local.get("head") != "unavailable":
        out.append(finding("GIT001", "invalid HEAD %r" % local.get("head")))
    for key in ("ahead", "behind"):
        if type(local.get(key)) is not int or local.get(key) < 0:
            out.append(finding("GIT001", "local.%s must be a non-negative integer" %
                               key))

    coverage = report.get("coverage")
    dimensions = ("git", "issues", "pull_requests", "ci", "releases")
    if not isinstance(coverage, dict):
        out.append(finding("COV001", "coverage must be an object"))
        coverage = {}
    for dimension in dimensions:
        if coverage.get(dimension) not in COVERAGE:
            out.append(finding("COV001", "%s coverage=%r" %
                               (dimension, coverage.get(dimension))))
    if (coverage.get("git") == "checked"
            and not HEAD.match(str(local.get("head", "")))):
        out.append(finding("GIT001", "checked Git coverage requires a real HEAD"))
    if report.get("adapter") == "native-git":
        for dimension in ("issues", "pull_requests", "ci", "releases"):
            if coverage.get(dimension) == "checked":
                out.append(finding(
                    "COV001", "native-git cannot check remote %s state" % dimension))

    coverage_evidence = report.get("coverage_evidence")
    if not isinstance(coverage_evidence, dict):
        out.append(finding("COV003", "coverage_evidence must be an object"))
        coverage_evidence = {}
    for dimension in dimensions:
        records = coverage_evidence.get(dimension)
        if not isinstance(records, list):
            out.append(finding(
                "COV003", "coverage_evidence.%s must be a list" % dimension))
            continue
        if coverage.get(dimension) == "checked" and not records:
            out.append(finding(
                "COV003", "%s is checked without coverage evidence" % dimension))
        for record in records:
            if not valid_evidence_record(record, captured_at):
                out.append(finding(
                    "COV003", "%s has invalid or future coverage evidence" %
                    dimension))

    limitations = report.get("limitations")
    if (not isinstance(limitations, list)
            or any(not isinstance(item, str) or not item.strip()
                   for item in limitations)):
        out.append(finding("REP001", "limitations must be a string list"))
        limitations = []
    limitation_text = " ".join(
        item for item in limitations if isinstance(item, str)
    ).lower().replace("_", " ")
    labels = {
        "git": "git", "issues": "issue", "pull_requests": "pull request",
        "ci": "ci", "releases": "release",
    }
    for dimension, label in labels.items():
        if coverage.get(dimension) == "unavailable" and not re.search(r"\b" + re.escape(label), limitation_text):
            out.append(finding("COV002", "%s unavailable but absent from limitations" %
                               dimension))

    findings = report.get("findings")
    if not isinstance(findings, list):
        out.append(finding("FND001", "findings must be a list"))
        findings = []
    finding_ids = set()
    for index, item in enumerate(findings, 1):
        if not isinstance(item, dict):
            out.append(finding("FND001", "finding %d is not an object" % index))
            continue
        fid = item.get("id")
        invalid = (
            not isinstance(fid, str) or not re.match(r"^R[1-9]\d*$", fid)
            or fid in finding_ids
            or item.get("category") not in CATEGORIES
            or item.get("severity") not in SEVERITIES
            or item.get("status") not in STATUSES
            or not isinstance(item.get("summary"), str) or not item.get("summary").strip()
            or not isinstance(item.get("impact"), str) or not item.get("impact").strip()
            or not isinstance(item.get("recommended_action"), str)
            or not item.get("recommended_action").strip()
        )
        if invalid:
            out.append(finding("FND001", "finding %d has invalid metadata" % index))
        if isinstance(fid, str):
            finding_ids.add(fid)
        evidence = item.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            out.append(finding("EVD001", "%s has no evidence" % (fid or index)))
            continue
        for evidence_item in evidence:
            if not isinstance(evidence_item, dict):
                out.append(finding("EVD001", "%s evidence is not an object" %
                                   (fid or index)))
                continue
            if not valid_evidence_record(evidence_item, captured_at):
                out.append(finding("EVD001", "%s has invalid evidence" %
                                   (fid or index)))

    actions = report.get("actions")
    if not isinstance(actions, list):
        out.append(finding("ACT001", "actions must be a list"))
        actions = []
    action_ids = set()
    for index, action in enumerate(actions, 1):
        if not isinstance(action, dict):
            out.append(finding("ACT001", "action %d is not an object" % index))
            continue
        aid = action.get("id")
        payload = action.get("exact_payload")
        supplied_hash = action.get("payload_sha256")
        kind = action.get("kind")
        invalid = (
            not isinstance(aid, str) or not re.match(r"^A[1-9]\d*$", aid)
            or aid in action_ids or action.get("scope") not in SCOPES
            or kind not in ACTION_KINDS
            or not isinstance(action.get("target"), str)
            or not action.get("target").strip()
            or not isinstance(payload, str) or not payload.strip()
            or not isinstance(action.get("approved"), bool)
            or not isinstance(action.get("executed"), bool)
        )
        if invalid:
            out.append(finding("ACT001", "action %d has invalid metadata" % index))
        if isinstance(aid, str):
            action_ids.add(aid)
        action_text = "%s\n%s" % (
            action.get("target") if isinstance(action.get("target"), str) else "",
            payload if isinstance(payload, str) else "",
        )
        if kind in UNSUPPORTED_ACTION_KINDS or UNSUPPORTED_ACTION.search(action_text):
            out.append(finding("ACT005", "%s is manual-only" % (aid or index)))

        expected_hash = (
            hashlib.sha256(payload.encode("utf-8")).hexdigest()
            if isinstance(payload, str) else ""
        )
        if not isinstance(supplied_hash, str) or not SHA256.match(supplied_hash) or (
            supplied_hash.lower() != expected_hash
        ):
            out.append(finding("ACT003", "%s payload hash mismatch" %
                               (aid or index)))

        approved = action.get("approved") is True
        executed = action.get("executed") is True
        approved_at = parse_timestamp(action.get("approved_at"))
        executed_at = parse_timestamp(action.get("executed_at"))
        if approved and approved_at is None:
            out.append(finding("ACT004", "%s approved without approved_at" %
                               (aid or index)))
        if not approved and action.get("approved_at") not in (None, ""):
            out.append(finding("ACT004", "%s has approved_at but approved=false" %
                               (aid or index)))
        if (approved_at is not None and captured_at is not None
                and approved_at > captured_at):
            out.append(finding("ACT004", "%s approval is after report capture" %
                               (aid or index)))
        if executed and not approved:
            out.append(finding("ACT002", "%s executed without approval" %
                               (aid or index)))
        if executed and (
            approved_at is None or executed_at is None
            or executed_at < approved_at
            or (captured_at is not None and executed_at > captured_at)
            or not isinstance(action.get("result"), str)
            or not action.get("result").strip()
        ):
            out.append(finding("ACT004", "%s execution audit is incomplete" %
                               (aid or index)))
        if not executed and (
            action.get("executed_at") not in (None, "")
            or action.get("result") not in (None, "")
        ):
            out.append(finding(
                "ACT004", "%s has execution data but executed=false" %
                (aid or index)))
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


VALID = {
    "repository": "example/widgets",
    "captured_at": "2026-07-29T10:20:00+02:00",
    "adapter": "native-git", "adapter_rung": 3,
    "local": {
        "path": "C:/work/widgets", "branch": "main", "head": "abc1234",
        "worktree": "dirty", "upstream": "origin/main", "ahead": 1, "behind": 0,
    },
    "coverage": {
        "git": "checked", "issues": "unavailable",
        "pull_requests": "unavailable", "ci": "unavailable",
        "releases": "unavailable",
    },
    "coverage_evidence": {
        "git": [
            {"type": "command", "source": "git status --short --branch",
             "observed_at": "2026-07-29T10:20:00+02:00",
             "detail": "Branch, worktree, upstream, and HEAD inspected."}
        ],
        "issues": [],
        "pull_requests": [],
        "ci": [],
        "releases": [],
    },
    "findings": [
        {"id": "R1", "category": "worktree", "severity": "info",
         "status": "open", "summary": "User changes exist.",
         "impact": "A broad mutation could overwrite them.",
         "recommended_action": "Preserve and scope edits.",
         "evidence": [
             {"type": "command", "source": "git status --short",
              "observed_at": "2026-07-29T10:20:00+02:00",
              "detail": "Two tracked paths changed."}
         ]}
    ],
    "actions": [],
    "limitations": [
        "Issues unavailable.", "Pull requests unavailable.",
        "CI unavailable.", "Releases unavailable.",
    ],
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

    check("valid report passes", not validate(copy.deepcopy(VALID)),
          str(validate(copy.deepcopy(VALID))))
    check("non-object fires REP001", "REP001" in rules_of([]))
    cases = []
    bad = copy.deepcopy(VALID); bad["captured_at"] = "today"; cases.append(("capture", bad, "REP002"))
    bad = copy.deepcopy(VALID); bad["local"]["head"] = "no"; cases.append(("git", bad, "GIT001"))
    bad = copy.deepcopy(VALID); bad["coverage"].pop("ci"); cases.append(("coverage", bad, "COV001"))
    bad = copy.deepcopy(VALID); bad["limitations"] = []; cases.append(("gap", bad, "COV002"))
    bad = copy.deepcopy(VALID); bad["coverage_evidence"]["git"] = []; cases.append(
        ("coverage evidence", bad, "COV003"))
    bad = copy.deepcopy(VALID); bad["findings"][0]["severity"] = "urgent"; cases.append(("finding", bad, "FND001"))
    bad = copy.deepcopy(VALID); bad["findings"][0]["evidence"] = []; cases.append(("evidence", bad, "EVD001"))
    for name, value, rule in cases:
        got = rules_of(value)
        check(name + " fires " + rule, rule in got, str(sorted(got)))

    payload = "comment exact text"
    action = {
        "id": "A1", "scope": "remote", "kind": "comment",
        "target": "example/widgets PR 42", "exact_payload": payload,
        "payload_sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
        "approved": True, "approved_at": "2026-07-29T10:30:00+02:00",
        "executed": True, "executed_at": "2026-07-29T10:31:00+02:00",
        "result": "comment URL",
    }
    approved = copy.deepcopy(VALID)
    approved["actions"] = [action]
    approved["captured_at"] = "2026-07-29T10:32:00+02:00"
    check("approved exact action passes", not validate(approved),
          str(validate(approved)))
    bad = copy.deepcopy(approved); bad["actions"][0]["kind"] = "unknown"; check(
        "bad action metadata fires ACT001", "ACT001" in rules_of(bad))
    bad = copy.deepcopy(approved); bad["actions"][0]["approved"] = False; check(
        "executed without approval fires ACT002", "ACT002" in rules_of(bad))
    bad = copy.deepcopy(approved); bad["actions"][0]["exact_payload"] += "!"; check(
        "edited payload fires ACT003", "ACT003" in rules_of(bad))
    bad = copy.deepcopy(approved); bad["actions"][0]["executed_at"] = None; check(
        "missing execution time fires ACT004", "ACT004" in rules_of(bad))

    proposed = copy.deepcopy(approved)
    proposed["actions"][0].update(
        approved=False, approved_at=None, executed=False, executed_at=None,
        result=None,
    )
    check("unapproved unexecuted proposal passes", not validate(proposed),
          str(validate(proposed)))

    bad = copy.deepcopy(VALID); bad["adapter_rung"] = True
    check("boolean adapter rung is rejected", "REP002" in rules_of(bad))
    bad = copy.deepcopy(VALID); bad["local"]["ahead"] = True
    check("boolean ahead count is rejected", "GIT001" in rules_of(bad))
    bad = copy.deepcopy(VALID); bad["local"]["head"] = "unavailable"
    check("checked Git requires a real HEAD", "GIT001" in rules_of(bad))
    bad = copy.deepcopy(VALID)
    bad["coverage"]["issues"] = "checked"
    bad["coverage_evidence"]["issues"] = [{
        "type": "manual", "source": "issue page",
        "observed_at": "2026-07-29T10:20:00+02:00",
        "detail": "Issue page was inspected manually.",
    }]
    check("native Git cannot claim remote issue coverage",
          "COV001" in rules_of(bad))
    bad = copy.deepcopy(VALID)
    bad["findings"][0]["evidence"][0]["observed_at"] = "2026-07-29T10:21:00+02:00"
    check("finding evidence after capture is rejected", "EVD001" in rules_of(bad))

    bad = copy.deepcopy(proposed)
    bad["actions"][0]["approved_at"] = "2026-07-29T10:30:00+02:00"
    check("unapproved action cannot retain approval time", "ACT004" in rules_of(bad))
    bad = copy.deepcopy(proposed)
    bad["actions"][0]["result"] = "not executed"
    check("unexecuted action cannot retain result", "ACT004" in rules_of(bad))
    bad = copy.deepcopy(approved)
    bad["captured_at"] = "2026-07-29T10:30:30+02:00"
    check("execution after report capture is rejected", "ACT004" in rules_of(bad))
    force_payload = "git push --force origin main"
    bad = copy.deepcopy(proposed)
    bad["actions"][0].update(
        kind="push", exact_payload=force_payload,
        payload_sha256=hashlib.sha256(force_payload.encode("utf-8")).hexdigest(),
    )
    check("force push is blocked as manual-only", "ACT005" in rules_of(bad))
    bad = copy.deepcopy(proposed); bad["actions"][0]["kind"] = "rebase"
    check("history rewrite kind is blocked as manual-only", "ACT005" in rules_of(bad))

    total = passed + failed
    print("\n%d cases, %d passed, %d failed" % (total, passed, failed))
    print("RESULT: %s" % ("PASS" if failed == 0 else "FAIL"))
    return 0 if failed == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Validate repository health reports and action envelopes.")
    parser.add_argument("report", nargs="?")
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
    if not args.report:
        parser.print_usage(sys.stderr)
        return 2
    try:
        report = load_json(args.report)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    try:
        findings = validate(report)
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
