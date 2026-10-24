"""Evidence lines: the citation spine of a trip plan.

Every claim a plan makes is one line in `sources.jsonl`, and every line carries a
URL and the day it was read. A claim with no link cannot be written — that is what
makes the artifact's "Sources & evidence" section complete by construction.

Two things this module refuses on purpose:

* a claim with no `url` and no `source` (there is nothing to cite);
* a `blocked` or `unavailable` fetch carrying a price. A page we could not read
  never becomes a number.
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path


def _no_non_finite(name: str):
    """`json.loads` accepts NaN and Infinity; every other JSON reader rejects them."""
    raise ValueError(f"{name} is not a number JSON can carry")


@contextlib.contextmanager
def _spine_lock(path: Path):
    """One writer at a time for a whole read-modify-write cycle on the spine.

    The lock is advisory and per-file-description, so it is taken once, around the read
    *and* the write: two `record` calls used to read the same 19 lines, allocate the same
    next id and each write its own 20 lines — one fact silently gone and both processes
    reporting success. A filesystem without `flock` still gets the atomic rename.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(str(path) + ".lock", "w", encoding="utf-8")
    try:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        except OSError:
            pass
        yield
    finally:
        handle.close()

KINDS = ("fetched", "owner-read", "official-doc")
TRUST = ("classified", "heuristic-only", "not-applicable")
STATUS = ("read", "blocked", "unavailable", "partial")
# What a line is *about*, which decides how long it stays usable. A price carries its own
# bounds by how it was read; a declared fact type is what lets `check` apply the advisory,
# venue and background bounds — without it those three numbers existed and nothing used
# them, so an advisory read a year ago passed a green check.
FACT_TYPES = ("price", "venue", "advisory", "background")

# The tighter bound wins per fact type (sops/venue-verification.md §3).
FRESHNESS_HOURS = {
    "price-fetched": 24,
    "price-owner-read": 72,
    "advisory": 168,
    "venue": 336,
    "background": 720,
}


def _now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


class EvidenceError(ValueError):
    """A record that cannot be cited, or a price with no readable source."""


class EvidenceLog:
    """Append-only `sources.jsonl` for one trip."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._records: list[dict] = []
        self.broken: list[int] = []
        if self.path.is_file():
            for number, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    loaded = json.loads(line, parse_constant=_no_non_finite)
                except ValueError:
                    # One half-written tail used to take the whole spine with it, as an
                    # exit-2 usage error naming a character offset. The readable lines are
                    # still readable; the broken one is reported by number instead.
                    self.broken.append(number)
                    continue
                if isinstance(loaded, dict) and loaded.get("id"):
                    self._records.append(loaded)
                else:
                    self.broken.append(number)

    # ---------------------------------------------------------------- reading
    def all(self) -> list[dict]:
        return list(self._records)

    def get(self, rid: str) -> dict:
        for rec in self._records:
            if rec["id"] == rid:
                return rec
        raise EvidenceError(f"unknown evidence id: {rid}")

    def sources(self) -> list[str]:
        return sorted({r["url"] for r in self._records if r.get("url")})

    def duplicate_ids(self) -> list[str]:
        """Ids that appear more than once — a citation that resolves to the wrong claim."""
        seen: set[str] = set()
        twice: list[str] = []
        for record in self._records:
            rid = str(record.get("id"))
            if rid in seen and rid not in twice:
                twice.append(rid)
            seen.add(rid)
        return twice

    # ---------------------------------------------------------------- writing
    def add(
        self,
        *,
        claim: str,
        url: str | None,
        source: str,
        kind: str,
        trust: str = "not-applicable",
        retrieved_at: str | None = None,
        status: str = "read",
        valid_from: str | None = None,
        valid_to: str | None = None,
        price: dict | None = None,
        fact: str | None = None,
        extra: dict | None = None,
    ) -> dict:
        if kind not in KINDS:
            raise EvidenceError(f"kind must be one of {KINDS}, got {kind!r}")
        if trust not in TRUST:
            raise EvidenceError(f"trust must be one of {TRUST}, got {trust!r}")
        if status not in STATUS:
            raise EvidenceError(f"status must be one of {STATUS}, got {status!r}")
        if not claim.strip():
            raise EvidenceError("a claim needs text")
        if not (url or source).strip():
            raise EvidenceError("a claim needs a url or a source to be citable")
        if status != "read" and price:
            raise EvidenceError(f"a {status} source cannot carry a price")
        if price and not price.get("as_of"):
            raise EvidenceError("a price needs as_of (the day it was read)")
        if price and not price.get("currency"):
            raise EvidenceError("a price needs a currency")
        if fact is not None and fact not in FACT_TYPES:
            raise EvidenceError(f"fact must be one of {FACT_TYPES}, got {fact!r}")

        # Re-running a build must not duplicate the citation spine: the same claim
        # from the same URL, read the same day for the same amount, is one line.
        for existing in self._records:
            existing_price = existing.get("price") or {}
            # The currency is part of "the same amount": 100 EUR and 100 JPY are two
            # different prices, and 100,000 VND is not a typo of 100 USD. Without it the
            # second line was silently swallowed and the caller got the first one back.
            same_price = (existing_price.get("amount"), existing_price.get("currency")) == (
                (price or {}).get("amount"), (price or {}).get("currency"))
            # Compared by *day*, not by instant: "the same claim from the same URL, read the
            # same day for the same amount, is one line" is the rule, and comparing the full
            # timestamp made a same-day rebuild append a second copy of every line. A read
            # on a later day is genuinely a new line. A caller that names no day at all is
            # re-running the same step, which is one line by design.
            given_day = str((price or {}).get("as_of") or retrieved_at or "")[:10]
            existing_day = str(existing_price.get("as_of") or existing.get("retrieved_at") or "")[:10]
            same_day = True if not given_day else existing_day == given_day
            if (
                existing.get("claim") == claim.strip()
                and existing.get("url") == (url or None)
                and existing.get("kind") == kind
                and same_price
                and same_day
            ):
                return existing

        record = {
            # The next free id, not the next position: a spine with a line removed (a
            # duplicate, a mis-recorded fact) used to hand the *existing* id to the next
            # line, and two different facts would cite the same number.
            "id": f"src_{max([int(r['id'][4:]) for r in self._records] or [0]) + 1:04d}",
            "claim": claim.strip(),
            "url": url or None,
            "source": source.strip(),
            "kind": kind,
            "trust": trust,
            "status": status,
            "retrieved_at": retrieved_at or _now_iso(),
            "valid_from": valid_from,
            "valid_to": valid_to,
        }
        if price:
            record["price"] = price
        if fact:
            record["fact"] = fact
        if extra:
            record.update(extra)
        self._records.append(record)
        return record

    def blocked(self, *, url: str, source: str, reason: str) -> dict:
        """Record a page we could not read. Never a price, never a guess."""
        return self.add(
            claim=f"could not read: {reason}",
            url=url,
            source=source,
            kind="fetched",
            trust="not-applicable",
            status="blocked",
        )

    def owner_read(self, *, claim: str, url: str, source: str, price: dict | None = None) -> dict:
        """A number the owner read in their own browser. Always distinguishable."""
        return self.add(
            claim=claim, url=url, source=source, kind="owner-read", trust="not-applicable", price=price
        )

    def save(self) -> None:
        """Write the spine whole and atomically. The caller owns the lock (see `commit`).

        A temp file plus `os.replace` means an interrupted write cannot leave a half-line
        behind for the next reader to choke on.
        """
        self.path.parent.mkdir(parents=True, exist_ok=True)
        body = "\n".join(json.dumps(r, ensure_ascii=False) for r in self._records)
        payload = body + ("\n" if body else "")
        temp = self.path.with_suffix(self.path.suffix + ".tmp")
        temp.write_text(payload, encoding="utf-8")
        os.replace(temp, self.path)

    def commit(self, **fields) -> dict:
        """Add one line to the spine and write it, under one lock over the whole cycle.

        This is the safe path for a command that runs while another might: it takes the
        spine's lock, re-reads the file *inside* the lock, allocates the next free id from
        what is actually there, and writes — so two overlapping `record` calls cannot both
        take `src_0020`, and neither can lose the other's line. `add` + `save` remain for
        callers that are single-threaded by construction (the fixture, a test).
        """
        with _spine_lock(self.path):
            fresh = EvidenceLog(self.path)
            record = fresh.add(**fields)
            fresh.save()
            self._records = fresh.all()
            self.broken = list(fresh.broken)
            return record


def is_fresh(record: dict, fact_type: str, now: datetime | None = None) -> bool:
    """Whether a fact of this type is still inside its freshness bound."""
    hours = FRESHNESS_HOURS.get(fact_type)
    if hours is None:
        raise EvidenceError(f"unknown fact type: {fact_type!r}")
    # A price's `as_of` is the calendar day shown to the reader; it is not the
    # instant at which the page was read. Using midnight from that date made an
    # 08:00 read stale at the next midnight, before its 24-hour window elapsed.
    # The retrieval timestamp is the precise age; keep `as_of` only as a legacy
    # fallback for a record that has no retrieval timestamp.
    stamp = record.get("retrieved_at")
    if not stamp and fact_type.startswith("price"):
        stamp = (record.get("price") or {}).get("as_of")
    if not stamp:
        return False
    try:
        read_at = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        return False
    if read_at.tzinfo is None:
        read_at = read_at.replace(tzinfo=UTC)
    now = now or datetime.now(UTC)
    if read_at > now + timedelta(minutes=5):
        # A stamp ahead of today is not a fresh fact, it is a stamp nobody can trust: every
        # bound in FRESHNESS_HOURS is a difference, so a date in the future passed all of
        # them — and a profile read "in 2027" sailed through the fx and entry TTLs.
        return False
    return (now - read_at) <= timedelta(hours=hours)


def resolve_rule(rule: dict, on_date: str) -> dict | None:
    """The version of a rule that applies on a date (effective-dated rules).

    A rule is a dict with `valid_from` / `valid_to` (either may be None, meaning
    open-ended). Returns the matching version, or None when the date is outside
    every version — an unmatched date is a gap to report, never a silent fallback.
    """
    if rule.get("valid_from") is None and rule.get("valid_to") is None:
        return rule
    # Compared as dates, not as strings: `"2026-11-01T00:00:00+09:00"` and `"01/11/2026"`
    # both sort differently from `"2026-11-01"`, and the day a rule changes is exactly the
    # day a plan must not get wrong.
    valid_from = _iso_day(rule.get("valid_from"))
    valid_to = _iso_day(rule.get("valid_to"))
    on = _iso_day(on_date)
    if on is None or (rule.get("valid_from") and valid_from is None) or (rule.get("valid_to") and valid_to is None):
        return None
    if valid_from and on < valid_from:
        return None
    if valid_to and on >= valid_to:
        return None
    return rule


def _iso_day(value) -> str | None:
    """The date part of an ISO date or datetime, or None when it is not one."""
    text = str(value or "").strip()
    if not text:
        return None
    head = text[:10]
    try:
        datetime.strptime(head, "%Y-%m-%d")
    except ValueError:
        return None
    return head
