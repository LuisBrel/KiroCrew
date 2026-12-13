#!/usr/bin/env python3
"""Laya + Ego Lite read-only all-time scanner for Pepe Energy.

Runs 100% locally. Stores raw PDFs, API captures, and DOM snapshots strictly
under a private 0700 directory (0600 files). Prints ONLY value-free receipts
(counts, route templates, SHA-256 hashes, status) to stdout so no bill PII or
amounts ever enter a cloud LLM context.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
LAYA_DIR = APP_ROOT / "skills" / "personal-crew" / "scripts"
sys.path.insert(0, str(LAYA_DIR))
import laya_driver  # noqa: E402

DEFAULT_URL = "https://clientes.pepeenergy.com/v/e_850494/inicio"
RAW_BASE = APP_ROOT / "data" / "finance" / "raw" / "pepe"


def _ensure_private_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    os.chmod(path, 0o700)
    return path


def _chmod_private_files(directory: Path) -> None:
    for p in directory.rglob("*"):
        if p.is_dir():
            os.chmod(p, 0o700)
        elif p.is_file():
            os.chmod(p, 0o600)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_ego_script(url: str, raw_dir: Path, task_space_name: str, max_more_clicks: int = 20, take_over_id: int | None = None) -> str:
    pdfs_dir = raw_dir / "pdfs"
    snaps_dir = raw_dir / "snapshots"
    api_base_path = raw_dir / "api-baseline.json"
    api_ext_path = raw_dir / "api-extended.json"
    receipt_path = raw_dir / "ego-receipt.json"

    # Note: Ego-browser Node.js does not inherit shell env/cwd; all paths are absolute.
    return f"""
const fs = await import("node:fs/promises");
const path = await import("node:path");
const crypto = await import("node:crypto");

const URL_START = {json.dumps(url)};
const PDFS_DIR = {json.dumps(str(pdfs_dir))};
const SNAPS_DIR = {json.dumps(str(snaps_dir))};
const API_BASE_PATH = {json.dumps(str(api_base_path))};
const API_EXT_PATH = {json.dumps(str(api_ext_path))};
const RECEIPT_PATH = {json.dumps(str(receipt_path))};
// READ-ONLY GUARD (owner 2026-12-13): never modify contract/power/billing.
// The Ego nodejs context has no window; install the fetch blocker INSIDE the
// page via page.evaluate on every page before any site interaction.
const READONLY_FETCH_PATCH = `
  window.__pepeRoFetch = window.fetch.bind(window);
  window.fetch = (input, init) => {{
    const m = ((init && init.method) || "GET").toUpperCase();
    if (m !== "GET" && m !== "HEAD") {{
      return Promise.reject(new Error("READONLY_BLOCKED: non-GET fetch blocked by pepe sync guard"));
    }}
    return window.__pepeRoFetch(input, init);
  }};
`;
const READONLY_BLOCK_RE = /(guardar|save|confirmar|confirm|modificar|modify|cambiar|change|editar|edit|actualizar|update|enviar|send|submit|contratar|potencia.*(cambiar|modificar|save)|solicitar)/i;
const MAX_MORE_CLICKS = {int(max_more_clicks)};

await fs.mkdir(PDFS_DIR, {{ recursive: true, mode: 0o700 }});
await fs.mkdir(SNAPS_DIR, {{ recursive: true, mode: 0o700 }});

const task = {f"await takeOverTaskSpace({int(take_over_id)})" if take_over_id else f"await taskSpace({json.dumps(task_space_name)})"};
const page = task.page("p1");

await page.goto(URL_START, {{ timeout: 30000, waitUntil: "domcontentloaded" }});
await page.evaluate((src) => {{ eval(src); }}, READONLY_FETCH_PATCH).catch(() => {{}});
await page.waitForTimeout(5000);

const checkState = async () => {{
  return await page.evaluate(() => {{
    const all = [];
    const walk = (root) => {{
      for (const n of root.querySelectorAll("*")) {{
        all.push(n);
        if (n.shadowRoot) walk(n.shadowRoot);
      }}
    }};
    walk(document);
    const text = all.map((n) => n.innerText || "").join(" ");
    return {{
      path: location.pathname.replace(/e_[^/]+/g, "e_[household]"),
      passwordFields: document.querySelectorAll("input[type=password]").length,
      captcha: /captcha|verifica que eres|unusual activity/i.test(text),
      ready: /Inicio/.test(text) && /Facturas/.test(text),
    }};
  }});
}};

let state = await checkState();
if (!state.ready || state.passwordFields > 0 || state.captcha) {{
  await fs.writeFile(RECEIPT_PATH, JSON.stringify({{
    ok: false,
    needs_handoff: true,
    taskSpaceId: task.spaceId,
    state,
  }}, null, 2), {{ mode: 0o600 }});
  await task.handOff();
  console.log(JSON.stringify({{ ok: false, needs_handoff: true, taskSpaceId: task.spaceId, state }}));
  process.exit(0);
}}

const saveSnap = async (name) => {{
  const snap = await page.snapshot({{ scope: "full_page", includeActionMarks: true, includeStableLocator: true }});
  await fs.writeFile(path.join(SNAPS_DIR, name + ".txt"), snap, {{ mode: 0o600 }});
  return snap;
}};

const sleep = (ms) => page.waitForTimeout(ms);

const clickByExactText = async (exactText) => {{
  if (READONLY_BLOCK_RE.test(exactText)) {{ throw new Error("READONLY_BLOCKED: refusing click on '" + exactText + "'"); }}
  const clicked = await page.evaluate((target) => {{
    const norm = (s) => (s || "").replace(/\\s+/g, " ").trim().toLowerCase();
    const want = norm(target);
    const matches = [];
    const walk = (root) => {{
      for (const n of root.querySelectorAll("a, button, [role=button], [role=link], [role=tab]")) {{
        const t = norm(n.innerText || n.getAttribute("aria-label") || "");
        if (t === want && n.offsetParent !== null) matches.push(n);
      }}
      for (const n of root.querySelectorAll("*")) {{
        if (n.shadowRoot) walk(n.shadowRoot);
      }}
    }};
    walk(document);
    if (!matches.length) return false;
    matches[0].click();
    return true;
  }}, exactText);
  if (!clicked) {{
    await page.click(`text="${{exactText}}"`, {{ label: `open ${{exactText}}`, timeout: 8000 }});
  }}
}};

// 1. Inicio snapshot
await saveSnap("01-inicio");

// 2. Facturas: load ALL historical bills via "Ver más facturas", then download each PDF
await clickByExactText("Facturas");
await sleep(3000);

let moreClicks = 0;
for (let i = 0; i < MAX_MORE_CLICKS; i++) {{
  const clickedMore = await page.evaluate(() => {{
    let target = null;
    const walk = (root) => {{
      for (const n of root.querySelectorAll("button, a, [role=button]")) {{
        if (/ver m[aá]s facturas/i.test(n.innerText || n.textContent || "") && n.offsetParent !== null) {{
          target = n;
          return;
        }}
      }}
      for (const n of root.querySelectorAll("*")) {{
        if (n.shadowRoot && !target) walk(n.shadowRoot);
      }}
    }};
    walk(document);
    if (!target) return false;
    target.click();
    return true;
  }});
  if (!clickedMore) break;
  moreClicks++;
  await sleep(2500);
}}

const facturasSnap = await saveSnap("02-facturas-all");

// Click each invoice card by month label, locate its matching DESCARGAR button, and deduplicate by SHA-256
const downloadRecords = [];
const seenHashes = new Set();
const monthLabels = [...new Set(facturasSnap.match(/\\b(?:Enero|Febrero|Marzo|Abril|Mayo|Junio|Julio|Agosto|Septiembre|Octubre|Noviembre|Diciembre)\\s+\\d{{4}}\\b/g) || [])];

for (let idx = 0; idx < monthLabels.length; idx++) {{
  const mLabel = monthLabels[idx];
  // 1) Scroll & click the month card in shadow DOM (match leaf or smallest element containing mLabel)
  await page.evaluate((targetMonth) => {{
    const norm = (s) => (s || "").replace(/\\s+/g, " ").trim().toLowerCase();
    const want = norm(targetMonth);
    const candidates = [];
    const walk = (root) => {{
      for (const n of root.querySelectorAll("*")) {{
        const t = norm(n.innerText || n.textContent || "");
        if (t === want || (t.includes(want) && t.length < want.length + 30)) {{
          candidates.push(n);
        }}
        if (n.shadowRoot) walk(n.shadowRoot);
      }}
    }};
    walk(document);
    // Prefer deepest (last) element in tree that matches
    const el = candidates[candidates.length - 1];
    if (el) {{
      el.scrollIntoView({{ block: "center" }});
      el.click();
    }}
  }}, mLabel);
  await sleep(1200);

  // 2) Click the matching DESCARGAR button (never crash on unhandled rejection)
  let dlPromise = null;
  try {{
    dlPromise = page.waitForEvent("download", {{ timeout: 15000 }}).catch(() => null);
    const clickedBtn = await page.evaluate((targetIndex) => {{
      const norm = (s) => (s || "").replace(/\\s+/g, " ").trim();
      const allBtns = [];
      const collectBtns = (root) => {{
        for (const n of root.querySelectorAll("button, [role=button], a")) {{
          const t = norm(n.innerText || n.getAttribute("aria-label") || "");
          if (/^DESCARGAR$/i.test(t) && n.offsetParent !== null) allBtns.push(n);
        }}
        for (const n of root.querySelectorAll("*")) {{
          if (n.shadowRoot) collectBtns(n.shadowRoot);
        }}
      }};
      collectBtns(document);
      if (!allBtns.length) return false;
      // If all cards are expanded at once, pick allBtns[targetIndex]; if only 1 card expands at a time, pick allBtns[0]
      const chosen = allBtns.length > targetIndex ? allBtns[targetIndex] : (allBtns.length === 1 ? allBtns[0] : allBtns[allBtns.length - 1]);
      chosen.scrollIntoView({{ block: "center" }});
      chosen.click();
      return true;
    }}, idx);

    if (!clickedBtn) {{
      downloadRecords.push({{ index: idx + 1, error: "no_download_button" }});
      continue;
    }}
    const dl = await dlPromise;
    if (!dl) {{
      downloadRecords.push({{ index: idx + 1, error: "download_timeout" }});
      continue;
    }}
    const suggested = dl.suggestedFilename() || `invoice_${{idx + 1}}.pdf`;
    const safeMonth = mLabel.toLowerCase().replace(/\\s+/g, "_");
    const safeName = `${{String(idx + 1).padStart(3, "0")}}_${{safeMonth}}_${{suggested.replace(/[^a-zA-Z0-9._-]/g, "_")}}`;
    const outPath = path.join(PDFS_DIR, safeName);
    await dl.saveAs(outPath);
    const fail = await dl.failure();
    const head = await fs.readFile(outPath);
    const isPdf = head.subarray(0, 5).toString("ascii") === "%PDF-";
    const digest = crypto.createHash("sha256").update(head).digest("hex");
    if (!isPdf || seenHashes.has(digest)) {{
      await fs.unlink(outPath).catch(() => {{}});
      downloadRecords.push({{
        index: idx + 1,
        is_pdf: isPdf,
        duplicate_skipped: seenHashes.has(digest),
      }});
      continue;
    }}
    seenHashes.add(digest);
    await fs.chmod(outPath, 0o600);
    downloadRecords.push({{
      index: idx + 1,
      file: safeName,
      bytes: head.length,
      is_pdf: true,
      sha256: digest,
      failure: fail || null,
    }});
    await sleep(1500);
  }} catch {{
    downloadRecords.push({{ index: idx + 1, error: "download_timeout_or_missing" }});
  }}
}}

// 3. Consumo: visit tab and scan all blocks & time-range tabs
let consumoBlocks = {{}};
const timeTabsClicked = [];
try {{
  await clickByExactText("Consumo");
  await sleep(4000);
  const consumoSnap = await saveSnap("03-consumo-main");
  consumoBlocks = {{
    hasHistory: /Consumo hist[oó]rico/i.test(consumoSnap),
    hasPeak: /HORAS PUNTA/i.test(consumoSnap),
    hasPower: /AN[ÁA]LISIS DE TU POTENCIA/i.test(consumoSnap),
    hasComparison: /COMPARATIVA/i.test(consumoSnap),
    hasEquipment: /QU[ÉE] CONSUME QU[ÉE]/i.test(consumoSnap),
  }};

  // Click through common timeframe / view buttons inside Consumo (Año, Mes, Semana, Día, Histórico, VER POTENCIA)
  for (const label of ["Año", "Mes", "Semana", "Día", "Histórico", "VER POTENCIA"]) {{
    try {{
      await clickByExactText(label);
      await sleep(2000);
      await saveSnap(`03-consumo-${{label.toLowerCase().replace(/\\s+/g, "-")}}`);
      timeTabsClicked.push(label);
    }} catch {{}}
  }}
}} catch {{}}

// 4. Contrato & Contacto
let hasContract = false;
try {{
  await clickByExactText("Inicio");
  await sleep(2000);
  await clickByExactText("Ir al contrato");
  await sleep(3000);
  await saveSnap("04-contrato");
  hasContract = true;
}} catch {{}}

let hasContacto = false;
try {{
  await clickByExactText("Contacto");
  await sleep(3000);
  await saveSnap("05-contacto");
  hasContacto = true;
}} catch {{}}

// 5. Capture all observed read-only /api/v1.2/... GET endpoints (per-URL so page.evaluate never hits 15s timeout)
const rawUrls = await page.evaluate(() => {{
  return [...new Set(performance.getEntriesByType("resource").map((e) => e.name))]
    .filter((u) => {{
      try {{
        const p = new URL(u).pathname;
        return /\\/api\\/v1\\.2\\/(?:places\\/[^/]+\\/(?:invoices\\/(?:by_period|summary)|payment-agreements\\/terms)|contracts\\/electricity\\/[^/]+(?:\\/consumption\\/(?:months|heatmap|current|options|equipment))?)/.test(p);
      }} catch {{
        return false;
      }}
    }});
}});

const baseline = {{}};
const extended = {{}};
for (const u of rawUrls) {{
  const urlObj = new URL(u);
  const redactedPath = urlObj.pathname
    .replace(/e_[^/]+/g, "e_[household]")
    .replace(/[0-9a-f]{{12,}}/gi, "[id]");
  const redactedFull = redactedPath + (urlObj.search || "");
  try {{
    const res = await page.evaluate(async (targetUrl) => {{
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), 8000);
      try {{
        const resp = await fetch(targetUrl, {{ credentials: "include", redirect: "error", cache: "no-store", signal: ctrl.signal }});
        const body = await resp.json();
        return {{ status: resp.status, body }};
      }} finally {{
        clearTimeout(timer);
      }}
    }}, u);
    extended[redactedFull] = res;
    if (!(redactedPath in baseline) && res.status === 200) {{
      baseline[redactedPath] = res;
    }}
  }} catch {{
    extended[redactedFull] = {{ status: 0, error: "fetch_failed" }};
  }}
}}
const captured = {{ baseline, extended }};

await fs.writeFile(API_BASE_PATH, JSON.stringify(captured.baseline, null, 2), {{ mode: 0o600 }});
await fs.writeFile(API_EXT_PATH, JSON.stringify(captured.extended, null, 2), {{ mode: 0o600 }});

const receipt = {{
  ok: true,
  taskSpaceId: task.spaceId,
  more_facturas_clicks: moreClicks,
  months_visible: monthLabels.length,
  pdfs_downloaded: downloadRecords.filter((r) => r.is_pdf).length,
  pdf_errors: downloadRecords.filter((r) => !r.is_pdf).length,
  consumo_blocks: consumoBlocks,
  consumo_time_tabs: timeTabsClicked,
  contract_scanned: hasContract,
  contacto_scanned: hasContacto,
  api_baseline_routes: Object.keys(captured.baseline).sort(),
  api_extended_routes: Object.keys(captured.extended).sort(),
}};
await fs.writeFile(RECEIPT_PATH, JSON.stringify(receipt, null, 2), {{ mode: 0o600 }});
console.log(JSON.stringify(receipt));
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Laya + Ego Lite local Pepe Energy all-time scanner")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--task-space", default="pepe-energy-all-time-audit")
    parser.add_argument("--take-over", type=int, default=None, help="Resume an existing TaskSpace id after user handles a prompt")
    parser.add_argument("--max-more", type=int, default=20)
    args = parser.parse_args()

    # Step 1: Laya System-1 site routing
    route_decision = laya_driver.route_site_pack(
        "Scan Pepe Energy portal, download all facturas and consumption blocks",
        args.url,
    )

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw_dir = _ensure_private_dir(RAW_BASE / stamp)
    script_text = build_ego_script(
        args.url, raw_dir, args.task_space, max_more_clicks=args.max_more, take_over_id=args.take_over
    )

    proc = subprocess.run(
        ["/Users/luisbrel/.local/bin/ego-browser", "nodejs"],
        input=script_text,
        text=True,
        capture_output=True,
        timeout=300,
        check=False,
    )

    _chmod_private_files(raw_dir)

    if proc.returncode != 0:
        print(json.dumps({
            "ok": False,
            "error": "ego_browser_failed",
            "returncode": proc.returncode,
            "stderr_tail": (proc.stderr or "")[-400:],
            "laya_route": route_decision,
        }, ensure_ascii=False))
        return 1

    receipt_path = raw_dir / "ego-receipt.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8")) if receipt_path.is_file() else {}

    # Compute local SHA-256 manifest for downloaded PDFs (never printing PII)
    pdfs_dir = raw_dir / "pdfs"
    pdf_hashes = []
    if pdfs_dir.is_dir():
        for pdf in sorted(pdfs_dir.glob("*.pdf")):
            pdf_hashes.append({"file": pdf.name, "bytes": pdf.stat().st_size, "sha256": _sha256(pdf)})
    manifest = {
        "scanned_at": stamp,
        "laya_route": route_decision,
        "raw_dir": str(raw_dir),
        "receipt": receipt,
        "pdfs": pdf_hashes,
    }
    manifest_path = raw_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    os.chmod(manifest_path, 0o600)

    print(json.dumps({
        "ok": receipt.get("ok", False),
        "needs_handoff": receipt.get("needs_handoff", False),
        "laya_site_pack": route_decision.get("site_pack"),
        "raw_dir": str(raw_dir),
        "manifest_path": str(manifest_path),
        "receipt": receipt,
        "pdf_count": len(pdf_hashes),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
