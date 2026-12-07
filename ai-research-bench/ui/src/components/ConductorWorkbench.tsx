import * as sdk from '@kirocrew/app-sdk'
import { MessageSquare, MessagesSquare, RefreshCw, ShieldCheck } from 'lucide-react'
import { useEffect, useLayoutEffect, useRef, useState } from 'react'

const appDetail = '/apps/detail/ai-research-bench'
const route = '/api/apps/ai-research-bench/conductor'
interface Binding { available?: boolean; model?: string; backend?: string; slot_key?: string; error?: string; code?: string }
interface Failure { permission: boolean; message: string }

function conductorError(reason: unknown): Failure {
  let payload = reason as { name?: string; code?: string; error?: string; message?: string; body?: string } | null
  const sdkPermission = payload?.name === 'AppApiPermissionError' ||
    /^\[app-sdk\] App "ai-research-bench" not permitted to access \/api\/(apps\/ai-research-bench|chat\/slots)(?:\/|\. Declared:)/.test(payload?.message || '')
  if (typeof payload?.body === 'string') {
    try {
      const body = JSON.parse(payload.body)
      if (body && typeof body === 'object') payload = body
    } catch { /* The host may return a plain-text failure. */ }
  }
  if (sdkPermission || payload?.code === 'app_permissions_pending') {
    return { permission: true, message: 'Review the Bench’s native chat access in KiroCrew, then retry.' }
  }
  return { permission: false, message: (typeof payload?.error === 'string' && payload.error) ||
    (typeof payload?.message === 'string' && payload.message) || String(reason) }
}

function verified(binding: Binding | null): binding is Binding & { model: string; backend: string } {
  return binding?.available === true && !!binding.model && !!binding.backend
}

async function bindSession(api: ReturnType<typeof sdk.useAppApi>, project: string, expected: Binding) {
  const session = await api.post<Binding>(route + '/session', { experiment_id: project })
  if (session?.error || session?.code) throw session
  if (!session?.slot_key || !session.model || session.model !== expected.model || session.backend !== expected.backend) {
    throw new Error('The host could not bind the selected conductor route.')
  }
  return { ...session, available: true }
}

async function checkSlotAccess(api: ReturnType<typeof sdk.useAppApi>, binding: Binding) {
  // ChatEmbed owns its read errors. Check the same scoped route before mounting
  // it so a missing native chat grant can be repaired from the workbench.
  if (verified(binding) && binding.slot_key) {
    await api.get('/api/chat/slots/' + encodeURIComponent(binding.slot_key) + '?limit=1')
  }
}

function PermissionActions({ retry, busy }: { retry: () => void; busy: boolean }) {
  const navigate = sdk.useNavigate?.()
  return <div className="bb-hw-shortcuts">
    <a className="bb-hw-shortcut" href={appDetail} onClick={event => {
      if (!navigate || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
      event.preventDefault()
      navigate(appDetail)
    }}><ShieldCheck size={15} aria-hidden="true" />Review permissions</a>
    <button type="button" className="bb-hw-shortcut" disabled={busy} onClick={retry}><RefreshCw size={14} aria-hidden="true" />Retry</button>
  </div>
}

export default function ConductorWorkbench({ activeProject, obscured }: { activeProject?: string; obscured: boolean }) {
  return <CampaignConversation key={activeProject} activeProject={activeProject} obscured={obscured} />
}

function CampaignConversation({ activeProject, obscured }: { activeProject?: string; obscured: boolean }) {
  const api = sdk.useAppApi()
  const apiRef = useRef(api)
  apiRef.current = api
  const [binding, setBinding] = useState<Binding | null>(null)
  const [failure, setFailure] = useState<Failure | null>(null)
  const [loading, setLoading] = useState(Boolean(activeProject && sdk.ChatEmbed))
  const [revision, setRevision] = useState(0)
  const opening = useRef(false)
  const resumeOpen = useRef(false)
  const mounted = useRef(false)
  useLayoutEffect(() => {
    mounted.current = true
    return () => { mounted.current = false }
  }, [])

  useEffect(() => {
    let current = true
    if (!activeProject || !sdk.ChatEmbed) return
    const project = activeProject
    async function check() {
      setLoading(true)
      try {
        let result = await apiRef.current.get<Binding>(route + '?experiment_id=' + encodeURIComponent(project))
        if (!current) return
        if (result?.code === 'app_permissions_pending') throw result
        // Resume only an explicit Open which was refused by the permission gate.
        // Checking a send failure never replays the message.
        if (resumeOpen.current && verified(result) && !result.slot_key) {
          result = await bindSession(apiRef.current, project, result)
        }
        if (!current) return
        await checkSlotAccess(apiRef.current, result)
        if (!current) return
        resumeOpen.current = false
        setBinding(result)
        setFailure(null)
      } catch (reason) {
        if (current) {
          const error = conductorError(reason)
          if (!error.permission) resumeOpen.current = false
          // Keep the mounted composer and its draft through a failed recheck.
          setBinding(previous => verified(previous) && previous.slot_key ? previous : null)
          setFailure(error)
        }
      } finally {
        if (current) setLoading(false)
      }
    }
    void check()
    return () => { current = false }
  }, [activeProject, revision])

  async function openConversation() {
    if (!mounted.current || opening.current || loading || !verified(binding) || !activeProject) return
    opening.current = true
    setLoading(true)
    setFailure(null)
    try {
      const session = await bindSession(api, activeProject, binding)
      if (!mounted.current) return
      await checkSlotAccess(api, session)
      if (mounted.current) setBinding(session)
    } catch (reason) {
      if (mounted.current) {
        const error = conductorError(reason)
        resumeOpen.current = error.permission
        setFailure(error)
      }
    } finally {
      opening.current = false
      if (mounted.current) setLoading(false)
    }
  }

  const Embed = sdk.ChatEmbed
  const slot = verified(binding) ? binding.slot_key : undefined
  const checkAgain = () => setRevision(n => n + 1)
  const recovery = failure?.permission && <PermissionActions busy={loading} retry={checkAgain} />
  return <section className="bb-conductor" hidden={obscured} aria-label="KiroCrew Conductor workbench">
    {Embed && slot ? <>
      <div className="bb-hw-workspace">{binding!.model}</div>
      <Embed key={slot} slotKey={slot} agent="ai-research-bench-conductor"
        frameless startAtBottom composerMaxHeight={120} hide={['attach']} placeholder="Ask the campaign conductor…"
        onSend={async (message, meta) => {
          if (!mounted.current) throw new Error('The campaign conversation has closed.')
          try {
            if (meta?.files?.length) throw new Error('The campaign conductor accepts text only.')
            const result = await api.post<{ ok?: boolean; error?: string; code?: string }>(route + '/messages', {
              experiment_id: activeProject, slot_key: slot, message, meta: { sendId: meta?.sendId },
            })
            if (result?.error || result?.code) throw result
            if (result?.ok !== true) throw new Error('The host declined this turn.')
            if (mounted.current) setFailure(null)
          } catch (reason) {
            const error = conductorError(reason)
            if (mounted.current) setFailure(error)
            throw reason instanceof Error ? reason : new Error(error.message)
          }
        }} />
      {failure && <div className="bb-hw-notice bb-conductor-feedback"><span role="status">{failure.message}</span>{recovery}</div>}
    </> : <div className="bb-conductor-start bb-drawer-empty">
      <span className="bb-hw-view-icon"><MessageSquare size={24} /></span>
      <h3>Campaign conductor</h3>
      <p role="status">{loading ? (opening.current ? 'Opening the conversation…' : 'Checking the campaign session…') : failure?.message || (!sdk.ChatEmbed ? 'This version of KiroCrew does not provide embedded chat.'
        : !activeProject ? 'Select a campaign to open its conductor.' : verified(binding)
        ? `Open the KiroCrew conversation for this campaign using ${binding.model}.`
        : binding?.error || 'The host has no verified conductor route for this campaign.')}</p>
      {recovery || (verified(binding) ? <button type="button" className="bb-hw-shortcut" disabled={loading} onClick={() => void openConversation()}><MessagesSquare size={15} aria-hidden="true" />Open conversation</button>
        : activeProject && sdk.ChatEmbed && <button type="button" className="bb-hw-shortcut" disabled={loading} onClick={checkAgain}><RefreshCw size={14} aria-hidden="true" />Check again</button>)}
    </div>}
  </section>
}
