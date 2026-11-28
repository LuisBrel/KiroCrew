# Kirocrew // SOMATIC

A calm, mobile-first KiroCrew Gateway app for visceral adipose tissue eradication, body recomposition, habit tracking, and adaptive psychophysiology.

## Architecture
- **KiroCrew Gateway UI (`ui/`):** React + TypeScript bundled with `esbuild` (`ui/build.mjs` → `ui/dist/index.mjs`), designed for iOS Safari and desktop access through the KiroCrew Gateway.
- **Local Python Backend (`backend/`):** Zero-dependency Python HTTP + SQLite server (`backend/server.py`, `data/somatic.db`) verifying `KIROCREW_PROXY_SECRET` via HMAC-SHA256 (`backend/proxy_auth.py`).
- **Deterministic Rule Engine (`backend/rules.py`):** Evaluates rolling telemetry against clinical guardrails (Mifflin-St Jeor `2,110 kcal` BMR floor, LIPOGAIN-2 `<15 g/day` SFA, IRAS `≥12 g/day` viscous soluble fiber, Xu et al. 2026 `430 / 1,100 / 1,420` MET-min U-curve, Covassin `<6h` Short-Sleep Defense, and Low-Mood MED Survival Mode).

## Planning & Audit Docs
- [PLAN.md](PLAN.md)
- [STATUS.md](STATUS.md)
- [docs/SOMATIC_SPEC_NEON_HIGH.md](docs/SOMATIC_SPEC_NEON_HIGH.md)
- [docs/SOMATIC_SPEC_REDTEAM.md](docs/SOMATIC_SPEC_REDTEAM.md)

## Build & Test
```bash
cd ui && npm install && npm run check
pytest tests/
```

## Signals and reminders

Signals includes fasting glucose (mmol/L) and insulin (µU/mL) inputs for a HOMA-IR calculation, plus a daily hydration heatmap based on recorded water intake. The calculator is informational and does not diagnose a condition.

The manifest grants cron permission. The existing `/reminders/cron` hook evaluates hydration pacing and eating-window reminders and returns the triggered hooks; granting permission does not itself register a schedule or deliver notifications. A host scheduler must invoke the hook.

Python request validation resides in the relevant backend modules; there is no separate `backend/validation.py`. The UI uses strict TypeScript. Run `ruff check backend scripts tests setup` and `mypy backend scripts tests setup` from this directory for Python checks.
