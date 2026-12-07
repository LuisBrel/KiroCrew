import {
  classifySyncError, clearOutbox, countOutboxMutations, enqueueOutboxMutation,
  flushSyncOutbox, isRetryableSyncError, listOutboxMutations,
} from '../src/syncOutbox'

beforeEach(async () => {
  Object.defineProperty(globalThis, 'indexedDB', { value: undefined, configurable: true })
  await clearOutbox()
})
afterEach(async () => { await clearOutbox() })

test('concurrent flush triggers share one FIFO drain with stable mutation IDs', async () => {
  await Promise.all([
    enqueueOutboxMutation('water', { mutation_id: 'first', amount_ml: 500 }),
    enqueueOutboxMutation('food', { mutation_id: 'second', total_kcal: 400 }),
  ])
  let release!: () => void
  const gate = new Promise<void>((resolve) => { release = resolve })
  const sender = jest.fn(async (endpoint: string) => {
    if (endpoint === 'water') await gate
  })
  const first = flushSyncOutbox(sender)
  const second = flushSyncOutbox(sender)
  expect(first).toBe(second)
  release()
  expect(await first).toEqual({ sent: 2, dropped: 0, remaining: 0, lastError: null })
  expect(sender.mock.calls).toEqual([
    ['water', { mutation_id: 'first', amount_ml: 500 }],
    ['food', { mutation_id: 'second', total_kcal: 400 }],
  ])
})

test('a transient error containing 400g retains the queue through prolonged retries', async () => {
  const error = new Error('HTTP 500 saving 400g chicken')
  expect(isRetryableSyncError(error)).toBe(true)
  expect(classifySyncError(new Error('timeout after 400 ms'))).toBe('retry')
  expect(classifySyncError(new Error('HTTP 400g chicken'))).toBe('retry')
  await enqueueOutboxMutation('food', { mutation_id: 'meal' })
  const sender = jest.fn().mockRejectedValue(error)
  for (let i = 0; i < 9; i += 1) {
    expect(await flushSyncOutbox(sender)).toMatchObject({ dropped: 0, remaining: 1 })
  }
  expect((await listOutboxMutations())[0].attempts).toBe(10)
  expect((await flushSyncOutbox(async () => {})).sent).toBe(1)
})

test('401 pauses without consuming attempts, while 422 drops only the rejected mutation', async () => {
  await enqueueOutboxMutation('food', { mutation_id: 'food-1' })
  await enqueueOutboxMutation('water', { mutation_id: 'water-2' })
  expect(classifySyncError(new Error('HTTP 401 Unauthorized'))).toBe('pause_auth')
  const auth = jest.fn().mockRejectedValue({ status: 401 })
  expect(await flushSyncOutbox(auth)).toMatchObject({ dropped: 0, remaining: 2 })
  expect(auth).toHaveBeenCalledTimes(1)
  expect((await listOutboxMutations())[0].attempts).toBe(1)
  const recovered = jest.fn().mockRejectedValueOnce({ status: 422 }).mockResolvedValueOnce(undefined)
  expect(await flushSyncOutbox(recovered)).toMatchObject({ sent: 1, dropped: 1, remaining: 0 })
  expect(recovered).toHaveBeenLastCalledWith('water', { mutation_id: 'water-2' })
})

test('a SecurityError opening IndexedDB falls back to the same in-memory queue for reads and writes', async () => {
  const open = jest.fn(() => { throw new DOMException('Access denied', 'SecurityError') })
  Object.defineProperty(globalThis, 'indexedDB', { value: { open }, configurable: true })
  const entry = await enqueueOutboxMutation('mood', { mood: 'neutral' })
  expect(open).toHaveBeenCalled()
  expect(await countOutboxMutations()).toBe(1)
  expect(await listOutboxMutations()).toEqual([entry])
  expect(await flushSyncOutbox(async (_endpoint, payload) => {
    expect(payload.mutation_id).toBe(entry.mutation_id)
    await enqueueOutboxMutation('water', { mutation_id: 'newly-enqueued' })
  })).toMatchObject({ sent: 1, remaining: 1 })
  expect((await listOutboxMutations())[0].mutation_id).toBe('newly-enqueued')
})
