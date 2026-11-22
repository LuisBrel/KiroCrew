export type AnatomicalView = 'anterior' | 'lateral' | 'posterior'
export type BasePose = 'anterior' | 'oblique_anterior' | 'lateral' | 'oblique_posterior' | 'posterior'
export type TurntableAngle = 0 | 45 | 90 | 135 | 180 | 225 | 270 | 315

export const TURNTABLE_ANGLES: readonly TurntableAngle[] = [0, 45, 90, 135, 180, 225, 270, 315] as const

export const ANGLE_TO_POSE: Record<TurntableAngle, { pose: BasePose; mirrored: boolean }> = {
  0: { pose: 'anterior', mirrored: false },
  45: { pose: 'oblique_anterior', mirrored: false },
  90: { pose: 'lateral', mirrored: false },
  135: { pose: 'oblique_posterior', mirrored: false },
  180: { pose: 'posterior', mirrored: false },
  225: { pose: 'oblique_posterior', mirrored: true },
  270: { pose: 'lateral', mirrored: true },
  315: { pose: 'oblique_anterior', mirrored: true },
}

export const ANGLE_LABELS: Record<TurntableAngle, string> = {
  0: '0° Front',
  45: '45° Front-Right ¾',
  90: '90° Right Profile',
  135: '135° Back-Right ¾',
  180: '180° Back',
  225: '225° Back-Left ¾',
  270: '270° Left Profile',
  315: '315° Front-Left ¾',
}

export const ALL_MUSCLE_ZONES = [
  'chest',
  'front_delts',
  'side_delts',
  'rear_delts',
  'biceps',
  'triceps',
  'forearms',
  'abs_rectus',
  'obliques',
  'tva_core',
  'quads',
  'tibialis',
  'traps',
  'lats',
  'rhomboids',
  'lower_back',
  'glutes',
  'hamstrings',
  'calves',
] as const

export type MuscleZoneId = (typeof ALL_MUSCLE_ZONES)[number]

export type MuscleState = 'worked_today' | 'worked_week' | 'unworked' | 'neutral'

export type MuscleStatusMap = Partial<Record<MuscleZoneId, MuscleState>>

export interface Anthropometrics {
  weightKg: number
  waistCm: number
  chestCm: number
  hipCm: number
}

export const GOAL_ANTHROPOMETRICS: Anthropometrics = {
  weightKg: 88,
  waistCm: 88,
  chestCm: 110,
  hipCm: 98,
}

export interface PhysiologicalAlerts {
  brainProcessingDeficit: boolean
  hydrationPct: number
  hydrationCritical: boolean
  sedentaryStagnation: boolean
  stiffnessRisk?: boolean
}

export interface SomaticBodyMapProps {
  angle: TurntableAngle
  styleMode?: 'line' | 'silhouette'
  dark?: boolean
  anthropometrics: Anthropometrics
  goalAnthropometrics?: Anthropometrics
  showGoalGhost?: boolean
  showUnworkedGaps?: boolean
  showVatFocus?: boolean
  muscleStatus: MuscleStatusMap
  selectedMuscle?: MuscleZoneId | null
  onSelectMuscle?: (zone: MuscleZoneId) => void
  alerts: PhysiologicalAlerts
  className?: string
}

export const MUSCLE_LABELS: Record<MuscleZoneId, string> = {
  chest: 'Pectorals (Chest)',
  front_delts: 'Anterior Deltoids',
  side_delts: 'Lateral Deltoids',
  rear_delts: 'Posterior Deltoids',
  biceps: 'Biceps Brachii',
  triceps: 'Triceps Brachii',
  forearms: 'Forearms & Grip',
  abs_rectus: 'Rectus Abdominis',
  obliques: 'External Obliques',
  tva_core: 'Transverse Abdominis (TVA)',
  quads: 'Quadriceps',
  tibialis: 'Tibialis Anterior',
  traps: 'Trapezius',
  lats: 'Latissimus Dorsi',
  rhomboids: 'Rhomboids & Mid-Back',
  lower_back: 'Erector Spinae',
  glutes: 'Gluteus Maximus & Medius',
  hamstrings: 'Hamstrings',
  calves: 'Gastrocnemius & Soleus',
}
