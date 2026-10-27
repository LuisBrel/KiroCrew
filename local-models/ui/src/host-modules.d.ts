declare module '@kirocrew/app-sdk' {
  export function useAppApi(): {
    get(path: string): Promise<any>
    post(path: string, body?: unknown): Promise<any>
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
}
