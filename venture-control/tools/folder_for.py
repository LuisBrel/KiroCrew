#!/usr/bin/env python3
"""Print the sidebar folder, role tag and title prefix for a new Venture chat. It only prints.

    python3 tools/folder_for.py --agent NAME --client SLUG --project SLUG [--json]
    python3 tools/folder_for.py --agent NAME --product SLUG [--json]
    python3 tools/folder_for.py --agent NAME --company [--json]
    python3 tools/folder_for.py --self-test

One chat folder per piece of work, one level under Venture; the role is a tag, never a folder.
A client project's chats go in ``Venture/<client>--<project>``, an own product's in
``Venture/<product>``, and every other chat (the week, admin, finance, growth, pipeline, library)
in ``Venture/Company``. Two hyphens join client and project: a slug never holds two in a row, so
no two client projects, and no client project and product, print the same name. The tag is
``role:<agent>`` and the title starts with ``[<folder name>] ``. The software-engineering-control
chat for the same work uses the same name: its conductor chat goes in
``Software Engineering/<name>/Conductor``, printed as ``swe_folder`` (null for company work), and
the hand-off tells that conductor to pass ``--project <name>``. A slug is lower-case letters,
digits and single hyphens, 2 to 40 characters, the same name as the folder under ``Business/``; a
name that is not a slug is refused with the slug it would become. A folder name that this app
keeps for another use (Conductor, Company, an agent's own folder from setup/session-folders.json,
or an area folder an older version made: Clients, Products, Growth, Pipeline, Library, Finance,
Research, Control) is refused, and so is an agent with no folder there. It reads only
setup/session-folders.json and makes no folder (``--self-test`` writes one temporary file and
removes it); the conductor's yes-first session_create makes the chat folder on its first chat.
Output is UTF-8. Exit codes: 0 printed, 2 bad input (one line on stderr).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = "Venture"
COMPANY = "Company"
CONDUCTOR = "Conductor"
CONDUCTOR_AGENT = "venture-control-conductor"
APP_PREFIX = "venture-control--"
SWE_ROOT = "Software Engineering"
SWE_CONDUCTOR = "Conductor"
TAG_PREFIX = "role:"
JOIN = "--"  # between client and project; a slug never holds two hyphens in a row
MAX_AGENT = 60 - len(TAG_PREFIX)  # the dashboard caps a tag name at 60 characters
AGENT = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MIN_LEN, MAX_LEN = 2, 40
# Area folders older versions made one level under Venture (Research, Finance and Control before 0.13.0, the
# others from 0.13.0 to 0.17.0); an install keeps them, so no new work may take their name.
OLD_AREAS = frozenset({"clients", "products", "growth", "pipeline", "library", "finance", "research", "control"})
FOLDERS = Path(__file__).resolve().parent.parent / "setup" / "session-folders.json"


class BadInput(ValueError):
    """A name that cannot be used."""


def slugify(name: str) -> str:
    """The slug a free-text name would become: accents dropped, lower case, other runs to one hyphen."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")[:MAX_LEN].strip("-")


def slug(name: str, what: str, reserved: frozenset[str] | set[str] = frozenset()) -> str:
    if not isinstance(name, str) or not SLUG.fullmatch(name) or not MIN_LEN <= len(name) <= MAX_LEN:
        hint = slugify(name) if isinstance(name, str) else ""
        usable = SLUG.fullmatch(hint or "-") and len(hint) >= MIN_LEN and hint not in reserved
        tail = f"; try {hint!r}" if usable else ""
        raise BadInput(f"{what} must be a slug of {MIN_LEN} to {MAX_LEN} lower-case letters, digits and single "
                       f"hyphens: {name!r}{tail}")
    return name


def _declared(path: Path) -> list[dict] | None:
    """The folder entries of setup/session-folders.json, or None when it cannot be read."""
    try:
        folders = json.loads(path.read_text(encoding="utf-8"))["folders"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return [f for f in folders if isinstance(f, dict)] if isinstance(folders, list) else None


def reserved_names(path: Path = FOLDERS) -> set[str]:
    """Casefolded folder names under Venture that no piece of work may take.

    Conductor, Company, the old area folders and each folder setup/session-folders.json declares
    one level under Venture. Best effort: when the declaration is missing or unreadable, the fixed
    names still hold.
    """
    names = {CONDUCTOR.casefold(), COMPANY.casefold(), *OLD_AREAS}
    for folder in _declared(path) or []:
        p = folder.get("path")
        if isinstance(p, str) and p.startswith(ROOT + "/") and p.count("/") == 1:
            names.add(p.split("/")[1].casefold())
    return names


def known_agents(path: Path = FOLDERS) -> set[str] | None:
    """The agents with a declared folder (their default agent), or None when the declaration cannot be read."""
    folders = _declared(path)
    if folders is None:
        return None
    return {f["default_agent"] for f in folders if isinstance(f.get("default_agent"), str)} - {CONDUCTOR_AGENT}


def agent_name(agent: str, path: Path = FOLDERS) -> str:
    bare = agent.strip() if isinstance(agent, str) else ""
    bare = bare[len(APP_PREFIX):] if bare.startswith(APP_PREFIX) else bare
    if not AGENT.fullmatch(bare) or len(bare) > MAX_AGENT:
        raise BadInput(f"agent must be a Venture agent name of at most {MAX_AGENT} lower-case letters, digits and "
                       f"single hyphens: {agent!r}")
    if bare in (CONDUCTOR_AGENT, CONDUCTOR.casefold()):
        raise BadInput("the conductor's own chat is opened by the person in Venture/Conductor; folder_for files "
                       "the chats it starts")
    known = known_agents(path)
    if known is not None and bare not in known:
        raise BadInput(f"{bare!r} is not a Venture agent with a folder in setup/session-folders.json")
    return bare


def _work(name: str, agent: str, extra: dict, path: Path) -> dict:
    if name.casefold() in reserved_names(path):
        raise BadInput(f"{name!r} is the name of a folder Venture keeps for another use; choose another slug")
    return {"folder": f"{ROOT}/{name}", "name": name, "agent": agent, "tag": f"{TAG_PREFIX}{agent}",
            "title_prefix": f"[{name}] ", "swe_folder": f"{SWE_ROOT}/{name}/{SWE_CONDUCTOR}", **extra}


def for_client(agent: str, client: str, project: str, path: Path = FOLDERS) -> dict:
    a, c, p = agent_name(agent, path), slug(client, "client"), slug(project, "project")
    return _work(f"{c}{JOIN}{p}", a, {"client": c, "project": p, "product": None,
                                      "business_folder": f"Business/Clients/{c}/04-projects/{p}"}, path)


def for_product(agent: str, product: str, path: Path = FOLDERS) -> dict:
    a, p = agent_name(agent, path), slug(product, "product", reserved_names(path))
    return _work(p, a, {"client": None, "project": None, "product": p,
                        "business_folder": f"Business/Products/{p}"}, path)


def for_company(agent: str, path: Path = FOLDERS) -> dict:
    a = agent_name(agent, path)
    return {"folder": f"{ROOT}/{COMPANY}", "name": COMPANY, "agent": a, "tag": f"{TAG_PREFIX}{a}",
            "title_prefix": f"[{COMPANY}] ", "swe_folder": None, "client": None, "project": None,
            "product": None, "business_folder": None}


def _refused(call) -> str:
    """The refusal text of a call that must fail, or an AssertionError when it is accepted."""
    try:
        call()
    except BadInput as exc:
        return str(exc)
    raise AssertionError("self-test: bad input was accepted")


def self_test() -> int:
    import tempfile
    checks = [
        (for_client("client-delivery-lead", "mueller-bau", "booking-site"),
         {"folder": "Venture/mueller-bau--booking-site", "name": "mueller-bau--booking-site",
          "agent": "client-delivery-lead", "tag": "role:client-delivery-lead",
          "title_prefix": "[mueller-bau--booking-site] ",
          "swe_folder": "Software Engineering/mueller-bau--booking-site/Conductor",
          "client": "mueller-bau", "project": "booking-site", "product": None,
          "business_folder": "Business/Clients/mueller-bau/04-projects/booking-site"}),
        (for_product("product-lead", "invoice-helper")["folder"], "Venture/invoice-helper"),
        (for_company("venture-control--chief-of-staff"),
         {"folder": "Venture/Company", "name": "Company", "agent": "chief-of-staff", "tag": "role:chief-of-staff",
          "title_prefix": "[Company] ", "swe_folder": None, "client": None, "project": None, "product": None,
          "business_folder": None}),
        # Two splits of one hyphenated name, and a product spelled like a client project, stay apart.
        (len({for_client("sales-lead", "ab", "cd-ef")["folder"], for_client("sales-lead", "ab-cd", "ef")["folder"],
              for_product("product-lead", "ab-cd-ef")["folder"]}), 3),
        (slugify("Müller Bau GmbH"), "muller-bau-gmbh"),
        (slugify("  Café  / Ñandú  "), "cafe-nandu"),
        (slugify("x" * 60), "x" * 40),
        (len(for_client("sales-lead", "x" * 40, "y" * 40)["tag"]) <= 60, True),
        ("try" in _refused(lambda: for_product("product-lead", "Conductor")), False),
        ("try 'my-tool'" in _refused(lambda: for_product("product-lead", "My Tool")), True),
    ]
    refusals = [lambda bad=bad: slug(bad, "client")
                for bad in ("Mueller", "a", "a--b", "-ab", "ab-", "a b", "a/b", "x" * 41, "", "ab\n")]
    refusals += [lambda: agent_name("Chief-Of-Staff"), lambda: agent_name("venture-control-conductor"),
                 lambda: agent_name("a" * (MAX_AGENT + 1)), lambda: agent_name("nonexistent-agent"),
                 lambda: agent_name("frontend-swe")]
    refusals += [lambda bad=bad: for_product("product-lead", bad)
                 for bad in ("company", "conductor", "clients", "finance", "research", "control", "chief-of-staff")]
    with tempfile.TemporaryDirectory() as tmp:
        declared = Path(tmp) / "session-folders.json"
        declared.write_text(json.dumps({"folders": [
            {"path": ROOT, "default_agent": None}, {"path": f"{ROOT}/{CONDUCTOR}", "default_agent": CONDUCTOR_AGENT},
            {"path": f"{ROOT}/sales-lead", "default_agent": "sales-lead"},
            {"path": f"{ROOT}/sales-lead/deeper", "default_agent": None}]}), encoding="utf-8")
        missing = Path(tmp) / "missing.json"
        checks += [(reserved_names(declared), {"conductor", "company", "sales-lead", *OLD_AREAS}),
                   (reserved_names(missing), {"conductor", "company", *OLD_AREAS}),
                   (known_agents(declared), {"sales-lead"}), (known_agents(missing), None),
                   (agent_name("chief-of-staff", missing), "chief-of-staff")]
        refusals += [lambda: for_product("sales-lead", "sales-lead", declared),
                     lambda: agent_name("chief-of-staff", declared)]
        for got, want in checks:
            if got != want:
                raise AssertionError(f"self-test: got {got!r}, want {want!r}")
        for bad in refusals:
            _refused(bad)
    print(f"self-test: {len(checks) + len(refusals)} checks passed")
    return 0


class Parser(argparse.ArgumentParser):
    def error(self, message: str):
        print(f"folder_for: {message}", file=sys.stderr)
        raise SystemExit(2)


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = Parser(prog="folder_for.py", description="Print the sidebar folder, role tag and title prefix for a "
                                                  "new Venture chat.")
    ap.add_argument("--agent", help="the Venture agent the chat starts, e.g. client-delivery-lead")
    work = ap.add_mutually_exclusive_group(required=True)
    work.add_argument("--client", help="the client's slug, e.g. mueller-bau (with --project)")
    work.add_argument("--product", help="an own product's slug")
    work.add_argument("--company", action="store_true", help="company work that is not one client project")
    work.add_argument("--self-test", action="store_true", help="run the built-in checks")
    ap.add_argument("--project", help="the project's slug (with --client)")
    ap.add_argument("--json", action="store_true", help="print every field, not only the folder")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    try:
        if args.agent is None:
            raise BadInput("--agent is required: the role becomes the chat's tag")
        if args.client is not None:
            if args.project is None:
                raise BadInput("--client needs --project")
            result = for_client(args.agent, args.client, args.project)
        elif args.project is not None:
            raise BadInput("--project goes with --client")
        elif args.product is not None:
            result = for_product(args.agent, args.product)
        else:
            result = for_company(args.agent)
    except BadInput as exc:
        print(f"folder_for: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False) if args.json else result["folder"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
