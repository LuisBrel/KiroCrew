import type { OutboxEntry } from './types'

const DB_NAME = 'somatic_offline_db'
const DB_VERSION = 1
const STORE_NAME = 'sync_outbox'

const memoryFallback = new Map<string, OutboxEntry>()

function hasIndexedDb(): boolean {
  return typeof indexedDB !== 'undefined' && indexedDB !== null
}

function openOutboxDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    if (!hasIndexedDb()) {
      reject(new Error('IndexedDB unavailable'))
      return
    }
    const req = indexedDB.open(DB_NAME, DB_VERSION)
    req.onupgradeneeded = () => {
      const db = req.result
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        const store = db.createObjectStore(STORE_NAME, { keyPath: 'mutation_id' })
        store.createIndex('created_at', 'created_at', { unique: false })
        store.createIndex('endpoint', 'endpoint', { unique: false })
      }
    }
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error ?? new Error('Failed to open sync_outbox IndexedDB'))
  })
}

function makeMutationId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return `mut_${crypto.randomUUID().slice(0, 12)}`
  }
  return `mut_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`
}

export function isRetryableSyncError(err: unknown): boolean {
  if (typeof navigator !== 'undefined' && navigator.onLine === false) {
    return true
  }
  const maybeStatus = (err as { status?: number } | null)?.status
  if (typeof maybeStatus === 'number') {
    if ([400, 401, 403, 404, 422].includes(maybeStatus)) return false
    if (maybeStatus === 408 || maybeStatus === 429 || maybeStatus >= 500) return true
  }
  const msg = err instanceof Error ? err.message : String(err ?? '')
  if (/\b(400|401|403|404|422)\b/.test(msg)) return false
  if (/dietary|banned|missing_|invalid_/i.test(msg)) return false
  if (err instanceof TypeError) return true
  if (/(failed to fetch|network|offline|load failed|timeout|502|503|504|500|econn|aborted)/i.test(msg)) {
    return true
  }
  return false
}

export async function enqueueOutboxMutation(
  endpoint: string,
  payload: Record<string, unknown>,
  lastError?: string,
): Promise<OutboxEntry> {
  const existingId = typeof payload.mutation_id === 'string' && payload.mutation_id.trim()
    ? payload.mutation_id.trim()
    : makeMutationId()
  const normalizedPayload: Record<string, unknown> = { ...payload, mutation_id: existingId }
  const entry: OutboxEntry = {
    mutation_id: existingId,
    endpoint,
    payload: normalizedPayload,
    created_at: new Date().toISOString(),
    attempts: 1,
    last_error: lastError,
  }

  if (!hasIndexedDb()) {
    memoryFallback.set(entry.mutation_id, entry)
    return entry
  }

  const db = await openOutboxDb()
  try {
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite')
      tx.objectStore(STORE_NAME).put(entry)
      tx.oncomplete = () => resolve()
      tx.onerror = () => reject(tx.error ?? new Error('Failed to write to sync_outbox'))
    })
  } finally {
    db.close()
  }
  return entry
}

export async function listOutboxMutations(): Promise<OutboxEntry[]> {
  if (!hasIndexedDb()) {
    return Array.from(memoryFallback.values()).sort((a, b) => a.created_at.localeCompare(b.created_at))
  }
  const db = await openOutboxDb()
  try {
    const rows = await new Promise<OutboxEntry[]>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly')
      const req = tx.objectStore(STORE_NAME).getAll()
      req.onsuccess = () => resolve((req.result as OutboxEntry[]) ?? [])
      req.onerror = () => reject(req.error ?? new Error('Failed to list sync_outbox'))
    })
    return rows.sort((a, b) => a.created_at.localeCompare(b.created_at))
  } finally {
    db.close()
  }
}

export async function countOutboxMutations(): Promise<number> {
  if (!hasIndexedDb()) {
    return memoryFallback.size
  }
  const db = await openOutboxDb()
  try {
    return await new Promise<number>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readonly')
      const req = tx.objectStore(STORE_NAME).count()
      req.onsuccess = () => resolve(Number(req.result ?? 0))
      req.onerror = () => reject(req.error ?? new Error('Failed to count sync_outbox'))
    })
  } finally {
    db.close()
  }
}

export async function removeOutboxMutation(mutationId: string): Promise<void> {
  if (!hasIndexedDb()) {
    memoryFallback.delete(mutationId)
    return
  }
  const db = await openOutboxDb()
  try {
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite')
      tx.objectStore(STORE_NAME).delete(mutationId)
      tx.oncomplete = () => resolve()
      tx.onerror = () => reject(tx.error ?? new Error('Failed to delete from sync_outbox'))
    })
  } finally {
    db.close()
  }
}

export async function updateOutboxMutationAttempt(mutationId: string, lastError: string): Promise<void> {
  if (!hasIndexedDb()) {
    const cur = memoryFallback.get(mutationId)
    if (cur) {
      memoryFallback.set(mutationId, { ...cur, attempts: cur.attempts + 1, last_error: lastError })
    }
    return
  }
  const db = await openOutboxDb()
  try {
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite')
      const store = tx.objectStore(STORE_NAME)
      const getReq = store.get(mutationId)
      getReq.onsuccess = () => {
        const cur = getReq.result as OutboxEntry | undefined
        if (cur) {
          store.put({ ...cur, attempts: (cur.attempts ?? 0) + 1, last_error: lastError })
        }
      }
      tx.oncomplete = () => resolve()
      tx.onerror = () => reject(tx.error ?? new Error('Failed to update sync_outbox attempt'))
    })
  } finally {
    db.close()
  }
}

export async function clearOutbox(): Promise<void> {
  if (!hasIndexedDb()) {
    memoryFallback.clear()
    return
  }
  const db = await openOutboxDb()
  try {
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, 'readwrite')
      tx.objectStore(STORE_NAME).clear()
      tx.oncomplete = () => resolve()
      tx.onerror = () => reject(tx.error ?? new Error('Failed to clear sync_outbox'))
    })
  } finally {
    db.close()
  }
}

export interface FlushOutboxResult {
  sent: number
  dropped: number
  remaining: number
  lastError: string | null
}

/**
 * Drains queued offline mutations in FIFO order when online.
 * Preserves mutation_id so server idempotency deduplicates safely.
 */
export async function flushSyncOutbox(
  sender: (endpoint: string, payload: Record<string, unknown>) => Promise<unknown>,
): Promise<FlushOutboxResult> {
  const queue = await listOutboxMutations()
  if (queue.length === 0) {
    return { sent: 0, dropped: 0, remaining: 0, lastError: null }
  }
  if (typeof navigator !== 'undefined' && navigator.onLine === false) {
    return { sent: 0, dropped: 0, remaining: queue.length, lastError: 'Device is offline.' }
  }

  let sent = 0
  let dropped = 0
  let lastError: string | null = null

  for (let i = 0; i < queue.length; i += 1) {
    const entry = queue[i]
    try {
      await sender(entry.endpoint, { ...entry.payload, mutation_id: entry.mutation_id })
      await removeOutboxMutation(entry.mutation_id)
      sent += 1
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err ?? 'Sync failed')
      if (!isRetryableSyncError(err)) {
        // Drop permanent client/dietary validation errors so one rejected item does not stall the queue.
        await removeOutboxMutation(entry.mutation_id)
        dropped += 1
        lastError = msg
        continue
      }
      await updateOutboxMutationAttempt(entry.mutation_id, msg)
      lastError = msg
      return {
        sent,
        dropped,
        remaining: queue.length - sent - dropped,
        lastError,
      }
    }
  }

  return {
    sent,
    dropped,
    remaining: Math.max(0, queue.length - sent - dropped),
    lastError,
  }
}
