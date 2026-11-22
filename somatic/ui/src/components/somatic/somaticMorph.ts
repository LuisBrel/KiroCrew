import { Anthropometrics, BasePose } from './somaticTypes'

export interface MorphMetrics {
  halfChestPx: number
  halfWaistPx: number
  halfHipPx: number
  xChestPlane: number
  xAbdomenApex: number
  xGluteApex: number
  visceralDeltaPx: number
}

const CX = 180
const X_PLUMB = 175

function clamp(value: number, min: number, max: number): number {
  if (!Number.isFinite(value)) return min
  return Math.max(min, Math.min(max, value))
}

function r(n: number): string {
  return Number(n.toFixed(1)).toString()
}

export function computeMorphMetrics(a: Anthropometrics): MorphMetrics {
  const halfChestPx = clamp(46 + (a.chestCm - 96) * 0.5, 44, 64)
  const halfWaistPx = clamp(34 + (a.waistCm - 80) * 0.85, 32, 66)
  const halfHipPx = clamp(42 + (a.hipCm - 92) * 0.55, 40, 64)

  const xChestPlane = X_PLUMB + clamp(31 + (a.chestCm - 96) * 0.45, 28, 48)
  const rawAbdomen = xChestPlane + (a.waistCm - 93) * 1.45
  const xAbdomenApex = clamp(rawAbdomen, xChestPlane - 14, xChestPlane + 34)
  const xGluteApex = clamp(134 - (a.hipCm - 96) * 0.35, 118, 140)

  return {
    halfChestPx,
    halfWaistPx,
    halfHipPx,
    xChestPlane,
    xAbdomenApex,
    xGluteApex,
    visceralDeltaPx: Number((xAbdomenApex - xChestPlane).toFixed(1)),
  }
}

/**
 * Unified, seamless 8-head full-body outer silhouette (NO boxy seams, smooth deltoid/arm/hand/leg/foot contours).
 */
export function buildFullBodySilhouette(pose: BasePose, m: MorphMetrics): string {
  if (pose === 'anterior' || pose === 'posterior') {
    const lCh = r(CX - m.halfChestPx)
    const rCh = r(CX + m.halfChestPx)
    const lWa = r(CX - m.halfWaistPx + 3)
    const rWa = r(CX + m.halfWaistPx - 3)
    const lHi = r(CX - m.halfHipPx)
    const rHi = r(CX + m.halfHipPx)

    // Left outer arm -> hand -> inner arm -> flank -> leg -> foot -> inner thigh -> pubis -> mirror right
    return [
      // Vertex & cranium -> jaw -> neck -> traps -> left deltoid
      'M 180 20',
      'C 164 20 156 32 157 46 C 157 58 161 68 167 74 C 168 82 165 92 154 98',
      'C 140 104 124 108 115 118 C 107 128 106 144 106 158',
      // Left bicep / forearm / sculpted hand with thumb + smooth tapered fingers
      'C 102 172 99 186 99 200 C 93 218 89 235 86 250',
      'C 81 259 77 270 78 281 C 79 287 82 288 85 282 C 86 291 90 294 93 288 C 96 292 100 286 101 275',
      'C 103 268 105 262 106 257 C 107 254 106 251 104 248',
      // Left inner forearm/bicep up to axilla
      'C 109 232 114 214 118 196 C 122 180 125 162 128 148',
      // Left ribcage -> parametric flank -> hip -> outer quad -> knee -> calf -> ankle malleolus -> sculpted foot
      `C ${lCh} 162 ${lWa} 182 ${lWa} 200`,
      `C ${lWa} 218 ${lHi} 234 ${lHi} 252`,
      'C 129 284 132 324 140 364 C 142 374 141 384 139 394',
      'C 135 414 137 440 146 472 C 147 480 142 487 136 493',
      'C 133 497 137 503 151 503 C 162 503 167 498 166 490',
      'C 164 482 162 475 164 468 C 170 438 173 408 169 376',
      'C 175 338 178 296 180 264',
      // Mirror Right Side cleanly
      'C 182 296 185 338 191 376',
      'C 187 408 190 438 196 468 C 198 475 196 482 194 490',
      'C 193 498 198 503 209 503 C 223 503 227 497 224 493',
      'C 218 487 213 480 214 472 C 223 440 225 414 221 394',
      'C 219 384 218 374 220 364 C 228 324 231 284 230 252',
      `C ${rHi} 234 ${rWa} 218 ${rWa} 200`,
      `C ${rWa} 182 ${rCh} 162 232 148`,
      'C 235 162 238 180 242 196 C 246 214 251 232 256 248',
      'C 254 251 253 254 254 257 C 255 262 257 268 259 275',
      'C 260 286 264 292 267 288 C 270 294 274 291 275 282 C 278 288 281 287 282 281',
      'C 283 270 279 259 274 250 C 271 235 267 218 261 200',
      'C 261 186 258 172 254 158 C 254 144 253 128 245 118',
      'C 236 108 220 104 206 98 C 195 92 192 82 193 74',
      'C 199 68 203 58 203 46 C 204 32 196 20 180 20 Z',
    ].join(' ')
  }

  if (pose === 'oblique_anterior') {
    // 45° Front-Right ¾ view (facing slightly right: shows pecs/abs + lateral visceral protrusion!)
    const xFrontChest = r(175 + (m.halfChestPx * 0.72))
    const xFrontAb = r(175 + (m.xAbdomenApex - 175) * 0.85 + 6)
    const xBackWaist = r(175 - (m.halfWaistPx * 0.78))
    const xBackHip = r(175 - (m.halfHipPx * 0.75))
    return [
      'M 178 20',
      'C 194 20 202 30 203 42 L 206 52 L 202 56 L 203 63 L 199 73',
      'C 195 82 197 94 208 102 C 218 110 223 122 222 136',
      // Right chest -> oblique abdominal/visceral curve -> hip -> front leg
      `C ${xFrontChest} 152 ${xFrontAb} 178 ${xFrontAb} 198`,
      `C ${xFrontAb} 218 ${r(Number(xFrontAb) - 8)} 238 205 262`,
      'C 210 296 208 336 200 374 C 196 406 196 440 198 474',
      'L 216 493 C 221 498 218 502 206 502 L 184 500 L 180 480',
      'C 182 442 184 406 180 372 C 184 334 184 298 182 268',
      // Inner rear leg down & up outer rear leg
      'C 172 302 168 338 164 374 C 166 408 166 442 160 476',
      'L 168 494 C 170 500 165 502 152 502 C 142 502 140 498 144 492',
      `L 146 472 C 138 438 138 406 144 374 C 138 334 134 292 ${xBackHip} 252`,
      `C ${xBackHip} 234 ${xBackWaist} 218 ${xBackWaist} 198`,
      `C ${xBackWaist} 178 132 158 134 140`,
      // Left abducted arm in ¾ profile
      'C 130 166 124 200 116 238 C 113 252 110 272 114 288',
      'C 117 294 122 292 124 282 L 128 260 C 132 230 138 198 144 168',
      'C 136 148 132 126 140 112 C 150 100 160 92 162 76',
      'C 155 68 153 54 155 40 C 157 26 165 20 178 20 Z',
    ].join(' ')
  }

  if (pose === 'oblique_posterior') {
    // 135° Back-Right ¾ view (shows back/lats/glutes/hamstrings + lateral waist curve)
    const xFrontAb = r(175 + (m.xAbdomenApex - 175) * 0.72 + 4)
    const xBackHip = r(m.xGluteApex + 4)
    return [
      'M 176 20',
      'C 192 20 200 30 201 44 C 201 58 197 68 191 74',
      'C 191 88 198 98 210 108 C 222 116 226 130 222 148',
      // Right rear arm hanging along anterior edge
      'C 228 176 232 210 232 246 C 234 264 232 284 226 292',
      'C 222 295 218 290 218 280 L 216 254 C 214 228 210 198 206 172',
      `C ${xFrontAb} 192 ${xFrontAb} 214 198 242`,
      'C 202 276 200 322 194 366 C 192 400 192 438 194 474',
      'L 206 492 C 209 498 204 502 190 502 L 178 498 L 178 472',
      'C 182 436 182 400 178 366 C 178 328 176 290 172 262',
      'C 164 294 160 332 160 368 C 162 404 162 440 156 476',
      'L 164 494 C 166 500 158 502 146 502 C 138 502 138 496 142 488',
      'L 144 472 C 136 436 136 402 142 368 C 134 328 132 288 136 252',
      `C ${xBackHip} 234 ${xBackHip} 216 144 196`,
      'C 138 172 134 146 138 122 C 144 108 156 98 160 76',
      'C 154 66 153 52 155 40 C 157 26 164 20 176 20 Z',
    ].join(' ')
  }

  // 90° Right Side Profile (facing right)
  const xCh = r(m.xChestPlane)
  const xAb = r(m.xAbdomenApex)
  const xGl = r(m.xGluteApex)
  const xPubis = r(Math.min(m.xChestPlane - 8, m.xAbdomenApex - 6))
  return [
    'M 176 20',
    'C 190 20 198 28 199 40 L 204 51 L 199 54 L 201 60 L 198 64 L 200 72',
    'C 197 78 190 80 184 80 L 182 98 C 194 106 208 118 ' + xCh + ' 138',
    `C ${r(m.xChestPlane + 1)} 154 ${r(m.xChestPlane - 3)} 164 ${r((m.xChestPlane + m.xAbdomenApex) * 0.5)} 174`,
    `C ${r(m.xAbdomenApex + 2)} 188 ${xAb} 204 ${r(m.xAbdomenApex - 2)} 220`,
    `C ${r(m.xAbdomenApex - 6)} 236 ${xPubis} 248 192 262`,
    'C 198 298 196 340 188 376 C 184 406 184 440 184 474',
    'L 208 492 C 214 496 212 502 200 502 L 180 500 Q 172 496 164 502 L 152 502',
    'C 148 500 150 490 156 478 C 156 456 148 434 148 412',
    'C 148 394 158 380 160 368 C 146 336 140 296 142 260',
    `C ${xGl} 252 ${xGl} 238 ${r(m.xGluteApex + 6)} 224`,
    'C 150 212 154 202 150 186 C 144 166 140 144 146 122',
    'C 150 110 156 102 162 96 L 162 76 C 154 68 152 54 154 40 C 156 26 164 20 176 20 Z',
  ].join(' ')
}

/** Torso-only contour used for Goal Ghost & #hydration-torso-wave clipping */
export function buildTorsoSilhouette(pose: BasePose, m: MorphMetrics): string {
  if (pose === 'lateral') {
    const xCh = r(m.xChestPlane)
    const xAb = r(m.xAbdomenApex)
    const xGl = r(m.xGluteApex)
    const xPubis = r(Math.min(m.xChestPlane - 8, m.xAbdomenApex - 6))
    return [
      'M 164 104',
      `C 182 108 204 118 ${xCh} 138`,
      `C ${r(m.xChestPlane + 1)} 154 ${r(m.xChestPlane - 4)} 164 ${r((m.xChestPlane + m.xAbdomenApex) * 0.5)} 174`,
      `C ${r(m.xAbdomenApex + 2)} 188 ${xAb} 204 ${r(m.xAbdomenApex - 2)} 220`,
      `C ${r(m.xAbdomenApex - 6)} 236 ${xPubis} 248 ${r(Number(xPubis) - 4)} 262`,
      'L 142 262',
      `C ${xGl} 252 ${xGl} 238 ${r(m.xGluteApex + 6)} 224`,
      'C 150 212 154 202 150 186 C 144 166 140 144 146 122 Z',
    ].join(' ')
  }
  if (pose === 'oblique_anterior') {
    const xFrontChest = r(175 + m.halfChestPx * 0.72)
    const xFrontAb = r(175 + (m.xAbdomenApex - 175) * 0.85 + 6)
    const xBackWaist = r(175 - m.halfWaistPx * 0.78)
    const xBackHip = r(175 - m.halfHipPx * 0.75)
    return [
      'M 142 114',
      'Q 180 105 214 114',
      `C ${xFrontChest} 134 ${xFrontChest} 152 ${xFrontAb} 178`,
      `C ${xFrontAb} 198 ${xFrontAb} 218 ${r(Number(xFrontAb) - 8)} 238`,
      `C ${r(Number(xFrontAb) - 10)} 248 208 256 204 260`,
      `Q 176 266 ${xBackHip} 252`,
      `C ${xBackHip} 234 ${xBackWaist} 218 ${xBackWaist} 198`,
      `C ${xBackWaist} 178 134 158 136 140`,
      'C 138 128 139 118 142 114 Z',
    ].join(' ')
  }
  if (pose === 'oblique_posterior') {
    const xFrontAb = r(175 + (m.xAbdomenApex - 175) * 0.72 + 4)
    const xBackHip = r(m.xGluteApex + 4)
    return [
      'M 140 114',
      'Q 178 105 216 114',
      `C 218 138 ${xFrontAb} 174 ${xFrontAb} 204`,
      `C ${xFrontAb} 224 202 242 198 256`,
      'Q 168 264 138 252',
      `C ${xBackHip} 232 ${xBackHip} 210 144 192`,
      'C 138 168 136 140 140 114 Z',
    ].join(' ')
  }
  const lCh = r(CX - m.halfChestPx)
  const rCh = r(CX + m.halfChestPx)
  const lWa = r(CX - m.halfWaistPx + 3)
  const rWa = r(CX + m.halfWaistPx - 3)
  const lHi = r(CX - m.halfHipPx)
  const rHi = r(CX + m.halfHipPx)
  return [
    'M 136 112',
    `C 130 120 128 134 ${lCh} 148`,
    `C ${lCh} 166 ${lWa} 182 ${lWa} 200`,
    `C ${lWa} 218 ${lHi} 234 ${lHi} 252`,
    `Q 180 266 ${rHi} 252`,
    `C ${rHi} 234 ${rWa} 218 ${rWa} 200`,
    `C ${rWa} 182 ${rCh} 166 ${rCh} 148`,
    'C 232 134 230 120 224 112 Q 180 104 136 112 Z',
  ].join(' ')
}

export function buildLateralChestPlaneLine(m: MorphMetrics): string {
  const x = r(m.xChestPlane)
  return `M ${x} 112 L ${x} 266`
}

export function buildAnteriorObliquesPath(m: MorphMetrics): string {
  const lCh = r(CX - m.halfChestPx + 4)
  const rCh = r(CX + m.halfChestPx - 4)
  const lWa = r(CX - m.halfWaistPx + 5)
  const rWa = r(CX + m.halfWaistPx - 5)
  const lHi = r(CX - m.halfHipPx + 7)
  const rHi = r(CX + m.halfHipPx - 7)

  return [
    `M ${lCh} 164 C ${lWa} 182 ${lWa} 204 ${lHi} 230 L 158 228 C 160 204 159 182 156 164 Z`,
    `M ${rCh} 164 C ${rWa} 182 ${rWa} 204 ${rHi} 230 L 202 228 C 200 204 201 182 204 164 Z`,
  ].join(' ')
}

export function buildAnteriorTvaPath(m: MorphMetrics): string {
  const lInner = r(CX - m.halfWaistPx + 11)
  const rInner = r(CX + m.halfWaistPx - 11)
  return [
    `M ${lInner} 214`,
    `Q 180 224 ${rInner} 214`,
    `L ${r(CX + m.halfHipPx - 13)} 238`,
    `Q 180 250 ${r(CX - m.halfHipPx + 13)} 238 Z`,
  ].join(' ')
}

export function buildLateralAbsPath(m: MorphMetrics): string {
  const xTop = r(m.xChestPlane - 4)
  const xApex = r(m.xAbdomenApex - 1)
  const xBot = r(Math.min(m.xChestPlane - 10, m.xAbdomenApex - 8))
  return [
    `M ${xTop} 166`,
    `C ${r(m.xAbdomenApex)} 184 ${xApex} 206 ${xBot} 244`,
    `L ${r(Number(xBot) - 10)} 242`,
    `C ${r(m.xAbdomenApex - 12)} 206 ${r(m.xAbdomenApex - 12)} 184 ${r(m.xChestPlane - 15)} 166 Z`,
  ].join(' ')
}

export function buildLateralObliquesPath(m: MorphMetrics): string {
  const xFront = r(m.xAbdomenApex - 13)
  return [
    `M ${r(m.xChestPlane - 16)} 166`,
    `C ${xFront} 188 ${xFront} 210 ${r(m.xAbdomenApex - 18)} 236`,
    'L 162 232 C 162 208 160 186 164 168 Z',
  ].join(' ')
}

export function buildLateralTvaPath(m: MorphMetrics): string {
  const xFront = r(m.xAbdomenApex - 5)
  return [
    'M 158 214',
    `Q 182 222 ${xFront} 216`,
    `L ${r(m.xAbdomenApex - 9)} 240`,
    'Q 180 246 156 238 Z',
  ].join(' ')
}

export function buildLateralGlutesPath(m: MorphMetrics): string {
  const xGl = r(m.xGluteApex)
  return [
    'M 156 218',
    `C ${r(m.xGluteApex + 6)} 222 ${xGl} 238 ${xGl} 252`,
    `C ${r(m.xGluteApex + 4)} 268 144 276 164 274`,
    'C 172 256 172 234 168 218 Z',
  ].join(' ')
}
