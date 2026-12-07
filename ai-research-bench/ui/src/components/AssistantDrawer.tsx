import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { BookOpen, ChevronDown, FolderOpen, Layers, MessageSquare, Moon, PanelRightClose, Sun, Terminal } from 'lucide-react'
import HarknessDrawer from './HarknessDrawer'
import ConductorWorkbench from './ConductorWorkbench'
import NotebookWorkbench from './NotebookWorkbench'
import { HARKNESS_WORKBENCH_CSS } from './harknessWorkbenchStyles'

export type AssistantProvider = 'harkness' | 'harkness-antigravity' | 'antigravity' | 'conductor'
const providers = {
  harkness: { name: 'Harkness RSI', icon: Layers },
  'harkness-antigravity': { name: 'Harkness · Antigravity cloud', icon: Layers },
  antigravity: { name: 'Antigravity CLI', icon: Terminal },
  conductor: { name: 'KiroCrew Conductor', icon: MessageSquare },
}
const widthKey = 'research-bench.assistant.width'

interface Props {
  open: boolean
  provider: AssistantProvider
  harknessEnabled: boolean
  selectProvider: (provider: AssistantProvider) => void
  notebookOpen: boolean
  onToggleNotebook: () => void
  activeProject?: string
  campaignName?: string
  theme: 'pearl' | 'night'
  onToggleTheme: () => void
  onClose: () => void
  draftRequest?: { id: number; text: string }
}

export default function AssistantDrawer({ open, provider, harknessEnabled, selectProvider, notebookOpen, onToggleNotebook, activeProject, campaignName, theme, onToggleTheme, onClose, draftRequest }: Props) {
  const providerSelect = useRef<HTMLSelectElement>(null)
  const panel = useRef<HTMLElement>(null)
  const drag = useRef<{ x: number; width: number } | null>(null)
  const [width, setWidth] = useState(() => {
    try { return Math.max(320, Math.min(1200, Number(localStorage.getItem(widthKey)) || 476)) } catch { return 476 }
  })
  const [maximum, setMaximum] = useState(1000)
  const [headroom, setHeadroom] = useState(40)
  const [mobileBounds, setMobileBounds] = useState<{ left: number; width: number } | null>(null)
  const ProviderIcon = providers[provider].icon
  const renderedWidth = Math.min(width, maximum)
  useEffect(() => {
    if (!open || !panel.current?.parentElement) return
    const shell = panel.current.parentElement
    const measure = () => {
      const bounds = shell.getBoundingClientRect()
      setMaximum(Math.max(320, Math.min(1200, Math.floor(bounds.width - 332))))
      if (bounds.width < 700) {
        setMobileBounds(previous => previous?.left === bounds.left && previous.width === bounds.width ? previous : { left: bounds.left, width: bounds.width })
      } else {
        setMobileBounds(null)
      }
      setHeadroom(Math.max(12, Math.ceil(panel.current?.getBoundingClientRect().top || 0)) + 12)
    }
    if (!panel.current.contains(document.activeElement)) providerSelect.current?.focus({ preventScroll: true })
    const observer = new ResizeObserver(measure)
    observer.observe(shell)
    measure()
    window.addEventListener('resize', measure)
    window.addEventListener('scroll', measure, true)
    return () => { observer.disconnect(); window.removeEventListener('resize', measure); window.removeEventListener('scroll', measure, true) }
  }, [open])
  const resize = (next: number) => {
    const value = Math.max(320, Math.min(maximum, Math.round(next)))
    setWidth(value)
    try { localStorage.setItem(widthKey, String(value)) } catch { /* Optional preference */ }
  }
  const themeAction = theme === 'night' ? 'Switch to Pearl theme' : 'Switch to Night theme'
  return <>
    <style>{HARKNESS_WORKBENCH_CSS}</style>
    <aside ref={panel} hidden={!open} className="bb-cli-drawer bb-assistant-panel" data-hd-view={provider}
      data-hd-theme={theme === 'pearl' ? 'grimoire' : 'nocturne'} data-narrow={Boolean(mobileBounds)}
      style={{ '--panel-width': renderedWidth + 'px', '--panel-headroom': headroom + 'px',
        '--panel-mobile-left': mobileBounds && mobileBounds.left + 'px', '--panel-mobile-width': mobileBounds && mobileBounds.width + 'px' } as CSSProperties}
      aria-label="Bench assistant" id="bb-assistant-panel" onKeyDown={e => {
        if (e.key === 'Escape' && !e.defaultPrevented) { e.preventDefault(); onClose() }
      }}>
      <div role="separator" aria-label="Resize assistant panel" aria-orientation="vertical" aria-valuemin={320} aria-valuemax={maximum}
        aria-valuenow={renderedWidth} tabIndex={0} className="bb-panel-handle"
        onPointerDown={e => { if (e.button !== 0) return; drag.current = { x: e.clientX, width: renderedWidth }; e.currentTarget.setPointerCapture(e.pointerId) }}
        onPointerMove={e => { if (drag.current) resize(drag.current.width + drag.current.x - e.clientX) }}
        onLostPointerCapture={() => { drag.current = null }}
        onKeyDown={e => {
          if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) return
          e.preventDefault()
          resize(e.key === 'Home' ? 320 : e.key === 'End' ? maximum : renderedWidth + (e.key === 'ArrowLeft' ? 24 : -24))
        }} />
      <header className="bb-drawer-heading">
        <span className="bb-hw-mark" aria-hidden="true"><ProviderIcon size={22} strokeWidth={1.6} /></span>
        <div className="bb-hw-identity">
          <div className="bb-panel-provider"><select ref={providerSelect} value={provider} aria-label="Assistant provider" onChange={e => selectProvider(e.target.value as AssistantProvider)}>
            {Object.entries(providers).filter(([id]) => !id.startsWith('harkness') || harknessEnabled).map(([id, item]) => <option key={id} value={id}>{item.name}</option>)}
          </select><ChevronDown size={16} aria-hidden="true" /></div>
          <div className="bb-drawer-caption" title={activeProject}><FolderOpen size={12} aria-hidden="true" /><span>{campaignName || activeProject || 'Bench workspace'}</span></div>
        </div>
        <div className="bb-drawer-actions">
          <button type="button" className="bb-hw-icon" aria-label="Research notebook" title={notebookOpen ? 'Return to assistant' : 'Open research notebook'}
            aria-pressed={notebookOpen} aria-controls="bb-research-notebook" onClick={onToggleNotebook}><BookOpen size={16} aria-hidden="true" /></button>
          <button type="button" className="bb-hw-icon" aria-label={themeAction} title={themeAction} onClick={onToggleTheme}>{theme === 'night' ? <Sun size={16} /> : <Moon size={16} />}</button>
          <button type="button" className="bb-hw-icon" aria-label="Collapse assistant panel" title="Collapse assistant panel" onClick={onClose}><PanelRightClose size={18} /></button>
        </div>
      </header>
      {harknessEnabled && <HarknessDrawer open={open && provider === 'harkness'} obscured={notebookOpen} provider="harkness" activeProject={activeProject} theme={theme} draftRequest={draftRequest} />}
      {harknessEnabled && <HarknessDrawer open={open && provider === 'harkness-antigravity'} obscured={notebookOpen} provider="harkness-antigravity" activeProject={activeProject} theme={theme} />}
      <HarknessDrawer open={open && provider === 'antigravity'} obscured={notebookOpen} provider="antigravity" activeProject={activeProject} theme={theme} />
      {open && provider === 'conductor' && <ConductorWorkbench key={activeProject} activeProject={activeProject} obscured={notebookOpen} />}
      <NotebookWorkbench visible={open && notebookOpen} activeProject={activeProject} />
    </aside>
  </>
}
