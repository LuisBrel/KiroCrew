// src/App.tsx
import { useCallback, useEffect as useEffect8, useState as useState9 } from "react";
import { useAppApi } from "@kirocrew/app-sdk";

// src/somaticStyles.ts
var SOMATIC_CSS = `
.somatic-root,
.somatic-portal-root {
  background: var(--s-bg);
  color: var(--s-ink);
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  -webkit-font-smoothing: antialiased;
  box-sizing: border-box;
}
.somatic-root {
  min-height: 100dvh;
  overflow-x: clip;
}
.somatic-root *, .somatic-root *::before, .somatic-root *::after,
.somatic-portal-root *, .somatic-portal-root *::before, .somatic-portal-root *::after {
  box-sizing: border-box;
}
.somatic-serif {
  font-family: 'Newsreader', Georgia, serif;
}
.somatic-mono {
  font-family: 'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
  font-variant-numeric: tabular-nums;
}
.somatic-container {
  margin: 0 auto;
  max-width: 440px;
  padding: calc(10px + env(safe-area-inset-top, 0px)) 14px calc(104px + env(safe-area-inset-bottom, 0px));
}
.somatic-header {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 14px;
}
.somatic-header-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  width: 100%;
}
.somatic-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 11px;
  border: 1px solid var(--s-border);
  background: var(--s-surface);
  color: var(--s-ink);
}
.somatic-pill-sage {
  background: rgba(75, 99, 68, 0.14);
  border-color: rgba(75, 99, 68, 0.35);
  color: var(--s-sage);
  font-weight: 600;
}
.somatic-card {
  background: var(--s-surface);
  border: 1px solid var(--s-border);
  border-radius: 18px;
  padding: 14px;
}
.somatic-card-btn {
  display: block;
  width: 100%;
  text-align: left;
  background: var(--s-surface);
  border: 1px solid var(--s-border);
  border-radius: 16px;
  padding: 12px;
  color: var(--s-ink);
  cursor: pointer;
  transition: border-color 0.15s ease, transform 0.1s ease;
  min-height: 78px;
}
.somatic-card-btn:hover {
  border-color: var(--s-sage);
}
.somatic-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 42px;
  padding: 8px 12px;
  border-radius: 13px;
  border: 1px solid var(--s-border);
  background: var(--s-bg);
  color: var(--s-ink);
  font-size: 13px;
  font-weight: 500;
  line-height: 1.2;
  text-align: center;
  cursor: pointer;
  transition: border-color 0.15s ease, background 0.15s ease;
}
.somatic-btn:hover {
  border-color: var(--s-sage);
}
.somatic-btn-compact {
  min-height: 40px;
  padding: 6px 10px;
  font-size: 12px;
  gap: 5px;
  white-space: nowrap;
}
.somatic-btn-primary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 42px;
  padding: 9px 14px;
  border-radius: 13px;
  border: none;
  background: var(--s-sage);
  color: #ffffff;
  font-size: 13px;
  font-weight: 600;
  line-height: 1.2;
  text-align: center;
  cursor: pointer;
}
.somatic-btn-primary:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
.somatic-btn-danger {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 40px;
  padding: 8px 14px;
  border-radius: 999px;
  border: none;
  background: var(--s-rust);
  color: #ffffff;
  font-size: 12px;
  font-weight: 600;
  line-height: 1.2;
  text-align: center;
  cursor: pointer;
}
.somatic-btn-active {
  border-color: var(--s-sage) !important;
  background: rgba(75, 99, 68, 0.14) !important;
  color: var(--s-ink) !important;
  font-weight: 600;
}
.somatic-icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border-radius: 999px;
  border: 1px solid var(--s-border);
  background: var(--s-bg);
  color: var(--s-ink);
  cursor: pointer;
  flex-shrink: 0;
}
.somatic-icon-btn:hover {
  border-color: var(--s-sage);
}
.somatic-icon-btn-danger {
  color: var(--s-rust);
  border-color: rgba(163, 68, 53, 0.45);
}
.somatic-chip {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  min-height: 36px;
  padding: 5px 11px;
  border-radius: 999px;
  border: 1px solid var(--s-border);
  background: var(--s-bg);
  color: var(--s-muted);
  font-size: 11px;
  font-weight: 500;
  line-height: 1.2;
  cursor: pointer;
}
.somatic-chip-active {
  background: var(--s-sage);
  border-color: var(--s-sage);
  color: #ffffff;
}

/* Mobile-safe Segmented Controls */
.somatic-seg-3 {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 6px;
  width: 100%;
}
.somatic-seg-4 {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 5px;
  width: 100%;
}
.somatic-seg-7 {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 4px;
  width: 100%;
}
.somatic-seg-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  min-width: 0;
  min-height: 36px;
  padding: 4px 6px;
  border-radius: 12px;
  border: 1px solid var(--s-border);
  background: var(--s-bg);
  color: var(--s-muted);
  font-size: 11px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  cursor: pointer;
}
.somatic-seg-btn-active {
  background: var(--s-sage);
  border-color: var(--s-sage);
  color: #ffffff;
}

/* Prevent iOS Safari auto-zoom (<16px) on ALL mobile form controls */
.somatic-input, .somatic-textarea, .somatic-select {
  width: 100%;
  min-height: 42px;
  border-radius: 12px;
  border: 1px solid var(--s-border);
  background: var(--s-bg);
  color: var(--s-ink);
  padding: 8px 10px;
  font-size: 16px;
  line-height: 1.3;
  outline: none;
}
.somatic-select {
  appearance: none;
  -webkit-appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14' viewBox='0 0 24 24' fill='none' stroke='%23656b63' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M6 9l6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 9px center;
  padding: 8px 28px 8px 10px;
  cursor: pointer;
}
.somatic-select option {
  background: var(--s-surface);
  color: var(--s-ink);
}
.somatic-input:focus, .somatic-textarea:focus, .somatic-select:focus {
  border-color: var(--s-sage);
}
.somatic-stack-sm {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.somatic-row-between {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.somatic-inline-input-row {
  display: flex;
  align-items: flex-end;
  gap: 8px;
}
.somatic-field-grow {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.somatic-field-label {
  font-size: 11px;
  color: var(--s-muted);
}
.somatic-grid-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}
.somatic-grid-3 {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}
.somatic-grid-responsive-2 {
  display: grid;
  grid-template-columns: 1fr;
  gap: 10px;
}
.somatic-set-row {
  display: grid;
  grid-template-columns: 36px minmax(0, 1fr) auto minmax(0, 1fr) 54px;
  align-items: center;
  gap: 6px;
  font-size: 11px;
}
.somatic-alt-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 7px 9px;
  border-radius: 10px;
  border: 1px solid var(--s-border);
  background: var(--s-bg);
}
.somatic-superset-box {
  padding: 10px 0 0;
  border-top: 1px solid var(--s-border);
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.somatic-body-layout {
  display: grid;
  grid-template-columns: 1fr;
  gap: 14px;
  align-items: start;
}
.somatic-desktop-nav {
  display: none;
}
.somatic-desktop-cta {
  display: none;
}
.somatic-mobile-bar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  z-index: 40;
  background: var(--s-bg);
  border-top: 1px solid var(--s-border);
  padding: 6px 8px calc(6px + env(safe-area-inset-bottom, 0px));
}
.somatic-mobile-bar-inner {
  max-width: 440px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-around;
}
.somatic-nav-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  min-width: 46px;
  min-height: 44px;
  padding: 0 4px;
  border: none;
  background: transparent;
  color: var(--s-muted);
  font-size: 10px;
  font-weight: 500;
  cursor: pointer;
}
.somatic-nav-item-active {
  color: var(--s-sage);
  font-weight: 700;
}
.somatic-fab {
  margin-top: -18px;
  width: 48px;
  height: 48px;
  border-radius: 999px;
  border: 3px solid var(--s-bg);
  background: var(--s-sage);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.22);
  cursor: pointer;
  flex-shrink: 0;
}

/* Modal Portal: True Viewport Centering on iPhone Safari (100dvh) */
.somatic-modal-backdrop {
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100dvh;
  z-index: 2147483000;
  background: rgba(20, 24, 20, 0.64);
  -webkit-backdrop-filter: blur(6px);
  backdrop-filter: blur(6px);
  display: flex;
  align-items: center;
  justify-content: center;
  overscroll-behavior: contain;
  padding:
    calc(12px + env(safe-area-inset-top, 0px))
    calc(12px + env(safe-area-inset-right, 0px))
    calc(12px + env(safe-area-inset-bottom, 0px))
    calc(12px + env(safe-area-inset-left, 0px));
}
.somatic-modal-sheet {
  width: 100%;
  max-width: 440px;
  max-height: calc(100dvh - 24px - env(safe-area-inset-top, 0px) - env(safe-area-inset-bottom, 0px));
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--s-surface);
  color: var(--s-ink);
  border: 1px solid var(--s-border);
  border-radius: 22px;
  box-shadow: 0 24px 48px rgba(0, 0, 0, 0.34);
  margin: auto;
}
.somatic-modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 14px 16px 12px;
  border-bottom: 1px solid var(--s-border);
  flex-shrink: 0;
}
.somatic-modal-body {
  flex: 1 1 auto;
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
  overscroll-behavior: contain;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.somatic-modal-footer {
  padding: 12px 16px calc(12px + env(safe-area-inset-bottom, 0px));
  border-top: 1px solid var(--s-border);
  background: var(--s-surface);
  flex-shrink: 0;
}
.somatic-banner-amber {
  border-radius: 16px;
  border: 1px solid rgba(196, 108, 39, 0.55);
  background: rgba(196, 108, 39, 0.14);
  padding: 12px 14px;
  font-size: 12px;
  line-height: 1.45;
}
.somatic-banner-rust {
  border-radius: 16px;
  border: 1px solid rgba(163, 68, 53, 0.55);
  background: rgba(163, 68, 53, 0.12);
  padding: 12px 14px;
  font-size: 12px;
  line-height: 1.45;
}
.somatic-banner-sage {
  border-radius: 16px;
  border: 1px solid rgba(75, 99, 68, 0.45);
  background: rgba(75, 99, 68, 0.12);
  padding: 12px 14px;
  font-size: 12px;
  line-height: 1.45;
}

@media (min-width: 768px) {
  .somatic-container {
    max-width: 1040px;
    padding: 20px 28px 48px;
  }
  .somatic-header {
    flex-direction: row;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 16px;
  }
  .somatic-header-top {
    width: auto;
  }
  .somatic-card {
    border-radius: 20px;
    padding: 16px;
  }
  .somatic-grid-responsive-2 {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .somatic-superset-box {
    padding: 12px;
    border: 1px solid var(--s-border);
    border-radius: 16px;
    background: var(--s-bg);
  }
  .somatic-body-layout {
    grid-template-columns: 5fr 7fr;
    gap: 20px;
  }
  .somatic-two-col {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
    align-items: start;
  }
  .somatic-desktop-nav {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 4px;
    border-radius: 999px;
    border: 1px solid var(--s-border);
    background: var(--s-surface);
  }
  .somatic-desktop-cta {
    display: inline-flex;
  }
  .somatic-mobile-bar {
    display: none;
  }
  .somatic-input, .somatic-textarea, .somatic-select {
    font-size: 13px;
    min-height: 36px;
  }
}

/* Anatomical SVG physiological animations (GPU-composited + reduced-motion safe) */
.somatic-svg {
  display: block;
  width: 100%;
  height: auto;
  user-select: none;
}
.somatic-muscle {
  cursor: pointer;
  transition: fill-opacity 180ms ease, stroke-opacity 180ms ease;
}
.somatic-muscle:focus-visible {
  outline: none;
  stroke: #4ade80;
  stroke-width: 1.8;
}
.somatic-muscle--worked {
  animation: somatic-muscle-glow 3.4s ease-in-out infinite;
}
.somatic-muscle--unworked {
  animation: somatic-gap-dash 2.2s linear infinite;
}
.somatic-brain-glow {
  transform-box: fill-box;
  transform-origin: center;
  animation: somatic-brain-pulse 1.9s ease-in-out infinite;
}
.somatic-brain-nodes {
  animation: somatic-synapse-flash 1.4s ease-in-out infinite;
}
.somatic-wave-track {
  animation: somatic-wave-drift 4.2s linear infinite;
}
.somatic-wave-critical {
  animation: somatic-wave-drift 2.6s linear infinite,
    somatic-dehydration-shimmer 1.8s ease-in-out infinite;
}
.somatic-sedentary-pulse {
  animation: somatic-sedentary-fade 2.8s ease-in-out infinite;
}
.somatic-stage-fade {
  animation: somatic-stage-fadein 180ms ease-out;
}
.somatic-breathe {
  transform-box: view-box;
  transform-origin: 180px 155px;
  animation: somatic-breathe-cycle 4.6s ease-in-out infinite;
}
.somatic-stiffness-pulse {
  animation: somatic-stiffness-glow 2.2s ease-in-out infinite;
}
.somatic-voice-rec-card {
  border-radius: 14px;
  border: 1px solid rgba(163, 68, 53, 0.45);
  background: rgba(163, 68, 53, 0.07);
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.somatic-rec-dot {
  width: 10px;
  height: 10px;
  border-radius: 999px;
  background: var(--s-rust);
  flex-shrink: 0;
  animation: somatic-rec-pulse 1.1s ease-in-out infinite;
}
.somatic-wave-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 3px;
  height: 44px;
  padding: 2px 0;
}
.somatic-wave-bar {
  flex: 1;
  min-height: 5px;
  border-radius: 99px;
  background: var(--s-rust);
  transition: height 65ms ease-out, opacity 120ms ease-out;
}
.somatic-stretch-panel {
  border-radius: 14px;
  border: 1px solid var(--s-border);
  background-repeat: no-repeat;
  overflow: hidden;
  position: relative;
}
@keyframes somatic-rec-pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.42; transform: scale(0.84); }
}
@keyframes somatic-stage-fadein {
  from { opacity: 0.78; }
  to { opacity: 1; }
}
@keyframes somatic-breathe-cycle {
  0%, 100% { transform: scaleY(1); }
  50% { transform: scaleY(1.012); }
}
@keyframes somatic-stiffness-glow {
  0%, 100% { opacity: 0.48; }
  50% { opacity: 0.94; }
}
@keyframes somatic-muscle-glow {
  0%, 100% { fill-opacity: 0.78; }
  50% { fill-opacity: 0.96; }
}
@keyframes somatic-gap-dash {
  from { stroke-dashoffset: 0; }
  to { stroke-dashoffset: -14; }
}
@keyframes somatic-brain-pulse {
  0%, 100% { opacity: 0.55; transform: scale(0.95); }
  50% { opacity: 0.95; transform: scale(1.07); }
}
@keyframes somatic-synapse-flash {
  0%, 100% { opacity: 0.45; }
  50% { opacity: 1; }
}
@keyframes somatic-wave-drift {
  0% { transform: translateX(0px); }
  100% { transform: translateX(-80px); }
}
@keyframes somatic-dehydration-shimmer {
  0%, 100% { opacity: 0.62; }
  50% { opacity: 0.95; }
}
@keyframes somatic-sedentary-fade {
  0%, 100% { opacity: 0.28; }
  50% { opacity: 0.72; }
}
@media (prefers-reduced-motion: reduce) {
  .somatic-muscle--worked,
  .somatic-muscle--unworked,
  .somatic-brain-glow,
  .somatic-brain-nodes,
  .somatic-wave-track,
  .somatic-wave-critical,
  .somatic-sedentary-pulse,
  .somatic-stage-fade,
  .somatic-breathe,
  .somatic-stiffness-pulse,
  .somatic-rec-dot {
    animation: none;
  }
}
`;

// src/somaticTheme.tsx
import { createContext, useContext } from "react";
function getSomaticThemeVars(dark) {
  return dark ? {
    colorScheme: "dark",
    "--s-bg": "#191d19",
    "--s-surface": "#222822",
    "--s-border": "#313830",
    "--s-ink": "#f4f4e9",
    "--s-muted": "#9aa196",
    "--s-sage": "#5c7853",
    "--s-amber": "#c46c27",
    "--s-rust": "#b85040"
  } : {
    colorScheme: "light",
    "--s-bg": "#f7f6f2",
    "--s-surface": "#efeee8",
    "--s-border": "#dedcd3",
    "--s-ink": "#222622",
    "--s-muted": "#656b63",
    "--s-sage": "#4b6344",
    "--s-amber": "#c46c27",
    "--s-rust": "#a34435"
  };
}
var SomaticThemeContext = createContext(false);
var useSomaticDark = () => useContext(SomaticThemeContext);

// src/components/SomaticFigureSvg.tsx
import { useRef, useState } from "react";

// src/components/somatic/SomaticBodyMap.tsx
import { useId, useMemo } from "react";

// src/components/somatic/somaticTypes.ts
var TURNTABLE_ANGLES = [0, 45, 90, 135, 180, 225, 270, 315];
var ANGLE_TO_POSE = {
  0: { pose: "anterior", mirrored: false },
  45: { pose: "oblique_anterior", mirrored: false },
  90: { pose: "lateral", mirrored: false },
  135: { pose: "oblique_posterior", mirrored: false },
  180: { pose: "posterior", mirrored: false },
  225: { pose: "oblique_posterior", mirrored: true },
  270: { pose: "lateral", mirrored: true },
  315: { pose: "oblique_anterior", mirrored: true }
};
var ANGLE_LABELS = {
  0: "0\xB0 Front",
  45: "45\xB0 Front-Right \xBE",
  90: "90\xB0 Right Profile",
  135: "135\xB0 Back-Right \xBE",
  180: "180\xB0 Back",
  225: "225\xB0 Back-Left \xBE",
  270: "270\xB0 Left Profile",
  315: "315\xB0 Front-Left \xBE"
};
var ALL_MUSCLE_ZONES = [
  "chest",
  "front_delts",
  "side_delts",
  "rear_delts",
  "biceps",
  "triceps",
  "forearms",
  "abs_rectus",
  "obliques",
  "tva_core",
  "quads",
  "tibialis",
  "traps",
  "lats",
  "rhomboids",
  "lower_back",
  "glutes",
  "hamstrings",
  "calves"
];
var GOAL_ANTHROPOMETRICS = {
  weightKg: 88,
  waistCm: 88,
  chestCm: 110,
  hipCm: 98
};
var MUSCLE_LABELS = {
  chest: "Pectorals (Chest)",
  front_delts: "Anterior Deltoids",
  side_delts: "Lateral Deltoids",
  rear_delts: "Posterior Deltoids",
  biceps: "Biceps Brachii",
  triceps: "Triceps Brachii",
  forearms: "Forearms & Grip",
  abs_rectus: "Rectus Abdominis",
  obliques: "External Obliques",
  tva_core: "Transverse Abdominis (TVA)",
  quads: "Quadriceps",
  tibialis: "Tibialis Anterior",
  traps: "Trapezius",
  lats: "Latissimus Dorsi",
  rhomboids: "Rhomboids & Mid-Back",
  lower_back: "Erector Spinae",
  glutes: "Gluteus Maximus & Medius",
  hamstrings: "Hamstrings",
  calves: "Gastrocnemius & Soleus"
};

// src/components/somatic/somaticMorph.ts
var CX = 180;
var X_PLUMB = 175;
function clamp(value, min, max) {
  if (!Number.isFinite(value)) return min;
  return Math.max(min, Math.min(max, value));
}
function r(n) {
  return Number(n.toFixed(1)).toString();
}
function computeMorphMetrics(a) {
  const halfChestPx = clamp(46 + (a.chestCm - 96) * 0.5, 44, 64);
  const halfWaistPx = clamp(34 + (a.waistCm - 80) * 0.85, 32, 66);
  const halfHipPx = clamp(42 + (a.hipCm - 92) * 0.55, 40, 64);
  const xChestPlane = X_PLUMB + clamp(31 + (a.chestCm - 96) * 0.45, 28, 48);
  const rawAbdomen = xChestPlane + (a.waistCm - 93) * 1.45;
  const xAbdomenApex = clamp(rawAbdomen, xChestPlane - 14, xChestPlane + 34);
  const xGluteApex = clamp(134 - (a.hipCm - 96) * 0.35, 118, 140);
  return {
    halfChestPx,
    halfWaistPx,
    halfHipPx,
    xChestPlane,
    xAbdomenApex,
    xGluteApex,
    visceralDeltaPx: Number((xAbdomenApex - xChestPlane).toFixed(1))
  };
}
function buildFullBodySilhouette(pose, m) {
  if (pose === "anterior" || pose === "posterior") {
    const lCh = r(CX - m.halfChestPx);
    const rCh = r(CX + m.halfChestPx);
    const lWa = r(CX - m.halfWaistPx + 3);
    const rWa = r(CX + m.halfWaistPx - 3);
    const lHi = r(CX - m.halfHipPx);
    const rHi = r(CX + m.halfHipPx);
    return [
      // Vertex & cranium -> jaw -> neck -> traps -> left deltoid
      "M 180 20",
      "C 164 20 156 32 157 46 C 157 58 161 68 167 74 C 168 82 165 92 154 98",
      "C 140 104 124 108 115 118 C 107 128 106 144 106 158",
      // Left bicep / forearm / sculpted hand with thumb + smooth tapered fingers
      "C 102 172 99 186 99 200 C 93 218 89 235 86 250",
      "C 81 259 77 270 78 281 C 79 287 82 288 85 282 C 86 291 90 294 93 288 C 96 292 100 286 101 275",
      "C 103 268 105 262 106 257 C 107 254 106 251 104 248",
      // Left inner forearm/bicep up to axilla
      "C 109 232 114 214 118 196 C 122 180 125 162 128 148",
      // Left ribcage -> parametric flank -> hip -> outer quad -> knee -> calf -> ankle malleolus -> sculpted foot
      `C ${lCh} 162 ${lWa} 182 ${lWa} 200`,
      `C ${lWa} 218 ${lHi} 234 ${lHi} 252`,
      "C 129 284 132 324 140 364 C 142 374 141 384 139 394",
      "C 135 414 137 440 146 472 C 147 480 142 487 136 493",
      "C 133 497 137 503 151 503 C 162 503 167 498 166 490",
      "C 164 482 162 475 164 468 C 170 438 173 408 169 376",
      "C 175 338 178 296 180 264",
      // Mirror Right Side cleanly
      "C 182 296 185 338 191 376",
      "C 187 408 190 438 196 468 C 198 475 196 482 194 490",
      "C 193 498 198 503 209 503 C 223 503 227 497 224 493",
      "C 218 487 213 480 214 472 C 223 440 225 414 221 394",
      "C 219 384 218 374 220 364 C 228 324 231 284 230 252",
      `C ${rHi} 234 ${rWa} 218 ${rWa} 200`,
      `C ${rWa} 182 ${rCh} 162 232 148`,
      "C 235 162 238 180 242 196 C 246 214 251 232 256 248",
      "C 254 251 253 254 254 257 C 255 262 257 268 259 275",
      "C 260 286 264 292 267 288 C 270 294 274 291 275 282 C 278 288 281 287 282 281",
      "C 283 270 279 259 274 250 C 271 235 267 218 261 200",
      "C 261 186 258 172 254 158 C 254 144 253 128 245 118",
      "C 236 108 220 104 206 98 C 195 92 192 82 193 74",
      "C 199 68 203 58 203 46 C 204 32 196 20 180 20 Z"
    ].join(" ");
  }
  if (pose === "oblique_anterior") {
    const xFrontChest = r(175 + m.halfChestPx * 0.72);
    const xFrontAb = r(175 + (m.xAbdomenApex - 175) * 0.85 + 6);
    const xBackWaist = r(175 - m.halfWaistPx * 0.78);
    const xBackHip = r(175 - m.halfHipPx * 0.75);
    return [
      "M 178 20",
      "C 194 20 202 30 203 42 L 206 52 L 202 56 L 203 63 L 199 73",
      "C 195 82 197 94 208 102 C 218 110 223 122 222 136",
      // Right chest -> oblique abdominal/visceral curve -> hip -> front leg
      `C ${xFrontChest} 152 ${xFrontAb} 178 ${xFrontAb} 198`,
      `C ${xFrontAb} 218 ${r(Number(xFrontAb) - 8)} 238 205 262`,
      "C 210 296 208 336 200 374 C 196 406 196 440 198 474",
      "L 216 493 C 221 498 218 502 206 502 L 184 500 L 180 480",
      "C 182 442 184 406 180 372 C 184 334 184 298 182 268",
      // Inner rear leg down & up outer rear leg
      "C 172 302 168 338 164 374 C 166 408 166 442 160 476",
      "L 168 494 C 170 500 165 502 152 502 C 142 502 140 498 144 492",
      `L 146 472 C 138 438 138 406 144 374 C 138 334 134 292 ${xBackHip} 252`,
      `C ${xBackHip} 234 ${xBackWaist} 218 ${xBackWaist} 198`,
      `C ${xBackWaist} 178 132 158 134 140`,
      // Left abducted arm in ¾ profile
      "C 130 166 124 200 116 238 C 113 252 110 272 114 288",
      "C 117 294 122 292 124 282 L 128 260 C 132 230 138 198 144 168",
      "C 136 148 132 126 140 112 C 150 100 160 92 162 76",
      "C 155 68 153 54 155 40 C 157 26 165 20 178 20 Z"
    ].join(" ");
  }
  if (pose === "oblique_posterior") {
    const xFrontAb = r(175 + (m.xAbdomenApex - 175) * 0.72 + 4);
    const xBackHip = r(m.xGluteApex + 4);
    return [
      "M 176 20",
      "C 192 20 200 30 201 44 C 201 58 197 68 191 74",
      "C 191 88 198 98 210 108 C 222 116 226 130 222 148",
      // Right rear arm hanging along anterior edge
      "C 228 176 232 210 232 246 C 234 264 232 284 226 292",
      "C 222 295 218 290 218 280 L 216 254 C 214 228 210 198 206 172",
      `C ${xFrontAb} 192 ${xFrontAb} 214 198 242`,
      "C 202 276 200 322 194 366 C 192 400 192 438 194 474",
      "L 206 492 C 209 498 204 502 190 502 L 178 498 L 178 472",
      "C 182 436 182 400 178 366 C 178 328 176 290 172 262",
      "C 164 294 160 332 160 368 C 162 404 162 440 156 476",
      "L 164 494 C 166 500 158 502 146 502 C 138 502 138 496 142 488",
      "L 144 472 C 136 436 136 402 142 368 C 134 328 132 288 136 252",
      `C ${xBackHip} 234 ${xBackHip} 216 144 196`,
      "C 138 172 134 146 138 122 C 144 108 156 98 160 76",
      "C 154 66 153 52 155 40 C 157 26 164 20 176 20 Z"
    ].join(" ");
  }
  const xCh = r(m.xChestPlane);
  const xAb = r(m.xAbdomenApex);
  const xGl = r(m.xGluteApex);
  const xPubis = r(Math.min(m.xChestPlane - 8, m.xAbdomenApex - 6));
  return [
    "M 176 20",
    "C 190 20 198 28 199 40 L 204 51 L 199 54 L 201 60 L 198 64 L 200 72",
    "C 197 78 190 80 184 80 L 182 98 C 194 106 208 118 " + xCh + " 138",
    `C ${r(m.xChestPlane + 1)} 154 ${r(m.xChestPlane - 3)} 164 ${r((m.xChestPlane + m.xAbdomenApex) * 0.5)} 174`,
    `C ${r(m.xAbdomenApex + 2)} 188 ${xAb} 204 ${r(m.xAbdomenApex - 2)} 220`,
    `C ${r(m.xAbdomenApex - 6)} 236 ${xPubis} 248 192 262`,
    "C 198 298 196 340 188 376 C 184 406 184 440 184 474",
    "L 208 492 C 214 496 212 502 200 502 L 180 500 Q 172 496 164 502 L 152 502",
    "C 148 500 150 490 156 478 C 156 456 148 434 148 412",
    "C 148 394 158 380 160 368 C 146 336 140 296 142 260",
    `C ${xGl} 252 ${xGl} 238 ${r(m.xGluteApex + 6)} 224`,
    "C 150 212 154 202 150 186 C 144 166 140 144 146 122",
    "C 150 110 156 102 162 96 L 162 76 C 154 68 152 54 154 40 C 156 26 164 20 176 20 Z"
  ].join(" ");
}
function buildTorsoSilhouette(pose, m) {
  if (pose === "lateral") {
    const xCh = r(m.xChestPlane);
    const xAb = r(m.xAbdomenApex);
    const xGl = r(m.xGluteApex);
    const xPubis = r(Math.min(m.xChestPlane - 8, m.xAbdomenApex - 6));
    return [
      "M 164 104",
      `C 182 108 204 118 ${xCh} 138`,
      `C ${r(m.xChestPlane + 1)} 154 ${r(m.xChestPlane - 4)} 164 ${r((m.xChestPlane + m.xAbdomenApex) * 0.5)} 174`,
      `C ${r(m.xAbdomenApex + 2)} 188 ${xAb} 204 ${r(m.xAbdomenApex - 2)} 220`,
      `C ${r(m.xAbdomenApex - 6)} 236 ${xPubis} 248 ${r(Number(xPubis) - 4)} 262`,
      "L 142 262",
      `C ${xGl} 252 ${xGl} 238 ${r(m.xGluteApex + 6)} 224`,
      "C 150 212 154 202 150 186 C 144 166 140 144 146 122 Z"
    ].join(" ");
  }
  if (pose === "oblique_anterior") {
    const xFrontChest = r(175 + m.halfChestPx * 0.72);
    const xFrontAb = r(175 + (m.xAbdomenApex - 175) * 0.85 + 6);
    const xBackWaist = r(175 - m.halfWaistPx * 0.78);
    const xBackHip = r(175 - m.halfHipPx * 0.75);
    return [
      "M 142 114",
      "Q 180 105 214 114",
      `C ${xFrontChest} 134 ${xFrontChest} 152 ${xFrontAb} 178`,
      `C ${xFrontAb} 198 ${xFrontAb} 218 ${r(Number(xFrontAb) - 8)} 238`,
      `C ${r(Number(xFrontAb) - 10)} 248 208 256 204 260`,
      `Q 176 266 ${xBackHip} 252`,
      `C ${xBackHip} 234 ${xBackWaist} 218 ${xBackWaist} 198`,
      `C ${xBackWaist} 178 134 158 136 140`,
      "C 138 128 139 118 142 114 Z"
    ].join(" ");
  }
  if (pose === "oblique_posterior") {
    const xFrontAb = r(175 + (m.xAbdomenApex - 175) * 0.72 + 4);
    const xBackHip = r(m.xGluteApex + 4);
    return [
      "M 140 114",
      "Q 178 105 216 114",
      `C 218 138 ${xFrontAb} 174 ${xFrontAb} 204`,
      `C ${xFrontAb} 224 202 242 198 256`,
      "Q 168 264 138 252",
      `C ${xBackHip} 232 ${xBackHip} 210 144 192`,
      "C 138 168 136 140 140 114 Z"
    ].join(" ");
  }
  const lCh = r(CX - m.halfChestPx);
  const rCh = r(CX + m.halfChestPx);
  const lWa = r(CX - m.halfWaistPx + 3);
  const rWa = r(CX + m.halfWaistPx - 3);
  const lHi = r(CX - m.halfHipPx);
  const rHi = r(CX + m.halfHipPx);
  return [
    "M 136 112",
    `C 130 120 128 134 ${lCh} 148`,
    `C ${lCh} 166 ${lWa} 182 ${lWa} 200`,
    `C ${lWa} 218 ${lHi} 234 ${lHi} 252`,
    `Q 180 266 ${rHi} 252`,
    `C ${rHi} 234 ${rWa} 218 ${rWa} 200`,
    `C ${rWa} 182 ${rCh} 166 ${rCh} 148`,
    "C 232 134 230 120 224 112 Q 180 104 136 112 Z"
  ].join(" ");
}
function buildLateralChestPlaneLine(m) {
  const x = r(m.xChestPlane);
  return `M ${x} 112 L ${x} 266`;
}
function buildAnteriorObliquesPath(m) {
  const lCh = r(CX - m.halfChestPx + 4);
  const rCh = r(CX + m.halfChestPx - 4);
  const lWa = r(CX - m.halfWaistPx + 5);
  const rWa = r(CX + m.halfWaistPx - 5);
  const lHi = r(CX - m.halfHipPx + 7);
  const rHi = r(CX + m.halfHipPx - 7);
  return [
    `M ${lCh} 164 C ${lWa} 182 ${lWa} 204 ${lHi} 230 L 158 228 C 160 204 159 182 156 164 Z`,
    `M ${rCh} 164 C ${rWa} 182 ${rWa} 204 ${rHi} 230 L 202 228 C 200 204 201 182 204 164 Z`
  ].join(" ");
}
function buildAnteriorTvaPath(m) {
  const lInner = r(CX - m.halfWaistPx + 11);
  const rInner = r(CX + m.halfWaistPx - 11);
  return [
    `M ${lInner} 214`,
    `Q 180 224 ${rInner} 214`,
    `L ${r(CX + m.halfHipPx - 13)} 238`,
    `Q 180 250 ${r(CX - m.halfHipPx + 13)} 238 Z`
  ].join(" ");
}
function buildLateralAbsPath(m) {
  const xTop = r(m.xChestPlane - 4);
  const xApex = r(m.xAbdomenApex - 1);
  const xBot = r(Math.min(m.xChestPlane - 10, m.xAbdomenApex - 8));
  return [
    `M ${xTop} 166`,
    `C ${r(m.xAbdomenApex)} 184 ${xApex} 206 ${xBot} 244`,
    `L ${r(Number(xBot) - 10)} 242`,
    `C ${r(m.xAbdomenApex - 12)} 206 ${r(m.xAbdomenApex - 12)} 184 ${r(m.xChestPlane - 15)} 166 Z`
  ].join(" ");
}
function buildLateralObliquesPath(m) {
  const xFront = r(m.xAbdomenApex - 13);
  return [
    `M ${r(m.xChestPlane - 16)} 166`,
    `C ${xFront} 188 ${xFront} 210 ${r(m.xAbdomenApex - 18)} 236`,
    "L 162 232 C 162 208 160 186 164 168 Z"
  ].join(" ");
}
function buildLateralTvaPath(m) {
  const xFront = r(m.xAbdomenApex - 5);
  return [
    "M 158 214",
    `Q 182 222 ${xFront} 216`,
    `L ${r(m.xAbdomenApex - 9)} 240`,
    "Q 180 246 156 238 Z"
  ].join(" ");
}
function buildLateralGlutesPath(m) {
  const xGl = r(m.xGluteApex);
  return [
    "M 156 218",
    `C ${r(m.xGluteApex + 6)} 222 ${xGl} 238 ${xGl} 252`,
    `C ${r(m.xGluteApex + 4)} 268 144 276 164 274`,
    "C 172 256 172 234 168 218 Z"
  ].join(" ");
}

// src/components/somatic/somaticPaths.ts
var ANATOMY_DETAILS = {
  anterior: [
    // Cranial hairline, brow ridge, nasal bridge, cheekbone, chin & ear helices
    "M 164 31 Q 180 26 196 31",
    "M 167 42 Q 174 39 179 42 M 181 42 Q 186 39 193 42 M 180 42 L 180 51 Q 177 54 180 55",
    "M 165 55 Q 180 63 195 55 M 176 66 Q 180 68 184 66",
    "M 157 44 C 154 46 154 57 158 59 M 203 44 C 206 46 206 57 202 59",
    // Wrist creases & finger articulation hints
    "M 86 250 Q 95 253 103 250 M 257 250 Q 265 253 274 250",
    "M 88 265 L 88 282 M 92 266 L 92 286 M 97 265 L 97 281",
    "M 263 265 L 263 281 M 268 266 L 268 286 M 272 265 L 272 282",
    // Neck SCM V-tendons & suprasternal notch
    "M 166 74 L 178 107 M 194 74 L 182 107 M 176 107 Q 180 110 184 107",
    // S-curve clavicles & deltopectoral grooves
    "M 176 106 C 160 103 144 109 126 112 M 184 106 C 200 103 216 109 234 112",
    "M 134 115 C 128 128 124 140 126 150 M 226 115 C 232 128 236 140 234 150",
    // Pectoral inferior shelf & subtle myofibril fan lines
    "M 179 122 L 179 152 C 162 157 142 155 131 144 M 181 122 L 181 152 C 198 157 218 155 229 144",
    "M 176 134 L 148 140 M 184 134 L 212 140",
    // Costal arch & serratus anterior digitations
    "M 154 166 Q 180 152 206 166",
    "M 134 156 L 146 160 M 136 164 L 148 168 M 139 172 L 150 175",
    "M 226 156 L 214 160 M 224 164 L 212 168 M 221 172 L 210 175",
    // Linea alba, linea semilunaris, 6-pack intersections & umbilicus
    "M 180 156 L 180 232 M 162 162 C 160 188 162 210 166 230 M 198 162 C 200 188 198 210 194 230",
    "M 163 174 L 197 174 M 163 191 L 197 191 M 166 208 L 194 208",
    "M 178 201 A 2 2 0 1 0 182 201 A 2 2 0 1 0 178 201",
    // Inguinal V-line & hip iliac ridges
    "M 138 224 L 174 256 M 222 224 L 186 256",
    // Bicep/brachioradialis crease & inner arm line
    "M 105 190 Q 112 194 118 190 M 255 190 Q 248 194 242 190",
    "M 103 196 L 94 244 M 257 196 L 266 244",
    // Quadriceps anatomical heads (lateralis / rectus femoris / VMO teardrop)
    "M 145 274 C 142 308 146 338 151 364 M 161 280 C 164 316 160 344 155 364 M 167 332 C 169 348 164 360 157 364",
    "M 215 274 C 218 308 214 338 209 364 M 199 280 C 196 316 200 344 205 364 M 193 332 C 191 348 196 360 203 364",
    // Patellae & tibial crests
    "M 150 374 C 150 368 160 368 160 374 C 160 382 150 382 150 374 Z",
    "M 200 374 C 200 368 210 368 210 374 C 210 382 200 382 200 374 Z",
    "M 154 386 L 154 474 M 206 386 L 206 474",
    "M 145 480 L 149 482 M 162 478 L 158 480 M 215 480 L 211 482 M 198 478 L 202 480"
  ],
  oblique_anterior: [
    // ¾ Cranial brow, nose bridge, jaw, ear
    "M 176 42 Q 188 40 198 43 M 176 58 Q 188 64 196 66",
    "M 168 46 C 164 46 164 57 168 58",
    // SCM tendon + clavicle + pec sweep
    "M 172 78 L 194 108 M 194 108 C 176 105 156 109 140 116",
    "M 196 124 L 196 154 C 178 158 156 154 148 144",
    // Serratus & obliques + linea alba rotated right
    "M 148 156 L 160 162 M 148 165 L 160 170 M 150 174 L 160 178",
    "M 196 158 C 198 184 196 210 192 232 M 182 176 L 204 176 M 182 194 L 204 194",
    // Arm & leg contours in ¾ depth
    "M 138 118 C 132 146 126 178 122 204",
    "M 188 274 C 186 312 186 346 186 372 M 158 276 C 156 312 158 344 162 370",
    "M 190 374 C 194 378 192 384 186 384",
    "M 188 394 L 188 474 M 158 392 L 158 472"
  ],
  lateral: [
    // Profile brow, cheekbone, jaw, ear
    "M 190 42 L 198 43 M 180 64 Q 188 70 196 69",
    "M 174 46 C 170 46 170 58 174 59",
    // SCM + Cervical-thoracic-lumbar S-curve spine
    "M 172 78 L 186 108",
    "M 166 82 C 168 96 162 110 154 126 C 146 144 146 162 152 180 C 158 198 160 212 152 226 C 146 238 146 248 150 256",
    // Side arm separation + deltoid cap
    "M 174 114 C 164 116 160 128 162 148 L 164 196 L 170 248 L 176 286 L 186 296 L 190 282 L 184 248 L 184 196 L 188 152 C 190 128 184 114 174 114 Z",
    // IT-band, patella profile, Achilles tendon
    "M 174 268 C 172 304 174 340 176 372",
    "M 189 370 C 193 374 192 380 187 382",
    "M 162 442 C 162 460 160 474 156 486"
  ],
  oblique_posterior: [
    // Occiput & nuchal ridge + ear
    "M 162 62 Q 176 68 188 64 M 192 46 C 196 46 196 57 192 58",
    // Rotated spine & scapular spine
    "M 170 96 C 166 138 166 184 170 232",
    "M 142 128 L 168 136 M 188 132 L 210 126",
    // Gluteal contour & hamstring split
    "M 144 262 Q 162 270 174 260",
    "M 156 280 L 158 360 M 184 282 L 184 362",
    "M 154 396 L 154 476 M 184 396 L 184 474"
  ],
  posterior: [
    // Occipital nuchal line, ears & vertebral median furrow
    "M 164 62 Q 180 68 196 62 M 180 94 L 180 236",
    "M 157 44 C 154 46 154 57 158 59 M 203 44 C 206 46 206 57 202 59",
    // Scapular spines & infraspinatus arcs
    "M 134 126 L 166 136 M 226 126 L 194 136",
    "M 144 138 Q 154 154 166 158 M 216 138 Q 206 154 194 158",
    // Triceps horseshoe seam
    "M 114 148 L 106 186 M 246 148 L 254 186",
    // Thoracolumbar fascia diamond & gluteal folds
    "M 180 184 L 166 216 L 180 238 L 194 216 Z",
    "M 180 238 L 180 264 M 136 264 Q 156 271 176 264 M 224 264 Q 204 271 184 264",
    // Hamstring split
    "M 152 278 L 154 360 M 208 278 L 206 360",
    // Gastrocnemius medial/lateral heads & Achilles tendons
    "M 154 394 L 154 434 M 151 436 L 152 486 M 157 436 L 156 486",
    "M 206 394 L 206 434 M 203 436 L 204 486 M 209 436 L 208 486",
    "M 146 490 Q 154 494 162 490 M 198 490 Q 206 494 214 490"
  ]
};
function getMusclePathsForPose(pose, m) {
  if (pose === "anterior") {
    return {
      traps: "M 165 92 C 154 100 142 106 132 112 L 158 110 L 167 100 Z M 195 92 C 206 100 218 106 228 112 L 202 110 L 193 100 Z",
      front_delts: "M 134 114 C 122 118 118 130 120 144 C 128 142 134 134 138 122 Z M 226 114 C 238 118 242 130 240 144 C 232 142 226 134 222 122 Z",
      side_delts: "M 122 116 C 112 122 108 134 110 148 L 118 146 C 116 134 118 124 126 118 Z M 238 116 C 248 122 252 134 250 148 L 242 146 C 244 134 242 124 234 118 Z",
      chest: "M 138 116 C 150 114 166 116 178 120 L 178 152 C 164 156 144 156 132 146 C 130 134 134 124 138 116 Z M 222 116 C 210 114 194 116 182 120 L 182 152 C 196 156 216 156 228 146 C 230 134 226 124 222 116 Z",
      lats: "M 130 148 C 126 160 128 172 134 182 L 138 164 Z M 230 148 C 234 160 232 172 226 182 L 222 164 Z",
      biceps: "M 110 150 C 106 166 104 182 106 196 L 116 196 C 120 182 122 166 120 150 Z M 250 150 C 254 166 256 182 254 196 L 244 196 C 240 182 238 166 240 150 Z",
      forearms: "M 102 198 C 96 214 92 232 90 250 L 99 250 C 105 234 111 216 114 198 Z M 258 198 C 264 214 268 232 270 250 L 261 250 C 255 234 249 216 246 198 Z",
      abs_rectus: "M 162 156 L 198 156 L 195 224 Q 180 236 165 224 Z",
      obliques: buildAnteriorObliquesPath(m),
      tva_core: buildAnteriorTvaPath(m),
      quads: "M 134 256 C 130 296 134 334 144 366 L 166 364 C 174 334 176 298 174 264 Z M 226 256 C 230 296 226 334 216 366 L 194 364 C 186 334 184 298 186 264 Z",
      tibialis: "M 142 386 C 138 416 142 446 148 472 L 158 472 C 162 444 164 414 160 386 Z M 218 386 C 222 416 218 446 212 472 L 202 472 C 198 444 196 414 200 386 Z"
    };
  }
  if (pose === "oblique_anterior") {
    const xAb = (175 + (m.xAbdomenApex - 175) * 0.85).toFixed(1);
    return {
      traps: "M 164 94 C 154 102 146 108 142 114 L 170 112 L 176 98 Z",
      front_delts: "M 144 116 C 135 122 133 136 137 148 L 148 145 L 150 122 Z",
      side_delts: "M 136 118 C 129 125 128 138 132 150 L 139 148 L 141 126 Z",
      chest: "M 152 118 C 174 116 198 122 212 134 C 215 146 210 156 194 156 C 174 156 156 150 148 142 Z",
      biceps: "M 134 150 C 130 168 126 184 126 198 L 135 198 L 141 154 Z",
      forearms: "M 126 200 L 118 248 L 128 248 L 135 200 Z",
      abs_rectus: `M 178 156 L 204 156 C ${xAb} 184 ${xAb} 210 198 234 L 176 230 Z`,
      obliques: "M 150 156 L 174 156 L 174 230 L 148 224 C 145 200 145 178 150 156 Z",
      tva_core: `M 148 216 Q 176 226 ${xAb} 218 L 198 242 Q 172 248 146 238 Z`,
      quads: "M 178 262 L 202 262 C 206 298 200 336 194 368 L 178 368 Z M 144 260 L 172 262 L 166 366 L 148 366 C 141 332 141 296 144 260 Z",
      tibialis: "M 182 384 L 194 384 L 194 470 L 182 470 Z M 148 384 L 161 384 L 159 470 L 149 470 Z"
    };
  }
  if (pose === "oblique_posterior") {
    return {
      traps: "M 164 94 L 142 116 L 156 142 L 172 182 L 192 134 L 204 114 L 186 94 Z",
      rear_delts: "M 144 118 C 137 126 137 138 140 148 L 153 142 L 151 124 Z",
      rhomboids: "M 150 132 L 172 138 L 174 166 L 150 160 Z",
      lats: "M 142 148 L 172 172 L 166 206 L 144 196 C 139 180 139 164 142 148 Z",
      lower_back: "M 164 180 L 182 184 L 180 228 L 154 222 Z",
      triceps: "M 210 148 C 216 166 218 182 216 196 L 206 196 L 204 152 Z",
      forearms: "M 214 198 L 224 248 L 213 248 L 207 198 Z",
      glutes: "M 144 224 C 136 238 136 256 146 268 L 176 264 L 176 230 Z",
      hamstrings: "M 144 272 L 170 270 L 165 364 L 147 364 C 139 334 139 302 144 272 Z",
      calves: "M 147 384 L 162 384 L 157 456 L 145 456 C 140 432 140 408 147 384 Z"
    };
  }
  if (pose === "posterior") {
    return {
      traps: "M 168 94 L 136 112 L 154 134 L 180 184 L 206 134 L 224 112 L 192 94 Z",
      rear_delts: "M 134 114 C 124 120 120 132 122 144 L 138 138 L 142 122 Z M 226 114 C 236 120 240 132 238 144 L 222 138 L 218 122 Z",
      side_delts: "M 122 116 C 112 122 108 134 110 148 L 118 146 C 116 134 118 124 126 118 Z M 238 116 C 248 122 252 134 250 148 L 242 146 C 244 134 242 124 234 118 Z",
      rhomboids: "M 140 128 L 166 136 L 174 164 L 144 156 Z M 220 128 L 194 136 L 186 164 L 216 156 Z",
      lats: "M 130 144 L 146 158 L 174 176 L 166 206 L 140 198 C 132 182 126 164 130 144 Z M 230 144 L 214 158 L 186 176 L 194 206 L 220 198 C 228 182 234 164 230 144 Z",
      lower_back: "M 164 178 L 178 184 L 178 232 L 154 226 C 154 208 158 192 164 178 Z M 196 178 L 182 184 L 182 232 L 206 226 C 206 208 202 192 196 178 Z",
      triceps: "M 110 148 C 106 166 104 182 104 196 L 116 196 C 122 182 124 164 122 148 Z M 250 148 C 254 166 256 182 256 196 L 244 196 C 238 182 236 164 238 148 Z",
      forearms: "M 102 198 C 96 214 92 232 90 250 L 99 250 C 105 234 111 216 114 198 Z M 258 198 C 264 214 268 232 270 250 L 261 250 C 255 234 249 216 246 198 Z",
      glutes: "M 142 224 C 132 236 130 254 136 266 Q 158 274 178 264 L 178 232 Z M 218 224 C 228 236 230 254 224 266 Q 202 274 182 264 L 182 232 Z",
      hamstrings: "M 136 270 C 134 304 138 338 144 366 L 166 366 C 172 338 176 304 176 270 Z M 224 270 C 226 304 222 338 216 366 L 194 366 C 188 338 184 304 184 270 Z",
      calves: "M 142 384 C 136 406 138 430 148 456 L 160 456 C 168 430 172 406 166 384 Z M 218 384 C 224 406 222 430 212 456 L 200 456 C 192 430 188 406 194 384 Z"
    };
  }
  return {
    traps: "M 162 96 C 154 106 148 116 148 128 L 166 122 L 170 100 Z",
    front_delts: "M 178 116 C 188 120 192 134 188 148 L 178 148 Z",
    side_delts: "M 166 116 C 174 114 180 126 178 148 L 164 148 C 162 132 162 120 166 116 Z",
    rear_delts: "M 158 120 C 152 126 152 138 156 148 L 164 146 L 164 122 Z",
    chest: `M 188 118 C 202 122 ${m.xChestPlane.toFixed(1)} 132 ${m.xChestPlane.toFixed(1)} 146 C ${(m.xChestPlane - 4).toFixed(1)} 158 192 160 184 154 Z`,
    biceps: "M 176 150 L 186 150 C 188 168 186 184 182 196 L 174 196 Z",
    triceps: "M 162 150 L 174 150 L 172 196 L 162 194 C 158 178 158 164 162 150 Z",
    forearms: "M 166 198 L 182 198 L 186 248 L 172 248 Z",
    lats: "M 148 144 C 144 162 146 180 152 196 L 164 194 L 162 150 Z",
    lower_back: "M 152 196 L 162 196 L 160 226 L 148 222 Z",
    abs_rectus: buildLateralAbsPath(m),
    obliques: buildLateralObliquesPath(m),
    tva_core: buildLateralTvaPath(m),
    glutes: buildLateralGlutesPath(m),
    quads: "M 176 266 L 192 266 C 198 302 194 338 186 368 L 174 368 Z",
    hamstrings: "M 146 270 L 172 270 L 172 368 L 160 368 C 148 338 144 302 146 270 Z",
    tibialis: "M 176 384 L 184 384 C 184 416 184 446 182 470 L 174 470 Z",
    calves: "M 160 384 L 174 384 L 172 456 L 158 456 C 150 434 150 406 160 384 Z"
  };
}
var BRAIN_DEFICIT_GEOMETRY = {
  anterior: {
    cx: 180,
    cy: 42,
    rx: 18,
    ry: 18,
    nodes: [
      { x: 171, y: 34, r: 2.1 },
      { x: 189, y: 34, r: 2.1 },
      { x: 180, y: 29, r: 1.8 },
      { x: 168, y: 45, r: 1.9 },
      { x: 192, y: 45, r: 1.9 },
      { x: 180, y: 43, r: 2.4 },
      { x: 175, y: 51, r: 1.6 },
      { x: 185, y: 51, r: 1.6 }
    ],
    links: "M 171 34 L 180 29 L 189 34 L 192 45 L 185 51 L 175 51 L 168 45 Z M 171 34 L 180 43 L 189 34 M 168 45 L 180 43 L 192 45 M 180 43 L 180 29"
  },
  oblique_anterior: {
    cx: 180,
    cy: 42,
    rx: 18,
    ry: 17,
    nodes: [
      { x: 170, y: 36, r: 2 },
      { x: 184, y: 31, r: 2.1 },
      { x: 193, y: 39, r: 2 },
      { x: 182, y: 44, r: 2.3 },
      { x: 171, y: 48, r: 1.8 },
      { x: 188, y: 50, r: 1.7 }
    ],
    links: "M 170 36 L 184 31 L 193 39 L 188 50 L 171 48 Z M 170 36 L 182 44 L 193 39 M 184 31 L 182 44"
  },
  lateral: {
    cx: 176,
    cy: 41,
    rx: 19,
    ry: 16,
    nodes: [
      { x: 164, y: 38, r: 2 },
      { x: 174, y: 30, r: 2.1 },
      { x: 187, y: 34, r: 2.2 },
      { x: 192, y: 44, r: 1.8 },
      { x: 178, y: 43, r: 2.4 },
      { x: 167, y: 49, r: 1.7 }
    ],
    links: "M 164 38 L 174 30 L 187 34 L 192 44 L 178 43 L 167 49 Z M 174 30 L 178 43 L 187 34 M 164 38 L 178 43"
  },
  oblique_posterior: {
    cx: 177,
    cy: 42,
    rx: 18,
    ry: 17,
    nodes: [
      { x: 166, y: 36, r: 2 },
      { x: 178, y: 31, r: 2 },
      { x: 189, y: 37, r: 2 },
      { x: 177, y: 44, r: 2.2 },
      { x: 168, y: 49, r: 1.8 },
      { x: 186, y: 48, r: 1.8 }
    ],
    links: "M 166 36 L 178 31 L 189 37 L 186 48 L 168 49 Z M 166 36 L 177 44 L 189 37"
  },
  posterior: {
    cx: 180,
    cy: 42,
    rx: 18,
    ry: 18,
    nodes: [
      { x: 171, y: 35, r: 2 },
      { x: 189, y: 35, r: 2 },
      { x: 180, y: 31, r: 1.8 },
      { x: 170, y: 47, r: 2.1 },
      { x: 190, y: 47, r: 2.1 },
      { x: 180, y: 44, r: 2.2 }
    ],
    links: "M 171 35 L 180 31 L 189 35 L 190 47 L 180 44 L 170 47 Z M 171 35 L 180 44 L 189 35"
  }
};
function getSedentaryAlertPaths(pose, m) {
  if (pose === "lateral") {
    return {
      visceralCore: `M 164 190 Q ${m.xAbdomenApex.toFixed(1)} 206 164 236 Q 156 212 164 190 Z`,
      lowerLimbs: "M 152 280 C 150 324 156 364 160 404 C 158 438 158 466 164 490 L 182 490 C 184 456 184 416 186 376 C 194 342 194 306 188 276 Z"
    };
  }
  if (pose === "oblique_anterior") {
    const xAb = (175 + (m.xAbdomenApex - 175) * 0.85).toFixed(1);
    return {
      visceralCore: `M 156 190 Q ${xAb} 206 194 236 Q 162 242 152 222 Z`,
      lowerLimbs: [
        "M 144 274 C 142 324 146 378 146 436 L 148 486 L 160 486 L 164 432 C 166 382 170 328 170 274 Z",
        "M 180 274 C 180 326 182 380 182 436 L 184 486 L 196 486 L 196 432 C 202 382 204 328 202 274 Z"
      ].join(" ")
    };
  }
  if (pose === "oblique_posterior") {
    return {
      visceralCore: "M 152 192 Q 178 184 194 198 Q 192 226 174 238 Q 154 226 152 192 Z",
      lowerLimbs: [
        "M 142 274 C 138 326 142 380 144 436 L 146 486 L 158 486 L 160 432 C 162 382 166 328 168 274 Z",
        "M 176 274 C 178 326 180 380 178 436 L 180 486 L 192 486 L 192 432 C 196 382 198 328 196 274 Z"
      ].join(" ")
    };
  }
  const lCore = (180 - m.halfWaistPx + 14).toFixed(1);
  const rCore = (180 + m.halfWaistPx - 14).toFixed(1);
  return {
    visceralCore: `M ${lCore} 192 Q 180 182 ${rCore} 192 Q ${(180 + m.halfWaistPx - 10).toFixed(1)} 214 180 238 Q ${(180 - m.halfWaistPx + 10).toFixed(1)} 214 ${lCore} 192 Z`,
    lowerLimbs: [
      "M 140 284 C 138 334 143 386 143 438 L 147 488 L 162 488 L 166 432 C 168 386 172 336 172 284 Z",
      "M 220 284 C 222 334 217 386 217 438 L 213 488 L 198 488 L 194 432 C 192 386 188 336 188 284 Z"
    ].join(" ")
  };
}
var STIFFNESS_JOINT_GEOMETRY = {
  anterior: {
    cervicalNeck: { cx: 180, cy: 90, rx: 14, ry: 11 },
    lumbarSpine: { cx: 180, cy: 204, rx: 18, ry: 13 },
    hipFlexors: [
      { cx: 152, cy: 254, rx: 14, ry: 11 },
      { cx: 208, cy: 254, rx: 14, ry: 11 }
    ]
  },
  oblique_anterior: {
    cervicalNeck: { cx: 179, cy: 90, rx: 13, ry: 11 },
    lumbarSpine: { cx: 182, cy: 204, rx: 16, ry: 13 },
    hipFlexors: [
      { cx: 156, cy: 254, rx: 12, ry: 11 },
      { cx: 198, cy: 254, rx: 13, ry: 11 }
    ]
  },
  lateral: {
    cervicalNeck: { cx: 171, cy: 90, rx: 12, ry: 11 },
    lumbarSpine: { cx: 154, cy: 206, rx: 13, ry: 16 },
    hipFlexors: [{ cx: 176, cy: 254, rx: 15, ry: 11 }]
  },
  oblique_posterior: {
    cervicalNeck: { cx: 176, cy: 90, rx: 13, ry: 11 },
    lumbarSpine: { cx: 169, cy: 206, rx: 14, ry: 16 },
    hipFlexors: [{ cx: 168, cy: 254, rx: 15, ry: 11 }]
  },
  posterior: {
    cervicalNeck: { cx: 180, cy: 90, rx: 15, ry: 12 },
    lumbarSpine: { cx: 180, cy: 206, rx: 18, ry: 16 },
    hipFlexors: [
      { cx: 150, cy: 256, rx: 14, ry: 11 },
      { cx: 210, cy: 256, rx: 14, ry: 11 }
    ]
  }
};

// src/components/somatic/SomaticDefs.tsx
import { jsx, jsxs } from "react/jsx-runtime";
function SomaticDefs({ pose, metrics, uid, dark }) {
  const torsoClipD = buildTorsoSilhouette(pose, metrics);
  const bodyClipD = buildFullBodySilhouette(pose, metrics);
  return /* @__PURE__ */ jsxs("defs", { children: [
    /* @__PURE__ */ jsxs("linearGradient", { id: `grad-body-sculpt-${uid}`, x1: "15%", y1: "0%", x2: "85%", y2: "100%", children: [
      /* @__PURE__ */ jsx("stop", { offset: "0%", stopColor: dark ? "#2d362d" : "#f3f1e9" }),
      /* @__PURE__ */ jsx("stop", { offset: "50%", stopColor: dark ? "#1f2620" : "#e6e2d6" }),
      /* @__PURE__ */ jsx("stop", { offset: "100%", stopColor: dark ? "#141915" : "#d6d1c2" })
    ] }),
    /* @__PURE__ */ jsxs("linearGradient", { id: `grad-muscle-today-${uid}`, x1: "0%", y1: "0%", x2: "100%", y2: "100%", children: [
      /* @__PURE__ */ jsx("stop", { offset: "0%", stopColor: "#6ee7b7", stopOpacity: "0.82" }),
      /* @__PURE__ */ jsx("stop", { offset: "55%", stopColor: "#4ade80", stopOpacity: "0.72" }),
      /* @__PURE__ */ jsx("stop", { offset: "100%", stopColor: "#4b6344", stopOpacity: "0.88" })
    ] }),
    /* @__PURE__ */ jsxs("linearGradient", { id: `grad-muscle-week-${uid}`, x1: "0%", y1: "0%", x2: "100%", y2: "100%", children: [
      /* @__PURE__ */ jsx("stop", { offset: "0%", stopColor: "#63725b", stopOpacity: "0.55" }),
      /* @__PURE__ */ jsx("stop", { offset: "100%", stopColor: "#4b6344", stopOpacity: "0.65" })
    ] }),
    /* @__PURE__ */ jsxs("linearGradient", { id: `grad-muscle-neutral-${uid}`, x1: "0%", y1: "0%", x2: "0%", y2: "100%", children: [
      /* @__PURE__ */ jsx("stop", { offset: "0%", stopColor: dark ? "#313d32" : "#d7d2c4", stopOpacity: "0.28" }),
      /* @__PURE__ */ jsx("stop", { offset: "100%", stopColor: dark ? "#1d241e" : "#c6c0b0", stopOpacity: "0.42" })
    ] }),
    /* @__PURE__ */ jsxs("linearGradient", { id: `grad-muscle-unworked-${uid}`, x1: "0%", y1: "0%", x2: "0%", y2: "100%", children: [
      /* @__PURE__ */ jsx("stop", { offset: "0%", stopColor: "#d97706", stopOpacity: "0.20" }),
      /* @__PURE__ */ jsx("stop", { offset: "100%", stopColor: "#a34435", stopOpacity: "0.28" })
    ] }),
    /* @__PURE__ */ jsxs("radialGradient", { id: `grad-vat-${uid}`, cx: "50%", cy: "50%", r: "52%", children: [
      /* @__PURE__ */ jsx("stop", { offset: "0%", stopColor: "#c46c27", stopOpacity: "0.42" }),
      /* @__PURE__ */ jsx("stop", { offset: "68%", stopColor: "#c46c27", stopOpacity: "0.16" }),
      /* @__PURE__ */ jsx("stop", { offset: "100%", stopColor: "#c46c27", stopOpacity: "0" })
    ] }),
    /* @__PURE__ */ jsxs("radialGradient", { id: `grad-brain-deficit-${uid}`, cx: "50%", cy: "48%", r: "55%", children: [
      /* @__PURE__ */ jsx("stop", { offset: "0%", stopColor: "#ef4444", stopOpacity: "0.82" }),
      /* @__PURE__ */ jsx("stop", { offset: "52%", stopColor: "#b91c1c", stopOpacity: "0.48" }),
      /* @__PURE__ */ jsx("stop", { offset: "100%", stopColor: "#7c2d12", stopOpacity: "0" })
    ] }),
    /* @__PURE__ */ jsxs("linearGradient", { id: `grad-hydration-normal-${uid}`, x1: "0%", y1: "0%", x2: "0%", y2: "100%", children: [
      /* @__PURE__ */ jsx("stop", { offset: "0%", stopColor: "#38bdf8", stopOpacity: "0.24" }),
      /* @__PURE__ */ jsx("stop", { offset: "100%", stopColor: "#0284c7", stopOpacity: "0.10" })
    ] }),
    /* @__PURE__ */ jsxs("linearGradient", { id: `grad-hydration-critical-${uid}`, x1: "0%", y1: "0%", x2: "100%", y2: "100%", children: [
      /* @__PURE__ */ jsx("stop", { offset: "0%", stopColor: "#f59e0b", stopOpacity: "0.34" }),
      /* @__PURE__ */ jsx("stop", { offset: "50%", stopColor: "#ea580c", stopOpacity: "0.20" }),
      /* @__PURE__ */ jsx("stop", { offset: "100%", stopColor: "#b45309", stopOpacity: "0.38" })
    ] }),
    /* @__PURE__ */ jsxs("linearGradient", { id: `grad-sedentary-${uid}`, x1: "0%", y1: "0%", x2: "0%", y2: "100%", children: [
      /* @__PURE__ */ jsx("stop", { offset: "0%", stopColor: "#d97706", stopOpacity: "0.24" }),
      /* @__PURE__ */ jsx("stop", { offset: "65%", stopColor: "#b45309", stopOpacity: "0.18" }),
      /* @__PURE__ */ jsx("stop", { offset: "100%", stopColor: "#9a3412", stopOpacity: "0.30" })
    ] }),
    /* @__PURE__ */ jsxs("radialGradient", { id: `grad-stiffness-${uid}`, cx: "50%", cy: "50%", r: "55%", children: [
      /* @__PURE__ */ jsx("stop", { offset: "0%", stopColor: "#f59e0b", stopOpacity: "0.72" }),
      /* @__PURE__ */ jsx("stop", { offset: "55%", stopColor: "#c46c27", stopOpacity: "0.34" }),
      /* @__PURE__ */ jsx("stop", { offset: "100%", stopColor: "#a34435", stopOpacity: "0" })
    ] }),
    /* @__PURE__ */ jsxs("filter", { id: `glow-active-${uid}`, x: "-20%", y: "-20%", width: "140%", height: "140%", children: [
      /* @__PURE__ */ jsx("feGaussianBlur", { stdDeviation: "2.4", result: "blur" }),
      /* @__PURE__ */ jsxs("feMerge", { children: [
        /* @__PURE__ */ jsx("feMergeNode", { in: "blur" }),
        /* @__PURE__ */ jsx("feMergeNode", { in: "SourceGraphic" })
      ] })
    ] }),
    /* @__PURE__ */ jsxs("filter", { id: `glow-brain-${uid}`, x: "-35%", y: "-35%", width: "170%", height: "170%", children: [
      /* @__PURE__ */ jsx("feGaussianBlur", { stdDeviation: "3.2", result: "blur" }),
      /* @__PURE__ */ jsxs("feMerge", { children: [
        /* @__PURE__ */ jsx("feMergeNode", { in: "blur" }),
        /* @__PURE__ */ jsx("feMergeNode", { in: "SourceGraphic" })
      ] })
    ] }),
    /* @__PURE__ */ jsxs("filter", { id: `glow-stiffness-${uid}`, x: "-30%", y: "-30%", width: "160%", height: "160%", children: [
      /* @__PURE__ */ jsx("feGaussianBlur", { stdDeviation: "2.6", result: "blur" }),
      /* @__PURE__ */ jsxs("feMerge", { children: [
        /* @__PURE__ */ jsx("feMergeNode", { in: "blur" }),
        /* @__PURE__ */ jsx("feMergeNode", { in: "SourceGraphic" })
      ] })
    ] }),
    /* @__PURE__ */ jsx("clipPath", { id: `clip-torso-${uid}`, children: /* @__PURE__ */ jsx("path", { d: torsoClipD }) }),
    /* @__PURE__ */ jsx("clipPath", { id: `clip-body-${uid}`, children: /* @__PURE__ */ jsx("path", { d: bodyClipD }) })
  ] });
}

// src/components/somatic/SomaticBodyMap.tsx
import { jsx as jsx2, jsxs as jsxs2 } from "react/jsx-runtime";
var TORSO_TOP_Y = 112;
var TORSO_BOTTOM_Y = 264;
function SomaticBodyMap({
  angle,
  styleMode = "silhouette",
  dark = false,
  anthropometrics,
  goalAnthropometrics = GOAL_ANTHROPOMETRICS,
  showGoalGhost = true,
  showUnworkedGaps = false,
  showVatFocus = true,
  muscleStatus,
  selectedMuscle = null,
  onSelectMuscle,
  alerts,
  className = ""
}) {
  const rawId = useId();
  const uid = rawId.replace(/[^a-zA-Z0-9_-]/g, "");
  const { pose, mirrored } = ANGLE_TO_POSE[angle];
  const metrics = useMemo(() => computeMorphMetrics(anthropometrics), [anthropometrics]);
  const goalMetrics = useMemo(() => computeMorphMetrics(goalAnthropometrics), [goalAnthropometrics]);
  const bodyEnvelopeD = useMemo(() => buildFullBodySilhouette(pose, metrics), [pose, metrics]);
  const goalTorsoD = useMemo(() => buildTorsoSilhouette(pose, goalMetrics), [pose, goalMetrics]);
  const musclePaths = useMemo(() => getMusclePathsForPose(pose, metrics), [pose, metrics]);
  const details = ANATOMY_DETAILS[pose];
  const brainGeo = BRAIN_DEFICIT_GEOMETRY[pose];
  const stiffnessGeo = STIFFNESS_JOINT_GEOMETRY[pose];
  const sedentaryGeo = useMemo(() => getSedentaryAlertPaths(pose, metrics), [pose, metrics]);
  const clampedHydration = Math.max(0, Math.min(100, alerts.hydrationPct));
  const waveBaseY = TORSO_BOTTOM_Y - (TORSO_BOTTOM_Y - TORSO_TOP_Y) * clampedHydration / 100;
  const wavePathD = [
    `M 90 ${waveBaseY.toFixed(1)}`,
    `Q 110 ${(waveBaseY - 6).toFixed(1)} 130 ${waveBaseY.toFixed(1)}`,
    `T 170 ${waveBaseY.toFixed(1)}`,
    `T 210 ${waveBaseY.toFixed(1)}`,
    `T 250 ${waveBaseY.toFixed(1)}`,
    `T 290 ${waveBaseY.toFixed(1)}`,
    `T 330 ${waveBaseY.toFixed(1)}`,
    "L 330 276 L 90 276 Z"
  ].join(" ");
  const handleKeySelect = (e, zone) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      if (onSelectMuscle) onSelectMuscle(zone);
    }
  };
  const silhouetteFill = styleMode === "line" ? "none" : `url(#grad-body-sculpt-${uid})`;
  const silhouetteStroke = dark ? "#6e7e6d" : "#323731";
  const detailStroke = dark ? "#8c9b8a" : "#535b51";
  return /* @__PURE__ */ jsxs2(
    "svg",
    {
      viewBox: "0 0 360 520",
      role: "img",
      "aria-label": `Somatic anatomical map (${angle} deg)`,
      className: `somatic-svg ${className}`.trim(),
      strokeLinecap: "round",
      strokeLinejoin: "round",
      children: [
        /* @__PURE__ */ jsx2(SomaticDefs, { pose, metrics, uid, dark }),
        /* @__PURE__ */ jsxs2("g", { id: "somatic-grid", opacity: "0.14", stroke: detailStroke, strokeWidth: "0.6", children: [
          [20, 80, 140, 200, 260, 320, 380, 440, 500].map((y) => /* @__PURE__ */ jsx2("line", { x1: "24", y1: y, x2: "336", y2: y, strokeDasharray: "2 4" }, y)),
          /* @__PURE__ */ jsx2("line", { x1: "180", y1: "14", x2: "180", y2: "508", strokeDasharray: "3 5" })
        ] }),
        /* @__PURE__ */ jsx2(
          "ellipse",
          {
            cx: "180",
            cy: "503",
            rx: "56",
            ry: "7",
            fill: dark ? "#000000" : "#222622",
            fillOpacity: dark ? "0.35" : "0.10",
            pointerEvents: "none"
          }
        ),
        /* @__PURE__ */ jsx2("g", { className: "somatic-stage-fade", children: /* @__PURE__ */ jsxs2("g", { transform: mirrored ? "translate(360 0) scale(-1 1)" : void 0, children: [
          /* @__PURE__ */ jsxs2("g", { className: "somatic-breathe", children: [
            /* @__PURE__ */ jsx2(
              "path",
              {
                id: "somatic-live-body",
                d: bodyEnvelopeD,
                fill: silhouetteFill,
                stroke: silhouetteStroke,
                strokeWidth: "1.5"
              }
            ),
            /* @__PURE__ */ jsx2("g", { id: "hydration-torso-wave", clipPath: `url(#clip-torso-${uid})`, pointerEvents: "none", children: /* @__PURE__ */ jsx2(
              "path",
              {
                d: wavePathD,
                fill: alerts.hydrationCritical ? `url(#grad-hydration-critical-${uid})` : `url(#grad-hydration-normal-${uid})`,
                stroke: alerts.hydrationCritical ? "#f59e0b" : "#38bdf8",
                strokeWidth: "1",
                className: alerts.hydrationCritical ? "somatic-wave-critical" : "somatic-wave-track"
              }
            ) }),
            /* @__PURE__ */ jsx2("g", { id: "somatic-muscles", clipPath: `url(#clip-body-${uid})`, children: Object.entries(musclePaths).map(([zoneId, d]) => {
              const state = muscleStatus[zoneId] ?? "neutral";
              const isToday = state === "worked_today";
              const isWeek = state === "worked_week";
              const isWorked = isToday || isWeek;
              const isUnworkedGap = showUnworkedGaps ? state === "unworked" : false;
              const isSelected = selectedMuscle === zoneId;
              const fill = isToday ? `url(#grad-muscle-today-${uid})` : isWeek ? `url(#grad-muscle-week-${uid})` : isUnworkedGap ? `url(#grad-muscle-unworked-${uid})` : styleMode === "line" ? "transparent" : `url(#grad-muscle-neutral-${uid})`;
              const stroke = isSelected ? "#86efac" : isToday ? "#4ade80" : isWeek ? "#5c7853" : isUnworkedGap ? "#d97706" : detailStroke;
              const stateClass = isToday ? "somatic-muscle somatic-muscle--worked" : isUnworkedGap ? "somatic-muscle somatic-muscle--unworked" : "somatic-muscle";
              return /* @__PURE__ */ jsx2(
                "path",
                {
                  id: `muscle-${zoneId}`,
                  d,
                  fill,
                  stroke,
                  strokeOpacity: isWorked || isUnworkedGap || isSelected ? 0.92 : 0.25,
                  strokeWidth: isSelected ? 1.8 : isToday ? 1.25 : 0.75,
                  strokeDasharray: isUnworkedGap ? "4 3" : void 0,
                  filter: isToday ? `url(#glow-active-${uid})` : void 0,
                  className: stateClass,
                  role: "button",
                  tabIndex: 0,
                  "aria-label": `${zoneId.replace("_", " ")} (${state})`,
                  "aria-pressed": isSelected,
                  onClick: () => onSelectMuscle ? onSelectMuscle(zoneId) : void 0,
                  onKeyDown: (e) => handleKeySelect(e, zoneId)
                },
                zoneId
              );
            }) }),
            /* @__PURE__ */ jsx2(
              "g",
              {
                id: "somatic-anatomy-details",
                fill: "none",
                stroke: detailStroke,
                strokeWidth: "0.95",
                opacity: "0.72",
                pointerEvents: "none",
                children: details.map((d, idx) => /* @__PURE__ */ jsx2("path", { d }, idx))
              }
            )
          ] }),
          showVatFocus && pose !== "posterior" && pose !== "oblique_posterior" ? /* @__PURE__ */ jsx2("g", { clipPath: `url(#clip-body-${uid})`, pointerEvents: "none", children: /* @__PURE__ */ jsx2(
            "ellipse",
            {
              cx: pose === "lateral" ? (158 + metrics.xAbdomenApex) / 2 : pose === "oblique_anterior" ? 186 : 180,
              cy: "198",
              rx: pose === "lateral" ? Math.max(14, (metrics.xAbdomenApex - 155) * 0.48) : metrics.halfWaistPx * 0.68,
              ry: "32",
              fill: `url(#grad-vat-${uid})`
            }
          ) }) : null,
          pose === "lateral" ? /* @__PURE__ */ jsxs2("g", { id: "lateral-chest-plane", pointerEvents: "none", children: [
            /* @__PURE__ */ jsx2(
              "path",
              {
                d: buildLateralChestPlaneLine(metrics),
                fill: "none",
                stroke: detailStroke,
                strokeWidth: "1",
                strokeDasharray: "3 3",
                opacity: "0.8"
              }
            ),
            /* @__PURE__ */ jsx2(
              "circle",
              {
                cx: metrics.xAbdomenApex,
                cy: 202,
                r: "2.8",
                fill: metrics.visceralDeltaPx > 0 ? "#d97706" : "#4ade80"
              }
            )
          ] }) : null,
          showGoalGhost ? /* @__PURE__ */ jsx2("g", { id: "somatic-goal-ghost", pointerEvents: "none", children: /* @__PURE__ */ jsx2(
            "path",
            {
              d: goalTorsoD,
              fill: "none",
              stroke: "#4b6344",
              strokeWidth: "1.65",
              strokeDasharray: "5 4",
              opacity: "0.92"
            }
          ) }) : null,
          alerts.sedentaryStagnation ? /* @__PURE__ */ jsxs2("g", { id: "sedentary-limb-alert", clipPath: `url(#clip-body-${uid})`, pointerEvents: "none", className: "somatic-sedentary-pulse", children: [
            /* @__PURE__ */ jsx2(
              "path",
              {
                d: sedentaryGeo.visceralCore,
                fill: `url(#grad-sedentary-${uid})`,
                stroke: "#d97706",
                strokeWidth: "0.95",
                strokeDasharray: "3 3"
              }
            ),
            /* @__PURE__ */ jsx2(
              "path",
              {
                d: sedentaryGeo.lowerLimbs,
                fill: `url(#grad-sedentary-${uid})`,
                stroke: "#b45309",
                strokeWidth: "1"
              }
            )
          ] }) : null,
          alerts.stiffnessRisk ? /* @__PURE__ */ jsx2("g", { id: "stiffness-joint-alert", pointerEvents: "none", className: "somatic-stiffness-pulse", children: [stiffnessGeo.cervicalNeck, stiffnessGeo.lumbarSpine, ...stiffnessGeo.hipFlexors].map((spot, idx) => /* @__PURE__ */ jsxs2("g", { children: [
            /* @__PURE__ */ jsx2(
              "ellipse",
              {
                cx: spot.cx,
                cy: spot.cy,
                rx: spot.rx,
                ry: spot.ry,
                fill: `url(#grad-stiffness-${uid})`,
                filter: `url(#glow-stiffness-${uid})`
              }
            ),
            /* @__PURE__ */ jsx2(
              "ellipse",
              {
                cx: spot.cx,
                cy: spot.cy,
                rx: spot.rx * 0.72,
                ry: spot.ry * 0.72,
                fill: "none",
                stroke: "#f59e0b",
                strokeWidth: "1",
                strokeDasharray: "2 2",
                opacity: "0.9"
              }
            )
          ] }, idx)) }) : null,
          alerts.brainProcessingDeficit ? /* @__PURE__ */ jsxs2("g", { id: "head-brain-zone", pointerEvents: "none", children: [
            /* @__PURE__ */ jsx2(
              "ellipse",
              {
                cx: brainGeo.cx,
                cy: brainGeo.cy,
                rx: brainGeo.rx,
                ry: brainGeo.ry,
                fill: `url(#grad-brain-deficit-${uid})`,
                filter: `url(#glow-brain-${uid})`,
                className: "somatic-brain-glow"
              }
            ),
            /* @__PURE__ */ jsxs2("g", { className: "somatic-brain-nodes", children: [
              /* @__PURE__ */ jsx2("path", { d: brainGeo.links, fill: "none", stroke: "#fca5a5", strokeWidth: "0.8", opacity: "0.9" }),
              brainGeo.nodes.map((node, idx) => /* @__PURE__ */ jsx2(
                "circle",
                {
                  cx: node.x,
                  cy: node.y,
                  r: node.r,
                  fill: "#fecaca",
                  stroke: "#ef4444",
                  strokeWidth: "0.65"
                },
                idx
              ))
            ] })
          ] }) : null
        ] }) }, angle)
      ]
    }
  );
}

// src/components/SomaticFigureSvg.tsx
import { Fragment, jsx as jsx3, jsxs as jsxs3 } from "react/jsx-runtime";
function SomaticFigureSvg({
  weightKg,
  waistCm,
  chestCm = 110,
  hipCm = 106,
  navyBfPct = 24.4,
  dark,
  muscleStatus = {},
  alerts = {
    brainProcessingDeficit: false,
    hydrationPct: 60,
    hydrationCritical: false,
    sedentaryStagnation: false,
    stiffnessRisk: false
  },
  missingBrainNutrients = [],
  nutrientGaps = [],
  onOpenWeighPlate,
  onQuickLogWater,
  onQuickLogWalk,
  onQuickLogStretch
}) {
  const [angleIdx, setAngleIdx] = useState(0);
  const [hasRotated, setHasRotated] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [styleMode, setStyleMode] = useState("silhouette");
  const [showGhost, setShowGhost] = useState(true);
  const [showVat, setShowVat] = useState(true);
  const [showUnworkedGaps, setShowUnworkedGaps] = useState(false);
  const [selectedMuscle, setSelectedMuscle] = useState(null);
  const [activeAlert, setActiveAlert] = useState(null);
  const [expandedGaps, setExpandedGaps] = useState({});
  const [projWeek, setProjWeek] = useState(0);
  const dragStartXRef = useRef(null);
  const dragStartYRef = useRef(null);
  const lastStepXRef = useRef(0);
  const wasDraggedRef = useRef(false);
  const angle = TURNTABLE_ANGLES[angleIdx];
  const effectiveWaist = Number((waistCm - (waistCm - 88) * (projWeek / 24)).toFixed(1));
  const effectiveWeight = Number((weightKg - (weightKg - 89) * (projWeek / 24)).toFixed(1));
  const selectedState = selectedMuscle ? muscleStatus[selectedMuscle] ?? "neutral" : null;
  const onPointerDown = (e) => {
    dragStartXRef.current = e.clientX;
    dragStartYRef.current = e.clientY;
    lastStepXRef.current = e.clientX;
    wasDraggedRef.current = false;
    setIsDragging(true);
    try {
      e.currentTarget.setPointerCapture(e.pointerId);
    } catch {
    }
  };
  const onPointerMove = (e) => {
    if (dragStartXRef.current === null || dragStartYRef.current === null) return;
    const totalDx = e.clientX - dragStartXRef.current;
    const totalDy = e.clientY - dragStartYRef.current;
    if (!wasDraggedRef.current && Math.abs(totalDx) > 8 && Math.abs(totalDx) >= Math.abs(totalDy)) {
      wasDraggedRef.current = true;
    }
    const stepDx = e.clientX - lastStepXRef.current;
    const stepPx = 32;
    if (Math.abs(stepDx) >= stepPx) {
      const steps = Math.trunc(stepDx / stepPx);
      lastStepXRef.current += steps * stepPx;
      setAngleIdx((prev) => (prev + steps + TURNTABLE_ANGLES.length * 4) % TURNTABLE_ANGLES.length);
      setHasRotated(true);
    }
  };
  const onPointerEnd = (e) => {
    dragStartXRef.current = null;
    dragStartYRef.current = null;
    setIsDragging(false);
    try {
      e.currentTarget.releasePointerCapture(e.pointerId);
    } catch {
    }
  };
  const brainGaps = nutrientGaps.filter((g) => g.cluster === "brain");
  const potassiumGap = nutrientGaps.find((g) => g.key === "potassium_mg");
  const rad = (angle - 90) * Math.PI / 180;
  const orbitX = 60 + 46 * Math.cos(rad);
  const orbitY = 14 + 9 * Math.sin(rad);
  return /* @__PURE__ */ jsxs3("div", { style: { display: "flex", flexDirection: "column", alignItems: "center" }, children: [
    /* @__PURE__ */ jsxs3("div", { className: "somatic-seg-4", style: { marginBottom: 8 }, children: [
      /* @__PURE__ */ jsx3(
        "button",
        {
          type: "button",
          onClick: () => setStyleMode(styleMode === "line" ? "silhouette" : "line"),
          className: "somatic-seg-btn",
          style: { color: "var(--s-ink)" },
          children: styleMode === "line" ? "Line" : "Solid"
        }
      ),
      /* @__PURE__ */ jsx3(
        "button",
        {
          type: "button",
          onClick: () => setShowGhost(!showGhost),
          className: `somatic-seg-btn ${showGhost ? "somatic-seg-btn-active" : ""}`,
          children: "Goal"
        }
      ),
      /* @__PURE__ */ jsx3(
        "button",
        {
          type: "button",
          onClick: () => setShowVat(!showVat),
          className: "somatic-seg-btn",
          style: showVat ? { borderColor: "#c46c27", background: "rgba(196, 108, 39, 0.14)", color: "#c46c27" } : void 0,
          children: "VAT"
        }
      ),
      /* @__PURE__ */ jsx3(
        "button",
        {
          type: "button",
          onClick: () => setShowUnworkedGaps(!showUnworkedGaps),
          className: "somatic-seg-btn",
          style: showUnworkedGaps ? { borderColor: "#d97706", background: "rgba(217, 119, 6, 0.14)", color: "#d97706" } : void 0,
          children: "Gaps"
        }
      )
    ] }),
    (alerts.brainProcessingDeficit || alerts.hydrationCritical || alerts.sedentaryStagnation || alerts.stiffnessRisk) && /* @__PURE__ */ jsxs3("div", { style: { display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 5, marginBottom: 6 }, children: [
      alerts.brainProcessingDeficit && /* @__PURE__ */ jsx3(
        "button",
        {
          type: "button",
          onClick: () => setActiveAlert((p) => p === "brain" ? null : "brain"),
          className: "somatic-pill",
          style: {
            borderColor: "#ef4444",
            background: activeAlert === "brain" ? "rgba(239, 68, 68, 0.22)" : "rgba(239, 68, 68, 0.10)",
            color: "#dc2626",
            fontWeight: 600,
            cursor: "pointer"
          },
          children: "Brain Gap \xB7 Fix \u2193"
        }
      ),
      alerts.hydrationCritical && /* @__PURE__ */ jsxs3(
        "button",
        {
          type: "button",
          onClick: () => setActiveAlert((p) => p === "hydration" ? null : "hydration"),
          className: "somatic-pill",
          style: {
            borderColor: "#f59e0b",
            background: activeAlert === "hydration" ? "rgba(245, 158, 11, 0.24)" : "rgba(245, 158, 11, 0.12)",
            color: "#d97706",
            fontWeight: 600,
            cursor: "pointer"
          },
          children: [
            "Hydration (",
            Math.round(alerts.hydrationPct),
            "%) \xB7 Fix \u2193"
          ]
        }
      ),
      alerts.sedentaryStagnation && /* @__PURE__ */ jsx3(
        "button",
        {
          type: "button",
          onClick: () => setActiveAlert((p) => p === "movement" ? null : "movement"),
          className: "somatic-pill",
          style: {
            borderColor: "#b45309",
            background: activeAlert === "movement" ? "rgba(180, 83, 9, 0.24)" : "rgba(180, 83, 9, 0.12)",
            color: "#b45309",
            fontWeight: 600,
            cursor: "pointer"
          },
          children: "Low Steps \xB7 Fix \u2193"
        }
      ),
      alerts.stiffnessRisk && /* @__PURE__ */ jsx3(
        "button",
        {
          type: "button",
          onClick: () => setActiveAlert((p) => p === "stiffness" ? null : "stiffness"),
          className: "somatic-pill",
          style: {
            borderColor: "#d97706",
            background: activeAlert === "stiffness" ? "rgba(217, 119, 6, 0.24)" : "rgba(217, 119, 6, 0.12)",
            color: "#d97706",
            fontWeight: 600,
            cursor: "pointer"
          },
          children: "Stretch Due \xB7 Fix \u2193"
        }
      )
    ] }),
    activeAlert === "brain" && /* @__PURE__ */ jsxs3("div", { className: "somatic-banner-rust", style: { width: "100%", marginBottom: 8 }, children: [
      /* @__PURE__ */ jsxs3("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }, children: [
        /* @__PURE__ */ jsx3("strong", { children: "Brain Processing Gaps \u2014 Easy & Fast Sources" }),
        /* @__PURE__ */ jsx3("button", { type: "button", onClick: () => setActiveAlert(null), style: { border: "none", background: "transparent", cursor: "pointer", color: "inherit", fontWeight: 700, fontSize: 16 }, children: "\xD7" })
      ] }),
      /* @__PURE__ */ jsx3("div", { style: { display: "flex", flexDirection: "column", gap: 8, maxHeight: 340, overflowY: "auto", paddingRight: 2 }, children: (brainGaps.length > 0 ? brainGaps : [{
        key: "epa_dha_mg",
        label: "EPA/DHA Omega-3",
        value: 0,
        target: 2e3,
        unit: "mg",
        cluster: "brain",
        pct: 0,
        swap: "Wild Salmon",
        alternatives: [
          { food_id: "salmon_wild_cooked", label: "Wild Salmon (150g)", grams: 150, yield_text: "2,760 mg EPA/DHA", tag: "Best Whole Food", spain_price_eur: "~\u20AC2.85", prep_time: "12m pan" },
          { food_id: "eggs_whole_cooked", label: "2 Whole Eggs (120g)", grams: 120, yield_text: "353 mg Choline", tag: "Fridge", spain_price_eur: "~\u20AC0.45", prep_time: "4 min" }
        ]
      }]).map((g) => {
        const allAlts = g.alternatives ?? [];
        const showAll = Boolean(expandedGaps[g.key]);
        const visibleAlts = showAll ? allAlts : allAlts.slice(0, 3);
        return /* @__PURE__ */ jsxs3("div", { style: { fontSize: 11 }, children: [
          /* @__PURE__ */ jsxs3("div", { style: { fontWeight: 600 }, children: [
            g.label,
            " (",
            g.value,
            "/",
            g.target,
            " ",
            g.unit,
            " \xB7 ",
            Math.round(g.pct),
            "%)"
          ] }),
          /* @__PURE__ */ jsxs3("div", { style: { display: "flex", flexDirection: "column", gap: 5, marginTop: 4 }, children: [
            visibleAlts.map((alt) => /* @__PURE__ */ jsxs3(
              "div",
              {
                style: {
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 8,
                  padding: "6px 9px",
                  borderRadius: 10,
                  background: "var(--s-bg)",
                  border: "1px solid var(--s-border)"
                },
                children: [
                  /* @__PURE__ */ jsxs3("div", { style: { minWidth: 0, flex: 1 }, children: [
                    /* @__PURE__ */ jsxs3("div", { style: { fontWeight: 600, display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }, children: [
                      /* @__PURE__ */ jsx3("span", { children: alt.label }),
                      alt.spain_price_eur && /* @__PURE__ */ jsx3("span", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-sage)", fontWeight: 600 }, children: alt.spain_price_eur })
                    ] }),
                    /* @__PURE__ */ jsxs3("div", { style: { fontSize: 10, color: "var(--s-muted)", marginTop: 2 }, children: [
                      alt.yield_text,
                      alt.prep_time ? ` \xB7 ${alt.prep_time}` : ""
                    ] })
                  ] }),
                  onOpenWeighPlate && /* @__PURE__ */ jsx3(
                    "button",
                    {
                      type: "button",
                      onClick: () => onOpenWeighPlate(alt.food_id),
                      className: "somatic-chip",
                      style: {
                        fontSize: 10,
                        minHeight: 36,
                        padding: "4px 10px",
                        color: "var(--s-sage)",
                        borderColor: "var(--s-sage)",
                        whiteSpace: "nowrap",
                        flexShrink: 0
                      },
                      children: "Weigh \u2192"
                    }
                  )
                ]
              },
              alt.food_id
            )),
            allAlts.length > 3 && /* @__PURE__ */ jsx3(
              "button",
              {
                type: "button",
                onClick: () => setExpandedGaps((prev) => ({ ...prev, [g.key]: !showAll })),
                style: {
                  alignSelf: "flex-start",
                  border: "none",
                  background: "transparent",
                  padding: "2px 0",
                  fontSize: 10,
                  fontWeight: 600,
                  color: "var(--s-sage)",
                  cursor: "pointer"
                },
                children: showAll ? "Show fewer options" : `+ Show all ${allAlts.length} options`
              }
            )
          ] })
        ] }, g.key);
      }) })
    ] }),
    activeAlert === "hydration" && /* @__PURE__ */ jsxs3("div", { className: "somatic-banner-amber", style: { width: "100%", marginBottom: 8 }, children: [
      /* @__PURE__ */ jsxs3("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }, children: [
        /* @__PURE__ */ jsxs3("strong", { children: [
          "Hydration & Electrolyte Rescue (",
          Math.round(alerts.hydrationPct),
          "% of 3.75 L)"
        ] }),
        /* @__PURE__ */ jsx3("button", { type: "button", onClick: () => setActiveAlert(null), style: { border: "none", background: "transparent", cursor: "pointer", color: "inherit", fontWeight: 700, fontSize: 16 }, children: "\xD7" })
      ] }),
      /* @__PURE__ */ jsx3("p", { style: { margin: "0 0 8px", fontSize: 11 }, children: "Hypohydration contracts plasma volume and slows neural conduction. Front-load water + potassium now:" }),
      /* @__PURE__ */ jsx3("div", { style: { display: "flex", flexWrap: "wrap", gap: 5, marginBottom: 6 }, children: onQuickLogWater && /* @__PURE__ */ jsxs3(Fragment, { children: [
        /* @__PURE__ */ jsxs3("button", { type: "button", onClick: () => onQuickLogWater(500, "water"), className: "somatic-chip", style: { fontSize: 11, color: "var(--s-ink)", borderColor: "var(--s-sage)" }, children: [
          /* @__PURE__ */ jsx3("strong", { children: "+500 ml" }),
          " Water"
        ] }),
        /* @__PURE__ */ jsxs3("button", { type: "button", onClick: () => onQuickLogWater(300, "green_tea"), className: "somatic-chip", style: { fontSize: 11, color: "var(--s-ink)", borderColor: "var(--s-sage)" }, children: [
          /* @__PURE__ */ jsx3("strong", { children: "+300 ml" }),
          " Green Tea"
        ] })
      ] }) }),
      /* @__PURE__ */ jsx3("div", { style: { display: "flex", flexDirection: "column", gap: 5 }, children: (potassiumGap?.alternatives ?? [{ food_id: "potato_oven_190c", label: "Oven Baby Potatoes (250g)", grams: 250, yield_text: "1,338 mg K", tag: "Fridge", spain_price_eur: "~\u20AC0.50", prep_time: "18m oven" }]).slice(0, 4).map((alt) => /* @__PURE__ */ jsxs3(
        "div",
        {
          style: {
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 8,
            fontSize: 11,
            padding: "6px 9px",
            borderRadius: 10,
            background: "var(--s-bg)",
            border: "1px solid var(--s-border)"
          },
          children: [
            /* @__PURE__ */ jsxs3("div", { style: { minWidth: 0, flex: 1 }, children: [
              /* @__PURE__ */ jsxs3("div", { style: { fontWeight: 600, display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }, children: [
                /* @__PURE__ */ jsx3("span", { children: alt.label }),
                alt.spain_price_eur && /* @__PURE__ */ jsx3("span", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-sage)" }, children: alt.spain_price_eur })
              ] }),
              /* @__PURE__ */ jsx3("div", { style: { fontSize: 10, color: "var(--s-muted)", marginTop: 2 }, children: alt.yield_text })
            ] }),
            onOpenWeighPlate && /* @__PURE__ */ jsx3(
              "button",
              {
                type: "button",
                onClick: () => onOpenWeighPlate(alt.food_id),
                className: "somatic-chip",
                style: {
                  fontSize: 10,
                  minHeight: 36,
                  padding: "4px 10px",
                  color: "var(--s-sage)",
                  borderColor: "var(--s-sage)",
                  whiteSpace: "nowrap",
                  flexShrink: 0
                },
                children: "Weigh \u2192"
              }
            )
          ]
        },
        alt.food_id
      )) })
    ] }),
    activeAlert === "movement" && /* @__PURE__ */ jsxs3("div", { className: "somatic-banner-amber", style: { width: "100%", marginBottom: 8 }, children: [
      /* @__PURE__ */ jsxs3("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }, children: [
        /* @__PURE__ */ jsx3("strong", { children: "Low Movement Rescue \xB7 Barcelona Commute" }),
        /* @__PURE__ */ jsx3("button", { type: "button", onClick: () => setActiveAlert(null), style: { border: "none", background: "transparent", cursor: "pointer", color: "inherit", fontWeight: 700 }, children: "\xD7" })
      ] }),
      /* @__PURE__ */ jsx3("p", { style: { margin: "0 0 8px", fontSize: 11 }, children: "Low steps downregulate muscle LPL lipid clearance. Walk your Barcelona commute route (3.1 km each way \xB7 ~4,000 steps):" }),
      onQuickLogWalk && /* @__PURE__ */ jsx3("button", { type: "button", onClick: onQuickLogWalk, className: "somatic-btn-primary", style: { fontSize: 12, minHeight: 36, width: "100%" }, children: "Log Commute Walk (3.1 km)" })
    ] }),
    activeAlert === "stiffness" && /* @__PURE__ */ jsxs3("div", { className: "somatic-banner-amber", style: { width: "100%", marginBottom: 8 }, children: [
      /* @__PURE__ */ jsxs3("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }, children: [
        /* @__PURE__ */ jsx3("strong", { children: "Morning Mobility Rescue \xB7 Cervical, Lumbar & Hip Stiffness" }),
        /* @__PURE__ */ jsx3("button", { type: "button", onClick: () => setActiveAlert(null), style: { border: "none", background: "transparent", cursor: "pointer", color: "inherit", fontWeight: 700 }, children: "\xD7" })
      ] }),
      /* @__PURE__ */ jsx3("p", { style: { margin: "0 0 8px", fontSize: 11 }, children: "Your 12-step crocodile morning stretch hasn't been logged today, leaving cervical neck, lower back, and hip flexors tight. Complete the routine in Train or mark done below:" }),
      onQuickLogStretch && /* @__PURE__ */ jsx3("button", { type: "button", onClick: onQuickLogStretch, className: "somatic-btn-primary", style: { fontSize: 12, minHeight: 36, width: "100%" }, children: "Mark 12-Step Stretch Done" })
    ] }),
    /* @__PURE__ */ jsx3(
      "div",
      {
        onPointerDown,
        onPointerMove,
        onPointerUp: onPointerEnd,
        onPointerCancel: onPointerEnd,
        style: {
          width: "100%",
          maxWidth: 280,
          touchAction: "pan-y",
          cursor: isDragging ? "grabbing" : "grab",
          userSelect: "none"
        },
        children: /* @__PURE__ */ jsx3(
          SomaticBodyMap,
          {
            angle,
            styleMode,
            dark,
            anthropometrics: {
              weightKg: effectiveWeight,
              waistCm: effectiveWaist,
              chestCm,
              hipCm
            },
            showGoalGhost: showGhost,
            showUnworkedGaps,
            showVatFocus: showVat,
            muscleStatus,
            selectedMuscle,
            onSelectMuscle: (zone) => {
              if (wasDraggedRef.current) return;
              setSelectedMuscle((prev) => prev === zone ? null : zone);
            },
            alerts
          }
        )
      }
    ),
    /* @__PURE__ */ jsxs3("div", { style: { display: "flex", flexDirection: "column", alignItems: "center", marginTop: -8 }, children: [
      /* @__PURE__ */ jsxs3("svg", { viewBox: "0 0 120 26", style: { width: 120, height: 24 }, children: [
        /* @__PURE__ */ jsx3("ellipse", { cx: "60", cy: "14", rx: "46", ry: "9", fill: "none", stroke: "var(--s-border)", strokeWidth: "1.2", strokeDasharray: "3 2" }),
        /* @__PURE__ */ jsx3("circle", { cx: orbitX, cy: orbitY, r: "4", fill: "var(--s-sage)" })
      ] }),
      /* @__PURE__ */ jsxs3("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", marginTop: -2 }, children: [
        ANGLE_LABELS[angle],
        " ",
        !hasRotated ? "\xB7 \u2190 Drag body to rotate \u2192" : ""
      ] })
    ] }),
    selectedMuscle && /* @__PURE__ */ jsxs3(
      "div",
      {
        className: "somatic-pill",
        style: {
          marginTop: 8,
          padding: "6px 12px",
          borderColor: selectedState === "worked_today" ? "#4ade80" : selectedState === "unworked" ? "#d97706" : "var(--s-border)"
        },
        children: [
          /* @__PURE__ */ jsxs3("strong", { children: [
            MUSCLE_LABELS[selectedMuscle],
            ":"
          ] }),
          /* @__PURE__ */ jsx3("span", { children: selectedState === "worked_today" ? "Activated Today" : selectedState === "worked_week" ? "Worked This Week" : selectedState === "unworked" ? "Not Worked (7d Gap)" : "Baseline" })
        ]
      }
    ),
    /* @__PURE__ */ jsxs3("div", { className: "somatic-seg-4", style: { marginTop: 10 }, children: [
      /* @__PURE__ */ jsxs3("div", { style: { textAlign: "center", padding: "5px 4px", borderRadius: 10, background: "var(--s-bg)", border: "1px solid var(--s-border)" }, children: [
        /* @__PURE__ */ jsx3("div", { style: { fontSize: 9, color: "var(--s-muted)", textTransform: "uppercase" }, children: "Weight" }),
        /* @__PURE__ */ jsxs3("div", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 700 }, children: [
          effectiveWeight,
          " kg"
        ] })
      ] }),
      /* @__PURE__ */ jsxs3("div", { style: { textAlign: "center", padding: "5px 4px", borderRadius: 10, background: "var(--s-bg)", border: "1px solid var(--s-border)" }, children: [
        /* @__PURE__ */ jsx3("div", { style: { fontSize: 9, color: "var(--s-muted)", textTransform: "uppercase" }, children: "Waist" }),
        /* @__PURE__ */ jsxs3("div", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 700 }, children: [
          effectiveWaist,
          " cm"
        ] })
      ] }),
      /* @__PURE__ */ jsxs3("div", { style: { textAlign: "center", padding: "5px 4px", borderRadius: 10, background: "var(--s-bg)", border: "1px solid var(--s-border)" }, children: [
        /* @__PURE__ */ jsx3("div", { style: { fontSize: 9, color: "var(--s-muted)", textTransform: "uppercase" }, children: "WHtR" }),
        /* @__PURE__ */ jsx3("div", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 700 }, children: (effectiveWaist / 192).toFixed(3) })
      ] }),
      /* @__PURE__ */ jsxs3("div", { style: { textAlign: "center", padding: "5px 4px", borderRadius: 10, background: "var(--s-bg)", border: "1px solid var(--s-border)" }, children: [
        /* @__PURE__ */ jsx3("div", { style: { fontSize: 9, color: "var(--s-muted)", textTransform: "uppercase" }, children: "Est. BF" }),
        /* @__PURE__ */ jsxs3("div", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 700 }, children: [
          "~",
          navyBfPct,
          "%"
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsxs3("div", { style: { width: "100%", maxWidth: 260, marginTop: 10 }, children: [
      /* @__PURE__ */ jsxs3(
        "div",
        {
          className: "somatic-mono",
          style: {
            display: "flex",
            justifyContent: "space-between",
            fontSize: 11,
            color: "var(--s-muted)",
            marginBottom: 4
          },
          children: [
            /* @__PURE__ */ jsx3("span", { children: "Wk 0" }),
            /* @__PURE__ */ jsx3("span", { style: { color: "var(--s-sage)", fontWeight: 600 }, children: projWeek === 0 ? "Current" : `Projected Wk ${projWeek}` }),
            /* @__PURE__ */ jsx3("span", { children: "Wk 24" })
          ]
        }
      ),
      /* @__PURE__ */ jsx3(
        "input",
        {
          type: "range",
          min: 0,
          max: 24,
          value: projWeek,
          onChange: (e) => setProjWeek(Number(e.target.value)),
          style: { width: "100%", accentColor: "#4b6344" }
        }
      )
    ] })
  ] });
}

// src/components/CameraQuickSheet.tsx
import { useEffect as useEffect2, useMemo as useMemo2, useState as useState2 } from "react";

// src/types.ts
var APP_LAUNCH_DATE = "2026-11-22";
var BLUEPRINT_MEALS = [
  {
    id: "bp_core_plate",
    slot: "meal_2",
    title: "Core Blueprint \xB7 Eggs + Baby Tomatoes + Skin-On Oven Potatoes + Lidl Hummus",
    subtitle: "2 Whole Eggs (120g) + Baby Tomatoes (150g) + Oven Baby Potatoes w/ Skin (250g) + Lidl Hummus Cl\xE1sico (80g)",
    kcal: 711,
    protein_g: 27,
    carbs_g: 64.4,
    fat_g: 38,
    sfa_g: 6.48,
    fiber_g: 10.9,
    soluble_fiber_g: 4.6,
    epa_dha_mg: 44,
    items: [
      { food_id: "eggs_whole_cooked", name: "Whole Eggs (2)", grams: 120 },
      { food_id: "baby_tomatoes", name: "Baby Tomatoes", grams: 150 },
      { food_id: "potato_oven_190c", name: "Oven Baby Potatoes", grams: 250 },
      { food_id: "lidl_hummus_clasico", name: "Lidl Hummus Cl\xE1sico", grams: 80 }
    ],
    micronutrients: {
      magnesium_mg: 148.1,
      potassium_mg: 2012,
      iron_mg: 5.76,
      zinc_mg: 3.67,
      folate_mcg: 183,
      vitamin_b12_mcg: 1.33,
      choline_mg: 421.5,
      vitamin_c_mg: 56,
      vitamin_d_mcg: 2.64,
      calcium_mg: 138,
      selenium_mcg: 41.6
    }
  },
  {
    id: "bp_core_plate_4eggs",
    slot: "meal_2",
    title: "Core Blueprint (4 Eggs) \xB7 4 Eggs + Baby Tomatoes + Skin-On Oven Potatoes + Lidl Hummus",
    subtitle: "4 Whole Eggs (240g) + Baby Tomatoes (150g) + Oven Baby Potatoes w/ Skin (250g) + Lidl Hummus Cl\xE1sico (60g)",
    kcal: 829,
    protein_g: 41.1,
    carbs_g: 62.8,
    fat_g: 44.9,
    sfa_g: 9.82,
    fiber_g: 10.1,
    soluble_fiber_g: 4.2,
    epa_dha_mg: 88,
    items: [
      { food_id: "eggs_whole_cooked", name: "Whole Eggs (4)", grams: 240 },
      { food_id: "baby_tomatoes", name: "Baby Tomatoes", grams: 150 },
      { food_id: "potato_oven_190c", name: "Oven Baby Potatoes", grams: 250 },
      { food_id: "lidl_hummus_clasico", name: "Lidl Hummus Cl\xE1sico", grams: 60 }
    ],
    micronutrients: {
      magnesium_mg: 148,
      potassium_mg: 2145,
      iron_mg: 7.42,
      zinc_mg: 4.94,
      folate_mcg: 225,
      vitamin_b12_mcg: 2.66,
      choline_mg: 774.5,
      vitamin_c_mg: 56,
      vitamin_d_mcg: 5.28,
      calcium_mg: 196,
      selenium_mcg: 78.6
    }
  }
];
var MONTH_NAMES = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December"
];
function formatDisplayDate(isoDate) {
  const parts = String(isoDate || "").split("-");
  if (parts.length !== 3) return isoDate;
  const year = parts[0];
  const monthIdx = Number(parts[1]) - 1;
  const day = Number(parts[2]);
  if (!Number.isFinite(day) || monthIdx < 0 || monthIdx > 11) return isoDate;
  return `${String(day).padStart(2, "0")} ${MONTH_NAMES[monthIdx]} ${year}`;
}

// src/nutritionDb.ts
var FOOD_DATABASE = [
  {
    id: "potato_oven_190c",
    name: "Oven-Baked Baby Potatoes (190\xB0C Fan w/ EVOO)",
    category: "grains_tubers",
    default_grams: 250,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 112,
    protein_g: 2.1,
    carbs_g: 19.5,
    fat_g: 2.8,
    sfa_g: 0.4,
    fiber_g: 2.4,
    soluble_fiber_g: 1.1,
    epa_dha_mg: 0,
    magnesium_mg: 28,
    potassium_mg: 535,
    iron_mg: 0.9,
    zinc_mg: 0.35,
    folate_mcg: 20,
    vitamin_b12_mcg: 0,
    choline_mg: 14.5,
    vitamin_c_mg: 14,
    vitamin_d_mcg: 0,
    calcium_mg: 14,
    selenium_mcg: 0.4
  },
  {
    id: "quinoa_cooked",
    name: "Quinoa, Cooked",
    category: "grains_tubers",
    default_grams: 200,
    supports_cooked_dry: true,
    dry_multiplier: 3.06,
    pair_id: "quinoa_dry",
    kcal: 120,
    protein_g: 4.4,
    carbs_g: 21.3,
    fat_g: 1.9,
    sfa_g: 0.25,
    fiber_g: 2.8,
    soluble_fiber_g: 1.1,
    epa_dha_mg: 0,
    magnesium_mg: 64,
    potassium_mg: 172,
    iron_mg: 1.5,
    zinc_mg: 1.1,
    folate_mcg: 42,
    vitamin_b12_mcg: 0,
    choline_mg: 23,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 17,
    selenium_mcg: 2.8
  },
  {
    id: "quinoa_dry",
    name: "Quinoa, Uncooked (Dry)",
    category: "grains_tubers",
    default_grams: 65,
    supports_cooked_dry: true,
    dry_multiplier: 3.06,
    pair_id: "quinoa_cooked",
    kcal: 368,
    protein_g: 14.1,
    carbs_g: 64.2,
    fat_g: 6.1,
    sfa_g: 0.7,
    fiber_g: 7,
    soluble_fiber_g: 2.8,
    epa_dha_mg: 0,
    magnesium_mg: 197,
    potassium_mg: 563,
    iron_mg: 4.6,
    zinc_mg: 3.1,
    folate_mcg: 184,
    vitamin_b12_mcg: 0,
    choline_mg: 70,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 47,
    selenium_mcg: 8.5
  },
  {
    id: "steel_cut_oats_cooked",
    name: "Steel-Cut Oats, Cooked (Water)",
    category: "grains_tubers",
    default_grams: 240,
    supports_cooked_dry: true,
    dry_multiplier: 3.06,
    pair_id: "steel_cut_oats_dry",
    kcal: 71,
    protein_g: 2.5,
    carbs_g: 12,
    fat_g: 1.5,
    sfa_g: 0.25,
    fiber_g: 1.7,
    soluble_fiber_g: 0.85,
    epa_dha_mg: 0,
    magnesium_mg: 27,
    potassium_mg: 70,
    iron_mg: 0.9,
    zinc_mg: 1,
    folate_mcg: 6,
    vitamin_b12_mcg: 0,
    choline_mg: 7.4,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 9,
    selenium_mcg: 5.4
  },
  {
    id: "steel_cut_oats_dry",
    name: "Steel-Cut Oats, Dry",
    category: "grains_tubers",
    default_grams: 80,
    supports_cooked_dry: true,
    dry_multiplier: 3.06,
    pair_id: "steel_cut_oats_cooked",
    kcal: 379,
    protein_g: 13.2,
    carbs_g: 67.7,
    fat_g: 6.5,
    sfa_g: 1.1,
    fiber_g: 10.1,
    soluble_fiber_g: 5,
    epa_dha_mg: 0,
    magnesium_mg: 138,
    potassium_mg: 362,
    iron_mg: 4.3,
    zinc_mg: 3.6,
    folate_mcg: 32,
    vitamin_b12_mcg: 0,
    choline_mg: 40.4,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 52,
    selenium_mcg: 28.9
  },
  {
    id: "brown_rice_cooked",
    name: "Brown Rice, Cooked",
    category: "grains_tubers",
    default_grams: 195,
    supports_cooked_dry: true,
    dry_multiplier: 3.06,
    pair_id: "brown_rice_dry",
    kcal: 123,
    protein_g: 2.7,
    carbs_g: 25.6,
    fat_g: 1,
    sfa_g: 0.2,
    fiber_g: 1.6,
    soluble_fiber_g: 0.3,
    epa_dha_mg: 0,
    magnesium_mg: 39,
    potassium_mg: 86,
    iron_mg: 0.56,
    zinc_mg: 0.71,
    folate_mcg: 9,
    vitamin_b12_mcg: 0,
    choline_mg: 9.2,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 3,
    selenium_mcg: 5.8
  },
  {
    id: "brown_rice_dry",
    name: "Brown Rice, Dry",
    category: "grains_tubers",
    default_grams: 65,
    supports_cooked_dry: true,
    dry_multiplier: 3.06,
    pair_id: "brown_rice_cooked",
    kcal: 367,
    protein_g: 7.5,
    carbs_g: 76.2,
    fat_g: 3.2,
    sfa_g: 0.64,
    fiber_g: 3.6,
    soluble_fiber_g: 0.7,
    epa_dha_mg: 0,
    magnesium_mg: 116,
    potassium_mg: 250,
    iron_mg: 1.3,
    zinc_mg: 2.1,
    folate_mcg: 23,
    vitamin_b12_mcg: 0,
    choline_mg: 28,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 9,
    selenium_mcg: 17.5
  },
  {
    id: "salmon_wild_cooked",
    name: "Wild Salmon, Baked",
    category: "proteins",
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 182,
    protein_g: 25.4,
    carbs_g: 0,
    fat_g: 8.1,
    sfa_g: 1.26,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 1840,
    magnesium_mg: 37,
    potassium_mg: 628,
    iron_mg: 1.03,
    zinc_mg: 0.82,
    folate_mcg: 29,
    vitamin_b12_mcg: 3.05,
    choline_mg: 94,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 13.1,
    calcium_mg: 15,
    selenium_mcg: 46.8
  },
  {
    id: "chicken_breast_grilled",
    name: "Chicken Breast, Skinless, Grilled",
    category: "proteins",
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 165,
    protein_g: 31,
    carbs_g: 0,
    fat_g: 3.6,
    sfa_g: 1,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 30,
    magnesium_mg: 29,
    potassium_mg: 256,
    iron_mg: 1.04,
    zinc_mg: 1,
    folate_mcg: 4,
    vitamin_b12_mcg: 0.34,
    choline_mg: 85.3,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0.1,
    calcium_mg: 15,
    selenium_mcg: 27.6
  },
  {
    id: "atlantic_cod_cooked",
    name: "Atlantic Cod, Baked",
    category: "proteins",
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 105,
    protein_g: 22.8,
    carbs_g: 0,
    fat_g: 0.86,
    sfa_g: 0.17,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 158,
    magnesium_mg: 42,
    potassium_mg: 244,
    iron_mg: 0.49,
    zinc_mg: 0.58,
    folate_mcg: 8,
    vitamin_b12_mcg: 1.05,
    choline_mg: 83.6,
    vitamin_c_mg: 1,
    vitamin_d_mcg: 1.2,
    calcium_mg: 14,
    selenium_mcg: 37.6
  },
  {
    id: "eggs_whole_cooked",
    name: "Whole Eggs, Boiled/Poached",
    category: "proteins",
    default_grams: 120,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 155,
    protein_g: 12.6,
    carbs_g: 1.1,
    fat_g: 10.6,
    sfa_g: 3.27,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 37,
    magnesium_mg: 10,
    potassium_mg: 126,
    iron_mg: 1.19,
    zinc_mg: 1.05,
    folate_mcg: 44,
    vitamin_b12_mcg: 1.11,
    choline_mg: 294,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 2.2,
    calcium_mg: 50,
    selenium_mcg: 30.8
  },
  {
    id: "egg_whites_cooked",
    name: "Egg Whites, Cooked",
    category: "proteins",
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 52,
    protein_g: 10.9,
    carbs_g: 0.7,
    fat_g: 0.17,
    sfa_g: 0,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 0,
    magnesium_mg: 11,
    potassium_mg: 163,
    iron_mg: 0.08,
    zinc_mg: 0.03,
    folate_mcg: 4,
    vitamin_b12_mcg: 0.09,
    choline_mg: 1.1,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 7,
    selenium_mcg: 20
  },
  {
    id: "greek_yogurt_0pct",
    name: "0% Fat Greek Yogurt",
    category: "proteins",
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 59,
    protein_g: 10.2,
    carbs_g: 3.6,
    fat_g: 0.39,
    sfa_g: 0.12,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 0,
    magnesium_mg: 11,
    potassium_mg: 141,
    iron_mg: 0.07,
    zinc_mg: 0.52,
    folate_mcg: 7,
    vitamin_b12_mcg: 0.75,
    choline_mg: 15.1,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 110,
    selenium_mcg: 9.7
  },
  {
    id: "cottage_cheese_lowfat",
    name: "Low-Fat Cottage Cheese (1%)",
    category: "proteins",
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 72,
    protein_g: 12.4,
    carbs_g: 2.7,
    fat_g: 1,
    sfa_g: 0.65,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 0,
    magnesium_mg: 5,
    potassium_mg: 86,
    iron_mg: 0.14,
    zinc_mg: 0.38,
    folate_mcg: 12,
    vitamin_b12_mcg: 0.63,
    choline_mg: 18.4,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 61,
    selenium_mcg: 9
  },
  {
    id: "lidl_hummus_clasico",
    name: "Lidl Chef Select Hummus Cl\xE1sico con Ajo",
    category: "legumes_dips",
    default_grams: 80,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 273,
    protein_g: 5.2,
    carbs_g: 11.8,
    fat_g: 22.5,
    sfa_g: 1.9,
    fiber_g: 3.9,
    soluble_fiber_g: 1.5,
    epa_dha_mg: 0,
    magnesium_mg: 62,
    potassium_mg: 210,
    iron_mg: 2.1,
    zinc_mg: 1.6,
    folate_mcg: 72,
    vitamin_b12_mcg: 0,
    choline_mg: 28,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 35,
    selenium_mcg: 4.5
  },
  {
    id: "milbona_skyr_natural",
    name: "Milbona Skyr Natural (Lidl, 150g pot = 16.5g P)",
    category: "proteins",
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 62,
    protein_g: 11,
    carbs_g: 4,
    fat_g: 0.2,
    sfa_g: 0.1,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 0,
    magnesium_mg: 11,
    potassium_mg: 140,
    iron_mg: 0.08,
    zinc_mg: 0.5,
    folate_mcg: 7,
    vitamin_b12_mcg: 0.75,
    choline_mg: 15,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 110,
    selenium_mcg: 9.5
  },
  {
    id: "wellmix_clear_whey_peach",
    name: "WellMix Clear Whey Ice Tea Peach (30g = 24g P)",
    category: "supplements",
    default_grams: 30,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 347,
    protein_g: 81,
    carbs_g: 3.4,
    fat_g: 0.1,
    sfa_g: 0.1,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 0,
    magnesium_mg: 55,
    potassium_mg: 420,
    iron_mg: 0.7,
    zinc_mg: 1.1,
    folate_mcg: 8,
    vitamin_b12_mcg: 1.4,
    choline_mg: 65,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 380,
    selenium_mcg: 24
  },
  {
    id: "altapharma_omega3_algenoel",
    name: "Altapharma Omega-3 Algen\xF6l 500 (1 cap = 0.67g / 255mg EPA+DHA)",
    category: "supplements",
    default_grams: 0.67,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 774,
    protein_g: 0,
    carbs_g: 23,
    fat_g: 72,
    sfa_g: 17,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 38060,
    magnesium_mg: 0,
    potassium_mg: 0,
    iron_mg: 0,
    zinc_mg: 0,
    folate_mcg: 0,
    vitamin_b12_mcg: 0,
    choline_mg: 0,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 0,
    selenium_mcg: 0
  },
  {
    id: "black_beans_cooked",
    name: "Black Beans, Cooked",
    category: "legumes_dips",
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 2.5,
    kcal: 132,
    protein_g: 8.9,
    carbs_g: 23.7,
    fat_g: 0.54,
    sfa_g: 0.14,
    fiber_g: 8.7,
    soluble_fiber_g: 2.4,
    epa_dha_mg: 0,
    magnesium_mg: 70,
    potassium_mg: 355,
    iron_mg: 2.1,
    zinc_mg: 1.12,
    folate_mcg: 149,
    vitamin_b12_mcg: 0,
    choline_mg: 32.6,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 27,
    selenium_mcg: 1.2
  },
  {
    id: "lentils_cooked",
    name: "Lentils, Cooked",
    category: "legumes_dips",
    default_grams: 180,
    supports_cooked_dry: false,
    dry_multiplier: 2.8,
    kcal: 116,
    protein_g: 9,
    carbs_g: 20.1,
    fat_g: 0.38,
    sfa_g: 0.05,
    fiber_g: 7.9,
    soluble_fiber_g: 1.2,
    epa_dha_mg: 0,
    magnesium_mg: 36,
    potassium_mg: 369,
    iron_mg: 3.33,
    zinc_mg: 1.27,
    folate_mcg: 181,
    vitamin_b12_mcg: 0,
    choline_mg: 32.7,
    vitamin_c_mg: 1.5,
    vitamin_d_mcg: 0,
    calcium_mg: 19,
    selenium_mcg: 2.8
  },
  {
    id: "chickpeas_cooked",
    name: "Chickpeas (Garbanzos), Cooked",
    category: "legumes_dips",
    default_grams: 160,
    supports_cooked_dry: false,
    dry_multiplier: 2.5,
    kcal: 164,
    protein_g: 8.9,
    carbs_g: 27.4,
    fat_g: 2.59,
    sfa_g: 0.27,
    fiber_g: 7.6,
    soluble_fiber_g: 2.3,
    epa_dha_mg: 0,
    magnesium_mg: 48,
    potassium_mg: 291,
    iron_mg: 2.89,
    zinc_mg: 1.53,
    folate_mcg: 172,
    vitamin_b12_mcg: 0,
    choline_mg: 42.8,
    vitamin_c_mg: 1.3,
    vitamin_d_mcg: 0,
    calcium_mg: 49,
    selenium_mcg: 3.7
  },
  {
    id: "baby_tomatoes",
    name: "Baby / Cherry Tomatoes, Raw",
    category: "vegetables",
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 18,
    protein_g: 0.9,
    carbs_g: 3.9,
    fat_g: 0.2,
    sfa_g: 0.03,
    fiber_g: 1.2,
    soluble_fiber_g: 0.4,
    epa_dha_mg: 0,
    magnesium_mg: 11,
    potassium_mg: 237,
    iron_mg: 0.27,
    zinc_mg: 0.17,
    folate_mcg: 15,
    vitamin_b12_mcg: 0,
    choline_mg: 6.7,
    vitamin_c_mg: 14,
    vitamin_d_mcg: 0,
    calcium_mg: 10,
    selenium_mcg: 0
  },
  {
    id: "broccoli_steamed",
    name: "Broccoli, Steamed",
    category: "vegetables",
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 35,
    protein_g: 2.4,
    carbs_g: 7.2,
    fat_g: 0.41,
    sfa_g: 0.08,
    fiber_g: 3.3,
    soluble_fiber_g: 1.3,
    epa_dha_mg: 0,
    magnesium_mg: 21,
    potassium_mg: 293,
    iron_mg: 0.67,
    zinc_mg: 0.45,
    folate_mcg: 108,
    vitamin_b12_mcg: 0,
    choline_mg: 40.1,
    vitamin_c_mg: 64.9,
    vitamin_d_mcg: 0,
    calcium_mg: 40,
    selenium_mcg: 1.6
  },
  {
    id: "brussels_sprouts_roasted",
    name: "Brussels Sprouts, Roasted",
    category: "vegetables",
    default_grams: 180,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 45,
    protein_g: 3.4,
    carbs_g: 9,
    fat_g: 0.5,
    sfa_g: 0.1,
    fiber_g: 3.8,
    soluble_fiber_g: 1.9,
    epa_dha_mg: 0,
    magnesium_mg: 23,
    potassium_mg: 389,
    iron_mg: 1.4,
    zinc_mg: 0.42,
    folate_mcg: 61,
    vitamin_b12_mcg: 0,
    choline_mg: 40.6,
    vitamin_c_mg: 62,
    vitamin_d_mcg: 0,
    calcium_mg: 42,
    selenium_mcg: 1.6
  },
  {
    id: "spinach_cooked",
    name: "Spinach, Steamed",
    category: "vegetables",
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 23,
    protein_g: 3,
    carbs_g: 3.8,
    fat_g: 0.26,
    sfa_g: 0.04,
    fiber_g: 2.4,
    soluble_fiber_g: 0.7,
    epa_dha_mg: 0,
    magnesium_mg: 87,
    potassium_mg: 466,
    iron_mg: 3.57,
    zinc_mg: 0.76,
    folate_mcg: 146,
    vitamin_b12_mcg: 0,
    choline_mg: 19.7,
    vitamin_c_mg: 9.8,
    vitamin_d_mcg: 0,
    calcium_mg: 136,
    selenium_mcg: 1.5
  },
  {
    id: "avocado_raw",
    name: "Avocado (Hass), Raw",
    category: "vegetables",
    default_grams: 80,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 160,
    protein_g: 2,
    carbs_g: 8.5,
    fat_g: 14.7,
    sfa_g: 2.13,
    fiber_g: 6.7,
    soluble_fiber_g: 2,
    epa_dha_mg: 0,
    magnesium_mg: 29,
    potassium_mg: 485,
    iron_mg: 0.55,
    zinc_mg: 0.64,
    folate_mcg: 81,
    vitamin_b12_mcg: 0,
    choline_mg: 14.2,
    vitamin_c_mg: 10,
    vitamin_d_mcg: 0,
    calcium_mg: 12,
    selenium_mcg: 0.4
  },
  {
    id: "evoo",
    name: "Extra-Virgin Olive Oil (Spain)",
    category: "fats_seeds",
    default_grams: 10,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 884,
    protein_g: 0,
    carbs_g: 0,
    fat_g: 100,
    sfa_g: 13.8,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 0,
    magnesium_mg: 0,
    potassium_mg: 1,
    iron_mg: 0.56,
    zinc_mg: 0,
    folate_mcg: 0,
    vitamin_b12_mcg: 0,
    choline_mg: 0.3,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 1,
    selenium_mcg: 0
  },
  {
    id: "walnuts_raw",
    name: "Walnuts, Raw",
    category: "fats_seeds",
    default_grams: 30,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 654,
    protein_g: 15.2,
    carbs_g: 13.7,
    fat_g: 65.2,
    sfa_g: 6.13,
    fiber_g: 6.7,
    soluble_fiber_g: 1.1,
    epa_dha_mg: 0,
    magnesium_mg: 158,
    potassium_mg: 441,
    iron_mg: 2.91,
    zinc_mg: 3.09,
    folate_mcg: 98,
    vitamin_b12_mcg: 0,
    choline_mg: 39.2,
    vitamin_c_mg: 1.3,
    vitamin_d_mcg: 0,
    calcium_mg: 98,
    selenium_mcg: 4.9
  },
  {
    id: "psyllium_husk",
    name: "Psyllium Husk Powder",
    category: "supplements",
    default_grams: 10,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 180,
    protein_g: 2,
    carbs_g: 88,
    fat_g: 0,
    sfa_g: 0,
    fiber_g: 80,
    soluble_fiber_g: 70,
    epa_dha_mg: 0,
    magnesium_mg: 12,
    potassium_mg: 780,
    iron_mg: 18,
    zinc_mg: 0.5,
    folate_mcg: 0,
    vitamin_b12_mcg: 0,
    choline_mg: 0,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 160,
    selenium_mcg: 0
  },
  {
    id: "whey_protein_isolate",
    name: "Whey Protein Isolate",
    category: "supplements",
    default_grams: 40,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 372,
    protein_g: 88,
    carbs_g: 2.5,
    fat_g: 1,
    sfa_g: 0.5,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 0,
    magnesium_mg: 60,
    potassium_mg: 450,
    iron_mg: 0.8,
    zinc_mg: 1.2,
    folate_mcg: 10,
    vitamin_b12_mcg: 1.5,
    choline_mg: 70,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 400,
    selenium_mcg: 25
  },
  {
    id: "fish_oil_epa_dha",
    name: "Concentrated EPA/DHA Fish Oil (60% rTG)",
    category: "supplements",
    default_grams: 3.4,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 900,
    protein_g: 0,
    carbs_g: 0,
    fat_g: 100,
    sfa_g: 6,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 6e4,
    magnesium_mg: 0,
    potassium_mg: 0,
    iron_mg: 0,
    zinc_mg: 0,
    folate_mcg: 0,
    vitamin_b12_mcg: 0,
    choline_mg: 0,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 0,
    selenium_mcg: 0
  },
  {
    id: "mackerel_fillet_cooked",
    name: "Mackerel / Caballa Fillet (Grilled / Canned)",
    category: "proteins",
    default_grams: 120,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 205,
    protein_g: 19.3,
    carbs_g: 0,
    fat_g: 13.9,
    sfa_g: 3.3,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 2200,
    magnesium_mg: 76,
    potassium_mg: 314,
    iron_mg: 1.6,
    zinc_mg: 0.6,
    folate_mcg: 1,
    vitamin_b12_mcg: 8.7,
    choline_mg: 75,
    vitamin_c_mg: 0.4,
    vitamin_d_mcg: 16.1,
    calcium_mg: 12,
    selenium_mcg: 44.1
  },
  {
    id: "tuna_canned_natural",
    name: "Canned Tuna / At\xFAn al Natural",
    category: "proteins",
    default_grams: 112,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 116,
    protein_g: 25.5,
    carbs_g: 0,
    fat_g: 0.8,
    sfa_g: 0.2,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 240,
    magnesium_mg: 30,
    potassium_mg: 237,
    iron_mg: 1.5,
    zinc_mg: 0.8,
    folate_mcg: 4,
    vitamin_b12_mcg: 2.9,
    choline_mg: 29,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 1.7,
    calcium_mg: 11,
    selenium_mcg: 80.4
  },
  {
    id: "pumpkin_seeds",
    name: "Pumpkin Seeds / Pipas de Calabaza",
    category: "fats_seeds",
    default_grams: 30,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 559,
    protein_g: 30.2,
    carbs_g: 10.7,
    fat_g: 49,
    sfa_g: 8.7,
    fiber_g: 6,
    soluble_fiber_g: 1.2,
    epa_dha_mg: 0,
    magnesium_mg: 592,
    potassium_mg: 809,
    iron_mg: 8.8,
    zinc_mg: 7.8,
    folate_mcg: 58,
    vitamin_b12_mcg: 0,
    choline_mg: 63,
    vitamin_c_mg: 1.9,
    vitamin_d_mcg: 0,
    calcium_mg: 46,
    selenium_mcg: 9.4
  },
  {
    id: "sunflower_seeds",
    name: "Sunflower Seeds / Pipas de Girasol",
    category: "fats_seeds",
    default_grams: 30,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 584,
    protein_g: 20.8,
    carbs_g: 20,
    fat_g: 51.5,
    sfa_g: 4.5,
    fiber_g: 8.6,
    soluble_fiber_g: 2,
    epa_dha_mg: 0,
    magnesium_mg: 325,
    potassium_mg: 645,
    iron_mg: 5.2,
    zinc_mg: 5,
    folate_mcg: 227,
    vitamin_b12_mcg: 0,
    choline_mg: 55,
    vitamin_c_mg: 1.4,
    vitamin_d_mcg: 0,
    calcium_mg: 78,
    selenium_mcg: 53
  },
  {
    id: "red_bell_pepper",
    name: "Red Bell Pepper / Pimiento Rojo (Raw)",
    category: "vegetables",
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 31,
    protein_g: 1,
    carbs_g: 6,
    fat_g: 0.3,
    sfa_g: 0.05,
    fiber_g: 2.1,
    soluble_fiber_g: 0.8,
    epa_dha_mg: 0,
    magnesium_mg: 12,
    potassium_mg: 211,
    iron_mg: 0.4,
    zinc_mg: 0.3,
    folate_mcg: 46,
    vitamin_b12_mcg: 0,
    choline_mg: 5.6,
    vitamin_c_mg: 127.7,
    vitamin_d_mcg: 0,
    calcium_mg: 7,
    selenium_mcg: 0.1
  },
  {
    id: "brazil_nuts",
    name: "Brazil Nuts / Nueces de Brasil (2 Nuts = 10g)",
    category: "fats_seeds",
    default_grams: 10,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 659,
    protein_g: 14.3,
    carbs_g: 11.7,
    fat_g: 67.1,
    sfa_g: 16.1,
    fiber_g: 7.5,
    soluble_fiber_g: 1.5,
    epa_dha_mg: 0,
    magnesium_mg: 376,
    potassium_mg: 659,
    iron_mg: 2.4,
    zinc_mg: 4.1,
    folate_mcg: 22,
    vitamin_b12_mcg: 0,
    choline_mg: 28.8,
    vitamin_c_mg: 0.7,
    vitamin_d_mcg: 0,
    calcium_mg: 160,
    selenium_mcg: 1917
  },
  {
    id: "kefir_natural",
    name: "Natural Kefir / Bebida K\xE9fir (Mercadona / Lidl)",
    category: "proteins",
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 44,
    protein_g: 3.4,
    carbs_g: 4.5,
    fat_g: 1.2,
    sfa_g: 0.8,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 0,
    magnesium_mg: 12,
    potassium_mg: 150,
    iron_mg: 0.1,
    zinc_mg: 0.4,
    folate_mcg: 12,
    vitamin_b12_mcg: 0.4,
    choline_mg: 15,
    vitamin_c_mg: 0.5,
    vitamin_d_mcg: 0,
    calcium_mg: 120,
    selenium_mcg: 3
  },
  {
    id: "tofu_firm",
    name: "Firm Tofu (Calcium-Set / Mercadona)",
    category: "proteins",
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 144,
    protein_g: 15.8,
    carbs_g: 2.8,
    fat_g: 8.7,
    sfa_g: 1.3,
    fiber_g: 2.3,
    soluble_fiber_g: 0.7,
    epa_dha_mg: 0,
    magnesium_mg: 58,
    potassium_mg: 237,
    iron_mg: 2.7,
    zinc_mg: 1.6,
    folate_mcg: 29,
    vitamin_b12_mcg: 0,
    choline_mg: 34,
    vitamin_c_mg: 0.2,
    vitamin_d_mcg: 0,
    calcium_mg: 350,
    selenium_mcg: 17.4
  },
  {
    id: "dark_chocolate_85",
    name: "Dark Chocolate 85% Cocoa (Mercadona / Lindt)",
    category: "fats_seeds",
    default_grams: 20,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 598,
    protein_g: 7.8,
    carbs_g: 22,
    fat_g: 48,
    sfa_g: 28,
    fiber_g: 11,
    soluble_fiber_g: 2.2,
    epa_dha_mg: 0,
    magnesium_mg: 228,
    potassium_mg: 715,
    iron_mg: 11.9,
    zinc_mg: 3.3,
    folate_mcg: 11,
    vitamin_b12_mcg: 0,
    choline_mg: 12,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 73,
    selenium_mcg: 6.8
  },
  {
    id: "vitamin_d3_2000iu",
    name: "Vitamin D3 2,000 IU Softgel / Drop (1 Cap)",
    category: "supplements",
    default_grams: 0.25,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 200,
    protein_g: 0,
    carbs_g: 0,
    fat_g: 20,
    sfa_g: 4,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 0,
    magnesium_mg: 0,
    potassium_mg: 0,
    iron_mg: 0,
    zinc_mg: 0,
    folate_mcg: 0,
    vitamin_b12_mcg: 0,
    choline_mg: 0,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 2e4,
    calcium_mg: 0,
    selenium_mcg: 0
  }
];
function scaleFoodEntry(entry, grams) {
  const f = Math.max(0, grams) / 100;
  const round1 = (n) => Number((n * f).toFixed(1));
  const round2 = (n) => Number((n * f).toFixed(2));
  return {
    food_id: entry.id,
    name: entry.name,
    grams,
    cooked_state: entry.supports_cooked_dry ? entry.id.endsWith("_dry") ? "dry" : "cooked" : "na",
    kcal: Math.round(entry.kcal * f),
    protein_g: round1(entry.protein_g),
    carbs_g: round1(entry.carbs_g),
    fat_g: round1(entry.fat_g),
    sfa_g: round2(entry.sfa_g),
    fiber_g: round1(entry.fiber_g),
    soluble_fiber_g: round1(entry.soluble_fiber_g),
    epa_dha_mg: Math.round(entry.epa_dha_mg * f),
    magnesium_mg: round1(entry.magnesium_mg),
    potassium_mg: Math.round(entry.potassium_mg * f),
    iron_mg: round2(entry.iron_mg),
    zinc_mg: round2(entry.zinc_mg),
    folate_mcg: Math.round(entry.folate_mcg * f),
    vitamin_b12_mcg: round2(entry.vitamin_b12_mcg),
    choline_mg: round1(entry.choline_mg),
    vitamin_c_mg: round1(entry.vitamin_c_mg),
    vitamin_d_mcg: round2(entry.vitamin_d_mcg),
    calcium_mg: Math.round(entry.calcium_mg * f),
    selenium_mcg: round1(entry.selenium_mcg)
  };
}
var EXERCISE_CATALOG = [
  {
    id: "bench_press",
    name: "Barbell Bench Press",
    category: "rt",
    met: 5.4,
    default_min: 10,
    primary_muscles: ["chest", "front_delts", "triceps"],
    secondary_muscles: ["side_delts"]
  },
  {
    id: "single_arm_db_row",
    name: "Single-Arm Bench DB Row",
    category: "rt",
    met: 5,
    default_min: 8,
    primary_muscles: ["lats", "rhomboids", "biceps"],
    secondary_muscles: ["rear_delts", "forearms"]
  },
  {
    id: "db_rdl",
    name: "Dumbbell Romanian Deadlift (RDL)",
    category: "rt",
    met: 5.5,
    default_min: 8,
    primary_muscles: ["hamstrings", "glutes", "lower_back"],
    secondary_muscles: ["forearms", "traps"]
  },
  {
    id: "db_overhead_press",
    name: "Dumbbell Overhead Shoulder Press",
    category: "rt",
    met: 5,
    default_min: 7,
    primary_muscles: ["front_delts", "side_delts", "triceps"],
    secondary_muscles: ["traps", "tva_core"]
  },
  {
    id: "db_bicep_curl",
    name: "Strict Dumbbell Bicep Curl",
    category: "rt",
    met: 4.5,
    default_min: 6,
    primary_muscles: ["biceps", "forearms"],
    secondary_muscles: []
  },
  {
    id: "db_tricep_extension",
    name: "Overhead Dumbbell Tricep Extension",
    category: "rt",
    met: 4.5,
    default_min: 6,
    primary_muscles: ["triceps"],
    secondary_muscles: ["front_delts"]
  },
  {
    id: "bulgarian_split_squat",
    name: "Dumbbell Bulgarian Split Squat",
    category: "rt",
    met: 5.6,
    default_min: 9,
    primary_muscles: ["quads", "glutes"],
    secondary_muscles: ["hamstrings", "obliques", "calves"]
  },
  {
    id: "chest_supported_db_row",
    name: "Chest-Supported / Bent DB Row",
    category: "rt",
    met: 5,
    default_min: 7,
    primary_muscles: ["rhomboids", "lats", "rear_delts"],
    secondary_muscles: ["biceps", "traps", "forearms"]
  },
  {
    id: "db_bench_press",
    name: "Dumbbell Bench Press (1s Pause)",
    category: "rt",
    met: 5.2,
    default_min: 8,
    primary_muscles: ["chest", "front_delts", "triceps"],
    secondary_muscles: ["side_delts"]
  },
  {
    id: "db_lateral_raise",
    name: "Dumbbell Lateral Raises",
    category: "rt",
    met: 4.5,
    default_min: 6,
    primary_muscles: ["side_delts"],
    secondary_muscles: ["front_delts", "traps"]
  },
  {
    id: "db_hammer_curl",
    name: "Dumbbell Hammer Curl",
    category: "rt",
    met: 4.5,
    default_min: 6,
    primary_muscles: ["forearms", "biceps"],
    secondary_muscles: []
  },
  {
    id: "calf_raise",
    name: "Single-Leg Dumbbell Calf Raise",
    category: "rt",
    met: 4,
    default_min: 5,
    primary_muscles: ["calves", "tibialis"],
    secondary_muscles: []
  },
  {
    id: "db_goblet_squat",
    name: "Dumbbell Goblet Squat",
    category: "rt",
    met: 5.5,
    default_min: 8,
    primary_muscles: ["quads", "glutes"],
    secondary_muscles: ["tva_core", "abs_rectus"]
  },
  {
    id: "db_rear_delt_fly",
    name: "Dumbbell Rear-Delt Flyes",
    category: "rt",
    met: 4.5,
    default_min: 6,
    primary_muscles: ["rear_delts", "rhomboids"],
    secondary_muscles: ["traps"]
  },
  {
    id: "db_hip_thrust",
    name: "Bench Dumbbell Hip Thrust",
    category: "rt",
    met: 5,
    default_min: 7,
    primary_muscles: ["glutes", "hamstrings"],
    secondary_muscles: ["lower_back"]
  },
  {
    id: "weighted_plank",
    name: "Weighted Plank / Dead Bug",
    category: "core",
    met: 4,
    default_min: 5,
    primary_muscles: ["tva_core", "abs_rectus", "obliques"],
    secondary_muscles: ["front_delts"]
  },
  {
    id: "tva_vacuum",
    name: "TVA Isometric Stomach Vacuums",
    category: "core",
    met: 2.2,
    default_min: 8,
    primary_muscles: ["tva_core", "obliques"],
    secondary_muscles: ["abs_rectus"]
  },
  {
    id: "zone2_incline",
    name: "Zone 2 Brisk Walk / Commute",
    category: "cardio_sport",
    met: 4.8,
    default_min: 40,
    primary_muscles: ["calves", "glutes", "tibialis"],
    secondary_muscles: ["hamstrings", "quads"]
  },
  {
    id: "soccer_football",
    name: "Soccer / Football Match",
    category: "cardio_sport",
    met: 7,
    default_min: 60,
    primary_muscles: ["quads", "hamstrings", "calves", "glutes"],
    secondary_muscles: ["tibialis", "obliques", "tva_core"]
  },
  {
    id: "padel_tennis",
    name: "Padel / Tennis",
    category: "cardio_sport",
    met: 6,
    default_min: 60,
    primary_muscles: ["forearms", "side_delts", "calves", "quads"],
    secondary_muscles: ["obliques", "rear_delts", "glutes"]
  },
  {
    id: "swimming",
    name: "Lap Swimming",
    category: "cardio_sport",
    met: 6.5,
    default_min: 40,
    primary_muscles: ["lats", "front_delts", "triceps", "abs_rectus"],
    secondary_muscles: ["chest", "rear_delts", "quads", "calves"]
  }
];

// src/components/SomaticModal.tsx
import { useEffect, useRef as useRef2 } from "react";

// src/components/SomaticIcons.tsx
import { jsx as jsx4, jsxs as jsxs4 } from "react/jsx-runtime";
var base = (size = 18) => ({
  width: size,
  height: size,
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 1.75,
  strokeLinecap: "round",
  strokeLinejoin: "round"
});
function WaterDropIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M12 2.5C12 2.5 5.5 10.2 5.5 14.5a6.5 6.5 0 0 0 13 0C18.5 10.2 12 2.5 12 2.5Z" }),
    /* @__PURE__ */ jsx4("path", { d: "M9.5 15.2a2.8 2.8 0 0 0 2.5 2.3" })
  ] });
}
function PlateMealIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("circle", { cx: "12", cy: "12", r: "8.5" }),
    /* @__PURE__ */ jsx4("circle", { cx: "12", cy: "12", r: "4.5" }),
    /* @__PURE__ */ jsx4("path", { d: "M12 3.5v2M12 18.5v2" })
  ] });
}
function ScaleIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("rect", { x: "3.5", y: "6", width: "17", height: "14.5", rx: "3" }),
    /* @__PURE__ */ jsx4("circle", { cx: "12", cy: "13", r: "3.5" }),
    /* @__PURE__ */ jsx4("path", { d: "M12 13l1.8-1.8M7 6V4h10v2" })
  ] });
}
function TeaLeafIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M5 19c8 0 14-5.5 14-14-8.5 0-14 6-14 14Z" }),
    /* @__PURE__ */ jsx4("path", { d: "M5 19c4-4 7.5-7.5 11-11" })
  ] });
}
function CoffeeCupIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M4 9h12v5.5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5V9Z" }),
    /* @__PURE__ */ jsx4("path", { d: "M16 10.5h2a2.5 2.5 0 0 1 0 5h-2" }),
    /* @__PURE__ */ jsx4("path", { d: "M8 4.5v2M12 4.5v2" })
  ] });
}
function MoodLockedInIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("circle", { cx: "12", cy: "12", r: "8.5" }),
    /* @__PURE__ */ jsx4("circle", { cx: "12", cy: "12", r: "3.5" }),
    /* @__PURE__ */ jsx4("path", { d: "M12 2v3M12 19v3M2 12h3M19 12h3" })
  ] });
}
function MoodSteadyIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M4 14c2.5-3 5-3 7.5 0s5 3 8.5 0" }),
    /* @__PURE__ */ jsx4("path", { d: "M4 9.5c2.5-3 5-3 7.5 0s5 3 8.5 0" })
  ] });
}
function MoodNeutralIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("circle", { cx: "12", cy: "12", r: "8.5" }),
    /* @__PURE__ */ jsx4("path", { d: "M8.5 13.5h7M9.5 9.5h.01M14.5 9.5h.01" })
  ] });
}
function MoodStressedIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M3 12h3l2-5 3 10 3-8 2 3h5" }) });
}
function MoodOverwhelmedIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M5 17h14M6.5 13h11M8 9h8M10 5h4" }) });
}
function MoodHorribleIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M6.5 15a4.5 4.5 0 0 1-.4-8.9A5.5 5.5 0 0 1 17 7.5a3.8 3.8 0 0 1 .5 7.5H6.5Z" }),
    /* @__PURE__ */ jsx4("path", { d: "M9 18v2M12 18v2.5M15 18v2" })
  ] });
}
function MoodDepressedIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M15.5 5.5A7 7 0 1 0 19 16a6 6 0 0 1-3.5-10.5Z" }),
    /* @__PURE__ */ jsx4("path", { d: "M6 19.5h12" })
  ] });
}
function CloseIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M6 6l12 12M18 6L6 18" }) });
}
function ChevronLeftIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M15 6l-6 6 6 6" }) });
}
function ChevronRightIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M9 6l6 6-6 6" }) });
}
function CalendarIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("rect", { x: "3.5", y: "5", width: "17", height: "15.5", rx: "2.5" }),
    /* @__PURE__ */ jsx4("path", { d: "M3.5 9.5h17M8 3v3.5M16 3v3.5" })
  ] });
}
function CameraUploadIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M4 8.5A2.5 2.5 0 0 1 6.5 6H9l1.3-2h3.4L15 6h2.5A2.5 2.5 0 0 1 20 8.5v9A2.5 2.5 0 0 1 17.5 20h-11A2.5 2.5 0 0 1 4 17.5v-9Z" }),
    /* @__PURE__ */ jsx4("circle", { cx: "12", cy: "13", r: "3.2" })
  ] });
}
function StretchIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("circle", { cx: "12", cy: "5.5", r: "2" }),
    /* @__PURE__ */ jsx4("path", { d: "M5 10.5c3-2 11-2 14 0M12 8v7l-4 5M12 15l4 5" })
  ] });
}
function FootstepsIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M8.5 5c1.6 0 2.5 1.7 2.2 3.8-.3 2-1.2 3.2-2.4 3.2S6.5 10.6 6.5 8.6C6.5 6.4 7.2 5 8.5 5Z" }),
    /* @__PURE__ */ jsx4("path", { d: "M7.2 14h2.5l-.4 2.2a1.2 1.2 0 0 1-2.3 0L7.2 14Z" }),
    /* @__PURE__ */ jsx4("path", { d: "M15.5 9c1.6 0 2.5 1.7 2.2 3.8-.3 2-1.2 3.2-2.4 3.2s-1.8-1.4-1.8-3.4c0-2.2.7-3.6 2-3.6Z" }),
    /* @__PURE__ */ jsx4("path", { d: "M14.2 18h2.5l-.4 2.2a1.2 1.2 0 0 1-2.3 0L14.2 18Z" })
  ] });
}
function BodyNavIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M3 12h3.5l2.2-6 3.3 12 2.8-8 1.9 2H21" }) });
}
function TrainNavIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M6.5 7v10M17.5 7v10M3.5 9.5v5M20.5 9.5v5M6.5 12h11" }) });
}
function SignalsNavIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M5 19V11M12 19V5M19 19v-6" }) });
}
function MindNavIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M12 20s-7-4.5-7-10.2A4.3 4.3 0 0 1 12 6.8a4.3 4.3 0 0 1 7 3c0 5.7-7 10.2-7 10.2Z" }) });
}
function CheckIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M5 12.5l4.2 4.2L19 7" }) });
}
function MoonThemeIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M19 14.5A7.5 7.5 0 0 1 9.5 5a7 7 0 1 0 9.5 9.5Z" }) });
}
function SunThemeIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("circle", { cx: "12", cy: "12", r: "4.2" }),
    /* @__PURE__ */ jsx4("path", { d: "M12 2.5v2.2M12 19.3v2.2M4.8 4.8l1.6 1.6M17.6 17.6l1.6 1.6M2.5 12h2.2M19.3 12h2.2M4.8 19.2l1.6-1.6M17.6 6.4l1.6-1.6" })
  ] });
}
function TrashIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M4 7h16M9 7V4.5h6V7M6.5 7l1 13h9l1-13M10 11v6M14 11v6" }) });
}
function MicIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("rect", { x: "9", y: "3", width: "6", height: "11", rx: "3" }),
    /* @__PURE__ */ jsx4("path", { d: "M5 11a7 7 0 0 0 14 0M12 18v3M8.5 21h7" })
  ] });
}
function StopSquareIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("rect", { x: "6", y: "6", width: "12", height: "12", rx: "2", fill: "currentColor" }) });
}
function SparkleIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M12 3l2.2 6.2L20.5 12l-6.3 2.8L12 21l-2.2-6.2L3.5 12l6.3-2.8L12 3Z" }) });
}
function FlameIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M12 3c2.5 3 5 5.6 5 9.5a5 5 0 0 1-10 0c0-2.1 1-4.1 2.2-5.6 0 2 1 3 2.3 3C12 8 12 5 12 3Z" }) });
}
function ShieldIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M12 3l7 3v5.5c0 4.6-3 8.2-7 9.5-4-1.3-7-4.9-7-9.5V6l7-3Z" }) });
}
function BatteryLowIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("rect", { x: "3", y: "7", width: "16", height: "10", rx: "2" }),
    /* @__PURE__ */ jsx4("path", { d: "M21 10v4M7 10v4" })
  ] });
}
function CompassIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("circle", { cx: "12", cy: "12", r: "8.5" }),
    /* @__PURE__ */ jsx4("path", { d: "M15.5 8.5l-2 5-5 2 2-5 5-2Z" })
  ] });
}
function HeartBreakIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M12 20s-7-4.5-7-10.2A4.3 4.3 0 0 1 12 6.8a4.3 4.3 0 0 1 7 3c0 5.7-7 10.2-7 10.2Z" }),
    /* @__PURE__ */ jsx4("path", { d: "M12 7l-1.5 3.5L13 13l-1 4" })
  ] });
}
function RefreshIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M20 11a8 8 0 0 0-14.5-4.5M4 4v3.5h3.5M4 13a8 8 0 0 0 14.5 4.5M20 20v-3.5h-3.5" }) });
}
function AlertBellIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M18 15H6c1.2-1.4 2-3.3 2-5.5a4 4 0 0 1 8 0c0 2.2.8 4.1 2 5.5Z" }),
    /* @__PURE__ */ jsx4("path", { d: "M10 18.5a2 2 0 0 0 4 0" })
  ] });
}
function PlanNavIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("rect", { x: "4.5", y: "4", width: "15", height: "16.5", rx: "2.5" }),
    /* @__PURE__ */ jsx4("path", { d: "M8.5 9h7M8.5 13h7M8.5 17h4.5" })
  ] });
}
function PantryBoxIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M4 8l8-4 8 4v8l-8 4-8-4V8Z" }),
    /* @__PURE__ */ jsx4("path", { d: "M4 8l8 4 8-4M12 12v8" })
  ] });
}
function ShoppingBagIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M6 8h12l-1 12H7L6 8Z" }),
    /* @__PURE__ */ jsx4("path", { d: "M9 8V6a3 3 0 0 1 6 0v2" })
  ] });
}
function BellExportIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M12 4v9M8.5 7.5L12 4l3.5 3.5" }),
    /* @__PURE__ */ jsx4("path", { d: "M5 15v3.5A1.5 1.5 0 0 0 6.5 20h11a1.5 1.5 0 0 0 1.5-1.5V15" })
  ] });
}
function FlaskAuditIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M9 3h6M10 3v5.5L5.5 17a2 2 0 0 0 1.7 3h9.6a2 2 0 0 0 1.7-3L14 8.5V3" }),
    /* @__PURE__ */ jsx4("path", { d: "M7.5 14h9" })
  ] });
}
function PlusIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M12 5v14M5 12h14" }) });
}
function MinusIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("path", { d: "M5 12h14" }) });
}
function PlayIcon({ size }) {
  return /* @__PURE__ */ jsx4("svg", { ...base(size), children: /* @__PURE__ */ jsx4("polygon", { points: "7 5 19 12 7 19 7 5", fill: "currentColor" }) });
}
function PauseIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("rect", { x: "6.5", y: "5", width: "3.5", height: "14", rx: "1", fill: "currentColor" }),
    /* @__PURE__ */ jsx4("rect", { x: "14", y: "5", width: "3.5", height: "14", rx: "1", fill: "currentColor" })
  ] });
}
function TimerIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("circle", { cx: "12", cy: "13.5", r: "7.5" }),
    /* @__PURE__ */ jsx4("path", { d: "M12 13.5V9.5M9.5 3h5M18 7l1.5-1.5" })
  ] });
}
function TrophyIcon({ size }) {
  return /* @__PURE__ */ jsxs4("svg", { ...base(size), children: [
    /* @__PURE__ */ jsx4("path", { d: "M7 4h10v5.5a5 5 0 0 1-10 0V4Z" }),
    /* @__PURE__ */ jsx4("path", { d: "M7 6H4.5a1.5 1.5 0 0 0-1.5 1.5v1A3.5 3.5 0 0 0 6.5 12H7M17 6h2.5A1.5 1.5 0 0 1 21 7.5v1a3.5 3.5 0 0 1-3.5 3.5H17" }),
    /* @__PURE__ */ jsx4("path", { d: "M12 14.5V19M8.5 19.5h7" })
  ] });
}

// src/components/SomaticModal.tsx
import { jsx as jsx5, jsxs as jsxs5 } from "react/jsx-runtime";
function SomaticModal({
  open,
  onClose,
  title,
  eyebrow,
  maxWidth = 440,
  footer,
  children
}) {
  const dark = useSomaticDark();
  const backdropRef = useRef2(null);
  useEffect(() => {
    if (!open || typeof document === "undefined") return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const syncViewportBox = () => {
      const el = backdropRef.current;
      if (!el || typeof window === "undefined") return;
      el.style.top = "0px";
      el.style.left = "0px";
      const vv = window.visualViewport;
      const vw = vv ? vv.width : window.innerWidth;
      const vh = vv ? vv.height : window.innerHeight;
      const vTop = vv ? vv.offsetTop : 0;
      const vLeft = vv ? vv.offsetLeft : 0;
      const rect = el.getBoundingClientRect();
      if (Math.abs(rect.top - vTop) > 1 || Math.abs(rect.left - vLeft) > 1) {
        el.style.top = `${vTop - rect.top}px`;
        el.style.left = `${vLeft - rect.left}px`;
      }
      el.style.width = `${vw}px`;
      el.style.height = `${vh}px`;
    };
    syncViewportBox();
    window.addEventListener("resize", syncViewportBox);
    window.addEventListener("scroll", syncViewportBox, true);
    window.visualViewport?.addEventListener("resize", syncViewportBox);
    window.visualViewport?.addEventListener("scroll", syncViewportBox);
    const onKeyDown = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener("resize", syncViewportBox);
      window.removeEventListener("scroll", syncViewportBox, true);
      window.visualViewport?.removeEventListener("resize", syncViewportBox);
      window.visualViewport?.removeEventListener("scroll", syncViewportBox);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [open, onClose]);
  if (!open) return null;
  return /* @__PURE__ */ jsx5(
    "div",
    {
      ref: backdropRef,
      className: "somatic-portal-root somatic-modal-backdrop",
      style: getSomaticThemeVars(dark),
      onClick: onClose,
      role: "dialog",
      "aria-modal": "true",
      children: /* @__PURE__ */ jsxs5(
        "div",
        {
          className: "somatic-modal-sheet",
          style: { maxWidth },
          onClick: (e) => e.stopPropagation(),
          children: [
            /* @__PURE__ */ jsxs5("div", { className: "somatic-modal-header", children: [
              /* @__PURE__ */ jsxs5("div", { style: { minWidth: 0, flex: 1 }, children: [
                eyebrow && /* @__PURE__ */ jsx5(
                  "div",
                  {
                    className: "somatic-mono",
                    style: {
                      fontSize: 10,
                      textTransform: "uppercase",
                      letterSpacing: "0.06em",
                      color: "var(--s-sage)",
                      fontWeight: 700
                    },
                    children: eyebrow
                  }
                ),
                /* @__PURE__ */ jsx5(
                  "h3",
                  {
                    className: "somatic-serif",
                    style: { fontSize: 18, fontWeight: 600, margin: eyebrow ? "2px 0 0" : 0, lineHeight: 1.25 },
                    children: title
                  }
                )
              ] }),
              /* @__PURE__ */ jsx5(
                "button",
                {
                  type: "button",
                  onClick: onClose,
                  "aria-label": "Close modal",
                  className: "somatic-icon-btn",
                  children: /* @__PURE__ */ jsx5(CloseIcon, { size: 16 })
                }
              )
            ] }),
            /* @__PURE__ */ jsx5("div", { className: "somatic-modal-body", children }),
            footer && /* @__PURE__ */ jsx5("div", { className: "somatic-modal-footer", children: footer })
          ]
        }
      )
    }
  );
}

// src/components/CameraQuickSheet.tsx
import { Fragment as Fragment2, jsx as jsx6, jsxs as jsxs6 } from "react/jsx-runtime";
var CATEGORIES = [
  { id: "all", label: "All" },
  { id: "grains_tubers", label: "Tubers/Grains" },
  { id: "proteins", label: "Proteins" },
  { id: "legumes_dips", label: "Legumes/Dips" },
  { id: "vegetables", label: "Vegetables" },
  { id: "fats_seeds", label: "Fats/Seeds" },
  { id: "supplements", label: "Supps" }
];
var FRIDGE_QUICK_PICKS = [
  { id: "potato_oven_190c", label: "Baby Potatoes (190\xB0C)" },
  { id: "baby_tomatoes", label: "Baby Tomatoes" },
  { id: "lidl_hummus_clasico", label: "Lidl Hummus" },
  { id: "eggs_whole_cooked", label: "Whole Eggs" },
  { id: "milbona_skyr_natural", label: "Milbona Skyr" },
  { id: "wellmix_clear_whey_peach", label: "WellMix Clear Whey" },
  { id: "altapharma_omega3_algenoel", label: "Omega-3 Algen\xF6l" },
  { id: "quinoa_cooked", label: "Quinoa" }
];
function CameraQuickSheet({
  open,
  initialFoodId,
  initialTab = "manual",
  plannedMealsToday = [],
  onLogPlannedMeal,
  onClose,
  onLogWater,
  onLogFood,
  onUploadLabel,
  onAnalyzeVision
}) {
  const [tab, setTab] = useState2(initialTab);
  const [manualMode, setManualMode] = useState2("database");
  const [category, setCategory] = useState2("all");
  const [searchQuery, setSearchQuery] = useState2("");
  const [selectedFoodId, setSelectedFoodId] = useState2(initialFoodId || "potato_oven_190c");
  const [grams, setGrams] = useState2(250);
  const [visionMode, setVisionMode] = useState2("label");
  const [visionModalOpen, setVisionModalOpen] = useState2(false);
  const [visionBusy, setVisionBusy] = useState2(false);
  const [visionError, setVisionError] = useState2(null);
  const [visionResult, setVisionResult] = useState2(null);
  const [cookedDryChoice, setCookedDryChoice] = useState2("cooked");
  useEffect2(() => {
    if (!open) return;
    if (initialTab) setTab(initialTab);
    if (initialFoodId) {
      const entry = FOOD_DATABASE.find((f) => f.id === initialFoodId);
      if (entry) {
        setTab("manual");
        setManualMode("database");
        setCategory("all");
        setSearchQuery("");
        setSelectedFoodId(entry.id);
        setGrams(entry.default_grams);
      }
    }
  }, [open, initialFoodId, initialTab]);
  const [mealSlot, setMealSlot] = useState2("meal_2");
  const [plateItems, setPlateItems] = useState2([]);
  const [customName, setCustomName] = useState2("");
  const [customGrams, setCustomGrams] = useState2("100");
  const [customKcal, setCustomKcal] = useState2("");
  const [customProtein, setCustomProtein] = useState2("");
  const [customCarbs, setCustomCarbs] = useState2("");
  const [customFat, setCustomFat] = useState2("");
  const [customSfa, setCustomSfa] = useState2("");
  const [customNotes, setCustomNotes] = useState2("");
  const [labelPreview, setLabelPreview] = useState2("");
  const [labelMime, setLabelMime] = useState2("image/jpeg");
  const [labelFileName, setLabelFileName] = useState2("");
  const [uploadStatus, setUploadStatus] = useState2(null);
  const [busy, setBusy] = useState2(false);
  const filteredFoods = useMemo2(() => {
    const q = searchQuery.trim().toLowerCase();
    return FOOD_DATABASE.filter((f) => {
      if (category !== "all" && f.category !== category) return false;
      if (q && !f.name.toLowerCase().includes(q) && !f.id.includes(q)) return false;
      return true;
    });
  }, [category, searchQuery]);
  const selectedFood = useMemo2(() => {
    const exact = filteredFoods.find((f) => f.id === selectedFoodId);
    if (exact) return exact;
    return filteredFoods[0] ?? FOOD_DATABASE.find((f) => f.id === selectedFoodId) ?? FOOD_DATABASE[0];
  }, [filteredFoods, selectedFoodId]);
  const currentScaled = useMemo2(() => scaleFoodEntry(selectedFood, grams), [selectedFood, grams]);
  if (!open) return null;
  const nowHour = (/* @__PURE__ */ new Date()).getHours();
  const isAfterCaffeineCutoff = nowHour >= 14;
  const selectFood = (id, preserveFilters = false) => {
    setSelectedFoodId(id);
    const entry = FOOD_DATABASE.find((f) => f.id === id);
    if (entry) {
      setGrams(entry.default_grams);
      if (!preserveFilters) {
        if (category !== "all" && entry.category !== category) setCategory("all");
        if (searchQuery) setSearchQuery("");
      }
    }
  };
  const toggleCookedDry = (targetState) => {
    if (!selectedFood.pair_id) return;
    const isAlreadyDry = selectedFood.id.endsWith("_dry");
    if (targetState === "dry" && isAlreadyDry || targetState === "cooked" && !isAlreadyDry) return;
    setSelectedFoodId(selectedFood.pair_id);
  };
  const addCurrentToPlate = () => {
    if (grams <= 0) return;
    setPlateItems((prev) => [...prev, currentScaled]);
  };
  const removePlateItem = (idx) => {
    setPlateItems((prev) => prev.filter((_, i) => i !== idx));
  };
  const activeItems = plateItems.length > 0 ? plateItems : [currentScaled];
  const plateTotals = activeItems.reduce(
    (acc, it) => ({
      kcal: acc.kcal + it.kcal,
      protein_g: acc.protein_g + it.protein_g,
      carbs_g: acc.carbs_g + it.carbs_g,
      fat_g: acc.fat_g + it.fat_g,
      sfa_g: acc.sfa_g + it.sfa_g,
      fiber_g: acc.fiber_g + it.fiber_g,
      soluble_fiber_g: acc.soluble_fiber_g + it.soluble_fiber_g,
      epa_dha_mg: acc.epa_dha_mg + it.epa_dha_mg,
      magnesium_mg: acc.magnesium_mg + it.magnesium_mg,
      potassium_mg: acc.potassium_mg + it.potassium_mg,
      iron_mg: acc.iron_mg + it.iron_mg,
      zinc_mg: acc.zinc_mg + it.zinc_mg,
      folate_mcg: acc.folate_mcg + it.folate_mcg,
      vitamin_b12_mcg: acc.vitamin_b12_mcg + it.vitamin_b12_mcg,
      choline_mg: acc.choline_mg + it.choline_mg,
      vitamin_c_mg: acc.vitamin_c_mg + it.vitamin_c_mg,
      vitamin_d_mcg: acc.vitamin_d_mcg + it.vitamin_d_mcg,
      calcium_mg: acc.calcium_mg + it.calcium_mg,
      selenium_mcg: acc.selenium_mcg + it.selenium_mcg
    }),
    {
      kcal: 0,
      protein_g: 0,
      carbs_g: 0,
      fat_g: 0,
      sfa_g: 0,
      fiber_g: 0,
      soluble_fiber_g: 0,
      epa_dha_mg: 0,
      magnesium_mg: 0,
      potassium_mg: 0,
      iron_mg: 0,
      zinc_mg: 0,
      folate_mcg: 0,
      vitamin_b12_mcg: 0,
      choline_mg: 0,
      vitamin_c_mg: 0,
      vitamin_d_mcg: 0,
      calcium_mg: 0,
      selenium_mcg: 0
    }
  );
  const weightPresets = selectedFood.id === "altapharma_omega3_algenoel" ? [
    { label: "1 cap (0.67g)", value: 0.67 },
    { label: "2 caps (1.34g)", value: 1.34 },
    { label: "4 caps (2.68g)", value: 2.68 },
    { label: "8 caps (5.36g)", value: 5.36 }
  ] : selectedFood.id === "vitamin_d3_2000iu" ? [
    { label: "1 cap (0.25g)", value: 0.25 },
    { label: "2 caps (0.50g)", value: 0.5 }
  ] : selectedFood.id === "fish_oil_epa_dha" ? [
    { label: "1 cap (1.7g)", value: 1.7 },
    { label: "2 caps (3.4g)", value: 3.4 }
  ] : selectedFood.id === "brazil_nuts" ? [
    { label: "1 nut (5g)", value: 5 },
    { label: "2 nuts (10g)", value: 10 },
    { label: "3 nuts (15g)", value: 15 }
  ] : selectedFood.id === "wellmix_clear_whey_peach" || selectedFood.id === "whey_protein_isolate" ? [
    { label: "1 scoop (30g)", value: 30 },
    { label: "1.5 scoops (45g)", value: 45 },
    { label: "2 scoops (60g)", value: 60 },
    { label: "100g", value: 100 }
  ] : selectedFood.id === "eggs_whole_cooked" ? [
    { label: "1 egg (60g)", value: 60 },
    { label: "2 eggs (120g)", value: 120 },
    { label: "3 eggs (180g)", value: 180 },
    { label: "4 eggs (240g)", value: 240 }
  ] : [50, 100, 150, 200, 250, 300].map((w) => ({ label: `${w}g`, value: w }));
  const submitBlueprint = async (m) => {
    setBusy(true);
    try {
      await onLogFood({
        meal_slot: m.slot,
        source: "blueprint_meal",
        total_kcal: m.kcal,
        total_protein_g: m.protein_g,
        total_carbs_g: m.carbs_g,
        total_fat_g: m.fat_g,
        total_sfa_g: m.sfa_g,
        total_fiber_g: m.fiber_g,
        total_soluble_fiber_g: m.soluble_fiber_g,
        total_epa_dha_mg: m.epa_dha_mg,
        micronutrients: m.micronutrients ?? {},
        items: m.items && m.items.length > 0 ? m.items : [{ name: m.title, grams: 600, kcal: m.kcal }]
      });
      onClose();
    } finally {
      setBusy(false);
    }
  };
  const submitWeighedPlate = async () => {
    setBusy(true);
    try {
      await onLogFood({
        meal_slot: mealSlot,
        source: "manual",
        total_kcal: Math.round(plateTotals.kcal),
        total_protein_g: Number(plateTotals.protein_g.toFixed(1)),
        total_carbs_g: Number(plateTotals.carbs_g.toFixed(1)),
        total_fat_g: Number(plateTotals.fat_g.toFixed(1)),
        total_sfa_g: Number(plateTotals.sfa_g.toFixed(2)),
        total_fiber_g: Number(plateTotals.fiber_g.toFixed(1)),
        total_soluble_fiber_g: Number(plateTotals.soluble_fiber_g.toFixed(1)),
        total_epa_dha_mg: Math.round(plateTotals.epa_dha_mg),
        micronutrients: {
          magnesium_mg: Number(plateTotals.magnesium_mg.toFixed(1)),
          potassium_mg: Math.round(plateTotals.potassium_mg),
          iron_mg: Number(plateTotals.iron_mg.toFixed(2)),
          zinc_mg: Number(plateTotals.zinc_mg.toFixed(2)),
          folate_mcg: Math.round(plateTotals.folate_mcg),
          vitamin_b12_mcg: Number(plateTotals.vitamin_b12_mcg.toFixed(2)),
          choline_mg: Number(plateTotals.choline_mg.toFixed(1)),
          vitamin_c_mg: Number(plateTotals.vitamin_c_mg.toFixed(1)),
          vitamin_d_mcg: Number(plateTotals.vitamin_d_mcg.toFixed(2)),
          calcium_mg: Math.round(plateTotals.calcium_mg),
          selenium_mcg: Number(plateTotals.selenium_mcg.toFixed(1))
        },
        items: activeItems
      });
      setPlateItems([]);
      onClose();
    } finally {
      setBusy(false);
    }
  };
  const handleLabelFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLabelFileName(file.name);
    setLabelMime(file.type || "image/jpeg");
    setUploadStatus(null);
    setVisionError(null);
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === "string") {
        setLabelPreview(reader.result);
      }
    };
    reader.readAsDataURL(file);
  };
  const runVisionAnalysis = async (overrideImage, overrideMime, overrideMode) => {
    const imageB64 = overrideImage ?? labelPreview;
    if (!imageB64) {
      setVisionError("Please attach or capture a photo first.");
      return;
    }
    const modeToUse = overrideMode ?? visionMode;
    const mimeToUse = overrideMime ?? (labelMime || "image/jpeg");
    setVisionBusy(true);
    setVisionError(null);
    try {
      const payload = {
        mode: modeToUse,
        image_base64: imageB64,
        mime_type: mimeToUse,
        meal_slot: mealSlot
      };
      const hintText = (customName || customNotes).trim();
      if (hintText) payload.hint = hintText;
      let res;
      if (onAnalyzeVision) {
        res = await onAnalyzeVision(payload);
      } else {
        const resp = await fetch("/apps/somatic/api/vision/analyze", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        const json = await resp.json();
        if (!resp.ok) {
          throw new Error(json?.detail || json?.error || `Vision HTTP ${resp.status}`);
        }
        res = json;
      }
      setVisionResult(res);
      setCookedDryChoice("cooked");
      setVisionModalOpen(true);
    } catch (err) {
      setVisionError(err instanceof Error ? err.message : "Vision analysis failed");
    } finally {
      setVisionBusy(false);
    }
  };
  const handleQuickVisionFile = (e, targetMode) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const mime = file.type || "image/jpeg";
    setLabelFileName(file.name);
    setLabelMime(mime);
    setVisionMode(targetMode);
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === "string") {
        setLabelPreview(reader.result);
        void runVisionAnalysis(reader.result, mime, targetMode);
      }
    };
    reader.readAsDataURL(file);
  };
  const applyVisionToCustomForm = () => {
    if (!visionResult) return;
    const lbl = visionResult.label_nutrition;
    if (lbl) {
      const factor = (lbl.serving_grams || 100) / 100;
      setCustomName(lbl.product_name);
      setCustomGrams(String(lbl.serving_grams || 100));
      setCustomKcal(String(Math.round(lbl.kcal_per_100g * factor)));
      setCustomProtein(String(Number((lbl.protein_per_100g * factor).toFixed(1))));
      setCustomCarbs(String(Number((lbl.carbs_per_100g * factor).toFixed(1))));
      setCustomFat(String(Number((lbl.fat_per_100g * factor).toFixed(1))));
      setCustomSfa(String(Number((lbl.sfa_per_100g * factor).toFixed(2))));
    } else if (visionResult.detected_items.length > 0) {
      const totalGrams = visionResult.detected_items.reduce((acc, it) => acc + it.estimated_grams, 0);
      setCustomName(visionResult.detected_items.map((it) => it.name).join(" + "));
      setCustomGrams(String(Math.round(totalGrams)));
      setCustomKcal(String(Math.round(visionResult.totals.kcal)));
      setCustomProtein(String(Number(visionResult.totals.protein_g.toFixed(1))));
      setCustomCarbs(String(Number(visionResult.totals.carbs_g.toFixed(1))));
      setCustomFat(String(Number(visionResult.totals.fat_g.toFixed(1))));
      setCustomSfa(String(Number(visionResult.totals.sfa_g.toFixed(2))));
    }
    setTab("manual");
    setManualMode("custom");
    setVisionModalOpen(false);
    setUploadStatus("Vision macros copied into Custom form. Review and save.");
  };
  const submitVisionResult = async () => {
    if (!visionResult) return;
    setBusy(true);
    try {
      if (visionResult.mode === "water" && visionResult.water_estimate) {
        await onLogWater(
          visionResult.water_estimate.amount_ml,
          visionResult.water_estimate.beverage_type || "water"
        );
        setVisionModalOpen(false);
        onClose();
        return;
      }
      if (visionResult.mode === "label" && visionResult.label_nutrition) {
        const lbl = visionResult.label_nutrition;
        const factor = (lbl.serving_grams || 100) / 100;
        await onLogFood({
          meal_slot: mealSlot,
          source: "vision",
          total_kcal: Math.round(lbl.kcal_per_100g * factor),
          total_protein_g: Number((lbl.protein_per_100g * factor).toFixed(1)),
          total_carbs_g: Number((lbl.carbs_per_100g * factor).toFixed(1)),
          total_fat_g: Number((lbl.fat_per_100g * factor).toFixed(1)),
          total_sfa_g: Number((lbl.sfa_per_100g * factor).toFixed(2)),
          total_fiber_g: Number((lbl.fiber_per_100g * factor).toFixed(1)),
          total_soluble_fiber_g: Number((lbl.soluble_fiber_per_100g * factor).toFixed(1)),
          total_epa_dha_mg: Math.round(lbl.epa_dha_mg_per_100g * factor),
          items: [{ name: lbl.product_name, grams: lbl.serving_grams, kcal: Math.round(lbl.kcal_per_100g * factor) }]
        });
        setVisionModalOpen(false);
        onClose();
        return;
      }
      await onLogFood({
        meal_slot: mealSlot,
        source: "vision",
        total_kcal: Math.round(visionResult.totals.kcal),
        total_protein_g: Number(visionResult.totals.protein_g.toFixed(1)),
        total_carbs_g: Number(visionResult.totals.carbs_g.toFixed(1)),
        total_fat_g: Number(visionResult.totals.fat_g.toFixed(1)),
        total_sfa_g: Number(visionResult.totals.sfa_g.toFixed(2)),
        total_fiber_g: Number(visionResult.totals.fiber_g.toFixed(1)),
        total_soluble_fiber_g: Number(visionResult.totals.soluble_fiber_g.toFixed(1)),
        total_epa_dha_mg: 0,
        cooked_state_confirmed: visionResult.requires_cooked_dry_confirmation ? cookedDryChoice : void 0,
        items: visionResult.detected_items.map((it) => ({
          food_id: it.food_id,
          name: visionResult.requires_cooked_dry_confirmation ? `${it.name} (${cookedDryChoice})` : it.name,
          grams: it.estimated_grams,
          kcal: it.kcal
        }))
      });
      setVisionModalOpen(false);
      onClose();
    } finally {
      setBusy(false);
    }
  };
  const submitCustomFoodOrLabel = async (logMealImmediately) => {
    const cleanName = customName.trim() || "Custom Nutrition Label";
    setBusy(true);
    setUploadStatus(null);
    try {
      if (onUploadLabel) {
        await onUploadLabel({
          food_name: cleanName,
          grams: customGrams ? Number(customGrams) : null,
          mime_type: labelMime,
          image_base64: labelPreview,
          notes: customNotes.trim() || void 0,
          log_meal: logMealImmediately,
          meal_slot: mealSlot,
          kcal: customKcal ? Number(customKcal) : 0,
          protein_g: customProtein ? Number(customProtein) : 0,
          carbs_g: customCarbs ? Number(customCarbs) : 0,
          fat_g: customFat ? Number(customFat) : 0,
          sfa_g: customSfa ? Number(customSfa) : 0
        });
      } else if (logMealImmediately) {
        await onLogFood({
          meal_slot: mealSlot,
          source: "manual",
          total_kcal: customKcal ? Number(customKcal) : 0,
          total_protein_g: customProtein ? Number(customProtein) : 0,
          total_carbs_g: customCarbs ? Number(customCarbs) : 0,
          total_fat_g: customFat ? Number(customFat) : 0,
          total_sfa_g: customSfa ? Number(customSfa) : 0,
          total_fiber_g: 0,
          total_soluble_fiber_g: 0,
          total_epa_dha_mg: 0,
          items: [{ name: cleanName, grams: Number(customGrams || 0), kcal: Number(customKcal || 0) }]
        });
      }
      setCustomName("");
      setCustomKcal("");
      setCustomProtein("");
      setCustomCarbs("");
      setCustomFat("");
      setCustomSfa("");
      setCustomNotes("");
      setLabelPreview("");
      setLabelFileName("");
      setUploadStatus(logMealImmediately ? "Saved photo & logged meal!" : "Saved label photo to Signals queue!");
      if (logMealImmediately) onClose();
    } finally {
      setBusy(false);
    }
  };
  const footerNode = tab === "manual" && manualMode === "database" ? /* @__PURE__ */ jsxs6("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
    /* @__PURE__ */ jsxs6(
      "select",
      {
        value: mealSlot,
        onChange: (e) => setMealSlot(e.target.value),
        className: "somatic-select",
        style: { width: 102, flexShrink: 0 },
        children: [
          /* @__PURE__ */ jsx6("option", { value: "meal_1", children: "Meal 1" }),
          /* @__PURE__ */ jsx6("option", { value: "meal_2", children: "Meal 2" }),
          /* @__PURE__ */ jsx6("option", { value: "meal_3", children: "Meal 3" }),
          /* @__PURE__ */ jsx6("option", { value: "snack", children: "Snack" })
        ]
      }
    ),
    /* @__PURE__ */ jsx6(
      "button",
      {
        type: "button",
        disabled: busy,
        onClick: submitWeighedPlate,
        className: "somatic-btn-primary",
        style: { flex: 1 },
        children: plateItems.length > 0 ? `Log Plate (${plateItems.length} \xB7 ${Math.round(plateTotals.kcal)} kcal)` : `Log \xB7 ${currentScaled.kcal} kcal`
      }
    )
  ] }) : tab === "manual" && manualMode === "custom" ? /* @__PURE__ */ jsxs6("div", { className: "somatic-grid-2", children: [
    /* @__PURE__ */ jsx6(
      "button",
      {
        type: "button",
        disabled: busy || !customName.trim() && !labelPreview,
        onClick: () => submitCustomFoodOrLabel(false),
        className: "somatic-btn",
        style: { fontSize: 12 },
        children: "Save Label Only"
      }
    ),
    /* @__PURE__ */ jsx6(
      "button",
      {
        type: "button",
        disabled: busy || !customName.trim() && !labelPreview,
        onClick: () => submitCustomFoodOrLabel(true),
        className: "somatic-btn-primary",
        style: { fontSize: 12 },
        children: "Save & Log Meal"
      }
    )
  ] }) : void 0;
  return /* @__PURE__ */ jsxs6(SomaticModal, { open, onClose, title: "Quick Capture & Log", footer: footerNode, children: [
    /* @__PURE__ */ jsxs6("div", { className: "somatic-seg-3", children: [
      /* @__PURE__ */ jsxs6(
        "button",
        {
          type: "button",
          onClick: () => setTab("water"),
          className: `somatic-seg-btn ${tab === "water" ? "somatic-seg-btn-active" : ""}`,
          style: { minHeight: 40, fontSize: 12 },
          children: [
            /* @__PURE__ */ jsx6(WaterDropIcon, { size: 14 }),
            /* @__PURE__ */ jsx6("span", { children: "Water" })
          ]
        }
      ),
      /* @__PURE__ */ jsxs6(
        "button",
        {
          type: "button",
          onClick: () => setTab("blueprint"),
          className: `somatic-seg-btn ${tab === "blueprint" ? "somatic-seg-btn-active" : ""}`,
          style: { minHeight: 40, fontSize: 12 },
          children: [
            /* @__PURE__ */ jsx6(PlateMealIcon, { size: 14 }),
            /* @__PURE__ */ jsx6("span", { children: "Meals" })
          ]
        }
      ),
      /* @__PURE__ */ jsxs6(
        "button",
        {
          type: "button",
          onClick: () => setTab("manual"),
          className: `somatic-seg-btn ${tab === "manual" ? "somatic-seg-btn-active" : ""}`,
          style: { minHeight: 40, fontSize: 12 },
          children: [
            /* @__PURE__ */ jsx6(ScaleIcon, { size: 14 }),
            /* @__PURE__ */ jsx6("span", { children: "Weigh" })
          ]
        }
      )
    ] }),
    tab === "water" && /* @__PURE__ */ jsxs6("div", { style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
      /* @__PURE__ */ jsx6("div", { className: "somatic-grid-3", children: [250, 500, 750].map((ml) => /* @__PURE__ */ jsxs6(
        "button",
        {
          type: "button",
          disabled: busy,
          onClick: async () => {
            setBusy(true);
            await onLogWater(ml, "water");
            setBusy(false);
            onClose();
          },
          className: "somatic-btn somatic-mono",
          style: { fontWeight: 600, fontSize: 13 },
          children: [
            "+",
            ml,
            " ml"
          ]
        },
        ml
      )) }),
      /* @__PURE__ */ jsxs6("div", { className: "somatic-grid-2", children: [
        /* @__PURE__ */ jsxs6(
          "button",
          {
            type: "button",
            disabled: busy,
            onClick: async () => {
              setBusy(true);
              await onLogWater(300, "green_tea");
              setBusy(false);
              onClose();
            },
            className: "somatic-btn somatic-btn-compact",
            children: [
              /* @__PURE__ */ jsx6(TeaLeafIcon, { size: 14 }),
              /* @__PURE__ */ jsx6("span", { children: "Green Tea +300" })
            ]
          }
        ),
        /* @__PURE__ */ jsxs6(
          "button",
          {
            type: "button",
            disabled: busy,
            onClick: async () => {
              setBusy(true);
              await onLogWater(200, "black_coffee");
              setBusy(false);
              onClose();
            },
            className: "somatic-btn somatic-btn-compact",
            style: {
              borderColor: isAfterCaffeineCutoff ? "var(--s-rust)" : void 0,
              color: isAfterCaffeineCutoff ? "var(--s-rust)" : void 0
            },
            children: [
              /* @__PURE__ */ jsx6(CoffeeCupIcon, { size: 14 }),
              /* @__PURE__ */ jsx6("span", { children: "Coffee +200" })
            ]
          }
        )
      ] }),
      isAfterCaffeineCutoff && /* @__PURE__ */ jsx6("div", { style: { fontSize: 10, color: "var(--s-rust)", textAlign: "right" }, children: "Note: Past 14:00 caffeine guardrail" })
    ] }),
    tab === "blueprint" && /* @__PURE__ */ jsxs6("div", { style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
      plannedMealsToday.length > 0 && onLogPlannedMeal && /* @__PURE__ */ jsxs6("div", { style: { display: "flex", flexDirection: "column", gap: 6 }, children: [
        /* @__PURE__ */ jsx6("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", color: "var(--s-sage)", fontWeight: 600 }, children: "Today's Scheduled Plan (1-Tap Log & Deduct)" }),
        plannedMealsToday.map((pm) => /* @__PURE__ */ jsxs6(
          "button",
          {
            type: "button",
            disabled: busy || pm.logged_today,
            onClick: async () => {
              setBusy(true);
              try {
                await onLogPlannedMeal(pm.id);
                onClose();
              } finally {
                setBusy(false);
              }
            },
            className: "somatic-card-btn",
            style: {
              minHeight: "auto",
              padding: 12,
              borderColor: pm.logged_today ? "var(--s-sage)" : void 0,
              opacity: pm.logged_today ? 0.7 : 1
            },
            children: [
              /* @__PURE__ */ jsxs6("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }, children: [
                /* @__PURE__ */ jsx6("span", { style: { fontSize: 13, fontWeight: 600 }, children: pm.title }),
                /* @__PURE__ */ jsx6("span", { className: "somatic-mono", style: { fontSize: 10, color: pm.logged_today ? "var(--s-sage)" : "var(--s-muted)", fontWeight: 600 }, children: pm.logged_today ? "Logged \u2713" : "Log & Deduct \u2192" })
              ] }),
              /* @__PURE__ */ jsxs6("div", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-sage)", marginTop: 4, fontWeight: 600 }, children: [
                Math.round(pm.kcal),
                " kcal \xB7 ",
                Math.round(pm.protein_g),
                "g P \xB7 ",
                pm.sfa_g.toFixed(1),
                "g SFA"
              ] })
            ]
          },
          pm.id
        ))
      ] }),
      /* @__PURE__ */ jsx6("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", color: "var(--s-muted)", fontWeight: 600 }, children: "Protocol Blueprints" }),
      BLUEPRINT_MEALS.map((m) => /* @__PURE__ */ jsxs6(
        "button",
        {
          type: "button",
          disabled: busy,
          onClick: () => submitBlueprint(m),
          className: "somatic-card-btn",
          style: { minHeight: "auto", padding: 12 },
          children: [
            /* @__PURE__ */ jsx6("div", { style: { fontSize: 13, fontWeight: 600 }, children: m.title }),
            /* @__PURE__ */ jsx6("div", { style: { fontSize: 11, color: "var(--s-muted)", marginTop: 4, lineHeight: 1.4 }, children: m.subtitle }),
            /* @__PURE__ */ jsxs6("div", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-sage)", marginTop: 6, fontWeight: 600 }, children: [
              m.kcal,
              " kcal \xB7 ",
              m.protein_g,
              "g P \xB7 ",
              m.carbs_g,
              "g C \xB7 ",
              m.fat_g,
              "g F \xB7 ",
              m.sfa_g,
              "g SFA"
            ] })
          ]
        },
        m.id
      ))
    ] }),
    tab === "manual" && /* @__PURE__ */ jsxs6("div", { style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
      /* @__PURE__ */ jsxs6("div", { className: "somatic-grid-2", children: [
        /* @__PURE__ */ jsxs6(
          "button",
          {
            type: "button",
            onClick: () => setManualMode("database"),
            className: `somatic-seg-btn ${manualMode === "database" ? "somatic-seg-btn-active" : ""}`,
            children: [
              /* @__PURE__ */ jsx6(ScaleIcon, { size: 13 }),
              /* @__PURE__ */ jsx6("span", { children: "Food DB" })
            ]
          }
        ),
        /* @__PURE__ */ jsxs6(
          "button",
          {
            type: "button",
            onClick: () => setManualMode("custom"),
            className: `somatic-seg-btn ${manualMode === "custom" ? "somatic-seg-btn-active" : ""}`,
            children: [
              /* @__PURE__ */ jsx6(CameraUploadIcon, { size: 13 }),
              /* @__PURE__ */ jsx6("span", { children: "Custom / Label" })
            ]
          }
        )
      ] }),
      manualMode === "database" ? /* @__PURE__ */ jsxs6(Fragment2, { children: [
        /* @__PURE__ */ jsx6("div", { style: { display: "flex", flexWrap: "wrap", gap: 5 }, children: FRIDGE_QUICK_PICKS.map((q) => /* @__PURE__ */ jsx6(
          "button",
          {
            type: "button",
            onClick: () => selectFood(q.id),
            className: `somatic-chip ${selectedFood.id === q.id || selectedFood.pair_id === q.id ? "somatic-chip-active" : ""}`,
            style: { fontSize: 11, minHeight: 36, padding: "4px 10px" },
            children: q.label
          },
          q.id
        )) }),
        /* @__PURE__ */ jsx6(
          "input",
          {
            type: "text",
            placeholder: "Filter foods (e.g. skyr, eggs, tomato, whey)...",
            value: searchQuery,
            onChange: (e) => setSearchQuery(e.target.value),
            className: "somatic-input"
          }
        ),
        /* @__PURE__ */ jsx6("div", { style: { display: "flex", flexWrap: "wrap", gap: 4 }, children: CATEGORIES.map((c) => /* @__PURE__ */ jsx6(
          "button",
          {
            type: "button",
            onClick: () => setCategory(c.id),
            className: "somatic-chip",
            style: {
              fontSize: 11,
              minHeight: 36,
              padding: "4px 10px",
              ...category === c.id ? { borderColor: "var(--s-sage)", color: "var(--s-sage)", fontWeight: 600 } : {}
            },
            children: c.label
          },
          c.id
        )) }),
        /* @__PURE__ */ jsxs6("div", { style: { display: "grid", gridTemplateColumns: "minmax(0, 1.8fr) minmax(0, 1fr)", gap: 8 }, children: [
          /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow", children: [
            /* @__PURE__ */ jsxs6("span", { className: "somatic-field-label", children: [
              "Food (",
              filteredFoods.length,
              ")"
            ] }),
            /* @__PURE__ */ jsx6(
              "select",
              {
                value: selectedFood.id,
                onChange: (e) => selectFood(e.target.value, true),
                className: "somatic-select",
                children: filteredFoods.length === 0 ? /* @__PURE__ */ jsxs6("option", { value: selectedFood.id, children: [
                  "No matches \u2014 ",
                  selectedFood.name
                ] }) : filteredFoods.map((f) => /* @__PURE__ */ jsx6("option", { value: f.id, children: f.name }, f.id))
              }
            )
          ] }),
          /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow", children: [
            /* @__PURE__ */ jsx6("span", { className: "somatic-field-label", children: "Weight (g)" }),
            /* @__PURE__ */ jsx6(
              "input",
              {
                type: "number",
                inputMode: "decimal",
                min: 0,
                step: "any",
                value: grams,
                onChange: (e) => setGrams(Math.max(0, Number(e.target.value))),
                className: "somatic-input somatic-mono"
              }
            )
          ] })
        ] }),
        /* @__PURE__ */ jsx6("div", { style: { display: "flex", gap: 5, flexWrap: "wrap" }, children: weightPresets.map((w) => /* @__PURE__ */ jsx6(
          "button",
          {
            type: "button",
            onClick: () => setGrams(w.value),
            className: `somatic-chip somatic-mono ${grams === w.value ? "somatic-btn-active" : ""}`,
            style: { fontSize: 11, minHeight: 36, padding: "2px 9px" },
            children: w.label
          },
          w.label
        )) }),
        selectedFood.supports_cooked_dry && /* @__PURE__ */ jsxs6("div", { className: "somatic-banner-amber", style: { padding: 10 }, children: [
          /* @__PURE__ */ jsxs6("div", { style: { fontWeight: 600, color: "var(--s-amber)", marginBottom: 6, fontSize: 11 }, children: [
            "Cooked vs. Dry Safeguard (",
            selectedFood.dry_multiplier,
            "\xD7 water absorption)"
          ] }),
          /* @__PURE__ */ jsxs6("div", { className: "somatic-grid-2", children: [
            /* @__PURE__ */ jsx6(
              "button",
              {
                type: "button",
                onClick: () => toggleCookedDry("cooked"),
                className: !selectedFood.id.endsWith("_dry") ? "somatic-btn-primary" : "somatic-btn",
                style: { fontSize: 11, minHeight: 36 },
                children: "Cooked"
              }
            ),
            /* @__PURE__ */ jsx6(
              "button",
              {
                type: "button",
                onClick: () => toggleCookedDry("dry"),
                className: selectedFood.id.endsWith("_dry") ? "somatic-btn-danger" : "somatic-btn",
                style: { fontSize: 11, minHeight: 36, borderRadius: 12 },
                children: "Uncooked (Dry)"
              }
            )
          ] })
        ] }),
        /* @__PURE__ */ jsxs6(
          "div",
          {
            style: {
              borderRadius: 14,
              border: "1px solid var(--s-border)",
              background: "var(--s-bg)",
              padding: 10,
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 8
            },
            children: [
              /* @__PURE__ */ jsxs6("div", { className: "somatic-mono", style: { fontSize: 11, lineHeight: 1.45, minWidth: 0, flex: 1 }, children: [
                /* @__PURE__ */ jsxs6("strong", { children: [
                  currentScaled.kcal,
                  " kcal"
                ] }),
                " \xB7 ",
                currentScaled.protein_g,
                "g P \xB7 ",
                currentScaled.carbs_g,
                "g C \xB7 ",
                currentScaled.fat_g,
                "g F",
                /* @__PURE__ */ jsxs6("div", { style: { color: "var(--s-muted)", fontSize: 10 }, children: [
                  "SFA ",
                  currentScaled.sfa_g,
                  "g \xB7 SolFib ",
                  currentScaled.soluble_fiber_g,
                  "g \xB7 K ",
                  currentScaled.potassium_mg,
                  "mg \xB7 Mg ",
                  currentScaled.magnesium_mg,
                  "mg"
                ] })
              ] }),
              /* @__PURE__ */ jsx6(
                "button",
                {
                  type: "button",
                  onClick: addCurrentToPlate,
                  className: "somatic-btn somatic-btn-compact",
                  style: { flexShrink: 0, borderColor: "var(--s-sage)", color: "var(--s-sage)" },
                  children: "+ Plate"
                }
              )
            ]
          }
        ),
        plateItems.length > 0 && /* @__PURE__ */ jsxs6("div", { style: { display: "flex", flexDirection: "column", gap: 5, maxHeight: 110, overflowY: "auto" }, children: [
          /* @__PURE__ */ jsxs6("div", { style: { fontSize: 11, fontWeight: 600, color: "var(--s-muted)" }, children: [
            "Plate Items (",
            plateItems.length,
            ")"
          ] }),
          plateItems.map((it, idx) => /* @__PURE__ */ jsxs6(
            "div",
            {
              style: {
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                fontSize: 11,
                padding: "5px 8px",
                borderRadius: 10,
                border: "1px solid var(--s-border)",
                background: "var(--s-bg)"
              },
              children: [
                /* @__PURE__ */ jsxs6("span", { style: { minWidth: 0, flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: [
                  /* @__PURE__ */ jsxs6("strong", { children: [
                    it.grams,
                    "g"
                  ] }),
                  " ",
                  it.name,
                  " (",
                  it.kcal,
                  " kcal)"
                ] }),
                /* @__PURE__ */ jsx6(
                  "button",
                  {
                    type: "button",
                    onClick: () => removePlateItem(idx),
                    style: { border: "none", background: "transparent", color: "var(--s-rust)", cursor: "pointer", fontWeight: 700, padding: "0 4px" },
                    children: "\xD7"
                  }
                )
              ]
            },
            `${it.food_id}-${idx}`
          ))
        ] })
      ] }) : (
        /* Custom Food Free-Input + Nutrition Label Photo Upload (2-col zoom-safe grids) */
        /* @__PURE__ */ jsxs6("div", { style: { display: "flex", flexDirection: "column", gap: 9 }, children: [
          /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow", children: [
            /* @__PURE__ */ jsx6("span", { className: "somatic-field-label", children: "Custom Food / Product Name" }),
            /* @__PURE__ */ jsx6(
              "input",
              {
                type: "text",
                placeholder: "e.g. Mercadona Queso Batido, Almendras...",
                value: customName,
                onChange: (e) => setCustomName(e.target.value),
                className: "somatic-input"
              }
            )
          ] }),
          /* @__PURE__ */ jsxs6("div", { className: "somatic-grid-2", children: [
            /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx6("span", { className: "somatic-field-label", children: "Weight (g)" }),
              /* @__PURE__ */ jsx6(
                "input",
                {
                  type: "number",
                  inputMode: "decimal",
                  step: "any",
                  value: customGrams,
                  onChange: (e) => setCustomGrams(e.target.value),
                  className: "somatic-input somatic-mono"
                }
              )
            ] }),
            /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx6("span", { className: "somatic-field-label", children: "Kcal (opt)" }),
              /* @__PURE__ */ jsx6(
                "input",
                {
                  type: "number",
                  inputMode: "decimal",
                  step: "any",
                  placeholder: "auto",
                  value: customKcal,
                  onChange: (e) => setCustomKcal(e.target.value),
                  className: "somatic-input somatic-mono"
                }
              )
            ] }),
            /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx6("span", { className: "somatic-field-label", children: "Protein g (opt)" }),
              /* @__PURE__ */ jsx6(
                "input",
                {
                  type: "number",
                  inputMode: "decimal",
                  step: "any",
                  placeholder: "auto",
                  value: customProtein,
                  onChange: (e) => setCustomProtein(e.target.value),
                  className: "somatic-input somatic-mono"
                }
              )
            ] }),
            /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx6("span", { className: "somatic-field-label", children: "Carbs g (opt)" }),
              /* @__PURE__ */ jsx6(
                "input",
                {
                  type: "number",
                  inputMode: "decimal",
                  step: "any",
                  value: customCarbs,
                  onChange: (e) => setCustomCarbs(e.target.value),
                  className: "somatic-input somatic-mono"
                }
              )
            ] }),
            /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx6("span", { className: "somatic-field-label", children: "Fat g (opt)" }),
              /* @__PURE__ */ jsx6(
                "input",
                {
                  type: "number",
                  inputMode: "decimal",
                  step: "any",
                  value: customFat,
                  onChange: (e) => setCustomFat(e.target.value),
                  className: "somatic-input somatic-mono"
                }
              )
            ] }),
            /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx6("span", { className: "somatic-field-label", children: "SFA g (opt)" }),
              /* @__PURE__ */ jsx6(
                "input",
                {
                  type: "number",
                  inputMode: "decimal",
                  step: "any",
                  value: customSfa,
                  onChange: (e) => setCustomSfa(e.target.value),
                  className: "somatic-input somatic-mono"
                }
              )
            ] })
          ] }),
          /* @__PURE__ */ jsxs6(
            "label",
            {
              style: {
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: 10,
                padding: "10px 12px",
                borderRadius: 14,
                border: "1px dashed var(--s-sage)",
                background: "var(--s-bg)",
                cursor: "pointer",
                fontSize: 12
              },
              children: [
                /* @__PURE__ */ jsxs6("div", { style: { display: "flex", alignItems: "center", gap: 8, minWidth: 0 }, children: [
                  /* @__PURE__ */ jsx6(CameraUploadIcon, { size: 18 }),
                  /* @__PURE__ */ jsxs6("div", { style: { minWidth: 0 }, children: [
                    /* @__PURE__ */ jsx6("div", { style: { fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: labelFileName ? `Attached: ${labelFileName}` : "Attach Photo of Nutrition Label" }),
                    /* @__PURE__ */ jsx6("div", { style: { fontSize: 10, color: "var(--s-muted)" }, children: "Stored on disk in Signals for nutrition parsing" })
                  ] })
                ] }),
                /* @__PURE__ */ jsx6(
                  "input",
                  {
                    type: "file",
                    accept: "image/*",
                    capture: "environment",
                    onChange: handleLabelFileChange,
                    style: { display: "none" }
                  }
                )
              ]
            }
          ),
          labelPreview && /* @__PURE__ */ jsxs6("div", { style: { display: "flex", flexDirection: "column", gap: 8, padding: 8, borderRadius: 12, border: "1px solid var(--s-border)" }, children: [
            /* @__PURE__ */ jsxs6("div", { style: { display: "flex", alignItems: "center", gap: 10 }, children: [
              /* @__PURE__ */ jsx6(
                "img",
                {
                  src: labelPreview,
                  alt: "Nutrition label preview",
                  style: { width: 54, height: 54, objectFit: "cover", borderRadius: 8 }
                }
              ),
              /* @__PURE__ */ jsxs6("div", { style: { flex: 1, fontSize: 11, color: "var(--s-muted)" }, children: [
                "Ready to upload (",
                labelMime,
                ")"
              ] }),
              /* @__PURE__ */ jsx6(
                "button",
                {
                  type: "button",
                  onClick: () => {
                    setLabelPreview("");
                    setLabelFileName("");
                  },
                  className: "somatic-chip",
                  style: { fontSize: 11, minHeight: 36, padding: "4px 10px" },
                  children: "Remove"
                }
              )
            ] }),
            /* @__PURE__ */ jsxs6("div", { style: { display: "flex", alignItems: "center", gap: 6 }, children: [
              /* @__PURE__ */ jsxs6(
                "select",
                {
                  value: visionMode,
                  onChange: (e) => setVisionMode(e.target.value),
                  className: "somatic-select",
                  style: { flex: 1, fontSize: 11 },
                  "aria-label": "Vision scan mode",
                  children: [
                    /* @__PURE__ */ jsx6("option", { value: "label", children: "Nutrition Label" }),
                    /* @__PURE__ */ jsx6("option", { value: "meal", children: "Meal Plate" }),
                    /* @__PURE__ */ jsx6("option", { value: "water", children: "Water Bottle" }),
                    /* @__PURE__ */ jsx6("option", { value: "scale", children: "Body Scale" })
                  ]
                }
              ),
              /* @__PURE__ */ jsx6(
                "button",
                {
                  type: "button",
                  disabled: visionBusy,
                  onClick: () => void runVisionAnalysis(),
                  className: "somatic-btn-primary",
                  style: { fontSize: 11, minHeight: 36, padding: "6px 12px", flexShrink: 0 },
                  children: visionBusy ? "Analyzing\u2026" : "Analyze Photo"
                }
              )
            ] })
          ] }),
          /* @__PURE__ */ jsxs6(
            "div",
            {
              style: {
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: 8,
                padding: "8px 10px",
                borderRadius: 12,
                border: "1px solid var(--s-border)",
                background: "var(--s-bg)"
              },
              children: [
                /* @__PURE__ */ jsxs6("div", { style: { fontSize: 11, color: "var(--s-muted)" }, children: [
                  "Instant Plate Vision Scan (",
                  /* @__PURE__ */ jsx6("span", { className: "somatic-mono", children: "POST /vision/analyze" }),
                  ")"
                ] }),
                /* @__PURE__ */ jsxs6("label", { className: "somatic-chip somatic-chip-active", style: { cursor: "pointer", minHeight: 36, fontSize: 11 }, children: [
                  /* @__PURE__ */ jsx6("span", { children: "Scan Meal Photo" }),
                  /* @__PURE__ */ jsx6(
                    "input",
                    {
                      type: "file",
                      accept: "image/*",
                      capture: "environment",
                      onChange: (e) => handleQuickVisionFile(e, "meal"),
                      style: { display: "none" }
                    }
                  )
                ] })
              ]
            }
          ),
          visionError && /* @__PURE__ */ jsx6("div", { className: "somatic-banner-rust", style: { fontSize: 11, padding: "8px 10px" }, children: visionError }),
          /* @__PURE__ */ jsx6(
            "input",
            {
              type: "text",
              placeholder: "Optional note (e.g. Lidl back label)...",
              value: customNotes,
              onChange: (e) => setCustomNotes(e.target.value),
              className: "somatic-input"
            }
          ),
          uploadStatus && /* @__PURE__ */ jsx6("div", { className: "somatic-banner-sage", style: { fontSize: 11, padding: "8px 10px" }, children: uploadStatus })
        ] })
      )
    ] }),
    /* @__PURE__ */ jsx6(
      SomaticModal,
      {
        open: visionModalOpen,
        onClose: () => setVisionModalOpen(false),
        eyebrow: visionResult?.is_placeholder ? `Vision Preview \xB7 ${visionResult.provider}` : "Vision Analysis",
        title: visionResult ? `Vision Scan (${visionResult.mode.toUpperCase()})` : "Vision Results",
        maxWidth: 500,
        footer: visionResult && /* @__PURE__ */ jsxs6("div", { style: { display: "flex", flexWrap: "wrap", gap: 8 }, children: [
          /* @__PURE__ */ jsx6(
            "button",
            {
              type: "button",
              onClick: () => setVisionModalOpen(false),
              className: "somatic-btn-ghost",
              children: "Close"
            }
          ),
          visionResult.mode !== "water" && visionResult.mode !== "scale" && /* @__PURE__ */ jsx6(
            "button",
            {
              type: "button",
              onClick: applyVisionToCustomForm,
              className: "somatic-btn",
              style: { fontSize: 12 },
              children: "Copy to Custom"
            }
          ),
          visionResult.mode !== "scale" && /* @__PURE__ */ jsx6(
            "button",
            {
              type: "button",
              disabled: busy,
              onClick: () => void submitVisionResult(),
              className: "somatic-btn-primary",
              style: { flex: 1 },
              children: visionResult.mode === "water" && visionResult.water_estimate ? `Log +${visionResult.water_estimate.amount_ml} ml` : "Apply & Log"
            }
          )
        ] }),
        children: visionResult && /* @__PURE__ */ jsxs6("div", { style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
          visionResult.is_placeholder && /* @__PURE__ */ jsxs6("div", { className: "somatic-banner-amber", style: { fontSize: 11, padding: "8px 10px" }, children: [
            /* @__PURE__ */ jsx6("strong", { children: "Placeholder Vision Estimator:" }),
            " Review values before logging (",
            visionResult.schema_version,
            ")."
          ] }),
          visionResult.requires_cooked_dry_confirmation && /* @__PURE__ */ jsxs6("div", { style: { padding: "10px 12px", borderRadius: 12, border: "1px solid var(--s-amber)", background: "var(--s-bg)", display: "flex", flexDirection: "column", gap: 6 }, children: [
            /* @__PURE__ */ jsx6("div", { style: { fontSize: 11, fontWeight: 700, color: "var(--s-amber)" }, children: "Cooked vs. Dry Grain Safeguard Confirmation" }),
            /* @__PURE__ */ jsxs6("div", { style: { display: "flex", gap: 6 }, children: [
              /* @__PURE__ */ jsx6(
                "button",
                {
                  type: "button",
                  onClick: () => setCookedDryChoice("cooked"),
                  className: `somatic-chip ${cookedDryChoice === "cooked" ? "somatic-chip-active" : ""}`,
                  style: { flex: 1, minHeight: 36, fontSize: 11 },
                  children: "Cooked Weight (1\xD7)"
                }
              ),
              /* @__PURE__ */ jsx6(
                "button",
                {
                  type: "button",
                  onClick: () => setCookedDryChoice("dry"),
                  className: `somatic-chip ${cookedDryChoice === "dry" ? "somatic-chip-active" : ""}`,
                  style: { flex: 1, minHeight: 36, fontSize: 11 },
                  children: "Dry Raw Weight"
                }
              )
            ] })
          ] }),
          visionResult.detected_items.length > 0 && /* @__PURE__ */ jsxs6("div", { style: { display: "flex", flexDirection: "column", gap: 6 }, children: [
            /* @__PURE__ */ jsxs6("div", { style: { fontSize: 11, fontWeight: 700, color: "var(--s-muted)" }, children: [
              "Detected Plate Items (",
              visionResult.detected_items.length,
              ")"
            ] }),
            visionResult.detected_items.map((it) => /* @__PURE__ */ jsxs6(
              "div",
              {
                style: {
                  padding: "8px 10px",
                  borderRadius: 12,
                  border: "1px solid var(--s-border)",
                  background: "var(--s-bg)",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 8
                },
                children: [
                  /* @__PURE__ */ jsxs6("div", { style: { minWidth: 0 }, children: [
                    /* @__PURE__ */ jsx6("div", { style: { fontSize: 12, fontWeight: 600 }, children: it.name }),
                    /* @__PURE__ */ jsxs6("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: [
                      it.portion_label,
                      " \xB7 ",
                      it.estimated_grams,
                      "g \xB7 P ",
                      it.protein_g,
                      "g \xB7 C ",
                      it.carbs_g,
                      "g \xB7 F ",
                      it.fat_g,
                      "g (SFA ",
                      it.sfa_g,
                      "g)"
                    ] })
                  ] }),
                  /* @__PURE__ */ jsxs6("div", { style: { textAlign: "right", flexShrink: 0 }, children: [
                    /* @__PURE__ */ jsxs6("div", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 700, color: "var(--s-sage)" }, children: [
                      Math.round(it.kcal),
                      " kcal"
                    ] }),
                    /* @__PURE__ */ jsxs6("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: [
                      Math.round(it.confidence * 100),
                      "% conf"
                    ] })
                  ] })
                ]
              },
              `${it.food_id}-${it.name}`
            )),
            /* @__PURE__ */ jsxs6("div", { className: "somatic-mono", style: { fontSize: 11, padding: "6px 10px", borderRadius: 10, background: "var(--s-bg)", border: "1px solid var(--s-border)", display: "flex", justifyContent: "space-between" }, children: [
              /* @__PURE__ */ jsx6("span", { children: "Total" }),
              /* @__PURE__ */ jsxs6("span", { children: [
                Math.round(visionResult.totals.kcal),
                " kcal \xB7 ",
                visionResult.totals.protein_g,
                "g P \xB7 ",
                visionResult.totals.carbs_g,
                "g C \xB7 ",
                visionResult.totals.fat_g,
                "g F"
              ] })
            ] })
          ] }),
          visionResult.water_estimate && /* @__PURE__ */ jsxs6("div", { style: { padding: "10px 12px", borderRadius: 12, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: [
            /* @__PURE__ */ jsxs6("div", { style: { fontSize: 13, fontWeight: 700 }, children: [
              visionResult.water_estimate.amount_ml,
              " ml (",
              visionResult.water_estimate.beverage_type,
              ")"
            ] }),
            /* @__PURE__ */ jsxs6("div", { style: { fontSize: 11, color: "var(--s-muted)", marginTop: 2 }, children: [
              "Container: ",
              visionResult.water_estimate.container_type,
              " \xB7 Confidence ",
              Math.round(visionResult.water_estimate.confidence * 100),
              "%"
            ] })
          ] }),
          visionResult.label_nutrition && /* @__PURE__ */ jsxs6("div", { style: { padding: "10px 12px", borderRadius: 12, border: "1px solid var(--s-border)", background: "var(--s-bg)", display: "flex", flexDirection: "column", gap: 4 }, children: [
            /* @__PURE__ */ jsx6("div", { style: { fontSize: 13, fontWeight: 700 }, children: visionResult.label_nutrition.product_name }),
            /* @__PURE__ */ jsxs6("div", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-sage)" }, children: [
              "Per 100g: ",
              visionResult.label_nutrition.kcal_per_100g,
              " kcal \xB7 P ",
              visionResult.label_nutrition.protein_per_100g,
              "g \xB7 C ",
              visionResult.label_nutrition.carbs_per_100g,
              "g \xB7 F ",
              visionResult.label_nutrition.fat_per_100g,
              "g (SFA ",
              visionResult.label_nutrition.sfa_per_100g,
              "g)"
            ] }),
            /* @__PURE__ */ jsxs6("div", { style: { fontSize: 11, color: "var(--s-muted)" }, children: [
              "Default serving: ",
              visionResult.label_nutrition.serving_grams,
              "g \xB7 NOVA ",
              visionResult.label_nutrition.nova_group
            ] })
          ] }),
          visionResult.scale_reading && /* @__PURE__ */ jsxs6("div", { style: { padding: "10px 12px", borderRadius: 12, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: [
            /* @__PURE__ */ jsxs6("div", { className: "somatic-mono", style: { fontSize: 22, fontWeight: 700, color: "var(--s-sage)" }, children: [
              visionResult.scale_reading.weight_kg,
              " ",
              visionResult.scale_reading.unit
            ] }),
            /* @__PURE__ */ jsxs6("div", { style: { fontSize: 11, color: "var(--s-muted)" }, children: [
              "Confidence ",
              Math.round(visionResult.scale_reading.confidence * 100),
              "%"
            ] })
          ] }),
          visionResult.warnings.length > 0 && /* @__PURE__ */ jsx6("div", { style: { display: "flex", flexDirection: "column", gap: 4 }, children: visionResult.warnings.map((w, i) => /* @__PURE__ */ jsxs6("div", { style: { fontSize: 11, color: "var(--s-muted)", lineHeight: 1.4 }, children: [
            "\u2022 ",
            w
          ] }, i)) })
        ] })
      }
    )
  ] });
}

// src/components/CommuteStepsCard.tsx
import { useEffect as useEffect3, useState as useState3 } from "react";
import { jsx as jsx7, jsxs as jsxs7 } from "react/jsx-runtime";
function CommuteStepsCard({
  commuteToWork,
  commuteToHome,
  commuteKm,
  stepsCount,
  badgeText,
  badgeStyle,
  footerNote,
  footerColor,
  onToggleCommute,
  onSaveSteps
}) {
  const [stepsDraft, setStepsDraft] = useState3(stepsCount);
  useEffect3(() => setStepsDraft(stepsCount), [stepsCount]);
  return /* @__PURE__ */ jsxs7("div", { className: "somatic-card somatic-stack-sm", children: [
    /* @__PURE__ */ jsxs7("div", { className: "somatic-row-between", children: [
      /* @__PURE__ */ jsxs7("div", { style: { display: "flex", alignItems: "center", gap: 6, minWidth: 0 }, children: [
        /* @__PURE__ */ jsx7(FootstepsIcon, { size: 15 }),
        /* @__PURE__ */ jsx7("h3", { className: "somatic-serif", style: { fontSize: 16, fontWeight: 600, margin: 0 }, children: "Barcelona Commute & Steps" })
      ] }),
      badgeText && /* @__PURE__ */ jsx7("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10, ...badgeStyle }, children: badgeText })
    ] }),
    /* @__PURE__ */ jsxs7("div", { style: { fontSize: 11, color: "var(--s-muted)" }, children: [
      "Rossell\xF3 300 \u2194 Pallars 196 \xB7 3.1 km / leg \xB7 ",
      /* @__PURE__ */ jsxs7("strong", { className: "somatic-mono", children: [
        commuteKm.toFixed(1),
        " km"
      ] })
    ] }),
    /* @__PURE__ */ jsxs7("div", { className: "somatic-grid-2", children: [
      /* @__PURE__ */ jsxs7(
        "button",
        {
          type: "button",
          onClick: () => onToggleCommute({ commute_to_work: commuteToWork ? 0 : 1 }),
          className: `somatic-btn somatic-btn-compact ${commuteToWork ? "somatic-btn-active" : ""}`,
          children: [
            commuteToWork && /* @__PURE__ */ jsx7(CheckIcon, { size: 13 }),
            /* @__PURE__ */ jsx7("span", { children: "To Work \xB7 3.1 km" })
          ]
        }
      ),
      /* @__PURE__ */ jsxs7(
        "button",
        {
          type: "button",
          onClick: () => onToggleCommute({ commute_to_home: commuteToHome ? 0 : 1 }),
          className: `somatic-btn somatic-btn-compact ${commuteToHome ? "somatic-btn-active" : ""}`,
          children: [
            commuteToHome && /* @__PURE__ */ jsx7(CheckIcon, { size: 13 }),
            /* @__PURE__ */ jsx7("span", { children: "To Home \xB7 3.1 km" })
          ]
        }
      )
    ] }),
    /* @__PURE__ */ jsxs7("div", { className: "somatic-inline-input-row", children: [
      /* @__PURE__ */ jsxs7("label", { className: "somatic-field-grow", children: [
        /* @__PURE__ */ jsx7("span", { className: "somatic-field-label", children: "Total daily steps" }),
        /* @__PURE__ */ jsx7(
          "input",
          {
            type: "number",
            inputMode: "numeric",
            min: 0,
            step: 500,
            value: stepsDraft,
            onChange: (e) => setStepsDraft(Math.max(0, Number(e.target.value))),
            className: "somatic-input somatic-mono"
          }
        )
      ] }),
      /* @__PURE__ */ jsx7(
        "button",
        {
          type: "button",
          onClick: () => onSaveSteps(stepsDraft),
          className: "somatic-btn-primary",
          style: { minHeight: 42, padding: "0 16px", flexShrink: 0 },
          children: "Save"
        }
      )
    ] }),
    footerNote && /* @__PURE__ */ jsx7(
      "div",
      {
        className: "somatic-mono",
        style: { fontSize: 10, color: footerColor || "var(--s-muted)", lineHeight: 1.4 },
        children: footerNote
      }
    )
  ] });
}

// src/components/PlanView.tsx
import { useEffect as useEffect4, useState as useState4 } from "react";
import { Fragment as Fragment3, jsx as jsx8, jsxs as jsxs8 } from "react/jsx-runtime";
var REFEED_TARGETS = {
  kcal: 3e3,
  protein_g: 205,
  carbs_g: 380,
  fat_g: 72,
  training_kcal: 2670,
  training_carbs_g: 282,
  rest_kcal: 2400,
  rest_carbs_g: 236
};
function addDaysIso(isoDate, deltaDays) {
  const d = /* @__PURE__ */ new Date(`${isoDate}T12:00:00`);
  if (Number.isNaN(d.getTime())) return isoDate;
  d.setDate(d.getDate() + deltaDays);
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}
function computeRefeedCycles(dietStartIso, referenceIso) {
  const rows = [];
  for (let cycle = 1; cycle <= 4; cycle += 1) {
    const dayStartOffset = cycle * 42;
    const dayEndOffset = dayStartOffset + 4;
    const startDate = addDaysIso(dietStartIso, dayStartOffset);
    const endDate = addDaysIso(dietStartIso, dayEndOffset);
    let status = "Upcoming";
    if (referenceIso > endDate) status = "Completed";
    else if (referenceIso >= startDate && referenceIso <= endDate) status = "Active";
    rows.push({
      cycle,
      protocolWeek: cycle * 6 + 1,
      dayStartOffset,
      dayEndOffset,
      startDate,
      endDate,
      status
    });
  }
  return rows;
}
var DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
var NOVA_LABELS = {
  "1": { label: "NOVA 1 \xB7 Unprocessed", color: "#4b6344" },
  "2": { label: "NOVA 2 \xB7 Culinary", color: "#63725b" },
  "3": { label: "NOVA 3 \xB7 Processed", color: "#c46c27" },
  "4": { label: "NOVA 4 \xB7 Ultra-Processed", color: "#a34435" }
};
function isoWeekday(isoDate) {
  const d = /* @__PURE__ */ new Date(`${isoDate}T12:00:00`);
  if (Number.isNaN(d.getTime())) return 1;
  const js = d.getDay();
  return js === 0 ? 7 : js;
}
function PlanView({
  plan,
  weekNumber,
  onChangeWeek,
  onLogPlannedMeal,
  onUpdatePlannedMeal,
  onRestockPantry,
  onExportReminders,
  effectiveDayMode,
  baseDayMode,
  daysUntilLeptinRefeed,
  dietStartDate,
  onSetDayMode
}) {
  const [subTab, setSubTab] = useState4("intake");
  const [selectedDay, setSelectedDay] = useState4(() => plan ? isoWeekday(plan.date) : 1);
  const [editingMealId, setEditingMealId] = useState4(null);
  const [editItems, setEditItems] = useState4([]);
  const [applyFuture, setApplyFuture] = useState4(false);
  const [busyId, setBusyId] = useState4(null);
  const [selectedList, setSelectedList] = useState4("Family Shopping");
  const [reminderMsg, setReminderMsg] = useState4(null);
  const [pantryFilter, setPantryFilter] = useState4("all");
  const [newItemName, setNewItemName] = useState4("");
  const [newItemGrams, setNewItemGrams] = useState4("500");
  const [newItemStore, setNewItemStore] = useState4("Mercadona");
  const [newItemPrice, setNewItemPrice] = useState4("2.50");
  useEffect4(() => {
    if (plan?.reminders?.default_list) {
      setSelectedList(
        (prev) => plan.reminders.lists.includes(prev) ? prev : plan.reminders.default_list
      );
    }
  }, [plan?.reminders?.default_list, plan?.reminders?.lists]);
  if (!plan) {
    return /* @__PURE__ */ jsxs8("div", { className: "somatic-card", style: { fontSize: 13, color: "var(--s-muted)" }, children: [
      "Loading Week ",
      weekNumber,
      " Plan, Pantry & Audit\u2026"
    ] });
  }
  const dayObj = plan.days.find((d) => d.day_of_week === selectedDay) ?? plan.days[0];
  const mealsForDay = dayObj?.meals ?? [];
  const startEditMeal = (m) => {
    setEditingMealId(m.id);
    setEditItems(m.items.map((it) => ({ food_id: it.food_id, name: it.name, planned_grams: it.planned_grams })));
    setApplyFuture(false);
  };
  const saveEditMeal = async () => {
    if (editingMealId === null) return;
    setBusyId(`edit_${editingMealId}`);
    try {
      await onUpdatePlannedMeal(
        editingMealId,
        editItems.map((it) => ({ food_id: it.food_id, planned_grams: it.planned_grams })),
        applyFuture
      );
      setEditingMealId(null);
    } finally {
      setBusyId(null);
    }
  };
  const handleExportReminders = async () => {
    setBusyId("reminders");
    setReminderMsg(null);
    try {
      const res = await onExportReminders(selectedList);
      if (res.exported) {
        setReminderMsg({
          ok: true,
          text: `Sent to "${res.list_name}": ${res.created_count ?? 0} added, ${res.skipped_count ?? 0} duplicates skipped.`
        });
      } else {
        setReminderMsg({
          ok: false,
          text: res.error || "Could not export to Apple Reminders.",
          fallback: res.fallback_text
        });
      }
    } finally {
      setBusyId(null);
    }
  };
  const handleAddCustomRestock = async () => {
    const clean = newItemName.trim();
    if (!clean) return;
    setBusyId("custom_restock");
    try {
      await onRestockPantry(
        [
          {
            name: clean,
            grams: Math.max(1, Number(newItemGrams) || 500),
            store: newItemStore,
            price_eur: Number(newItemPrice) || 2.5
          }
        ],
        "add"
      );
      setNewItemName("");
    } finally {
      setBusyId(null);
    }
  };
  const shoppingByStore = plan.shopping_list.items.reduce(
    (acc, item) => {
      if (!acc[item.store]) acc[item.store] = [];
      acc[item.store].push(item);
      return acc;
    },
    {}
  );
  const filteredPantry = pantryFilter === "needed" ? plan.pantry.filter((p) => p.weekly_need_grams > 0) : plan.pantry;
  return /* @__PURE__ */ jsxs8("div", { style: { display: "flex", flexDirection: "column", gap: 14 }, children: [
    /* @__PURE__ */ jsxs8("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
      /* @__PURE__ */ jsxs8("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }, children: [
        /* @__PURE__ */ jsxs8("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
          /* @__PURE__ */ jsx8(PlanNavIcon, { size: 18 }),
          /* @__PURE__ */ jsxs8("div", { children: [
            /* @__PURE__ */ jsx8("h2", { className: "somatic-serif", style: { fontSize: 18, fontWeight: 600, margin: 0 }, children: "Plan, Pantry & Ingredient Control" }),
            /* @__PURE__ */ jsxs8("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: [
              formatDisplayDate(plan.date),
              " \xB7 Protocol Week ",
              weekNumber,
              " of 24"
            ] })
          ] })
        ] }),
        /* @__PURE__ */ jsxs8("div", { style: { display: "flex", alignItems: "center", gap: 6 }, children: [
          /* @__PURE__ */ jsx8(
            "button",
            {
              type: "button",
              disabled: weekNumber <= 1,
              onClick: () => onChangeWeek(Math.max(1, weekNumber - 1)),
              "aria-label": "Previous week",
              className: "somatic-chip",
              style: { minHeight: 36, padding: "3px 8px", color: "var(--s-ink)", opacity: weekNumber <= 1 ? 0.35 : 1 },
              children: /* @__PURE__ */ jsx8(ChevronLeftIcon, { size: 13 })
            }
          ),
          /* @__PURE__ */ jsx8(
            "select",
            {
              value: weekNumber,
              onChange: (e) => onChangeWeek(Number(e.target.value)),
              "aria-label": "Select protocol week",
              className: "somatic-select somatic-mono",
              style: { width: 108, minHeight: 36, padding: "5px 26px 5px 10px" },
              children: Array.from({ length: 24 }, (_, idx) => idx + 1).map((w) => /* @__PURE__ */ jsxs8("option", { value: w, children: [
                "Week ",
                w
              ] }, w))
            }
          ),
          /* @__PURE__ */ jsx8(
            "button",
            {
              type: "button",
              disabled: weekNumber >= 24,
              onClick: () => onChangeWeek(Math.min(24, weekNumber + 1)),
              "aria-label": "Next week",
              className: "somatic-chip",
              style: { minHeight: 36, padding: "3px 8px", color: "var(--s-ink)", opacity: weekNumber >= 24 ? 0.35 : 1 },
              children: /* @__PURE__ */ jsx8(ChevronRightIcon, { size: 13 })
            }
          )
        ] })
      ] }),
      /* @__PURE__ */ jsx8("div", { className: "somatic-seg-4", children: [
        { id: "intake", label: "Intake" },
        { id: "meals", label: "Meals" },
        { id: "pantry", label: `Pantry (${plan.shopping_list.items_count})` },
        { id: "audit", label: "Audit" }
      ].map(({ id, label }) => /* @__PURE__ */ jsx8(
        "button",
        {
          type: "button",
          onClick: () => setSubTab(id),
          className: `somatic-seg-btn ${subTab === id ? "somatic-seg-btn-active" : ""}`,
          children: /* @__PURE__ */ jsx8("span", { children: label })
        },
        id
      )) })
    ] }),
    subTab === "intake" && /* @__PURE__ */ jsxs8("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
      /* @__PURE__ */ jsxs8("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center" }, children: [
        /* @__PURE__ */ jsx8("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Daily Targets & Caps (% Coverage)" }),
        /* @__PURE__ */ jsx8("span", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-muted)" }, children: formatDisplayDate(plan.date) })
      ] }),
      /* @__PURE__ */ jsx8("div", { style: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 10 }, children: plan.intake_bars.map((bar) => {
        const barColor = bar.status === "over" ? "var(--s-rust)" : bar.status === "warn" || bar.status === "under" ? "var(--s-amber)" : "var(--s-sage)";
        const deltaText = bar.delta > 0 ? `+${bar.delta} ${bar.unit} over` : `${Math.abs(bar.delta)} ${bar.unit} left`;
        return /* @__PURE__ */ jsxs8(
          "div",
          {
            style: {
              padding: 10,
              borderRadius: 14,
              border: "1px solid var(--s-border)",
              background: "var(--s-bg)"
            },
            children: [
              /* @__PURE__ */ jsxs8("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "baseline", fontSize: 12 }, children: [
                /* @__PURE__ */ jsx8("span", { style: { fontWeight: 600 }, children: bar.label }),
                /* @__PURE__ */ jsxs8("span", { className: "somatic-mono", style: { fontWeight: 700, color: barColor }, children: [
                  bar.pct,
                  "%"
                ] })
              ] }),
              /* @__PURE__ */ jsx8("div", { style: { height: 7, borderRadius: 99, background: "var(--s-surface)", marginTop: 6, overflow: "hidden", border: "1px solid var(--s-border)" }, children: /* @__PURE__ */ jsx8(
                "div",
                {
                  style: {
                    width: `${Math.min(100, bar.pct)}%`,
                    height: "100%",
                    background: barColor,
                    transition: "width 200ms ease"
                  }
                }
              ) }),
              /* @__PURE__ */ jsxs8("div", { className: "somatic-mono", style: { display: "flex", justifyContent: "space-between", fontSize: 10, color: "var(--s-muted)", marginTop: 5 }, children: [
                /* @__PURE__ */ jsxs8("span", { children: [
                  bar.eaten,
                  " / ",
                  bar.target,
                  " ",
                  bar.unit
                ] }),
                /* @__PURE__ */ jsx8("span", { style: { color: bar.delta > 0 && bar.bound === "max" ? "var(--s-rust)" : "var(--s-muted)" }, children: deltaText })
              ] })
            ]
          },
          bar.key
        );
      }) })
    ] }),
    subTab === "intake" && (() => {
      const refStart = dietStartDate || plan.date;
      const refeedCycles = computeRefeedCycles(refStart, plan.date);
      const isRefeedActive = effectiveDayMode === "leptin_refeed" || baseDayMode === "leptin_refeed";
      const activeMode = baseDayMode || effectiveDayMode || "training";
      const daysRemaining = typeof daysUntilLeptinRefeed === "number" ? daysUntilLeptinRefeed : 42;
      const trainCarbBump = REFEED_TARGETS.carbs_g - REFEED_TARGETS.training_carbs_g;
      const trainKcalBump = REFEED_TARGETS.kcal - REFEED_TARGETS.training_kcal;
      const restCarbBump = REFEED_TARGETS.carbs_g - REFEED_TARGETS.rest_carbs_g;
      const restKcalBump = REFEED_TARGETS.kcal - REFEED_TARGETS.rest_kcal;
      return /* @__PURE__ */ jsxs8("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        /* @__PURE__ */ jsxs8("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 8 }, children: [
          /* @__PURE__ */ jsxs8("div", { children: [
            /* @__PURE__ */ jsx8("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", letterSpacing: "0.08em", color: "var(--s-muted)" }, children: "6-Week Metabolic Reset (Every 42 Days \xB7 5-Day Window)" }),
            /* @__PURE__ */ jsx8("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: "2px 0 0" }, children: "Leptin Refeed Scheduler & Maintenance Carb Bump" })
          ] }),
          /* @__PURE__ */ jsx8(
            "span",
            {
              className: `somatic-pill somatic-mono ${isRefeedActive ? "somatic-pill-sage" : ""}`,
              style: { fontSize: 11, fontWeight: 600 },
              children: isRefeedActive ? "Active Refeed Window \xB7 3,000 kcal" : `Next Auto-Refeed in ${daysRemaining}d`
            }
          )
        ] }),
        /* @__PURE__ */ jsxs8("div", { style: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))", gap: 10 }, children: [
          /* @__PURE__ */ jsxs8("div", { style: { padding: 10, borderRadius: 14, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: [
            /* @__PURE__ */ jsx8("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", textTransform: "uppercase" }, children: "Maintenance Refeed Target" }),
            /* @__PURE__ */ jsxs8("div", { className: "somatic-mono", style: { fontSize: 16, fontWeight: 700, color: "var(--s-sage)", marginTop: 3 }, children: [
              REFEED_TARGETS.kcal.toLocaleString(),
              " kcal \xB7 ",
              REFEED_TARGETS.carbs_g,
              "g Carbs"
            ] }),
            /* @__PURE__ */ jsxs8("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", marginTop: 3 }, children: [
              REFEED_TARGETS.protein_g,
              "g Protein \xB7 ",
              REFEED_TARGETS.fat_g,
              "g Fat (low-fat leptin restore)"
            ] })
          ] }),
          /* @__PURE__ */ jsxs8("div", { style: { padding: 10, borderRadius: 14, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: [
            /* @__PURE__ */ jsx8("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", textTransform: "uppercase" }, children: "Carb Bump vs Training Day" }),
            /* @__PURE__ */ jsxs8("div", { className: "somatic-mono", style: { fontSize: 16, fontWeight: 700, color: "var(--s-ink)", marginTop: 3 }, children: [
              "+",
              trainCarbBump,
              "g Carbs (+",
              trainKcalBump,
              " kcal)"
            ] }),
            /* @__PURE__ */ jsxs8("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", marginTop: 3 }, children: [
              "From ",
              REFEED_TARGETS.training_carbs_g,
              "g C / ",
              REFEED_TARGETS.training_kcal.toLocaleString(),
              " kcal \u2192 ",
              REFEED_TARGETS.carbs_g,
              "g C"
            ] })
          ] }),
          /* @__PURE__ */ jsxs8("div", { style: { padding: 10, borderRadius: 14, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: [
            /* @__PURE__ */ jsx8("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", textTransform: "uppercase" }, children: "Carb Bump vs Rest Day" }),
            /* @__PURE__ */ jsxs8("div", { className: "somatic-mono", style: { fontSize: 16, fontWeight: 700, color: "var(--s-ink)", marginTop: 3 }, children: [
              "+",
              restCarbBump,
              "g Carbs (+",
              restKcalBump,
              " kcal)"
            ] }),
            /* @__PURE__ */ jsxs8("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", marginTop: 3 }, children: [
              "From ",
              REFEED_TARGETS.rest_carbs_g,
              "g C / ",
              REFEED_TARGETS.rest_kcal.toLocaleString(),
              " kcal \u2192 ",
              REFEED_TARGETS.carbs_g,
              "g C"
            ] })
          ] })
        ] }),
        onSetDayMode && /* @__PURE__ */ jsxs8("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }, children: [
          /* @__PURE__ */ jsxs8("span", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-muted)" }, children: [
            "Today Day Mode Override (",
            formatDisplayDate(plan.date),
            "):"
          ] }),
          /* @__PURE__ */ jsx8("div", { style: { display: "flex", gap: 6, flexWrap: "wrap" }, children: [
            { id: "training", label: "Training (282g C)" },
            { id: "rest", label: "Rest (236g C)" },
            { id: "leptin_refeed", label: "Leptin Refeed (380g C)" }
          ].map(({ id, label }) => {
            const selected = activeMode === id;
            return /* @__PURE__ */ jsx8(
              "button",
              {
                type: "button",
                disabled: busyId === "day_mode",
                onClick: async () => {
                  setBusyId("day_mode");
                  try {
                    await onSetDayMode(id);
                  } finally {
                    setBusyId(null);
                  }
                },
                className: `somatic-chip ${selected ? "somatic-chip-active" : ""}`,
                style: { minHeight: 36, fontSize: 11 },
                children: label
              },
              id
            );
          }) })
        ] }),
        /* @__PURE__ */ jsx8("div", { style: { overflowX: "auto" }, children: /* @__PURE__ */ jsxs8("table", { style: { width: "100%", borderCollapse: "collapse", fontSize: 12 }, children: [
          /* @__PURE__ */ jsx8("thead", { children: /* @__PURE__ */ jsxs8("tr", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", textAlign: "left", borderBottom: "1px solid var(--s-border)" }, children: [
            /* @__PURE__ */ jsx8("th", { style: { padding: "6px 8px" }, children: "Cycle" }),
            /* @__PURE__ */ jsx8("th", { style: { padding: "6px 8px" }, children: "Day Window" }),
            /* @__PURE__ */ jsx8("th", { style: { padding: "6px 8px" }, children: "Dates" }),
            /* @__PURE__ */ jsx8("th", { style: { padding: "6px 8px" }, children: "Target & Carb Bump" }),
            /* @__PURE__ */ jsx8("th", { style: { padding: "6px 8px" }, children: "Status" })
          ] }) }),
          /* @__PURE__ */ jsx8("tbody", { children: refeedCycles.map((row) => {
            const badgeStyle = row.status === "Active" ? { background: "rgba(75, 99, 68, 0.16)", color: "var(--s-sage)", borderColor: "rgba(75, 99, 68, 0.4)" } : row.status === "Completed" ? { opacity: 0.72 } : {};
            return /* @__PURE__ */ jsxs8("tr", { style: { borderBottom: "1px solid var(--s-border)" }, children: [
              /* @__PURE__ */ jsxs8("td", { className: "somatic-mono", style: { padding: "8px", fontWeight: 600 }, children: [
                "Cycle ",
                row.cycle,
                " (Wk ",
                row.protocolWeek,
                ")"
              ] }),
              /* @__PURE__ */ jsxs8("td", { className: "somatic-mono", style: { padding: "8px", color: "var(--s-muted)" }, children: [
                "Days ",
                row.dayStartOffset,
                "\u2013",
                row.dayEndOffset
              ] }),
              /* @__PURE__ */ jsxs8("td", { className: "somatic-mono", style: { padding: "8px" }, children: [
                formatDisplayDate(row.startDate),
                " \u2192 ",
                formatDisplayDate(row.endDate)
              ] }),
              /* @__PURE__ */ jsxs8("td", { className: "somatic-mono", style: { padding: "8px" }, children: [
                REFEED_TARGETS.kcal.toLocaleString(),
                " kcal \xB7 ",
                REFEED_TARGETS.carbs_g,
                "g C (+",
                trainCarbBump,
                "g / +",
                restCarbBump,
                "g)"
              ] }),
              /* @__PURE__ */ jsx8("td", { style: { padding: "8px" }, children: /* @__PURE__ */ jsx8("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10, ...badgeStyle }, children: row.status }) })
            ] }, row.cycle);
          }) })
        ] }) })
      ] });
    })(),
    subTab === "meals" && /* @__PURE__ */ jsxs8("div", { style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
      /* @__PURE__ */ jsx8("div", { className: "somatic-seg-7", children: DAY_NAMES.map((name, idx) => {
        const dow = idx + 1;
        return /* @__PURE__ */ jsx8(
          "button",
          {
            type: "button",
            onClick: () => setSelectedDay(dow),
            className: `somatic-seg-btn ${selectedDay === dow ? "somatic-seg-btn-active" : ""}`,
            style: { padding: "4px 0", fontSize: 11 },
            children: name
          },
          name
        );
      }) }),
      mealsForDay.map((m) => /* @__PURE__ */ jsxs8("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
        /* @__PURE__ */ jsxs8("div", { children: [
          /* @__PURE__ */ jsxs8("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", color: "var(--s-muted)" }, children: [
            DAY_NAMES[selectedDay - 1],
            " \xB7 ",
            m.meal_slot
          ] }),
          /* @__PURE__ */ jsx8("h3", { className: "somatic-serif", style: { fontSize: 16, fontWeight: 600, margin: "2px 0 0" }, children: m.title }),
          /* @__PURE__ */ jsxs8("div", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-sage)", marginTop: 3 }, children: [
            m.kcal,
            " kcal \xB7 ",
            m.protein_g,
            "g P \xB7 ",
            m.sfa_g,
            "g SFA"
          ] })
        ] }),
        /* @__PURE__ */ jsx8("div", { style: { display: "flex", flexWrap: "wrap", gap: 5 }, children: m.items.map((it) => /* @__PURE__ */ jsxs8(
          "span",
          {
            className: "somatic-pill somatic-mono",
            style: {
              fontSize: 10,
              borderColor: it.in_stock ? "rgba(75, 99, 68, 0.35)" : "rgba(196, 108, 39, 0.5)",
              color: it.in_stock ? "var(--s-ink)" : "var(--s-amber)"
            },
            children: [
              it.planned_grams,
              "g ",
              it.name,
              " (",
              it.in_stock ? `${it.stock_grams}g left` : "Buy",
              ")"
            ]
          },
          it.food_id
        )) }),
        /* @__PURE__ */ jsxs8("div", { style: { display: "grid", gridTemplateColumns: "1fr 2fr", gap: 8, paddingTop: 4, borderTop: "1px solid var(--s-border)" }, children: [
          /* @__PURE__ */ jsx8(
            "button",
            {
              type: "button",
              onClick: () => startEditMeal(m),
              className: "somatic-btn somatic-btn-compact",
              children: "Edit Grams"
            }
          ),
          /* @__PURE__ */ jsx8(
            "button",
            {
              type: "button",
              disabled: busyId === `log_${m.id}`,
              onClick: async () => {
                setBusyId(`log_${m.id}`);
                try {
                  await onLogPlannedMeal(m.id);
                } finally {
                  setBusyId(null);
                }
              },
              className: m.logged_today ? "somatic-btn somatic-btn-compact" : "somatic-btn-primary somatic-btn-compact",
              style: m.logged_today ? { borderColor: "var(--s-sage)", color: "var(--s-sage)" } : void 0,
              children: m.logged_today ? /* @__PURE__ */ jsxs8(Fragment3, { children: [
                /* @__PURE__ */ jsx8(CheckIcon, { size: 13 }),
                /* @__PURE__ */ jsx8("span", { children: "Logged Today" })
              ] }) : /* @__PURE__ */ jsx8("span", { children: "Log & Deduct Pantry" })
            }
          )
        ] })
      ] }, m.id))
    ] }),
    /* @__PURE__ */ jsx8(
      SomaticModal,
      {
        open: editingMealId !== null,
        onClose: () => setEditingMealId(null),
        eyebrow: `Week ${weekNumber} \xB7 ${DAY_NAMES[selectedDay - 1]}`,
        title: "Edit Planned Meal Grams",
        footer: /* @__PURE__ */ jsx8(
          "button",
          {
            type: "button",
            disabled: editingMealId !== null && busyId === `edit_${editingMealId}`,
            onClick: saveEditMeal,
            className: "somatic-btn-primary",
            style: { width: "100%" },
            children: editingMealId !== null && busyId === `edit_${editingMealId}` ? "Saving\u2026" : "Save Meal Changes"
          }
        ),
        children: /* @__PURE__ */ jsxs8("div", { style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
          editItems.map((it, idx) => /* @__PURE__ */ jsxs8("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10 }, children: [
            /* @__PURE__ */ jsx8("span", { style: { fontSize: 13, fontWeight: 500, flex: 1, minWidth: 0 }, children: it.name }),
            /* @__PURE__ */ jsxs8("div", { style: { display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }, children: [
              /* @__PURE__ */ jsx8(
                "input",
                {
                  type: "number",
                  inputMode: "decimal",
                  step: "any",
                  min: 0,
                  value: it.planned_grams,
                  onChange: (e) => {
                    const v = Math.max(0, Number(e.target.value));
                    setEditItems((prev) => prev.map((x, i) => i === idx ? { ...x, planned_grams: v } : x));
                  },
                  className: "somatic-input somatic-mono",
                  style: { width: 92 }
                }
              ),
              /* @__PURE__ */ jsx8("span", { className: "somatic-mono", style: { fontSize: 12, color: "var(--s-muted)" }, children: "g" })
            ] })
          ] }, `${it.food_id}_${idx}`)),
          weekNumber < 24 && /* @__PURE__ */ jsxs8("label", { style: { display: "flex", alignItems: "center", gap: 8, fontSize: 12, color: "var(--s-muted)", marginTop: 4 }, children: [
            /* @__PURE__ */ jsx8(
              "input",
              {
                type: "checkbox",
                checked: applyFuture,
                onChange: (e) => setApplyFuture(e.target.checked)
              }
            ),
            /* @__PURE__ */ jsxs8("span", { children: [
              "Apply this change to Weeks ",
              weekNumber + 1,
              "\u201324 as well"
            ] })
          ] })
        ] })
      }
    ),
    subTab === "pantry" && /* @__PURE__ */ jsxs8("div", { className: "somatic-two-col", style: { display: "grid", gap: 14 }, children: [
      /* @__PURE__ */ jsxs8("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        /* @__PURE__ */ jsxs8("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center" }, children: [
          /* @__PURE__ */ jsxs8("div", { style: { display: "flex", alignItems: "center", gap: 6 }, children: [
            /* @__PURE__ */ jsx8(ShoppingBagIcon, { size: 17 }),
            /* @__PURE__ */ jsxs8("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: [
              "Week ",
              weekNumber,
              " Shopping List"
            ] })
          ] }),
          /* @__PURE__ */ jsxs8("span", { className: "somatic-mono", style: { fontSize: 13, fontWeight: 700, color: "var(--s-sage)" }, children: [
            "~\u20AC",
            plan.shopping_list.total_est_eur.toFixed(2)
          ] })
        ] }),
        /* @__PURE__ */ jsxs8("div", { className: "somatic-grid-responsive-2", style: { gap: 8 }, children: [
          /* @__PURE__ */ jsx8(
            "select",
            {
              value: selectedList,
              onChange: (e) => setSelectedList(e.target.value),
              "aria-label": "Apple Reminders list",
              className: "somatic-select",
              children: (plan.reminders.lists.length > 0 ? plan.reminders.lists : ["Family Shopping", "Reminders"]).map((ln) => /* @__PURE__ */ jsxs8("option", { value: ln, children: [
                "Reminders: ",
                ln
              ] }, ln))
            }
          ),
          /* @__PURE__ */ jsxs8(
            "button",
            {
              type: "button",
              disabled: busyId === "reminders" || plan.shopping_list.items.length === 0,
              onClick: handleExportReminders,
              className: "somatic-btn-primary",
              style: { whiteSpace: "nowrap" },
              children: [
                /* @__PURE__ */ jsx8(BellExportIcon, { size: 14 }),
                /* @__PURE__ */ jsx8("span", { children: busyId === "reminders" ? "Sending\u2026" : "Send to Reminders" })
              ]
            }
          )
        ] }),
        reminderMsg && /* @__PURE__ */ jsxs8("div", { className: reminderMsg.ok ? "somatic-banner-sage" : "somatic-banner-amber", style: { fontSize: 11, padding: "8px 10px" }, children: [
          /* @__PURE__ */ jsx8("div", { children: reminderMsg.text }),
          reminderMsg.fallback && /* @__PURE__ */ jsx8("pre", { style: { margin: "6px 0 0", fontSize: 10, whiteSpace: "pre-wrap" }, children: reminderMsg.fallback })
        ] }),
        plan.shopping_list.items.length === 0 ? /* @__PURE__ */ jsxs8("div", { className: "somatic-banner-sage", style: { fontSize: 12 }, children: [
          "Your pantry covers all items in Week ",
          weekNumber,
          "! Nothing needed right now."
        ] }) : /* @__PURE__ */ jsx8("div", { style: { display: "flex", flexDirection: "column", gap: 10, maxHeight: 420, overflowY: "auto" }, children: Object.entries(shoppingByStore).map(([store, items]) => /* @__PURE__ */ jsxs8("div", { style: { display: "flex", flexDirection: "column", gap: 5 }, children: [
          /* @__PURE__ */ jsxs8("div", { className: "somatic-mono", style: { fontSize: 11, fontWeight: 700, color: "var(--s-sage)" }, children: [
            store,
            " (",
            items.length,
            ")"
          ] }),
          items.map((it) => /* @__PURE__ */ jsxs8(
            "div",
            {
              style: {
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: 8,
                padding: "6px 9px",
                borderRadius: 10,
                border: "1px solid var(--s-border)",
                background: "var(--s-bg)",
                fontSize: 11
              },
              children: [
                /* @__PURE__ */ jsxs8("div", { style: { minWidth: 0, flex: 1 }, children: [
                  /* @__PURE__ */ jsx8("div", { style: { fontWeight: 600 }, children: it.name }),
                  /* @__PURE__ */ jsxs8("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: [
                    "Need ",
                    it.deficit_grams,
                    "g (",
                    it.packs_to_buy,
                    " pack) \xB7 Have ",
                    it.stock_grams,
                    "g"
                  ] })
                ] }),
                /* @__PURE__ */ jsxs8("div", { style: { display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }, children: [
                  /* @__PURE__ */ jsxs8("span", { className: "somatic-mono", style: { fontWeight: 600 }, children: [
                    "~\u20AC",
                    it.est_cost_eur.toFixed(2)
                  ] }),
                  /* @__PURE__ */ jsx8(
                    "button",
                    {
                      type: "button",
                      onClick: () => onRestockPantry([{ food_id: it.food_id, grams: it.deficit_grams, store: it.store }], "add"),
                      className: "somatic-chip",
                      style: { fontSize: 10, minHeight: 36, padding: "2px 7px", color: "var(--s-sage)", borderColor: "var(--s-sage)" },
                      children: "Bought"
                    }
                  )
                ] })
              ]
            },
            it.food_id
          ))
        ] }, store)) })
      ] }),
      /* @__PURE__ */ jsxs8("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        /* @__PURE__ */ jsxs8("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center" }, children: [
          /* @__PURE__ */ jsxs8("div", { style: { display: "flex", alignItems: "center", gap: 6 }, children: [
            /* @__PURE__ */ jsx8(PantryBoxIcon, { size: 17 }),
            /* @__PURE__ */ jsx8("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Live Pantry Stock" })
          ] }),
          /* @__PURE__ */ jsxs8("div", { style: { display: "flex", gap: 4 }, children: [
            /* @__PURE__ */ jsx8(
              "button",
              {
                type: "button",
                onClick: () => setPantryFilter("all"),
                className: `somatic-chip ${pantryFilter === "all" ? "somatic-chip-active" : ""}`,
                style: { fontSize: 10, minHeight: 36, padding: "2px 8px" },
                children: "All"
              }
            ),
            /* @__PURE__ */ jsx8(
              "button",
              {
                type: "button",
                onClick: () => setPantryFilter("needed"),
                className: `somatic-chip ${pantryFilter === "needed" ? "somatic-chip-active" : ""}`,
                style: { fontSize: 10, minHeight: 36, padding: "2px 8px" },
                children: "In Plan"
              }
            )
          ] })
        ] }),
        /* @__PURE__ */ jsxs8("div", { style: { padding: 10, borderRadius: 12, border: "1px solid var(--s-border)", background: "var(--s-bg)", display: "flex", flexDirection: "column", gap: 8 }, children: [
          /* @__PURE__ */ jsx8("div", { style: { fontSize: 11, fontWeight: 600 }, children: "Quick Add Bought Grocery" }),
          /* @__PURE__ */ jsx8(
            "input",
            {
              type: "text",
              placeholder: "Product name (e.g. Chicken Breast)",
              value: newItemName,
              onChange: (e) => setNewItemName(e.target.value),
              className: "somatic-input"
            }
          ),
          /* @__PURE__ */ jsxs8("div", { className: "somatic-grid-2", children: [
            /* @__PURE__ */ jsx8(
              "input",
              {
                type: "number",
                inputMode: "numeric",
                placeholder: "Grams",
                value: newItemGrams,
                onChange: (e) => setNewItemGrams(e.target.value),
                className: "somatic-input somatic-mono"
              }
            ),
            /* @__PURE__ */ jsx8(
              "input",
              {
                type: "number",
                inputMode: "decimal",
                step: "0.1",
                placeholder: "Price (\u20AC)",
                value: newItemPrice,
                onChange: (e) => setNewItemPrice(e.target.value),
                className: "somatic-input somatic-mono"
              }
            )
          ] }),
          /* @__PURE__ */ jsxs8("div", { className: "somatic-grid-2", children: [
            /* @__PURE__ */ jsxs8("select", { value: newItemStore, onChange: (e) => setNewItemStore(e.target.value), className: "somatic-select", children: [
              /* @__PURE__ */ jsx8("option", { value: "Mercadona", children: "Mercadona" }),
              /* @__PURE__ */ jsx8("option", { value: "Lidl", children: "Lidl" }),
              /* @__PURE__ */ jsx8("option", { value: "Rossmann", children: "Rossmann" }),
              /* @__PURE__ */ jsx8("option", { value: "Carrefour", children: "Carrefour" })
            ] }),
            /* @__PURE__ */ jsx8(
              "button",
              {
                type: "button",
                disabled: !newItemName.trim() || busyId === "custom_restock",
                onClick: handleAddCustomRestock,
                className: "somatic-btn-primary",
                children: "+ Restock"
              }
            )
          ] })
        ] }),
        /* @__PURE__ */ jsx8("div", { style: { display: "flex", flexDirection: "column", gap: 6, maxHeight: 340, overflowY: "auto" }, children: filteredPantry.map((p) => /* @__PURE__ */ jsxs8(
          "div",
          {
            style: {
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 8,
              padding: "6px 9px",
              borderRadius: 10,
              border: "1px solid var(--s-border)",
              background: "var(--s-bg)",
              fontSize: 11
            },
            children: [
              /* @__PURE__ */ jsxs8("div", { style: { minWidth: 0, flex: 1 }, children: [
                /* @__PURE__ */ jsx8("div", { style: { fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: p.name }),
                /* @__PURE__ */ jsxs8("div", { className: "somatic-mono", style: { fontSize: 10, color: p.stock_grams < p.weekly_need_grams ? "var(--s-amber)" : "var(--s-muted)" }, children: [
                  "Stock: ",
                  /* @__PURE__ */ jsxs8("strong", { children: [
                    p.stock_grams,
                    "g"
                  ] }),
                  " \xB7 Wk need: ",
                  p.weekly_need_grams,
                  "g \xB7 ",
                  p.default_store
                ] })
              ] }),
              /* @__PURE__ */ jsxs8("div", { style: { display: "flex", alignItems: "center", gap: 4, flexShrink: 0 }, children: [
                /* @__PURE__ */ jsx8(
                  "button",
                  {
                    type: "button",
                    onClick: () => onRestockPantry([{ food_id: p.food_id, grams: Math.max(0, p.stock_grams - 100) }], "set"),
                    "aria-label": `Decrease ${p.name}`,
                    className: "somatic-chip",
                    style: { minHeight: 36, padding: "2px 6px", color: "var(--s-ink)" },
                    children: /* @__PURE__ */ jsx8(MinusIcon, { size: 11 })
                  }
                ),
                /* @__PURE__ */ jsxs8(
                  "button",
                  {
                    type: "button",
                    onClick: () => onRestockPantry([{ food_id: p.food_id, grams: p.default_pack_grams }], "add"),
                    "aria-label": `Add pack of ${p.name}`,
                    className: "somatic-chip",
                    style: { minHeight: 36, padding: "2px 7px", color: "var(--s-sage)", borderColor: "var(--s-sage)", fontSize: 10 },
                    children: [
                      /* @__PURE__ */ jsx8(PlusIcon, { size: 11 }),
                      "Pack"
                    ]
                  }
                )
              ] })
            ]
          },
          p.food_id
        )) })
      ] })
    ] }),
    subTab === "audit" && /* @__PURE__ */ jsxs8("div", { className: "somatic-two-col", style: { display: "grid", gap: 14 }, children: [
      /* @__PURE__ */ jsxs8("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        /* @__PURE__ */ jsxs8("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
          /* @__PURE__ */ jsx8(FlaskAuditIcon, { size: 17 }),
          /* @__PURE__ */ jsx8("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "NOVA Processing & Additives Audit" })
        ] }),
        /* @__PURE__ */ jsx8("div", { style: { display: "flex", flexDirection: "column", gap: 6 }, children: ["1", "2", "3", "4"].map((grp) => {
          const pct = plan.audit.nova_kcal_pct[grp] ?? 0;
          const meta = NOVA_LABELS[grp];
          return /* @__PURE__ */ jsxs8("div", { style: { fontSize: 11 }, children: [
            /* @__PURE__ */ jsxs8("div", { style: { display: "flex", justifyContent: "space-between", marginBottom: 3 }, children: [
              /* @__PURE__ */ jsx8("span", { children: meta.label }),
              /* @__PURE__ */ jsxs8("span", { className: "somatic-mono", style: { fontWeight: 600 }, children: [
                pct,
                "%"
              ] })
            ] }),
            /* @__PURE__ */ jsx8("div", { style: { height: 6, borderRadius: 99, background: "var(--s-bg)", overflow: "hidden", border: "1px solid var(--s-border)" }, children: /* @__PURE__ */ jsx8("div", { style: { width: `${pct}%`, height: "100%", background: meta.color } }) })
          ] }, grp);
        }) }),
        /* @__PURE__ */ jsxs8("div", { children: [
          /* @__PURE__ */ jsxs8("div", { style: { fontSize: 12, fontWeight: 600, marginBottom: 6 }, children: [
            "Additives / Chemicals Consumed Today (",
            plan.audit.additives_tally.length,
            ")"
          ] }),
          plan.audit.additives_tally.length === 0 ? /* @__PURE__ */ jsx8("div", { className: "somatic-banner-sage", style: { fontSize: 11 }, children: "Zero synthetic preservatives, emulsifiers, or artificial sweeteners logged today." }) : /* @__PURE__ */ jsx8("div", { style: { display: "flex", flexDirection: "column", gap: 6 }, children: plan.audit.additives_tally.map((a) => /* @__PURE__ */ jsxs8(
            "div",
            {
              style: {
                padding: "7px 10px",
                borderRadius: 10,
                border: `1px solid ${a.risk === "moderate" ? "rgba(196, 108, 39, 0.45)" : "var(--s-border)"}`,
                background: "var(--s-bg)",
                fontSize: 11
              },
              children: [
                /* @__PURE__ */ jsxs8("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center" }, children: [
                  /* @__PURE__ */ jsxs8("strong", { children: [
                    a.code,
                    " \xB7 ",
                    a.name
                  ] }),
                  /* @__PURE__ */ jsxs8("span", { className: "somatic-mono", style: { fontSize: 10, color: a.risk === "moderate" ? "var(--s-amber)" : "var(--s-muted)" }, children: [
                    a.risk,
                    " \xB7 ",
                    a.count,
                    "\xD7"
                  ] })
                ] }),
                a.sources && a.sources.length > 0 && /* @__PURE__ */ jsxs8("div", { style: { fontSize: 10, color: "var(--s-muted)", marginTop: 2 }, children: [
                  "From: ",
                  a.sources.join(", ")
                ] })
              ]
            },
            a.code
          )) })
        ] })
      ] }),
      /* @__PURE__ */ jsxs8("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
        /* @__PURE__ */ jsx8("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Per-Food Ingredients & Sugar Breakdown" }),
        plan.audit.food_entries_audit.length === 0 ? /* @__PURE__ */ jsx8("p", { style: { fontSize: 12, color: "var(--s-muted)", margin: 0 }, children: "Log any food or planned meal to inspect exact ingredients, natural vs. added sugar, sodium, and NOVA score." }) : /* @__PURE__ */ jsx8("div", { style: { display: "flex", flexDirection: "column", gap: 8, maxHeight: 440, overflowY: "auto" }, children: plan.audit.food_entries_audit.map((item, idx) => /* @__PURE__ */ jsxs8(
          "div",
          {
            style: {
              padding: 10,
              borderRadius: 12,
              border: "1px solid var(--s-border)",
              background: "var(--s-bg)",
              fontSize: 11,
              display: "flex",
              flexDirection: "column",
              gap: 4
            },
            children: [
              /* @__PURE__ */ jsxs8("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }, children: [
                /* @__PURE__ */ jsxs8("strong", { children: [
                  item.grams,
                  "g ",
                  item.food_name
                ] }),
                /* @__PURE__ */ jsxs8(
                  "span",
                  {
                    className: "somatic-pill somatic-mono",
                    style: {
                      fontSize: 9,
                      padding: "2px 7px",
                      borderColor: NOVA_LABELS[String(item.nova_group)]?.color,
                      color: NOVA_LABELS[String(item.nova_group)]?.color
                    },
                    children: [
                      "NOVA ",
                      item.nova_group
                    ]
                  }
                )
              ] }),
              /* @__PURE__ */ jsxs8("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: [
                item.kcal,
                " kcal \xB7 Sugar ",
                item.sugar_g,
                "g (Added ",
                item.added_sugar_g,
                "g) \xB7 Na ",
                item.sodium_mg,
                "mg"
              ] }),
              item.natural_sugar_note && /* @__PURE__ */ jsx8("div", { style: { fontSize: 10, color: "var(--s-sage)" }, children: item.natural_sugar_note }),
              /* @__PURE__ */ jsxs8("div", { style: { fontSize: 10, color: "var(--s-muted)", lineHeight: 1.4 }, children: [
                /* @__PURE__ */ jsx8("strong", { children: "Ingredients:" }),
                " ",
                item.ingredients_text
              ] })
            ]
          },
          `${item.food_name}-${idx}`
        )) })
      ] })
    ] })
  ] });
}

// src/components/TrainView.tsx
import { useEffect as useEffect5, useRef as useRef3, useState as useState5 } from "react";

// src/workoutProgram.ts
var PROGRAM_START_DATE = "2026-11-23";
var STRETCH_ROUTINE_STEPS = [
  {
    id: "warm_up",
    stepNumber: 1,
    label: "1. Gentle Warm-Up (1\u20132m)",
    title: "Gentle Warm-Up",
    durationSec: 90,
    row: 0,
    col: 0,
    cue: "March lightly in place, swing arms easily, and open ribcage with slow nasal breaths.",
    focusArea: "Full Body / Circulation"
  },
  {
    id: "neck_side",
    stepNumber: 2,
    label: "2. Neck Side Stretch (1m)",
    title: "Neck Side Stretch",
    durationSec: 60,
    row: 0,
    col: 1,
    cue: "Drop right ear gently toward right shoulder for 30s, then switch sides without forcing.",
    focusArea: "Cervical Spine & Upper Traps"
  },
  {
    id: "wrist_finger",
    stepNumber: 3,
    label: "3. Wrist & Finger Stretch (1m)",
    title: "Wrist & Finger Stretch",
    durationSec: 60,
    row: 1,
    col: 0,
    cue: "Extend one arm forward, gently draw fingers back for 30s, then switch hands.",
    focusArea: "Forearms & Wrists"
  },
  {
    id: "seated_chest",
    stepNumber: 4,
    label: "4. Seated Chest Opener (1m)",
    title: "Seated Chest Opener",
    durationSec: 60,
    row: 1,
    col: 1,
    cue: "Sit tall with hands behind hips, lift sternum gently, and roll shoulders back.",
    focusArea: "Chest & Front Delts"
  },
  {
    id: "cat_cow",
    stepNumber: 5,
    label: "5. Cat-Cow (1\u20132m)",
    title: "Cat-Cow",
    durationSec: 90,
    row: 2,
    col: 0,
    cue: "Inhale to arch spine and lift chest; exhale to round spine smoothly segment by segment.",
    focusArea: "Thoracic & Lumbar Spine"
  },
  {
    id: "knees_to_chest",
    stepNumber: 6,
    label: "6. Knees-to-Chest (1m)",
    title: "Knees-to-Chest",
    durationSec: 60,
    row: 2,
    col: 1,
    cue: "Lie on back, hug both knees softly toward chest, keep lower back flat on mat.",
    focusArea: "Lower Back & Glutes"
  },
  {
    id: "glute_bridge",
    stepNumber: 7,
    label: "7. Glute Bridge (1m)",
    title: "Glute Bridge",
    durationSec: 60,
    row: 3,
    col: 0,
    cue: "Drive through heels, squeeze glutes at the top for 2\u20133s without over-arching lumbar spine.",
    focusArea: "Glutes & Hip Flexors"
  },
  {
    id: "reclined_twist",
    stepNumber: 8,
    label: "8. Reclined Spinal Twist (2m)",
    title: "Reclined Spinal Twist",
    durationSec: 120,
    row: 3,
    col: 1,
    cue: "Drop bent knees gently to one side for 60s, keep shoulders grounded, then switch sides.",
    focusArea: "Lumbar Spine & Obliques"
  },
  {
    id: "inner_thigh",
    stepNumber: 9,
    label: "9. Inner Thigh Stretch (1m)",
    title: "Inner Thigh Stretch",
    durationSec: 60,
    row: 4,
    col: 0,
    cue: "Lie on back, open legs comfortably into a wide V, relax inner thighs on each exhale.",
    focusArea: "Adductors & Hips"
  },
  {
    id: "childs_pose",
    stepNumber: 10,
    label: "10. Child\u2019s Pose (1m)",
    title: "Child\u2019s Pose",
    durationSec: 60,
    row: 4,
    col: 1,
    cue: "Sit hips back toward heels, reach arms long forward, breathe wide into lower ribs.",
    focusArea: "Lats, Shoulders & Back"
  },
  {
    id: "low_lunge",
    stepNumber: 11,
    label: "11. Low Lunge (2m)",
    title: "Low Lunge",
    durationSec: 120,
    row: 5,
    col: 0,
    cue: "Step one foot forward, sink hips gently forward 60s per side with upright torso.",
    focusArea: "Hip Flexors & Quads"
  },
  {
    id: "calf_ankle",
    stepNumber: 12,
    label: "12. Calf & Ankle Stretch (1m)",
    title: "Calf & Ankle Stretch",
    durationSec: 60,
    row: 5,
    col: 1,
    cue: "Extend front heel down and hinge slightly for 30s per leg to decompress calves and ankles.",
    focusArea: "Calves, Achilles & Ankles"
  }
];
var exImg = (id) => `/apps/somatic/api/assets/exercises/${id}.png`;
var HOME_STRENGTH_DAYS = [
  {
    id: "day_1",
    weekdayNumber: 1,
    shortLabel: "Day 1 \xB7 Mon",
    title: "Day 1 (Mon) \xB7 Heavy Bench, Back & Arms",
    subtitle: "33 min max \xB7 3 alternating supersets \xB7 Bench Press (start 42 kg \u2192 100 kg) & Strict DB Curl (10 kg \u2192 25 kg)",
    posterUrl: "/apps/somatic/api/assets/day1_mon_croc.jpg",
    targetDurationMin: 33,
    met: 5.4,
    supersets: [
      {
        id: "d1_s1",
        label: "Superset 1 \xB7 Chest & Lats (12 min)",
        restNote: "Alternate A \u2192 B, then rest 60s. Add +1 rep/week until top of range, then +2 kg.",
        exercises: [
          {
            id: "bench_press",
            name: "Barbell Bench Press",
            equipment: "Bench Press",
            targetSets: 4,
            repRange: "6\u201310",
            defaultReps: 8,
            defaultWeightKg: 42,
            weightStepKg: 2,
            met: 5.4,
            defaultMin: 7,
            primary_muscles: ["chest", "front_delts", "triceps"],
            secondary_muscles: ["side_delts"],
            cue: "2s controlled descent to mid-chest, planted feet, drive explosively. Home bench cap: 50 kg.",
            slotFilename: "bench_press.png",
            imageUrl: exImg("bench_press"),
            isGoalLift: "bench_press"
          },
          {
            id: "single_arm_db_row",
            name: "Single-Arm Bench Dumbbell Row",
            equipment: "Bench + DB",
            targetSets: 4,
            repRange: "8\u201312 / side",
            defaultReps: 10,
            defaultWeightKg: 14,
            weightStepKg: 1,
            met: 5,
            defaultMin: 6,
            primary_muscles: ["lats", "rhomboids", "biceps"],
            secondary_muscles: ["rear_delts", "forearms"],
            cue: "Brace free hand on bench, pull elbow toward hip pocket, pause 1s at top.",
            slotFilename: "single_arm_db_row.png",
            imageUrl: exImg("single_arm_db_row")
          }
        ]
      },
      {
        id: "d1_s2",
        label: "Superset 2 \xB7 Posterior Chain & Shoulders (11 min)",
        restNote: "Alternate A \u2192 B, then rest 60s.",
        exercises: [
          {
            id: "db_rdl",
            name: "Dumbbell Romanian Deadlift (RDL)",
            equipment: "Dumbbells",
            targetSets: 3,
            repRange: "10\u201312",
            defaultReps: 10,
            defaultWeightKg: 14,
            weightStepKg: 1,
            met: 5.5,
            defaultMin: 6,
            primary_muscles: ["hamstrings", "glutes", "lower_back"],
            secondary_muscles: ["forearms", "traps"],
            cue: "Push hips straight back keeping DBs shaved along thighs; feel deep hamstring stretch.",
            slotFilename: "db_rdl.png",
            imageUrl: exImg("db_rdl")
          },
          {
            id: "db_overhead_press",
            name: "Dumbbell Overhead Shoulder Press",
            equipment: "Dumbbells",
            targetSets: 3,
            repRange: "8\u201312",
            defaultReps: 9,
            defaultWeightKg: 10,
            weightStepKg: 1,
            met: 5,
            defaultMin: 5,
            primary_muscles: ["front_delts", "side_delts", "triceps"],
            secondary_muscles: ["traps", "tva_core"],
            cue: "Ribcage stacked over pelvis, press smoothly overhead without flaring lower back.",
            slotFilename: "db_overhead_press.png",
            imageUrl: exImg("db_overhead_press")
          }
        ]
      },
      {
        id: "d1_s3",
        label: "Superset 3 \xB7 Biceps & Triceps Finisher (10 min)",
        restNote: "Minimal 45\u201360s rest between arm pairs.",
        exercises: [
          {
            id: "db_bicep_curl",
            name: "Strict Dumbbell Bicep Curl",
            equipment: "Dumbbells",
            targetSets: 3,
            repRange: "8\u201312",
            defaultReps: 10,
            defaultWeightKg: 10,
            weightStepKg: 1,
            met: 4.5,
            defaultMin: 5,
            primary_muscles: ["biceps", "forearms"],
            secondary_muscles: [],
            cue: "Elbows pinned to ribs, zero torso swing, full extension at bottom. Goal: 25 kg.",
            slotFilename: "db_bicep_curl.png",
            imageUrl: exImg("db_bicep_curl"),
            isGoalLift: "db_bicep_curl"
          },
          {
            id: "db_tricep_extension",
            name: "Overhead Dumbbell Tricep Extension",
            equipment: "Dumbbells",
            targetSets: 3,
            repRange: "10\u201312",
            defaultReps: 12,
            defaultWeightKg: 10,
            weightStepKg: 1,
            met: 4.5,
            defaultMin: 4,
            primary_muscles: ["triceps"],
            secondary_muscles: ["front_delts"],
            cue: "Keep elbows pointing forward/up, lower slowly behind head for long-head stretch.",
            slotFilename: "db_tricep_extension.png",
            imageUrl: exImg("db_tricep_extension")
          }
        ]
      }
    ]
  },
  {
    id: "day_2",
    weekdayNumber: 3,
    shortLabel: "Day 2 \xB7 Wed",
    title: "Day 2 (Wed) \xB7 Legs, V-Taper Shoulders & Forearms",
    subtitle: "32 min max \xB7 Unilateral leg hypertrophy, upper back width & lateral delts",
    posterUrl: "/apps/somatic/api/assets/day2_wed_croc.jpg",
    targetDurationMin: 32,
    met: 5.5,
    supersets: [
      {
        id: "d2_s1",
        label: "Superset 1 \xB7 Quads, Glutes & Upper Back (12 min)",
        restNote: "Alternate A \u2192 B, then rest 60s.",
        exercises: [
          {
            id: "bulgarian_split_squat",
            name: "Dumbbell Bulgarian Split Squat",
            equipment: "Bench + DB",
            targetSets: 3,
            repRange: "8\u201312 / leg",
            defaultReps: 10,
            defaultWeightKg: 10,
            weightStepKg: 1,
            met: 5.6,
            defaultMin: 7,
            primary_muscles: ["quads", "glutes"],
            secondary_muscles: ["hamstrings", "obliques", "calves"],
            cue: "Rear laces on bench, drop back knee down and slightly back, drive through front heel.",
            slotFilename: "bulgarian_split_squat.png",
            imageUrl: exImg("bulgarian_split_squat")
          },
          {
            id: "chest_supported_db_row",
            name: "Bent-Over / Chest-Supported DB Row",
            equipment: "Bench + DB",
            targetSets: 3,
            repRange: "10\u201312",
            defaultReps: 12,
            defaultWeightKg: 12,
            weightStepKg: 1,
            met: 5,
            defaultMin: 5,
            primary_muscles: ["rhomboids", "lats", "rear_delts"],
            secondary_muscles: ["biceps", "traps", "forearms"],
            cue: "Pull shoulder blades together and down; avoid shrugging toward ears.",
            slotFilename: "chest_supported_db_row.png",
            imageUrl: exImg("chest_supported_db_row")
          }
        ]
      },
      {
        id: "d2_s2",
        label: "Superset 2 \xB7 Paused Press & Lateral Cap (11 min)",
        restNote: "Alternate A \u2192 B, then rest 60s.",
        exercises: [
          {
            id: "db_bench_press",
            name: "Dumbbell Bench Press (1s Pause)",
            equipment: "Bench + DB",
            targetSets: 3,
            repRange: "10\u201312",
            defaultReps: 10,
            defaultWeightKg: 14,
            weightStepKg: 1,
            met: 5.2,
            defaultMin: 6,
            primary_muscles: ["chest", "front_delts", "triceps"],
            secondary_muscles: ["side_delts"],
            cue: "Deep stretch at chest with 1s pause, elbows tucked ~45 deg to protect shoulders.",
            slotFilename: "db_bench_press.png",
            imageUrl: exImg("db_bench_press")
          },
          {
            id: "db_lateral_raise",
            name: "Dumbbell Lateral Raises",
            equipment: "Dumbbells",
            targetSets: 3,
            repRange: "12\u201315",
            defaultReps: 14,
            defaultWeightKg: 6,
            weightStepKg: 1,
            met: 4.5,
            defaultMin: 5,
            primary_muscles: ["side_delts"],
            secondary_muscles: ["front_delts", "traps"],
            cue: "Lead with elbows slightly forward in the scapular plane; control the 2s lowering.",
            slotFilename: "db_lateral_raise.png",
            imageUrl: exImg("db_lateral_raise")
          }
        ]
      },
      {
        id: "d2_s3",
        label: "Superset 3 \xB7 Forearms & Calves (9 min)",
        restNote: "Alternate A \u2192 B with 45s rest.",
        exercises: [
          {
            id: "db_hammer_curl",
            name: "Dumbbell Hammer Curl",
            equipment: "Dumbbells",
            targetSets: 3,
            repRange: "10\u201312",
            defaultReps: 12,
            defaultWeightKg: 10,
            weightStepKg: 1,
            met: 4.5,
            defaultMin: 5,
            primary_muscles: ["forearms", "biceps"],
            secondary_muscles: [],
            cue: "Neutral palms-in grip builds brachialis & forearm thickness cleanly.",
            slotFilename: "db_hammer_curl.png",
            imageUrl: exImg("db_hammer_curl")
          },
          {
            id: "calf_raise",
            name: "Single-Leg Dumbbell Calf Raise",
            equipment: "Dumbbells",
            targetSets: 3,
            repRange: "15\u201320 / leg",
            defaultReps: 16,
            defaultWeightKg: 12,
            weightStepKg: 2,
            met: 4,
            defaultMin: 4,
            primary_muscles: ["calves", "tibialis"],
            secondary_muscles: [],
            cue: "Full 2s stretch at bottom, pause 1s at peak contraction.",
            slotFilename: "calf_raise.png",
            imageUrl: exImg("calf_raise")
          }
        ]
      }
    ]
  },
  {
    id: "day_3",
    weekdayNumber: 5,
    shortLabel: "Day 3 \xB7 Fri",
    title: "Day 3 (Fri) \xB7 Bench Strength, Posterior & Arms",
    subtitle: "34 min max \xB7 Second weekly bench & curl frequency for rapid progression",
    posterUrl: "/apps/somatic/api/assets/day3_fri_croc.jpg",
    targetDurationMin: 34,
    met: 5.5,
    supersets: [
      {
        id: "d3_s1",
        label: "Superset 1 \xB7 Bench Press & Squat Pattern (12 min)",
        restNote: "Alternate A \u2192 B, then rest 60s.",
        exercises: [
          {
            id: "bench_press",
            name: "Barbell Bench Press",
            equipment: "Bench Press",
            targetSets: 4,
            repRange: "6\u201310",
            defaultReps: 8,
            defaultWeightKg: 42,
            weightStepKg: 2,
            met: 5.4,
            defaultMin: 7,
            primary_muscles: ["chest", "front_delts", "triceps"],
            secondary_muscles: ["side_delts"],
            cue: "Beat Monday by +1 rep or +2 kg when ready. Tight upper back on bench.",
            slotFilename: "bench_press.png",
            imageUrl: exImg("bench_press"),
            isGoalLift: "bench_press"
          },
          {
            id: "db_goblet_squat",
            name: "Dumbbell Goblet Squat",
            equipment: "Dumbbells",
            targetSets: 3,
            repRange: "10\u201312",
            defaultReps: 12,
            defaultWeightKg: 16,
            weightStepKg: 2,
            met: 5.5,
            defaultMin: 6,
            primary_muscles: ["quads", "glutes"],
            secondary_muscles: ["tva_core", "abs_rectus"],
            cue: "Hold heavy DB tight at collarbone, elbows inside knees, full depth.",
            slotFilename: "db_goblet_squat.png",
            imageUrl: exImg("db_goblet_squat")
          }
        ]
      },
      {
        id: "d3_s2",
        label: "Superset 2 \xB7 Rear Delts & Glutes/Hips (11 min)",
        restNote: "Alternate A \u2192 B, then rest 60s.",
        exercises: [
          {
            id: "db_rear_delt_fly",
            name: "Dumbbell Rear-Delt Flyes (on Bench)",
            equipment: "Bench + DB",
            targetSets: 3,
            repRange: "12\u201315",
            defaultReps: 15,
            defaultWeightKg: 6,
            weightStepKg: 1,
            met: 4.5,
            defaultMin: 5,
            primary_muscles: ["rear_delts", "rhomboids"],
            secondary_muscles: ["traps"],
            cue: "Sweep arms wide with soft elbows; balances heavy benching for posture.",
            slotFilename: "db_rear_delt_fly.png",
            imageUrl: exImg("db_rear_delt_fly")
          },
          {
            id: "db_hip_thrust",
            name: "Bench Dumbbell Hip Thrust",
            equipment: "Bench + DB",
            targetSets: 3,
            repRange: "10\u201312",
            defaultReps: 12,
            defaultWeightKg: 18,
            weightStepKg: 2,
            met: 5,
            defaultMin: 6,
            primary_muscles: ["glutes", "hamstrings"],
            secondary_muscles: ["lower_back"],
            cue: "Upper back across bench, chin tucked, drive hips to full lock with 1s squeeze.",
            slotFilename: "db_hip_thrust.png",
            imageUrl: exImg("db_hip_thrust")
          }
        ]
      },
      {
        id: "d3_s3",
        label: "Superset 3 \xB7 Bicep Curl & Visceral Core (11 min)",
        restNote: "Alternate A \u2192 B, then rest 45\u201360s.",
        exercises: [
          {
            id: "db_bicep_curl",
            name: "Strict Dumbbell Bicep Curl",
            equipment: "Dumbbells",
            targetSets: 3,
            repRange: "8\u201312",
            defaultReps: 10,
            defaultWeightKg: 10,
            weightStepKg: 1,
            met: 4.5,
            defaultMin: 5,
            primary_muscles: ["biceps", "forearms"],
            secondary_muscles: [],
            cue: "Second weekly arm stimulus toward your 25 kg DB Curl milestone.",
            slotFilename: "db_bicep_curl.png",
            imageUrl: exImg("db_bicep_curl"),
            isGoalLift: "db_bicep_curl"
          },
          {
            id: "weighted_plank",
            name: "Weighted Plank / Dead Bug",
            equipment: "Bodyweight / DB",
            targetSets: 3,
            repRange: "40s hold",
            defaultReps: 40,
            defaultWeightKg: 0,
            weightStepKg: 2,
            isTimedSec: true,
            met: 4,
            defaultMin: 5,
            primary_muscles: ["tva_core", "abs_rectus", "obliques"],
            secondary_muscles: ["front_delts"],
            cue: "Draw navel gently inward and squeeze glutes \u2014 zero lower-back sag.",
            slotFilename: "weighted_plank.png",
            imageUrl: exImg("weighted_plank")
          }
        ]
      }
    ]
  }
];

// src/components/IntervalTimerModal.tsx
import { jsx as jsx9, jsxs as jsxs9 } from "react/jsx-runtime";
function formatClock(sec) {
  const safe = Math.max(0, Math.round(sec));
  const m = Math.floor(safe / 60);
  const s = safe % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}
function IntervalTimerModal({
  open,
  onClose,
  title,
  eyebrow,
  maxWidth = 480,
  totalSeconds,
  secondsLeft,
  running,
  centerLabel,
  statusLabel,
  accentColor = "var(--s-sage)",
  ringSize = 148,
  strokeWidth = 10,
  stepTitle,
  stepSubtitle,
  stepMeta,
  totalSteps = 0,
  currentStepIndex = 0,
  completedStepIndices = [],
  onJumpStep,
  visualSlot,
  nextStepPreview,
  controlsSlot,
  onToggleRunning,
  primaryActionLabel,
  onPrevStep,
  prevDisabled = false,
  onNextStep,
  nextLabel = "Next",
  onFinishNow,
  finishLabel = "Mark Complete & Close",
  footerNote
}) {
  const safeTotal = Math.max(1, totalSeconds);
  const clampedLeft = Math.max(0, Math.min(safeTotal, secondsLeft));
  const progress = (safeTotal - clampedLeft) / safeTotal;
  const radius = (ringSize - strokeWidth * 2) / 2;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - progress);
  const completedSet = new Set(completedStepIndices);
  const resolvedCenter = centerLabel ?? formatClock(secondsLeft);
  const resolvedStatus = statusLabel ?? (clampedLeft === 0 ? "DONE" : running ? "ACTIVE" : "PAUSED");
  const resolvedPrimaryLabel = primaryActionLabel ?? (running ? "Pause" : "Start");
  const modalFooter = /* @__PURE__ */ jsxs9("div", { style: { display: "flex", flexDirection: "column", gap: 8 }, children: [
    /* @__PURE__ */ jsxs9("div", { style: { display: "flex", flexWrap: "wrap", gap: 8 }, children: [
      onPrevStep && /* @__PURE__ */ jsx9(
        "button",
        {
          type: "button",
          disabled: prevDisabled,
          onClick: onPrevStep,
          className: "somatic-btn-ghost",
          style: { opacity: prevDisabled ? 0.45 : 1 },
          children: "Prev"
        }
      ),
      /* @__PURE__ */ jsx9(
        "button",
        {
          type: "button",
          onClick: onToggleRunning,
          className: "somatic-btn-primary",
          style: { flex: 1, minWidth: 140 },
          children: resolvedPrimaryLabel
        }
      ),
      onNextStep && /* @__PURE__ */ jsx9(
        "button",
        {
          type: "button",
          onClick: onNextStep,
          className: "somatic-btn-ghost",
          children: nextLabel
        }
      )
    ] }),
    onFinishNow && /* @__PURE__ */ jsx9(
      "button",
      {
        type: "button",
        onClick: onFinishNow,
        className: "somatic-btn-ghost",
        style: { width: "100%" },
        children: finishLabel
      }
    )
  ] });
  return /* @__PURE__ */ jsx9(
    SomaticModal,
    {
      open,
      onClose,
      title,
      eyebrow,
      maxWidth,
      footer: modalFooter,
      children: /* @__PURE__ */ jsxs9("div", { style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        totalSteps > 1 && /* @__PURE__ */ jsx9("div", { style: { display: "flex", gap: 4 }, children: Array.from({ length: totalSteps }, (_, idx) => {
          const isCurrent = idx === currentStepIndex;
          const isDone = completedSet.has(idx);
          return /* @__PURE__ */ jsx9(
            "button",
            {
              type: "button",
              onClick: onJumpStep ? () => onJumpStep(idx) : void 0,
              "aria-label": `Step ${idx + 1}`,
              style: {
                flex: 1,
                height: 8,
                borderRadius: 99,
                border: "none",
                padding: 0,
                cursor: onJumpStep ? "pointer" : "default",
                background: isCurrent ? accentColor : isDone ? "var(--s-sage)" : "var(--s-border)"
              }
            },
            idx
          );
        }) }),
        visualSlot,
        /* @__PURE__ */ jsxs9(
          "div",
          {
            style: {
              display: "flex",
              alignItems: "center",
              gap: 14,
              padding: 12,
              borderRadius: 14,
              border: "1px solid var(--s-border)",
              background: "var(--s-bg)"
            },
            children: [
              /* @__PURE__ */ jsxs9(
                "div",
                {
                  style: {
                    position: "relative",
                    width: ringSize,
                    height: ringSize,
                    flexShrink: 0,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center"
                  },
                  children: [
                    /* @__PURE__ */ jsxs9(
                      "svg",
                      {
                        width: ringSize,
                        height: ringSize,
                        viewBox: `0 0 ${ringSize} ${ringSize}`,
                        "aria-label": `Timer ${resolvedCenter} ${resolvedStatus}`,
                        style: { display: "block" },
                        children: [
                          /* @__PURE__ */ jsx9(
                            "circle",
                            {
                              cx: ringSize / 2,
                              cy: ringSize / 2,
                              r: radius,
                              fill: "var(--s-surface)",
                              stroke: "var(--s-border)",
                              strokeWidth
                            }
                          ),
                          /* @__PURE__ */ jsx9(
                            "circle",
                            {
                              cx: ringSize / 2,
                              cy: ringSize / 2,
                              r: Math.max(4, radius - strokeWidth / 2 - 2),
                              fill: "none",
                              stroke: "var(--s-border)",
                              strokeWidth: 1,
                              opacity: 0.75
                            }
                          ),
                          /* @__PURE__ */ jsx9(
                            "circle",
                            {
                              cx: ringSize / 2,
                              cy: ringSize / 2,
                              r: radius,
                              fill: "none",
                              stroke: accentColor,
                              strokeWidth,
                              strokeLinecap: "round",
                              strokeDasharray: circumference,
                              strokeDashoffset: dashOffset,
                              transform: `rotate(-90 ${ringSize / 2} ${ringSize / 2})`,
                              style: { transition: "stroke-dashoffset 0.25s linear, stroke 0.2s ease" }
                            }
                          )
                        ]
                      }
                    ),
                    /* @__PURE__ */ jsxs9(
                      "div",
                      {
                        style: {
                          position: "absolute",
                          inset: 0,
                          display: "flex",
                          flexDirection: "column",
                          alignItems: "center",
                          justifyContent: "center",
                          pointerEvents: "none",
                          textAlign: "center"
                        },
                        children: [
                          /* @__PURE__ */ jsx9(
                            "div",
                            {
                              className: "somatic-mono",
                              style: {
                                fontSize: ringSize >= 140 ? 28 : 22,
                                fontWeight: 700,
                                lineHeight: 1.05,
                                color: "var(--s-ink)",
                                fontVariantNumeric: "tabular-nums"
                              },
                              children: resolvedCenter
                            }
                          ),
                          /* @__PURE__ */ jsx9(
                            "div",
                            {
                              className: "somatic-mono",
                              style: {
                                marginTop: 4,
                                fontSize: 10,
                                fontWeight: 700,
                                letterSpacing: "0.08em",
                                textTransform: "uppercase",
                                color: accentColor
                              },
                              children: resolvedStatus
                            }
                          )
                        ]
                      }
                    )
                  ]
                }
              ),
              /* @__PURE__ */ jsxs9("div", { style: { flex: 1, minWidth: 0, display: "flex", flexDirection: "column", gap: 4 }, children: [
                stepTitle && /* @__PURE__ */ jsx9("div", { className: "somatic-serif", style: { fontSize: 16, fontWeight: 600, color: "var(--s-ink)", lineHeight: 1.25 }, children: stepTitle }),
                stepSubtitle && /* @__PURE__ */ jsx9("div", { style: { fontSize: 12, color: "var(--s-muted)", lineHeight: 1.4 }, children: stepSubtitle }),
                stepMeta && /* @__PURE__ */ jsx9("div", { className: "somatic-mono", style: { fontSize: 11, color: accentColor, fontWeight: 700, marginTop: 2 }, children: stepMeta }),
                controlsSlot
              ] })
            ]
          }
        ),
        nextStepPreview,
        footerNote && /* @__PURE__ */ jsx9("div", { style: { fontSize: 11, color: "var(--s-muted)", lineHeight: 1.4 }, children: footerNote })
      ] })
    }
  );
}

// src/components/TrainView.tsx
import { Fragment as Fragment4, jsx as jsx10, jsxs as jsxs10 } from "react/jsx-runtime";
var WEEKLY_SCHEDULE = {
  1: { title: "Mon \xB7 Day 1 Strength (Heavy Bench, Back & Arms)", modality: "day_1", dur: 33, met: 5.4, detail: "3 supersets \xB7 Bench Press, DB Row, RDL, OHP, DB Curl, Tricep Ext" },
  2: { title: "Tue \xB7 Barcelona Commute Walk + Mobility", modality: "zone2_mict", dur: 40, met: 4.5, detail: "Rossell\xF3 300 \u2194 Pallars 196 (3.1\u20136.2 km) + 12-Step Crocodile Stretch" },
  3: { title: "Wed \xB7 Day 2 Strength (Legs, V-Taper & Forearms)", modality: "day_2", dur: 32, met: 5.5, detail: "3 supersets \xB7 Bulgarian Split Squat, DB Row, DB Bench, Lat Raise, Hammer Curl, Calves" },
  4: { title: "Thu \xB7 Active Recovery Walk + TVA Core", modality: "zone2_mict", dur: 40, met: 4.5, detail: "Commute steps (7.5\u201310k) + TVA Stomach Vacuums" },
  5: { title: "Fri \xB7 Day 3 Strength (Bench Strength, Posterior & Arms)", modality: "day_3", dur: 34, met: 5.5, detail: "3 supersets \xB7 Bench Press, Goblet Squat, Rear-Delt Fly, Hip Thrust, DB Curl, Plank" },
  6: { title: "Sat \xB7 Outdoor Zone 2 + 12k Steps", modality: "outdoor_zone2", dur: 45, met: 4.5, detail: "Outdoor walk, Barcelona waterfront route, or sport" },
  0: { title: "Sun \xB7 Parasympathetic Recovery", modality: "mobility_recovery", dur: 20, met: 2.5, detail: "Zero heavy fatigue: gentle crocodile mobility + 8\u201310k steps" }
};
var RPE_HINTS = {
  6: "Moderate \xB7 4+ reps left",
  7: "Solid \xB7 3 reps left",
  8: "Optimal \xB7 2 reps left",
  9: "Hard \xB7 1 rep left",
  10: "Max effort \xB7 0 reps left"
};
var ACTIVITY_TIER_META = {
  sedentary: {
    label: "Sedentary \xB7 Laziness Risk",
    color: "var(--s-rust)",
    bg: "rgba(163, 68, 53, 0.14)",
    desc: "Under 3,500 steps and no commute logged \u2014 walk Carrer de Rossell\xF3 300 \u2194 Carrer de Pallars 196 (3.1 km)."
  },
  light: {
    label: "Light Activity",
    color: "var(--s-amber)",
    bg: "rgba(196, 108, 39, 0.14)",
    desc: "One commute leg or light movement reached; aim for return leg or 7,500+ total daily steps."
  },
  active_commuter: {
    label: "Active Commuter",
    color: "var(--s-sage)",
    bg: "rgba(75, 99, 68, 0.14)",
    desc: "Solid 6.2 km Barcelona walk or 7,000+ steps \u2014 metabolic clearance engaged."
  },
  optimal: {
    label: "Optimal \xB7 10k+ Cleared",
    color: "var(--s-sage)",
    bg: "rgba(75, 99, 68, 0.22)",
    desc: "Full 10,000+ step longevity threshold achieved today."
  }
};
var sharedAudioCtx = null;
function unlockAudio() {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return null;
    if (!sharedAudioCtx) sharedAudioCtx = new AudioCtx();
    if (sharedAudioCtx.state === "suspended") {
      sharedAudioCtx.resume().catch(() => {
      });
    }
    return sharedAudioCtx;
  } catch {
    return null;
  }
}
function playTone(freq, ms) {
  const ctx = unlockAudio();
  if (!ctx) return;
  try {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.frequency.value = freq;
    gain.gain.value = 0.12;
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start();
    setTimeout(() => {
      try {
        osc.stop();
        osc.disconnect();
        gain.disconnect();
      } catch {
      }
    }, ms);
  } catch {
  }
}
function playChimeSequence(notes, stepMs = 150) {
  notes.forEach((freq, idx) => {
    setTimeout(() => playTone(freq, 170), idx * stepMs);
  });
}
function formatMMSS(totalSec) {
  const s = Math.max(0, Math.floor(totalSec));
  const m = Math.floor(s / 60);
  const r2 = s % 60;
  return `${String(m).padStart(2, "0")}:${String(r2).padStart(2, "0")}`;
}
function buildInitialDraft(ex, lastByEx) {
  const prev = lastByEx?.[ex.id];
  const weight = prev ? prev.weight_kg : ex.defaultWeightKg;
  const reps = prev ? prev.reps : ex.defaultReps;
  const sets = prev ? prev.sets_completed : ex.targetSets;
  const rpe = prev ? Math.round(prev.rpe) : 8;
  const setDetails = Array.from({ length: sets }, (_, i) => ({
    set: i + 1,
    weight_kg: weight,
    reps,
    done: false
  }));
  return {
    weight_kg: weight,
    sets,
    reps,
    rpe,
    set_details: setDetails,
    expanded: false
  };
}
function TrainView({ state, onLogWorkout, onLogStrength, onToggleHabit, onDeleteWorkout }) {
  const protocolWeek = state.profile.protocol_week;
  const weeklyMetMin = state.diagnostics.weekly_met_min;
  const muscleStatus = state.diagnostics.muscle_activation_map ?? {};
  const habitToday = state.habits_14d.find((h) => h.date === state.today) ?? state.habits_14d[0];
  const strengthProg = state.strength_progress;
  const dayIdx = (/* @__PURE__ */ new Date(`${state.today}T12:00:00`)).getDay();
  const resolvedDayIdx = Number.isNaN(dayIdx) ? (/* @__PURE__ */ new Date()).getDay() : dayIdx;
  const todayPlan = WEEKLY_SCHEDULE[resolvedDayIdx];
  const defaultSplitDay = resolvedDayIdx === 3 ? "day_2" : resolvedDayIdx === 5 ? "day_3" : "day_1";
  const [activeDayId, setActiveDayId] = useState5(defaultSplitDay);
  useEffect5(() => {
    setActiveDayId(defaultSplitDay);
  }, [defaultSplitDay]);
  const activeDayPlan = HOME_STRENGTH_DAYS.find((d) => d.id === activeDayId) ?? HOME_STRENGTH_DAYS[0];
  const [drafts, setDrafts] = useState5({});
  const [loggingExId, setLoggingExId] = useState5(null);
  const [missingArt, setMissingArt] = useState5({});
  const lastMapRef = useRef3({});
  useEffect5(() => {
    const lastMap = strengthProg?.last_by_exercise ?? {};
    setDrafts((prev) => {
      const next = { ...prev };
      for (const d of HOME_STRENGTH_DAYS) {
        for (const ss of d.supersets) {
          for (const ex of ss.exercises) {
            const changed = !prev[ex.id] || lastMap[ex.id]?.id !== lastMapRef.current[ex.id]?.id;
            if (changed) next[ex.id] = buildInitialDraft(ex, lastMap);
          }
        }
      }
      return next;
    });
    lastMapRef.current = lastMap;
  }, [strengthProg?.last_by_exercise]);
  const [sessionSecLeft, setSessionSecLeft] = useState5(35 * 60);
  const [sessionRunning, setSessionRunning] = useState5(false);
  const [restSecLeft, setRestSecLeft] = useState5(0);
  const [restRunning, setRestRunning] = useState5(false);
  const [selectedExId, setSelectedExId] = useState5(EXERCISE_CATALOG[0].id);
  const [exDuration, setExDuration] = useState5(EXERCISE_CATALOG[0].default_min);
  const [stepsDraft, setStepsDraft] = useState5(habitToday?.steps_count ?? 0);
  const [showStretchChecklist, setShowStretchChecklist] = useState5(false);
  const [lightboxImage, setLightboxImage] = useState5(null);
  const [stretchModalOpen, setStretchModalOpen] = useState5(false);
  const [stretchStepIdx, setStretchStepIdx] = useState5(0);
  const [stretchSecLeft, setStretchSecLeft] = useState5(STRETCH_ROUTINE_STEPS[0].durationSec);
  const [stretchRunning, setStretchRunning] = useState5(false);
  const [guidedStretchCompleted, setGuidedStretchCompleted] = useState5([]);
  const [tvaModalOpen, setTvaModalOpen] = useState5(false);
  const [tvaRunning, setTvaRunning] = useState5(false);
  const [tvaPhase, setTvaPhase] = useState5("work");
  const [tvaRound, setTvaRound] = useState5(1);
  const [tvaSecLeft, setTvaSecLeft] = useState5(20);
  const wakeLockRef = useRef3(null);
  useEffect5(() => {
    setStepsDraft(habitToday?.steps_count ?? 0);
  }, [habitToday?.steps_count, state.today]);
  const acquireWakeLock = async () => {
    try {
      if ("wakeLock" in navigator && !wakeLockRef.current) {
        wakeLockRef.current = await navigator.wakeLock.request("screen");
      }
    } catch {
    }
  };
  const releaseWakeLock = () => {
    if (wakeLockRef.current) {
      wakeLockRef.current.release().catch(() => {
      });
      wakeLockRef.current = null;
    }
  };
  useEffect5(() => {
    return () => releaseWakeLock();
  }, []);
  const anyTimerActive = sessionRunning || restRunning || stretchModalOpen || tvaModalOpen;
  useEffect5(() => {
    if (!anyTimerActive) {
      releaseWakeLock();
      return;
    }
    void acquireWakeLock();
    const onVisibility = () => {
      if (document.visibilityState === "visible") {
        wakeLockRef.current = null;
        void acquireWakeLock();
      }
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => document.removeEventListener("visibilitychange", onVisibility);
  }, [anyTimerActive]);
  useEffect5(() => {
    if (!sessionRunning) return;
    const id = setInterval(() => {
      setSessionSecLeft((prev) => {
        if (prev > 1) return prev - 1;
        setSessionRunning(false);
        playChimeSequence([587, 784, 988], 160);
        return 0;
      });
    }, 1e3);
    return () => clearInterval(id);
  }, [sessionRunning]);
  useEffect5(() => {
    if (!restRunning) return;
    const id = setInterval(() => {
      setRestSecLeft((prev) => {
        if (prev > 1) return prev - 1;
        setRestRunning(false);
        playChimeSequence([660, 880], 140);
        return 0;
      });
    }, 1e3);
    return () => clearInterval(id);
  }, [restRunning]);
  useEffect5(() => {
    if (!stretchModalOpen || !stretchRunning) return;
    const id = setInterval(() => {
      setStretchSecLeft((prev) => {
        if (prev > 1) return prev - 1;
        const currentStep = STRETCH_ROUTINE_STEPS[stretchStepIdx];
        if (currentStep) {
          setGuidedStretchCompleted(
            (list) => list.includes(currentStep.label) ? list : [...list, currentStep.label]
          );
        }
        if (stretchStepIdx + 1 >= STRETCH_ROUTINE_STEPS.length) {
          setStretchRunning(false);
          playChimeSequence([523, 659, 784, 1046], 150);
          onToggleHabit({
            morning_stretch_done: 1,
            stretch_steps: STRETCH_ROUTINE_STEPS.map((s) => s.label)
          });
          return 0;
        }
        const nextIdx = stretchStepIdx + 1;
        const nextStep = STRETCH_ROUTINE_STEPS[nextIdx];
        playChimeSequence([587, 880], 130);
        setStretchStepIdx(nextIdx);
        return nextStep.durationSec;
      });
    }, 1e3);
    return () => clearInterval(id);
  }, [stretchModalOpen, stretchRunning, stretchStepIdx, onToggleHabit]);
  const tvaHoldSec = protocolWeek >= 3 ? 35 : 20;
  const tvaRounds = protocolWeek >= 3 ? 5 : 4;
  useEffect5(() => {
    if (!tvaModalOpen || !tvaRunning) return;
    const id = setInterval(() => {
      setTvaSecLeft((prev) => {
        if (prev > 1) return prev - 1;
        playTone(tvaPhase === "work" ? 520 : 780, 200);
        if (tvaPhase === "work") {
          setTvaPhase("rest");
          return 20;
        }
        if (tvaRound >= tvaRounds) {
          setTvaRunning(false);
          playChimeSequence([523, 784, 1046], 150);
          onToggleHabit({ tva_vacuums_done: 1 });
          return 0;
        }
        setTvaRound((r2) => r2 + 1);
        setTvaPhase("work");
        return tvaHoldSec;
      });
    }, 1e3);
    return () => clearInterval(id);
  }, [tvaModalOpen, tvaRunning, tvaPhase, tvaRound, tvaHoldSec, tvaRounds, onToggleHabit]);
  const openGuidedStretch = () => {
    unlockAudio();
    setStretchStepIdx(0);
    setStretchSecLeft(STRETCH_ROUTINE_STEPS[0].durationSec);
    setGuidedStretchCompleted([]);
    setStretchModalOpen(true);
    setStretchRunning(true);
    playTone(780, 150);
  };
  const closeGuidedStretch = () => {
    setStretchRunning(false);
    setStretchModalOpen(false);
  };
  const jumpStretchStep = (idx) => {
    const clamped = Math.max(0, Math.min(STRETCH_ROUTINE_STEPS.length - 1, idx));
    setStretchStepIdx(clamped);
    setStretchSecLeft(STRETCH_ROUTINE_STEPS[clamped].durationSec);
  };
  const finishGuidedStretchNow = async () => {
    setStretchRunning(false);
    playChimeSequence([523, 659, 784], 140);
    await onToggleHabit({
      morning_stretch_done: 1,
      stretch_steps: STRETCH_ROUTINE_STEPS.map((s) => s.label)
    });
    setStretchModalOpen(false);
  };
  const openTvaModal = () => {
    unlockAudio();
    setTvaPhase("work");
    setTvaRound(1);
    setTvaSecLeft(tvaHoldSec);
    setTvaModalOpen(true);
    setTvaRunning(true);
    playTone(780, 150);
  };
  const closeTvaModal = () => {
    setTvaRunning(false);
    setTvaModalOpen(false);
  };
  const startRestTimer = (sec) => {
    unlockAudio();
    setRestSecLeft(sec);
    setRestRunning(true);
    playTone(640, 110);
  };
  const startSessionTimer = () => {
    unlockAudio();
    if (sessionSecLeft === 0) setSessionSecLeft(35 * 60);
    setSessionRunning((r2) => !r2);
  };
  const updateExerciseDraft = (exId, updater) => {
    setDrafts((prev) => {
      const cur = prev[exId];
      if (!cur) return prev;
      return { ...prev, [exId]: updater(cur) };
    });
  };
  const syncSetCount = (cur, nextSets) => {
    const count = Math.max(1, Math.min(8, nextSets));
    const details = Array.from({ length: count }, (_, i) => {
      const existing = cur.set_details[i];
      return existing ?? { set: i + 1, weight_kg: cur.weight_kg, reps: cur.reps, done: false };
    });
    return { ...cur, sets: count, set_details: details };
  };
  const handleLogStrengthExercise = async (ex) => {
    const draft = drafts[ex.id];
    if (!draft) return;
    setLoggingExId(ex.id);
    const useDetails = draft.expanded && draft.set_details.length > 0;
    const payloadWeight = useDetails ? Math.max(...draft.set_details.map((s) => s.weight_kg)) : draft.weight_kg;
    const payloadReps = useDetails ? draft.set_details[0].reps : draft.reps;
    const payloadSets = useDetails ? draft.set_details.length : draft.sets;
    try {
      await onLogStrength({
        workout_day: activeDayPlan.id,
        exercise_id: ex.id,
        exercise_name: ex.name,
        target_muscles: [...ex.primary_muscles, ...ex.secondary_muscles],
        sets_completed: payloadSets,
        reps: payloadReps,
        weight_kg: payloadWeight,
        rpe: draft.rpe,
        set_details: draft.set_details,
        duration_min: ex.defaultMin,
        met_value: ex.met
      });
      playTone(880, 150);
    } finally {
      setLoggingExId(null);
    }
  };
  const selectedEx = EXERCISE_CATALOG.find((e) => e.id === selectedExId) ?? EXERCISE_CATALOG[0];
  const missingMuscles = ALL_MUSCLE_ZONES.filter((z) => muscleStatus[z] === "unworked");
  const stretchStepsDone = habitToday?.stretch_steps ?? [];
  const morningStretchDone = Boolean(habitToday?.morning_stretch_done);
  const commuteToWork = Boolean(habitToday?.commute_to_work);
  const commuteToHome = Boolean(habitToday?.commute_to_home);
  const commuteKm = state.diagnostics.commute_km ?? (commuteToWork ? 3.1 : 0) + (commuteToHome ? 3.1 : 0);
  const tierKey = state.diagnostics.activity_tier ?? "sedentary";
  const tierMeta = ACTIVITY_TIER_META[tierKey] ?? ACTIVITY_TIER_META.sedentary;
  const toggleStretchStep = async (stepLabel) => {
    const nextSteps = stretchStepsDone.includes(stepLabel) ? stretchStepsDone.filter((s) => s !== stepLabel) : [...stretchStepsDone, stepLabel];
    const allDone = nextSteps.length >= STRETCH_ROUTINE_STEPS.length;
    await onToggleHabit({
      stretch_steps: nextSteps,
      morning_stretch_done: allDone ? 1 : 0
    });
  };
  const toggleFullMorningStretch = async () => {
    const nextDone = !morningStretchDone;
    await onToggleHabit({
      morning_stretch_done: nextDone ? 1 : 0,
      stretch_steps: nextDone ? STRETCH_ROUTINE_STEPS.map((s) => s.label) : []
    });
  };
  const clampedMet = Math.min(1650, Math.max(0, weeklyMetMin));
  const markerT = clampedMet / 1650;
  const markerX = (1 - markerT) * (1 - markerT) * 20 + 2 * (1 - markerT) * markerT * 160 + markerT * markerT * 240;
  const markerY = (1 - markerT) * (1 - markerT) * 22 + 2 * (1 - markerT) * markerT * 88 + markerT * markerT * 42;
  const metZoneText = weeklyMetMin >= 1420 ? "Overtraining Ceiling (>1,420) \u2014 scale intensity down" : weeklyMetMin >= 430 ? "Optimal Fat-Loss & Metabolic Zone (430\u20131,420)" : "Below Weekly Threshold (<430) \u2014 add Strength or Commute steps";
  const benchGoal = strengthProg?.goals.bench_press ?? {
    start_kg: 42,
    home_cap_kg: 50,
    target_kg: 100,
    current_kg: 42,
    pct: 0,
    absolute_pct: 42,
    home_cap_reached: false
  };
  const curlGoal = strengthProg?.goals.db_bicep_curl ?? {
    start_kg: 10,
    target_kg: 25,
    current_kg: 10,
    pct: 0,
    absolute_pct: 40
  };
  const todayLoggedIds = new Set(strengthProg?.today_logged_ids ?? []);
  const activeStretchStep = STRETCH_ROUTINE_STEPS[stretchStepIdx] ?? STRETCH_ROUTINE_STEPS[0];
  const nextStretchStep = STRETCH_ROUTINE_STEPS[stretchStepIdx + 1] ?? null;
  return /* @__PURE__ */ jsxs10("div", { style: { display: "flex", flexDirection: "column", gap: 16 }, children: [
    /* @__PURE__ */ jsxs10("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 14 }, children: [
      /* @__PURE__ */ jsxs10("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
        /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
          /* @__PURE__ */ jsx10(TrainNavIcon, { size: 18 }),
          /* @__PURE__ */ jsxs10("div", { children: [
            /* @__PURE__ */ jsx10("h2", { className: "somatic-serif", style: { fontSize: 20, fontWeight: 600, margin: 0 }, children: "Home Strength & Muscle Program (3\xD7 / Week \xB7 Max 35 min)" }),
            /* @__PURE__ */ jsxs10("div", { style: { fontSize: 11, color: "var(--s-muted)", marginTop: 2 }, children: [
              "Bench Press (up to 50 kg at home) + 2 Adjustable Dumbbells \xB7 Starts Mon ",
              formatDisplayDate(PROGRAM_START_DATE)
            ] })
          ] })
        ] }),
        /* @__PURE__ */ jsx10("span", { className: "somatic-pill somatic-pill-sage somatic-mono", style: { fontSize: 10 }, children: "Mon / Wed / Fri \xB7 Superset Format" })
      ] }),
      /* @__PURE__ */ jsxs10("div", { className: "somatic-grid-responsive-2", children: [
        /* @__PURE__ */ jsxs10("div", { style: { padding: 12, borderRadius: 14, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: [
          /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }, children: [
            /* @__PURE__ */ jsxs10("span", { style: { display: "inline-flex", alignItems: "center", gap: 5, fontSize: 12, fontWeight: 600 }, children: [
              /* @__PURE__ */ jsx10(TrophyIcon, { size: 14 }),
              "Bench Press Goal"
            ] }),
            /* @__PURE__ */ jsxs10("span", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 700, color: "var(--s-sage)" }, children: [
              benchGoal.current_kg,
              " / 100 kg"
            ] })
          ] }),
          /* @__PURE__ */ jsxs10("div", { style: { position: "relative", height: 8, borderRadius: 99, background: "var(--s-surface)", border: "1px solid var(--s-border)", marginTop: 8, overflow: "hidden" }, children: [
            /* @__PURE__ */ jsx10("div", { style: { width: `${benchGoal.absolute_pct}%`, height: "100%", background: "var(--s-sage)", borderRadius: 99 } }),
            /* @__PURE__ */ jsx10(
              "div",
              {
                title: "50 kg home bench plate cap",
                style: { position: "absolute", left: "50%", top: 0, bottom: 0, width: 2, background: "var(--s-amber)" }
              }
            )
          ] }),
          /* @__PURE__ */ jsxs10("div", { className: "somatic-mono", style: { display: "flex", justifyContent: "space-between", fontSize: 10, color: "var(--s-muted)", marginTop: 5 }, children: [
            /* @__PURE__ */ jsx10("span", { children: "Start 42 kg" }),
            /* @__PURE__ */ jsx10("span", { style: { color: "var(--s-amber)" }, children: "50 kg Home Cap" }),
            /* @__PURE__ */ jsx10("span", { children: "Goal 100 kg" })
          ] })
        ] }),
        /* @__PURE__ */ jsxs10("div", { style: { padding: 12, borderRadius: 14, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: [
          /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }, children: [
            /* @__PURE__ */ jsxs10("span", { style: { display: "inline-flex", alignItems: "center", gap: 5, fontSize: 12, fontWeight: 600 }, children: [
              /* @__PURE__ */ jsx10(TrophyIcon, { size: 14 }),
              "Dumbbell Curl Goal"
            ] }),
            /* @__PURE__ */ jsxs10("span", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 700, color: "var(--s-sage)" }, children: [
              curlGoal.current_kg,
              " / 25 kg"
            ] })
          ] }),
          /* @__PURE__ */ jsx10("div", { style: { position: "relative", height: 8, borderRadius: 99, background: "var(--s-surface)", border: "1px solid var(--s-border)", marginTop: 8, overflow: "hidden" }, children: /* @__PURE__ */ jsx10("div", { style: { width: `${curlGoal.absolute_pct}%`, height: "100%", background: "var(--s-sage)", borderRadius: 99 } }) }),
          /* @__PURE__ */ jsxs10("div", { className: "somatic-mono", style: { display: "flex", justifyContent: "space-between", fontSize: 10, color: "var(--s-muted)", marginTop: 5 }, children: [
            /* @__PURE__ */ jsx10("span", { children: "Start 10 kg" }),
            /* @__PURE__ */ jsxs10("span", { children: [
              curlGoal.pct,
              "% of climb"
            ] }),
            /* @__PURE__ */ jsx10("span", { children: "Goal 25 kg" })
          ] })
        ] })
      ] }),
      /* @__PURE__ */ jsxs10(
        "div",
        {
          style: {
            display: "flex",
            flexDirection: "column",
            gap: 8,
            padding: 10,
            borderRadius: 16,
            border: "1px solid var(--s-border)",
            background: "var(--s-bg)"
          },
          children: [
            /* @__PURE__ */ jsx10("div", { className: "somatic-seg-3", children: HOME_STRENGTH_DAYS.map((day) => {
              const active = day.id === activeDayId;
              return /* @__PURE__ */ jsx10(
                "button",
                {
                  type: "button",
                  onClick: () => setActiveDayId(day.id),
                  className: `somatic-seg-btn ${active ? "somatic-seg-btn-active" : ""}`,
                  children: day.shortLabel
                },
                day.id
              );
            }) }),
            /* @__PURE__ */ jsxs10("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 6 }, children: [
              /* @__PURE__ */ jsxs10("div", { style: { display: "inline-flex", alignItems: "center", gap: 6, padding: "4px 10px", borderRadius: 999, border: "1px solid var(--s-border)", background: "var(--s-surface)" }, children: [
                /* @__PURE__ */ jsx10(TimerIcon, { size: 14 }),
                /* @__PURE__ */ jsx10(
                  "span",
                  {
                    className: "somatic-mono",
                    style: {
                      fontSize: 14,
                      fontWeight: 700,
                      color: sessionSecLeft <= 300 && sessionRunning ? "var(--s-amber)" : "var(--s-ink)"
                    },
                    children: formatMMSS(sessionSecLeft)
                  }
                ),
                /* @__PURE__ */ jsxs10(
                  "button",
                  {
                    type: "button",
                    onClick: startSessionTimer,
                    className: "somatic-chip",
                    style: { minHeight: 36, padding: "2px 9px", fontSize: 11, color: "var(--s-sage)", borderColor: "var(--s-sage)", fontWeight: 600 },
                    children: [
                      sessionRunning ? /* @__PURE__ */ jsx10(PauseIcon, { size: 10 }) : /* @__PURE__ */ jsx10(PlayIcon, { size: 10 }),
                      sessionRunning ? "Pause" : "Go"
                    ]
                  }
                ),
                /* @__PURE__ */ jsx10(
                  "button",
                  {
                    type: "button",
                    onClick: () => {
                      setSessionRunning(false);
                      setSessionSecLeft(35 * 60);
                    },
                    className: "somatic-chip",
                    style: { minHeight: 36, padding: "2px 8px", fontSize: 10 },
                    children: "Reset"
                  }
                )
              ] }),
              restRunning || restSecLeft > 0 ? /* @__PURE__ */ jsxs10("div", { style: { display: "inline-flex", alignItems: "center", gap: 6, padding: "4px 10px", borderRadius: 999, border: "1px solid var(--s-sage)", background: "rgba(75, 99, 68, 0.14)" }, children: [
                /* @__PURE__ */ jsxs10("span", { className: "somatic-mono", style: { fontSize: 13, fontWeight: 700, color: "var(--s-sage)" }, children: [
                  "Rest ",
                  formatMMSS(restSecLeft)
                ] }),
                /* @__PURE__ */ jsx10(
                  "button",
                  {
                    type: "button",
                    onClick: () => {
                      setRestRunning(false);
                      setRestSecLeft(0);
                    },
                    className: "somatic-chip",
                    style: { minHeight: 36, padding: "2px 8px", fontSize: 10 },
                    children: "Stop"
                  }
                )
              ] }) : /* @__PURE__ */ jsxs10("div", { style: { display: "inline-flex", gap: 5 }, children: [
                /* @__PURE__ */ jsx10("button", { type: "button", onClick: () => startRestTimer(60), className: "somatic-chip", style: { minHeight: 36, fontSize: 11, color: "var(--s-ink)" }, children: "60s Rest" }),
                /* @__PURE__ */ jsx10("button", { type: "button", onClick: () => startRestTimer(90), className: "somatic-chip", style: { minHeight: 36, fontSize: 11, color: "var(--s-ink)" }, children: "90s Rest" })
              ] })
            ] })
          ]
        }
      ),
      /* @__PURE__ */ jsxs10("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
        /* @__PURE__ */ jsxs10("div", { style: { fontSize: 12, color: "var(--s-muted)", flex: 1, minWidth: 200 }, children: [
          /* @__PURE__ */ jsx10("strong", { style: { color: "var(--s-ink)" }, children: activeDayPlan.title }),
          " \u2014 ",
          activeDayPlan.subtitle
        ] }),
        /* @__PURE__ */ jsx10(
          "button",
          {
            type: "button",
            onClick: () => setLightboxImage({ src: activeDayPlan.posterUrl, title: activeDayPlan.title }),
            className: "somatic-chip",
            style: { minHeight: 36, fontSize: 11, borderColor: "var(--s-sage)", color: "var(--s-sage)", fontWeight: 600 },
            children: "Full Day Poster"
          }
        )
      ] }),
      /* @__PURE__ */ jsx10("div", { style: { display: "flex", flexDirection: "column", gap: 14 }, children: activeDayPlan.supersets.map((ss) => /* @__PURE__ */ jsxs10("div", { className: "somatic-superset-box", children: [
        /* @__PURE__ */ jsxs10("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 6 }, children: [
          /* @__PURE__ */ jsx10("span", { className: "somatic-mono", style: { fontSize: 11, fontWeight: 700, color: "var(--s-sage)", textTransform: "uppercase" }, children: ss.label }),
          /* @__PURE__ */ jsx10("span", { style: { fontSize: 11, color: "var(--s-muted)" }, children: ss.restNote })
        ] }),
        /* @__PURE__ */ jsx10("div", { className: "somatic-two-col", style: { gap: 12 }, children: ss.exercises.map((ex, slotIdx) => {
          const draft = drafts[ex.id] ?? buildInitialDraft(ex, strengthProg?.last_by_exercise ?? {});
          const lastEntry = strengthProg?.last_by_exercise?.[ex.id];
          const loggedToday = todayLoggedIds.has(ex.id);
          const artMissing = Boolean(missingArt[ex.id]);
          return /* @__PURE__ */ jsxs10(
            "div",
            {
              style: {
                padding: 12,
                borderRadius: 14,
                border: `1px solid ${loggedToday ? "rgba(75, 99, 68, 0.55)" : "var(--s-border)"}`,
                background: loggedToday ? "rgba(75, 99, 68, 0.06)" : "var(--s-surface)",
                display: "flex",
                flexDirection: "column",
                gap: 9
              },
              children: [
                /* @__PURE__ */ jsxs10("div", { style: { display: "flex", flexDirection: "column", gap: 8 }, children: [
                  /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }, children: [
                    /* @__PURE__ */ jsxs10("span", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: [
                      slotIdx === 0 ? "A" : "B",
                      " \xB7 ",
                      ex.equipment,
                      " \xB7 ",
                      ex.targetSets,
                      "\xD7",
                      ex.repRange
                    ] }),
                    loggedToday && /* @__PURE__ */ jsxs10("span", { className: "somatic-pill somatic-pill-sage somatic-mono", style: { fontSize: 9, padding: "2px 7px" }, children: [
                      /* @__PURE__ */ jsx10(CheckIcon, { size: 10 }),
                      "Logged"
                    ] })
                  ] }),
                  !artMissing ? /* @__PURE__ */ jsx10(
                    "button",
                    {
                      type: "button",
                      onClick: () => setLightboxImage({ src: ex.imageUrl, title: ex.name }),
                      style: {
                        width: "100%",
                        borderRadius: 12,
                        border: "1px solid var(--s-border)",
                        padding: 0,
                        overflow: "hidden",
                        cursor: "pointer",
                        background: "#f7f6f2"
                      },
                      "aria-label": `View crocodile illustration for ${ex.name}`,
                      children: /* @__PURE__ */ jsx10(
                        "img",
                        {
                          src: ex.imageUrl,
                          alt: `Crocodile performing ${ex.name}`,
                          onError: () => setMissingArt((m) => ({ ...m, [ex.id]: true })),
                          style: { width: "100%", maxHeight: 205, objectFit: "contain", display: "block", margin: "0 auto" }
                        }
                      )
                    }
                  ) : /* @__PURE__ */ jsxs10(
                    "div",
                    {
                      title: `Add crocodile illustration at assets/exercises/${ex.slotFilename}`,
                      style: {
                        width: "100%",
                        height: 72,
                        borderRadius: 12,
                        border: "1px dashed var(--s-border)",
                        background: "var(--s-bg)",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        gap: 8,
                        color: "var(--s-muted)"
                      },
                      children: [
                        /* @__PURE__ */ jsx10(TrainNavIcon, { size: 18 }),
                        /* @__PURE__ */ jsxs10("span", { className: "somatic-mono", style: { fontSize: 10 }, children: [
                          "Croc slot: ",
                          ex.slotFilename
                        ] })
                      ]
                    }
                  ),
                  /* @__PURE__ */ jsxs10("div", { children: [
                    /* @__PURE__ */ jsx10("div", { style: { fontSize: 14, fontWeight: 700 }, children: ex.name }),
                    /* @__PURE__ */ jsx10("div", { style: { fontSize: 11, color: "var(--s-muted)", marginTop: 2, lineHeight: 1.35 }, children: ex.cue })
                  ] })
                ] }),
                /* @__PURE__ */ jsxs10("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", gap: 5 }, children: [
                  /* @__PURE__ */ jsx10("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10 }, children: lastEntry ? `Last: ${lastEntry.weight_kg}kg \xD7 ${lastEntry.reps} @ RPE ${lastEntry.rpe} (${formatDisplayDate(lastEntry.date)})` : `Start target: ${ex.defaultWeightKg > 0 ? `${ex.defaultWeightKg} kg` : "BW"} \xD7 ${ex.defaultReps}${ex.isTimedSec ? "s" : ""}` }),
                  ex.primary_muscles.slice(0, 3).map((m) => /* @__PURE__ */ jsx10(
                    "span",
                    {
                      className: `somatic-pill ${muscleStatus[m] === "worked_today" ? "somatic-pill-sage" : ""}`,
                      style: { fontSize: 9, padding: "2px 7px" },
                      children: MUSCLE_LABELS[m]
                    },
                    m
                  ))
                ] }),
                /* @__PURE__ */ jsxs10("div", { className: "somatic-grid-3", style: { gap: 6 }, children: [
                  /* @__PURE__ */ jsxs10("label", { className: "somatic-field-grow", children: [
                    /* @__PURE__ */ jsx10("span", { className: "somatic-field-label", children: "Weight (kg)" }),
                    /* @__PURE__ */ jsx10(
                      "input",
                      {
                        type: "number",
                        inputMode: "decimal",
                        min: 0,
                        step: 0.5,
                        value: draft.weight_kg,
                        onChange: (e) => {
                          const w = Math.max(0, Number(e.target.value));
                          updateExerciseDraft(ex.id, (cur) => ({
                            ...cur,
                            weight_kg: w,
                            set_details: cur.set_details.map((s) => ({ ...s, weight_kg: w }))
                          }));
                        },
                        className: "somatic-input somatic-mono"
                      }
                    )
                  ] }),
                  /* @__PURE__ */ jsxs10("label", { className: "somatic-field-grow", children: [
                    /* @__PURE__ */ jsx10("span", { className: "somatic-field-label", children: "Sets" }),
                    /* @__PURE__ */ jsx10(
                      "input",
                      {
                        type: "number",
                        inputMode: "numeric",
                        min: 1,
                        max: 8,
                        value: draft.sets,
                        onChange: (e) => updateExerciseDraft(ex.id, (cur) => syncSetCount(cur, Number(e.target.value))),
                        className: "somatic-input somatic-mono"
                      }
                    )
                  ] }),
                  /* @__PURE__ */ jsxs10("label", { className: "somatic-field-grow", children: [
                    /* @__PURE__ */ jsx10("span", { className: "somatic-field-label", children: ex.isTimedSec ? "Hold (s)" : "Reps" }),
                    /* @__PURE__ */ jsx10(
                      "input",
                      {
                        type: "number",
                        inputMode: "numeric",
                        min: 1,
                        value: draft.reps,
                        onChange: (e) => {
                          const r2 = Math.max(1, Number(e.target.value));
                          updateExerciseDraft(ex.id, (cur) => ({
                            ...cur,
                            reps: r2,
                            set_details: cur.set_details.map((s) => ({ ...s, reps: r2 }))
                          }));
                        },
                        className: "somatic-input somatic-mono"
                      }
                    )
                  ] })
                ] }),
                /* @__PURE__ */ jsxs10("div", { style: { display: "flex", flexDirection: "column", gap: 4 }, children: [
                  /* @__PURE__ */ jsxs10("div", { style: { display: "flex", justifyContent: "space-between", fontSize: 10 }, children: [
                    /* @__PURE__ */ jsx10("span", { style: { color: "var(--s-muted)" }, children: "Effort (RPE 6\u201310)" }),
                    /* @__PURE__ */ jsxs10("span", { className: "somatic-mono", style: { fontWeight: 600, color: draft.rpe >= 9 ? "var(--s-amber)" : "var(--s-sage)" }, children: [
                      "RPE ",
                      draft.rpe,
                      " \xB7 ",
                      RPE_HINTS[draft.rpe] ?? "Working set"
                    ] })
                  ] }),
                  /* @__PURE__ */ jsx10("div", { style: { display: "flex", gap: 4 }, children: [6, 7, 8, 9, 10].map((val) => /* @__PURE__ */ jsx10(
                    "button",
                    {
                      type: "button",
                      onClick: () => updateExerciseDraft(ex.id, (cur) => ({ ...cur, rpe: val })),
                      className: `somatic-seg-btn somatic-mono ${draft.rpe === val ? "somatic-seg-btn-active" : ""}`,
                      style: { flex: 1, minHeight: 36 },
                      children: val
                    },
                    val
                  )) })
                ] }),
                draft.expanded && /* @__PURE__ */ jsx10("div", { style: { display: "flex", flexDirection: "column", gap: 6, paddingTop: 6, borderTop: "1px solid var(--s-border)" }, children: draft.set_details.map((st, idx) => /* @__PURE__ */ jsxs10("div", { className: "somatic-set-row", children: [
                  /* @__PURE__ */ jsxs10("span", { className: "somatic-mono", style: { color: "var(--s-muted)" }, children: [
                    "S",
                    st.set
                  ] }),
                  /* @__PURE__ */ jsx10(
                    "input",
                    {
                      type: "number",
                      inputMode: "decimal",
                      min: 0,
                      step: 0.5,
                      value: st.weight_kg,
                      onChange: (e) => {
                        const w = Math.max(0, Number(e.target.value));
                        updateExerciseDraft(ex.id, (cur) => ({
                          ...cur,
                          set_details: cur.set_details.map((row, j) => j === idx ? { ...row, weight_kg: w } : row)
                        }));
                      },
                      className: "somatic-input somatic-mono"
                    }
                  ),
                  /* @__PURE__ */ jsx10("span", { style: { fontSize: 10, color: "var(--s-muted)" }, children: "kg \xD7" }),
                  /* @__PURE__ */ jsx10(
                    "input",
                    {
                      type: "number",
                      inputMode: "numeric",
                      min: 1,
                      value: st.reps,
                      onChange: (e) => {
                        const r2 = Math.max(1, Number(e.target.value));
                        updateExerciseDraft(ex.id, (cur) => ({
                          ...cur,
                          set_details: cur.set_details.map((row, j) => j === idx ? { ...row, reps: r2 } : row)
                        }));
                      },
                      className: "somatic-input somatic-mono"
                    }
                  ),
                  /* @__PURE__ */ jsx10(
                    "button",
                    {
                      type: "button",
                      onClick: () => {
                        const nextDone = !st.done;
                        updateExerciseDraft(ex.id, (cur) => ({
                          ...cur,
                          set_details: cur.set_details.map((row, j) => j === idx ? { ...row, done: nextDone } : row)
                        }));
                        if (nextDone) startRestTimer(60);
                      },
                      className: `somatic-seg-btn ${st.done ? "somatic-seg-btn-active" : ""}`,
                      style: { minHeight: 36, fontSize: 10 },
                      children: st.done ? "Done" : "Check"
                    }
                  )
                ] }, st.set)) }),
                /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "center", gap: 6 }, children: [
                  /* @__PURE__ */ jsx10(
                    "button",
                    {
                      type: "button",
                      onClick: () => updateExerciseDraft(ex.id, (cur) => ({ ...cur, expanded: !cur.expanded })),
                      className: "somatic-btn somatic-btn-compact",
                      children: draft.expanded ? "Hide Sets" : "Sets"
                    }
                  ),
                  /* @__PURE__ */ jsx10(
                    "button",
                    {
                      type: "button",
                      disabled: loggingExId === ex.id,
                      onClick: () => handleLogStrengthExercise(ex),
                      className: "somatic-btn-primary somatic-btn-compact",
                      style: { flex: 1 },
                      children: loggingExId === ex.id ? "Saving\u2026" : loggedToday ? `+ Log Again (${draft.weight_kg}kg)` : `Log ${draft.sets}\xD7${draft.reps} @ ${draft.weight_kg}kg`
                    }
                  )
                ] })
              ]
            },
            ex.id
          );
        }) })
      ] }, ss.id)) })
    ] }),
    /* @__PURE__ */ jsxs10("div", { className: "somatic-two-col", style: { display: "grid", gap: 16 }, children: [
      /* @__PURE__ */ jsx10("div", { style: { display: "flex", flexDirection: "column", gap: 14 }, children: /* @__PURE__ */ jsxs10("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 14 }, children: [
        /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
          /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
            /* @__PURE__ */ jsx10(StretchIcon, { size: 18 }),
            /* @__PURE__ */ jsx10("h2", { className: "somatic-serif", style: { fontSize: 18, fontWeight: 600, margin: 0 }, children: "Daily Morning Routine & Commute" })
          ] }),
          /* @__PURE__ */ jsx10("span", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: formatDisplayDate(state.today) })
        ] }),
        /* @__PURE__ */ jsxs10(
          "div",
          {
            style: {
              padding: 12,
              borderRadius: 16,
              border: `1px solid ${morningStretchDone ? "rgba(75, 99, 68, 0.45)" : "rgba(196, 108, 39, 0.5)"}`,
              background: morningStretchDone ? "rgba(75, 99, 68, 0.08)" : "rgba(196, 108, 39, 0.08)",
              display: "flex",
              flexDirection: "column",
              gap: 10
            },
            children: [
              /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 10 }, children: [
                /* @__PURE__ */ jsxs10("div", { children: [
                  /* @__PURE__ */ jsx10("div", { style: { fontSize: 13, fontWeight: 600 }, children: "Morning 12-Step Crocodile Stretch" }),
                  /* @__PURE__ */ jsx10("div", { style: { fontSize: 11, color: morningStretchDone ? "var(--s-sage)" : "var(--s-amber)", marginTop: 2 }, children: morningStretchDone ? `Completed (${stretchStepsDone.length || 12}/12) \xB7 Neck, spine & hips decompressed` : "Not logged yet today \u2014 start the guided timer upon waking" })
                ] }),
                /* @__PURE__ */ jsx10(
                  "button",
                  {
                    type: "button",
                    onClick: toggleFullMorningStretch,
                    className: morningStretchDone ? "somatic-btn-primary" : "somatic-btn",
                    style: { minHeight: 36, padding: "6px 12px", fontSize: 11, flexShrink: 0 },
                    children: morningStretchDone ? /* @__PURE__ */ jsxs10(Fragment4, { children: [
                      /* @__PURE__ */ jsx10(CheckIcon, { size: 13 }),
                      "Done"
                    ] }) : "Mark Complete"
                  }
                )
              ] }),
              /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "center", gap: 10 }, children: [
                /* @__PURE__ */ jsx10(
                  "button",
                  {
                    type: "button",
                    onClick: () => setLightboxImage({
                      src: "/apps/somatic/api/assets/morning_stretch_croc.jpg",
                      title: "12-Step Morning Crocodile Stretch Routine (~15 min)"
                    }),
                    style: {
                      border: "1px solid var(--s-border)",
                      borderRadius: 10,
                      padding: 0,
                      overflow: "hidden",
                      cursor: "pointer",
                      background: "var(--s-bg)",
                      width: 68,
                      height: 88,
                      flexShrink: 0
                    },
                    "aria-label": "Enlarge 12-step crocodile stretching guide",
                    children: /* @__PURE__ */ jsx10(
                      "img",
                      {
                        src: "/apps/somatic/api/assets/morning_stretch_croc.jpg",
                        alt: "Morning 12-step crocodile stretch chart",
                        style: { width: "100%", height: "100%", objectFit: "cover", display: "block" }
                      }
                    )
                  }
                ),
                /* @__PURE__ */ jsxs10("div", { style: { flex: 1, fontSize: 11, color: "var(--s-muted)", lineHeight: 1.45 }, children: [
                  "Guided step-by-step timer shows each crocodile pose, audio chime on switch, and what's coming next.",
                  /* @__PURE__ */ jsxs10("div", { style: { display: "flex", flexWrap: "wrap", gap: 6, marginTop: 8 }, children: [
                    /* @__PURE__ */ jsxs10(
                      "button",
                      {
                        type: "button",
                        onClick: openGuidedStretch,
                        className: "somatic-btn-primary",
                        style: { minHeight: 36, padding: "5px 12px", fontSize: 11, borderRadius: 999 },
                        children: [
                          /* @__PURE__ */ jsx10(PlayIcon, { size: 11 }),
                          "Start Guided Stretch"
                        ]
                      }
                    ),
                    /* @__PURE__ */ jsx10(
                      "button",
                      {
                        type: "button",
                        onClick: () => setShowStretchChecklist((v) => !v),
                        className: "somatic-chip",
                        style: { fontSize: 10, minHeight: 36, color: "var(--s-ink)" },
                        children: showStretchChecklist ? "Hide 12 Steps" : `Checklist (${stretchStepsDone.length}/12)`
                      }
                    )
                  ] })
                ] })
              ] }),
              showStretchChecklist && /* @__PURE__ */ jsx10("div", { className: "somatic-grid-responsive-2", style: { gap: 6 }, children: STRETCH_ROUTINE_STEPS.map((step) => {
                const checked = stretchStepsDone.includes(step.label);
                return /* @__PURE__ */ jsx10(
                  "button",
                  {
                    type: "button",
                    onClick: () => toggleStretchStep(step.label),
                    className: `somatic-chip ${checked ? "somatic-chip-active" : ""}`,
                    style: { fontSize: 11, minHeight: 36, justifyContent: "flex-start", borderRadius: 10 },
                    children: step.label
                  },
                  step.id
                );
              }) })
            ]
          }
        ),
        /* @__PURE__ */ jsxs10(
          "div",
          {
            style: {
              padding: 12,
              borderRadius: 16,
              border: "1px solid var(--s-border)",
              background: "var(--s-bg)",
              display: "flex",
              flexDirection: "column",
              gap: 10
            },
            children: [
              /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
                /* @__PURE__ */ jsxs10("div", { children: [
                  /* @__PURE__ */ jsxs10("div", { style: { fontSize: 13, fontWeight: 600 }, children: [
                    "TVA Stomach Vacuum (",
                    tvaRounds,
                    " \xD7 ",
                    tvaHoldSec,
                    "s Hold \xB7 Wk ",
                    protocolWeek,
                    ")"
                  ] }),
                  /* @__PURE__ */ jsx10("div", { style: { fontSize: 11, color: "var(--s-muted)", marginTop: 2 }, children: "Deep transverse abdominis bracing against visceral distension." })
                ] }),
                /* @__PURE__ */ jsx10(
                  "button",
                  {
                    type: "button",
                    onClick: () => onToggleHabit({ tva_vacuums_done: habitToday?.tva_vacuums_done ? 0 : 1 }),
                    className: habitToday?.tva_vacuums_done ? "somatic-btn-primary" : "somatic-btn",
                    style: { minHeight: 36, padding: "5px 11px", fontSize: 11, flexShrink: 0 },
                    children: habitToday?.tva_vacuums_done ? "Logged" : "Mark Done"
                  }
                )
              ] }),
              /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "center", gap: 10 }, children: [
                /* @__PURE__ */ jsx10(
                  "button",
                  {
                    type: "button",
                    onClick: () => setLightboxImage({
                      src: "/apps/somatic/api/assets/tva_vacuum_croc.png",
                      title: "TVA Stomach Vacuum \u2014 4-Step Crocodile Execution Guide"
                    }),
                    style: {
                      border: "1px solid var(--s-border)",
                      borderRadius: 10,
                      padding: 0,
                      overflow: "hidden",
                      cursor: "pointer",
                      background: "#ffffff",
                      width: 82,
                      height: 82,
                      flexShrink: 0
                    },
                    "aria-label": "Enlarge crocodile TVA stomach vacuum illustration",
                    children: /* @__PURE__ */ jsx10(
                      "img",
                      {
                        src: "/apps/somatic/api/assets/tva_vacuum_croc.png",
                        alt: "Crocodile demonstrating 4-step TVA stomach vacuum",
                        style: { width: "100%", height: "100%", objectFit: "cover", display: "block" }
                      }
                    )
                  }
                ),
                /* @__PURE__ */ jsxs10("div", { style: { flex: 1, fontSize: 11, color: "var(--s-muted)", lineHeight: 1.45 }, children: [
                  "Exhale completely, draw navel inward toward spine without rounding back, and hold isometric tension.",
                  /* @__PURE__ */ jsx10("div", { style: { display: "flex", flexWrap: "wrap", gap: 6, marginTop: 8 }, children: /* @__PURE__ */ jsxs10(
                    "button",
                    {
                      type: "button",
                      onClick: openTvaModal,
                      className: "somatic-btn-primary",
                      style: { minHeight: 36, padding: "5px 12px", fontSize: 11, borderRadius: 999 },
                      children: [
                        /* @__PURE__ */ jsx10(PlayIcon, { size: 11 }),
                        "Start Guided TVA"
                      ]
                    }
                  ) })
                ] })
              ] })
            ]
          }
        ),
        /* @__PURE__ */ jsx10(
          CommuteStepsCard,
          {
            commuteToWork,
            commuteToHome,
            commuteKm,
            stepsCount: stepsDraft,
            badgeText: tierMeta.label,
            badgeStyle: { color: tierMeta.color, background: tierMeta.bg, borderColor: tierMeta.color },
            footerNote: tierMeta.desc,
            footerColor: tierMeta.color,
            onToggleCommute: async (patch) => {
              await onToggleHabit(patch);
            },
            onSaveSteps: async (steps) => {
              await onToggleHabit({ steps_count: steps });
            }
          }
        )
      ] }) }),
      /* @__PURE__ */ jsxs10("div", { style: { display: "flex", flexDirection: "column", gap: 14 }, children: [
        /* @__PURE__ */ jsxs10("div", { className: "somatic-card", children: [
          /* @__PURE__ */ jsx10("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--s-muted)" }, children: "Today's Scheduled Plan" }),
          /* @__PURE__ */ jsx10("h3", { className: "somatic-serif", style: { fontSize: 18, fontWeight: 600, margin: "4px 0 0" }, children: todayPlan.title }),
          /* @__PURE__ */ jsx10("p", { style: { fontSize: 12, color: "var(--s-muted)", margin: "6px 0 0", lineHeight: 1.5 }, children: todayPlan.detail }),
          /* @__PURE__ */ jsxs10("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", marginTop: 12, gap: 8 }, children: [
            /* @__PURE__ */ jsxs10("span", { className: "somatic-mono", style: { fontSize: 12, color: "var(--s-sage)", fontWeight: 600 }, children: [
              todayPlan.dur,
              " min \xB7 ",
              todayPlan.met,
              " METs (",
              Math.round(todayPlan.dur * todayPlan.met),
              " MET-min)"
            ] }),
            todayPlan.modality.startsWith("day_") && (strengthProg?.today_logged_ids?.length ?? 0) > 0 ? /* @__PURE__ */ jsxs10("span", { className: "somatic-pill somatic-pill-sage somatic-mono", style: { fontSize: 11, minHeight: 36 }, children: [
              "Logged via Strength Split \xB7 ",
              strengthProg?.today_logged_ids.length,
              " exercises"
            ] }) : /* @__PURE__ */ jsx10(
              "button",
              {
                type: "button",
                onClick: () => onLogWorkout({
                  modality: todayPlan.modality,
                  duration_min: todayPlan.dur,
                  met_value: todayPlan.met,
                  completed: true
                }),
                className: "somatic-btn-primary",
                style: { borderRadius: 999, padding: "8px 16px", fontSize: 12 },
                children: "Complete Session"
              }
            )
          ] })
        ] }),
        /* @__PURE__ */ jsxs10("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
          /* @__PURE__ */ jsxs10("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }, children: [
            /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
              /* @__PURE__ */ jsx10(TrainNavIcon, { size: 17 }),
              /* @__PURE__ */ jsx10("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Log Extra Strength or Sport" })
            ] }),
            /* @__PURE__ */ jsx10("span", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-sage)" }, children: "Body Map" })
          ] }),
          /* @__PURE__ */ jsxs10("div", { style: { display: "grid", gridTemplateColumns: "minmax(0, 1.8fr) minmax(0, 1fr)", gap: 8 }, children: [
            /* @__PURE__ */ jsxs10("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx10("span", { className: "somatic-field-label", children: "Exercise or Sport" }),
              /* @__PURE__ */ jsx10(
                "select",
                {
                  value: selectedEx.id,
                  onChange: (e) => {
                    const ex = EXERCISE_CATALOG.find((x) => x.id === e.target.value);
                    setSelectedExId(e.target.value);
                    if (ex) setExDuration(ex.default_min);
                  },
                  className: "somatic-select",
                  children: EXERCISE_CATALOG.map((ex) => /* @__PURE__ */ jsxs10("option", { value: ex.id, children: [
                    ex.name,
                    " (",
                    ex.met,
                    " METs)"
                  ] }, ex.id))
                }
              )
            ] }),
            /* @__PURE__ */ jsxs10("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx10("span", { className: "somatic-field-label", children: "Duration (min)" }),
              /* @__PURE__ */ jsx10(
                "input",
                {
                  type: "number",
                  inputMode: "numeric",
                  min: 1,
                  value: exDuration,
                  onChange: (e) => setExDuration(Math.max(1, Number(e.target.value))),
                  className: "somatic-input somatic-mono"
                }
              )
            ] })
          ] }),
          /* @__PURE__ */ jsxs10("div", { style: { display: "flex", flexWrap: "wrap", gap: 4 }, children: [
            selectedEx.primary_muscles.map((m) => /* @__PURE__ */ jsxs10("span", { className: "somatic-pill somatic-pill-sage", style: { fontSize: 10 }, children: [
              "Primary: ",
              MUSCLE_LABELS[m]
            ] }, m)),
            selectedEx.secondary_muscles.map((m) => /* @__PURE__ */ jsx10("span", { className: "somatic-pill", style: { fontSize: 10 }, children: MUSCLE_LABELS[m] }, m))
          ] }),
          /* @__PURE__ */ jsxs10(
            "button",
            {
              type: "button",
              onClick: () => onLogWorkout({
                modality: selectedEx.category === "core" ? "tva_vacuum" : selectedEx.category === "cardio_sport" ? "outdoor_zone2" : "rt_a",
                exercise_id: selectedEx.id,
                target_muscles: [...selectedEx.primary_muscles, ...selectedEx.secondary_muscles],
                duration_min: exDuration,
                met_value: selectedEx.met,
                completed: true
              }),
              className: "somatic-btn-primary",
              style: { width: "100%" },
              children: [
                "Log ",
                selectedEx.name,
                " (+",
                Math.round(exDuration * selectedEx.met),
                " MET-min)"
              ]
            }
          ),
          missingMuscles.length > 0 && /* @__PURE__ */ jsxs10("div", { className: "somatic-banner-amber", style: { fontSize: 11, padding: "8px 10px" }, children: [
            /* @__PURE__ */ jsxs10("strong", { children: [
              "Unworked 7d Muscle Gaps (",
              missingMuscles.length,
              "):"
            ] }),
            " ",
            missingMuscles.slice(0, 6).map((m) => MUSCLE_LABELS[m]).join(", "),
            missingMuscles.length > 6 ? ` +${missingMuscles.length - 6} more` : ""
          ] })
        ] }),
        /* @__PURE__ */ jsxs10("div", { className: "somatic-card", children: [
          /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 6 }, children: [
            /* @__PURE__ */ jsx10("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Weekly Volume Gauge (MET-Min)" }),
            /* @__PURE__ */ jsxs10("span", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 600, color: "var(--s-sage)" }, children: [
              weeklyMetMin,
              " / 1,100"
            ] })
          ] }),
          /* @__PURE__ */ jsx10("p", { style: { fontSize: 11, color: "var(--s-muted)", margin: "0 0 8px", lineHeight: 1.45 }, children: "Tracks cumulative structured training dose (duration \xD7 intensity METs) this Mon\u2013Sun week. Target 430\u20131,100 MET-min without crossing the 1,420 cortisol ceiling." }),
          /* @__PURE__ */ jsxs10("svg", { viewBox: "0 0 260 94", style: { width: "100%", height: 96 }, children: [
            /* @__PURE__ */ jsx10("path", { d: "M 20 22 Q 160 88 240 42", fill: "none", stroke: "var(--s-border)", strokeWidth: "3.5", strokeLinecap: "round" }),
            /* @__PURE__ */ jsx10("line", { x1: "77", y1: "15", x2: "77", y2: "76", stroke: "#656b63", strokeDasharray: "3 3", strokeWidth: "1" }),
            /* @__PURE__ */ jsx10("line", { x1: "167", y1: "15", x2: "167", y2: "76", stroke: "#4b6344", strokeDasharray: "3 3", strokeWidth: "1.5" }),
            /* @__PURE__ */ jsx10("line", { x1: "209", y1: "15", x2: "209", y2: "76", stroke: "#a34435", strokeDasharray: "3 3", strokeWidth: "1" }),
            /* @__PURE__ */ jsx10("circle", { cx: markerX, cy: markerY, r: "6.5", fill: weeklyMetMin > 1420 ? "#a34435" : "#4b6344", stroke: "#ffffff", strokeWidth: "1.5" }),
            /* @__PURE__ */ jsx10("text", { x: "77", y: "89", textAnchor: "middle", fontSize: "8", fill: "var(--s-muted)", children: "430 Min" }),
            /* @__PURE__ */ jsx10("text", { x: "167", y: "89", textAnchor: "middle", fontSize: "8", fill: "#4b6344", children: "1,100 Peak" }),
            /* @__PURE__ */ jsx10("text", { x: "209", y: "89", textAnchor: "middle", fontSize: "8", fill: "#a34435", children: "1,420 Max" })
          ] }),
          /* @__PURE__ */ jsx10("div", { style: { fontSize: 11, fontWeight: 600, color: weeklyMetMin > 1420 ? "var(--s-rust)" : "var(--s-sage)", marginTop: 2 }, children: metZoneText }),
          state.workouts_14d.length > 0 && /* @__PURE__ */ jsxs10("div", { style: { marginTop: 12, paddingTop: 10, borderTop: "1px solid var(--s-border)", display: "flex", flexDirection: "column", gap: 6 }, children: [
            /* @__PURE__ */ jsx10("div", { style: { fontSize: 11, fontWeight: 600, color: "var(--s-muted)" }, children: "Recent Workouts (14d)" }),
            state.workouts_14d.slice(0, 6).map((w) => {
              const exList = w.exercises ?? [];
              const ex0 = exList[0];
              const label = exList.length > 1 ? `${w.modality.replace("_", " ").toUpperCase()} \xB7 ${exList.length} exercises` : ex0?.name ? `${ex0.name} \xB7 ${ex0.sets ?? 3}\xD7${ex0.reps ?? 8} @ ${ex0.weight_kg ?? 0}kg` : `${w.modality} \xB7 ${w.duration_min} min`;
              return /* @__PURE__ */ jsxs10("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 11, gap: 6 }, children: [
                /* @__PURE__ */ jsx10("span", { style: { overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: label }),
                /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }, children: [
                  /* @__PURE__ */ jsxs10("span", { className: "somatic-mono", style: { color: "var(--s-muted)" }, children: [
                    "+",
                    Math.round(w.met_minutes),
                    " \xB7 ",
                    formatDisplayDate(w.date)
                  ] }),
                  onDeleteWorkout && /* @__PURE__ */ jsx10(
                    "button",
                    {
                      type: "button",
                      onClick: () => onDeleteWorkout(w.id),
                      "aria-label": `Remove ${w.modality} workout`,
                      className: "somatic-chip",
                      style: { minHeight: 36, padding: "2px 6px", color: "var(--s-rust)", borderColor: "var(--s-rust)" },
                      children: /* @__PURE__ */ jsx10(TrashIcon, { size: 12 })
                    }
                  )
                ] })
              ] }, w.id);
            })
          ] })
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsx10(
      IntervalTimerModal,
      {
        open: stretchModalOpen,
        onClose: closeGuidedStretch,
        eyebrow: `Guided Morning Stretch \xB7 Step ${activeStretchStep.stepNumber} of ${STRETCH_ROUTINE_STEPS.length}`,
        title: activeStretchStep.title,
        maxWidth: 520,
        totalSeconds: activeStretchStep.durationSec,
        secondsLeft: stretchSecLeft,
        running: stretchRunning,
        centerLabel: formatMMSS(stretchSecLeft),
        statusLabel: stretchRunning ? "ACTIVE" : "PAUSED",
        accentColor: "var(--s-sage)",
        ringSize: 138,
        stepTitle: activeStretchStep.focusArea,
        stepSubtitle: activeStretchStep.cue,
        stepMeta: `Step ${activeStretchStep.stepNumber} / ${STRETCH_ROUTINE_STEPS.length}`,
        totalSteps: STRETCH_ROUTINE_STEPS.length,
        currentStepIndex: stretchStepIdx,
        completedStepIndices: STRETCH_ROUTINE_STEPS.map(
          (st, idx) => idx < stretchStepIdx || guidedStretchCompleted.includes(st.label) ? idx : -1
        ).filter((i) => i >= 0),
        onJumpStep: (idx) => jumpStretchStep(idx),
        visualSlot: /* @__PURE__ */ jsx10(
          "div",
          {
            className: "somatic-stretch-panel",
            style: {
              width: "100%",
              aspectRatio: "285 / 171",
              backgroundImage: "url('/apps/somatic/api/assets/morning_stretch_croc.jpg')",
              backgroundSize: "200% 600%",
              backgroundPosition: `${activeStretchStep.col * 100}% ${activeStretchStep.row / 5 * 100}%`
            },
            children: /* @__PURE__ */ jsxs10(
              "span",
              {
                className: "somatic-pill somatic-mono",
                style: {
                  position: "absolute",
                  top: 8,
                  left: 8,
                  background: "var(--s-sage)",
                  borderColor: "var(--s-sage)",
                  color: "#ffffff",
                  fontSize: 10,
                  fontWeight: 700
                },
                children: [
                  "DO NOW \xB7 ",
                  activeStretchStep.focusArea
                ]
              }
            )
          }
        ),
        nextStepPreview: /* @__PURE__ */ jsx10("div", { style: { display: "flex", alignItems: "center", gap: 10, padding: "8px 10px", borderRadius: 12, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: nextStretchStep ? /* @__PURE__ */ jsxs10(Fragment4, { children: [
          /* @__PURE__ */ jsx10(
            "div",
            {
              className: "somatic-stretch-panel",
              style: {
                width: 82,
                aspectRatio: "285 / 171",
                flexShrink: 0,
                backgroundImage: "url('/apps/somatic/api/assets/morning_stretch_croc.jpg')",
                backgroundSize: "200% 600%",
                backgroundPosition: `${nextStretchStep.col * 100}% ${nextStretchStep.row / 5 * 100}%`
              }
            }
          ),
          /* @__PURE__ */ jsxs10("div", { style: { flex: 1, minWidth: 0 }, children: [
            /* @__PURE__ */ jsxs10("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", textTransform: "uppercase" }, children: [
              "Up Next \xB7 ",
              formatMMSS(nextStretchStep.durationSec)
            ] }),
            /* @__PURE__ */ jsx10("div", { style: { fontSize: 13, fontWeight: 600 }, children: nextStretchStep.title }),
            /* @__PURE__ */ jsx10("div", { style: { fontSize: 11, color: "var(--s-muted)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: nextStretchStep.cue })
          ] })
        ] }) : /* @__PURE__ */ jsx10("div", { style: { fontSize: 12, fontWeight: 600, color: "var(--s-sage)" }, children: "Final Step (12/12) \u2014 Finish strong to mark Morning Stretch complete!" }) }),
        onToggleRunning: () => setStretchRunning((r2) => !r2),
        primaryActionLabel: stretchRunning ? "Pause" : "Resume",
        onPrevStep: () => jumpStretchStep(stretchStepIdx - 1),
        prevDisabled: stretchStepIdx === 0,
        onNextStep: stretchStepIdx + 1 < STRETCH_ROUTINE_STEPS.length ? () => jumpStretchStep(stretchStepIdx + 1) : void 0,
        onFinishNow: finishGuidedStretchNow,
        finishLabel: "Finish & Mark Stretch Done"
      }
    ),
    /* @__PURE__ */ jsx10(
      IntervalTimerModal,
      {
        open: tvaModalOpen,
        onClose: closeTvaModal,
        eyebrow: `TVA Stomach Vacuum \xB7 Round ${tvaRound} / ${tvaRounds}`,
        title: tvaPhase === "work" ? "Exhale & Draw Navel to Spine" : "Recovery Nasal Breathing",
        maxWidth: 460,
        totalSeconds: tvaPhase === "work" ? tvaHoldSec : 20,
        secondsLeft: tvaSecLeft,
        running: tvaRunning,
        centerLabel: formatMMSS(tvaSecLeft),
        statusLabel: tvaPhase === "work" ? "VACUUM" : "RECOVER",
        accentColor: tvaPhase === "work" ? "var(--s-sage)" : "var(--s-amber)",
        ringSize: 144,
        stepTitle: tvaPhase === "work" ? `Hold Isometric Vacuum (${tvaHoldSec}s)` : "Diaphragm Recovery (20s)",
        stepSubtitle: tvaPhase === "work" ? "Exhale gently, draw navel toward spine while keeping neck & jaw relaxed." : "Relax diaphragm for 20s nasal breathing before next round.",
        stepMeta: `Round ${tvaRound} / ${tvaRounds}`,
        totalSteps: tvaRounds,
        currentStepIndex: Math.max(0, tvaRound - 1),
        completedStepIndices: Array.from({ length: Math.max(0, tvaRound - 1) }, (_, i) => i),
        visualSlot: /* @__PURE__ */ jsx10(
          "img",
          {
            src: "/apps/somatic/api/assets/tva_vacuum_croc.png",
            alt: "Crocodile 4-step TVA stomach vacuum guide",
            style: { width: "100%", height: 210, objectFit: "contain", borderRadius: 12, background: "#ffffff", border: "1px solid var(--s-border)" }
          }
        ),
        onToggleRunning: () => setTvaRunning((r2) => !r2),
        primaryActionLabel: tvaRunning ? "Pause" : "Resume",
        onFinishNow: async () => {
          await onToggleHabit({ tva_vacuums_done: 1 });
          closeTvaModal();
        },
        finishLabel: "Finish & Log"
      }
    ),
    /* @__PURE__ */ jsx10(
      SomaticModal,
      {
        open: lightboxImage !== null,
        onClose: () => setLightboxImage(null),
        title: lightboxImage?.title ?? "Exercise Guide",
        maxWidth: 560,
        children: lightboxImage && /* @__PURE__ */ jsx10(
          "img",
          {
            src: lightboxImage.src,
            alt: lightboxImage.title,
            style: { width: "100%", height: "auto", maxHeight: "72dvh", objectFit: "contain", borderRadius: 12, display: "block", margin: "0 auto" }
          }
        )
      }
    )
  ] });
}

// src/components/SignalsView.tsx
import { useEffect as useEffect6, useState as useState7 } from "react";

// src/components/HydrationHeatmap.tsx
import { Fragment as Fragment5, jsx as jsx11, jsxs as jsxs11 } from "react/jsx-runtime";
function HydrationHeatmap({ days, onSelectDate }) {
  const sorted = [...days].sort((a, b) => a.date.localeCompare(b.date));
  const colors = ["#e9eee8", "#c7ddce", "#91bea5", "#599679", "#306a50"];
  const latest = sorted.at(-1)?.date;
  const latestMs = latest ? Date.parse(`${latest}T00:00:00Z`) : 0;
  const cutoffMs = latestMs - 89 * 864e5;
  const visible = sorted.filter((day) => Date.parse(`${day.date}T00:00:00Z`) >= cutoffMs);
  const firstMs = visible.length ? Date.parse(`${visible[0].date}T00:00:00Z`) : 0;
  const span = visible.length ? Math.round((latestMs - firstMs) / 864e5) + 1 : 0;
  return /* @__PURE__ */ jsxs11("div", { className: "somatic-card", children: [
    /* @__PURE__ */ jsx11("h3", { className: "somatic-serif", children: "Hydration history" }),
    sorted.length === 0 ? /* @__PURE__ */ jsx11("p", { children: "No daily hydration data yet." }) : /* @__PURE__ */ jsxs11(Fragment5, { children: [
      /* @__PURE__ */ jsx11("p", { style: { fontSize: 11, color: "var(--s-muted)" }, children: "Select a day to view its log. Darker squares indicate more water; blank spaces have no daily history. Showing up to 90 calendar days." }),
      /* @__PURE__ */ jsx11("svg", { role: "group", "aria-label": "Daily water intake", viewBox: `0 0 210 ${Math.ceil(span / 7) * 30}`, style: { width: "100%", maxWidth: 350 }, children: visible.map((day) => {
        const index = Math.round((Date.parse(`${day.date}T00:00:00Z`) - firstMs) / 864e5);
        const level = Math.min(4, Math.floor(Math.max(0, day.water_ml) / 500));
        return /* @__PURE__ */ jsx11("rect", { x: index % 7 * 30, y: Math.floor(index / 7) * 30, width: "26", height: "26", rx: "4", fill: colors[level], role: "button", tabIndex: 0, "aria-label": `${day.date}: ${day.water_ml} ml`, onClick: () => onSelectDate(day.date), onKeyDown: (event) => {
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            onSelectDate(day.date);
          }
        }, children: /* @__PURE__ */ jsx11("title", { children: `${day.date}: ${day.water_ml} ml` }) }, day.date);
      }) })
    ] })
  ] });
}

// src/components/HomaCalculator.tsx
import { useState as useState6 } from "react";
import { jsx as jsx12, jsxs as jsxs12 } from "react/jsx-runtime";
function homaIr(glucose, insulin) {
  if (!glucose.trim() || !insulin.trim()) return null;
  const g = Number(glucose);
  const i = Number(insulin);
  if (!Number.isFinite(g) || !Number.isFinite(i) || g <= 0 || i <= 0) return null;
  return (g * i / 22.5).toFixed(2);
}
function HomaCalculator() {
  const [glucose, setGlucose] = useState6("");
  const [insulin, setInsulin] = useState6("");
  const result = homaIr(glucose, insulin);
  return /* @__PURE__ */ jsxs12("div", { children: [
    /* @__PURE__ */ jsxs12("div", { className: "somatic-grid-2", children: [
      /* @__PURE__ */ jsxs12("label", { className: "somatic-field-grow", children: [
        /* @__PURE__ */ jsx12("span", { className: "somatic-field-label", children: "Fasting glucose (mmol/L)" }),
        /* @__PURE__ */ jsx12("input", { type: "number", min: "0", step: "any", value: glucose, onChange: (e) => setGlucose(e.target.value), className: "somatic-input somatic-mono" })
      ] }),
      /* @__PURE__ */ jsxs12("label", { className: "somatic-field-grow", children: [
        /* @__PURE__ */ jsx12("span", { className: "somatic-field-label", children: "Fasting insulin (\xB5IU/mL)" }),
        /* @__PURE__ */ jsx12("input", { type: "number", min: "0", step: "any", value: insulin, onChange: (e) => setInsulin(e.target.value), className: "somatic-input somatic-mono" })
      ] })
    ] }),
    /* @__PURE__ */ jsxs12("p", { "aria-live": "polite", className: "somatic-mono", children: [
      "HOMA-IR: ",
      result ?? "\u2014"
    ] })
  ] });
}

// src/components/SignalsView.tsx
import { jsx as jsx13, jsxs as jsxs13 } from "react/jsx-runtime";
function SignalsView({
  state,
  historyDays,
  onSelectDate,
  onToggleHabit,
  onLogMeasurement,
  onLogLab,
  onOpenWeighPlate
}) {
  const habitToday = state.habits_14d.find((h) => h.date === state.today) || {
    date: state.today,
    day_mode: "training",
    sleep_hours: 7.5,
    steps_count: 0,
    tva_vacuums_done: 0,
    etre_168_adhered: 0,
    caffeine_before_1400: 1,
    kitchen_closed_1930: 0,
    screens_off_2130: 0,
    epa_dha_2000mg: 0,
    morning_stretch_done: 0,
    commute_to_work: 0,
    commute_to_home: 0
  };
  const latestMeas = state.measurements[0];
  const [weightKg, setWeightKg] = useState7(latestMeas?.weight_kg ?? 104);
  const [waistCm, setWaistCm] = useState7(latestMeas?.waist_cm ?? 101);
  const [tension, setTension] = useState7(latestMeas?.peritoneal_tension_score ?? 4);
  const [sleepInput, setSleepInput] = useState7(habitToday.sleep_hours);
  const [stepsInput, setStepsInput] = useState7(habitToday.steps_count);
  const [alt, setAlt] = useState7("");
  const [tg, setTg] = useState7("");
  const [hba1c, setHba1c] = useState7("");
  const [gapClusterFilter, setGapClusterFilter] = useState7("all");
  useEffect6(() => {
    setSleepInput(habitToday.sleep_hours);
    setStepsInput(habitToday.steps_count);
  }, [habitToday.sleep_hours, habitToday.steps_count, state.today]);
  const habitItems = [
    { key: "morning_stretch_done", label: "Crocodile Stretch", val: habitToday.morning_stretch_done ?? 0 },
    { key: "tva_vacuums_done", label: "TVA Vacuums", val: habitToday.tva_vacuums_done },
    { key: "commute_to_work", label: "To Work (3.1 km)", val: habitToday.commute_to_work ?? 0 },
    { key: "commute_to_home", label: "To Home (3.1 km)", val: habitToday.commute_to_home ?? 0 },
    { key: "etre_168_adhered", label: "16:8 eTRE", val: habitToday.etre_168_adhered },
    { key: "caffeine_before_1400", label: "Caffeine < 14:00", val: habitToday.caffeine_before_1400 },
    { key: "kitchen_closed_1930", label: "Kitchen Close 19:30", val: habitToday.kitchen_closed_1930 },
    { key: "screens_off_2130", label: "Screens Off 21:30", val: habitToday.screens_off_2130 },
    { key: "epa_dha_2000mg", label: "2g EPA/DHA", val: habitToday.epa_dha_2000mg }
  ];
  const bannerClass = (sev) => {
    if (sev === "warning") return "somatic-banner-rust";
    if (sev === "defense_active") return "somatic-banner-amber";
    return "somatic-banner-sage";
  };
  const microSpec = [
    { key: "epa_dha_mg", label: "EPA/DHA (Brain)", target: 2e3, unit: "mg" },
    { key: "choline_mg", label: "Choline (Brain)", target: 550, unit: "mg" },
    { key: "magnesium_mg", label: "Magnesium (Brain/Muscle)", target: 420, unit: "mg" },
    { key: "folate_mcg", label: "Folate B9 (Brain)", target: 400, unit: "mcg" },
    { key: "vitamin_b12_mcg", label: "Vitamin B12 (Brain)", target: 2.4, unit: "mcg" },
    { key: "potassium_mg", label: "Potassium (Hydration)", target: 3500, unit: "mg" },
    { key: "calcium_mg", label: "Calcium (Electrolytes)", target: 1e3, unit: "mg" },
    { key: "iron_mg", label: "Iron (Oxygen)", target: 11, unit: "mg" },
    { key: "zinc_mg", label: "Zinc (Recovery)", target: 11, unit: "mg" },
    { key: "vitamin_c_mg", label: "Vitamin C", target: 90, unit: "mg" },
    { key: "vitamin_d_mcg", label: "Vitamin D", target: 15, unit: "mcg" },
    { key: "selenium_mcg", label: "Selenium (Hepatic)", target: 55, unit: "mcg" }
  ];
  const microsToday = state.diagnostics.micronutrients_today ?? {};
  const gaps = state.diagnostics.nutrient_gaps ?? [];
  const pendingLabels = state.pending_labels ?? [];
  return /* @__PURE__ */ jsxs13("div", { className: "somatic-two-col", style: { display: "grid", gap: 16 }, children: [
    /* @__PURE__ */ jsxs13("div", { style: { display: "flex", flexDirection: "column", gap: 14 }, children: [
      /* @__PURE__ */ jsxs13("div", { style: { display: "flex", flexDirection: "column", gap: 8 }, children: [
        /* @__PURE__ */ jsxs13("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "baseline" }, children: [
          /* @__PURE__ */ jsx13("h2", { className: "somatic-serif", style: { fontSize: 19, fontWeight: 600, margin: 0 }, children: "What Is Working vs. Failing" }),
          /* @__PURE__ */ jsx13("span", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-muted)" }, children: formatDisplayDate(state.today) })
        ] }),
        state.diagnostics.insights.length === 0 ? /* @__PURE__ */ jsxs13("div", { className: "somatic-banner-sage", children: [
          "All clinical guardrails are nominal on ",
          formatDisplayDate(state.today),
          ". Keep executing steady protein, hydration, and 16:8 timing."
        ] }) : state.diagnostics.insights.map((ins) => /* @__PURE__ */ jsxs13("div", { className: bannerClass(ins.severity), children: [
          /* @__PURE__ */ jsx13("div", { style: { fontWeight: 600 }, children: ins.title }),
          /* @__PURE__ */ jsx13("p", { style: { margin: "4px 0 0", color: "var(--s-muted)", lineHeight: 1.5 }, children: ins.message })
        ] }, ins.id))
      ] }),
      /* @__PURE__ */ jsxs13("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        /* @__PURE__ */ jsx13("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Daily Protocol Habits" }),
        /* @__PURE__ */ jsxs13("div", { className: "somatic-grid-responsive-2", children: [
          /* @__PURE__ */ jsxs13("div", { className: "somatic-inline-input-row", children: [
            /* @__PURE__ */ jsxs13("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx13("span", { className: "somatic-field-label", children: "Last Night Sleep (h)" }),
              /* @__PURE__ */ jsx13(
                "input",
                {
                  type: "number",
                  inputMode: "decimal",
                  step: "0.5",
                  value: sleepInput,
                  onChange: (e) => setSleepInput(Number(e.target.value)),
                  className: "somatic-input somatic-mono"
                }
              )
            ] }),
            /* @__PURE__ */ jsx13(
              "button",
              {
                type: "button",
                onClick: () => onToggleHabit({ sleep_hours: sleepInput }),
                className: "somatic-btn-primary",
                style: { minHeight: 42, padding: "0 14px", flexShrink: 0 },
                children: "Save"
              }
            )
          ] }),
          /* @__PURE__ */ jsxs13("div", { className: "somatic-inline-input-row", children: [
            /* @__PURE__ */ jsxs13("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx13("span", { className: "somatic-field-label", children: "Daily Steps (10k goal)" }),
              /* @__PURE__ */ jsx13(
                "input",
                {
                  type: "number",
                  inputMode: "numeric",
                  step: "500",
                  value: stepsInput,
                  onChange: (e) => setStepsInput(Number(e.target.value)),
                  className: "somatic-input somatic-mono"
                }
              )
            ] }),
            /* @__PURE__ */ jsx13(
              "button",
              {
                type: "button",
                onClick: () => onToggleHabit({ steps_count: stepsInput }),
                className: "somatic-btn-primary",
                style: { minHeight: 42, padding: "0 14px", flexShrink: 0 },
                children: "Save"
              }
            )
          ] })
        ] }),
        /* @__PURE__ */ jsx13("div", { className: "somatic-grid-2", children: habitItems.map((h) => /* @__PURE__ */ jsxs13(
          "button",
          {
            type: "button",
            onClick: () => onToggleHabit({ [h.key]: !h.val }),
            className: `somatic-btn somatic-btn-compact ${h.val ? "somatic-btn-active" : ""}`,
            style: { justifyContent: "flex-start" },
            children: [
              /* @__PURE__ */ jsx13(
                "span",
                {
                  style: {
                    width: 17,
                    height: 17,
                    borderRadius: 999,
                    border: "1px solid var(--s-border)",
                    display: "inline-flex",
                    alignItems: "center",
                    justifyContent: "center",
                    background: h.val ? "var(--s-sage)" : "transparent",
                    color: "#ffffff",
                    flexShrink: 0
                  },
                  children: h.val ? /* @__PURE__ */ jsx13(CheckIcon, { size: 11 }) : null
                }
              ),
              /* @__PURE__ */ jsx13("span", { style: { textAlign: "left", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: h.label })
            ]
          },
          h.key
        )) })
      ] }),
      /* @__PURE__ */ jsx13(HydrationHeatmap, { days: historyDays, onSelectDate }),
      /* @__PURE__ */ jsxs13("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
        /* @__PURE__ */ jsxs13("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between" }, children: [
          /* @__PURE__ */ jsxs13("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
            /* @__PURE__ */ jsx13(CalendarIcon, { size: 17 }),
            /* @__PURE__ */ jsx13("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Complete Tracking History" })
          ] }),
          /* @__PURE__ */ jsxs13("span", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-muted)" }, children: [
            historyDays.length,
            " days"
          ] })
        ] }),
        historyDays.length === 0 ? /* @__PURE__ */ jsx13("p", { style: { fontSize: 12, color: "var(--s-muted)", margin: 0 }, children: "Historical summary appears here as daily logs accumulate." }) : /* @__PURE__ */ jsx13("div", { style: { display: "flex", flexDirection: "column", gap: 8, maxHeight: 340, overflowY: "auto" }, children: historyDays.map((d) => {
          const isSelected = d.date === state.today;
          return /* @__PURE__ */ jsxs13(
            "button",
            {
              type: "button",
              onClick: () => onSelectDate(d.date),
              style: {
                textAlign: "left",
                padding: 10,
                borderRadius: 14,
                border: `1px solid ${isSelected ? "var(--s-sage)" : "var(--s-border)"}`,
                background: isSelected ? "rgba(75, 99, 68, 0.12)" : "var(--s-bg)",
                color: "var(--s-ink)",
                cursor: "pointer"
              },
              children: [
                /* @__PURE__ */ jsxs13("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }, children: [
                  /* @__PURE__ */ jsx13("strong", { className: "somatic-serif", style: { fontSize: 13 }, children: formatDisplayDate(d.date) }),
                  /* @__PURE__ */ jsxs13("div", { style: { display: "flex", gap: 4, flexWrap: "wrap" }, children: [
                    /* @__PURE__ */ jsx13(
                      "span",
                      {
                        className: "somatic-pill somatic-mono",
                        style: {
                          fontSize: 9,
                          padding: "2px 7px",
                          color: d.morning_stretch_done ? "var(--s-sage)" : "var(--s-amber)",
                          borderColor: d.morning_stretch_done ? "var(--s-sage)" : "var(--s-amber)"
                        },
                        children: d.morning_stretch_done ? "Stretch \u2713" : "Stiff"
                      }
                    ),
                    d.commute_km > 0 && /* @__PURE__ */ jsxs13("span", { className: "somatic-pill somatic-pill-sage somatic-mono", style: { fontSize: 9, padding: "2px 7px" }, children: [
                      d.commute_km.toFixed(1),
                      " km"
                    ] })
                  ] })
                ] }),
                /* @__PURE__ */ jsxs13("div", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-muted)", marginTop: 4 }, children: [
                  Math.round(d.kcal),
                  " kcal \xB7 ",
                  Math.round(d.protein_g),
                  "g P \xB7 ",
                  (d.water_ml / 1e3).toFixed(2),
                  "L \xB7 ",
                  d.steps.toLocaleString(),
                  " steps \xB7 ",
                  Math.round(d.met_min),
                  " MET-m"
                ] })
              ]
            },
            d.date
          );
        }) })
      ] })
    ] }),
    /* @__PURE__ */ jsxs13("div", { style: { display: "flex", flexDirection: "column", gap: 14 }, children: [
      pendingLabels.length > 0 && /* @__PURE__ */ jsxs13("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
        /* @__PURE__ */ jsxs13("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between" }, children: [
          /* @__PURE__ */ jsxs13("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
            /* @__PURE__ */ jsx13(CameraUploadIcon, { size: 17 }),
            /* @__PURE__ */ jsxs13("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: [
              "Saved Label Photos (",
              pendingLabels.length,
              ")"
            ] })
          ] }),
          /* @__PURE__ */ jsx13("span", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: "Stored on disk" })
        ] }),
        /* @__PURE__ */ jsx13("div", { style: { display: "flex", flexDirection: "column", gap: 8 }, children: pendingLabels.slice(0, 8).map((lbl) => /* @__PURE__ */ jsxs13(
          "div",
          {
            style: {
              display: "flex",
              alignItems: "center",
              gap: 10,
              padding: 8,
              borderRadius: 12,
              border: "1px solid var(--s-border)",
              background: "var(--s-bg)"
            },
            children: [
              lbl.filename ? /* @__PURE__ */ jsx13(
                "img",
                {
                  src: `/apps/somatic/api/uploads/${lbl.filename}`,
                  alt: lbl.food_name,
                  style: { width: 48, height: 48, objectFit: "cover", borderRadius: 8, flexShrink: 0 }
                }
              ) : null,
              /* @__PURE__ */ jsxs13("div", { style: { flex: 1, minWidth: 0 }, children: [
                /* @__PURE__ */ jsx13("div", { style: { fontSize: 12, fontWeight: 600 }, children: lbl.food_name }),
                /* @__PURE__ */ jsxs13("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", marginTop: 2 }, children: [
                  lbl.grams ? `${lbl.grams}g \xB7 ` : "",
                  formatDisplayDate(lbl.date),
                  " \xB7 ",
                  lbl.status.replace("_", " ")
                ] }),
                lbl.notes && /* @__PURE__ */ jsx13("div", { style: { fontSize: 11, color: "var(--s-muted)", marginTop: 2 }, children: lbl.notes })
              ] })
            ]
          },
          lbl.id
        )) })
      ] }),
      /* @__PURE__ */ jsxs13("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
        /* @__PURE__ */ jsxs13("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }, children: [
          /* @__PURE__ */ jsx13("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Weight & L4-L5 Waist Trend" }),
          /* @__PURE__ */ jsxs13("div", { style: { display: "flex", gap: 6, flexWrap: "wrap" }, children: [
            /* @__PURE__ */ jsxs13("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10 }, children: [
              "\u0394Start ",
              ((latestMeas?.weight_kg ?? 104) - state.profile.baseline_weight_kg).toFixed(1),
              " kg"
            ] }),
            /* @__PURE__ */ jsxs13("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10, color: "var(--s-sage)", borderColor: "var(--s-sage)" }, children: [
              "Waist ",
              ((latestMeas?.waist_cm ?? 101) - state.profile.baseline_waist_cm).toFixed(1),
              " cm"
            ] })
          ] })
        ] }),
        (() => {
          const pts = [...state.measurements].reverse().slice(-12);
          const wMin = Math.min(86, ...pts.map((p) => p.waist_cm));
          const wMax = Math.max(103, ...pts.map((p) => p.waist_cm));
          const wtMin = Math.min(88, ...pts.map((p) => p.weight_kg));
          const wtMax = Math.max(106, ...pts.map((p) => p.weight_kg));
          const yWaist = (v) => 66 - (v - wMin) / Math.max(1, wMax - wMin) * 54;
          const yWeight = (v) => 66 - (v - wtMin) / Math.max(1, wtMax - wtMin) * 54;
          const xAt = (i) => pts.length <= 1 ? 140 : 12 + i / (pts.length - 1) * 256;
          const waistPath = pts.map((p, i) => `${i === 0 ? "M" : "L"}${xAt(i).toFixed(1)},${yWaist(p.waist_cm).toFixed(1)}`).join(" ");
          const weightPath = pts.map((p, i) => `${i === 0 ? "M" : "L"}${xAt(i).toFixed(1)},${yWeight(p.weight_kg).toFixed(1)}`).join(" ");
          return /* @__PURE__ */ jsxs13("svg", { viewBox: "0 0 280 76", style: { width: "100%", height: 76, display: "block", background: "var(--s-bg)", borderRadius: 12, border: "1px solid var(--s-border)" }, children: [
            /* @__PURE__ */ jsx13("line", { x1: 12, y1: yWaist(96), x2: 268, y2: yWaist(96), stroke: "#c46c27", strokeWidth: 1, strokeDasharray: "3 3", opacity: 0.65 }),
            /* @__PURE__ */ jsx13("line", { x1: 12, y1: yWaist(88), x2: 268, y2: yWaist(88), stroke: "#4b6344", strokeWidth: 1, strokeDasharray: "3 3", opacity: 0.65 }),
            pts.length >= 2 && /* @__PURE__ */ jsx13("path", { d: weightPath, fill: "none", stroke: "var(--s-muted)", strokeWidth: 1.6, strokeLinecap: "round" }),
            pts.length >= 2 && /* @__PURE__ */ jsx13("path", { d: waistPath, fill: "none", stroke: "var(--s-sage)", strokeWidth: 2.2, strokeLinecap: "round" }),
            pts.map((p, i) => /* @__PURE__ */ jsxs13("g", { children: [
              /* @__PURE__ */ jsx13("circle", { cx: xAt(i), cy: yWeight(p.weight_kg), r: 2.2, fill: "var(--s-muted)" }),
              /* @__PURE__ */ jsx13("circle", { cx: xAt(i), cy: yWaist(p.waist_cm), r: 2.8, fill: "var(--s-sage)" })
            ] }, p.id)),
            /* @__PURE__ */ jsx13("text", { x: 14, y: Math.max(10, yWaist(96) - 2), fontSize: 7, fill: "#c46c27", children: "96cm clinical" }),
            /* @__PURE__ */ jsx13("text", { x: 212, y: Math.min(72, yWaist(88) + 8), fontSize: 7, fill: "#4b6344", children: "88cm goal" })
          ] });
        })(),
        /* @__PURE__ */ jsxs13("div", { style: { display: "flex", flexWrap: "wrap", gap: 10, fontSize: 10, color: "var(--s-muted)" }, className: "somatic-mono", children: [
          /* @__PURE__ */ jsxs13("span", { style: { display: "inline-flex", alignItems: "center", gap: 4 }, children: [
            /* @__PURE__ */ jsx13("span", { style: { width: 8, height: 8, borderRadius: 99, background: "var(--s-sage)" } }),
            "Waist (",
            (latestMeas?.waist_cm ?? 101).toFixed(1),
            " cm)"
          ] }),
          /* @__PURE__ */ jsxs13("span", { style: { display: "inline-flex", alignItems: "center", gap: 4 }, children: [
            /* @__PURE__ */ jsx13("span", { style: { width: 8, height: 8, borderRadius: 99, background: "var(--s-muted)" } }),
            "Weight (",
            (latestMeas?.weight_kg ?? 104).toFixed(1),
            " kg)"
          ] })
        ] }),
        /* @__PURE__ */ jsxs13("div", { style: { display: "flex", flexWrap: "wrap", gap: 6 }, children: [
          /* @__PURE__ */ jsxs13("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10 }, children: [
            "7d Water: ",
            (state.diagnostics.avg_water_7d_l ?? 0).toFixed(2),
            " L/d (",
            Math.round(state.diagnostics.late_water_pct ?? 0),
            "% >18h)"
          ] }),
          /* @__PURE__ */ jsxs13("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10 }, children: [
            "Leptin Refeed: ",
            state.diagnostics.days_until_leptin_refeed === 0 ? "Active Window" : `in ${state.diagnostics.days_until_leptin_refeed ?? 42}d`
          ] })
        ] }),
        state.diagnostics.hydration_blocks && /* @__PURE__ */ jsxs13("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", display: "flex", justifyContent: "space-between", gap: 6, padding: "6px 9px", borderRadius: 10, background: "var(--s-bg)", border: "1px solid var(--s-border)" }, children: [
          /* @__PURE__ */ jsxs13("span", { children: [
            "AM <12h: ",
            (state.diagnostics.hydration_blocks.morning_ml / 1e3).toFixed(2),
            "L"
          ] }),
          /* @__PURE__ */ jsxs13("span", { children: [
            "PM 12\u201318h: ",
            (state.diagnostics.hydration_blocks.afternoon_ml / 1e3).toFixed(2),
            "L"
          ] }),
          /* @__PURE__ */ jsxs13("span", { children: [
            "Eve >18h: ",
            (state.diagnostics.hydration_blocks.evening_ml / 1e3).toFixed(2),
            "L"
          ] })
        ] }),
        /* @__PURE__ */ jsxs13("div", { className: "somatic-grid-3", children: [
          /* @__PURE__ */ jsxs13("label", { style: { fontSize: 11 }, children: [
            /* @__PURE__ */ jsx13("span", { style: { color: "var(--s-muted)" }, children: "Weight (kg)" }),
            /* @__PURE__ */ jsx13("input", { type: "number", step: "0.1", value: weightKg, onChange: (e) => setWeightKg(Number(e.target.value)), className: "somatic-input somatic-mono", style: { marginTop: 4 } })
          ] }),
          /* @__PURE__ */ jsxs13("label", { style: { fontSize: 11 }, children: [
            /* @__PURE__ */ jsx13("span", { style: { color: "var(--s-muted)" }, children: "L4-L5 Waist (cm)" }),
            /* @__PURE__ */ jsx13("input", { type: "number", step: "0.1", value: waistCm, onChange: (e) => setWaistCm(Number(e.target.value)), className: "somatic-input somatic-mono", style: { marginTop: 4 } })
          ] }),
          /* @__PURE__ */ jsxs13("label", { style: { fontSize: 11 }, children: [
            /* @__PURE__ */ jsx13("span", { style: { color: "var(--s-muted)" }, children: "Tension (1-5)" }),
            /* @__PURE__ */ jsx13("input", { type: "number", min: 1, max: 5, value: tension, onChange: (e) => setTension(Number(e.target.value)), className: "somatic-input somatic-mono", style: { marginTop: 4 } })
          ] })
        ] }),
        /* @__PURE__ */ jsx13(
          "button",
          {
            type: "button",
            onClick: () => onLogMeasurement({ weight_kg: weightKg, waist_cm: waistCm, peritoneal_tension_score: tension, is_fasted: true }),
            className: "somatic-btn-primary",
            style: { width: "100%" },
            children: "Log Fasted Measurement"
          }
        )
      ] }),
      /* @__PURE__ */ jsxs13("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
        /* @__PURE__ */ jsxs13("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
          /* @__PURE__ */ jsx13("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Daily Micronutrients, Brain & Mineral Coverage" }),
          gaps.length > 0 && /* @__PURE__ */ jsxs13(
            "span",
            {
              className: "somatic-pill somatic-mono",
              style: {
                fontSize: 10,
                color: (state.diagnostics.critical_nutrient_alarms?.length ?? 0) > 0 ? "var(--s-rust)" : "var(--s-amber)",
                borderColor: (state.diagnostics.critical_nutrient_alarms?.length ?? 0) > 0 ? "var(--s-rust)" : "var(--s-amber)"
              },
              children: [
                /* @__PURE__ */ jsx13(AlertBellIcon, { size: 12 }),
                gaps.length,
                " Low"
              ]
            }
          )
        ] }),
        (state.diagnostics.critical_nutrient_alarms?.length ?? 0) > 0 && /* @__PURE__ */ jsxs13("div", { className: "somatic-banner-rust", style: { fontSize: 11, padding: "8px 10px", display: "flex", alignItems: "center", gap: 8 }, children: [
          /* @__PURE__ */ jsx13(AlertBellIcon, { size: 15 }),
          /* @__PURE__ */ jsxs13("span", { children: [
            /* @__PURE__ */ jsx13("strong", { children: "Nutrient Alarm (<40%):" }),
            " ",
            gaps.filter((g) => g.pct < 40).slice(0, 5).map((g) => `${g.label} (${Math.round(g.pct)}%)`).join(" \xB7 ")
          ] })
        ] }),
        /* @__PURE__ */ jsx13("div", { style: { display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: 8 }, children: microSpec.map((m) => {
          const val = Number(microsToday[m.key] ?? 0);
          const pct = Math.min(100, Math.round(val / m.target * 100));
          const critical = pct < 40;
          const low = pct < 60;
          return /* @__PURE__ */ jsxs13(
            "div",
            {
              style: {
                padding: 8,
                borderRadius: 12,
                border: `1px solid ${critical ? "rgba(163, 68, 53, 0.45)" : "var(--s-border)"}`,
                background: "var(--s-bg)"
              },
              children: [
                /* @__PURE__ */ jsxs13("div", { style: { display: "flex", justifyContent: "space-between", fontSize: 11 }, children: [
                  /* @__PURE__ */ jsx13("span", { style: { fontWeight: 600 }, children: m.label }),
                  /* @__PURE__ */ jsxs13("span", { className: "somatic-mono", style: { color: critical ? "var(--s-rust)" : low ? "var(--s-amber)" : "var(--s-sage)" }, children: [
                    pct,
                    "%"
                  ] })
                ] }),
                /* @__PURE__ */ jsx13("div", { style: { height: 4, borderRadius: 99, background: "var(--s-border)", marginTop: 5, overflow: "hidden" }, children: /* @__PURE__ */ jsx13("div", { style: { width: `${pct}%`, height: "100%", background: critical ? "var(--s-rust)" : low ? "var(--s-amber)" : "var(--s-sage)" } }) }),
                /* @__PURE__ */ jsxs13("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", marginTop: 3 }, children: [
                  val,
                  " / ",
                  m.target,
                  " ",
                  m.unit
                ] })
              ]
            },
            m.key
          );
        }) }),
        gaps.length > 0 && /* @__PURE__ */ jsxs13("div", { style: { display: "flex", flexDirection: "column", gap: 10, marginTop: 4 }, children: [
          /* @__PURE__ */ jsxs13("div", { style: { fontSize: 12, fontWeight: 600, color: "var(--s-amber)" }, children: [
            "Easy, Fast & Cheap Spain Sources for All ",
            gaps.length,
            " Lacking Nutrients:"
          ] }),
          /* @__PURE__ */ jsx13("div", { style: { display: "flex", flexWrap: "wrap", gap: 5 }, children: [
            { id: "all", label: `All (${gaps.length})` },
            { id: "brain", label: `Brain (${gaps.filter((g) => g.cluster === "brain").length})` },
            { id: "electrolytes", label: `Electrolytes (${gaps.filter((g) => g.cluster === "electrolytes").length})` },
            { id: "muscle", label: `Muscle (${gaps.filter((g) => g.cluster === "muscle").length})` },
            { id: "hepatic", label: `Hepatic (${gaps.filter((g) => g.cluster === "hepatic").length})` }
          ].map((cf) => /* @__PURE__ */ jsx13(
            "button",
            {
              type: "button",
              onClick: () => setGapClusterFilter(cf.id),
              className: `somatic-chip ${gapClusterFilter === cf.id ? "somatic-chip-active" : ""}`,
              style: { fontSize: 10, minHeight: 36, padding: "2px 9px" },
              children: cf.label
            },
            cf.id
          )) }),
          gaps.filter((g) => gapClusterFilter === "all" || g.cluster === gapClusterFilter).map((g) => /* @__PURE__ */ jsxs13(
            "div",
            {
              style: {
                fontSize: 11,
                padding: "9px 10px",
                borderRadius: 12,
                border: "1px solid rgba(196, 108, 39, 0.35)",
                background: "rgba(196, 108, 39, 0.06)"
              },
              children: [
                /* @__PURE__ */ jsxs13("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }, children: [
                  /* @__PURE__ */ jsx13("strong", { children: g.label }),
                  /* @__PURE__ */ jsxs13("span", { className: "somatic-mono", style: { fontSize: 10, color: g.pct < 40 ? "var(--s-rust)" : "var(--s-amber)" }, children: [
                    g.value,
                    " / ",
                    g.target,
                    " ",
                    g.unit,
                    " (",
                    Math.round(g.pct),
                    "%)"
                  ] })
                ] }),
                g.alternatives && g.alternatives.length > 0 ? /* @__PURE__ */ jsx13("div", { style: { display: "flex", flexDirection: "column", gap: 5 }, children: g.alternatives.map((alt2) => /* @__PURE__ */ jsxs13("div", { className: "somatic-alt-row", children: [
                  /* @__PURE__ */ jsxs13("div", { style: { minWidth: 0, flex: 1 }, children: [
                    /* @__PURE__ */ jsxs13("div", { style: { fontWeight: 600, display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }, children: [
                      /* @__PURE__ */ jsx13("span", { children: alt2.label }),
                      alt2.spain_price_eur && /* @__PURE__ */ jsx13("span", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-sage)", fontWeight: 600 }, children: alt2.spain_price_eur })
                    ] }),
                    /* @__PURE__ */ jsxs13("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", marginTop: 2 }, children: [
                      alt2.pct_target ? `${alt2.pct_target}% Target` : alt2.yield_text,
                      alt2.prep_time ? ` \xB7 ${alt2.prep_time}` : "",
                      alt2.source_type ? ` \xB7 ${alt2.source_type}` : ""
                    ] })
                  ] }),
                  onOpenWeighPlate && /* @__PURE__ */ jsx13(
                    "button",
                    {
                      type: "button",
                      onClick: () => onOpenWeighPlate(alt2.food_id),
                      className: "somatic-chip",
                      style: {
                        fontSize: 10,
                        minHeight: 36,
                        padding: "3px 9px",
                        color: "var(--s-sage)",
                        borderColor: "var(--s-sage)",
                        whiteSpace: "nowrap",
                        flexShrink: 0
                      },
                      children: "Weigh \u2192"
                    }
                  )
                ] }, alt2.food_id)) }) : /* @__PURE__ */ jsxs13("div", { style: { color: "var(--s-muted)", marginTop: 3 }, children: [
                  "Add ",
                  g.swap
                ] })
              ]
            },
            g.key
          ))
        ] })
      ] }),
      /* @__PURE__ */ jsxs13("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
        /* @__PURE__ */ jsx13("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Clinical Blood Panel (Baseline / Wk 12)" }),
        state.labs.length > 0 && (() => {
          const baseline = state.labs[0];
          const latest = state.labs[state.labs.length - 1];
          return /* @__PURE__ */ jsxs13("div", { className: "somatic-mono", style: { fontSize: 11, padding: "8px 10px", borderRadius: 10, background: "var(--s-bg)", border: "1px solid var(--s-border)", display: "flex", flexWrap: "wrap", gap: 10 }, children: [
            /* @__PURE__ */ jsxs13("span", { children: [
              "Latest (",
              latest.phase,
              "):"
            ] }),
            /* @__PURE__ */ jsxs13("span", { children: [
              "ALT ",
              latest.alt_u_l ?? "\u2014",
              state.labs.length > 1 && latest.alt_u_l != null && baseline.alt_u_l != null ? ` (${latest.alt_u_l - baseline.alt_u_l >= 0 ? "+" : ""}${latest.alt_u_l - baseline.alt_u_l})` : ""
            ] }),
            /* @__PURE__ */ jsxs13("span", { children: [
              "TG ",
              latest.fasting_triglycerides_mg_dl ?? "\u2014",
              state.labs.length > 1 && latest.fasting_triglycerides_mg_dl != null && baseline.fasting_triglycerides_mg_dl != null ? ` (${latest.fasting_triglycerides_mg_dl - baseline.fasting_triglycerides_mg_dl >= 0 ? "+" : ""}${latest.fasting_triglycerides_mg_dl - baseline.fasting_triglycerides_mg_dl})` : ""
            ] }),
            /* @__PURE__ */ jsxs13("span", { children: [
              "HbA1c ",
              latest.hba1c_pct ?? "\u2014",
              "%"
            ] })
          ] });
        })(),
        /* @__PURE__ */ jsx13(HomaCalculator, {}),
        /* @__PURE__ */ jsxs13("div", { className: "somatic-grid-3", children: [
          /* @__PURE__ */ jsxs13("label", { className: "somatic-field-grow", children: [
            /* @__PURE__ */ jsx13("span", { className: "somatic-field-label", children: "ALT (U/L)" }),
            /* @__PURE__ */ jsx13("input", { placeholder: "e.g. 32", value: alt, onChange: (e) => setAlt(e.target.value), className: "somatic-input somatic-mono" })
          ] }),
          /* @__PURE__ */ jsxs13("label", { className: "somatic-field-grow", children: [
            /* @__PURE__ */ jsx13("span", { className: "somatic-field-label", children: "Triglyc." }),
            /* @__PURE__ */ jsx13("input", { placeholder: "e.g. 140", value: tg, onChange: (e) => setTg(e.target.value), className: "somatic-input somatic-mono" })
          ] }),
          /* @__PURE__ */ jsxs13("label", { className: "somatic-field-grow", children: [
            /* @__PURE__ */ jsx13("span", { className: "somatic-field-label", children: "HbA1c %" }),
            /* @__PURE__ */ jsx13("input", { placeholder: "e.g. 5.4", value: hba1c, onChange: (e) => setHba1c(e.target.value), className: "somatic-input somatic-mono" })
          ] })
        ] }),
        /* @__PURE__ */ jsxs13(
          "button",
          {
            type: "button",
            onClick: () => onLogLab({
              phase: state.labs.length === 0 ? "baseline" : "week_12",
              alt_u_l: alt ? Number(alt) : null,
              fasting_triglycerides_mg_dl: tg ? Number(tg) : null,
              hba1c_pct: hba1c ? Number(hba1c) : null
            }),
            className: "somatic-btn",
            style: { width: "100%" },
            children: [
              "Save Lab Snapshot (",
              state.labs.length,
              " recorded)"
            ]
          }
        )
      ] })
    ] })
  ] });
}

// src/components/MindView.tsx
import { useEffect as useEffect7, useMemo as useMemo3, useRef as useRef4, useState as useState8 } from "react";

// src/mindPrompts.ts
var PROMPT_BANK = [
  {
    id: "fight_with_gf",
    label: "Relationship & Conflict",
    questions: [
      "What actually triggered the argument \u2014 the surface topic, or an unmet need underneath it?",
      "In this moment, what did you feel unheard or misunderstood about?",
      "If you set defensiveness aside for 30 seconds, what part of her perspective makes sense?",
      "What boundary or calm next step would protect both your peace and the relationship tonight?",
      "Are you looking to win the argument right now, or repair the connection?"
    ]
  },
  {
    id: "low_self_esteem",
    label: "Self-Worth & Inner Critic",
    questions: [
      "Whose voice does that self-criticism sound like, and would you ever talk that way to someone you care about?",
      "What single concrete action did you execute today despite not feeling 100%?",
      "Are you judging your entire worth from one bad moment, mistake, or mirror check?",
      "What is one objective piece of evidence from the past 7 days showing you are trying and moving forward?",
      "What does your body or mind actually need right now instead of harshness?"
    ]
  },
  {
    id: "stressed_overwhelmed",
    label: "Stress & Overwhelm",
    questions: [
      "Out of everything swirling in your head right now, what is the ONE thing that actually needs attention today?",
      "What are you carrying right now that isn\u2019t even in your control today?",
      "How much of this tension is physical (under-slept, dehydrated, sedentary) vs. an actual crisis?",
      "What can you cleanly postpone to tomorrow without real consequence?"
    ]
  },
  {
    id: "frustrated_angry",
    label: "Frustration & Anger",
    questions: [
      "What expectation got violated just before the frustration spiked?",
      "If you wait 20 minutes and walk off the adrenaline, what would you wish you had said or done?",
      "Is this anger protecting a deeper feeling like hurt, embarrassment, or helplessness?",
      "What physical release (walk, cold water, heavy exhale) would discharge this before you act on it?"
    ]
  },
  {
    id: "sad_depressed",
    label: "Sadness, Hurt & Low Mood",
    questions: [
      "Where do you feel this heaviness in your body right now (chest, throat, stomach, behind eyes)?",
      "What loss, disappointment, or loneliness is asking to be acknowledged rather than numbed?",
      "What is the smallest, lowest-friction gentle thing you can do in the next 15 minutes (water, daylight, step outside)?",
      "Who is one safe person you could text honestly today without needing to perform?"
    ]
  },
  {
    id: "tired_restless",
    label: "Fatigue & Restlessness",
    questions: [
      "Are you genuinely physically exhausted, or mentally overstimulated from screens and decisions?",
      "What kept you from switching off properly last night or earlier today?",
      "What would a clean 30-minute recovery block without your phone look like tonight?"
    ]
  },
  {
    id: "positive_growth",
    label: "Momentum, Wins & Clarity",
    questions: [
      "What specific habit, conversation, or mindset made today feel solid?",
      'What did you say "no" to today that protected your energy or focus?',
      "How can you capture this momentum cleanly without burning out tomorrow?",
      "Who or what are you genuinely grateful for right now?"
    ]
  },
  {
    id: "daily_decompression",
    label: "Daily Check-In",
    questions: [
      "In three honest sentences, how did today actually feel from morning until now?",
      "What drained your battery most today, and what gave you energy back?",
      "What is one thing you want to leave behind today before you sleep?"
    ]
  }
];
function getContextualPrompts(mood, tags) {
  const results = [];
  const addCat = (catId) => {
    const cat = PROMPT_BANK.find((c) => c.id === catId);
    if (!cat) return;
    for (const q of cat.questions) {
      results.push({ category: cat.label, question: q });
    }
  };
  if (tags.includes("fight_with_gf") || tags.includes("relationship")) addCat("fight_with_gf");
  if (tags.includes("low_self_esteem") || tags.includes("body_image") || mood === "low_self_esteem") {
    addCat("low_self_esteem");
  }
  if (mood === "frustrated_angry") addCat("frustrated_angry");
  if (mood === "stressed" || mood === "overwhelmed") addCat("stressed_overwhelmed");
  if (mood === "sad_hurt" || mood === "horrible" || mood === "depressed") addCat("sad_depressed");
  if (mood === "tired_drained" || mood === "restless") addCat("tired_restless");
  if (mood === "focused_energized" || mood === "locked_in" || mood === "happy_grateful" || mood === "good" || mood === "motivated") {
    addCat("positive_growth");
  }
  addCat("daily_decompression");
  if (results.length < 6) addCat("stressed_overwhelmed");
  return results;
}

// src/components/MindView.tsx
import { Fragment as Fragment6, jsx as jsx14, jsxs as jsxs14 } from "react/jsx-runtime";
var MOOD_OPTIONS = [
  // Positive
  { id: "focused_energized", label: "Focused", group: "positive", Icon: MoodLockedInIcon },
  { id: "happy_grateful", label: "Grateful", group: "positive", Icon: SparkleIcon },
  { id: "good", label: "Steady", group: "positive", Icon: MoodSteadyIcon },
  { id: "motivated", label: "Motivated", group: "positive", Icon: FlameIcon },
  // Neutral / Low Energy
  { id: "neutral", label: "Neutral", group: "neutral", Icon: MoodNeutralIcon },
  { id: "tired_drained", label: "Drained", group: "neutral", Icon: BatteryLowIcon },
  { id: "restless", label: "Restless", group: "neutral", Icon: CompassIcon },
  // Challenging
  { id: "stressed", label: "Stressed", group: "challenging", Icon: MoodStressedIcon },
  { id: "frustrated_angry", label: "Frustrated", group: "challenging", Icon: FlameIcon },
  { id: "low_self_esteem", label: "Low Esteem", group: "challenging", Icon: ShieldIcon },
  { id: "overwhelmed", label: "Overwhelmed", group: "challenging", Icon: MoodOverwhelmedIcon },
  { id: "sad_hurt", label: "Sad / Hurt", group: "challenging", Icon: HeartBreakIcon },
  { id: "horrible", label: "Horrible", group: "challenging", Icon: MoodHorribleIcon },
  { id: "depressed", label: "Depressed", group: "challenging", Icon: MoodDepressedIcon }
];
var MOOD_LABEL_MAP = {
  locked_in: "Focused & Energized",
  focused_energized: "Focused & Energized",
  happy_grateful: "Happy & Grateful",
  good: "Good / Steady",
  motivated: "Motivated",
  neutral: "Neutral / Flat",
  tired_drained: "Tired / Drained",
  restless: "Restless / Unsettled",
  stressed: "Anxious / Stressed",
  frustrated_angry: "Frustrated / Angry",
  low_self_esteem: "Low Self-Esteem",
  overwhelmed: "Overwhelmed",
  sad_hurt: "Sad / Hurt",
  horrible: "Horrible",
  depressed: "Depressed / Low"
};
var CONTEXT_TAGS = [
  { id: "fight_with_gf", label: "Fight w/ GF" },
  { id: "low_self_esteem", label: "Low Self-Esteem" },
  { id: "relationship", label: "Relationship" },
  { id: "body_image", label: "Body Image" },
  { id: "work", label: "Work" },
  { id: "sleep", label: "Sleep" },
  { id: "lonely", label: "Lonely" },
  { id: "social", label: "Social" },
  { id: "family", label: "Family" },
  { id: "finances", label: "Finances" },
  { id: "physical_fatigue", label: "Physical Fatigue" },
  { id: "diet_cravings", label: "Diet / Cravings" },
  { id: "wins_progress", label: "Wins / Progress" }
];
function MindView({ state, onLogMood, onDeleteMood }) {
  const [selectedMood, setSelectedMood] = useState8("good");
  const [selectedTags, setSelectedTags] = useState8([]);
  const [promptIndex, setPromptIndex] = useState8(0);
  const [customPrompt, setCustomPrompt] = useState8(null);
  const [showPromptBank, setShowPromptBank] = useState8(false);
  const [note, setNote] = useState8("");
  const [transcript, setTranscript] = useState8("");
  const [busy, setBusy] = useState8(false);
  const [recording, setRecording] = useState8(false);
  const [recSeconds, setRecSeconds] = useState8(0);
  const [waveBars, setWaveBars] = useState8(() => Array(24).fill(0.16));
  const [voicePreviewUrl, setVoicePreviewUrl] = useState8("");
  const [voiceBase64, setVoiceBase64] = useState8("");
  const [voiceMime, setVoiceMime] = useState8("audio/webm");
  const [micError, setMicError] = useState8(null);
  const mediaRecorderRef = useRef4(null);
  const mediaStreamRef = useRef4(null);
  const chunksRef = useRef4([]);
  const recTimerRef = useRef4(null);
  const recSecondsRef = useRef4(0);
  const speechRef = useRef4(null);
  const audioCtxRef = useRef4(null);
  const analyserRef = useRef4(null);
  const rafRef = useRef4(null);
  const fallbackWaveTimerRef = useRef4(null);
  const habitToday = state.habits_14d.find((h) => h.date === state.today) ?? state.habits_14d[0];
  const contextualPrompts = useMemo3(
    () => getContextualPrompts(selectedMood, selectedTags),
    [selectedMood, selectedTags]
  );
  const activePrompt = customPrompt ? { category: "Selected Prompt", question: customPrompt } : contextualPrompts[promptIndex % contextualPrompts.length] ?? {
    category: "Daily Check-In",
    question: "In three honest sentences, how did today feel from morning until now?"
  };
  useEffect7(() => {
    setPromptIndex(0);
    setCustomPrompt(null);
  }, [selectedMood, selectedTags]);
  const cleanupAudioMeter = () => {
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    if (fallbackWaveTimerRef.current) {
      clearInterval(fallbackWaveTimerRef.current);
      fallbackWaveTimerRef.current = null;
    }
    analyserRef.current = null;
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => {
      });
      audioCtxRef.current = null;
    }
    setWaveBars(Array(24).fill(0.16));
  };
  useEffect7(() => {
    return () => {
      if (recTimerRef.current) clearInterval(recTimerRef.current);
      cleanupAudioMeter();
      mediaStreamRef.current?.getTracks().forEach((t) => t.stop());
      if (voicePreviewUrl) URL.revokeObjectURL(voicePreviewUrl);
    };
  }, [voicePreviewUrl]);
  const toggleTag = (tag) => {
    setSelectedTags((prev) => prev.includes(tag) ? prev.filter((t) => t !== tag) : [...prev, tag]);
  };
  const pickSupportedMime = () => {
    if (typeof MediaRecorder === "undefined") return "audio/webm";
    const candidates = ["audio/mp4", "audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus"];
    for (const c of candidates) {
      if (typeof MediaRecorder.isTypeSupported === "function" && MediaRecorder.isTypeSupported(c)) {
        return c;
      }
    }
    return "";
  };
  const startRecording = async () => {
    setMicError(null);
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof MediaRecorder === "undefined") {
      setMicError("Voice recording is unavailable in this browser context. You can still type your answer below.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaStreamRef.current = stream;
      const mimeType = pickSupportedMime();
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      const actualMime = recorder.mimeType || mimeType || "audio/webm";
      setVoiceMime(actualMime);
      chunksRef.current = [];
      recorder.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) chunksRef.current.push(ev.data);
      };
      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: actualMime });
        if (voicePreviewUrl) URL.revokeObjectURL(voicePreviewUrl);
        setVoicePreviewUrl(URL.createObjectURL(blob));
        const reader = new FileReader();
        reader.onload = () => {
          if (typeof reader.result === "string") setVoiceBase64(reader.result);
        };
        reader.readAsDataURL(blob);
        stream.getTracks().forEach((t) => t.stop());
      };
      recorder.start();
      mediaRecorderRef.current = recorder;
      setRecording(true);
      recSecondsRef.current = 0;
      setRecSeconds(0);
      recTimerRef.current = setInterval(() => {
        recSecondsRef.current += 1;
        setRecSeconds(recSecondsRef.current);
      }, 1e3);
      try {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        const ctx = new AudioCtx();
        const src = ctx.createMediaStreamSource(stream);
        const analyser = ctx.createAnalyser();
        analyser.fftSize = 128;
        analyser.smoothingTimeConstant = 0.72;
        src.connect(analyser);
        audioCtxRef.current = ctx;
        analyserRef.current = analyser;
        const bins = new Uint8Array(analyser.frequencyBinCount);
        let lastEmit = 0;
        const tickWave = (ts) => {
          if (!analyserRef.current) return;
          if (ts - lastEmit >= 55) {
            lastEmit = ts;
            analyserRef.current.getByteFrequencyData(bins);
            const sampled = [];
            for (let i = 0; i < 12; i += 1) {
              const raw = bins[2 + i * 2] ?? 0;
              sampled.push(Math.max(0.14, Math.min(1, raw / 185)));
            }
            const mirrored = [...sampled.slice().reverse(), ...sampled];
            setWaveBars(mirrored);
          }
          rafRef.current = requestAnimationFrame(tickWave);
        };
        rafRef.current = requestAnimationFrame(tickWave);
      } catch {
        let phaseTick = 0;
        fallbackWaveTimerRef.current = setInterval(() => {
          phaseTick += 0.45;
          setWaveBars(
            Array.from({ length: 24 }, (_, idx) => {
              const centerBoost = 1 - Math.abs(idx - 11.5) / 14;
              const wave = Math.abs(Math.sin(phaseTick + idx * 0.52)) * 0.55 + 0.16;
              return Math.max(0.14, Math.min(0.95, wave * (0.65 + centerBoost * 0.45)));
            })
          );
        }, 90);
      }
      const win = window;
      const SR = win.SpeechRecognition || win.webkitSpeechRecognition;
      if (SR) {
        try {
          const recog = new SR();
          recog.continuous = true;
          recog.interimResults = false;
          recog.lang = "en-US";
          recog.onresult = (ev) => {
            const parts = [];
            for (let i = 0; i < ev.results.length; i += 1) {
              const item = ev.results[i];
              if (item && item[0] && item[0].transcript) parts.push(item[0].transcript.trim());
            }
            if (parts.length > 0) setTranscript(parts.join(" "));
          };
          recog.onerror = () => {
          };
          recog.start();
          speechRef.current = recog;
        } catch {
        }
      }
    } catch {
      setMicError("Microphone permission denied or unavailable. Check Safari/KiroCrew mic permission.");
    }
  };
  const stopRecording = () => {
    setRecording(false);
    if (recTimerRef.current) {
      clearInterval(recTimerRef.current);
      recTimerRef.current = null;
    }
    cleanupAudioMeter();
    try {
      speechRef.current?.stop();
    } catch {
    }
    speechRef.current = null;
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.stop();
    }
  };
  const discardVoice = () => {
    if (voicePreviewUrl) URL.revokeObjectURL(voicePreviewUrl);
    setVoicePreviewUrl("");
    setVoiceBase64("");
    setRecSeconds(0);
    setTranscript("");
  };
  const submitMood = async () => {
    setBusy(true);
    try {
      await onLogMood({
        mood: selectedMood,
        context_tags: selectedTags,
        note: note.trim() || void 0,
        guided_prompt: activePrompt.question,
        voice_base64: voiceBase64 || void 0,
        voice_mime_type: voiceBase64 ? voiceMime : void 0,
        voice_duration_sec: voiceBase64 ? recSeconds : void 0,
        transcript: transcript.trim() || void 0
      });
      setNote("");
      discardVoice();
    } finally {
      setBusy(false);
    }
  };
  const analytics = state.mood_analytics;
  const historyList = state.moods_all ?? state.moods_14d;
  return /* @__PURE__ */ jsxs14("div", { className: "somatic-two-col", style: { display: "grid", gap: 16 }, children: [
    /* @__PURE__ */ jsxs14("div", { style: { display: "flex", flexDirection: "column", gap: 14 }, children: [
      state.diagnostics.med_survival_active && /* @__PURE__ */ jsxs14("div", { className: "somatic-banner-amber", children: [
        /* @__PURE__ */ jsx14("div", { className: "somatic-serif", style: { fontSize: 16, fontWeight: 600, color: "var(--s-amber)" }, children: "Minimum Effective Dose (MED) Survival Plan" }),
        /* @__PURE__ */ jsxs14("ul", { style: { margin: "8px 0 0", paddingLeft: 18, fontSize: 12, lineHeight: 1.6 }, children: [
          /* @__PURE__ */ jsx14("li", { children: "Drink water steadily (skip perfection)." }),
          /* @__PURE__ */ jsx14("li", { children: "Take a 15-minute walk outside in daylight." }),
          /* @__PURE__ */ jsx14("li", { children: "Aim for protein without stressing exact macros." }),
          /* @__PURE__ */ jsx14("li", { children: "Protect tonight's 19:30 kitchen guardrail & sleep." })
        ] })
      ] }),
      /* @__PURE__ */ jsxs14("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 6 }, children: [
        /* @__PURE__ */ jsxs14("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", letterSpacing: "0.08em", color: "var(--s-muted)" }, children: [
          "Physiological Context (",
          formatDisplayDate(state.today),
          ")"
        ] }),
        /* @__PURE__ */ jsxs14("div", { className: "somatic-grid-2", style: { fontSize: 12 }, children: [
          /* @__PURE__ */ jsxs14("div", { children: [
            "Sleep: ",
            /* @__PURE__ */ jsxs14("strong", { className: "somatic-mono", children: [
              habitToday?.sleep_hours ?? 7.5,
              "h"
            ] })
          ] }),
          /* @__PURE__ */ jsxs14("div", { children: [
            "Hydration: ",
            /* @__PURE__ */ jsxs14("strong", { className: "somatic-mono", children: [
              Math.round(state.diagnostics.hydration_pct ?? 0),
              "%"
            ] })
          ] }),
          /* @__PURE__ */ jsxs14("div", { children: [
            "Steps: ",
            /* @__PURE__ */ jsx14("strong", { className: "somatic-mono", children: (habitToday?.steps_count ?? 0).toLocaleString() })
          ] }),
          /* @__PURE__ */ jsxs14("div", { children: [
            "Brain Nutrients:",
            " ",
            /* @__PURE__ */ jsx14("strong", { style: { color: state.diagnostics.brain_deficit_active ? "var(--s-rust)" : "var(--s-sage)" }, children: state.diagnostics.brain_deficit_active ? "Deficit" : "Supported" })
          ] })
        ] })
      ] }),
      /* @__PURE__ */ jsxs14("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        /* @__PURE__ */ jsx14("h2", { className: "somatic-serif", style: { fontSize: 19, fontWeight: 600, margin: 0 }, children: "1. Emotional & Mood Check-In" }),
        ["positive", "neutral", "challenging"].map((grp) => /* @__PURE__ */ jsxs14("div", { style: { display: "flex", flexDirection: "column", gap: 6 }, children: [
          /* @__PURE__ */ jsx14("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--s-muted)" }, children: grp === "positive" ? "Positive & Energized" : grp === "neutral" ? "Neutral / Low Energy" : "Challenging / Heavy" }),
          /* @__PURE__ */ jsx14("div", { className: "somatic-grid-2", children: MOOD_OPTIONS.filter((m) => m.group === grp).map(({ id, label, Icon }) => /* @__PURE__ */ jsxs14(
            "button",
            {
              type: "button",
              onClick: () => setSelectedMood(id),
              className: `somatic-btn somatic-btn-compact ${selectedMood === id ? "somatic-btn-active" : ""}`,
              style: { justifyContent: "flex-start" },
              children: [
                /* @__PURE__ */ jsx14(Icon, { size: 15 }),
                /* @__PURE__ */ jsx14("span", { style: { overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: label })
              ]
            },
            id
          )) })
        ] }, grp)),
        /* @__PURE__ */ jsxs14("div", { children: [
          /* @__PURE__ */ jsx14("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--s-muted)", marginBottom: 6 }, children: "2. What's Driving This? (Triggers / Context)" }),
          /* @__PURE__ */ jsx14("div", { style: { display: "flex", flexWrap: "wrap", gap: 6 }, children: CONTEXT_TAGS.map((t) => /* @__PURE__ */ jsx14(
            "button",
            {
              type: "button",
              onClick: () => toggleTag(t.id),
              className: `somatic-chip ${selectedTags.includes(t.id) ? "somatic-chip-active" : ""}`,
              style: { fontSize: 11, minHeight: 36 },
              children: t.label
            },
            t.id
          )) })
        ] }),
        /* @__PURE__ */ jsxs14(
          "div",
          {
            style: {
              padding: 12,
              borderRadius: 16,
              border: "1px solid var(--s-border)",
              background: "var(--s-bg)",
              display: "flex",
              flexDirection: "column",
              gap: 10
            },
            children: [
              /* @__PURE__ */ jsxs14("div", { style: { display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: 6 }, children: [
                /* @__PURE__ */ jsxs14("span", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", color: "var(--s-sage)", fontWeight: 600 }, children: [
                  "3. Guided Vocal Diary \xB7 ",
                  activePrompt.category
                ] }),
                /* @__PURE__ */ jsxs14("div", { style: { display: "flex", gap: 5 }, children: [
                  /* @__PURE__ */ jsxs14(
                    "button",
                    {
                      type: "button",
                      onClick: () => {
                        setCustomPrompt(null);
                        setPromptIndex((i) => i + 1);
                      },
                      className: "somatic-chip",
                      style: { fontSize: 10, minHeight: 36, padding: "2px 8px", color: "var(--s-ink)" },
                      children: [
                        /* @__PURE__ */ jsx14(RefreshIcon, { size: 11 }),
                        "Next Question"
                      ]
                    }
                  ),
                  /* @__PURE__ */ jsx14(
                    "button",
                    {
                      type: "button",
                      onClick: () => setShowPromptBank((v) => !v),
                      className: "somatic-chip",
                      style: { fontSize: 10, minHeight: 36, padding: "2px 8px", color: "var(--s-ink)" },
                      children: showPromptBank ? "Hide Bank" : "Prompt Bank"
                    }
                  )
                ] })
              ] }),
              /* @__PURE__ */ jsxs14("div", { className: "somatic-serif", style: { fontSize: 15, lineHeight: 1.45, fontWeight: 600 }, children: [
                "\u201C",
                activePrompt.question,
                "\u201D"
              ] }),
              showPromptBank && /* @__PURE__ */ jsx14(
                "div",
                {
                  style: {
                    maxHeight: 220,
                    overflowY: "auto",
                    display: "flex",
                    flexDirection: "column",
                    gap: 8,
                    padding: 8,
                    borderRadius: 12,
                    border: "1px solid var(--s-border)",
                    background: "var(--s-surface)"
                  },
                  children: PROMPT_BANK.map((cat) => /* @__PURE__ */ jsxs14("div", { style: { display: "flex", flexDirection: "column", gap: 4 }, children: [
                    /* @__PURE__ */ jsx14("div", { className: "somatic-mono", style: { fontSize: 10, fontWeight: 600, color: "var(--s-sage)" }, children: cat.label }),
                    cat.questions.map((q) => /* @__PURE__ */ jsx14(
                      "button",
                      {
                        type: "button",
                        onClick: () => {
                          setCustomPrompt(q);
                          setShowPromptBank(false);
                        },
                        style: {
                          textAlign: "left",
                          fontSize: 11,
                          padding: "5px 8px",
                          borderRadius: 8,
                          border: "1px solid var(--s-border)",
                          background: "var(--s-bg)",
                          color: "var(--s-ink)",
                          cursor: "pointer"
                        },
                        children: q
                      },
                      q
                    ))
                  ] }, cat.id))
                }
              ),
              recording && /* @__PURE__ */ jsxs14("div", { className: "somatic-voice-rec-card", "aria-live": "polite", children: [
                /* @__PURE__ */ jsxs14("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
                  /* @__PURE__ */ jsxs14("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
                    /* @__PURE__ */ jsx14("span", { className: "somatic-rec-dot" }),
                    /* @__PURE__ */ jsx14("span", { className: "somatic-mono", style: { fontSize: 11, fontWeight: 700, color: "var(--s-rust)", letterSpacing: "0.06em" }, children: "LIVE RECORDING" })
                  ] }),
                  /* @__PURE__ */ jsxs14("span", { className: "somatic-mono", style: { fontSize: 18, fontWeight: 700, color: "var(--s-ink)" }, children: [
                    String(Math.floor(recSeconds / 60)).padStart(2, "0"),
                    ":",
                    String(recSeconds % 60).padStart(2, "0")
                  ] })
                ] }),
                /* @__PURE__ */ jsx14("div", { className: "somatic-wave-row", "aria-hidden": "true", children: waveBars.map((level, idx) => /* @__PURE__ */ jsx14(
                  "div",
                  {
                    className: "somatic-wave-bar",
                    style: {
                      height: `${Math.round(level * 40)}px`,
                      opacity: 0.45 + level * 0.55
                    }
                  },
                  idx
                )) }),
                /* @__PURE__ */ jsx14("div", { style: { fontSize: 10, color: "var(--s-muted)" }, children: "Microphone active \u2014 speak naturally, then tap Stop Recording." })
              ] }),
              /* @__PURE__ */ jsxs14("div", { style: { display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }, children: [
                !recording ? /* @__PURE__ */ jsxs14(
                  "button",
                  {
                    type: "button",
                    onClick: startRecording,
                    className: "somatic-btn",
                    style: { flex: 1, minHeight: 40, borderColor: "var(--s-sage)", color: "var(--s-sage)", fontWeight: 600 },
                    children: [
                      /* @__PURE__ */ jsx14(MicIcon, { size: 15 }),
                      voiceBase64 ? "Re-record Voice Answer" : "Record Voice Answer"
                    ]
                  }
                ) : /* @__PURE__ */ jsxs14(
                  "button",
                  {
                    type: "button",
                    onClick: stopRecording,
                    className: "somatic-btn-danger",
                    style: { flex: 1, minHeight: 40, borderRadius: 14 },
                    children: [
                      /* @__PURE__ */ jsx14(StopSquareIcon, { size: 14 }),
                      "Stop Recording (",
                      String(Math.floor(recSeconds / 60)).padStart(2, "0"),
                      ":",
                      String(recSeconds % 60).padStart(2, "0"),
                      ")"
                    ]
                  }
                ),
                voicePreviewUrl && !recording && /* @__PURE__ */ jsx14("button", { type: "button", onClick: discardVoice, className: "somatic-chip", style: { minHeight: 36, color: "var(--s-rust)", borderColor: "var(--s-rust)" }, children: "Discard" })
              ] }),
              micError && /* @__PURE__ */ jsx14("div", { style: { fontSize: 11, color: "var(--s-rust)" }, children: micError }),
              voicePreviewUrl && !recording && /* @__PURE__ */ jsxs14("div", { style: { display: "flex", flexDirection: "column", gap: 6 }, children: [
                /* @__PURE__ */ jsx14("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between" }, children: /* @__PURE__ */ jsxs14("span", { className: "somatic-pill somatic-pill-sage somatic-mono", style: { fontSize: 10 }, children: [
                  "Voice note captured \xB7 ",
                  String(Math.floor(recSeconds / 60)).padStart(2, "0"),
                  ":",
                  String(recSeconds % 60).padStart(2, "0")
                ] }) }),
                /* @__PURE__ */ jsx14("audio", { controls: true, src: voicePreviewUrl, style: { width: "100%", minHeight: 48 } })
              ] }),
              transcript && /* @__PURE__ */ jsxs14("div", { style: { fontSize: 11, padding: "6px 8px", borderRadius: 10, border: "1px solid var(--s-border)", background: "var(--s-surface)" }, children: [
                /* @__PURE__ */ jsx14("strong", { children: "Transcript:" }),
                " ",
                transcript
              ] }),
              /* @__PURE__ */ jsx14(
                "textarea",
                {
                  rows: 2,
                  placeholder: "Optional written thoughts or key takeaway from your voice answer...",
                  value: note,
                  onChange: (e) => setNote(e.target.value),
                  className: "somatic-textarea"
                }
              )
            ]
          }
        ),
        /* @__PURE__ */ jsx14(
          "button",
          {
            type: "button",
            disabled: busy || recording,
            onClick: submitMood,
            className: "somatic-btn-primary",
            style: { width: "100%" },
            children: busy ? "Saving Check-In\u2026" : voiceBase64 ? "Save Check-In + Voice Diary" : "Save Check-In"
          }
        )
      ] })
    ] }),
    /* @__PURE__ */ jsxs14("div", { style: { display: "flex", flexDirection: "column", gap: 14 }, children: [
      /* @__PURE__ */ jsxs14("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        /* @__PURE__ */ jsxs14("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between" }, children: [
          /* @__PURE__ */ jsx14("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Emotional & Trigger Analytics" }),
          /* @__PURE__ */ jsxs14("span", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-muted)" }, children: [
            analytics?.total_checkins ?? 0,
            " logs \xB7 ",
            analytics?.voice_notes_count ?? 0,
            " voice"
          ] })
        ] }),
        !analytics || analytics.total_checkins === 0 ? /* @__PURE__ */ jsx14("p", { style: { fontSize: 12, color: "var(--s-muted)", margin: 0 }, children: "Log your first check-in or voice note to unlock valence trends, top emotional triggers, and sleep/step correlations." }) : /* @__PURE__ */ jsxs14(Fragment6, { children: [
          /* @__PURE__ */ jsxs14("div", { children: [
            /* @__PURE__ */ jsxs14("div", { className: "somatic-mono", style: { display: "flex", justifyContent: "space-between", fontSize: 11, marginBottom: 5 }, children: [
              /* @__PURE__ */ jsxs14("span", { style: { color: "var(--s-sage)" }, children: [
                "Pos ",
                analytics.valence_summary.positive_pct,
                "%"
              ] }),
              /* @__PURE__ */ jsxs14("span", { style: { color: "var(--s-muted)" }, children: [
                "Neu ",
                analytics.valence_summary.neutral_pct,
                "%"
              ] }),
              /* @__PURE__ */ jsxs14("span", { style: { color: "var(--s-rust)" }, children: [
                "Heavy ",
                analytics.valence_summary.challenging_pct,
                "%"
              ] })
            ] }),
            /* @__PURE__ */ jsxs14("div", { style: { display: "flex", height: 10, borderRadius: 99, overflow: "hidden", background: "var(--s-bg)", border: "1px solid var(--s-border)" }, children: [
              /* @__PURE__ */ jsx14("div", { style: { width: `${analytics.valence_summary.positive_pct}%`, background: "var(--s-sage)" } }),
              /* @__PURE__ */ jsx14("div", { style: { width: `${analytics.valence_summary.neutral_pct}%`, background: "var(--s-muted)" } }),
              /* @__PURE__ */ jsx14("div", { style: { width: `${analytics.valence_summary.challenging_pct}%`, background: "var(--s-rust)" } })
            ] })
          ] }),
          /* @__PURE__ */ jsxs14("div", { style: { display: "flex", flexDirection: "column", gap: 5 }, children: [
            /* @__PURE__ */ jsx14("div", { style: { fontSize: 11, fontWeight: 600, color: "var(--s-muted)" }, children: "Most Frequent States" }),
            analytics.mood_distribution.slice(0, 5).map((item) => /* @__PURE__ */ jsxs14("div", { style: { display: "flex", alignItems: "center", gap: 8, fontSize: 11 }, children: [
              /* @__PURE__ */ jsx14("span", { style: { width: 116, flexShrink: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: MOOD_LABEL_MAP[item.mood] ?? item.mood.replace(/_/g, " ") }),
              /* @__PURE__ */ jsx14("div", { style: { flex: 1, height: 6, borderRadius: 99, background: "var(--s-bg)", overflow: "hidden" }, children: /* @__PURE__ */ jsx14("div", { style: { width: `${item.pct}%`, height: "100%", background: "var(--s-sage)" } }) }),
              /* @__PURE__ */ jsxs14("span", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", width: 46, flexShrink: 0, textAlign: "right" }, children: [
                item.count,
                " (",
                item.pct,
                "%)"
              ] })
            ] }, item.mood))
          ] }),
          analytics.top_triggers.length > 0 && /* @__PURE__ */ jsxs14("div", { style: { display: "flex", flexDirection: "column", gap: 5 }, children: [
            /* @__PURE__ */ jsx14("div", { style: { fontSize: 11, fontWeight: 600, color: "var(--s-muted)" }, children: "Top Drivers & Challenging Impact" }),
            /* @__PURE__ */ jsx14("div", { style: { display: "flex", flexWrap: "wrap", gap: 5 }, children: analytics.top_triggers.map((tr) => /* @__PURE__ */ jsxs14(
              "span",
              {
                className: "somatic-pill somatic-mono",
                style: {
                  fontSize: 10,
                  borderColor: tr.challenging_pct >= 60 ? "var(--s-rust)" : "var(--s-border)",
                  color: tr.challenging_pct >= 60 ? "var(--s-rust)" : "var(--s-ink)"
                },
                children: [
                  tr.tag.replace(/_/g, " "),
                  " \xB7 ",
                  tr.count,
                  "\xD7 (",
                  tr.challenging_pct,
                  "% heavy)"
                ]
              },
              tr.tag
            )) })
          ] }),
          /* @__PURE__ */ jsxs14("div", { className: "somatic-grid-2", style: { fontSize: 11, paddingTop: 6, borderTop: "1px solid var(--s-border)" }, children: [
            /* @__PURE__ */ jsxs14("div", { children: [
              /* @__PURE__ */ jsx14("span", { style: { color: "var(--s-muted)" }, children: "Avg Sleep (Positive vs Heavy):" }),
              /* @__PURE__ */ jsxs14("div", { className: "somatic-mono", style: { fontWeight: 600, marginTop: 2 }, children: [
                analytics.physio_correlations.avg_sleep_positive ?? "\u2014",
                "h vs ",
                analytics.physio_correlations.avg_sleep_challenging ?? "\u2014",
                "h"
              ] })
            ] }),
            /* @__PURE__ */ jsxs14("div", { children: [
              /* @__PURE__ */ jsx14("span", { style: { color: "var(--s-muted)" }, children: "Avg Steps (Positive vs Heavy):" }),
              /* @__PURE__ */ jsxs14("div", { className: "somatic-mono", style: { fontWeight: 600, marginTop: 2 }, children: [
                analytics.physio_correlations.avg_steps_positive?.toLocaleString() ?? "\u2014",
                " vs ",
                analytics.physio_correlations.avg_steps_challenging?.toLocaleString() ?? "\u2014"
              ] })
            ] }),
            /* @__PURE__ */ jsxs14("div", { children: [
              /* @__PURE__ */ jsx14("span", { style: { color: "var(--s-muted)" }, children: "Avg Water (Positive vs Heavy):" }),
              /* @__PURE__ */ jsxs14("div", { className: "somatic-mono", style: { fontWeight: 600, marginTop: 2 }, children: [
                analytics.physio_correlations.avg_water_positive_l ?? "\u2014",
                "L vs ",
                analytics.physio_correlations.avg_water_challenging_l ?? "\u2014",
                "L"
              ] })
            ] }),
            /* @__PURE__ */ jsxs14("div", { children: [
              /* @__PURE__ */ jsx14("span", { style: { color: "var(--s-muted)" }, children: "Training Days (Pos vs Heavy):" }),
              /* @__PURE__ */ jsxs14("div", { className: "somatic-mono", style: { fontWeight: 600, marginTop: 2 }, children: [
                analytics.physio_correlations.workout_day_positive_pct ?? "\u2014",
                "% vs ",
                analytics.physio_correlations.workout_day_challenging_pct ?? "\u2014",
                "%"
              ] })
            ] })
          ] })
        ] })
      ] }),
      /* @__PURE__ */ jsxs14("div", { className: "somatic-card", children: [
        /* @__PURE__ */ jsx14("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: "0 0 10px" }, children: "Vocal Diary & Check-In History" }),
        historyList.length === 0 ? /* @__PURE__ */ jsx14("p", { style: { fontSize: 12, color: "var(--s-muted)", margin: 0 }, children: "No check-ins logged yet." }) : /* @__PURE__ */ jsx14("div", { style: { display: "flex", flexDirection: "column", gap: 10, maxHeight: 420, overflowY: "auto" }, children: historyList.map((m) => /* @__PURE__ */ jsxs14(
          "div",
          {
            style: {
              padding: 10,
              borderRadius: 14,
              border: "1px solid var(--s-border)",
              background: "var(--s-bg)",
              display: "flex",
              flexDirection: "column",
              gap: 6
            },
            children: [
              /* @__PURE__ */ jsxs14("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
                /* @__PURE__ */ jsxs14("div", { children: [
                  /* @__PURE__ */ jsx14("strong", { style: { fontSize: 13 }, children: MOOD_LABEL_MAP[m.mood] ?? m.mood.replace(/_/g, " ") }),
                  /* @__PURE__ */ jsx14("span", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", marginLeft: 8 }, children: formatDisplayDate(m.date) })
                ] }),
                onDeleteMood && /* @__PURE__ */ jsx14(
                  "button",
                  {
                    type: "button",
                    onClick: () => onDeleteMood(m.id),
                    "aria-label": "Remove check-in",
                    className: "somatic-chip",
                    style: { minHeight: 36, padding: "4px 10px", color: "var(--s-rust)", borderColor: "var(--s-rust)" },
                    children: /* @__PURE__ */ jsx14(TrashIcon, { size: 12 })
                  }
                )
              ] }),
              m.context_tags && m.context_tags.length > 0 && /* @__PURE__ */ jsx14("div", { style: { display: "flex", flexWrap: "wrap", gap: 4 }, children: m.context_tags.map((tag) => /* @__PURE__ */ jsx14("span", { className: "somatic-pill", style: { fontSize: 9, padding: "2px 7px" }, children: tag.replace(/_/g, " ") }, tag)) }),
              m.guided_prompt && /* @__PURE__ */ jsxs14("div", { style: { fontSize: 11, color: "var(--s-sage)", fontStyle: "italic" }, children: [
                "Prompt: \u201C",
                m.guided_prompt,
                "\u201D"
              ] }),
              m.voice_filename && /* @__PURE__ */ jsx14(
                "audio",
                {
                  controls: true,
                  preload: "metadata",
                  src: `/apps/somatic/api/voice/${m.voice_filename}`,
                  style: { width: "100%", minHeight: 48 }
                }
              ),
              m.transcript && /* @__PURE__ */ jsxs14("div", { style: { fontSize: 11, color: "var(--s-ink)", lineHeight: 1.45 }, children: [
                /* @__PURE__ */ jsx14("strong", { children: "Voice Transcript:" }),
                " ",
                m.transcript
              ] }),
              m.note && /* @__PURE__ */ jsx14("div", { style: { fontSize: 11, color: "var(--s-muted)", lineHeight: 1.45 }, children: m.note })
            ]
          },
          m.id
        )) })
      ] })
    ] })
  ] });
}

// src/syncOutbox.ts
var DB_NAME = "somatic_offline_db";
var DB_VERSION = 1;
var STORE_NAME = "sync_outbox";
var memoryFallback = /* @__PURE__ */ new Map();
function hasIndexedDb() {
  return typeof indexedDB !== "undefined" && indexedDB !== null;
}
function openOutboxDb() {
  return new Promise((resolve, reject) => {
    if (!hasIndexedDb()) {
      reject(new Error("IndexedDB unavailable"));
      return;
    }
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        const store = db.createObjectStore(STORE_NAME, { keyPath: "mutation_id" });
        store.createIndex("created_at", "created_at", { unique: false });
        store.createIndex("endpoint", "endpoint", { unique: false });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error ?? new Error("Failed to open sync_outbox IndexedDB"));
  });
}
function makeMutationId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `mut_${crypto.randomUUID().slice(0, 12)}`;
  }
  return `mut_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;
}
function isRetryableSyncError(err) {
  if (typeof navigator !== "undefined" && navigator.onLine === false) {
    return true;
  }
  const maybeStatus = err?.status;
  if (typeof maybeStatus === "number") {
    if ([400, 401, 403, 404, 422].includes(maybeStatus)) return false;
    if (maybeStatus === 408 || maybeStatus === 429 || maybeStatus >= 500) return true;
  }
  const msg = err instanceof Error ? err.message : String(err ?? "");
  if (/\b(400|401|403|404|422)\b/.test(msg)) return false;
  if (/dietary|banned|missing_|invalid_/i.test(msg)) return false;
  if (err instanceof TypeError) return true;
  if (/(failed to fetch|network|offline|load failed|timeout|502|503|504|500|econn|aborted)/i.test(msg)) {
    return true;
  }
  return false;
}
async function enqueueOutboxMutation(endpoint, payload, lastError) {
  const existingId = typeof payload.mutation_id === "string" && payload.mutation_id.trim() ? payload.mutation_id.trim() : makeMutationId();
  const normalizedPayload = { ...payload, mutation_id: existingId };
  const entry = {
    mutation_id: existingId,
    endpoint,
    payload: normalizedPayload,
    created_at: (/* @__PURE__ */ new Date()).toISOString(),
    attempts: 1,
    last_error: lastError
  };
  if (!hasIndexedDb()) {
    memoryFallback.set(entry.mutation_id, entry);
    return entry;
  }
  const db = await openOutboxDb();
  try {
    await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).put(entry);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error ?? new Error("Failed to write to sync_outbox"));
    });
  } finally {
    db.close();
  }
  return entry;
}
async function listOutboxMutations() {
  if (!hasIndexedDb()) {
    return Array.from(memoryFallback.values()).sort((a, b) => a.created_at.localeCompare(b.created_at));
  }
  const db = await openOutboxDb();
  try {
    const rows = await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readonly");
      const req = tx.objectStore(STORE_NAME).getAll();
      req.onsuccess = () => resolve(req.result ?? []);
      req.onerror = () => reject(req.error ?? new Error("Failed to list sync_outbox"));
    });
    return rows.sort((a, b) => a.created_at.localeCompare(b.created_at));
  } finally {
    db.close();
  }
}
async function countOutboxMutations() {
  if (!hasIndexedDb()) {
    return memoryFallback.size;
  }
  const db = await openOutboxDb();
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readonly");
      const req = tx.objectStore(STORE_NAME).count();
      req.onsuccess = () => resolve(Number(req.result ?? 0));
      req.onerror = () => reject(req.error ?? new Error("Failed to count sync_outbox"));
    });
  } finally {
    db.close();
  }
}
async function removeOutboxMutation(mutationId) {
  if (!hasIndexedDb()) {
    memoryFallback.delete(mutationId);
    return;
  }
  const db = await openOutboxDb();
  try {
    await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).delete(mutationId);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error ?? new Error("Failed to delete from sync_outbox"));
    });
  } finally {
    db.close();
  }
}
async function updateOutboxMutationAttempt(mutationId, lastError) {
  if (!hasIndexedDb()) {
    const cur = memoryFallback.get(mutationId);
    if (cur) {
      memoryFallback.set(mutationId, { ...cur, attempts: cur.attempts + 1, last_error: lastError });
    }
    return;
  }
  const db = await openOutboxDb();
  try {
    await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      const store = tx.objectStore(STORE_NAME);
      const getReq = store.get(mutationId);
      getReq.onsuccess = () => {
        const cur = getReq.result;
        if (cur) {
          store.put({ ...cur, attempts: (cur.attempts ?? 0) + 1, last_error: lastError });
        }
      };
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error ?? new Error("Failed to update sync_outbox attempt"));
    });
  } finally {
    db.close();
  }
}
async function flushSyncOutbox(sender) {
  const queue = await listOutboxMutations();
  if (queue.length === 0) {
    return { sent: 0, dropped: 0, remaining: 0, lastError: null };
  }
  if (typeof navigator !== "undefined" && navigator.onLine === false) {
    return { sent: 0, dropped: 0, remaining: queue.length, lastError: "Device is offline." };
  }
  let sent = 0;
  let dropped = 0;
  let lastError = null;
  for (let i = 0; i < queue.length; i += 1) {
    const entry = queue[i];
    try {
      await sender(entry.endpoint, { ...entry.payload, mutation_id: entry.mutation_id });
      await removeOutboxMutation(entry.mutation_id);
      sent += 1;
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err ?? "Sync failed");
      if (!isRetryableSyncError(err)) {
        await removeOutboxMutation(entry.mutation_id);
        dropped += 1;
        lastError = msg;
        continue;
      }
      await updateOutboxMutationAttempt(entry.mutation_id, msg);
      lastError = msg;
      return {
        sent,
        dropped,
        remaining: queue.length - sent - dropped,
        lastError
      };
    }
  }
  return {
    sent,
    dropped,
    remaining: Math.max(0, queue.length - sent - dropped),
    lastError
  };
}

// src/App.tsx
import { Fragment as Fragment7, jsx as jsx15, jsxs as jsxs15 } from "react/jsx-runtime";
var API_BASE = "/apps/somatic/api";
function localIsoToday() {
  const now = /* @__PURE__ */ new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}
function shiftIsoDate(isoDate, deltaDays) {
  const base2 = /* @__PURE__ */ new Date(`${isoDate}T12:00:00`);
  if (Number.isNaN(base2.getTime())) return isoDate;
  base2.setDate(base2.getDate() + deltaDays);
  const y = base2.getFullYear();
  const m = String(base2.getMonth() + 1).padStart(2, "0");
  const d = String(base2.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}
function App() {
  const api = useAppApi();
  const todayIso = localIsoToday();
  const [selectedDate, setSelectedDate] = useState9(todayIso);
  const [state, setState] = useState9(null);
  const [plan, setPlan] = useState9(null);
  const [weekNumber, setWeekNumber] = useState9(1);
  const [historyDays, setHistoryDays] = useState9([]);
  const [tab, setTab] = useState9("body");
  const [dark, setDark] = useState9(false);
  const [fabOpen, setFabOpen] = useState9(false);
  const [fabInitialTab, setFabInitialTab] = useState9("manual");
  const [prefillFoodId, setPrefillFoodId] = useState9(null);
  const [error, setError] = useState9(null);
  const [planError, setPlanError] = useState9(null);
  const [notice, setNotice] = useState9(null);
  const [outboxCount, setOutboxCount] = useState9(0);
  const [syncingOutbox, setSyncingOutbox] = useState9(false);
  const clampDate = useCallback(
    (iso) => {
      if (iso < APP_LAUNCH_DATE) return APP_LAUNCH_DATE;
      if (iso > todayIso) return todayIso;
      return iso;
    },
    [todayIso]
  );
  const openQuickSheet = useCallback((initialTab, foodId = null) => {
    setFabInitialTab(initialTab);
    setPrefillFoodId(foodId);
    setFabOpen(true);
  }, []);
  const openWeighPlate = useCallback((foodId) => {
    openQuickSheet("manual", foodId);
  }, [openQuickSheet]);
  const refreshHistory = useCallback(async () => {
    try {
      let hist;
      if (api && typeof api.get === "function") {
        hist = await api.get(`${API_BASE}/history?days=90`);
      } else {
        const res = await fetch(`${API_BASE}/history?days=90`);
        if (!res.ok) throw new Error(`History HTTP ${res.status}`);
        hist = await res.json();
      }
      const list = Array.isArray(hist) ? hist : Array.isArray(hist?.days) ? hist.days : [];
      setHistoryDays(list);
    } catch (err) {
      setPlanError((prev) => prev || (err instanceof Error ? err.message : "Could not load history"));
    }
  }, [api]);
  const refreshPlan = useCallback(
    async (wk, targetDate = selectedDate) => {
      try {
        const url = `${API_BASE}/plan?week=${wk}&date=${encodeURIComponent(targetDate)}`;
        let json;
        if (api && typeof api.get === "function") {
          json = await api.get(url);
        } else {
          const res = await fetch(url);
          if (!res.ok) throw new Error(`Plan HTTP ${res.status}`);
          json = await res.json();
        }
        setPlan(json);
        setPlanError(null);
      } catch (err) {
        setPlanError(err instanceof Error ? err.message : "Could not load meal plan");
      }
    },
    [api, selectedDate]
  );
  const refresh = useCallback(
    async (targetDate = selectedDate, attempt = 0) => {
      try {
        const url = `${API_BASE}/state?date=${encodeURIComponent(targetDate)}`;
        let json;
        if (api && typeof api.get === "function") {
          json = await api.get(url);
        } else {
          const res = await fetch(url);
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          json = await res.json();
        }
        setState(json);
        setError(null);
        const wk = json.profile?.protocol_week ?? 1;
        setWeekNumber(wk);
        refreshHistory();
        refreshPlan(wk, targetDate);
      } catch (err) {
        const msg = err instanceof Error ? err.message : "Failed to load SOMATIC state";
        if (attempt < 5 && (msg.includes("502") || msg.includes("reachable backend"))) {
          setError("Starting SOMATIC backend\u2026");
          setTimeout(() => refresh(targetDate, attempt + 1), 1500);
          return;
        }
        setError(msg);
      }
    },
    [api, refreshHistory, refreshPlan, selectedDate]
  );
  useEffect8(() => {
    refresh(selectedDate);
  }, [refresh, selectedDate]);
  const sendServerPost = useCallback(
    async (endpoint, body) => {
      if (api && typeof api.post === "function") {
        return await api.post(`${API_BASE}/${endpoint}`, body);
      }
      const res = await fetch(`${API_BASE}/${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
      });
      if (!res.ok) {
        let detail = `POST ${endpoint} failed (${res.status})`;
        try {
          const parsed = await res.json();
          if (parsed?.error) detail = parsed.error;
        } catch {
        }
        const err = new Error(detail);
        err.status = res.status;
        throw err;
      }
      return await res.json();
    },
    [api]
  );
  const refreshOutboxCount = useCallback(async () => {
    try {
      const count = await countOutboxMutations();
      setOutboxCount(count);
    } catch {
    }
  }, []);
  const flushOutboxQueue = useCallback(async () => {
    if (typeof navigator !== "undefined" && navigator.onLine === false) return;
    setSyncingOutbox(true);
    try {
      const result = await flushSyncOutbox(async (endpoint, payload) => {
        await sendServerPost(endpoint, payload);
      });
      setOutboxCount(result.remaining);
      if (result.sent > 0) {
        setNotice(`Synced ${result.sent} offline mutation${result.sent === 1 ? "" : "s"} from sync_outbox.`);
        await refresh(selectedDate);
      }
    } finally {
      setSyncingOutbox(false);
    }
  }, [refresh, selectedDate, sendServerPost]);
  useEffect8(() => {
    refreshOutboxCount().then(() => {
      flushOutboxQueue();
    });
    const onOnline = () => {
      flushOutboxQueue();
    };
    window.addEventListener("online", onOnline);
    return () => window.removeEventListener("online", onOnline);
  }, [flushOutboxQueue, refreshOutboxCount]);
  const postMutation = useCallback(
    async (endpoint, payload) => {
      const mutationId = `mut_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
      const body = {
        ...payload,
        date: payload.date ?? selectedDate,
        mutation_id: mutationId
      };
      try {
        const json = await sendServerPost(endpoint, body);
        setState(json);
        setError(null);
        refreshHistory();
        refreshPlan(weekNumber, selectedDate);
      } catch (err) {
        if (isRetryableSyncError(err)) {
          await enqueueOutboxMutation(endpoint, body);
          const pending = await countOutboxMutations();
          setOutboxCount(pending);
          setNotice(`Saved offline to sync_outbox (${pending} pending) \u2014 will auto-retry when online.`);
          return;
        }
        throw err;
      }
    },
    [refreshHistory, refreshPlan, selectedDate, sendServerPost, weekNumber]
  );
  const postPlanAction = useCallback(
    async (endpoint, payload) => {
      const mutationId = `mut_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
      const body = {
        ...payload,
        date: payload.date ?? selectedDate,
        week_number: payload.week_number ?? weekNumber,
        mutation_id: mutationId
      };
      try {
        const json = await sendServerPost(endpoint, body);
        if (json.state) setState(json.state);
        if (json.plan) setPlan(json.plan);
        if (Array.isArray(json.shortfalls) && json.shortfalls.length > 0) {
          const names = json.shortfalls.map((s) => `${s.name || s.food_id || "Item"}${s.shortfall_grams ? ` (-${s.shortfall_grams}g)` : ""}`).slice(0, 3).join(", ");
          setNotice(`Pantry low after logging: ${names || "check Plan \u2192 Pantry"}`);
        }
        refreshHistory();
        return json;
      } catch (err) {
        if (isRetryableSyncError(err)) {
          await enqueueOutboxMutation(endpoint, body);
          const pending = await countOutboxMutations();
          setOutboxCount(pending);
          setNotice(`Saved offline to sync_outbox (${pending} pending) \u2014 will auto-retry when online.`);
          return { queued: true, outbox_count: pending };
        }
        throw err;
      }
    },
    [refreshHistory, selectedDate, sendServerPost, weekNumber]
  );
  const analyzeVision = useCallback(
    async (payload) => {
      return sendServerPost("vision/analyze", {
        ...payload,
        date: payload.date ?? selectedDate
      });
    },
    [selectedDate, sendServerPost]
  );
  const handleChangeWeek = useCallback(
    async (wk) => {
      setWeekNumber(wk);
      try {
        await postMutation("profile", { protocol_week: wk });
      } catch {
      }
      await refreshPlan(wk, selectedDate);
    },
    [postMutation, refreshPlan, selectedDate]
  );
  const quickLogWalk = useCallback(async () => {
    await postMutation("habits", { commute_to_work: true });
    await postMutation("workout", {
      modality: "zone2_mict",
      exercise_id: "zone2_incline",
      target_muscles: ["calves", "glutes", "tibialis", "hamstrings", "quads"],
      duration_min: 38,
      met_value: 4.8,
      completed: true
    });
  }, [postMutation]);
  const themeVars = getSomaticThemeVars(dark);
  const latestMeas = state?.measurements[0];
  const habitToday = state?.habits_14d.find((h) => h.date === state.today) ?? state?.habits_14d[0];
  const waterMl = state ? state.water_today.reduce((sum, w) => sum + w.amount_ml, 0) : 0;
  const kcalToday = state ? state.food_today.reduce((sum, f) => sum + f.total_kcal, 0) : 0;
  const proteinToday = state ? state.food_today.reduce((sum, f) => sum + f.total_protein_g, 0) : 0;
  const sfaToday = state ? state.food_today.reduce((sum, f) => sum + f.total_sfa_g, 0) : 0;
  const solFiberToday = state ? state.food_today.reduce((sum, f) => sum + f.total_soluble_fiber_g, 0) : 0;
  const targets = state?.diagnostics.targets ?? { kcal: 2670, protein_g: 215, sfa_cap_g: 15, soluble_fiber_g: 12 };
  const now = /* @__PURE__ */ new Date();
  const hhmm = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
  const inEatingWindow = hhmm >= "11:30" && hhmm <= "19:30";
  const navItems = [
    { id: "body", label: "Body", Icon: BodyNavIcon },
    { id: "plan", label: "Plan", Icon: PlanNavIcon },
    { id: "train", label: "Train", Icon: TrainNavIcon },
    { id: "signals", label: "Signals", Icon: SignalsNavIcon },
    { id: "mind", label: "Mind", Icon: MindNavIcon }
  ];
  const workoutsToday = state ? state.workouts_14d.filter((w) => w.date === state.today) : [];
  const selectedIsoDow = (() => {
    const d = /* @__PURE__ */ new Date(`${selectedDate}T12:00:00`);
    return Number.isNaN(d.getTime()) ? 1 : (d.getDay() + 6) % 7 + 1;
  })();
  const plannedMealsToday = plan?.days?.find((d) => d.day_of_week === selectedIsoDow)?.meals ?? [];
  const nextUnloggedMeal = plannedMealsToday.find((m) => !m.logged_today);
  const canStepBack = selectedDate > APP_LAUNCH_DATE;
  const canStepForward = selectedDate < todayIso;
  const nextAction = (() => {
    if (!state) return null;
    if (!habitToday?.morning_stretch_done) {
      return {
        label: "Morning Mobility (12-Step Crocodile)",
        detail: "Decompress cervical, lumbar, and hip flexors before work.",
        cta: "Open Stretch",
        onRun: () => setTab("train")
      };
    }
    if (state.diagnostics.effective_day_mode === "training" && workoutsToday.length === 0) {
      return {
        label: "35-Min Strength Split Due Today",
        detail: "Mon / Wed / Fri superset session (target 1,100 MET-min/wk).",
        cta: "Start Train",
        onRun: () => setTab("train")
      };
    }
    if (waterMl < 2e3) {
      return {
        label: `Front-Load Hydration (${(waterMl / 1e3).toFixed(2)} / 3.75 L)`,
        detail: "Stay ahead of evening skew before 18:00.",
        cta: "+500 ml Water",
        onRun: () => postMutation("water", { amount_ml: 500, beverage_type: "water" })
      };
    }
    if (nextUnloggedMeal) {
      return {
        label: `Next Meal: ${nextUnloggedMeal.title}`,
        detail: `${Math.round(nextUnloggedMeal.kcal)} kcal \xB7 ${Math.round(nextUnloggedMeal.protein_g)}g P`,
        cta: "1-Tap Log",
        onRun: () => postPlanAction("plan/log-meal", { meal_entry_id: nextUnloggedMeal.id })
      };
    }
    if (proteinToday < targets.protein_g - 25) {
      return {
        label: `Close Protein Gap (${Math.round(targets.protein_g - proteinToday)}g left)`,
        detail: "Anchor lean protein before 19:30 kitchen close.",
        cta: "Quick Log",
        onRun: () => openQuickSheet("blueprint")
      };
    }
    return {
      label: "Daily Protocol On Track",
      detail: `${Math.round(kcalToday)}/${targets.kcal} kcal \xB7 ${(waterMl / 1e3).toFixed(2)} L \xB7 ${(habitToday?.steps_count ?? 0).toLocaleString()} steps`,
      cta: "Review Signals",
      onRun: () => setTab("signals")
    };
  })();
  return /* @__PURE__ */ jsx15(SomaticThemeContext.Provider, { value: dark, children: /* @__PURE__ */ jsxs15("div", { style: themeVars, className: "somatic-root", children: [
    /* @__PURE__ */ jsx15("style", { children: SOMATIC_CSS }),
    /* @__PURE__ */ jsxs15("div", { className: "somatic-container", children: [
      /* @__PURE__ */ jsxs15("header", { className: "somatic-header", children: [
        /* @__PURE__ */ jsxs15("div", { style: { display: "flex", flexDirection: "column", gap: 6, flex: 1, minWidth: 0 }, children: [
          /* @__PURE__ */ jsxs15("div", { className: "somatic-header-top", children: [
            /* @__PURE__ */ jsx15("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", letterSpacing: "0.12em", color: "var(--s-muted)" }, children: "Kirocrew // SOMATIC" }),
            /* @__PURE__ */ jsxs15("div", { style: { display: "flex", alignItems: "center", gap: 6 }, children: [
              /* @__PURE__ */ jsxs15(
                "button",
                {
                  type: "button",
                  onClick: () => openQuickSheet("manual"),
                  className: "somatic-btn-primary somatic-desktop-cta",
                  style: { borderRadius: 999, padding: "8px 16px", minHeight: 38 },
                  children: [
                    /* @__PURE__ */ jsx15(CameraUploadIcon, { size: 15 }),
                    "Quick Log"
                  ]
                }
              ),
              /* @__PURE__ */ jsx15(
                "button",
                {
                  type: "button",
                  onClick: () => setDark(!dark),
                  "aria-label": "Toggle Pearl or Night theme",
                  className: "somatic-icon-btn",
                  children: dark ? /* @__PURE__ */ jsx15(SunThemeIcon, { size: 16 }) : /* @__PURE__ */ jsx15(MoonThemeIcon, { size: 16 })
                }
              )
            ] })
          ] }),
          /* @__PURE__ */ jsxs15("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 6 }, children: [
            /* @__PURE__ */ jsxs15("div", { style: { display: "flex", flexWrap: "wrap", gap: 5 }, children: [
              /* @__PURE__ */ jsx15("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10 }, children: state?.diagnostics.effective_day_mode === "med_survival" ? "MED Survival" : state?.diagnostics.effective_day_mode === "leptin_refeed" ? `Leptin Refeed \xB7 ${targets.kcal.toLocaleString()} kcal` : `${state?.diagnostics.effective_day_mode === "rest" ? "Rest" : "Train"} \xB7 ${targets.kcal.toLocaleString()} kcal` }),
              /* @__PURE__ */ jsx15("span", { className: `somatic-pill somatic-mono ${inEatingWindow ? "somatic-pill-sage" : ""}`, style: { fontSize: 10 }, children: inEatingWindow ? "16:8 Open (\u219219:30)" : "16:8 Fasted" })
            ] }),
            /* @__PURE__ */ jsxs15("div", { style: { display: "flex", alignItems: "center", gap: 4 }, children: [
              /* @__PURE__ */ jsx15(
                "button",
                {
                  type: "button",
                  disabled: !canStepBack,
                  onClick: () => setSelectedDate((d) => clampDate(shiftIsoDate(d, -1))),
                  "aria-label": "Previous day",
                  className: "somatic-chip",
                  style: {
                    minHeight: 36,
                    padding: "4px 10px",
                    color: "var(--s-ink)",
                    opacity: canStepBack ? 1 : 0.35,
                    cursor: canStepBack ? "pointer" : "not-allowed"
                  },
                  children: /* @__PURE__ */ jsx15(ChevronLeftIcon, { size: 13 })
                }
              ),
              /* @__PURE__ */ jsxs15("span", { className: "somatic-pill somatic-mono", style: { minHeight: 36, fontSize: 10, fontWeight: 600, padding: "4px 10px" }, children: [
                /* @__PURE__ */ jsx15(CalendarIcon, { size: 11 }),
                formatDisplayDate(selectedDate)
              ] }),
              /* @__PURE__ */ jsx15(
                "button",
                {
                  type: "button",
                  disabled: !canStepForward,
                  onClick: () => setSelectedDate((d) => clampDate(shiftIsoDate(d, 1))),
                  "aria-label": "Next day",
                  className: "somatic-chip",
                  style: {
                    minHeight: 36,
                    padding: "4px 10px",
                    color: "var(--s-ink)",
                    opacity: canStepForward ? 1 : 0.35,
                    cursor: canStepForward ? "pointer" : "not-allowed"
                  },
                  children: /* @__PURE__ */ jsx15(ChevronRightIcon, { size: 13 })
                }
              ),
              selectedDate !== todayIso && /* @__PURE__ */ jsx15(
                "button",
                {
                  type: "button",
                  onClick: () => setSelectedDate(todayIso),
                  className: "somatic-chip somatic-chip-active",
                  style: { minHeight: 36, fontSize: 10, padding: "4px 10px" },
                  children: "Today"
                }
              )
            ] })
          ] })
        ] }),
        /* @__PURE__ */ jsx15("div", { className: "somatic-desktop-nav", children: navItems.map(({ id, label, Icon }) => /* @__PURE__ */ jsxs15(
          "button",
          {
            type: "button",
            onClick: () => setTab(id),
            className: "somatic-chip",
            style: tab === id ? { background: "var(--s-sage)", borderColor: "var(--s-sage)", color: "#ffffff" } : { border: "none", background: "transparent" },
            children: [
              /* @__PURE__ */ jsx15(Icon, { size: 14 }),
              label
            ]
          },
          id
        )) })
      ] }),
      error && /* @__PURE__ */ jsx15("div", { className: "somatic-banner-rust", style: { marginBottom: 12 }, children: error }),
      planError && /* @__PURE__ */ jsxs15("div", { className: "somatic-banner-amber", style: { marginBottom: 12, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }, children: [
        /* @__PURE__ */ jsx15("span", { children: planError }),
        /* @__PURE__ */ jsx15("button", { type: "button", onClick: () => refreshPlan(weekNumber, selectedDate), className: "somatic-chip", style: { minHeight: 36 }, children: "Retry" })
      ] }),
      outboxCount > 0 && /* @__PURE__ */ jsxs15("div", { className: "somatic-banner-amber", style: { marginBottom: 12, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }, children: [
        /* @__PURE__ */ jsxs15("span", { className: "somatic-mono", style: { fontSize: 11 }, children: [
          "Offline sync_outbox: ",
          outboxCount,
          " mutation",
          outboxCount === 1 ? "" : "s",
          " queued for retry."
        ] }),
        /* @__PURE__ */ jsx15(
          "button",
          {
            type: "button",
            disabled: syncingOutbox,
            onClick: () => flushOutboxQueue(),
            className: "somatic-chip",
            style: { minHeight: 36 },
            children: syncingOutbox ? "Syncing\u2026" : "Retry Sync"
          }
        )
      ] }),
      notice && /* @__PURE__ */ jsxs15("div", { className: "somatic-banner-sage", style: { marginBottom: 12, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }, children: [
        /* @__PURE__ */ jsx15("span", { children: notice }),
        /* @__PURE__ */ jsx15("button", { type: "button", onClick: () => setNotice(null), className: "somatic-chip", style: { minHeight: 36 }, children: "Dismiss" })
      ] }),
      state && /* @__PURE__ */ jsxs15(Fragment7, { children: [
        state.diagnostics.short_sleep_defense_active && /* @__PURE__ */ jsxs15("div", { className: "somatic-banner-amber", style: { marginBottom: 14 }, children: [
          /* @__PURE__ */ jsx15("strong", { children: "Short-Sleep Defense (<6h):" }),
          " Calories locked at ",
          targets.kcal,
          " kcal \xB7 Kitchen close 19:30 \xB7 Anchor >190g protein."
        ] }),
        tab === "body" && /* @__PURE__ */ jsxs15("div", { className: "somatic-body-layout", children: [
          /* @__PURE__ */ jsx15("div", { className: "somatic-card", style: { borderRadius: 24 }, children: /* @__PURE__ */ jsx15(
            SomaticFigureSvg,
            {
              weightKg: latestMeas?.weight_kg ?? 104,
              waistCm: latestMeas?.waist_cm ?? 101,
              chestCm: latestMeas?.chest_cm ?? 110,
              hipCm: latestMeas?.hip_cm ?? 106,
              navyBfPct: latestMeas?.navy_bf_pct ?? 24.4,
              dark,
              muscleStatus: state.diagnostics.muscle_activation_map ?? {},
              alerts: {
                brainProcessingDeficit: Boolean(state.diagnostics.brain_deficit_active),
                hydrationPct: state.diagnostics.hydration_pct ?? 0,
                hydrationCritical: Boolean(state.diagnostics.hydration_critical),
                sedentaryStagnation: Boolean(state.diagnostics.sedentary_stagnation),
                stiffnessRisk: Boolean(state.diagnostics.stiffness_warning_active)
              },
              missingBrainNutrients: state.diagnostics.missing_brain_nutrients ?? [],
              nutrientGaps: state.diagnostics.nutrient_gaps ?? [],
              onOpenWeighPlate: openWeighPlate,
              onQuickLogWater: (ml, bev) => postMutation("water", { amount_ml: ml, beverage_type: bev }),
              onQuickLogWalk: quickLogWalk,
              onQuickLogStretch: () => postMutation("habits", { morning_stretch_done: 1 })
            }
          ) }),
          /* @__PURE__ */ jsxs15("div", { style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
            nextAction && /* @__PURE__ */ jsxs15("div", { className: "somatic-card", style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, padding: "12px 14px", borderColor: "rgba(75, 99, 68, 0.4)" }, children: [
              /* @__PURE__ */ jsxs15("div", { style: { minWidth: 0, flex: 1 }, children: [
                /* @__PURE__ */ jsx15("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", color: "var(--s-sage)", fontWeight: 600 }, children: "Next Up Today" }),
                /* @__PURE__ */ jsx15("div", { style: { fontSize: 13, fontWeight: 600, marginTop: 2 }, children: nextAction.label }),
                /* @__PURE__ */ jsx15("div", { style: { fontSize: 11, color: "var(--s-muted)", marginTop: 2 }, children: nextAction.detail })
              ] }),
              /* @__PURE__ */ jsx15(
                "button",
                {
                  type: "button",
                  onClick: nextAction.onRun,
                  className: "somatic-btn-primary",
                  style: { minHeight: 40, padding: "6px 12px", fontSize: 12, whiteSpace: "nowrap", flexShrink: 0 },
                  children: nextAction.cta
                }
              )
            ] }),
            /* @__PURE__ */ jsxs15("div", { className: "somatic-grid-2", children: [
              /* @__PURE__ */ jsxs15("button", { type: "button", onClick: () => openQuickSheet("blueprint"), className: "somatic-card-btn", children: [
                /* @__PURE__ */ jsx15("div", { style: { fontSize: 11, color: "var(--s-muted)" }, children: "Energy & Protein" }),
                /* @__PURE__ */ jsxs15("div", { className: "somatic-mono", style: { fontSize: 15, fontWeight: 600, marginTop: 4 }, children: [
                  Math.round(kcalToday),
                  " / ",
                  targets.kcal,
                  " kcal"
                ] }),
                /* @__PURE__ */ jsxs15("div", { className: "somatic-mono", style: { fontSize: 12, color: "var(--s-sage)", marginTop: 3 }, children: [
                  Math.round(proteinToday),
                  " / ",
                  targets.protein_g,
                  " g P"
                ] })
              ] }),
              /* @__PURE__ */ jsxs15("button", { type: "button", onClick: () => setTab("signals"), className: "somatic-card-btn", children: [
                /* @__PURE__ */ jsx15("div", { style: { fontSize: 11, color: "var(--s-muted)" }, children: "LIPOGAIN & Fiber" }),
                /* @__PURE__ */ jsxs15(
                  "div",
                  {
                    className: "somatic-mono",
                    style: {
                      fontSize: 15,
                      fontWeight: 600,
                      marginTop: 4,
                      color: sfaToday > 15 ? "var(--s-rust)" : "var(--s-ink)"
                    },
                    children: [
                      "SFA ",
                      sfaToday.toFixed(1),
                      " / <15 g"
                    ]
                  }
                ),
                /* @__PURE__ */ jsxs15("div", { className: "somatic-mono", style: { fontSize: 12, color: "var(--s-sage)", marginTop: 3 }, children: [
                  "Sol. Fiber ",
                  solFiberToday.toFixed(1),
                  " / 12 g"
                ] })
              ] }),
              /* @__PURE__ */ jsxs15("button", { type: "button", onClick: () => openQuickSheet("water"), className: "somatic-card-btn", children: [
                /* @__PURE__ */ jsx15("div", { style: { fontSize: 11, color: "var(--s-muted)" }, children: "Hydration (3.5\u20134.0 L)" }),
                /* @__PURE__ */ jsxs15("div", { className: "somatic-mono", style: { fontSize: 15, fontWeight: 600, marginTop: 4 }, children: [
                  (waterMl / 1e3).toFixed(2),
                  " / 3.75 L"
                ] }),
                /* @__PURE__ */ jsx15("div", { style: { fontSize: 11, color: "var(--s-muted)", marginTop: 3 }, children: "Tap to quick-log" })
              ] }),
              /* @__PURE__ */ jsxs15("button", { type: "button", onClick: () => setTab("train"), className: "somatic-card-btn", children: [
                /* @__PURE__ */ jsx15("div", { style: { fontSize: 11, color: "var(--s-muted)" }, children: "Weekly MET-Min" }),
                /* @__PURE__ */ jsxs15("div", { className: "somatic-mono", style: { fontSize: 15, fontWeight: 600, marginTop: 4, color: "var(--s-sage)" }, children: [
                  state.diagnostics.weekly_met_min,
                  " / 1,100"
                ] }),
                /* @__PURE__ */ jsxs15("div", { style: { fontSize: 11, color: "var(--s-muted)", marginTop: 3 }, children: [
                  (state.diagnostics.commute_km ?? 0).toFixed(1),
                  " km \xB7 ",
                  (habitToday?.steps_count ?? 0).toLocaleString(),
                  " steps"
                ] })
              ] }),
              /* @__PURE__ */ jsxs15(
                "button",
                {
                  type: "button",
                  onClick: () => setTab("mind"),
                  className: "somatic-card-btn",
                  style: { gridColumn: "1 / -1", display: "flex", alignItems: "center", justifyContent: "space-between", minHeight: 68 },
                  children: [
                    /* @__PURE__ */ jsxs15("div", { children: [
                      /* @__PURE__ */ jsx15("div", { style: { fontSize: 11, color: "var(--s-muted)" }, children: "Emotional Pulse & Sleep" }),
                      /* @__PURE__ */ jsxs15("div", { style: { fontSize: 14, fontWeight: 600, marginTop: 3, textTransform: "capitalize" }, children: [
                        state.moods_14d[0]?.mood?.replace(/_/g, " ") ?? "Check in",
                        " \xB7 ",
                        habitToday?.sleep_hours ?? 7.5,
                        "h sleep"
                      ] })
                    ] }),
                    /* @__PURE__ */ jsx15("span", { className: "somatic-mono", style: { fontSize: 12, color: "var(--s-sage)", fontWeight: 600 }, children: "Log \u2192" })
                  ]
                }
              )
            ] }),
            /* @__PURE__ */ jsx15(
              CommuteStepsCard,
              {
                commuteToWork: Boolean(habitToday?.commute_to_work),
                commuteToHome: Boolean(habitToday?.commute_to_home),
                commuteKm: state.diagnostics.commute_km ?? 0,
                stepsCount: habitToday?.steps_count ?? 0,
                badgeText: `Target: ${targets.kcal.toLocaleString()} kcal`,
                badgeStyle: { color: "var(--s-sage)" },
                footerNote: `${(state.diagnostics.commute_km ?? 0).toFixed(1)} km commute \xB7 ${(habitToday?.steps_count ?? 0).toLocaleString()} steps${state.diagnostics.targets.kcal_reason ? ` \xB7 ${state.diagnostics.targets.kcal_reason}` : ""}`,
                onToggleCommute: async (patch) => {
                  await postMutation("habits", patch);
                },
                onSaveSteps: async (steps) => {
                  await postMutation("habits", { steps_count: steps });
                }
              }
            ),
            /* @__PURE__ */ jsxs15("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 8 }, children: [
              /* @__PURE__ */ jsxs15("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between" }, children: [
                /* @__PURE__ */ jsxs15("h3", { className: "somatic-serif", style: { fontSize: 16, fontWeight: 600, margin: 0 }, children: [
                  "Logged Today (",
                  formatDisplayDate(state.today),
                  ")"
                ] }),
                /* @__PURE__ */ jsx15("span", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: "Review / Undo" })
              ] }),
              state.food_today.length === 0 && state.water_today.length === 0 && workoutsToday.length === 0 ? /* @__PURE__ */ jsxs15("div", { style: { fontSize: 11, color: "var(--s-muted)" }, children: [
                "No food, drinks, or workouts logged yet on ",
                formatDisplayDate(state.today),
                "."
              ] }) : /* @__PURE__ */ jsxs15("div", { style: { display: "flex", flexDirection: "column", gap: 6, maxHeight: 240, overflowY: "auto" }, children: [
                state.food_today.map((f) => {
                  const itemLabel = f.items && f.items.length > 0 ? f.items.map((it) => `${it.grams ? `${it.grams}g ` : ""}${it.name}`).join(", ") : f.meal_slot.replace("_", " ");
                  return /* @__PURE__ */ jsxs15(
                    "div",
                    {
                      style: {
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: 8,
                        padding: "6px 9px",
                        borderRadius: 10,
                        border: "1px solid var(--s-border)",
                        background: "var(--s-bg)",
                        fontSize: 11
                      },
                      children: [
                        /* @__PURE__ */ jsxs15("div", { style: { minWidth: 0, flex: 1 }, children: [
                          /* @__PURE__ */ jsx15("div", { style: { fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: itemLabel }),
                          /* @__PURE__ */ jsxs15("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: [
                            Math.round(f.total_kcal),
                            " kcal \xB7 ",
                            Math.round(f.total_protein_g),
                            "g P \xB7 SFA ",
                            f.total_sfa_g.toFixed(1),
                            "g"
                          ] })
                        ] }),
                        /* @__PURE__ */ jsx15(
                          "button",
                          {
                            type: "button",
                            onClick: () => postMutation("food/delete", { id: f.id }),
                            "aria-label": "Remove food entry",
                            className: "somatic-icon-btn somatic-icon-btn-danger",
                            style: { width: 36, height: 36 },
                            children: /* @__PURE__ */ jsx15(TrashIcon, { size: 13 })
                          }
                        )
                      ]
                    },
                    f.id
                  );
                }),
                state.water_today.map((w) => /* @__PURE__ */ jsxs15(
                  "div",
                  {
                    style: {
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 8,
                      padding: "6px 9px",
                      borderRadius: 10,
                      border: "1px solid var(--s-border)",
                      background: "var(--s-bg)",
                      fontSize: 11
                    },
                    children: [
                      /* @__PURE__ */ jsxs15(
                        "span",
                        {
                          className: "somatic-mono",
                          style: { minWidth: 0, flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" },
                          children: [
                            "+",
                            w.amount_ml,
                            " ml ",
                            w.beverage_type.replace(/_/g, " ")
                          ]
                        }
                      ),
                      /* @__PURE__ */ jsx15(
                        "button",
                        {
                          type: "button",
                          onClick: () => postMutation("water/delete", { id: w.id }),
                          "aria-label": "Remove water entry",
                          className: "somatic-icon-btn somatic-icon-btn-danger",
                          style: { width: 36, height: 36 },
                          children: /* @__PURE__ */ jsx15(TrashIcon, { size: 13 })
                        }
                      )
                    ]
                  },
                  w.id
                )),
                workoutsToday.map((wk) => {
                  const exList = wk.exercises ?? [];
                  const ex0 = exList[0];
                  const label = exList.length > 1 ? `${wk.modality.replace("_", " ").toUpperCase()} \xB7 ${exList.length} exercises (${exList.map((e) => e.name).filter(Boolean).slice(0, 2).join(", ")})` : ex0?.name ? `${ex0.name} \xB7 ${ex0.sets ?? 3}\xD7${ex0.reps ?? 8} @ ${ex0.weight_kg ?? 0}kg${ex0.rpe ? ` (RPE ${ex0.rpe})` : ""}` : `Workout: ${wk.modality} \xB7 ${wk.duration_min}m`;
                  return /* @__PURE__ */ jsxs15(
                    "div",
                    {
                      style: {
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: 8,
                        padding: "6px 9px",
                        borderRadius: 10,
                        border: "1px solid var(--s-border)",
                        background: "var(--s-bg)",
                        fontSize: 11
                      },
                      children: [
                        /* @__PURE__ */ jsxs15(
                          "span",
                          {
                            className: "somatic-mono",
                            style: { minWidth: 0, flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" },
                            children: [
                              label,
                              " (+",
                              Math.round(wk.met_minutes),
                              " MET-m)"
                            ]
                          }
                        ),
                        /* @__PURE__ */ jsx15(
                          "button",
                          {
                            type: "button",
                            onClick: () => postMutation("workout/delete", { id: wk.id }),
                            "aria-label": "Remove workout entry",
                            className: "somatic-icon-btn somatic-icon-btn-danger",
                            style: { width: 36, height: 36 },
                            children: /* @__PURE__ */ jsx15(TrashIcon, { size: 13 })
                          }
                        )
                      ]
                    },
                    wk.id
                  );
                })
              ] })
            ] })
          ] })
        ] }),
        tab === "plan" && /* @__PURE__ */ jsx15(
          PlanView,
          {
            plan,
            weekNumber,
            onChangeWeek: handleChangeWeek,
            effectiveDayMode: state.diagnostics.effective_day_mode,
            baseDayMode: habitToday?.day_mode,
            daysUntilLeptinRefeed: state.diagnostics.days_until_leptin_refeed,
            dietStartDate: state.profile.diet_start_date,
            onSetDayMode: async (mode) => {
              await postMutation("habits", { day_mode: mode });
            },
            onLogPlannedMeal: async (mealEntryId) => {
              await postPlanAction("plan/log-meal", { meal_entry_id: mealEntryId });
            },
            onUpdatePlannedMeal: async (mealEntryId, items, applyFuture) => {
              await postPlanAction("plan/update-meal", {
                meal_entry_id: mealEntryId,
                items,
                apply_to_future_weeks: applyFuture
              });
            },
            onRestockPantry: async (items, mode = "add") => {
              await postPlanAction("pantry/restock", { items, mode });
            },
            onExportReminders: async (listName) => {
              const res = await postPlanAction("shopping/export-reminders", { list_name: listName });
              return res;
            }
          }
        ),
        tab === "train" && /* @__PURE__ */ jsx15(
          TrainView,
          {
            state,
            onLogWorkout: (p) => postMutation("workout", p),
            onLogStrength: (p) => postMutation("workout", { ...p, is_strength_log: true }),
            onToggleHabit: (p) => postMutation("habits", p),
            onDeleteWorkout: (id) => postMutation("workout/delete", { id })
          }
        ),
        tab === "signals" && /* @__PURE__ */ jsx15(
          SignalsView,
          {
            state,
            historyDays,
            onSelectDate: (iso) => {
              setSelectedDate(clampDate(iso));
              setTab("body");
            },
            onToggleHabit: (p) => postMutation("habits", p),
            onLogMeasurement: (p) => postMutation("measurements", p),
            onLogLab: (p) => postMutation("labs", p),
            onOpenWeighPlate: openWeighPlate
          }
        ),
        tab === "mind" && /* @__PURE__ */ jsx15(
          MindView,
          {
            state,
            onLogMood: (p) => postMutation("mood", p),
            onDeleteMood: (id) => postMutation("mood/delete", { id })
          }
        )
      ] })
    ] }),
    /* @__PURE__ */ jsx15("nav", { className: "somatic-mobile-bar", children: /* @__PURE__ */ jsxs15("div", { className: "somatic-mobile-bar-inner", children: [
      navItems.slice(0, 2).map(({ id, label, Icon }) => /* @__PURE__ */ jsxs15(
        "button",
        {
          type: "button",
          onClick: () => setTab(id),
          className: `somatic-nav-item ${tab === id ? "somatic-nav-item-active" : ""}`,
          children: [
            /* @__PURE__ */ jsx15(Icon, { size: 20 }),
            label
          ]
        },
        id
      )),
      /* @__PURE__ */ jsx15("button", { type: "button", onClick: () => openQuickSheet("manual"), "aria-label": "Quick Capture", className: "somatic-fab", children: /* @__PURE__ */ jsx15(CameraUploadIcon, { size: 22 }) }),
      navItems.slice(2).map(({ id, label, Icon }) => /* @__PURE__ */ jsxs15(
        "button",
        {
          type: "button",
          onClick: () => setTab(id),
          className: `somatic-nav-item ${tab === id ? "somatic-nav-item-active" : ""}`,
          children: [
            /* @__PURE__ */ jsx15(Icon, { size: 20 }),
            label
          ]
        },
        id
      ))
    ] }) }),
    /* @__PURE__ */ jsx15(
      CameraQuickSheet,
      {
        open: fabOpen,
        initialFoodId: prefillFoodId,
        initialTab: fabInitialTab,
        plannedMealsToday,
        onLogPlannedMeal: async (mealEntryId) => {
          await postPlanAction("plan/log-meal", { meal_entry_id: mealEntryId });
        },
        onClose: () => {
          setFabOpen(false);
          setPrefillFoodId(null);
        },
        onLogWater: (ml, beverageType) => postMutation("water", { amount_ml: ml, beverage_type: beverageType }),
        onLogFood: (payload) => postMutation("food", payload),
        onUploadLabel: (payload) => postMutation("labels/upload", payload),
        onAnalyzeVision: analyzeVision
      }
    )
  ] }) });
}
export {
  App as default
};
