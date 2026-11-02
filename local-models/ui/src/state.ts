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
    estimated_size_bytes?: number | null
    actual_size_bytes?: number | null
    capacity_waiting?: string | null
  }>
  capacity?: {
    max_resident_routes?: number
    max_bytes?: number
    resident_route_count?: number
    resident_bytes?: number
    remaining_route_slots?: number
    remaining_bytes?: number | null
    active_requests?: number
    queued_admissions?: number
    state?: string
    residents?: Array<{
      id: string
      owner: string
      size_bytes: number
      active_requests: number
      is_loading: boolean
      last_used: number
    }>
    waiting?: Array<{
      model: string
      owner: string
      reason: string
      queued_seconds: number
      remaining_seconds: number
    }>
  }
  advertised?: LocalModel[]
  runtime?: { workspace?: string; service?: string; proxy?: string }
  policy?: {
    heavy_exclusive?: string[]
    max_resident?: number
    omlx_max_resident_routes?: number
    omlx_route_memory_budget_bytes?: number
    admission_timeout_seconds?: number
  }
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
    capacityWaiting: route?.capacity_waiting ?? '',
  }
}

export function stateVariant(state: string): 'ok' | 'warn' | 'muted' {
  if (state === 'ready') return 'ok'
  if (state === 'starting' || state === 'stopping' || state === 'error' || state === 'unknown') {
    return 'warn'
  }
  return 'muted'
}
