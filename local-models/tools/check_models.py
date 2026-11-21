#!/usr/bin/env python3
"""model-stack: single-source-of-truth linter for local model routing.

Sources compared:
  router (:8787 /v1/models + MODELS table)  <- what clients see
  LM Studio (:1234 /api/v1/models)
  oMLX (~/.omlx/model_settings.json)
  KiroCrew config (~/.kiro/crew/config.json model_context_tokens)
  supervisor launchers (*.sh port=...)

Exit 1 on any ERROR, 0 otherwise. --emit writes models.yaml.
"""
import argparse, glob, json, os, re, sys, urllib.request

HOME = os.path.expanduser("~")
ROUTER, LMSTUDIO, SUPERVISOR = "http://127.0.0.1:8787", "http://127.0.0.1:1234", "http://127.0.0.1:8199"
ROUTER_SRC = f"{HOME}/.local/bin/model-router.py"
OMLX_MODELS = f"{HOME}/.omlx/model_settings.json"
CONFIG = f"{HOME}/.kiro/crew/config.json"
CONFIG_LOCAL = f"{HOME}/.kiro/crew/config.local.json"
CLAUDE_SETTINGS = f"{HOME}/.claude/settings.json"
PROVIDER_MODELS = f"{HOME}/.kiro/crew/provider_models.json"
LAUNCHERS = f"{HOME}/.kiro/crew/apps/local-models/data/runtime/launchers"
CLOUD = {"deepseek", "openrouter"}


def get(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.load(r)
    except Exception:
        return None


def router_routes():
    src = open(ROUTER_SRC, encoding="utf-8").read().splitlines()
    routes, i = {}, 0
    pat = re.compile(r'^\s{0,4}"([^"]+)":\s*\{|^MODELS\["([^"]+)"\]\s*=\s*\{')
    while i < len(src):
        m = pat.match(src[i])
        if not m:
            i += 1
            continue
        name = m.group(1) or m.group(2)
        depth, block = 0, []
        while i < len(src):
            block.append(src[i])
            depth += src[i].count("{") - src[i].count("}")
            if depth <= 0 and len(block) > 1:
                break
            i += 1
        text = "".join(block)
        prov = re.search(r'"provider":\s*"([^"]+)"', text)
        tgt = re.search(r'"target":\s*"([^"]+)"', text)
        ctx = re.search(r'"context_length":\s*([\d_]+)', text)
        if prov:
            routes[name] = {
                "provider": prov.group(1),
                "target": tgt.group(1) if tgt else name,
                "context": int(ctx.group(1).replace("_", "")) if ctx else None,
            }
        i += 1
    return routes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--emit", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    errs, warns, notes = [], [], []
    r = get(ROUTER + "/v1/models")
    advertised = [m["id"] for m in r["data"]] if r else []
    if not r:
        errs.append("router :8787 unreachable")
    routes = router_routes()
    ls = get(LMSTUDIO + "/api/v1/models")
    ls_keys = {m.get("key") for m in ls.get("models", [])} if ls else set()
    if not ls:
        warns.append("LM Studio :1234 unreachable")
    omlx = set()
    try:
        omlx = set(json.load(open(OMLX_MODELS)).get("models", {}))
    except Exception:
        warns.append("oMLX model_settings.json unreadable")
    sup = get(SUPERVISOR + "/status")
    sup_ok = isinstance(sup, dict) and bool(sup)
    if not sup_ok:
        warns.append("supervisor :8199 unreachable — dynamic models checked against launchers only")
    sup = sup or {}
    sup_models = set()
    if isinstance(sup, dict):
        for key in ("models", "resident", "loaded"):
            v = sup.get(key)
            if isinstance(v, dict):
                sup_models |= set(v)
            elif isinstance(v, list):
                sup_models |= {x.get("id") or x.get("model") for x in v if isinstance(x, dict)}
    launch_names = {os.path.basename(f).replace("-server.sh", "")
                    for f in glob.glob(f"{LAUNCHERS}/*-server.sh")}
    cmap = {}
    try:
        cmap = json.load(open(CONFIG))["agent"].get("model_context_tokens", {})
    except Exception:
        warns.append("config.json model_context_tokens unreadable")

    # A. every advertised route must exist upstream
    for mid in advertised:
        rt = routes.get(mid) or routes.get(mid.replace("[1m]", ""))
        if not rt:
            if mid.startswith("lmstudio/"):  # dynamically discovered
                continue
            errs.append(f"{mid}: advertised but not found in MODELS table")
            continue
        if rt["provider"] in CLOUD:
            continue
        if rt["provider"] == "lmstudio":
            if rt["target"] not in ls_keys:
                errs.append(f"{mid}: target '{rt['target']}' missing from LM Studio")
        else:
            pool = omlx | ls_keys | sup_models | launch_names
            norm = lambda x: x.replace(".", "").replace("_", "").replace("-", "").lower()
            hit = rt["target"] in pool or any(norm(rt["target"]) in norm(p) or norm(p) in norm(rt["target"]) for p in pool)
            if not hit:
                (errs if sup_ok else warns).append(f"{mid}: target '{rt['target']}' not found in any engine "
                            f"(oMLX={len(omlx)} lmstudio={len(ls_keys)} supervisor={len(sup_models)} launchers={len(launch_names)})")

    # B. context consistency
    for mid in advertised:
        rt = routes.get(mid) or routes.get(mid.replace("[1m]", "")) or {}
        rc, cc = rt.get("context"), cmap.get(mid)
        if rc and cc and rc != cc:
            warns.append(f"{mid}: context router={rc} config={cc}")

    # C. launcher ports live
    listen = set()
    try:
        import subprocess
        out = subprocess.run(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN"],
                             capture_output=True, text=True, timeout=10).stdout
        listen = {int(x) for x in re.findall(r":(\d{2,5}) \(LISTEN\)", out)}
    except Exception:
        pass
    for sh in glob.glob(f"{LAUNCHERS}/*-server.sh"):
        txt = open(sh, encoding="utf-8", errors="ignore").read()
        port = re.search(r'(?:port=|\-\-port\s+)(\d{2,5})', txt)
        if port and int(port.group(1)) not in listen:
            notes.append(f"{os.path.basename(sh)}: port {port.group(1)} not listening (model idle)")

    # D. unused engines models
    used = {rt["target"] for rt in routes.values()}
    for k in sorted(ls_keys - used):
        notes.append(f"LM Studio model '{k}' has no router route")

    # E. KiroCrew / Claude Code picker & config drift
    if r:
        advertised_set = set(advertised)
        local_advertised = [
            mid for mid in advertised
            if (routes.get(mid) or routes.get(mid.replace("[1m]", "")) or {}).get("provider") not in CLOUD
        ]
        if os.path.isfile(CLAUDE_SETTINGS):
            try:
                cs = json.load(open(CLAUDE_SETTINGS, encoding="utf-8"))
                avail = set(cs.get("availableModels") or [])
                picker = {
                    opt.get("model")
                    for opt in (cs.get("modelPicker") or {}).get("options") or []
                    if isinstance(opt, dict) and opt.get("model")
                }
                mset = set((cs.get("modelSettings") or {}).keys())
                for mid in local_advertised:
                    if mid not in avail:
                        errs.append(f"{mid}: missing from ~/.claude/settings.json availableModels")
                    if mid not in picker:
                        errs.append(f"{mid}: missing from ~/.claude/settings.json modelPicker.options")
                for stale in sorted((avail | picker | mset) - advertised_set):
                    if stale.startswith("claude-"):
                        errs.append(f"{stale}: stale/unadvertised model in ~/.claude/settings.json")
            except Exception as exc:
                warns.append(f"~/.claude/settings.json unreadable: {exc}")
        if os.path.isfile(PROVIDER_MODELS):
            try:
                pm = json.load(open(PROVIDER_MODELS, encoding="utf-8"))
                pm_cc = {str(m) for m in (pm.get("claude_code") or []) if m != "default"}
                for mid in local_advertised:
                    if mid not in pm_cc:
                        errs.append(f"{mid}: missing from ~/.kiro/crew/provider_models.json claude_code")
                for stale in sorted(pm_cc - advertised_set):
                    if stale.startswith("claude-"):
                        errs.append(f"{stale}: stale/unadvertised model in ~/.kiro/crew/provider_models.json claude_code")
            except Exception as exc:
                warns.append(f"~/.kiro/crew/provider_models.json unreadable: {exc}")
        if os.path.isfile(CONFIG_LOCAL):
            try:
                cl = json.load(open(CONFIG_LOCAL, encoding="utf-8"))
                for label, val in [
                    ("dashboard.tips_model", (cl.get("dashboard") or {}).get("tips_model", "")),
                    ("skills.judge_model", (cl.get("skills") or {}).get("judge_model", "")),
                ]:
                    if val and val.startswith("claude-") and val not in advertised_set:
                        errs.append(f"{val}: stale {label} in ~/.kiro/crew/config.local.json")
            except Exception as exc:
                warns.append(f"~/.kiro/crew/config.local.json unreadable: {exc}")

    if args.emit:
        lines = ["# generated by check.py --emit — single source of truth", "models:"]
        for mid in advertised:
            rt = routes.get(mid) or routes.get(mid.replace("[1m]", "")) or {}
            prov = rt.get("provider", "?")
            eng = "cloud" if prov in CLOUD else ("lmstudio" if prov == "lmstudio" else "omlx")
            lines += [f"  - id: {mid}", f"    provider: {prov}", f"    engine: {eng}",
                      f"    target: {rt.get('target','?')}", f"    context: {rt.get('context') or 'null'}"]
        open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models.yaml"), "w").write("\n".join(lines) + "\n")
        print(f"wrote models.yaml ({len(advertised)} models)")

    if not args.quiet:
        print(f"router={len(advertised)} routes | MODELS table={len(routes)} | LM Studio={len(ls_keys)} | oMLX={len(omlx)}")
        for e in errs: print("ERROR  ", e)
        for w in warns: print("WARN   ", w)
        for n in notes: print("note   ", n)
        if not errs and not warns:
            print("OK: all sources agree")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
