import React, { useEffect, useMemo, useRef, useState } from 'react'
import { BLUEPRINT_MEALS, BlueprintMeal, CatalogFood, PlanMealEntry, VisionAnalysisResponse, VisionRequest } from '../types'
import { FoodCategory, FoodDbEntry, ScaledFoodItem, buildFoodDatabase, scaleFoodEntry } from '../nutritionDb'
import { prepareMealPhoto } from '../mealPhoto'
import SomaticModal from './SomaticModal'
import LabelCapture, { FOOD_CATEGORIES } from './LabelCapture'
import {
  CameraUploadIcon,
  CoffeeCupIcon,
  MealBowlIcon,
  MealCustomIcon,
  MealEggsIcon,
  MealPlateIcon,
  MealShakerIcon,
  getFoodIcon,
  PlateMealIcon,
  ScaleIcon,
  TeaLeafIcon,
  WaterDropIcon,
} from './SomaticIcons'

interface Props {
  open: boolean
  initialFoodId?: string | null
  initialGrams?: number
  initialTab?: 'water' | 'blueprint' | 'manual' | 'photo'
  plannedMealsToday?: PlanMealEntry[]
  customFoods?: CatalogFood[]
  onLogPlannedMeal?: (mealEntryId: number) => Promise<void | { foodLogId?: string }>
  onUndoPlannedMeal?: (foodLogId: string) => Promise<void>
  onSaveLabel?: (payload: Record<string, unknown>) => Promise<void>
  onClose: () => void
  onLogWater: (amountMl: number, beverageType: string) => Promise<void>
  onLogFood: (payload: Record<string, unknown>) => Promise<void>
  onUploadLabel?: (payload: Record<string, unknown>) => Promise<void>
  onAnalyzeVision?: (payload: VisionRequest) => Promise<VisionAnalysisResponse>
}

const CATEGORIES = [{ id: 'all', label: 'All' }, ...FOOD_CATEGORIES] as const

function mealIcon(meal: PlanMealEntry) {
  const ids = meal.items.map((item) => item.food_id).join(' ')
  if (/egg/.test(ids)) return MealEggsIcon
  if (/whey/.test(ids)) return MealShakerIcon
  if (/skyr|yogurt|kefir/.test(ids)) return MealBowlIcon
  return meal.items.some((item) => /^(custom|label)_/.test(item.food_id)) || !meal.items.length ? MealCustomIcon : MealPlateIcon
}

function weightRange(food: FoodDbEntry) {
  if (food.category === 'supplements' || food.category === 'fats_seeds') return { max: 60, step: 1 }
  if (food.category === 'proteins' || food.category === 'legumes_dips') return { max: 400, step: 5 }
  return { max: 600, step: 5 }
}

const FRIDGE_QUICK_PICKS = [
  { id: 'potato_oven_190c', label: 'Baby Potatoes' },
  { id: 'baby_tomatoes', label: 'Baby Tomatoes' },
  { id: 'lidl_hummus_clasico', label: 'Lidl Hummus' },
  { id: 'eggs_whole_cooked', label: 'Whole Eggs' },
  { id: 'milbona_skyr_natural', label: 'Skyr' },
  { id: 'wellmix_clear_whey_peach', label: 'WellMix Clear Whey' },
  { id: 'altapharma_omega3_algenoel', label: 'Omega-3 Algenöl' },
  { id: 'quinoa_cooked', label: 'Quinoa' },
]

export default function CameraQuickSheet({
  open,
  initialFoodId,
  initialGrams,
  initialTab = 'manual',
  plannedMealsToday = [],
  customFoods,
  onLogPlannedMeal,
  onUndoPlannedMeal,
  onSaveLabel,
  onClose,
  onLogWater,
  onLogFood,
  onUploadLabel,
  onAnalyzeVision,
}: Props) {
  const [tab, setTab] = useState<'water' | 'blueprint' | 'manual' | 'photo'>(initialTab)
  const [manualMode, setManualMode] = useState<'database' | 'custom'>('database')
  const [category, setCategory] = useState<FoodCategory | 'all'>('all')
  const [searchQuery, setSearchQuery] = useState('')
  const [hasSelection, setHasSelection] = useState(Boolean(initialFoodId))
  const [selectedFoodId, setSelectedFoodId] = useState<string>(initialFoodId || 'potato_oven_190c')
  const [grams, setGrams] = useState<number>(250)
  const [visionModalOpen, setVisionModalOpen] = useState(false)
  const [photoPreview, setPhotoPreview] = useState('')
  const [keepPhoto, setKeepPhoto] = useState(true)
  const [editingPhoto, setEditingPhoto] = useState(false)
  const attachment = keepPhoto && photoPreview ? {
    meal_photo: { image_base64: photoPreview, mime_type: photoPreview.slice(5, photoPreview.indexOf(';')) },
  } : {}
  const [saveError, setSaveError] = useState('')
  const [visionBusy, setVisionBusy] = useState(false)
  const [visionError, setVisionError] = useState<string | null>(null)
  const [visionResult, setVisionResult] = useState<VisionAnalysisResponse | null>(null)
  const [cookedDryChoice, setCookedDryChoice] = useState<'cooked' | 'dry'>('cooked')

  const foods = useMemo(() => buildFoodDatabase(customFoods), [customFoods])
  const initialFood = initialFoodId ? foods.find((food) => food.id === initialFoodId) : undefined
  const weightInput = useRef<HTMLInputElement>(null)
  const [mealSlot, setMealSlot] = useState<'meal_1' | 'meal_2' | 'meal_3' | 'snack'>('meal_2')
  const [plateItems, setPlateItems] = useState<ScaledFoodItem[]>([])
  const [busy, setBusy] = useState(false)
  const [coreVariant, setCoreVariant] = useState(0)
  const [undoMeal, setUndoMeal] = useState<{ entryId: number; logId: string } | null>(null)
  const coreMeal = BLUEPRINT_MEALS[coreVariant]

  useEffect(() => {
    if (!open) return
    setTab(initialTab)
    if (initialFood) {
      setTab('manual')
      setManualMode('database')
      setCategory('all')
      setSearchQuery('')
      setHasSelection(true)
      setSelectedFoodId(initialFood.id)
      setGrams(Math.min(initialGrams ?? initialFood.default_grams, weightRange(initialFood).max))
    }
  }, [open, initialFood, initialGrams, initialTab])

  useEffect(() => {
    if (!undoMeal) return
    const timer = window.setTimeout(() => setUndoMeal(null), 4000)
    return () => window.clearTimeout(timer)
  }, [undoMeal])

  const filteredFoods = useMemo(() => {
    const query = searchQuery.trim().toLowerCase()
    return foods.filter((food) => (category === 'all' || food.category === category) &&
      (!query || [food.name, food.id, food.badge].some((value) => value?.toLowerCase().includes(query))))
  }, [foods, category, searchQuery])

  const selectedFood = foods.find((food) => food.id === selectedFoodId) ?? foods[0]
  const SelectedIcon = getFoodIcon(selectedFood.iconKey, selectedFood.category)
  const currentScaled = useMemo(() => scaleFoodEntry(selectedFood, grams), [selectedFood, grams])

  if (!open) return null

  const nowHour = new Date().getHours()
  const isAfterCaffeineCutoff = nowHour >= 14

  const selectFood = (id: string, preserveFilters = false) => {
    setHasSelection(true)
    setSelectedFoodId(id)
    const entry = foods.find((f) => f.id === id)
    if (entry) {
      setGrams(Math.min(entry.default_grams, weightRange(entry).max))
      if (!preserveFilters) {
        if (category !== 'all' && entry.category !== category) setCategory('all')
        if (searchQuery) setSearchQuery('')
      }
    }
  }

  const toggleCookedDry = (targetState: 'cooked' | 'dry') => {
    if (!selectedFood.pair_id) return
    const isAlreadyDry = selectedFood.id.endsWith('_dry')
    if ((targetState === 'dry' && isAlreadyDry) || (targetState === 'cooked' && !isAlreadyDry)) return
    setSelectedFoodId(selectedFood.pair_id)
  }

  const addCurrentToPlate = () => {
    if (grams <= 0) return
    setPlateItems((prev) => [...prev, currentScaled])
    setHasSelection(false)
    setSearchQuery('')
    setCategory('all')
  }

  const removePlateItem = (idx: number) => {
    setPlateItems((prev) => prev.filter((_, i) => i !== idx))
  }

  const activeItems = hasSelection && grams > 0 ? [...plateItems, currentScaled] : plateItems

  const plateTotals = activeItems.reduce(
    (acc, it) => ({
      kcal: acc.kcal + it.kcal,
      protein_g: acc.protein_g + it.protein_g,
      carbs_g: acc.carbs_g + it.carbs_g,
      fat_g: acc.fat_g + it.fat_g,
      sfa_g: acc.sfa_g + it.sfa_g,
      fiber_g: acc.fiber_g + it.fiber_g,
      soluble_fiber_g: acc.soluble_fiber_g + it.soluble_fiber_g,
      epa_dha_mg: acc.epa_dha_mg + it.epa_dha_mg,
      magnesium_mg: acc.magnesium_mg + it.magnesium_mg,
      potassium_mg: acc.potassium_mg + it.potassium_mg,
      iron_mg: acc.iron_mg + it.iron_mg,
      zinc_mg: acc.zinc_mg + it.zinc_mg,
      folate_mcg: acc.folate_mcg + it.folate_mcg,
      vitamin_b12_mcg: acc.vitamin_b12_mcg + it.vitamin_b12_mcg,
      choline_mg: acc.choline_mg + it.choline_mg,
      vitamin_c_mg: acc.vitamin_c_mg + it.vitamin_c_mg,
      vitamin_d_mcg: acc.vitamin_d_mcg + it.vitamin_d_mcg,
      calcium_mg: acc.calcium_mg + it.calcium_mg,
      selenium_mcg: acc.selenium_mcg + it.selenium_mcg,
    }),
    {
      kcal: 0, protein_g: 0, carbs_g: 0, fat_g: 0, sfa_g: 0, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 0,
      magnesium_mg: 0, potassium_mg: 0, iron_mg: 0, zinc_mg: 0, folate_mcg: 0, vitamin_b12_mcg: 0,
      choline_mg: 0, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 0, selenium_mcg: 0,
    },
  )

  const { max: weightMax, step: weightStep } = weightRange(selectedFood)
  const nativePortions = (selectedFood.portions ?? []).filter((portion) => portion.value <= weightMax)
  const typicalPortion = Math.min(selectedFood.default_grams, weightMax)
  const proportionalGrams = [
    ...[0.5, 1, 1.5, 0.75, 1.25, 2].map((factor) => Math.max(weightStep, Math.min(
      weightMax, Math.round(typicalPortion * factor / weightStep) * weightStep,
    ))),
    ...(typicalPortion < weightStep * 3 ? [weightStep * 2, weightStep * 3] : []),
  ]
  const weightPresets = [...new Map([
    ...nativePortions.map((portion) => ({ ...portion, label: `${portion.label} · ${portion.value}g` })),
    ...[...new Set(proportionalGrams)].filter((value) => !nativePortions.some((portion) => portion.value === value)).slice(0, 3)
      .map((value) => ({ value, label: `${value}g` })),
  ].map((preset) => [preset.value, preset])).values()]

  const logWater = async (ml: number, beverage: string) => {
    if (busy) return
    setSaveError('')
    setBusy(true)
    try {
      await onLogWater(ml, beverage)
      onClose()
    } catch (failure) {
      setSaveError(failure instanceof Error ? failure.message : 'Could not save this entry. Please retry.')
    } finally {
      setBusy(false)
    }
  }

  const submitBlueprint = async (m: BlueprintMeal) => {
    setBusy(true)
    try {
      await onLogFood({
        meal_slot: m.slot,
        source: 'blueprint_meal',
        total_kcal: m.kcal,
        total_protein_g: m.protein_g,
        total_carbs_g: m.carbs_g,
        total_fat_g: m.fat_g,
        total_sfa_g: m.sfa_g,
        total_fiber_g: m.fiber_g,
        total_soluble_fiber_g: m.soluble_fiber_g,
        total_epa_dha_mg: m.epa_dha_mg,
        micronutrients: m.micronutrients ?? {},
        items: m.items && m.items.length > 0 ? m.items : [{ name: m.title, grams: 600, kcal: m.kcal }],
      })
      onClose()
    } catch (failure) {
      setSaveError(failure instanceof Error ? failure.message : 'Could not save this entry. Please retry.')
    } finally {
      setBusy(false)
    }
  }

  const submitWeighedPlate = async () => {
    setSaveError('')
    setBusy(true)
    try {
      await onLogFood({
        meal_slot: mealSlot,
        source: editingPhoto ? 'photo_review' : 'manual',
        ...(editingPhoto ? attachment : {}),
        total_kcal: Math.round(plateTotals.kcal),
        total_protein_g: Number(plateTotals.protein_g.toFixed(1)),
        total_carbs_g: Number(plateTotals.carbs_g.toFixed(1)),
        total_fat_g: Number(plateTotals.fat_g.toFixed(1)),
        total_sfa_g: Number(plateTotals.sfa_g.toFixed(2)),
        total_fiber_g: Number(plateTotals.fiber_g.toFixed(1)),
        total_soluble_fiber_g: Number(plateTotals.soluble_fiber_g.toFixed(1)),
        total_epa_dha_mg: Math.round(plateTotals.epa_dha_mg),
        micronutrients: {
          magnesium_mg: Number(plateTotals.magnesium_mg.toFixed(1)),
          potassium_mg: Math.round(plateTotals.potassium_mg),
          iron_mg: Number(plateTotals.iron_mg.toFixed(2)),
          zinc_mg: Number(plateTotals.zinc_mg.toFixed(2)),
          folate_mcg: Math.round(plateTotals.folate_mcg),
          vitamin_b12_mcg: Number(plateTotals.vitamin_b12_mcg.toFixed(2)),
          choline_mg: Number(plateTotals.choline_mg.toFixed(1)),
          vitamin_c_mg: Number(plateTotals.vitamin_c_mg.toFixed(1)),
          vitamin_d_mcg: Number(plateTotals.vitamin_d_mcg.toFixed(2)),
          calcium_mg: Math.round(plateTotals.calcium_mg),
          selenium_mcg: Number(plateTotals.selenium_mcg.toFixed(1)),
        },
        catalog_portions: activeItems.map(({ food_id, grams }) => ({ food_id, grams })),
        items: activeItems,
      })
      setPlateItems([])
      onClose()
    } catch (failure) {
      setSaveError(failure instanceof Error ? failure.message : 'Could not save this entry. Please retry.')
    } finally {
      setBusy(false)
    }
  }

  const requestVision = async (payload: VisionRequest): Promise<VisionAnalysisResponse> => {
    const request = { ...payload, meal_slot: mealSlot }
    if (onAnalyzeVision) return onAnalyzeVision(request)
    const response = await fetch('/apps/somatic/api/vision/analyze', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(request),
    })
    const result = await response.json()
    if (!response.ok) throw new Error(result?.message || result?.detail || result?.error || `Vision HTTP ${response.status}`)
    return result as VisionAnalysisResponse
  }

  const openVisionPreview = (result: VisionAnalysisResponse) => {
    setVisionResult(result.is_placeholder ? { ...result, detected_items: [], water_estimate: null, scale_reading: null, requires_cooked_dry_confirmation: false } : result)
    setCookedDryChoice('cooked')
    setVisionModalOpen(true)
  }

  const handleQuickVisionFile = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    setVisionBusy(true)
    setVisionError(null)
    setPhotoPreview('')
    try {
      const image = await prepareMealPhoto(file)
      setPhotoPreview(image)
      openVisionPreview(await requestVision({ mode: 'meal', image_base64: image, mime_type: 'image/jpeg' }))
    } catch (failure) {
      setVisionError(failure instanceof Error ? failure.message : 'Could not read the photo.')
    } finally { setVisionBusy(false) }
  }

  const visionItems = visionResult?.detected_items.map((item) => {
    if (!visionResult.requires_cooked_dry_confirmation || cookedDryChoice !== 'dry' || item.food_id !== 'quinoa_cooked') {
      const catalogFood = customFoods?.length && foods.find(food => food.id === item.food_id)
      return catalogFood ? { ...item, ...scaleFoodEntry(catalogFood, item.estimated_grams) } : item
    }
    const dryQuinoa = foods.find((food) => food.id === 'quinoa_dry')
    if (!dryQuinoa) return item
    const dry = scaleFoodEntry(dryQuinoa, item.estimated_grams)
    return {
      ...item,
      ...dry,
      portion_label: `${item.estimated_grams} g dry`,
      cooked_state_note: 'dry weight',
    }
  }) ?? []
  const visionTotals = visionItems.reduce((totals, item) => ({
    kcal: totals.kcal + item.kcal,
    protein_g: totals.protein_g + item.protein_g,
    carbs_g: totals.carbs_g + item.carbs_g,
    fat_g: totals.fat_g + item.fat_g,
    sfa_g: totals.sfa_g + item.sfa_g,
    fiber_g: totals.fiber_g + item.fiber_g,
    soluble_fiber_g: totals.soluble_fiber_g + item.soluble_fiber_g,
  }), { kcal: 0, protein_g: 0, carbs_g: 0, fat_g: 0, sfa_g: 0, fiber_g: 0, soluble_fiber_g: 0 })

  const editPhotoPlate = () => {
    const scanned = visionItems.flatMap(item => {
      const food = foods.find(f => f.id === item.food_id)
      return food ? [scaleFoodEntry(food, item.estimated_grams)] : []
    })
    setEditingPhoto(true)
    setHasSelection(false)
    setPlateItems(scanned)
    setTab('manual')
    setManualMode('database')
    setVisionModalOpen(false)
  }
  const submitVisionResult = async () => {
    if (!visionResult || visionResult.is_placeholder || busy || visionResult.mode === 'scale') return
    setBusy(true)
    try {
      if (visionResult.mode === 'water' && visionResult.water_estimate) {
        await onLogWater(
          visionResult.water_estimate.amount_ml,
          visionResult.water_estimate.beverage_type || 'water',
        )
        setVisionModalOpen(false)
        onClose()
        return
      }
      if (visionResult.mode !== 'meal' || !visionItems.length || visionItems.some(i => i.estimated_grams <= 0)) return
      await onLogFood({
        meal_slot: mealSlot,
        source: 'vision',
        ...attachment,
        catalog_portions: visionItems.map(it => ({ food_id: it.food_id, grams: it.estimated_grams })),
        total_kcal: Math.round(visionTotals.kcal),
        total_protein_g: Number(visionTotals.protein_g.toFixed(1)),
        total_carbs_g: Number(visionTotals.carbs_g.toFixed(1)),
        total_fat_g: Number(visionTotals.fat_g.toFixed(1)),
        total_sfa_g: Number(visionTotals.sfa_g.toFixed(2)),
        total_fiber_g: Number(visionTotals.fiber_g.toFixed(1)),
        total_soluble_fiber_g: Number(visionTotals.soluble_fiber_g.toFixed(1)),
        total_epa_dha_mg: 0,
        cooked_state_confirmed: visionResult.requires_cooked_dry_confirmation ? cookedDryChoice : undefined,
        items: visionItems.map((it) => ({
          food_id: it.food_id,
          name: it.name,
          grams: it.estimated_grams,
          kcal: it.kcal,
        })),
      })
      setVisionModalOpen(false)
      onClose()
    } catch (failure) {
      setSaveError(failure instanceof Error ? failure.message : 'Could not save this entry. Please retry.')
    } finally {
      setBusy(false)
    }
  }

  const logLabelOnce = async (payload: Record<string, unknown>) => {
    if (onSaveLabel) return onSaveLabel({ ...payload, meal_slot: mealSlot })
    const grams = Number(payload.grams)
    const scale = (key: string) => Number(payload[key] ?? 0) * grams / 100
    await onLogFood({
      meal_slot: mealSlot, source: payload.source,
      total_kcal: scale('kcal_per_100g'), total_protein_g: scale('protein_per_100g'),
      total_carbs_g: scale('carbs_per_100g'), total_fat_g: scale('fat_per_100g'),
      total_sfa_g: scale('sfa_per_100g'), total_fiber_g: scale('fiber_per_100g'),
      total_soluble_fiber_g: scale('soluble_fiber_per_100g'), total_epa_dha_mg: scale('epa_dha_mg_per_100g'),
      items: [{
        name: payload.name, category: payload.category, grams, kcal: scale('kcal_per_100g'),
        sugar_g: scale('total_sugar_per_100g'), added_sugar_g: scale('added_sugar_per_100g'),
        sodium_mg: scale('sodium_mg_per_100g'), nova_group: payload.nova_group,
        additives: payload.additives, ingredients_text: payload.ingredients_text,
      }],
    })
  }

  const footerNode =
    tab === 'manual' && manualMode === 'database' ? (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
        <select
          aria-label="Meal slot" value={mealSlot}
          onChange={(e) => setMealSlot(e.target.value as typeof mealSlot)}
          className="somatic-select"
          style={{ width: 102, flexShrink: 0 }}
        >
          <option value="meal_1">Meal 1</option>
          <option value="meal_2">Meal 2</option>
          <option value="meal_3">Meal 3</option>
          <option value="snack">Snack</option>
        </select>

        <button
          type="button"
          disabled={busy || !activeItems.length || (hasSelection && grams <= 0)}
          onClick={submitWeighedPlate}
          className="somatic-btn-primary"
          style={{ flex: 1 }}
        >
          {busy ? 'Saving…' : !activeItems.length ? 'Choose a food' : plateItems.length
            ? `Log Plate (${activeItems.length} · ${Math.round(plateTotals.kcal)} kcal)`
            : `Save ${currentScaled.grams} g · ${currentScaled.kcal} kcal`}
        </button>
      </div>
    ) : undefined

  return (
    <SomaticModal open={open} onClose={onClose} title={tab === 'water' ? 'Log a drink' : 'Log a meal'} footer={footerNode}>
      {saveError && <p role="alert" className="somatic-banner-rust">{saveError}</p>}
      <div className="somatic-section-tabs" aria-label="Logging method">
        {(['manual', 'photo', 'blueprint', 'water'] as const).map((id, i) =>
          <button key={id} type="button" disabled={visionBusy || busy} aria-pressed={tab === id} onClick={() => setTab(id)}>
            {['Foods', 'Photo', 'Meals', 'Water'][i]}
          </button>)}
      </div>
      {tab === 'photo' && <section className="somatic-photo-step">
        {photoPreview ? <img src={photoPreview} alt="Selected meal" /> : <CameraUploadIcon size={34}/>}
        <h3>Photograph your meal</h3>
        <p>Include the whole plate. You can correct the foods and portions before saving.</p>
        <label className="somatic-btn-primary">Take meal photo<input aria-label="Take meal photo" type="file" accept="image/*" capture="environment"
          disabled={visionBusy} className="somatic-visually-hidden" onChange={event => void handleQuickVisionFile(event)}/></label>
        <label className="somatic-btn">Choose from photos<input aria-label="Choose from photos" type="file" accept="image/*"
          disabled={visionBusy} className="somatic-visually-hidden" onChange={event => void handleQuickVisionFile(event)}/></label>
        {visionBusy && <p role="status">Identifying foods on your gateway…</p>}
        {visionError && <><p role="alert">{visionError}</p><button className="somatic-btn" onClick={() => {
          setEditingPhoto(Boolean(photoPreview)); setManualMode('database'); setTab('manual')
        }}>Choose foods manually</button></>}
      </section>}
      {tab === 'water' && visionError && <p className="somatic-banner-rust" role="alert">{visionError}</p>}
      {tab === 'water' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <div className="somatic-grid-3">
            {[250, 500, 750].map((ml) => (
              <button
                key={ml}
                type="button"
                disabled={busy}
                onClick={() => void logWater(ml, 'water')}
                className="somatic-btn somatic-mono"
                style={{ fontWeight: 600, fontSize: 13 }}
              >
                +{ml} ml
              </button>
            ))}
          </div>
          <div className="somatic-grid-2">
            <button
              type="button"
              disabled={busy}
              onClick={() => void logWater(300, 'green_tea')}
              className="somatic-btn somatic-btn-compact"
            >
              <TeaLeafIcon size={14} />
              <span>Green Tea +300</span>
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => void logWater(200, 'black_coffee')}
              className="somatic-btn somatic-btn-compact"
              style={{
                borderColor: isAfterCaffeineCutoff ? 'var(--s-rust)' : undefined,
                color: isAfterCaffeineCutoff ? 'var(--s-rust)' : undefined,
              }}
            >
              <CoffeeCupIcon size={14} />
              <span>Coffee +200</span>
            </button>
          </div>
          {isAfterCaffeineCutoff && (
            <div style={{ fontSize: 10, color: 'var(--s-rust)', textAlign: 'right' }}>
              Note: Past 14:00 caffeine guardrail
            </div>
          )}
        </div>
      )}

      {tab === 'blueprint' && (
        <div className="somatic-quick-stack">
          {plannedMealsToday.length > 0 && onLogPlannedMeal && (
            <section className="somatic-quick-stack" aria-label="Scheduled Plan">
              <h3 className="somatic-quick-label">Planned meals</h3>
              {plannedMealsToday.map((meal) => {
                const Icon = mealIcon(meal)
                const canUndo = undoMeal?.entryId === meal.id
                const logged = meal.logged_today || canUndo
                return (
                  <article className="somatic-meal-row" key={meal.id}>
                    <span className="somatic-icon-tile"><Icon /></span>
                    <div className="somatic-meal-copy">
                      <strong>{meal.title.replace(/^(?:Day \d+|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s*[:·–-]?\s*/i, '')}</strong>
                      <span className="somatic-meal-macros">{Math.round(meal.kcal)} kcal · {Math.round(meal.protein_g)}g P · {meal.sfa_g.toFixed(1)}g SFA</span>
                    </div>
                    <div className="somatic-meal-actions">
                      <button type="button" className="somatic-log-pill" data-logged={logged} disabled={busy || logged} onClick={async () => {
                        setBusy(true)
                        try {
                          const result = await onLogPlannedMeal(meal.id)
                          if (result && 'foodLogId' in result && result.foodLogId && onUndoPlannedMeal) {
                            setUndoMeal({ entryId: meal.id, logId: result.foodLogId })
                          }
                        } catch (failure) {
                          setSaveError(failure instanceof Error ? failure.message : 'Meal could not be saved.')
                        } finally { setBusy(false) }
                      }}>{logged ? 'Logged ✓' : 'Log →'}</button>
                      {canUndo && onUndoPlannedMeal && (
                        <button type="button" className="somatic-undo-link" disabled={busy} onClick={async () => {
                          setBusy(true)
                          try {
                            await onUndoPlannedMeal(undoMeal.logId)
                            setUndoMeal(null)
                          } catch {
                            // Keep the action available during the Undo window.
                          } finally { setBusy(false) }
                        }}>Undo</button>
                      )}
                    </div>
                  </article>
                )
              })}
            </section>
          )}
          <section className="somatic-quick-stack" aria-label="Saved meals">
            <h3 className="somatic-quick-label">Saved meals</h3>
            <article className="somatic-meal-row somatic-blueprint-row">
              <span className="somatic-icon-tile"><MealEggsIcon /></span>
              <div className="somatic-meal-copy">
                <strong>Core Blueprint · Eggs, Potatoes &amp; Hummus</strong>
                <div className="somatic-inline-options" aria-label="Core Blueprint variant">
                  {[2, 4].map((eggs, index) => (
                    <button key={eggs} type="button" aria-pressed={coreVariant === index} onClick={() => setCoreVariant(index)}>{eggs} Eggs</button>
                  ))}
                </div>
                <span className="somatic-meal-macros">
                  {coreMeal.kcal} kcal · {coreMeal.protein_g}g P · {coreMeal.carbs_g}g C · {coreMeal.fat_g}g F · {coreMeal.sfa_g}g SFA
                </span>
                <details className="somatic-blueprint-items">
                  <summary>{coreMeal.items?.length ?? 0} items</summary>
                  <ul>{coreMeal.items?.map((item) => <li key={item.food_id}>{item.name} · {item.grams}g</li>)}</ul>
                </details>
              </div>
              <div className="somatic-meal-actions">
                <button type="button" className="somatic-log-pill" disabled={busy} onClick={() => void submitBlueprint(coreMeal)}>Log</button>
                <button type="button" className="somatic-log-pill somatic-log-pill-secondary" onClick={() => {
                  setPlateItems((previous) => [...previous, ...(coreMeal.items ?? []).flatMap((item) => {
                    const entry = foods.find((food) => food.id === item.food_id)
                    return entry ? [scaleFoodEntry(entry, item.grams)] : []
                  })])
                  setHasSelection(false)
                  setMealSlot(coreMeal.slot === 'supplement' ? 'snack' : coreMeal.slot)
                  setManualMode('database')
                  setTab('manual')
                }}><MealEggsIcon size={14} /> + Plate</button>
              </div>
            </article>
          </section>
        </div>
      )}

      {tab === 'manual' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {/* Database vs Custom Food + Label Photo Switch */}
          <div className="somatic-grid-2">
            <button
              type="button"
              onClick={() => setManualMode('database')}
              className={`somatic-seg-btn ${manualMode === 'database' ? 'somatic-seg-btn-active' : ''}`}
            >
              <ScaleIcon size={13} />
              <span>Food DB</span>
            </button>
            <button
              type="button"
              onClick={() => { setManualMode('custom') }}
              className={`somatic-seg-btn ${manualMode === 'custom' ? 'somatic-seg-btn-active' : ''}`}
            >
              <CameraUploadIcon size={13} />
              <span>Custom / Label</span>
            </button>
          </div>

          {manualMode === 'database' ? (
            <>
              <details><summary className="somatic-quick-label">Frequent foods</summary><div className="somatic-pinned-strip" aria-label="Pinned staples">
                {FRIDGE_QUICK_PICKS.map((pick) => {
                  const food = foods.find((item) => item.id === pick.id)
                  const Icon = getFoodIcon(food?.iconKey, food?.category)
                  return (
                    <button key={pick.id} type="button" aria-pressed={hasSelection && (selectedFood.id === pick.id || selectedFood.pair_id === pick.id)}
                      className="somatic-chip" onClick={() => { selectFood(pick.id); weightInput.current?.focus() }}>
                      <Icon size={14} /> {pick.label}
                    </button>
                  )
                })}
              </div>

              </details>
              <section className="somatic-food-picker" aria-label="Food Database">
                <input type="search" aria-label="Search food database" placeholder={`Search ${foods.length} foods…`}
                  value={searchQuery} onChange={(event) => setSearchQuery(event.target.value)} className="somatic-input" />
                <div className="somatic-food-tabs" aria-label="Food categories">
                  {CATEGORIES.map(({ id, label }) => {
                    const Icon = id === 'all' ? MealPlateIcon : getFoodIcon(undefined, id)
                    return <button key={id} type="button" aria-pressed={category === id} onClick={() => setCategory(id)}><Icon size={14} /> {label}</button>
                  })}
                </div>
                <div className="somatic-food-list" aria-label="Matching foods">
                  {filteredFoods.length === 0 && <p>No foods match these filters.</p>}
                  {filteredFoods.map((food) => {
                    const Icon = getFoodIcon(food.iconKey, food.category)
                    const badge = food.badge ?? (food.supports_cooked_dry ? (food.id.endsWith('_dry') ? 'Dry' : 'Cooked') : '')
                    return (
                      <button key={food.id} type="button" className="somatic-food-row" aria-pressed={hasSelection && food.id === selectedFood.id} onClick={() => selectFood(food.id, true)}>
                        <span className="somatic-icon-tile"><Icon /></span>
                        <span className="somatic-food-name"><strong>{food.pickerName ?? food.name}</strong>{badge && <small>{badge}</small>}</span>
                        <span className="somatic-food-density">{food.kcal} kcal · {food.protein_g}g P<small> / 100g</small></span>
                      </button>
                    )
                  })}
                </div>
              </section>

              {hasSelection && <>
              <section className="somatic-weight-control" aria-label="Portion weight">
                <span className="somatic-weight-food"><SelectedIcon size={15} /> {selectedFood.pickerName ?? selectedFood.name}</span>
                <label className="somatic-weight-heading">
                  <span>Weight (g)</span>
                  <span><input ref={weightInput} type="number" inputMode="decimal" min={0} max={weightMax} step="any"
                    value={grams || ''} onChange={(event) => setGrams(Math.max(0, Math.min(weightMax, Number(event.target.value))))}
                    className="somatic-input somatic-mono" /> <span aria-hidden="true">g</span></span>
                </label>
                <input type="range" aria-label="Weight slider" aria-valuetext={`${grams} grams`} min={0} max={weightMax} step={weightStep} value={grams}
                  className="somatic-weight-slider" style={{ '--weight-pct': `${grams / weightMax * 100}%` } as React.CSSProperties}
                  onChange={(event) => setGrams(Number(event.target.value))} />
                <div className="somatic-portions">
                  {weightPresets.map((preset) => (
                    <button type="button" key={preset.value} aria-pressed={grams === preset.value} onClick={() => setGrams(preset.value)}
                      className="somatic-chip somatic-mono">{preset.label}</button>
                  ))}
                </div>
              </section>

              {/* Cooked vs Dry Safeguard */}
              {selectedFood.supports_cooked_dry && (
                <div className="somatic-banner-amber" style={{ padding: 10 }}>
                  <div style={{ fontWeight: 600, color: 'var(--s-amber)', marginBottom: 6, fontSize: 11 }}>
                    Cooked vs. Dry Safeguard ({selectedFood.dry_multiplier}× water absorption)
                  </div>
                  <div className="somatic-grid-2">
                    <button
                      type="button"
                      onClick={() => toggleCookedDry('cooked')}
                      className={!selectedFood.id.endsWith('_dry') ? 'somatic-btn-primary' : 'somatic-btn'}
                      style={{ fontSize: 11, minHeight: 36 }}
                    >
                      Cooked
                    </button>
                    <button
                      type="button"
                      onClick={() => toggleCookedDry('dry')}
                      className={selectedFood.id.endsWith('_dry') ? 'somatic-btn-danger' : 'somatic-btn'}
                      style={{ fontSize: 11, minHeight: 36, borderRadius: 12 }}
                    >
                      Uncooked (Dry)
                    </button>
                  </div>
                </div>
              )}

              {/* Live Weight-Scaled Preview + Add to Plate */}
              <div
                style={{
                  borderRadius: 14,
                  border: '1px solid var(--s-border)',
                  background: 'var(--s-bg)',
                  padding: 10,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: 8,
                }}
              >
                <div className="somatic-mono" style={{ fontSize: 11, lineHeight: 1.45, minWidth: 0, flex: 1 }}>
                  <strong key={`${selectedFood.id}-${grams}`} className="somatic-live-kcal">{currentScaled.kcal} kcal</strong> · {currentScaled.protein_g}g P · {currentScaled.carbs_g}g C · {currentScaled.fat_g}g F
                  <div style={{ color: 'var(--s-muted)', fontSize: 10 }}>
                    SFA {currentScaled.sfa_g}g · SolFib {currentScaled.soluble_fiber_g}g · K {currentScaled.potassium_mg}mg · Mg {currentScaled.magnesium_mg}mg
                  </div>
                </div>
                <button
                  type="button"
                  disabled={grams <= 0}
                  onClick={addCurrentToPlate}
                  className="somatic-btn somatic-btn-compact"
                  style={{ flexShrink: 0, borderColor: 'var(--s-sage)', color: 'var(--s-sage)' }}
                >
                  Add to plate
                </button>
              </div>

              </>}
              {/* Multi-Item Plate Tray */}
              {plateItems.length > 0 && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 5, maxHeight: 110, overflowY: 'auto' }}>
                  <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--s-muted)' }}>
                    Plate Items ({plateItems.length})
                  </div>
                  {plateItems.map((it, idx) => (
                    <div
                      key={`${it.food_id}-${idx}`}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        fontSize: 11,
                        padding: '5px 8px',
                        borderRadius: 10,
                        border: '1px solid var(--s-border)',
                        background: 'var(--s-bg)',
                      }}
                    >
                      <span style={{ minWidth: 0, flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        <strong>{it.grams}g</strong> {it.name} ({it.kcal} kcal)
                      </span>
                      <button
                        type="button"
                        aria-label={'Remove ' + it.name}
                        onClick={() => removePlateItem(idx)}
                        style={{ border: 'none', background: 'transparent', color: 'var(--s-rust)', cursor: 'pointer', fontWeight: 700, padding: '0 4px' }}
                      >
                        ×
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </>
          ) : (
            <LabelCapture
              foods={foods} seed={null} onUploadLabel={onUploadLabel}
              onSave={onSaveLabel ? (payload) => onSaveLabel({ ...payload, meal_slot: mealSlot }) : undefined}
              onLogOnce={logLabelOnce}
              onAnalyze={async (request) => {
                const result = await requestVision(request)
                if (request.mode !== 'label') {
                  setPhotoPreview(request.image_base64)
                  openVisionPreview(result)
                }
                return result.is_placeholder ? null : result.label_nutrition
              }}
              onComplete={() => { onClose() }}
            />
          )}
        </div>
      )}

      {/* VISION ANALYSIS RESULTS MODAL */}
      <SomaticModal
        open={visionModalOpen}
        onClose={() => setVisionModalOpen(false)}
        title={visionResult?.mode === 'meal' ? 'Review your meal' : 'Photo result'}
        maxWidth={500}
        footer={
          visionResult && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
              <button
                type="button"
                onClick={() => setVisionModalOpen(false)}
                className="somatic-btn-ghost"
              >
                Close
              </button>
              {visionResult.mode === 'meal' && (
                <button
                  type="button"
                  onClick={editPhotoPlate}
                  className="somatic-btn"
                  style={{ fontSize: 12 }}
                >
                  {visionItems.length ? 'Edit foods' : 'Choose foods'}
                </button>
              )}
              {!visionResult.is_placeholder && (visionResult.water_estimate || visionItems.length > 0) && visionResult.mode !== 'scale' && (
                <button
                  type="button"
                  disabled={busy || visionItems.some(i => i.estimated_grams <= 0)}
                  onClick={() => void submitVisionResult()}
                  className="somatic-btn-primary"
                  style={{ flex: 1 }}
                >
                  {visionResult.mode === 'water' && visionResult.water_estimate
                    ? `Log +${visionResult.water_estimate.amount_ml} ml`
                    : 'Save meal'}
                </button>
              )}
            </div>
          )
        }
      >
        {visionResult && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <p className="somatic-help">{visionResult.summary}</p>
            {visionResult.mode === 'meal' && photoPreview && <label><input type="checkbox" checked={keepPhoto} onChange={event => setKeepPhoto(event.target.checked)} /> Keep the photo in my diary</label>}
            {saveError && <p role="alert">{saveError}</p>}
            {visionResult.requires_cooked_dry_confirmation && (
              <div style={{ padding: '10px 12px', borderRadius: 12, border: '1px solid var(--s-amber)', background: 'var(--s-bg)', display: 'flex', flexDirection: 'column', gap: 6 }}>
                <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--s-amber)' }}>
                  How was the quinoa weighed?
                </div>
                <div style={{ display: 'flex', gap: 6 }}>
                  <button
                    type="button"
                    onClick={() => setCookedDryChoice('cooked')}
                    className={`somatic-chip ${cookedDryChoice === 'cooked' ? 'somatic-chip-active' : ''}`}
                    style={{ flex: 1, minHeight: 36, fontSize: 11 }}
                  >
                    Cooked Weight (1×)
                  </button>
                  <button
                    type="button"
                    onClick={() => setCookedDryChoice('dry')}
                    className={`somatic-chip ${cookedDryChoice === 'dry' ? 'somatic-chip-active' : ''}`}
                    style={{ flex: 1, minHeight: 36, fontSize: 11 }}
                  >
                    Dry Raw Weight
                  </button>
                </div>
              </div>
            )}

            {visionItems.length > 0 && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--s-muted)' }}>
                  Detected Plate Items ({visionItems.length})
                </div>
                {visionItems.map((it, index) => (
                  <div
                    key={index}
                    style={{
                      padding: '8px 10px',
                      borderRadius: 12,
                      border: '1px solid var(--s-border)',
                      background: 'var(--s-bg)',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      gap: 8,
                    }}
                  >
                    <div style={{ minWidth: 0 }}>
                      <div style={{ fontSize: 12, fontWeight: 600 }}>{it.name}</div>
                      <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)' }}>
                        <label>Portion (g) <input aria-label={'Grams of ' + it.name} type="number" inputMode="decimal" step="any"
                          value={it.estimated_grams || ''} min={0.01} max={5000} className="somatic-input" onChange={event => {
                            const grams = Math.min(5000, Math.max(0, Number(event.target.value)))
                            setVisionResult(prev => prev && ({ ...prev, detected_items: prev.detected_items.map((row, i) => {
                              const food = foods.find(f => f.id === row.food_id)
                              return i === index && food ? { ...row, ...scaleFoodEntry(food, grams), estimated_grams: grams } : row
                            }) }))
                          }}/>
                        </label>
                      </div>
                    </div>
                    <div style={{ textAlign: 'right', flexShrink: 0 }}>
                      <div className="somatic-mono" style={{ fontSize: 12, fontWeight: 700, color: 'var(--s-sage)' }}>
                        {Math.round(it.kcal)} kcal
                      </div>
                      <button type="button" className="somatic-chip" aria-label={'Remove ' + it.name}
                        onClick={() => setVisionResult(prev => prev && ({ ...prev, detected_items: prev.detected_items.filter((_, i) => i !== index) }))}>Remove</button>
                    </div>
                  </div>
                ))}
                <div className="somatic-mono" style={{ fontSize: 11, padding: '6px 10px', borderRadius: 10, background: 'var(--s-bg)', border: '1px solid var(--s-border)', display: 'flex', justifyContent: 'space-between' }}>
                  <span>Total</span>
                  <span>
                    {Math.round(visionTotals.kcal)} kcal · {Number(visionTotals.protein_g.toFixed(1))}g P · {Number(visionTotals.carbs_g.toFixed(1))}g C · {Number(visionTotals.fat_g.toFixed(1))}g F
                  </span>
                </div>
              </div>
            )}

            {visionResult.water_estimate && (
              <div style={{ padding: '10px 12px', borderRadius: 12, border: '1px solid var(--s-border)', background: 'var(--s-bg)' }}>
                <div style={{ fontSize: 13, fontWeight: 700 }}>
                  {visionResult.water_estimate.amount_ml} ml ({visionResult.water_estimate.beverage_type})
                </div>
                <div style={{ fontSize: 11, color: 'var(--s-muted)', marginTop: 2 }}>
                  Container: {visionResult.water_estimate.container_type} · Confidence {Math.round(visionResult.water_estimate.confidence * 100)}%
                </div>
              </div>
            )}

            {visionResult.label_nutrition && (
              <div style={{ padding: '10px 12px', borderRadius: 12, border: '1px solid var(--s-border)', background: 'var(--s-bg)', display: 'flex', flexDirection: 'column', gap: 4 }}>
                <div style={{ fontSize: 13, fontWeight: 700 }}>{visionResult.label_nutrition.product_name}</div>
                <div className="somatic-mono" style={{ fontSize: 11, color: 'var(--s-sage)' }}>
                  Per 100g: {visionResult.label_nutrition.kcal_per_100g} kcal · P {visionResult.label_nutrition.protein_per_100g}g · C {visionResult.label_nutrition.carbs_per_100g}g · F {visionResult.label_nutrition.fat_per_100g}g (SFA {visionResult.label_nutrition.sfa_per_100g}g)
                </div>
                <div style={{ fontSize: 11, color: 'var(--s-muted)' }}>
                  Default serving: {visionResult.label_nutrition.serving_grams}g · NOVA {visionResult.label_nutrition.nova_group}
                </div>
              </div>
            )}

            {visionResult.scale_reading && (
              <div style={{ padding: '10px 12px', borderRadius: 12, border: '1px solid var(--s-border)', background: 'var(--s-bg)' }}>
                <div className="somatic-mono" style={{ fontSize: 22, fontWeight: 700, color: 'var(--s-sage)' }}>
                  {visionResult.scale_reading.weight_kg} {visionResult.scale_reading.unit}
                </div>
                <div style={{ fontSize: 11, color: 'var(--s-muted)' }}>
                  Confidence {Math.round(visionResult.scale_reading.confidence * 100)}%
                </div>
              </div>
            )}

            {visionResult.warnings.length > 0 && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                {visionResult.warnings.map((w, i) => (
                  <div key={i} style={{ fontSize: 11, color: 'var(--s-muted)', lineHeight: 1.4 }}>
                    • {w}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </SomaticModal>
    </SomaticModal>
  )
}
