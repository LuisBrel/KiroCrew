import React, { useCallback, useEffect, useState } from 'react'

const agents = [
  { id: 'xai-grok-voice-think-fast-2', provider: 'grok', label: 'Direct xAI · Grok Voice Think Fast 2.0', model: 'grok-voice-think-fast-2.0', mode: 'realtime speech-to-speech', realtime: true, toolCalling: 'proposal-only; host approval required', billing: { unit: 'audio_minute', rateUsd: 0.08 }, status: 'current', notes: 'xAI realtime voice proposals never execute directly.' },
  { id: 'xai-grok-voice-think-fast-1', provider: 'grok', label: 'Direct xAI · Grok Voice Think Fast 1.0 (deprecated)', model: 'grok-voice-think-fast-1.0', mode: 'realtime speech-to-speech', realtime: true, toolCalling: 'legacy voice tools', billing: { unit: 'audio_minute', rateUsd: 0.05 }, status: 'deprecated', notes: 'Shown for compatibility only; do not use as the default.' },
  { id: 'openrouter-grok-voice-pipeline', provider: 'openrouter', label: 'OpenRouter · Grok voice pipeline', model: 'x-ai/grok-4.6', components: { stt: 'x-ai/grok-stt-1.0', agent: 'x-ai/grok-4.6', tts: 'x-ai/grok-voice-tts-1.0' }, mode: 'committed turn: STT → agent → TTS', realtime: 'committed-turn', toolCalling: 'disabled in V1', billing: { unit: 'mixed', sttUsdPerHour: 0.1, ttsUsdPerMillionChars: 15 }, status: 'composed', notes: 'OpenRouter does not expose Think Fast 2.0 as one S2S model.' },
  { id: 'openrouter-gpt-audio-mini', provider: 'openrouter', label: 'OpenRouter · GPT Audio Mini', model: 'openai/gpt-audio-mini', mode: 'realtime speech-to-speech', realtime: true, toolCalling: 'native function calling', billing: { unit: 'audio_tokens', textInputUsdPerMillion: 0.6, textOutputUsdPerMillion: 2.4, audioInputUsdPerMillion: 0.6, audioOutputUsdPerMillion: 2.4 }, status: 'catalog-only', notes: 'Catalog entry only: no accepted socket transport exists.' },
]

const config = {
  schemaVersion: 1,
  caps: { voiceMinutesPerDay: 30, agentMinutesPerDay: 120, maxTurnMinutes: 20, maxTotalMinutesPerDay: 150, cloudUsdPerDay: 5, maxToolCallsPerTurn: 12, requireAuthoritativeCloudUsage: true },
  voice: { defaultAgentId: 'xai-grok-voice-think-fast-2', roleAgents: { voice_command: 'xai-grok-voice-think-fast-2', task_summary: 'xai-grok-voice-think-fast-2', planning: 'xai-grok-voice-think-fast-2', background_monitor: 'xai-grok-voice-think-fast-2' }, outputTarget: 'computer', proactiveAnnouncements: true, quietHoursStart: '22:00', quietHoursEnd: '07:00' },
  integration: { agenticVoiceControlUrl: 'http://127.0.0.1:8890', trustedTailnetHost: '' },
}

const slots = [
  { key: 'voice-coordinator', title: 'Voice coordinator', running: false },
  { key: 'research-task', title: 'Research task', running: true },
]

const previewApi = {
  get: async (rawPath) => {
    // The page calls its own routes under /apps/agentic-voice-crew-bridge/api/...; host routes are bare.
    const path = rawPath.replace(/^\/apps\/agentic-voice-crew-bridge/, '')
    if (path === '/api/config') return { config }
    if (path === '/api/chat/slots') return slots
    if (path === '/api/status') return { state: 'preview', gateway: 'fixture' }
    if (path === '/api/usage') return { source: 'app-admission-ledger', admitted: { voiceMinutes: 4.2, agentMinutes: 11.8, totalMinutes: 16, toolCalls: 2 }, providerTokens: null, cloudUsd: null }
    if (path === '/api/voice-agents') return { profiles: agents }
    if (path === '/api/voice/health') return { connected: false, reason: 'standalone preview has no control-plane token' }
    if (path === '/api/voice/control') return { connected: false, reason: 'standalone preview uses fixture data' }
    if (path.startsWith('/api/voice/runtime-health')) return { available: true, state: 'ready', effectiveBackend: 'xai-grok-voice-think-fast-2.0' }
    return {}
  },
  put: async (_path, body) => ({ config: body, ok: true }),
  post: async (_path) => ({ allowed: true, reservationId: 'preview-reservation', usage: { voiceMinutes: 5.2 } }),
  patch: async () => ({}),
  del: async () => ({}),
}

export function useAppApi() { return previewApi }

export function useAppEvents() {}
export function useNavBadge() { return useCallback(() => {}, []) }
export function useNavigate() { return () => {} }

const el = React.createElement
export function PageHeader({ title, subtitle, actions }) {
  return el('div', { className: 'flex flex-wrap items-end justify-between gap-x-4 gap-y-2 px-4 md:px-6 pt-2 pb-3' },
    el('div', { className: 'min-w-0' },
      el('div', { className: 'text-2xl font-bold tracking-tight text-text-strong' }, title),
      subtitle && el('div', { className: 'mt-1 text-sm text-muted' }, subtitle)),
    actions && el('div', { className: 'flex flex-wrap items-center justify-end gap-2.5' }, actions))
}

export function Card({ children, className = '', ...props }) {
  return el('section', { className: 'card-glow mb-4 rounded-lg border border-border bg-card px-2 py-5 shadow-sm md:px-5 ' + className, ...props }, children)
}

export function CardTitle({ children, className = '', ...props }) {
  return el('h3', { className: 'mb-3.5 flex items-center gap-2 text-sm font-semibold tracking-tight text-text-strong ' + className, ...props }, children)
}

export function Badge({ children, variant = 'muted', className = '', ...props }) {
  const variants = {
    ok: 'bg-ok-subtle text-ok',
    err: 'bg-danger-subtle text-danger',
    warn: 'bg-warn-subtle text-warn',
    muted: 'bg-bg-hover text-muted',
  }
  return el('span', { className: 'inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2 py-[2px] font-mono text-[13px] font-medium ' + (variants[variant] || variants.muted) + ' ' + className, ...props }, children)
}

export function Btn({ children, primary, danger, className = '', ...props }) {
  const tone = primary
    ? 'border-accent bg-accent text-accent-fg hover:bg-accent-hover'
    : danger
      ? 'border-border bg-transparent text-danger hover:border-danger hover:bg-danger-subtle'
      : 'border-border bg-transparent text-text hover:border-border-strong hover:bg-bg-hover'
  return el('button', { className: 'inline-flex cursor-pointer items-center gap-1.5 rounded-md border px-2.5 py-1 text-[13px] font-medium transition-all disabled:cursor-not-allowed disabled:opacity-30 ' + tone + ' ' + className, ...props }, children)
}

export function Input({ className = '', ...props }) {
  return el('input', { className: 'focus-ring min-w-0 flex-1 rounded-md border border-border bg-bg-elevated px-3 py-2 text-sm text-text outline-none ' + className, ...props })
}

export function StatCard({ label, value, accent }) {
  return el('div', { className: 'stat-accent relative overflow-hidden rounded-md border border-border bg-card px-4 py-3.5 shadow-sm' },
    el('div', { className: 'flex items-center gap-1 text-[13px] font-medium uppercase tracking-[.04em] text-muted' }, label),
    el('div', { className: 'mt-1.5 text-2xl font-bold leading-none tracking-tight ' + (accent ? 'text-accent' : '') }, value ?? '—'))
}

export function Toggle({ checked, onChange, disabled, label }) {
  return el('div', {
    role: 'switch',
    'aria-checked': checked,
    'aria-disabled': disabled || undefined,
    'aria-label': label,
    tabIndex: disabled ? -1 : 0,
    onClick: () => !disabled && onChange(!checked),
    onKeyDown: (event) => {
      if (!disabled && (event.key === ' ' || event.key === 'Enter')) {
        event.preventDefault()
        onChange(!checked)
      }
    },
    className: 'relative h-5 w-9 shrink-0 cursor-pointer rounded-full transition-colors ' + (checked ? 'bg-accent' : 'bg-border') + (disabled ? ' cursor-not-allowed opacity-40' : ''),
  }, el('div', { className: 'absolute top-0.5 h-4 w-4 rounded-full bg-white shadow transition-transform ' + (checked ? 'translate-x-[18px]' : 'translate-x-0.5') }))
}

export function SegmentedControl({ segments, value, onChange }) {
  return el('div', { className: 'inline-flex gap-0.5 rounded-lg border border-border bg-bg-elevated p-0.5' },
    segments.map((segment) => {
      const active = segment.key === value
      return el('button', {
        key: segment.key,
        type: 'button',
        disabled: segment.disabled,
        onClick: () => !segment.disabled && onChange(segment.key),
        className: 'flex cursor-pointer items-center gap-1.5 rounded-md border-none px-2.5 py-1.5 text-[12px] font-medium transition-colors ' + (active ? 'bg-card text-accent shadow-sm' : 'bg-transparent text-muted hover:bg-bg-hover hover:text-text'),
      }, segment.label, (segment.count ?? 0) > 0 && el('span', { className: 'font-mono text-[10px] opacity-70' }, segment.count))
    }))
}

export function EmptyState({ icon, title, subtitle }) {
  return el('div', { className: 'flex flex-col items-center justify-center gap-2 py-12' },
    el('div', { className: 'select-none text-[40px] opacity-[.12]' }, icon),
    el('div', { className: 'text-sm font-medium text-muted' }, title),
    subtitle && el('div', { className: 'max-w-[320px] text-center text-[13px] text-muted opacity-60' }, subtitle))
}
