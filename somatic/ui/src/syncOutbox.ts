import type { OutboxEntry } from './types'

const DB_NAME = 'somatic_offline_db'
const DB_VERSION = 1
const STORE_NAME = 'sync_outbox'

const memoryFallback = new Map<string, OutboxEntry>()
const removedInMemory = new Set<string>()
const persistedIds = new Set<string>()
let lastCreatedMs = 0
let activeFlushPromise: Promise<FlushOutboxResult> | null = null

function openOutboxDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION)
    let blocked = false
    req.onblocked = () => {
      blocked = true
      reject(new Error('sync_outbox database upgrade blocked'))
    }
    req.onupgradeneeded = () => {
      const db = req.result
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        const store = db.createObjectStore(STORE_NAME, { keyPath: 'mutation_id' })
        store.createIndex('created_at', 'created_at', { unique: false })
        store.createIndex('endpoint', 'endpoint', { unique: false })
      }
    }
    req.onsuccess = () => {
      if (blocked) req.result.close()
      else resolve(req.result)
    }
    req.onerror = () => reject(req.error ?? new Error('Failed to open sync_outbox IndexedDB'))
  })
}

async function withStore<T>(
  mode: IDBTransactionMode,
  operation: (store: IDBObjectStore) => IDBRequest<T>,
): Promise<T> {
  const db = await openOutboxDb()
  try {
    return await new Promise<T>((resolve, reject) => {
      const transaction = db.transaction(STORE_NAME, mode)
      const request = operation(transaction.objectStore(STORE_NAME))
      transaction.oncomplete = () => resolve(request.result)
      transaction.onabort = () => reject(transaction.error ?? new Error('sync_outbox transaction aborted'))
    })
  } finally {
    db.close()
  }
}

function makeMutationId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return `mut_${crypto.randomUUID()}`
  }
  return `mut_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`
}

export function classifySyncError(err: unknown): 'retry' | 'pause_auth' | 'drop' {
  const explicitStatus = (err as { status?: unknown } | null)?.status
  const message = err instanceof Error ? err.message : String(err ?? '')
  const status = typeof explicitStatus === 'number' ? explicitStatus
    : Number(message.match(/\b(?:HTTP(?: error)?|status(?: code)?)\s*[:=]?\s*([1-5]\d{2})(?=\s|[).,:;]|$)/i)?.[1])
  if (status === 401 || status === 403) return 'pause_auth'
  if (typeof navigator !== 'undefined' && navigator.onLine === false) return 'retry'
  if (status === 400 || status === 404 || status === 422) return 'drop'
  return 'retry'
}

export function isRetryableSyncError(err: unknown): boolean {
  return classifySyncError(err) !== 'drop'
}

async function saveEntry(entry: OutboxEntry): Promise<void> {
  removedInMemory.delete(entry.mutation_id)
  try {
    await withStore('readwrite', (store) => store.put(entry))
    persistedIds.add(entry.mutation_id)
    memoryFallback.delete(entry.mutation_id)
  } catch {
    memoryFallback.set(entry.mutation_id, entry)
  }
}

export async function enqueueOutboxMutation(
  endpoint: string,
  payload: Record<string, unknown>,
  lastError?: string,
): Promise<OutboxEntry> {
  const mutationId = typeof payload.mutation_id === 'string' && payload.mutation_id.trim()
    ? payload.mutation_id.trim()
    : makeMutationId()
  lastCreatedMs = Math.max(Date.now(), lastCreatedMs + 1)
  const entry: OutboxEntry = {
    mutation_id: mutationId,
    endpoint,
    payload: { ...payload, mutation_id: mutationId },
    created_at: new Date(lastCreatedMs).toISOString(),
    attempts: 1,
    last_error: lastError,
  }
  await saveEntry(entry)
  return entry
}

export async function listOutboxMutations(): Promise<OutboxEntry[]> {
  const stored: OutboxEntry[] = await withStore('readonly', (store) => store.getAll()).catch(() => [])
  const entries = new Map(stored.map((entry) => [entry.mutation_id, entry]))
  for (const id of entries.keys()) persistedIds.add(id)
  for (const id of removedInMemory) entries.delete(id)
  for (const [id, entry] of memoryFallback) entries.set(id, entry)
  return [...entries.values()].sort((a, b) => a.created_at.localeCompare(b.created_at))
}

export async function countOutboxMutations(): Promise<number> {
  return (await listOutboxMutations()).length
}

export async function removeOutboxMutation(mutationId: string): Promise<void> {
  memoryFallback.delete(mutationId)
  try {
    await withStore('readwrite', (store) => store.delete(mutationId))
    persistedIds.delete(mutationId)
    removedInMemory.delete(mutationId)
  } catch {
    if (persistedIds.has(mutationId)) removedInMemory.add(mutationId)
  }
}

export async function clearOutbox(): Promise<void> {
  const entries = await listOutboxMutations()
  for (const entry of entries) await removeOutboxMutation(entry.mutation_id)
}

export interface FlushOutboxResult {
  sent: number
  dropped: number
  remaining: number
  lastError: string | null
}

async function drainOutbox(
  sender: (endpoint: string, payload: Record<string, unknown>) => Promise<unknown>,
): Promise<FlushOutboxResult> {
  const queue = await listOutboxMutations()
  let sent = 0
  let dropped = 0
  let lastError: string | null = null

  for (const entry of queue) {
    if (typeof navigator !== 'undefined' && navigator.onLine === false) {
      lastError = 'Device is offline.'
      break
    }
    try {
      await sender(entry.endpoint, { ...entry.payload, mutation_id: entry.mutation_id })
    } catch (err) {
      lastError = err instanceof Error ? err.message : String(err ?? 'Sync failed')
      const action = classifySyncError(err)
      if (action === 'drop') {
        await removeOutboxMutation(entry.mutation_id)
        dropped += 1
        continue
      }
      if (action === 'retry') {
        await saveEntry({ ...entry, attempts: (entry.attempts ?? 0) + 1, last_error: lastError })
      }
      break
    }
    await removeOutboxMutation(entry.mutation_id)
    sent += 1
  }

  return { sent, dropped, remaining: await countOutboxMutations(), lastError }
}

/** Drain in FIFO order with one active sender per tab and stable server mutation IDs. */
export function flushSyncOutbox(
  sender: (endpoint: string, payload: Record<string, unknown>) => Promise<unknown>,
): Promise<FlushOutboxResult> {
  activeFlushPromise ??= drainOutbox(sender).finally(() => { activeFlushPromise = null })
  return activeFlushPromise
}
