import React, { useEffect, useId, useRef } from 'react'
import { getSomaticThemeVars, useSomaticDark } from '../somaticTheme'
import { CloseIcon } from './SomaticIcons'

const openModals: HTMLDivElement[] = []
let previousBodyOverflow = ''

interface SomaticModalProps {
  open: boolean
  onClose: () => void
  title: React.ReactNode
  eyebrow?: string
  maxWidth?: number
  footer?: React.ReactNode
  children: React.ReactNode
}

export default function SomaticModal({
  open,
  onClose,
  title,
  eyebrow,
  maxWidth = 440,
  footer,
  children,
}: SomaticModalProps) {
  const titleId = useId()
  const dark = useSomaticDark()
  const onCloseRef = useRef(onClose)
  useEffect(() => { onCloseRef.current = onClose }, [onClose])
  const backdropRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    const backdrop = backdropRef.current
    if (!open || !backdrop) return
    if (openModals.length === 0) previousBodyOverflow = document.body.style.overflow
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null
    openModals.push(backdrop)
    backdrop.focus({ preventScroll: true })
    document.body.style.overflow = 'hidden'
    let frame: number | null = null

    const syncViewportBox = () => {
      const el = backdropRef.current
      if (!el || typeof window === 'undefined') return
      el.style.top = '0px'
      el.style.left = '0px'
      const vv = window.visualViewport
      const vw = vv ? vv.width : window.innerWidth
      const vh = vv ? vv.height : window.innerHeight
      const vTop = vv ? vv.offsetTop : 0
      const vLeft = vv ? vv.offsetLeft : 0
      const rect = el.getBoundingClientRect()
      if (Math.abs(rect.top - vTop) > 1 || Math.abs(rect.left - vLeft) > 1) {
        el.style.top = `${vTop - rect.top}px`
        el.style.left = `${vLeft - rect.left}px`
      }
      el.style.width = `${vw}px`
      el.style.height = `${vh}px`
    }

    const scheduleSync = (event: Event) => {
      if (event.type === 'scroll' && event.target instanceof Node && backdropRef.current?.contains(event.target)) return
      if (frame !== null) return
      frame = requestAnimationFrame(() => {
        frame = null
        syncViewportBox()
      })
    }

    syncViewportBox()
    window.addEventListener('resize', scheduleSync)
    window.addEventListener('scroll', scheduleSync, true)
    window.visualViewport?.addEventListener('resize', scheduleSync)
    window.visualViewport?.addEventListener('scroll', scheduleSync)

    const onKeyDown = (e: KeyboardEvent) => {
      if (openModals.at(-1) !== backdrop) return
      if (e.key === 'Tab') {
        const elements = [...backdrop.querySelectorAll<HTMLElement>('button:enabled, input:enabled, select:enabled, textarea:enabled, [tabindex="0"]')]
          .filter(el => el.closest('[role="dialog"]') === backdrop && el.getClientRects().length > 0)
        const first = elements[0], last = elements.at(-1)
        if (e.shiftKey && (document.activeElement === first || document.activeElement === backdrop)) {
          e.preventDefault(); last?.focus()
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault(); first?.focus()
        }
      }
      if (e.key === 'Escape') {
        e.stopImmediatePropagation()
        onCloseRef.current()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => {
      if (frame !== null) cancelAnimationFrame(frame)
      const index = openModals.indexOf(backdrop)
      if (index >= 0) openModals.splice(index, 1)
      if (opener?.isConnected) opener.focus({ preventScroll: true })
      if (openModals.length === 0) document.body.style.overflow = previousBodyOverflow
      window.removeEventListener('resize', scheduleSync)
      window.removeEventListener('scroll', scheduleSync, true)
      window.visualViewport?.removeEventListener('resize', scheduleSync)
      window.visualViewport?.removeEventListener('scroll', scheduleSync)
      window.removeEventListener('keydown', onKeyDown)
    }
  }, [open])

  if (!open) return null

  return (
    <div
      ref={backdropRef}
      className="somatic-portal-root somatic-modal-backdrop"
      style={getSomaticThemeVars(dark)}
      onClick={onClose}
      role="dialog"
      aria-modal="true" aria-labelledby={titleId} tabIndex={-1}
    >
      <div
        className="somatic-modal-sheet"
        style={{ maxWidth }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="somatic-modal-header">
          <div style={{ minWidth: 0, flex: 1 }}>
            {eyebrow && (
              <div
                className="somatic-mono"
                style={{
                  fontSize: 10,
                  textTransform: 'uppercase',
                  letterSpacing: '0.06em',
                  color: 'var(--s-sage)',
                  fontWeight: 700,
                }}
              >
                {eyebrow}
              </div>
            )}
            <h3 id={titleId}
              className="somatic-serif"
              style={{ fontSize: 18, fontWeight: 600, margin: eyebrow ? '2px 0 0' : 0, lineHeight: 1.25 }}
            >
              {title}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="somatic-icon-btn"
          >
            <CloseIcon size={16} />
          </button>
        </div>

        <div className="somatic-modal-body">{children}</div>

        {footer && <div className="somatic-modal-footer">{footer}</div>}
      </div>
    </div>
  )
}
