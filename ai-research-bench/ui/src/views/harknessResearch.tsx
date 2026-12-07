import { useAppApi } from '@kirocrew/app-sdk'
import { useEffect, useRef, useState } from 'react'
import { API } from '../api'

export const DESK = API + '/research/harkness'
export type ExpertLayer = { layer: number; expert_count: number; top_k: number }
export type Target = { id: string; label: string; kind: string; available: boolean; model_type?: string; unavailable_reason?: string
  native_loss_supported?: boolean
  experts?: { explanation?: string; status: string; mask_supported: boolean; layers: ExpertLayer[]; comparison_source_revision?: string } }
export type Suite = { id: string; label: string; min_cases?: number; max_cases: number; case_step?: number; fixed_case_count?: boolean
  native_loss?: boolean; study?: {baseline_policy: string; candidate_policy: string}; available?: boolean; description?: string }
export type Catalog = { studio_url?: string; models: Target[]; suites: Suite[]; output_token_budget?: {choices: number[]; default: number; suite_ids: string[]} }

export function useResearch<T>(path: string, revision = 0): {data?: T; error?: string} {
  const api = useAppApi()
  const ref = useRef(api)
  ref.current = api
  const [result, set] = useState<{ path: string; data?: T; error?: string }>({path: ''})
  useEffect(() => {
    let current = true
    if (path) {
      ref.current.get<T>(DESK + '/' + path).then(data => {
        if (current) set({path, data})
      }, error => { if (current) set({path, error: error instanceof Error ? error.message : String(error)}) })
    }
    return () => { current = false }
  }, [path, revision])
  return path && result.path === path ? result : {}
}
export function Feedback({error, loading}: {error?: string; loading?: boolean}) {
  if (error) return <p className="bb-warning" role="alert">{error}</p>
  return loading ? <p className="bb-muted" role="status">Reading Harkness Studio…</p> : null
}
export function StudioLink({url, anchor, children}: {url?: string; anchor: string; children: string}) {
  if (!url || !['localhost','127.0.0.1','[::1]'].includes(window.location.hostname)) return null
  return <a className="bb-research-button" href={url + '#' + anchor} target="_blank" rel="noopener noreferrer">{children} ↗</a>
}
