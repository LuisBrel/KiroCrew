declare module '@kirocrew/app-sdk' {
  export function useAppApi(): {
    get?: <T = unknown>(path: string) => Promise<T>
    post?: (path: string, body?: unknown) => Promise<unknown>
  } | null
}
