export const SOMATIC_CSS = `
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
`
