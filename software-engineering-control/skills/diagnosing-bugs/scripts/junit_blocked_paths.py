"""Group JUnit failures by the guarded path they tried to create or write.

Usage: python junit_blocked_paths.py junit.xml --anchor DATA_ROOT [--marker REGEX]
"""
import argparse, collections, re, xml.etree.ElementTree as ET

ap = argparse.ArgumentParser()
ap.add_argument("junit")
ap.add_argument("--anchor", required=True, help="substring of the guarded path")
ap.add_argument("--marker", default=r"real data directory|BLOCKED",
                help="regex that identifies guard failures")
ap.add_argument("--top", type=int, default=25)
a = ap.parse_args()

mk = re.compile(a.marker)
tok = re.compile(re.escape(a.anchor) + r"[^\s'\"\]\),;]*")
paths = collections.Counter()
mods = collections.defaultdict(set)
guard = other = 0

for tc in ET.parse(a.junit).iter("testcase"):
    for tag in ("failure", "error"):
        e = tc.find(tag)
        if e is None:
            continue
        msg = (e.get("message") or "") + "\n" + (e.text or "")
        if not mk.search(msg):
            other += 1
            continue
        guard += 1
        mod = ".".join(p for p in tc.get("classname", "").split(".") if not p[:1].isupper())
        for m in set(tok.findall(msg)):
            m = re.sub(r"\d{4}-\d\d-\d\d.*", "<date>", m)
            paths[m] += 1
            mods[m].add(mod)

print(f"guard failures: {guard}   other failures: {other}")
for p, n in paths.most_common(a.top):
    print(f"{n:5}  {p}  <- {len(mods[p])} modules")
print("--- modules per top path")
for p, _ in paths.most_common(min(a.top, 5)):
    print(p)
    for m in sorted(mods[p])[:40]:
        print("   ", m)
