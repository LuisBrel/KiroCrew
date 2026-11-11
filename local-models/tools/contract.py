#!/usr/bin/env python3
"""End-to-end contract tests through the router (:8787).

Default: local routes only (free). --include-cloud adds DeepSeek/OpenRouter.
Writes out/contract.json for the advertise gate.
"""
import argparse, json, os, sys, time, urllib.request

ROUTER = "http://127.0.0.1:8787"
CLOUD = ("claude-deepseek", "claude-glm", "z-ai/")


def call(model, max_tokens=3, timeout=300):
    body = json.dumps({"model": model, "max_tokens": max_tokens,
                       "messages": [{"role": "user", "content": "Reply with: ok"}]}).encode()
    req = urllib.request.Request(ROUTER + "/v1/messages", data=body, method="POST",
                                 headers={"content-type": "application/json",
                                          "x-api-key": "proxy-routed",
                                          "anthropic-version": "2023-06-01"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.load(r), time.time() - t0
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read()[:200].decode(errors="replace")}, time.time() - t0
    except Exception as e:
        return 0, {"error": str(e)[:200]}, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-cloud", action="store_true")
    ap.add_argument("--only", default=None)
    a = ap.parse_args()
    with urllib.request.urlopen(ROUTER + "/v1/models", timeout=10) as r:
        ids = [m["id"] for m in json.load(r)["data"]]
    if not a.include_cloud:
        ids = [i for i in ids if not i.startswith(CLOUD)]
    if a.only:
        ids = [i for i in ids if a.only in i]
    results, fails = [], 0
    print(f"{'model':44s} {'http':>5s} {'tok':>4s} {'stop':>12s} {'sec':>7s}  verdict")
    for mid in ids:
        code, body, dt = call(mid)
        usage = body.get("usage") or {}
        out = usage.get("output_tokens")
        stop = body.get("stop_reason")
        err = str(body.get("error") or "")
        capacity = code in (429, 503)
        ok = code == 200 and out is not None and out <= 3
        verdict = "SKIP" if capacity else ("PASS" if ok else "FAIL")
        if not capacity and not ok:
            fails += 1
        results.append({"model": mid, "http": code, "output_tokens": out,
                        "stop": stop, "seconds": round(dt, 2), "ok": ok,
                        "error": body.get("error")})
        print(f"{mid:44s} {code:5d} {str(out):>4s} {str(stop):>12s} {dt:7.2f}  {verdict}")
    os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out"), exist_ok=True)
    json.dump({"ts": time.time(), "results": results}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "contract.json"), "w"), indent=1)
    print(f"\n{len(ids)-fails}/{len(ids)} passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
