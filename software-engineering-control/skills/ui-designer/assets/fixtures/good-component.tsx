import { useId, useState } from 'react'

export function SearchField({ label, value, onChange, onClear }) {
  const id = useId()
  return (
    <div className="flex min-w-0 items-center gap-2">
      <label htmlFor={id} className="text-body text-text">{label}</label>
      <input
        id={id}
        type="search"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="h-9 min-w-0 flex-1 rounded-sm border border-border bg-surface
                   px-3 text-body text-text
                   focus-visible:outline focus-visible:outline-2
                   focus-visible:outline-offset-2 focus-visible:outline-focus-ring"
      />
      <button
        type="button"
        onClick={onClear}
        aria-label="Clear search"
        className="grid h-9 w-9 place-items-center rounded-sm text-text-muted
                   transition-colors duration-fast select-none
                   hover:bg-surface-sunken hover:text-text
                   focus-visible:outline focus-visible:outline-2
                   focus-visible:outline-offset-2 focus-visible:outline-focus-ring
                   disabled:cursor-not-allowed disabled:bg-surface-sunken
                   disabled:text-text-subtle"
      >
        <svg width="16" height="16" aria-hidden="true" focusable="false">
          <use href="#icon-x" />
        </svg>
      </button>
    </div>
  )
}
