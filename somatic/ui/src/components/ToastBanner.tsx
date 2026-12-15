import { CheckIcon } from './SomaticIcons'

export interface ToastNotice {
  id: number
  title: string
  detail?: string
  tone: 'sage' | 'amber' | 'rust'
  undo?: { label: string; endpoint: string; payload: Record<string, unknown> }
}

interface Props {
  notice: ToastNotice | null
  onUndo: (action: NonNullable<ToastNotice['undo']>) => void
  onDismiss: () => void
}

export default function ToastBanner({ notice, onUndo, onDismiss }: Props) {
  if (!notice) return null
  return (
    <div
      role="status"
      aria-live="polite"
      className={`somatic-toast somatic-toast-${notice.tone}`}
    >
      <div className="somatic-toast-copy">
        <div className="somatic-toast-title">
          <CheckIcon size={15} />
          <span>{notice.title}</span>
        </div>
        {notice.detail && <div className="somatic-toast-detail">{notice.detail}</div>}
      </div>
      <div className="somatic-toast-actions">
        {notice.undo && (
          <button
            type="button"
            className="somatic-toast-btn"
            onClick={() => onUndo(notice.undo!)}
          >
            {notice.undo.label}
          </button>
        )}
        <button
          type="button"
          className="somatic-toast-btn"
          aria-label="Dismiss notification"
          onClick={onDismiss}
        >
          Dismiss
        </button>
      </div>
    </div>
  )
}
