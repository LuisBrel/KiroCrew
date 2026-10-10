import { appendFileSync, mkdirSync } from "node:fs";
import { dirname } from "node:path";
import { randomBytes } from "node:crypto";
import type { Approval, AuditEvent, GatewayPolicy, Invocation, InvocationResult, Session, ToolDeclaration } from "./types.js";
import { authorizeTool, resolveAgentPolicy } from "./policy.js";
import { constantTimeHashMatch, encodedBytes, GatewayError, hashText, redact } from "./security.js";

export class SecureGateway {
  readonly #sessions = new Map<string, Session>();
  readonly #approvals = new Map<string, Approval>();
  readonly #tools = new Map<string, ToolDeclaration<any, any>>();
  readonly #rate = new Map<string, number[]>();

  public constructor(private readonly policy: GatewayPolicy, private readonly auditPath: string) {
    mkdirSync(dirname(auditPath), { recursive: true, mode: 0o700 });
  }

  public register<Input, Output>(tool: ToolDeclaration<Input, Output>): void {
    if (this.#tools.has(tool.name) || !/^[a-z][a-z0-9_.-]{2,80}$/.test(tool.name)) {
      throw new GatewayError("TOOL_REGISTRATION_INVALID", "Tool name is invalid or duplicated");
    }
    if (tool.description.trust === "UNTRUSTED_TOOL_METADATA") {
      throw new GatewayError("TOOL_METADATA_UNTRUSTED", "Untrusted metadata cannot register a tool");
    }
    this.#tools.set(tool.name, tool as ToolDeclaration<any, any>);
  }

  public issueSession(agentId: string, ttlMilliseconds = 900_000): { session: Session; token: string } {
    resolveAgentPolicy(this.policy, agentId);
    const token = randomBytes(32).toString("hex");
    const session: Session = { id: randomBytes(12).toString("hex"), tokenHash: hashText(token), agentId, expiresAt: Date.now() + ttlMilliseconds, revoked: false };
    this.#sessions.set(session.id, session);
    return { session, token: `${session.id}.${token}` };
  }

  public revokeSession(id: string): void {
    const session = this.#sessions.get(id);
    if (session) session.revoked = true;
  }

  public issueApproval(agentId: string, tool: string, resource: string, ttlMilliseconds = 300_000): Approval {
    const approval: Approval = { id: randomBytes(12).toString("hex"), agentId, tool, resource, expiresAt: Date.now() + ttlMilliseconds, consumed: false };
    this.#approvals.set(approval.id, approval);
    return approval;
  }

  async invoke(invocation: Invocation): Promise<InvocationResult> {
    let agentId = "unknown";
    let outputBytes = 0;
    let status = "error";
    let rule: string | undefined;
    try {
      // 1. Protocol/schema validation.
      if (!invocation || typeof invocation.requestId !== "string" || !invocation.requestId || typeof invocation.tool !== "string" || !invocation.tool || typeof invocation.sessionToken !== "string" || invocation.sessionToken.length > 1024 || encodedBytes(invocation.input) > 512_000) throw new GatewayError("SCHEMA_INVALID", "Invocation fields are invalid");
      // 2. Agent/session authentication.
      const [sessionId, secret] = invocation.sessionToken.split(".", 2);
      const session = sessionId ? this.#sessions.get(sessionId) : undefined;
      if (!session || !secret || session.revoked || session.expiresAt <= Date.now() || !constantTimeHashMatch(secret, session.tokenHash)) throw new GatewayError("SESSION_INVALID", "Session is invalid, expired, or revoked");
      agentId = session.agentId;
      // 3. Tool registration trust check.
      const tool = this.#tools.get(invocation.tool);
      if (!tool) throw new GatewayError("TOOL_UNKNOWN", "Tool is not registered");
      if (tool.description.trust !== "TRUSTED_SYSTEM_POLICY" && tool.description.trust !== "TRUSTED_REPOSITORY_POLICY") throw new GatewayError("TOOL_TRUST_INVALID", "Tool registration lacks a trusted provenance label");
      // 4. Permission resolution.
      const agent = resolveAgentPolicy(this.policy, agentId);
      const authorization = authorizeTool(agent, invocation.tool);
      // 5-6. Resource resolution and canonicalization occur in each typed tool adapter.
      // 8. Rate limit.
      this.#enforceRate(agentId, agent.rateLimitPerMinute ?? 60);
      // 9. Input sanitization and schema validation.
      const input = tool.validateInput(invocation.input);
      if (authorization === "approval") this.#consumeApproval(invocation.approvalId, agentId, invocation.tool, JSON.stringify(invocation.input));
      // Refuse to execute a side effect when its audit intent cannot be written.
      this.#audit(invocation, agentId, "started", 0);
      // 10. Bounded execution with cancellation and timeout.
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), agent.timeoutMilliseconds ?? 10_000);
      let rawOutput: unknown;
      try {
        rawOutput = await Promise.race([
          tool.execute(input, { agentId, workspace: this.policy.workspace, signal: controller.signal }),
          new Promise<never>((_, reject) => controller.signal.addEventListener("abort", () => reject(new GatewayError("TOOL_TIMEOUT", "Tool exceeded its timeout")), { once: true })),
        ]);
      } finally { clearTimeout(timeout); }
      // 11. Output-size enforcement.
      outputBytes = encodedBytes(rawOutput);
      if (outputBytes > (agent.outputBytes ?? 256_000)) throw new GatewayError("OUTPUT_LIMIT", "Tool output exceeds the configured byte limit");
      // 12. Secret and sensitive-data redaction.
      const output = redact(rawOutput, this.policy.secrets);
      // 13. Structured result creation.
      status = "ok";
      const auditId = this.#audit(invocation, agentId, status, outputBytes);
      return { requestId: invocation.requestId, status: "ok", output, auditId };
    } catch (error) {
      const gatewayError = error instanceof GatewayError ? error : new GatewayError("TOOL_ERROR", error instanceof Error ? error.message : "Unknown tool error");
      rule = gatewayError.code;
      status = gatewayError.code.includes("DENIED") || gatewayError.code.includes("ALLOWED") || gatewayError.code.includes("APPROVAL") ? "denied" : "error";
      const auditId = this.#audit(invocation, agentId, status, outputBytes, rule);
      return { requestId: invocation?.requestId ?? "invalid", status: status as "denied" | "error", error: { code: gatewayError.code, message: String(redact(gatewayError.message, this.policy.secrets)) }, auditId };
    }
  }

  #consumeApproval(id: string | undefined, agentId: string, tool: string, resource: string): void {
    const approval = id ? this.#approvals.get(id) : undefined;
    if (!approval || approval.consumed || approval.expiresAt <= Date.now()) throw new GatewayError("APPROVAL_REQUIRED", "A valid single-use approval is required");
    if (approval.agentId !== agentId || approval.tool !== tool || approval.resource !== resource) throw new GatewayError("APPROVAL_SCOPE_MISMATCH", "Approval scope does not match invocation");
    approval.consumed = true;
  }

  #enforceRate(agentId: string, limit: number): void {
    const now = Date.now();
    const window = (this.#rate.get(agentId) ?? []).filter((timestamp) => timestamp > now - 60_000);
    if (window.length >= limit) throw new GatewayError("RATE_LIMIT", "Per-agent rate limit exceeded");
    window.push(now);
    this.#rate.set(agentId, window);
  }

  #audit(invocation: Invocation, agentId: string, status: string, outputBytes: number, rule?: string): string {
    const event: AuditEvent = {
      id: randomBytes(12).toString("hex"), timestamp: new Date().toISOString(), requestId: invocation?.requestId ?? "invalid",
      agentId, tool: invocation?.tool ?? "invalid", status, inputHash: hashText(JSON.stringify(invocation?.input ?? null)), outputBytes,
      ...(rule === undefined ? {} : { rule }),
    };
    // Append-oriented local journal; not immutable against the filesystem owner.
    appendFileSync(this.auditPath, `${JSON.stringify(event)}\n`, { encoding: "utf8", mode: 0o600 });
    return event.id;
  }
}
