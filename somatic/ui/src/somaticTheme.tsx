import React, { createContext, useContext } from 'react'

export function getSomaticThemeVars(dark: boolean): React.CSSProperties {
  return dark
    ? ({
        colorScheme: 'dark',
        '--s-bg': '#191d19',
        '--s-surface': '#222822',
        '--s-border': '#313830',
        '--s-ink': '#f4f4e9',
        '--s-muted': '#9aa196',
        '--s-sage': '#5c7853',
        '--s-amber': '#c46c27',
        '--s-rust': '#b85040',
        '--s-capture-green': '#a3b49a',
        '--s-limestone': '#303830',
        '--s-nova-blue': '#819bb6',
        '--s-nova-rust': '#cc7c60',
      } as React.CSSProperties)
    : ({
        colorScheme: 'light',
        '--s-bg': '#f7f6f2',
        '--s-surface': '#efeee8',
        '--s-border': '#dedcd3',
        '--s-ink': '#222622',
        '--s-muted': '#656b63',
        '--s-sage': '#4b6344',
        '--s-amber': '#c46c27',
        '--s-rust': '#a34435',
        '--s-capture-green': '#506344',
        '--s-limestone': '#eeede7',
        '--s-nova-blue': '#5a7493',
        '--s-nova-rust': '#b8623b',
      } as React.CSSProperties)
}

export const SomaticThemeContext = createContext<boolean>(false)
export const useSomaticDark = () => useContext(SomaticThemeContext)
