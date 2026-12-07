import { HistoryDaySummary } from '../types'

interface Props {
  days: HistoryDaySummary[]
  onSelectDate: (date: string) => void
}

export default function HydrationHeatmap({ days, onSelectDate }: Props) {
  const sorted = [...days].sort((a, b) => a.date.localeCompare(b.date))
  const colors = ['#e9eee8', '#c7ddce', '#91bea5', '#599679', '#306a50']
  // History omits dates without activity. Retain their calendar positions.
  const latest = sorted.at(-1)?.date
  const latestMs = latest ? Date.parse(`${latest}T00:00:00Z`) : 0
  const cutoffMs = latestMs - 89 * 86400000
  const visible = sorted.filter((day) => Date.parse(`${day.date}T00:00:00Z`) >= cutoffMs)
  const firstMs = visible.length ? Date.parse(`${visible[0].date}T00:00:00Z`) : 0
  const span = visible.length ? Math.round((latestMs - firstMs) / 86400000) + 1 : 0
  return (
    <div className="somatic-card">
      <h3 className="somatic-serif">Hydration history</h3>
      {sorted.length === 0 ? <p>No daily hydration data yet.</p> : (
        <>
          <p style={{ fontSize: 11, color: 'var(--s-muted)' }}>Select a day to view its log. Darker squares indicate more water; blank spaces have no daily history. Showing up to 90 calendar days.</p>
          <svg role="group" aria-label="Daily water intake" viewBox={`0 0 210 ${Math.ceil(span / 7) * 30}`} style={{ width: '100%', maxWidth: 350 }}>
            {visible.map((day) => {
              const index = Math.round((Date.parse(`${day.date}T00:00:00Z`) - firstMs) / 86400000)
              const level = [1, 1500, 2500, 3500].filter((threshold) => day.water_ml >= threshold).length
              return <rect key={day.date} data-date={day.date} x={(index % 7) * 30} y={Math.floor(index / 7) * 30} width="26" height="26" rx="4" fill={colors[level]} role="button" tabIndex={0} aria-label={`${day.date}: ${day.water_ml} ml`} onClick={() => onSelectDate(day.date)} onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); onSelectDate(day.date) } }}><title>{`${day.date}: ${day.water_ml} ml`}</title></rect>
            })}
          </svg>
        </>
      )}
    </div>
  )
}
