import type { DashboardSnapshot } from "./types.js";
export interface ApiConfiguration { readonly baseUrl: string; readonly token: string; }
export class ApiError extends Error {
  constructor(public readonly status: number, message: string) { super(message); }
}
const mutationPaths = new Set(["/v1/run/pause", "/v1/run/resume", "/v1/run/advance", "/v1/approvals/approve", "/v1/approvals/reject"]);
async function request<T>(configuration: ApiConfiguration, path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${configuration.baseUrl}${path}`, {
    ...init, cache: "no-store", redirect: "error", credentials: "omit",
    headers: { "Authorization": `Bearer ${configuration.token}`, "Content-Type": "application/json" },
    signal: init.signal ?? AbortSignal.timeout(15000),
  });
  if (!response.ok) {
    let message = response.status === 401 ? "The local token was rejected. Disconnect and enter a current token." : `Request failed (${response.status}).`;
    try {
      const body = await response.json() as { detail?: { message?: string; code?: string } };
      message = body.detail?.message ?? body.detail?.code ?? message;
    } catch { /* A proxy/HTML error is not trusted UI content. */ }
    throw new ApiError(response.status, message);
  }
  return await response.json() as T;
}
export async function loadSnapshot(configuration: ApiConfiguration, signal?: AbortSignal): Promise<DashboardSnapshot> {
  const value = await request<DashboardSnapshot>(configuration, "/v1/snapshot", signal ? { signal } : {});
  if (value.schema_version !== 1 || !Array.isArray(value.tasks) || !Array.isArray(value.approvals) || !Array.isArray(value.audit) || !value.readiness || !value.budgets) {
    throw new ApiError(502, "Unsupported control-plane snapshot. No changes are allowed.");
  }
  for (const task of value.tasks) {
    if (!Array.isArray(task.file_scopes) || !Array.isArray(task.acceptance) || !Array.isArray(task.tests) || !Number.isInteger(task.retry_count)) throw new ApiError(502, "Invalid task evidence contract.");
  }
  return value;
}
export async function confirmedMutation(configuration: ApiConfiguration, path: string, confirmed: boolean, extra: Readonly<Record<string, unknown>> = {}): Promise<Record<string, unknown>> {
  if (!confirmed || !mutationPaths.has(path) || typeof extra.run_id !== "string" || !extra.run_id) throw new ApiError(400, "A confirmed, run-bound operation is required.");
  return request(configuration, path, { method: "POST", body: JSON.stringify({ ...extra, confirmed: true, dry_run: false }) });
}
