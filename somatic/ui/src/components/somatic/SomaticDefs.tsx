import { BasePose } from './somaticTypes'
import { MorphMetrics, buildFullBodySilhouette, buildTorsoSilhouette } from './somaticMorph'

interface SomaticDefsProps {
  pose: BasePose
  metrics: MorphMetrics
  uid: string
  dark: boolean
}

export function SomaticDefs({ pose, metrics, uid, dark }: SomaticDefsProps) {
  const torsoClipD = buildTorsoSilhouette(pose, metrics)
  const bodyClipD = buildFullBodySilhouette(pose, metrics)

  return (
    <defs>
      {/* Sculpted 3D volumetric body gradient (Pearl Light vs Night Dark) */}
      <linearGradient id={`grad-body-sculpt-${uid}`} x1="15%" y1="0%" x2="85%" y2="100%">
        <stop offset="0%" stopColor={dark ? '#2d362d' : '#f3f1e9'} />
        <stop offset="50%" stopColor={dark ? '#1f2620' : '#e6e2d6'} />
        <stop offset="100%" stopColor={dark ? '#141915' : '#d6d1c2'} />
      </linearGradient>

      {/* Worked Today: glowing Night-Light-Green */}
      <linearGradient id={`grad-muscle-today-${uid}`} x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#6ee7b7" stopOpacity="0.82" />
        <stop offset="55%" stopColor="#4ade80" stopOpacity="0.72" />
        <stop offset="100%" stopColor="#4b6344" stopOpacity="0.88" />
      </linearGradient>

      {/* Worked This Week: calm Sage Green */}
      <linearGradient id={`grad-muscle-week-${uid}`} x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#63725b" stopOpacity="0.55" />
        <stop offset="100%" stopColor="#4b6344" stopOpacity="0.65" />
      </linearGradient>

      {/* Neutral subtle muscle shading */}
      <linearGradient id={`grad-muscle-neutral-${uid}`} x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stopColor={dark ? '#313d32' : '#d7d2c4'} stopOpacity="0.28" />
        <stop offset="100%" stopColor={dark ? '#1d241e' : '#c6c0b0'} stopOpacity="0.42" />
      </linearGradient>

      {/* Unworked / Missing muscle subtle amber highlight */}
      <linearGradient id={`grad-muscle-unworked-${uid}`} x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stopColor="#d97706" stopOpacity="0.20" />
        <stop offset="100%" stopColor="#a34435" stopOpacity="0.28" />
      </linearGradient>

      {/* Visceral Adipose Tissue (VAT) focus radial gradient */}
      <radialGradient id={`grad-vat-${uid}`} cx="50%" cy="50%" r="52%">
        <stop offset="0%" stopColor="#c46c27" stopOpacity="0.42" />
        <stop offset="68%" stopColor="#c46c27" stopOpacity="0.16" />
        <stop offset="100%" stopColor="#c46c27" stopOpacity="0" />
      </radialGradient>

      {/* Head / Brain Processing Deficit: crimson-rust radial glow */}
      <radialGradient id={`grad-brain-deficit-${uid}`} cx="50%" cy="48%" r="55%">
        <stop offset="0%" stopColor="#ef4444" stopOpacity="0.82" />
        <stop offset="52%" stopColor="#b91c1c" stopOpacity="0.48" />
        <stop offset="100%" stopColor="#7c2d12" stopOpacity="0" />
      </radialGradient>

      {/* Hydration Wave */}
      <linearGradient id={`grad-hydration-normal-${uid}`} x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stopColor="#38bdf8" stopOpacity="0.24" />
        <stop offset="100%" stopColor="#0284c7" stopOpacity="0.10" />
      </linearGradient>
      <linearGradient id={`grad-hydration-critical-${uid}`} x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stopColor="#f59e0b" stopOpacity="0.34" />
        <stop offset="50%" stopColor="#ea580c" stopOpacity="0.20" />
        <stop offset="100%" stopColor="#b45309" stopOpacity="0.38" />
      </linearGradient>

      {/* Sedentary Lower-Limb Stagnation */}
      <linearGradient id={`grad-sedentary-${uid}`} x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stopColor="#d97706" stopOpacity="0.24" />
        <stop offset="65%" stopColor="#b45309" stopOpacity="0.18" />
        <stop offset="100%" stopColor="#9a3412" stopOpacity="0.30" />
      </linearGradient>

      {/* Morning Stretch Skipped: Cervical, Lumbar & Hip-Flexor Stiffness */}
      <radialGradient id={`grad-stiffness-${uid}`} cx="50%" cy="50%" r="55%">
        <stop offset="0%" stopColor="#f59e0b" stopOpacity="0.72" />
        <stop offset="55%" stopColor="#c46c27" stopOpacity="0.34" />
        <stop offset="100%" stopColor="#a34435" stopOpacity="0" />
      </radialGradient>

      <filter id={`glow-active-${uid}`} x="-20%" y="-20%" width="140%" height="140%">
        <feGaussianBlur stdDeviation="2.4" result="blur" />
        <feMerge>
          <feMergeNode in="blur" />
          <feMergeNode in="SourceGraphic" />
        </feMerge>
      </filter>

      <filter id={`glow-brain-${uid}`} x="-35%" y="-35%" width="170%" height="170%">
        <feGaussianBlur stdDeviation="3.2" result="blur" />
        <feMerge>
          <feMergeNode in="blur" />
          <feMergeNode in="SourceGraphic" />
        </feMerge>
      </filter>

      <filter id={`glow-stiffness-${uid}`} x="-30%" y="-30%" width="160%" height="160%">
        <feGaussianBlur stdDeviation="2.6" result="blur" />
        <feMerge>
          <feMergeNode in="blur" />
          <feMergeNode in="SourceGraphic" />
        </feMerge>
      </filter>

      <clipPath id={`clip-torso-${uid}`}>
        <path d={torsoClipD} />
      </clipPath>
      <clipPath id={`clip-body-${uid}`}>
        <path d={bodyClipD} />
      </clipPath>
    </defs>
  )
}
