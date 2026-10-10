import { useEffect } from 'react'

export let currentApi: any
const handlers = new Map<string, Set<(event: unknown) => void>>()

export function setCurrentApi(api: any) {
  currentApi = api
}

export function useAppApi() {
  return currentApi
}

export function useAppEvents(eventType: string, handler: (event: unknown) => void) {
  useEffect(() => {
    const subscribers = handlers.get(eventType) || new Set()
    subscribers.add(handler)
    handlers.set(eventType, subscribers)
    return () => subscribers.delete(handler)
  }, [eventType, handler])
}

export function emitAppEvent(eventType: string, event: unknown) {
  handlers.get(eventType)?.forEach(handler => handler(event))
}

export function resetAppEvents() {
  handlers.clear()
}

export const navigationLog: string[] = []

export function useNavigate() {
  return (path: string) => { navigationLog.push(path) }
}
