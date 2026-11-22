import { BasePose, MuscleZoneId } from './somaticTypes'
import {
  MorphMetrics,
  buildAnteriorObliquesPath,
  buildAnteriorTvaPath,
  buildLateralAbsPath,
  buildLateralGlutesPath,
  buildLateralObliquesPath,
  buildLateralTvaPath,
} from './somaticMorph'

/** Rich anatomical sculptural linework for all 5 base poses */
export const ANATOMY_DETAILS: Record<BasePose, string[]> = {
  anterior: [
    // Cranial hairline, brow ridge, nasal bridge, cheekbone, chin & ear helices
    'M 164 31 Q 180 26 196 31',
    'M 167 42 Q 174 39 179 42 M 181 42 Q 186 39 193 42 M 180 42 L 180 51 Q 177 54 180 55',
    'M 165 55 Q 180 63 195 55 M 176 66 Q 180 68 184 66',
    'M 157 44 C 154 46 154 57 158 59 M 203 44 C 206 46 206 57 202 59',
    // Wrist creases & finger articulation hints
    'M 86 250 Q 95 253 103 250 M 257 250 Q 265 253 274 250',
    'M 88 265 L 88 282 M 92 266 L 92 286 M 97 265 L 97 281',
    'M 263 265 L 263 281 M 268 266 L 268 286 M 272 265 L 272 282',
    // Neck SCM V-tendons & suprasternal notch
    'M 166 74 L 178 107 M 194 74 L 182 107 M 176 107 Q 180 110 184 107',
    // S-curve clavicles & deltopectoral grooves
    'M 176 106 C 160 103 144 109 126 112 M 184 106 C 200 103 216 109 234 112',
    'M 134 115 C 128 128 124 140 126 150 M 226 115 C 232 128 236 140 234 150',
    // Pectoral inferior shelf & subtle myofibril fan lines
    'M 179 122 L 179 152 C 162 157 142 155 131 144 M 181 122 L 181 152 C 198 157 218 155 229 144',
    'M 176 134 L 148 140 M 184 134 L 212 140',
    // Costal arch & serratus anterior digitations
    'M 154 166 Q 180 152 206 166',
    'M 134 156 L 146 160 M 136 164 L 148 168 M 139 172 L 150 175',
    'M 226 156 L 214 160 M 224 164 L 212 168 M 221 172 L 210 175',
    // Linea alba, linea semilunaris, 6-pack intersections & umbilicus
    'M 180 156 L 180 232 M 162 162 C 160 188 162 210 166 230 M 198 162 C 200 188 198 210 194 230',
    'M 163 174 L 197 174 M 163 191 L 197 191 M 166 208 L 194 208',
    'M 178 201 A 2 2 0 1 0 182 201 A 2 2 0 1 0 178 201',
    // Inguinal V-line & hip iliac ridges
    'M 138 224 L 174 256 M 222 224 L 186 256',
    // Bicep/brachioradialis crease & inner arm line
    'M 105 190 Q 112 194 118 190 M 255 190 Q 248 194 242 190',
    'M 103 196 L 94 244 M 257 196 L 266 244',
    // Quadriceps anatomical heads (lateralis / rectus femoris / VMO teardrop)
    'M 145 274 C 142 308 146 338 151 364 M 161 280 C 164 316 160 344 155 364 M 167 332 C 169 348 164 360 157 364',
    'M 215 274 C 218 308 214 338 209 364 M 199 280 C 196 316 200 344 205 364 M 193 332 C 191 348 196 360 203 364',
    // Patellae & tibial crests
    'M 150 374 C 150 368 160 368 160 374 C 160 382 150 382 150 374 Z',
    'M 200 374 C 200 368 210 368 210 374 C 210 382 200 382 200 374 Z',
    'M 154 386 L 154 474 M 206 386 L 206 474',
    'M 145 480 L 149 482 M 162 478 L 158 480 M 215 480 L 211 482 M 198 478 L 202 480',
  ],
  oblique_anterior: [
    // ¾ Cranial brow, nose bridge, jaw, ear
    'M 176 42 Q 188 40 198 43 M 176 58 Q 188 64 196 66',
    'M 168 46 C 164 46 164 57 168 58',
    // SCM tendon + clavicle + pec sweep
    'M 172 78 L 194 108 M 194 108 C 176 105 156 109 140 116',
    'M 196 124 L 196 154 C 178 158 156 154 148 144',
    // Serratus & obliques + linea alba rotated right
    'M 148 156 L 160 162 M 148 165 L 160 170 M 150 174 L 160 178',
    'M 196 158 C 198 184 196 210 192 232 M 182 176 L 204 176 M 182 194 L 204 194',
    // Arm & leg contours in ¾ depth
    'M 138 118 C 132 146 126 178 122 204',
    'M 188 274 C 186 312 186 346 186 372 M 158 276 C 156 312 158 344 162 370',
    'M 190 374 C 194 378 192 384 186 384',
    'M 188 394 L 188 474 M 158 392 L 158 472',
  ],
  lateral: [
    // Profile brow, cheekbone, jaw, ear
    'M 190 42 L 198 43 M 180 64 Q 188 70 196 69',
    'M 174 46 C 170 46 170 58 174 59',
    // SCM + Cervical-thoracic-lumbar S-curve spine
    'M 172 78 L 186 108',
    'M 166 82 C 168 96 162 110 154 126 C 146 144 146 162 152 180 C 158 198 160 212 152 226 C 146 238 146 248 150 256',
    // Side arm separation + deltoid cap
    'M 174 114 C 164 116 160 128 162 148 L 164 196 L 170 248 L 176 286 L 186 296 L 190 282 L 184 248 L 184 196 L 188 152 C 190 128 184 114 174 114 Z',
    // IT-band, patella profile, Achilles tendon
    'M 174 268 C 172 304 174 340 176 372',
    'M 189 370 C 193 374 192 380 187 382',
    'M 162 442 C 162 460 160 474 156 486',
  ],
  oblique_posterior: [
    // Occiput & nuchal ridge + ear
    'M 162 62 Q 176 68 188 64 M 192 46 C 196 46 196 57 192 58',
    // Rotated spine & scapular spine
    'M 170 96 C 166 138 166 184 170 232',
    'M 142 128 L 168 136 M 188 132 L 210 126',
    // Gluteal contour & hamstring split
    'M 144 262 Q 162 270 174 260',
    'M 156 280 L 158 360 M 184 282 L 184 362',
    'M 154 396 L 154 476 M 184 396 L 184 474',
  ],
  posterior: [
    // Occipital nuchal line, ears & vertebral median furrow
    'M 164 62 Q 180 68 196 62 M 180 94 L 180 236',
    'M 157 44 C 154 46 154 57 158 59 M 203 44 C 206 46 206 57 202 59',
    // Scapular spines & infraspinatus arcs
    'M 134 126 L 166 136 M 226 126 L 194 136',
    'M 144 138 Q 154 154 166 158 M 216 138 Q 206 154 194 158',
    // Triceps horseshoe seam
    'M 114 148 L 106 186 M 246 148 L 254 186',
    // Thoracolumbar fascia diamond & gluteal folds
    'M 180 184 L 166 216 L 180 238 L 194 216 Z',
    'M 180 238 L 180 264 M 136 264 Q 156 271 176 264 M 224 264 Q 204 271 184 264',
    // Hamstring split
    'M 152 278 L 154 360 M 208 278 L 206 360',
    // Gastrocnemius medial/lateral heads & Achilles tendons
    'M 154 394 L 154 434 M 151 436 L 152 486 M 157 436 L 156 486',
    'M 206 394 L 206 434 M 203 436 L 204 486 M 209 436 L 208 486',
    'M 146 490 Q 154 494 162 490 M 198 490 Q 206 494 214 490',
  ],
}

export function getMusclePathsForPose(
  pose: BasePose,
  m: MorphMetrics,
): Partial<Record<MuscleZoneId, string>> {
  if (pose === 'anterior') {
    return {
      traps:
        'M 165 92 C 154 100 142 106 132 112 L 158 110 L 167 100 Z M 195 92 C 206 100 218 106 228 112 L 202 110 L 193 100 Z',
      front_delts:
        'M 134 114 C 122 118 118 130 120 144 C 128 142 134 134 138 122 Z M 226 114 C 238 118 242 130 240 144 C 232 142 226 134 222 122 Z',
      side_delts:
        'M 122 116 C 112 122 108 134 110 148 L 118 146 C 116 134 118 124 126 118 Z M 238 116 C 248 122 252 134 250 148 L 242 146 C 244 134 242 124 234 118 Z',
      chest:
        'M 138 116 C 150 114 166 116 178 120 L 178 152 C 164 156 144 156 132 146 C 130 134 134 124 138 116 Z M 222 116 C 210 114 194 116 182 120 L 182 152 C 196 156 216 156 228 146 C 230 134 226 124 222 116 Z',
      lats:
        'M 130 148 C 126 160 128 172 134 182 L 138 164 Z M 230 148 C 234 160 232 172 226 182 L 222 164 Z',
      biceps:
        'M 110 150 C 106 166 104 182 106 196 L 116 196 C 120 182 122 166 120 150 Z M 250 150 C 254 166 256 182 254 196 L 244 196 C 240 182 238 166 240 150 Z',
      forearms:
        'M 102 198 C 96 214 92 232 90 250 L 99 250 C 105 234 111 216 114 198 Z M 258 198 C 264 214 268 232 270 250 L 261 250 C 255 234 249 216 246 198 Z',
      abs_rectus: 'M 162 156 L 198 156 L 195 224 Q 180 236 165 224 Z',
      obliques: buildAnteriorObliquesPath(m),
      tva_core: buildAnteriorTvaPath(m),
      quads:
        'M 134 256 C 130 296 134 334 144 366 L 166 364 C 174 334 176 298 174 264 Z M 226 256 C 230 296 226 334 216 366 L 194 364 C 186 334 184 298 186 264 Z',
      tibialis:
        'M 142 386 C 138 416 142 446 148 472 L 158 472 C 162 444 164 414 160 386 Z M 218 386 C 222 416 218 446 212 472 L 202 472 C 198 444 196 414 200 386 Z',
    }
  }

  if (pose === 'oblique_anterior') {
    const xAb = (175 + (m.xAbdomenApex - 175) * 0.85).toFixed(1)
    return {
      traps: 'M 164 94 C 154 102 146 108 142 114 L 170 112 L 176 98 Z',
      front_delts: 'M 144 116 C 135 122 133 136 137 148 L 148 145 L 150 122 Z',
      side_delts: 'M 136 118 C 129 125 128 138 132 150 L 139 148 L 141 126 Z',
      chest: 'M 152 118 C 174 116 198 122 212 134 C 215 146 210 156 194 156 C 174 156 156 150 148 142 Z',
      biceps: 'M 134 150 C 130 168 126 184 126 198 L 135 198 L 141 154 Z',
      forearms: 'M 126 200 L 118 248 L 128 248 L 135 200 Z',
      abs_rectus: `M 178 156 L 204 156 C ${xAb} 184 ${xAb} 210 198 234 L 176 230 Z`,
      obliques: 'M 150 156 L 174 156 L 174 230 L 148 224 C 145 200 145 178 150 156 Z',
      tva_core: `M 148 216 Q 176 226 ${xAb} 218 L 198 242 Q 172 248 146 238 Z`,
      quads: 'M 178 262 L 202 262 C 206 298 200 336 194 368 L 178 368 Z M 144 260 L 172 262 L 166 366 L 148 366 C 141 332 141 296 144 260 Z',
      tibialis: 'M 182 384 L 194 384 L 194 470 L 182 470 Z M 148 384 L 161 384 L 159 470 L 149 470 Z',
    }
  }

  if (pose === 'oblique_posterior') {
    return {
      traps: 'M 164 94 L 142 116 L 156 142 L 172 182 L 192 134 L 204 114 L 186 94 Z',
      rear_delts: 'M 144 118 C 137 126 137 138 140 148 L 153 142 L 151 124 Z',
      rhomboids: 'M 150 132 L 172 138 L 174 166 L 150 160 Z',
      lats: 'M 142 148 L 172 172 L 166 206 L 144 196 C 139 180 139 164 142 148 Z',
      lower_back: 'M 164 180 L 182 184 L 180 228 L 154 222 Z',
      triceps: 'M 210 148 C 216 166 218 182 216 196 L 206 196 L 204 152 Z',
      forearms: 'M 214 198 L 224 248 L 213 248 L 207 198 Z',
      glutes: 'M 144 224 C 136 238 136 256 146 268 L 176 264 L 176 230 Z',
      hamstrings: 'M 144 272 L 170 270 L 165 364 L 147 364 C 139 334 139 302 144 272 Z',
      calves: 'M 147 384 L 162 384 L 157 456 L 145 456 C 140 432 140 408 147 384 Z',
    }
  }

  if (pose === 'posterior') {
    return {
      traps: 'M 168 94 L 136 112 L 154 134 L 180 184 L 206 134 L 224 112 L 192 94 Z',
      rear_delts:
        'M 134 114 C 124 120 120 132 122 144 L 138 138 L 142 122 Z M 226 114 C 236 120 240 132 238 144 L 222 138 L 218 122 Z',
      side_delts:
        'M 122 116 C 112 122 108 134 110 148 L 118 146 C 116 134 118 124 126 118 Z M 238 116 C 248 122 252 134 250 148 L 242 146 C 244 134 242 124 234 118 Z',
      rhomboids:
        'M 140 128 L 166 136 L 174 164 L 144 156 Z M 220 128 L 194 136 L 186 164 L 216 156 Z',
      lats:
        'M 130 144 L 146 158 L 174 176 L 166 206 L 140 198 C 132 182 126 164 130 144 Z M 230 144 L 214 158 L 186 176 L 194 206 L 220 198 C 228 182 234 164 230 144 Z',
      lower_back:
        'M 164 178 L 178 184 L 178 232 L 154 226 C 154 208 158 192 164 178 Z M 196 178 L 182 184 L 182 232 L 206 226 C 206 208 202 192 196 178 Z',
      triceps:
        'M 110 148 C 106 166 104 182 104 196 L 116 196 C 122 182 124 164 122 148 Z M 250 148 C 254 166 256 182 256 196 L 244 196 C 238 182 236 164 238 148 Z',
      forearms:
        'M 102 198 C 96 214 92 232 90 250 L 99 250 C 105 234 111 216 114 198 Z M 258 198 C 264 214 268 232 270 250 L 261 250 C 255 234 249 216 246 198 Z',
      glutes:
        'M 142 224 C 132 236 130 254 136 266 Q 158 274 178 264 L 178 232 Z M 218 224 C 228 236 230 254 224 266 Q 202 274 182 264 L 182 232 Z',
      hamstrings:
        'M 136 270 C 134 304 138 338 144 366 L 166 366 C 172 338 176 304 176 270 Z M 224 270 C 226 304 222 338 216 366 L 194 366 C 188 338 184 304 184 270 Z',
      calves:
        'M 142 384 C 136 406 138 430 148 456 L 160 456 C 168 430 172 406 166 384 Z M 218 384 C 224 406 222 430 212 456 L 200 456 C 192 430 188 406 194 384 Z',
    }
  }

  return {
    traps: 'M 162 96 C 154 106 148 116 148 128 L 166 122 L 170 100 Z',
    front_delts: 'M 178 116 C 188 120 192 134 188 148 L 178 148 Z',
    side_delts: 'M 166 116 C 174 114 180 126 178 148 L 164 148 C 162 132 162 120 166 116 Z',
    rear_delts: 'M 158 120 C 152 126 152 138 156 148 L 164 146 L 164 122 Z',
    chest: `M 188 118 C 202 122 ${m.xChestPlane.toFixed(1)} 132 ${m.xChestPlane.toFixed(1)} 146 C ${(m.xChestPlane - 4).toFixed(1)} 158 192 160 184 154 Z`,
    biceps: 'M 176 150 L 186 150 C 188 168 186 184 182 196 L 174 196 Z',
    triceps: 'M 162 150 L 174 150 L 172 196 L 162 194 C 158 178 158 164 162 150 Z',
    forearms: 'M 166 198 L 182 198 L 186 248 L 172 248 Z',
    lats: 'M 148 144 C 144 162 146 180 152 196 L 164 194 L 162 150 Z',
    lower_back: 'M 152 196 L 162 196 L 160 226 L 148 222 Z',
    abs_rectus: buildLateralAbsPath(m),
    obliques: buildLateralObliquesPath(m),
    tva_core: buildLateralTvaPath(m),
    glutes: buildLateralGlutesPath(m),
    quads: 'M 176 266 L 192 266 C 198 302 194 338 186 368 L 174 368 Z',
    hamstrings: 'M 146 270 L 172 270 L 172 368 L 160 368 C 148 338 144 302 146 270 Z',
    tibialis: 'M 176 384 L 184 384 C 184 416 184 446 182 470 L 174 470 Z',
    calves: 'M 160 384 L 174 384 L 172 456 L 158 456 C 150 434 150 406 160 384 Z',
  }
}

export const BRAIN_DEFICIT_GEOMETRY: Record<
  BasePose,
  { cx: number; cy: number; rx: number; ry: number; nodes: Array<{ x: number; y: number; r: number }>; links: string }
> = {
  anterior: {
    cx: 180, cy: 42, rx: 18, ry: 18,
    nodes: [
      { x: 171, y: 34, r: 2.1 }, { x: 189, y: 34, r: 2.1 }, { x: 180, y: 29, r: 1.8 },
      { x: 168, y: 45, r: 1.9 }, { x: 192, y: 45, r: 1.9 }, { x: 180, y: 43, r: 2.4 },
      { x: 175, y: 51, r: 1.6 }, { x: 185, y: 51, r: 1.6 },
    ],
    links: 'M 171 34 L 180 29 L 189 34 L 192 45 L 185 51 L 175 51 L 168 45 Z M 171 34 L 180 43 L 189 34 M 168 45 L 180 43 L 192 45 M 180 43 L 180 29',
  },
  oblique_anterior: {
    cx: 180, cy: 42, rx: 18, ry: 17,
    nodes: [
      { x: 170, y: 36, r: 2.0 }, { x: 184, y: 31, r: 2.1 }, { x: 193, y: 39, r: 2.0 },
      { x: 182, y: 44, r: 2.3 }, { x: 171, y: 48, r: 1.8 }, { x: 188, y: 50, r: 1.7 },
    ],
    links: 'M 170 36 L 184 31 L 193 39 L 188 50 L 171 48 Z M 170 36 L 182 44 L 193 39 M 184 31 L 182 44',
  },
  lateral: {
    cx: 176, cy: 41, rx: 19, ry: 16,
    nodes: [
      { x: 164, y: 38, r: 2.0 }, { x: 174, y: 30, r: 2.1 }, { x: 187, y: 34, r: 2.2 },
      { x: 192, y: 44, r: 1.8 }, { x: 178, y: 43, r: 2.4 }, { x: 167, y: 49, r: 1.7 },
    ],
    links: 'M 164 38 L 174 30 L 187 34 L 192 44 L 178 43 L 167 49 Z M 174 30 L 178 43 L 187 34 M 164 38 L 178 43',
  },
  oblique_posterior: {
    cx: 177, cy: 42, rx: 18, ry: 17,
    nodes: [
      { x: 166, y: 36, r: 2.0 }, { x: 178, y: 31, r: 2.0 }, { x: 189, y: 37, r: 2.0 },
      { x: 177, y: 44, r: 2.2 }, { x: 168, y: 49, r: 1.8 }, { x: 186, y: 48, r: 1.8 },
    ],
    links: 'M 166 36 L 178 31 L 189 37 L 186 48 L 168 49 Z M 166 36 L 177 44 L 189 37',
  },
  posterior: {
    cx: 180, cy: 42, rx: 18, ry: 18,
    nodes: [
      { x: 171, y: 35, r: 2.0 }, { x: 189, y: 35, r: 2.0 }, { x: 180, y: 31, r: 1.8 },
      { x: 170, y: 47, r: 2.1 }, { x: 190, y: 47, r: 2.1 }, { x: 180, y: 44, r: 2.2 },
    ],
    links: 'M 171 35 L 180 31 L 189 35 L 190 47 L 180 44 L 170 47 Z M 171 35 L 180 44 L 189 35',
  },
}

export function getSedentaryAlertPaths(
  pose: BasePose,
  m: MorphMetrics,
): { visceralCore: string; lowerLimbs: string } {
  if (pose === 'lateral') {
    return {
      visceralCore: `M 164 190 Q ${m.xAbdomenApex.toFixed(1)} 206 164 236 Q 156 212 164 190 Z`,
      lowerLimbs:
        'M 152 280 C 150 324 156 364 160 404 C 158 438 158 466 164 490 L 182 490 C 184 456 184 416 186 376 C 194 342 194 306 188 276 Z',
    }
  }
  if (pose === 'oblique_anterior') {
    const xAb = (175 + (m.xAbdomenApex - 175) * 0.85).toFixed(1)
    return {
      visceralCore: `M 156 190 Q ${xAb} 206 194 236 Q 162 242 152 222 Z`,
      lowerLimbs: [
        'M 144 274 C 142 324 146 378 146 436 L 148 486 L 160 486 L 164 432 C 166 382 170 328 170 274 Z',
        'M 180 274 C 180 326 182 380 182 436 L 184 486 L 196 486 L 196 432 C 202 382 204 328 202 274 Z',
      ].join(' '),
    }
  }
  if (pose === 'oblique_posterior') {
    return {
      visceralCore: 'M 152 192 Q 178 184 194 198 Q 192 226 174 238 Q 154 226 152 192 Z',
      lowerLimbs: [
        'M 142 274 C 138 326 142 380 144 436 L 146 486 L 158 486 L 160 432 C 162 382 166 328 168 274 Z',
        'M 176 274 C 178 326 180 380 178 436 L 180 486 L 192 486 L 192 432 C 196 382 198 328 196 274 Z',
      ].join(' '),
    }
  }
  const lCore = (180 - m.halfWaistPx + 14).toFixed(1)
  const rCore = (180 + m.halfWaistPx - 14).toFixed(1)
  return {
    visceralCore: `M ${lCore} 192 Q 180 182 ${rCore} 192 Q ${(180 + m.halfWaistPx - 10).toFixed(1)} 214 180 238 Q ${(180 - m.halfWaistPx + 10).toFixed(1)} 214 ${lCore} 192 Z`,
    lowerLimbs: [
      'M 140 284 C 138 334 143 386 143 438 L 147 488 L 162 488 L 166 432 C 168 386 172 336 172 284 Z',
      'M 220 284 C 222 334 217 386 217 438 L 213 488 L 198 488 L 194 432 C 192 386 188 336 188 284 Z',
    ].join(' '),
  }
}

export interface StiffnessSpot {
  cx: number
  cy: number
  rx: number
  ry: number
}

export interface StiffnessGeometry {
  cervicalNeck: StiffnessSpot
  lumbarSpine: StiffnessSpot
  hipFlexors: StiffnessSpot[]
}

export const STIFFNESS_JOINT_GEOMETRY: Record<BasePose, StiffnessGeometry> = {
  anterior: {
    cervicalNeck: { cx: 180, cy: 90, rx: 14, ry: 11 },
    lumbarSpine: { cx: 180, cy: 204, rx: 18, ry: 13 },
    hipFlexors: [
      { cx: 152, cy: 254, rx: 14, ry: 11 },
      { cx: 208, cy: 254, rx: 14, ry: 11 },
    ],
  },
  oblique_anterior: {
    cervicalNeck: { cx: 179, cy: 90, rx: 13, ry: 11 },
    lumbarSpine: { cx: 182, cy: 204, rx: 16, ry: 13 },
    hipFlexors: [
      { cx: 156, cy: 254, rx: 12, ry: 11 },
      { cx: 198, cy: 254, rx: 13, ry: 11 },
    ],
  },
  lateral: {
    cervicalNeck: { cx: 171, cy: 90, rx: 12, ry: 11 },
    lumbarSpine: { cx: 154, cy: 206, rx: 13, ry: 16 },
    hipFlexors: [{ cx: 176, cy: 254, rx: 15, ry: 11 }],
  },
  oblique_posterior: {
    cervicalNeck: { cx: 176, cy: 90, rx: 13, ry: 11 },
    lumbarSpine: { cx: 169, cy: 206, rx: 14, ry: 16 },
    hipFlexors: [{ cx: 168, cy: 254, rx: 15, ry: 11 }],
  },
  posterior: {
    cervicalNeck: { cx: 180, cy: 90, rx: 15, ry: 12 },
    lumbarSpine: { cx: 180, cy: 206, rx: 18, ry: 16 },
    hipFlexors: [
      { cx: 150, cy: 256, rx: 14, ry: 11 },
      { cx: 210, cy: 256, rx: 14, ry: 11 },
    ],
  },
}
