import React, { act } from 'react'
import CameraQuickSheet from '../src/components/CameraQuickSheet'
import LabelCapture from '../src/components/LabelCapture'
import type { VisionAnalysisResponse, VisionDetectedItem, VisionLabelNutrition } from '../src/types'
import { button, changeValue, createDom, input } from './domHarness'

let dom: ReturnType<typeof createDom>
beforeEach(() => { dom = createDom() })
afterEach(() => { dom.close(); jest.restoreAllMocks(); jest.useRealTimers() })

const macros = { kcal: 240, protein_g: 8.8, carbs_g: 42.6, fat_g: 3.8, sfa_g: 0.46, fiber_g: 5.6, soluble_fiber_g: 1.6 }
const quinoa: VisionDetectedItem = { ...macros, food_id: 'quinoa_cooked', name: 'Quinoa (Cooked)', estimated_grams: 200, portion_label: '200 g cooked', confidence: 0.9 }
const chicken: VisionDetectedItem = {
  food_id: 'chicken_breast_grilled', name: 'Chicken Breast (Grilled)', estimated_grams: 180, portion_label: '180 g cooked', confidence: 0.9,
  kcal: 297, protein_g: 55.8, carbs_g: 0, fat_g: 6.5, sfa_g: 1.8, fiber_g: 0, soluble_fiber_g: 0,
}

function vision(mode: 'meal' | 'scale', items: VisionDetectedItem[]): VisionAnalysisResponse {
  return {
    ok: true, is_placeholder: false, provider: 'test-local', schema_version: '1.0', mode, detected_type: mode,
    confidence: 0.9, summary: 'Test result', image_bytes: 3, mime_type: 'image/jpeg', date: null, meal_slot: null,
    detected_items: items, water_estimate: null, label_nutrition: null, requires_cooked_dry_confirmation: mode === 'meal',
    scale_reading: mode === 'scale' ? { weight_kg: 101.4, confidence: 0.9, unit: 'kg' } : null,
    totals: { ...macros, kcal: items.reduce((total, item) => total + item.kcal, 0) }, warnings: [],
  }
}

function cameraProps() {
  return { open: true, onClose: jest.fn(), onLogWater: jest.fn().mockResolvedValue(undefined), onLogFood: jest.fn().mockResolvedValue(undefined) }
}

async function scan(result: VisionAnalysisResponse) {
  const onAnalyzeVision = jest.fn().mockResolvedValue(result)
  const props = cameraProps()
  jest.spyOn(FileReader.prototype, 'readAsDataURL').mockImplementation(function (this: FileReader) {
    Object.defineProperty(this, 'result', { value: 'data:image/jpeg;base64,AAAA' })
    this.dispatchEvent(new Event('load'))
  })
  dom.render(<CameraQuickSheet {...props} onAnalyzeVision={onAnalyzeVision} />)
  act(() => button(dom.container, /^Custom \/ Label$/).click())
  const file = dom.container.querySelector<HTMLInputElement>('input[type=file]')!
  Object.defineProperty(file, 'files', { value: [new File(['photo'], 'plate.jpg', { type: 'image/jpeg' })] })
  act(() => file.dispatchEvent(new Event('change', { bubbles: true })))
  changeValue(dom.container.querySelector<HTMLSelectElement>('[aria-label="Vision scan mode"]')!, result.mode)
  await act(async () => button(dom.container, 'Analyze Photo').click())
  expect(onAnalyzeVision).toHaveBeenCalledWith(expect.objectContaining({ mode: result.mode }))
  return props
}

test('dry quinoa preview and log use the dry catalog values without changing the chicken', async () => {
  const props = await scan(vision('meal', [quinoa, chicken]))
  const preview = [...dom.container.querySelectorAll('[role=dialog]')].at(-1)!
  expect(preview.textContent).toContain('537 kcal')
  act(() => button(preview, 'Dry Raw Weight').click())
  expect(preview.textContent).toContain('1033 kcal')
  expect(preview.textContent).toContain('Chicken Breast (Grilled)')
  await act(async () => button(preview, 'Save meal').click())
  expect(props.onLogFood).toHaveBeenCalledTimes(1)
  expect(props.onLogFood).toHaveBeenCalledWith(expect.objectContaining({
    total_kcal: 1033, total_protein_g: 84, total_soluble_fiber_g: 3,
    cooked_state_confirmed: 'dry',
    items: [
      expect.objectContaining({ food_id: 'quinoa_dry', grams: 200, kcal: 736 }),
      { food_id: 'chicken_breast_grilled', grams: 180, kcal: 297, name: 'Chicken Breast (Grilled)' },
    ],
  }))
})

test('cooked quinoa remains 240 kcal for 200 grams', async () => {
  const props = await scan(vision('meal', [quinoa]))
  await act(async () => button(dom.container, 'Save meal').click())
  expect(props.onLogFood).toHaveBeenCalledWith(expect.objectContaining({
    total_kcal: 240, cooked_state_confirmed: 'cooked',
    items: [{ food_id: 'quinoa_cooked', name: 'Quinoa (Cooked)', grams: 200, kcal: 240 }],
  }))
})

test('scale preview offers no food action and Escape closes only the preview', async () => {
  const props = await scan(vision('scale', []))
  const preview = [...dom.container.querySelectorAll('[role=dialog]')].at(-1)!
  expect(preview.textContent).toContain('101.4 kg')
  expect(preview.textContent).not.toMatch(/Save meal|Edit foods/)
  act(() => window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })))
  expect(dom.container.querySelectorAll('[role=dialog]')).toHaveLength(1)
  expect(document.body.style.overflow).toBe('hidden')
  expect(props.onClose).not.toHaveBeenCalled()
  expect(props.onLogFood).not.toHaveBeenCalled()
})

test('catalog search can build and log a multi-item plate', async () => {
  const props = cameraProps()
  dom.render(<CameraQuickSheet {...props} />)
  const search = dom.container.querySelector<HTMLInputElement>('input[aria-label="Search food database"]')!
  changeValue(search, 'skyr')
  expect(dom.container.textContent).toMatch(/Milbona Skyr/i)
  act(() => button(dom.container, /Milbona Skyr/i).click())
  act(() => button(dom.container, 'Add to plate').click())
  changeValue(search, 'quinoa')
  act(() => button(dom.container, /Quinoa, Cooked/i).click())
  act(() => button(dom.container, 'Add to plate').click())
  expect(dom.container.textContent).toContain('Plate Items (2)')
  await act(async () => button(dom.container, /^Log Plate \(2/).click())
  expect(props.onLogFood.mock.calls[0][0].items.map((item: { food_id: string }) => item.food_id)).toEqual(['milbona_skyr_natural', 'quinoa_cooked'])
})

test('water presets display the afternoon caffeine warning', () => {
  jest.useFakeTimers().setSystemTime(new Date(2026, 10, 29, 15))
  dom.render(<CameraQuickSheet {...cameraProps()} initialTab="water" />)
  expect(dom.container.textContent).toContain('Past 14:00 caffeine guardrail')
})

test('weight slider syncs with numeric weight and updates live calories', () => {
  dom.render(<CameraQuickSheet {...cameraProps()} />)
  expect(button(dom.container, 'Choose a food').disabled).toBe(true)
  act(() => button(dom.container, /Oven-Baked Baby Potatoes|Oven Baby Potatoes/i).click())
  const slider = dom.container.querySelector<HTMLInputElement>('input[aria-label="Weight slider"]')!
  expect(slider).not.toBeNull()
  changeValue(slider, '150')
  expect(dom.container.textContent).toContain('168 kcal')
})

test('meals tab groups Core Blueprint 2 Eggs and 4 Eggs toggle without wrapping', () => {
  dom.render(<CameraQuickSheet {...cameraProps()} initialTab="blueprint" />)
  expect(dom.container.textContent).toContain('711 kcal')
  act(() => button(dom.container, /^4 Eggs$/).click())
  expect(dom.container.textContent).toContain('829 kcal')
})

const ocrLabel: VisionLabelNutrition = {
  product_name: 'Cultured milk', serving_grams: 100, kcal_per_100g: 68, protein_per_100g: 9,
  carbs_per_100g: null, fat_per_100g: null, sfa_per_100g: null, fiber_per_100g: null,
  soluble_fiber_per_100g: null, epa_dha_mg_per_100g: null, nova_group: 4, nova_rationale: 'OCR estimate',
  ingredients_text: 'Milk, E322', additives: [{ code: 'E322', name: 'Soy lecithin', category: 'emulsifier' }],
  confidence: null,
}

function renderLabelCapture(seed: VisionLabelNutrition | null = ocrLabel) {
  const props = {
    foods: [], seed, onAnalyze: jest.fn(), onLogOnce: jest.fn().mockResolvedValue(undefined), onComplete: jest.fn(),
  }
  dom.render(<LabelCapture {...props} />)
  return props
}

test('editing raw ingredients clears OCR NOVA and keeps a manually selected group', async () => {
  const { onLogOnce } = renderLabelCapture()
  const nova = dom.container.querySelector<HTMLSelectElement>('select[aria-label="NOVA group"]')!
  const ingredients = dom.container.querySelector('textarea')!
  const setText = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value')!.set!
  const editIngredients = (text: string) => act(() => {
    setText.call(ingredients, text)
    ingredients.dispatchEvent(new Event('input', { bubbles: true }))
  })

  expect(nova.value).toBe('4')
  editIngredients('Milk')
  expect(nova.value).toBe('')
  expect(dom.container.textContent).not.toContain('OCR estimate')
  changeValue(nova, '3')
  editIngredients('Milk, citric acid, sucralose, lecitina, carrageenan, E-900')
  expect(nova.value).toBe('3')
  expect([...dom.container.querySelectorAll('.somatic-additive-chips .somatic-chip')].map((chip) => chip.textContent))
    .toEqual(expect.arrayContaining([
      'E330 · Citric acid · acidity regulator', 'E955 · Sucralose · sweetener', 'E322 · Soy lecithin · emulsifier',
      'E407 · Carrageenan · gum', 'E900 · Dimethylpolysiloxane · antifoaming agent',
    ]))
  await act(async () => dom.container.querySelector('form')!.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })))
  expect(onLogOnce).toHaveBeenCalledWith(expect.objectContaining({ nova_group: 3, save_to_catalog: false }))
})

test('EU salt and sodium convert in both directions and each can be cleared independently', async () => {
  const { onLogOnce } = renderLabelCapture()
  const salt = input(dom.container, 'EU salt (g)')
  const sodium = input(dom.container, 'Sodium (mg)')
  changeValue(salt, '0.29')
  expect(sodium.value).toBe('116')
  changeValue(salt, '')
  expect(sodium.value).toBe('116')
  changeValue(sodium, '320')
  expect(salt.value).toBe('0.8')
  changeValue(sodium, '')
  expect(salt.value).toBe('0.8')
  changeValue(salt, '1e309')
  expect(sodium.value).toBe('')
  changeValue(salt, '0.29')
  changeValue(sodium, '')
  const pack = input(dom.container, 'Default serving / pack (g)')
  expect(pack.required).toBe(true)
  changeValue(pack, '')
  await act(async () => dom.container.querySelector<HTMLButtonElement>('button[value="once"]')!.click())
  expect(onLogOnce).not.toHaveBeenCalled()
  changeValue(pack, '125')
  await act(async () => dom.container.querySelector<HTMLButtonElement>('button[value="once"]')!.click())
  expect(onLogOnce).toHaveBeenCalledWith(expect.objectContaining({ default_pack_grams: 125, sodium_mg_per_100g: 116 }))
})

test('queueing a label for review sends both photos in one request', async () => {
  const onUploadLabel = jest.fn().mockResolvedValue(undefined)
  dom.render(<CameraQuickSheet {...cameraProps()} onUploadLabel={onUploadLabel} />)
  act(() => button(dom.container, /^Custom \/ Label$/).click())
  jest.spyOn(FileReader.prototype, 'readAsDataURL').mockImplementation(function (this: FileReader, file: Blob) {
    Object.defineProperty(this, 'result', { value: file.type === 'image/png' ? 'data:image/png;base64,BBBB' : 'data:image/jpeg;base64,AAAA' })
    this.dispatchEvent(new Event('load'))
  })
  const upload = dom.container.querySelector<HTMLInputElement>('input[type=file]')!
  const attach = (file: File) => {
    Object.defineProperty(upload, 'files', { value: [file], configurable: true })
    act(() => upload.dispatchEvent(new Event('change', { bubbles: true })))
  }
  attach(new File(['nutrition'], 'table.jpg', { type: 'image/jpeg' }))
  act(() => button(dom.container, '+ Ingredients List').click())
  attach(new File(['ingredients'], 'ingredients.png', { type: 'image/png' }))
  await act(async () => button(dom.container, 'Save photo for review').click())
  expect(onUploadLabel).toHaveBeenCalledTimes(1)
  expect(onUploadLabel).toHaveBeenCalledWith({
    food_name: 'Custom Label', log_meal: false,
    image_base64: 'data:image/jpeg;base64,AAAA', mime_type: 'image/jpeg',
    ingredients_image_base64: 'data:image/png;base64,BBBB', ingredients_mime_type: 'image/png',
  })
})
