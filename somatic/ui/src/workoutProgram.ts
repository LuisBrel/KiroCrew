import { MuscleZoneId } from './components/somatic/somaticTypes'

export const PROGRAM_START_DATE = '2026-11-23'

export interface StretchStep {
  id: string
  stepNumber: number
  label: string
  title: string
  durationSec: number
  row: number // 0..5 in 2-col x 6-row morning_stretch_croc.jpg
  col: number // 0..1
  cue: string
  focusArea: string
}

export const STRETCH_ROUTINE_STEPS: StretchStep[] = [
  {
    id: 'warm_up',
    stepNumber: 1,
    label: '1. Gentle Warm-Up (1–2m)',
    title: 'Gentle Warm-Up',
    durationSec: 90,
    row: 0,
    col: 0,
    cue: 'March lightly in place, swing arms easily, and open ribcage with slow nasal breaths.',
    focusArea: 'Full Body / Circulation',
  },
  {
    id: 'neck_side',
    stepNumber: 2,
    label: '2. Neck Side Stretch (1m)',
    title: 'Neck Side Stretch',
    durationSec: 60,
    row: 0,
    col: 1,
    cue: 'Drop right ear gently toward right shoulder for 30s, then switch sides without forcing.',
    focusArea: 'Cervical Spine & Upper Traps',
  },
  {
    id: 'wrist_finger',
    stepNumber: 3,
    label: '3. Wrist & Finger Stretch (1m)',
    title: 'Wrist & Finger Stretch',
    durationSec: 60,
    row: 1,
    col: 0,
    cue: 'Extend one arm forward, gently draw fingers back for 30s, then switch hands.',
    focusArea: 'Forearms & Wrists',
  },
  {
    id: 'seated_chest',
    stepNumber: 4,
    label: '4. Seated Chest Opener (1m)',
    title: 'Seated Chest Opener',
    durationSec: 60,
    row: 1,
    col: 1,
    cue: 'Sit tall with hands behind hips, lift sternum gently, and roll shoulders back.',
    focusArea: 'Chest & Front Delts',
  },
  {
    id: 'cat_cow',
    stepNumber: 5,
    label: '5. Cat-Cow (1–2m)',
    title: 'Cat-Cow',
    durationSec: 90,
    row: 2,
    col: 0,
    cue: 'Inhale to arch spine and lift chest; exhale to round spine smoothly segment by segment.',
    focusArea: 'Thoracic & Lumbar Spine',
  },
  {
    id: 'knees_to_chest',
    stepNumber: 6,
    label: '6. Knees-to-Chest (1m)',
    title: 'Knees-to-Chest',
    durationSec: 60,
    row: 2,
    col: 1,
    cue: 'Lie on back, hug both knees softly toward chest, keep lower back flat on mat.',
    focusArea: 'Lower Back & Glutes',
  },
  {
    id: 'glute_bridge',
    stepNumber: 7,
    label: '7. Glute Bridge (1m)',
    title: 'Glute Bridge',
    durationSec: 60,
    row: 3,
    col: 0,
    cue: 'Drive through heels, squeeze glutes at the top for 2–3s without over-arching lumbar spine.',
    focusArea: 'Glutes & Hip Flexors',
  },
  {
    id: 'reclined_twist',
    stepNumber: 8,
    label: '8. Reclined Spinal Twist (2m)',
    title: 'Reclined Spinal Twist',
    durationSec: 120,
    row: 3,
    col: 1,
    cue: 'Drop bent knees gently to one side for 60s, keep shoulders grounded, then switch sides.',
    focusArea: 'Lumbar Spine & Obliques',
  },
  {
    id: 'inner_thigh',
    stepNumber: 9,
    label: '9. Inner Thigh Stretch (1m)',
    title: 'Inner Thigh Stretch',
    durationSec: 60,
    row: 4,
    col: 0,
    cue: 'Lie on back, open legs comfortably into a wide V, relax inner thighs on each exhale.',
    focusArea: 'Adductors & Hips',
  },
  {
    id: 'childs_pose',
    stepNumber: 10,
    label: '10. Child’s Pose (1m)',
    title: 'Child’s Pose',
    durationSec: 60,
    row: 4,
    col: 1,
    cue: 'Sit hips back toward heels, reach arms long forward, breathe wide into lower ribs.',
    focusArea: 'Lats, Shoulders & Back',
  },
  {
    id: 'low_lunge',
    stepNumber: 11,
    label: '11. Low Lunge (2m)',
    title: 'Low Lunge',
    durationSec: 120,
    row: 5,
    col: 0,
    cue: 'Step one foot forward, sink hips gently forward 60s per side with upright torso.',
    focusArea: 'Hip Flexors & Quads',
  },
  {
    id: 'calf_ankle',
    stepNumber: 12,
    label: '12. Calf & Ankle Stretch (1m)',
    title: 'Calf & Ankle Stretch',
    durationSec: 60,
    row: 5,
    col: 1,
    cue: 'Extend front heel down and hinge slightly for 30s per leg to decompress calves and ankles.',
    focusArea: 'Calves, Achilles & Ankles',
  },
]

export interface StrengthExerciseSpec {
  id: string
  name: string
  equipment: 'Bench Press' | 'Dumbbells' | 'Bench + DB' | 'Bodyweight / DB'
  targetSets: number
  repRange: string
  defaultReps: number
  defaultWeightKg: number
  weightStepKg: number
  isTimedSec?: boolean
  met: number
  defaultMin: number
  primary_muscles: MuscleZoneId[]
  secondary_muscles: MuscleZoneId[]
  cue: string
  slotFilename: string
  imageUrl: string
  isGoalLift?: 'bench_press' | 'db_bicep_curl'
}

export interface SupersetSpec {
  id: string
  label: string
  restNote: string
  exercises: [StrengthExerciseSpec, StrengthExerciseSpec]
}

export interface StrengthDayPlan {
  id: 'day_1' | 'day_2' | 'day_3'
  weekdayNumber: number // 1=Mon, 3=Wed, 5=Fri
  shortLabel: string
  title: string
  subtitle: string
  posterUrl: string
  targetDurationMin: number
  met: number
  supersets: SupersetSpec[]
}

const exImg = (id: string) => `/apps/somatic/api/assets/exercises/${id}.png`

export const HOME_STRENGTH_DAYS: StrengthDayPlan[] = [
  {
    id: 'day_1',
    weekdayNumber: 1,
    shortLabel: 'Day 1 · Mon',
    title: 'Day 1 (Mon) · Heavy Bench, Back & Arms',
    subtitle: '33 min max · 3 alternating supersets · Bench Press (start 42 kg → 100 kg) & Strict DB Curl (10 kg → 25 kg)',
    posterUrl: '/apps/somatic/api/assets/day1_mon_croc.jpg',
    targetDurationMin: 33,
    met: 5.4,
    supersets: [
      {
        id: 'd1_s1',
        label: 'Superset 1 · Chest & Lats (12 min)',
        restNote: 'Alternate A → B, then rest 60s. Add +1 rep/week until top of range, then +2 kg.',
        exercises: [
          {
            id: 'bench_press',
            name: 'Barbell Bench Press',
            equipment: 'Bench Press',
            targetSets: 4,
            repRange: '6–10',
            defaultReps: 8,
            defaultWeightKg: 42,
            weightStepKg: 2,
            met: 5.4,
            defaultMin: 7,
            primary_muscles: ['chest', 'front_delts', 'triceps'],
            secondary_muscles: ['side_delts'],
            cue: '2s controlled descent to mid-chest, planted feet, drive explosively. Home bench cap: 50 kg.',
            slotFilename: 'bench_press.png',
            imageUrl: exImg('bench_press'),
            isGoalLift: 'bench_press',
          },
          {
            id: 'single_arm_db_row',
            name: 'Single-Arm Bench Dumbbell Row',
            equipment: 'Bench + DB',
            targetSets: 4,
            repRange: '8–12 / side',
            defaultReps: 10,
            defaultWeightKg: 14,
            weightStepKg: 1,
            met: 5.0,
            defaultMin: 6,
            primary_muscles: ['lats', 'rhomboids', 'biceps'],
            secondary_muscles: ['rear_delts', 'forearms'],
            cue: 'Brace free hand on bench, pull elbow toward hip pocket, pause 1s at top.',
            slotFilename: 'single_arm_db_row.png',
            imageUrl: exImg('single_arm_db_row'),
          },
        ],
      },
      {
        id: 'd1_s2',
        label: 'Superset 2 · Posterior Chain & Shoulders (11 min)',
        restNote: 'Alternate A → B, then rest 60s.',
        exercises: [
          {
            id: 'db_rdl',
            name: 'Dumbbell Romanian Deadlift (RDL)',
            equipment: 'Dumbbells',
            targetSets: 3,
            repRange: '10–12',
            defaultReps: 10,
            defaultWeightKg: 14,
            weightStepKg: 1,
            met: 5.5,
            defaultMin: 6,
            primary_muscles: ['hamstrings', 'glutes', 'lower_back'],
            secondary_muscles: ['forearms', 'traps'],
            cue: 'Push hips straight back keeping DBs shaved along thighs; feel deep hamstring stretch.',
            slotFilename: 'db_rdl.png',
            imageUrl: exImg('db_rdl'),
          },
          {
            id: 'db_overhead_press',
            name: 'Dumbbell Overhead Shoulder Press',
            equipment: 'Dumbbells',
            targetSets: 3,
            repRange: '8–12',
            defaultReps: 9,
            defaultWeightKg: 10,
            weightStepKg: 1,
            met: 5.0,
            defaultMin: 5,
            primary_muscles: ['front_delts', 'side_delts', 'triceps'],
            secondary_muscles: ['traps', 'tva_core'],
            cue: 'Ribcage stacked over pelvis, press smoothly overhead without flaring lower back.',
            slotFilename: 'db_overhead_press.png',
            imageUrl: exImg('db_overhead_press'),
          },
        ],
      },
      {
        id: 'd1_s3',
        label: 'Superset 3 · Biceps & Triceps Finisher (10 min)',
        restNote: 'Minimal 45–60s rest between arm pairs.',
        exercises: [
          {
            id: 'db_bicep_curl',
            name: 'Strict Dumbbell Bicep Curl',
            equipment: 'Dumbbells',
            targetSets: 3,
            repRange: '8–12',
            defaultReps: 10,
            defaultWeightKg: 10,
            weightStepKg: 1,
            met: 4.5,
            defaultMin: 5,
            primary_muscles: ['biceps', 'forearms'],
            secondary_muscles: [],
            cue: 'Elbows pinned to ribs, zero torso swing, full extension at bottom. Goal: 25 kg.',
            slotFilename: 'db_bicep_curl.png',
            imageUrl: exImg('db_bicep_curl'),
            isGoalLift: 'db_bicep_curl',
          },
          {
            id: 'db_tricep_extension',
            name: 'Overhead Dumbbell Tricep Extension',
            equipment: 'Dumbbells',
            targetSets: 3,
            repRange: '10–12',
            defaultReps: 12,
            defaultWeightKg: 10,
            weightStepKg: 1,
            met: 4.5,
            defaultMin: 4,
            primary_muscles: ['triceps'],
            secondary_muscles: ['front_delts'],
            cue: 'Keep elbows pointing forward/up, lower slowly behind head for long-head stretch.',
            slotFilename: 'db_tricep_extension.png',
            imageUrl: exImg('db_tricep_extension'),
          },
        ],
      },
    ],
  },
  {
    id: 'day_2',
    weekdayNumber: 3,
    shortLabel: 'Day 2 · Wed',
    title: 'Day 2 (Wed) · Legs, V-Taper Shoulders & Forearms',
    subtitle: '32 min max · Unilateral leg hypertrophy, upper back width & lateral delts',
    posterUrl: '/apps/somatic/api/assets/day2_wed_croc.jpg',
    targetDurationMin: 32,
    met: 5.5,
    supersets: [
      {
        id: 'd2_s1',
        label: 'Superset 1 · Quads, Glutes & Upper Back (12 min)',
        restNote: 'Alternate A → B, then rest 60s.',
        exercises: [
          {
            id: 'bulgarian_split_squat',
            name: 'Dumbbell Bulgarian Split Squat',
            equipment: 'Bench + DB',
            targetSets: 3,
            repRange: '8–12 / leg',
            defaultReps: 10,
            defaultWeightKg: 10,
            weightStepKg: 1,
            met: 5.6,
            defaultMin: 7,
            primary_muscles: ['quads', 'glutes'],
            secondary_muscles: ['hamstrings', 'obliques', 'calves'],
            cue: 'Rear laces on bench, drop back knee down and slightly back, drive through front heel.',
            slotFilename: 'bulgarian_split_squat.png',
            imageUrl: exImg('bulgarian_split_squat'),
          },
          {
            id: 'chest_supported_db_row',
            name: 'Bent-Over / Chest-Supported DB Row',
            equipment: 'Bench + DB',
            targetSets: 3,
            repRange: '10–12',
            defaultReps: 12,
            defaultWeightKg: 12,
            weightStepKg: 1,
            met: 5.0,
            defaultMin: 5,
            primary_muscles: ['rhomboids', 'lats', 'rear_delts'],
            secondary_muscles: ['biceps', 'traps', 'forearms'],
            cue: 'Pull shoulder blades together and down; avoid shrugging toward ears.',
            slotFilename: 'chest_supported_db_row.png',
            imageUrl: exImg('chest_supported_db_row'),
          },
        ],
      },
      {
        id: 'd2_s2',
        label: 'Superset 2 · Paused Press & Lateral Cap (11 min)',
        restNote: 'Alternate A → B, then rest 60s.',
        exercises: [
          {
            id: 'db_bench_press',
            name: 'Dumbbell Bench Press (1s Pause)',
            equipment: 'Bench + DB',
            targetSets: 3,
            repRange: '10–12',
            defaultReps: 10,
            defaultWeightKg: 14,
            weightStepKg: 1,
            met: 5.2,
            defaultMin: 6,
            primary_muscles: ['chest', 'front_delts', 'triceps'],
            secondary_muscles: ['side_delts'],
            cue: 'Deep stretch at chest with 1s pause, elbows tucked ~45 deg to protect shoulders.',
            slotFilename: 'db_bench_press.png',
            imageUrl: exImg('db_bench_press'),
          },
          {
            id: 'db_lateral_raise',
            name: 'Dumbbell Lateral Raises',
            equipment: 'Dumbbells',
            targetSets: 3,
            repRange: '12–15',
            defaultReps: 14,
            defaultWeightKg: 6,
            weightStepKg: 1,
            met: 4.5,
            defaultMin: 5,
            primary_muscles: ['side_delts'],
            secondary_muscles: ['front_delts', 'traps'],
            cue: 'Lead with elbows slightly forward in the scapular plane; control the 2s lowering.',
            slotFilename: 'db_lateral_raise.png',
            imageUrl: exImg('db_lateral_raise'),
          },
        ],
      },
      {
        id: 'd2_s3',
        label: 'Superset 3 · Forearms & Calves (9 min)',
        restNote: 'Alternate A → B with 45s rest.',
        exercises: [
          {
            id: 'db_hammer_curl',
            name: 'Dumbbell Hammer Curl',
            equipment: 'Dumbbells',
            targetSets: 3,
            repRange: '10–12',
            defaultReps: 12,
            defaultWeightKg: 10,
            weightStepKg: 1,
            met: 4.5,
            defaultMin: 5,
            primary_muscles: ['forearms', 'biceps'],
            secondary_muscles: [],
            cue: 'Neutral palms-in grip builds brachialis & forearm thickness cleanly.',
            slotFilename: 'db_hammer_curl.png',
            imageUrl: exImg('db_hammer_curl'),
          },
          {
            id: 'calf_raise',
            name: 'Single-Leg Dumbbell Calf Raise',
            equipment: 'Dumbbells',
            targetSets: 3,
            repRange: '15–20 / leg',
            defaultReps: 16,
            defaultWeightKg: 12,
            weightStepKg: 2,
            met: 4.0,
            defaultMin: 4,
            primary_muscles: ['calves', 'tibialis'],
            secondary_muscles: [],
            cue: 'Full 2s stretch at bottom, pause 1s at peak contraction.',
            slotFilename: 'calf_raise.png',
            imageUrl: exImg('calf_raise'),
          },
        ],
      },
    ],
  },
  {
    id: 'day_3',
    weekdayNumber: 5,
    shortLabel: 'Day 3 · Fri',
    title: 'Day 3 (Fri) · Bench Strength, Posterior & Arms',
    subtitle: '34 min max · Second weekly bench & curl frequency for rapid progression',
    posterUrl: '/apps/somatic/api/assets/day3_fri_croc.jpg',
    targetDurationMin: 34,
    met: 5.5,
    supersets: [
      {
        id: 'd3_s1',
        label: 'Superset 1 · Bench Press & Squat Pattern (12 min)',
        restNote: 'Alternate A → B, then rest 60s.',
        exercises: [
          {
            id: 'bench_press',
            name: 'Barbell Bench Press',
            equipment: 'Bench Press',
            targetSets: 4,
            repRange: '6–10',
            defaultReps: 8,
            defaultWeightKg: 42,
            weightStepKg: 2,
            met: 5.4,
            defaultMin: 7,
            primary_muscles: ['chest', 'front_delts', 'triceps'],
            secondary_muscles: ['side_delts'],
            cue: 'Beat Monday by +1 rep or +2 kg when ready. Tight upper back on bench.',
            slotFilename: 'bench_press.png',
            imageUrl: exImg('bench_press'),
            isGoalLift: 'bench_press',
          },
          {
            id: 'db_goblet_squat',
            name: 'Dumbbell Goblet Squat',
            equipment: 'Dumbbells',
            targetSets: 3,
            repRange: '10–12',
            defaultReps: 12,
            defaultWeightKg: 16,
            weightStepKg: 2,
            met: 5.5,
            defaultMin: 6,
            primary_muscles: ['quads', 'glutes'],
            secondary_muscles: ['tva_core', 'abs_rectus'],
            cue: 'Hold heavy DB tight at collarbone, elbows inside knees, full depth.',
            slotFilename: 'db_goblet_squat.png',
            imageUrl: exImg('db_goblet_squat'),
          },
        ],
      },
      {
        id: 'd3_s2',
        label: 'Superset 2 · Rear Delts & Glutes/Hips (11 min)',
        restNote: 'Alternate A → B, then rest 60s.',
        exercises: [
          {
            id: 'db_rear_delt_fly',
            name: 'Dumbbell Rear-Delt Flyes (on Bench)',
            equipment: 'Bench + DB',
            targetSets: 3,
            repRange: '12–15',
            defaultReps: 15,
            defaultWeightKg: 6,
            weightStepKg: 1,
            met: 4.5,
            defaultMin: 5,
            primary_muscles: ['rear_delts', 'rhomboids'],
            secondary_muscles: ['traps'],
            cue: 'Sweep arms wide with soft elbows; balances heavy benching for posture.',
            slotFilename: 'db_rear_delt_fly.png',
            imageUrl: exImg('db_rear_delt_fly'),
          },
          {
            id: 'db_hip_thrust',
            name: 'Bench Dumbbell Hip Thrust',
            equipment: 'Bench + DB',
            targetSets: 3,
            repRange: '10–12',
            defaultReps: 12,
            defaultWeightKg: 18,
            weightStepKg: 2,
            met: 5.0,
            defaultMin: 6,
            primary_muscles: ['glutes', 'hamstrings'],
            secondary_muscles: ['lower_back'],
            cue: 'Upper back across bench, chin tucked, drive hips to full lock with 1s squeeze.',
            slotFilename: 'db_hip_thrust.png',
            imageUrl: exImg('db_hip_thrust'),
          },
        ],
      },
      {
        id: 'd3_s3',
        label: 'Superset 3 · Bicep Curl & Visceral Core (11 min)',
        restNote: 'Alternate A → B, then rest 45–60s.',
        exercises: [
          {
            id: 'db_bicep_curl',
            name: 'Strict Dumbbell Bicep Curl',
            equipment: 'Dumbbells',
            targetSets: 3,
            repRange: '8–12',
            defaultReps: 10,
            defaultWeightKg: 10,
            weightStepKg: 1,
            met: 4.5,
            defaultMin: 5,
            primary_muscles: ['biceps', 'forearms'],
            secondary_muscles: [],
            cue: 'Second weekly arm stimulus toward your 25 kg DB Curl milestone.',
            slotFilename: 'db_bicep_curl.png',
            imageUrl: exImg('db_bicep_curl'),
            isGoalLift: 'db_bicep_curl',
          },
          {
            id: 'weighted_plank',
            name: 'Weighted Plank / Dead Bug',
            equipment: 'Bodyweight / DB',
            targetSets: 3,
            repRange: '40s hold',
            defaultReps: 40,
            defaultWeightKg: 0,
            weightStepKg: 2,
            isTimedSec: true,
            met: 4.0,
            defaultMin: 5,
            primary_muscles: ['tva_core', 'abs_rectus', 'obliques'],
            secondary_muscles: ['front_delts'],
            cue: 'Draw navel gently inward and squeeze glutes — zero lower-back sag.',
            slotFilename: 'weighted_plank.png',
            imageUrl: exImg('weighted_plank'),
          },
        ],
      },
    ],
  },
]


interface ExerciseCatalogEntry {
  id: string
  name: string
  modality: 'rt_a' | 'tva_vacuum' | 'zone2_mict' | 'outdoor_zone2'
  met: number
  default_min: number
  primary_muscles: MuscleZoneId[]
  secondary_muscles: MuscleZoneId[]
}

const strengthExercises = new Map<string, ExerciseCatalogEntry>()
for (const day of HOME_STRENGTH_DAYS) {
  for (const superset of day.supersets) {
    for (const exercise of superset.exercises) {
      if (strengthExercises.has(exercise.id)) continue
      strengthExercises.set(exercise.id, {
        id: exercise.id,
        name: exercise.name,
        modality: 'rt_a',
        met: exercise.met,
        default_min: exercise.defaultMin,
        primary_muscles: exercise.primary_muscles,
        secondary_muscles: exercise.secondary_muscles,
      })
    }
  }
}

export const EXERCISE_CATALOG: ExerciseCatalogEntry[] = [
  ...strengthExercises.values(),
  {
    id: 'tva_vacuum',
    name: 'TVA Isometric Stomach Vacuums',
    modality: 'tva_vacuum',
    met: 2.2,
    default_min: 8,
    primary_muscles: ['tva_core', 'obliques'],
    secondary_muscles: ['abs_rectus'],
  },
  {
    id: 'zone2_incline',
    name: 'Zone 2 Brisk Walk / Commute',
    modality: 'zone2_mict',
    met: 4.8,
    default_min: 40,
    primary_muscles: ['calves', 'glutes', 'tibialis'],
    secondary_muscles: ['hamstrings', 'quads'],
  },
  {
    id: 'soccer_football',
    name: 'Soccer / Football Match',
    modality: 'outdoor_zone2',
    met: 7.0,
    default_min: 60,
    primary_muscles: ['quads', 'hamstrings', 'calves', 'glutes'],
    secondary_muscles: ['tibialis', 'obliques', 'tva_core'],
  },
  {
    id: 'padel_tennis',
    name: 'Padel / Tennis',
    modality: 'outdoor_zone2',
    met: 6.0,
    default_min: 60,
    primary_muscles: ['forearms', 'side_delts', 'calves', 'quads'],
    secondary_muscles: ['obliques', 'rear_delts', 'glutes'],
  },
  {
    id: 'swimming',
    name: 'Lap Swimming',
    modality: 'outdoor_zone2',
    met: 6.5,
    default_min: 40,
    primary_muscles: ['lats', 'front_delts', 'triceps', 'abs_rectus'],
    secondary_muscles: ['chest', 'rear_delts', 'quads', 'calves'],
  },
]
