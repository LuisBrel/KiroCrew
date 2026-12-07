import React, { useEffect, useId, useRef, useState } from 'react'
import { CATALOG_CATEGORIES, FoodDbEntry } from '../nutritionDb'
import { CatalogCategory, LabelAdditive, VisionLabelNutrition, VisionMode, VisionRequest } from '../types'
import { CameraUploadIcon, getFoodIcon } from './SomaticIcons'

const DENSITIES = [
  ['kcal_per_100g', 'kcal', 1000], ['protein_per_100g', 'Protein (g)', 100],
  ['carbs_per_100g', 'Carbs (g)', 100], ['fat_per_100g', 'Fat (g)', 100],
  ['sfa_per_100g', 'SFA (g)', 100], ['fiber_per_100g', 'Fiber (g)', 100],
  ['total_sugar_per_100g', 'Sugars (g)', 100], ['sodium_mg_per_100g', 'Sodium (mg)', 40000],
  ['salt_g_per_100g', 'EU salt (g)', 100], ['added_sugar_per_100g', 'Added sugar (g)', 100],
  ['soluble_fiber_per_100g', 'Soluble fiber (g)', 100], ['epa_dha_mg_per_100g', 'EPA/DHA (mg)', 100000],
] as const

export const FOOD_CATEGORIES = [
  { id: 'grains_tubers', label: 'Tubers' }, { id: 'proteins', label: 'Proteins' },
  { id: 'legumes_dips', label: 'Legumes' }, { id: 'vegetables', label: 'Veg' },
  { id: 'fats_seeds', label: 'Fats' }, { id: 'supplements', label: 'Supps' },
] as const

const MICROS = [
  ['magnesium_mg', 'Magnesium (mg)'], ['potassium_mg', 'Potassium (mg)'], ['iron_mg', 'Iron (mg)'],
  ['zinc_mg', 'Zinc (mg)'], ['folate_mcg', 'Folate (µg)'], ['vitamin_b12_mcg', 'B12 (µg)'],
  ['choline_mg', 'Choline (mg)'], ['vitamin_c_mg', 'Vitamin C (mg)'], ['vitamin_d_mcg', 'Vitamin D (µg)'],
  ['calcium_mg', 'Calcium (mg)'], ['selenium_mcg', 'Selenium (µg)'],
] as const

type Photo = { image: string; mime: string; name: string }
type Shot = 'nutrition' | 'ingredients'
type DensityKey = typeof DENSITIES[number][0]
type Fields = Partial<Record<DensityKey, string>>
type Stage = 'capture' | 'parsing' | 'verify'
type Persist = (payload: Record<string, unknown>) => Promise<void>
const MIME_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/heic']

// Match the English names and aliases accepted by backend/plan_engine.py.
const ADDITIVES = [
  ['E202', 'Potassium sorbate', 'preservative', 'sorbato potasico', 'sorbato de potasio'],
  ['E300', 'Ascorbic acid', 'antioxidant', 'acido ascorbico'],
  ['E304', 'Ascorbyl palmitate', 'antioxidant'],
  ['E306', 'Tocopherols', 'antioxidant'],
  ['E322', 'Soy lecithin', 'emulsifier', 'lecithin', 'lecitina'],
  ['E330', 'Citric acid', 'acidity regulator', 'acido citrico'],
  ['E392', 'Rosemary extract', 'antioxidant'],
  ['E407', 'Carrageenan', 'gum', 'carragenano', 'carragenina'],
  ['E414', 'Gum arabic', 'gum'],
  ['E415', 'Xanthan gum', 'gum', 'goma xantana'],
  ['E422', 'Glycerin', 'humectant'],
  ['E471', 'Mono- and diglycerides', 'emulsifier'],
  ['E500', 'Sodium carbonate', 'acidity regulator'],
  ['E516', 'Calcium sulfate', 'firming agent'],
  ['E900', 'Dimethylpolysiloxane', 'antifoaming agent'],
  ['E950', 'Acesulfame K', 'sweetener', 'acesulfamo k'],
  ['E955', 'Sucralose', 'sweetener', 'sucralosa'],
] as const
const additiveText = (text: string) => text.normalize('NFKD').replace(/[^\x00-\x7f]/g, '').toLowerCase()
const additiveTerms = ADDITIVES.map(([code, name, category, ...aliases]) => ({
  code, name, category,
  match: new RegExp('\\b(?:' + [name.toLowerCase(), ...aliases]
    .map((term) => term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')\\b'),
}))
const additiveDetails = new Map<string, LabelAdditive>(additiveTerms.map(({ code, name, category }) => [code, { code, name, category }]))

function convertedDensity(value: string, factor: number, precision: number) {
  if (value === '') return undefined
  const converted = Number(value) * factor
  return Number.isFinite(converted) ? String(Number(converted.toFixed(precision))) : undefined
}

const identityWords = (name: string) => name.toLowerCase().normalize('NFD')
  .replace(/[\u0300-\u036f]/g, '').match(/[a-z0-9]+/g) ?? []

function similarFood(name: string, foods: FoodDbEntry[]) {
  const tokens = identityWords(name)
  if (tokens.join('').length < 4) return undefined
  const unique = new Set(tokens)
  return foods.map((food) => {
    const candidate = new Set(identityWords(food.pickerName ?? food.name))
    const shared = [...unique].filter((word) => candidate.has(word)).length
    return { food, score: shared / new Set([...unique, ...candidate]).size }
  }).filter(({ score }) => score >= 0.66).sort((a, b) => b.score - a.score)[0]?.food
}

function editableAdditives(raw: string, parsed: LabelAdditive[], original: string) {
  const normalized = additiveText(raw)
  const codes = new Set([...raw.matchAll(/\bE[ -]?([0-9]{3,4}[A-Z]?)\b/gi)].map((match) => `E${match[1].toUpperCase()}`))
  for (const { code, match } of additiveTerms) {
    if (match.test(normalized)) codes.add(code)
  }
  const additives = new Map(parsed
    .filter((item) => raw === original || codes.has(item.code) || (item.name && normalized.includes(additiveText(item.name))))
    .map((item) => [item.code, item]))
  for (const code of codes) {
    if (!additives.has(code)) additives.set(code, additiveDetails.get(code) ?? { code, name: code })
  }
  return [...additives.values()]
}

export default function LabelCapture({
  foods,
  seed,
  onAnalyze,
  onSave,
  onLogOnce,
  onUploadLabel,
  onComplete,
}: {
  foods: FoodDbEntry[]
  seed: VisionLabelNutrition | null
  onAnalyze: (request: VisionRequest) => Promise<VisionLabelNutrition | null>
  onSave?: Persist
  onLogOnce: Persist
  onUploadLabel?: Persist
  onComplete: () => void
}) {
  const id = useId()
  const camera = useRef<HTMLInputElement>(null)
  const upload = useRef<HTMLInputElement>(null)
  const webcam = useRef<HTMLVideoElement>(null)
  const mounted = useRef(false)
  const [stream, setStream] = useState<MediaStream | null>(null)
  const [startingCamera, setStartingCamera] = useState(false)
  const [stage, setStage] = useState<Stage>(seed ? 'verify' : 'capture')
  const [shot, setShot] = useState<Shot>('nutrition')
  const [photos, setPhotos] = useState<Partial<Record<Shot, Photo>>>({})
  const [mode, setMode] = useState<VisionMode>('label')
  const [reading, setReading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [name, setName] = useState('')
  const [brand, setBrand] = useState('')
  const [store, setStore] = useState('')
  const [category, setCategory] = useState<CatalogCategory>('protein')
  const [pack, setPack] = useState('100')
  const [eaten, setEaten] = useState('')
  const [densities, setDensities] = useState<Fields>({})
  const [lowConfidence, setLowConfidence] = useState<string[]>([])
  const [micros, setMicros] = useState<Record<string, string>>({})
  const [ingredients, setIngredients] = useState('')
  const [originalIngredients, setOriginalIngredients] = useState('')
  const [parsedAdditives, setParsedAdditives] = useState<LabelAdditive[]>([])
  const [nova, setNova] = useState<number | null>(null)
  const [novaFromOcr, setNovaFromOcr] = useState(false)
  const [rationale, setRationale] = useState('')
  const [verificationNotice, setVerificationNotice] = useState('')
  const [duplicateChoice, setDuplicateChoice] = useState<{ candidate: string; update: boolean } | null>(null)

  const fill = (label: VisionLabelNutrition | null) => {
    setName(label?.product_name ?? '')
    setBrand(label?.brand ?? '')
    setStore(label?.default_store ?? '')
    setCategory(label?.category ?? 'protein')
    setPack(String(label?.default_pack_grams ?? label?.serving_grams ?? 100))
    setEaten(label ? String(label.serving_grams) : '')
    setDensities(Object.fromEntries(DENSITIES.map(([key]) => [key, String(label?.[key] ?? '')])))
    setLowConfidence(label?.low_confidence_fields ?? [])
    setMicros(Object.fromEntries(Object.entries(label?.micronutrients_per_100g ?? {}).map(([key, value]) => [key, String(value)])))
    setIngredients(label?.ingredients_text ?? '')
    setOriginalIngredients(label?.ingredients_text ?? '')
    setParsedAdditives(label?.additives ?? [])
    setNova(label?.nova_group ?? null)
    setNovaFromOcr(label?.nova_group != null)
    setRationale(label?.nova_rationale ?? '')
    setDuplicateChoice(null)
  }

  useEffect(() => {
    mounted.current = true
    return () => { mounted.current = false }
  }, [])

  useEffect(() => {
    if (!stream) return
    if (webcam.current) webcam.current.srcObject = stream
    return () => stream.getTracks().forEach((track) => track.stop())
  }, [stream])

  useEffect(() => {
    if (seed) {
      fill(seed)
      setStage('verify')
    }
  }, [seed])

  useEffect(() => {
    if (stage !== 'parsing') return
    const timer = window.setInterval(() => setProgress((step) => Math.min(step + 1, 2)), 700)
    return () => window.clearInterval(timer)
  }, [stage])

  const attach = (file?: File) => {
    if (!file) return
    if (!MIME_TYPES.includes(file.type) || file.size > 8 * 1024 * 1024) {
      setError('Choose a JPEG, PNG, WebP or HEIC image up to 8 MiB.')
      return
    }
    setError('')
    setReading(true)
    setStream(null)
    const targetShot = shot
    const reader = new FileReader()
    reader.onload = () => {
      if (!mounted.current) return
      if (typeof reader.result === 'string') {
        const image = reader.result
        setPhotos((previous) => ({ ...previous, [targetShot]: { image, mime: file.type, name: file.name } }))
      }
      setReading(false)
    }
    reader.onerror = () => {
      if (!mounted.current) return
      setError('Could not read the photo.')
      setReading(false)
    }
    reader.readAsDataURL(file)
  }

  const openCamera = async () => {
    if (!navigator.mediaDevices?.getUserMedia || !window.matchMedia?.('(pointer: fine)').matches) {
      camera.current?.click()
      return
    }
    setStartingCamera(true)
    setError('')
    try {
      const media = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: 'environment' } }, audio: false })
      if (mounted.current) setStream(media)
      else media.getTracks().forEach((track) => track.stop())
    } catch {
      if (mounted.current) setError('Camera unavailable. Upload or paste a photo to continue.')
    } finally {
      if (mounted.current) setStartingCamera(false)
    }
  }

  const captureFrame = () => {
    const video = webcam.current
    if (!video?.videoWidth) return
    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    canvas.getContext('2d')?.drawImage(video, 0, 0)
    canvas.toBlob((blob) => {
      if (!mounted.current) return
      setStream(null)
      if (blob) attach(new File([blob], `${shot}.jpg`, { type: 'image/jpeg' }))
      else setError('Could not capture a frame.')
    }, 'image/jpeg', 0.9)
  }

  const primary = photos.nutrition
  const secondary = photos.ingredients
  const photoFields = primary ? {
    image_base64: primary.image, mime_type: primary.mime,
    ...(secondary ? { ingredients_image_base64: secondary.image, ingredients_mime_type: secondary.mime } : {}),
  } : null

  const parse = async () => {
    if (!photoFields || reading || stream || stage === 'parsing') return
    setError('')
    setProgress(0)
    setStage('parsing')
    try {
      const label = await onAnalyze({
        mode, image_base64: photoFields.image_base64, mime_type: photoFields.mime_type,
        ...(mode === 'label' ? photoFields : {}),
      })
      if (mode === 'label') {
        fill(label)
        setVerificationNotice(label ? '' : 'Local label reading was unavailable. Enter the values shown on the package.')
        setStage('verify')
      } else {
        setStage('capture')
      }
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Could not analyze the photo.')
      setStage('capture')
    }
  }

  const duplicate = similarFood(name.trim(), foods)
  const duplicateResolved = duplicate && duplicateChoice?.candidate === duplicate.id ? duplicateChoice : null
  const additives = editableAdditives(ingredients, parsedAdditives, originalIngredients)
  const CategoryIcon = getFoodIcon(undefined, category)
  const save = async (toCatalog: boolean) => {
    if (busy || !name.trim() || !pack) return
    const persist = toCatalog ? onSave : onLogOnce
    if (!persist || (toCatalog && duplicate && !duplicateResolved)) return
    setBusy(true)
    setError('')
    try {
      const sodium = densities.sodium_mg_per_100g || convertedDensity(densities.salt_g_per_100g ?? '', 400, 2)
      await persist({
        name: name.trim(), brand: brand.trim(), default_store: store.trim(), category,
        default_pack_grams: Number(pack), grams: Number(eaten || pack),
        ingredients_text: ingredients.trim(), nova_group: nova, additives,
        micronutrients_per_100g: Object.fromEntries(Object.entries(micros)
          .filter(([, value]) => value !== '').map(([key, value]) => [key, Number(value)])),
        ...Object.fromEntries(DENSITIES
          .filter(([key]) => key !== 'salt_g_per_100g' && key !== 'sodium_mg_per_100g' && densities[key])
          .map(([key]) => [key, Number(densities[key])])),
        ...(sodium === undefined ? {} : { sodium_mg_per_100g: Number(sodium) }),
        ...(toCatalog && duplicateResolved?.update ? { food_id: duplicateResolved.candidate } : {}),
        ...(toCatalog && photoFields ? photoFields : {}),
        source: primary && mode === 'label' ? 'label_scan' : 'custom', save_to_catalog: toCatalog, log_meal: true,
      })
      onComplete()
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Could not log the label.')
    } finally {
      setBusy(false)
    }
  }

  if (stage === 'parsing') {
    return (
      <section className="somatic-label-flow" aria-label="Reading photos" aria-busy="true">
        <div className="somatic-label-thumbnails">
          {[primary, mode === 'label' ? secondary : null].map((photo, i) => photo && (
            <div key={i} className="somatic-label-scanning"><img src={photo.image} alt={i ? 'Ingredients photo' : 'Nutrition photo'} /></div>
          ))}
        </div>
        <ol className="somatic-scan-steps" aria-label="Label reading stages">
          {(mode === 'label' ? [
            'Reading nutrition table', 'Extracting ingredients and E-numbers', 'Classifying NOVA group',
          ] : ['Reading photo']).map((label, index) => (
            <li key={label} aria-current={index === progress ? 'step' : undefined}>
              <span aria-hidden="true">{index < progress ? '✓' : '·'}</span> {label}
            </li>
          ))}
        </ol>
      </section>
    )
  }

  if (stage === 'capture') {
    return (
      <section className="somatic-label-flow" onPaste={(event) => {
        const file = Array.from(event.clipboardData.items).find((item) => item.type.startsWith('image/'))?.getAsFile()
        if (file) { event.preventDefault(); attach(file) }
      }}>
        <div className="somatic-label-header">
          {mode === 'label' && (
            <div className="somatic-inline-options" aria-label="Photo side">
              <button type="button" aria-pressed={shot === 'nutrition'} disabled={reading} onClick={() => setShot('nutrition')}>Nutrition Table</button>
              <button type="button" aria-pressed={shot === 'ingredients'} disabled={reading} onClick={() => setShot('ingredients')}>+ Ingredients List</button>
            </div>
          )}
          <select className="somatic-select somatic-scan-mode" aria-label="Vision scan mode" value={mode} onChange={(event) => {
            setMode(event.target.value as VisionMode)
            setStream(null)
            setShot('nutrition')
          }}>
            <option value="label">Food label</option><option value="meal">Plate photo</option>
            <option value="water">Water photo</option><option value="scale">Scale photo</option>
          </select>
        </div>
        <div className="somatic-label-dropzone" tabIndex={0} aria-label="Photo capture. Paste an image here." onDragOver={(event) => event.preventDefault()} onDrop={(event) => {
          event.preventDefault()
          if (!reading) attach(event.dataTransfer.files[0])
        }}>
          <input ref={upload} type="file" accept={MIME_TYPES.join(',')} hidden onChange={(event) => {
            attach(event.target.files?.[0]); event.target.value = ''
          }} />
          <input ref={camera} type="file" accept="image/*" capture="environment" hidden onChange={(event) => {
            attach(event.target.files?.[0]); event.target.value = ''
          }} />
          <div className="somatic-label-thumbnails">
            {([primary, mode === 'label' ? secondary : null] as const).map((photo, i) => photo && (
              <figure key={i}><img src={photo.image} alt={i ? 'Ingredients photo' : 'Nutrition photo'} /><figcaption>{i ? 'Ingredients' : 'Nutrition'}</figcaption></figure>
            ))}
          </div>
          {stream && <video className="somatic-label-webcam" ref={webcam} autoPlay muted playsInline aria-label="Camera preview" />}
          <div className="somatic-inline-options">
            {stream ? (
              <>
                <button type="button" className="somatic-btn-primary" onClick={captureFrame}>Capture Photo</button>
                <button type="button" className="somatic-btn" onClick={() => setStream(null)}>Close Camera</button>
              </>
            ) : (
              <>
                <button type="button" className="somatic-btn" disabled={reading || startingCamera} onClick={() => void openCamera()}><CameraUploadIcon size={16} /> {mode === 'label' ? 'Scan Label' : 'Take Photo'}</button>
                <button type="button" className="somatic-btn" disabled={reading || startingCamera} onClick={() => upload.current?.click()}>Upload Photo</button>
              </>
            )}
          </div>
          <small>Drop or paste a photo to attach it.</small>
        </div>
        <div className="somatic-label-header">
          <button type="button" className="somatic-btn-ghost" disabled={startingCamera} onClick={() => {
            fill(null); setError(''); setStream(null); setVerificationNotice(''); setStage('verify')
          }}>Manual blank entry →</button>
          <button type="button" className="somatic-btn-primary" disabled={!primary || reading || Boolean(stream) || startingCamera} onClick={() => void parse()}>{mode === 'label' ? 'Parse Label' : 'Analyze Photo'}</button>
        </div>
        {onUploadLabel && photoFields && mode === 'label' && (
          <button type="button" className="somatic-btn-ghost" disabled={busy || reading} onClick={async () => {
            setBusy(true)
            try {
              await onUploadLabel({ food_name: 'Custom Label', ...photoFields, log_meal: false })
              onComplete()
            } catch (failure) {
              setError(failure instanceof Error ? failure.message : 'Could not queue the photo.')
            } finally { setBusy(false) }
          }}>Save photo for review</button>
        )}
        {error && <p className="somatic-banner-rust" role="alert">{error}</p>}
      </section>
    )
  }

  const numericField = (label: string, value: string, update: (value: string) => void, max: number, low = false, min = 0, required = false) => (
    <label className="somatic-field-grow">
      <span className="somatic-field-label">{label}</span>
      <input type="number" step="any" min={min} max={max} required={required} inputMode="decimal" value={value} onChange={(event) => update(event.target.value)}
        className={`somatic-input somatic-mono ${low ? 'somatic-ocr-uncertain' : ''}`} aria-describedby={low ? `${id}-uncertain` : undefined} />
    </label>
  )
  return (
    <form className="somatic-label-flow" onSubmit={(event) => {
      event.preventDefault()
      const submitter = (event.nativeEvent as SubmitEvent).submitter
      void save(submitter ? submitter.getAttribute('value') !== 'once' : Boolean(onSave))
    }}>
      <div className="somatic-label-header">
        <h3 className="somatic-serif">Verify label</h3>
        <button type="button" className="somatic-btn-ghost" onClick={() => { setStage('capture'); setError('') }}>Back to photos</button>
      </div>
      {verificationNotice && <p className="somatic-banner-amber" role="status">{verificationNotice}</p>}
      <div className="somatic-grid-2">
        <label className="somatic-field-grow somatic-label-name"><span className="somatic-field-label">Product name</span><input required maxLength={160} className="somatic-input" value={name} onChange={(event) => setName(event.target.value)} /></label>
        <label className="somatic-field-grow"><span className="somatic-field-label">Brand</span><input maxLength={120} className="somatic-input" value={brand} onChange={(event) => setBrand(event.target.value)} /></label>
        <label className="somatic-field-grow"><span className="somatic-field-label">Store</span><input maxLength={120} className="somatic-input" value={store} onChange={(event) => setStore(event.target.value)} /></label>
        <label className="somatic-field-grow"><span className="somatic-field-label">Category</span><span className="somatic-category-preview"><CategoryIcon size={18} /><select className="somatic-select" value={category} onChange={(event) => setCategory(event.target.value as CatalogCategory)}>
          {Object.entries(CATALOG_CATEGORIES).map(([key, value]) => <option key={key} value={key}>{FOOD_CATEGORIES.find((item) => item.id === value)?.label}</option>)}
        </select></span></label>
        {numericField('Default serving / pack (g)', pack, setPack, 5000, false, 1, true)}
        {numericField('Eaten weight (g)', eaten, setEaten, 5000, false, 0.1)}
      </div>
      <fieldset className="somatic-label-fieldset">
        <legend>Nutrition per 100g</legend>
        {lowConfidence.length > 0 && <small id={`${id}-uncertain`}>Check fields outlined in rust against the package.</small>}
        <div className="somatic-label-nutrients">
          {DENSITIES.map(([key, label, max]) => (
            <React.Fragment key={key}>{numericField(label, densities[key] ?? '', (value) => {
              const sodium = key === 'salt_g_per_100g' ? convertedDensity(value, 400, 2) : undefined
              const salt = key === 'sodium_mg_per_100g' ? convertedDensity(value, 1 / 400, 5) : undefined
              setDensities((previous) => ({
                ...previous, [key]: value,
                ...(sodium === undefined ? {} : { sodium_mg_per_100g: sodium }),
                ...(salt === undefined ? {} : { salt_g_per_100g: salt }),
              }))
              setLowConfidence((fields) => fields.filter((field) => field !== key && !(sodium !== undefined && field === 'sodium_mg_per_100g')))
            }, max, lowConfidence.includes(key))}</React.Fragment>
          ))}
        </div>
        <details>
          <summary>Micronutrients</summary>
          <div className="somatic-label-nutrients">
            {MICROS.map(([key, label]) => <React.Fragment key={key}>{numericField(label, micros[key] ?? '', (value) => setMicros((previous) => ({ ...previous, [key]: value })), 100000)}</React.Fragment>)}
          </div>
        </details>
      </fieldset>
      <section className="somatic-label-audit" aria-label="NOVA and additives">
        <label className="somatic-label-header">
          <span className="somatic-nova-pill" data-nova={nova ?? 0}>{nova ? `NOVA ${nova}` : 'NOVA unknown'}</span>
          <select aria-label="NOVA group" className="somatic-select" value={nova ?? ''} onChange={(event) => {
            setNova(Number(event.target.value) || null); setNovaFromOcr(false); setRationale('')
          }}>
            <option value="">Unknown</option><option value="1">1 · Minimally processed</option><option value="2">2 · Culinary ingredient</option>
            <option value="3">3 · Processed</option><option value="4">4 · Ultra-processed</option>
          </select>
        </label>
        {rationale && <small>{rationale}</small>}
        <div className="somatic-additive-chips">{additives.map((item) => <span className="somatic-chip" key={item.code}>{item.code}{item.name !== item.code ? ` · ${item.name}` : ''}{item.category ? ` · ${item.category}` : ''}</span>)}</div>
        <details>
          <summary>Raw ingredients {additives.length > 0 && `· ${additives.length} additives`}</summary>
          <label className="somatic-field-grow"><span className="somatic-field-label">Ingredients as printed</span><textarea maxLength={8000} rows={3} className="somatic-input" value={ingredients} onChange={(event) => {
            setIngredients(event.target.value)
            setRationale('')
            if (novaFromOcr) { setNova(null); setNovaFromOcr(false) }
          }} /></label>
        </details>
      </section>
      {onSave && duplicate && (
        <div className="somatic-banner-amber">
          Similar item: <strong>{duplicate.pickerName ?? duplicate.name}</strong>
          <div className="somatic-inline-options" aria-label="Similar food action">
            <button type="button" aria-pressed={duplicateResolved?.update === true} onClick={() => setDuplicateChoice({ candidate: duplicate.id, update: true })}>Update existing</button>
            <button type="button" aria-pressed={duplicateResolved?.update === false} onClick={() => setDuplicateChoice({ candidate: duplicate.id, update: false })}>Save as new</button>
          </div>
        </div>
      )}
      {error && <p className="somatic-banner-rust" role="alert">{error}</p>}
      <div className="somatic-label-actions">
        {onSave && <button type="submit" value="save" className="somatic-btn-primary" disabled={busy || !name.trim() || Boolean(duplicate && !duplicateResolved)}>Save to Food DB &amp; Log</button>}
        <button type="submit" value="once" className="somatic-btn" disabled={busy || !name.trim()}>Log Once (Don’t Save)</button>
      </div>
    </form>
  )
}
