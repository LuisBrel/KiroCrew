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
