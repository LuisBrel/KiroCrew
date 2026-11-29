import { Fragment, type ReactNode, useState } from 'react'

function CodeBlock({ lang, code }: { lang: string; code: string }) {
  const [copied, setCopied] = useState(false)
  async function copy() {
    try {
      await navigator.clipboard.writeText(code)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1400)
    } catch {
      // ignore clipboard errors
    }
  }
  return (
    <div style={{ margin: '8px 0', borderRadius: 8, overflow: 'hidden', border: '1px solid var(--hd-border, rgba(128,128,128,0.25))', background: '#141813' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '4px 10px', fontSize: 10.5, color: '#a6afa2', background: 'rgba(255,255,255,0.04)', fontFamily: 'ui-monospace, monospace' }}>
        <span>{lang || 'text'}</span>
        <button type="button" onClick={() => void copy()} style={{ background: 'transparent', border: 'none', color: '#dce3d4', cursor: 'pointer', fontSize: 10.5 }}>
          {copied ? 'Copied' : 'Copy'}
        </button>
      </div>
      <pre style={{ margin: 0, padding: '8px 10px', overflowX: 'auto', fontSize: 11.5, lineHeight: 1.45, color: '#f4f4e9', fontFamily: 'ui-monospace, monospace' }}>
        <code>{code}</code>
      </pre>
    </div>
  )
}

function renderInline(text: string): ReactNode[] {
  const tokens: ReactNode[] = []
  const re = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[([^\]]+)\]\((https?:\/\/[^)\s]+)\))/g
  let last = 0
  let k = 0
  for (const m of text.matchAll(re)) {
    const start = m.index ?? 0
    if (start > last) tokens.push(text.slice(last, start))
    const raw = m[0]
    if (raw.startsWith('`')) {
      tokens.push(
        <code key={k++} style={{ padding: '1px 4px', borderRadius: 4, background: 'rgba(128,128,128,0.2)', fontFamily: 'ui-monospace, monospace', fontSize: '0.9em' }}>
          {raw.slice(1, -1)}
        </code>,
      )
    } else if (raw.startsWith('**')) {
      tokens.push(<strong key={k++}>{raw.slice(2, -2)}</strong>)
    } else if (raw.startsWith('*')) {
      tokens.push(<em key={k++}>{raw.slice(1, -1)}</em>)
    } else if (m[2] && m[3]) {
      tokens.push(
        <a key={k++} href={m[3]} target="_blank" rel="noopener noreferrer" style={{ color: 'var(--hd-accent, #7f9e6b)', textDecoration: 'underline' }}>
          {m[2]}
        </a>,
      )
    }
    last = start + raw.length
  }
  if (last < text.length) tokens.push(text.slice(last))
  return tokens
}

export default function MarkdownRenderer({ text }: { text: string }) {
  const lines = text.replace(/\r\n/g, '\n').split('\n')
  const blocks: ReactNode[] = []
  let i = 0
  let key = 0

  while (i < lines.length) {
    const line = lines[i]
    if (!line.trim()) {
      i++
      continue
    }
    if (line.trim().startsWith('```')) {
      const lang = line.trim().slice(3).trim()
      const codeLines: string[] = []
      i++
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(lines[i])
        i++
      }
      if (i < lines.length) i++
      blocks.push(<CodeBlock key={key++} lang={lang} code={codeLines.join('\n')} />)
      continue
    }
    const hm = line.match(/^(#{1,4})\s+(.*)$/)
    if (hm) {
      const sz = hm[1].length === 1 ? 15 : hm[1].length === 2 ? 14 : 13
      blocks.push(<div key={key++} style={{ fontWeight: 700, fontSize: sz, margin: '6px 0 3px', fontFamily: 'Georgia, serif' }}>{renderInline(hm[2])}</div>)
      i++
      continue
    }
    if (/^\s*[-*+]\s+/.test(line)) {
      const items: string[] = []
      while (i < lines.length && /^\s*[-*+]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*[-*+]\s+/, ''))
        i++
      }
      blocks.push(<ul key={key++} style={{ margin: '4px 0 6px', paddingLeft: 18 }}>{items.map((it, idx) => <li key={idx}>{renderInline(it)}</li>)}</ul>)
      continue
    }
    blocks.push(
      <div key={key++} style={{ marginBottom: 4 }}>
        <Fragment>{renderInline(line)}</Fragment>
      </div>,
    )
    i++
  }

  return <div style={{ display: 'grid', gap: 2, minWidth: 0 }}>{blocks}</div>
}
