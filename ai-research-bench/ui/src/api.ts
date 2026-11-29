export const API = '/apps/ai-research-bench/api'

export type Json = Record<string, any>
export type StorageMode = 'bf16_residual' | 'bf16_lowrank_residual' | 'baked_bf16' | 'requant_4bit'

export interface SteeringResult extends Json {
  bf16_drift_pct?: number | null
  signal_survival_cos?: number | null
  adapter_overhead_kb?: number | null
  compression_ratio?: number | null
}

export interface WorkerState {
  state: 'online' | 'offline'
  port: number
  host: string
  pid: number | null
  mlx_python: string | null
  mlx_python_exists: boolean
}

export interface ProjectSummary {
  id: string
  name: string
  base_architecture: string
  parameters: string
  scorecards_count: number
}

export interface GenerationRow {
  generation: string | number
  target_suite: string
  winning_candidate: string
  winning_cohort: string
  baseline_score: number | null
  champion_score: number | null
  promoted: boolean
}

export interface OverviewPayload {
  ok: boolean
  engine_exists: boolean
  engine_root: string
  config_source: string
  active_project: string
  projects: ProjectSummary[]
  project: ProjectSummary | Json
  generations: GenerationRow[]
  runs_count: number
  recent_runs: Json[]
  worker: WorkerState
  live_swarm: {
    telemetry_available: boolean
    is_running: boolean
    status: string
    current_generation: number | null
    total_generations: number | null
    active_suite: string | null
    current_step_name: string | null
    progress_percent: number | null
    current_sample_idx: number | null
    total_samples_in_batch: number | null
    tokens_processed: number | null
    tokens_per_second: number | null
    current_elo: number | null
    champions_crowned_count: number | null
    m4_max_watts: number | null
    peak_memory_mb: number | null
    formatted_eta: string | null
  }
  logs: string[]
}

export function fmtNum(val: number | null | undefined, digits = 1): string {
  if (val == null || Number.isNaN(Number(val))) return 'unknown'
  return Number(val).toFixed(digits)
}

export function fmtPct(val: number | null | undefined, digits = 1): string {
  if (val == null || Number.isNaN(Number(val))) return 'unknown'
  const n = Number(val)
  const scaled = n <= 1.0 && n >= 0 ? n * 100 : n
  return `${scaled.toFixed(digits)}%`
}

export function fmtBytes(bytes: number | null | undefined): string {
  if (bytes == null || Number.isNaN(Number(bytes))) return 'unknown'
  const b = Number(bytes)
  if (b >= 1_000_000_000) return `${(b / 1_000_000_000).toFixed(2)} GB`
  if (b >= 1_000_000) return `${(b / 1_000_000).toFixed(1)} MB`
  if (b >= 1_000) return `${(b / 1_000).toFixed(1)} KB`
  return `${b} B`
}

export type Availability = 'online' | 'offline' | 'port_conflict' | 'unknown'
export interface FusionStatus {
  metal_lease: Json | null
  lease_status: string
  services: Record<string, { status: Availability; host: string; port: number }>
  local_models?: {
    status: Availability
    resident_routes: Array<{ id: string; owner?: string; port?: number; state?: string; active_requests?: number; size_bytes?: number | null; size_gb?: number | null; ttl?: number | null }>
    total_resident_bytes?: number
    total_resident_gb?: number | null
    capacity?: Record<string, any> | null
  }
}
export interface UnloadIdleResult { ok: boolean; unloaded: string[]; skipped_busy: string[]; errors: Array<Record<string, any>> }
export interface FusionAdapters {
  active: unknown
  manifest: unknown
  staging: string[] | null
  quarantine: string[] | null
  serving_candidate?: {
    adapter_name?: string
    base_model?: string
    sha256?: string
    receipt_id?: string
    omlx_cli_hint?: string
  } | null
}
export interface FusionReceipt extends Json { track?: string; git_sha?: string; occamy_verdict?: string; mcnemar_verdict?: string; n?: number }
export interface FusionReceipts { status: string; total: number; limit: number; offset: number; receipts: FusionReceipt[] }
export interface VaultItem { id: string; source: string; rel_path: string; title: string; type: string; visibility: 'Internal Only' | 'Public-Safe'; size_bytes: number }
export interface FusionVault { items: VaultItem[]; total: number }
export interface FusionDocument extends VaultItem { content: string | null; truncated: boolean; redacted?: boolean; redacted_preview?: boolean }
export interface HarnessStorage { entries: Array<{ name: string; status: string; entry_count: number | null; size_bytes: number | null }> }
export interface PreflightRequest { model_id?: string; model_path?: string }
export interface PreflightResult extends Json { ok?: boolean; status?: string; estimated_metal_gb?: number; headroom_gb?: number }
export interface LeaseReleaseResult { ok: boolean; released: boolean; status: string }
