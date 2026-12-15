import { MuscleStatusMap } from './components/somatic/somaticTypes'

export const APP_LAUNCH_DATE = '2026-11-22'

export type MoodState =
  | 'focused_energized'
  | 'locked_in'
  | 'happy_grateful'
  | 'good'
  | 'motivated'
  | 'neutral'
  | 'tired_drained'
  | 'restless'
  | 'stressed'
  | 'frustrated_angry'
  | 'low_self_esteem'
  | 'overwhelmed'
  | 'sad_hurt'
  | 'horrible'
  | 'depressed'

export interface MoodAnalytics {
  total_checkins: number
  voice_notes_count: number
  valence_summary: {
    positive_pct: number
    neutral_pct: number
    challenging_pct: number
  }
  mood_distribution: Array<{ mood: string; count: number; pct: number }>
  top_triggers: Array<{ tag: string; count: number; challenging_pct: number }>
  physio_correlations: {
    avg_sleep_positive: number | null
    avg_sleep_challenging: number | null
    avg_steps_positive: number | null
    avg_steps_challenging: number | null
    avg_water_positive_l?: number | null
    avg_water_challenging_l?: number | null
    workout_day_positive_pct?: number | null
    workout_day_challenging_pct?: number | null
  }
}

export interface StrengthSetDetail {
  set: number
  weight_kg: number
  reps: number
  done?: boolean
}

export interface StrengthLogEntry {
  id: string
  workout_id?: string | null
  date: string
  created_at?: string
  workout_day: string
  exercise_id: string
  exercise_name: string
  sets_completed: number
  reps: number
  weight_kg: number
  rpe: number
  set_details: StrengthSetDetail[]
  notes?: string | null
}

export interface StrengthGoalProgress {
  start_kg: number
  home_cap_kg?: number
  target_kg: number
  current_kg: number
  pct: number
  absolute_pct: number
  home_cap_reached?: boolean
}

export interface StrengthProgressSummary {
  last_by_exercise: Record<string, StrengthLogEntry>
  prev_by_exercise?: Record<string, StrengthLogEntry>
  pr_by_exercise: Record<string, { max_weight_kg: number; best_reps_at_max: number; est_1rm_kg: number; date: string }>
  today_logs: StrengthLogEntry[]
  today_logged_ids: string[]
  goals: {
    bench_press: StrengthGoalProgress
    db_bicep_curl: StrengthGoalProgress
  }
}

export type LabPhase = 'baseline' | 'week_12' | 'week_24'

export interface HomaValues {
  fasting_glucose_mg_dl: number | null
  fasting_insulin_uiu_ml: number | null
  homa_ir: number | null
}

export type CatalogCategory = 'carb' | 'protein' | 'legume' | 'veg' | 'fat' | 'supplement'

export interface LabelAdditive {
  code: string
  name: string
  category?: string
}

export interface CatalogFood {
  label_override?: number
  source?: string
  id: string
  name: string
  brand?: string
  default_store?: string
  category: CatalogCategory
  default_pack_grams: number
  kcal_per_100g: number
  protein_per_100g: number
  carbs_per_100g: number
  fat_per_100g: number
  sfa_per_100g: number
  fiber_per_100g: number
  soluble_fiber_per_100g: number
  epa_dha_mg_per_100g: number
  micronutrients_per_100g?: Record<string, number>
}

export interface FoodFrequencyEntry {
  food_id: string
  name: string
  category: string
  count_7d: number
  count_30d: number
  days_7d: number
  days_30d: number
  total_grams_7d: number
  total_grams_30d: number
  last_date: string
}

export interface ExposureSnapshot {
  food_frequency: {
    diversity_7d: number
    diversity_30d: number
    top_foods: FoodFrequencyEntry[]
  }
  chemical_exposure: {
    additives: Array<LabelAdditive & { count_7d: number; count_30d: number; source_foods: string[]; sources_7d?: Record<string, number>; sources_30d?: Record<string, number>; last_date: string }>
    nova_7d_kcal_pct: Record<`nova_${1 | 2 | 3 | 4}`, number>
    unclassified_7d_kcal_pct: number
    additive_free_days_7d: number
    additive_free_streak: number
    logged_days_7d: number
  }
}

export interface NutrientSource {
  food_id: string
  label: string
  grams: number
  yield_text: string
  tag: string
  prep_time?: string
  cost_tier?: string
  spain_price_eur?: string
  pct_target?: number
  source_type?: string
}

export interface NutrientCoverage {
  key: string
  label: string
  cluster: string
  value: number
  target: number
  unit: string
  pct: number
  swap: string
  alternatives?: NutrientSource[]
}

export interface SomaticState {
  today: string
  food_catalog?: CatalogFood[]
  custom_foods?: CatalogFood[]
  exposure?: ExposureSnapshot
  profile: {
    id: string
    age: number
    height_cm: number
    baseline_weight_kg: number
    target_weight_min_kg: number
    target_weight_max_kg: number
    baseline_waist_cm: number
    clinical_waist_threshold_cm: number
    goal_waist_cm: number
    bmr_floor_kcal: number
    eating_window_start: string
    eating_window_end: string
    caffeine_cutoff: string
    screen_off_time: string
    sleep_target_start: string
    sleep_target_end: string
    diet_start_date: string
    protocol_week: number
  }
  measurements: Array<{
    id: string
    date: string
    weight_kg: number
    waist_cm: number
    whtr: number
    neck_cm?: number
    chest_cm?: number
    hip_cm?: number
    navy_bf_pct?: number
    peritoneal_tension_score?: number
    belt_notch?: number
    is_fasted: number
  }>
  water_today: Array<{
    id: string
    timestamp: string
    amount_ml: number
    beverage_type: string
  }>
  food_today: Array<{
    photo_uri?: string | null
    id: string
    timestamp: string
    meal_slot: string
    items?: Array<{ food_id?: string; name: string; grams?: number; kcal?: number }>
    total_kcal: number
    total_protein_g: number
    total_carbs_g: number
    total_fat_g: number
    total_sfa_g: number
    total_fiber_g: number
    total_soluble_fiber_g: number
    total_epa_dha_mg: number
  }>
  workouts_14d: Array<{
    created_at?: string
    id: string
    date: string
    modality: string
    exercise_id?: string | null
    duration_min: number
    met_value: number
    met_minutes: number
    rpe?: number | null
    exercises?: Array<{ id?: string; name?: string; sets?: number; reps?: number; weight_kg?: number; rpe?: number }>
    completed: number
  }>
  habits_14d: Array<{
    date: string
    day_mode: string
    sleep_hours: number
    steps_count: number
    tva_vacuums_done: number
    etre_168_adhered: number
    caffeine_before_1400: number
    kitchen_closed_1930: number
    screens_off_2130: number
    epa_dha_2000mg: number
    morning_stretch_done?: number
    stretch_steps?: string[]
    commute_to_work?: number
    commute_to_home?: number
    reading_20_pages?: number
  }>
  pending_labels?: Array<{
    id: string
    date: string
    food_name: string
    grams?: number
    filename: string
    status: string
    notes?: string
    created_at: string
  }>
  moods_14d: Array<{
    id: string
    timestamp: string
    date: string
    period: string
    mood: MoodState
    context_tags: string[]
    note?: string
    guided_prompt?: string | null
    voice_filename?: string | null
    voice_duration_sec?: number | null
    transcript?: string | null
  }>
  moods_all?: Array<{
    id: string
    timestamp: string
    date: string
    period: string
    mood: MoodState
    context_tags: string[]
    note?: string
    guided_prompt?: string | null
    voice_filename?: string | null
    voice_duration_sec?: number | null
    transcript?: string | null
  }>
  mood_analytics?: MoodAnalytics
  strength_progress?: StrengthProgressSummary
  labs: Array<HomaValues & {
    id: string
    date: string
    phase: string
    alt_u_l: number | null
    fasting_triglycerides_mg_dl: number | null
    hba1c_pct: number | null
  }>
  diagnostics: {
    effective_day_mode: string
    short_sleep_defense_active: boolean
    short_sleep_7d_count: number
    med_survival_active: boolean
    consecutive_depressed_days: number
    weekly_met_min: number
    targets: {
      kcal: number
      kcal_reason?: string
      protein_g: number
      carbs_g: number
      fat_g: number
      sfa_cap_g: number
      soluble_fiber_g: number
    }
    insights: Array<{
      id: string
      category: string
      severity: 'positive' | 'info_reassurance' | 'warning' | 'defense_active'
      title: string
      message: string
      action_label?: string
    }>
    micronutrients_today?: Record<string, number>
    nutrient_gaps?: NutrientCoverage[]
    nutrient_coverage?: NutrientCoverage[]
    nutrient_alarm_count?: number
    critical_nutrient_alarms?: string[]
    brain_deficit_active?: boolean
    missing_brain_nutrients?: string[]
    hydration_pct?: number
    hydration_critical?: boolean
    sedentary_stagnation?: boolean
    stiffness_warning_active?: boolean
    commute_km?: number
    activity_tier?: 'sedentary' | 'light' | 'active_commuter' | 'optimal'
    muscle_activation_map?: MuscleStatusMap
    avg_water_7d_l?: number
    late_water_pct?: number
    days_until_leptin_refeed?: number
    hydration_blocks?: {
      morning_ml: number
      afternoon_ml: number
      evening_ml: number
    }
  }
}

export interface HistoryDaySummary {
  date: string
  kcal: number
  protein_g: number
  water_ml: number
  workouts_count: number
  met_min: number
  steps: number
  commute_km: number
  morning_stretch_done: boolean
  tva_done: boolean
  mood: string | null
  weight_kg: number | null
  waist_cm: number | null
}

export interface BlueprintMeal {
  id: string
  slot: 'meal_1' | 'meal_2' | 'meal_3' | 'supplement'
  title: string
  subtitle: string
  kcal: number
  protein_g: number
  carbs_g: number
  fat_g: number
  sfa_g: number
  fiber_g: number
  soluble_fiber_g: number
  epa_dha_mg: number
  micronutrients?: Record<string, number>
  items?: Array<{ food_id: string; name: string; grams: number }>
}

export const BLUEPRINT_MEALS: BlueprintMeal[] = [
  {
    id: 'bp_core_plate',
    slot: 'meal_2',
    title: 'Core Blueprint · Eggs + Baby Tomatoes + Skin-On Oven Potatoes + Lidl Hummus',
    subtitle: '2 Whole Eggs (120g) + Baby Tomatoes (150g) + Oven Baby Potatoes w/ Skin (250g) + Lidl Hummus Clásico (80g)',
    kcal: 711,
    protein_g: 27.0,
    carbs_g: 64.4,
    fat_g: 38.0,
    sfa_g: 6.48,
    fiber_g: 10.9,
    soluble_fiber_g: 4.6,
    epa_dha_mg: 44,
    items: [
      { food_id: 'eggs_whole_cooked', name: 'Whole Eggs (2)', grams: 120 },
      { food_id: 'baby_tomatoes', name: 'Baby Tomatoes', grams: 150 },
      { food_id: 'potato_oven_190c', name: 'Oven Baby Potatoes', grams: 250 },
      { food_id: 'lidl_hummus_clasico', name: 'Lidl Hummus Clásico', grams: 80 },
    ],
    micronutrients: {
      magnesium_mg: 148.1,
      potassium_mg: 2012,
      iron_mg: 5.76,
      zinc_mg: 3.67,
      folate_mcg: 183,
      vitamin_b12_mcg: 1.33,
      choline_mg: 421.5,
      vitamin_c_mg: 56.0,
      vitamin_d_mcg: 2.64,
      calcium_mg: 138,
      selenium_mcg: 41.6,
    },
  },
  {
    id: 'bp_core_plate_4eggs',
    slot: 'meal_2',
    title: 'Core Blueprint (4 Eggs) · 4 Eggs + Baby Tomatoes + Skin-On Oven Potatoes + Lidl Hummus',
    subtitle: '4 Whole Eggs (240g) + Baby Tomatoes (150g) + Oven Baby Potatoes w/ Skin (250g) + Lidl Hummus Clásico (60g)',
    kcal: 829,
    protein_g: 41.1,
    carbs_g: 62.8,
    fat_g: 44.9,
    sfa_g: 9.82,
    fiber_g: 10.1,
    soluble_fiber_g: 4.2,
    epa_dha_mg: 88,
    items: [
      { food_id: 'eggs_whole_cooked', name: 'Whole Eggs (4)', grams: 240 },
      { food_id: 'baby_tomatoes', name: 'Baby Tomatoes', grams: 150 },
      { food_id: 'potato_oven_190c', name: 'Oven Baby Potatoes', grams: 250 },
      { food_id: 'lidl_hummus_clasico', name: 'Lidl Hummus Clásico', grams: 60 },
    ],
    micronutrients: {
      magnesium_mg: 148.0,
      potassium_mg: 2145,
      iron_mg: 7.42,
      zinc_mg: 4.94,
      folate_mcg: 225,
      vitamin_b12_mcg: 2.66,
      choline_mg: 774.5,
      vitamin_c_mg: 56.0,
      vitamin_d_mcg: 5.28,
      calcium_mg: 196,
      selenium_mcg: 78.6,
    },
  },
]

/**
 * Ramanujan inverse-width ellipse helper for 2D parametric torso morphing.
 * Exact formula verified against Occamy red-team audit:
 * W = 101 cm, a = 1.1955 -> width ~34.94 cm, depth ~29.23 cm
 * W = 88 cm,  a = 1.3060 -> width ~31.59 cm, depth ~24.19 cm
 */
export function computeTorsoGeometry(waistCm: number, chestCm = 110, hipCm = 106) {
  const progress = Math.max(0, Math.min(1, (101 - waistCm) / (101 - 88)))
  const aspectRatio = 1.1955 + progress * (1.3060 - 1.1955)
  const denom = Math.PI * (3 * (aspectRatio + 1) - Math.sqrt((3 * aspectRatio + 1) * (aspectRatio + 3)))
  const ellipseFactor = (2 * aspectRatio) / denom
  const waistWidthCm = waistCm * ellipseFactor
  const waistDepthCm = waistWidthCm / aspectRatio
  const chestWidthCm = chestCm * 0.345
  const hipWidthCm = hipCm * 0.342
  return {
    waistWidthCm: Number(waistWidthCm.toFixed(2)),
    waistDepthCm: Number(waistDepthCm.toFixed(2)),
    chestWidthCm: Number(chestWidthCm.toFixed(2)),
    hipWidthCm: Number(hipWidthCm.toFixed(2)),
    progress,
  }
}

const MONTH_NAMES = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
]

export function formatDisplayDate(isoDate: string): string {
  const parts = String(isoDate || '').split('-')
  if (parts.length !== 3) return isoDate
  const year = parts[0]
  const monthIdx = Number(parts[1]) - 1
  const day = Number(parts[2])
  if (!Number.isFinite(day) || monthIdx < 0 || monthIdx > 11) return isoDate
  return `${String(day).padStart(2, '0')} ${MONTH_NAMES[monthIdx]} ${year}`
}

export interface IntakeBarMetric {
  key: string
  label: string
  eaten: number
  target: number
  unit: string
  pct: number
  delta: number
  bound: 'target' | 'max' | 'min'
  status: 'ok' | 'warn' | 'over' | 'under'
}

export interface AdditiveItem {
  code: string
  name: string
  risk: string
  count?: number
  sources?: string[]
}

export interface FoodAuditEntry {
  food_name: string
  grams: number
  kcal: number
  sugar_g: number
  added_sugar_g: number
  natural_sugar_note: string
  sodium_mg: number
  nova_group: number | null
  ingredients_text: string
  additives: AdditiveItem[]
}

export interface DailyAuditSummary {
  nova_kcal_pct: Record<string, number>
  additives_tally: AdditiveItem[]
  food_entries_audit: FoodAuditEntry[]
}

export interface PlanMealItem {
  food_id: string
  name: string
  planned_grams: number
  stock_grams: number
  in_stock: boolean
}

export interface PlanMealEntry {
  id: number
  week_number: number
  day_of_week: number
  meal_slot: string
  title: string
  kcal: number
  protein_g: number
  sfa_g: number
  logged_today: boolean
  items: PlanMealItem[]
}

export interface PantryInventoryItem {
  food_id: string
  name: string
  category: string
  default_store: string
  stock_grams: number
  weekly_need_grams: number
  default_pack_grams: number
  approx_pack_price_eur: number
  nova_group: number
}

export interface ShoppingListItem {
  food_id: string
  name: string
  store: string
  category: string
  weekly_need_grams: number
  stock_grams: number
  deficit_grams: number
  packs_to_buy: number
  est_cost_eur: number
  reminder_text: string
}

export interface PlanPayload {
  week_number: number
  date: string
  intake_bars: IntakeBarMetric[]
  audit: DailyAuditSummary
  days: Array<{ day_of_week: number; meals: PlanMealEntry[] }>
  pantry: PantryInventoryItem[]
  shopping_list: {
    total_est_eur: number
    items_count: number
    items: ShoppingListItem[]
  }
  reminders: {
    available: boolean
    lists: string[]
    default_list: string
    reason?: string
  }
}

export type VisionMode = 'meal' | 'water' | 'label' | 'scale'

export interface VisionDetectedItem {
  food_id: string
  name: string
  portion_label: string
  estimated_grams: number
  kcal: number
  protein_g: number
  carbs_g: number
  fat_g: number
  sfa_g: number
  fiber_g: number
  soluble_fiber_g: number
  confidence: number | null
  cooked_state_note?: string | null
}

export interface VisionRequest {
  mode: VisionMode
  image_base64: string
  mime_type?: string
  ingredients_image_base64?: string
  ingredients_mime_type?: string
  hint?: string
  grams_override?: number
  date?: string
  meal_slot?: string
}

export interface VisionLabelNutrition {
  product_name: string
  brand?: string
  default_store?: string
  category?: CatalogCategory
  serving_grams: number
  default_pack_grams?: number
  kcal_per_100g: number | null
  protein_per_100g: number | null
  carbs_per_100g: number | null
  fat_per_100g: number | null
  sfa_per_100g: number | null
  fiber_per_100g: number | null
  soluble_fiber_per_100g: number | null
  epa_dha_mg_per_100g: number | null
  total_sugar_per_100g?: number | null
  added_sugar_per_100g?: number | null
  sodium_mg_per_100g?: number | null
  salt_g_per_100g?: number | null
  micronutrients_per_100g?: Record<string, number>
  ingredients_text?: string
  nova_group: number | null
  nova_rationale?: string
  low_confidence_fields?: string[]
  additives: LabelAdditive[]
  confidence: number | null
}

export interface VisionAnalysisResponse {
  ok: boolean
  is_placeholder: boolean
  provider: string
  schema_version: string
  mode: VisionMode
  detected_type: VisionMode
  confidence: number | null
  summary: string
  image_bytes: number
  ingredients_image_bytes?: number
  mime_type: string
  date: string | null
  meal_slot: string | null
  detected_items: VisionDetectedItem[]
  water_estimate: {
    amount_ml: number
    container_type: string
    beverage_type: string
    confidence: number
  } | null
  label_nutrition: VisionLabelNutrition | null
  scale_reading: {
    weight_kg: number
    confidence: number
    unit: string
  } | null
  requires_cooked_dry_confirmation: boolean
  totals: {
    kcal: number
    protein_g: number
    carbs_g: number
    fat_g: number
    sfa_g: number
    fiber_g: number
    soluble_fiber_g: number
  }
  warnings: string[]
}

export interface OutboxEntry {
  mutation_id: string
  endpoint: string
  payload: Record<string, unknown>
  created_at: string
  attempts: number
  last_error?: string
}

