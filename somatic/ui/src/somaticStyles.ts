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
  width: 36px;
  height: 36px;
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
  min-height: 32px;
  padding: 4px 10px;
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
  width: 100vw;
  height: 100dvh;
  min-height: 100svh;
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
`
