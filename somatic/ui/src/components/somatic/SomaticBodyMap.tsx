import React, { useId, useMemo } from 'react'
import {
  ANGLE_TO_POSE,
  GOAL_ANTHROPOMETRICS,
  MuscleZoneId,
  SomaticBodyMapProps,
} from './somaticTypes'
import {
  buildFullBodySilhouette,
  buildLateralChestPlaneLine,
  buildTorsoSilhouette,
  computeMorphMetrics,
} from './somaticMorph'
import {
  ANATOMY_DETAILS,
  BRAIN_DEFICIT_GEOMETRY,
  STIFFNESS_JOINT_GEOMETRY,
  getMusclePathsForPose,
  getSedentaryAlertPaths,
} from './somaticPaths'
import { SomaticDefs } from './SomaticDefs'

const TORSO_TOP_Y = 112
const TORSO_BOTTOM_Y = 264

export function SomaticBodyMap({
  angle,
  styleMode = 'silhouette',
  dark = false,
  anthropometrics,
  goalAnthropometrics = GOAL_ANTHROPOMETRICS,
  showGoalGhost = true,
  showUnworkedGaps = false,
  showVatFocus = true,
  muscleStatus,
  selectedMuscle = null,
  onSelectMuscle,
  alerts,
  className = '',
}: SomaticBodyMapProps) {
  const rawId = useId()
  const uid = rawId.replace(/[^a-zA-Z0-9_-]/g, '')
  const { pose, mirrored } = ANGLE_TO_POSE[angle]

  const metrics = useMemo(() => computeMorphMetrics(anthropometrics), [anthropometrics])
  const goalMetrics = useMemo(() => computeMorphMetrics(goalAnthropometrics), [goalAnthropometrics])

  const bodyEnvelopeD = useMemo(() => buildFullBodySilhouette(pose, metrics), [pose, metrics])
  const goalTorsoD = useMemo(() => buildTorsoSilhouette(pose, goalMetrics), [pose, goalMetrics])
  const musclePaths = useMemo(() => getMusclePathsForPose(pose, metrics), [pose, metrics])
  const details = ANATOMY_DETAILS[pose]
  const brainGeo = BRAIN_DEFICIT_GEOMETRY[pose]
  const stiffnessGeo = STIFFNESS_JOINT_GEOMETRY[pose]
  const sedentaryGeo = useMemo(() => getSedentaryAlertPaths(pose, metrics), [pose, metrics])

  const clampedHydration = Math.max(0, Math.min(100, alerts.hydrationPct))
  const waveBaseY = TORSO_BOTTOM_Y - ((TORSO_BOTTOM_Y - TORSO_TOP_Y) * clampedHydration) / 100
  const wavePathD = [
    `M 90 ${waveBaseY.toFixed(1)}`,
    `Q 110 ${(waveBaseY - 6).toFixed(1)} 130 ${waveBaseY.toFixed(1)}`,
    `T 170 ${waveBaseY.toFixed(1)}`,
    `T 210 ${waveBaseY.toFixed(1)}`,
    `T 250 ${waveBaseY.toFixed(1)}`,
    `T 290 ${waveBaseY.toFixed(1)}`,
    `T 330 ${waveBaseY.toFixed(1)}`,
    'L 330 276 L 90 276 Z',
  ].join(' ')

  const handleKeySelect = (e: React.KeyboardEvent, zone: MuscleZoneId) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      if (onSelectMuscle) onSelectMuscle(zone)
    }
  }

  const silhouetteFill = styleMode === 'line' ? 'none' : `url(#grad-body-sculpt-${uid})`
  const silhouetteStroke = dark ? '#6e7e6d' : '#323731'
  const detailStroke = dark ? '#8c9b8a' : '#535b51'

  return (
    <svg
      viewBox="0 0 360 520"
      role="img"
      aria-label={`Somatic anatomical map (${angle} deg)`}
      className={`somatic-svg ${className}`.trim()}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <SomaticDefs pose={pose} metrics={metrics} uid={uid} dark={dark} />

      {/* Layer 1: 8-Head Clinical Proportion Grid */}
      <g id="somatic-grid" opacity="0.14" stroke={detailStroke} strokeWidth="0.6">
        {[20, 80, 140, 200, 260, 320, 380, 440, 500].map((y) => (
          <line key={y} x1="24" y1={y} x2="336" y2={y} strokeDasharray="2 4" />
        ))}
        <line x1="180" y1="14" x2="180" y2="508" strokeDasharray="3 5" />
      </g>

      {/* Soft ground shadow under feet */}
      <ellipse
        cx="180"
        cy="503"
        rx="56"
        ry="7"
        fill={dark ? '#000000' : '#222622'}
        fillOpacity={dark ? '0.35' : '0.10'}
        pointerEvents="none"
      />

      {/* Smooth angle transition + mirrored stage wrapper for 225° / 270° / 315° */}
      <g key={angle} className="somatic-stage-fade">
        <g transform={mirrored ? 'translate(360 0) scale(-1 1)' : undefined}>
          <g className="somatic-breathe">
            {/* Layer 2: Unified Sculpted Full-Body Contour (No Boxy Seams) */}
            <path
              id="somatic-live-body"
              d={bodyEnvelopeD}
              fill={silhouetteFill}
              stroke={silhouetteStroke}
              strokeWidth="1.5"
            />

            {/* Layer 3: Hydration / Dehydration Torso Wave */}
            <g id="hydration-torso-wave" clipPath={`url(#clip-torso-${uid})`} pointerEvents="none">
              <path
                d={wavePathD}
                fill={
                  alerts.hydrationCritical
                    ? `url(#grad-hydration-critical-${uid})`
                    : `url(#grad-hydration-normal-${uid})`
                }
                stroke={alerts.hydrationCritical ? '#f59e0b' : '#38bdf8'}
                strokeWidth="1"
                className={alerts.hydrationCritical ? 'somatic-wave-critical' : 'somatic-wave-track'}
              />
            </g>

            {/* Layer 4: Individually Addressable Interactive Muscle Zones (clipped to body envelope) */}
            <g id="somatic-muscles" clipPath={`url(#clip-body-${uid})`}>
              {(Object.entries(musclePaths) as Array<[MuscleZoneId, string]>).map(([zoneId, d]) => {
                const state = muscleStatus[zoneId] ?? 'neutral'
                const isToday = state === 'worked_today'
                const isWeek = state === 'worked_week'
                const isWorked = isToday || isWeek
                const isUnworkedGap = showUnworkedGaps ? state === 'unworked' : false
                const isSelected = selectedMuscle === zoneId

                const fill = isToday
                  ? `url(#grad-muscle-today-${uid})`
                  : isWeek
                    ? `url(#grad-muscle-week-${uid})`
                    : isUnworkedGap
                      ? `url(#grad-muscle-unworked-${uid})`
                      : styleMode === 'line'
                        ? 'transparent'
                        : `url(#grad-muscle-neutral-${uid})`

                const stroke = isSelected
                  ? '#86efac'
                  : isToday
                    ? '#4ade80'
                    : isWeek
                      ? '#5c7853'
                      : isUnworkedGap
                        ? '#d97706'
                        : detailStroke

                const stateClass = isToday
                  ? 'somatic-muscle somatic-muscle--worked'
                  : isUnworkedGap
                    ? 'somatic-muscle somatic-muscle--unworked'
                    : 'somatic-muscle'

                return (
                  <path
                    key={zoneId}
                    id={`muscle-${zoneId}`}
                    d={d}
                    fill={fill}
                    stroke={stroke}
                    strokeOpacity={isWorked || isUnworkedGap || isSelected ? 0.92 : 0.25}
                    strokeWidth={isSelected ? 1.8 : isToday ? 1.25 : 0.75}
                    strokeDasharray={isUnworkedGap ? '4 3' : undefined}
                    filter={isToday ? `url(#glow-active-${uid})` : undefined}
                    className={stateClass}
                    role="button"
                    tabIndex={0}
                    aria-label={`${zoneId.replace('_', ' ')} (${state})`}
                    aria-pressed={isSelected}
                    onClick={() => (onSelectMuscle ? onSelectMuscle(zoneId) : undefined)}
                    onKeyDown={(e) => handleKeySelect(e, zoneId)}
                  />
                )
              })}
            </g>

            {/* Layer 5: High-Detail Sculptural Linework */}
            <g
              id="somatic-anatomy-details"
              fill="none"
              stroke={detailStroke}
              strokeWidth="0.95"
              opacity="0.72"
              pointerEvents="none"
            >
              {details.map((d, idx) => (
                <path key={idx} d={d} />
              ))}
            </g>
          </g>

        {/* Layer 5b: Visceral Adipose Tissue (VAT) Focus Shading */}
        {showVatFocus && pose !== 'posterior' && pose !== 'oblique_posterior' ? (
          <g clipPath={`url(#clip-body-${uid})`} pointerEvents="none">
            <ellipse
              cx={pose === 'lateral' ? (158 + metrics.xAbdomenApex) / 2 : pose === 'oblique_anterior' ? 186 : 180}
              cy="198"
              rx={pose === 'lateral' ? Math.max(14, (metrics.xAbdomenApex - 155) * 0.48) : metrics.halfWaistPx * 0.68}
              ry="32"
              fill={`url(#grad-vat-${uid})`}
            />
          </g>
        ) : null}

        {/* Layer 6: Lateral Chest Plane Reference Line */}
        {pose === 'lateral' ? (
          <g id="lateral-chest-plane" pointerEvents="none">
            <path
              d={buildLateralChestPlaneLine(metrics)}
              fill="none"
              stroke={detailStroke}
              strokeWidth="1"
              strokeDasharray="3 3"
              opacity="0.8"
            />
            <circle
              cx={metrics.xAbdomenApex}
              cy={202}
              r="2.8"
              fill={metrics.visceralDeltaPx > 0 ? '#d97706' : '#4ade80'}
            />
          </g>
        ) : null}

        {/* Layer 7: Dashed Sage (#4b6344) Goal Ghost (88 kg / 88 cm) */}
        {showGoalGhost ? (
          <g id="somatic-goal-ghost" pointerEvents="none">
            <path
              d={goalTorsoD}
              fill="none"
              stroke="#4b6344"
              strokeWidth="1.65"
              strokeDasharray="5 4"
              opacity="0.92"
            />
          </g>
        ) : null}

        {/* Layer 8: Sedentary Lower-Limb Stagnation & Visceral Core Overlay */}
        {alerts.sedentaryStagnation ? (
          <g id="sedentary-limb-alert" clipPath={`url(#clip-body-${uid})`} pointerEvents="none" className="somatic-sedentary-pulse">
            <path
              d={sedentaryGeo.visceralCore}
              fill={`url(#grad-sedentary-${uid})`}
              stroke="#d97706"
              strokeWidth="0.95"
              strokeDasharray="3 3"
            />
            <path
              d={sedentaryGeo.lowerLimbs}
              fill={`url(#grad-sedentary-${uid})`}
              stroke="#b45309"
              strokeWidth="1"
            />
          </g>
        ) : null}

        {/* Layer 8b: Morning Stretch Skipped Stiffness Overlay (Cervical, Lumbar, Hips) */}
        {alerts.stiffnessRisk ? (
          <g id="stiffness-joint-alert" pointerEvents="none" className="somatic-stiffness-pulse">
            {[stiffnessGeo.cervicalNeck, stiffnessGeo.lumbarSpine, ...stiffnessGeo.hipFlexors].map((spot, idx) => (
              <g key={idx}>
                <ellipse
                  cx={spot.cx}
                  cy={spot.cy}
                  rx={spot.rx}
                  ry={spot.ry}
                  fill={`url(#grad-stiffness-${uid})`}
                  filter={`url(#glow-stiffness-${uid})`}
                />
                <ellipse
                  cx={spot.cx}
                  cy={spot.cy}
                  rx={spot.rx * 0.72}
                  ry={spot.ry * 0.72}
                  fill="none"
                  stroke="#f59e0b"
                  strokeWidth="1"
                  strokeDasharray="2 2"
                  opacity="0.9"
                />
              </g>
            ))}
          </g>
        ) : null}

        {/* Layer 9: Head / Brain Processing Deficit Overlay */}
        {alerts.brainProcessingDeficit ? (
          <g id="head-brain-zone" pointerEvents="none">
            <ellipse
              cx={brainGeo.cx}
              cy={brainGeo.cy}
              rx={brainGeo.rx}
              ry={brainGeo.ry}
              fill={`url(#grad-brain-deficit-${uid})`}
              filter={`url(#glow-brain-${uid})`}
              className="somatic-brain-glow"
            />
            <g className="somatic-brain-nodes">
              <path d={brainGeo.links} fill="none" stroke="#fca5a5" strokeWidth="0.8" opacity="0.9" />
              {brainGeo.nodes.map((node, idx) => (
                <circle
                  key={idx}
                  cx={node.x}
                  cy={node.y}
                  r={node.r}
                  fill="#fecaca"
                  stroke="#ef4444"
                  strokeWidth="0.65"
                />
              ))}
            </g>
          </g>
        ) : null}
        </g>
      </g>
    </svg>
  )
}

export default SomaticBodyMap
