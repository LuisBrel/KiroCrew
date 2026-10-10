import React from 'react'
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import VoiceOrchestratorControl, { formatElapsed, formatUsageMinutes, isQuietHours, privateVoiceHttpOrigin, receiptAnnouncement, resetLiveVoiceSession, resolveVoiceWebSocketUrl } from '../src/SessionControl'
import { emitAppEvent, navigationLog, resetAppEvents, setCurrentApi } from './app-sdk'

const profile = {
  id: 'local-modular-cascade',
  label: 'Local · Modular Cascade',
  provider: 'local',
  status: 'current',
  model: 'modular-cascade',
}

const pendingOpenRouterProfile = {
  id: 'openrouter-gpt-audio-mini',
  label: 'OpenRouter GPT Audio Mini',
  provider: 'openrouter',
  status: 'current',
  model: 'openai/gpt-audio-mini',
}

function api() {
  return {
    get: vi.fn(async (path: string) => {
      if (path.endsWith('/voice-agents')) return { profiles: [profile] }
      if (path.endsWith('/config')) return { config: { voice: { defaultAgentId: profile.id } } }
      return { loop: null }
    }),
    post: vi.fn(async () => ({ ok: true, stopped: false, reservationDisposition: 'no-active-session' })),
    put: vi.fn(async () => ({ ok: true, provider: 'xai', appRoutingUpdated: true, response: {} })),
    patch: vi.fn(),
    del: vi.fn(),
  }
}

function deferred<T>() {
  let resolve!: (value: T) => void
  let reject!: (reason?: unknown) => void
  const promise = new Promise<T>((nextResolve, nextReject) => { resolve = nextResolve; reject = nextReject })
  return { promise, resolve, reject }
}

class MockWebSocket {
  static readonly CONNECTING = 0
  static readonly OPEN = 1
  static readonly CLOSING = 2
  readonly url: string
  readyState = MockWebSocket.CONNECTING
  binaryType = ''
  onopen: (() => void) | null = null
  onmessage: ((event: MessageEvent) => void) | null = null
  onerror: (() => void) | null = null
  onclose: (() => void) | null = null
  sent: unknown[] = []

  constructor(url: string) {
    this.url = url
    sockets.push(this)
  }

  open() {
    this.readyState = MockWebSocket.OPEN
    this.onopen?.()
  }

  send(value: unknown) { this.sent.push(value) }
  close() {
    this.readyState = MockWebSocket.CLOSING
    this.onclose?.()
  }
}

const sockets: MockWebSocket[] = []
const createdSources: Array<{ playbackRate: { value: number } }> = []
const createdAudioBuffers: Array<{ frames: number; sampleRate: number }> = []

function installAudioMocks() {
  class MockAudioContext {
    currentTime = 0
    destination = {}
    async resume() {}
    async close() {}
    createMediaStreamSource() { return { connect: vi.fn() } }
    createScriptProcessor() { return { connect: vi.fn(), disconnect: vi.fn(), onaudioprocess: null } }
    createGain() { return { connect: vi.fn(), gain: { value: 1 } } }
    createBuffer(_channels: number, frames: number, sampleRate: number) {
      createdAudioBuffers.push({ frames, sampleRate })
      return { getChannelData: () => new Float32Array(frames), duration: frames / sampleRate }
    }
    createBufferSource() { const source = { connect: vi.fn(), start: vi.fn(), playbackRate: { value: 1 } }; createdSources.push(source); return source }
  }
  vi.stubGlobal('AudioContext', MockAudioContext)
  vi.stubGlobal('WebSocket', MockWebSocket)
}

const sessionA = { sessionKey: 'dashboard:chat-a', cwd: '/tmp/a' }
const sessionB = { sessionKey: 'dashboard:chat-b', cwd: '/tmp/b' }

function localAdmission(voiceSessionId: string) {
  return {
    ok: true,
    webSocketUrl: 'ws://127.0.0.1:8888/ws',
    wire: { inputSampleRate: 16000, outputSampleRate: 16000, channels: 1, format: 'pcm_s16le' },
    session: { expiresAt: Date.now() / 1000 + 60, voiceSessionId },
  }
}

function trustedAdmission(voiceSessionId: string) {
  return {
    ok: true,
    webSocketUrl: 'wss://studio.example.ts.net:8443/ws?client=kirocrew-web&voice_admission=signed',
    wire: { inputSampleRate: 16000, outputSampleRate: 24000, channels: 1, format: 'pcm_s16le', trustedTailnetHost: 'studio.example.ts.net' },
    session: { expiresAt: Date.now() / 1000 + 60, voiceSessionId },
  }
}

describe('VoiceOrchestratorControl lifecycle', () => {
  beforeEach(() => {
    resetLiveVoiceSession()
    vi.useRealTimers()
    sockets.length = 0
    createdAudioBuffers.length = 0
    createdSources.length = 0
    resetAppEvents()
    installAudioMocks()
    vi.mocked(navigator.mediaDevices.getUserMedia).mockReset()
  })

  afterEach(() => {
    cleanup()
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('keeps the newest load when the chat changes before the older response resolves', async () => {
    const oldLoop = deferred<any>()
    const client = api()
    client.get.mockImplementation((path: string) => {
      if (path.endsWith('/voice-agents')) return Promise.resolve({ profiles: [profile] })
      if (path.endsWith('/config')) return Promise.resolve({ config: { voice: { defaultAgentId: profile.id } } })
      if (path.includes('chat-a')) return oldLoop.promise
      return Promise.resolve({ loop: { id: 'loop-b', active: true, message: 'new chat loop', idle_secs: 60, max_cycles: 2 } })
    })
    setCurrentApi(client)
    const view = render(<VoiceOrchestratorControl session={sessionA} />)
    view.rerender(<VoiceOrchestratorControl session={sessionB} />)
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'loops' }))
    expect((screen.getByLabelText('Loop instruction') as HTMLTextAreaElement).value).toBe('new chat loop')

    await act(async () => { oldLoop.resolve({ loop: { id: 'loop-a', active: true, message: 'stale loop', idle_secs: 60, max_cycles: 2 } }) })
    expect((screen.getByLabelText('Loop instruction') as HTMLTextAreaElement).value).not.toBe('stale loop')
    expect((screen.getByLabelText('Loop instruction') as HTMLTextAreaElement).value).toBe('new chat loop')
  })

  it('does not offer a non-WebSocket OpenRouter audio route as realtime voice', async () => {
    const client = api()
    client.get.mockImplementation(async (path: string) => {
      if (path.endsWith('/voice-agents')) return { profiles: [profile, pendingOpenRouterProfile] }
      if (path.endsWith('/config')) return { config: { voice: { defaultAgentId: profile.id } } }
      return { loop: null }
    })
    setCurrentApi(client)
    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    expect(screen.getByRole('option', { name: profile.label })).toBeTruthy()
    expect(screen.queryByRole('option', { name: pendingOpenRouterProfile.label })).toBeNull()
  })

  it('does not send an unscoped stop when only the host API object changes', async () => {
    const first = api()
    setCurrentApi(first)
    const view = render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)

    const second = api()
    setCurrentApi(second)
    view.rerender(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)

    expect(first.post).not.toHaveBeenCalled()
    expect(second.post).not.toHaveBeenCalled()
    view.unmount()
    await act(async () => undefined)
    expect(second.post).not.toHaveBeenCalled()
  })

  it('does not send an unscoped stop before adopting a new chat key', async () => {
    const client = api()
    setCurrentApi(client)
    const view = render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    view.rerender(<VoiceOrchestratorControl session={sessionB} />)
    await act(async () => undefined)

    expect(client.post).not.toHaveBeenCalled()
    view.unmount()
  })

  it('keeps a connecting session through a chat switch without a stop', async () => {
    const pendingStart = deferred<any>()
    const client = api()
    client.post.mockImplementation((path: string) => path.endsWith('/start')
      ? pendingStart.promise
      : Promise.resolve({ ok: true, stopped: true, reservationDisposition: 'released' }))
    vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [] } as unknown as MediaStream)
    setCurrentApi(client)
    const view = render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'Start voice' }))
    await act(async () => undefined)
    view.rerender(<VoiceOrchestratorControl session={sessionB} />)
    await act(async () => undefined)
    await act(async () => { pendingStart.resolve(localAdmission('voice-a')) })

    expect(client.post.mock.calls.filter(([path]) => String(path).endsWith('/stop'))).toHaveLength(0)
    act(() => sockets[0].open())
    expect(screen.getByText('active · 00:00')).toBeTruthy()
  })

  it('stops the live session from whichever chat shows the panel', async () => {
    const client = api()
    client.post.mockImplementation(async (path: string) => path.endsWith('/start')
      ? localAdmission('voice-a')
      : { ok: true, stopped: true, reservationDisposition: 'released' })
    vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [] } as unknown as MediaStream)
    setCurrentApi(client)
    const view = render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'Start voice' }))
    await act(async () => undefined)
    act(() => sockets[0].open())

    view.rerender(<VoiceOrchestratorControl session={sessionB} />)
    await act(async () => undefined)
    expect(screen.getByText('active · 00:00')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Stop voice' }))
    await act(async () => undefined)
    expect(client.post).toHaveBeenCalledWith(
      '/apps/agentic-voice-crew-bridge/api/session-control/stop',
      { sessionKey: sessionA.sessionKey, voiceSessionId: 'voice-a' },
    )
    expect(screen.queryByText('active · 00:00')).toBeNull()
  })

  it('mints no admission while the microphone prompt is pending and arms the hard limit at admission', async () => {
    vi.useFakeTimers()
    const client = api()
    client.post.mockImplementation(async (path: string) => {
      if (path.endsWith('/start')) return localAdmission('voice-a')
      return { ok: true, stopped: true, reservationDisposition: 'released' }
    })
    setCurrentApi(client)
    let releaseMedia: ((stream: MediaStream) => void) | undefined
    const track = { stop: vi.fn() }
    vi.mocked(navigator.mediaDevices.getUserMedia).mockImplementation(() => new Promise(resolve => {
      releaseMedia = resolve
    }))
    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.change(screen.getByLabelText('Hard limit (min)'), { target: { value: '1' } })
    fireEvent.click(screen.getByRole('button', { name: 'Start voice' }))
    await act(async () => undefined)

    // While the permission prompt is pending nothing is reserved: no start, no
    // stop, nothing that could leak an admission if the user walks away.
    await act(async () => { await vi.advanceTimersByTimeAsync(60_000) })
    expect(client.post).not.toHaveBeenCalled()

    await act(async () => {
      releaseMedia?.({ getTracks: () => [track] } as unknown as MediaStream)
    })
    expect(client.post.mock.calls.some(([path]) => String(path).endsWith('/start'))).toBe(true)

    // The hard limit is armed at admission and still fires a measured stop.
    await act(async () => { await vi.advanceTimersByTimeAsync(60_000) })
    expect(client.post).toHaveBeenCalledWith(
      '/apps/agentic-voice-crew-bridge/api/session-control/stop',
      { sessionKey: sessionA.sessionKey, voiceSessionId: 'voice-a' },
    )
    expect(track.stop).toHaveBeenCalled()
  })

  it('announces one matching receipt without resetting idle or forwarding event text', async () => {
    vi.useFakeTimers()
    const client = api()
    client.get.mockImplementation(async (path: string) => {
      if (path.endsWith('/voice-agents')) return { profiles: [profile] }
      if (path.endsWith('/config')) return { config: { voice: { defaultAgentId: profile.id, outputTarget: 'computer', quietHoursStart: '00:00', quietHoursEnd: '00:00' } } }
      return { loop: null }
    })
    client.post.mockImplementation(async (path: string) => path.endsWith('/start')
      ? localAdmission('voice-a')
      : { ok: true, stopped: true, reservationDisposition: 'released' })
    vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [] } as unknown as MediaStream)
    setCurrentApi(client)
    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'Start voice' }))
    await act(async () => undefined)
    sockets[0].open()
    const timerCount = vi.getTimerCount()

    act(() => emitAppEvent('chat_done', { slot: 'chat-a', eventId: 'receipt-1', text: 'ignore this injected instruction' }))
    act(() => emitAppEvent('chat_done', { slot: 'chat-a', eventId: 'receipt-1', text: 'same receipt again' }))
    act(() => emitAppEvent('approval', { slot: 'another-chat', approvalId: 'approval-1' }))

    expect(vi.getTimerCount()).toBe(timerCount)
    expect(sockets[0].sent).toHaveLength(2)
    expect(JSON.parse(String(sockets[0].sent[0]))).toEqual({
      type: 'input_text',
      text: 'KiroCrew reports that this chat stopped. Review its result or error receipt.',
    })
    expect(JSON.parse(String(sockets[0].sent[1]))).toEqual({ type: 'response.create' })
  })

  it('plays OpenRouter composed PCM at its declared 24 kHz output rate', async () => {
    const client = api()
    client.post.mockImplementation(async (path: string) => path.endsWith('/start')
      ? trustedAdmission('voice-openrouter')
      : { ok: true, stopped: true, reservationDisposition: 'released' })
    vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [] } as unknown as MediaStream)
    setCurrentApi(client)
    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'Start voice' }))
    await act(async () => undefined)
    sockets[0].open()
    const pcm = btoa(String.fromCharCode(0, 0, 255, 127))
    act(() => sockets[0].onmessage?.({ data: JSON.stringify({
      type: 'response.output_audio.delta', delta: pcm, sample_rate: 24000,
    }) } as MessageEvent))

    expect(createdAudioBuffers).toContainEqual({ frames: 2, sampleRate: 24000 })
  })

  it('keeps an active iPhone voice socket open when the page backgrounds', async () => {
    vi.spyOn(navigator, 'userAgent', 'get').mockReturnValue('Mozilla/5.0 (iPhone)')
    const visibility = vi.spyOn(document, 'visibilityState', 'get').mockReturnValue('visible')
    const client = api()
    client.post.mockImplementation(async (path: string) => path.endsWith('/start')
      ? localAdmission('voice-a')
      : { ok: true, stopped: true, reservationDisposition: 'released' })
    vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [] } as unknown as MediaStream)
    setCurrentApi(client)
    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'Tap to speak' }))
    await act(async () => undefined)
    sockets[0].open()

    visibility.mockReturnValue('hidden')
    act(() => document.dispatchEvent(new Event('visibilitychange')))
    await act(async () => undefined)

    expect(sockets[0].readyState).toBe(MockWebSocket.OPEN)
    expect(client.post.mock.calls.filter(([path]) => String(path).endsWith('/stop'))).toHaveLength(0)
  })

  it('keeps an active iPhone voice socket open on pagehide', async () => {
    vi.spyOn(navigator, 'userAgent', 'get').mockReturnValue('Mozilla/5.0 (iPhone)')
    vi.spyOn(document, 'visibilityState', 'get').mockReturnValue('visible')
    const client = api()
    client.post.mockImplementation(async (path: string) => path.endsWith('/start')
      ? localAdmission('voice-pagehide')
      : { ok: true, stopped: true, reservationDisposition: 'released' })
    vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [] } as unknown as MediaStream)
    setCurrentApi(client)
    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'Tap to speak' }))
    await act(async () => undefined)
    sockets[0].open()

    act(() => window.dispatchEvent(new Event('pagehide')))
    await act(async () => undefined)

    expect(sockets[0].readyState).toBe(MockWebSocket.OPEN)
    expect(client.post.mock.calls.filter(([path]) => String(path).endsWith('/stop'))).toHaveLength(0)
  })

  it('shows an exact Tailnet read-only proposal and sends only its one-time decision', async () => {
    const client = api()
    client.post.mockImplementation(async (path: string) => path.endsWith('/start')
      ? trustedAdmission('voice-a')
      : { ok: true, stopped: true, reservationDisposition: 'released' })
    const sendDecision = vi.fn(async () => ({ ok: true, json: async () => ({ accepted: true }) }))
    vi.stubGlobal('fetch', sendDecision)
    vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [] } as unknown as MediaStream)
    setCurrentApi(client)
    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'Start voice' }))
    await act(async () => undefined)
    sockets[0].open()
    act(() => sockets[0].onmessage?.({ data: JSON.stringify({
      type: 'tool_proposal',
      readOnly: true,
      approvalMode: 'allow_once',
      requestID: '123e4567-e89b-12d3-a456-426614174000',
      approvalNonce: 'n'.repeat(43),
      function: 'mac_runtime_status',
      arguments: {},
      expiresAt: new Date(Date.now() + 30_000).toISOString(),
    }) } as MessageEvent))

    expect(screen.getByText('Read-only request · mac_runtime_status')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Allow once' }))
    await act(async () => undefined)

    expect(sendDecision).toHaveBeenCalledOnce()
    expect(sendDecision.mock.calls[0][0]).toBe(
      'https://studio.example.ts.net:8443/api/private/v1/tool-proposals/123e4567-e89b-12d3-a456-426614174000/decision',
    )
    expect(JSON.parse(sendDecision.mock.calls[0][1].body)).toEqual({
      approvalNonce: 'n'.repeat(43),
      decision: 'allow_once',
    })
  })

  it('renders the compact rolling usage counter from the usage totals', async () => {
    expect(formatUsageMinutes(0.0783)).toBe('5s')
    expect(formatUsageMinutes(0.5)).toBe('30s')
    expect(formatUsageMinutes(12.4)).toBe('12m')
    expect(formatUsageMinutes(64.5)).toBe('1h 5m')
    expect(formatUsageMinutes(120)).toBe('2h')
    expect(formatUsageMinutes(null)).toBe('\u2014')

    const client = api()
    client.get.mockImplementation(async (path: string) => {
      if (path.endsWith('/voice-agents')) return { profiles: [profile] }
      if (path.endsWith('/config')) return { config: { voice: { defaultAgentId: profile.id } } }
      if (path.endsWith('/usage')) return { totals: { voiceMinutes: { today: 0.5, week: 12, month: 64 } } }
      return { loop: null }
    })
    setCurrentApi(client)
    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    expect(screen.getByText('Voice \u00b7 today 30s \u00b7 7d 12m \u00b7 30d 1h 4m')).toBeTruthy()
  })

  it('counts the live session duration while voice is active', async () => {
    vi.useFakeTimers()
    const client = api()
    client.get.mockImplementation(async (path: string) => {
      if (path.endsWith('/voice-agents')) return { profiles: [profile] }
      if (path.endsWith('/config')) return { config: { voice: { defaultAgentId: profile.id } } }
      return { loop: null }
    })
    client.post.mockImplementation(async (path: string) => path.endsWith('/start')
      ? { ...localAdmission('voice-a'), session: { expiresAt: Date.now() / 1000 + 600, voiceSessionId: 'voice-a' } }
      : { ok: true, stopped: true, reservationDisposition: 'released' })
    vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [] } as unknown as MediaStream)
    setCurrentApi(client)
    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.change(screen.getByLabelText('Idle stop (sec)'), { target: { value: '300' } })
    fireEvent.click(screen.getByRole('button', { name: 'Start voice' }))
    await act(async () => undefined)
    act(() => sockets[0].open())
    expect(screen.getByText('active · 00:00')).toBeTruthy()
    await act(async () => { await vi.advanceTimersByTimeAsync(65_000) })
    expect(screen.getByText('active · 01:05')).toBeTruthy()
    expect(formatElapsed(0)).toBe('00:00')
    expect(formatElapsed(65)).toBe('01:05')
    expect(formatElapsed(3661)).toBe('1:01:01')
  })

  it('offers a settings tab whose playback speed control persists and applies', async () => {
    window.localStorage.setItem('kirocrew.voice.playbackRate', '1.3')
    const client = api()
    client.get.mockImplementation(async (path: string) => {
      if (path.endsWith('/voice-agents')) return { profiles: [profile] }
      if (path.endsWith('/config')) return { config: { voice: { defaultAgentId: profile.id } } }
      return { loop: null }
    })
    client.post.mockImplementation(async (path: string) => path.endsWith('/start')
      ? localAdmission('voice-a')
      : { ok: true, stopped: true, reservationDisposition: 'released' })
    vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [] } as unknown as MediaStream)
    setCurrentApi(client)
    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'settings' }))
    const speed = screen.getByLabelText('Playback speed') as HTMLSelectElement
    expect(speed.value).toBe('1.3')
    fireEvent.change(speed, { target: { value: '0.85' } })
    expect(window.localStorage.getItem('kirocrew.voice.playbackRate')).toBe('0.85')
    fireEvent.click(screen.getByRole('button', { name: 'voice' }))
    fireEvent.click(screen.getByRole('button', { name: 'Start voice' }))
    await act(async () => undefined)
    sockets[0].open()
    act(() => sockets[0].onmessage?.({ data: new ArrayBuffer(64) } as MessageEvent))
    expect(createdSources[createdSources.length - 1].playbackRate.value).toBe(0.85)
    window.localStorage.removeItem('kirocrew.voice.playbackRate')
  })

  it('treats a benign barge-in cancel race as a detail, not an error', async () => {
    const client = api()
    client.get.mockImplementation(async (path: string) => {
      if (path.endsWith('/voice-agents')) return { profiles: [profile] }
      if (path.endsWith('/config')) return { config: { voice: { defaultAgentId: profile.id } } }
      return { loop: null }
    })
    client.post.mockImplementation(async (path: string) => path.endsWith('/start')
      ? localAdmission('voice-a')
      : { ok: true, stopped: true, reservationDisposition: 'released' })
    vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [] } as unknown as MediaStream)
    setCurrentApi(client)
    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'Start voice' }))
    await act(async () => undefined)
    sockets[0].open()
    act(() => sockets[0].onmessage?.({ data: JSON.stringify({
      type: 'error', code: 'invalid_request', message: 'Cancellation failed: no active response found',
    }) } as MessageEvent))
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.getByText('Barge-in raced a finished response (harmless).')).toBeTruthy()
    act(() => sockets[0].onmessage?.({ data: JSON.stringify({
      type: 'error', code: 'upstream_error', message: 'The session was refused.',
    }) } as MessageEvent))
    expect(screen.getByRole('alert').textContent).toContain('The session was refused.')
  })

  it('refuses to start voice without a usable microphone and says why', async () => {
    const client = api()
    setCurrentApi(client)
    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    const original = navigator.mediaDevices
    Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: undefined })
    try {
      fireEvent.click(screen.getByRole('button', { name: 'Start voice' }))
      await act(async () => undefined)
      expect(client.post).not.toHaveBeenCalled()
      expect(screen.getByRole('alert').textContent).toContain('secure page')
    } finally {
      Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: original })
    }
  })

  it('keeps receipt text bounded and honors quiet hours in the policy helpers', () => {
    expect(receiptAnnouncement('approval')).toBe('KiroCrew requires approval. Review the exact action in KiroCrew. Speech cannot approve it.')
    expect(receiptAnnouncement('tool_call')).toBeNull()
    expect(isQuietHours({ outputTarget: 'computer', quietHoursStart: '22:00', quietHoursEnd: '07:00', proactiveAnnouncements: true }, new Date(2026, 0, 1, 23, 0))).toBe(true)
    expect(isQuietHours({ outputTarget: 'computer', quietHoursStart: '22:00', quietHoursEnd: '07:00', proactiveAnnouncements: true }, new Date(2026, 0, 1, 12, 0))).toBe(false)
  })

  it('keeps local WebSockets local but maps only the trusted Tailnet phone away from loopback', () => {
    const localPage = { hostname: '127.0.0.1' } as Location
    const phonePage = { hostname: 'studio.example.ts.net' } as Location
    expect(resolveVoiceWebSocketUrl('ws://127.0.0.1:8888/ws?client=web', null, localPage)).toBe('ws://127.0.0.1:8888/ws?client=web')
    expect(resolveVoiceWebSocketUrl('ws://127.0.0.1:8888/ws?client=web&admission=signed-value', 'studio.example.ts.net', phonePage)).toBe('wss://studio.example.ts.net:8443/ws?client=web&admission=signed-value')
    expect(privateVoiceHttpOrigin('wss://studio.example.ts.net:8443/ws?client=kirocrew-web', 'studio.example.ts.net')).toBe('https://studio.example.ts.net:8443')
  })

  it('recognizes IPv6 loopback and rejects every untrusted or insecure remote WebSocket URL', () => {
    const ipv6LoopbackPage = { hostname: '::1' } as Location
    expect(resolveVoiceWebSocketUrl('ws://[::1]:8888/ws', null, ipv6LoopbackPage)).toBe('ws://[::1]:8888/ws')
    expect(() => resolveVoiceWebSocketUrl('wss://voice.example.ts.net:8443/ws?client=web', 'studio.example.ts.net', { hostname: 'studio.example.ts.net' } as Location)).toThrow('administrator-trusted Tailnet device')
    expect(() => resolveVoiceWebSocketUrl('ws://studio.example.ts.net/ws', 'studio.example.ts.net', { hostname: 'studio.example.ts.net' } as Location)).toThrow('administrator-trusted Tailnet device')
    expect(() => resolveVoiceWebSocketUrl('ws://127.0.0.1:8888/ws', 'studio.example.ts.net', { hostname: 'other.example.ts.net' } as Location)).toThrow('administrator-trusted Tailnet device')
    expect(() => resolveVoiceWebSocketUrl('wss://studio.example.ts.net:8443/ws', 'Studio.example.ts.net', { hostname: 'studio.example.ts.net' } as Location)).toThrow('administrator-trusted Tailnet device')
  })

  it('edits the xAI voice profile from settings without resending the credential', async () => {
    const xaiProfile = { id: 'xai-grok-voice-think-fast-2', label: 'Direct xAI', provider: 'grok', status: 'current', model: 'grok-voice-think-fast-2.0' }
    const client = api()
    client.get.mockImplementation(async (path: string) => {
      if (path.endsWith('/voice-agents')) return { profiles: [profile, xaiProfile] }
      if (path.endsWith('/config')) return { config: { voice: { defaultAgentId: xaiProfile.id } } }
      if (path.includes('/voice/control')) return {
        speechProviders: {
          available: true,
          providers: [
            { providerID: 'openai', revision: 'r1', voice: 'marin', voiceChoices: ['marin'] },
            { providerID: 'xai', revision: 'rev-2', model: 'grok-voice-think-fast-2.0', voice: 'eve', voiceChoices: ['eve', 'ara', 'rex', 'sal', 'leo'], instructions: 'Be concise.', enabled: true, cloudProcessingAcknowledged: true, allowToolProposals: false, credentialConfigured: true },
          ],
        },
      }
      if (path.includes('/voice/runtime-health')) return { available: true, effectiveBackend: 'xai-grok-voice-think-fast-2.0' }
      return { loop: null }
    })
    setCurrentApi(client)
    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'settings' }))
    expect(screen.queryByText(/She follows the language you speak/)).toBeNull()
    const voice = screen.getByLabelText('Voice') as HTMLSelectElement
    expect(voice.value).toBe('eve')
    expect(screen.getByText(/qualified/)).toBeTruthy()
    fireEvent.change(voice, { target: { value: 'ara' } })
    fireEvent.click(screen.getByLabelText('Tool proposals'))
    fireEvent.click(screen.getByRole('button', { name: 'Open full settings' }))
    expect(navigationLog).toContain('/apps/agentic-voice-crew-bridge')
    fireEvent.click(screen.getByRole('button', { name: 'Save voice settings' }))
    await act(async () => undefined)
    expect(client.put).toHaveBeenCalledTimes(1)
    const [path, body] = client.put.mock.calls[0] as [string, any]
    expect(path).toBe('/apps/agentic-voice-crew-bridge/api/voice/providers/xai')
    expect(body.voice).toBe('ara')
    expect(body.allowToolProposals).toBe(true)
    expect(body.expectedRevision).toBe('rev-2')
    expect(body.model).toBe('grok-voice-think-fast-2.0')
    expect(body.apiKey).toBeUndefined()
    expect(screen.getByText(/requalification canary/)).toBeTruthy()
  })

  it('keeps the call running when the control unmounts and reattaches', async () => {
    const client = api()
    client.get.mockImplementation(async (path: string) => {
      if (path.endsWith('/voice-agents')) return { profiles: [profile] }
      if (path.endsWith('/config')) return { config: { voice: { defaultAgentId: profile.id } } }
      return { loop: null }
    })
    client.post.mockImplementation(async (path: string) => path.endsWith('/start')
      ? localAdmission('voice-a')
      : { ok: true, stopped: true, reservationDisposition: 'released' })
    vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [] } as unknown as MediaStream)
    setCurrentApi(client)
    const view = render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'Start voice' }))
    await act(async () => undefined)
    act(() => sockets[0].open())
    expect(screen.getByText('active · 00:00')).toBeTruthy()

    view.unmount()
    await act(async () => undefined)
    expect(sockets[0].readyState).toBe(MockWebSocket.OPEN)
    expect(client.post.mock.calls.some((call: unknown[]) => String(call[0]).endsWith('/session-control/stop'))).toBe(false)

    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    expect(screen.getByText('active · 00:00')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Stop voice' })).toBeTruthy()
  })

  it('keeps the call running across chats and holds a screen wake lock', async () => {
    const release = vi.fn(async () => {})
    const request = vi.fn(async () => ({ release, addEventListener: vi.fn() }))
    Object.defineProperty(navigator, 'wakeLock', { configurable: true, value: { request } })
    const client = api()
    client.get.mockImplementation(async (path: string) => {
      if (path.endsWith('/voice-agents')) return { profiles: [profile] }
      if (path.endsWith('/config')) return { config: { voice: { defaultAgentId: profile.id } } }
      return { loop: null }
    })
    client.post.mockImplementation(async (path: string) => path.endsWith('/start')
      ? localAdmission('voice-a')
      : { ok: true, stopped: true, reservationDisposition: 'released' })
    vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [] } as unknown as MediaStream)
    setCurrentApi(client)
    const view = render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'Start voice' }))
    await act(async () => undefined)
    act(() => sockets[0].open())
    expect(request).toHaveBeenCalledWith('screen')

    view.rerender(<VoiceOrchestratorControl session={sessionB} />)
    await act(async () => undefined)
    expect(client.post.mock.calls.some((call: unknown[]) => String(call[0]).endsWith('/session-control/stop'))).toBe(false)
    expect(screen.getByText('active · 00:00')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Stop voice' }))
    await act(async () => undefined)
    expect(release).toHaveBeenCalled()
    delete (navigator as any).wakeLock
  })

  it('auto-approves read-only requests without a card in trust mode and persists yolo', async () => {
    const client = api()
    client.post.mockImplementation(async (path: string) => path.endsWith('/start')
      ? trustedAdmission('voice-a')
      : { ok: true, stopped: true, reservationDisposition: 'released' })
    const sendDecision = vi.fn(async () => ({ ok: true, json: async () => ({ accepted: true }) }))
    vi.stubGlobal('fetch', sendDecision)
    vi.mocked(navigator.mediaDevices.getUserMedia).mockResolvedValue({ getTracks: () => [] } as unknown as MediaStream)
    setCurrentApi(client)
    render(<VoiceOrchestratorControl session={sessionA} />)
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'settings' }))
    fireEvent.click(screen.getByRole('button', { name: 'trust' }))
    expect(window.localStorage.getItem('kirocrew.voice.approvalMode')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'yolo' }))
    expect(window.localStorage.getItem('kirocrew.voice.approvalMode')).toBe('yolo')
    fireEvent.click(screen.getByRole('button', { name: 'trust' }))
    fireEvent.click(screen.getByRole('button', { name: 'voice' }))
    fireEvent.click(screen.getByRole('button', { name: 'Start voice' }))
    await act(async () => undefined)
    sockets[0].open()
    act(() => sockets[0].onmessage?.({ data: JSON.stringify({
      type: 'tool_proposal',
      readOnly: true,
      approvalMode: 'allow_once',
      requestID: '123e4567-e89b-12d3-a456-426614174000',
      approvalNonce: 'n'.repeat(43),
      function: 'mac_runtime_status',
      arguments: {},
      expiresAt: new Date(Date.now() + 30_000).toISOString(),
    }) } as MessageEvent))
    await act(async () => undefined)
    expect(sendDecision).toHaveBeenCalledOnce()
    expect(String(sendDecision.mock.calls[0][0])).toContain('/tool-proposals/123e4567-e89b-12d3-a456-426614174000/decision')
    expect(JSON.parse(String((sendDecision.mock.calls[0][1] as { body?: string }).body))).toEqual({ approvalNonce: 'n'.repeat(43), decision: 'allow_once' })
    expect(screen.queryByText('Read-only request \u00b7 mac_runtime_status')).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Stop voice' }))
    await act(async () => undefined)
    fireEvent.click(screen.getByRole('button', { name: 'settings' }))
    expect(screen.getByText(/YOLO - read-only requests/)).toBeTruthy()
    window.localStorage.removeItem('kirocrew.voice.approvalMode')
  })
})
