import React, { useEffect, useMemo, useState } from 'react'
import { BLUEPRINT_MEALS, BlueprintMeal, PlanMealEntry, VisionAnalysisResponse, VisionMode } from '../types'
import { FOOD_DATABASE, FoodCategory, ScaledFoodItem, scaleFoodEntry } from '../nutritionDb'
import SomaticModal from './SomaticModal'
import {
  CameraUploadIcon,
  CoffeeCupIcon,
  PlateMealIcon,
  ScaleIcon,
  TeaLeafIcon,
  WaterDropIcon,
} from './SomaticIcons'

interface Props {
  open: boolean
  initialFoodId?: string | null
  initialTab?: 'water' | 'blueprint' | 'manual'
  plannedMealsToday?: PlanMealEntry[]
  onLogPlannedMeal?: (mealEntryId: number) => Promise<void>
  onClose: () => void
  onLogWater: (amountMl: number, beverageType: string) => Promise<void>
  onLogFood: (payload: Record<string, unknown>) => Promise<void>
  onUploadLabel?: (payload: Record<string, unknown>) => Promise<void>
  onAnalyzeVision?: (payload: { mode: VisionMode; image_base64: string; mime_type?: string; hint?: string; grams_override?: number; date?: string }) => Promise<VisionAnalysisResponse>
}

const CATEGORIES: Array<{ id: FoodCategory | 'all'; label: string }> = [
  { id: 'all', label: 'All' },
  { id: 'grains_tubers', label: 'Tubers/Grains' },
  { id: 'proteins', label: 'Proteins' },
  { id: 'legumes_dips', label: 'Legumes/Dips' },
  { id: 'vegetables', label: 'Vegetables' },
  { id: 'fats_seeds', label: 'Fats/Seeds' },
  { id: 'supplements', label: 'Supps' },
]

const FRIDGE_QUICK_PICKS = [
  { id: 'potato_oven_190c', label: 'Baby Potatoes (190°C)' },
  { id: 'baby_tomatoes', label: 'Baby Tomatoes' },
  { id: 'lidl_hummus_clasico', label: 'Lidl Hummus' },
  { id: 'eggs_whole_cooked', label: 'Whole Eggs' },
  { id: 'milbona_skyr_natural', label: 'Milbona Skyr' },
  { id: 'wellmix_clear_whey_peach', label: 'WellMix Clear Whey' },
  { id: 'altapharma_omega3_algenoel', label: 'Omega-3 Algenöl' },
  { id: 'quinoa_cooked', label: 'Quinoa' },
]

export default function CameraQuickSheet({
  open,
  initialFoodId,
  initialTab = 'manual',
  plannedMealsToday = [],
  onLogPlannedMeal,
  onClose,
  onLogWater,
  onLogFood,
  onUploadLabel,
  onAnalyzeVision,
}: Props) {
  const [tab, setTab] = useState<'water' | 'blueprint' | 'manual'>(initialTab)
  const [manualMode, setManualMode] = useState<'database' | 'custom'>('database')
  const [category, setCategory] = useState<FoodCategory | 'all'>('all')
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedFoodId, setSelectedFoodId] = useState<string>(initialFoodId || 'potato_oven_190c')
  const [grams, setGrams] = useState<number>(250)
  const [visionMode, setVisionMode] = useState<VisionMode>('label')
  const [visionModalOpen, setVisionModalOpen] = useState(false)
  const [visionBusy, setVisionBusy] = useState(false)
  const [visionError, setVisionError] = useState<string | null>(null)
  const [visionResult, setVisionResult] = useState<VisionAnalysisResponse | null>(null)
  const [cookedDryChoice, setCookedDryChoice] = useState<'cooked' | 'dry'>('cooked')

  useEffect(() => {
    if (!open) return
    if (initialTab) setTab(initialTab)
    if (initialFoodId) {
      const entry = FOOD_DATABASE.find((f) => f.id === initialFoodId)
      if (entry) {
        setTab('manual')
        setManualMode('database')
        setCategory('all')
        setSearchQuery('')
        setSelectedFoodId(entry.id)
        setGrams(entry.default_grams)
      }
    }
  }, [open, initialFoodId, initialTab])
  const [mealSlot, setMealSlot] = useState<'meal_1' | 'meal_2' | 'meal_3' | 'snack'>('meal_2')
  const [plateItems, setPlateItems] = useState<ScaledFoodItem[]>([])

  // Custom free-input & nutrition label photo uploader state
  const [customName, setCustomName] = useState('')
  const [customGrams, setCustomGrams] = useState('100')
  const [customKcal, setCustomKcal] = useState('')
  const [customProtein, setCustomProtein] = useState('')
  const [customCarbs, setCustomCarbs] = useState('')
  const [customFat, setCustomFat] = useState('')
  const [customSfa, setCustomSfa] = useState('')
  const [customNotes, setCustomNotes] = useState('')
  const [labelPreview, setLabelPreview] = useState<string>('')
  const [labelMime, setLabelMime] = useState<string>('image/jpeg')
  const [labelFileName, setLabelFileName] = useState<string>('')
  const [uploadStatus, setUploadStatus] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const filteredFoods = useMemo(() => {
    const q = searchQuery.trim().toLowerCase()
    return FOOD_DATABASE.filter((f) => {
      if (category !== 'all' && f.category !== category) return false
      if (q && !f.name.toLowerCase().includes(q) && !f.id.includes(q)) return false
      return true
    })
  }, [category, searchQuery])

  const selectedFood = useMemo(() => {
    const exact = filteredFoods.find((f) => f.id === selectedFoodId)
    if (exact) return exact
    return filteredFoods[0] ?? FOOD_DATABASE.find((f) => f.id === selectedFoodId) ?? FOOD_DATABASE[0]
  }, [filteredFoods, selectedFoodId])

  const currentScaled = useMemo(() => scaleFoodEntry(selectedFood, grams), [selectedFood, grams])

  if (!open) return null

  const nowHour = new Date().getHours()
  const isAfterCaffeineCutoff = nowHour >= 14

  const selectFood = (id: string, preserveFilters = false) => {
    setSelectedFoodId(id)
    const entry = FOOD_DATABASE.find((f) => f.id === id)
    if (entry) {
      setGrams(entry.default_grams)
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
  }

  const removePlateItem = (idx: number) => {
    setPlateItems((prev) => prev.filter((_, i) => i !== idx))
  }

  const activeItems = plateItems.length > 0 ? plateItems : [currentScaled]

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

  const weightPresets: Array<{ label: string; value: number }> =
    selectedFood.id === 'altapharma_omega3_algenoel'
      ? [
          { label: '1 cap (0.67g)', value: 0.67 },
          { label: '2 caps (1.34g)', value: 1.34 },
          { label: '4 caps (2.68g)', value: 2.68 },
          { label: '8 caps (5.36g)', value: 5.36 },
        ]
      : selectedFood.id === 'vitamin_d3_2000iu'
        ? [
            { label: '1 cap (0.25g)', value: 0.25 },
            { label: '2 caps (0.50g)', value: 0.5 },
          ]
        : selectedFood.id === 'fish_oil_epa_dha'
          ? [
              { label: '1 cap (1.7g)', value: 1.7 },
              { label: '2 caps (3.4g)', value: 3.4 },
            ]
          : selectedFood.id === 'brazil_nuts'
            ? [
                { label: '1 nut (5g)', value: 5 },
                { label: '2 nuts (10g)', value: 10 },
                { label: '3 nuts (15g)', value: 15 },
              ]
            : selectedFood.id === 'wellmix_clear_whey_peach' || selectedFood.id === 'whey_protein_isolate'
              ? [
                  { label: '1 scoop (30g)', value: 30 },
                  { label: '1.5 scoops (45g)', value: 45 },
                  { label: '2 scoops (60g)', value: 60 },
                  { label: '100g', value: 100 },
                ]
              : selectedFood.id === 'eggs_whole_cooked'
                ? [
                    { label: '1 egg (60g)', value: 60 },
                    { label: '2 eggs (120g)', value: 120 },
                    { label: '3 eggs (180g)', value: 180 },
                    { label: '4 eggs (240g)', value: 240 },
                  ]
                : [50, 100, 150, 200, 250, 300].map((w) => ({ label: `${w}g`, value: w }))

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
    } finally {
      setBusy(false)
    }
  }

  const submitWeighedPlate = async () => {
    setBusy(true)
    try {
      await onLogFood({
        meal_slot: mealSlot,
        source: 'manual',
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
        items: activeItems,
      })
      setPlateItems([])
      onClose()
    } finally {
      setBusy(false)
    }
  }

  const handleLabelFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setLabelFileName(file.name)
    setLabelMime(file.type || 'image/jpeg')
    setUploadStatus(null)
    setVisionError(null)
    const reader = new FileReader()
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        setLabelPreview(reader.result)
      }
    }
    reader.readAsDataURL(file)
  }

  const runVisionAnalysis = async (
    overrideImage?: string,
    overrideMime?: string,
    overrideMode?: VisionMode,
  ) => {
    const imageB64 = overrideImage ?? labelPreview
    if (!imageB64) {
      setVisionError('Please attach or capture a photo first.')
      return
    }
    const modeToUse = overrideMode ?? visionMode
    const mimeToUse = overrideMime ?? (labelMime || 'image/jpeg')
    setVisionBusy(true)
    setVisionError(null)
    try {
      const payload: { mode: VisionMode; image_base64: string; mime_type: string; meal_slot: string; hint?: string } = {
        mode: modeToUse,
        image_base64: imageB64,
        mime_type: mimeToUse,
        meal_slot: mealSlot,
      }
      const hintText = (customName || customNotes).trim()
      if (hintText) payload.hint = hintText
      let res: VisionAnalysisResponse
      if (onAnalyzeVision) {
        res = await onAnalyzeVision(payload)
      } else {
        const resp = await fetch('/apps/somatic/api/vision/analyze', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        })
        const json = await resp.json()
        if (!resp.ok) {
          throw new Error(json?.detail || json?.error || `Vision HTTP ${resp.status}`)
        }
        res = json as VisionAnalysisResponse
      }
      setVisionResult(res)
      setCookedDryChoice('cooked')
      setVisionModalOpen(true)
    } catch (err) {
      setVisionError(err instanceof Error ? err.message : 'Vision analysis failed')
    } finally {
      setVisionBusy(false)
    }
  }

  const handleQuickVisionFile = (e: React.ChangeEvent<HTMLInputElement>, targetMode: VisionMode) => {
    const file = e.target.files?.[0]
    if (!file) return
    const mime = file.type || 'image/jpeg'
    setLabelFileName(file.name)
    setLabelMime(mime)
    setVisionMode(targetMode)
    const reader = new FileReader()
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        setLabelPreview(reader.result)
        void runVisionAnalysis(reader.result, mime, targetMode)
      }
    }
    reader.readAsDataURL(file)
  }

  const applyVisionToCustomForm = () => {
    if (!visionResult) return
    const lbl = visionResult.label_nutrition
    if (lbl) {
      const factor = (lbl.serving_grams || 100) / 100
      setCustomName(lbl.product_name)
      setCustomGrams(String(lbl.serving_grams || 100))
      setCustomKcal(String(Math.round(lbl.kcal_per_100g * factor)))
      setCustomProtein(String(Number((lbl.protein_per_100g * factor).toFixed(1))))
      setCustomCarbs(String(Number((lbl.carbs_per_100g * factor).toFixed(1))))
      setCustomFat(String(Number((lbl.fat_per_100g * factor).toFixed(1))))
      setCustomSfa(String(Number((lbl.sfa_per_100g * factor).toFixed(2))))
    } else if (visionResult.detected_items.length > 0) {
      const totalGrams = visionResult.detected_items.reduce((acc, it) => acc + it.estimated_grams, 0)
      setCustomName(visionResult.detected_items.map((it) => it.name).join(' + '))
      setCustomGrams(String(Math.round(totalGrams)))
      setCustomKcal(String(Math.round(visionResult.totals.kcal)))
      setCustomProtein(String(Number(visionResult.totals.protein_g.toFixed(1))))
      setCustomCarbs(String(Number(visionResult.totals.carbs_g.toFixed(1))))
      setCustomFat(String(Number(visionResult.totals.fat_g.toFixed(1))))
      setCustomSfa(String(Number(visionResult.totals.sfa_g.toFixed(2))))
    }
    setTab('manual')
    setManualMode('custom')
    setVisionModalOpen(false)
    setUploadStatus('Vision macros copied into Custom form. Review and save.')
  }

  const submitVisionResult = async () => {
    if (!visionResult) return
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
      if (visionResult.mode === 'label' && visionResult.label_nutrition) {
        const lbl = visionResult.label_nutrition
        const factor = (lbl.serving_grams || 100) / 100
        await onLogFood({
          meal_slot: mealSlot,
          source: 'vision',
          total_kcal: Math.round(lbl.kcal_per_100g * factor),
          total_protein_g: Number((lbl.protein_per_100g * factor).toFixed(1)),
          total_carbs_g: Number((lbl.carbs_per_100g * factor).toFixed(1)),
          total_fat_g: Number((lbl.fat_per_100g * factor).toFixed(1)),
          total_sfa_g: Number((lbl.sfa_per_100g * factor).toFixed(2)),
          total_fiber_g: Number((lbl.fiber_per_100g * factor).toFixed(1)),
          total_soluble_fiber_g: Number((lbl.soluble_fiber_per_100g * factor).toFixed(1)),
          total_epa_dha_mg: Math.round(lbl.epa_dha_mg_per_100g * factor),
          items: [{ name: lbl.product_name, grams: lbl.serving_grams, kcal: Math.round(lbl.kcal_per_100g * factor) }],
        })
        setVisionModalOpen(false)
        onClose()
        return
      }
      await onLogFood({
        meal_slot: mealSlot,
        source: 'vision',
        total_kcal: Math.round(visionResult.totals.kcal),
        total_protein_g: Number(visionResult.totals.protein_g.toFixed(1)),
        total_carbs_g: Number(visionResult.totals.carbs_g.toFixed(1)),
        total_fat_g: Number(visionResult.totals.fat_g.toFixed(1)),
        total_sfa_g: Number(visionResult.totals.sfa_g.toFixed(2)),
        total_fiber_g: Number(visionResult.totals.fiber_g.toFixed(1)),
        total_soluble_fiber_g: Number(visionResult.totals.soluble_fiber_g.toFixed(1)),
        total_epa_dha_mg: 0,
        cooked_state_confirmed: visionResult.requires_cooked_dry_confirmation ? cookedDryChoice : undefined,
        items: visionResult.detected_items.map((it) => ({
          food_id: it.food_id,
          name: visionResult.requires_cooked_dry_confirmation
            ? `${it.name} (${cookedDryChoice})`
            : it.name,
          grams: it.estimated_grams,
          kcal: it.kcal,
        })),
      })
      setVisionModalOpen(false)
      onClose()
    } finally {
      setBusy(false)
    }
  }

  const submitCustomFoodOrLabel = async (logMealImmediately: boolean) => {
    const cleanName = customName.trim() || 'Custom Nutrition Label'
    setBusy(true)
    setUploadStatus(null)
    try {
      if (onUploadLabel) {
        await onUploadLabel({
          food_name: cleanName,
          grams: customGrams ? Number(customGrams) : null,
          mime_type: labelMime,
          image_base64: labelPreview,
          notes: customNotes.trim() || undefined,
          log_meal: logMealImmediately,
          meal_slot: mealSlot,
          kcal: customKcal ? Number(customKcal) : 0,
          protein_g: customProtein ? Number(customProtein) : 0,
          carbs_g: customCarbs ? Number(customCarbs) : 0,
          fat_g: customFat ? Number(customFat) : 0,
          sfa_g: customSfa ? Number(customSfa) : 0,
        })
      } else if (logMealImmediately) {
        await onLogFood({
          meal_slot: mealSlot,
          source: 'manual',
          total_kcal: customKcal ? Number(customKcal) : 0,
          total_protein_g: customProtein ? Number(customProtein) : 0,
          total_carbs_g: customCarbs ? Number(customCarbs) : 0,
          total_fat_g: customFat ? Number(customFat) : 0,
          total_sfa_g: customSfa ? Number(customSfa) : 0,
          total_fiber_g: 0,
          total_soluble_fiber_g: 0,
          total_epa_dha_mg: 0,
          items: [{ name: cleanName, grams: Number(customGrams || 0), kcal: Number(customKcal || 0) }],
        })
      }
      setCustomName('')
      setCustomKcal('')
      setCustomProtein('')
      setCustomCarbs('')
      setCustomFat('')
      setCustomSfa('')
      setCustomNotes('')
      setLabelPreview('')
      setLabelFileName('')
      setUploadStatus(logMealImmediately ? 'Saved photo & logged meal!' : 'Saved label photo to Signals queue!')
      if (logMealImmediately) onClose()
    } finally {
      setBusy(false)
    }
  }

  const footerNode =
    tab === 'manual' && manualMode === 'database' ? (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
        <select
          value={mealSlot}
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
          disabled={busy}
          onClick={submitWeighedPlate}
          className="somatic-btn-primary"
          style={{ flex: 1 }}
        >
          {plateItems.length > 0
            ? `Log Plate (${plateItems.length} · ${Math.round(plateTotals.kcal)} kcal)`
            : `Log · ${currentScaled.kcal} kcal`}
        </button>
      </div>
    ) : tab === 'manual' && manualMode === 'custom' ? (
      <div className="somatic-grid-2">
        <button
          type="button"
          disabled={busy || (!customName.trim() && !labelPreview)}
          onClick={() => submitCustomFoodOrLabel(false)}
          className="somatic-btn"
          style={{ fontSize: 12 }}
        >
          Save Label Only
        </button>
        <button
          type="button"
          disabled={busy || (!customName.trim() && !labelPreview)}
          onClick={() => submitCustomFoodOrLabel(true)}
          className="somatic-btn-primary"
          style={{ fontSize: 12 }}
        >
          Save &amp; Log Meal
        </button>
      </div>
    ) : undefined

  return (
    <SomaticModal open={open} onClose={onClose} title="Quick Capture & Log" footer={footerNode}>
      {/* Mode Switcher (3-column segmented bar, zero wrapping on 375px) */}
      <div className="somatic-seg-3">
        <button
          type="button"
          onClick={() => setTab('water')}
          className={`somatic-seg-btn ${tab === 'water' ? 'somatic-seg-btn-active' : ''}`}
          style={{ minHeight: 40, fontSize: 12 }}
        >
          <WaterDropIcon size={14} />
          <span>Water</span>
        </button>
        <button
          type="button"
          onClick={() => setTab('blueprint')}
          className={`somatic-seg-btn ${tab === 'blueprint' ? 'somatic-seg-btn-active' : ''}`}
          style={{ minHeight: 40, fontSize: 12 }}
        >
          <PlateMealIcon size={14} />
          <span>Meals</span>
        </button>
        <button
          type="button"
          onClick={() => setTab('manual')}
          className={`somatic-seg-btn ${tab === 'manual' ? 'somatic-seg-btn-active' : ''}`}
          style={{ minHeight: 40, fontSize: 12 }}
        >
          <ScaleIcon size={14} />
          <span>Weigh</span>
        </button>
      </div>

      {tab === 'water' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <div className="somatic-grid-3">
            {[250, 500, 750].map((ml) => (
              <button
                key={ml}
                type="button"
                disabled={busy}
                onClick={async () => {
                  setBusy(true)
                  await onLogWater(ml, 'water')
                  setBusy(false)
                  onClose()
                }}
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
              onClick={async () => {
                setBusy(true)
                await onLogWater(300, 'green_tea')
                setBusy(false)
                onClose()
              }}
              className="somatic-btn somatic-btn-compact"
            >
              <TeaLeafIcon size={14} />
              <span>Green Tea +300</span>
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={async () => {
                setBusy(true)
                await onLogWater(200, 'black_coffee')
                setBusy(false)
                onClose()
              }}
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
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {plannedMealsToday.length > 0 && onLogPlannedMeal && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              <div className="somatic-mono" style={{ fontSize: 10, textTransform: 'uppercase', color: 'var(--s-sage)', fontWeight: 600 }}>
                Today&apos;s Scheduled Plan (1-Tap Log &amp; Deduct)
              </div>
              {plannedMealsToday.map((pm) => (
                <button
                  key={pm.id}
                  type="button"
                  disabled={busy || pm.logged_today}
                  onClick={async () => {
                    setBusy(true)
                    try {
                      await onLogPlannedMeal(pm.id)
                      onClose()
                    } finally {
                      setBusy(false)
                    }
                  }}
                  className="somatic-card-btn"
                  style={{
                    minHeight: 'auto',
                    padding: 12,
                    borderColor: pm.logged_today ? 'var(--s-sage)' : undefined,
                    opacity: pm.logged_today ? 0.7 : 1,
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
                    <span style={{ fontSize: 13, fontWeight: 600 }}>{pm.title}</span>
                    <span className="somatic-mono" style={{ fontSize: 10, color: pm.logged_today ? 'var(--s-sage)' : 'var(--s-muted)', fontWeight: 600 }}>
                      {pm.logged_today ? 'Logged ✓' : 'Log & Deduct →'}
                    </span>
                  </div>
                  <div className="somatic-mono" style={{ fontSize: 11, color: 'var(--s-sage)', marginTop: 4, fontWeight: 600 }}>
                    {Math.round(pm.kcal)} kcal · {Math.round(pm.protein_g)}g P · {pm.sfa_g.toFixed(1)}g SFA
                  </div>
                </button>
              ))}
            </div>
          )}
          <div className="somatic-mono" style={{ fontSize: 10, textTransform: 'uppercase', color: 'var(--s-muted)', fontWeight: 600 }}>
            Protocol Blueprints
          </div>
          {BLUEPRINT_MEALS.map((m) => (
            <button
              key={m.id}
              type="button"
              disabled={busy}
              onClick={() => submitBlueprint(m)}
              className="somatic-card-btn"
              style={{ minHeight: 'auto', padding: 12 }}
            >
              <div style={{ fontSize: 13, fontWeight: 600 }}>{m.title}</div>
              <div style={{ fontSize: 11, color: 'var(--s-muted)', marginTop: 4, lineHeight: 1.4 }}>{m.subtitle}</div>
              <div className="somatic-mono" style={{ fontSize: 11, color: 'var(--s-sage)', marginTop: 6, fontWeight: 600 }}>
                {m.kcal} kcal · {m.protein_g}g P · {m.carbs_g}g C · {m.fat_g}g F · {m.sfa_g}g SFA
              </div>
            </button>
          ))}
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
              onClick={() => setManualMode('custom')}
              className={`somatic-seg-btn ${manualMode === 'custom' ? 'somatic-seg-btn-active' : ''}`}
            >
              <CameraUploadIcon size={13} />
              <span>Custom / Label</span>
            </button>
          </div>

          {manualMode === 'database' ? (
            <>
              {/* Quick-Pick Fridge & Protocol Staples */}
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5 }}>
                {FRIDGE_QUICK_PICKS.map((q) => (
                  <button
                    key={q.id}
                    type="button"
                    onClick={() => selectFood(q.id)}
                    className={`somatic-chip ${selectedFood.id === q.id || selectedFood.pair_id === q.id ? 'somatic-chip-active' : ''}`}
                    style={{ fontSize: 11, minHeight: 36, padding: '4px 10px' }}
                  >
                    {q.label}
                  </button>
                ))}
              </div>

              {/* Search + Category Filter */}
              <input
                type="text"
                placeholder="Filter foods (e.g. skyr, eggs, tomato, whey)..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="somatic-input"
              />

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                {CATEGORIES.map((c) => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => setCategory(c.id)}
                    className="somatic-chip"
                    style={{
                      fontSize: 11,
                      minHeight: 36,
                      padding: '4px 10px',
                      ...(category === c.id ? { borderColor: 'var(--s-sage)', color: 'var(--s-sage)', fontWeight: 600 } : {}),
                    }}
                  >
                    {c.label}
                  </button>
                ))}
              </div>

              {/* Food Dropdown + Weight Input */}
              <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1.8fr) minmax(0, 1fr)', gap: 8 }}>
                <label className="somatic-field-grow">
                  <span className="somatic-field-label">Food ({filteredFoods.length})</span>
                  <select
                    value={selectedFood.id}
                    onChange={(e) => selectFood(e.target.value, true)}
                    className="somatic-select"
                  >
                    {filteredFoods.length === 0 ? (
                      <option value={selectedFood.id}>No matches — {selectedFood.name}</option>
                    ) : (
                      filteredFoods.map((f) => (
                        <option key={f.id} value={f.id}>
                          {f.name}
                        </option>
                      ))
                    )}
                  </select>
                </label>

                <label className="somatic-field-grow">
                  <span className="somatic-field-label">Weight (g)</span>
                  <input
                    type="number"
                    inputMode="decimal"
                    min={0}
                    step="any"
                    value={grams}
                    onChange={(e) => setGrams(Math.max(0, Number(e.target.value)))}
                    className="somatic-input somatic-mono"
                  />
                </label>
              </div>

              {/* Quick Weight Chips */}
              <div style={{ display: 'flex', gap: 5, flexWrap: 'wrap' }}>
                {weightPresets.map((w) => (
                  <button
                    key={w.label}
                    type="button"
                    onClick={() => setGrams(w.value)}
                    className={`somatic-chip somatic-mono ${grams === w.value ? 'somatic-btn-active' : ''}`}
                    style={{ fontSize: 11, minHeight: 36, padding: '2px 9px' }}
                  >
                    {w.label}
                  </button>
                ))}
              </div>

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
                  <strong>{currentScaled.kcal} kcal</strong> · {currentScaled.protein_g}g P · {currentScaled.carbs_g}g C · {currentScaled.fat_g}g F
                  <div style={{ color: 'var(--s-muted)', fontSize: 10 }}>
                    SFA {currentScaled.sfa_g}g · SolFib {currentScaled.soluble_fiber_g}g · K {currentScaled.potassium_mg}mg · Mg {currentScaled.magnesium_mg}mg
                  </div>
                </div>
                <button
                  type="button"
                  onClick={addCurrentToPlate}
                  className="somatic-btn somatic-btn-compact"
                  style={{ flexShrink: 0, borderColor: 'var(--s-sage)', color: 'var(--s-sage)' }}
                >
                  + Plate
                </button>
              </div>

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
            /* Custom Food Free-Input + Nutrition Label Photo Upload (2-col zoom-safe grids) */
            <div style={{ display: 'flex', flexDirection: 'column', gap: 9 }}>
              <label className="somatic-field-grow">
                <span className="somatic-field-label">Custom Food / Product Name</span>
                <input
                  type="text"
                  placeholder="e.g. Mercadona Queso Batido, Almendras..."
                  value={customName}
                  onChange={(e) => setCustomName(e.target.value)}
                  className="somatic-input"
                />
              </label>

              <div className="somatic-grid-2">
                <label className="somatic-field-grow">
                  <span className="somatic-field-label">Weight (g)</span>
                  <input
                    type="number"
                    inputMode="decimal"
                    step="any"
                    value={customGrams}
                    onChange={(e) => setCustomGrams(e.target.value)}
                    className="somatic-input somatic-mono"
                  />
                </label>
                <label className="somatic-field-grow">
                  <span className="somatic-field-label">Kcal (opt)</span>
                  <input
                    type="number"
                    inputMode="decimal"
                    step="any"
                    placeholder="auto"
                    value={customKcal}
                    onChange={(e) => setCustomKcal(e.target.value)}
                    className="somatic-input somatic-mono"
                  />
                </label>
                <label className="somatic-field-grow">
                  <span className="somatic-field-label">Protein g (opt)</span>
                  <input
                    type="number"
                    inputMode="decimal"
                    step="any"
                    placeholder="auto"
                    value={customProtein}
                    onChange={(e) => setCustomProtein(e.target.value)}
                    className="somatic-input somatic-mono"
                  />
                </label>
                <label className="somatic-field-grow">
                  <span className="somatic-field-label">Carbs g (opt)</span>
                  <input
                    type="number"
                    inputMode="decimal"
                    step="any"
                    value={customCarbs}
                    onChange={(e) => setCustomCarbs(e.target.value)}
                    className="somatic-input somatic-mono"
                  />
                </label>
                <label className="somatic-field-grow">
                  <span className="somatic-field-label">Fat g (opt)</span>
                  <input
                    type="number"
                    inputMode="decimal"
                    step="any"
                    value={customFat}
                    onChange={(e) => setCustomFat(e.target.value)}
                    className="somatic-input somatic-mono"
                  />
                </label>
                <label className="somatic-field-grow">
                  <span className="somatic-field-label">SFA g (opt)</span>
                  <input
                    type="number"
                    inputMode="decimal"
                    step="any"
                    value={customSfa}
                    onChange={(e) => setCustomSfa(e.target.value)}
                    className="somatic-input somatic-mono"
                  />
                </label>
              </div>

              {/* Attach Picture of Nutrition Label */}
              <label
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: 10,
                  padding: '10px 12px',
                  borderRadius: 14,
                  border: '1px dashed var(--s-sage)',
                  background: 'var(--s-bg)',
                  cursor: 'pointer',
                  fontSize: 12,
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, minWidth: 0 }}>
                  <CameraUploadIcon size={18} />
                  <div style={{ minWidth: 0 }}>
                    <div style={{ fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {labelFileName ? `Attached: ${labelFileName}` : 'Attach Photo of Nutrition Label'}
                    </div>
                    <div style={{ fontSize: 10, color: 'var(--s-muted)' }}>
                      Stored on disk in Signals for nutrition parsing
                    </div>
                  </div>
                </div>
                <input
                  type="file"
                  accept="image/*"
                  capture="environment"
                  onChange={handleLabelFileChange}
                  style={{ display: 'none' }}
                />
              </label>

              {labelPreview && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8, padding: 8, borderRadius: 12, border: '1px solid var(--s-border)' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <img
                      src={labelPreview}
                      alt="Nutrition label preview"
                      style={{ width: 54, height: 54, objectFit: 'cover', borderRadius: 8 }}
                    />
                    <div style={{ flex: 1, fontSize: 11, color: 'var(--s-muted)' }}>Ready to upload ({labelMime})</div>
                    <button
                      type="button"
                      onClick={() => {
                        setLabelPreview('')
                        setLabelFileName('')
                      }}
                      className="somatic-chip"
                      style={{ fontSize: 11, minHeight: 36, padding: '4px 10px' }}
                    >
                      Remove
                    </button>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <select
                      value={visionMode}
                      onChange={(e) => setVisionMode(e.target.value as VisionMode)}
                      className="somatic-select"
                      style={{ flex: 1, fontSize: 11 }}
                      aria-label="Vision scan mode"
                    >
                      <option value="label">Nutrition Label</option>
                      <option value="meal">Meal Plate</option>
                      <option value="water">Water Bottle</option>
                      <option value="scale">Body Scale</option>
                    </select>
                    <button
                      type="button"
                      disabled={visionBusy}
                      onClick={() => void runVisionAnalysis()}
                      className="somatic-btn-primary"
                      style={{ fontSize: 11, minHeight: 36, padding: '6px 12px', flexShrink: 0 }}
                    >
                      {visionBusy ? 'Analyzing…' : 'Analyze Photo'}
                    </button>
                  </div>
                </div>
              )}

              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: 8,
                  padding: '8px 10px',
                  borderRadius: 12,
                  border: '1px solid var(--s-border)',
                  background: 'var(--s-bg)',
                }}
              >
                <div style={{ fontSize: 11, color: 'var(--s-muted)' }}>
                  Instant Plate Vision Scan (<span className="somatic-mono">POST /vision/analyze</span>)
                </div>
                <label className="somatic-chip somatic-chip-active" style={{ cursor: 'pointer', minHeight: 36, fontSize: 11 }}>
                  <span>Scan Meal Photo</span>
                  <input
                    type="file"
                    accept="image/*"
                    capture="environment"
                    onChange={(e) => handleQuickVisionFile(e, 'meal')}
                    style={{ display: 'none' }}
                  />
                </label>
              </div>

              {visionError && (
                <div className="somatic-banner-rust" style={{ fontSize: 11, padding: '8px 10px' }}>
                  {visionError}
                </div>
              )}

              <input
                type="text"
                placeholder="Optional note (e.g. Lidl back label)..."
                value={customNotes}
                onChange={(e) => setCustomNotes(e.target.value)}
                className="somatic-input"
              />

              {uploadStatus && (
                <div className="somatic-banner-sage" style={{ fontSize: 11, padding: '8px 10px' }}>
                  {uploadStatus}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* VISION ANALYSIS RESULTS MODAL */}
      <SomaticModal
        open={visionModalOpen}
        onClose={() => setVisionModalOpen(false)}
        eyebrow={
          visionResult?.is_placeholder
            ? `Vision Preview · ${visionResult.provider}`
            : 'Vision Analysis'
        }
        title={
          visionResult
            ? `Vision Scan (${visionResult.mode.toUpperCase()})`
            : 'Vision Results'
        }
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
              {visionResult.mode !== 'water' && visionResult.mode !== 'scale' && (
                <button
                  type="button"
                  onClick={applyVisionToCustomForm}
                  className="somatic-btn"
                  style={{ fontSize: 12 }}
                >
                  Copy to Custom
                </button>
              )}
              {visionResult.mode !== 'scale' && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void submitVisionResult()}
                  className="somatic-btn-primary"
                  style={{ flex: 1 }}
                >
                  {visionResult.mode === 'water' && visionResult.water_estimate
                    ? `Log +${visionResult.water_estimate.amount_ml} ml`
                    : 'Apply & Log'}
                </button>
              )}
            </div>
          )
        }
      >
        {visionResult && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {visionResult.is_placeholder && (
              <div className="somatic-banner-amber" style={{ fontSize: 11, padding: '8px 10px' }}>
                <strong>Placeholder Vision Estimator:</strong> Review values before logging ({visionResult.schema_version}).
              </div>
            )}

            {visionResult.requires_cooked_dry_confirmation && (
              <div style={{ padding: '10px 12px', borderRadius: 12, border: '1px solid var(--s-amber)', background: 'var(--s-bg)', display: 'flex', flexDirection: 'column', gap: 6 }}>
                <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--s-amber)' }}>
                  Cooked vs. Dry Grain Safeguard Confirmation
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

            {visionResult.detected_items.length > 0 && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                <div style={{ fontSize: 11, fontWeight: 700, color: 'var(--s-muted)' }}>
                  Detected Plate Items ({visionResult.detected_items.length})
                </div>
                {visionResult.detected_items.map((it) => (
                  <div
                    key={`${it.food_id}-${it.name}`}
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
                        {it.portion_label} · {it.estimated_grams}g · P {it.protein_g}g · C {it.carbs_g}g · F {it.fat_g}g (SFA {it.sfa_g}g)
                      </div>
                    </div>
                    <div style={{ textAlign: 'right', flexShrink: 0 }}>
                      <div className="somatic-mono" style={{ fontSize: 12, fontWeight: 700, color: 'var(--s-sage)' }}>
                        {Math.round(it.kcal)} kcal
                      </div>
                      <div className="somatic-mono" style={{ fontSize: 10, color: 'var(--s-muted)' }}>
                        {Math.round(it.confidence * 100)}% conf
                      </div>
                    </div>
                  </div>
                ))}
                <div className="somatic-mono" style={{ fontSize: 11, padding: '6px 10px', borderRadius: 10, background: 'var(--s-bg)', border: '1px solid var(--s-border)', display: 'flex', justifyContent: 'space-between' }}>
                  <span>Total</span>
                  <span>
                    {Math.round(visionResult.totals.kcal)} kcal · {visionResult.totals.protein_g}g P · {visionResult.totals.carbs_g}g C · {visionResult.totals.fat_g}g F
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
