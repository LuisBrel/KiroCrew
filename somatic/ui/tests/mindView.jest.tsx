import React, { StrictMode, act } from 'react'
import MindView from '../src/components/MindView'
import { button, createDom, makeState } from './domHarness'

class Recorder {
  static isTypeSupported = () => true
  mimeType = 'audio/mp4'
  state: RecordingState = 'inactive'
  ondataavailable: ((event: { data: Blob }) => void) | null = null
  onstop: (() => void) | null = null
  start = jest.fn(() => { this.state = 'recording' })
  stop = jest.fn(() => { this.state = 'inactive' })
  deliver() {
    this.ondataavailable?.({ data: new Blob(['recorded bytes'], { type: this.mimeType }) })
    this.onstop?.()
  }
}

let dom: ReturnType<typeof createDom>
let recorders: Recorder[]
let tracks: { stop: jest.Mock }[]
let stopSpeech: jest.Mock
let reader: FileReader | null
let throwRecorder: boolean
let createUrl: jest.Mock
let revokeUrl: jest.Mock
const restores: (() => void)[] = []

function define(target: object, key: string, value: unknown) {
  const old = Object.getOwnPropertyDescriptor(target, key)
  Object.defineProperty(target, key, { configurable: true, value })
  restores.push(() => old ? Object.defineProperty(target, key, old) : Reflect.deleteProperty(target, key))
}

beforeEach(() => {
  dom = createDom()
  recorders = []
  tracks = []
  reader = null
  throwRecorder = false
  createUrl = jest.fn(() => 'blob:test-recording')
  revokeUrl = jest.fn()
  stopSpeech = jest.fn()
  define(URL, 'createObjectURL', createUrl)
  define(URL, 'revokeObjectURL', revokeUrl)
  define(window, 'MediaRecorder', class extends Recorder {
    constructor() {
      super()
      if (throwRecorder) throw new Error('unsupported codec')
      recorders.push(this)
    }
  })
  define(navigator, 'mediaDevices', { getUserMedia: jest.fn(async () => {
    const track = { stop: jest.fn() }
    tracks.push(track)
    return { getTracks: () => [track] }
  }) })
  define(window, 'SpeechRecognition', class {
    start() {}
    stop() { stopSpeech() }
  })
  jest.spyOn(FileReader.prototype, 'readAsDataURL').mockImplementation(function (this: FileReader) { reader = this })
})

afterEach(() => {
  dom.close()
  restores.splice(0).reverse().forEach((restore) => restore())
  jest.restoreAllMocks()
})

function view() {
  const onLogMood = jest.fn().mockResolvedValue(undefined)
  dom.render(<StrictMode><MindView state={makeState()} onLogMood={onLogMood} /></StrictMode>)
  return onLogMood
}

const start = () => act(async () => button(dom.container, /Record Voice Answer/i).click())
const stop = () => act(() => button(dom.container, /^Stop Recording/).click())
function encoded() {
  act(() => {
    Object.defineProperty(reader!, 'result', { value: 'data:audio/mp4;base64,YXVkaW8=' })
    reader!.dispatchEvent(new Event('load'))
  })
}

test('Save stays disabled from Stop until FileReader completes and submits the voice data', async () => {
  const log = view()
  await start()
  stop()
  expect(button(dom.container, 'Preparing Voice Diary…').disabled).toBe(true)
  act(() => recorders[0].deliver())
  expect(reader).not.toBeNull()
  act(() => button(dom.container, 'Preparing Voice Diary…').click())
  expect(log).not.toHaveBeenCalled()
  encoded()
  await act(async () => button(dom.container, 'Save Check-In + Voice Diary').click())
  expect(log).toHaveBeenCalledWith(expect.objectContaining({
    voice_base64: 'data:audio/mp4;base64,YXVkaW8=', voice_mime_type: 'audio/mp4',
  }))
  expect(tracks[0].stop).toHaveBeenCalledTimes(1)
  expect(revokeUrl).toHaveBeenCalledWith('blob:test-recording')
})

test('replacing the preview keeps the new stream live and unmount stops recorder, stream and speech', async () => {
  view()
  await start()
  stop()
  act(() => recorders[0].deliver())
  encoded()
  await act(async () => button(dom.container, 'Re-record Voice Answer').click())
  expect(tracks[1].stop).not.toHaveBeenCalled()
  expect(revokeUrl).toHaveBeenCalledTimes(1)
  dom.render(null)
  expect(recorders[1].stop).toHaveBeenCalledTimes(1)
  expect(recorders[1].onstop).toBeNull()
  expect(tracks[1].stop).toHaveBeenCalledTimes(1)
  expect(stopSpeech).toHaveBeenCalledTimes(2)
})

test('MediaRecorder construction failure releases the acquired microphone', async () => {
  throwRecorder = true
  view()
  await start()
  expect(tracks[0].stop).toHaveBeenCalledTimes(1)
  expect(button(dom.container, 'Save Check-In').disabled).toBe(false)
  expect(dom.container.textContent).toMatch(/Microphone permission denied or unavailable/)
})

test('a failed encoding unlocks Save and reports the missing recording', async () => {
  const log = view()
  await start()
  stop()
  act(() => recorders[0].deliver())
  act(() => reader!.dispatchEvent(new Event('error')))
  expect(dom.container.textContent).toContain('The voice recording could not be saved')
  await act(async () => button(dom.container, 'Save Check-In').click())
  expect(log.mock.calls[0][0].voice_base64).toBeUndefined()
})
