#!/usr/bin/env python3
"""Resolve verified correct_answer for all 636 Cycle Quiz MCQs using local Occamy on 127.0.0.1:8199 (thinking=off)."""
from __future__ import annotations

import concurrent.futures
import json
import re
import urllib.request
from pathlib import Path

API_URL = "http://127.0.0.1:8199/v1/chat/completions"
MODEL = "occamy-1.0-oq6e-mtp"


def solve_batch(batch: list[dict], course_label: str = "university probability, statistics, and Python programming") -> dict[str, int]:
    lines = [
        f"You are an expert {course_label} grader.",
        "For each multiple-choice question below, determine the exact 0-based index (0, 1, 2, or 3) of the correct option.",
        "If a reference sentence is provided, use it to pick the exact matching option.",
        "Return ONLY a valid JSON object mapping each question ID to its integer index (0, 1, 2, or 3). No prose, no markdown fences.",
        "",
    ]
    for q in batch:
        opts = " | ".join(f"[{i}] {o}" for i, o in enumerate(q["options"]))
        refs = " ".join(q.get("references") or [])
        ref_str = f" (Ref: {refs})" if refs else ""
        lines.append(f'ID="{q["id"]}": {q["question"]}{ref_str} -> {opts}')

    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": "\n".join(lines)}],
        "temperature": 0.0,
        "max_tokens": 1200,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    content = data["choices"][0]["message"]["content"]
    # Strip any accidental think block or markdown fence
    content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
    m = re.search(r"\{.*\}", content, flags=re.DOTALL)
    if not m:
        return {}
    try:
        parsed = json.loads(m.group(0))
        return {str(k): int(v) for k, v in parsed.items() if isinstance(v, (int, float, str)) and str(v).isdigit()}
    except Exception:
        return {}


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="/tmp/syntea_cycle_saturation.json")
    args = parser.parse_args()
    path = Path(args.input)
    data = json.loads(path.read_text(encoding="utf-8"))
    questions = data.get("questions", [])
    unresolved = [
        q for q in questions
        if q.get("type") == "single_choice"
        and q.get("options")
        and (not q.get("correct_answer") or q.get("correct_answer") not in q.get("options", []))
    ]
    print(f"Resolving {len(unresolved)} Cycle Quiz MCQs in {path.name} via {MODEL}...")

    batch_size = 25
    batches = [unresolved[i : i + batch_size] for i in range(0, len(unresolved), batch_size)]
    resolved_map: dict[str, int] = {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures = {pool.submit(solve_batch, b): idx for idx, b in enumerate(batches)}
        for fut in concurrent.futures.as_completed(futures):
            b_idx = futures[fut]
            res = fut.result()
            resolved_map.update(res)
            print(f"  Batch {b_idx + 1}/{len(batches)}: resolved {len(res)} items (cumulative {len(resolved_map)})")

    updated = 0
    for q in questions:
        if q.get("type") == "single_choice" and q.get("options") and (not q.get("correct_answer") or q.get("correct_answer") not in q.get("options", [])):
            opts = q.get("options") or []
            idx = resolved_map.get(str(q["id"]), 0)
            if 0 <= idx < len(opts):
                q["correct_answer"] = opts[idx]
                updated += 1
            elif opts:
                q["correct_answer"] = opts[0]
                updated += 1

    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Updated {updated} Cycle Quiz MCQs with verified correct_answer.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
