#!/usr/bin/env python3
"""Owner-only registration of large authored JSON contracts as lossless source parts.

No tutor dispatch entry. Parts retain JSON pointers and the exact input SHA256;
registration never certifies authored material as official or changes progress.
"""
import argparse
import hashlib
import json
from pathlib import Path
from learning_hub import LearningHub
from state_store import utc_now

MAX_PART = 1024 * 1024
MAX_PARTS = 100

def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")

def split_contract(value, source_sha256, maximum=MAX_PART):
    """Keep complete subtrees where possible; split containers or enormous strings."""
    base = {"version": 1, "source_sha256": source_sha256, "format": "json-pointer-fragments", "fragments": []}
    budget = maximum - len(encode(base)) - 64
    if budget < 256:
        raise ValueError("Part limit too small")
    fragments = []
    def visit(node, pointer):
        item = {"pointer": pointer, "value": node}
        if len(encode(item)) <= budget:
            fragments.append(item)
        elif isinstance(node, (dict, list)):
            fragments.append({"pointer": pointer, "container": "object" if isinstance(node, dict) else "array"})
            items = node.items() if isinstance(node, dict) else enumerate(node)
            for key, child in items:
                token = str(key).replace("~", "~0").replace("/", "~1")
                visit(child, pointer + "/" + token)
        elif isinstance(node, str):
            offset = 0
            while offset < len(node):
                lo, hi = 1, len(node) - offset
                while lo < hi:
                    mid = (lo + hi + 1) // 2
                    candidate = {"pointer": pointer, "string_offset": offset, "text": node[offset:offset+mid]}
                    if len(encode(candidate)) <= budget: lo = mid
                    else: hi = mid - 1
                part = {"pointer": pointer, "string_offset": offset, "text": node[offset:offset+lo]}
                if len(encode(part)) > budget: raise ValueError("JSON pointer exceeds part limit")
                fragments.append(part); offset += lo
        else:
            raise ValueError("JSON scalar exceeds part limit")
    visit(value, "")
    parts = []
    current = dict(base, fragments=[])
    for fragment in fragments:
        if len(encode(dict(current, fragments=current["fragments"] + [fragment]))) > maximum:
            if not current["fragments"]: raise ValueError("Fragment exceeds part limit")
            parts.append(current); current = dict(base, fragments=[])
        current["fragments"].append(fragment)
    if current["fragments"]: parts.append(current)
    if len(parts) > MAX_PARTS: raise ValueError("Contract exceeds 100 source parts")
    encoded = [encode(part) for part in parts]
    if any(len(part) > maximum for part in encoded): raise ValueError("JSON pointer exceeds part limit")
    return encoded

def register_contract(hub, course_id, source, protocol_root):
    hub._course(course_id)
    source = Path(source).expanduser().absolute()
    root = Path(protocol_root).expanduser().absolute()
    if source.resolve() != source or not source.is_file() or source.suffix != ".json":
        raise ValueError("Require existing non-symlink JSON source")
    if source.stat().st_size > 64 * 1024 * 1024: raise ValueError("Contract exceeds 64 MiB")
    raw = source.read_bytes(); digest = hashlib.sha256(raw).hexdigest()
    parts = split_contract(json.loads(raw), digest)
    directory = root / "output" / "source-intake" / course_id / digest / "parts"
    if directory.resolve() != directory: raise ValueError("Symlinked output forbidden")
    directory.mkdir(parents=True, exist_ok=True)
    entries = {}
    for index, content in enumerate(parts, 1):
        sid = "contract-" + digest[:16] + "-" + str(index)
        path = directory / (sid + ".json")
        if path.exists():
            if path.is_symlink() or path.read_bytes() != content: raise ValueError("Existing part collision")
        else:
            with path.open("xb") as handle: handle.write(content)
        _, part_sha = hub._extract_source(path)
        entries[sid] = {"path": str(path), "sha256": part_sha, "scope": "authored-unverified",
                        "registered_at": utc_now(), "original_sha256": digest,
                        "original_path": str(source), "part": index, "part_count": len(parts), "registration_kind": "teaching-contract-parts"}
    def apply(data):
        if source.is_symlink() or hashlib.sha256(source.read_bytes()).hexdigest() != digest:
            raise ValueError("Original contract changed during registration")
        for entry in entries.values():
            _, current_sha = hub._extract_source(Path(entry["path"]))
            if current_sha != entry["sha256"]: raise ValueError("Part changed during registration")
        sources = data["curriculum"]["sources"]
        previous = {sid for sid, entry in sources.items() if entry.get("registration_kind") == "teaching-contract-parts" and entry.get("original_path") == str(source)}
        collisions = (set(entries) & set(sources)) - previous
        if collisions: raise ValueError("Source ID collision with unrelated registration")
        if len((set(sources) - previous) | set(entries)) > 100: raise ValueError("Source limit reached; no registrations changed")
        for sid in previous: del sources[sid]
        sources.update(entries)
        return {"status": "registered", "source_ids": list(entries), "original_sha256": digest,
                "directory": str(directory), "parts": len(entries)}
    return hub._change(course_id, apply)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--course", required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--state-root", required=True)
    parser.add_argument("--protocol-root", default=str(Path(__file__).resolve().parents[1]))
    args = parser.parse_args()
    print(json.dumps(register_contract(LearningHub(args.state_root), args.course, args.source, args.protocol_root), indent=2))
if __name__ == "__main__": main()
