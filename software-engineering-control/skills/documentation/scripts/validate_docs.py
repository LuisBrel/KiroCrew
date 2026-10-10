#!/usr/bin/env python3
"""Validate documentation version and citation evidence. Standard library only."""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

from _shared.source_verification import (
    age_days,
    is_safe_http_url as valid_http_url,
    parse_iso_date as parse_date,
)


RULES = {
    "DOC001": (
        "ERROR", "Evidence ledger must be a JSON object.",
        "Named fields are required to bind an answer to a package and version.",
        "Use assets/templates/docs-evidence.json.",
    ),
    "DOC002": (
        "ERROR", "Required field is missing or invalid.",
        "The answer needs a question, canonical package, ecosystem, dates, and limitations.",
        "Fill the named field with a concrete value.",
    ),
    "DOC003": (
        "ERROR", "adapter_rung must be 1, 2, 3, or 4.",
        "The answer must disclose how documentation was retrieved or degraded.",
        "Record the actual adapter rung.",
    ),
    "VER001": (
        "ERROR", "resolved_version must be an exact numeric version.",
        "latest, main, and ranges do not identify the API behavior being described.",
        "Resolve at least major.minor, such as 4.2 or 4.2.1.",
    ),
    "VER002": (
        "ERROR", "Version basis or evidence is missing.",
        "A version claim needs a lockfile, runtime output, manifest, or explicit user statement.",
        "Record version_basis and the exact evidence.",
    ),
    "VER003": (
        "ERROR", "Manifest-only version evidence needs an explicit caveat.",
        "A manifest constraint or pin is a declared target, not proof of the installed runtime version.",
        "Add version_caveat explaining that installed resolution was not verified.",
    ),
    "SRC001": (
        "ERROR", "At least one documentation source is required.",
        "Model memory and search snippets are not versioned documentation.",
        "Open and record the underlying source.",
    ),
    "SRC002": (
        "ERROR", "Documentation source metadata is invalid.",
        "Source ID, title, URL, official flag, version, and retrieval date are required.",
        "Complete the source record.",
    ),
    "SRC003": (
        "ERROR", "No official source matches the resolved version.",
        "At least one official source must match major/minor or be genuinely version-agnostic.",
        "Retrieve official documentation for the resolved version.",
    ),
    "SRC004": (
        "ERROR", "Documentation retrieval is stale or after the report date.",
        "Current API guidance must fit the declared source-age window.",
        "Retrieve the source again or narrow and label the answer as historical.",
    ),
    "SRC005": (
        "ERROR", "Source IDs must be unique.",
        "Duplicate IDs make claim citations ambiguous.",
        "Give each source one stable D-number.",
    ),
    "CIT001": (
        "ERROR", "Claim metadata is invalid.",
        "Each version-sensitive assertion is a named claim with citation IDs.",
        "Complete the claim ID, text, and citation_ids list.",
    ),
    "CIT002": (
        "ERROR", "Claim cites an unknown source.",
        "A dangling citation cannot support the answer.",
        "Add the source or correct the citation ID.",
    ),
    "CIT003": (
        "ERROR", "Claim has no citation.",
        "Every API behavior, default, or compatibility assertion needs evidence.",
        "Attach at least one source ID.",
    ),
    "CIT004": (
        "ERROR", "Claim lacks an official source compatible with the resolved version.",
        "A suitable source elsewhere in the ledger does not support an uncited claim.",
        "Cite at least one official source matching major/minor or marked genuinely version-agnostic.",
    ),
}

ECOSYSTEMS = {"npm", "pypi", "crates", "maven", "nuget", "go", "other"}
BASES = {"lockfile", "runtime", "manifest", "user"}
EXACT_VERSION = re.compile(r"^v?(\d+)\.(\d+)(?:\.\d+){0,2}(?:[-+._]?[A-Za-z][0-9A-Za-z.-]*|[-+][0-9][0-9A-Za-z.-]*)?$")


def version_pair(value):
    if not isinstance(value, str):
        return None
    match = EXACT_VERSION.match(value.strip())
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def finding(rule, message):
    severity, _, _, fix = RULES[rule]
    return (severity, rule, 1, 1, message, fix)


def validate(ledger):
    out = []
    if not isinstance(ledger, dict):
        return [finding("DOC001", "top-level value is not an object")]

    for key in ("question", "package", "ecosystem", "requested_version",
                "resolved_version", "version_basis", "version_evidence",
                "retrieved_at", "sources", "claims", "limitations"):
        value = ledger.get(key)
        if value is None or value == "" or (
            key in {"sources", "claims"} and not value
        ):
            out.append(finding("DOC002", "missing or empty field: %s" % key))

    for key in ("question", "package", "requested_version", "resolved_version",
                "version_evidence"):
        if not isinstance(ledger.get(key), str) or not ledger.get(key).strip():
            out.append(finding("DOC002", "%s must be a non-empty string" % key))
    if ledger.get("ecosystem") not in ECOSYSTEMS:
        out.append(finding("DOC002", "invalid ecosystem %r" %
                           ledger.get("ecosystem")))
    adapter_rung = ledger.get("adapter_rung")
    if type(adapter_rung) is not int or adapter_rung not in (1, 2, 3, 4):
        out.append(finding("DOC003", "adapter_rung=%r" %
                           ledger.get("adapter_rung")))

    resolved_pair = version_pair(ledger.get("resolved_version"))
    if resolved_pair is None:
        out.append(finding("VER001", "resolved_version=%r" %
                           ledger.get("resolved_version")))
    basis = ledger.get("version_basis")
    evidence = ledger.get("version_evidence")
    if basis not in BASES or not isinstance(evidence, str) or not evidence.strip():
        out.append(finding("VER002", "version_basis=%r version_evidence=%r" %
                           (basis, evidence)))
    if basis == "manifest" and (
        not isinstance(ledger.get("version_caveat"), str)
        or not ledger.get("version_caveat").strip()
    ):
        out.append(finding("VER003", "manifest basis has no version_caveat"))

    report_date = parse_date(ledger.get("retrieved_at"))
    max_age = ledger.get("max_source_age_days")
    if report_date is None or type(max_age) is not int or not 1 <= max_age <= 3650:
        out.append(finding("DOC002", "invalid retrieved_at or max_source_age_days"))

    sources = ledger.get("sources")
    if not isinstance(sources, list) or not sources:
        out.append(finding("SRC001", "sources must be a non-empty list"))
        sources = []
    source_by_id = {}
    duplicates = set()
    official_match = False
    official_compatible_ids = set()
    for index, source in enumerate(sources, 1):
        if not isinstance(source, dict):
            out.append(finding("SRC002", "source %d is not an object" % index))
            continue
        sid = source.get("id")
        if not isinstance(sid, str) or not re.match(r"^D[1-9]\d*$", sid):
            out.append(finding("SRC002", "source %d has invalid id %r" %
                               (index, sid)))
        elif sid in source_by_id:
            duplicates.add(sid)
        else:
            source_by_id[sid] = source
        if not isinstance(source.get("title"), str) or not source.get("title").strip():
            out.append(finding("SRC002", "%s has no title" % (sid or index)))
        if not valid_http_url(source.get("url")):
            out.append(finding("SRC002", "%s invalid URL %r" %
                               (sid or index, source.get("url"))))
        if not isinstance(source.get("official"), bool):
            out.append(finding("SRC002", "%s official must be boolean" %
                               (sid or index)))
        source_version = source.get("version")
        source_pair = version_pair(source_version)
        if source_version != "all" and source_pair is None:
            out.append(finding("SRC002", "%s invalid source version %r" %
                               (sid or index, source_version)))
        if source.get("official") is True and resolved_pair is not None and (
            source_version == "all" or source_pair == resolved_pair
        ):
            official_match = True
            if isinstance(sid, str):
                official_compatible_ids.add(sid)
        source_date = parse_date(source.get("retrieved_at"))
        if source_date is None:
            out.append(finding("SRC002", "%s invalid retrieved_at %r" %
                               (sid or index, source.get("retrieved_at"))))
        elif report_date is not None and type(max_age) is int:
            age = age_days(ledger.get("retrieved_at"), source.get("retrieved_at"))
            if age < 0 or age > max_age:
                out.append(finding("SRC004", "%s retrieval is %d days from report" %
                                   (sid or index, age)))

    for sid in sorted(duplicates):
        out.append(finding("SRC005", "duplicate source id: %s" % sid))
    if not official_match:
        out.append(finding("SRC003", "resolved version %r has no matching official source" %
                           ledger.get("resolved_version")))

    claims = ledger.get("claims")
    if not isinstance(claims, list) or not claims:
        claims = []
    claim_ids = set()
    for index, claim in enumerate(claims, 1):
        if not isinstance(claim, dict):
            out.append(finding("CIT001", "claim %d is not an object" % index))
            continue
        cid = claim.get("id")
        text = claim.get("text")
        citations = claim.get("citation_ids")
        if (not isinstance(cid, str) or not re.match(r"^C[1-9]\d*$", cid)
                or cid in claim_ids or not isinstance(text, str)
                or not text.strip() or not isinstance(citations, list)
                or (isinstance(citations, list)
                    and (any(not isinstance(sid, str) for sid in citations)
                         or len(citations) != len(set(citations))))):
            out.append(finding("CIT001", "claim %d has invalid metadata" % index))
        if isinstance(cid, str):
            claim_ids.add(cid)
        if not isinstance(citations, list) or not citations:
            out.append(finding("CIT003", "%s has no citations" % (cid or index)))
            citations = []
        valid_citations = [sid for sid in citations if isinstance(sid, str)]
        for sid in valid_citations:
            if sid not in source_by_id:
                out.append(finding("CIT002", "%s cites unknown source %s" %
                                   (cid or index, sid)))
        if valid_citations and not any(
            sid in official_compatible_ids for sid in valid_citations
        ):
            out.append(finding(
                "CIT004", "%s has no cited official compatible source" %
                (cid or index)))

    limitations = ledger.get("limitations")
    if (not isinstance(limitations, list)
            or any(not isinstance(item, str) or not item.strip()
                   for item in limitations)):
        out.append(finding("DOC002", "limitations must be a string list"))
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
    "question": "Which option?", "package": "example-sdk", "ecosystem": "pypi",
    "requested_version": ">=4.2,<4.3", "resolved_version": "4.2.1",
    "version_basis": "lockfile", "version_evidence": "uv.lock line 42",
    "retrieved_at": "2026-07-29", "max_source_age_days": 90,
    "adapter_rung": 1,
    "sources": [
        {"id": "D1", "title": "API 4.2",
         "url": "https://docs.example.com/4.2/api", "official": True,
         "version": "4.2", "retrieved_at": "2026-07-29"}
    ],
    "claims": [
        {"id": "C1", "text": "Use timeout_ms.", "citation_ids": ["D1"]}
    ],
    "limitations": ["Async transport excluded."],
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
    check("non-object fires DOC001", "DOC001" in rules_of([]))
    cases = []
    bad = copy.deepcopy(VALID); bad["question"] = ""; cases.append(("required", bad, "DOC002"))
    bad = copy.deepcopy(VALID); bad["adapter_rung"] = 9; cases.append(("rung", bad, "DOC003"))
    bad = copy.deepcopy(VALID); bad["resolved_version"] = "latest"; cases.append(("exact version", bad, "VER001"))
    bad = copy.deepcopy(VALID); bad["version_basis"] = "guess"; cases.append(("basis", bad, "VER002"))
    bad = copy.deepcopy(VALID); bad["sources"] = []; cases.append(("source", bad, "SRC001"))
    bad = copy.deepcopy(VALID); bad["sources"][0]["url"] = "no"; cases.append(("metadata", bad, "SRC002"))
    bad = copy.deepcopy(VALID); bad["sources"][0]["official"] = False; cases.append(("official match", bad, "SRC003"))
    bad = copy.deepcopy(VALID); bad["sources"][0]["retrieved_at"] = "2025-01-01"; cases.append(("stale", bad, "SRC004"))
    bad = copy.deepcopy(VALID); bad["sources"].append(copy.deepcopy(bad["sources"][0])); cases.append(("duplicate", bad, "SRC005"))
    bad = copy.deepcopy(VALID); bad["claims"][0]["id"] = "claim"; cases.append(("claim", bad, "CIT001"))
    bad = copy.deepcopy(VALID); bad["claims"][0]["citation_ids"] = ["D9"]; cases.append(("unknown", bad, "CIT002"))
    bad = copy.deepcopy(VALID); bad["claims"][0]["citation_ids"] = []; cases.append(("uncited", bad, "CIT003"))
    bad = copy.deepcopy(VALID)
    bad["sources"].append({
        "id": "D2", "title": "Community tutorial",
        "url": "https://community.example.org/tutorial", "official": False,
        "version": "4.2", "retrieved_at": "2026-07-29",
    })
    bad["claims"][0]["citation_ids"] = ["D2"]
    cases.append(("claim official source", bad, "CIT004"))
    for name, value, rule in cases:
        got = rules_of(value)
        check(name + " fires " + rule, rule in got, str(sorted(got)))

    prerelease = copy.deepcopy(VALID)
    prerelease["resolved_version"] = "4.2.1-rc.1"
    check("prerelease accepts matching 4.2 docs", not validate(prerelease),
          str(validate(prerelease)))
    four_part = copy.deepcopy(VALID)
    four_part["resolved_version"] = "4.2.1.7"
    check("four-part exact version accepts matching 4.2 docs", not validate(four_part),
          str(validate(four_part)))
    pep440 = copy.deepcopy(VALID)
    pep440["resolved_version"] = "4.2.1.post1"
    check("PEP 440 exact version accepts matching 4.2 docs", not validate(pep440),
          str(validate(pep440)))
    all_versions = copy.deepcopy(VALID)
    all_versions["sources"][0]["version"] = "all"
    check("version-agnostic official spec passes", not validate(all_versions),
          str(validate(all_versions)))
    mismatch = copy.deepcopy(VALID)
    mismatch["sources"][0]["version"] = "4.3"
    check("newer docs do not match older package",
          "SRC003" in rules_of(mismatch), str(validate(mismatch)))

    bad = copy.deepcopy(VALID); bad["adapter_rung"] = True
    check("boolean adapter rung is rejected", "DOC003" in rules_of(bad))
    bad = copy.deepcopy(VALID); bad["max_source_age_days"] = True
    check("boolean source age is rejected", "DOC002" in rules_of(bad))
    bad = copy.deepcopy(VALID); bad["package"] = 42
    check("non-string required field is rejected", "DOC002" in rules_of(bad))
    bad = copy.deepcopy(VALID)
    bad["sources"][0]["url"] = "https://user:secret@docs.example.com/4.2"
    check("credential-bearing documentation URL is rejected",
          "SRC002" in rules_of(bad))
    bad = copy.deepcopy(VALID)
    bad["claims"][0]["citation_ids"] = [{"id": "D1"}]
    check("non-string citation is rejected without crashing",
          "CIT001" in rules_of(bad))
    bad = copy.deepcopy(VALID)
    bad["version_basis"] = "manifest"
    bad["version_evidence"] = "pyproject.toml exact declaration 4.2.1"
    check("manifest basis requires caveat", "VER003" in rules_of(bad))
    declared = copy.deepcopy(bad)
    declared["version_caveat"] = (
        "The manifest declares 4.2.1, but installed runtime resolution was not verified."
    )
    check("manifest basis with explicit caveat passes",
          not validate(declared), str(validate(declared)))

    total = passed + failed
    print("\n%d cases, %d passed, %d failed" % (total, passed, failed))
    print("RESULT: %s" % ("PASS" if failed == 0 else "FAIL"))
    return 0 if failed == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate documentation evidence.")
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
