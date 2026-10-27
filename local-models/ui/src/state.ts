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
  models?: Record<string, {
    port?: number
    state?: string
    pid?: number | null
    last_used?: number | null
    ttl?: number
    aliases?: string[]
  }>
  advertised?: LocalModel[]
  runtime?: { workspace?: string; service?: string; proxy?: string }
  policy?: { heavy_exclusive?: string[]; max_resident?: number }
}

export function modelState(status: SupervisorStatus | null, model: LocalModel) {
  const owner = status?.models?.[model.owner]
  return {
    state: owner?.state || 'unknown',
    port: owner?.port,
    pid: owner?.pid,
    ttl: owner?.ttl,
    lastUsed: owner?.last_used,
  }
}

export function stateVariant(state: string): 'ok' | 'warn' | 'muted' {
  if (state === 'ready') return 'ok'
  if (state === 'starting' || state === 'stopping' || state === 'error') return 'warn'
  return 'muted'
}
