declare module '@kirocrew/app-sdk' {
  export function useAppApi(): {
    get<T = any>(path: string): Promise<T>
    post<T = any>(path: string, body?: unknown): Promise<T>
  }
  export const ChatEmbed: import('react').ComponentType<{
    slotKey: string
    agent: string
    frameless?: boolean
    startAtBottom?: boolean
    composerMaxHeight?: number
    hide?: readonly string[]
    placeholder?: string
    onSend: (message: string, meta?: { sendId?: string; files?: string[]; pastes?: unknown[] }) => Promise<unknown>
  }> | undefined
  export const useNavigate: (() => (path: string) => void) | undefined
  export function useAppInfo(): {
    name: string
    version: string
    displayName?: string
  }
  export function useChatLauncher(): {
    openChat(options?: { agent?: string; folder?: string; prompt?: string }): void
  }
}

declare module '@kirocrew/app-sdk/ui' {
  import type { ReactNode } from 'react'
  type Common = { children?: ReactNode; className?: string }
  export function PageHeader(props: { title: string; subtitle?: string; actions?: ReactNode }): JSX.Element
  export function Card(props: Common): JSX.Element
  export function CardTitle(props: Common): JSX.Element
  export function Btn(props: Common & {
    primary?: boolean
    disabled?: boolean
    onClick?: () => void
  }): JSX.Element
  export function Badge(props: Common & { variant?: 'ok' | 'warn' | 'muted' }): JSX.Element
  export function StatCard(props: { label: string; value: string | number; accent?: boolean }): JSX.Element
  export function SegmentedControl(props: {
    segments: Array<{ key: string; label: string }>
    value: string
    onChange: (value: string) => void
  }): JSX.Element
  export function EmptyState(props: { title: string; subtitle?: string; description?: string }): JSX.Element
}
