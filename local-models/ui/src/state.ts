export type LocalModel = {
  id: string
  label: string
  owner: string
  context: number
  weight: string
}

export type SupervisorStatus = {
  ok?: boolean
  ttl?: number
  ttl_config_path?: string
  ttl_controls?: Record<string, {
    label?: string
    models?: string[]
    seconds?: number
  }>
  models?: Record<string, {
    port?: number
    state?: string
    pid?: number | null
    last_used?: number | null
    ttl?: number
    aliases?: string[]
    active_requests?: number
    last_error?: string | null
  }>
  routes?: Record<string, {
    owner?: string
    port?: number
    state?: string
    loaded?: boolean
    active_requests?: number
    last_used?: number | null
    ttl?: number
    last_error?: string | null
  }>
  advertised?: LocalModel[]
  runtime?: { workspace?: string; service?: string; proxy?: string }
  policy?: { heavy_exclusive?: string[]; max_resident?: number }
}

export function modelState(status: SupervisorStatus | null, model: LocalModel) {
  const route = status?.routes?.[model.id]
  const owner = status?.models?.[model.owner]
  const fallbackState = owner?.state === 'up'
    ? (model.weight === 'shared-oMLX' ? 'unknown' : 'ready')
    : owner?.state
  return {
    state: route?.state || fallbackState || 'unknown',
    loaded: route?.loaded ?? false,
    port: route?.port ?? owner?.port,
    pid: owner?.pid,
    ttl: route?.ttl ?? owner?.ttl,
    lastUsed: route?.last_used ?? owner?.last_used,
    activeRequests: route?.active_requests ?? owner?.active_requests ?? 0,
    lastError: route?.last_error ?? owner?.last_error ?? '',
  }
}

export function stateVariant(state: string): 'ok' | 'warn' | 'muted' {
  if (state === 'ready') return 'ok'
  if (state === 'starting' || state === 'stopping' || state === 'error' || state === 'unknown') {
    return 'warn'
  }
  return 'muted'
}
