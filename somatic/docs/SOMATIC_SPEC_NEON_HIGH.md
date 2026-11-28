**Historical specification notice:** This document includes proposed architecture and clinical projections that have not all been verified against the current app. Historical quantitative claims flagged by the provenance audit are [DISPUTED — RE-RUN REQUIRED] until reviewed; in particular, predicted changes in waist and visceral fat must not be treated as patient-specific outcomes. Examples and acceptance targets are not evidence of measured results. For current delivery decisions and implementation status, see `PLAN.md`, `STATUS.md`, and the maintenance note at the end of this document.

Gemini said
Kirocrew // SOMATIC — Consolidated Architecture & Implementation Specification

App Root: somatic/

Target Runtime: KiroCrew Gateway (ES Module UI mount + FastAPI subprocess backend) with Phase 2 Capacitor iOS/Android shell.

Clinical Target Profile: 27yo male, 192 cm, 104.0 kg baseline (BMI 28.21 kg/m², L4–L5 waist 101.0 cm, WHtR 0.526) transitioning to 88.0–92.0 kg, clinical waist under 96.0 cm (WHtR under 0.50), athletic waist 88.0 cm.

1. KiroCrew Gateway Integration & Tech Stack
1.1 App Manifest (somatic/app.json)

The KiroCrew Gateway discovers somatic via app.json, dynamically assigns an ephemeral loopback port ("auto"), injects KIROCREW_PROXY_SECRET and PORT into the FastAPI process environment, proxies /api/apps/somatic/*, and dynamically imports ui/dist/index.mjs.

JSON
{
  "name": "somatic",
  "displayName": "Kirocrew // SOMATIC",
  "version": "1.0.0",
  "description": "Precision visceral adipose & circadian recomposition system",
  "iconPath": "assets/icon.svg",
  "ui": {
    "entry": "dist/index.mjs",
    "basePath": "ui",
    "exportName": "default",
    "mountType": "react-esm",
    "mobileFirst": true
  },
  "backend": {
    "runtime": "python3",
    "entryPoint": "backend/main.py",
    "command": ["uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "${PORT}"],
    "port": "auto",
    "healthCheck": {
      "path": "/api/apps/somatic/health",
      "intervalMs": 15000,
      "timeoutMs": 3000
    },
    "routes": [
      "/api/apps/somatic/health",
      "/api/apps/somatic/bootstrap",
      "/api/apps/somatic/sync",
      "/api/apps/somatic/daily/*",
      "/api/apps/somatic/anthropometrics/*",
      "/api/apps/somatic/meals/*",
      "/api/apps/somatic/foods/*",
      "/api/apps/somatic/workouts/*",
      "/api/apps/somatic/tva/*",
      "/api/apps/somatic/signals/*",
      "/api/apps/somatic/rules/evaluate",
      "/api/apps/somatic/vision/analyze",
      "/api/apps/somatic/export/*"
    ]
  },
  "permissions": {
    "api": [
      "/api/apps/somatic/health",
      "/api/apps/somatic/bootstrap",
      "/api/apps/somatic/sync",
      "/api/apps/somatic/daily/*",
      "/api/apps/somatic/anthropometrics/*",
      "/api/apps/somatic/meals/*",
      "/api/apps/somatic/foods/*",
      "/api/apps/somatic/workouts/*",
      "/api/apps/somatic/tva/*",
      "/api/apps/somatic/signals/*",
      "/api/apps/somatic/rules/evaluate",
      "/api/apps/somatic/vision/analyze",
      "/api/apps/somatic/export/*"
    ],
    "storage": ["data/somatic.db", "data/media/"],
    "network": ["gateway-proxy-only"]
  }
}


Icon Specification (assets/icon.svg): Strictly 512x512 opaque SVG (viewBox="0 0 512 512", full #191d19 solid rounded background rect, geometric Sage #4b6344 torso-axis + Pearl #f7f6f2 concentric waist-caliper rings; zero transparent canvas bleed).

1.2 Gateway HMAC Proxy Authentication (backend/proxy_auth.py)

All routes except /api/apps/somatic/health enforce Gateway HMAC-SHA256 verification so direct localhost requests from rogue local processes are rejected.

Python
import hashlib
import hmac
import os
import time
from fastapi import Depends, HTTPException, Request, status

PROXY_SECRET_ENV = "KIROCREW_PROXY_SECRET"
SIGNATURE_HEADER = "X-KiroCrew-Signature"
TIMESTAMP_HEADER = "X-KiroCrew-Timestamp"
MAX_SKEW_SECONDS = 300


async def verify_gateway_hmac(request: Request) -> None:
    secret = os.environ.get(PROXY_SECRET_ENV)
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="KIROCREW_PROXY_SECRET is not configured in backend environment",
        )

    provided_sig = request.headers.get(SIGNATURE_HEADER)
    raw_ts = request.headers.get(TIMESTAMP_HEADER)

    if not provided_sig or not raw_ts:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing KiroCrew gateway authentication headers",
        )

    try:
        req_ts = int(raw_ts)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed gateway timestamp",
        ) from exc

    if abs(int(time.time()) - req_ts) > MAX_SKEW_SECONDS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Gateway request signature expired",
        )

    body = await request.body()
    body_hash = hashlib.sha256(body).hexdigest()
    canonical = f"{request.method.upper()}\n{request.url.path}\n{raw_ts}\n{body_hash}".encode("utf-8")
    expected_sig = hmac.new(secret.encode("utf-8"), canonical, hashlib.sha256).hexdigest()

    clean_provided = provided_sig.removeprefix("sha256=")
    if not hmac.compare_digest(expected_sig, clean_provided):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid KiroCrew gateway HMAC signature",
        )


GatewayAuth = Depends(verify_gateway_hmac)

1.3 Frontend Build Pipeline (ui/build.mjs + esbuild)

Matches agentic-voice-crew-bridge and venture-control — no Vite. esbuild compiles React 18 + TypeScript + compiled Tailwind CSS into a single Gateway-mountable ES module (ui/dist/index.mjs) plus an inline CSS injection hook so the Gateway shell mounts SOMATIC with zero external stylesheet path breakage over LAN or Tailscale.

JavaScript
// ui/build.mjs
import * as esbuild from "esbuild";
import { execSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const isWatch = process.argv.includes("--watch");
const rootDir = path.resolve(import.meta.dirname);
const distDir = path.join(rootDir, "dist");

fs.mkdirSync(distDir, { recursive: true });

// 1. Compile Tailwind CSS to dist/somatic.css
function buildCss() {
  execSync(
    "npx tailwindcss -i ./src/styles/globals.css -o ./dist/somatic.css --minify",
    { cwd: rootDir, stdio: "inherit" }
  );
}

// 2. Plugin to inline compiled CSS into dist/index.mjs so Gateway ESM mount is self-contained
const inlineCssPlugin = {
  name: "somatic-inline-css",
  setup(build) {
    build.onResolve({ filter: /^virtual:somatic-css$/ }, () => ({
      path: "somatic.css",
      namespace: "somatic-css",
    }));
    build.onLoad({ filter: /.*/, namespace: "somatic-css" }, () => {
      const cssText = fs.readFileSync(path.join(distDir, "somatic.css"), "utf8");
      return {
        contents: `
          export function injectSomaticStyles() {
            if (typeof document === "undefined") return;
            if (document.getElementById("somatic-styles")) return;
            const style = document.createElement("style");
            style.id = "somatic-styles";
            style.textContent = ${JSON.stringify(cssText)};
            document.head.appendChild(style);
          }
        `,
        loader: "js",
      };
    });
  },
};

buildCss();

const ctx = await esbuild.context({
  entryPoints: [path.join(rootDir, "src/index.tsx")],
  outfile: path.join(distDir, "index.mjs"),
  bundle: true,
  format: "esm",
  target: ["es2022", "safari16", "chrome115"],
  jsx: "automatic",
  minify: !isWatch,
  sourcemap: isWatch ? "inline" : true,
  external: [], // Fully self-contained bundle; optionally mark react/react-dom external if Gateway host exposes shared import-map
  define: {
    "process.env.NODE_ENV": JSON.stringify(isWatch ? "development" : "production"),
  },
  plugins: [inlineCssPlugin],
});

if (isWatch) {
  await ctx.watch();
  console.log("[somatic] esbuild watching ui/src -> ui/dist/index.mjs");
} else {
  await ctx.rebuild();
  await ctx.dispose();
  console.log("[somatic] Built ui/dist/index.mjs");
}

1.4 Persistence, Offline-First Sync & Vision Proxy Architecture

Server Authority: SQLite at somatic/data/somatic.db running in WAL mode (PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON;).

Client Cache & Outbox: IndexedDB (somatic_local_v1) managed via a zero-dependency typed wrapper (ui/src/sync/idb.ts).

Every mutation (LOG_MEAL, LOG_WEIGHT, LOG_WAIST, LOG_WORKOUT, LOG_TVA, LOG_SLEEP, LOG_MOOD) generates a client UUIDv7, writes immediately to IndexedDB stores, updates the UI optimistically, and appends a row to sync_outbox.

Sync engine flushes POST /api/apps/somatic/sync on mutation, tab visibility restore, and online event.

Conflict Resolution: Last-Write-Wins (LWW) per entity using monotonic updated_at_ms + client_mutation_id idempotency keys (duplicate deliveries are no-ops on SQLite).

Vision Meal Analysis Proxy (POST /api/apps/somatic/vision/analyze):

Accepts multipart/form-data (image JPEG/WebP compressed client-side to max 1280px, meal_slot, user_note).

Zero API keys in browser. Backend reads SOMATIC_VISION_PROVIDER ("gemini" default, "mlx" local Apple Silicon fallback).

Gemini route uses GEMINI_API_KEY from server environment with structured JSON schema output (items[], estimated_grams, state_ambiguous: boolean, sfa_grams, soluble_fiber_grams, confidence).

MLX route calls local [http://127.0.0.1:8090/v1/chat/completions](http://127.0.0.1:8090/v1/chat/completions) (mlx-vlm server) with identical JSON schema.

Mandatory Post-Vision Guard: If any detected item matches dry_vs_cooked_ambiguous (quinoa, rice, oats, lentils, chickpeas, pasta), the backend flags requires_state_confirmation = true and blocks final macro commitment until the user explicitly selects Cooked or Dry in the review sheet.

1.5 Phase 2 Capacitor Native Shell Architecture

Located in mobile/ (sibling directory to ui/, zero impact on Gateway web build):

Web Asset Source: mobile/capacitor.config.ts points webDir to ../ui/dist-mobile (a 15-line index.html wrapper loading ../ui/dist/index.mjs + configuring API_BASE_URL over Tailscale MagicDNS).

Capability Adapter (ui/src/platform/nativeBridge.ts): Runtime feature detection (Capacitor.isNativePlatform()):

Haptics (@capacitor/haptics): Tactile tick on TVA vacuum breath-hold milestones (every 10s), HIIT 60s/120s interval transitions, and meal log confirmation; graceful no-op in browser.

Local Notifications (@capacitor/local-notifications): Deterministic local schedule synced from circadian rules — 11:30 eTRE window open, 14:00 caffeine hard cutoff, 19:00 30-min kitchen closure warning, 19:30 hard kitchen close, 21:30 screens off, 22:45 sleep wind-down.

Camera (@capacitor/camera): Native sheet capture with instant downscaling to 1280px JPEG before posting to /api/apps/somatic/vision/analyze; falls back to <input type="file" accept="image/*" capture="environment"> in Safari/Chrome mobile web.

2. Information Architecture & Screen Map
2.1 Visual Design System & Tokens

High-craft clinical-editorial aesthetic inspired by precision instrumentation and physical lab notebooks — calm, legible in daylight and late-night environments, zero gamified neon clutter.

Token	Light Mode (Default)	Dark Mode	Semantic Usage
--bg-canvas	#f7f6f2 (Pearl)	#191d19 (Deep Slate)	Primary app background
--bg-surface	#ffffff	#212621	Cards, sheets, bottom nav
--bg-subtle	#eeece4	#293029	Metric pills, inactive tracks
--border-hairline	#dfddd3	#323a32	1px architectural dividers
--text-primary	#222622 (Graphite)	#f2f1ec	Headings, primary metrics
--text-muted	#5d635d	#9aa39a	Labels, clinical units, captions
--accent-sage	#4b6344 (Sage)	#6f8f65	Optimal zone, on-target status, TVA fascia
--accent-amber	#c46c27 (Amber)	#df8944	Caution, SFA approaching 15g, MET nearing 1,420
--accent-rust	#a34435 (Rust)	#d15c4a	Hard breach (SFA over 15g, sleep under 6h, cortisol ceiling)

Typography System:

Display / Editorial Headers: Newsreader (serif, optical sizing, weights 400/500) — screen titles, clinical verdicts, 24-week projection headline.

UI / Body: Inter (sans-serif, weights 400/500/600) — cards, controls, form inputs, guidance copy.

Telemetry / Numbers: IBM Plex Mono (font-variant-numeric: tabular-nums, weights 400/500/600) — every kcal, gram, cm, MET-min, WHtR, and timestamp.

2.2 Navigation Chrome (4 Tabs + Centered Persistent Camera FAB)

Fixed bottom navigation bar (mobile) / collapsible left rail + floating FAB (desktop wide viewport):

Body (Anthropometrics, 2D Parametric 8-Head SVG, 24-Week Scrubber, Bioenergetics & Macros)

Train (Xu et al. 2026 MET-Min U-Curve, Weekly Split, Interactive HIIT/RT Logger, Daily TVA Vacuum Timer)

[Center FAB — Camera] Elevated 56px circular #4b6344 Sage button breaking the top border of the nav bar → launches Somatic Vision & Quick-Log Sheet (Camera capture, Photo library, or Spain Food Presets).

Signals (Circadian 16:8 eTRE Clock, Hydration Pacer, LIPOGAIN-2 SFA/Omega-3 & IRAS Soluble Fiber Gauges, Sleep Log & Short-Sleep Defense Banner)

Mind (Daily Mood/Energy Check-in, MED Survival Mode Toggle/Auto-Trigger, Stress/Cortisol Journal, 3-Day Clinical Safety Boundary Guard)

2.3 Detailed Screen Map
Tab 1: Body

Top Status Banner (Rule Engine Slot): Surfaces highest-priority active rule (e.g., SHORT-SLEEP DEFENSE ACTIVE, LEPTIN REFEED DAY 3/6, or GLYCOGEN PLATEAU FILTER: HOLD CALORIES).

Hero Module — Interactive 2D Parametric 8-Head Male Silhouette: Dual toggle (Anterior + Sagittal Split default on desktop; swipeable on mobile), Goal Ghost (88 kg / 88 cm) toggle, VAT heatmap toggle, TVA fascia tension overlay toggle, and 24-Week Timeline Scrubber beneath showing real logged points plus Weeks 4–6 (1.5–3.0 cm waist drop) and Weeks 8–12 (15%–25% VAT drop) target bands.

Anthropometric Telemetry Strip: 4-column IBM Plex Mono readout: Weight (kg), L4–L5 Waist (cm), WHtR (clinical under 0.50 target badge), Est. VAT Delta (%). Quick "+ Log Morning Measure" modal (L4–L5 iliac crest instruction cue: exhaled, relaxed, level tape).

Daily Bioenergetics Card: Auto-switches between Training Day (2,670 kcal, P 210–225 g, C 275–290 g, F 75 g) and Rest/Light Day (2,400 kcal, P 200–210 g, C 230–242 g, F 70 g), displaying a locked red baseline line at the 2,110 kcal BMR safety floor.

6-Week Leptin Refeed Countdown Pill: Shows Day X of 42 until scheduled 5–7 day 2,900–3,100 kcal refeed block.

Tab 2: Train

Xu et al. 2026 MET-Min U-Curve Gauge: SVG parabolic curve plotting rolling 7-day MET-min with three marked clinical landmarks: Statistical Threshold (430), Optimal Peak (1,100, target plan ~1,145), and Overtraining Cortisol Ceiling (1,420). Color shifts Sage (430–1,250) → Amber (1,251–1,420) → Rust (above 1,420).

Weekly Protocol Strip (Mon–Sun):

Mon: RT A (45 min, 225 MET-min)

Tue: Cycle/Row HIIT 8 × 60s / 120s (34 min, 255 MET-min) — launches built-in interval timer

Wed: RT B (45 min, 225 MET-min)

Thu: Zone 2 Steady (40 min, 192 MET-min)

Fri: RT C + Finisher (45 min, 248 MET-min)

Sat: Outdoor Zone 2 (12,000 steps target)

Sun: Parasympathetic Recovery (8,000–10,000 steps, hard lockout badge: "Zero High Intensity")

Daily Step Counter Bar: 10,000 steps/day default target (12k Sat, 8–10k Sun).

Morning TVA Stomach Vacuum Module: Auto-selects protocol by program week:

Weeks 1–2: 4 × 15–20s (Supine / Quadruped posture cue)

Weeks 3+: 5 × 30–45s (Upright / Standing posture cue)

Built-in exhale-draw-hold timer with breathing cadence ring + haptic milestones.

Center FAB Modal: Camera & Spain Nutrition Safeguard Sheet

Mode 1 — Vision Capture: Live camera / upload → /api/apps/somatic/vision/analyze → itemized editable macro breakdown.

Mode 2 — Mandatory Cooked vs. Dry Interstitial: Automatically interrupts whenever Quinoa, Rice, Oats, Lentils, or Pasta is logged or detected. Displays high-contrast comparison card:

Example (Quinoa — 200 g):

Cooked (200 g): 240 kcal | 8.8 g P | 42.6 g C | 5.6 g fiber | 0.5 g SFA

Dry (200 g): 736 kcal | 28.2 g P | 128.4 g C | 14.0 g fiber | 1.4 g SFA (Amber warning: "3.07× calorie density — confirm state before saving")

Mode 3 — Spain Prep Presets (1-Tap):

Batch Baby Potatoes Calculator: Preloaded with the exact household batch formula (2 kg baby potatoes, halved cut-side down, 2 tbsp EVOO, 190°C Fan for 45 min) with a slider to log cooked portion weight in grams (auto-distributing EVOO MUFA/SFA accurately per portion).

Preloaded Spanish staple shortcuts (Mercadona/standard Spain staples: extra virgin olive oil, merluza, salmón, pechuga de pollo, clara de huevo, yogur griego 0%, lentejas cocidas, semillas de chía/lino molido, psyllium husk, avena).

Pre-Commit Pharmacology Check: Inline badges before tapping Save showing resulting daily SFA (flags Amber at 12–14.9 g, Rust at 15.0 g or more), Evening Fat Bolus (flags Rust if single meal after 17:00 exceeds 40 g total fat), and Viscous Soluble Fiber progress.

Tab 3: Signals

Circadian 24h Dial (16:8 eTRE): Radial clock highlighting active feeding window (11:30–19:30), caffeine cutoff (14:00), kitchen close (19:30), screens off (21:30), and sleep window (23:00–07:00). Live countdown to next gate.

Nutritional Pharmacology Matrix:

LIPOGAIN-2 Card: Daily SFA bar (0–15 g hard ceiling), PUFA+MUFA ratio readout, 2,000 mg/day EPA/DHA checkbox, evening fat bolus status.

IRAS Fiber Card: Dual bars — Total Fiber (35 g/day) and Viscous Soluble Fiber (12 g/day minimum).

Hydration & Stimulants Card: 3.5–4.0 L/day quick-add buttons (+250 ml, +500 ml), green tea / black coffee counter (locks warning after 14:00), zero liquid sugar / zero alcohol streak counter.

Sleep & Short-Sleep Defense Card: Morning log (bed_time, wake_time, duration_hours, quality_1_5). Logging under 6.0 h immediately renders the 3-step Covassin et al. (2022) checklist: (1) Calories locked at 2,400–2,670 kcal, (2) Pre-log dinner button + hard 19:30 kitchen lock, (3) Protein anchor above 190 g.

Tab 4: Mind

Daily Affect & Somatic Load Check-in: 5-point mood scale (1 = Depressed/Depleted to 5 = Grounded/Sharp), perceived stress (1–5), hunger/craving intensity (1–5), optional short note.

MED Survival Mode Card: Automatically activates on mood 1–2 (or manual toggle), collapsing the entire day's plan to 3 non-negotiable Minimum Effective Dose anchors: hit 2,400 kcal floor (zero guilt, zero restriction), 15 min daylight walk, and 23:00 bed target. Suppresses non-critical macro perfection alerts.

3-Day Safety Boundary Banner: Deterministic clinical escalation module that triggers when low mood (1–2) persists across 3 consecutive logged days — pauses aggressive recomposition prompts, locks maintenance calories, and surfaces structured personal support / healthcare professional contact actions.

3. 2D Parametric 8-Head Male SVG Specification
3.1 Coordinate System & 8-Head Anthropometric Grid

The component (ui/src/components/SomaticFigureSvg.tsx) renders a dual-view parametric vector body in a single viewBox="0 0 600 640" SVG (Anterior view centered at x = 165, Sagittal/Lateral right-facing profile centered at x = 445).

Vertical Scale (H_cm = 192): Total figure height H_px = 576 px (y_top = 32 to y_bottom = 608), giving an exact linear scale of s = 3.0 px/cm (1 head = 24 cm = 72 px).

8-Head Vertical Landmarks (y in px):

Head Unit	Anatomical Landmark	Height from Crown (cm)	SVG y (px)
0.00	Crown	0	32
1.00	Chin	24	104
1.33	Suprasternal notch / Neck base	32	128
1.58	Acromion / Shoulder line	38	146
2.15	Nipple / Chest plane (mesosternale)	51.6	186.8
2.85	Subcostal margin / Lower ribs	68.4	237.2
3.28	L4–L5 Iliac Crest (Clinical Waist)	78.7	268.2
3.95	Greater Trochanter / Hip plane	94.8	316.4
4.15	Perineum / Crotch	99.6	330.8
5.95	Mid-patella / Knee	142.8	460.4
8.00	Plantar sole	192.0	608.0
3.2 Exact Anthropometric Morphing Equations

Let current state inputs be:

W = Waist circumference at L4–L5 (cm, baseline 101.0, goal 88.0, clinical threshold 96.0)

C = Chest circumference (cm, baseline 110.0)

Hp = Hip circumference (cm, baseline 106.0)

Nk = Neck circumference (cm, baseline 41.0)

tvaScore = Rolling 14-day TVA vacuum completion ratio in [0.0, 1.0]

A. Horizontal Half-Widths (Anterior View, center x_a = 165)

Using elliptical cross-section approximations calibrated for a 192 cm male torso (biacromial breadth fixed by skeletal frame B_sh = 45.2 cm → half-width 67.8 px):

TypeScript
const SCALE = 3.0; // px per cm

// Neck half-width (circular approximation: r = Nk / (2 * pi))
const rNeckPx = (Nk / (2 * Math.PI)) * SCALE; // Baseline: 19.58 px

// Chest half-width (aspect ratio width:depth = 1.38:1 -> width = C * 0.369)
const halfChestPx = (C * 0.369 * 0.5) * SCALE; // Baseline 110cm -> 60.89 px

// Hip half-width (aspect ratio 1.34:1 -> width = Hp * 0.364)
const halfHipPx = (Hp * 0.364 * 0.5) * SCALE; // Baseline 106cm -> 57.88 px

// Waist L4-L5 half-width: as visceral & flank adiposity rises, aspect ratio rounds from 1.34 toward 1.18
const waistExcessCm = Math.max(0, W - 84.0);
const waistAspect = Math.max(1.18, 1.34 - 0.0085 * waistExcessCm);
// Ramanujan ellipse inverse width factor: width ≈ W * (a / (pi * (3*(a+1) - sqrt((3*a+1)*(a+3))))) * 2
const ellipseFactor = (a: number) =>
  (2 * a) / (Math.PI * (3 * (a + 1) - Math.sqrt((3 * a + 1) * (a + 3))));

const waistWidthCm = W * ellipseFactor(waistAspect);
const waistDepthCm = waistWidthCm / waistAspect;

const halfWaistPx = (waistWidthCm * 0.5) * SCALE;
// Baseline W=101 -> aspect=1.1955 -> width=34.59cm -> halfWaistPx=51.89 px
// Goal     W=88  -> aspect=1.3060 -> width=31.26cm -> halfWaistPx=46.89 px

B. Lateral Flank Fullness (Anterior Cubic Bézier Control Points)

Flank fullness ("love-handle" convexity between subcostal y = 237.2, L4–L5 y = 268.2, and trochanter y = 316.4) is controlled by a normalized flank fullness index F:

TypeScript
const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
const F = clamp((W - 86.0) / 18.0, 0.0, 1.25); // Baseline 101cm -> F = 0.833; Goal 88cm -> F = 0.111

// Lateral bulge offset added to Bézier handles at iliac crest (left = -1, right = +1)
const flankBulgePx = 9.5 * Math.pow(F, 1.15); // Baseline: +7.71 px outward; Goal: +0.76 px (tapered V)
const subcostalTaperPx = 4.2 * (1 - F);       // Pulls rib-to-waist inward as waist drops

// Right lateral torso contour from chest (y=186.8) -> L4-L5 (y=268.2) -> hip (y=316.4)
// Segment 1 (Chest -> Waist):
// P0 = (x_a + halfChestPx, 186.8)
// C1 = (x_a + halfChestPx - subcostalTaperPx, 224.0)
// C2 = (x_a + halfWaistPx + flankBulgePx * 0.65, 250.0)
// P1 = (x_a + halfWaistPx + flankBulgePx * 0.35, 268.2)
// Segment 2 (Waist -> Hip):
// C3 = (x_a + halfWaistPx + flankBulgePx, 286.0)
// C4 = (x_a + halfHipPx + flankBulgePx * 0.20, 302.0)
// P2 = (x_a + halfHipPx, 316.4)
// Left contour mirrors across x_a.

C. Anterior Visceral Protrusion Past the Chest Plane (Sagittal View, spine axis x_s = 415, facing right)

In the sagittal profile, the posterior thoracic/lumbar spine line sits at x_back with physiological lumbar lordosis. The sternum/chest plane x_chest_plane is the vertical reference line used clinically to evaluate anterior abdominal projection:

TypeScript
const chestDepthCm = (C * 0.369) / 1.38; // Baseline 110cm -> 29.41 cm
const xBackThoracic = 408;               // Posterior thoracic wall
const xBackLumbar = 416;                 // Physiological lumbar curve at L4-L5
const xChestPlane = xBackThoracic + chestDepthCm * SCALE; // Baseline: 408 + 88.2 = 496.2 px

// Visceral anterior sagitta: protrusion of anterior abdomen beyond chest plane
// Subtract subtle TVA tonicity tightening (up to 1.4 cm postural draw-in at full adherence)
const tvaPosturalDrawCm = 1.4 * tvaScore;
const effectiveAbdomenDepthCm = waistDepthCm - tvaPosturalDrawCm;

const xAbdomenApex = xBackLumbar + effectiveAbdomenDepthCm * SCALE;
// Protrusion past chest plane (positive = protrudes past sternum; negative = recessed athletic abdomen):
const visceralProtrusionPx = xAbdomenApex - xChestPlane;
// Baseline (W=101, tva=0): waistDepth=28.93cm -> xAbdomenApex = 416 + 86.8 = 502.8 px (+6.6 px past chest plane)
// Goal     (W=88,  tva=1): waistDepth=23.94cm, draw=1.4cm -> xAbdomenApex = 416 + 67.6 = 483.6 px (-12.6 px recessed behind chest plane)

// Sagittal anterior abdominal Bézier from xiphoid (y=218) -> umbilical apex (y=272) -> pubic symphysis (y=328):
// P0 = (xChestPlane - 4, 218)
// C1 = (xAbdomenApex + Math.max(0, visceralProtrusionPx * 0.45), 246)
// C2 = (xAbdomenApex + Math.max(0, visceralProtrusionPx * 0.25), 296)
// P1 = (xBackLumbar + 58, 328)


A thin vertical dashed reference line renders at x = xChestPlane from y = 175 to y = 335 with a live mono callout (+2.2 cm in Rust/Amber when protruding, -4.2 cm in Sage when recessed).

D. Goal Ghost Overlay (88.0 kg / 88.0 cm)

Computed by executing the identical morphing functions with locked constants (W_goal = 88.0, C_goal = 109.0, Hp_goal = 101.0, Nk_goal = 39.5, tvaScore = 1.0) and rendering both Anterior and Sagittal closed torso paths behind the active contour:

fill="none", stroke="#4b6344" (Sage), stroke-width="1.5", stroke-dasharray="4 4", opacity="0.55".

E. Visceral Adipose Tissue (VAT) Radial Gradient

Rendered inside a <clipPath id="torso-interior-clip"> matching the active body silhouette so the glow never bleeds outside the body contour:

TypeScript
// Normalized VAT area ratio (1.00 at 101cm baseline; ~0.48 at 88cm athletic waist)
// Clinical calibration: ~15-25% VAT area drop corresponds to ~4-6 cm waist drop (Weeks 8-12)
const vatRatio = clamp(1.0 - ((101.0 - W) / 13.0) * 0.52, 0.35, 1.15);

// Anterior VAT ellipse centered at umbilical/L4-L5 (cx=165, cy=270):
const vatRxAnterior = (18 + 26 * vatRatio); // Baseline: 44 px; Goal: 30.5 px
const vatRyAnterior = (20 + 28 * vatRatio); // Baseline: 48 px; Goal: 33.4 px

// Sagittal VAT pocket centered deep to anterior abdominal wall (cx = xBackLumbar + effectiveAbdomenDepthCm * 1.85, cy = 272):
const vatRxSagittal = (12 + 22 * vatRatio);
const vatRySagittal = (18 + 26 * vatRatio);

// Radial gradient stops:
// 0%   -> stop-color="#a34435" (Rust),  stop-opacity={0.18 + 0.44 * vatRatio}
// 55%  -> stop-color="#c46c27" (Amber), stop-opacity={0.08 + 0.24 * vatRatio}
// 100% -> stop-color="#c46c27",         stop-opacity="0"

F. TVA Fascia Tension Curve

Visualizes deep transversus abdominis bracing across the anterior waist (like an anatomical corset line between the bilateral iliac crests and subcostal arch):

Rendered as two mirrored inward-bowing quadratic curves spanning y = 238 to y = 296:

x_outer = halfWaistPx - 6

tensionPull = 4 + 10 * tvaScore + Math.max(0, (101 - W) * 0.45)

Control point pulls medially toward x_a ± (x_outer - tensionPull) at y = 268.2.

Stroke: #4b6344 (Sage), stroke-width = 1.2 + 1.0 * tvaScore, opacity = 0.25 + 0.60 * tvaScore, accompanied by horizontal directional tension ticks along L4–L5.

G. 24-Week Interactive Timeline Scrubber

Slider domain: week ∈ [0, 24] (step 0.5 weeks).

Past / Current Weeks (week <= currentWeek): Interpolates linearly between verified anthropometrics SQLite rows.

Projected Weeks (week > currentWeek): Applies a damped exponential physiological trajectory anchored to the latest verified waist W_now and weight M_now:

Calibrated to deliver 1.5–3.0 cm waist drop across Weeks 4–6 (~0.50–0.65 cm/wk initial visceral responsiveness) and 15%–25% VAT area reduction across Weeks 8–12, tapering toward the 88.0 cm / 88.0–92.0 kg asymptote by Weeks 20–24.

Visual tick bands on the scrubber rail highlight: Wk 4–6 (-1.5 to -3.0 cm), Wk 6 / 12 / 18 (Leptin Refeed plateaus), Wk 8–12 (-15% to -25% VAT), and WHtR 0.50 Clinical Crossing (96.0 cm).

4. Core Data Schema
4.1 TypeScript Domain Interfaces (ui/src/types/somatic.ts)
TypeScript
export type DayType = "training" | "rest" | "refeed" | "med_survival";
export type FoodWeightState = "cooked" | "dry" | "raw" | "as_packaged";
export type RuleSeverity = "info" | "caution" | "warning" | "critical";
export type RulePriority = 0 | 1 | 2 | 3; // 0 = Hard Safety Override

export interface UserProfile {
  id: "primary";
  ageYears: number;               // 27
  sex: "male";
  heightCm: number;               // 192.0
  bmrFloorKcal: number;           // 2110 (Hard floor)
  baselineWeightKg: number;       // 104.0
  baselineWaistCm: number;        // 101.0
  baselineNeckCm: number;         // 41.0
  baselineChestCm: number;        // 110.0
  baselineHipCm: number;          // 106.0
  targetWeightMinKg: number;      // 88.0
  targetWeightMaxKg: number;      // 92.0
  clinicalWaistMaxCm: number;     // 96.0
  athleticWaistGoalCm: number;    // 88.0
  programStartDate: string;       // ISO YYYY-MM-DD
  lastRefeedStartDate: string | null;
  etreWindowStart: string;        // "11:30"
  etreWindowEnd: string;          // "19:30"
  caffeineCutoff: string;         // "14:00"
  screensOffTime: string;         // "21:30"
  sleepTargetStart: string;       // "23:00"
  sleepTargetEnd: string;         // "07:00"
  updatedAtMs: number;
}

export interface AnthropometricEntry {
  id: string;                     // UUIDv7
  date: string;                   // YYYY-MM-DD
  weightKg: number | null;
  waistL4L5Cm: number | null;     // Exhaled iliac crest
  neckCm: number | null;
  chestCm: number | null;
  hipCm: number | null;
  whtr: number | null;            // waistL4L5Cm / 192.0
  bmi: number | null;             // weightKg / (1.92^2)
  estimatedVatIndex: number | null;
  measuredFasted: boolean;
  notes: string | null;
  updatedAtMs: number;
}

export interface FoodCatalogEntry {
  id: string;
  name: string;
  brandOrRegion: string;          // e.g., "Spain / Mercadona", "Batch Prep"
  defaultState: FoodWeightState;
  requiresStatePrompt: boolean;   // True for quinoa, rice, oats, lentils, pasta
  pairedStateId: string | null;   // Links quinoa_cooked <-> quinoa_dry
  kcalPer100g: number;
  proteinPer100g: number;
  carbsPer100g: number;
  fatPer100g: number;
  sfaPer100g: number;
  pufaPer100g: number;
  mufaPer100g: number;
  fiberTotalPer100g: number;
  fiberSolublePer100g: number;
  epaDhaMgPer100g: number;
  isLiquidSugar: boolean;
  isAlcohol: boolean;
  prepMetadataJson: string | null; // e.g., 2kg baby potato + 2 tbsp EVOO batch formula
}

export interface MealItem {
  id: string;
  mealId: string;
  foodId: string | null;
  label: string;
  grams: number;
  weightState: FoodWeightState;
  stateConfirmedByUser: boolean;
  kcal: number;
  proteinG: number;
  carbsG: number;
  fatG: number;
  sfaG: number;
  fiberTotalG: number;
  fiberSolubleG: number;
  epaDhaMg: number;
  isLiquidSugar: boolean;
  isAlcohol: boolean;
}

export interface MealLog {
  id: string;
  date: string;                   // YYYY-MM-DD
  loggedAtIso: string;            // ISO timestamp with Europe/Madrid offset
  slot: "meal_1" | "meal_2" | "dinner" | "snack" | "prelogged_dinner";
  isPrelogged: boolean;
  visionImagePath: string | null;
  totalKcal: number;
  totalProteinG: number;
  totalCarbsG: number;
  totalFatG: number;
  totalSfaG: number;
  totalFiberG: number;
  totalSolubleFiberG: number;
  eveningFatBolusFlag: boolean;   // True if logged >= 17:00 and totalFatG > 40
  outsideEtreWindowFlag: boolean; // True if < 11:30 or > 19:30
  items: MealItem[];
  updatedAtMs: number;
}

export interface WorkoutSession {
  id: string;
  date: string;
  protocolCode: "RT_A" | "HIIT_8x60" | "RT_B" | "ZONE2_40" | "RT_C_FIN" | "OUTDOOR_Z2" | "RECOVERY" | "CUSTOM";
  durationMin: number;
  metValue: number;
  metMinutes: number;             // durationMin * metValue
  rpe: number | null;             // 1-10
  isHighIntensity: boolean;       // Blocked on Sunday Parasympathetic Recovery
  completed: boolean;
  notes: string | null;
  updatedAtMs: number;
}

export interface TvaSession {
  id: string;
  date: string;
  programWeek: number;
  posture: "supine" | "quadruped" | "upright_standing";
  setsCompleted: number;          // Wk 1-2: 4; Wk 3+: 5
  holdSecondsAvg: number;         // Wk 1-2: 15-20; Wk 3+: 30-45
  performedMorningFasted: boolean;
  updatedAtMs: number;
}

export interface DailySignals {
  date: string;                   // Primary key YYYY-MM-DD
  dayType: DayType;
  targetKcal: number;             // Never < 2110
  targetProteinMinG: number;
  targetProteinMaxG: number;
  targetCarbsMinG: number;
  targetCarbsMaxG: number;
  targetFatG: number;
  waterMl: number;                // Target 3500-4000
  steps: number;                  // Target 10000 (12000 Sat, 8000-10000 Sun)
  epaDhaMg: number;               // Target 2000
  lastCaffeineIso: string | null; // Must be < 14:00
  kitchenClosedAtIso: string | null;
  screensOffAtIso: string | null;
  sleepStartIso: string | null;
  sleepEndIso: string | null;
  sleepDurationHours: number | null;
  sleepQuality: 1 | 2 | 3 | 4 | 5 | null;
  moodScore: 1 | 2 | 3 | 4 | 5 | null; // 1=Depressed, 2=Low, 3=Neutral, 4=Good, 5=Sharp
  stressScore: 1 | 2 | 3 | 4 | 5 | null;
  medManualOverride: boolean;
  updatedAtMs: number;
}

export interface RuleAlert {
  ruleId: string;
  priority: RulePriority;
  severity: RuleSeverity;
  title: string;
  rationale: string;
  actions: string[];
  overrides: {
    lockedKcalMin?: number;
    lockedKcalMax?: number;
    minProteinG?: number;
    hardKitchenClose?: string;
    suppressDeficitCut?: boolean;
    forceDeload?: boolean;
    activateMedMode?: boolean;
    triggerClinicalSafetyBanner?: boolean;
  };
}

export interface SyncMutation {
  mutationId: string;             // UUIDv7 idempotency key
  entityType: "profile" | "anthropometric" | "meal" | "workout" | "tva" | "signals";
  operation: "upsert" | "delete";
  entityId: string;
  payloadJson: string;
  clientUpdatedAtMs: number;
  syncedAtMs: number | null;
}

4.2 SQLite DDL (backend/schema.sql → data/somatic.db)
SQL
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;
PRAGMA synchronous = NORMAL;

CREATE TABLE IF NOT EXISTS user_profile (
  id TEXT PRIMARY KEY CHECK (id = 'primary'),
  age_years INTEGER NOT NULL DEFAULT 27,
  sex TEXT NOT NULL DEFAULT 'male' CHECK (sex = 'male'),
  height_cm REAL NOT NULL DEFAULT 192.0,
  bmr_floor_kcal INTEGER NOT NULL DEFAULT 2110 CHECK (bmr_floor_kcal >= 2110),
  baseline_weight_kg REAL NOT NULL DEFAULT 104.0,
  baseline_waist_cm REAL NOT NULL DEFAULT 101.0,
  baseline_neck_cm REAL NOT NULL DEFAULT 41.0,
  baseline_chest_cm REAL NOT NULL DEFAULT 110.0,
  baseline_hip_cm REAL NOT NULL DEFAULT 106.0,
  target_weight_min_kg REAL NOT NULL DEFAULT 88.0,
  target_weight_max_kg REAL NOT NULL DEFAULT 92.0,
  clinical_waist_max_cm REAL NOT NULL DEFAULT 96.0,
  athletic_waist_goal_cm REAL NOT NULL DEFAULT 88.0,
  program_start_date TEXT NOT NULL,
  last_refeed_start_date TEXT,
  etre_window_start TEXT NOT NULL DEFAULT '11:30',
  etre_window_end TEXT NOT NULL DEFAULT '19:30',
  caffeine_cutoff TEXT NOT NULL DEFAULT '14:00',
  screens_off_time TEXT NOT NULL DEFAULT '21:30',
  sleep_target_start TEXT NOT NULL DEFAULT '23:00',
  sleep_target_end TEXT NOT NULL DEFAULT '07:00',
  updated_at_ms INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS anthropometrics (
  id TEXT PRIMARY KEY,
  date TEXT NOT NULL UNIQUE,
  weight_kg REAL CHECK (weight_kg IS NULL OR (weight_kg >= 50 AND weight_kg <= 200)),
  waist_l4_l5_cm REAL CHECK (waist_l4_l5_cm IS NULL OR (waist_l4_l5_cm >= 60 AND waist_l4_l5_cm <= 160)),
  neck_cm REAL,
  chest_cm REAL,
  hip_cm REAL,
  whtr REAL,
  bmi REAL,
  estimated_vat_index REAL,
  measured_fasted INTEGER NOT NULL DEFAULT 1,
  notes TEXT,
  updated_at_ms INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS food_catalog (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  brand_or_region TEXT NOT NULL DEFAULT 'Spain',
  default_state TEXT NOT NULL CHECK (default_state IN ('cooked', 'dry', 'raw', 'as_packaged')),
  requires_state_prompt INTEGER NOT NULL DEFAULT 0,
  paired_state_id TEXT,
  kcal_per_100g REAL NOT NULL,
  protein_per_100g REAL NOT NULL,
  carbs_per_100g REAL NOT NULL,
  fat_per_100g REAL NOT NULL,
  sfa_per_100g REAL NOT NULL,
  pufa_per_100g REAL NOT NULL DEFAULT 0,
  mufa_per_100g REAL NOT NULL DEFAULT 0,
  fiber_total_per_100g REAL NOT NULL DEFAULT 0,
  fiber_soluble_per_100g REAL NOT NULL DEFAULT 0,
  epa_dha_mg_per_100g REAL NOT NULL DEFAULT 0,
  is_liquid_sugar INTEGER NOT NULL DEFAULT 0,
  is_alcohol INTEGER NOT NULL DEFAULT 0,
  prep_metadata_json TEXT
);

CREATE TABLE IF NOT EXISTS meal_logs (
  id TEXT PRIMARY KEY,
  date TEXT NOT NULL,
  logged_at_iso TEXT NOT NULL,
  slot TEXT NOT NULL CHECK (slot IN ('meal_1', 'meal_2', 'dinner', 'snack', 'prelogged_dinner')),
  is_prelogged INTEGER NOT NULL DEFAULT 0,
  vision_image_path TEXT,
  total_kcal REAL NOT NULL DEFAULT 0,
  total_protein_g REAL NOT NULL DEFAULT 0,
  total_carbs_g REAL NOT NULL DEFAULT 0,
  total_fat_g REAL NOT NULL DEFAULT 0,
  total_sfa_g REAL NOT NULL DEFAULT 0,
  total_fiber_g REAL NOT NULL DEFAULT 0,
  total_soluble_fiber_g REAL NOT NULL DEFAULT 0,
  evening_fat_bolus_flag INTEGER NOT NULL DEFAULT 0,
  outside_etre_window_flag INTEGER NOT NULL DEFAULT 0,
  updated_at_ms INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS meal_items (
  id TEXT PRIMARY KEY,
  meal_id TEXT NOT NULL REFERENCES meal_logs(id) ON DELETE CASCADE,
  food_id TEXT REFERENCES food_catalog(id),
  label TEXT NOT NULL,
  grams REAL NOT NULL CHECK (grams > 0),
  weight_state TEXT NOT NULL CHECK (weight_state IN ('cooked', 'dry', 'raw', 'as_packaged')),
  state_confirmed_by_user INTEGER NOT NULL DEFAULT 0,
  kcal REAL NOT NULL,
  protein_g REAL NOT NULL,
  carbs_g REAL NOT NULL,
  fat_g REAL NOT NULL,
  sfa_g REAL NOT NULL,
  fiber_total_g REAL NOT NULL DEFAULT 0,
  fiber_soluble_g REAL NOT NULL DEFAULT 0,
  epa_dha_mg REAL NOT NULL DEFAULT 0,
  is_liquid_sugar INTEGER NOT NULL DEFAULT 0,
  is_alcohol INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS workout_sessions (
  id TEXT PRIMARY KEY,
  date TEXT NOT NULL,
  protocol_code TEXT NOT NULL CHECK (
    protocol_code IN ('RT_A', 'HIIT_8x60', 'RT_B', 'ZONE2_40', 'RT_C_FIN', 'OUTDOOR_Z2', 'RECOVERY', 'CUSTOM')
  ),
  duration_min REAL NOT NULL CHECK (duration_min >= 0),
  met_value REAL NOT NULL CHECK (met_value >= 1.0),
  met_minutes REAL NOT NULL CHECK (met_minutes >= 0),
  rpe INTEGER CHECK (rpe IS NULL OR (rpe >= 1 AND rpe <= 10)),
  is_high_intensity INTEGER NOT NULL DEFAULT 0,
  completed INTEGER NOT NULL DEFAULT 1,
  notes TEXT,
  updated_at_ms INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS tva_sessions (
  id TEXT PRIMARY KEY,
  date TEXT NOT NULL UNIQUE,
  program_week INTEGER NOT NULL CHECK (program_week >= 1),
  posture TEXT NOT NULL CHECK (posture IN ('supine', 'quadruped', 'upright_standing')),
  sets_completed INTEGER NOT NULL CHECK (sets_completed >= 0),
  hold_seconds_avg REAL NOT NULL CHECK (hold_seconds_avg >= 0),
  performed_morning_fasted INTEGER NOT NULL DEFAULT 1,
  updated_at_ms INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_signals (
  date TEXT PRIMARY KEY,
  day_type TEXT NOT NULL CHECK (day_type IN ('training', 'rest', 'refeed', 'med_survival')),
  target_kcal INTEGER NOT NULL CHECK (target_kcal >= 2110),
  target_protein_min_g INTEGER NOT NULL,
  target_protein_max_g INTEGER NOT NULL,
  target_carbs_min_g INTEGER NOT NULL,
  target_carbs_max_g INTEGER NOT NULL,
  target_fat_g INTEGER NOT NULL,
  water_ml INTEGER NOT NULL DEFAULT 0,
  steps INTEGER NOT NULL DEFAULT 0,
  epa_dha_mg INTEGER NOT NULL DEFAULT 0,
  last_caffeine_iso TEXT,
  kitchen_closed_at_iso TEXT,
  screens_off_at_iso TEXT,
  sleep_start_iso TEXT,
  sleep_end_iso TEXT,
  sleep_duration_hours REAL,
  sleep_quality INTEGER CHECK (sleep_quality IS NULL OR (sleep_quality BETWEEN 1 AND 5)),
  mood_score INTEGER CHECK (mood_score IS NULL OR (mood_score BETWEEN 1 AND 5)),
  stress_score INTEGER CHECK (stress_score IS NULL OR (stress_score BETWEEN 1 AND 5)),
  med_manual_override INTEGER NOT NULL DEFAULT 0,
  updated_at_ms INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS sync_applied_mutations (
  mutation_id TEXT PRIMARY KEY,
  entity_type TEXT NOT NULL,
  entity_id TEXT NOT NULL,
  applied_at_ms INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_anthro_date ON anthropometrics(date DESC);
CREATE INDEX IF NOT EXISTS idx_meals_date ON meal_logs(date DESC);
CREATE INDEX IF NOT EXISTS idx_workouts_date ON workout_sessions(date DESC);
CREATE INDEX IF NOT EXISTS idx_tva_date ON tva_sessions(date DESC);


Seed Data Verification (backend/seed_spain_foods.sql):

quinoa_cooked: 120.0 kcal, 4.4 g P, 21.3 g C, 2.8 g fiber, 0.25 g SFA per 100 g (200 g = 240 kcal, 8.8 g P, 42.6 g C, 5.6 g fiber, 0.5 g SFA), requires_state_prompt = 1, paired_state_id = 'quinoa_dry'.

quinoa_dry: 368.0 kcal, 14.1 g P, 64.2 g C, 7.0 g fiber, 0.70 g SFA per 100 g (200 g = 736 kcal), requires_state_prompt = 1, paired_state_id = 'quinoa_cooked'.

baby_potatoes_batch_spain: Batch metadata {"raw_potato_g": 2000, "evoo_tbsp": 2, "evoo_g": 27, "yield_factor": 0.80, "oven_temp_c": 190, "mode": "Fan", "duration_min": 45, "cut": "halved_cut_side_down"} → yields 1,600 g roasted potatoes at 110.9 kcal, 2.5 g P, 21.3 g C, 1.8 g F (0.25 g SFA, 1.28 g MUFA), 2.8 g total fiber, 0.9 g soluble fiber per 100 g cooked portion.

5. Deterministic Rule Engine Specification

Implemented as a pure, stateless module mirrored in ui/src/engine/ruleEngine.ts (for instant offline UI reactivity) and backend/rule_engine.py (for authoritative persistence and auditability). Both run identical unit-test JSON fixtures.

5.1 Priority Hierarchy & Conflict Resolution

Rules evaluate in ascending priority order (P0 highest → P3 lowest). Lower-priority rules cannot weaken a safety floor or clinical lock set by a higher-priority rule:

P0 (Hard Clinical & Safety Invariants): BMR Floor (2,110 kcal), 3-Day Low-Mood Safety Boundary, Low-Mood MED Survival Mode.

P1 (Acute Metabolic & Endocrine Guards): Short-Sleep Defense (under 6 h), 6-Week Leptin Refeed (42-day cycle), MET-Min Overtraining Cortisol Ceiling (above 1,420).

P2 (Nutritional Pharmacology & Plateau Logic): Glycogen Plateau Filter, LIPOGAIN-2 SFA & Evening Bolus Guard, IRAS Soluble Fiber.

P3 (Circadian & Execution Pacing): Hydration Pacing, eTRE/Caffeine/Screens Gates, MET-Min Under-Threshold Nudge, Sunday High-Intensity Guard.

5.2 Formal Rule Predicates & Outputs
Rule 1 — BMR_SAFETY_FLOOR (P0, Critical Invariant)
Plaintext
PREDICATE:
  proposedTargetKcal < 2110
  OR (dayComplete AND loggedKcal > 0 AND loggedKcal < 2110)

OUTPUT:
  - Clamp targetKcal = Math.max(2110, proposedTargetKcal)
  - overrides.lockedKcalMin = 2110
  - Alert (critical): "BMR Safety Floor Active (2,110 kcal). Recommendations below Mifflin-St Jeor BMR are permanently blocked to preserve lean mass and thyroid/leptin output."
  - Block any auto-deficit adjustment button in UI.

Rule 2 — LOW_MOOD_MED_AND_SAFETY_BOUNDARY (P0, Critical / Warning)
Plaintext
LET:
  consecutiveLowMoodDays = count consecutive trailing days (including today) where moodScore IN (1, 2)
  medActive = (today.moodScore IN (1, 2)) OR today.medManualOverride == true

PREDICATE A (3-Day Clinical Safety Boundary):
  consecutiveLowMoodDays >= 3

OUTPUT A:
  - severity = "critical"
  - overrides.activateMedMode = true
  - overrides.triggerClinicalSafetyBanner = true
  - overrides.suppressDeficitCut = true
  - overrides.lockedKcalMin = 2670  // Pause deficit; hold maintenance-leaning energy
  - UI Action: Render non-dismissible grounded support card ("3 consecutive low-mood days detected. Aggressive body-recomposition targets are paused. Consider reaching out to a trusted person or healthcare professional—Spain 024 / primary care—before resuming deficit tracking.").

PREDICATE B (Acute MED Survival Mode):
  medActive == true AND consecutiveLowMoodDays < 3

OUTPUT B:
  - severity = "warning"
  - overrides.activateMedMode = true
  - overrides.lockedKcalMin = 2400
  - UI Action: Collapse dashboard into 3 Minimum Effective Dose anchors:
      1) Eat >= 2,400 kcal (zero restriction penalty)
      2) 15-min outdoor walk (counts as full daily win)
      3) Screens off 21:30 / bed by 23:00
    Suppress secondary P2/P3 optimization badges (fiber perfection, step streak warnings).

Rule 3 — SHORT_SLEEP_DEFENSE (P1, Warning — Covassin et al. 2022)
Plaintext
PREDICATE:
  today.sleepDurationHours != null AND today.sleepDurationHours < 6.0

OUTPUT:
  - severity = "warning"
  - overrides.lockedKcalMin = (today.dayType == "training" ? 2670 : 2400)
  - overrides.lockedKcalMax = 2670
  - overrides.suppressDeficitCut = true
  - overrides.minProteinG = 190
  - overrides.hardKitchenClose = "19:30"
  - Actions rendered as interactive checklist:
      1) "Calories locked steady at 2,400–2,670 kcal — do NOT cut calories today."
      2) "Pre-log dinner now & enforce hard 19:30 kitchen close." (CTA opens Pre-Log Dinner sheet)
      3) "Anchor protein > 190 g to blunt short-sleep ghrelin surge."

Rule 4 — LEPTIN_REFEED_6WK (P1, Info / Active Protocol)
Plaintext
LET:
  anchorDate = profile.lastRefeedStartDate ?? profile.programStartDate
  daysSinceAnchor = dateDiffDays(today.date, anchorDate)
  inRefeedWindow = (daysSinceAnchor >= 42 AND daysSinceAnchor <= 48) // 5–7 day window

PREDICATE A (Active Refeed):
  inRefeedWindow == true

OUTPUT A:
  - dayType = "refeed"
  - overrides.lockedKcalMin = 2900
  - overrides.lockedKcalMax = 3100
  - overrides.suppressDeficitCut = true
  - Alert (info): "6-Week Leptin Refeed (Day {daysSinceAnchor - 41} of 5–7): Target 2,900–3,100 kcal via complex carbs; keep SFA < 15 g/day."

PREDICATE B (Upcoming 3-Day Notice):
  daysSinceAnchor IN (39, 40, 41)

OUTPUT B:
  - Alert (info): "6-Week Leptin Refeed begins in {42 - daysSinceAnchor} days. Plan complex carb staples."

Rule 5 — MET_MIN_U_CURVE (P1 Ceiling / P3 Floor — Xu et al. 2026)
Plaintext
LET:
  rolling7dMetMin = SUM(workout_sessions.met_minutes for dates in [today - 6d, today])
  isSunday = (dayOfWeek(today.date) == "Sunday")

PREDICATE A (Overtraining Cortisol Ceiling):
  rolling7dMetMin > 1420

OUTPUT A:
  - priority = 1, severity = "critical"
  - overrides.forceDeload = true
  - Alert: "Cortisol Ceiling Breached ({rolling7dMetMin} > 1,420 MET-min/wk). Swap remaining intensity for Zone 1 walking & parasympathetic recovery to prevent visceral cortisol retention."

PREDICATE B (Approaching Ceiling):
  rolling7dMetMin > 1250 AND rolling7dMetMin <= 1420

OUTPUT B:
  - priority = 2, severity = "caution"
  - Alert: "Near Optimal Peak ({rolling7dMetMin} / 1,420 ceiling; peak = 1,100). Cap additional volume."

PREDICATE C (Sunday Recovery Guard):
  isSunday AND plannedOrLoggedHighIntensity == true

OUTPUT C:
  - priority = 1, severity = "warning"
  - Alert: "Sunday Parasympathetic Recovery Lock: Zero high-intensity sessions. Target 8,000–10,000 steps."

PREDICATE D (Below Statistical Threshold — evaluated Thu–Sun):
  dayOfWeek IN ("Thursday", "Friday", "Saturday", "Sunday") AND rolling7dMetMin < 430

OUTPUT D:
  - priority = 3, severity = "caution"
  - Alert: "Below 430 MET-min/wk VAT-reduction threshold ({rolling7dMetMin} logged). Add Zone 2 or RT session."

Rule 6 — GLYCOGEN_PLATEAU_FILTER (P2, Info / Coaching Override)

Prevents panic-cutting calories when scale weight stalls due to intramuscular glycogen, water retention, or post-exercise inflammation while visceral fat is actively shrinking.

Plaintext
LET:
  wAvgCurrent7d = AVG(weightKg in [today - 6d, today])
  wAvgPrev7d    = AVG(weightKg in [today - 13d, today - 7d])
  weightDeltaKg = wAvgCurrent7d - wAvgPrev7d   // Requires >= 3 entries per window
  waistDelta14d = latestWaistCm - waist14dAgoCm
  recentInflammationOrLoad =
    (recentRefeedWithinDays <= 4)
    OR (hiitOrHeavyRtInLast36h == true)
    OR (prevDayCarbsG > targetCarbsMaxG + 40)

PREDICATE A (False Plateau — Recomposition / Water Masking):
  Math.abs(weightDeltaKg) <= 0.25 AND (waistDelta14d <= -0.5 OR recentInflammationOrLoad == true)

OUTPUT A:
  - overrides.suppressDeficitCut = true
  - Alert (info): "Glycogen Plateau Filter Active: Scale is flat ({weightDeltaKg:+.2f} kg), but L4–L5 waist delta ({waistDelta14d:+.1f} cm) or glycogen/training water load explains retention. Hold calories steady."

PREDICATE B (True 14-Day Dual Plateau):
  weightDeltaKg > -0.15 AND waistDelta14d > -0.2 AND NOT recentInflammationOrLoad AND compliance14d >= 0.85

OUTPUT B:
  - Alert (caution): "14-day weight & waist trend both flat with high adherence. Audit food weighing (Cooked vs. Dry) and NEAT steps before considering a <=100 kcal carb trim (never below 2,110 kcal)."

Rule 7 — LIPOGAIN2_SFA_AND_BOLUS (P2, Critical / Caution)
Plaintext
LET:
  dailySfaG = SUM(todayMeals.totalSfaG)
  hasEveningFatBolus = ANY(meal in todayMeals where mealTimeLocal >= "17:00" AND meal.totalFatG > 40.0)

PREDICATE A (SFA Ceiling Breach):
  dailySfaG >= 15.0

OUTPUT A:
  - severity = "critical"
  - Alert: "LIPOGAIN-2 Breach: Saturated fat at {dailySfaG:.1f} g (hard cap < 15 g/day). Switch remaining fats to EVOO/walnuts/fish."

PREDICATE B (SFA Approach):
  dailySfaG >= 12.0 AND dailySfaG < 15.0

OUTPUT B:
  - severity = "caution"
  - Alert: "SFA at {dailySfaG:.1f} / 15.0 g cap ({15.0 - dailySfaG:.1f} g remaining)."

PREDICATE C (Evening Fat Bolus):
  hasEveningFatBolus == true

OUTPUT C:
  - severity = "warning"
  - Alert: "Evening Fat Bolus (> 40 g fat in one post-17:00 meal) degrades nocturnal insulin sensitivity. Split fats earlier in the 11:30–19:30 window."

PREDICATE D (Omega-3 Anchor — after 18:00):
  currentTimeLocal >= "18:00" AND today.epaDhaMg < 2000

OUTPUT D:
  - priority = 3, severity = "info"
  - Alert: "EPA/DHA at {today.epaDhaMg} / 2,000 mg target."

Rule 8 — IRAS_SOLUBLE_FIBER (P2, Caution / Info)
Plaintext
LET:
  totalFiberG   = SUM(todayMeals.totalFiberG)
  solubleFiberG = SUM(todayMeals.totalSolubleFiberG)

PREDICATE (Evaluated after 15:00 or post-dinner pre-log):
  (currentTimeLocal >= "15:00" AND (solubleFiberG < 8.0 OR totalFiberG < 22.0))
  OR (currentTimeLocal >= "18:30" AND (solubleFiberG < 12.0 OR totalFiberG < 35.0))

OUTPUT:
  - severity = (currentTimeLocal >= "18:30" ? "caution" : "info")
  - Alert: "IRAS Fiber Gap: {solubleFiberG:.1f} / 12 g viscous soluble fiber | {totalFiberG:.1f} / 35 g total. Add psyllium husk, ground flax/chia, oats, or legumes before 19:30."

Rule 9 — HYDRATION_AND_CIRCADIAN_PACING (P3, Info / Warning)
Plaintext
PREDICATE A (Hydration Pacing):
  (time >= "11:00" AND waterMl < 1000)
  OR (time >= "15:00" AND waterMl < 2250)
  OR (time >= "19:00" AND waterMl < 3500)

OUTPUT A:
  - Alert (info): "Hydration behind pace ({waterMl / 1000:.2f} L vs 3.5–4.0 L target). Log +500 ml water or green tea."

PREDICATE B (Caffeine Cutoff):
  lastCaffeineLocalTime >= "14:00"

OUTPUT B:
  - severity = "warning"
  - Alert: "Caffeine logged past 14:00 cutoff — adenosine clearance overlaps 23:00 sleep window."

PREDICATE C (eTRE & Liquid Sugar / Alcohol Violations):
  ANY(meal in todayMeals where meal.outsideEtreWindowFlag == true)
  OR ANY(item in todayItems where item.isLiquidSugar == true OR item.isAlcohol == true)

OUTPUT C:
  - severity = "warning"
  - Alert: Flag exact breach (Outside 11:30–19:30 eTRE window / Liquid sugar or alcohol detected — zero-tolerance VAT driver).

6. Phased Delivery Roadmap
Phase 1: Core KiroCrew Web App, SQLite Backend, Parametric SVG & Rule Engine

Goal: Production-usable standalone KiroCrew Gateway app accessible on desktop and mobile browsers (LAN/Tailscale) with full clinical logic, 2D SVG, and Vision meal proxy.

Exact File List:

Plaintext
somatic/
├── app.json
├── assets/
│   └── icon.svg
├── backend/
│   ├── main.py                  # FastAPI routes, lifespan SQLite init, CORS/Gateway wiring
│   ├── proxy_auth.py            # HMAC-SHA256 verification against KIROCREW_PROXY_SECRET
│   ├── db.py                    # SQLite WAL connection pool, migrations, seed loader
│   ├── schema.sql               # Full DDL from Section 4.2
│   ├── seed_spain_foods.sql     # Quinoa cooked/dry, 2kg baby potato batch, Spain staples
│   ├── rule_engine.py           # Mirror of 9 deterministic rules
│   ├── vision_service.py        # Gemini Vision + MLX Vision proxy + ambiguity detector
│   ├── requirements.txt
│   └── tests/
│       ├── test_proxy_auth.py
│       ├── test_rule_engine.py
│       └── test_vision_safeguards.py
└── ui/
    ├── package.json
    ├── tsconfig.json
    ├── tailwind.config.cjs
    ├── build.mjs                # esbuild -> dist/index.mjs with inline CSS
    └── src/
        ├── index.tsx            # Gateway ESM entry export + style injection
        ├── styles/globals.css   # Pearl/Graphite/Sage/Amber/Rust + Dark tokens & fonts
        ├── types/somatic.ts
        ├── api/client.ts        # Typed Gateway API client (/api/apps/somatic/*)
        ├── engine/
        │   ├── ruleEngine.ts
        │   ├── anthropometrics.ts # Parametric SVG equations & 24-week projection math
        │   └── ruleFixtures.json  # Shared TS/Python parity test vectors
        ├── components/
        │   ├── AppShell.tsx       # 4 tabs + centered Camera FAB
        │   ├── SomaticFigureSvg.tsx
        │   ├── Scrubber24Week.tsx
        │   ├── MetUCurveChart.tsx
        │   ├── TvaVacuumTimer.tsx
        │   ├── CircadianDial.tsx
        │   ├── CameraLogSheet.tsx
        │   └── CookedVsDryModal.tsx
        └── screens/
            ├── BodyScreen.tsx
            ├── TrainScreen.tsx
            ├── SignalsScreen.tsx
            └── MindScreen.tsx


Phase 1 Acceptance Gates (Testable):

Gateway Mount & Auth Gate: npm run build in ui/ exits 0 and produces ui/dist/index.mjs without Vite; GET /api/apps/somatic/health returns 200; any unauthenticated request to /api/apps/somatic/bootstrap returns 401, and tampered HMAC returns 403.

Rule Parity Gate: pytest backend/tests/test_rule_engine.py and npx tsx ui/src/engine/ruleEngine.test.ts pass 100% of shared ruleFixtures.json covering all 9 rules (including verifying targetKcal never drops below 2110, 3-day low-mood triggers clinical safety banner, sleep 5.5 h locks 2400–2670 kcal + protein above 190 g + 19:30 close, and 1,425 MET-min triggers cortisol deload).

Spain Food Safeguard Gate: Submitting 200 g quinoa through either manual search or /api/apps/somatic/vision/analyze blocks save until Cooked (240 kcal, 0.5 g SFA) vs. Dry (736 kcal) is explicitly tapped; batch baby potato preset yields exact macro density per logged gram.

SVG Morph Verification Gate: Rendering SomaticFigureSvg at (101 cm, tva=0) produces +6.6 px anterior protrusion past xChestPlane, whereas (88 cm, tva=1) produces -12.6 px recession and aligns precisely with the Goal Ghost contour.

Phase 2: Offline-First IndexedDB Sync & Thin Capacitor iOS/Android Shell

Goal: Seamless zero-latency logging in gyms/supermarkets with flaky connectivity, plus native iOS/Android haptics, circadian notifications, and camera capture over Tailscale.

Exact File List:

Plaintext
somatic/
├── ui/src/
│   ├── sync/
│   │   ├── idb.ts               # IndexedDB somatic_local_v1 stores & outbox queue
│   │   └── syncEngine.ts        # LWW push/pull against POST /api/apps/somatic/sync
│   └── platform/
│       └── nativeBridge.ts      # Capacitor vs Web adapter (Haptics, Notifications, Camera)
├── backend/
│   └── sync_service.py          # Idempotent mutation processor + delta pull endpoint
└── mobile/
    ├── package.json             # @capacitor/core, ios, android, haptics, local-notifications, camera
    ├── capacitor.config.ts      # Points webDir -> ../ui/dist-mobile
    ├── build-mobile-web.mjs     # Wraps ui/dist/index.mjs into mobile shell HTML
    ├── ios/                     # Generated Capacitor Xcode project
    └── android/                 # Generated Capacitor Gradle project


Phase 2 Acceptance Gates (Testable):

Offline Resilience Gate: Enable Airplane Mode in browser/device, log a meal, morning weight, and TVA session → UI updates immediately from IndexedDB; reload app while offline → state persists; restore network → sync_outbox drains to 0 and SQLite reflects all 3 entities with zero duplicates on simulated retry.

Native Notification Schedule Gate: On iOS/Android device, enabling circadian reminders schedules exact local notifications at 11:30, 14:00, 19:00, 19:30, 21:30, and 22:45 without requiring push servers.

Native Haptics & Camera Gate: TVA vacuum timer triggers distinct haptic pulses at 10s/20s/30s/45s marks; FAB opens @capacitor/camera, downscales capture under 400 KB, and populates editable meal items via /api/apps/somatic/vision/analyze.

MLX Local Vision Fallback Gate: Toggling SOMATIC_VISION_PROVIDER=mlx completes meal JSON extraction with zero outbound internet calls.

Phase 3: Longitudinal Calibration, Trajectory Intelligence & Clinical Export

Goal: Close the 12-to-24-week feedback loop with adaptive projection calibration, automated plateau forensics, and portable medical-grade data exports.

Exact File List:

Plaintext
somatic/
├── backend/
│   ├── analytics_service.py     # Bayesian linear/exponential waist & VAT trajectory fitter
│   └── export_service.py        # JSON full backup, CSV telemetry, Printable HTML/PDF clinical report
└── ui/src/
    ├── components/
    │   ├── TrajectoryCalibrationCard.tsx  # Compares actual Weeks 4-6 & 8-12 drops vs clinical bands
    │   └── WeeklyAuditModal.tsx           # Automated Sunday review (MET-min, SFA avg, fiber avg, sleep avg)
    └── screens/
        └── ExportSettingsDrawer.tsx       # Backup/restore SQLite JSON, Tailscale URL config, MLX toggle


Phase 3 Acceptance Gates (Testable):

Projection Calibration Gate: Given 6 weeks of synthetic anthropometric entries, analytics_service.py updates the 24-week scrubber curve within ±0.3 cm RMSE of observed trend and accurately flags whether Weeks 4–6 achieved the 1.5–3.0 cm waist drop band and Weeks 8–12 achieved 15%–25% VAT area reduction.

Weekly Audit Integrity Gate: Sunday review card aggregates exact 7-day rolling MET-min, daily SFA average, viscous soluble fiber average, protein floor compliance, and TVA adherence directly from SQLite with zero discrepancy against raw queries.

Round-Trip Portability Gate: Exporting a full JSON archive via /api/apps/somatic/export/backup and restoring into an empty somatic.db yields byte-equivalent domain state and identical rule engine outputs.


## Implementation maintenance note

Signals provides a HOMA-IR calculator using fasting glucose in mmol/L and insulin in µU/mL, and a heatmap of recorded daily water intake. The UI is checked with strict TypeScript. Python request validation is implemented in the owning backend modules; `backend/validation.py` is absent.

The manifest grants cron permission. The reminder hook evaluates hydration pacing and eating-window notices and returns its results to the caller. Host scheduling and notification delivery are separate integration responsibilities.
