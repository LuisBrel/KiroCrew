// src/App.tsx
import { useCallback, useEffect as useEffect8, useRef as useRef10, useState as useState13 } from "react";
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
  grid-template-columns: 28px minmax(0, 1fr) auto minmax(0, 1fr) 50px 28px;
  align-items: center;
  gap: 4px;
  font-size: 11px;
}
.somatic-set-row .somatic-input {
  min-width: 0;
  padding: 6px 4px;
  text-align: center;
  min-height: 36px;
}
.somatic-stepper {
  display: grid;
  grid-template-columns: 34px minmax(0, 1fr) 34px;
  align-items: stretch;
  min-height: 40px;
  border: 1px solid var(--s-border);
  border-radius: 12px;
  background: var(--s-bg);
  overflow: hidden;
}
.somatic-stepper-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 0;
  background: transparent;
  color: var(--s-ink);
  font-size: 16px;
  font-weight: 600;
  padding: 0;
  min-height: 38px;
  cursor: pointer;
}
.somatic-stepper-btn:hover {
  background: var(--s-surface);
}
.somatic-stepper-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}
.somatic-stepper-input {
  width: 100%;
  min-width: 0;
  border: 0;
  border-inline: 1px solid var(--s-border);
  background: transparent;
  color: var(--s-ink);
  text-align: center;
  font-size: 16px;
  font-weight: 600;
  padding: 4px 2px;
  outline: none;
}
.somatic-stepper-input:focus {
  background: rgba(75, 99, 68, 0.08);
}
.somatic-progress-track {
  width: 100%;
  height: 7px;
  border-radius: 999px;
  background: var(--s-border);
  overflow: hidden;
}
.somatic-progress-fill {
  height: 100%;
  border-radius: 999px;
  background: var(--s-amber);
  transition: width 220ms ease-out, background-color 220ms ease-out;
}
.somatic-progress-fill--complete {
  background: var(--s-sage);
}
.somatic-status-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  border-radius: 999px;
  font-size: 10px;
  font-weight: 600;
  border: 1px solid var(--s-border);
  white-space: nowrap;
}
.somatic-status-pill--pending {
  background: var(--s-bg);
  color: var(--s-muted);
}
.somatic-status-pill--partial {
  background: rgba(196, 108, 39, 0.14);
  border-color: rgba(196, 108, 39, 0.45);
  color: var(--s-amber);
}
.somatic-status-pill--complete {
  background: rgba(75, 99, 68, 0.16);
  border-color: rgba(75, 99, 68, 0.45);
  color: var(--s-sage);
}
.somatic-recorded-box {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 9px 10px;
  border-radius: 12px;
  border: 1px solid rgba(75, 99, 68, 0.35);
  background: rgba(75, 99, 68, 0.07);
}
.somatic-day-summary-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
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
/* Quick Capture */
.somatic-quick-stack { display: grid; gap: 8px; min-width: 0; }
.somatic-quick-label {
  margin: 0;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: .06em;
  text-transform: uppercase;
  color: var(--s-muted);
}
.somatic-meal-row {
  display: grid;
  grid-template-columns: 36px minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
  min-width: 0;
  padding: 9px 10px;
  border: 1px solid var(--s-border);
  border-radius: 12px;
  background: var(--s-bg);
}
.somatic-icon-tile {
  display: inline-grid;
  align-items: center;
  justify-items: center;
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: var(--s-limestone, #eeede7);
  color: var(--s-ink);
  flex-shrink: 0;
}
.somatic-meal-copy { display: grid; align-items: center; gap: 4px; min-width: 0; }
.somatic-meal-copy strong { overflow-wrap: anywhere; line-height: 1.25; font-size: 13px; font-weight: 600; }
.somatic-meal-macros, .somatic-food-density {
  color: var(--s-capture-green, var(--s-sage));
  font: 600 11px/1.4 ui-monospace, SFMono-Regular, Menlo, monospace;
  font-variant-numeric: tabular-nums;
}
.somatic-meal-actions { display: grid; justify-items: end; gap: 3px; }
.somatic-log-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  flex-shrink: 0;
  white-space: nowrap;
  min-height: 34px;
  padding: 3px 10px;
  border-radius: 999px;
  border: 1px solid var(--s-capture-green, var(--s-sage));
  background: var(--s-capture-green, var(--s-sage));
  color: var(--s-bg);
  line-height: 1.2;
  font-family: inherit;
  font-size: 11px;
  font-weight: 650;
  cursor: pointer;
}
.somatic-log-pill:disabled { opacity: .55; cursor: default; }
.somatic-log-pill[data-logged="true"], .somatic-log-pill-secondary {
  background: transparent;
  color: var(--s-capture-green, var(--s-sage));
  opacity: 1;
}
.somatic-undo-link {
  border: 0;
  background: transparent;
  color: var(--s-capture-green, var(--s-sage));
  font: inherit;
  font-size: 11px;
  text-decoration: underline;
  cursor: pointer;
}
.somatic-blueprint-row { align-items: start; }
.somatic-blueprint-items { color: var(--s-muted); font-size: 11px; }
.somatic-blueprint-items summary, .somatic-label-flow summary { cursor: pointer; }
.somatic-blueprint-items ul { margin: 4px 0; padding-left: 16px; }
.somatic-inline-options {
  display: flex;
  align-items: center;
  gap: 2px;
  flex-wrap: wrap;
  width: fit-content;
  padding: 2px;
  background: var(--s-limestone, #eeede7);
  border: 1px solid var(--s-border);
  border-radius: 12px;
}
.somatic-inline-options > button:not(.somatic-btn, .somatic-btn-primary) {
  min-height: 28px;
  padding: 3px 8px;
  font-family: inherit;
  font-size: 11px;
  font-weight: 600;
  border: 1px solid transparent;
  border-radius: 9px;
  color: var(--s-muted);
  background: transparent;
  cursor: pointer;
}
.somatic-inline-options > button[aria-pressed="true"]:not(.somatic-btn, .somatic-btn-primary) {
  background: var(--s-bg);
  border-color: var(--s-border);
  color: var(--s-capture-green, var(--s-sage));
}
.somatic-pinned-strip, .somatic-food-tabs, .somatic-portions, .somatic-additive-chips {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  overflow-x: auto;
  scrollbar-width: thin;
  padding: 2px;
}
.somatic-pinned-strip { scrollbar-width: none; }
.somatic-pinned-strip .somatic-chip, .somatic-portions .somatic-chip, .somatic-additive-chips .somatic-chip {
  flex: 0 0 auto;
  min-height: 32px;
  font-size: 11px;
  white-space: nowrap;
}
.somatic-pinned-strip [aria-pressed="true"], .somatic-portions [aria-pressed="true"] {
  border-color: var(--s-capture-green, var(--s-sage));
  color: var(--s-capture-green, var(--s-sage));
  background: color-mix(in srgb, var(--s-capture-green, var(--s-sage)) 8%, var(--s-bg));
}
.somatic-food-picker {
  display: grid;
  min-width: 0;
  gap: 5px;
  padding: 7px;
  border: 1px solid var(--s-border);
  border-radius: 14px;
  background: var(--s-bg);
}
.somatic-food-tabs { gap: 1px; }
.somatic-food-tabs button {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
  min-height: 34px;
  padding: 3px 7px;
  border: 0;
  border-bottom: 2px solid transparent;
  background: transparent;
  color: var(--s-muted);
  font: 600 11px/1.2 system-ui, sans-serif;
  white-space: nowrap;
  cursor: pointer;
}
.somatic-food-tabs [aria-pressed="true"] { border-color: var(--s-capture-green, var(--s-sage)); color: var(--s-capture-green, var(--s-sage)); }
.somatic-food-list { display: grid; align-content: start; height: 176px; max-height: 190px; overflow-y: auto; padding: 2px; scrollbar-width: thin; }
.somatic-food-list p, .somatic-signals-empty {
  margin: 4px 0;
  padding: 3px 0;
  color: var(--s-muted);
  font-size: 12px;
  line-height: 1.45;
}
.somatic-food-row {
  appearance: none;
  display: grid;
  grid-template-columns: 28px minmax(0, 1fr) auto;
  align-items: center;
  gap: 8px;
  min-height: 46px;
  min-width: 0;
  padding: 4px 6px;
  border: 1.5px solid transparent;
  border-radius: 9px;
  background: transparent;
  color: var(--s-ink);
  text-align: left;
  font-family: inherit;
  cursor: pointer;
}
.somatic-food-row:hover { background: var(--s-surface); }
.somatic-food-row[aria-pressed="true"] {
  border-color: var(--s-capture-green, var(--s-sage));
  background: color-mix(in srgb, var(--s-capture-green, var(--s-sage)) 6%, var(--s-bg));
}
.somatic-food-row[aria-pressed="true"] .somatic-icon-tile { color: var(--s-capture-green, var(--s-sage)); }
.somatic-food-row .somatic-icon-tile, .somatic-frequency-list .somatic-icon-tile { width: 28px; height: 28px; border-radius: 7px; }
.somatic-food-name, .somatic-frequency-copy, .somatic-source-copy { display: grid; gap: 2px; min-width: 0; }
.somatic-food-name strong, .somatic-frequency-copy strong, .somatic-source-copy strong {
  font-size: 12px;
  line-height: 1.25;
  font-weight: 600;
  overflow-wrap: anywhere;
}
.somatic-food-name small, .somatic-source-copy small { color: var(--s-muted); font-size: 10px; line-height: 1.25; }
.somatic-food-density { text-align: right; white-space: nowrap; }
.somatic-food-density small { display: block; color: var(--s-muted); font-size: 9px; }
.somatic-weight-control { display: grid; gap: 4px; }
.somatic-weight-food { display: inline-flex; align-items: center; gap: 5px; color: var(--s-capture-green, var(--s-sage)); font-size: 12px; font-weight: 600; }
.somatic-weight-heading { display: flex; align-items: center; justify-content: space-between; font-size: 12px; font-weight: 600; }
.somatic-weight-heading > span:last-child { display: flex; align-items: center; gap: 6px; color: var(--s-muted); }
.somatic-weight-heading .somatic-input { width: 88px; min-height: 36px; text-align: right; }
.somatic-weight-slider {
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: 26px;
  margin: 0;
  padding: 0;
  background: transparent;
  cursor: pointer;
}
.somatic-weight-slider::-webkit-slider-runnable-track {
  height: 6px;
  border-radius: 99px;
  background: linear-gradient(to right, var(--s-capture-green, var(--s-sage)) var(--weight-pct), var(--s-border) var(--weight-pct));
}
.somatic-weight-slider::-moz-range-track {
  height: 6px;
  border-radius: 99px;
  background: linear-gradient(to right, var(--s-capture-green, var(--s-sage)) var(--weight-pct), var(--s-border) var(--weight-pct));
}
.somatic-weight-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 18px;
  height: 18px;
  margin-top: -6px;
  border: 1px solid var(--s-bg);
  border-radius: 50%;
  background: var(--s-ink);
}
.somatic-weight-slider::-moz-range-thumb { width: 18px; height: 18px; border-radius: 50%; border: 1px solid var(--s-bg); background: var(--s-ink); }
.somatic-live-kcal { animation: somatic-macro-feedback .3s ease-out; }
@keyframes somatic-macro-feedback { from { color: var(--s-capture-green, var(--s-sage)); background: var(--s-limestone); } }
.somatic-visually-hidden { position: absolute; overflow: hidden; clip-path: inset(50%); width: 1px; height: 1px; white-space: nowrap; }

/* Label capture and verification */
.somatic-label-flow, .somatic-label-audit { display: grid; gap: 10px; min-width: 0; }
.somatic-label-header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px; }
.somatic-label-header h3 { margin: 0; }
.somatic-label-header .somatic-scan-mode, .somatic-label-audit .somatic-select { width: auto; max-width: 100%; }
.somatic-label-flow p { margin: 0; }
.somatic-label-dropzone {
  display: grid;
  min-height: 140px;
  gap: 6px;
  justify-items: center;
  align-content: center;
  padding: 10px;
  background: var(--s-bg);
  border: 1px dashed var(--s-muted);
  border-radius: 14px;
}
.somatic-label-webcam { display: block; width: 100%; max-height: 215px; border-radius: 10px; object-fit: contain; }
.somatic-label-dropzone .somatic-inline-options { background: transparent; border: 0; gap: 7px; justify-content: center; }
.somatic-label-thumbnails { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; }
.somatic-label-thumbnails figure, .somatic-label-scanning { margin: 0; position: relative; text-align: center; font-size: 10px; }
.somatic-label-thumbnails img { display: block; width: 84px; height: 62px; border-radius: 8px; object-fit: cover; }
.somatic-label-scanning { overflow: hidden; border-radius: 8px; }
.somatic-label-scanning::after {
  content: '';
  position: absolute;
  inset: 50% 0 auto;
  border-top: 2px solid var(--s-capture-green, var(--s-sage));
  animation: somatic-label-scan 1.2s ease-in-out infinite alternate;
}
@keyframes somatic-label-scan { from { top: 12%; } to { top: 88%; } }
.somatic-scan-steps { display: grid; gap: 5px; margin: 0; padding: 0 10px; list-style: none; font-size: 12px; color: var(--s-muted); }
.somatic-scan-steps [aria-current="step"] { color: var(--s-capture-green, var(--s-sage)); font-weight: 700; }
.somatic-label-name { grid-column: 1 / -1; }
.somatic-category-preview { display: grid; grid-template-columns: 18px minmax(0, 1fr); align-items: center; gap: 5px; }
.somatic-label-fieldset { display: grid; min-width: 0; gap: 8px; margin: 0; padding: 8px; border: 1px solid var(--s-border); border-radius: 12px; }
.somatic-label-fieldset legend, .somatic-label-flow summary { font-size: 12px; font-weight: 600; }
.somatic-label-fieldset small, .somatic-label-dropzone small, .somatic-label-audit small { color: var(--s-muted); font-size: 11px; }
.somatic-label-nutrients { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; }
.somatic-label-nutrients .somatic-input { min-width: 0; padding-inline: 7px; }
.somatic-label-nutrients .somatic-field-label { display: flex; align-items: end; line-height: 1.15; min-height: 2.3em; }
.somatic-input.somatic-ocr-uncertain { border-color: var(--s-rust); }
.somatic-label-actions { display: flex; flex-wrap: wrap; gap: 8px; }
.somatic-label-actions button { flex: 1 1 auto; }
.somatic-nova-pill {
  display: inline-flex;
  border-radius: 999px;
  padding: 4px 8px;
  border: 1px solid var(--nova-color);
  color: var(--s-ink);
  white-space: nowrap;
  font-size: 11px;
  font-weight: 700;
}
[data-nova="0"] { --nova-color: var(--s-muted); }
[data-nova="1"] { --nova-color: var(--s-capture-green, var(--s-sage)); }
[data-nova="2"] { --nova-color: var(--s-nova-blue, #5a7493); }
[data-nova="3"] { --nova-color: var(--s-amber); }
[data-nova="4"] { --nova-color: var(--s-nova-rust, #b8623b); }

/* Signals */
.somatic-signals-layout, .somatic-signals-deck, .somatic-signals-column {
  display: grid;
  align-content: start;
  gap: 14px;
  min-width: 0;
}
.somatic-signals-section, .somatic-sources-inspector { display: grid; gap: 10px; min-width: 0; }
.somatic-signals-section h2, .somatic-signals-section h3 { margin: 0; font-size: 19px; font-weight: 600; }
.somatic-nutrient-matrix { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; }
.somatic-nutrient-tile {
  display: grid;
  gap: 4px;
  min-width: 0;
  min-height: 72px;
  padding: 6px 8px;
  text-align: left;
  font-family: inherit;
  color: var(--s-ink);
  background: var(--s-bg);
  border: 1px solid var(--s-border);
  border-radius: 11px;
  cursor: pointer;
}
.somatic-nutrient-tile[data-low="true"] { border-color: color-mix(in srgb, var(--s-rust) 55%, var(--s-border)); }
.somatic-nutrient-tile[aria-pressed="true"] {
  border-color: var(--s-capture-green, var(--s-sage));
  background: color-mix(in srgb, var(--s-capture-green, var(--s-sage)) 8%, var(--s-bg));
}
.somatic-nutrient-tile strong { font-size: 11px; line-height: 1.2; }
.somatic-nutrient-value { color: var(--s-capture-green, var(--s-sage)); font: 700 14px/1.1 ui-monospace, monospace; }
.somatic-nutrient-tile[data-low="true"] .somatic-nutrient-value { color: var(--s-rust); }
.somatic-nutrient-tile small { color: var(--s-muted); font-size: 9px; }
.somatic-meter { display: block; height: 4px; border-radius: 999px; background: var(--s-border); overflow: hidden; }
.somatic-meter > span { display: block; height: 100%; border-radius: inherit; background: var(--s-capture-green, var(--s-sage)); }
.somatic-sources-inspector { border-top: 1px solid var(--s-border); margin-top: 4px; padding-top: 10px; }
.somatic-source-filters { display: flex; flex-wrap: wrap; gap: 5px; }
.somatic-source-filters .somatic-chip { font-size: 11px; min-height: 32px; }
.somatic-sources-grid { display: grid; gap: 6px; }
.somatic-source-card {
  display: grid;
  grid-template-columns: 32px minmax(0, 1fr) auto;
  align-items: start;
  gap: 7px;
  padding: 7px;
  border: 1px solid var(--s-border);
  border-radius: 10px;
  background: var(--s-bg);
}
.somatic-source-card .somatic-icon-tile { width: 32px; height: 32px; }
.somatic-source-benefits { display: flex; flex-wrap: wrap; gap: 3px; font-size: 10px; line-height: 1.25; }
.somatic-source-benefits span { color: var(--s-capture-green, var(--s-sage)); background: var(--s-limestone); padding: 2px 4px; border-radius: 4px; }
.somatic-frequency-list { display: grid; gap: 7px; padding: 0; margin: 0; list-style: none; }
.somatic-frequency-list li { display: grid; grid-template-columns: 28px minmax(0, 1fr) auto; gap: 7px; align-items: center; }
.somatic-frequency-copy { gap: 5px; }
.somatic-nova-heading, .somatic-ledger-group small { color: var(--s-muted); font-size: 11px; }
.somatic-nova-bar { display: flex; overflow: hidden; height: 9px; border-radius: 999px; background: var(--s-border); }
.somatic-nova-bar > span { flex-basis: 0; background: var(--nova-color); }
.somatic-nova-legend { display: flex; flex-wrap: wrap; gap: 5px 10px; color: var(--s-muted); font-size: 10px; }
.somatic-nova-legend span { display: inline-flex; align-items: center; gap: 4px; }
.somatic-nova-legend i { width: 8px; height: 8px; border-radius: 50%; background: var(--nova-color); }
.somatic-ledger-group { display: grid; gap: 3px; min-width: 0; }
.somatic-ledger-source { margin: 0; padding: 7px; border-radius: 8px; background: var(--s-bg); font-size: 12px; }
.somatic-history-toggle { align-self: flex-start; }
@media (min-width: 640px) { .somatic-sources-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (min-width: 768px) {
  .somatic-nutrient-matrix { grid-template-columns: repeat(6, minmax(0, 1fr)); }
  .somatic-signals-deck { grid-template-columns: repeat(2, minmax(0, 1fr)); align-items: start; }
}
@media (prefers-reduced-motion: reduce) {
  .somatic-live-kcal, .somatic-label-scanning::after { animation: none; }
}

.somatic-container { max-width: 860px; }
.somatic-header { flex-direction: row; align-items: center; justify-content: space-between; border-bottom: 1px solid var(--s-border); padding: 6px 0 12px; }
.somatic-brand { display: flex; align-items: center; gap: 8px; font-size: 19px; font-weight: 650; letter-spacing: -.03em; }
.somatic-brand svg { color: var(--s-sage); }
.somatic-page-heading { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; margin: 18px 0 14px; }
.somatic-page-heading h1 { margin: 0; font: 500 clamp(31px, 6vw, 46px)/1.1 Georgia, serif; letter-spacing: -.045em; }
.somatic-day-picker { display: flex; align-items: center; border: 1px solid var(--s-border); border-radius: 30px; gap: 2px; font-size: 12px; font-weight: 600; }
.somatic-day-picker button { background: transparent; color: var(--s-ink); border: 0; width: 40px; height: 44px; display: grid; place-items: center; }
.somatic-day-picker button:disabled { opacity: .3; }
.somatic-diary { display: grid; gap: 18px; align-content: start; }
.somatic-diary h2 { font-size: 17px; font-weight: 650; letter-spacing: -.025em; margin: 0 0 10px; }
.somatic-intake { padding: clamp(17px, 3vw, 28px); background: #294536; color: #fffdf2; border-radius: 20px; }
.somatic-intake-head, .somatic-stat-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.somatic-intake-head h2 { margin: 0; }
.somatic-intake-head button { background: transparent; border: none; color: #e2ecda; font: inherit; font-size: 13px; padding: 6px 0 6px 6px; min-height: 36px; }
.somatic-energy { margin: 8px 0; font-variant-numeric: tabular-nums; color: #e2ecda; }
.somatic-energy strong { font: 500 clamp(46px, 8vw, 70px)/1.05 Georgia, serif; letter-spacing: -.04em; color: #fffdf2; }
.somatic-intake progress { display: block; width: 100%; height: 6px; appearance: none; border: 0; border-radius: 8px; background: #55705c; color: #c8dda6; overflow: hidden; }
.somatic-intake progress::-webkit-progress-bar { background: #55705c; }
.somatic-intake progress::-webkit-progress-value { background: #c8dda6; transition: width 240ms ease-out; }
.somatic-intake progress::-moz-progress-bar { background: #c8dda6; }
.somatic-stat-row { margin-top: 16px; }
.somatic-stat-row > div { flex: 1; display: grid; gap: 2px; border-left: 1px solid #627968; padding-left: 12px; }
.somatic-stat-row > div:first-child { border: 0; padding: 0; }
.somatic-stat-row span { color: #d3ddce; font-size: 12px; }
.somatic-stat-row strong { font-size: 18px; }
.somatic-action-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
.somatic-action-grid button, .somatic-next-meal { display: flex; align-items: center; gap: 10px; padding: 12px 14px; background: var(--s-surface); border: 1px solid var(--s-border); border-radius: 14px; color: var(--s-ink); font: inherit; font-weight: 600; min-height: 54px; text-align: left; }
.somatic-action-grid svg, .somatic-next-meal > svg, .somatic-journal article > svg { color: var(--s-capture-green); flex-shrink: 0; }
.somatic-next-meal { width: 100%; margin-bottom: 6px; }
.somatic-next-meal span { flex: 1; }
.somatic-next-meal small, .somatic-journal small { display: block; font-size: 12px; color: var(--s-muted); font-weight: 450; margin: 3px 0; }
.somatic-next-meal strong { font-weight: 600; font-size: 14px; }
.somatic-journal h2 span { color: var(--s-muted); font-size: 14px; font-weight: 450; }
.somatic-journal article { display: flex; align-items: center; gap: 10px; border-top: 1px solid var(--s-border); padding: 10px 0; }
.somatic-journal article div { flex: 1; min-width: 0; overflow-wrap: anywhere; }
.somatic-journal article strong { font-size: 14px; }
.somatic-journal p, .somatic-map-panel > p, .somatic-help { font-size: 14px; line-height: 1.5; color: var(--s-muted); }
.somatic-map-panel { max-width: 540px; margin-inline: auto; }
.somatic-section-tabs, .somatic-section-actions { display: flex; gap: 6px; margin-bottom: 12px; }
.somatic-section-tabs { padding: 3px; border: 1px solid var(--s-border); border-radius: 13px; background: var(--s-surface); }
.somatic-section-tabs button { flex: 1; border-radius: 10px; background: transparent; color: var(--s-ink); border: 0; font: inherit; font-size: 14px; font-weight: 550; min-height: 44px; padding: 4px; }
.somatic-section-tabs button[aria-pressed=true], .somatic-desktop-nav [aria-current=page] { background: var(--s-sage); color: white; }
.somatic-photo-thumb { border: 0; border-radius: 8px; overflow: hidden; padding: 0; }
.somatic-photo-thumb img { display: block; object-fit: cover; }
.somatic-photo-step { padding: 12px 6px; text-align: center; display: grid; justify-items: center; gap: 12px; }
.somatic-photo-step h3, .somatic-photo-step p { margin: 0; }
.somatic-photo-step p { font-size: 14px; color: var(--s-muted); }
.somatic-photo-step img { width: 100%; max-height: 180px; object-fit: contain; }
.somatic-photo-step label { width: 100%; }
.somatic-root :focus-visible, .somatic-portal-root :focus-visible { outline: 3px solid var(--s-capture-green); outline-offset: 2px; }
.somatic-photo-step label:focus-within { outline: 2px solid var(--s-capture-green); }
.somatic-progress-group { border: 1px solid var(--s-border); background: var(--s-surface); border-radius: 15px; padding: 0 14px; margin-bottom: 10px; }
.somatic-progress-group summary { font-weight: 600; font-size: 15px; cursor: pointer; padding: 16px 0; }
.somatic-progress-group[open] { padding-bottom: 12px; }
.somatic-progress-group > div { margin-block: 8px; }
.somatic-toast {
  position: fixed;
  left: 12px;
  right: 12px;
  bottom: calc(70px + env(safe-area-inset-bottom, 0px));
  z-index: 60;
  max-width: 440px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 12px 14px;
  border-radius: 16px;
  border: 1px solid rgba(255, 255, 255, 0.18);
  box-shadow: 0 14px 32px rgba(0, 0, 0, 0.32);
  color: #ffffff;
}
.somatic-toast-sage { background: #233b2d; }
.somatic-toast-amber { background: #5c3412; }
.somatic-toast-rust { background: #61231b; }
.somatic-toast-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  flex: 1;
}
.somatic-toast-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 700;
  line-height: 1.25;
}
.somatic-toast-detail {
  font-size: 11px;
  opacity: 0.9;
  line-height: 1.3;
  overflow-wrap: anywhere;
}
.somatic-toast-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}
.somatic-toast-btn {
  min-height: 34px;
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.28);
  background: rgba(255, 255, 255, 0.14);
  color: #ffffff;
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
}
.somatic-toast-btn:hover {
  background: rgba(255, 255, 255, 0.24);
}
@media (min-width: 768px) {
  .somatic-toast {
    left: auto;
    right: 24px;
    bottom: 24px;
    width: min(410px, calc(100vw - 48px));
    margin: 0;
  }
}
.somatic-root button, .somatic-portal-root button { cursor: pointer; }
@media (min-width: 700px) { .somatic-action-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
@media (prefers-reduced-motion: no-preference) {
  .somatic-enter, .somatic-toast, .somatic-journal article, .somatic-modal-sheet { animation: somatic-stage-fadein 160ms ease-out; }
  .somatic-action-grid button:active { transform: translateY(1px); }
}
@media (prefers-reduced-motion: reduce) {
  .somatic-root *, .somatic-portal-root *, .somatic-root *::after, .somatic-portal-root *::after { animation: none !important; transition: none !important; }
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
    "--s-rust": "#b85040",
    "--s-capture-green": "#a3b49a",
    "--s-limestone": "#303830",
    "--s-nova-blue": "#819bb6",
    "--s-nova-rust": "#cc7c60"
  } : {
    colorScheme: "light",
    "--s-bg": "#f7f6f2",
    "--s-surface": "#efeee8",
    "--s-border": "#dedcd3",
    "--s-ink": "#222622",
    "--s-muted": "#656b63",
    "--s-sage": "#4b6344",
    "--s-amber": "#c46c27",
    "--s-rust": "#a34435",
    "--s-capture-green": "#506344",
    "--s-limestone": "#eeede7",
    "--s-nova-blue": "#5a7493",
    "--s-nova-rust": "#b8623b"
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
import { jsx as jsx3, jsxs as jsxs3 } from "react/jsx-runtime";
function SomaticFigureSvg({
  weightKg,
  waistCm,
  heightCm,
  neckCm,
  goalWaistCm,
  targetWeightKg,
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
  }
}) {
  const [angleIdx, setAngleIdx] = useState(0);
  const [hasRotated, setHasRotated] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [styleMode, setStyleMode] = useState("silhouette");
  const [showGhost, setShowGhost] = useState(false);
  const [showVat, setShowVat] = useState(false);
  const [showUnworkedGaps, setShowUnworkedGaps] = useState(false);
  const [selectedMuscle, setSelectedMuscle] = useState(null);
  const [projWeek, setProjWeek] = useState(0);
  const dragStartXRef = useRef(null);
  const dragStartYRef = useRef(null);
  const lastStepXRef = useRef(0);
  const wasDraggedRef = useRef(false);
  const angle = TURNTABLE_ANGLES[angleIdx];
  const effectiveWaist = Number((waistCm - Math.max(0, waistCm - goalWaistCm) * (projWeek / 24)).toFixed(1));
  const effectiveWeight = Number((weightKg - Math.max(0, weightKg - targetWeightKg) * (projWeek / 24)).toFixed(1));
  const bodyFat = 495 / (1.0324 - 0.19077 * Math.log10(Math.max(1, effectiveWaist - neckCm)) + 0.15456 * Math.log10(heightCm)) - 450;
  const effectiveBf = projWeek === 0 ? navyBfPct : Number(Math.max(4, Math.min(55, bodyFat)).toFixed(1));
  const rotate = (steps) => {
    const count = TURNTABLE_ANGLES.length;
    setAngleIdx((previous) => ((previous + steps) % count + count) % count);
    setHasRotated(true);
  };
  const selectedState = selectedMuscle ? muscleStatus[selectedMuscle] ?? "neutral" : null;
  const onPointerDown = (e) => {
    dragStartXRef.current = e.clientX;
    dragStartYRef.current = e.clientY;
    lastStepXRef.current = e.clientX;
    wasDraggedRef.current = false;
  };
  const onPointerMove = (e) => {
    if (dragStartXRef.current === null || dragStartYRef.current === null) return;
    const totalDx = e.clientX - dragStartXRef.current;
    const totalDy = e.clientY - dragStartYRef.current;
    if (!wasDraggedRef.current) {
      if (Math.abs(totalDx) <= 8 || Math.abs(totalDx) < Math.abs(totalDy)) return;
      wasDraggedRef.current = true;
      setIsDragging(true);
      try {
        e.currentTarget.setPointerCapture(e.pointerId);
      } catch {
      }
    }
    const stepDx = e.clientX - lastStepXRef.current;
    const stepPx = 32;
    if (Math.abs(stepDx) >= stepPx) {
      const steps = Math.trunc(stepDx / stepPx);
      lastStepXRef.current += steps * stepPx;
      rotate(steps);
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
          "aria-pressed": showGhost,
          onClick: () => setShowGhost(!showGhost),
          className: `somatic-seg-btn ${showGhost ? "somatic-seg-btn-active" : ""}`,
          children: "Goal"
        }
      ),
      /* @__PURE__ */ jsx3(
        "button",
        {
          type: "button",
          "aria-pressed": showVat,
          onClick: () => setShowVat(!showVat),
          className: "somatic-seg-btn",
          style: showVat ? { borderColor: "#c46c27", background: "rgba(196, 108, 39, 0.14)", color: "#c46c27" } : void 0,
          children: "Waist"
        }
      ),
      /* @__PURE__ */ jsx3(
        "button",
        {
          type: "button",
          "aria-pressed": showUnworkedGaps,
          onClick: () => setShowUnworkedGaps(!showUnworkedGaps),
          className: "somatic-seg-btn",
          style: showUnworkedGaps ? { borderColor: "#d97706", background: "rgba(217, 119, 6, 0.14)", color: "#d97706" } : void 0,
          children: "Untrained"
        }
      )
    ] }),
    /* @__PURE__ */ jsx3(
      "div",
      {
        onPointerDown,
        onPointerMove,
        onPointerUp: onPointerEnd,
        onPointerCancel: onPointerEnd,
        onPointerLeave: (event) => {
          if (!isDragging) onPointerEnd(event);
        },
        onClickCapture: (event) => {
          if (event.detail > 0 && wasDraggedRef.current) event.stopPropagation();
        },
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
            goalAnthropometrics: { weightKg: targetWeightKg, waistCm: goalWaistCm, chestCm, hipCm },
            showGoalGhost: showGhost,
            showUnworkedGaps,
            showVatFocus: showVat,
            muscleStatus,
            selectedMuscle,
            onSelectMuscle: (zone) => {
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
      /* @__PURE__ */ jsxs3("div", { className: "somatic-row-between", style: { gap: 8 }, children: [
        /* @__PURE__ */ jsx3("button", { type: "button", className: "somatic-chip", "aria-label": "Rotate left", onClick: () => rotate(-1), children: "\u2039" }),
        /* @__PURE__ */ jsxs3("span", { "aria-live": "polite", className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: [
          ANGLE_LABELS[angle],
          " ",
          !hasRotated ? "\xB7 Drag to rotate" : ""
        ] }),
        /* @__PURE__ */ jsx3("button", { type: "button", className: "somatic-chip", "aria-label": "Rotate right", onClick: () => rotate(1), children: "\u203A" })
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
          /* @__PURE__ */ jsx3("span", { children: selectedState === "worked_today" ? "Training logged" : selectedState === "worked_week" ? "Worked This Week" : selectedState === "unworked" ? "No training logged in 7 days" : "Baseline" })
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
        /* @__PURE__ */ jsx3("div", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 700 }, children: (effectiveWaist / heightCm).toFixed(3) })
      ] }),
      /* @__PURE__ */ jsxs3("div", { style: { textAlign: "center", padding: "5px 4px", borderRadius: 10, background: "var(--s-bg)", border: "1px solid var(--s-border)" }, children: [
        /* @__PURE__ */ jsx3("div", { style: { fontSize: 9, color: "var(--s-muted)", textTransform: "uppercase" }, children: "Est. BF" }),
        /* @__PURE__ */ jsxs3("div", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 700 }, children: [
          "~",
          effectiveBf,
          "%"
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsx3("p", { className: "somatic-help", children: "Slide to compare your starting size with your goal. The intermediate sizes are illustrations." }),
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
            /* @__PURE__ */ jsx3("span", { children: "Start" }),
            /* @__PURE__ */ jsx3("span", { style: { color: "var(--s-sage)", fontWeight: 600 }, children: projWeek === 0 ? "Current" : `Goal preview \xB7 week ${projWeek}` }),
            /* @__PURE__ */ jsx3("span", { children: "Goal" })
          ]
        }
      ),
      /* @__PURE__ */ jsx3(
        "input",
        {
          "aria-label": "Illustrative goal preview, weeks",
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
import { useEffect as useEffect3, useMemo as useMemo2, useRef as useRef4, useState as useState3 } from "react";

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
    iconKey: "potato",
    pickerName: "Oven-Baked Baby Potatoes",
    badge: "Skin-on \xB7 190\xB0C",
    name: "Oven-Baked Baby Potatoes (190\xB0C, Skin-On)",
    category: "grains_tubers",
    default_grams: 250,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 112,
    protein_g: 2.6,
    carbs_g: 25,
    fat_g: 0.1,
    sfa_g: 0.03,
    fiber_g: 2.5,
    soluble_fiber_g: 0.9,
    epa_dha_mg: 0,
    magnesium_mg: 28,
    potassium_mg: 535,
    iron_mg: 0.9,
    zinc_mg: 0.36,
    folate_mcg: 18,
    vitamin_b12_mcg: 0,
    choline_mg: 14,
    vitamin_c_mg: 14,
    vitamin_d_mcg: 0,
    calcium_mg: 13,
    selenium_mcg: 0.5
  },
  {
    id: "quinoa_cooked",
    iconKey: "quinoa",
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
    sfa_g: 0.23,
    fiber_g: 2.8,
    soluble_fiber_g: 0.8,
    epa_dha_mg: 0,
    magnesium_mg: 64,
    potassium_mg: 172,
    iron_mg: 1.49,
    zinc_mg: 1.09,
    folate_mcg: 42,
    vitamin_b12_mcg: 0,
    choline_mg: 2.3,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 17,
    selenium_mcg: 2.8
  },
  {
    id: "quinoa_dry",
    iconKey: "quinoa",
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
    sfa_g: 0.71,
    fiber_g: 7,
    soluble_fiber_g: 1.5,
    epa_dha_mg: 0,
    magnesium_mg: 197,
    potassium_mg: 563,
    iron_mg: 4.57,
    zinc_mg: 3.1,
    folate_mcg: 184,
    vitamin_b12_mcg: 0,
    choline_mg: 70.2,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 47,
    selenium_mcg: 8.5
  },
  {
    id: "steel_cut_oats_cooked",
    iconKey: "oats",
    name: "Steel-Cut Oats, Cooked (Water)",
    category: "grains_tubers",
    default_grams: 240,
    supports_cooked_dry: true,
    dry_multiplier: 5.34,
    pair_id: "steel_cut_oats_dry",
    kcal: 71,
    protein_g: 2.5,
    carbs_g: 12,
    fat_g: 1.5,
    sfa_g: 0.27,
    fiber_g: 1.7,
    soluble_fiber_g: 0.85,
    epa_dha_mg: 0,
    magnesium_mg: 27,
    potassium_mg: 70,
    iron_mg: 0.9,
    zinc_mg: 0.6,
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
    iconKey: "oats",
    name: "Steel-Cut Oats, Dry",
    category: "grains_tubers",
    default_grams: 80,
    supports_cooked_dry: true,
    dry_multiplier: 5.34,
    pair_id: "steel_cut_oats_cooked",
    kcal: 379,
    protein_g: 13.2,
    carbs_g: 67.7,
    fat_g: 6.5,
    sfa_g: 1.11,
    fiber_g: 10.1,
    soluble_fiber_g: 5,
    epa_dha_mg: 0,
    magnesium_mg: 138,
    potassium_mg: 362,
    iron_mg: 4.25,
    zinc_mg: 3.64,
    folate_mcg: 32,
    vitamin_b12_mcg: 0,
    choline_mg: 32,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 52,
    selenium_mcg: 28.9
  },
  {
    id: "brown_rice_cooked",
    iconKey: "rice_bowl",
    name: "Brown Rice, Cooked",
    category: "grains_tubers",
    default_grams: 195,
    supports_cooked_dry: true,
    dry_multiplier: 3.28,
    pair_id: "brown_rice_dry",
    kcal: 112,
    protein_g: 2.3,
    carbs_g: 23.5,
    fat_g: 0.8,
    sfa_g: 0.18,
    fiber_g: 1.8,
    soluble_fiber_g: 0.4,
    epa_dha_mg: 0,
    magnesium_mg: 43,
    potassium_mg: 79,
    iron_mg: 0.56,
    zinc_mg: 0.62,
    folate_mcg: 4,
    vitamin_b12_mcg: 0,
    choline_mg: 9.2,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 10,
    selenium_mcg: 9.8
  },
  {
    id: "brown_rice_dry",
    iconKey: "rice_bowl",
    name: "Brown Rice, Dry",
    category: "grains_tubers",
    default_grams: 65,
    supports_cooked_dry: true,
    dry_multiplier: 3.28,
    pair_id: "brown_rice_cooked",
    kcal: 367,
    protein_g: 7.5,
    carbs_g: 76.2,
    fat_g: 3.2,
    sfa_g: 0.64,
    fiber_g: 3.6,
    soluble_fiber_g: 0.8,
    epa_dha_mg: 0,
    magnesium_mg: 116,
    potassium_mg: 250,
    iron_mg: 1.29,
    zinc_mg: 2.13,
    folate_mcg: 23,
    vitamin_b12_mcg: 0,
    choline_mg: 24,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 9,
    selenium_mcg: 23.4
  },
  {
    id: "salmon_wild_cooked",
    iconKey: "fish",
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
    choline_mg: 90.6,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 13.1,
    calcium_mg: 15,
    selenium_mcg: 46.8
  },
  {
    id: "chicken_breast_grilled",
    iconKey: "chicken",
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
    epa_dha_mg: 15,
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
    iconKey: "fish",
    name: "Atlantic Cod, Baked",
    category: "proteins",
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 105,
    protein_g: 22.8,
    carbs_g: 0,
    fat_g: 0.9,
    sfa_g: 0.17,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 200,
    magnesium_mg: 42,
    potassium_mg: 244,
    iron_mg: 0.49,
    zinc_mg: 0.58,
    folate_mcg: 8,
    vitamin_b12_mcg: 1.05,
    choline_mg: 83.6,
    vitamin_c_mg: 1,
    vitamin_d_mcg: 1.1,
    calcium_mg: 14,
    selenium_mcg: 37.6
  },
  {
    id: "eggs_whole_cooked",
    iconKey: "egg",
    pickerName: "Whole Eggs",
    badge: "Boiled / poached",
    portions: [{ label: "1 egg", value: 60 }, { label: "2 eggs", value: 120 }],
    name: "Whole Eggs, Boiled/Poached",
    category: "proteins",
    default_grams: 120,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 143,
    protein_g: 12.6,
    carbs_g: 0.7,
    fat_g: 9.5,
    sfa_g: 3.1,
    fiber_g: 0,
    soluble_fiber_g: 0,
    epa_dha_mg: 37,
    magnesium_mg: 12,
    potassium_mg: 138,
    iron_mg: 1.75,
    zinc_mg: 1.29,
    folate_mcg: 47,
    vitamin_b12_mcg: 0.89,
    choline_mg: 294,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 2.2,
    calcium_mg: 56,
    selenium_mcg: 30.8
  },
  {
    id: "egg_whites_cooked",
    iconKey: "egg",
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
    iconKey: "yogurt",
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
    iconKey: "cheese",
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
    iconKey: "hummus",
    pickerName: "Chef Select Hummus Cl\xE1sico",
    badge: "Lidl",
    portions: [{ label: "2 tbsp", value: 30 }],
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
    soluble_fiber_g: 1.9,
    epa_dha_mg: 0,
    magnesium_mg: 62,
    potassium_mg: 230,
    iron_mg: 2,
    zinc_mg: 1.6,
    folate_mcg: 72,
    vitamin_b12_mcg: 0,
    choline_mg: 38,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 45,
    selenium_mcg: 3.5
  },
  {
    id: "milbona_skyr_natural",
    iconKey: "yogurt",
    pickerName: "Milbona Skyr Natural",
    badge: "Lidl \xB7 150g pot",
    portions: [{ label: "1 pot", value: 150 }],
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
    potassium_mg: 150,
    iron_mg: 0.1,
    zinc_mg: 0.5,
    folate_mcg: 8,
    vitamin_b12_mcg: 0.7,
    choline_mg: 16,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 110,
    selenium_mcg: 3
  },
  {
    id: "wellmix_clear_whey_peach",
    iconKey: "whey",
    pickerName: "WellMix Clear Whey Ice Tea Peach",
    badge: "30g scoop",
    portions: [{ label: "1 scoop", value: 30 }],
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
    magnesium_mg: 45,
    potassium_mg: 320,
    iron_mg: 0.5,
    zinc_mg: 0.9,
    folate_mcg: 8,
    vitamin_b12_mcg: 1.2,
    choline_mg: 55,
    vitamin_c_mg: 0,
    vitamin_d_mcg: 0,
    calcium_mg: 380,
    selenium_mcg: 24
  },
  {
    id: "altapharma_omega3_algenoel",
    iconKey: "omega_oil",
    pickerName: "Altapharma Omega-3 Algen\xF6l 500",
    portions: [{ label: "1 cap", value: 0.67 }, { label: "2 caps", value: 1.34 }],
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
    iconKey: "chickpeas",
    name: "Black Beans, Cooked",
    category: "legumes_dips",
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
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
    iconKey: "lentils",
    name: "Lentils, Cooked",
    category: "legumes_dips",
    default_grams: 180,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 116,
    protein_g: 9,
    carbs_g: 20.1,
    fat_g: 0.4,
    sfa_g: 0.05,
    fiber_g: 7.9,
    soluble_fiber_g: 1.6,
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
    iconKey: "chickpeas",
    name: "Chickpeas (Garbanzos), Cooked",
    category: "legumes_dips",
    default_grams: 160,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 164,
    protein_g: 8.9,
    carbs_g: 27.4,
    fat_g: 2.6,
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
    iconKey: "tomato",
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
    selenium_mcg: 0.1
  },
  {
    id: "broccoli_steamed",
    iconKey: "broccoli",
    name: "Broccoli, Steamed",
    category: "vegetables",
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 35,
    protein_g: 2.4,
    carbs_g: 7.2,
    fat_g: 0.4,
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
    iconKey: "broccoli",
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
    iconKey: "spinach",
    name: "Spinach, Steamed",
    category: "vegetables",
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 23,
    protein_g: 3,
    carbs_g: 3.8,
    fat_g: 0.3,
    sfa_g: 0.04,
    fiber_g: 2.4,
    soluble_fiber_g: 0.6,
    epa_dha_mg: 0,
    magnesium_mg: 87,
    potassium_mg: 466,
    iron_mg: 3.57,
    zinc_mg: 0.76,
    folate_mcg: 146,
    vitamin_b12_mcg: 0,
    choline_mg: 22,
    vitamin_c_mg: 9.8,
    vitamin_d_mcg: 0,
    calcium_mg: 136,
    selenium_mcg: 1.5
  },
  {
    id: "avocado_raw",
    iconKey: "avocado",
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
    iconKey: "olive_oil",
    pickerName: "Extra-Virgin Olive Oil",
    badge: "Spain",
    portions: [{ label: "1 tbsp", value: 14 }],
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
    iconKey: "nuts",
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
    iconKey: "seeds",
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
    iconKey: "whey",
    portions: [{ label: "1 scoop", value: 30 }],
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
    iconKey: "omega_oil",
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
    iconKey: "fish",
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
    iconKey: "fish",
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
    iconKey: "seeds",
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
    iconKey: "seeds",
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
    iconKey: "pepper",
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
    iconKey: "nuts",
    pickerName: "Brazil Nuts",
    portions: [{ label: "2 nuts", value: 10 }],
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
    iconKey: "yogurt",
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
    iconKey: "cheese",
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
    iconKey: "nuts",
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
    iconKey: "omega_oil",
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
var CATALOG_CATEGORIES = {
  carb: "grains_tubers",
  protein: "proteins",
  legume: "legumes_dips",
  veg: "vegetables",
  fat: "fats_seeds",
  supplement: "supplements"
};
function buildFoodDatabase(customFoods = []) {
  const foods = new Map(FOOD_DATABASE.map((food) => [food.id, food]));
  for (const food of customFoods) {
    const previous = foods.get(food.id);
    const stock = Boolean(previous && food.source === "catalog" && !food.label_override);
    const provenance = [food.brand, food.default_store].filter((item, i, values) => item && values.indexOf(item) === i).join(" \xB7 ");
    const m = food.micronutrients_per_100g ?? {};
    foods.set(food.id, {
      id: food.id,
      name: food.name,
      category: CATALOG_CATEGORIES[food.category] ?? "proteins",
      iconKey: previous?.iconKey ?? "label_scan",
      badge: stock ? previous?.badge : provenance || "Saved label",
      pickerName: stock ? previous?.pickerName : void 0,
      default_grams: stock && previous ? previous.default_grams : food.default_pack_grams,
      portions: stock ? previous?.portions : [{ label: "1 pack / serving", value: food.default_pack_grams }],
      supports_cooked_dry: previous?.supports_cooked_dry ?? false,
      dry_multiplier: previous?.dry_multiplier ?? 1,
      pair_id: previous?.pair_id,
      kcal: food.kcal_per_100g,
      protein_g: food.protein_per_100g,
      carbs_g: food.carbs_per_100g,
      fat_g: food.fat_per_100g,
      sfa_g: food.sfa_per_100g,
      fiber_g: food.fiber_per_100g,
      soluble_fiber_g: food.soluble_fiber_per_100g,
      epa_dha_mg: food.epa_dha_mg_per_100g,
      magnesium_mg: m.magnesium_mg ?? 0,
      potassium_mg: m.potassium_mg ?? 0,
      iron_mg: m.iron_mg ?? 0,
      zinc_mg: m.zinc_mg ?? 0,
      folate_mcg: m.folate_mcg ?? 0,
      vitamin_b12_mcg: m.vitamin_b12_mcg ?? 0,
      choline_mg: m.choline_mg ?? 0,
      vitamin_c_mg: m.vitamin_c_mg ?? 0,
      vitamin_d_mcg: m.vitamin_d_mcg ?? 0,
      calcium_mg: m.calcium_mg ?? 0,
      selenium_mcg: m.selenium_mcg ?? 0
    });
  }
  return [...foods.values()];
}

// src/mealPhoto.ts
async function prepareMealPhoto(file) {
  if (file.size > 40 * 1024 * 1024) throw new Error("Choose a photo smaller than 40 MB.");
  const url = URL.createObjectURL(file);
  try {
    const img = new Image();
    img.src = url;
    await img.decode();
    const scale = Math.min(1, 1500 / Math.max(img.naturalWidth, img.naturalHeight));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(img.naturalWidth * scale));
    canvas.height = Math.max(1, Math.round(img.naturalHeight * scale));
    const context = canvas.getContext("2d");
    if (!context) throw new Error();
    context.fillStyle = "#fff";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(img, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL("image/jpeg", 0.8);
  } catch {
    throw new Error("This photo could not be opened. Try a JPEG or PNG, or choose foods manually.");
  } finally {
    URL.revokeObjectURL(url);
  }
}

// src/components/SomaticModal.tsx
import { useEffect, useId as useId2, useRef as useRef2 } from "react";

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
function foodGlyph(key, focal, detail = "") {
  return function FoodGlyph({ size = 20, className }) {
    return /* @__PURE__ */ jsxs4("svg", { ...base(size), strokeWidth: "1.6", "aria-hidden": "true", className, "data-food-icon": key, children: [
      /* @__PURE__ */ jsx4("path", { d: focal, fill: "var(--s-rust, #b8623b)", fillOpacity: ".14" }),
      detail && /* @__PURE__ */ jsx4("path", { d: detail })
    ] });
  };
}
var MealEggsIcon = foodGlyph("meal_eggs", "M5 7c2-1 2-4 6-4 4 0 4 4 6 6 3 3 1 8-3 9-2 0-3-1-6 0-5 1-7-3-6-6 0-2 1-4 3-5Z", "M13 10a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0ZM21 13c2 4 0 7-5 8");
var MealBowlIcon = foodGlyph("meal_bowl", "M3 10h18c-.5 5-3.5 8-9 8s-8.5-3-9-8Z", "M8 21h8m-7 0 1-3m5 3-1-3m1-8 5-7M6 7h.01M9 5h.01M12 7h.01");
var MealPlateIcon = foodGlyph("meal_plate", "M22 12a8 8 0 1 1-16 0 8 8 0 0 1 16 0Z", "M8 12h12m-6 0v6M2 5v5q0 2 2 2v7M4 5v5");
var MealShakerIcon = foodGlyph("meal_shaker", "M6 8h12l-1.5 11a2 2 0 0 1-2 2h-5a2 2 0 0 1-2-2L6 8Z", "M7 8V5h10v3m-6-3V3h5l1 2m-3 7h3m-4 4h3");
var MealCustomIcon = foodGlyph("meal_custom", "M4 17a8 8 0 0 1 16 0H4Z", "M2 20h20M12 3v4m-2-2h4");
var CatTubersIcon = foodGlyph("cat_tubers", "M12 8q-4-3 0-6 4 3 0 6ZM12 13Q5 13 5 7q6 0 7 6Zm0 4q0-6 7-7-1 7-7 7Z", "M12 8v13");
var CatProteinsIcon = foodGlyph("cat_proteins", "M4 8c4-2 5-6 10-5 4 1 8 5 7 10-1 4-4 7-9 7S2 17 2 13c0-2 1-4 2-5Z", "M7 12c3-1 4-5 7-4 3 1 4 3 3 5");
var CatLegumesIcon = foodGlyph("cat_legumes", "M3 17C5 7 10 4 20 4c1 8-5 16-14 16l-3-3Z", "M7 15h.01m4-4h.01m4-3h.01M3 17l2-1");
var CatVegIcon = foodGlyph("cat_veg", "M12 15Q3 14 4 6q8 0 8 9Zm1-3Q12 4 20 3q1 7-7 9Z", "M8 20q4-1 5-8M7 9l5 6");
var CatFatsIcon = foodGlyph("cat_fats", "M12 2C9 7 5 10 5 15a7 7 0 0 0 14 0c0-5-4-8-7-13Z", "M8 15q0 3 3 3");
var CatSuppsIcon = foodGlyph("cat_supps", "M5 11 11 5a5.7 5.7 0 0 1 8 8l-6 6a5.7 5.7 0 0 1-8-8Z", "m8 8 8 8M13 7q2-2 4 0");
var itemGlyphs = {
  potato: foodGlyph("potato", "M4 15c-2-5 2-8 5-9 5-2 10-2 12 2 3 6-3 10-8 11-4 1-8-1-9-4Z", "M7 12h.01m3 4h.01m2-7h.01m4 4h.01m2-5h.01"),
  rice_bowl: foodGlyph("rice_bowl", "M3 11h18q-1 7-9 7t-9-7Z", "M7 21h10M5 11q0-3 4-3 2-4 5-1 4-1 5 4M9 3v1m5-2v2"),
  oats: foodGlyph("oats", "M6 14q-5 0-4-5 5-1 7 3Zm6-3q-3-4 0-7 5 1 4 6Zm5 4q0-5 5-5 1 5-4 7ZM9 20q-4-2-2-6 5 0 6 4Z", "m5 11 2 1m6-5 1 2m5 5 1-1m-11 3 2 2"),
  quinoa: foodGlyph("quinoa", "M9 8a2 2 0 1 0-4 0 2 2 0 0 0 4 0Zm5-4a2 2 0 1 0-4 0 2 2 0 0 0 4 0Zm5 4a2 2 0 1 0-4 0 2 2 0 0 0 4 0Z", "M12 6v15m-5-8 5 4 5-4M5 12h.01m14 0h.01"),
  chicken: foodGlyph("chicken", "M8 12c-1-5 2-9 7-9a6 6 0 0 1 6 6c0 4-5 7-9 6l-4-3Z", "m8 12-3 3a2 2 0 1 0-2 3 2 2 0 1 0 3 2l6-5m5-8q2 0 2 2"),
  fish: foodGlyph("fish", "M3 12q6-9 13-2l5-3v10l-5-3Q9 21 3 12Z", "M7 12h.01m3-4q3 4 0 8"),
  egg: foodGlyph("egg", "M18 14a6 6 0 0 1-12 0c0-4 3-10 6-10s6 6 6 10Z", "M14 14a2 2 0 1 0-4 0 2 2 0 0 0 4 0Z"),
  yogurt: foodGlyph("yogurt", "M5 8h14l-2 12H7L5 8Z", "M4 8V5h16v3m-11 7q3-3 6 0"),
  cheese: foodGlyph("cheese", "M3 12 15 5l6 7v7H3v-7Z", "M3 12h18m-12 4h.01m6-1h.01m-2-6h.01"),
  hummus: foodGlyph("hummus", "M3 13q1 6 9 6t9-6v-2H3v2Z", "M3 11q0-5 9-5t9 5M8 10q1-2 5-2l3 2"),
  chickpeas: foodGlyph("chickpeas", "M4 8q-1-4 3-5 4-1 5 3 0 4-4 5-3 0-4-3Zm8 6q1-4 5-4 5 1 3 6-2 4-6 2-2-1-2-4Zm-8 4q-2-3 1-5t5 1q2 3-1 6-4 2-5-2Z", "m7 6 1 1m7 7 1-1m-9 3 1 1"),
  lentils: foodGlyph("lentils", "M12 7c0 2-2 3-5 3S2 9 2 7s2-3 5-3 5 1 5 3Zm10 4c0 2-2 3-5 3s-5-1-5-3 2-3 5-3 5 1 5 3Zm-7 6c0 2-2 3-5 3s-5-1-5-3 2-3 5-3 5 1 5 3Z"),
  tomato: foodGlyph("tomato", "M12 7c4-2 9 1 9 6 0 4-4 7-9 7s-9-3-9-7c0-5 5-8 9-6Z", "M12 4v4m-4 2 4-2 4 2m-4-2 1 3"),
  broccoli: foodGlyph("broccoli", "M8 13c-4 0-6-4-3-7 1-1 3-1 4-1 1-4 6-4 7 0 3-1 6 1 5 4 0 3-3 5-6 4H8Z", "m8 13 2 4v4h4v-4l2-4m-4 0v4"),
  spinach: foodGlyph("spinach", "M5 18C1 9 8 3 20 3c0 10-4 16-11 16l-4-1Z", "M3 21 16 7m-7 8v-4m3 1h4"),
  pepper: foodGlyph("pepper", "M12 8q8-5 9 5 0 7-5 7l-4-1-4 1q-5 0-5-7 1-10 9-5Z", "M12 8q-1-4 3-5m-6 6q-2 4 0 8m6-8q2 4 0 8"),
  olive_oil: foodGlyph("olive_oil", "M9 7h6v3l3 3v6a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2v-6l3-3V7Z", "M9 7V3h6v4M6 14h12m-12 4h12"),
  seeds: foodGlyph("seeds", "M10 3c0 5 2 8-1 11-2 2-5 1-6-1C1 9 6 5 10 3Zm10 7c1 3 2 7-1 10-2 2-6 0-5-3 0-3 3-5 6-7Z", "m6 12 2-3m9 9 2-3"),
  nuts: foodGlyph("nuts", "M19 4c-1 4 2 7 0 11s-7 6-11 4-5-5-3-9C7 6 15 4 19 4Z", "M8 16q2-3 5-6m-2 8 5-6"),
  avocado: foodGlyph("avocado", "M9 5c2-3 5-3 7 0l4 8c2 5-2 8-8 8s-10-3-8-8l5-8Z", "M16 14a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z"),
  whey: foodGlyph("whey", "M3 12h12l-2 7H5l-2-7Z", "M4 12q5-8 10 0m1 2 6-4v3l-7 4"),
  omega_oil: foodGlyph("omega_oil", "M4 10 9 5a3.5 3.5 0 0 1 5 5l-5 5a3.5 3.5 0 0 1-5-5Zm14 2c-2 3-4 4-4 6a4 4 0 0 0 8 0c0-2-2-3-4-6Z", "m7 8 5 5"),
  creatine: foodGlyph("creatine", "M6 8h12v11a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V8Z", "M6 8V4h12v4m-9 6h6m-3-3v6"),
  electrolyte: foodGlyph("electrolyte", "M5 8h14l-2 13H7L5 8Z", "M6 13h12m-8 4h.01m4 2h.01m-2-8h.01M10 5h.01m5-2h.01"),
  label_scan: foodGlyph("label_scan", "M7 6h10v12H7z", "M3 8V3h5m8 0h5v5m0 8v5h-5m-8 0H3v-5m7-6h4m-4 4h4")
};
var categoryGlyphs = {
  carb: CatTubersIcon,
  grains_tubers: CatTubersIcon,
  protein: CatProteinsIcon,
  proteins: CatProteinsIcon,
  legume: CatLegumesIcon,
  legumes_dips: CatLegumesIcon,
  veg: CatVegIcon,
  vegetables: CatVegIcon,
  fat: CatFatsIcon,
  fats_seeds: CatFatsIcon,
  supplement: CatSuppsIcon,
  supplements: CatSuppsIcon
};
function getFoodIcon(iconKey, category) {
  return iconKey && itemGlyphs[iconKey] || category && categoryGlyphs[category] || itemGlyphs.label_scan;
}

// src/components/SomaticModal.tsx
import { jsx as jsx5, jsxs as jsxs5 } from "react/jsx-runtime";
var openModals = [];
var previousBodyOverflow = "";
function SomaticModal({
  open,
  onClose,
  title,
  eyebrow,
  maxWidth = 440,
  footer,
  children
}) {
  const titleId = useId2();
  const dark = useSomaticDark();
  const onCloseRef = useRef2(onClose);
  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);
  const backdropRef = useRef2(null);
  useEffect(() => {
    const backdrop = backdropRef.current;
    if (!open || !backdrop) return;
    if (openModals.length === 0) previousBodyOverflow = document.body.style.overflow;
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    openModals.push(backdrop);
    backdrop.focus({ preventScroll: true });
    document.body.style.overflow = "hidden";
    let frame = null;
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
    const scheduleSync = (event) => {
      if (event.type === "scroll" && event.target instanceof Node && backdropRef.current?.contains(event.target)) return;
      if (frame !== null) return;
      frame = requestAnimationFrame(() => {
        frame = null;
        syncViewportBox();
      });
    };
    syncViewportBox();
    window.addEventListener("resize", scheduleSync);
    window.addEventListener("scroll", scheduleSync, true);
    window.visualViewport?.addEventListener("resize", scheduleSync);
    window.visualViewport?.addEventListener("scroll", scheduleSync);
    const onKeyDown = (e) => {
      if (openModals.at(-1) !== backdrop) return;
      if (e.key === "Tab") {
        const elements = [...backdrop.querySelectorAll('button:enabled, input:enabled, select:enabled, textarea:enabled, [tabindex="0"]')].filter((el) => el.closest('[role="dialog"]') === backdrop && el.getClientRects().length > 0);
        const first = elements[0], last = elements.at(-1);
        if (e.shiftKey && (document.activeElement === first || document.activeElement === backdrop)) {
          e.preventDefault();
          last?.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first?.focus();
        }
      }
      if (e.key === "Escape") {
        e.stopImmediatePropagation();
        onCloseRef.current();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      if (frame !== null) cancelAnimationFrame(frame);
      const index = openModals.indexOf(backdrop);
      if (index >= 0) openModals.splice(index, 1);
      if (opener?.isConnected) opener.focus({ preventScroll: true });
      if (openModals.length === 0) document.body.style.overflow = previousBodyOverflow;
      window.removeEventListener("resize", scheduleSync);
      window.removeEventListener("scroll", scheduleSync, true);
      window.visualViewport?.removeEventListener("resize", scheduleSync);
      window.visualViewport?.removeEventListener("scroll", scheduleSync);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);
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
      "aria-labelledby": titleId,
      tabIndex: -1,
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
                    id: titleId,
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

// src/components/LabelCapture.tsx
import React5, { useEffect as useEffect2, useId as useId3, useRef as useRef3, useState as useState2 } from "react";
import { Fragment, jsx as jsx6, jsxs as jsxs6 } from "react/jsx-runtime";
var DENSITIES = [
  ["kcal_per_100g", "kcal", 1e3],
  ["protein_per_100g", "Protein (g)", 100],
  ["carbs_per_100g", "Carbs (g)", 100],
  ["fat_per_100g", "Fat (g)", 100],
  ["sfa_per_100g", "SFA (g)", 100],
  ["fiber_per_100g", "Fiber (g)", 100],
  ["total_sugar_per_100g", "Sugars (g)", 100],
  ["sodium_mg_per_100g", "Sodium (mg)", 4e4],
  ["salt_g_per_100g", "EU salt (g)", 100],
  ["added_sugar_per_100g", "Added sugar (g)", 100],
  ["soluble_fiber_per_100g", "Soluble fiber (g)", 100],
  ["epa_dha_mg_per_100g", "EPA/DHA (mg)", 1e5]
];
var FOOD_CATEGORIES = [
  { id: "grains_tubers", label: "Tubers" },
  { id: "proteins", label: "Proteins" },
  { id: "legumes_dips", label: "Legumes" },
  { id: "vegetables", label: "Veg" },
  { id: "fats_seeds", label: "Fats" },
  { id: "supplements", label: "Supps" }
];
var MICROS = [
  ["magnesium_mg", "Magnesium (mg)"],
  ["potassium_mg", "Potassium (mg)"],
  ["iron_mg", "Iron (mg)"],
  ["zinc_mg", "Zinc (mg)"],
  ["folate_mcg", "Folate (\xB5g)"],
  ["vitamin_b12_mcg", "B12 (\xB5g)"],
  ["choline_mg", "Choline (mg)"],
  ["vitamin_c_mg", "Vitamin C (mg)"],
  ["vitamin_d_mcg", "Vitamin D (\xB5g)"],
  ["calcium_mg", "Calcium (mg)"],
  ["selenium_mcg", "Selenium (\xB5g)"]
];
var MIME_TYPES = ["image/jpeg", "image/png", "image/webp", "image/heic"];
var ADDITIVES = [
  ["E202", "Potassium sorbate", "preservative", "sorbato potasico", "sorbato de potasio"],
  ["E300", "Ascorbic acid", "antioxidant", "acido ascorbico"],
  ["E304", "Ascorbyl palmitate", "antioxidant"],
  ["E306", "Tocopherols", "antioxidant"],
  ["E322", "Soy lecithin", "emulsifier", "lecithin", "lecitina"],
  ["E330", "Citric acid", "acidity regulator", "acido citrico"],
  ["E392", "Rosemary extract", "antioxidant"],
  ["E407", "Carrageenan", "gum", "carragenano", "carragenina"],
  ["E414", "Gum arabic", "gum"],
  ["E415", "Xanthan gum", "gum", "goma xantana"],
  ["E422", "Glycerin", "humectant"],
  ["E471", "Mono- and diglycerides", "emulsifier"],
  ["E500", "Sodium carbonate", "acidity regulator"],
  ["E516", "Calcium sulfate", "firming agent"],
  ["E900", "Dimethylpolysiloxane", "antifoaming agent"],
  ["E950", "Acesulfame K", "sweetener", "acesulfamo k"],
  ["E955", "Sucralose", "sweetener", "sucralosa"]
];
var additiveText = (text) => text.normalize("NFKD").replace(/[^\x00-\x7f]/g, "").toLowerCase();
var additiveTerms = ADDITIVES.map(([code, name, category, ...aliases]) => ({
  code,
  name,
  category,
  match: new RegExp("\\b(?:" + [name.toLowerCase(), ...aliases].map((term) => term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")\\b")
}));
var additiveDetails = new Map(additiveTerms.map(({ code, name, category }) => [code, { code, name, category }]));
function convertedDensity(value, factor, precision) {
  if (value === "") return void 0;
  const converted = Number(value) * factor;
  return Number.isFinite(converted) ? String(Number(converted.toFixed(precision))) : void 0;
}
var identityWords = (name) => name.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").match(/[a-z0-9]+/g) ?? [];
function similarFood(name, foods) {
  const tokens = identityWords(name);
  if (tokens.join("").length < 4) return void 0;
  const unique = new Set(tokens);
  return foods.map((food) => {
    const candidate = new Set(identityWords(food.pickerName ?? food.name));
    const shared = [...unique].filter((word) => candidate.has(word)).length;
    return { food, score: shared / (/* @__PURE__ */ new Set([...unique, ...candidate])).size };
  }).filter(({ score }) => score >= 0.66).sort((a, b) => b.score - a.score)[0]?.food;
}
function editableAdditives(raw, parsed, original) {
  const normalized = additiveText(raw);
  const codes = new Set([...raw.matchAll(/\bE[ -]?([0-9]{3,4}[A-Z]?)\b/gi)].map((match) => `E${match[1].toUpperCase()}`));
  for (const { code, match } of additiveTerms) {
    if (match.test(normalized)) codes.add(code);
  }
  const additives = new Map(parsed.filter((item) => raw === original || codes.has(item.code) || item.name && normalized.includes(additiveText(item.name))).map((item) => [item.code, item]));
  for (const code of codes) {
    if (!additives.has(code)) additives.set(code, additiveDetails.get(code) ?? { code, name: code });
  }
  return [...additives.values()];
}
function LabelCapture({
  foods,
  seed,
  onAnalyze,
  onSave,
  onLogOnce,
  onUploadLabel,
  onComplete
}) {
  const id = useId3();
  const camera = useRef3(null);
  const upload = useRef3(null);
  const webcam = useRef3(null);
  const mounted = useRef3(false);
  const [stream, setStream] = useState2(null);
  const [startingCamera, setStartingCamera] = useState2(false);
  const [stage, setStage] = useState2(seed ? "verify" : "capture");
  const [shot, setShot] = useState2("nutrition");
  const [photos, setPhotos] = useState2({});
  const [mode, setMode] = useState2("label");
  const [reading, setReading] = useState2(false);
  const [progress, setProgress] = useState2(0);
  const [error, setError] = useState2("");
  const [busy, setBusy] = useState2(false);
  const [name, setName] = useState2("");
  const [brand, setBrand] = useState2("");
  const [store, setStore] = useState2("");
  const [category, setCategory] = useState2("protein");
  const [pack, setPack] = useState2("100");
  const [eaten, setEaten] = useState2("");
  const [densities, setDensities] = useState2({});
  const [lowConfidence, setLowConfidence] = useState2([]);
  const [micros, setMicros] = useState2({});
  const [ingredients, setIngredients] = useState2("");
  const [originalIngredients, setOriginalIngredients] = useState2("");
  const [parsedAdditives, setParsedAdditives] = useState2([]);
  const [nova, setNova] = useState2(null);
  const [novaFromOcr, setNovaFromOcr] = useState2(false);
  const [rationale, setRationale] = useState2("");
  const [verificationNotice, setVerificationNotice] = useState2("");
  const [duplicateChoice, setDuplicateChoice] = useState2(null);
  const fill = (label) => {
    setName(label?.product_name ?? "");
    setBrand(label?.brand ?? "");
    setStore(label?.default_store ?? "");
    setCategory(label?.category ?? "protein");
    setPack(String(label?.default_pack_grams ?? label?.serving_grams ?? 100));
    setEaten(label ? String(label.serving_grams) : "");
    setDensities(Object.fromEntries(DENSITIES.map(([key]) => [key, String(label?.[key] ?? "")])));
    setLowConfidence(label?.low_confidence_fields ?? []);
    setMicros(Object.fromEntries(Object.entries(label?.micronutrients_per_100g ?? {}).map(([key, value]) => [key, String(value)])));
    setIngredients(label?.ingredients_text ?? "");
    setOriginalIngredients(label?.ingredients_text ?? "");
    setParsedAdditives(label?.additives ?? []);
    setNova(label?.nova_group ?? null);
    setNovaFromOcr(label?.nova_group != null);
    setRationale(label?.nova_rationale ?? "");
    setDuplicateChoice(null);
  };
  useEffect2(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  useEffect2(() => {
    if (!stream) return;
    if (webcam.current) webcam.current.srcObject = stream;
    return () => stream.getTracks().forEach((track) => track.stop());
  }, [stream]);
  useEffect2(() => {
    if (seed) {
      fill(seed);
      setStage("verify");
    }
  }, [seed]);
  useEffect2(() => {
    if (stage !== "parsing") return;
    const timer = window.setInterval(() => setProgress((step) => Math.min(step + 1, 2)), 700);
    return () => window.clearInterval(timer);
  }, [stage]);
  const attach = (file) => {
    if (!file) return;
    if (!MIME_TYPES.includes(file.type) || file.size > 8 * 1024 * 1024) {
      setError("Choose a JPEG, PNG, WebP or HEIC image up to 8 MiB.");
      return;
    }
    setError("");
    setReading(true);
    setStream(null);
    const targetShot = shot;
    const reader = new FileReader();
    reader.onload = () => {
      if (!mounted.current) return;
      if (typeof reader.result === "string") {
        const image = reader.result;
        setPhotos((previous) => ({ ...previous, [targetShot]: { image, mime: file.type, name: file.name } }));
      }
      setReading(false);
    };
    reader.onerror = () => {
      if (!mounted.current) return;
      setError("Could not read the photo.");
      setReading(false);
    };
    reader.readAsDataURL(file);
  };
  const openCamera = async () => {
    if (!navigator.mediaDevices?.getUserMedia || !window.matchMedia?.("(pointer: fine)").matches) {
      camera.current?.click();
      return;
    }
    setStartingCamera(true);
    setError("");
    try {
      const media = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: "environment" } }, audio: false });
      if (mounted.current) setStream(media);
      else media.getTracks().forEach((track) => track.stop());
    } catch {
      if (mounted.current) setError("Camera unavailable. Upload or paste a photo to continue.");
    } finally {
      if (mounted.current) setStartingCamera(false);
    }
  };
  const captureFrame = () => {
    const video = webcam.current;
    if (!video?.videoWidth) return;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d")?.drawImage(video, 0, 0);
    canvas.toBlob((blob) => {
      if (!mounted.current) return;
      setStream(null);
      if (blob) attach(new File([blob], `${shot}.jpg`, { type: "image/jpeg" }));
      else setError("Could not capture a frame.");
    }, "image/jpeg", 0.9);
  };
  const primary = photos.nutrition;
  const secondary = photos.ingredients;
  const photoFields = primary ? {
    image_base64: primary.image,
    mime_type: primary.mime,
    ...secondary ? { ingredients_image_base64: secondary.image, ingredients_mime_type: secondary.mime } : {}
  } : null;
  const parse = async () => {
    if (!photoFields || reading || stream || stage === "parsing") return;
    setError("");
    setProgress(0);
    setStage("parsing");
    try {
      const label = await onAnalyze({
        mode,
        image_base64: photoFields.image_base64,
        mime_type: photoFields.mime_type,
        ...mode === "label" ? photoFields : {}
      });
      if (mode === "label") {
        fill(label);
        setVerificationNotice(label ? "" : "Local label reading was unavailable. Enter the values shown on the package.");
        setStage("verify");
      } else {
        setStage("capture");
      }
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Could not analyze the photo.");
      setStage("capture");
    }
  };
  const duplicate = similarFood(name.trim(), foods);
  const duplicateResolved = duplicate && duplicateChoice?.candidate === duplicate.id ? duplicateChoice : null;
  const additives = editableAdditives(ingredients, parsedAdditives, originalIngredients);
  const CategoryIcon = getFoodIcon(void 0, category);
  const save = async (toCatalog) => {
    if (busy || !name.trim() || !pack) return;
    const persist = toCatalog ? onSave : onLogOnce;
    if (!persist || toCatalog && duplicate && !duplicateResolved) return;
    setBusy(true);
    setError("");
    try {
      const sodium = densities.sodium_mg_per_100g || convertedDensity(densities.salt_g_per_100g ?? "", 400, 2);
      await persist({
        name: name.trim(),
        brand: brand.trim(),
        default_store: store.trim(),
        category,
        default_pack_grams: Number(pack),
        grams: Number(eaten || pack),
        ingredients_text: ingredients.trim(),
        nova_group: nova,
        additives,
        micronutrients_per_100g: Object.fromEntries(Object.entries(micros).filter(([, value]) => value !== "").map(([key, value]) => [key, Number(value)])),
        ...Object.fromEntries(DENSITIES.filter(([key]) => key !== "salt_g_per_100g" && key !== "sodium_mg_per_100g" && densities[key]).map(([key]) => [key, Number(densities[key])])),
        ...sodium === void 0 ? {} : { sodium_mg_per_100g: Number(sodium) },
        ...toCatalog && duplicateResolved?.update ? { food_id: duplicateResolved.candidate } : {},
        ...toCatalog && photoFields ? photoFields : {},
        source: primary && mode === "label" ? "label_scan" : "custom",
        save_to_catalog: toCatalog,
        log_meal: true
      });
      onComplete();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Could not log the label.");
    } finally {
      setBusy(false);
    }
  };
  if (stage === "parsing") {
    return /* @__PURE__ */ jsxs6("section", { className: "somatic-label-flow", "aria-label": "Reading photos", "aria-busy": "true", children: [
      /* @__PURE__ */ jsx6("div", { className: "somatic-label-thumbnails", children: [primary, mode === "label" ? secondary : null].map((photo, i) => photo && /* @__PURE__ */ jsx6("div", { className: "somatic-label-scanning", children: /* @__PURE__ */ jsx6("img", { src: photo.image, alt: i ? "Ingredients photo" : "Nutrition photo" }) }, i)) }),
      /* @__PURE__ */ jsx6("ol", { className: "somatic-scan-steps", "aria-label": "Label reading stages", children: (mode === "label" ? [
        "Reading nutrition table",
        "Extracting ingredients and E-numbers",
        "Classifying NOVA group"
      ] : ["Reading photo"]).map((label, index) => /* @__PURE__ */ jsxs6("li", { "aria-current": index === progress ? "step" : void 0, children: [
        /* @__PURE__ */ jsx6("span", { "aria-hidden": "true", children: index < progress ? "\u2713" : "\xB7" }),
        " ",
        label
      ] }, label)) })
    ] });
  }
  if (stage === "capture") {
    return /* @__PURE__ */ jsxs6("section", { className: "somatic-label-flow", onPaste: (event) => {
      const file = Array.from(event.clipboardData.items).find((item) => item.type.startsWith("image/"))?.getAsFile();
      if (file) {
        event.preventDefault();
        attach(file);
      }
    }, children: [
      /* @__PURE__ */ jsxs6("div", { className: "somatic-label-header", children: [
        mode === "label" && /* @__PURE__ */ jsxs6("div", { className: "somatic-inline-options", "aria-label": "Photo side", children: [
          /* @__PURE__ */ jsx6("button", { type: "button", "aria-pressed": shot === "nutrition", disabled: reading, onClick: () => setShot("nutrition"), children: "Nutrition Table" }),
          /* @__PURE__ */ jsx6("button", { type: "button", "aria-pressed": shot === "ingredients", disabled: reading, onClick: () => setShot("ingredients"), children: "+ Ingredients List" })
        ] }),
        /* @__PURE__ */ jsxs6("select", { className: "somatic-select somatic-scan-mode", "aria-label": "Vision scan mode", value: mode, onChange: (event) => {
          setMode(event.target.value);
          setStream(null);
          setShot("nutrition");
        }, children: [
          /* @__PURE__ */ jsx6("option", { value: "label", children: "Food label" }),
          /* @__PURE__ */ jsx6("option", { value: "meal", children: "Plate photo" }),
          /* @__PURE__ */ jsx6("option", { value: "water", children: "Water photo" }),
          /* @__PURE__ */ jsx6("option", { value: "scale", children: "Scale photo" })
        ] })
      ] }),
      /* @__PURE__ */ jsxs6("div", { className: "somatic-label-dropzone", tabIndex: 0, "aria-label": "Photo capture. Paste an image here.", onDragOver: (event) => event.preventDefault(), onDrop: (event) => {
        event.preventDefault();
        if (!reading) attach(event.dataTransfer.files[0]);
      }, children: [
        /* @__PURE__ */ jsx6("input", { ref: upload, type: "file", accept: MIME_TYPES.join(","), hidden: true, onChange: (event) => {
          attach(event.target.files?.[0]);
          event.target.value = "";
        } }),
        /* @__PURE__ */ jsx6("input", { ref: camera, type: "file", accept: "image/*", capture: "environment", hidden: true, onChange: (event) => {
          attach(event.target.files?.[0]);
          event.target.value = "";
        } }),
        /* @__PURE__ */ jsx6("div", { className: "somatic-label-thumbnails", children: [primary, mode === "label" ? secondary : null].map((photo, i) => photo && /* @__PURE__ */ jsxs6("figure", { children: [
          /* @__PURE__ */ jsx6("img", { src: photo.image, alt: i ? "Ingredients photo" : "Nutrition photo" }),
          /* @__PURE__ */ jsx6("figcaption", { children: i ? "Ingredients" : "Nutrition" })
        ] }, i)) }),
        stream && /* @__PURE__ */ jsx6("video", { className: "somatic-label-webcam", ref: webcam, autoPlay: true, muted: true, playsInline: true, "aria-label": "Camera preview" }),
        /* @__PURE__ */ jsx6("div", { className: "somatic-inline-options", children: stream ? /* @__PURE__ */ jsxs6(Fragment, { children: [
          /* @__PURE__ */ jsx6("button", { type: "button", className: "somatic-btn-primary", onClick: captureFrame, children: "Capture Photo" }),
          /* @__PURE__ */ jsx6("button", { type: "button", className: "somatic-btn", onClick: () => setStream(null), children: "Close Camera" })
        ] }) : /* @__PURE__ */ jsxs6(Fragment, { children: [
          /* @__PURE__ */ jsxs6("button", { type: "button", className: "somatic-btn", disabled: reading || startingCamera, onClick: () => void openCamera(), children: [
            /* @__PURE__ */ jsx6(CameraUploadIcon, { size: 16 }),
            " ",
            mode === "label" ? "Scan Label" : "Take Photo"
          ] }),
          /* @__PURE__ */ jsx6("button", { type: "button", className: "somatic-btn", disabled: reading || startingCamera, onClick: () => upload.current?.click(), children: "Upload Photo" })
        ] }) }),
        /* @__PURE__ */ jsx6("small", { children: "Drop or paste a photo to attach it." })
      ] }),
      /* @__PURE__ */ jsxs6("div", { className: "somatic-label-header", children: [
        /* @__PURE__ */ jsx6("button", { type: "button", className: "somatic-btn-ghost", disabled: startingCamera, onClick: () => {
          fill(null);
          setError("");
          setStream(null);
          setVerificationNotice("");
          setStage("verify");
        }, children: "Manual blank entry \u2192" }),
        /* @__PURE__ */ jsx6("button", { type: "button", className: "somatic-btn-primary", disabled: !primary || reading || Boolean(stream) || startingCamera, onClick: () => void parse(), children: mode === "label" ? "Parse Label" : "Analyze Photo" })
      ] }),
      onUploadLabel && photoFields && mode === "label" && /* @__PURE__ */ jsx6("button", { type: "button", className: "somatic-btn-ghost", disabled: busy || reading, onClick: async () => {
        setBusy(true);
        try {
          await onUploadLabel({ food_name: "Custom Label", ...photoFields, log_meal: false });
          onComplete();
        } catch (failure) {
          setError(failure instanceof Error ? failure.message : "Could not queue the photo.");
        } finally {
          setBusy(false);
        }
      }, children: "Save photo for review" }),
      error && /* @__PURE__ */ jsx6("p", { className: "somatic-banner-rust", role: "alert", children: error })
    ] });
  }
  const numericField = (label, value, update, max, low = false, min = 0, required = false) => /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow", children: [
    /* @__PURE__ */ jsx6("span", { className: "somatic-field-label", children: label }),
    /* @__PURE__ */ jsx6(
      "input",
      {
        type: "number",
        step: "any",
        min,
        max,
        required,
        inputMode: "decimal",
        value,
        onChange: (event) => update(event.target.value),
        className: `somatic-input somatic-mono ${low ? "somatic-ocr-uncertain" : ""}`,
        "aria-describedby": low ? `${id}-uncertain` : void 0
      }
    )
  ] });
  return /* @__PURE__ */ jsxs6("form", { className: "somatic-label-flow", onSubmit: (event) => {
    event.preventDefault();
    const submitter = event.nativeEvent.submitter;
    void save(submitter ? submitter.getAttribute("value") !== "once" : Boolean(onSave));
  }, children: [
    /* @__PURE__ */ jsxs6("div", { className: "somatic-label-header", children: [
      /* @__PURE__ */ jsx6("h3", { className: "somatic-serif", children: "Verify label" }),
      /* @__PURE__ */ jsx6("button", { type: "button", className: "somatic-btn-ghost", onClick: () => {
        setStage("capture");
        setError("");
      }, children: "Back to photos" })
    ] }),
    verificationNotice && /* @__PURE__ */ jsx6("p", { className: "somatic-banner-amber", role: "status", children: verificationNotice }),
    /* @__PURE__ */ jsxs6("div", { className: "somatic-grid-2", children: [
      /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow somatic-label-name", children: [
        /* @__PURE__ */ jsx6("span", { className: "somatic-field-label", children: "Product name" }),
        /* @__PURE__ */ jsx6("input", { required: true, maxLength: 160, className: "somatic-input", value: name, onChange: (event) => setName(event.target.value) })
      ] }),
      /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow", children: [
        /* @__PURE__ */ jsx6("span", { className: "somatic-field-label", children: "Brand" }),
        /* @__PURE__ */ jsx6("input", { maxLength: 120, className: "somatic-input", value: brand, onChange: (event) => setBrand(event.target.value) })
      ] }),
      /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow", children: [
        /* @__PURE__ */ jsx6("span", { className: "somatic-field-label", children: "Store" }),
        /* @__PURE__ */ jsx6("input", { maxLength: 120, className: "somatic-input", value: store, onChange: (event) => setStore(event.target.value) })
      ] }),
      /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow", children: [
        /* @__PURE__ */ jsx6("span", { className: "somatic-field-label", children: "Category" }),
        /* @__PURE__ */ jsxs6("span", { className: "somatic-category-preview", children: [
          /* @__PURE__ */ jsx6(CategoryIcon, { size: 18 }),
          /* @__PURE__ */ jsx6("select", { className: "somatic-select", value: category, onChange: (event) => setCategory(event.target.value), children: Object.entries(CATALOG_CATEGORIES).map(([key, value]) => /* @__PURE__ */ jsx6("option", { value: key, children: FOOD_CATEGORIES.find((item) => item.id === value)?.label }, key)) })
        ] })
      ] }),
      numericField("Default serving / pack (g)", pack, setPack, 5e3, false, 1, true),
      numericField("Eaten weight (g)", eaten, setEaten, 5e3, false, 0.1)
    ] }),
    /* @__PURE__ */ jsxs6("fieldset", { className: "somatic-label-fieldset", children: [
      /* @__PURE__ */ jsx6("legend", { children: "Nutrition per 100g" }),
      lowConfidence.length > 0 && /* @__PURE__ */ jsx6("small", { id: `${id}-uncertain`, children: "Check fields outlined in rust against the package." }),
      /* @__PURE__ */ jsx6("div", { className: "somatic-label-nutrients", children: DENSITIES.map(([key, label, max]) => /* @__PURE__ */ jsx6(React5.Fragment, { children: numericField(label, densities[key] ?? "", (value) => {
        const sodium = key === "salt_g_per_100g" ? convertedDensity(value, 400, 2) : void 0;
        const salt = key === "sodium_mg_per_100g" ? convertedDensity(value, 1 / 400, 5) : void 0;
        setDensities((previous) => ({
          ...previous,
          [key]: value,
          ...sodium === void 0 ? {} : { sodium_mg_per_100g: sodium },
          ...salt === void 0 ? {} : { salt_g_per_100g: salt }
        }));
        setLowConfidence((fields) => fields.filter((field) => field !== key && !(sodium !== void 0 && field === "sodium_mg_per_100g")));
      }, max, lowConfidence.includes(key)) }, key)) }),
      /* @__PURE__ */ jsxs6("details", { children: [
        /* @__PURE__ */ jsx6("summary", { children: "Micronutrients" }),
        /* @__PURE__ */ jsx6("div", { className: "somatic-label-nutrients", children: MICROS.map(([key, label]) => /* @__PURE__ */ jsx6(React5.Fragment, { children: numericField(label, micros[key] ?? "", (value) => setMicros((previous) => ({ ...previous, [key]: value })), 1e5) }, key)) })
      ] })
    ] }),
    /* @__PURE__ */ jsxs6("section", { className: "somatic-label-audit", "aria-label": "NOVA and additives", children: [
      /* @__PURE__ */ jsxs6("label", { className: "somatic-label-header", children: [
        /* @__PURE__ */ jsx6("span", { className: "somatic-nova-pill", "data-nova": nova ?? 0, children: nova ? `NOVA ${nova}` : "NOVA unknown" }),
        /* @__PURE__ */ jsxs6("select", { "aria-label": "NOVA group", className: "somatic-select", value: nova ?? "", onChange: (event) => {
          setNova(Number(event.target.value) || null);
          setNovaFromOcr(false);
          setRationale("");
        }, children: [
          /* @__PURE__ */ jsx6("option", { value: "", children: "Unknown" }),
          /* @__PURE__ */ jsx6("option", { value: "1", children: "1 \xB7 Minimally processed" }),
          /* @__PURE__ */ jsx6("option", { value: "2", children: "2 \xB7 Culinary ingredient" }),
          /* @__PURE__ */ jsx6("option", { value: "3", children: "3 \xB7 Processed" }),
          /* @__PURE__ */ jsx6("option", { value: "4", children: "4 \xB7 Ultra-processed" })
        ] })
      ] }),
      rationale && /* @__PURE__ */ jsx6("small", { children: rationale }),
      /* @__PURE__ */ jsx6("div", { className: "somatic-additive-chips", children: additives.map((item) => /* @__PURE__ */ jsxs6("span", { className: "somatic-chip", children: [
        item.code,
        item.name !== item.code ? ` \xB7 ${item.name}` : "",
        item.category ? ` \xB7 ${item.category}` : ""
      ] }, item.code)) }),
      /* @__PURE__ */ jsxs6("details", { children: [
        /* @__PURE__ */ jsxs6("summary", { children: [
          "Raw ingredients ",
          additives.length > 0 && `\xB7 ${additives.length} additives`
        ] }),
        /* @__PURE__ */ jsxs6("label", { className: "somatic-field-grow", children: [
          /* @__PURE__ */ jsx6("span", { className: "somatic-field-label", children: "Ingredients as printed" }),
          /* @__PURE__ */ jsx6("textarea", { maxLength: 8e3, rows: 3, className: "somatic-input", value: ingredients, onChange: (event) => {
            setIngredients(event.target.value);
            setRationale("");
            if (novaFromOcr) {
              setNova(null);
              setNovaFromOcr(false);
            }
          } })
        ] })
      ] })
    ] }),
    onSave && duplicate && /* @__PURE__ */ jsxs6("div", { className: "somatic-banner-amber", children: [
      "Similar item: ",
      /* @__PURE__ */ jsx6("strong", { children: duplicate.pickerName ?? duplicate.name }),
      /* @__PURE__ */ jsxs6("div", { className: "somatic-inline-options", "aria-label": "Similar food action", children: [
        /* @__PURE__ */ jsx6("button", { type: "button", "aria-pressed": duplicateResolved?.update === true, onClick: () => setDuplicateChoice({ candidate: duplicate.id, update: true }), children: "Update existing" }),
        /* @__PURE__ */ jsx6("button", { type: "button", "aria-pressed": duplicateResolved?.update === false, onClick: () => setDuplicateChoice({ candidate: duplicate.id, update: false }), children: "Save as new" })
      ] })
    ] }),
    error && /* @__PURE__ */ jsx6("p", { className: "somatic-banner-rust", role: "alert", children: error }),
    /* @__PURE__ */ jsxs6("div", { className: "somatic-label-actions", children: [
      onSave && /* @__PURE__ */ jsx6("button", { type: "submit", value: "save", className: "somatic-btn-primary", disabled: busy || !name.trim() || Boolean(duplicate && !duplicateResolved), children: "Save to Food DB & Log" }),
      /* @__PURE__ */ jsx6("button", { type: "submit", value: "once", className: "somatic-btn", disabled: busy || !name.trim(), children: "Log Once (Don\u2019t Save)" })
    ] })
  ] });
}

// src/components/CameraQuickSheet.tsx
import { Fragment as Fragment2, jsx as jsx7, jsxs as jsxs7 } from "react/jsx-runtime";
var CATEGORIES = [{ id: "all", label: "All" }, ...FOOD_CATEGORIES];
function mealIcon(meal) {
  const ids = meal.items.map((item) => item.food_id).join(" ");
  if (/egg/.test(ids)) return MealEggsIcon;
  if (/whey/.test(ids)) return MealShakerIcon;
  if (/skyr|yogurt|kefir/.test(ids)) return MealBowlIcon;
  return meal.items.some((item) => /^(custom|label)_/.test(item.food_id)) || !meal.items.length ? MealCustomIcon : MealPlateIcon;
}
function weightRange(food) {
  if (food.category === "supplements" || food.category === "fats_seeds") return { max: 60, step: 1 };
  if (food.category === "proteins" || food.category === "legumes_dips") return { max: 400, step: 5 };
  return { max: 600, step: 5 };
}
var FRIDGE_QUICK_PICKS = [
  { id: "potato_oven_190c", label: "Baby Potatoes" },
  { id: "baby_tomatoes", label: "Baby Tomatoes" },
  { id: "lidl_hummus_clasico", label: "Lidl Hummus" },
  { id: "eggs_whole_cooked", label: "Whole Eggs" },
  { id: "milbona_skyr_natural", label: "Skyr" },
  { id: "wellmix_clear_whey_peach", label: "WellMix Clear Whey" },
  { id: "altapharma_omega3_algenoel", label: "Omega-3 Algen\xF6l" },
  { id: "quinoa_cooked", label: "Quinoa" }
];
function CameraQuickSheet({
  open,
  initialFoodId,
  initialGrams,
  initialTab = "manual",
  plannedMealsToday = [],
  customFoods,
  onLogPlannedMeal,
  onUndoPlannedMeal,
  onSaveLabel,
  onClose,
  onLogWater,
  onLogFood,
  onUploadLabel,
  onAnalyzeVision
}) {
  const [tab, setTab] = useState3(initialTab);
  const [manualMode, setManualMode] = useState3("database");
  const [category, setCategory] = useState3("all");
  const [searchQuery, setSearchQuery] = useState3("");
  const [hasSelection, setHasSelection] = useState3(Boolean(initialFoodId));
  const [selectedFoodId, setSelectedFoodId] = useState3(initialFoodId || "potato_oven_190c");
  const [grams, setGrams] = useState3(250);
  const [visionModalOpen, setVisionModalOpen] = useState3(false);
  const [photoPreview, setPhotoPreview] = useState3("");
  const [keepPhoto, setKeepPhoto] = useState3(true);
  const [editingPhoto, setEditingPhoto] = useState3(false);
  const attachment = keepPhoto && photoPreview ? {
    meal_photo: { image_base64: photoPreview, mime_type: photoPreview.slice(5, photoPreview.indexOf(";")) }
  } : {};
  const [saveError, setSaveError] = useState3("");
  const [visionBusy, setVisionBusy] = useState3(false);
  const [visionError, setVisionError] = useState3(null);
  const [visionResult, setVisionResult] = useState3(null);
  const [cookedDryChoice, setCookedDryChoice] = useState3("cooked");
  const foods = useMemo2(() => buildFoodDatabase(customFoods), [customFoods]);
  const initialFood = initialFoodId ? foods.find((food) => food.id === initialFoodId) : void 0;
  const weightInput = useRef4(null);
  const [mealSlot, setMealSlot] = useState3("meal_2");
  const [plateItems, setPlateItems] = useState3([]);
  const [busy, setBusy] = useState3(false);
  const [coreVariant, setCoreVariant] = useState3(0);
  const [undoMeal, setUndoMeal] = useState3(null);
  const coreMeal = BLUEPRINT_MEALS[coreVariant];
  useEffect3(() => {
    if (!open) return;
    setTab(initialTab);
    if (initialFood) {
      setTab("manual");
      setManualMode("database");
      setCategory("all");
      setSearchQuery("");
      setHasSelection(true);
      setSelectedFoodId(initialFood.id);
      setGrams(Math.min(initialGrams ?? initialFood.default_grams, weightRange(initialFood).max));
    }
  }, [open, initialFood, initialGrams, initialTab]);
  useEffect3(() => {
    if (!undoMeal) return;
    const timer = window.setTimeout(() => setUndoMeal(null), 4e3);
    return () => window.clearTimeout(timer);
  }, [undoMeal]);
  const filteredFoods = useMemo2(() => {
    const query = searchQuery.trim().toLowerCase();
    return foods.filter((food) => (category === "all" || food.category === category) && (!query || [food.name, food.id, food.badge].some((value) => value?.toLowerCase().includes(query))));
  }, [foods, category, searchQuery]);
  const selectedFood = foods.find((food) => food.id === selectedFoodId) ?? foods[0];
  const SelectedIcon = getFoodIcon(selectedFood.iconKey, selectedFood.category);
  const currentScaled = useMemo2(() => scaleFoodEntry(selectedFood, grams), [selectedFood, grams]);
  if (!open) return null;
  const nowHour = (/* @__PURE__ */ new Date()).getHours();
  const isAfterCaffeineCutoff = nowHour >= 14;
  const selectFood = (id, preserveFilters = false) => {
    setHasSelection(true);
    setSelectedFoodId(id);
    const entry = foods.find((f) => f.id === id);
    if (entry) {
      setGrams(Math.min(entry.default_grams, weightRange(entry).max));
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
    setHasSelection(false);
    setSearchQuery("");
    setCategory("all");
  };
  const removePlateItem = (idx) => {
    setPlateItems((prev) => prev.filter((_, i) => i !== idx));
  };
  const activeItems = hasSelection && grams > 0 ? [...plateItems, currentScaled] : plateItems;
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
  const { max: weightMax, step: weightStep } = weightRange(selectedFood);
  const nativePortions = (selectedFood.portions ?? []).filter((portion) => portion.value <= weightMax);
  const typicalPortion = Math.min(selectedFood.default_grams, weightMax);
  const proportionalGrams = [
    ...[0.5, 1, 1.5, 0.75, 1.25, 2].map((factor) => Math.max(weightStep, Math.min(
      weightMax,
      Math.round(typicalPortion * factor / weightStep) * weightStep
    ))),
    ...typicalPortion < weightStep * 3 ? [weightStep * 2, weightStep * 3] : []
  ];
  const weightPresets = [...new Map([
    ...nativePortions.map((portion) => ({ ...portion, label: `${portion.label} \xB7 ${portion.value}g` })),
    ...[...new Set(proportionalGrams)].filter((value) => !nativePortions.some((portion) => portion.value === value)).slice(0, 3).map((value) => ({ value, label: `${value}g` }))
  ].map((preset) => [preset.value, preset])).values()];
  const logWater = async (ml, beverage) => {
    if (busy) return;
    setSaveError("");
    setBusy(true);
    try {
      await onLogWater(ml, beverage);
      onClose();
    } catch (failure) {
      setSaveError(failure instanceof Error ? failure.message : "Could not save this entry. Please retry.");
    } finally {
      setBusy(false);
    }
  };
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
    } catch (failure) {
      setSaveError(failure instanceof Error ? failure.message : "Could not save this entry. Please retry.");
    } finally {
      setBusy(false);
    }
  };
  const submitWeighedPlate = async () => {
    setSaveError("");
    setBusy(true);
    try {
      await onLogFood({
        meal_slot: mealSlot,
        source: editingPhoto ? "photo_review" : "manual",
        ...editingPhoto ? attachment : {},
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
        catalog_portions: activeItems.map(({ food_id, grams: grams2 }) => ({ food_id, grams: grams2 })),
        items: activeItems
      });
      setPlateItems([]);
      onClose();
    } catch (failure) {
      setSaveError(failure instanceof Error ? failure.message : "Could not save this entry. Please retry.");
    } finally {
      setBusy(false);
    }
  };
  const requestVision = async (payload) => {
    const request = { ...payload, meal_slot: mealSlot };
    if (onAnalyzeVision) return onAnalyzeVision(request);
    const response = await fetch("/apps/somatic/api/vision/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request)
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result?.message || result?.detail || result?.error || `Vision HTTP ${response.status}`);
    return result;
  };
  const openVisionPreview = (result) => {
    setVisionResult(result.is_placeholder ? { ...result, detected_items: [], water_estimate: null, scale_reading: null, requires_cooked_dry_confirmation: false } : result);
    setCookedDryChoice("cooked");
    setVisionModalOpen(true);
  };
  const handleQuickVisionFile = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    setVisionBusy(true);
    setVisionError(null);
    setPhotoPreview("");
    try {
      const image = await prepareMealPhoto(file);
      setPhotoPreview(image);
      openVisionPreview(await requestVision({ mode: "meal", image_base64: image, mime_type: "image/jpeg" }));
    } catch (failure) {
      setVisionError(failure instanceof Error ? failure.message : "Could not read the photo.");
    } finally {
      setVisionBusy(false);
    }
  };
  const visionItems = visionResult?.detected_items.map((item) => {
    if (!visionResult.requires_cooked_dry_confirmation || cookedDryChoice !== "dry" || item.food_id !== "quinoa_cooked") {
      const catalogFood = customFoods?.length && foods.find((food) => food.id === item.food_id);
      return catalogFood ? { ...item, ...scaleFoodEntry(catalogFood, item.estimated_grams) } : item;
    }
    const dryQuinoa = foods.find((food) => food.id === "quinoa_dry");
    if (!dryQuinoa) return item;
    const dry = scaleFoodEntry(dryQuinoa, item.estimated_grams);
    return {
      ...item,
      ...dry,
      portion_label: `${item.estimated_grams} g dry`,
      cooked_state_note: "dry weight"
    };
  }) ?? [];
  const visionTotals = visionItems.reduce((totals, item) => ({
    kcal: totals.kcal + item.kcal,
    protein_g: totals.protein_g + item.protein_g,
    carbs_g: totals.carbs_g + item.carbs_g,
    fat_g: totals.fat_g + item.fat_g,
    sfa_g: totals.sfa_g + item.sfa_g,
    fiber_g: totals.fiber_g + item.fiber_g,
    soluble_fiber_g: totals.soluble_fiber_g + item.soluble_fiber_g
  }), { kcal: 0, protein_g: 0, carbs_g: 0, fat_g: 0, sfa_g: 0, fiber_g: 0, soluble_fiber_g: 0 });
  const editPhotoPlate = () => {
    const scanned = visionItems.flatMap((item) => {
      const food = foods.find((f) => f.id === item.food_id);
      return food ? [scaleFoodEntry(food, item.estimated_grams)] : [];
    });
    setEditingPhoto(true);
    setHasSelection(false);
    setPlateItems(scanned);
    setTab("manual");
    setManualMode("database");
    setVisionModalOpen(false);
  };
  const submitVisionResult = async () => {
    if (!visionResult || visionResult.is_placeholder || busy || visionResult.mode === "scale") return;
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
      if (visionResult.mode !== "meal" || !visionItems.length || visionItems.some((i) => i.estimated_grams <= 0)) return;
      await onLogFood({
        meal_slot: mealSlot,
        source: "vision",
        ...attachment,
        catalog_portions: visionItems.map((it) => ({ food_id: it.food_id, grams: it.estimated_grams })),
        total_kcal: Math.round(visionTotals.kcal),
        total_protein_g: Number(visionTotals.protein_g.toFixed(1)),
        total_carbs_g: Number(visionTotals.carbs_g.toFixed(1)),
        total_fat_g: Number(visionTotals.fat_g.toFixed(1)),
        total_sfa_g: Number(visionTotals.sfa_g.toFixed(2)),
        total_fiber_g: Number(visionTotals.fiber_g.toFixed(1)),
        total_soluble_fiber_g: Number(visionTotals.soluble_fiber_g.toFixed(1)),
        total_epa_dha_mg: 0,
        cooked_state_confirmed: visionResult.requires_cooked_dry_confirmation ? cookedDryChoice : void 0,
        items: visionItems.map((it) => ({
          food_id: it.food_id,
          name: it.name,
          grams: it.estimated_grams,
          kcal: it.kcal
        }))
      });
      setVisionModalOpen(false);
      onClose();
    } catch (failure) {
      setSaveError(failure instanceof Error ? failure.message : "Could not save this entry. Please retry.");
    } finally {
      setBusy(false);
    }
  };
  const logLabelOnce = async (payload) => {
    if (onSaveLabel) return onSaveLabel({ ...payload, meal_slot: mealSlot });
    const grams2 = Number(payload.grams);
    const scale = (key) => Number(payload[key] ?? 0) * grams2 / 100;
    await onLogFood({
      meal_slot: mealSlot,
      source: payload.source,
      total_kcal: scale("kcal_per_100g"),
      total_protein_g: scale("protein_per_100g"),
      total_carbs_g: scale("carbs_per_100g"),
      total_fat_g: scale("fat_per_100g"),
      total_sfa_g: scale("sfa_per_100g"),
      total_fiber_g: scale("fiber_per_100g"),
      total_soluble_fiber_g: scale("soluble_fiber_per_100g"),
      total_epa_dha_mg: scale("epa_dha_mg_per_100g"),
      items: [{
        name: payload.name,
        category: payload.category,
        grams: grams2,
        kcal: scale("kcal_per_100g"),
        sugar_g: scale("total_sugar_per_100g"),
        added_sugar_g: scale("added_sugar_per_100g"),
        sodium_mg: scale("sodium_mg_per_100g"),
        nova_group: payload.nova_group,
        additives: payload.additives,
        ingredients_text: payload.ingredients_text
      }]
    });
  };
  const footerNode = tab === "manual" && manualMode === "database" ? /* @__PURE__ */ jsxs7("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
    /* @__PURE__ */ jsxs7(
      "select",
      {
        "aria-label": "Meal slot",
        value: mealSlot,
        onChange: (e) => setMealSlot(e.target.value),
        className: "somatic-select",
        style: { width: 102, flexShrink: 0 },
        children: [
          /* @__PURE__ */ jsx7("option", { value: "meal_1", children: "Meal 1" }),
          /* @__PURE__ */ jsx7("option", { value: "meal_2", children: "Meal 2" }),
          /* @__PURE__ */ jsx7("option", { value: "meal_3", children: "Meal 3" }),
          /* @__PURE__ */ jsx7("option", { value: "snack", children: "Snack" })
        ]
      }
    ),
    /* @__PURE__ */ jsx7(
      "button",
      {
        type: "button",
        disabled: busy || !activeItems.length || hasSelection && grams <= 0,
        onClick: submitWeighedPlate,
        className: "somatic-btn-primary",
        style: { flex: 1 },
        children: busy ? "Saving\u2026" : !activeItems.length ? "Choose a food" : plateItems.length ? `Log Plate (${activeItems.length} \xB7 ${Math.round(plateTotals.kcal)} kcal)` : `Save ${currentScaled.grams} g \xB7 ${currentScaled.kcal} kcal`
      }
    )
  ] }) : void 0;
  return /* @__PURE__ */ jsxs7(SomaticModal, { open, onClose, title: tab === "water" ? "Log a drink" : "Log a meal", footer: footerNode, children: [
    saveError && /* @__PURE__ */ jsx7("p", { role: "alert", className: "somatic-banner-rust", children: saveError }),
    /* @__PURE__ */ jsx7("div", { className: "somatic-section-tabs", "aria-label": "Logging method", children: ["manual", "photo", "blueprint", "water"].map((id, i) => /* @__PURE__ */ jsx7("button", { type: "button", disabled: visionBusy || busy, "aria-pressed": tab === id, onClick: () => setTab(id), children: ["Foods", "Photo", "Meals", "Water"][i] }, id)) }),
    tab === "photo" && /* @__PURE__ */ jsxs7("section", { className: "somatic-photo-step", children: [
      photoPreview ? /* @__PURE__ */ jsx7("img", { src: photoPreview, alt: "Selected meal" }) : /* @__PURE__ */ jsx7(CameraUploadIcon, { size: 34 }),
      /* @__PURE__ */ jsx7("h3", { children: "Photograph your meal" }),
      /* @__PURE__ */ jsx7("p", { children: "Include the whole plate. You can correct the foods and portions before saving." }),
      /* @__PURE__ */ jsxs7("label", { className: "somatic-btn-primary", children: [
        "Take meal photo",
        /* @__PURE__ */ jsx7(
          "input",
          {
            "aria-label": "Take meal photo",
            type: "file",
            accept: "image/*",
            capture: "environment",
            disabled: visionBusy,
            className: "somatic-visually-hidden",
            onChange: (event) => void handleQuickVisionFile(event)
          }
        )
      ] }),
      /* @__PURE__ */ jsxs7("label", { className: "somatic-btn", children: [
        "Choose from photos",
        /* @__PURE__ */ jsx7(
          "input",
          {
            "aria-label": "Choose from photos",
            type: "file",
            accept: "image/*",
            disabled: visionBusy,
            className: "somatic-visually-hidden",
            onChange: (event) => void handleQuickVisionFile(event)
          }
        )
      ] }),
      visionBusy && /* @__PURE__ */ jsx7("p", { role: "status", children: "Identifying foods on your gateway\u2026" }),
      visionError && /* @__PURE__ */ jsxs7(Fragment2, { children: [
        /* @__PURE__ */ jsx7("p", { role: "alert", children: visionError }),
        /* @__PURE__ */ jsx7("button", { className: "somatic-btn", onClick: () => {
          setEditingPhoto(Boolean(photoPreview));
          setManualMode("database");
          setTab("manual");
        }, children: "Choose foods manually" })
      ] })
    ] }),
    tab === "water" && visionError && /* @__PURE__ */ jsx7("p", { className: "somatic-banner-rust", role: "alert", children: visionError }),
    tab === "water" && /* @__PURE__ */ jsxs7("div", { style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
      /* @__PURE__ */ jsx7("div", { className: "somatic-grid-3", children: [250, 500, 750].map((ml) => /* @__PURE__ */ jsxs7(
        "button",
        {
          type: "button",
          disabled: busy,
          onClick: () => void logWater(ml, "water"),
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
      /* @__PURE__ */ jsxs7("div", { className: "somatic-grid-2", children: [
        /* @__PURE__ */ jsxs7(
          "button",
          {
            type: "button",
            disabled: busy,
            onClick: () => void logWater(300, "green_tea"),
            className: "somatic-btn somatic-btn-compact",
            children: [
              /* @__PURE__ */ jsx7(TeaLeafIcon, { size: 14 }),
              /* @__PURE__ */ jsx7("span", { children: "Green Tea +300" })
            ]
          }
        ),
        /* @__PURE__ */ jsxs7(
          "button",
          {
            type: "button",
            disabled: busy,
            onClick: () => void logWater(200, "black_coffee"),
            className: "somatic-btn somatic-btn-compact",
            style: {
              borderColor: isAfterCaffeineCutoff ? "var(--s-rust)" : void 0,
              color: isAfterCaffeineCutoff ? "var(--s-rust)" : void 0
            },
            children: [
              /* @__PURE__ */ jsx7(CoffeeCupIcon, { size: 14 }),
              /* @__PURE__ */ jsx7("span", { children: "Coffee +200" })
            ]
          }
        )
      ] }),
      isAfterCaffeineCutoff && /* @__PURE__ */ jsx7("div", { style: { fontSize: 10, color: "var(--s-rust)", textAlign: "right" }, children: "Note: Past 14:00 caffeine guardrail" })
    ] }),
    tab === "blueprint" && /* @__PURE__ */ jsxs7("div", { className: "somatic-quick-stack", children: [
      plannedMealsToday.length > 0 && onLogPlannedMeal && /* @__PURE__ */ jsxs7("section", { className: "somatic-quick-stack", "aria-label": "Scheduled Plan", children: [
        /* @__PURE__ */ jsx7("h3", { className: "somatic-quick-label", children: "Planned meals" }),
        plannedMealsToday.map((meal) => {
          const Icon = mealIcon(meal);
          const canUndo = undoMeal?.entryId === meal.id;
          const logged = meal.logged_today || canUndo;
          return /* @__PURE__ */ jsxs7("article", { className: "somatic-meal-row", children: [
            /* @__PURE__ */ jsx7("span", { className: "somatic-icon-tile", children: /* @__PURE__ */ jsx7(Icon, {}) }),
            /* @__PURE__ */ jsxs7("div", { className: "somatic-meal-copy", children: [
              /* @__PURE__ */ jsx7("strong", { children: meal.title.replace(/^(?:Day \d+|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s*[:·–-]?\s*/i, "") }),
              /* @__PURE__ */ jsxs7("span", { className: "somatic-meal-macros", children: [
                Math.round(meal.kcal),
                " kcal \xB7 ",
                Math.round(meal.protein_g),
                "g P \xB7 ",
                meal.sfa_g.toFixed(1),
                "g SFA"
              ] })
            ] }),
            /* @__PURE__ */ jsxs7("div", { className: "somatic-meal-actions", children: [
              /* @__PURE__ */ jsx7("button", { type: "button", className: "somatic-log-pill", "data-logged": logged, disabled: busy || logged, onClick: async () => {
                setBusy(true);
                try {
                  const result = await onLogPlannedMeal(meal.id);
                  if (result && "foodLogId" in result && result.foodLogId && onUndoPlannedMeal) {
                    setUndoMeal({ entryId: meal.id, logId: result.foodLogId });
                  }
                } catch (failure) {
                  setSaveError(failure instanceof Error ? failure.message : "Meal could not be saved.");
                } finally {
                  setBusy(false);
                }
              }, children: logged ? "Logged \u2713" : "Log \u2192" }),
              canUndo && onUndoPlannedMeal && /* @__PURE__ */ jsx7("button", { type: "button", className: "somatic-undo-link", disabled: busy, onClick: async () => {
                setBusy(true);
                try {
                  await onUndoPlannedMeal(undoMeal.logId);
                  setUndoMeal(null);
                } catch {
                } finally {
                  setBusy(false);
                }
              }, children: "Undo" })
            ] })
          ] }, meal.id);
        })
      ] }),
      /* @__PURE__ */ jsxs7("section", { className: "somatic-quick-stack", "aria-label": "Saved meals", children: [
        /* @__PURE__ */ jsx7("h3", { className: "somatic-quick-label", children: "Saved meals" }),
        /* @__PURE__ */ jsxs7("article", { className: "somatic-meal-row somatic-blueprint-row", children: [
          /* @__PURE__ */ jsx7("span", { className: "somatic-icon-tile", children: /* @__PURE__ */ jsx7(MealEggsIcon, {}) }),
          /* @__PURE__ */ jsxs7("div", { className: "somatic-meal-copy", children: [
            /* @__PURE__ */ jsx7("strong", { children: "Core Blueprint \xB7 Eggs, Potatoes & Hummus" }),
            /* @__PURE__ */ jsx7("div", { className: "somatic-inline-options", "aria-label": "Core Blueprint variant", children: [2, 4].map((eggs, index) => /* @__PURE__ */ jsxs7("button", { type: "button", "aria-pressed": coreVariant === index, onClick: () => setCoreVariant(index), children: [
              eggs,
              " Eggs"
            ] }, eggs)) }),
            /* @__PURE__ */ jsxs7("span", { className: "somatic-meal-macros", children: [
              coreMeal.kcal,
              " kcal \xB7 ",
              coreMeal.protein_g,
              "g P \xB7 ",
              coreMeal.carbs_g,
              "g C \xB7 ",
              coreMeal.fat_g,
              "g F \xB7 ",
              coreMeal.sfa_g,
              "g SFA"
            ] }),
            /* @__PURE__ */ jsxs7("details", { className: "somatic-blueprint-items", children: [
              /* @__PURE__ */ jsxs7("summary", { children: [
                coreMeal.items?.length ?? 0,
                " items"
              ] }),
              /* @__PURE__ */ jsx7("ul", { children: coreMeal.items?.map((item) => /* @__PURE__ */ jsxs7("li", { children: [
                item.name,
                " \xB7 ",
                item.grams,
                "g"
              ] }, item.food_id)) })
            ] })
          ] }),
          /* @__PURE__ */ jsxs7("div", { className: "somatic-meal-actions", children: [
            /* @__PURE__ */ jsx7("button", { type: "button", className: "somatic-log-pill", disabled: busy, onClick: () => void submitBlueprint(coreMeal), children: "Log" }),
            /* @__PURE__ */ jsxs7("button", { type: "button", className: "somatic-log-pill somatic-log-pill-secondary", onClick: () => {
              setPlateItems((previous) => [...previous, ...(coreMeal.items ?? []).flatMap((item) => {
                const entry = foods.find((food) => food.id === item.food_id);
                return entry ? [scaleFoodEntry(entry, item.grams)] : [];
              })]);
              setHasSelection(false);
              setMealSlot(coreMeal.slot === "supplement" ? "snack" : coreMeal.slot);
              setManualMode("database");
              setTab("manual");
            }, children: [
              /* @__PURE__ */ jsx7(MealEggsIcon, { size: 14 }),
              " + Plate"
            ] })
          ] })
        ] })
      ] })
    ] }),
    tab === "manual" && /* @__PURE__ */ jsxs7("div", { style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
      /* @__PURE__ */ jsxs7("div", { className: "somatic-grid-2", children: [
        /* @__PURE__ */ jsxs7(
          "button",
          {
            type: "button",
            onClick: () => setManualMode("database"),
            className: `somatic-seg-btn ${manualMode === "database" ? "somatic-seg-btn-active" : ""}`,
            children: [
              /* @__PURE__ */ jsx7(ScaleIcon, { size: 13 }),
              /* @__PURE__ */ jsx7("span", { children: "Food DB" })
            ]
          }
        ),
        /* @__PURE__ */ jsxs7(
          "button",
          {
            type: "button",
            onClick: () => {
              setManualMode("custom");
            },
            className: `somatic-seg-btn ${manualMode === "custom" ? "somatic-seg-btn-active" : ""}`,
            children: [
              /* @__PURE__ */ jsx7(CameraUploadIcon, { size: 13 }),
              /* @__PURE__ */ jsx7("span", { children: "Custom / Label" })
            ]
          }
        )
      ] }),
      manualMode === "database" ? /* @__PURE__ */ jsxs7(Fragment2, { children: [
        /* @__PURE__ */ jsxs7("details", { children: [
          /* @__PURE__ */ jsx7("summary", { className: "somatic-quick-label", children: "Frequent foods" }),
          /* @__PURE__ */ jsx7("div", { className: "somatic-pinned-strip", "aria-label": "Pinned staples", children: FRIDGE_QUICK_PICKS.map((pick) => {
            const food = foods.find((item) => item.id === pick.id);
            const Icon = getFoodIcon(food?.iconKey, food?.category);
            return /* @__PURE__ */ jsxs7(
              "button",
              {
                type: "button",
                "aria-pressed": hasSelection && (selectedFood.id === pick.id || selectedFood.pair_id === pick.id),
                className: "somatic-chip",
                onClick: () => {
                  selectFood(pick.id);
                  weightInput.current?.focus();
                },
                children: [
                  /* @__PURE__ */ jsx7(Icon, { size: 14 }),
                  " ",
                  pick.label
                ]
              },
              pick.id
            );
          }) })
        ] }),
        /* @__PURE__ */ jsxs7("section", { className: "somatic-food-picker", "aria-label": "Food Database", children: [
          /* @__PURE__ */ jsx7(
            "input",
            {
              type: "search",
              "aria-label": "Search food database",
              placeholder: `Search ${foods.length} foods\u2026`,
              value: searchQuery,
              onChange: (event) => setSearchQuery(event.target.value),
              className: "somatic-input"
            }
          ),
          /* @__PURE__ */ jsx7("div", { className: "somatic-food-tabs", "aria-label": "Food categories", children: CATEGORIES.map(({ id, label }) => {
            const Icon = id === "all" ? MealPlateIcon : getFoodIcon(void 0, id);
            return /* @__PURE__ */ jsxs7("button", { type: "button", "aria-pressed": category === id, onClick: () => setCategory(id), children: [
              /* @__PURE__ */ jsx7(Icon, { size: 14 }),
              " ",
              label
            ] }, id);
          }) }),
          /* @__PURE__ */ jsxs7("div", { className: "somatic-food-list", "aria-label": "Matching foods", children: [
            filteredFoods.length === 0 && /* @__PURE__ */ jsx7("p", { children: "No foods match these filters." }),
            filteredFoods.map((food) => {
              const Icon = getFoodIcon(food.iconKey, food.category);
              const badge = food.badge ?? (food.supports_cooked_dry ? food.id.endsWith("_dry") ? "Dry" : "Cooked" : "");
              return /* @__PURE__ */ jsxs7("button", { type: "button", className: "somatic-food-row", "aria-pressed": hasSelection && food.id === selectedFood.id, onClick: () => selectFood(food.id, true), children: [
                /* @__PURE__ */ jsx7("span", { className: "somatic-icon-tile", children: /* @__PURE__ */ jsx7(Icon, {}) }),
                /* @__PURE__ */ jsxs7("span", { className: "somatic-food-name", children: [
                  /* @__PURE__ */ jsx7("strong", { children: food.pickerName ?? food.name }),
                  badge && /* @__PURE__ */ jsx7("small", { children: badge })
                ] }),
                /* @__PURE__ */ jsxs7("span", { className: "somatic-food-density", children: [
                  food.kcal,
                  " kcal \xB7 ",
                  food.protein_g,
                  "g P",
                  /* @__PURE__ */ jsx7("small", { children: " / 100g" })
                ] })
              ] }, food.id);
            })
          ] })
        ] }),
        hasSelection && /* @__PURE__ */ jsxs7(Fragment2, { children: [
          /* @__PURE__ */ jsxs7("section", { className: "somatic-weight-control", "aria-label": "Portion weight", children: [
            /* @__PURE__ */ jsxs7("span", { className: "somatic-weight-food", children: [
              /* @__PURE__ */ jsx7(SelectedIcon, { size: 15 }),
              " ",
              selectedFood.pickerName ?? selectedFood.name
            ] }),
            /* @__PURE__ */ jsxs7("label", { className: "somatic-weight-heading", children: [
              /* @__PURE__ */ jsx7("span", { children: "Weight (g)" }),
              /* @__PURE__ */ jsxs7("span", { children: [
                /* @__PURE__ */ jsx7(
                  "input",
                  {
                    ref: weightInput,
                    type: "number",
                    inputMode: "decimal",
                    min: 0,
                    max: weightMax,
                    step: "any",
                    value: grams || "",
                    onChange: (event) => setGrams(Math.max(0, Math.min(weightMax, Number(event.target.value)))),
                    className: "somatic-input somatic-mono"
                  }
                ),
                " ",
                /* @__PURE__ */ jsx7("span", { "aria-hidden": "true", children: "g" })
              ] })
            ] }),
            /* @__PURE__ */ jsx7(
              "input",
              {
                type: "range",
                "aria-label": "Weight slider",
                "aria-valuetext": `${grams} grams`,
                min: 0,
                max: weightMax,
                step: weightStep,
                value: grams,
                className: "somatic-weight-slider",
                style: { "--weight-pct": `${grams / weightMax * 100}%` },
                onChange: (event) => setGrams(Number(event.target.value))
              }
            ),
            /* @__PURE__ */ jsx7("div", { className: "somatic-portions", children: weightPresets.map((preset) => /* @__PURE__ */ jsx7(
              "button",
              {
                type: "button",
                "aria-pressed": grams === preset.value,
                onClick: () => setGrams(preset.value),
                className: "somatic-chip somatic-mono",
                children: preset.label
              },
              preset.value
            )) })
          ] }),
          selectedFood.supports_cooked_dry && /* @__PURE__ */ jsxs7("div", { className: "somatic-banner-amber", style: { padding: 10 }, children: [
            /* @__PURE__ */ jsxs7("div", { style: { fontWeight: 600, color: "var(--s-amber)", marginBottom: 6, fontSize: 11 }, children: [
              "Cooked vs. Dry Safeguard (",
              selectedFood.dry_multiplier,
              "\xD7 water absorption)"
            ] }),
            /* @__PURE__ */ jsxs7("div", { className: "somatic-grid-2", children: [
              /* @__PURE__ */ jsx7(
                "button",
                {
                  type: "button",
                  onClick: () => toggleCookedDry("cooked"),
                  className: !selectedFood.id.endsWith("_dry") ? "somatic-btn-primary" : "somatic-btn",
                  style: { fontSize: 11, minHeight: 36 },
                  children: "Cooked"
                }
              ),
              /* @__PURE__ */ jsx7(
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
          /* @__PURE__ */ jsxs7(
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
                /* @__PURE__ */ jsxs7("div", { className: "somatic-mono", style: { fontSize: 11, lineHeight: 1.45, minWidth: 0, flex: 1 }, children: [
                  /* @__PURE__ */ jsxs7("strong", { className: "somatic-live-kcal", children: [
                    currentScaled.kcal,
                    " kcal"
                  ] }, `${selectedFood.id}-${grams}`),
                  " \xB7 ",
                  currentScaled.protein_g,
                  "g P \xB7 ",
                  currentScaled.carbs_g,
                  "g C \xB7 ",
                  currentScaled.fat_g,
                  "g F",
                  /* @__PURE__ */ jsxs7("div", { style: { color: "var(--s-muted)", fontSize: 10 }, children: [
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
                /* @__PURE__ */ jsx7(
                  "button",
                  {
                    type: "button",
                    disabled: grams <= 0,
                    onClick: addCurrentToPlate,
                    className: "somatic-btn somatic-btn-compact",
                    style: { flexShrink: 0, borderColor: "var(--s-sage)", color: "var(--s-sage)" },
                    children: "Add to plate"
                  }
                )
              ]
            }
          )
        ] }),
        plateItems.length > 0 && /* @__PURE__ */ jsxs7("div", { style: { display: "flex", flexDirection: "column", gap: 5, maxHeight: 110, overflowY: "auto" }, children: [
          /* @__PURE__ */ jsxs7("div", { style: { fontSize: 11, fontWeight: 600, color: "var(--s-muted)" }, children: [
            "Plate Items (",
            plateItems.length,
            ")"
          ] }),
          plateItems.map((it, idx) => /* @__PURE__ */ jsxs7(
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
                /* @__PURE__ */ jsxs7("span", { style: { minWidth: 0, flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: [
                  /* @__PURE__ */ jsxs7("strong", { children: [
                    it.grams,
                    "g"
                  ] }),
                  " ",
                  it.name,
                  " (",
                  it.kcal,
                  " kcal)"
                ] }),
                /* @__PURE__ */ jsx7(
                  "button",
                  {
                    type: "button",
                    "aria-label": "Remove " + it.name,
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
      ] }) : /* @__PURE__ */ jsx7(
        LabelCapture,
        {
          foods,
          seed: null,
          onUploadLabel,
          onSave: onSaveLabel ? (payload) => onSaveLabel({ ...payload, meal_slot: mealSlot }) : void 0,
          onLogOnce: logLabelOnce,
          onAnalyze: async (request) => {
            const result = await requestVision(request);
            if (request.mode !== "label") {
              setPhotoPreview(request.image_base64);
              openVisionPreview(result);
            }
            return result.is_placeholder ? null : result.label_nutrition;
          },
          onComplete: () => {
            onClose();
          }
        }
      )
    ] }),
    /* @__PURE__ */ jsx7(
      SomaticModal,
      {
        open: visionModalOpen,
        onClose: () => setVisionModalOpen(false),
        title: visionResult?.mode === "meal" ? "Review your meal" : "Photo result",
        maxWidth: 500,
        footer: visionResult && /* @__PURE__ */ jsxs7("div", { style: { display: "flex", flexWrap: "wrap", gap: 8 }, children: [
          /* @__PURE__ */ jsx7(
            "button",
            {
              type: "button",
              onClick: () => setVisionModalOpen(false),
              className: "somatic-btn-ghost",
              children: "Close"
            }
          ),
          visionResult.mode === "meal" && /* @__PURE__ */ jsx7(
            "button",
            {
              type: "button",
              onClick: editPhotoPlate,
              className: "somatic-btn",
              style: { fontSize: 12 },
              children: visionItems.length ? "Edit foods" : "Choose foods"
            }
          ),
          !visionResult.is_placeholder && (visionResult.water_estimate || visionItems.length > 0) && visionResult.mode !== "scale" && /* @__PURE__ */ jsx7(
            "button",
            {
              type: "button",
              disabled: busy || visionItems.some((i) => i.estimated_grams <= 0),
              onClick: () => void submitVisionResult(),
              className: "somatic-btn-primary",
              style: { flex: 1 },
              children: visionResult.mode === "water" && visionResult.water_estimate ? `Log +${visionResult.water_estimate.amount_ml} ml` : "Save meal"
            }
          )
        ] }),
        children: visionResult && /* @__PURE__ */ jsxs7("div", { style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
          /* @__PURE__ */ jsx7("p", { className: "somatic-help", children: visionResult.summary }),
          visionResult.mode === "meal" && photoPreview && /* @__PURE__ */ jsxs7("label", { children: [
            /* @__PURE__ */ jsx7("input", { type: "checkbox", checked: keepPhoto, onChange: (event) => setKeepPhoto(event.target.checked) }),
            " Keep the photo in my diary"
          ] }),
          saveError && /* @__PURE__ */ jsx7("p", { role: "alert", children: saveError }),
          visionResult.requires_cooked_dry_confirmation && /* @__PURE__ */ jsxs7("div", { style: { padding: "10px 12px", borderRadius: 12, border: "1px solid var(--s-amber)", background: "var(--s-bg)", display: "flex", flexDirection: "column", gap: 6 }, children: [
            /* @__PURE__ */ jsx7("div", { style: { fontSize: 11, fontWeight: 700, color: "var(--s-amber)" }, children: "How was the quinoa weighed?" }),
            /* @__PURE__ */ jsxs7("div", { style: { display: "flex", gap: 6 }, children: [
              /* @__PURE__ */ jsx7(
                "button",
                {
                  type: "button",
                  onClick: () => setCookedDryChoice("cooked"),
                  className: `somatic-chip ${cookedDryChoice === "cooked" ? "somatic-chip-active" : ""}`,
                  style: { flex: 1, minHeight: 36, fontSize: 11 },
                  children: "Cooked Weight (1\xD7)"
                }
              ),
              /* @__PURE__ */ jsx7(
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
          visionItems.length > 0 && /* @__PURE__ */ jsxs7("div", { style: { display: "flex", flexDirection: "column", gap: 6 }, children: [
            /* @__PURE__ */ jsxs7("div", { style: { fontSize: 11, fontWeight: 700, color: "var(--s-muted)" }, children: [
              "Detected Plate Items (",
              visionItems.length,
              ")"
            ] }),
            visionItems.map((it, index) => /* @__PURE__ */ jsxs7(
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
                  /* @__PURE__ */ jsxs7("div", { style: { minWidth: 0 }, children: [
                    /* @__PURE__ */ jsx7("div", { style: { fontSize: 12, fontWeight: 600 }, children: it.name }),
                    /* @__PURE__ */ jsx7("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: /* @__PURE__ */ jsxs7("label", { children: [
                      "Portion (g) ",
                      /* @__PURE__ */ jsx7(
                        "input",
                        {
                          "aria-label": "Grams of " + it.name,
                          type: "number",
                          inputMode: "decimal",
                          step: "any",
                          value: it.estimated_grams || "",
                          min: 0.01,
                          max: 5e3,
                          className: "somatic-input",
                          onChange: (event) => {
                            const grams2 = Math.min(5e3, Math.max(0, Number(event.target.value)));
                            setVisionResult((prev) => prev && { ...prev, detected_items: prev.detected_items.map((row, i) => {
                              const food = foods.find((f) => f.id === row.food_id);
                              return i === index && food ? { ...row, ...scaleFoodEntry(food, grams2), estimated_grams: grams2 } : row;
                            }) });
                          }
                        }
                      )
                    ] }) })
                  ] }),
                  /* @__PURE__ */ jsxs7("div", { style: { textAlign: "right", flexShrink: 0 }, children: [
                    /* @__PURE__ */ jsxs7("div", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 700, color: "var(--s-sage)" }, children: [
                      Math.round(it.kcal),
                      " kcal"
                    ] }),
                    /* @__PURE__ */ jsx7(
                      "button",
                      {
                        type: "button",
                        className: "somatic-chip",
                        "aria-label": "Remove " + it.name,
                        onClick: () => setVisionResult((prev) => prev && { ...prev, detected_items: prev.detected_items.filter((_, i) => i !== index) }),
                        children: "Remove"
                      }
                    )
                  ] })
                ]
              },
              index
            )),
            /* @__PURE__ */ jsxs7("div", { className: "somatic-mono", style: { fontSize: 11, padding: "6px 10px", borderRadius: 10, background: "var(--s-bg)", border: "1px solid var(--s-border)", display: "flex", justifyContent: "space-between" }, children: [
              /* @__PURE__ */ jsx7("span", { children: "Total" }),
              /* @__PURE__ */ jsxs7("span", { children: [
                Math.round(visionTotals.kcal),
                " kcal \xB7 ",
                Number(visionTotals.protein_g.toFixed(1)),
                "g P \xB7 ",
                Number(visionTotals.carbs_g.toFixed(1)),
                "g C \xB7 ",
                Number(visionTotals.fat_g.toFixed(1)),
                "g F"
              ] })
            ] })
          ] }),
          visionResult.water_estimate && /* @__PURE__ */ jsxs7("div", { style: { padding: "10px 12px", borderRadius: 12, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: [
            /* @__PURE__ */ jsxs7("div", { style: { fontSize: 13, fontWeight: 700 }, children: [
              visionResult.water_estimate.amount_ml,
              " ml (",
              visionResult.water_estimate.beverage_type,
              ")"
            ] }),
            /* @__PURE__ */ jsxs7("div", { style: { fontSize: 11, color: "var(--s-muted)", marginTop: 2 }, children: [
              "Container: ",
              visionResult.water_estimate.container_type,
              " \xB7 Confidence ",
              Math.round(visionResult.water_estimate.confidence * 100),
              "%"
            ] })
          ] }),
          visionResult.label_nutrition && /* @__PURE__ */ jsxs7("div", { style: { padding: "10px 12px", borderRadius: 12, border: "1px solid var(--s-border)", background: "var(--s-bg)", display: "flex", flexDirection: "column", gap: 4 }, children: [
            /* @__PURE__ */ jsx7("div", { style: { fontSize: 13, fontWeight: 700 }, children: visionResult.label_nutrition.product_name }),
            /* @__PURE__ */ jsxs7("div", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-sage)" }, children: [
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
            /* @__PURE__ */ jsxs7("div", { style: { fontSize: 11, color: "var(--s-muted)" }, children: [
              "Default serving: ",
              visionResult.label_nutrition.serving_grams,
              "g \xB7 NOVA ",
              visionResult.label_nutrition.nova_group
            ] })
          ] }),
          visionResult.scale_reading && /* @__PURE__ */ jsxs7("div", { style: { padding: "10px 12px", borderRadius: 12, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: [
            /* @__PURE__ */ jsxs7("div", { className: "somatic-mono", style: { fontSize: 22, fontWeight: 700, color: "var(--s-sage)" }, children: [
              visionResult.scale_reading.weight_kg,
              " ",
              visionResult.scale_reading.unit
            ] }),
            /* @__PURE__ */ jsxs7("div", { style: { fontSize: 11, color: "var(--s-muted)" }, children: [
              "Confidence ",
              Math.round(visionResult.scale_reading.confidence * 100),
              "%"
            ] })
          ] }),
          visionResult.warnings.length > 0 && /* @__PURE__ */ jsx7("div", { style: { display: "flex", flexDirection: "column", gap: 4 }, children: visionResult.warnings.map((w, i) => /* @__PURE__ */ jsxs7("div", { style: { fontSize: 11, color: "var(--s-muted)", lineHeight: 1.4 }, children: [
            "\u2022 ",
            w
          ] }, i)) })
        ] })
      }
    )
  ] });
}

// src/components/DayJournal.tsx
import { useState as useState4 } from "react";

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
var strengthExercises = /* @__PURE__ */ new Map();
for (const day of HOME_STRENGTH_DAYS) {
  for (const superset of day.supersets) {
    for (const exercise of superset.exercises) {
      if (strengthExercises.has(exercise.id)) continue;
      strengthExercises.set(exercise.id, {
        id: exercise.id,
        name: exercise.name,
        modality: "rt_a",
        met: exercise.met,
        default_min: exercise.defaultMin,
        primary_muscles: exercise.primary_muscles,
        secondary_muscles: exercise.secondary_muscles
      });
    }
  }
}
var EXERCISE_CATALOG = [
  ...strengthExercises.values(),
  {
    id: "tva_vacuum",
    name: "TVA Isometric Stomach Vacuums",
    modality: "tva_vacuum",
    met: 2.2,
    default_min: 8,
    primary_muscles: ["tva_core", "obliques"],
    secondary_muscles: ["abs_rectus"]
  },
  {
    id: "zone2_incline",
    name: "Zone 2 Brisk Walk / Commute",
    modality: "zone2_mict",
    met: 4.8,
    default_min: 40,
    primary_muscles: ["calves", "glutes", "tibialis"],
    secondary_muscles: ["hamstrings", "quads"]
  },
  {
    id: "soccer_football",
    name: "Soccer / Football Match",
    modality: "outdoor_zone2",
    met: 7,
    default_min: 60,
    primary_muscles: ["quads", "hamstrings", "calves", "glutes"],
    secondary_muscles: ["tibialis", "obliques", "tva_core"]
  },
  {
    id: "padel_tennis",
    name: "Padel / Tennis",
    modality: "outdoor_zone2",
    met: 6,
    default_min: 60,
    primary_muscles: ["forearms", "side_delts", "calves", "quads"],
    secondary_muscles: ["obliques", "rear_delts", "glutes"]
  },
  {
    id: "swimming",
    name: "Lap Swimming",
    modality: "outdoor_zone2",
    met: 6.5,
    default_min: 40,
    primary_muscles: ["lats", "front_delts", "triceps", "abs_rectus"],
    secondary_muscles: ["chest", "rear_delts", "quads", "calves"]
  }
];

// src/components/DayJournal.tsx
import { Fragment as Fragment3, jsx as jsx8, jsxs as jsxs8 } from "react/jsx-runtime";
function DayJournal({ state, onRemove }) {
  const [selectedPhoto, setSelectedPhoto] = useState4(null);
  const [confirm, setConfirm] = useState4(null);
  const [busy, setBusy] = useState4(false);
  const entries = [
    ...state.food_today.map((f) => ({
      photo: f.photo_uri?.startsWith("/apps/somatic/api/uploads/meals/") ? f.photo_uri : null,
      id: f.id,
      time: f.timestamp,
      endpoint: "food/delete",
      Icon: PlateMealIcon,
      name: f.items?.map((i) => (i.grams ? i.grams + " g " : "") + i.name).join(", ") || f.meal_slot.replaceAll("_", " "),
      detail: Math.round(f.total_kcal) + " kcal \xB7 " + Math.round(f.total_protein_g) + " g protein"
    })),
    ...state.water_today.map((w) => ({
      photo: null,
      id: w.id,
      time: w.timestamp,
      endpoint: "water/delete",
      Icon: WaterDropIcon,
      name: w.beverage_type.replaceAll("_", " "),
      detail: w.amount_ml + " ml"
    })),
    ...state.workouts_14d.filter((w) => w.date === state.today).map((w) => ({
      photo: null,
      id: w.id,
      time: w.created_at ?? "",
      endpoint: "workout/delete",
      Icon: TrainNavIcon,
      name: w.exercises?.map((e) => e.name).filter(Boolean).join(", ") || EXERCISE_CATALOG.find((e) => e.id === w.exercise_id)?.name || w.modality.replaceAll("_", " "),
      detail: [w.duration_min + " min", ...(w.exercises ?? []).map(
        (e) => e.sets && e.reps ? ((w.exercises?.length ?? 0) > 1 && e.name ? e.name + ": " : "") + e.sets + " \xD7 " + e.reps + (e.weight_kg ? " at " + e.weight_kg + " kg" : "") : ""
      ).filter(Boolean)].join(" \xB7 ")
    }))
  ].sort((a, b) => b.time.localeCompare(a.time));
  return /* @__PURE__ */ jsxs8("section", { className: "somatic-journal", children: [
    /* @__PURE__ */ jsxs8("h2", { children: [
      "Day log ",
      /* @__PURE__ */ jsx8("span", { children: entries.length })
    ] }),
    !entries.length && /* @__PURE__ */ jsx8("p", { children: "Your meals, drinks and activities will appear here as you log them." }),
    entries.map(({ id, endpoint, Icon, name, detail, photo }) => /* @__PURE__ */ jsxs8("article", { children: [
      photo ? /* @__PURE__ */ jsx8("button", { className: "somatic-photo-thumb", "aria-label": "View photo of " + name, onClick: () => setSelectedPhoto(photo), children: /* @__PURE__ */ jsx8("img", { src: photo, alt: "", width: "48", height: "48", loading: "lazy" }) }) : /* @__PURE__ */ jsx8(Icon, { size: 20 }),
      /* @__PURE__ */ jsxs8("div", { children: [
        /* @__PURE__ */ jsx8("strong", { children: name }),
        /* @__PURE__ */ jsx8("small", { children: detail })
      ] }),
      confirm === id ? /* @__PURE__ */ jsxs8(Fragment3, { children: [
        /* @__PURE__ */ jsx8("button", { className: "somatic-chip", disabled: busy, onClick: async () => {
          setBusy(true);
          try {
            await onRemove(endpoint, id);
            setConfirm(null);
          } catch {
          } finally {
            setBusy(false);
          }
        }, children: "Remove" }),
        /* @__PURE__ */ jsx8("button", { className: "somatic-chip", disabled: busy, onClick: () => setConfirm(null), children: "Keep" })
      ] }) : /* @__PURE__ */ jsx8("button", { className: "somatic-icon-btn", "aria-label": "Remove " + name, onClick: () => setConfirm(id), children: /* @__PURE__ */ jsx8(TrashIcon, { size: 15 }) })
    ] }, id)),
    /* @__PURE__ */ jsx8(SomaticModal, { open: Boolean(selectedPhoto), title: "Meal photo", onClose: () => setSelectedPhoto(null), children: selectedPhoto && /* @__PURE__ */ jsx8("img", { src: selectedPhoto, alt: "Saved meal", style: { width: "100%", maxHeight: "65dvh", objectFit: "contain" } }) })
  ] });
}

// src/components/PlanView.tsx
import { useEffect as useEffect4, useRef as useRef5, useState as useState5 } from "react";
import { Fragment as Fragment4, jsx as jsx9, jsxs as jsxs9 } from "react/jsx-runtime";
var REFEED_TARGETS = {
  kcal: 3e3,
  protein_g: 205,
  carbs_g: 380,
  fat_g: 72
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
  const [subTab, setSubTab] = useState5("intake");
  const [selectedDay, setSelectedDay] = useState5(() => plan ? isoWeekday(plan.date) : 1);
  const [editingMealId, setEditingMealId] = useState5(null);
  const [editItems, setEditItems] = useState5([]);
  const [applyFuture, setApplyFuture] = useState5(false);
  const [busyId, setBusyId] = useState5(null);
  const actionPending = useRef5(false);
  const runAction = async (id, action) => {
    if (actionPending.current) return;
    actionPending.current = true;
    setBusyId(id);
    try {
      await action();
    } catch {
    } finally {
      actionPending.current = false;
      setBusyId(null);
    }
  };
  const [selectedList, setSelectedList] = useState5("Family Shopping");
  const [reminderMsg, setReminderMsg] = useState5(null);
  const [pantryFilter, setPantryFilter] = useState5("all");
  const [newItemName, setNewItemName] = useState5("");
  const [newItemGrams, setNewItemGrams] = useState5("500");
  const [newItemStore, setNewItemStore] = useState5("Mercadona");
  const [newItemPrice, setNewItemPrice] = useState5("2.50");
  useEffect4(() => {
    if (plan?.date) {
      setSelectedDay(isoWeekday(plan.date));
      setEditingMealId(null);
    }
  }, [plan?.date]);
  useEffect4(() => {
    if (plan?.reminders?.default_list) {
      setSelectedList(
        (prev) => plan.reminders.lists.includes(prev) ? prev : plan.reminders.default_list
      );
    }
  }, [plan?.reminders?.default_list, plan?.reminders?.lists]);
  if (!plan) {
    return /* @__PURE__ */ jsxs9("div", { className: "somatic-card", style: { fontSize: 13, color: "var(--s-muted)" }, children: [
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
  const validEdit = editItems.every((it) => Number.isFinite(it.planned_grams) && it.planned_grams >= 0) && editItems.some((it) => it.planned_grams > 0);
  const saveEditMeal = async () => {
    if (editingMealId === null || !validEdit) return;
    await runAction(`edit_${editingMealId}`, async () => {
      await onUpdatePlannedMeal(
        editingMealId,
        editItems.map((it) => ({ food_id: it.food_id, planned_grams: it.planned_grams })),
        applyFuture
      );
      setEditingMealId(null);
    });
  };
  const handleExportReminders = async () => {
    await runAction("reminders", async () => {
      setReminderMsg(null);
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
    });
  };
  const handleAddCustomRestock = async () => {
    const clean = newItemName.trim();
    const grams = Number(newItemGrams);
    const price = Number(newItemPrice);
    if (!clean || !Number.isFinite(grams) || grams <= 0 || !Number.isFinite(price) || price < 0) return;
    await runAction("custom_restock", async () => {
      await onRestockPantry(
        [
          {
            name: clean,
            grams,
            store: newItemStore,
            price_eur: price
          }
        ],
        "add"
      );
      setNewItemName("");
    });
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
  return /* @__PURE__ */ jsxs9("div", { style: { display: "flex", flexDirection: "column", gap: 14 }, children: [
    /* @__PURE__ */ jsxs9("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
      /* @__PURE__ */ jsxs9("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }, children: [
        /* @__PURE__ */ jsxs9("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
          /* @__PURE__ */ jsx9(PlanNavIcon, { size: 18 }),
          /* @__PURE__ */ jsxs9("div", { children: [
            /* @__PURE__ */ jsx9("h2", { className: "somatic-serif", style: { fontSize: 18, fontWeight: 600, margin: 0 }, children: "Food plan" }),
            /* @__PURE__ */ jsxs9("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: [
              formatDisplayDate(plan.date),
              " \xB7 Protocol Week ",
              weekNumber,
              " of 24"
            ] })
          ] })
        ] }),
        /* @__PURE__ */ jsxs9("div", { style: { display: "flex", alignItems: "center", gap: 6 }, children: [
          /* @__PURE__ */ jsx9(
            "button",
            {
              type: "button",
              disabled: weekNumber <= 1,
              onClick: () => onChangeWeek(Math.max(1, weekNumber - 1)),
              "aria-label": "Previous week",
              className: "somatic-chip",
              style: { minHeight: 36, padding: "3px 8px", color: "var(--s-ink)", opacity: weekNumber <= 1 ? 0.35 : 1 },
              children: /* @__PURE__ */ jsx9(ChevronLeftIcon, { size: 13 })
            }
          ),
          /* @__PURE__ */ jsx9(
            "select",
            {
              value: weekNumber,
              onChange: (e) => onChangeWeek(Number(e.target.value)),
              "aria-label": "Select protocol week",
              className: "somatic-select somatic-mono",
              style: { width: 108, minHeight: 36, padding: "5px 26px 5px 10px" },
              children: Array.from({ length: 24 }, (_, idx) => idx + 1).map((w) => /* @__PURE__ */ jsxs9("option", { value: w, children: [
                "Week ",
                w
              ] }, w))
            }
          ),
          /* @__PURE__ */ jsx9(
            "button",
            {
              type: "button",
              disabled: weekNumber >= 24,
              onClick: () => onChangeWeek(Math.min(24, weekNumber + 1)),
              "aria-label": "Next week",
              className: "somatic-chip",
              style: { minHeight: 36, padding: "3px 8px", color: "var(--s-ink)", opacity: weekNumber >= 24 ? 0.35 : 1 },
              children: /* @__PURE__ */ jsx9(ChevronRightIcon, { size: 13 })
            }
          )
        ] })
      ] }),
      /* @__PURE__ */ jsx9("div", { className: "somatic-seg-4", children: [
        { id: "intake", label: "Intake" },
        { id: "meals", label: "Meals" },
        { id: "pantry", label: `Pantry (${plan.shopping_list.items_count})` },
        { id: "audit", label: "Audit" }
      ].map(({ id, label }) => /* @__PURE__ */ jsx9(
        "button",
        {
          type: "button",
          onClick: () => setSubTab(id),
          className: `somatic-seg-btn ${subTab === id ? "somatic-seg-btn-active" : ""}`,
          children: /* @__PURE__ */ jsx9("span", { children: label })
        },
        id
      )) })
    ] }),
    subTab === "intake" && /* @__PURE__ */ jsxs9("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
      /* @__PURE__ */ jsxs9("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center" }, children: [
        /* @__PURE__ */ jsx9("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Daily Targets & Caps (% Coverage)" }),
        /* @__PURE__ */ jsx9("span", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-muted)" }, children: formatDisplayDate(plan.date) })
      ] }),
      /* @__PURE__ */ jsx9("div", { style: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 10 }, children: plan.intake_bars.map((bar) => {
        const barColor = bar.status === "over" ? "var(--s-rust)" : bar.status === "warn" || bar.status === "under" ? "var(--s-amber)" : "var(--s-sage)";
        const deltaText = bar.delta > 0 ? `+${bar.delta} ${bar.unit} over` : `${Math.abs(bar.delta)} ${bar.unit} left`;
        return /* @__PURE__ */ jsxs9(
          "div",
          {
            style: {
              padding: 10,
              borderRadius: 14,
              border: "1px solid var(--s-border)",
              background: "var(--s-bg)"
            },
            children: [
              /* @__PURE__ */ jsxs9("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "baseline", fontSize: 12 }, children: [
                /* @__PURE__ */ jsx9("span", { style: { fontWeight: 600 }, children: bar.label }),
                /* @__PURE__ */ jsxs9("span", { className: "somatic-mono", style: { fontWeight: 700, color: barColor }, children: [
                  bar.pct,
                  "%"
                ] })
              ] }),
              /* @__PURE__ */ jsx9("div", { style: { height: 7, borderRadius: 99, background: "var(--s-surface)", marginTop: 6, overflow: "hidden", border: "1px solid var(--s-border)" }, children: /* @__PURE__ */ jsx9(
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
              /* @__PURE__ */ jsxs9("div", { className: "somatic-mono", style: { display: "flex", justifyContent: "space-between", fontSize: 10, color: "var(--s-muted)", marginTop: 5 }, children: [
                /* @__PURE__ */ jsxs9("span", { children: [
                  bar.eaten,
                  " / ",
                  bar.target,
                  " ",
                  bar.unit
                ] }),
                /* @__PURE__ */ jsx9("span", { style: { color: bar.delta > 0 && bar.bound === "max" ? "var(--s-rust)" : "var(--s-muted)" }, children: deltaText })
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
      const kcalTarget = plan.intake_bars.find((bar) => bar.key === "kcal")?.target;
      const carbTarget = plan.intake_bars.find((bar) => bar.key === "carbs_g")?.target;
      return /* @__PURE__ */ jsxs9("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        /* @__PURE__ */ jsxs9("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 8 }, children: [
          /* @__PURE__ */ jsxs9("div", { children: [
            /* @__PURE__ */ jsx9("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", letterSpacing: "0.08em", color: "var(--s-muted)" }, children: "6-Week Metabolic Reset (Every 42 Days \xB7 5-Day Window)" }),
            /* @__PURE__ */ jsx9("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: "2px 0 0" }, children: "Leptin Refeed Scheduler & Maintenance Carb Bump" })
          ] }),
          /* @__PURE__ */ jsx9(
            "span",
            {
              className: `somatic-pill somatic-mono ${isRefeedActive ? "somatic-pill-sage" : ""}`,
              style: { fontSize: 11, fontWeight: 600 },
              children: isRefeedActive ? "Active Refeed Window \xB7 3,000 kcal" : `Next Auto-Refeed in ${daysRemaining}d`
            }
          )
        ] }),
        /* @__PURE__ */ jsxs9("div", { style: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))", gap: 10 }, children: [
          /* @__PURE__ */ jsxs9("div", { style: { padding: 10, borderRadius: 14, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: [
            /* @__PURE__ */ jsx9("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", textTransform: "uppercase" }, children: "Maintenance Refeed Target" }),
            /* @__PURE__ */ jsxs9("div", { className: "somatic-mono", style: { fontSize: 16, fontWeight: 700, color: "var(--s-sage)", marginTop: 3 }, children: [
              REFEED_TARGETS.kcal.toLocaleString(),
              " kcal \xB7 ",
              REFEED_TARGETS.carbs_g,
              "g Carbs"
            ] }),
            /* @__PURE__ */ jsxs9("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", marginTop: 3 }, children: [
              REFEED_TARGETS.protein_g,
              "g Protein \xB7 ",
              REFEED_TARGETS.fat_g,
              "g Fat (low-fat leptin restore)"
            ] })
          ] }),
          !isRefeedActive && kcalTarget !== void 0 && carbTarget !== void 0 && /* @__PURE__ */ jsxs9("div", { style: { padding: 10, borderRadius: 14, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: [
            /* @__PURE__ */ jsx9("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", textTransform: "uppercase" }, children: "Refeed Change From Selected Day" }),
            /* @__PURE__ */ jsxs9("div", { className: "somatic-mono", style: { fontSize: 16, fontWeight: 700, color: "var(--s-ink)", marginTop: 3 }, children: [
              (REFEED_TARGETS.carbs_g - carbTarget).toLocaleString(void 0, { signDisplay: "exceptZero" }),
              "g Carbs",
              " \xB7 ",
              (REFEED_TARGETS.kcal - kcalTarget).toLocaleString(void 0, { signDisplay: "exceptZero" }),
              " kcal"
            ] }),
            /* @__PURE__ */ jsxs9("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", marginTop: 3 }, children: [
              "From ",
              carbTarget,
              "g C / ",
              kcalTarget.toLocaleString(),
              " kcal"
            ] })
          ] })
        ] }),
        onSetDayMode && /* @__PURE__ */ jsxs9("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }, children: [
          /* @__PURE__ */ jsxs9("span", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-muted)" }, children: [
            "Today Day Mode Override (",
            formatDisplayDate(plan.date),
            "):"
          ] }),
          /* @__PURE__ */ jsx9("div", { style: { display: "flex", gap: 6, flexWrap: "wrap" }, children: [
            { id: "training", label: "Training (282g C)" },
            { id: "rest", label: "Rest (236g C)" },
            { id: "leptin_refeed", label: "Leptin Refeed (380g C)" }
          ].map(({ id, label }) => {
            const selected = activeMode === id;
            return /* @__PURE__ */ jsx9(
              "button",
              {
                type: "button",
                disabled: busyId !== null,
                onClick: () => void runAction("day_mode", () => onSetDayMode(id)),
                className: `somatic-chip ${selected ? "somatic-chip-active" : ""}`,
                style: { minHeight: 36, fontSize: 11 },
                children: label
              },
              id
            );
          }) })
        ] }),
        /* @__PURE__ */ jsx9("div", { style: { overflowX: "auto" }, children: /* @__PURE__ */ jsxs9("table", { style: { width: "100%", borderCollapse: "collapse", fontSize: 12 }, children: [
          /* @__PURE__ */ jsx9("thead", { children: /* @__PURE__ */ jsxs9("tr", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", textAlign: "left", borderBottom: "1px solid var(--s-border)" }, children: [
            /* @__PURE__ */ jsx9("th", { style: { padding: "6px 8px" }, children: "Cycle" }),
            /* @__PURE__ */ jsx9("th", { style: { padding: "6px 8px" }, children: "Day Window" }),
            /* @__PURE__ */ jsx9("th", { style: { padding: "6px 8px" }, children: "Dates" }),
            /* @__PURE__ */ jsx9("th", { style: { padding: "6px 8px" }, children: "Refeed Target" }),
            /* @__PURE__ */ jsx9("th", { style: { padding: "6px 8px" }, children: "Status" })
          ] }) }),
          /* @__PURE__ */ jsx9("tbody", { children: refeedCycles.map((row) => {
            const badgeStyle = row.status === "Active" ? { background: "rgba(75, 99, 68, 0.16)", color: "var(--s-sage)", borderColor: "rgba(75, 99, 68, 0.4)" } : row.status === "Completed" ? { opacity: 0.72 } : {};
            return /* @__PURE__ */ jsxs9("tr", { style: { borderBottom: "1px solid var(--s-border)" }, children: [
              /* @__PURE__ */ jsxs9("td", { className: "somatic-mono", style: { padding: "8px", fontWeight: 600 }, children: [
                "Cycle ",
                row.cycle,
                " (Wk ",
                row.protocolWeek,
                ")"
              ] }),
              /* @__PURE__ */ jsxs9("td", { className: "somatic-mono", style: { padding: "8px", color: "var(--s-muted)" }, children: [
                "Days ",
                row.dayStartOffset,
                "\u2013",
                row.dayEndOffset
              ] }),
              /* @__PURE__ */ jsxs9("td", { className: "somatic-mono", style: { padding: "8px" }, children: [
                formatDisplayDate(row.startDate),
                " \u2192 ",
                formatDisplayDate(row.endDate)
              ] }),
              /* @__PURE__ */ jsxs9("td", { className: "somatic-mono", style: { padding: "8px" }, children: [
                REFEED_TARGETS.kcal.toLocaleString(),
                " kcal \xB7 ",
                REFEED_TARGETS.carbs_g,
                "g C"
              ] }),
              /* @__PURE__ */ jsx9("td", { style: { padding: "8px" }, children: /* @__PURE__ */ jsx9("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10, ...badgeStyle }, children: row.status }) })
            ] }, row.cycle);
          }) })
        ] }) })
      ] });
    })(),
    subTab === "meals" && /* @__PURE__ */ jsxs9("div", { style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
      /* @__PURE__ */ jsx9("div", { className: "somatic-seg-7", children: DAY_NAMES.map((name, idx) => {
        const dow = idx + 1;
        return /* @__PURE__ */ jsx9(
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
      mealsForDay.map((m) => /* @__PURE__ */ jsxs9("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
        /* @__PURE__ */ jsxs9("div", { children: [
          /* @__PURE__ */ jsxs9("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", color: "var(--s-muted)" }, children: [
            DAY_NAMES[selectedDay - 1],
            " \xB7 ",
            m.meal_slot
          ] }),
          /* @__PURE__ */ jsx9("h3", { className: "somatic-serif", style: { fontSize: 16, fontWeight: 600, margin: "2px 0 0" }, children: m.title }),
          /* @__PURE__ */ jsxs9("div", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-sage)", marginTop: 3 }, children: [
            m.kcal,
            " kcal \xB7 ",
            m.protein_g,
            "g P \xB7 ",
            m.sfa_g,
            "g SFA"
          ] })
        ] }),
        /* @__PURE__ */ jsx9("div", { style: { display: "flex", flexWrap: "wrap", gap: 5 }, children: m.items.map((it) => /* @__PURE__ */ jsxs9(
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
        /* @__PURE__ */ jsxs9("div", { style: { display: "grid", gridTemplateColumns: "1fr 2fr", gap: 8, paddingTop: 4, borderTop: "1px solid var(--s-border)" }, children: [
          /* @__PURE__ */ jsx9(
            "button",
            {
              type: "button",
              onClick: () => startEditMeal(m),
              className: "somatic-btn somatic-btn-compact",
              children: "Edit Grams"
            }
          ),
          /* @__PURE__ */ jsx9(
            "button",
            {
              type: "button",
              disabled: m.logged_today || busyId !== null,
              onClick: () => {
                if (!m.logged_today) void runAction(`log_${m.id}`, () => onLogPlannedMeal(m.id));
              },
              className: m.logged_today ? "somatic-btn somatic-btn-compact" : "somatic-btn-primary somatic-btn-compact",
              style: m.logged_today ? { borderColor: "var(--s-sage)", color: "var(--s-sage)" } : void 0,
              children: m.logged_today ? /* @__PURE__ */ jsxs9(Fragment4, { children: [
                /* @__PURE__ */ jsx9(CheckIcon, { size: 13 }),
                /* @__PURE__ */ jsxs9("span", { children: [
                  "Logged for ",
                  formatDisplayDate(plan.date)
                ] })
              ] }) : /* @__PURE__ */ jsxs9("span", { children: [
                "Log meal \xB7 ",
                formatDisplayDate(plan.date)
              ] })
            }
          )
        ] })
      ] }, m.id))
    ] }),
    /* @__PURE__ */ jsx9(
      SomaticModal,
      {
        open: editingMealId !== null,
        onClose: () => setEditingMealId(null),
        eyebrow: `Week ${weekNumber} \xB7 ${DAY_NAMES[selectedDay - 1]}`,
        title: "Edit Planned Meal Grams",
        footer: /* @__PURE__ */ jsx9(
          "button",
          {
            type: "button",
            disabled: !validEdit || busyId !== null,
            onClick: saveEditMeal,
            className: "somatic-btn-primary",
            style: { width: "100%" },
            children: editingMealId !== null && busyId === `edit_${editingMealId}` ? "Saving\u2026" : "Save Meal Changes"
          }
        ),
        children: /* @__PURE__ */ jsxs9("div", { style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
          editItems.map((it, idx) => /* @__PURE__ */ jsxs9("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10 }, children: [
            /* @__PURE__ */ jsx9("span", { style: { fontSize: 13, fontWeight: 500, flex: 1, minWidth: 0 }, children: it.name }),
            /* @__PURE__ */ jsxs9("div", { style: { display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }, children: [
              /* @__PURE__ */ jsx9(
                "input",
                {
                  type: "number",
                  inputMode: "decimal",
                  step: "any",
                  min: 0,
                  value: it.planned_grams,
                  onChange: (e) => {
                    const v = e.target.value === "" ? 0 : e.target.valueAsNumber;
                    if (!Number.isFinite(v) || v < 0) return;
                    setEditItems((prev) => prev.map((x, i) => i === idx ? { ...x, planned_grams: v } : x));
                  },
                  className: "somatic-input somatic-mono",
                  style: { width: 92 }
                }
              ),
              /* @__PURE__ */ jsx9("span", { className: "somatic-mono", style: { fontSize: 12, color: "var(--s-muted)" }, children: "g" })
            ] })
          ] }, `${it.food_id}_${idx}`)),
          weekNumber < 24 && /* @__PURE__ */ jsxs9("label", { style: { display: "flex", alignItems: "center", gap: 8, fontSize: 12, color: "var(--s-muted)", marginTop: 4 }, children: [
            /* @__PURE__ */ jsx9(
              "input",
              {
                type: "checkbox",
                checked: applyFuture,
                onChange: (e) => setApplyFuture(e.target.checked)
              }
            ),
            /* @__PURE__ */ jsxs9("span", { children: [
              "Apply this change to Weeks ",
              weekNumber + 1,
              "\u201324 as well"
            ] })
          ] })
        ] })
      }
    ),
    subTab === "pantry" && /* @__PURE__ */ jsxs9("div", { className: "somatic-two-col", style: { display: "grid", gap: 14 }, children: [
      /* @__PURE__ */ jsxs9("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        /* @__PURE__ */ jsxs9("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center" }, children: [
          /* @__PURE__ */ jsxs9("div", { style: { display: "flex", alignItems: "center", gap: 6 }, children: [
            /* @__PURE__ */ jsx9(ShoppingBagIcon, { size: 17 }),
            /* @__PURE__ */ jsxs9("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: [
              "Week ",
              weekNumber,
              " Shopping List"
            ] })
          ] }),
          /* @__PURE__ */ jsxs9("span", { className: "somatic-mono", style: { fontSize: 13, fontWeight: 700, color: "var(--s-sage)" }, children: [
            "~\u20AC",
            plan.shopping_list.total_est_eur.toFixed(2)
          ] })
        ] }),
        /* @__PURE__ */ jsxs9("div", { className: "somatic-grid-responsive-2", style: { gap: 8 }, children: [
          /* @__PURE__ */ jsx9(
            "select",
            {
              value: selectedList,
              onChange: (e) => setSelectedList(e.target.value),
              "aria-label": "Apple Reminders list",
              className: "somatic-select",
              children: (plan.reminders.lists.length > 0 ? plan.reminders.lists : ["Family Shopping", "Reminders"]).map((ln) => /* @__PURE__ */ jsxs9("option", { value: ln, children: [
                "Reminders: ",
                ln
              ] }, ln))
            }
          ),
          /* @__PURE__ */ jsxs9(
            "button",
            {
              type: "button",
              disabled: busyId !== null || plan.shopping_list.items.length === 0,
              onClick: handleExportReminders,
              className: "somatic-btn-primary",
              style: { whiteSpace: "nowrap" },
              children: [
                /* @__PURE__ */ jsx9(BellExportIcon, { size: 14 }),
                /* @__PURE__ */ jsx9("span", { children: busyId === "reminders" ? "Sending\u2026" : "Send to Reminders" })
              ]
            }
          )
        ] }),
        reminderMsg && /* @__PURE__ */ jsxs9("div", { className: reminderMsg.ok ? "somatic-banner-sage" : "somatic-banner-amber", style: { fontSize: 11, padding: "8px 10px" }, children: [
          /* @__PURE__ */ jsx9("div", { children: reminderMsg.text }),
          reminderMsg.fallback && /* @__PURE__ */ jsx9("pre", { style: { margin: "6px 0 0", fontSize: 10, whiteSpace: "pre-wrap" }, children: reminderMsg.fallback })
        ] }),
        plan.shopping_list.items.length === 0 ? /* @__PURE__ */ jsxs9("div", { className: "somatic-banner-sage", style: { fontSize: 12 }, children: [
          "Your pantry covers all items in Week ",
          weekNumber,
          "! Nothing needed right now."
        ] }) : /* @__PURE__ */ jsx9("div", { style: { display: "flex", flexDirection: "column", gap: 10, maxHeight: 420, overflowY: "auto" }, children: Object.entries(shoppingByStore).map(([store, items]) => /* @__PURE__ */ jsxs9("div", { style: { display: "flex", flexDirection: "column", gap: 5 }, children: [
          /* @__PURE__ */ jsxs9("div", { className: "somatic-mono", style: { fontSize: 11, fontWeight: 700, color: "var(--s-sage)" }, children: [
            store,
            " (",
            items.length,
            ")"
          ] }),
          items.map((it) => /* @__PURE__ */ jsxs9(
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
                /* @__PURE__ */ jsxs9("div", { style: { minWidth: 0, flex: 1 }, children: [
                  /* @__PURE__ */ jsx9("div", { style: { fontWeight: 600 }, children: it.name }),
                  /* @__PURE__ */ jsxs9("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: [
                    "Need ",
                    it.deficit_grams,
                    "g (",
                    it.packs_to_buy,
                    " pack) \xB7 Have ",
                    it.stock_grams,
                    "g"
                  ] })
                ] }),
                /* @__PURE__ */ jsxs9("div", { style: { display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }, children: [
                  /* @__PURE__ */ jsxs9("span", { className: "somatic-mono", style: { fontWeight: 600 }, children: [
                    "~\u20AC",
                    it.est_cost_eur.toFixed(2)
                  ] }),
                  /* @__PURE__ */ jsx9(
                    "button",
                    {
                      type: "button",
                      disabled: busyId !== null,
                      onClick: () => void runAction(
                        `bought_${it.food_id}`,
                        () => onRestockPantry([{ food_id: it.food_id, grams: it.deficit_grams, store: it.store }], "add")
                      ),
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
      /* @__PURE__ */ jsxs9("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        /* @__PURE__ */ jsxs9("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center" }, children: [
          /* @__PURE__ */ jsxs9("div", { style: { display: "flex", alignItems: "center", gap: 6 }, children: [
            /* @__PURE__ */ jsx9(PantryBoxIcon, { size: 17 }),
            /* @__PURE__ */ jsx9("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Live Pantry Stock" })
          ] }),
          /* @__PURE__ */ jsxs9("div", { style: { display: "flex", gap: 4 }, children: [
            /* @__PURE__ */ jsx9(
              "button",
              {
                type: "button",
                onClick: () => setPantryFilter("all"),
                className: `somatic-chip ${pantryFilter === "all" ? "somatic-chip-active" : ""}`,
                style: { fontSize: 10, minHeight: 36, padding: "2px 8px" },
                children: "All"
              }
            ),
            /* @__PURE__ */ jsx9(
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
        /* @__PURE__ */ jsxs9("div", { style: { padding: 10, borderRadius: 12, border: "1px solid var(--s-border)", background: "var(--s-bg)", display: "flex", flexDirection: "column", gap: 8 }, children: [
          /* @__PURE__ */ jsx9("div", { style: { fontSize: 11, fontWeight: 600 }, children: "Quick Add Bought Grocery" }),
          /* @__PURE__ */ jsx9(
            "input",
            {
              type: "text",
              placeholder: "Product name (e.g. Chicken Breast)",
              value: newItemName,
              onChange: (e) => setNewItemName(e.target.value),
              className: "somatic-input"
            }
          ),
          /* @__PURE__ */ jsxs9("div", { className: "somatic-grid-2", children: [
            /* @__PURE__ */ jsx9(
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
            /* @__PURE__ */ jsx9(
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
          /* @__PURE__ */ jsxs9("div", { className: "somatic-grid-2", children: [
            /* @__PURE__ */ jsxs9("select", { value: newItemStore, onChange: (e) => setNewItemStore(e.target.value), className: "somatic-select", children: [
              /* @__PURE__ */ jsx9("option", { value: "Mercadona", children: "Mercadona" }),
              /* @__PURE__ */ jsx9("option", { value: "Lidl", children: "Lidl" }),
              /* @__PURE__ */ jsx9("option", { value: "Rossmann", children: "Rossmann" }),
              /* @__PURE__ */ jsx9("option", { value: "Carrefour", children: "Carrefour" })
            ] }),
            /* @__PURE__ */ jsx9(
              "button",
              {
                type: "button",
                disabled: !newItemName.trim() || busyId !== null,
                onClick: handleAddCustomRestock,
                className: "somatic-btn-primary",
                children: "+ Restock"
              }
            )
          ] })
        ] }),
        /* @__PURE__ */ jsx9("div", { style: { display: "flex", flexDirection: "column", gap: 6, maxHeight: 340, overflowY: "auto" }, children: filteredPantry.map((p) => /* @__PURE__ */ jsxs9(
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
              /* @__PURE__ */ jsxs9("div", { style: { minWidth: 0, flex: 1 }, children: [
                /* @__PURE__ */ jsx9("div", { style: { fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: p.name }),
                /* @__PURE__ */ jsxs9("div", { className: "somatic-mono", style: { fontSize: 10, color: p.stock_grams < p.weekly_need_grams ? "var(--s-amber)" : "var(--s-muted)" }, children: [
                  "Stock: ",
                  /* @__PURE__ */ jsxs9("strong", { children: [
                    p.stock_grams,
                    "g"
                  ] }),
                  " \xB7 Wk need: ",
                  p.weekly_need_grams,
                  "g \xB7 ",
                  p.default_store
                ] })
              ] }),
              /* @__PURE__ */ jsxs9("div", { style: { display: "flex", alignItems: "center", gap: 4, flexShrink: 0 }, children: [
                /* @__PURE__ */ jsx9(
                  "button",
                  {
                    type: "button",
                    disabled: busyId !== null || p.stock_grams <= 0,
                    onClick: () => void runAction(
                      `minus_${p.food_id}`,
                      () => onRestockPantry([{ food_id: p.food_id, grams: Math.max(0, p.stock_grams - 100) }], "set")
                    ),
                    "aria-label": `Decrease ${p.name}`,
                    className: "somatic-chip",
                    style: { minHeight: 36, padding: "2px 6px", color: "var(--s-ink)" },
                    children: /* @__PURE__ */ jsx9(MinusIcon, { size: 11 })
                  }
                ),
                /* @__PURE__ */ jsxs9(
                  "button",
                  {
                    type: "button",
                    disabled: busyId !== null,
                    onClick: () => void runAction(
                      `pack_${p.food_id}`,
                      () => onRestockPantry([{ food_id: p.food_id, grams: p.default_pack_grams }], "add")
                    ),
                    "aria-label": `Add pack of ${p.name}`,
                    className: "somatic-chip",
                    style: { minHeight: 36, padding: "2px 7px", color: "var(--s-sage)", borderColor: "var(--s-sage)", fontSize: 10 },
                    children: [
                      /* @__PURE__ */ jsx9(PlusIcon, { size: 11 }),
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
    subTab === "audit" && /* @__PURE__ */ jsxs9("div", { className: "somatic-two-col", style: { display: "grid", gap: 14 }, children: [
      /* @__PURE__ */ jsxs9("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        /* @__PURE__ */ jsxs9("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
          /* @__PURE__ */ jsx9(FlaskAuditIcon, { size: 17 }),
          /* @__PURE__ */ jsx9("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "NOVA Processing & Additives Audit" })
        ] }),
        /* @__PURE__ */ jsx9("div", { style: { display: "flex", flexDirection: "column", gap: 6 }, children: ["1", "2", "3", "4"].map((grp) => {
          const pct = plan.audit.nova_kcal_pct[grp] ?? 0;
          const meta = NOVA_LABELS[grp];
          return /* @__PURE__ */ jsxs9("div", { style: { fontSize: 11 }, children: [
            /* @__PURE__ */ jsxs9("div", { style: { display: "flex", justifyContent: "space-between", marginBottom: 3 }, children: [
              /* @__PURE__ */ jsx9("span", { children: meta.label }),
              /* @__PURE__ */ jsxs9("span", { className: "somatic-mono", style: { fontWeight: 600 }, children: [
                pct,
                "%"
              ] })
            ] }),
            /* @__PURE__ */ jsx9("div", { style: { height: 6, borderRadius: 99, background: "var(--s-bg)", overflow: "hidden", border: "1px solid var(--s-border)" }, children: /* @__PURE__ */ jsx9("div", { style: { width: `${pct}%`, height: "100%", background: meta.color } }) })
          ] }, grp);
        }) }),
        /* @__PURE__ */ jsxs9("div", { children: [
          /* @__PURE__ */ jsxs9("div", { style: { fontSize: 12, fontWeight: 600, marginBottom: 6 }, children: [
            "Additives / Chemicals Consumed Today (",
            plan.audit.additives_tally.length,
            ")"
          ] }),
          plan.audit.additives_tally.length === 0 ? /* @__PURE__ */ jsx9("div", { className: "somatic-banner-sage", style: { fontSize: 11 }, children: "Zero synthetic preservatives, emulsifiers, or artificial sweeteners logged today." }) : /* @__PURE__ */ jsx9("div", { style: { display: "flex", flexDirection: "column", gap: 6 }, children: plan.audit.additives_tally.map((a) => /* @__PURE__ */ jsxs9(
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
                /* @__PURE__ */ jsxs9("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center" }, children: [
                  /* @__PURE__ */ jsxs9("strong", { children: [
                    a.code,
                    " \xB7 ",
                    a.name
                  ] }),
                  /* @__PURE__ */ jsxs9("span", { className: "somatic-mono", style: { fontSize: 10, color: a.risk === "moderate" ? "var(--s-amber)" : "var(--s-muted)" }, children: [
                    a.risk,
                    " \xB7 ",
                    a.count,
                    "\xD7"
                  ] })
                ] }),
                a.sources && a.sources.length > 0 && /* @__PURE__ */ jsxs9("div", { style: { fontSize: 10, color: "var(--s-muted)", marginTop: 2 }, children: [
                  "From: ",
                  a.sources.join(", ")
                ] })
              ]
            },
            a.code
          )) })
        ] })
      ] }),
      /* @__PURE__ */ jsxs9("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
        /* @__PURE__ */ jsx9("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Per-Food Ingredients & Sugar Breakdown" }),
        plan.audit.food_entries_audit.length === 0 ? /* @__PURE__ */ jsx9("p", { style: { fontSize: 12, color: "var(--s-muted)", margin: 0 }, children: "Log any food or planned meal to inspect exact ingredients, natural vs. added sugar, sodium, and NOVA score." }) : /* @__PURE__ */ jsx9("div", { style: { display: "flex", flexDirection: "column", gap: 8, maxHeight: 440, overflowY: "auto" }, children: plan.audit.food_entries_audit.map((item, idx) => /* @__PURE__ */ jsxs9(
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
              /* @__PURE__ */ jsxs9("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }, children: [
                /* @__PURE__ */ jsxs9("strong", { children: [
                  item.grams,
                  "g ",
                  item.food_name
                ] }),
                /* @__PURE__ */ jsx9(
                  "span",
                  {
                    className: "somatic-pill somatic-mono",
                    style: {
                      fontSize: 9,
                      padding: "2px 7px",
                      borderColor: NOVA_LABELS[String(item.nova_group)]?.color,
                      color: NOVA_LABELS[String(item.nova_group)]?.color
                    },
                    children: item.nova_group == null ? "NOVA unknown" : `NOVA ${item.nova_group}`
                  }
                )
              ] }),
              /* @__PURE__ */ jsxs9("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: [
                item.kcal,
                " kcal \xB7 Sugar ",
                item.sugar_g,
                "g (Added ",
                item.added_sugar_g,
                "g) \xB7 Na ",
                item.sodium_mg,
                "mg"
              ] }),
              item.natural_sugar_note && /* @__PURE__ */ jsx9("div", { style: { fontSize: 10, color: "var(--s-sage)" }, children: item.natural_sugar_note }),
              /* @__PURE__ */ jsxs9("div", { style: { fontSize: 10, color: "var(--s-muted)", lineHeight: 1.4 }, children: [
                /* @__PURE__ */ jsx9("strong", { children: "Ingredients:" }),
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
import { useEffect as useEffect5, useRef as useRef8, useState as useState8 } from "react";

// src/components/CommuteStepsCard.tsx
import { useRef as useRef6, useState as useState6 } from "react";
import { jsx as jsx10, jsxs as jsxs10 } from "react/jsx-runtime";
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
  const [stepsDraft, setStepsDraft] = useState6(null);
  const [saving, setSaving] = useState6(false);
  const pending = useRef6(false);
  const value = stepsDraft ?? String(stepsCount);
  const steps = Number(value);
  const valid = value.trim() !== "" && Number.isFinite(steps) && steps >= 0;
  const run = async (action) => {
    if (pending.current) return;
    pending.current = true;
    setSaving(true);
    try {
      await action();
    } catch {
    } finally {
      pending.current = false;
      setSaving(false);
    }
  };
  return /* @__PURE__ */ jsxs10("div", { className: "somatic-card somatic-stack-sm", children: [
    /* @__PURE__ */ jsxs10("div", { className: "somatic-row-between", children: [
      /* @__PURE__ */ jsxs10("div", { style: { display: "flex", alignItems: "center", gap: 6, minWidth: 0 }, children: [
        /* @__PURE__ */ jsx10(FootstepsIcon, { size: 15 }),
        /* @__PURE__ */ jsx10("h3", { className: "somatic-serif", style: { fontSize: 16, fontWeight: 600, margin: 0 }, children: "Barcelona Commute & Steps" })
      ] }),
      badgeText && /* @__PURE__ */ jsx10("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10, ...badgeStyle }, children: badgeText })
    ] }),
    /* @__PURE__ */ jsxs10("div", { style: { fontSize: 11, color: "var(--s-muted)" }, children: [
      "Rossell\xF3 300 \u2194 Pallars 196 \xB7 3.1 km / leg \xB7 ",
      /* @__PURE__ */ jsxs10("strong", { className: "somatic-mono", children: [
        commuteKm.toFixed(1),
        " km"
      ] })
    ] }),
    /* @__PURE__ */ jsxs10("div", { className: "somatic-grid-2", children: [
      /* @__PURE__ */ jsxs10(
        "button",
        {
          type: "button",
          disabled: saving,
          onClick: () => void run(() => onToggleCommute({ commute_to_work: commuteToWork ? 0 : 1 })),
          className: `somatic-btn somatic-btn-compact ${commuteToWork ? "somatic-btn-active" : ""}`,
          children: [
            commuteToWork && /* @__PURE__ */ jsx10(CheckIcon, { size: 13 }),
            /* @__PURE__ */ jsx10("span", { children: "To Work \xB7 3.1 km" })
          ]
        }
      ),
      /* @__PURE__ */ jsxs10(
        "button",
        {
          type: "button",
          disabled: saving,
          onClick: () => void run(() => onToggleCommute({ commute_to_home: commuteToHome ? 0 : 1 })),
          className: `somatic-btn somatic-btn-compact ${commuteToHome ? "somatic-btn-active" : ""}`,
          children: [
            commuteToHome && /* @__PURE__ */ jsx10(CheckIcon, { size: 13 }),
            /* @__PURE__ */ jsx10("span", { children: "To Home \xB7 3.1 km" })
          ]
        }
      )
    ] }),
    /* @__PURE__ */ jsxs10("div", { className: "somatic-inline-input-row", children: [
      /* @__PURE__ */ jsxs10("label", { className: "somatic-field-grow", children: [
        /* @__PURE__ */ jsx10("span", { className: "somatic-field-label", children: "Total daily steps" }),
        /* @__PURE__ */ jsx10(
          "input",
          {
            type: "number",
            inputMode: "numeric",
            min: 0,
            step: 1,
            value,
            disabled: saving,
            onChange: (e) => setStepsDraft(e.target.value),
            className: "somatic-input somatic-mono"
          }
        )
      ] }),
      /* @__PURE__ */ jsx10(
        "button",
        {
          type: "button",
          disabled: saving || !valid,
          onClick: () => {
            if (!valid) return;
            void run(async () => {
              await onSaveSteps(Math.round(steps));
              setStepsDraft(null);
            });
          },
          className: "somatic-btn-primary",
          style: { minHeight: 42, padding: "0 16px", flexShrink: 0 },
          children: "Save"
        }
      )
    ] }),
    footerNote && /* @__PURE__ */ jsx10(
      "div",
      {
        className: "somatic-mono",
        style: { fontSize: 10, color: footerColor || "var(--s-muted)", lineHeight: 1.4 },
        children: footerNote
      }
    )
  ] });
}

// src/components/IntervalTimerModal.tsx
import { useRef as useRef7, useState as useState7 } from "react";
import { jsx as jsx11, jsxs as jsxs11 } from "react/jsx-runtime";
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
  const [finishBusy, setFinishBusy] = useState7(false);
  const finishPending = useRef7(false);
  const finish = async () => {
    if (finishPending.current || !onFinishNow) return;
    finishPending.current = true;
    setFinishBusy(true);
    try {
      await onFinishNow();
    } catch {
    } finally {
      finishPending.current = false;
      setFinishBusy(false);
    }
  };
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
  const modalFooter = /* @__PURE__ */ jsxs11("div", { style: { display: "flex", flexDirection: "column", gap: 8 }, children: [
    /* @__PURE__ */ jsxs11("div", { style: { display: "flex", flexWrap: "wrap", gap: 8 }, children: [
      onPrevStep && /* @__PURE__ */ jsx11(
        "button",
        {
          type: "button",
          disabled: prevDisabled || finishBusy,
          onClick: onPrevStep,
          className: "somatic-btn-ghost",
          style: { opacity: prevDisabled ? 0.45 : 1 },
          children: "Prev"
        }
      ),
      /* @__PURE__ */ jsx11(
        "button",
        {
          type: "button",
          onClick: onToggleRunning,
          disabled: finishBusy || clampedLeft === 0,
          className: "somatic-btn-primary",
          style: { flex: 1, minWidth: 140 },
          children: resolvedPrimaryLabel
        }
      ),
      onNextStep && /* @__PURE__ */ jsx11(
        "button",
        {
          type: "button",
          onClick: onNextStep,
          disabled: finishBusy,
          className: "somatic-btn-ghost",
          children: nextLabel
        }
      )
    ] }),
    onFinishNow && /* @__PURE__ */ jsx11(
      "button",
      {
        type: "button",
        onClick: finish,
        disabled: finishBusy,
        className: "somatic-btn-ghost",
        style: { width: "100%" },
        children: finishLabel
      }
    )
  ] });
  return /* @__PURE__ */ jsx11(
    SomaticModal,
    {
      open,
      onClose,
      title,
      eyebrow,
      maxWidth,
      footer: modalFooter,
      children: /* @__PURE__ */ jsxs11("div", { style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        totalSteps > 1 && /* @__PURE__ */ jsx11("div", { style: { display: "flex", gap: 4 }, children: Array.from({ length: totalSteps }, (_, idx) => {
          const isCurrent = idx === currentStepIndex;
          const isDone = completedSet.has(idx);
          return /* @__PURE__ */ jsx11(
            "button",
            {
              type: "button",
              onClick: onJumpStep ? () => onJumpStep(idx) : void 0,
              "aria-label": `Step ${idx + 1}`,
              "aria-current": isCurrent ? "step" : void 0,
              disabled: !onJumpStep || finishBusy,
              style: {
                flex: 1,
                minHeight: 28,
                background: "transparent",
                border: "none",
                padding: 0,
                cursor: onJumpStep ? "pointer" : "default"
              },
              children: /* @__PURE__ */ jsx11("span", { "aria-hidden": "true", style: {
                display: "block",
                height: 8,
                borderRadius: 99,
                background: isCurrent ? accentColor : isDone ? "var(--s-sage)" : "var(--s-border)"
              } })
            },
            idx
          );
        }) }),
        visualSlot,
        /* @__PURE__ */ jsxs11(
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
              /* @__PURE__ */ jsxs11(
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
                    /* @__PURE__ */ jsxs11(
                      "svg",
                      {
                        width: ringSize,
                        height: ringSize,
                        viewBox: `0 0 ${ringSize} ${ringSize}`,
                        "aria-label": `Timer ${resolvedCenter} ${resolvedStatus}`,
                        style: { display: "block" },
                        children: [
                          /* @__PURE__ */ jsx11(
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
                          /* @__PURE__ */ jsx11(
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
                          /* @__PURE__ */ jsx11(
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
                    /* @__PURE__ */ jsxs11(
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
                          /* @__PURE__ */ jsx11(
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
                          /* @__PURE__ */ jsx11(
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
              /* @__PURE__ */ jsxs11("div", { style: { flex: 1, minWidth: 0, display: "flex", flexDirection: "column", gap: 4 }, children: [
                stepTitle && /* @__PURE__ */ jsx11("div", { className: "somatic-serif", style: { fontSize: 16, fontWeight: 600, color: "var(--s-ink)", lineHeight: 1.25 }, children: stepTitle }),
                stepSubtitle && /* @__PURE__ */ jsx11("div", { style: { fontSize: 12, color: "var(--s-muted)", lineHeight: 1.4 }, children: stepSubtitle }),
                stepMeta && /* @__PURE__ */ jsx11("div", { className: "somatic-mono", style: { fontSize: 11, color: accentColor, fontWeight: 700, marginTop: 2 }, children: stepMeta }),
                controlsSlot
              ] })
            ]
          }
        ),
        nextStepPreview,
        footerNote && /* @__PURE__ */ jsx11("div", { style: { fontSize: 11, color: "var(--s-muted)", lineHeight: 1.4 }, children: footerNote })
      ] })
    }
  );
}

// src/components/TrainView.tsx
import { Fragment as Fragment5, jsx as jsx12, jsxs as jsxs12 } from "react/jsx-runtime";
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
    label: "Movement logged",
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
function formatNum(n) {
  if (!Number.isFinite(n)) return "0";
  return Number.isInteger(n) ? String(n) : String(Number(n.toFixed(2)));
}
function parseDecimal(raw) {
  const normalized = raw.trim().replace(",", ".");
  if (!normalized || normalized === "." || normalized.endsWith(".")) {
    if (!normalized || normalized === ".") return null;
  }
  const val = Number(normalized);
  if (!Number.isFinite(val) || val < 0) return null;
  return Math.round(val * 100) / 100;
}
function parsePositiveInt(raw, max) {
  const normalized = raw.trim();
  if (!normalized || !/^\d+$/.test(normalized)) return null;
  const val = Number.parseInt(normalized, 10);
  if (!Number.isFinite(val) || val < 1) return null;
  if (max !== void 0 && val > max) return null;
  return val;
}
function summarizeSetRows(rows, fallbackWeight, fallbackReps) {
  const weight = rows.length ? Math.max(...rows.map((r2) => r2.weight_kg)) : fallbackWeight;
  const reps = rows.length ? rows[0].reps : fallbackReps;
  return { weight, reps };
}
function buildInitialDraft(ex, refByEx) {
  const prev = refByEx?.[ex.id];
  const weight = prev ? prev.weight_kg : ex.defaultWeightKg;
  const reps = prev ? prev.reps : ex.defaultReps;
  const sets = prev ? Math.max(1, Math.min(8, prev.sets_completed)) : ex.targetSets;
  const rpe = prev ? Math.max(6, Math.min(10, Math.round(prev.rpe))) : 8;
  const prevDetails = prev?.set_details?.length ? prev.set_details : null;
  const setDetails = prevDetails ? prevDetails.slice(0, 8).map((row, i) => ({
    set: i + 1,
    weightInput: formatNum(row.weight_kg),
    repsInput: String(Math.max(1, Math.round(row.reps))),
    weight_kg: row.weight_kg,
    reps: Math.max(1, Math.round(row.reps)),
    done: false
  })) : Array.from({ length: sets }, (_, i) => ({
    set: i + 1,
    weightInput: formatNum(weight),
    repsInput: String(reps),
    weight_kg: weight,
    reps,
    done: false
  }));
  return {
    weightInput: formatNum(weight),
    setsInput: String(setDetails.length),
    repsInput: String(reps),
    weight_kg: weight,
    sets: setDetails.length,
    reps,
    rpe,
    set_details: setDetails,
    expanded: false,
    editingEntryId: null,
    validationError: null
  };
}
function buildDraftFromEntry(ex, entry) {
  const rawDetails = entry.set_details?.length ? entry.set_details.slice(0, 8) : Array.from({ length: Math.max(1, Math.min(8, entry.sets_completed)) }, (_, i) => ({
    set: i + 1,
    weight_kg: entry.weight_kg,
    reps: entry.reps,
    done: true
  }));
  const setDetails = rawDetails.map((row, i) => ({
    set: i + 1,
    weightInput: formatNum(row.weight_kg),
    repsInput: String(Math.max(1, Math.round(row.reps))),
    weight_kg: row.weight_kg,
    reps: Math.max(1, Math.round(row.reps)),
    done: row.done ?? true
  }));
  const hasVariedSets = setDetails.some(
    (row) => row.weight_kg !== setDetails[0].weight_kg || row.reps !== setDetails[0].reps
  );
  return {
    weightInput: formatNum(entry.weight_kg),
    setsInput: String(setDetails.length),
    repsInput: String(entry.reps),
    weight_kg: entry.weight_kg,
    sets: setDetails.length,
    reps: entry.reps,
    rpe: Math.max(6, Math.min(10, Math.round(entry.rpe))),
    set_details: setDetails,
    expanded: hasVariedSets,
    editingEntryId: entry.id,
    validationError: null
  };
}
var SESSION_SECONDS = 35 * 60;
var TVA_REST_SECONDS = 20;
var stretchEnds = STRETCH_ROUTINE_STEPS.reduce((ends, step) => {
  ends.push((ends.at(-1) ?? 0) + step.durationSec);
  return ends;
}, []);
var stretchTotal = stretchEnds.at(-1) ?? 0;
function useCountdown(initialSeconds, onComplete) {
  const [secondsLeft, setSecondsLeft] = useState8(initialSeconds);
  const [running, setRunning] = useState8(false);
  const deadline = useRef8(null);
  const remainingMs = useRef8(initialSeconds * 1e3);
  const completeRef = useRef8(onComplete);
  useEffect5(() => {
    completeRef.current = onComplete;
  }, [onComplete]);
  useEffect5(() => {
    if (!running) return;
    const tick = () => {
      if (deadline.current === null) return;
      remainingMs.current = Math.max(0, deadline.current - Date.now());
      setSecondsLeft(Math.ceil(remainingMs.current / 1e3));
      if (remainingMs.current === 0) {
        deadline.current = null;
        setRunning(false);
        completeRef.current();
      }
    };
    const interval = setInterval(tick, 250);
    document.addEventListener("visibilitychange", tick);
    return () => {
      clearInterval(interval);
      document.removeEventListener("visibilitychange", tick);
    };
  }, [running]);
  return {
    secondsLeft,
    running,
    reset(seconds, start = false) {
      remainingMs.current = seconds * 1e3;
      deadline.current = start ? Date.now() + remainingMs.current : null;
      setSecondsLeft(seconds);
      setRunning(start);
    },
    toggle() {
      if (deadline.current !== null) {
        remainingMs.current = Math.max(0, deadline.current - Date.now());
        deadline.current = null;
        setSecondsLeft(Math.ceil(remainingMs.current / 1e3));
        setRunning(false);
      } else if (remainingMs.current > 0) {
        deadline.current = Date.now() + remainingMs.current;
        setRunning(true);
      }
    }
  };
}
function TrainView({ state, onLogWorkout, onLogStrength, onToggleHabit, onDeleteWorkout }) {
  const [section, setSection] = useState8("sport");
  const [savingActivity, setSavingActivity] = useState8(false);
  const protocolWeek = state.profile.protocol_week;
  const muscleStatus = state.diagnostics.muscle_activation_map ?? {};
  const weeklyMetMin = state.diagnostics.weekly_met_min;
  const habitToday = state.habits_14d.find((h) => h.date === state.today);
  const strengthProg = state.strength_progress;
  const dayIdx = (/* @__PURE__ */ new Date(`${state.today}T12:00:00`)).getDay();
  const resolvedDayIdx = Number.isNaN(dayIdx) ? (/* @__PURE__ */ new Date()).getDay() : dayIdx;
  const todayPlan = WEEKLY_SCHEDULE[resolvedDayIdx];
  const defaultSplitDay = resolvedDayIdx === 3 ? "day_2" : resolvedDayIdx === 5 ? "day_3" : "day_1";
  const [activeDayId, setActiveDayId] = useState8(defaultSplitDay);
  useEffect5(() => {
    setActiveDayId(defaultSplitDay);
  }, [defaultSplitDay]);
  const activeDayPlan = HOME_STRENGTH_DAYS.find((d) => d.id === activeDayId) ?? HOME_STRENGTH_DAYS[0];
  const [drafts, setDrafts] = useState8({});
  const [loggingExId, setLoggingExId] = useState8(null);
  const [missingArt, setMissingArt] = useState8({});
  const [confirmDeleteLogId, setConfirmDeleteLogId] = useState8(null);
  const [deletingLogId, setDeletingLogId] = useState8(null);
  const [recentlySaved, setRecentlySaved] = useState8({});
  const savedTimersRef = useRef8({});
  useEffect5(() => {
    const timers = savedTimersRef.current;
    return () => {
      Object.values(timers).forEach((id) => window.clearTimeout(id));
    };
  }, []);
  const lastMapRef = useRef8({});
  useEffect5(() => {
    const refMap = strengthProg?.last_by_exercise ?? {};
    const previousLastMap = lastMapRef.current;
    setDrafts((prev) => {
      const next = { ...prev };
      for (const d of HOME_STRENGTH_DAYS) {
        for (const ss of d.supersets) {
          for (const ex of ss.exercises) {
            const key = `${d.id}:${ex.id}`;
            if (prev[key]?.editingEntryId) continue;
            const changed = !prev[key] || refMap[ex.id]?.id !== previousLastMap[ex.id]?.id;
            if (changed) next[key] = buildInitialDraft(ex, refMap);
          }
        }
      }
      return next;
    });
    lastMapRef.current = refMap;
  }, [strengthProg?.last_by_exercise]);
  const sessionTimer = useCountdown(SESSION_SECONDS, () => playChimeSequence([587, 784, 988], 160));
  const restTimer = useCountdown(0, () => playChimeSequence([660, 880], 140));
  const { secondsLeft: sessionSecLeft, running: sessionRunning } = sessionTimer;
  const { secondsLeft: restSecLeft, running: restRunning } = restTimer;
  const [selectedExId, setSelectedExId] = useState8("zone2_incline");
  const [exDuration, setExDuration] = useState8(EXERCISE_CATALOG.find((ex) => ex.id === "zone2_incline").default_min);
  const [showStretchChecklist, setShowStretchChecklist] = useState8(false);
  const [lightboxImage, setLightboxImage] = useState8(null);
  const [stretchModalOpen, setStretchModalOpen] = useState8(false);
  const [tvaModalOpen, setTvaModalOpen] = useState8(false);
  const completion = useRef8({});
  const logCompletion = (name, payload) => {
    const current = completion.current;
    current[name] ?? (current[name] = onToggleHabit(payload).catch((error) => {
      delete current[name];
      throw error;
    }));
    return current[name];
  };
  const logStretch = () => logCompletion("stretch", {
    morning_stretch_done: 1,
    stretch_steps: STRETCH_ROUTINE_STEPS.map((step) => step.label)
  });
  const logTva = () => logCompletion("tva", { tva_vacuums_done: 1 });
  const stretchTimer = useCountdown(stretchTotal, () => {
    playChimeSequence([523, 659, 784, 1046], 150);
    void logStretch().catch(() => {
    });
  });
  const stretchElapsed = stretchTotal - stretchTimer.secondsLeft;
  const nextStretchIndex = stretchEnds.findIndex((end) => end > stretchElapsed);
  const stretchStepIdx = nextStretchIndex === -1 ? stretchEnds.length - 1 : nextStretchIndex;
  const stretchSecLeft = stretchEnds[stretchStepIdx] - stretchElapsed;
  const stretchRunning = stretchTimer.running;
  const lastStretchStep = useRef8(0);
  useEffect5(() => {
    if (stretchRunning && lastStretchStep.current !== stretchStepIdx) playChimeSequence([587, 880], 130);
    lastStretchStep.current = stretchStepIdx;
  }, [stretchStepIdx, stretchRunning]);
  const tvaHoldSec = protocolWeek >= 3 ? 35 : 20;
  const tvaRounds = protocolWeek >= 3 ? 5 : 4;
  const tvaCycleSeconds = tvaHoldSec + TVA_REST_SECONDS;
  const tvaTotal = tvaRounds * tvaCycleSeconds - TVA_REST_SECONDS;
  const tvaTimer = useCountdown(tvaTotal, () => {
    playChimeSequence([523, 784, 1046], 150);
    void logTva().catch(() => {
    });
  });
  const tvaElapsed = tvaModalOpen ? Math.max(0, tvaTotal - tvaTimer.secondsLeft) : 0;
  const tvaRound = Math.min(tvaRounds, 1 + Math.floor(tvaElapsed / tvaCycleSeconds));
  const tvaRoundElapsed = tvaElapsed - (tvaRound - 1) * tvaCycleSeconds;
  const tvaPhase = tvaRoundElapsed < tvaHoldSec || tvaTimer.secondsLeft === 0 ? "work" : "rest";
  const tvaSecLeft = (tvaPhase === "work" ? tvaHoldSec : tvaCycleSeconds) - tvaRoundElapsed;
  const tvaRunning = tvaTimer.running;
  const lastTvaPhase = useRef8(tvaPhase);
  useEffect5(() => {
    if (tvaRunning && lastTvaPhase.current !== tvaPhase) playTone(tvaPhase === "rest" ? 520 : 780, 200);
    lastTvaPhase.current = tvaPhase;
  }, [tvaPhase, tvaRunning]);
  const wakeLockRef = useRef8(null);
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
  const openGuidedStretch = () => {
    unlockAudio();
    delete completion.current.stretch;
    lastStretchStep.current = 0;
    stretchTimer.reset(stretchTotal, true);
    setStretchModalOpen(true);
    playTone(780, 150);
  };
  const closeGuidedStretch = () => {
    stretchTimer.reset(stretchTotal);
    setStretchModalOpen(false);
  };
  const jumpStretchStep = (idx) => {
    const index = Math.max(0, Math.min(stretchEnds.length - 1, idx));
    lastStretchStep.current = index;
    stretchTimer.reset(stretchTotal - (stretchEnds[index - 1] ?? 0), stretchRunning);
  };
  const finishGuidedStretchNow = async () => {
    if (stretchRunning) stretchTimer.toggle();
    if (!completion.current.stretch) playChimeSequence([523, 659, 784], 140);
    await logStretch();
    closeGuidedStretch();
  };
  const openTvaModal = () => {
    unlockAudio();
    delete completion.current.tva;
    lastTvaPhase.current = "work";
    tvaTimer.reset(tvaTotal, true);
    setTvaModalOpen(true);
    playTone(780, 150);
  };
  const closeTvaModal = () => {
    tvaTimer.reset(tvaTotal);
    setTvaModalOpen(false);
  };
  const startRestTimer = (seconds) => {
    unlockAudio();
    restTimer.reset(seconds, true);
    playTone(640, 110);
  };
  const startSessionTimer = () => {
    unlockAudio();
    if (sessionSecLeft === 0) sessionTimer.reset(SESSION_SECONDS, true);
    else sessionTimer.toggle();
  };
  const updateExerciseDraft = (exId, updater) => {
    setDrafts((prev) => {
      const key = `${activeDayPlan.id}:${exId}`;
      const cur = prev[key];
      if (!cur) return prev;
      return { ...prev, [key]: updater(cur) };
    });
  };
  const syncSetCount = (cur, nextSets, setsInputStr) => {
    const count = Math.max(1, Math.min(8, Math.round(nextSets)));
    const details = Array.from({ length: count }, (_, i) => {
      const existing = cur.set_details[i];
      if (existing) return { ...existing, set: i + 1 };
      return {
        set: i + 1,
        weightInput: formatNum(cur.weight_kg),
        repsInput: String(cur.reps),
        weight_kg: cur.weight_kg,
        reps: cur.reps,
        done: false
      };
    });
    return {
      ...cur,
      sets: count,
      setsInput: setsInputStr ?? String(count),
      set_details: details,
      validationError: null
    };
  };
  const startEditingEntry = (ex, entry) => {
    setConfirmDeleteLogId(null);
    const key = `${activeDayPlan.id}:${ex.id}`;
    setDrafts((prev) => ({
      ...prev,
      [key]: buildDraftFromEntry(ex, entry)
    }));
  };
  const cancelEditingEntry = (ex) => {
    const key = `${activeDayPlan.id}:${ex.id}`;
    const refMap = strengthProg?.last_by_exercise ?? {};
    setDrafts((prev) => ({
      ...prev,
      [key]: buildInitialDraft(ex, refMap)
    }));
  };
  const handleLogStrengthExercise = async (ex) => {
    const key = `${activeDayPlan.id}:${ex.id}`;
    const draft = drafts[key];
    if (!draft || loggingExId !== null) return;
    const parsedWeight = parseDecimal(draft.weightInput);
    const parsedSets = parsePositiveInt(draft.setsInput, 8);
    const parsedReps = parsePositiveInt(draft.repsInput, 1e3);
    if (parsedWeight === null || parsedSets === null || parsedReps === null) {
      updateExerciseDraft(ex.id, (cur) => ({
        ...cur,
        validationError: "Enter valid weight (\u2265 0), sets (1\u20138), and reps (\u2265 1)."
      }));
      return;
    }
    const validatedRows = [];
    for (const row of draft.set_details) {
      const rowW = parseDecimal(row.weightInput);
      const rowR = parsePositiveInt(row.repsInput, 1e3);
      if (rowW === null || rowR === null) {
        updateExerciseDraft(ex.id, (cur) => ({
          ...cur,
          validationError: `Set ${row.set} needs a valid weight and reps.`
        }));
        return;
      }
      validatedRows.push({
        ...row,
        weight_kg: rowW,
        reps: rowR,
        weightInput: formatNum(rowW),
        repsInput: String(rowR)
      });
    }
    const checkedRows = validatedRows.filter((s) => s.done);
    const useCheckedOnly = draft.expanded && !draft.editingEntryId && checkedRows.length > 0 && checkedRows.length < validatedRows.length;
    const rowsToSave = (useCheckedOnly ? checkedRows : validatedRows).map((r2, idx) => ({
      set: idx + 1,
      weight_kg: r2.weight_kg,
      reps: r2.reps,
      done: true
    }));
    const payloadWeight = rowsToSave.length ? Math.max(...rowsToSave.map((s) => s.weight_kg)) : parsedWeight;
    const payloadReps = rowsToSave.length ? rowsToSave[0].reps : parsedReps;
    const payloadSets = rowsToSave.length || parsedSets;
    const isUpdate = Boolean(draft.editingEntryId);
    setLoggingExId(ex.id);
    updateExerciseDraft(ex.id, (cur) => ({ ...cur, validationError: null }));
    try {
      await onLogStrength({
        entry_id: draft.editingEntryId ?? void 0,
        workout_day: activeDayPlan.id,
        exercise_id: ex.id,
        exercise_name: ex.name,
        target_muscles: [...ex.primary_muscles, ...ex.secondary_muscles],
        sets_completed: payloadSets,
        reps: payloadReps,
        weight_kg: payloadWeight,
        rpe: draft.rpe,
        set_details: rowsToSave,
        is_timed_sec: ex.isTimedSec ? true : void 0,
        duration_min: ex.defaultMin,
        met_value: ex.met
      });
      playTone(880, 150);
      const unit = ex.isTimedSec ? "s" : "";
      const weightLabel = payloadWeight > 0 ? `${formatNum(payloadWeight)} kg` : "BW";
      const summary = `${payloadSets}\xD7${payloadReps}${unit} @ ${weightLabel} \xB7 RPE ${draft.rpe}`;
      setRecentlySaved((prev) => ({ ...prev, [ex.id]: { mode: isUpdate ? "updated" : "logged", summary } }));
      if (savedTimersRef.current[ex.id]) window.clearTimeout(savedTimersRef.current[ex.id]);
      savedTimersRef.current[ex.id] = window.setTimeout(() => {
        setRecentlySaved((prev) => {
          const copy = { ...prev };
          delete copy[ex.id];
          return copy;
        });
      }, 3500);
      const existingSetsToday = (strengthProg?.today_logs ?? []).filter((l) => l.exercise_id === ex.id && l.workout_day === activeDayPlan.id).reduce((sum, l) => sum + l.sets_completed, 0);
      const remainingSets = !isUpdate ? Math.max(0, ex.targetSets - (existingSetsToday + payloadSets)) : 0;
      const nextSetCount = remainingSets > 0 ? remainingSets : Math.max(1, Math.min(8, ex.targetSets));
      const nextRows = Array.from({ length: nextSetCount }, (_, i) => ({
        set: i + 1,
        weightInput: formatNum(payloadWeight),
        repsInput: String(payloadReps),
        weight_kg: payloadWeight,
        reps: payloadReps,
        done: false
      }));
      setDrafts((prev) => ({
        ...prev,
        [key]: {
          weightInput: formatNum(payloadWeight),
          setsInput: String(nextSetCount),
          repsInput: String(payloadReps),
          weight_kg: payloadWeight,
          sets: nextSetCount,
          reps: payloadReps,
          rpe: draft.rpe,
          set_details: nextRows,
          expanded: false,
          editingEntryId: null,
          validationError: null
        }
      }));
    } catch {
    } finally {
      setLoggingExId(null);
    }
  };
  const selectedEx = EXERCISE_CATALOG.find((e) => e.id === selectedExId) ?? EXERCISE_CATALOG[0];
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
  const markerX = 20 + markerT * 220;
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
  const todayLogs = strengthProg?.today_logs ?? [];
  const todayLogsByDayEx = /* @__PURE__ */ new Map();
  for (const log of todayLogs) {
    const dayKey = `${log.workout_day}:${log.exercise_id}`;
    const list = todayLogsByDayEx.get(dayKey);
    if (list) list.push(log);
    else todayLogsByDayEx.set(dayKey, [log]);
  }
  const getDayStats = (day) => {
    let targetSets = 0;
    let loggedSets = 0;
    let completedEx = 0;
    let partialEx = 0;
    let totalEx = 0;
    for (const ss of day.supersets) {
      for (const ex of ss.exercises) {
        totalEx += 1;
        targetSets += ex.targetSets;
        const exSets = (todayLogsByDayEx.get(`${day.id}:${ex.id}`) ?? []).reduce((sum, l) => sum + l.sets_completed, 0);
        loggedSets += Math.min(ex.targetSets, exSets);
        if (exSets >= ex.targetSets) completedEx += 1;
        else if (exSets > 0) partialEx += 1;
      }
    }
    const pct = targetSets > 0 ? Math.min(100, Math.round(loggedSets / targetSets * 100)) : 0;
    return { targetSets, loggedSets, completedEx, partialEx, totalEx, pct };
  };
  const activeDayStats = getDayStats(activeDayPlan);
  const todayWorkouts = state.workouts_14d.filter((w) => w.date === state.today);
  const tvaDoneToday = Boolean(habitToday?.tva_vacuums_done);
  const commuteOrStepsDone = commuteToWork && commuteToHome || (habitToday?.steps_count ?? 0) >= 7500;
  const routineCompletedCount = (morningStretchDone ? 1 : 0) + (tvaDoneToday ? 1 : 0) + (commuteOrStepsDone ? 1 : 0);
  const routinePct = Math.round(routineCompletedCount / 3 * 100);
  const stretchStepPct = Math.min(
    100,
    Math.round((morningStretchDone ? STRETCH_ROUTINE_STEPS.length : stretchStepsDone.length) / STRETCH_ROUTINE_STEPS.length * 100)
  );
  const weeklyMetPct = Math.min(100, Math.round(weeklyMetMin / 1100 * 100));
  const activeStretchStep = STRETCH_ROUTINE_STEPS[stretchStepIdx] ?? STRETCH_ROUTINE_STEPS[0];
  const nextStretchStep = STRETCH_ROUTINE_STEPS[stretchStepIdx + 1] ?? null;
  return /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexDirection: "column", gap: 16 }, children: [
    /* @__PURE__ */ jsx12("div", { className: "somatic-section-tabs", "aria-label": "Activity type", children: ["sport", "strength", "routine"].map((id, i) => /* @__PURE__ */ jsx12("button", { "aria-pressed": section === id, onClick: () => setSection(id), children: ["Log sport", "Strength", "Mobility"][i] }, id)) }),
    section === "sport" && /* @__PURE__ */ jsxs12(Fragment5, { children: [
      /* @__PURE__ */ jsxs12("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
        /* @__PURE__ */ jsx12("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }, children: /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
          /* @__PURE__ */ jsx12(TrainNavIcon, { size: 17 }),
          /* @__PURE__ */ jsx12("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Log an activity" })
        ] }) }),
        /* @__PURE__ */ jsxs12("div", { style: { display: "grid", gridTemplateColumns: "minmax(0, 1.8fr) minmax(0, 1fr)", gap: 8 }, children: [
          /* @__PURE__ */ jsxs12("label", { className: "somatic-field-grow", children: [
            /* @__PURE__ */ jsx12("span", { className: "somatic-field-label", children: "Exercise or Sport" }),
            /* @__PURE__ */ jsx12(
              "select",
              {
                value: selectedEx.id,
                onChange: (e) => {
                  const ex = EXERCISE_CATALOG.find((x) => x.id === e.target.value);
                  setSelectedExId(e.target.value);
                  if (ex) setExDuration(ex.default_min);
                },
                className: "somatic-select",
                children: EXERCISE_CATALOG.map((ex) => /* @__PURE__ */ jsx12("option", { value: ex.id, children: ex.name }, ex.id))
              }
            )
          ] }),
          /* @__PURE__ */ jsxs12("label", { className: "somatic-field-grow", children: [
            /* @__PURE__ */ jsx12("span", { className: "somatic-field-label", children: "Duration (min)" }),
            /* @__PURE__ */ jsx12(
              "input",
              {
                type: "number",
                inputMode: "numeric",
                min: 1,
                max: 1440,
                value: exDuration || "",
                onChange: (e) => {
                  const minutes = Math.round(e.target.valueAsNumber);
                  setExDuration(Number.isFinite(minutes) ? minutes : 0);
                },
                className: "somatic-input somatic-mono"
              }
            )
          ] })
        ] }),
        /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexWrap: "wrap", gap: 4 }, children: [
          selectedEx.primary_muscles.map((m) => /* @__PURE__ */ jsxs12("span", { className: "somatic-pill somatic-pill-sage", style: { fontSize: 10 }, children: [
            "Primary: ",
            MUSCLE_LABELS[m]
          ] }, m)),
          selectedEx.secondary_muscles.map((m) => /* @__PURE__ */ jsx12("span", { className: "somatic-pill", style: { fontSize: 10 }, children: MUSCLE_LABELS[m] }, m))
        ] }),
        /* @__PURE__ */ jsx12(
          "button",
          {
            type: "button",
            disabled: savingActivity || exDuration < 1 || exDuration > 1440,
            onClick: async () => {
              setSavingActivity(true);
              try {
                await onLogWorkout({
                  modality: selectedEx.modality,
                  exercise_id: selectedEx.id,
                  target_muscles: [...selectedEx.primary_muscles, ...selectedEx.secondary_muscles],
                  duration_min: exDuration,
                  met_value: selectedEx.met,
                  completed: true
                });
              } catch {
              } finally {
                setSavingActivity(false);
              }
            },
            className: "somatic-btn-primary",
            style: { width: "100%" },
            children: savingActivity ? "Saving\u2026" : "Save activity"
          }
        )
      ] }),
      /* @__PURE__ */ jsxs12("div", { className: "somatic-card", children: [
        /* @__PURE__ */ jsx12("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--s-muted)" }, children: "Today's Scheduled Plan" }),
        /* @__PURE__ */ jsx12("h3", { className: "somatic-serif", style: { fontSize: 18, fontWeight: 600, margin: "4px 0 0" }, children: todayPlan.title }),
        /* @__PURE__ */ jsx12("p", { style: { fontSize: 12, color: "var(--s-muted)", margin: "6px 0 0", lineHeight: 1.5 }, children: todayPlan.detail }),
        /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", marginTop: 12, gap: 8 }, children: [
          /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontSize: 12, color: "var(--s-sage)", fontWeight: 600 }, children: [
            todayPlan.dur,
            " min \xB7 ",
            todayPlan.met,
            " METs (",
            Math.round(todayPlan.dur * todayPlan.met),
            " MET-min)"
          ] }),
          todayPlan.modality.startsWith("day_") ? /* @__PURE__ */ jsx12("button", { type: "button", className: "somatic-btn", onClick: () => setSection("strength"), children: (strengthProg?.today_logs ?? []).some((log) => log.workout_day === todayPlan.modality) ? "Logged via Strength Split" : "Open strength routine" }) : /* @__PURE__ */ jsx12(
            "button",
            {
              type: "button",
              onClick: () => onLogWorkout({
                modality: todayPlan.modality,
                duration_min: todayPlan.dur,
                met_value: todayPlan.met,
                completed: true
              }).catch(() => {
              }),
              className: "somatic-btn-primary",
              style: { borderRadius: 999, padding: "8px 16px", fontSize: 12 },
              children: "Log planned session"
            }
          )
        ] })
      ] }),
      /* @__PURE__ */ jsxs12("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 8 }, children: [
        /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
          /* @__PURE__ */ jsxs12("span", { style: { fontSize: 13, fontWeight: 600 }, children: [
            "Recorded today (",
            formatDisplayDate(state.today),
            ")"
          ] }),
          /* @__PURE__ */ jsx12("span", { className: `somatic-status-pill somatic-mono ${todayWorkouts.length > 0 ? "somatic-status-pill--complete" : "somatic-status-pill--pending"}`, children: todayWorkouts.length > 0 ? `${todayWorkouts.length} session${todayWorkouts.length === 1 ? "" : "s"}` : "None yet" })
        ] }),
        todayWorkouts.length === 0 ? /* @__PURE__ */ jsx12("div", { style: { fontSize: 12, color: "var(--s-muted)" }, children: "No activities recorded yet today. Save an activity above or open the Strength tab." }) : /* @__PURE__ */ jsx12("div", { style: { display: "flex", flexDirection: "column", gap: 6 }, children: todayWorkouts.map((w) => {
          const exList = w.exercises ?? [];
          const label = exList.length > 1 ? `${w.modality.replace("_", " ").toUpperCase()} \xB7 ${exList.length} exercises` : exList[0]?.name ? `${exList[0].name} \xB7 ${exList[0].sets ?? 3}\xD7${exList[0].reps ?? 8}${exList[0].weight_kg ? ` @ ${exList[0].weight_kg} kg` : ""}` : EXERCISE_CATALOG.find((e) => e.id === w.exercise_id)?.name ?? w.modality.replaceAll("_", " ");
          return /* @__PURE__ */ jsxs12("div", { className: "somatic-alt-row", style: { fontSize: 12 }, children: [
            /* @__PURE__ */ jsx12("span", { style: { minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", fontWeight: 500 }, children: label }),
            /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }, children: [
              /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-sage)", fontWeight: 600 }, children: [
                w.duration_min,
                " min \xB7 +",
                Math.round(w.met_minutes),
                " MET-m"
              ] }),
              onDeleteWorkout && /* @__PURE__ */ jsx12(
                "button",
                {
                  type: "button",
                  onClick: () => void onDeleteWorkout(w.id).catch(() => {
                  }),
                  "aria-label": `Remove ${label}`,
                  className: "somatic-chip",
                  style: { minHeight: 32, padding: "2px 7px", color: "var(--s-rust)", borderColor: "var(--s-rust)" },
                  children: /* @__PURE__ */ jsx12(TrashIcon, { size: 12 })
                }
              )
            ] })
          ] }, w.id);
        }) })
      ] })
    ] }),
    section === "strength" && /* @__PURE__ */ jsxs12("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 14 }, children: [
      /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
        /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
          /* @__PURE__ */ jsx12(TrainNavIcon, { size: 18 }),
          /* @__PURE__ */ jsxs12("div", { children: [
            /* @__PURE__ */ jsx12("h2", { className: "somatic-serif", style: { fontSize: 20, fontWeight: 600, margin: 0 }, children: "Home strength program" }),
            /* @__PURE__ */ jsxs12("div", { style: { fontSize: 11, color: "var(--s-muted)", marginTop: 2 }, children: [
              "Bench Press (up to 50 kg at home) + 2 Adjustable Dumbbells \xB7 Starts Mon ",
              formatDisplayDate(PROGRAM_START_DATE)
            ] })
          ] })
        ] }),
        /* @__PURE__ */ jsx12("span", { className: "somatic-pill somatic-pill-sage somatic-mono", style: { fontSize: 10 }, children: "Mon / Wed / Fri \xB7 Superset Format" })
      ] }),
      /* @__PURE__ */ jsxs12("div", { className: "somatic-grid-responsive-2", children: [
        /* @__PURE__ */ jsxs12("div", { style: { padding: 12, borderRadius: 14, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: [
          /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }, children: [
            /* @__PURE__ */ jsxs12("span", { style: { display: "inline-flex", alignItems: "center", gap: 5, fontSize: 12, fontWeight: 600 }, children: [
              /* @__PURE__ */ jsx12(TrophyIcon, { size: 14 }),
              "Bench Press Goal"
            ] }),
            /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 700, color: "var(--s-sage)" }, children: [
              benchGoal.current_kg,
              " / 100 kg"
            ] })
          ] }),
          /* @__PURE__ */ jsxs12("div", { style: { position: "relative", height: 8, borderRadius: 99, background: "var(--s-surface)", border: "1px solid var(--s-border)", marginTop: 8, overflow: "hidden" }, children: [
            /* @__PURE__ */ jsx12("div", { style: { width: `${benchGoal.absolute_pct}%`, height: "100%", background: "var(--s-sage)", borderRadius: 99 } }),
            /* @__PURE__ */ jsx12(
              "div",
              {
                title: "50 kg home bench plate cap",
                style: { position: "absolute", left: "50%", top: 0, bottom: 0, width: 2, background: "var(--s-amber)" }
              }
            )
          ] }),
          /* @__PURE__ */ jsxs12("div", { className: "somatic-mono", style: { display: "flex", justifyContent: "space-between", fontSize: 10, color: "var(--s-muted)", marginTop: 5 }, children: [
            /* @__PURE__ */ jsx12("span", { children: "Start 42 kg" }),
            /* @__PURE__ */ jsx12("span", { style: { color: "var(--s-amber)" }, children: "50 kg Home Cap" }),
            /* @__PURE__ */ jsx12("span", { children: "Goal 100 kg" })
          ] })
        ] }),
        /* @__PURE__ */ jsxs12("div", { style: { padding: 12, borderRadius: 14, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: [
          /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }, children: [
            /* @__PURE__ */ jsxs12("span", { style: { display: "inline-flex", alignItems: "center", gap: 5, fontSize: 12, fontWeight: 600 }, children: [
              /* @__PURE__ */ jsx12(TrophyIcon, { size: 14 }),
              "Dumbbell Curl Goal"
            ] }),
            /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 700, color: "var(--s-sage)" }, children: [
              curlGoal.current_kg,
              " / 25 kg"
            ] })
          ] }),
          /* @__PURE__ */ jsx12("div", { style: { position: "relative", height: 8, borderRadius: 99, background: "var(--s-surface)", border: "1px solid var(--s-border)", marginTop: 8, overflow: "hidden" }, children: /* @__PURE__ */ jsx12("div", { style: { width: `${curlGoal.absolute_pct}%`, height: "100%", background: "var(--s-sage)", borderRadius: 99 } }) }),
          /* @__PURE__ */ jsxs12("div", { className: "somatic-mono", style: { display: "flex", justifyContent: "space-between", fontSize: 10, color: "var(--s-muted)", marginTop: 5 }, children: [
            /* @__PURE__ */ jsx12("span", { children: "Start 10 kg" }),
            /* @__PURE__ */ jsxs12("span", { children: [
              curlGoal.pct,
              "% of climb"
            ] }),
            /* @__PURE__ */ jsx12("span", { children: "Goal 25 kg" })
          ] })
        ] })
      ] }),
      /* @__PURE__ */ jsxs12(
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
            /* @__PURE__ */ jsx12("div", { className: "somatic-seg-3", children: HOME_STRENGTH_DAYS.map((day) => {
              const active = day.id === activeDayId;
              const dStats = getDayStats(day);
              const hasWork = dStats.completedEx > 0 || dStats.partialEx > 0;
              return /* @__PURE__ */ jsxs12(
                "button",
                {
                  type: "button",
                  onClick: () => setActiveDayId(day.id),
                  className: `somatic-seg-btn ${active ? "somatic-seg-btn-active" : ""}`,
                  children: [
                    /* @__PURE__ */ jsx12("span", { children: day.shortLabel }),
                    hasWork && /* @__PURE__ */ jsx12("span", { className: "somatic-mono", style: { fontSize: 10, opacity: 0.9 }, children: dStats.completedEx === dStats.totalEx ? "\u2713" : `${dStats.completedEx}/${dStats.totalEx}` })
                  ]
                },
                day.id
              );
            }) }),
            /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 6 }, children: [
              /* @__PURE__ */ jsxs12("div", { style: { display: "inline-flex", alignItems: "center", gap: 6, padding: "4px 10px", borderRadius: 999, border: "1px solid var(--s-border)", background: "var(--s-surface)" }, children: [
                /* @__PURE__ */ jsx12(TimerIcon, { size: 14 }),
                /* @__PURE__ */ jsx12(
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
                /* @__PURE__ */ jsxs12(
                  "button",
                  {
                    type: "button",
                    onClick: startSessionTimer,
                    className: "somatic-chip",
                    style: { minHeight: 36, padding: "2px 9px", fontSize: 11, color: "var(--s-sage)", borderColor: "var(--s-sage)", fontWeight: 600 },
                    children: [
                      sessionRunning ? /* @__PURE__ */ jsx12(PauseIcon, { size: 10 }) : /* @__PURE__ */ jsx12(PlayIcon, { size: 10 }),
                      sessionRunning ? "Pause" : "Go"
                    ]
                  }
                ),
                /* @__PURE__ */ jsx12(
                  "button",
                  {
                    type: "button",
                    onClick: () => sessionTimer.reset(SESSION_SECONDS),
                    className: "somatic-chip",
                    style: { minHeight: 36, padding: "2px 8px", fontSize: 10 },
                    children: "Reset"
                  }
                )
              ] }),
              restRunning || restSecLeft > 0 ? /* @__PURE__ */ jsxs12("div", { style: { display: "inline-flex", alignItems: "center", gap: 6, padding: "4px 10px", borderRadius: 999, border: "1px solid var(--s-sage)", background: "rgba(75, 99, 68, 0.14)" }, children: [
                /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontSize: 13, fontWeight: 700, color: "var(--s-sage)" }, children: [
                  "Rest ",
                  formatMMSS(restSecLeft)
                ] }),
                /* @__PURE__ */ jsx12(
                  "button",
                  {
                    type: "button",
                    onClick: () => restTimer.reset(0),
                    className: "somatic-chip",
                    style: { minHeight: 36, padding: "2px 8px", fontSize: 10 },
                    children: "Stop"
                  }
                )
              ] }) : /* @__PURE__ */ jsxs12("div", { style: { display: "inline-flex", gap: 5 }, children: [
                /* @__PURE__ */ jsx12("button", { type: "button", onClick: () => startRestTimer(60), className: "somatic-chip", style: { minHeight: 36, fontSize: 11, color: "var(--s-ink)" }, children: "60s Rest" }),
                /* @__PURE__ */ jsx12("button", { type: "button", onClick: () => startRestTimer(90), className: "somatic-chip", style: { minHeight: 36, fontSize: 11, color: "var(--s-ink)" }, children: "90s Rest" })
              ] })
            ] })
          ]
        }
      ),
      /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
        /* @__PURE__ */ jsxs12("div", { style: { fontSize: 12, color: "var(--s-muted)", flex: 1, minWidth: 200 }, children: [
          /* @__PURE__ */ jsx12("strong", { style: { color: "var(--s-ink)" }, children: activeDayPlan.title }),
          " \u2014 ",
          activeDayPlan.subtitle
        ] }),
        /* @__PURE__ */ jsx12(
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
      /* @__PURE__ */ jsxs12(
        "div",
        {
          style: {
            padding: 12,
            borderRadius: 14,
            border: "1px solid var(--s-border)",
            background: "var(--s-bg)",
            display: "flex",
            flexDirection: "column",
            gap: 8
          },
          children: [
            /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 6 }, children: [
              /* @__PURE__ */ jsxs12("span", { style: { fontSize: 12, fontWeight: 700 }, children: [
                "Workout Progress \xB7 ",
                activeDayStats.completedEx,
                "/",
                activeDayStats.totalEx,
                " exercises complete"
              ] }),
              /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 700, color: activeDayStats.pct >= 100 ? "var(--s-sage)" : "var(--s-ink)" }, children: [
                activeDayStats.loggedSets,
                "/",
                activeDayStats.targetSets,
                " sets (",
                activeDayStats.pct,
                "%)"
              ] })
            ] }),
            /* @__PURE__ */ jsx12(
              "div",
              {
                role: "progressbar",
                "aria-label": `${activeDayPlan.shortLabel} workout progress`,
                "aria-valuemin": 0,
                "aria-valuemax": activeDayStats.targetSets,
                "aria-valuenow": activeDayStats.loggedSets,
                className: "somatic-progress-track",
                style: { height: 9 },
                children: /* @__PURE__ */ jsx12(
                  "div",
                  {
                    className: `somatic-progress-fill ${activeDayStats.pct >= 100 ? "somatic-progress-fill--complete" : ""}`,
                    style: { width: `${activeDayStats.pct}%` }
                  }
                )
              }
            ),
            /* @__PURE__ */ jsx12("div", { className: "somatic-day-summary-chips", children: activeDayPlan.supersets.flatMap(
              (ss, ssIdx) => ss.exercises.map((ex, slotIdx) => {
                const exSets = (todayLogsByDayEx.get(`${activeDayPlan.id}:${ex.id}`) ?? []).reduce((sum, l) => sum + l.sets_completed, 0);
                const isDone = exSets >= ex.targetSets;
                const isPartial = exSets > 0 && !isDone;
                const shortName = ex.name.split(" ").slice(0, 2).join(" ");
                return /* @__PURE__ */ jsxs12(
                  "button",
                  {
                    type: "button",
                    onClick: () => {
                      document.getElementById(`ex-${activeDayPlan.id}-${ex.id}`)?.scrollIntoView?.({ behavior: "smooth", block: "nearest" });
                    },
                    className: `somatic-status-pill somatic-mono ${isDone ? "somatic-status-pill--complete" : isPartial ? "somatic-status-pill--partial" : "somatic-status-pill--pending"}`,
                    style: { cursor: "pointer" },
                    children: [
                      ssIdx + 1,
                      slotIdx === 0 ? "A" : "B",
                      " ",
                      shortName,
                      " \xB7 ",
                      exSets,
                      "/",
                      ex.targetSets
                    ]
                  },
                  `${ss.id}-${ex.id}`
                );
              })
            ) })
          ]
        }
      ),
      /* @__PURE__ */ jsx12("div", { style: { display: "flex", flexDirection: "column", gap: 14 }, children: activeDayPlan.supersets.map((ss) => {
        const ssTargetSets = ss.exercises.reduce((sum, ex) => sum + ex.targetSets, 0);
        const ssLoggedSets = ss.exercises.reduce(
          (sum, ex) => sum + Math.min(ex.targetSets, (todayLogsByDayEx.get(`${activeDayPlan.id}:${ex.id}`) ?? []).reduce((s, l) => s + l.sets_completed, 0)),
          0
        );
        const ssPct = ssTargetSets > 0 ? Math.min(100, Math.round(ssLoggedSets / ssTargetSets * 100)) : 0;
        return /* @__PURE__ */ jsxs12("div", { className: "somatic-superset-box", children: [
          /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: 6 }, children: [
            /* @__PURE__ */ jsx12("span", { className: "somatic-mono", style: { fontSize: 11, fontWeight: 700, color: "var(--s-sage)", textTransform: "uppercase" }, children: ss.label }),
            /* @__PURE__ */ jsxs12("span", { className: `somatic-status-pill somatic-mono ${ssPct >= 100 ? "somatic-status-pill--complete" : ssLoggedSets > 0 ? "somatic-status-pill--partial" : "somatic-status-pill--pending"}`, children: [
              ssLoggedSets,
              "/",
              ssTargetSets,
              " sets \xB7 ",
              ssPct >= 100 ? "Complete \u2713" : ssLoggedSets > 0 ? "In progress" : "Not started"
            ] })
          ] }),
          /* @__PURE__ */ jsx12(
            "div",
            {
              role: "progressbar",
              "aria-label": `${ss.label} progress`,
              "aria-valuemin": 0,
              "aria-valuemax": ssTargetSets,
              "aria-valuenow": ssLoggedSets,
              className: "somatic-progress-track",
              style: { height: 5 },
              children: /* @__PURE__ */ jsx12(
                "div",
                {
                  className: `somatic-progress-fill ${ssPct >= 100 ? "somatic-progress-fill--complete" : ""}`,
                  style: { width: `${ssPct}%` }
                }
              )
            }
          ),
          /* @__PURE__ */ jsx12("span", { style: { fontSize: 11, color: "var(--s-muted)" }, children: ss.restNote }),
          /* @__PURE__ */ jsx12("div", { className: "somatic-two-col", style: { gap: 12 }, children: ss.exercises.map((ex, slotIdx) => {
            const refMap = strengthProg?.last_by_exercise ?? {};
            const draft = drafts[`${activeDayPlan.id}:${ex.id}`] ?? buildInitialDraft(ex, refMap);
            const prevEntry = strengthProg?.prev_by_exercise?.[ex.id] ?? (strengthProg?.last_by_exercise?.[ex.id]?.date !== state.today ? strengthProg?.last_by_exercise?.[ex.id] : void 0);
            const exTodayLogs = todayLogsByDayEx.get(`${activeDayPlan.id}:${ex.id}`) ?? [];
            const setsToday = exTodayLogs.reduce((sum, l) => sum + l.sets_completed, 0);
            const exPct = Math.min(100, Math.round(setsToday / ex.targetSets * 100));
            const exComplete = setsToday >= ex.targetSets;
            const exPartial = setsToday > 0 && !exComplete;
            const artMissing = Boolean(missingArt[ex.id]);
            const savedBanner = recentlySaved[ex.id];
            const checkedCount = draft.set_details.filter((s) => s.done).length;
            const useCheckedOnly = draft.expanded && !draft.editingEntryId && checkedCount > 0 && checkedCount < draft.set_details.length;
            const ctaSetsCount = useCheckedOnly ? checkedCount : draft.sets;
            const activeRows = useCheckedOnly ? draft.set_details.filter((s) => s.done) : draft.set_details;
            const hasVariedReps = activeRows.length > 1 && activeRows.some((r2) => r2.reps !== activeRows[0].reps);
            const ctaUnit = ex.isTimedSec ? "s" : "";
            const ctaWeight = draft.weight_kg > 0 ? `${formatNum(draft.weight_kg)}kg` : "BW";
            const ctaVolume = hasVariedReps ? `${ctaSetsCount} sets (${activeRows.map((r2) => r2.reps).join("/")}${ctaUnit})` : `${ctaSetsCount}\xD7${draft.reps}${ctaUnit}`;
            return /* @__PURE__ */ jsxs12(
              "div",
              {
                id: `ex-${activeDayPlan.id}-${ex.id}`,
                style: {
                  padding: 12,
                  borderRadius: 14,
                  border: `1.5px solid ${draft.editingEntryId ? "var(--s-amber)" : exComplete ? "rgba(75, 99, 68, 0.55)" : exPartial ? "rgba(196, 108, 39, 0.45)" : "var(--s-border)"}`,
                  background: exComplete ? "rgba(75, 99, 68, 0.06)" : "var(--s-surface)",
                  display: "flex",
                  flexDirection: "column",
                  gap: 9
                },
                children: [
                  /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexDirection: "column", gap: 8 }, children: [
                    /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }, children: [
                      /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: [
                        slotIdx === 0 ? "A" : "B",
                        " \xB7 ",
                        ex.equipment,
                        " \xB7 ",
                        ex.targetSets,
                        "\xD7",
                        ex.repRange
                      ] }),
                      /* @__PURE__ */ jsxs12(
                        "span",
                        {
                          className: `somatic-status-pill somatic-mono ${exComplete ? "somatic-status-pill--complete" : exPartial ? "somatic-status-pill--partial" : "somatic-status-pill--pending"}`,
                          children: [
                            exComplete && /* @__PURE__ */ jsx12(CheckIcon, { size: 10 }),
                            exComplete ? `Complete \xB7 ${setsToday}/${ex.targetSets}` : exPartial ? `In progress \xB7 ${setsToday}/${ex.targetSets}` : "Not recorded"
                          ]
                        }
                      )
                    ] }),
                    !artMissing ? /* @__PURE__ */ jsx12(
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
                        children: /* @__PURE__ */ jsx12(
                          "img",
                          {
                            src: ex.imageUrl,
                            alt: `Crocodile performing ${ex.name}`,
                            onError: () => setMissingArt((m) => ({ ...m, [ex.id]: true })),
                            style: { width: "100%", maxHeight: 205, objectFit: "contain", display: "block", margin: "0 auto" }
                          }
                        )
                      }
                    ) : /* @__PURE__ */ jsxs12(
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
                          /* @__PURE__ */ jsx12(TrainNavIcon, { size: 18 }),
                          /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontSize: 10 }, children: [
                            "Croc slot: ",
                            ex.slotFilename
                          ] })
                        ]
                      }
                    ),
                    /* @__PURE__ */ jsxs12("div", { children: [
                      /* @__PURE__ */ jsx12("div", { style: { fontSize: 14, fontWeight: 700 }, children: ex.name }),
                      /* @__PURE__ */ jsx12("div", { style: { fontSize: 11, color: "var(--s-muted)", marginTop: 2, lineHeight: 1.35 }, children: ex.cue })
                    ] }),
                    /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexDirection: "column", gap: 4 }, children: [
                      /* @__PURE__ */ jsxs12("div", { style: { display: "flex", justifyContent: "space-between", fontSize: 10 }, children: [
                        /* @__PURE__ */ jsx12("span", { style: { color: "var(--s-muted)" }, children: "Set progress" }),
                        /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontWeight: 600, color: exComplete ? "var(--s-sage)" : exPartial ? "var(--s-amber)" : "var(--s-muted)" }, children: [
                          setsToday,
                          " / ",
                          ex.targetSets,
                          " sets (",
                          exPct,
                          "%)"
                        ] })
                      ] }),
                      /* @__PURE__ */ jsx12(
                        "div",
                        {
                          role: "progressbar",
                          "aria-label": `${ex.name} progress`,
                          "aria-valuemin": 0,
                          "aria-valuemax": ex.targetSets,
                          "aria-valuenow": setsToday,
                          className: "somatic-progress-track",
                          children: /* @__PURE__ */ jsx12(
                            "div",
                            {
                              className: `somatic-progress-fill ${exComplete ? "somatic-progress-fill--complete" : ""}`,
                              style: { width: `${exPct}%` }
                            }
                          )
                        }
                      )
                    ] })
                  ] }),
                  exTodayLogs.length > 0 && /* @__PURE__ */ jsxs12("div", { className: "somatic-recorded-box", children: [
                    /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }, children: [
                      /* @__PURE__ */ jsx12("span", { className: "somatic-mono", style: { fontSize: 10, fontWeight: 700, color: "var(--s-sage)", textTransform: "uppercase" }, children: "Recorded today" }),
                      /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-sage)" }, children: [
                        setsToday,
                        " set",
                        setsToday === 1 ? "" : "s"
                      ] })
                    ] }),
                    exTodayLogs.map((entry) => {
                      const varied = entry.set_details?.length > 1 && entry.set_details.some(
                        (r2) => r2.weight_kg !== entry.set_details[0].weight_kg || r2.reps !== entry.set_details[0].reps
                      );
                      const wText = entry.weight_kg > 0 ? `${formatNum(entry.weight_kg)} kg` : "BW";
                      const isConfirmingDelete = confirmDeleteLogId === entry.id;
                      return /* @__PURE__ */ jsxs12(
                        "div",
                        {
                          style: {
                            display: "flex",
                            flexDirection: "column",
                            gap: 5,
                            paddingTop: 5,
                            borderTop: "1px solid rgba(75, 99, 68, 0.2)"
                          },
                          children: [
                            /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6, flexWrap: "wrap" }, children: [
                              /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontSize: 11, fontWeight: 600 }, children: [
                                entry.sets_completed,
                                "\xD7",
                                entry.reps,
                                ex.isTimedSec ? "s" : "",
                                " @ ",
                                wText,
                                " \xB7 RPE ",
                                entry.rpe
                              ] }),
                              /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", gap: 4 }, children: [
                                /* @__PURE__ */ jsx12(
                                  "button",
                                  {
                                    type: "button",
                                    "aria-label": `Edit ${ex.name} entry`,
                                    onClick: () => startEditingEntry(ex, entry),
                                    className: "somatic-chip",
                                    style: { minHeight: 30, padding: "2px 8px", fontSize: 10, color: "var(--s-ink)" },
                                    children: "Edit"
                                  }
                                ),
                                onDeleteWorkout && (isConfirmingDelete ? /* @__PURE__ */ jsxs12(Fragment5, { children: [
                                  /* @__PURE__ */ jsx12(
                                    "button",
                                    {
                                      type: "button",
                                      disabled: deletingLogId === entry.id,
                                      onClick: async () => {
                                        setDeletingLogId(entry.id);
                                        try {
                                          await onDeleteWorkout(entry.id);
                                          setConfirmDeleteLogId(null);
                                          if (draft.editingEntryId === entry.id) cancelEditingEntry(ex);
                                        } catch {
                                        } finally {
                                          setDeletingLogId(null);
                                        }
                                      },
                                      className: "somatic-chip",
                                      style: { minHeight: 30, padding: "2px 8px", fontSize: 10, color: "#ffffff", background: "var(--s-rust)", borderColor: "var(--s-rust)" },
                                      children: "Confirm"
                                    }
                                  ),
                                  /* @__PURE__ */ jsx12(
                                    "button",
                                    {
                                      type: "button",
                                      onClick: () => setConfirmDeleteLogId(null),
                                      className: "somatic-chip",
                                      style: { minHeight: 30, padding: "2px 8px", fontSize: 10 },
                                      children: "Keep"
                                    }
                                  )
                                ] }) : /* @__PURE__ */ jsx12(
                                  "button",
                                  {
                                    type: "button",
                                    "aria-label": `Remove ${ex.name} entry`,
                                    onClick: () => setConfirmDeleteLogId(entry.id),
                                    className: "somatic-chip",
                                    style: { minHeight: 30, padding: "2px 7px", fontSize: 10, color: "var(--s-rust)", borderColor: "rgba(163, 68, 53, 0.45)" },
                                    children: "Remove"
                                  }
                                ))
                              ] })
                            ] }),
                            varied && /* @__PURE__ */ jsx12("div", { style: { display: "flex", flexWrap: "wrap", gap: 4 }, children: entry.set_details.map((row, rIdx) => /* @__PURE__ */ jsxs12("span", { className: "somatic-pill somatic-mono", style: { fontSize: 9, padding: "2px 6px" }, children: [
                              "S",
                              row.set ?? rIdx + 1,
                              ": ",
                              row.weight_kg > 0 ? `${formatNum(row.weight_kg)}kg` : "BW",
                              "\xD7",
                              row.reps,
                              ex.isTimedSec ? "s" : ""
                            ] }, `${entry.id}-s${rIdx}`)) })
                          ]
                        },
                        entry.id
                      );
                    })
                  ] }),
                  /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexWrap: "wrap", alignItems: "center", gap: 5 }, children: [
                    /* @__PURE__ */ jsx12("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10 }, children: prevEntry ? `Prev (${formatDisplayDate(prevEntry.date)}): ${prevEntry.sets_completed}\xD7${prevEntry.reps}${ex.isTimedSec ? "s" : ""} @ ${prevEntry.weight_kg > 0 ? `${formatNum(prevEntry.weight_kg)}kg` : "BW"} \xB7 RPE ${prevEntry.rpe}` : `Start target: ${ex.defaultWeightKg > 0 ? `${ex.defaultWeightKg} kg` : "BW"} \xD7 ${ex.defaultReps}${ex.isTimedSec ? "s" : ""}` }),
                    ex.primary_muscles.slice(0, 3).map((m) => /* @__PURE__ */ jsx12(
                      "span",
                      {
                        className: `somatic-pill ${muscleStatus[m] === "worked_today" ? "somatic-pill-sage" : ""}`,
                        style: { fontSize: 9, padding: "2px 7px" },
                        children: MUSCLE_LABELS[m]
                      },
                      m
                    ))
                  ] }),
                  draft.editingEntryId && /* @__PURE__ */ jsxs12("div", { className: "somatic-banner-amber", style: { padding: "7px 10px", display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
                    /* @__PURE__ */ jsx12("span", { style: { fontSize: 11, fontWeight: 600 }, children: "Editing recorded entry" }),
                    /* @__PURE__ */ jsx12(
                      "button",
                      {
                        type: "button",
                        onClick: () => cancelEditingEntry(ex),
                        className: "somatic-chip",
                        style: { minHeight: 28, padding: "2px 8px", fontSize: 10 },
                        children: "Cancel"
                      }
                    )
                  ] }),
                  /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexDirection: "column", gap: 8 }, children: [
                    /* @__PURE__ */ jsxs12("label", { className: "somatic-field-grow", children: [
                      /* @__PURE__ */ jsxs12("span", { className: "somatic-field-label", children: [
                        "Weight (kg) \xB7 step \xB1",
                        ex.weightStepKg,
                        " kg"
                      ] }),
                      /* @__PURE__ */ jsxs12("div", { className: "somatic-stepper", children: [
                        /* @__PURE__ */ jsx12(
                          "button",
                          {
                            type: "button",
                            "aria-label": `Decrease ${ex.name} weight`,
                            className: "somatic-stepper-btn",
                            onClick: () => {
                              const nextW = Math.max(0, Math.round((draft.weight_kg - ex.weightStepKg) * 100) / 100);
                              updateExerciseDraft(ex.id, (cur) => ({
                                ...cur,
                                weight_kg: nextW,
                                weightInput: formatNum(nextW),
                                validationError: null,
                                set_details: cur.set_details.map((s) => ({
                                  ...s,
                                  weight_kg: nextW,
                                  weightInput: formatNum(nextW)
                                }))
                              }));
                            },
                            children: "\u2212"
                          }
                        ),
                        /* @__PURE__ */ jsx12(
                          "input",
                          {
                            type: "text",
                            inputMode: "decimal",
                            value: draft.weightInput,
                            onChange: (e) => {
                              const raw = e.target.value;
                              const parsed = parseDecimal(raw);
                              updateExerciseDraft(ex.id, (cur) => ({
                                ...cur,
                                weightInput: raw,
                                validationError: null,
                                ...parsed !== null ? {
                                  weight_kg: parsed,
                                  set_details: cur.set_details.map((s) => ({
                                    ...s,
                                    weight_kg: parsed,
                                    weightInput: formatNum(parsed)
                                  }))
                                } : {}
                              }));
                            },
                            onBlur: () => {
                              updateExerciseDraft(ex.id, (cur) => {
                                const parsed = parseDecimal(cur.weightInput);
                                const nextW = parsed !== null ? parsed : cur.weight_kg;
                                return { ...cur, weight_kg: nextW, weightInput: formatNum(nextW) };
                              });
                            },
                            className: "somatic-stepper-input somatic-mono"
                          }
                        ),
                        /* @__PURE__ */ jsx12(
                          "button",
                          {
                            type: "button",
                            "aria-label": `Increase ${ex.name} weight`,
                            className: "somatic-stepper-btn",
                            onClick: () => {
                              const nextW = Math.round((draft.weight_kg + ex.weightStepKg) * 100) / 100;
                              updateExerciseDraft(ex.id, (cur) => ({
                                ...cur,
                                weight_kg: nextW,
                                weightInput: formatNum(nextW),
                                validationError: null,
                                set_details: cur.set_details.map((s) => ({
                                  ...s,
                                  weight_kg: nextW,
                                  weightInput: formatNum(nextW)
                                }))
                              }));
                            },
                            children: "+"
                          }
                        )
                      ] })
                    ] }),
                    /* @__PURE__ */ jsxs12("div", { className: "somatic-grid-2", style: { gap: 8 }, children: [
                      /* @__PURE__ */ jsxs12("label", { className: "somatic-field-grow", children: [
                        /* @__PURE__ */ jsx12("span", { className: "somatic-field-label", children: "Sets" }),
                        /* @__PURE__ */ jsxs12("div", { className: "somatic-stepper", children: [
                          /* @__PURE__ */ jsx12(
                            "button",
                            {
                              type: "button",
                              "aria-label": `Decrease ${ex.name} sets`,
                              className: "somatic-stepper-btn",
                              disabled: draft.sets <= 1,
                              onClick: () => updateExerciseDraft(ex.id, (cur) => syncSetCount(cur, Math.max(1, cur.sets - 1))),
                              children: "\u2212"
                            }
                          ),
                          /* @__PURE__ */ jsx12(
                            "input",
                            {
                              type: "text",
                              inputMode: "numeric",
                              value: draft.setsInput,
                              onChange: (e) => {
                                const raw = e.target.value;
                                const parsed = parsePositiveInt(raw, 8);
                                updateExerciseDraft(
                                  ex.id,
                                  (cur) => parsed !== null ? syncSetCount(cur, parsed, raw) : { ...cur, setsInput: raw, validationError: null }
                                );
                              },
                              onBlur: () => {
                                updateExerciseDraft(ex.id, (cur) => {
                                  const parsed = parsePositiveInt(cur.setsInput, 8);
                                  const count = parsed !== null ? parsed : cur.sets;
                                  return syncSetCount(cur, count, String(count));
                                });
                              },
                              className: "somatic-stepper-input somatic-mono"
                            }
                          ),
                          /* @__PURE__ */ jsx12(
                            "button",
                            {
                              type: "button",
                              "aria-label": `Increase ${ex.name} sets`,
                              className: "somatic-stepper-btn",
                              disabled: draft.sets >= 8,
                              onClick: () => updateExerciseDraft(ex.id, (cur) => syncSetCount(cur, Math.min(8, cur.sets + 1))),
                              children: "+"
                            }
                          )
                        ] })
                      ] }),
                      /* @__PURE__ */ jsxs12("label", { className: "somatic-field-grow", children: [
                        /* @__PURE__ */ jsx12("span", { className: "somatic-field-label", children: ex.isTimedSec ? "Hold (s)" : "Reps" }),
                        /* @__PURE__ */ jsxs12("div", { className: "somatic-stepper", children: [
                          /* @__PURE__ */ jsx12(
                            "button",
                            {
                              type: "button",
                              "aria-label": `Decrease ${ex.name} ${ex.isTimedSec ? "hold seconds" : "reps"}`,
                              className: "somatic-stepper-btn",
                              disabled: draft.reps <= 1,
                              onClick: () => {
                                const step = ex.isTimedSec ? 5 : 1;
                                const nextR = Math.max(1, draft.reps - step);
                                updateExerciseDraft(ex.id, (cur) => ({
                                  ...cur,
                                  reps: nextR,
                                  repsInput: String(nextR),
                                  validationError: null,
                                  set_details: cur.set_details.map((s) => ({
                                    ...s,
                                    reps: nextR,
                                    repsInput: String(nextR)
                                  }))
                                }));
                              },
                              children: "\u2212"
                            }
                          ),
                          /* @__PURE__ */ jsx12(
                            "input",
                            {
                              type: "text",
                              inputMode: "numeric",
                              value: draft.repsInput,
                              onChange: (e) => {
                                const raw = e.target.value;
                                const parsed = parsePositiveInt(raw, 1e3);
                                updateExerciseDraft(ex.id, (cur) => ({
                                  ...cur,
                                  repsInput: raw,
                                  validationError: null,
                                  ...parsed !== null ? {
                                    reps: parsed,
                                    set_details: cur.set_details.map((s) => ({
                                      ...s,
                                      reps: parsed,
                                      repsInput: String(parsed)
                                    }))
                                  } : {}
                                }));
                              },
                              onBlur: () => {
                                updateExerciseDraft(ex.id, (cur) => {
                                  const parsed = parsePositiveInt(cur.repsInput, 1e3);
                                  const nextR = parsed !== null ? parsed : cur.reps;
                                  return { ...cur, reps: nextR, repsInput: String(nextR) };
                                });
                              },
                              className: "somatic-stepper-input somatic-mono"
                            }
                          ),
                          /* @__PURE__ */ jsx12(
                            "button",
                            {
                              type: "button",
                              "aria-label": `Increase ${ex.name} ${ex.isTimedSec ? "hold seconds" : "reps"}`,
                              className: "somatic-stepper-btn",
                              onClick: () => {
                                const step = ex.isTimedSec ? 5 : 1;
                                const nextR = draft.reps + step;
                                updateExerciseDraft(ex.id, (cur) => ({
                                  ...cur,
                                  reps: nextR,
                                  repsInput: String(nextR),
                                  validationError: null,
                                  set_details: cur.set_details.map((s) => ({
                                    ...s,
                                    reps: nextR,
                                    repsInput: String(nextR)
                                  }))
                                }));
                              },
                              children: "+"
                            }
                          )
                        ] })
                      ] })
                    ] })
                  ] }),
                  /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexDirection: "column", gap: 4 }, children: [
                    /* @__PURE__ */ jsxs12("div", { style: { display: "flex", justifyContent: "space-between", fontSize: 10 }, children: [
                      /* @__PURE__ */ jsx12("span", { style: { color: "var(--s-muted)" }, children: "Effort (RPE 6\u201310)" }),
                      /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontWeight: 600, color: draft.rpe >= 9 ? "var(--s-amber)" : "var(--s-sage)" }, children: [
                        "RPE ",
                        draft.rpe,
                        " \xB7 ",
                        RPE_HINTS[draft.rpe] ?? "Working set"
                      ] })
                    ] }),
                    /* @__PURE__ */ jsx12("div", { style: { display: "flex", gap: 4 }, children: [6, 7, 8, 9, 10].map((val) => /* @__PURE__ */ jsx12(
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
                  draft.expanded && /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexDirection: "column", gap: 6, paddingTop: 6, borderTop: "1px solid var(--s-border)" }, children: [
                    /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: 10, color: "var(--s-muted)" }, children: [
                      /* @__PURE__ */ jsxs12("span", { children: [
                        "Set-by-set (",
                        checkedCount,
                        "/",
                        draft.set_details.length,
                        " checked)"
                      ] }),
                      draft.set_details.length < 8 && /* @__PURE__ */ jsx12(
                        "button",
                        {
                          type: "button",
                          onClick: () => updateExerciseDraft(ex.id, (cur) => syncSetCount(cur, cur.set_details.length + 1)),
                          className: "somatic-chip",
                          style: { minHeight: 28, padding: "2px 8px", fontSize: 10, color: "var(--s-sage)", borderColor: "var(--s-sage)" },
                          children: "+ Add set"
                        }
                      )
                    ] }),
                    draft.set_details.map((st, idx) => /* @__PURE__ */ jsxs12("div", { className: "somatic-set-row", children: [
                      /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { color: "var(--s-muted)" }, children: [
                        "S",
                        st.set
                      ] }),
                      /* @__PURE__ */ jsx12(
                        "input",
                        {
                          type: "text",
                          inputMode: "decimal",
                          "aria-label": `${ex.name} Set ${st.set} weight`,
                          value: st.weightInput,
                          onChange: (e) => {
                            const raw = e.target.value;
                            const w = parseDecimal(raw);
                            updateExerciseDraft(ex.id, (cur) => {
                              const nextDetails = cur.set_details.map(
                                (row, j) => j === idx ? { ...row, weightInput: raw, ...w !== null ? { weight_kg: w } : {} } : row
                              );
                              const summary = summarizeSetRows(nextDetails, cur.weight_kg, cur.reps);
                              return {
                                ...cur,
                                set_details: nextDetails,
                                weight_kg: summary.weight,
                                weightInput: formatNum(summary.weight),
                                validationError: null
                              };
                            });
                          },
                          onBlur: () => {
                            updateExerciseDraft(ex.id, (cur) => {
                              const nextDetails = cur.set_details.map((row, j) => {
                                if (j !== idx) return row;
                                const parsed = parseDecimal(row.weightInput);
                                const nextW = parsed !== null ? parsed : row.weight_kg;
                                return { ...row, weight_kg: nextW, weightInput: formatNum(nextW) };
                              });
                              return { ...cur, set_details: nextDetails };
                            });
                          },
                          className: "somatic-input somatic-mono"
                        }
                      ),
                      /* @__PURE__ */ jsx12("span", { style: { fontSize: 10, color: "var(--s-muted)" }, children: "kg\xD7" }),
                      /* @__PURE__ */ jsx12(
                        "input",
                        {
                          type: "text",
                          inputMode: "numeric",
                          "aria-label": `${ex.name} Set ${st.set} reps`,
                          value: st.repsInput,
                          onChange: (e) => {
                            const raw = e.target.value;
                            const r2 = parsePositiveInt(raw, 1e3);
                            updateExerciseDraft(ex.id, (cur) => {
                              const nextDetails = cur.set_details.map(
                                (row, j) => j === idx ? { ...row, repsInput: raw, ...r2 !== null ? { reps: r2 } : {} } : row
                              );
                              const summary = summarizeSetRows(nextDetails, cur.weight_kg, cur.reps);
                              return {
                                ...cur,
                                set_details: nextDetails,
                                reps: summary.reps,
                                repsInput: String(summary.reps),
                                validationError: null
                              };
                            });
                          },
                          onBlur: () => {
                            updateExerciseDraft(ex.id, (cur) => {
                              const nextDetails = cur.set_details.map((row, j) => {
                                if (j !== idx) return row;
                                const parsed = parsePositiveInt(row.repsInput, 1e3);
                                const nextR = parsed !== null ? parsed : row.reps;
                                return { ...row, reps: nextR, repsInput: String(nextR) };
                              });
                              return { ...cur, set_details: nextDetails };
                            });
                          },
                          className: "somatic-input somatic-mono"
                        }
                      ),
                      /* @__PURE__ */ jsx12(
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
                      ),
                      /* @__PURE__ */ jsx12(
                        "button",
                        {
                          type: "button",
                          "aria-label": `Remove set ${st.set}`,
                          disabled: draft.set_details.length <= 1,
                          onClick: () => {
                            updateExerciseDraft(ex.id, (cur) => {
                              const remaining = cur.set_details.filter((_, j) => j !== idx).map((row, j) => ({ ...row, set: j + 1 }));
                              const summary = summarizeSetRows(remaining, cur.weight_kg, cur.reps);
                              return {
                                ...cur,
                                sets: remaining.length,
                                setsInput: String(remaining.length),
                                weight_kg: summary.weight,
                                weightInput: formatNum(summary.weight),
                                reps: summary.reps,
                                repsInput: String(summary.reps),
                                set_details: remaining
                              };
                            });
                          },
                          className: "somatic-chip",
                          style: { minHeight: 32, padding: 0, width: 28, fontSize: 12, color: "var(--s-muted)" },
                          children: "\xD7"
                        }
                      )
                    ] }, st.set))
                  ] }),
                  draft.validationError && /* @__PURE__ */ jsx12("div", { className: "somatic-banner-rust", style: { padding: "7px 10px", fontSize: 11 }, children: draft.validationError }),
                  savedBanner && /* @__PURE__ */ jsxs12("div", { className: "somatic-banner-sage", style: { padding: "7px 10px", fontSize: 11, fontWeight: 600 }, children: [
                    "\u2713 ",
                    savedBanner.mode === "updated" ? "Updated" : "Saved",
                    " \xB7 ",
                    savedBanner.summary
                  ] }),
                  /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", gap: 6 }, children: [
                    /* @__PURE__ */ jsx12(
                      "button",
                      {
                        type: "button",
                        onClick: () => updateExerciseDraft(ex.id, (cur) => ({ ...cur, expanded: !cur.expanded })),
                        className: "somatic-btn somatic-btn-compact",
                        children: draft.expanded ? "Hide Sets" : `Sets (${draft.sets})`
                      }
                    ),
                    /* @__PURE__ */ jsx12(
                      "button",
                      {
                        type: "button",
                        disabled: loggingExId === ex.id,
                        onClick: () => handleLogStrengthExercise(ex),
                        className: "somatic-btn-primary somatic-btn-compact",
                        style: { flex: 1 },
                        children: loggingExId === ex.id ? "Saving\u2026" : draft.editingEntryId ? `Save changes (${ctaVolume} @ ${ctaWeight})` : useCheckedOnly ? `Log ${checkedCount} checked set${checkedCount === 1 ? "" : "s"} (${ctaWeight})` : setsToday > 0 ? `+ Log ${ctaVolume} (${ctaWeight})` : `Log ${ctaVolume} @ ${ctaWeight}`
                      }
                    )
                  ] })
                ]
              },
              ex.id
            );
          }) })
        ] }, ss.id);
      }) })
    ] }),
    /* @__PURE__ */ jsxs12("div", { style: { display: "grid", gap: 16 }, children: [
      section === "routine" && /* @__PURE__ */ jsx12("div", { style: { display: "flex", flexDirection: "column", gap: 14 }, children: /* @__PURE__ */ jsxs12("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 14 }, children: [
        /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
          /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
            /* @__PURE__ */ jsx12(StretchIcon, { size: 18 }),
            /* @__PURE__ */ jsx12("h2", { className: "somatic-serif", style: { fontSize: 18, fontWeight: 600, margin: 0 }, children: "Daily Morning Routine & Commute" })
          ] }),
          /* @__PURE__ */ jsxs12("span", { className: `somatic-status-pill somatic-mono ${routineCompletedCount === 3 ? "somatic-status-pill--complete" : routineCompletedCount > 0 ? "somatic-status-pill--partial" : "somatic-status-pill--pending"}`, children: [
            routineCompletedCount,
            "/3 complete"
          ] })
        ] }),
        /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexDirection: "column", gap: 4 }, children: [
          /* @__PURE__ */ jsxs12("div", { style: { display: "flex", justifyContent: "space-between", fontSize: 11 }, children: [
            /* @__PURE__ */ jsx12("span", { style: { color: "var(--s-muted)" }, children: "Daily Routine Progress" }),
            /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontWeight: 600, color: routineCompletedCount === 3 ? "var(--s-sage)" : "var(--s-ink)" }, children: [
              routineCompletedCount,
              " / 3 (",
              routinePct,
              "%)"
            ] })
          ] }),
          /* @__PURE__ */ jsx12(
            "div",
            {
              role: "progressbar",
              "aria-label": "Daily mobility routine progress",
              "aria-valuemin": 0,
              "aria-valuemax": 3,
              "aria-valuenow": routineCompletedCount,
              className: "somatic-progress-track",
              children: /* @__PURE__ */ jsx12(
                "div",
                {
                  className: `somatic-progress-fill ${routineCompletedCount === 3 ? "somatic-progress-fill--complete" : ""}`,
                  style: { width: `${routinePct}%` }
                }
              )
            }
          )
        ] }),
        /* @__PURE__ */ jsxs12(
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
              /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 10 }, children: [
                /* @__PURE__ */ jsxs12("div", { children: [
                  /* @__PURE__ */ jsx12("div", { style: { fontSize: 13, fontWeight: 600 }, children: "Morning 12-Step Crocodile Stretch" }),
                  /* @__PURE__ */ jsx12("div", { style: { fontSize: 11, color: morningStretchDone ? "var(--s-sage)" : "var(--s-amber)", marginTop: 2 }, children: morningStretchDone ? `Completed (${stretchStepsDone.length || 12}/12) \xB7 Neck, spine & hips decompressed` : "Not logged yet today \u2014 start the guided timer upon waking" })
                ] }),
                /* @__PURE__ */ jsx12(
                  "button",
                  {
                    type: "button",
                    onClick: () => void toggleFullMorningStretch().catch(() => {
                    }),
                    className: morningStretchDone ? "somatic-btn-primary" : "somatic-btn",
                    style: { minHeight: 36, padding: "6px 12px", fontSize: 11, flexShrink: 0 },
                    children: morningStretchDone ? /* @__PURE__ */ jsxs12(Fragment5, { children: [
                      /* @__PURE__ */ jsx12(CheckIcon, { size: 13 }),
                      "Done"
                    ] }) : "Mark Complete"
                  }
                )
              ] }),
              /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexDirection: "column", gap: 4 }, children: [
                /* @__PURE__ */ jsxs12("div", { style: { display: "flex", justifyContent: "space-between", fontSize: 10 }, children: [
                  /* @__PURE__ */ jsx12("span", { style: { color: "var(--s-muted)" }, children: "Stretch steps" }),
                  /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontWeight: 600 }, children: [
                    morningStretchDone ? STRETCH_ROUTINE_STEPS.length : stretchStepsDone.length,
                    " / ",
                    STRETCH_ROUTINE_STEPS.length,
                    " (",
                    stretchStepPct,
                    "%)"
                  ] })
                ] }),
                /* @__PURE__ */ jsx12(
                  "div",
                  {
                    role: "progressbar",
                    "aria-label": "Morning stretch steps progress",
                    "aria-valuemin": 0,
                    "aria-valuemax": STRETCH_ROUTINE_STEPS.length,
                    "aria-valuenow": morningStretchDone ? STRETCH_ROUTINE_STEPS.length : stretchStepsDone.length,
                    className: "somatic-progress-track",
                    children: /* @__PURE__ */ jsx12(
                      "div",
                      {
                        className: `somatic-progress-fill ${morningStretchDone ? "somatic-progress-fill--complete" : ""}`,
                        style: { width: `${stretchStepPct}%` }
                      }
                    )
                  }
                )
              ] }),
              /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", gap: 10 }, children: [
                /* @__PURE__ */ jsx12(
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
                    children: /* @__PURE__ */ jsx12(
                      "img",
                      {
                        src: "/apps/somatic/api/assets/morning_stretch_croc.jpg",
                        alt: "Morning 12-step crocodile stretch chart",
                        style: { width: "100%", height: "100%", objectFit: "cover", display: "block" }
                      }
                    )
                  }
                ),
                /* @__PURE__ */ jsxs12("div", { style: { flex: 1, fontSize: 11, color: "var(--s-muted)", lineHeight: 1.45 }, children: [
                  "Guided step-by-step timer shows each crocodile pose, audio chime on switch, and what's coming next.",
                  /* @__PURE__ */ jsxs12("div", { style: { display: "flex", flexWrap: "wrap", gap: 6, marginTop: 8 }, children: [
                    /* @__PURE__ */ jsxs12(
                      "button",
                      {
                        type: "button",
                        onClick: openGuidedStretch,
                        className: "somatic-btn-primary",
                        style: { minHeight: 36, padding: "5px 12px", fontSize: 11, borderRadius: 999 },
                        children: [
                          /* @__PURE__ */ jsx12(PlayIcon, { size: 11 }),
                          "Start Guided Stretch"
                        ]
                      }
                    ),
                    /* @__PURE__ */ jsx12(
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
              showStretchChecklist && /* @__PURE__ */ jsx12("div", { className: "somatic-grid-responsive-2", style: { gap: 6 }, children: STRETCH_ROUTINE_STEPS.map((step) => {
                const checked = stretchStepsDone.includes(step.label);
                return /* @__PURE__ */ jsx12(
                  "button",
                  {
                    type: "button",
                    onClick: () => void toggleStretchStep(step.label).catch(() => {
                    }),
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
        /* @__PURE__ */ jsxs12(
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
              /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
                /* @__PURE__ */ jsxs12("div", { children: [
                  /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }, children: [
                    /* @__PURE__ */ jsxs12("span", { style: { fontSize: 13, fontWeight: 600 }, children: [
                      "TVA Stomach Vacuum (",
                      tvaRounds,
                      " \xD7 ",
                      tvaHoldSec,
                      "s Hold \xB7 Wk ",
                      protocolWeek,
                      ")"
                    ] }),
                    /* @__PURE__ */ jsx12("span", { className: `somatic-status-pill somatic-mono ${tvaDoneToday ? "somatic-status-pill--complete" : "somatic-status-pill--pending"}`, children: tvaDoneToday ? "\u2713 Recorded today" : "Not recorded" })
                  ] }),
                  /* @__PURE__ */ jsx12("div", { style: { fontSize: 11, color: "var(--s-muted)", marginTop: 2 }, children: "Deep transverse abdominis bracing against visceral distension." })
                ] }),
                /* @__PURE__ */ jsx12(
                  "button",
                  {
                    type: "button",
                    onClick: () => void onToggleHabit({ tva_vacuums_done: tvaDoneToday ? 0 : 1 }).catch(() => {
                    }),
                    className: tvaDoneToday ? "somatic-btn-primary" : "somatic-btn",
                    style: { minHeight: 36, padding: "5px 11px", fontSize: 11, flexShrink: 0 },
                    children: tvaDoneToday ? "Logged" : "Mark Done"
                  }
                )
              ] }),
              /* @__PURE__ */ jsx12(
                "div",
                {
                  role: "progressbar",
                  "aria-label": "TVA vacuum progress",
                  "aria-valuemin": 0,
                  "aria-valuemax": 1,
                  "aria-valuenow": tvaDoneToday ? 1 : 0,
                  className: "somatic-progress-track",
                  style: { height: 5 },
                  children: /* @__PURE__ */ jsx12(
                    "div",
                    {
                      className: `somatic-progress-fill ${tvaDoneToday ? "somatic-progress-fill--complete" : ""}`,
                      style: { width: `${tvaDoneToday ? 100 : 0}%` }
                    }
                  )
                }
              ),
              /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", gap: 10 }, children: [
                /* @__PURE__ */ jsx12(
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
                    children: /* @__PURE__ */ jsx12(
                      "img",
                      {
                        src: "/apps/somatic/api/assets/tva_vacuum_croc.png",
                        alt: "Crocodile demonstrating 4-step TVA stomach vacuum",
                        style: { width: "100%", height: "100%", objectFit: "cover", display: "block" }
                      }
                    )
                  }
                ),
                /* @__PURE__ */ jsxs12("div", { style: { flex: 1, fontSize: 11, color: "var(--s-muted)", lineHeight: 1.45 }, children: [
                  "Exhale completely, draw navel inward toward spine without rounding back, and hold isometric tension.",
                  /* @__PURE__ */ jsx12("div", { style: { display: "flex", flexWrap: "wrap", gap: 6, marginTop: 8 }, children: /* @__PURE__ */ jsxs12(
                    "button",
                    {
                      type: "button",
                      onClick: openTvaModal,
                      className: "somatic-btn-primary",
                      style: { minHeight: 36, padding: "5px 12px", fontSize: 11, borderRadius: 999 },
                      children: [
                        /* @__PURE__ */ jsx12(PlayIcon, { size: 11 }),
                        "Start Guided TVA"
                      ]
                    }
                  ) })
                ] })
              ] })
            ]
          }
        ),
        /* @__PURE__ */ jsx12(
          CommuteStepsCard,
          {
            commuteToWork,
            commuteToHome,
            commuteKm,
            stepsCount: habitToday?.steps_count ?? 0,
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
          },
          state.today
        )
      ] }) }),
      /* @__PURE__ */ jsx12("div", { style: { display: "flex", flexDirection: "column", gap: 14 }, children: /* @__PURE__ */ jsxs12("div", { className: "somatic-card", children: [
        /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 6 }, children: [
          /* @__PURE__ */ jsx12("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Weekly Volume Gauge (MET-Min)" }),
          /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { fontSize: 12, fontWeight: 600, color: "var(--s-sage)" }, children: [
            weeklyMetMin,
            " / 1,100"
          ] })
        ] }),
        /* @__PURE__ */ jsx12("p", { style: { fontSize: 11, color: "var(--s-muted)", margin: "0 0 8px", lineHeight: 1.45 }, children: "Weekly activity volume combines the duration and intensity of logged sessions." }),
        /* @__PURE__ */ jsx12(
          "div",
          {
            role: "progressbar",
            "aria-label": "Weekly MET-minute volume progress",
            "aria-valuemin": 0,
            "aria-valuemax": 1100,
            "aria-valuenow": Math.min(1100, Math.round(weeklyMetMin)),
            className: "somatic-progress-track",
            style: { marginBottom: 8 },
            children: /* @__PURE__ */ jsx12(
              "div",
              {
                className: `somatic-progress-fill ${weeklyMetMin >= 430 && weeklyMetMin <= 1420 ? "somatic-progress-fill--complete" : ""}`,
                style: { width: `${weeklyMetPct}%` }
              }
            )
          }
        ),
        /* @__PURE__ */ jsxs12("svg", { viewBox: "0 0 260 94", style: { width: "100%", height: 96 }, children: [
          /* @__PURE__ */ jsx12("path", { d: "M 20 22 Q 130 88 240 42", fill: "none", stroke: "var(--s-border)", strokeWidth: "3.5", strokeLinecap: "round" }),
          /* @__PURE__ */ jsx12("line", { x1: "77", y1: "15", x2: "77", y2: "76", stroke: "#656b63", strokeDasharray: "3 3", strokeWidth: "1" }),
          /* @__PURE__ */ jsx12("line", { x1: "167", y1: "15", x2: "167", y2: "76", stroke: "#4b6344", strokeDasharray: "3 3", strokeWidth: "1.5" }),
          /* @__PURE__ */ jsx12("line", { x1: "209", y1: "15", x2: "209", y2: "76", stroke: "#a34435", strokeDasharray: "3 3", strokeWidth: "1" }),
          /* @__PURE__ */ jsx12("circle", { cx: markerX, cy: markerY, r: "6.5", fill: weeklyMetMin > 1420 ? "#a34435" : "#4b6344", stroke: "#ffffff", strokeWidth: "1.5" }),
          /* @__PURE__ */ jsx12("text", { x: "77", y: "89", textAnchor: "middle", fontSize: "8", fill: "var(--s-muted)", children: "430 Min" }),
          /* @__PURE__ */ jsx12("text", { x: "167", y: "89", textAnchor: "middle", fontSize: "8", fill: "#4b6344", children: "1,100 Peak" }),
          /* @__PURE__ */ jsx12("text", { x: "209", y: "89", textAnchor: "middle", fontSize: "8", fill: "#a34435", children: "1,420 Max" })
        ] }),
        /* @__PURE__ */ jsx12("div", { style: { fontSize: 11, fontWeight: 600, color: weeklyMetMin > 1420 ? "var(--s-rust)" : "var(--s-sage)", marginTop: 2 }, children: metZoneText }),
        state.workouts_14d.length > 0 && /* @__PURE__ */ jsxs12("div", { style: { marginTop: 12, paddingTop: 10, borderTop: "1px solid var(--s-border)", display: "flex", flexDirection: "column", gap: 6 }, children: [
          /* @__PURE__ */ jsx12("div", { style: { fontSize: 11, fontWeight: 600, color: "var(--s-muted)" }, children: "Recent Workouts (14d)" }),
          state.workouts_14d.slice(0, 6).map((w) => {
            const exList = w.exercises ?? [];
            const ex0 = exList[0];
            const label = exList.length > 1 ? `${w.modality.replace("_", " ").toUpperCase()} \xB7 ${exList.length} exercises` : ex0?.name ? `${ex0.name} \xB7 ${ex0.sets ?? 3}\xD7${ex0.reps ?? 8} @ ${ex0.weight_kg ?? 0}kg` : `${w.modality} \xB7 ${w.duration_min} min`;
            return /* @__PURE__ */ jsxs12("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 11, gap: 6 }, children: [
              /* @__PURE__ */ jsx12("span", { style: { overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: label }),
              /* @__PURE__ */ jsxs12("div", { style: { display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }, children: [
                /* @__PURE__ */ jsxs12("span", { className: "somatic-mono", style: { color: "var(--s-muted)" }, children: [
                  "+",
                  Math.round(w.met_minutes),
                  " \xB7 ",
                  formatDisplayDate(w.date)
                ] }),
                onDeleteWorkout && /* @__PURE__ */ jsx12(
                  "button",
                  {
                    type: "button",
                    onClick: () => void onDeleteWorkout(w.id).catch(() => {
                    }),
                    "aria-label": `Remove ${w.modality} workout`,
                    className: "somatic-chip",
                    style: { minHeight: 36, padding: "2px 6px", color: "var(--s-rust)", borderColor: "var(--s-rust)" },
                    children: /* @__PURE__ */ jsx12(TrashIcon, { size: 12 })
                  }
                )
              ] })
            ] }, w.id);
          })
        ] })
      ] }) })
    ] }),
    /* @__PURE__ */ jsx12(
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
        statusLabel: stretchSecLeft === 0 ? "DONE" : void 0,
        accentColor: "var(--s-sage)",
        ringSize: 138,
        stepTitle: activeStretchStep.focusArea,
        stepSubtitle: activeStretchStep.cue,
        stepMeta: `Step ${activeStretchStep.stepNumber} / ${STRETCH_ROUTINE_STEPS.length}`,
        totalSteps: STRETCH_ROUTINE_STEPS.length,
        currentStepIndex: stretchStepIdx,
        completedStepIndices: stretchEnds.flatMap((end, index) => end <= stretchElapsed ? [index] : []),
        onJumpStep: (idx) => jumpStretchStep(idx),
        visualSlot: /* @__PURE__ */ jsx12(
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
            children: /* @__PURE__ */ jsxs12(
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
        nextStepPreview: /* @__PURE__ */ jsx12("div", { style: { display: "flex", alignItems: "center", gap: 10, padding: "8px 10px", borderRadius: 12, border: "1px solid var(--s-border)", background: "var(--s-bg)" }, children: nextStretchStep ? /* @__PURE__ */ jsxs12(Fragment5, { children: [
          /* @__PURE__ */ jsx12(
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
          /* @__PURE__ */ jsxs12("div", { style: { flex: 1, minWidth: 0 }, children: [
            /* @__PURE__ */ jsxs12("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", textTransform: "uppercase" }, children: [
              "Up Next \xB7 ",
              formatMMSS(nextStretchStep.durationSec)
            ] }),
            /* @__PURE__ */ jsx12("div", { style: { fontSize: 13, fontWeight: 600 }, children: nextStretchStep.title }),
            /* @__PURE__ */ jsx12("div", { style: { fontSize: 11, color: "var(--s-muted)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: nextStretchStep.cue })
          ] })
        ] }) : /* @__PURE__ */ jsx12("div", { style: { fontSize: 12, fontWeight: 600, color: "var(--s-sage)" }, children: "Final Step (12/12) \u2014 Finish strong to mark Morning Stretch complete!" }) }),
        onToggleRunning: stretchTimer.toggle,
        primaryActionLabel: stretchRunning ? "Pause" : "Resume",
        onPrevStep: () => jumpStretchStep(stretchStepIdx - 1),
        prevDisabled: stretchStepIdx === 0,
        onNextStep: stretchStepIdx + 1 < STRETCH_ROUTINE_STEPS.length ? () => jumpStretchStep(stretchStepIdx + 1) : void 0,
        onFinishNow: finishGuidedStretchNow,
        finishLabel: "Finish & Mark Stretch Done"
      }
    ),
    /* @__PURE__ */ jsx12(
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
        statusLabel: tvaSecLeft === 0 ? "DONE" : tvaRunning ? tvaPhase === "work" ? "VACUUM" : "RECOVER" : "PAUSED",
        accentColor: tvaPhase === "work" ? "var(--s-sage)" : "var(--s-amber)",
        ringSize: 144,
        stepTitle: tvaPhase === "work" ? `Hold Isometric Vacuum (${tvaHoldSec}s)` : "Diaphragm Recovery (20s)",
        stepSubtitle: tvaPhase === "work" ? "Exhale gently, draw navel toward spine while keeping neck & jaw relaxed." : "Relax diaphragm for 20s nasal breathing before next round.",
        stepMeta: `Round ${tvaRound} / ${tvaRounds}`,
        totalSteps: tvaRounds,
        currentStepIndex: Math.max(0, tvaRound - 1),
        completedStepIndices: Array.from({ length: Math.max(0, tvaRound - 1) }, (_, i) => i),
        visualSlot: /* @__PURE__ */ jsx12(
          "img",
          {
            src: "/apps/somatic/api/assets/tva_vacuum_croc.png",
            alt: "Crocodile 4-step TVA stomach vacuum guide",
            style: { width: "100%", height: 210, objectFit: "contain", borderRadius: 12, background: "#ffffff", border: "1px solid var(--s-border)" }
          }
        ),
        onToggleRunning: tvaTimer.toggle,
        primaryActionLabel: tvaRunning ? "Pause" : "Resume",
        onFinishNow: async () => {
          if (tvaRunning) tvaTimer.toggle();
          await logTva();
          closeTvaModal();
        },
        finishLabel: "Finish & Log"
      }
    ),
    /* @__PURE__ */ jsx12(
      SomaticModal,
      {
        open: lightboxImage !== null,
        onClose: () => setLightboxImage(null),
        title: lightboxImage?.title ?? "Exercise Guide",
        maxWidth: 560,
        children: lightboxImage && /* @__PURE__ */ jsx12(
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
import { useEffect as useEffect6, useState as useState11 } from "react";

// src/components/HydrationHeatmap.tsx
import { Fragment as Fragment6, jsx as jsx13, jsxs as jsxs13 } from "react/jsx-runtime";
function HydrationHeatmap({ days, onSelectDate }) {
  const sorted = [...days].sort((a, b) => a.date.localeCompare(b.date));
  const colors = ["#e9eee8", "#c7ddce", "#91bea5", "#599679", "#306a50"];
  const latest = sorted.at(-1)?.date;
  const latestMs = latest ? Date.parse(`${latest}T00:00:00Z`) : 0;
  const cutoffMs = latestMs - 89 * 864e5;
  const visible = sorted.filter((day) => Date.parse(`${day.date}T00:00:00Z`) >= cutoffMs);
  const firstMs = visible.length ? Date.parse(`${visible[0].date}T00:00:00Z`) : 0;
  const span = visible.length ? Math.round((latestMs - firstMs) / 864e5) + 1 : 0;
  return /* @__PURE__ */ jsxs13("div", { className: "somatic-card", children: [
    /* @__PURE__ */ jsx13("h3", { className: "somatic-serif", children: "Hydration history" }),
    sorted.length === 0 ? /* @__PURE__ */ jsx13("p", { children: "No daily hydration data yet." }) : /* @__PURE__ */ jsxs13(Fragment6, { children: [
      /* @__PURE__ */ jsx13("p", { style: { fontSize: 11, color: "var(--s-muted)" }, children: "Select a day to view its log. Darker squares indicate more water; blank spaces have no daily history. Showing up to 90 calendar days." }),
      /* @__PURE__ */ jsx13("svg", { role: "group", "aria-label": "Daily water intake", viewBox: `0 0 210 ${Math.ceil(span / 7) * 30}`, style: { width: "100%", maxWidth: 350 }, children: visible.map((day) => {
        const index = Math.round((Date.parse(`${day.date}T00:00:00Z`) - firstMs) / 864e5);
        const level = [1, 1500, 2500, 3500].filter((threshold) => day.water_ml >= threshold).length;
        return /* @__PURE__ */ jsx13("rect", { "data-date": day.date, x: index % 7 * 30, y: Math.floor(index / 7) * 30, width: "26", height: "26", rx: "4", fill: colors[level], role: "button", tabIndex: 0, "aria-label": `${day.date}: ${day.water_ml} ml`, onClick: () => onSelectDate(day.date), onKeyDown: (event) => {
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            onSelectDate(day.date);
          }
        }, children: /* @__PURE__ */ jsx13("title", { children: `${day.date}: ${day.water_ml} ml` }) }, day.date);
      }) })
    ] })
  ] });
}

// src/components/HomaCalculator.tsx
import { useState as useState9 } from "react";
import { jsx as jsx14, jsxs as jsxs14 } from "react/jsx-runtime";
var GLUCOSE_MG_DL_PER_MMOL_L = 18.0182;
function homaIr(glucose, insulin) {
  if (!glucose.trim() || !insulin.trim()) return null;
  const g = Number(glucose);
  const i = Number(insulin);
  if (!Number.isFinite(g) || !Number.isFinite(i) || g <= 0 || i <= 0) return null;
  const value = g * i / 22.5;
  return Number.isFinite(value) ? value.toFixed(2) : null;
}
function HomaCalculator({ onChange } = {}) {
  const [glucose, setGlucose] = useState9("");
  const [insulin, setInsulin] = useState9("");
  const [unit, setUnit] = useState9("mmol/L");
  const inMmol = unit === "mmol/L";
  const glucoseMgDl = (value) => Number(value) * (inMmol ? GLUCOSE_MG_DL_PER_MMOL_L : 1);
  const loggedResult = (glucoseValue, insulinValue) => {
    const mg = glucoseMgDl(glucoseValue);
    const i = Number(insulinValue);
    if (!Number.isFinite(mg) || !Number.isFinite(i) || mg <= 0 || i <= 0) return null;
    const calculated = mg * i / 405;
    return Number.isFinite(calculated) ? calculated.toFixed(2) : null;
  };
  const result = onChange ? loggedResult(glucose, insulin) : homaIr(glucose, insulin);
  function emit(nextGlucose, nextInsulin) {
    const mg = glucoseMgDl(nextGlucose);
    const ins = Number(nextInsulin);
    const homa = loggedResult(nextGlucose, nextInsulin);
    onChange?.({
      fasting_glucose_mg_dl: Number.isFinite(mg) && mg > 0 ? mg : null,
      fasting_insulin_uiu_ml: Number.isFinite(ins) && ins > 0 ? ins : null,
      homa_ir: homa === null ? null : Number(homa)
    });
  }
  return /* @__PURE__ */ jsxs14("div", { children: [
    /* @__PURE__ */ jsxs14("div", { className: "somatic-grid-2", children: [
      /* @__PURE__ */ jsxs14("label", { className: "somatic-field-grow", children: [
        /* @__PURE__ */ jsxs14("span", { className: "somatic-field-label", children: [
          "Fasting glucose (",
          unit,
          ")"
        ] }),
        /* @__PURE__ */ jsx14("input", { type: "number", min: "0.001", max: inMmol ? 1e3 / GLUCOSE_MG_DL_PER_MMOL_L : 1e3, step: "any", value: glucose, onChange: (e) => {
          setGlucose(e.target.value);
          emit(e.target.value, insulin);
        }, className: "somatic-input somatic-mono" })
      ] }),
      /* @__PURE__ */ jsxs14("label", { className: "somatic-field-grow", children: [
        /* @__PURE__ */ jsx14("span", { className: "somatic-field-label", children: "Fasting insulin (\xB5IU/mL)" }),
        /* @__PURE__ */ jsx14("input", { type: "number", min: "0.001", max: 1e3, step: "any", value: insulin, onChange: (e) => {
          setInsulin(e.target.value);
          emit(glucose, e.target.value);
        }, className: "somatic-input somatic-mono" })
      ] })
    ] }),
    onChange && /* @__PURE__ */ jsxs14("label", { children: [
      /* @__PURE__ */ jsx14("span", { className: "somatic-field-label", children: "Glucose unit" }),
      /* @__PURE__ */ jsxs14("select", { className: "somatic-select", value: unit, onChange: (e) => {
        const nextUnit = e.target.value === "mg/dL" ? "mg/dL" : "mmol/L";
        if (nextUnit === unit) return;
        setUnit(nextUnit);
        const factor = inMmol ? GLUCOSE_MG_DL_PER_MMOL_L : 1 / GLUCOSE_MG_DL_PER_MMOL_L;
        if (glucose) setGlucose(String(Number((Number(glucose) * factor).toPrecision(12))));
      }, children: [
        /* @__PURE__ */ jsx14("option", { value: "mmol/L", children: "mmol/L" }),
        /* @__PURE__ */ jsx14("option", { value: "mg/dL", children: "mg/dL" })
      ] })
    ] }),
    /* @__PURE__ */ jsxs14("p", { "aria-live": "polite", className: "somatic-mono", children: [
      "HOMA-IR: ",
      result ?? "\u2014"
    ] })
  ] });
}

// src/components/SignalsNutrition.tsx
import { useMemo as useMemo3, useState as useState10 } from "react";
import { Fragment as Fragment7, jsx as jsx15, jsxs as jsxs15 } from "react/jsx-runtime";
var CLUSTERS = [
  { id: "all", label: "Top Multi-Gap" },
  { id: "brain", label: "Brain" },
  { id: "electrolytes", label: "Electrolytes" },
  { id: "muscle", label: "Muscle" },
  { id: "hepatic", label: "Hepatic" }
];
var madridDateTime = new Intl.DateTimeFormat("en-CA", {
  timeZone: "Europe/Madrid",
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  hourCycle: "h23"
});
var TILES = [
  { key: "epa_dha_mg", label: "EPA/DHA", target: 2e3, unit: "mg" },
  { key: "choline_mg", label: "Choline", target: 550, unit: "mg" },
  { key: "magnesium_mg", label: "Magnesium", target: 420, unit: "mg" },
  { key: "folate_mcg", label: "Folate B9", target: 400, unit: "\xB5g" },
  { key: "vitamin_b12_mcg", label: "Vitamin B12", target: 2.4, unit: "\xB5g" },
  { key: "potassium_mg", label: "Potassium", target: 3500, unit: "mg" },
  { key: "calcium_mg", label: "Calcium", target: 1e3, unit: "mg" },
  { key: "iron_mg", label: "Iron", target: 11, unit: "mg" },
  { key: "zinc_mg", label: "Zinc", target: 11, unit: "mg" },
  { key: "vitamin_c_mg", label: "Vitamin C", target: 90, unit: "mg" },
  { key: "vitamin_d_mcg", label: "Vitamin D", target: 15, unit: "\xB5g" },
  { key: "selenium_mcg", label: "Selenium", target: 55, unit: "\xB5g" }
];
function formatGrams(grams) {
  return grams >= 1e3 ? `${(grams / 1e3).toFixed(2)} kg` : `${grams.toLocaleString()} g`;
}
function sourceScore(source, food, gaps) {
  const benefits = gaps.flatMap((gap) => {
    if (!(gap.target > 0)) return [];
    const alt = gap.alternatives?.find((item) => item.food_id === source.food_id);
    const density = food?.[gap.key];
    const pct = alt?.pct_target != null && alt.grams > 0 ? Math.round(alt.pct_target * source.grams / alt.grams) : Math.round((density ?? 0) * source.grams / gap.target);
    return pct >= 5 ? [{ key: gap.key, label: gap.label, pct, closed: Math.min(pct, Math.max(0, 100 - gap.pct)) }] : [];
  }).sort((a, b) => b.closed - a.closed);
  const euros = Number(source.spain_price_eur?.match(/[0-9]+(?:[.,][0-9]+)?/)?.[0].replace(",", ".")) || 3;
  const time = source.prep_time?.match(/(\d+)\s*(s|m)/i);
  const minutes = time ? Number(time[1]) / (time[2].toLowerCase() === "s" ? 60 : 1) : 1;
  const coverage = benefits.reduce((total, item) => total + item.closed, 0);
  return { benefits, score: coverage * Math.sqrt(benefits.length) / Math.sqrt(euros * (minutes + 2)) };
}
function MicronutrientInspector({ state, onWeigh }) {
  const [cluster, setCluster] = useState10("all");
  const [nutrient, setNutrient] = useState10(null);
  const foods = useMemo3(() => buildFoodDatabase(state.custom_foods), [state.custom_foods]);
  const gaps = state.diagnostics.nutrient_gaps ?? [];
  const coverage = state.diagnostics.nutrient_coverage ?? gaps;
  const selected = coverage.find((item) => item.key === nutrient);
  const relevant = cluster === "all" ? gaps : gaps.filter((gap) => gap.cluster === cluster);
  const { year, month, day, hour } = Object.fromEntries(madridDateTime.formatToParts(/* @__PURE__ */ new Date()).map(({ type, value }) => [type, value]));
  const todayMadrid = `${year}-${month}-${day}`;
  const candidates = /* @__PURE__ */ new Map();
  for (const gap of relevant) {
    for (const source of gap.alternatives ?? []) {
      if (cluster === "all" && foods.find((entry) => entry.id === source.food_id)?.category === "supplements") continue;
      const candidateKey = `${source.food_id}:${source.grams}`;
      candidates.set(candidateKey, source);
    }
  }
  const ranked = [...candidates.values()].map((source) => ({
    source,
    ...sourceScore(source, foods.find((entry) => entry.id === source.food_id), relevant)
  })).sort((a, b) => b.score - a.score);
  const uniqueRanked = [...new Map(ranked.slice().reverse().map((item) => [item.source.food_id, item])).values()].sort((a, b) => b.score - a.score);
  const sources = nutrient ? (selected?.alternatives ?? []).slice(0, 5).map((source) => ({ source, benefits: [] })) : uniqueRanked.slice(0, 6);
  const selectedLabel = selected?.label ?? TILES.find((item) => item.key === nutrient)?.label;
  return /* @__PURE__ */ jsxs15("section", { className: "somatic-card somatic-signals-section", "aria-label": "Micronutrients and Spain sources", children: [
    /* @__PURE__ */ jsx15("h2", { className: "somatic-serif", children: "Daily Micronutrients" }),
    /* @__PURE__ */ jsx15("div", { className: "somatic-nutrient-matrix", children: TILES.map((tile) => {
      const current = coverage.find((item) => item.key === tile.key);
      const value = current?.value ?? state.diagnostics.micronutrients_today?.[tile.key] ?? 0;
      const target = current?.target ?? (tile.key === "magnesium_mg" && state.diagnostics.short_sleep_defense_active ? 483 : tile.target);
      const pct = Math.max(0, Math.min(100, Math.round(value / target * 100)));
      return /* @__PURE__ */ jsxs15(
        "button",
        {
          type: "button",
          className: "somatic-nutrient-tile",
          "data-low": pct < 50 && (state.today < todayMadrid || Number(hour) >= 12),
          "aria-pressed": nutrient === tile.key,
          onClick: () => setNutrient(nutrient === tile.key ? null : tile.key),
          children: [
            /* @__PURE__ */ jsx15("strong", { children: tile.label }),
            /* @__PURE__ */ jsxs15("span", { className: "somatic-nutrient-value", children: [
              pct,
              "%"
            ] }),
            /* @__PURE__ */ jsx15("span", { className: "somatic-meter", "aria-hidden": "true", children: /* @__PURE__ */ jsx15("span", { style: { width: `${pct}%` } }) }),
            /* @__PURE__ */ jsxs15("small", { children: [
              Number(value.toFixed(1)),
              " / ",
              target,
              " ",
              tile.unit
            ] })
          ]
        },
        tile.key
      );
    }) }),
    /* @__PURE__ */ jsxs15("div", { className: "somatic-sources-inspector", "aria-label": "Spain Sources", children: [
      /* @__PURE__ */ jsxs15("h3", { className: "somatic-serif", children: [
        "Spain Sources",
        selectedLabel ? ` \xB7 ${selectedLabel}` : ""
      ] }),
      /* @__PURE__ */ jsx15("div", { className: "somatic-source-filters", "aria-label": "Spain source clusters", children: CLUSTERS.map((option) => /* @__PURE__ */ jsx15(
        "button",
        {
          type: "button",
          "aria-pressed": !nutrient && cluster === option.id,
          className: `somatic-chip ${!nutrient && cluster === option.id ? "somatic-chip-active" : ""}`,
          onClick: () => {
            setNutrient(null);
            setCluster(option.id);
          },
          children: option.label
        },
        option.id
      )) }),
      sources.length ? /* @__PURE__ */ jsx15("div", { className: "somatic-sources-grid", children: sources.map(({ source, benefits }) => {
        const entry = foods.find((food) => food.id === source.food_id);
        const Icon = getFoodIcon(entry?.iconKey, entry?.category);
        return /* @__PURE__ */ jsxs15("article", { className: "somatic-source-card", children: [
          /* @__PURE__ */ jsx15("span", { className: "somatic-icon-tile", children: /* @__PURE__ */ jsx15(Icon, { size: 18 }) }),
          /* @__PURE__ */ jsxs15("div", { className: "somatic-source-copy", children: [
            /* @__PURE__ */ jsx15("strong", { children: source.label }),
            /* @__PURE__ */ jsx15("small", { children: [source.spain_price_eur, source.prep_time].filter(Boolean).join(" \xB7 ") }),
            /* @__PURE__ */ jsx15("div", { className: "somatic-source-benefits", children: benefits.length ? benefits.slice(0, 4).map((benefit) => /* @__PURE__ */ jsxs15("span", { children: [
              benefit.pct,
              "% ",
              benefit.label
            ] }, benefit.key)) : /* @__PURE__ */ jsx15("span", { children: source.yield_text }) })
          ] }),
          onWeigh && /* @__PURE__ */ jsx15("button", { type: "button", className: "somatic-log-pill somatic-log-pill-secondary", onClick: () => onWeigh(source.food_id, source.grams), "aria-label": `Weigh ${source.label}`, children: "Weigh \u2192" })
        ] }, `${source.food_id}:${source.grams}`);
      }) }) : /* @__PURE__ */ jsx15("p", { className: "somatic-signals-empty", children: nutrient ? "No source options are available for this nutrient." : "No current gaps in this view." })
    ] })
  ] });
}
function FoodFrequency({ state }) {
  const [windowDays, setWindowDays] = useState10(7);
  const frequency = state.exposure?.food_frequency;
  const foods = useMemo3(() => buildFoodDatabase(state.custom_foods), [state.custom_foods]);
  const sorted = (frequency?.top_foods ?? []).filter((food) => food[`count_${windowDays}d`] > 0).sort((a, b) => b[`days_${windowDays}d`] - a[`days_${windowDays}d`] || b[`count_${windowDays}d`] - a[`count_${windowDays}d`] || a.name.localeCompare(b.name));
  const first = sorted[0];
  const categoryTotals = /* @__PURE__ */ new Map();
  for (const item of frequency?.top_foods ?? []) {
    categoryTotals.set(item.category, (categoryTotals.get(item.category) ?? 0) + item.total_grams_7d);
  }
  const rotation = (frequency?.top_foods ?? []).find((item) => ["protein", "carb"].includes(item.category) && item.count_7d >= 2 && item.total_grams_7d > 0.7 * (categoryTotals.get(item.category) ?? 0));
  return /* @__PURE__ */ jsxs15("section", { className: "somatic-card somatic-signals-section", "aria-label": "Food Frequency & Diversity", children: [
    /* @__PURE__ */ jsxs15("div", { className: "somatic-label-header", children: [
      /* @__PURE__ */ jsx15("h3", { className: "somatic-serif", children: "Food Frequency & Diversity" }),
      /* @__PURE__ */ jsx15("div", { className: "somatic-inline-options", "aria-label": "Food frequency window", children: [7, 30].map((days) => /* @__PURE__ */ jsxs15("button", { type: "button", "aria-pressed": windowDays === days, onClick: () => setWindowDays(days), children: [
        days,
        "d"
      ] }, days)) })
    ] }),
    first && frequency ? /* @__PURE__ */ jsxs15(Fragment7, { children: [
      /* @__PURE__ */ jsxs15("p", { className: "somatic-signals-empty", children: [
        /* @__PURE__ */ jsx15("strong", { children: frequency[`diversity_${windowDays}d`] }),
        " unique foods \xB7 ",
        first.name,
        " led on ",
        first[`days_${windowDays}d`],
        " of ",
        windowDays,
        " days"
      ] }),
      /* @__PURE__ */ jsx15("ol", { className: "somatic-frequency-list", children: sorted.slice(0, 8).map((food) => {
        const entry = foods.find((item) => item.id === food.food_id);
        const Icon = getFoodIcon(entry?.iconKey ?? (food.food_id.startsWith("once_") ? "label_scan" : void 0), entry?.category ?? food.category);
        const days = food[`days_${windowDays}d`];
        return /* @__PURE__ */ jsxs15("li", { children: [
          /* @__PURE__ */ jsx15("span", { className: "somatic-icon-tile", children: /* @__PURE__ */ jsx15(Icon, { size: 17 }) }),
          /* @__PURE__ */ jsxs15("div", { className: "somatic-frequency-copy", children: [
            /* @__PURE__ */ jsx15("strong", { children: food.name }),
            /* @__PURE__ */ jsx15("span", { className: "somatic-meter", "aria-hidden": "true", children: /* @__PURE__ */ jsx15("span", { style: { width: `${days / windowDays * 100}%` } }) })
          ] }),
          /* @__PURE__ */ jsxs15("span", { className: "somatic-food-density", children: [
            days,
            "d \xB7 ",
            formatGrams(food[`total_grams_${windowDays}d`])
          ] })
        ] }, food.food_id);
      }) }),
      rotation && /* @__PURE__ */ jsxs15("p", { className: "somatic-signals-empty", children: [
        rotation.name,
        " accounts for over 70% of logged ",
        rotation.category === "protein" ? "protein foods" : "tubers and grains",
        " by weight this week."
      ] })
    ] }) : /* @__PURE__ */ jsx15("p", { className: "somatic-signals-empty", children: frequency ? "No foods logged in this window." : "Frequency data unavailable." })
  ] });
}
var NOVA_GROUPS = [1, 2, 3, 4];
var LEDGER_GROUPS = [
  { label: "Sweeteners", match: /sweeten/i },
  { label: "Emulsifiers / Gums", match: /emuls|gum|thicken|stabili/i },
  { label: "Preservatives / Colors", match: /preserv|colo[u]?r/i },
  { label: "Other additives", match: /.*/i }
];
function ChemicalExposure({ state }) {
  const [selected, setSelected] = useState10(null);
  const [windowDays, setWindowDays] = useState10(7);
  const chemical = state.exposure?.chemical_exposure;
  const ledger = chemical?.additives.filter((item) => item[`count_${windowDays}d`] > 0) ?? [];
  const focus = ledger.find((item) => item.code === selected);
  const sourceCounts = focus?.[`sources_${windowDays}d`];
  const sourceText = sourceCounts ? Object.entries(sourceCounts).map(([name, count]) => `${name} (\xD7${count})`).join(", ") : focus?.source_foods.join(", ");
  const nova = chemical?.nova_7d_kcal_pct;
  const activeGroups = nova ? NOVA_GROUPS.filter((group) => nova[`nova_${group}`] > 0) : [];
  const unknown = chemical?.unclassified_7d_kcal_pct ?? 0;
  return /* @__PURE__ */ jsxs15("section", { className: "somatic-card somatic-signals-section", "aria-label": "Chemical, Additive & NOVA Exposure", children: [
    /* @__PURE__ */ jsx15("h3", { className: "somatic-serif", children: "Chemical, Additive & NOVA Exposure" }),
    chemical && nova ? /* @__PURE__ */ jsxs15(Fragment7, { children: [
      /* @__PURE__ */ jsx15("div", { className: "somatic-nova-heading", children: "NOVA \xB7 7d share of logged kcal" }),
      activeGroups.length > 0 || unknown > 0 ? /* @__PURE__ */ jsxs15(Fragment7, { children: [
        /* @__PURE__ */ jsxs15("div", { className: "somatic-nova-bar", "aria-hidden": "true", children: [
          activeGroups.map((group) => /* @__PURE__ */ jsx15("span", { "data-nova": group, style: { flexGrow: nova[`nova_${group}`] } }, group)),
          unknown > 0 && /* @__PURE__ */ jsx15("span", { "data-nova": 0, style: { flexGrow: unknown } })
        ] }),
        /* @__PURE__ */ jsxs15("div", { className: "somatic-nova-legend", children: [
          NOVA_GROUPS.map((group) => /* @__PURE__ */ jsxs15("span", { children: [
            /* @__PURE__ */ jsx15("i", { "data-nova": group }),
            "NOVA ",
            group,
            " \xB7 ",
            nova[`nova_${group}`],
            "%"
          ] }, group)),
          unknown > 0 && /* @__PURE__ */ jsxs15("span", { children: [
            /* @__PURE__ */ jsx15("i", { "data-nova": 0 }),
            "Unknown \xB7 ",
            unknown,
            "%"
          ] })
        ] })
      ] }) : /* @__PURE__ */ jsx15("p", { className: "somatic-signals-empty", children: "No calories logged this week." }),
      /* @__PURE__ */ jsxs15("div", { className: "somatic-label-header", children: [
        /* @__PURE__ */ jsx15("strong", { children: "Additive ledger" }),
        /* @__PURE__ */ jsx15("div", { className: "somatic-inline-options", "aria-label": "Additive exposure window", children: [7, 30].map((days) => /* @__PURE__ */ jsxs15("button", { type: "button", "aria-pressed": windowDays === days, onClick: () => {
          setWindowDays(days);
          setSelected(null);
        }, children: [
          days,
          "d"
        ] }, days)) })
      ] }),
      LEDGER_GROUPS.map(({ label, match }, index) => {
        const entries = ledger.filter((item) => {
          const category = item.category ?? "other";
          return match.test(category) && !LEDGER_GROUPS.slice(0, index).some((group) => group.match.test(category));
        });
        return entries.length > 0 && /* @__PURE__ */ jsxs15("div", { className: "somatic-ledger-group", children: [
          /* @__PURE__ */ jsxs15("small", { children: [
            label,
            " \xB7 ",
            entries.reduce((count, item) => count + item[`count_${windowDays}d`], 0)
          ] }),
          /* @__PURE__ */ jsx15("div", { className: "somatic-additive-chips", children: entries.map((item) => /* @__PURE__ */ jsxs15(
            "button",
            {
              type: "button",
              className: `somatic-chip ${selected === item.code ? "somatic-chip-active" : ""}`,
              "aria-pressed": selected === item.code,
              onClick: () => setSelected(selected === item.code ? null : item.code),
              children: [
                item.code,
                " \xD7",
                item[`count_${windowDays}d`]
              ]
            },
            item.code
          )) })
        ] }, label);
      }),
      focus && /* @__PURE__ */ jsxs15("p", { className: "somatic-ledger-source", role: "status", children: [
        /* @__PURE__ */ jsx15("strong", { children: focus.name }),
        " \xB7 ",
        sourceText ? `Sources: ${sourceText}` : "Source unavailable in the original log."
      ] }),
      !ledger.length && /* @__PURE__ */ jsx15("p", { className: "somatic-signals-empty", children: "No additives recorded in this window." }),
      /* @__PURE__ */ jsxs15("p", { className: "somatic-signals-empty", children: [
        /* @__PURE__ */ jsxs15("strong", { children: [
          chemical.additive_free_days_7d,
          "/",
          chemical.logged_days_7d
        ] }),
        " logged days without recorded additives in the last 7 days \xB7 ",
        chemical.additive_free_streak,
        "d streak"
      ] })
    ] }) : /* @__PURE__ */ jsx15("p", { className: "somatic-signals-empty", children: "Exposure data unavailable." })
  ] });
}

// src/components/SignalsView.tsx
import { jsx as jsx16, jsxs as jsxs16 } from "react/jsx-runtime";
function formatLabDelta(latest, baseline) {
  if (latest == null || baseline == null) return "";
  const delta = Number((latest - baseline).toFixed(1));
  return ` (${delta >= 0 ? "+" : ""}${delta})`;
}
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
    day_mode: state.diagnostics.effective_day_mode,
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
    commute_to_home: 0,
    reading_20_pages: 0
  };
  const latestMeas = state.measurements[0];
  const latestWeight = latestMeas?.weight_kg ?? state.profile.baseline_weight_kg;
  const latestWaist = latestMeas?.waist_cm ?? state.profile.baseline_waist_cm;
  const [weightKg, setWeightKg] = useState11(latestWeight);
  const [waistCm, setWaistCm] = useState11(latestWaist);
  const [tension, setTension] = useState11(latestMeas?.peritoneal_tension_score ?? 4);
  const [sleepInput, setSleepInput] = useState11(habitToday.sleep_hours);
  const [stepsInput, setStepsInput] = useState11(habitToday.steps_count);
  const [homaValues, setHomaValues] = useState11({
    fasting_glucose_mg_dl: null,
    fasting_insulin_uiu_ml: null,
    homa_ir: null
  });
  const [labPhase, setLabPhase] = useState11(null);
  const phase = labPhase ?? (state.labs.length === 0 ? "baseline" : "week_12");
  const [alt, setAlt] = useState11("");
  const [tg, setTg] = useState11("");
  const [hba1c, setHba1c] = useState11("");
  const [showAllHistory, setShowAllHistory] = useState11(false);
  useEffect6(() => {
    setSleepInput(habitToday.sleep_hours);
    setStepsInput(habitToday.steps_count);
  }, [habitToday.sleep_hours, habitToday.steps_count, state.today]);
  useEffect6(() => {
    setWeightKg(latestWeight);
    setWaistCm(latestWaist);
    setTension(latestMeas?.peritoneal_tension_score ?? 4);
  }, [latestMeas?.id, latestWeight, latestWaist, latestMeas?.peritoneal_tension_score]);
  const habitItems = [
    { key: "morning_stretch_done", label: "Crocodile Stretch", val: habitToday.morning_stretch_done ?? 0 },
    { key: "tva_vacuums_done", label: "TVA Vacuums", val: habitToday.tva_vacuums_done },
    { key: "commute_to_work", label: "To Work (3.1 km)", val: habitToday.commute_to_work ?? 0 },
    { key: "commute_to_home", label: "To Home (3.1 km)", val: habitToday.commute_to_home ?? 0 },
    { key: "etre_168_adhered", label: "16:8 eTRE", val: habitToday.etre_168_adhered },
    { key: "caffeine_before_1400", label: "Caffeine < 14:00", val: habitToday.caffeine_before_1400 },
    { key: "kitchen_closed_1930", label: "Kitchen Close 19:30", val: habitToday.kitchen_closed_1930 },
    { key: "screens_off_2130", label: "Screens Off 21:30", val: habitToday.screens_off_2130 },
    { key: "reading_20_pages", label: "20 Pages Reading", val: habitToday.reading_20_pages ?? 0 },
    { key: "epa_dha_2000mg", label: "2g EPA/DHA", val: habitToday.epa_dha_2000mg }
  ];
  const bannerClass = (sev) => {
    if (sev === "warning") return "somatic-banner-rust";
    if (sev === "defense_active") return "somatic-banner-amber";
    return "somatic-banner-sage";
  };
  const pendingLabels = state.pending_labels ?? [];
  return /* @__PURE__ */ jsxs16("div", { className: "somatic-signals-layout", children: [
    /* @__PURE__ */ jsxs16("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
      /* @__PURE__ */ jsxs16("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between" }, children: [
        /* @__PURE__ */ jsxs16("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
          /* @__PURE__ */ jsx16(CalendarIcon, { size: 17 }),
          /* @__PURE__ */ jsx16("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Complete Tracking History" })
        ] }),
        /* @__PURE__ */ jsxs16("span", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-muted)" }, children: [
          historyDays.length,
          " days"
        ] })
      ] }),
      historyDays.length === 0 ? /* @__PURE__ */ jsx16("p", { style: { fontSize: 12, color: "var(--s-muted)", margin: 0 }, children: "Historical summary appears here as daily logs accumulate." }) : /* @__PURE__ */ jsx16("div", { style: { display: "flex", flexDirection: "column", gap: 8, maxHeight: 340, overflowY: "auto" }, children: (showAllHistory ? historyDays : historyDays.slice(0, 7)).map((d) => {
        const isSelected = d.date === state.today;
        return /* @__PURE__ */ jsxs16(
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
              /* @__PURE__ */ jsxs16("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }, children: [
                /* @__PURE__ */ jsx16("strong", { className: "somatic-serif", style: { fontSize: 13 }, children: formatDisplayDate(d.date) }),
                /* @__PURE__ */ jsxs16("div", { style: { display: "flex", gap: 4, flexWrap: "wrap" }, children: [
                  /* @__PURE__ */ jsx16(
                    "span",
                    {
                      className: "somatic-pill somatic-mono",
                      style: {
                        fontSize: 9,
                        padding: "2px 7px",
                        color: d.morning_stretch_done ? "var(--s-sage)" : "var(--s-amber)",
                        borderColor: d.morning_stretch_done ? "var(--s-sage)" : "var(--s-amber)"
                      },
                      children: d.morning_stretch_done ? "Stretch logged" : "Stretch unlogged"
                    }
                  ),
                  d.commute_km > 0 && /* @__PURE__ */ jsxs16("span", { className: "somatic-pill somatic-pill-sage somatic-mono", style: { fontSize: 9, padding: "2px 7px" }, children: [
                    d.commute_km.toFixed(1),
                    " km"
                  ] })
                ] })
              ] }),
              /* @__PURE__ */ jsxs16("div", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-muted)", marginTop: 4 }, children: [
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
      }) }),
      historyDays.length > 7 && /* @__PURE__ */ jsx16(
        "button",
        {
          type: "button",
          className: "somatic-btn-ghost somatic-history-toggle",
          "aria-expanded": showAllHistory,
          onClick: () => setShowAllHistory((show) => !show),
          children: showAllHistory ? "Show fewer days" : "Show all \u2192"
        }
      )
    ] }),
    /* @__PURE__ */ jsxs16("details", { className: "somatic-progress-group", children: [
      /* @__PURE__ */ jsx16("summary", { children: "Weight and measurements" }),
      /* @__PURE__ */ jsxs16("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
        /* @__PURE__ */ jsxs16("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }, children: [
          /* @__PURE__ */ jsx16("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Weight & L4-L5 Waist Trend" }),
          /* @__PURE__ */ jsxs16("div", { style: { display: "flex", gap: 6, flexWrap: "wrap" }, children: [
            /* @__PURE__ */ jsxs16("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10 }, children: [
              "\u0394Start ",
              (latestWeight - state.profile.baseline_weight_kg).toFixed(1),
              " kg"
            ] }),
            /* @__PURE__ */ jsxs16("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10, color: "var(--s-sage)", borderColor: "var(--s-sage)" }, children: [
              "Waist ",
              (latestWaist - state.profile.baseline_waist_cm).toFixed(1),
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
          return /* @__PURE__ */ jsxs16("svg", { viewBox: "0 0 280 76", style: { width: "100%", height: 76, display: "block", background: "var(--s-bg)", borderRadius: 12, border: "1px solid var(--s-border)" }, children: [
            /* @__PURE__ */ jsx16("line", { x1: 12, y1: yWaist(96), x2: 268, y2: yWaist(96), stroke: "#c46c27", strokeWidth: 1, strokeDasharray: "3 3", opacity: 0.65 }),
            /* @__PURE__ */ jsx16("line", { x1: 12, y1: yWaist(88), x2: 268, y2: yWaist(88), stroke: "#4b6344", strokeWidth: 1, strokeDasharray: "3 3", opacity: 0.65 }),
            pts.length >= 2 && /* @__PURE__ */ jsx16("path", { d: weightPath, fill: "none", stroke: "var(--s-muted)", strokeWidth: 1.6, strokeLinecap: "round" }),
            pts.length >= 2 && /* @__PURE__ */ jsx16("path", { d: waistPath, fill: "none", stroke: "var(--s-sage)", strokeWidth: 2.2, strokeLinecap: "round" }),
            pts.map((p, i) => /* @__PURE__ */ jsxs16("g", { children: [
              /* @__PURE__ */ jsx16("circle", { cx: xAt(i), cy: yWeight(p.weight_kg), r: 2.2, fill: "var(--s-muted)" }),
              /* @__PURE__ */ jsx16("circle", { cx: xAt(i), cy: yWaist(p.waist_cm), r: 2.8, fill: "var(--s-sage)" })
            ] }, p.id)),
            /* @__PURE__ */ jsx16("text", { x: 14, y: Math.max(10, yWaist(96) - 2), fontSize: 7, fill: "#c46c27", children: "96cm clinical" }),
            /* @__PURE__ */ jsx16("text", { x: 212, y: Math.min(72, yWaist(88) + 8), fontSize: 7, fill: "#4b6344", children: "88cm goal" })
          ] });
        })(),
        /* @__PURE__ */ jsxs16("div", { style: { display: "flex", flexWrap: "wrap", gap: 10, fontSize: 10, color: "var(--s-muted)" }, className: "somatic-mono", children: [
          /* @__PURE__ */ jsxs16("span", { style: { display: "inline-flex", alignItems: "center", gap: 4 }, children: [
            /* @__PURE__ */ jsx16("span", { style: { width: 8, height: 8, borderRadius: 99, background: "var(--s-sage)" } }),
            "Waist (",
            latestWaist.toFixed(1),
            " cm)"
          ] }),
          /* @__PURE__ */ jsxs16("span", { style: { display: "inline-flex", alignItems: "center", gap: 4 }, children: [
            /* @__PURE__ */ jsx16("span", { style: { width: 8, height: 8, borderRadius: 99, background: "var(--s-muted)" } }),
            "Weight (",
            latestWeight.toFixed(1),
            " kg)"
          ] })
        ] }),
        /* @__PURE__ */ jsxs16("div", { style: { display: "flex", flexWrap: "wrap", gap: 6 }, children: [
          /* @__PURE__ */ jsxs16("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10 }, children: [
            "7d Water: ",
            (state.diagnostics.avg_water_7d_l ?? 0).toFixed(2),
            " L/d (",
            Math.round(state.diagnostics.late_water_pct ?? 0),
            "% >18h)"
          ] }),
          /* @__PURE__ */ jsxs16("span", { className: "somatic-pill somatic-mono", style: { fontSize: 10 }, children: [
            "Leptin Refeed: ",
            state.diagnostics.days_until_leptin_refeed === 0 ? "Active Window" : `in ${state.diagnostics.days_until_leptin_refeed ?? 42}d`
          ] })
        ] }),
        state.diagnostics.hydration_blocks && /* @__PURE__ */ jsxs16("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", display: "flex", justifyContent: "space-between", gap: 6, padding: "6px 9px", borderRadius: 10, background: "var(--s-bg)", border: "1px solid var(--s-border)" }, children: [
          /* @__PURE__ */ jsxs16("span", { children: [
            "AM <12h: ",
            (state.diagnostics.hydration_blocks.morning_ml / 1e3).toFixed(2),
            "L"
          ] }),
          /* @__PURE__ */ jsxs16("span", { children: [
            "PM 12\u201318h: ",
            (state.diagnostics.hydration_blocks.afternoon_ml / 1e3).toFixed(2),
            "L"
          ] }),
          /* @__PURE__ */ jsxs16("span", { children: [
            "Eve >18h: ",
            (state.diagnostics.hydration_blocks.evening_ml / 1e3).toFixed(2),
            "L"
          ] })
        ] }),
        /* @__PURE__ */ jsxs16("div", { className: "somatic-grid-3", children: [
          /* @__PURE__ */ jsxs16("label", { style: { fontSize: 11 }, children: [
            /* @__PURE__ */ jsx16("span", { style: { color: "var(--s-muted)" }, children: "Weight (kg)" }),
            /* @__PURE__ */ jsx16("input", { type: "number", step: "0.1", value: weightKg, onChange: (e) => setWeightKg(Number(e.target.value)), className: "somatic-input somatic-mono", style: { marginTop: 4 } })
          ] }),
          /* @__PURE__ */ jsxs16("label", { style: { fontSize: 11 }, children: [
            /* @__PURE__ */ jsx16("span", { style: { color: "var(--s-muted)" }, children: "L4-L5 Waist (cm)" }),
            /* @__PURE__ */ jsx16("input", { type: "number", step: "0.1", value: waistCm, onChange: (e) => setWaistCm(Number(e.target.value)), className: "somatic-input somatic-mono", style: { marginTop: 4 } })
          ] }),
          /* @__PURE__ */ jsxs16("label", { style: { fontSize: 11 }, children: [
            /* @__PURE__ */ jsx16("span", { style: { color: "var(--s-muted)" }, children: "Tension (1-5)" }),
            /* @__PURE__ */ jsx16("input", { type: "number", min: 1, max: 5, value: tension, onChange: (e) => setTension(Number(e.target.value)), className: "somatic-input somatic-mono", style: { marginTop: 4 } })
          ] })
        ] }),
        /* @__PURE__ */ jsx16(
          "button",
          {
            type: "button",
            onClick: () => void onLogMeasurement({ weight_kg: weightKg, waist_cm: waistCm, peritoneal_tension_score: tension, is_fasted: true }).catch(() => {
            }),
            className: "somatic-btn-primary",
            style: { width: "100%" },
            children: "Log Fasted Measurement"
          }
        )
      ] })
    ] }),
    /* @__PURE__ */ jsxs16("details", { className: "somatic-progress-group", children: [
      /* @__PURE__ */ jsx16("summary", { children: "Food and nutrients" }),
      /* @__PURE__ */ jsx16(MicronutrientInspector, { state, onWeigh: onOpenWeighPlate }),
      /* @__PURE__ */ jsx16(FoodFrequency, { state }),
      /* @__PURE__ */ jsx16(ChemicalExposure, { state }),
      "        ",
      pendingLabels.length > 0 && /* @__PURE__ */ jsxs16("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
        /* @__PURE__ */ jsxs16("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between" }, children: [
          /* @__PURE__ */ jsxs16("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
            /* @__PURE__ */ jsx16(CameraUploadIcon, { size: 17 }),
            /* @__PURE__ */ jsxs16("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: [
              "Saved Label Photos (",
              pendingLabels.length,
              ")"
            ] })
          ] }),
          /* @__PURE__ */ jsx16("span", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)" }, children: "Stored on disk" })
        ] }),
        /* @__PURE__ */ jsx16("div", { style: { display: "flex", flexDirection: "column", gap: 8 }, children: pendingLabels.slice(0, 8).map((lbl) => /* @__PURE__ */ jsxs16(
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
              lbl.filename ? /* @__PURE__ */ jsx16(
                "img",
                {
                  src: `/apps/somatic/api/uploads/${encodeURIComponent(lbl.filename)}`,
                  alt: lbl.food_name,
                  style: { width: 48, height: 48, objectFit: "cover", borderRadius: 8, flexShrink: 0 }
                }
              ) : null,
              /* @__PURE__ */ jsxs16("div", { style: { flex: 1, minWidth: 0 }, children: [
                /* @__PURE__ */ jsx16("div", { style: { fontSize: 12, fontWeight: 600 }, children: lbl.food_name }),
                /* @__PURE__ */ jsxs16("div", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", marginTop: 2 }, children: [
                  lbl.grams ? `${lbl.grams}g \xB7 ` : "",
                  formatDisplayDate(lbl.date),
                  " \xB7 ",
                  lbl.status.replace("_", " ")
                ] }),
                lbl.notes && /* @__PURE__ */ jsx16("div", { style: { fontSize: 11, color: "var(--s-muted)", marginTop: 2 }, children: lbl.notes })
              ] })
            ]
          },
          lbl.id
        )) })
      ] })
    ] }),
    /* @__PURE__ */ jsxs16("details", { className: "somatic-progress-group", children: [
      /* @__PURE__ */ jsx16("summary", { children: "Hydration and habits" }),
      /* @__PURE__ */ jsxs16("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        /* @__PURE__ */ jsx16("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Daily Protocol Habits" }),
        /* @__PURE__ */ jsxs16("div", { className: "somatic-grid-responsive-2", children: [
          /* @__PURE__ */ jsxs16("div", { className: "somatic-inline-input-row", children: [
            /* @__PURE__ */ jsxs16("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx16("span", { className: "somatic-field-label", children: "Last Night Sleep (h)" }),
              /* @__PURE__ */ jsx16(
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
            /* @__PURE__ */ jsx16(
              "button",
              {
                type: "button",
                onClick: () => void onToggleHabit({ sleep_hours: sleepInput }).catch(() => {
                }),
                className: "somatic-btn-primary",
                style: { minHeight: 42, padding: "0 14px", flexShrink: 0 },
                children: "Save"
              }
            )
          ] }),
          /* @__PURE__ */ jsxs16("div", { className: "somatic-inline-input-row", children: [
            /* @__PURE__ */ jsxs16("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx16("span", { className: "somatic-field-label", children: "Daily Steps (10k goal)" }),
              /* @__PURE__ */ jsx16(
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
            /* @__PURE__ */ jsx16(
              "button",
              {
                type: "button",
                onClick: () => void onToggleHabit({ steps_count: stepsInput }).catch(() => {
                }),
                className: "somatic-btn-primary",
                style: { minHeight: 42, padding: "0 14px", flexShrink: 0 },
                children: "Save"
              }
            )
          ] })
        ] }),
        /* @__PURE__ */ jsx16("div", { className: "somatic-grid-2", children: habitItems.map((h) => /* @__PURE__ */ jsxs16(
          "button",
          {
            type: "button",
            "aria-pressed": Boolean(h.val),
            onClick: () => void onToggleHabit({ [h.key]: !h.val }).catch(() => {
            }),
            className: `somatic-btn somatic-btn-compact ${h.val ? "somatic-btn-active" : ""}`,
            style: { justifyContent: "flex-start" },
            children: [
              /* @__PURE__ */ jsx16(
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
                  children: h.val ? /* @__PURE__ */ jsx16(CheckIcon, { size: 11 }) : null
                }
              ),
              /* @__PURE__ */ jsx16("span", { style: { textAlign: "left", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: h.label })
            ]
          },
          h.key
        )) })
      ] }),
      /* @__PURE__ */ jsx16(HydrationHeatmap, { days: historyDays, onSelectDate })
    ] }),
    /* @__PURE__ */ jsxs16("details", { className: "somatic-progress-group", children: [
      /* @__PURE__ */ jsx16("summary", { children: "Lab results" }),
      /* @__PURE__ */ jsxs16("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 10 }, children: [
        /* @__PURE__ */ jsx16("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Clinical Blood Panel" }),
        state.labs.length > 0 && (() => {
          const baseline = state.labs.length > 1 ? state.labs[0] : void 0;
          const latest = state.labs[state.labs.length - 1];
          return /* @__PURE__ */ jsxs16("div", { className: "somatic-mono", style: { fontSize: 11, padding: "8px 10px", borderRadius: 10, background: "var(--s-bg)", border: "1px solid var(--s-border)", display: "flex", flexWrap: "wrap", gap: 10 }, children: [
            /* @__PURE__ */ jsxs16("span", { children: [
              "Latest (",
              latest.phase,
              "):"
            ] }),
            /* @__PURE__ */ jsxs16("span", { children: [
              "ALT ",
              latest.alt_u_l ?? "\u2014",
              formatLabDelta(latest.alt_u_l, baseline?.alt_u_l)
            ] }),
            /* @__PURE__ */ jsxs16("span", { children: [
              "TG ",
              latest.fasting_triglycerides_mg_dl ?? "\u2014",
              formatLabDelta(latest.fasting_triglycerides_mg_dl, baseline?.fasting_triglycerides_mg_dl)
            ] }),
            /* @__PURE__ */ jsxs16("span", { children: [
              "HbA1c ",
              latest.hba1c_pct ?? "\u2014",
              "%"
            ] }),
            /* @__PURE__ */ jsxs16("span", { children: [
              "HOMA-IR ",
              latest.homa_ir ?? "\u2014"
            ] })
          ] });
        })(),
        /* @__PURE__ */ jsxs16("form", { onSubmit: (event) => {
          event.preventDefault();
          if (!event.currentTarget.checkValidity()) return;
          void onLogLab({
            phase,
            alt_u_l: alt ? Number(alt) : null,
            fasting_triglycerides_mg_dl: tg ? Number(tg) : null,
            hba1c_pct: hba1c ? Number(hba1c) : null,
            ...homaValues
          }).catch(() => {
          });
        }, style: { display: "grid", gap: 10 }, children: [
          /* @__PURE__ */ jsxs16("label", { className: "somatic-field-grow", children: [
            /* @__PURE__ */ jsx16("span", { className: "somatic-field-label", children: "Lab phase" }),
            /* @__PURE__ */ jsxs16("select", { className: "somatic-select", value: phase, onChange: (e) => setLabPhase(e.target.value), children: [
              /* @__PURE__ */ jsx16("option", { value: "baseline", children: "Baseline" }),
              /* @__PURE__ */ jsx16("option", { value: "week_12", children: "Week 12" }),
              /* @__PURE__ */ jsx16("option", { value: "week_24", children: "Week 24" })
            ] })
          ] }),
          /* @__PURE__ */ jsx16(HomaCalculator, { onChange: setHomaValues }),
          /* @__PURE__ */ jsxs16("div", { className: "somatic-grid-3", children: [
            /* @__PURE__ */ jsxs16("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx16("span", { className: "somatic-field-label", children: "ALT (U/L)" }),
              /* @__PURE__ */ jsx16("input", { type: "number", min: "0", max: "5000", step: "any", placeholder: "e.g. 32", value: alt, onChange: (e) => setAlt(e.target.value), className: "somatic-input somatic-mono" })
            ] }),
            /* @__PURE__ */ jsxs16("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx16("span", { className: "somatic-field-label", children: "Triglyc." }),
              /* @__PURE__ */ jsx16("input", { type: "number", min: "0", max: "5000", step: "any", placeholder: "e.g. 140", value: tg, onChange: (e) => setTg(e.target.value), className: "somatic-input somatic-mono" })
            ] }),
            /* @__PURE__ */ jsxs16("label", { className: "somatic-field-grow", children: [
              /* @__PURE__ */ jsx16("span", { className: "somatic-field-label", children: "HbA1c %" }),
              /* @__PURE__ */ jsx16("input", { type: "number", min: "0", max: "25", step: "any", placeholder: "e.g. 5.4", value: hba1c, onChange: (e) => setHba1c(e.target.value), className: "somatic-input somatic-mono" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs16(
            "button",
            {
              type: "submit",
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
    ] }),
    /* @__PURE__ */ jsxs16("details", { className: "somatic-progress-group", children: [
      /* @__PURE__ */ jsx16("summary", { children: "Diary insights" }),
      /* @__PURE__ */ jsxs16("div", { style: { display: "flex", flexDirection: "column", gap: 8 }, children: [
        /* @__PURE__ */ jsxs16("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "baseline" }, children: [
          /* @__PURE__ */ jsx16("h2", { className: "somatic-serif", style: { fontSize: 19, fontWeight: 600, margin: 0 }, children: "Insights from your diary" }),
          /* @__PURE__ */ jsx16("span", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-muted)" }, children: formatDisplayDate(state.today) })
        ] }),
        state.diagnostics.insights.length === 0 ? /* @__PURE__ */ jsxs16("div", { className: "somatic-banner-sage", children: [
          "All clinical guardrails are nominal on ",
          formatDisplayDate(state.today),
          ". Keep executing steady protein, hydration, and 16:8 timing."
        ] }) : state.diagnostics.insights.map((ins) => /* @__PURE__ */ jsxs16("div", { className: bannerClass(ins.severity), children: [
          /* @__PURE__ */ jsx16("div", { style: { fontWeight: 600 }, children: ins.title }),
          /* @__PURE__ */ jsx16("p", { style: { margin: "4px 0 0", color: "var(--s-muted)", lineHeight: 1.5 }, children: ins.message })
        ] }, ins.id))
      ] })
    ] })
  ] });
}

// src/components/MindView.tsx
import { useEffect as useEffect7, useMemo as useMemo4, useRef as useRef9, useState as useState12 } from "react";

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
import { Fragment as Fragment8, jsx as jsx17, jsxs as jsxs17 } from "react/jsx-runtime";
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
  const [selectedMood, setSelectedMood] = useState12("good");
  const [selectedTags, setSelectedTags] = useState12([]);
  const [promptIndex, setPromptIndex] = useState12(0);
  const [customPrompt, setCustomPrompt] = useState12(null);
  const [showPromptBank, setShowPromptBank] = useState12(false);
  const [note, setNote] = useState12("");
  const [transcript, setTranscript] = useState12("");
  const [busy, setBusy] = useState12(false);
  const [startingVoice, setStartingVoice] = useState12(false);
  const [encodingVoice, setEncodingVoice] = useState12(false);
  const [recording, setRecording] = useState12(false);
  const [recSeconds, setRecSeconds] = useState12(0);
  const [waveBars, setWaveBars] = useState12(() => Array(24).fill(0.16));
  const [voicePreviewUrl, setVoicePreviewUrl] = useState12("");
  const [voiceBase64, setVoiceBase64] = useState12("");
  const [voiceMime, setVoiceMime] = useState12("audio/webm");
  const [micError, setMicError] = useState12(null);
  const mountedRef = useRef9(false);
  const captureBusyRef = useRef9(false);
  const readerRef = useRef9(null);
  const mediaRecorderRef = useRef9(null);
  const mediaStreamRef = useRef9(null);
  const chunksRef = useRef9([]);
  const recTimerRef = useRef9(null);
  const recSecondsRef = useRef9(0);
  const speechRef = useRef9(null);
  const audioCtxRef = useRef9(null);
  const analyserRef = useRef9(null);
  const rafRef = useRef9(null);
  const fallbackWaveTimerRef = useRef9(null);
  const habitToday = state.habits_14d.find((h) => h.date === state.today);
  const contextualPrompts = useMemo4(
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
  };
  const releaseStream = () => {
    mediaStreamRef.current?.getTracks().forEach((track) => track.stop());
    mediaStreamRef.current = null;
  };
  useEffect7(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      if (recTimerRef.current) clearInterval(recTimerRef.current);
      cleanupAudioMeter();
      const speech = speechRef.current;
      if (speech) {
        speech.onresult = null;
        try {
          speech.stop();
        } catch {
        }
      }
      const recorder = mediaRecorderRef.current;
      if (recorder) {
        recorder.onstop = null;
        recorder.ondataavailable = null;
        if (recorder.state !== "inactive") {
          try {
            recorder.stop();
          } catch {
          }
        }
      }
      if (readerRef.current?.readyState === FileReader.LOADING) readerRef.current.abort();
      releaseStream();
    };
  }, []);
  useEffect7(() => () => {
    if (voicePreviewUrl) URL.revokeObjectURL(voicePreviewUrl);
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
    if (captureBusyRef.current || busy) return;
    setMicError(null);
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof MediaRecorder === "undefined") {
      setMicError("Voice recording is unavailable in this browser context. You can still type your answer below.");
      return;
    }
    captureBusyRef.current = true;
    setStartingVoice(true);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (!mountedRef.current) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }
      mediaStreamRef.current = stream;
      const mimeType = pickSupportedMime();
      const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      const actualMime = recorder.mimeType || mimeType || "audio/webm";
      setVoiceMime(actualMime);
      chunksRef.current = [];
      recorder.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) chunksRef.current.push(ev.data);
      };
      const finishEncoding = () => {
        readerRef.current = null;
        captureBusyRef.current = false;
        if (mountedRef.current) setEncodingVoice(false);
      };
      recorder.onstop = () => {
        releaseStream();
        if (!mountedRef.current) return;
        const blob = new Blob(chunksRef.current, { type: actualMime });
        if (!blob.size) {
          setMicError("No audio was captured. Record again or save a written check-in.");
          finishEncoding();
          return;
        }
        setVoicePreviewUrl(URL.createObjectURL(blob));
        const reader = new FileReader();
        readerRef.current = reader;
        reader.onload = () => {
          if (mountedRef.current && typeof reader.result === "string") setVoiceBase64(reader.result);
          finishEncoding();
        };
        const encodingFailed = () => {
          if (mountedRef.current) {
            setVoicePreviewUrl("");
            setMicError("The voice recording could not be saved. Record again or save a written check-in.");
          }
          finishEncoding();
        };
        reader.onerror = encodingFailed;
        reader.onabort = finishEncoding;
        try {
          reader.readAsDataURL(blob);
        } catch {
          encodingFailed();
        }
      };
      recorder.start();
      discardVoice();
      setWaveBars(Array(24).fill(0.16));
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
        audioCtxRef.current = ctx;
        void ctx.resume().catch(() => {
        });
        const src = ctx.createMediaStreamSource(stream);
        const analyser = ctx.createAnalyser();
        analyser.fftSize = 128;
        analyser.smoothingTimeConstant = 0.72;
        src.connect(analyser);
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
      releaseStream();
      captureBusyRef.current = false;
      if (mountedRef.current) setMicError("Microphone permission denied or unavailable. Check Safari/KiroCrew mic permission.");
    } finally {
      if (mountedRef.current) setStartingVoice(false);
    }
  };
  const stopRecording = () => {
    if (!recording) return;
    setEncodingVoice(true);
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
    try {
      const recorder = mediaRecorderRef.current;
      if (!recorder || recorder.state === "inactive") throw new Error("Recorder inactive");
      recorder.stop();
    } catch {
      releaseStream();
      captureBusyRef.current = false;
      setEncodingVoice(false);
      setMicError("The voice recording could not be stopped cleanly.");
    }
  };
  const discardVoice = () => {
    setVoicePreviewUrl("");
    setVoiceBase64("");
    setRecSeconds(0);
    setTranscript("");
  };
  const submitMood = async () => {
    if (captureBusyRef.current || busy || recording || encodingVoice) return;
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
    } catch {
    } finally {
      setBusy(false);
    }
  };
  const analytics = state.mood_analytics;
  const historyList = state.moods_all ?? state.moods_14d;
  return /* @__PURE__ */ jsxs17("div", { className: "somatic-two-col", style: { display: "grid", gap: 16 }, children: [
    /* @__PURE__ */ jsxs17("div", { style: { display: "flex", flexDirection: "column", gap: 14 }, children: [
      state.diagnostics.med_survival_active && /* @__PURE__ */ jsxs17("div", { className: "somatic-banner-amber", children: [
        /* @__PURE__ */ jsx17("div", { className: "somatic-serif", style: { fontSize: 16, fontWeight: 600, color: "var(--s-amber)" }, children: "Minimum Effective Dose (MED) Survival Plan" }),
        /* @__PURE__ */ jsxs17("ul", { style: { margin: "8px 0 0", paddingLeft: 18, fontSize: 12, lineHeight: 1.6 }, children: [
          /* @__PURE__ */ jsx17("li", { children: "Drink water steadily (skip perfection)." }),
          /* @__PURE__ */ jsx17("li", { children: "Take a 15-minute walk outside in daylight." }),
          /* @__PURE__ */ jsx17("li", { children: "Aim for protein without stressing exact macros." }),
          /* @__PURE__ */ jsx17("li", { children: "Protect tonight's 19:30 kitchen guardrail & sleep." })
        ] })
      ] }),
      /* @__PURE__ */ jsxs17("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 6 }, children: [
        /* @__PURE__ */ jsxs17("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", letterSpacing: "0.08em", color: "var(--s-muted)" }, children: [
          "Physiological Context (",
          formatDisplayDate(state.today),
          ")"
        ] }),
        /* @__PURE__ */ jsxs17("div", { className: "somatic-grid-2", style: { fontSize: 12 }, children: [
          /* @__PURE__ */ jsxs17("div", { children: [
            "Sleep: ",
            /* @__PURE__ */ jsxs17("strong", { className: "somatic-mono", children: [
              habitToday?.sleep_hours ?? 7.5,
              "h"
            ] })
          ] }),
          /* @__PURE__ */ jsxs17("div", { children: [
            "Hydration: ",
            /* @__PURE__ */ jsxs17("strong", { className: "somatic-mono", children: [
              Math.round(state.diagnostics.hydration_pct ?? 0),
              "%"
            ] })
          ] }),
          /* @__PURE__ */ jsxs17("div", { children: [
            "Steps: ",
            /* @__PURE__ */ jsx17("strong", { className: "somatic-mono", children: (habitToday?.steps_count ?? 0).toLocaleString() })
          ] }),
          /* @__PURE__ */ jsxs17("div", { children: [
            "Brain Nutrients:",
            " ",
            /* @__PURE__ */ jsx17("strong", { style: { color: state.diagnostics.brain_deficit_active ? "var(--s-rust)" : "var(--s-sage)" }, children: state.diagnostics.brain_deficit_active ? "Deficit" : "Supported" })
          ] })
        ] })
      ] }),
      /* @__PURE__ */ jsxs17("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        /* @__PURE__ */ jsx17("h2", { className: "somatic-serif", style: { fontSize: 19, fontWeight: 600, margin: 0 }, children: "1. Emotional & Mood Check-In" }),
        ["positive", "neutral", "challenging"].map((grp) => /* @__PURE__ */ jsxs17("div", { style: { display: "flex", flexDirection: "column", gap: 6 }, children: [
          /* @__PURE__ */ jsx17("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--s-muted)" }, children: grp === "positive" ? "Positive & Energized" : grp === "neutral" ? "Neutral / Low Energy" : "Challenging / Heavy" }),
          /* @__PURE__ */ jsx17("div", { className: "somatic-grid-2", children: MOOD_OPTIONS.filter((m) => m.group === grp).map(({ id, label, Icon }) => /* @__PURE__ */ jsxs17(
            "button",
            {
              type: "button",
              onClick: () => setSelectedMood(id),
              className: `somatic-btn somatic-btn-compact ${selectedMood === id ? "somatic-btn-active" : ""}`,
              style: { justifyContent: "flex-start" },
              children: [
                /* @__PURE__ */ jsx17(Icon, { size: 15 }),
                /* @__PURE__ */ jsx17("span", { style: { overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: label })
              ]
            },
            id
          )) })
        ] }, grp)),
        /* @__PURE__ */ jsxs17("div", { children: [
          /* @__PURE__ */ jsx17("div", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", letterSpacing: "0.06em", color: "var(--s-muted)", marginBottom: 6 }, children: "2. What's Driving This? (Triggers / Context)" }),
          /* @__PURE__ */ jsx17("div", { style: { display: "flex", flexWrap: "wrap", gap: 6 }, children: CONTEXT_TAGS.map((t) => /* @__PURE__ */ jsx17(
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
        /* @__PURE__ */ jsxs17(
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
              /* @__PURE__ */ jsxs17("div", { style: { display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: 6 }, children: [
                /* @__PURE__ */ jsxs17("span", { className: "somatic-mono", style: { fontSize: 10, textTransform: "uppercase", color: "var(--s-sage)", fontWeight: 600 }, children: [
                  "3. Guided Vocal Diary \xB7 ",
                  activePrompt.category
                ] }),
                /* @__PURE__ */ jsxs17("div", { style: { display: "flex", gap: 5 }, children: [
                  /* @__PURE__ */ jsxs17(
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
                        /* @__PURE__ */ jsx17(RefreshIcon, { size: 11 }),
                        "Next Question"
                      ]
                    }
                  ),
                  /* @__PURE__ */ jsx17(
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
              /* @__PURE__ */ jsxs17("div", { className: "somatic-serif", style: { fontSize: 15, lineHeight: 1.45, fontWeight: 600 }, children: [
                "\u201C",
                activePrompt.question,
                "\u201D"
              ] }),
              showPromptBank && /* @__PURE__ */ jsx17(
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
                  children: PROMPT_BANK.map((cat) => /* @__PURE__ */ jsxs17("div", { style: { display: "flex", flexDirection: "column", gap: 4 }, children: [
                    /* @__PURE__ */ jsx17("div", { className: "somatic-mono", style: { fontSize: 10, fontWeight: 600, color: "var(--s-sage)" }, children: cat.label }),
                    cat.questions.map((q) => /* @__PURE__ */ jsx17(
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
              recording && /* @__PURE__ */ jsxs17("div", { className: "somatic-voice-rec-card", "aria-live": "polite", children: [
                /* @__PURE__ */ jsxs17("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
                  /* @__PURE__ */ jsxs17("div", { style: { display: "flex", alignItems: "center", gap: 8 }, children: [
                    /* @__PURE__ */ jsx17("span", { className: "somatic-rec-dot" }),
                    /* @__PURE__ */ jsx17("span", { className: "somatic-mono", style: { fontSize: 11, fontWeight: 700, color: "var(--s-rust)", letterSpacing: "0.06em" }, children: "LIVE RECORDING" })
                  ] }),
                  /* @__PURE__ */ jsxs17("span", { className: "somatic-mono", style: { fontSize: 18, fontWeight: 700, color: "var(--s-ink)" }, children: [
                    String(Math.floor(recSeconds / 60)).padStart(2, "0"),
                    ":",
                    String(recSeconds % 60).padStart(2, "0")
                  ] })
                ] }),
                /* @__PURE__ */ jsx17("div", { className: "somatic-wave-row", "aria-hidden": "true", children: waveBars.map((level, idx) => /* @__PURE__ */ jsx17(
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
                /* @__PURE__ */ jsx17("div", { style: { fontSize: 10, color: "var(--s-muted)" }, children: "Microphone active \u2014 speak naturally, then tap Stop Recording." })
              ] }),
              /* @__PURE__ */ jsxs17("div", { style: { display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }, children: [
                !recording ? /* @__PURE__ */ jsxs17(
                  "button",
                  {
                    type: "button",
                    onClick: startRecording,
                    disabled: busy || startingVoice || encodingVoice,
                    className: "somatic-btn",
                    style: { flex: 1, minHeight: 40, borderColor: "var(--s-sage)", color: "var(--s-sage)", fontWeight: 600 },
                    children: [
                      /* @__PURE__ */ jsx17(MicIcon, { size: 15 }),
                      voiceBase64 ? "Re-record Voice Answer" : "Record Voice Answer"
                    ]
                  }
                ) : /* @__PURE__ */ jsxs17(
                  "button",
                  {
                    type: "button",
                    onClick: stopRecording,
                    className: "somatic-btn-danger",
                    style: { flex: 1, minHeight: 40, borderRadius: 14 },
                    children: [
                      /* @__PURE__ */ jsx17(StopSquareIcon, { size: 14 }),
                      "Stop Recording (",
                      String(Math.floor(recSeconds / 60)).padStart(2, "0"),
                      ":",
                      String(recSeconds % 60).padStart(2, "0"),
                      ")"
                    ]
                  }
                ),
                voicePreviewUrl && !recording && /* @__PURE__ */ jsx17("button", { type: "button", disabled: encodingVoice || startingVoice || busy, onClick: discardVoice, className: "somatic-chip", style: { minHeight: 36, color: "var(--s-rust)", borderColor: "var(--s-rust)" }, children: "Discard" })
              ] }),
              micError && /* @__PURE__ */ jsx17("div", { style: { fontSize: 11, color: "var(--s-rust)" }, children: micError }),
              voicePreviewUrl && !recording && /* @__PURE__ */ jsxs17("div", { style: { display: "flex", flexDirection: "column", gap: 6 }, children: [
                /* @__PURE__ */ jsx17("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between" }, children: /* @__PURE__ */ jsxs17("span", { className: "somatic-pill somatic-pill-sage somatic-mono", style: { fontSize: 10 }, children: [
                  "Voice note captured \xB7 ",
                  String(Math.floor(recSeconds / 60)).padStart(2, "0"),
                  ":",
                  String(recSeconds % 60).padStart(2, "0")
                ] }) }),
                /* @__PURE__ */ jsx17("audio", { controls: true, src: voicePreviewUrl, style: { width: "100%", minHeight: 48 } })
              ] }),
              transcript && /* @__PURE__ */ jsxs17("div", { style: { fontSize: 11, padding: "6px 8px", borderRadius: 10, border: "1px solid var(--s-border)", background: "var(--s-surface)" }, children: [
                /* @__PURE__ */ jsx17("strong", { children: "Transcript:" }),
                " ",
                transcript
              ] }),
              /* @__PURE__ */ jsx17(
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
        /* @__PURE__ */ jsx17(
          "button",
          {
            type: "button",
            disabled: busy || startingVoice || recording || encodingVoice,
            onClick: submitMood,
            className: "somatic-btn-primary",
            style: { width: "100%" },
            children: busy ? "Saving Check-In\u2026" : encodingVoice ? "Preparing Voice Diary\u2026" : voiceBase64 ? "Save Check-In + Voice Diary" : "Save Check-In"
          }
        )
      ] })
    ] }),
    /* @__PURE__ */ jsxs17("div", { style: { display: "flex", flexDirection: "column", gap: 14 }, children: [
      /* @__PURE__ */ jsxs17("div", { className: "somatic-card", style: { display: "flex", flexDirection: "column", gap: 12 }, children: [
        /* @__PURE__ */ jsxs17("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between" }, children: [
          /* @__PURE__ */ jsx17("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: 0 }, children: "Emotional & Trigger Analytics" }),
          /* @__PURE__ */ jsxs17("span", { className: "somatic-mono", style: { fontSize: 11, color: "var(--s-muted)" }, children: [
            analytics?.total_checkins ?? 0,
            " logs \xB7 ",
            analytics?.voice_notes_count ?? 0,
            " voice"
          ] })
        ] }),
        !analytics || analytics.total_checkins === 0 ? /* @__PURE__ */ jsx17("p", { style: { fontSize: 12, color: "var(--s-muted)", margin: 0 }, children: "Log your first check-in or voice note to unlock valence trends, top emotional triggers, and sleep/step correlations." }) : /* @__PURE__ */ jsxs17(Fragment8, { children: [
          /* @__PURE__ */ jsxs17("div", { children: [
            /* @__PURE__ */ jsxs17("div", { className: "somatic-mono", style: { display: "flex", justifyContent: "space-between", fontSize: 11, marginBottom: 5 }, children: [
              /* @__PURE__ */ jsxs17("span", { style: { color: "var(--s-sage)" }, children: [
                "Pos ",
                analytics.valence_summary.positive_pct,
                "%"
              ] }),
              /* @__PURE__ */ jsxs17("span", { style: { color: "var(--s-muted)" }, children: [
                "Neu ",
                analytics.valence_summary.neutral_pct,
                "%"
              ] }),
              /* @__PURE__ */ jsxs17("span", { style: { color: "var(--s-rust)" }, children: [
                "Heavy ",
                analytics.valence_summary.challenging_pct,
                "%"
              ] })
            ] }),
            /* @__PURE__ */ jsxs17("div", { style: { display: "flex", height: 10, borderRadius: 99, overflow: "hidden", background: "var(--s-bg)", border: "1px solid var(--s-border)" }, children: [
              /* @__PURE__ */ jsx17("div", { style: { width: `${analytics.valence_summary.positive_pct}%`, background: "var(--s-sage)" } }),
              /* @__PURE__ */ jsx17("div", { style: { width: `${analytics.valence_summary.neutral_pct}%`, background: "var(--s-muted)" } }),
              /* @__PURE__ */ jsx17("div", { style: { width: `${analytics.valence_summary.challenging_pct}%`, background: "var(--s-rust)" } })
            ] })
          ] }),
          /* @__PURE__ */ jsxs17("div", { style: { display: "flex", flexDirection: "column", gap: 5 }, children: [
            /* @__PURE__ */ jsx17("div", { style: { fontSize: 11, fontWeight: 600, color: "var(--s-muted)" }, children: "Most Frequent States" }),
            analytics.mood_distribution.slice(0, 5).map((item) => /* @__PURE__ */ jsxs17("div", { style: { display: "flex", alignItems: "center", gap: 8, fontSize: 11 }, children: [
              /* @__PURE__ */ jsx17("span", { style: { width: 116, flexShrink: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }, children: MOOD_LABEL_MAP[item.mood] ?? item.mood.replace(/_/g, " ") }),
              /* @__PURE__ */ jsx17("div", { style: { flex: 1, height: 6, borderRadius: 99, background: "var(--s-bg)", overflow: "hidden" }, children: /* @__PURE__ */ jsx17("div", { style: { width: `${item.pct}%`, height: "100%", background: "var(--s-sage)" } }) }),
              /* @__PURE__ */ jsxs17("span", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", width: 46, flexShrink: 0, textAlign: "right" }, children: [
                item.count,
                " (",
                item.pct,
                "%)"
              ] })
            ] }, item.mood))
          ] }),
          analytics.top_triggers.length > 0 && /* @__PURE__ */ jsxs17("div", { style: { display: "flex", flexDirection: "column", gap: 5 }, children: [
            /* @__PURE__ */ jsx17("div", { style: { fontSize: 11, fontWeight: 600, color: "var(--s-muted)" }, children: "Top Drivers & Challenging Impact" }),
            /* @__PURE__ */ jsx17("div", { style: { display: "flex", flexWrap: "wrap", gap: 5 }, children: analytics.top_triggers.map((tr) => /* @__PURE__ */ jsxs17(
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
          /* @__PURE__ */ jsxs17("div", { className: "somatic-grid-2", style: { fontSize: 11, paddingTop: 6, borderTop: "1px solid var(--s-border)" }, children: [
            /* @__PURE__ */ jsxs17("div", { children: [
              /* @__PURE__ */ jsx17("span", { style: { color: "var(--s-muted)" }, children: "Avg Sleep (Positive vs Heavy):" }),
              /* @__PURE__ */ jsxs17("div", { className: "somatic-mono", style: { fontWeight: 600, marginTop: 2 }, children: [
                analytics.physio_correlations.avg_sleep_positive ?? "\u2014",
                "h vs ",
                analytics.physio_correlations.avg_sleep_challenging ?? "\u2014",
                "h"
              ] })
            ] }),
            /* @__PURE__ */ jsxs17("div", { children: [
              /* @__PURE__ */ jsx17("span", { style: { color: "var(--s-muted)" }, children: "Avg Steps (Positive vs Heavy):" }),
              /* @__PURE__ */ jsxs17("div", { className: "somatic-mono", style: { fontWeight: 600, marginTop: 2 }, children: [
                analytics.physio_correlations.avg_steps_positive?.toLocaleString() ?? "\u2014",
                " vs ",
                analytics.physio_correlations.avg_steps_challenging?.toLocaleString() ?? "\u2014"
              ] })
            ] }),
            /* @__PURE__ */ jsxs17("div", { children: [
              /* @__PURE__ */ jsx17("span", { style: { color: "var(--s-muted)" }, children: "Avg Water (Positive vs Heavy):" }),
              /* @__PURE__ */ jsxs17("div", { className: "somatic-mono", style: { fontWeight: 600, marginTop: 2 }, children: [
                analytics.physio_correlations.avg_water_positive_l ?? "\u2014",
                "L vs ",
                analytics.physio_correlations.avg_water_challenging_l ?? "\u2014",
                "L"
              ] })
            ] }),
            /* @__PURE__ */ jsxs17("div", { children: [
              /* @__PURE__ */ jsx17("span", { style: { color: "var(--s-muted)" }, children: "Training Days (Pos vs Heavy):" }),
              /* @__PURE__ */ jsxs17("div", { className: "somatic-mono", style: { fontWeight: 600, marginTop: 2 }, children: [
                analytics.physio_correlations.workout_day_positive_pct ?? "\u2014",
                "% vs ",
                analytics.physio_correlations.workout_day_challenging_pct ?? "\u2014",
                "%"
              ] })
            ] })
          ] })
        ] })
      ] }),
      /* @__PURE__ */ jsxs17("div", { className: "somatic-card", children: [
        /* @__PURE__ */ jsx17("h3", { className: "somatic-serif", style: { fontSize: 17, fontWeight: 600, margin: "0 0 10px" }, children: "Vocal Diary & Check-In History" }),
        historyList.length === 0 ? /* @__PURE__ */ jsx17("p", { style: { fontSize: 12, color: "var(--s-muted)", margin: 0 }, children: "No check-ins logged yet." }) : /* @__PURE__ */ jsx17("div", { style: { display: "flex", flexDirection: "column", gap: 10, maxHeight: 420, overflowY: "auto" }, children: historyList.map((m) => /* @__PURE__ */ jsxs17(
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
              /* @__PURE__ */ jsxs17("div", { style: { display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }, children: [
                /* @__PURE__ */ jsxs17("div", { children: [
                  /* @__PURE__ */ jsx17("strong", { style: { fontSize: 13 }, children: MOOD_LABEL_MAP[m.mood] ?? m.mood.replace(/_/g, " ") }),
                  /* @__PURE__ */ jsx17("span", { className: "somatic-mono", style: { fontSize: 10, color: "var(--s-muted)", marginLeft: 8 }, children: formatDisplayDate(m.date) })
                ] }),
                onDeleteMood && /* @__PURE__ */ jsx17(
                  "button",
                  {
                    type: "button",
                    onClick: () => void onDeleteMood(m.id).catch(() => {
                    }),
                    "aria-label": "Remove check-in",
                    className: "somatic-chip",
                    style: { minHeight: 36, padding: "4px 10px", color: "var(--s-rust)", borderColor: "var(--s-rust)" },
                    children: /* @__PURE__ */ jsx17(TrashIcon, { size: 12 })
                  }
                )
              ] }),
              m.context_tags && m.context_tags.length > 0 && /* @__PURE__ */ jsx17("div", { style: { display: "flex", flexWrap: "wrap", gap: 4 }, children: m.context_tags.map((tag) => /* @__PURE__ */ jsx17("span", { className: "somatic-pill", style: { fontSize: 9, padding: "2px 7px" }, children: tag.replace(/_/g, " ") }, tag)) }),
              m.guided_prompt && /* @__PURE__ */ jsxs17("div", { style: { fontSize: 11, color: "var(--s-sage)", fontStyle: "italic" }, children: [
                "Prompt: \u201C",
                m.guided_prompt,
                "\u201D"
              ] }),
              m.voice_filename && /* @__PURE__ */ jsx17(
                "audio",
                {
                  controls: true,
                  preload: "metadata",
                  src: `/apps/somatic/api/voice/${m.voice_filename}`,
                  style: { width: "100%", minHeight: 48 }
                }
              ),
              m.transcript && /* @__PURE__ */ jsxs17("div", { style: { fontSize: 11, color: "var(--s-ink)", lineHeight: 1.45 }, children: [
                /* @__PURE__ */ jsx17("strong", { children: "Voice Transcript:" }),
                " ",
                m.transcript
              ] }),
              m.note && /* @__PURE__ */ jsx17("div", { style: { fontSize: 11, color: "var(--s-muted)", lineHeight: 1.45 }, children: m.note })
            ]
          },
          m.id
        )) })
      ] })
    ] })
  ] });
}

// src/components/ToastBanner.tsx
import { jsx as jsx18, jsxs as jsxs18 } from "react/jsx-runtime";
function ToastBanner({ notice, onUndo, onDismiss }) {
  if (!notice) return null;
  return /* @__PURE__ */ jsxs18(
    "div",
    {
      role: "status",
      "aria-live": "polite",
      className: `somatic-toast somatic-toast-${notice.tone}`,
      children: [
        /* @__PURE__ */ jsxs18("div", { className: "somatic-toast-copy", children: [
          /* @__PURE__ */ jsxs18("div", { className: "somatic-toast-title", children: [
            /* @__PURE__ */ jsx18(CheckIcon, { size: 15 }),
            /* @__PURE__ */ jsx18("span", { children: notice.title })
          ] }),
          notice.detail && /* @__PURE__ */ jsx18("div", { className: "somatic-toast-detail", children: notice.detail })
        ] }),
        /* @__PURE__ */ jsxs18("div", { className: "somatic-toast-actions", children: [
          notice.undo && /* @__PURE__ */ jsx18(
            "button",
            {
              type: "button",
              className: "somatic-toast-btn",
              onClick: () => onUndo(notice.undo),
              children: notice.undo.label
            }
          ),
          /* @__PURE__ */ jsx18(
            "button",
            {
              type: "button",
              className: "somatic-toast-btn",
              "aria-label": "Dismiss notification",
              onClick: onDismiss,
              children: "Dismiss"
            }
          )
        ] })
      ]
    }
  );
}

// src/syncOutbox.ts
var DB_NAME = "somatic_offline_db";
var DB_VERSION = 1;
var STORE_NAME = "sync_outbox";
var memoryFallback = /* @__PURE__ */ new Map();
var removedInMemory = /* @__PURE__ */ new Set();
var persistedIds = /* @__PURE__ */ new Set();
var lastCreatedMs = 0;
var activeFlushPromise = null;
function openOutboxDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    let blocked = false;
    req.onblocked = () => {
      blocked = true;
      reject(new Error("sync_outbox database upgrade blocked"));
    };
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        const store = db.createObjectStore(STORE_NAME, { keyPath: "mutation_id" });
        store.createIndex("created_at", "created_at", { unique: false });
        store.createIndex("endpoint", "endpoint", { unique: false });
      }
    };
    req.onsuccess = () => {
      if (blocked) req.result.close();
      else resolve(req.result);
    };
    req.onerror = () => reject(req.error ?? new Error("Failed to open sync_outbox IndexedDB"));
  });
}
async function withStore(mode, operation) {
  const db = await openOutboxDb();
  try {
    return await new Promise((resolve, reject) => {
      const transaction = db.transaction(STORE_NAME, mode);
      const request = operation(transaction.objectStore(STORE_NAME));
      transaction.oncomplete = () => resolve(request.result);
      transaction.onabort = () => reject(transaction.error ?? new Error("sync_outbox transaction aborted"));
    });
  } finally {
    db.close();
  }
}
function makeMutationId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `mut_${crypto.randomUUID()}`;
  }
  return `mut_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;
}
function classifySyncError(err) {
  const explicitStatus = err?.status;
  const message = err instanceof Error ? err.message : String(err ?? "");
  const status = typeof explicitStatus === "number" ? explicitStatus : Number(message.match(/\b(?:HTTP(?: error)?|status(?: code)?)\s*[:=]?\s*([1-5]\d{2})(?=\s|[).,:;]|$)/i)?.[1]);
  if (status === 401 || status === 403) return "pause_auth";
  if (typeof navigator !== "undefined" && navigator.onLine === false) return "retry";
  if (status === 400 || status === 404 || status === 422) return "drop";
  return "retry";
}
function isRetryableSyncError(err) {
  return classifySyncError(err) !== "drop";
}
async function saveEntry(entry) {
  removedInMemory.delete(entry.mutation_id);
  try {
    await withStore("readwrite", (store) => store.put(entry));
    persistedIds.add(entry.mutation_id);
    memoryFallback.delete(entry.mutation_id);
  } catch {
    memoryFallback.set(entry.mutation_id, entry);
  }
}
async function enqueueOutboxMutation(endpoint, payload, lastError) {
  const mutationId = typeof payload.mutation_id === "string" && payload.mutation_id.trim() ? payload.mutation_id.trim() : makeMutationId();
  lastCreatedMs = Math.max(Date.now(), lastCreatedMs + 1);
  const entry = {
    mutation_id: mutationId,
    endpoint,
    payload: { ...payload, mutation_id: mutationId },
    created_at: new Date(lastCreatedMs).toISOString(),
    attempts: 1,
    last_error: lastError
  };
  await saveEntry(entry);
  return entry;
}
async function listOutboxMutations() {
  const stored = await withStore("readonly", (store) => store.getAll()).catch(() => []);
  const entries = new Map(stored.map((entry) => [entry.mutation_id, entry]));
  for (const id of entries.keys()) persistedIds.add(id);
  for (const id of removedInMemory) entries.delete(id);
  for (const [id, entry] of memoryFallback) entries.set(id, entry);
  return [...entries.values()].sort((a, b) => a.created_at.localeCompare(b.created_at));
}
async function countOutboxMutations() {
  return (await listOutboxMutations()).length;
}
async function removeOutboxMutation(mutationId) {
  memoryFallback.delete(mutationId);
  try {
    await withStore("readwrite", (store) => store.delete(mutationId));
    persistedIds.delete(mutationId);
    removedInMemory.delete(mutationId);
  } catch {
    if (persistedIds.has(mutationId)) removedInMemory.add(mutationId);
  }
}
async function drainOutbox(sender) {
  const queue = await listOutboxMutations();
  let sent = 0;
  let dropped = 0;
  let lastError = null;
  for (const entry of queue) {
    if (typeof navigator !== "undefined" && navigator.onLine === false) {
      lastError = "Device is offline.";
      break;
    }
    try {
      await sender(entry.endpoint, { ...entry.payload, mutation_id: entry.mutation_id });
    } catch (err) {
      lastError = err instanceof Error ? err.message : String(err ?? "Sync failed");
      const action = classifySyncError(err);
      if (action === "drop") {
        await removeOutboxMutation(entry.mutation_id);
        dropped += 1;
        continue;
      }
      if (action === "retry") {
        await saveEntry({ ...entry, attempts: (entry.attempts ?? 0) + 1, last_error: lastError });
      }
      break;
    }
    await removeOutboxMutation(entry.mutation_id);
    sent += 1;
  }
  return { sent, dropped, remaining: await countOutboxMutations(), lastError };
}
function flushSyncOutbox(sender) {
  activeFlushPromise ?? (activeFlushPromise = drainOutbox(sender).finally(() => {
    activeFlushPromise = null;
  }));
  return activeFlushPromise;
}

// src/App.tsx
import { Fragment as Fragment9, jsx as jsx19, jsxs as jsxs19 } from "react/jsx-runtime";
var API_BASE = "/apps/somatic/api";
var madridCalendar = new Intl.DateTimeFormat("en-CA", {
  timeZone: "Europe/Madrid",
  year: "numeric",
  month: "2-digit",
  day: "2-digit"
});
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
  const [clock, setClock] = useState13(() => /* @__PURE__ */ new Date());
  useEffect8(() => {
    const timer = setInterval(() => setClock(/* @__PURE__ */ new Date()), 3e4);
    return () => clearInterval(timer);
  }, []);
  const todayIso = madridCalendar.format(clock);
  const [selectedDate, setSelectedDate] = useState13(todayIso);
  const activeDate = useRef10(selectedDate);
  const stateRequest = useRef10(0);
  const planRequest = useRef10(0);
  const historyRequest = useRef10(0);
  const activeWeek = useRef10(1);
  const [snapshot, setState] = useState13(null);
  const [planSnapshot, setPlan] = useState13(null);
  const [weekNumber, setWeekNumber] = useState13(1);
  const state = snapshot?.today === selectedDate ? snapshot : null;
  const plan = planSnapshot?.date === selectedDate && planSnapshot.week_number === weekNumber ? planSnapshot : null;
  const [historyError, setHistoryError] = useState13(null);
  const lastToday = useRef10(todayIso);
  const [historyDays, setHistoryDays] = useState13([]);
  const [tab, setTab] = useState13("today");
  const [dark, setDark] = useState13(false);
  const [fabOpen, setFabOpen] = useState13(false);
  const [fabInitialTab, setFabInitialTab] = useState13("manual");
  const [prefillGrams, setPrefillGrams] = useState13();
  const [prefillFoodId, setPrefillFoodId] = useState13(null);
  const [error, setError] = useState13(null);
  const [planError, setPlanError] = useState13(null);
  const [notice, setNotice] = useState13(null);
  const noticeSeq = useRef10(0);
  const showNotice = useCallback((next) => {
    noticeSeq.current += 1;
    setNotice({ ...next, id: noticeSeq.current });
  }, []);
  useEffect8(() => {
    if (!notice) return;
    const ms = notice.undo ? 6500 : 4500;
    const timer = window.setTimeout(() => {
      setNotice((cur) => cur?.id === notice.id ? null : cur);
    }, ms);
    return () => window.clearTimeout(timer);
  }, [notice]);
  const [outboxCount, setOutboxCount] = useState13(0);
  const [syncingOutbox, setSyncingOutbox] = useState13(false);
  const clampDate = useCallback(
    (iso) => {
      if (iso < APP_LAUNCH_DATE) return APP_LAUNCH_DATE;
      if (iso > todayIso) return todayIso;
      return iso;
    },
    [todayIso]
  );
  const selectDate = (date) => {
    const next = clampDate(date);
    if (next === activeDate.current) return;
    activeDate.current = next;
    stateRequest.current += 1;
    planRequest.current += 1;
    setSelectedDate(next);
  };
  useEffect8(() => {
    if (lastToday.current === todayIso || fabOpen) return;
    const previousDay = lastToday.current;
    lastToday.current = todayIso;
    if (activeDate.current === previousDay && tab === "today") {
      activeDate.current = todayIso;
      setSelectedDate(todayIso);
    }
  }, [todayIso, tab, fabOpen]);
  const openQuickSheet = useCallback((initialTab, foodId = null, grams) => {
    setPrefillGrams(grams);
    setFabInitialTab(initialTab);
    setPrefillFoodId(foodId);
    setFabOpen(true);
  }, []);
  const openWeighPlate = useCallback((foodId, grams) => {
    openQuickSheet("manual", foodId, grams);
  }, [openQuickSheet]);
  const refreshHistory = useCallback(async () => {
    const sequence = ++historyRequest.current;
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
      if (sequence === historyRequest.current) {
        setHistoryDays(list);
        setHistoryError(null);
      }
    } catch (err) {
      if (sequence === historyRequest.current) setHistoryError(err instanceof Error ? err.message : "Could not load history");
    }
  }, [api]);
  const refreshPlan = useCallback(
    async (wk, targetDate = activeDate.current) => {
      if (targetDate !== activeDate.current || wk !== activeWeek.current) return;
      const sequence = ++planRequest.current;
      const isCurrent = () => sequence === planRequest.current && targetDate === activeDate.current && wk === activeWeek.current;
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
        if (!isCurrent()) return;
        setPlan(json);
        setPlanError(null);
      } catch (err) {
        if (isCurrent()) setPlanError(err instanceof Error ? err.message : "Could not load meal plan");
      }
    },
    [api]
  );
  const refresh = useCallback(
    async (targetDate = activeDate.current, loadProfileWeek = false) => {
      if (targetDate !== activeDate.current) return;
      const sequence = ++stateRequest.current;
      const previousPlanRequest = planRequest.current;
      const isCurrent = () => sequence === stateRequest.current && targetDate === activeDate.current;
      const url = `${API_BASE}/state?date=${encodeURIComponent(targetDate)}`;
      for (let attempt = 0; isCurrent(); attempt += 1) {
        try {
          let json;
          if (api && typeof api.get === "function") {
            json = await api.get(url);
          } else {
            const res = await fetch(url);
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            json = await res.json();
          }
          if (!isCurrent()) return;
          setState(json);
          setError(null);
          if (loadProfileWeek && previousPlanRequest === planRequest.current) {
            activeWeek.current = json.profile?.protocol_week ?? 1;
            setWeekNumber(activeWeek.current);
          }
          void refreshHistory();
          void refreshPlan(activeWeek.current, targetDate);
          return;
        } catch (err) {
          if (!isCurrent()) return;
          const msg = err instanceof Error ? err.message : "Failed to load SOMATIC state";
          if (attempt >= 5 || !msg.includes("502") && !msg.includes("reachable backend")) {
            setError(msg);
            return;
          }
          setError("Starting SOMATIC backend\u2026");
          await new Promise((resolve) => setTimeout(resolve, 1500));
        }
      }
    },
    [api, refreshHistory, refreshPlan]
  );
  useEffect8(() => {
    void refresh(selectedDate, true);
    return () => {
      stateRequest.current += 1;
      planRequest.current += 1;
      historyRequest.current += 1;
    };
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
          detail = parsed.message || parsed.detail || parsed.error || detail;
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
        showNotice({
          title: "Synced offline entries",
          detail: `${result.sent} pending entr${result.sent === 1 ? "y" : "ies"} saved.`,
          tone: "sage"
        });
        await refresh();
      }
      if (result.lastError) setError(result.dropped ? "An entry could not be saved. " + result.lastError : "Sync is waiting for your gateway. " + result.lastError);
    } finally {
      setSyncingOutbox(false);
    }
  }, [refresh, sendServerPost, showNotice]);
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
  useEffect8(() => {
    if (!outboxCount) return;
    const timer = window.setInterval(() => {
      if (!document.hidden) void flushOutboxQueue();
    }, 3e4);
    return () => window.clearInterval(timer);
  }, [outboxCount, flushOutboxQueue]);
  const postMutation = useCallback(
    async (endpoint, payload) => {
      const mutationId = `mut_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
      const body = {
        ...payload,
        date: payload.date ?? selectedDate,
        mutation_id: mutationId
      };
      const prevStrengthIds = new Set(snapshot?.strength_progress?.today_logs?.map((l) => l.id) ?? []);
      const prevWorkoutIds = new Set(snapshot?.workouts_14d?.map((w) => w.id) ?? []);
      try {
        const json = await sendServerPost(endpoint, body);
        if (json.today === activeDate.current && selectedDate === activeDate.current) {
          stateRequest.current += 1;
          setState(json);
          setError(null);
          void refreshPlan(activeWeek.current, selectedDate);
        }
        const dateLabel = formatDisplayDate(selectedDate);
        if (endpoint === "strength/log") {
          const exName = String(payload.exercise_name || payload.exercise_id || "Exercise");
          const sets = Number(payload.sets_completed ?? 0);
          const reps = Number(payload.reps ?? 0);
          const weight = Number(payload.weight_kg ?? 0);
          const rpe = payload.rpe !== void 0 ? ` \xB7 RPE ${payload.rpe}` : "";
          const unit = payload.is_timed_sec ? "s" : "";
          const weightTxt = weight > 0 ? `${weight} kg` : "BW";
          const isUpdate = Boolean(payload.entry_id);
          const createdLog = !isUpdate ? (json.strength_progress?.today_logs ?? []).find(
            (l) => !prevStrengthIds.has(l.id) && l.exercise_id === payload.exercise_id
          ) ?? (json.strength_progress?.today_logs ?? []).find((l) => l.exercise_id === payload.exercise_id) : void 0;
          showNotice({
            title: isUpdate ? `Updated ${exName}` : `Recorded ${exName}`,
            detail: `${sets}\xD7${reps}${unit} @ ${weightTxt}${rpe} \xB7 ${dateLabel}`,
            tone: "sage",
            undo: createdLog ? { label: "Undo", endpoint: "workout/delete", payload: { id: createdLog.id } } : void 0
          });
        } else if (endpoint === "workout") {
          const exLabel = EXERCISE_CATALOG.find((e) => e.id === payload.exercise_id)?.name ?? String(payload.modality || "Activity").replaceAll("_", " ");
          const dur = Number(payload.duration_min ?? 0);
          const createdWorkout = (json.workouts_14d ?? []).find((w) => !prevWorkoutIds.has(w.id));
          showNotice({
            title: `Recorded ${exLabel}`,
            detail: `${dur > 0 ? `${dur} min \xB7 ` : ""}${dateLabel}`,
            tone: "sage",
            undo: createdWorkout ? { label: "Undo", endpoint: "workout/delete", payload: { id: createdWorkout.id } } : void 0
          });
        } else if (endpoint.endsWith("/delete")) {
          showNotice({ title: "Entry removed", detail: dateLabel, tone: "amber" });
        } else if (endpoint === "habits") {
          let title = "Routine updated";
          if ("morning_stretch_done" in payload || "stretch_steps" in payload) {
            if (payload.morning_stretch_done) {
              title = "Morning stretch completed (12/12)";
            } else if (Array.isArray(payload.stretch_steps) && payload.stretch_steps.length > 0) {
              title = `Stretch progress saved (${payload.stretch_steps.length}/12)`;
            } else {
              title = "Morning stretch cleared";
            }
          } else if ("tva_vacuums_done" in payload) {
            title = payload.tva_vacuums_done ? "TVA vacuum recorded" : "TVA vacuum cleared";
          } else if ("steps_count" in payload) {
            title = `Steps updated (${Number(payload.steps_count).toLocaleString()})`;
          } else if ("commute_to_work" in payload || "commute_to_home" in payload) {
            title = "Commute leg updated";
          } else if ("day_mode" in payload) {
            title = `Day mode set to ${String(payload.day_mode).replaceAll("_", " ")}`;
          }
          showNotice({ title, detail: dateLabel, tone: "sage" });
        } else {
          const messages = {
            food: "Meal saved",
            measurements: "Measurements saved",
            mood: "Check-in saved",
            water: "Drink saved",
            "labels/save": "Food label saved",
            "labels/upload": "Photo saved for review"
          };
          showNotice({ title: messages[endpoint] ?? "Changes saved", detail: dateLabel, tone: "sage" });
        }
        void refreshHistory();
      } catch (err) {
        if (isRetryableSyncError(err)) {
          await enqueueOutboxMutation(endpoint, body);
          const pending = await countOutboxMutations();
          setOutboxCount(pending);
          showNotice({
            title: "Saved offline \u2014 waiting to sync",
            detail: "Keep this page open until your gateway reconnects.",
            tone: "amber"
          });
          return;
        }
        setError(err instanceof Error ? err.message : "Request failed");
        throw err;
      }
    },
    [refreshHistory, refreshPlan, selectedDate, sendServerPost, showNotice, snapshot]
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
        if (json.state?.today === activeDate.current && selectedDate === activeDate.current) {
          stateRequest.current += 1;
          setState(json.state);
          setError(null);
        }
        if (json.plan?.date === activeDate.current && json.plan.week_number === activeWeek.current) {
          planRequest.current += 1;
          setPlan(json.plan);
          setPlanError(null);
        }
        if (endpoint === "plan/log-meal") showNotice({ title: "Meal saved", detail: formatDisplayDate(selectedDate), tone: "sage" });
        if (Array.isArray(json.shortfalls) && json.shortfalls.length > 0) {
          const names = json.shortfalls.map((s) => `${s.name || s.food_id || "Item"}${s.shortfall_grams ? ` (-${s.shortfall_grams}g)` : ""}`).slice(0, 3).join(", ");
          showNotice({ title: "Pantry low after logging", detail: names || "Check Food \u2192 Pantry", tone: "amber" });
        }
        refreshHistory();
        return json;
      } catch (err) {
        if (isRetryableSyncError(err)) {
          await enqueueOutboxMutation(endpoint, body);
          const pending = await countOutboxMutations();
          setOutboxCount(pending);
          showNotice({
            title: "Saved offline \u2014 waiting to sync",
            detail: "Keep this page open until your gateway reconnects.",
            tone: "amber"
          });
          return { queued: true, outbox_count: pending };
        }
        setError(err instanceof Error ? err.message : "Request failed");
        throw err;
      }
    },
    [refreshHistory, selectedDate, sendServerPost, showNotice, weekNumber]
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
      activeWeek.current = wk;
      planRequest.current += 1;
      setWeekNumber(wk);
      try {
        await postMutation("profile", { protocol_week: wk });
      } catch {
      }
      await refreshPlan(wk, selectedDate);
    },
    [postMutation, refreshPlan, selectedDate]
  );
  const themeVars = getSomaticThemeVars(dark);
  const latestMeas = state?.measurements[0];
  const habitToday = state?.habits_14d.find((h) => h.date === state.today);
  const waterMl = state ? state.water_today.reduce((sum, w) => sum + w.amount_ml, 0) : 0;
  const kcalToday = state ? state.food_today.reduce((sum, f) => sum + f.total_kcal, 0) : 0;
  const proteinToday = state ? state.food_today.reduce((sum, f) => sum + f.total_protein_g, 0) : 0;
  const navItems = [
    { id: "today", label: "Diary", Icon: CalendarIcon },
    { id: "plan", label: "Food", Icon: PlanNavIcon },
    { id: "train", label: "Activity", Icon: TrainNavIcon },
    { id: "signals", label: "Progress", Icon: SignalsNavIcon },
    { id: "mind", label: "Mind", Icon: MindNavIcon }
  ];
  const pageTop = useRef10(null);
  function navigate(next) {
    setTab(next);
    pageTop.current?.scrollIntoView?.({ block: "start" });
  }
  const sectionName = tab === "body" ? "Body map" : navItems.find((item) => item.id === tab)?.label;
  const workoutsToday = state ? state.workouts_14d.filter((w) => w.date === state.today) : [];
  const selectedIsoDow = (() => {
    const d = /* @__PURE__ */ new Date(`${selectedDate}T12:00:00`);
    return Number.isNaN(d.getTime()) ? 1 : (d.getDay() + 6) % 7 + 1;
  })();
  const plannedMealsToday = plan?.days?.find((d) => d.day_of_week === selectedIsoDow)?.meals ?? [];
  const nextUnloggedMeal = plannedMealsToday.find((m) => !m.logged_today);
  const canStepBack = selectedDate > APP_LAUNCH_DATE;
  const canStepForward = selectedDate < todayIso;
  return /* @__PURE__ */ jsx19(SomaticThemeContext.Provider, { value: dark, children: /* @__PURE__ */ jsxs19("div", { style: themeVars, className: "somatic-root", children: [
    /* @__PURE__ */ jsx19("style", { children: SOMATIC_CSS }),
    /* @__PURE__ */ jsxs19("div", { className: "somatic-container", children: [
      /* @__PURE__ */ jsxs19("header", { ref: pageTop, className: "somatic-header", children: [
        /* @__PURE__ */ jsxs19("div", { className: "somatic-brand", children: [
          /* @__PURE__ */ jsx19(BodyNavIcon, { size: 20 }),
          " Somatic"
        ] }),
        /* @__PURE__ */ jsx19("nav", { "aria-label": "Somatic sections", className: "somatic-desktop-nav", children: navItems.map(({ id, label, Icon }) => /* @__PURE__ */ jsxs19(
          "button",
          {
            type: "button",
            className: "somatic-chip",
            "aria-current": tab === id || id === "signals" && tab === "body" ? "page" : void 0,
            onClick: () => navigate(id),
            children: [
              /* @__PURE__ */ jsx19(Icon, { size: 15 }),
              label
            ]
          },
          id
        )) }),
        /* @__PURE__ */ jsx19("button", { type: "button", className: "somatic-icon-btn", onClick: () => setDark(!dark), "aria-label": "Switch color theme", children: dark ? /* @__PURE__ */ jsx19(SunThemeIcon, { size: 17 }) : /* @__PURE__ */ jsx19(MoonThemeIcon, { size: 17 }) })
      ] }),
      /* @__PURE__ */ jsxs19("div", { className: "somatic-page-heading", children: [
        /* @__PURE__ */ jsx19("h1", { children: tab === "today" ? selectedDate === todayIso ? "Today" : "Day diary" : sectionName }),
        /* @__PURE__ */ jsxs19("div", { className: "somatic-day-picker", children: [
          /* @__PURE__ */ jsx19("button", { type: "button", "aria-label": "Previous day", disabled: !canStepBack, onClick: () => selectDate(shiftIsoDate(selectedDate, -1)), children: /* @__PURE__ */ jsx19(ChevronLeftIcon, { size: 15 }) }),
          /* @__PURE__ */ jsx19("span", { children: formatDisplayDate(selectedDate) }),
          /* @__PURE__ */ jsx19("button", { type: "button", "aria-label": "Next day", disabled: !canStepForward, onClick: () => selectDate(shiftIsoDate(selectedDate, 1)), children: /* @__PURE__ */ jsx19(ChevronRightIcon, { size: 15 }) })
        ] }),
        selectedDate !== todayIso && /* @__PURE__ */ jsx19("button", { className: "somatic-chip", onClick: () => selectDate(todayIso), children: "Back to today" })
      ] }),
      !state && !error && /* @__PURE__ */ jsx19("p", { role: "status", children: "Loading your diary\u2026" }),
      error && /* @__PURE__ */ jsxs19("div", { role: "alert", className: "somatic-banner-rust", children: [
        error,
        " ",
        /* @__PURE__ */ jsx19("button", { className: "somatic-chip", onClick: () => void refresh(), children: "Retry" })
      ] }),
      planError && /* @__PURE__ */ jsxs19("div", { role: "alert", className: "somatic-banner-amber", children: [
        "Meal plan unavailable. ",
        /* @__PURE__ */ jsx19("button", { className: "somatic-chip", onClick: () => void refreshPlan(weekNumber), children: "Retry plan" })
      ] }),
      historyError && /* @__PURE__ */ jsxs19("div", { role: "alert", className: "somatic-banner-amber", children: [
        "History unavailable. ",
        /* @__PURE__ */ jsx19("button", { className: "somatic-chip", onClick: () => void refreshHistory(), children: "Retry history" })
      ] }),
      outboxCount > 0 && /* @__PURE__ */ jsxs19("div", { className: "somatic-banner-amber", style: { marginBottom: 12, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }, children: [
        /* @__PURE__ */ jsxs19("span", { className: "somatic-mono", style: { fontSize: 11 }, children: [
          outboxCount,
          " ",
          outboxCount === 1 ? "entry" : "entries",
          " waiting to sync."
        ] }),
        /* @__PURE__ */ jsx19(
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
      state && /* @__PURE__ */ jsxs19(Fragment9, { children: [
        tab === "today" && /* @__PURE__ */ jsxs19("main", { className: "somatic-diary somatic-enter", children: [
          /* @__PURE__ */ jsxs19("section", { className: "somatic-intake", children: [
            /* @__PURE__ */ jsxs19("div", { className: "somatic-intake-head", children: [
              /* @__PURE__ */ jsx19("h2", { children: "Daily intake" }),
              /* @__PURE__ */ jsx19("button", { onClick: () => navigate("signals"), children: "View progress \u2192" })
            ] }),
            /* @__PURE__ */ jsxs19("div", { className: "somatic-energy", children: [
              /* @__PURE__ */ jsx19("strong", { children: Math.round(kcalToday).toLocaleString() }),
              /* @__PURE__ */ jsxs19("span", { children: [
                " / ",
                state.diagnostics.targets.kcal.toLocaleString(),
                " kcal"
              ] })
            ] }),
            /* @__PURE__ */ jsx19("progress", { "aria-label": "Calories logged", value: kcalToday, max: state.diagnostics.targets.kcal }),
            /* @__PURE__ */ jsxs19("div", { className: "somatic-stat-row", children: [
              /* @__PURE__ */ jsxs19("div", { children: [
                /* @__PURE__ */ jsx19("span", { children: "Protein" }),
                /* @__PURE__ */ jsxs19("strong", { children: [
                  Math.round(proteinToday),
                  " g"
                ] })
              ] }),
              /* @__PURE__ */ jsxs19("div", { children: [
                /* @__PURE__ */ jsx19("span", { children: "Water" }),
                /* @__PURE__ */ jsxs19("strong", { children: [
                  Number((waterMl / 1e3).toFixed(2)),
                  " L"
                ] })
              ] }),
              /* @__PURE__ */ jsxs19("div", { children: [
                /* @__PURE__ */ jsx19("span", { children: "Activity" }),
                /* @__PURE__ */ jsxs19("strong", { children: [
                  workoutsToday.reduce((n, w) => n + w.duration_min, 0),
                  " min"
                ] })
              ] })
            ] })
          ] }),
          /* @__PURE__ */ jsxs19("section", { className: "somatic-action-section", children: [
            /* @__PURE__ */ jsx19("h2", { children: "Add to your diary" }),
            /* @__PURE__ */ jsxs19("div", { className: "somatic-action-grid", children: [
              /* @__PURE__ */ jsxs19("button", { onClick: () => openQuickSheet("manual"), children: [
                /* @__PURE__ */ jsx19(PlateMealIcon, { size: 22 }),
                "Log food"
              ] }),
              /* @__PURE__ */ jsxs19("button", { onClick: () => openQuickSheet("photo"), children: [
                /* @__PURE__ */ jsx19(CameraUploadIcon, { size: 22 }),
                "Meal photo"
              ] }),
              /* @__PURE__ */ jsxs19("button", { onClick: () => navigate("train"), children: [
                /* @__PURE__ */ jsx19(TrainNavIcon, { size: 22 }),
                "Log activity"
              ] }),
              /* @__PURE__ */ jsxs19("button", { onClick: () => openQuickSheet("water"), children: [
                /* @__PURE__ */ jsx19(WaterDropIcon, { size: 22 }),
                "Log water"
              ] })
            ] })
          ] }),
          nextUnloggedMeal && /* @__PURE__ */ jsxs19("button", { className: "somatic-next-meal", onClick: () => openQuickSheet("blueprint"), children: [
            /* @__PURE__ */ jsx19(CalendarIcon, { size: 20 }),
            /* @__PURE__ */ jsxs19("span", { children: [
              /* @__PURE__ */ jsxs19("small", { children: [
                "Next planned meal \xB7 ",
                nextUnloggedMeal.meal_slot.replaceAll("_", " ")
              ] }),
              /* @__PURE__ */ jsx19("strong", { children: nextUnloggedMeal.title })
            ] }),
            /* @__PURE__ */ jsx19(ChevronRightIcon, { size: 18 })
          ] }),
          /* @__PURE__ */ jsx19(DayJournal, { state, onRemove: (endpoint, id) => postMutation(endpoint, { id }) }),
          /* @__PURE__ */ jsxs19("button", { className: "somatic-btn", onClick: () => navigate("body"), children: [
            /* @__PURE__ */ jsx19(BodyNavIcon, { size: 18 }),
            " Explore body map"
          ] })
        ] }),
        tab === "body" && /* @__PURE__ */ jsxs19("section", { className: "somatic-card somatic-map-panel somatic-enter", children: [
          /* @__PURE__ */ jsx19("button", { className: "somatic-chip", onClick: () => navigate("signals"), children: "\u2190 Progress" }),
          /* @__PURE__ */ jsx19("h2", { className: "somatic-serif", children: workoutsToday.length ? "Activity on this day" : "Training history" }),
          /* @__PURE__ */ jsx19("p", { children: workoutsToday.length ? "Green highlights show the muscles in your logged sessions. Rotate the figure and tap a muscle for its history." : "No sessions logged for this day. Tap a muscle to see whether you trained it this week." }),
          /* @__PURE__ */ jsx19("button", { className: "somatic-btn", onClick: () => navigate("train"), children: "Log an activity" }),
          /* @__PURE__ */ jsxs19("p", { className: "somatic-help", children: [
            latestMeas ? "Measurement from " + formatDisplayDate(latestMeas.date) : "Showing your profile baseline",
            " \xB7 illustrative body map"
          ] }),
          /* @__PURE__ */ jsx19(
            SomaticFigureSvg,
            {
              weightKg: latestMeas?.weight_kg ?? state.profile.baseline_weight_kg,
              waistCm: latestMeas?.waist_cm ?? state.profile.baseline_waist_cm,
              heightCm: state.profile.height_cm,
              neckCm: latestMeas?.neck_cm ?? 41,
              goalWaistCm: state.profile.goal_waist_cm,
              targetWeightKg: (state.profile.target_weight_min_kg + state.profile.target_weight_max_kg) / 2,
              chestCm: latestMeas?.chest_cm ?? 110,
              hipCm: latestMeas?.hip_cm ?? 106,
              navyBfPct: latestMeas?.navy_bf_pct ?? 24.4,
              dark,
              muscleStatus: state.diagnostics.muscle_activation_map ?? {},
              alerts: {
                brainProcessingDeficit: false,
                hydrationPct: state.diagnostics.hydration_pct ?? 0,
                hydrationCritical: false,
                sedentaryStagnation: false,
                stiffnessRisk: false
              }
            }
          )
        ] }),
        tab === "plan" && /* @__PURE__ */ jsxs19(Fragment9, { children: [
          /* @__PURE__ */ jsxs19("div", { className: "somatic-section-actions", children: [
            /* @__PURE__ */ jsx19("button", { className: "somatic-btn-primary", onClick: () => openQuickSheet("manual"), children: "Log food" }),
            /* @__PURE__ */ jsxs19("button", { className: "somatic-btn", onClick: () => openQuickSheet("photo"), children: [
              /* @__PURE__ */ jsx19(CameraUploadIcon, { size: 17 }),
              " Meal photo"
            ] })
          ] }),
          /* @__PURE__ */ jsx19(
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
          )
        ] }),
        tab === "train" && /* @__PURE__ */ jsx19(
          TrainView,
          {
            state,
            onLogWorkout: (p) => postMutation("workout", p),
            onLogStrength: (p) => postMutation("strength/log", p),
            onToggleHabit: (p) => postMutation("habits", p),
            onDeleteWorkout: (id) => postMutation("workout/delete", { id })
          },
          state.today
        ),
        tab === "signals" && /* @__PURE__ */ jsxs19(Fragment9, { children: [
          /* @__PURE__ */ jsxs19("button", { className: "somatic-next-meal", onClick: () => navigate("body"), children: [
            /* @__PURE__ */ jsx19(BodyNavIcon, { size: 22 }),
            /* @__PURE__ */ jsxs19("span", { children: [
              /* @__PURE__ */ jsx19("strong", { children: "Body map" }),
              /* @__PURE__ */ jsx19("small", { children: "Measurements and muscles trained" })
            ] }),
            /* @__PURE__ */ jsx19(ChevronRightIcon, { size: 18 })
          ] }),
          /* @__PURE__ */ jsx19(
            SignalsView,
            {
              state,
              historyDays,
              onSelectDate: (iso) => {
                selectDate(iso);
                navigate("today");
              },
              onToggleHabit: (p) => postMutation("habits", p),
              onLogMeasurement: (p) => postMutation("measurements", p),
              onLogLab: (p) => postMutation("labs", p),
              onOpenWeighPlate: openWeighPlate
            }
          )
        ] }),
        tab === "mind" && /* @__PURE__ */ jsx19(
          MindView,
          {
            state,
            onLogMood: (p) => postMutation("mood", p),
            onDeleteMood: (id) => postMutation("mood/delete", { id })
          }
        )
      ] })
    ] }),
    /* @__PURE__ */ jsx19("nav", { className: "somatic-mobile-bar", "aria-label": "Somatic sections", children: /* @__PURE__ */ jsx19("div", { className: "somatic-mobile-bar-inner", children: navItems.map(({ id, label, Icon }) => {
      const active = tab === id || id === "signals" && tab === "body";
      return /* @__PURE__ */ jsxs19(
        "button",
        {
          type: "button",
          "aria-current": active ? "page" : void 0,
          onClick: () => navigate(id),
          className: `somatic-nav-item ${active ? "somatic-nav-item-active" : ""}`,
          children: [
            /* @__PURE__ */ jsx19(Icon, { size: 20 }),
            label
          ]
        },
        id
      );
    }) }) }),
    /* @__PURE__ */ jsx19(
      ToastBanner,
      {
        notice,
        onUndo: (undoAction) => {
          setNotice(null);
          void postMutation(undoAction.endpoint, undoAction.payload).catch(() => {
          });
        },
        onDismiss: () => setNotice(null)
      }
    ),
    fabOpen && state && /* @__PURE__ */ jsx19(
      CameraQuickSheet,
      {
        open: fabOpen,
        initialFoodId: prefillFoodId,
        initialGrams: prefillGrams,
        initialTab: fabInitialTab,
        plannedMealsToday,
        customFoods: state.food_catalog ?? state.custom_foods,
        onLogPlannedMeal: async (mealEntryId) => {
          const result = await postPlanAction("plan/log-meal", { meal_entry_id: mealEntryId });
          return { foodLogId: typeof result.food_log_id === "string" && !result.already_logged ? result.food_log_id : void 0 };
        },
        onClose: () => {
          setFabOpen(false);
          setPrefillFoodId(null);
        },
        onLogWater: (ml, beverageType) => postMutation("water", { amount_ml: ml, beverage_type: beverageType }),
        onLogFood: (payload) => postMutation("food", payload),
        onUploadLabel: (payload) => postMutation("labels/upload", payload),
        onUndoPlannedMeal: (id) => postMutation("food/delete", { id }),
        onSaveLabel: (payload) => postMutation("labels/save", payload),
        onAnalyzeVision: analyzeVision
      },
      selectedDate
    )
  ] }) });
}
export {
  App as default
};
