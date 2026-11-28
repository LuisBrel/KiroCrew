let values: unknown[] = []
let cursor = 0
export function reset() { values = []; cursor = 0 }
export function rerender() { cursor = 0 }
export function useState<T>(initial: T): [T, (value: T) => void] {
  const index = cursor++
  if (!(index in values)) values[index] = initial
  return [values[index] as T, (value: T) => { values[index] = value }]
}
