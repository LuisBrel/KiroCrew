import { useMemo, useState } from 'react'

// Keep the source lexeme for measurements and identifiers beyond JavaScript's precision.
class NumericLiteral {
  constructor(readonly source: string) {}
}
type Value = string | NumericLiteral | boolean | null | Value[] | { [key: string]: Value }
type Parsed = { value: Value } | { error: string }
const PAGE = 40
const STRING_OR_NUMBER = /"(?:\\[\s\S]|[^"\\])*"(\s*:)?|-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/g

function parseValue(content: string): Parsed {
  try {
    // Validate the source before encoding it for the tree. The encoding keeps
    // all numeric lexemes and gives object keys distinct, non-index names so
    // integer-like keys and repeated fields appear in source order.
    JSON.parse(content)
    const encoded = content.replace(STRING_OR_NUMBER, (token, keySuffix, offset) => {
      if (token[0] !== '"') return `"n${token}"`
      const prefix = keySuffix ? `${offset}:` : 's'
      return `"${prefix}${token.slice(1)}`
    })
    const value = JSON.parse(encoded, (_key, item) => {
      if (typeof item !== 'string') return item
      return item[0] === 'n' ? new NumericLiteral(item.slice(1)) : item.slice(1)
    }) as Value
    return { value }
  } catch (error) {
    if (error instanceof RangeError) return { error: 'This JSON is too deeply nested to expand. Showing the original source.' }
    return { error: 'Invalid JSON. Showing the original source.' }
  }
}

function isCollection(value: Value): value is Value[] | Record<string, Value> {
  return value !== null && typeof value === 'object' && !(value instanceof NumericLiteral)
}

function countLabel(size: number, noun: string) {
  return `${size} ${noun}${size === 1 ? '' : 's'}`
}

function collectionSize(value: Value[] | Record<string, Value>) {
  return Array.isArray(value) ? countLabel(value.length, 'item') : countLabel(Object.keys(value).length, 'field')
}

function More({ remaining, onClick }: { remaining: number; onClick: () => void }) {
  if (remaining <= 0) return null
  return <button className="bb-chip" type="button" onClick={onClick}>Show {Math.min(PAGE, remaining)} more</button>
}

function fieldName(key: string) {
  // Quote punctuation and control characters, including the empty key, like the source.
  return /^[A-Za-z_][A-Za-z0-9_]*$/.test(key) ? key : JSON.stringify(key)
}

function Entries({ value }: { value: Value[] | Record<string, Value> }) {
  const [limit, setLimit] = useState(PAGE)
  const fields = useMemo(() => Object.entries(value), [value])
  return <div className="bb-json-entries">
    {fields.slice(0, limit).map(([key, item]) => (
      <Field key={key} name={Array.isArray(value) ? `[${key}]` : fieldName(key.slice(key.indexOf(':') + 1))} value={item} />
    ))}
    <More remaining={fields.length - limit} onClick={() => setLimit(count => count + PAGE)} />
  </div>
}

function Scalar({ value }: { value: Exclude<Value, Value[] | Record<string, Value>> }) {
  return <code>{value instanceof NumericLiteral ? value.source : JSON.stringify(value)}</code>
}

function Field({ name, value }: { name: string; value: Value }) {
  const [open, setOpen] = useState(false)
  const field = <span className="bb-json-key">{name}</span>
  if (isCollection(value)) {
    return <details onToggle={event => setOpen(event.currentTarget.open)}>
      <summary>{field}<span className="bb-muted">{collectionSize(value)}</span></summary>
      {open && <Entries value={value} />}
    </details>
  }
  return <div className="bb-json-field">{field}<Scalar value={value} /></div>
}

function SourceNotice({ message, content }: { message: string; content: string }) {
  return <><p className="bb-feedback" role="status">{message}</p><pre className="bb-pre">{content}</pre></>
}

function JsonLine({ content, number }: { content: string; number: number }) {
  const parsed = useMemo(() => parseValue(content), [content])
  const label = `Line ${number}`
  return 'error' in parsed
    ? <SourceNotice message={`${label} · ${parsed.error}`} content={content} />
    : <Field name={label} value={parsed.value} />
}

function JsonLines({ content, truncated }: { content: string; truncated: boolean }) {
  const [limit, setLimit] = useState(PAGE)
  const { lines, tail } = useMemo(() => {
    const lines = content.split(/\r?\n/)
    // Only newline-terminated records are known to be complete at a byte cutoff.
    let tail = ''
    if (truncated || lines[lines.length - 1] === '') tail = lines.pop() ?? ''
    return { lines, tail }
  }, [content, truncated])
  return <section className="bb-json-view" aria-label="Formatted JSON Lines">
    <div className="bb-json-heading">JSON Lines <span className="bb-muted">· {countLabel(lines.length, 'line')}{truncated ? ' in preview' : ''}</span></div>
    <div className="bb-json-entries">
      {lines.slice(0, limit).map((line, index) => <JsonLine key={index} content={line} number={index + 1} />)}
      <More remaining={lines.length - limit} onClick={() => setLimit(count => count + PAGE)} />
    </div>
    {truncated && (tail
      ? <SourceNotice message={`Line ${lines.length + 1} reaches the preview limit. Showing the available source.`} content={tail} />
      : <p className="bb-feedback" role="status">This file continues beyond the preview limit.</p>)}
  </section>
}

export default function JsonPreview({ content, truncated, jsonLines = false }: { content: string; truncated: boolean; jsonLines?: boolean }) {
  const result = useMemo(() => {
    if (jsonLines) return null
    if (truncated) return { error: 'This JSON preview is truncated. The available source is shown below.' }
    return parseValue(content)
  }, [content, truncated, jsonLines])
  if (!result) return <JsonLines content={content} truncated={truncated} />
  if ('error' in result) return <SourceNotice message={result.error} content={content} />
  const { value } = result
  return <section className="bb-json-view" aria-label="Formatted JSON">
    {isCollection(value) ? <>
      <div className="bb-json-heading">{Array.isArray(value) ? 'Array' : 'Object'} <span className="bb-muted">· {collectionSize(value)}</span></div>
      <Entries value={value} />
    </> : <Scalar value={value} />}
  </section>
}
