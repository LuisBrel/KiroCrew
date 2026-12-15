import { useState } from 'react'
import SomaticModal from './SomaticModal'
import type { SomaticState } from '../types'
import { EXERCISE_CATALOG } from '../workoutProgram'
import { PlateMealIcon, TrainNavIcon, TrashIcon, WaterDropIcon } from './SomaticIcons'

interface Props {
  state: SomaticState
  onRemove: (endpoint: string, id: string) => Promise<void>
}

export default function DayJournal({ state, onRemove }: Props) {
  const [selectedPhoto, setSelectedPhoto] = useState<string | null>(null)
  const [confirm, setConfirm] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const entries = [
    ...state.food_today.map(f => ({
      photo: f.photo_uri?.startsWith('/apps/somatic/api/uploads/meals/') ? f.photo_uri : null, id: f.id, time: f.timestamp, endpoint: 'food/delete', Icon: PlateMealIcon,
      name: f.items?.map(i => (i.grams ? i.grams + ' g ' : '') + i.name).join(', ') || f.meal_slot.replaceAll('_', ' '),
      detail: Math.round(f.total_kcal) + ' kcal · ' + Math.round(f.total_protein_g) + ' g protein',
    })),
    ...state.water_today.map(w => ({
      photo: null, id: w.id, time: w.timestamp, endpoint: 'water/delete', Icon: WaterDropIcon,
      name: w.beverage_type.replaceAll('_', ' '), detail: w.amount_ml + ' ml',
    })),
    ...state.workouts_14d.filter(w => w.date === state.today).map(w => ({
      photo: null, id: w.id, time: w.created_at ?? '', endpoint: 'workout/delete', Icon: TrainNavIcon,
      name: w.exercises?.map(e => e.name).filter(Boolean).join(', ') ||
        EXERCISE_CATALOG.find(e => e.id === w.exercise_id)?.name || w.modality.replaceAll('_', ' '),
      detail: [w.duration_min + ' min', ...((w.exercises ?? []).map(e =>
        e.sets && e.reps
          ? ((w.exercises?.length ?? 0) > 1 && e.name ? e.name + ': ' : '') + e.sets + ' × ' + e.reps + (e.weight_kg ? ' at ' + e.weight_kg + ' kg' : '')
          : ''
      ).filter(Boolean))].join(' · '),
    })),
  ].sort((a, b) => b.time.localeCompare(a.time))

  return <section className="somatic-journal">
    <h2>Day log <span>{entries.length}</span></h2>
    {!entries.length && <p>Your meals, drinks and activities will appear here as you log them.</p>}
    {entries.map(({ id, endpoint, Icon, name, detail, photo }) => <article key={id}>
      {photo ? <button className="somatic-photo-thumb" aria-label={'View photo of ' + name} onClick={() => setSelectedPhoto(photo)}>
        <img src={photo} alt="" width="48" height="48" loading="lazy" />
      </button> : <Icon size={20}/>}<div><strong>{name}</strong><small>{detail}</small></div>
      {confirm === id ? <>
        <button className="somatic-chip" disabled={busy} onClick={async () => {
          setBusy(true)
          try { await onRemove(endpoint, id); setConfirm(null) } catch { /* The diary displays the error. */ }
          finally { setBusy(false) }
        }}>Remove</button>
        <button className="somatic-chip" disabled={busy} onClick={() => setConfirm(null)}>Keep</button>
      </> : <button className="somatic-icon-btn" aria-label={'Remove ' + name} onClick={() => setConfirm(id)}><TrashIcon size={15}/></button>}
    </article>)}
    <SomaticModal open={Boolean(selectedPhoto)} title="Meal photo" onClose={() => setSelectedPhoto(null)}>
      {selectedPhoto && <img src={selectedPhoto} alt="Saved meal" style={{ width: '100%', maxHeight: '65dvh', objectFit: 'contain' }} />}
    </SomaticModal>
  </section>
}

