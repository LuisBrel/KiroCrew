import React, { useEffect, useRef } from 'react'
import { getSomaticThemeVars, useSomaticDark } from '../somaticTheme'
import { CloseIcon } from './SomaticIcons'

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
  const dark = useSomaticDark()
  const backdropRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    if (!open || typeof document === 'undefined') return
    const prevOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'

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

    syncViewportBox()
    window.addEventListener('resize', syncViewportBox)
    window.addEventListener('scroll', syncViewportBox, true)
    window.visualViewport?.addEventListener('resize', syncViewportBox)
    window.visualViewport?.addEventListener('scroll', syncViewportBox)

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => {
      document.body.style.overflow = prevOverflow
      window.removeEventListener('resize', syncViewportBox)
      window.removeEventListener('scroll', syncViewportBox, true)
      window.visualViewport?.removeEventListener('resize', syncViewportBox)
      window.visualViewport?.removeEventListener('scroll', syncViewportBox)
      window.removeEventListener('keydown', onKeyDown)
    }
  }, [open, onClose])

  if (!open) return null

  return (
    <div
      ref={backdropRef}
      className="somatic-portal-root somatic-modal-backdrop"
      style={getSomaticThemeVars(dark)}
      onClick={onClose}
      role="dialog"
      aria-modal="true"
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
            <h3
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
