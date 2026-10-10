export interface Task {
  readonly id: string;
  readonly title: string;
  readonly state: string;
  readonly role: string;
  readonly retry_count: number;
  readonly file_scopes: readonly string[];
  readonly acceptance: readonly string[];
  readonly tests: readonly string[];
}
export interface Approval {
  readonly id: string;
  readonly action: string;
  readonly state: string;
  readonly expires_at: string;
  readonly scope: Readonly<Record<string, unknown>>;
}
export interface AuditEvent {
  readonly sequence: number;
  readonly action: string;
  readonly actor: string;
  readonly entity_type: string;
  readonly entity_id: string;
  readonly created_at: string;
}
export interface DashboardSnapshot {
  readonly schema_version: 1;
  readonly capabilities?: { readonly status: string; readonly entry_skills: number; readonly specialist_references: number; readonly roles: number; readonly release_requirements: number; readonly live_agents_activated: boolean };
  readonly project: { readonly name: string } | null;
  readonly run: { readonly id: string; readonly state: string; readonly feature: string; readonly execution_mode: string; readonly iteration: number } | null;
  readonly tasks: readonly Task[];
  readonly approvals: readonly Approval[];
  readonly risks: readonly Record<string, unknown>[];
  readonly decisions: readonly Record<string, unknown>[];
  readonly checkpoints: readonly Record<string, unknown>[];
  readonly audit: readonly AuditEvent[];
  readonly handoffs: readonly Record<string, unknown>[];
  readonly reviews: readonly Record<string, unknown>[];
  readonly tests: readonly Record<string, unknown>[];
  readonly budgets: Readonly<Record<string, number | null>>;
  readonly readiness: { readonly ready: boolean; readonly reason: string };
}
export type ConnectionState = "loading" | "connected" | "disconnected" | "error";
export interface DashboardState {
  readonly connection: ConnectionState;
  readonly snapshot: DashboardSnapshot | null;
  readonly selectedTaskId: string | null;
  readonly message: string | null;
  readonly error: string | null;
}
export type Action =
  | { readonly type: "loading" }
  | { readonly type: "loaded"; readonly snapshot: DashboardSnapshot }
  | { readonly type: "disconnected"; readonly reason: string }
  | { readonly type: "failed"; readonly message: string }
  | { readonly type: "select-task"; readonly taskId: string | null }
  | { readonly type: "notice"; readonly message: string | null };
