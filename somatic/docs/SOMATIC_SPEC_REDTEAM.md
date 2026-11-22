VERDICT: REJECT
AUDITOR: Local Occamy (occamy-1.0-oq6e-mtp)
UNGROUNDED_OR_DISPUTED: No raw evidence files provided; 1 missing DDL table, 2 arithmetic discrepancies in SVG morph formulas, 1 unexplained day-of-week restriction, and 1 unresolved build-directory gap.

- **No raw evidence provided.** The RAW EVIDENCE section states "(none provided)". Every number, path, SHA, symbol name, and architectural assumption in `somatic_spec.md` is unverified against primary source files. This alone is a REJECT — the audit cannot pass or warn on claims that have nothing to cross-check against.

- **Missing DDL table: `sync_outbox`.** Section 1.4 (Persistence, Offline-First Sync) states every mutation "appends a row to `sync_outbox`" and the Phase 2 acceptance gate describes `sync_outbox` draining to 0. Section 4.2 (`schema.sql`) defines `sync_applied_mutations` (the idempotency ledger) but **never defines a `sync_outbox` table**. The outbox table referenced by the architecture and the Phase 2 gates does not exist in the DDL. This is a hard contradiction between §1.4/§6 Phase 2 gates and §4.2.

- **Waist width arithmetic discrepancy (baseline W=101).** The Ramanujan inverse-width formula `ellipseFactor = (2*a)/(π*(3*(a+1) - sqrt((3a+1)(a+3))))` with `a = 1.1955` yields `ellipseFactor ≈ 0.34598`, giving `waistWidthCm = 101 × 0.34598 ≈ 34.94 cm`. The spec claims **34.59 cm** (a 0.35 cm / ~1% shortfall). This propagates: `waistDepthCm` is stated as 28.93 cm (which equals 34.59/1.1955) but should be **~29.23 cm** if the formula is implemented as written.

- **Waist width arithmetic discrepancy (goal W=88).** With `a = 1.3060`, the formula yields `ellipseFactor ≈ 0.3590`, giving `waistWidthCm = 88 × 0.3590 ≈ 31.59 cm`. The spec claims **31.26 cm** (a 0.33 cm shortfall). Correspondingly `waistDepthCm` should be **~23.94 cm** from 31.59/1.306 = 24.19 cm, not the stated 23.94 cm (which is consistent with the incorrect 31.26 value).

- **Unexplained day-of-week restriction in Rule 5 Predicate D.** The MET-Min below-threshold nudge is evaluated only on `Thursday–Sunday` with no rationale. The rolling 7-day MET-min is computable every day. No justification is given for restricting this predicate to 4 weekdays — this is an ungrounded design constraint that needs documentation.

- **Build directory gap (`dist` vs `dist-mobile`).** Section 1.3 `build.mjs` outputs to `ui/dist/index.mjs`. Section 1.5 `capacitor.config.ts` points `webDir` to `../ui/dist-mobile`, described as "a 15-line index.html wrapper." No build script in the Phase 1 file list (Section 6) produces `dist-mobile`. The wrapper HTML and its `API_BASE_URL` over Tailscale MagicDNS are undefined in the provided pipeline. This is a missing artifact in the delivery roadmap.

- **`anthropometrics.updated_at_ms` vs `measured_fasted` DDL note.** Minor: `measured_fasted INTEGER NOT NULL DEFAULT 1` maps the TS `boolean` to an integer 1/0. This is functionally correct in SQLite but worth noting for the TS↔DB parity gate.

- **No commit SHAs, file hashes, or hardware provenance available** to verify build toolchain (esbuild version, Node `import.meta.dirname`, Tailwind CLI) or the Apple Silicon MLX local server endpoint (`127.0.0.1:8090`). These are architectural assumptions with zero supporting evidence.

- **`SomaticFigureSvg.tsx` coordinate claims** (e.g., `xChestPlane = 496.2`, `xAbdomenApex baseline = 502.8 → +6.6 px`, `xAbdomenApex goal = 483.6 → -12.6 px`) are internally consistent **with each other** but are only verifiable against the morph formulas — which themselves contain the arithmetic discrepancies noted above. The +6.6 / -12.6 px acceptance gate values depend on the 34.59/31.26 cm waist widths and would shift to ~+6.9 / ~-12.3 px if the formulas were evaluated correctly.

- **External references unverified:** "Xu et al. 2026 MET-Min U-Curve" (a 2026 citation is future-dated relative to typical 2024/2025 authoring), "Covassin et al. (2022)" sleep checklist, and the Spain 024 hotline reference cannot be confirmed against any provided evidence. The 024 reference is plausibly correct (Spain's psychological crisis line), but the two academic citations are ungrounded without a bibliography file.

- **`app.json` route list vs `permissions.api` list:** These two arrays are identical, which is consistent. However, the `network` permission is `"gateway-proxy-only"` — a KiroCrew Gateway-specific concept with no raw evidence to confirm it is a real, enforced permission class.

- **`proxy_auth.py` `removeprefix` compatibility:** `provided_sig.removeprefix("sha256=")` requires Python 3.9+. The `backend/requirements.txt` file is not provided, so the minimum Python version is unverified. If the Gateway runtime ships Python 3.8 or lower, this method call would crash at runtime.

- **`build.mjs` `import.meta.dirname`:** This is a Node 22+ feature (earlier versions use `import.meta.url` with `fileURLToPath`). No Node version is specified in the unprovided `package.json`. This is another unverified runtime assumption.

**Bottom line:** The specification is internally well-structured and most cross-section references (DDL↔TS interfaces, rule engine↔UI behavior, seed data↔cookbook examples) are consistent. However, with **zero raw evidence files provided**, no claim can be verified, and there are 2 confirmed arithmetic discrepancies in the core SVG morph formulas plus 1 missing DDL table (`sync_outbox`). REJECT.
