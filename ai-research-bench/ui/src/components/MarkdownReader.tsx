import { Btn } from '@kirocrew/app-sdk/ui'
import { Fragment, type ReactNode, useState } from 'react'

interface Props {
  content: string
  relPath?: string
  publicSafe?: boolean
  onSyncNotebook?: () => void
  onStageExport?: (target: 'hf' | 'paper' | 'linkedin') => void
  pipelineBusy?: string
}

function renderInline(text: string): ReactNode[] {
  const tokens: ReactNode[] = []
  const re = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[([^\]]+)\]\((https?:\/\/[^)\s]+)\))/g
  let last = 0
  let idx = 0
  for (const m of text.matchAll(re)) {
    const start = m.index ?? 0
    if (start > last) tokens.push(text.slice(last, start))
    const raw = m[0]
    if (raw.startsWith('`')) {
      tokens.push(<code key={idx++}>{raw.slice(1, -1)}</code>)
    } else if (raw.startsWith('**')) {
      tokens.push(<strong key={idx++}>{raw.slice(2, -2)}</strong>)
    } else if (raw.startsWith('*')) {
      tokens.push(<em key={idx++}>{raw.slice(1, -1)}</em>)
    } else if (m[2] && m[3]) {
      tokens.push(
        <a key={idx++} className="bb-link" href={m[3]} target="_blank" rel="noopener noreferrer">
          {m[2]}
        </a>,
      )
    }
    last = start + raw.length
  }
  if (last < text.length) tokens.push(text.slice(last))
  return tokens
}

function splitTableRow(line: string): string[] {
  const trimmed = line.trim().replace(/^\|/, '').replace(/\|$/, '')
  return trimmed.split('|').map((c) => c.trim())
}

function isTableSep(line: string): boolean {
  const t = line.trim()
  return t.includes('|') && /^\|?[\s:|-]+\|?$/.test(t) && t.includes('-')
}

function isHr(line: string): boolean {
  return /^(\*{3,}|-{3,}|_{3,})\s*$/.test(line.trim())
}

function renderMarkdownBlocks(md: string): ReactNode[] {
  const lines = md.replace(/\r\n/g, '\n').split('\n')
  const out: ReactNode[] = []
  let i = 0
  let k = 0

  while (i < lines.length) {
    const prevI = i
    const line = lines[i]
    if (!line.trim()) {
      i++
      continue
    }

    if (line.trim().startsWith('```')) {
      const codeLines: string[] = []
      i++
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(lines[i])
        i++
      }
      if (i < lines.length) i++
      out.push(
        <pre key={k++} className="bb-md-code">
          <code>{codeLines.join('\n')}</code>
        </pre>,
      )
      continue
    }

    const hm = line.match(/^(#{1,6})\s*(.*)$/)
    if (hm) {
      const lvl = Math.min(4, hm[1].length)
      const inner = renderInline(hm[2] || '')
      if (lvl === 1) out.push(<h1 key={k++}>{inner}</h1>)
      else if (lvl === 2) out.push(<h2 key={k++}>{inner}</h2>)
      else if (lvl === 3) out.push(<h3 key={k++}>{inner}</h3>)
      else out.push(<h4 key={k++}>{inner}</h4>)
      i++
      continue
    }

    if (isHr(line)) {
      out.push(<hr key={k++} style={{ border: 'none', borderTop: '1px solid var(--bb-border)', margin: '12px 0' }} />)
      i++
      continue
    }

    if (line.includes('|') && i + 1 < lines.length && isTableSep(lines[i + 1])) {
      const headers = splitTableRow(line)
      i += 2
      const rows: string[][] = []
      while (i < lines.length && lines[i].includes('|') && lines[i].trim() !== '') {
        rows.push(splitTableRow(lines[i]))
        i++
      }
      out.push(
        <div key={k++} className="bb-table-wrap" style={{ margin: '10px 0' }}>
          <table className="bb-table">
            <thead>
              <tr>{headers.map((h, ci) => <th key={ci}>{renderInline(h)}</th>)}</tr>
            </thead>
            <tbody>
              {rows.map((r, ri) => (
                <tr key={ri}>
                  {headers.map((_, ci) => <td key={ci}>{renderInline(r[ci] ?? '')}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>,
      )
      continue
    }

    if (line.trim().startsWith('>')) {
      const qLines: string[] = []
      while (i < lines.length && lines[i].trim().startsWith('>')) {
        qLines.push(lines[i].replace(/^\s*>\s?/, ''))
        i++
      }
      out.push(<blockquote key={k++}>{renderInline(qLines.join(' '))}</blockquote>)
      continue
    }

    if (/^\s*[-*+]\s+/.test(line)) {
      const items: string[] = []
      while (i < lines.length && /^\s*[-*+]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*[-*+]\s+/, ''))
        i++
      }
      out.push(<ul key={k++}>{items.map((it, idx) => <li key={idx}>{renderInline(it)}</li>)}</ul>)
      continue
    }

    if (/^\s*\d+\.\s+/.test(line)) {
      const items: string[] = []
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*\d+\.\s+/, ''))
        i++
      }
      out.push(<ol key={k++}>{items.map((it, idx) => <li key={idx}>{renderInline(it)}</li>)}</ol>)
      continue
    }

    const pLines: string[] = []
    while (
      i < lines.length &&
      lines[i].trim() !== '' &&
      !lines[i].trim().startsWith('```') &&
      !/^#{1,6}\s*/.test(lines[i]) &&
      !isHr(lines[i]) &&
      !lines[i].trim().startsWith('>') &&
      !/^\s*[-*+]\s+/.test(lines[i]) &&
      !/^\s*\d+\.\s+/.test(lines[i]) &&
      !(lines[i].includes('|') && i + 1 < lines.length && isTableSep(lines[i + 1]))
    ) {
      pLines.push(lines[i])
      i++
    }
    if (i === prevI) {
      pLines.push(lines[i])
      i++
    }
    out.push(
      <p key={k++}>
        {pLines.map((pl, idx) => (
          <Fragment key={idx}>
            {idx > 0 && ' '}
            {renderInline(pl)}
          </Fragment>
        ))}
      </p>,
    )
  }
  return out
}

export default function MarkdownReader({ content, relPath, publicSafe, onSyncNotebook, onStageExport, pipelineBusy }: Props) {
  const [rawMode, setRawMode] = useState(false)
  const [night, setNight] = useState(false)
  const [copyStatus, setCopyStatus] = useState<'idle' | 'copied' | 'failed'>('idle')
  const [exportTarget, setExportTarget] = useState<'hf' | 'paper' | 'linkedin'>('hf')

  const isMarkdown = !relPath || /\.(md|mdx|txt)$/i.test(relPath)

  async function copyContent() {
    try {
      await navigator.clipboard.writeText(content)
      setCopyStatus('copied')
    } catch {
      setCopyStatus('failed')
    }
    window.setTimeout(() => setCopyStatus('idle'), 1800)
  }

  return (
    <div className="bb-stack" style={{ gap: 10 }}>
      <div className={`bb-visibility-banner ${publicSafe ? 'safe' : 'internal'}`}>
        <span>{publicSafe ? 'PUBLIC-SAFE REDACTED PREVIEW' : 'INTERNAL ONLY — VERIFY BEFORE SHARING'}</span>
        <div className="bb-row">
          {isMarkdown && (
            <button type="button" className={`bb-chip ${rawMode ? 'active' : ''}`} onClick={() => setRawMode((v) => !v)}>
              {rawMode ? 'Raw' : 'Formatted'}
            </button>
          )}
          <button type="button" className={`bb-chip ${night ? 'active' : ''}`} onClick={() => setNight((v) => !v)}>
            {night ? 'Night' : 'Pearl'}
          </button>
          <Btn onClick={() => void copyContent()}>
            {copyStatus === 'copied' ? 'Copied' : copyStatus === 'failed' ? 'Clipboard blocked' : 'Copy'}
          </Btn>
          {onSyncNotebook && (
            <Btn disabled={!!pipelineBusy} onClick={onSyncNotebook}>
              {pipelineBusy === 'notebook-sync' ? 'Syncing…' : 'Sync Notebook'}
            </Btn>
          )}
          {onStageExport && (
            <>
              <select
                className="bb-select"
                aria-label="Reader export target"
                value={exportTarget}
                onChange={(e) => setExportTarget(e.target.value as 'hf' | 'paper' | 'linkedin')}
              >
                <option value="hf">HF</option>
                <option value="paper">Paper</option>
                <option value="linkedin">LinkedIn</option>
              </select>
              <Btn disabled={!!pipelineBusy} onClick={() => onStageExport(exportTarget)}>
                {pipelineBusy?.startsWith('export-') ? 'Staging…' : 'Stage Export'}
              </Btn>
            </>
          )}
        </div>
      </div>

      {rawMode || !isMarkdown ? (
        <pre className="bb-pre">{content}</pre>
      ) : (
        <div className={`bb-md-surface ${night ? 'night' : ''}`}>{renderMarkdownBlocks(content)}</div>
      )}
    </div>
  )
}
