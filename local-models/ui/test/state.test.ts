import { describe, expect, it } from 'vitest'
import { modelState, stateVariant, type LocalModel, type SupervisorStatus } from '../src/state'

const model: LocalModel = {
  id: 'qwen3.8-27b-solstice-oq4e',
  label: 'Qwen3.8 Solstice 27B Q4',
  owner: 'nemotron-3.5-bolt-74b-a9b',
  context: 1_048_576,
  weight: 'shared-oMLX',
}

describe('Local Models state projection', () => {
  it('resolves an advertised alias to its owning server', () => {
    const status: SupervisorStatus = {
      models: {
        'nemotron-3.5-bolt-74b-a9b': { state: 'ready', port: 8095, ttl: 600 },
      },
    }
    expect(modelState(status, model)).toMatchObject({ state: 'ready', port: 8095, ttl: 600 })
  })

  it('does not invent readiness when the owner is absent', () => {
    expect(modelState(null, model)).toMatchObject({ state: 'unknown' })
  })

  it('uses the requested route rather than the shared owner process state', () => {
    const status: SupervisorStatus = {
      models: {
        'nemotron-3.5-bolt-74b-a9b': { state: 'up', port: 8095, ttl: 3600 },
      },
      routes: {
        'qwen3.8-27b-solstice-oq4e': {
          state: 'unloaded',
          loaded: false,
          port: 8095,
          owner: 'nemotron-3.5-bolt-74b-a9b',
          ttl: 3600,
        },
      },
    }
    expect(modelState(status, model)).toMatchObject({
      state: 'unloaded',
      loaded: false,
      port: 8095,
    })
  })

  it('does not turn a healthy shared owner into a ready route', () => {
    const status: SupervisorStatus = {
      models: {
        'nemotron-3.5-bolt-74b-a9b': { state: 'up', port: 8095, ttl: 3600 },
      },
    }
    expect(modelState(status, model)).toMatchObject({ state: 'unknown', loaded: false })
  })

  it('maps lifecycle states to stable badge variants', () => {
    expect(stateVariant('ready')).toBe('ok')
    expect(stateVariant('starting')).toBe('warn')
    expect(stateVariant('stopping')).toBe('warn')
    expect(stateVariant('unknown')).toBe('warn')
    expect(stateVariant('down')).toBe('muted')
  })
})
