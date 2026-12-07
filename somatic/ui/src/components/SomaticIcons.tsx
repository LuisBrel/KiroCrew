import React from 'react'

type IconProps = { size?: number; className?: string }

const base = (size = 18): React.SVGProps<SVGSVGElement> => ({
  width: size,
  height: size,
  viewBox: '0 0 24 24',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 1.75,
  strokeLinecap: 'round',
  strokeLinejoin: 'round',
})

export function WaterDropIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M12 2.5C12 2.5 5.5 10.2 5.5 14.5a6.5 6.5 0 0 0 13 0C18.5 10.2 12 2.5 12 2.5Z" />
      <path d="M9.5 15.2a2.8 2.8 0 0 0 2.5 2.3" />
    </svg>
  )
}

export function PlateMealIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <circle cx="12" cy="12" r="8.5" />
      <circle cx="12" cy="12" r="4.5" />
      <path d="M12 3.5v2M12 18.5v2" />
    </svg>
  )
}

export function ScaleIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <rect x="3.5" y="6" width="17" height="14.5" rx="3" />
      <circle cx="12" cy="13" r="3.5" />
      <path d="M12 13l1.8-1.8M7 6V4h10v2" />
    </svg>
  )
}

export function TeaLeafIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M5 19c8 0 14-5.5 14-14-8.5 0-14 6-14 14Z" />
      <path d="M5 19c4-4 7.5-7.5 11-11" />
    </svg>
  )
}

export function CoffeeCupIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M4 9h12v5.5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5V9Z" />
      <path d="M16 10.5h2a2.5 2.5 0 0 1 0 5h-2" />
      <path d="M8 4.5v2M12 4.5v2" />
    </svg>
  )
}

export function MoodLockedInIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <circle cx="12" cy="12" r="8.5" />
      <circle cx="12" cy="12" r="3.5" />
      <path d="M12 2v3M12 19v3M2 12h3M19 12h3" />
    </svg>
  )
}

export function MoodSteadyIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M4 14c2.5-3 5-3 7.5 0s5 3 8.5 0" />
      <path d="M4 9.5c2.5-3 5-3 7.5 0s5 3 8.5 0" />
    </svg>
  )
}

export function MoodNeutralIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M8.5 13.5h7M9.5 9.5h.01M14.5 9.5h.01" />
    </svg>
  )
}

export function MoodStressedIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M3 12h3l2-5 3 10 3-8 2 3h5" />
    </svg>
  )
}

export function MoodOverwhelmedIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M5 17h14M6.5 13h11M8 9h8M10 5h4" />
    </svg>
  )
}

export function MoodHorribleIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M6.5 15a4.5 4.5 0 0 1-.4-8.9A5.5 5.5 0 0 1 17 7.5a3.8 3.8 0 0 1 .5 7.5H6.5Z" />
      <path d="M9 18v2M12 18v2.5M15 18v2" />
    </svg>
  )
}

export function MoodDepressedIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M15.5 5.5A7 7 0 1 0 19 16a6 6 0 0 1-3.5-10.5Z" />
      <path d="M6 19.5h12" />
    </svg>
  )
}

export function CloseIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M6 6l12 12M18 6L6 18" />
    </svg>
  )
}

export function ChevronLeftIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M15 6l-6 6 6 6" />
    </svg>
  )
}

export function ChevronRightIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M9 6l6 6-6 6" />
    </svg>
  )
}

export function CalendarIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <rect x="3.5" y="5" width="17" height="15.5" rx="2.5" />
      <path d="M3.5 9.5h17M8 3v3.5M16 3v3.5" />
    </svg>
  )
}

export function CameraUploadIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M4 8.5A2.5 2.5 0 0 1 6.5 6H9l1.3-2h3.4L15 6h2.5A2.5 2.5 0 0 1 20 8.5v9A2.5 2.5 0 0 1 17.5 20h-11A2.5 2.5 0 0 1 4 17.5v-9Z" />
      <circle cx="12" cy="13" r="3.2" />
    </svg>
  )
}

export function StretchIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <circle cx="12" cy="5.5" r="2" />
      <path d="M5 10.5c3-2 11-2 14 0M12 8v7l-4 5M12 15l4 5" />
    </svg>
  )
}

export function FootstepsIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M8.5 5c1.6 0 2.5 1.7 2.2 3.8-.3 2-1.2 3.2-2.4 3.2S6.5 10.6 6.5 8.6C6.5 6.4 7.2 5 8.5 5Z" />
      <path d="M7.2 14h2.5l-.4 2.2a1.2 1.2 0 0 1-2.3 0L7.2 14Z" />
      <path d="M15.5 9c1.6 0 2.5 1.7 2.2 3.8-.3 2-1.2 3.2-2.4 3.2s-1.8-1.4-1.8-3.4c0-2.2.7-3.6 2-3.6Z" />
      <path d="M14.2 18h2.5l-.4 2.2a1.2 1.2 0 0 1-2.3 0L14.2 18Z" />
    </svg>
  )
}

export function BodyNavIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M3 12h3.5l2.2-6 3.3 12 2.8-8 1.9 2H21" />
    </svg>
  )
}

export function TrainNavIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M6.5 7v10M17.5 7v10M3.5 9.5v5M20.5 9.5v5M6.5 12h11" />
    </svg>
  )
}

export function SignalsNavIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M5 19V11M12 19V5M19 19v-6" />
    </svg>
  )
}

export function MindNavIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M12 20s-7-4.5-7-10.2A4.3 4.3 0 0 1 12 6.8a4.3 4.3 0 0 1 7 3c0 5.7-7 10.2-7 10.2Z" />
    </svg>
  )
}

export function CheckIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M5 12.5l4.2 4.2L19 7" />
    </svg>
  )
}

export function MoonThemeIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M19 14.5A7.5 7.5 0 0 1 9.5 5a7 7 0 1 0 9.5 9.5Z" />
    </svg>
  )
}

export function SunThemeIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <circle cx="12" cy="12" r="4.2" />
      <path d="M12 2.5v2.2M12 19.3v2.2M4.8 4.8l1.6 1.6M17.6 17.6l1.6 1.6M2.5 12h2.2M19.3 12h2.2M4.8 19.2l1.6-1.6M17.6 6.4l1.6-1.6" />
    </svg>
  )
}

export function TrashIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M4 7h16M9 7V4.5h6V7M6.5 7l1 13h9l1-13M10 11v6M14 11v6" />
    </svg>
  )
}

export function MicIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <rect x="9" y="3" width="6" height="11" rx="3" />
      <path d="M5 11a7 7 0 0 0 14 0M12 18v3M8.5 21h7" />
    </svg>
  )
}

export function StopSquareIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor" />
    </svg>
  )
}

export function SparkleIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M12 3l2.2 6.2L20.5 12l-6.3 2.8L12 21l-2.2-6.2L3.5 12l6.3-2.8L12 3Z" />
    </svg>
  )
}

export function FlameIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M12 3c2.5 3 5 5.6 5 9.5a5 5 0 0 1-10 0c0-2.1 1-4.1 2.2-5.6 0 2 1 3 2.3 3C12 8 12 5 12 3Z" />
    </svg>
  )
}

export function ShieldIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M12 3l7 3v5.5c0 4.6-3 8.2-7 9.5-4-1.3-7-4.9-7-9.5V6l7-3Z" />
    </svg>
  )
}

export function BatteryLowIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <rect x="3" y="7" width="16" height="10" rx="2" />
      <path d="M21 10v4M7 10v4" />
    </svg>
  )
}

export function CompassIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M15.5 8.5l-2 5-5 2 2-5 5-2Z" />
    </svg>
  )
}

export function HeartBreakIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M12 20s-7-4.5-7-10.2A4.3 4.3 0 0 1 12 6.8a4.3 4.3 0 0 1 7 3c0 5.7-7 10.2-7 10.2Z" />
      <path d="M12 7l-1.5 3.5L13 13l-1 4" />
    </svg>
  )
}

export function RefreshIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M20 11a8 8 0 0 0-14.5-4.5M4 4v3.5h3.5M4 13a8 8 0 0 0 14.5 4.5M20 20v-3.5h-3.5" />
    </svg>
  )
}

export function AlertBellIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M18 15H6c1.2-1.4 2-3.3 2-5.5a4 4 0 0 1 8 0c0 2.2.8 4.1 2 5.5Z" />
      <path d="M10 18.5a2 2 0 0 0 4 0" />
    </svg>
  )
}

export function PlanNavIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <rect x="4.5" y="4" width="15" height="16.5" rx="2.5" />
      <path d="M8.5 9h7M8.5 13h7M8.5 17h4.5" />
    </svg>
  )
}

export function PantryBoxIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M4 8l8-4 8 4v8l-8 4-8-4V8Z" />
      <path d="M4 8l8 4 8-4M12 12v8" />
    </svg>
  )
}

export function ShoppingBagIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M6 8h12l-1 12H7L6 8Z" />
      <path d="M9 8V6a3 3 0 0 1 6 0v2" />
    </svg>
  )
}

export function BellExportIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M12 4v9M8.5 7.5L12 4l3.5 3.5" />
      <path d="M5 15v3.5A1.5 1.5 0 0 0 6.5 20h11a1.5 1.5 0 0 0 1.5-1.5V15" />
    </svg>
  )
}

export function FlaskAuditIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M9 3h6M10 3v5.5L5.5 17a2 2 0 0 0 1.7 3h9.6a2 2 0 0 0 1.7-3L14 8.5V3" />
      <path d="M7.5 14h9" />
    </svg>
  )
}

export function PlusIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M12 5v14M5 12h14" />
    </svg>
  )
}

export function MinusIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M5 12h14" />
    </svg>
  )
}

export function PlayIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <polygon points="7 5 19 12 7 19 7 5" fill="currentColor" />
    </svg>
  )
}

export function PauseIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <rect x="6.5" y="5" width="3.5" height="14" rx="1" fill="currentColor" />
      <rect x="14" y="5" width="3.5" height="14" rx="1" fill="currentColor" />
    </svg>
  )
}

export function TimerIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <circle cx="12" cy="13.5" r="7.5" />
      <path d="M12 13.5V9.5M9.5 3h5M18 7l1.5-1.5" />
    </svg>
  )
}

export function TrophyIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <path d="M7 4h10v5.5a5 5 0 0 1-10 0V4Z" />
      <path d="M7 6H4.5a1.5 1.5 0 0 0-1.5 1.5v1A3.5 3.5 0 0 0 6.5 12H7M17 6h2.5A1.5 1.5 0 0 1 21 7.5v1a3.5 3.5 0 0 1-3.5 3.5H17" />
      <path d="M12 14.5V19M8.5 19.5h7" />
    </svg>
  )
}

export function SkipNextIcon({ size }: IconProps) {
  return (
    <svg {...base(size)}>
      <polygon points="5 5 14 12 5 19 5 5" fill="currentColor" />
      <path d="M18 5v14" />
    </svg>
  )
}

// The glyphs sit inside x/y 2–22 on a shared 24-unit canvas.
function foodGlyph(key: string, focal: string, detail = '') {
  return function FoodGlyph({ size = 20, className }: IconProps) {
    return (
      <svg {...base(size)} strokeWidth="1.6" aria-hidden="true" className={className} data-food-icon={key}>
        <path d={focal} fill="var(--s-rust, #b8623b)" fillOpacity=".14" />
        {detail && <path d={detail} />}
      </svg>
    )
  }
}

export const MealEggsIcon = foodGlyph('meal_eggs', 'M5 7c2-1 2-4 6-4 4 0 4 4 6 6 3 3 1 8-3 9-2 0-3-1-6 0-5 1-7-3-6-6 0-2 1-4 3-5Z', 'M13 10a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0ZM21 13c2 4 0 7-5 8')
export const MealBowlIcon = foodGlyph('meal_bowl', 'M3 10h18c-.5 5-3.5 8-9 8s-8.5-3-9-8Z', 'M8 21h8m-7 0 1-3m5 3-1-3m1-8 5-7M6 7h.01M9 5h.01M12 7h.01')
export const MealPlateIcon = foodGlyph('meal_plate', 'M22 12a8 8 0 1 1-16 0 8 8 0 0 1 16 0Z', 'M8 12h12m-6 0v6M2 5v5q0 2 2 2v7M4 5v5')
export const MealShakerIcon = foodGlyph('meal_shaker', 'M6 8h12l-1.5 11a2 2 0 0 1-2 2h-5a2 2 0 0 1-2-2L6 8Z', 'M7 8V5h10v3m-6-3V3h5l1 2m-3 7h3m-4 4h3')
export const MealCustomIcon = foodGlyph('meal_custom', 'M4 17a8 8 0 0 1 16 0H4Z', 'M2 20h20M12 3v4m-2-2h4')
export const CatTubersIcon = foodGlyph('cat_tubers', 'M12 8q-4-3 0-6 4 3 0 6ZM12 13Q5 13 5 7q6 0 7 6Zm0 4q0-6 7-7-1 7-7 7Z', 'M12 8v13')
export const CatProteinsIcon = foodGlyph('cat_proteins', 'M4 8c4-2 5-6 10-5 4 1 8 5 7 10-1 4-4 7-9 7S2 17 2 13c0-2 1-4 2-5Z', 'M7 12c3-1 4-5 7-4 3 1 4 3 3 5')
export const CatLegumesIcon = foodGlyph('cat_legumes', 'M3 17C5 7 10 4 20 4c1 8-5 16-14 16l-3-3Z', 'M7 15h.01m4-4h.01m4-3h.01M3 17l2-1')
export const CatVegIcon = foodGlyph('cat_veg', 'M12 15Q3 14 4 6q8 0 8 9Zm1-3Q12 4 20 3q1 7-7 9Z', 'M8 20q4-1 5-8M7 9l5 6')
export const CatFatsIcon = foodGlyph('cat_fats', 'M12 2C9 7 5 10 5 15a7 7 0 0 0 14 0c0-5-4-8-7-13Z', 'M8 15q0 3 3 3')
export const CatSuppsIcon = foodGlyph('cat_supps', 'M5 11 11 5a5.7 5.7 0 0 1 8 8l-6 6a5.7 5.7 0 0 1-8-8Z', 'm8 8 8 8M13 7q2-2 4 0')

const itemGlyphs = {
  potato: foodGlyph('potato', 'M4 15c-2-5 2-8 5-9 5-2 10-2 12 2 3 6-3 10-8 11-4 1-8-1-9-4Z', 'M7 12h.01m3 4h.01m2-7h.01m4 4h.01m2-5h.01'),
  rice_bowl: foodGlyph('rice_bowl', 'M3 11h18q-1 7-9 7t-9-7Z', 'M7 21h10M5 11q0-3 4-3 2-4 5-1 4-1 5 4M9 3v1m5-2v2'),
  oats: foodGlyph('oats', 'M6 14q-5 0-4-5 5-1 7 3Zm6-3q-3-4 0-7 5 1 4 6Zm5 4q0-5 5-5 1 5-4 7ZM9 20q-4-2-2-6 5 0 6 4Z', 'm5 11 2 1m6-5 1 2m5 5 1-1m-11 3 2 2'),
  quinoa: foodGlyph('quinoa', 'M9 8a2 2 0 1 0-4 0 2 2 0 0 0 4 0Zm5-4a2 2 0 1 0-4 0 2 2 0 0 0 4 0Zm5 4a2 2 0 1 0-4 0 2 2 0 0 0 4 0Z', 'M12 6v15m-5-8 5 4 5-4M5 12h.01m14 0h.01'),
  chicken: foodGlyph('chicken', 'M8 12c-1-5 2-9 7-9a6 6 0 0 1 6 6c0 4-5 7-9 6l-4-3Z', 'm8 12-3 3a2 2 0 1 0-2 3 2 2 0 1 0 3 2l6-5m5-8q2 0 2 2'),
  fish: foodGlyph('fish', 'M3 12q6-9 13-2l5-3v10l-5-3Q9 21 3 12Z', 'M7 12h.01m3-4q3 4 0 8'),
  egg: foodGlyph('egg', 'M18 14a6 6 0 0 1-12 0c0-4 3-10 6-10s6 6 6 10Z', 'M14 14a2 2 0 1 0-4 0 2 2 0 0 0 4 0Z'),
  yogurt: foodGlyph('yogurt', 'M5 8h14l-2 12H7L5 8Z', 'M4 8V5h16v3m-11 7q3-3 6 0'),
  cheese: foodGlyph('cheese', 'M3 12 15 5l6 7v7H3v-7Z', 'M3 12h18m-12 4h.01m6-1h.01m-2-6h.01'),
  hummus: foodGlyph('hummus', 'M3 13q1 6 9 6t9-6v-2H3v2Z', 'M3 11q0-5 9-5t9 5M8 10q1-2 5-2l3 2'),
  chickpeas: foodGlyph('chickpeas', 'M4 8q-1-4 3-5 4-1 5 3 0 4-4 5-3 0-4-3Zm8 6q1-4 5-4 5 1 3 6-2 4-6 2-2-1-2-4Zm-8 4q-2-3 1-5t5 1q2 3-1 6-4 2-5-2Z', 'm7 6 1 1m7 7 1-1m-9 3 1 1'),
  lentils: foodGlyph('lentils', 'M12 7c0 2-2 3-5 3S2 9 2 7s2-3 5-3 5 1 5 3Zm10 4c0 2-2 3-5 3s-5-1-5-3 2-3 5-3 5 1 5 3Zm-7 6c0 2-2 3-5 3s-5-1-5-3 2-3 5-3 5 1 5 3Z'),
  tomato: foodGlyph('tomato', 'M12 7c4-2 9 1 9 6 0 4-4 7-9 7s-9-3-9-7c0-5 5-8 9-6Z', 'M12 4v4m-4 2 4-2 4 2m-4-2 1 3'),
  broccoli: foodGlyph('broccoli', 'M8 13c-4 0-6-4-3-7 1-1 3-1 4-1 1-4 6-4 7 0 3-1 6 1 5 4 0 3-3 5-6 4H8Z', 'm8 13 2 4v4h4v-4l2-4m-4 0v4'),
  spinach: foodGlyph('spinach', 'M5 18C1 9 8 3 20 3c0 10-4 16-11 16l-4-1Z', 'M3 21 16 7m-7 8v-4m3 1h4'),
  pepper: foodGlyph('pepper', 'M12 8q8-5 9 5 0 7-5 7l-4-1-4 1q-5 0-5-7 1-10 9-5Z', 'M12 8q-1-4 3-5m-6 6q-2 4 0 8m6-8q2 4 0 8'),
  olive_oil: foodGlyph('olive_oil', 'M9 7h6v3l3 3v6a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2v-6l3-3V7Z', 'M9 7V3h6v4M6 14h12m-12 4h12'),
  seeds: foodGlyph('seeds', 'M10 3c0 5 2 8-1 11-2 2-5 1-6-1C1 9 6 5 10 3Zm10 7c1 3 2 7-1 10-2 2-6 0-5-3 0-3 3-5 6-7Z', 'm6 12 2-3m9 9 2-3'),
  nuts: foodGlyph('nuts', 'M19 4c-1 4 2 7 0 11s-7 6-11 4-5-5-3-9C7 6 15 4 19 4Z', 'M8 16q2-3 5-6m-2 8 5-6'),
  avocado: foodGlyph('avocado', 'M9 5c2-3 5-3 7 0l4 8c2 5-2 8-8 8s-10-3-8-8l5-8Z', 'M16 14a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z'),
  whey: foodGlyph('whey', 'M3 12h12l-2 7H5l-2-7Z', 'M4 12q5-8 10 0m1 2 6-4v3l-7 4'),
  omega_oil: foodGlyph('omega_oil', 'M4 10 9 5a3.5 3.5 0 0 1 5 5l-5 5a3.5 3.5 0 0 1-5-5Zm14 2c-2 3-4 4-4 6a4 4 0 0 0 8 0c0-2-2-3-4-6Z', 'm7 8 5 5'),
  creatine: foodGlyph('creatine', 'M6 8h12v11a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V8Z', 'M6 8V4h12v4m-9 6h6m-3-3v6'),
  electrolyte: foodGlyph('electrolyte', 'M5 8h14l-2 13H7L5 8Z', 'M6 13h12m-8 4h.01m4 2h.01m-2-8h.01M10 5h.01m5-2h.01'),
  label_scan: foodGlyph('label_scan', 'M7 6h10v12H7z', 'M3 8V3h5m8 0h5v5m0 8v5h-5m-8 0H3v-5m7-6h4m-4 4h4'),
}

const categoryGlyphs: Record<string, typeof CatVegIcon> = {
  carb: CatTubersIcon, grains_tubers: CatTubersIcon,
  protein: CatProteinsIcon, proteins: CatProteinsIcon,
  legume: CatLegumesIcon, legumes_dips: CatLegumesIcon,
  veg: CatVegIcon, vegetables: CatVegIcon,
  fat: CatFatsIcon, fats_seeds: CatFatsIcon,
  supplement: CatSuppsIcon, supplements: CatSuppsIcon,
}

export function getFoodIcon(iconKey?: keyof typeof itemGlyphs, category?: string) {
  return (iconKey && itemGlyphs[iconKey]) || (category && categoryGlyphs[category]) || itemGlyphs.label_scan
}
