import { describe, expect, it } from 'vitest'

import { modelState, stateVariant, type LocalModel, type SupervisorStatus } from './state'

const solstice: LocalModel = {
  id: 'qwen3.8-27b-solstice-oq4e',
  label: 'Qwen3.8 Solstice 27B Q4',
  owner: 'nemotron-3.5-bolt-74b-a9b',
  context: 1_048_576,
  weight: 'shared-oMLX',
}

describe('modelState', () => {
  it('uses the exact route rather than the owner alias for shared oMLX weights', () => {
    const status: SupervisorStatus = {
      models: {
        [solstice.owner]: {
          port: 8095,
          state: 'up',
          active_requests: 2,
          ttl: 300,
        },
      },
      routes: {
        [solstice.id]: {
          owner: solstice.owner,
          port: 8095,
          state: 'unloaded',
          loaded: false,
          active_requests: 0,
          ttl: 300,
        },
      },
    }

    expect(modelState(status, solstice)).toMatchObject({
      state: 'unloaded',
      loaded: false,
      activeRequests: 0,
      ttl: 300,
    })
  })

  it('does not infer that every shared owner route is loaded', () => {
    const status: SupervisorStatus = {
      models: {
        [solstice.owner]: {
          port: 8095,
          state: 'up',
          active_requests: 0,
          ttl: 300,
        },
      },
    }

    expect(modelState(status, solstice).state).toBe('unknown')
  })

  it('surfaces the exact capacity wait reason for a queued route', () => {
    const status: SupervisorStatus = {
      routes: {
        [solstice.id]: {
          state: 'unloaded',
          loaded: false,
          capacity_waiting: 'active model routes hold the remaining oMLX budget',
        },
      },
    }

    expect(modelState(status, solstice).capacityWaiting).toContain('active model routes')
  })
})

describe('stateVariant', () => {
  it('keeps unloaded distinct from an error-like state', () => {
    expect(stateVariant('ready')).toBe('ok')
    expect(stateVariant('unloaded')).toBe('muted')
    expect(stateVariant('error')).toBe('warn')
  })
})
