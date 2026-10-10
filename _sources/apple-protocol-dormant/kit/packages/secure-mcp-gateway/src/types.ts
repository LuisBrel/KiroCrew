export type TrustLabel =
  | "TRUSTED_SYSTEM_POLICY"
  | "TRUSTED_REPOSITORY_POLICY"
  | "TRUSTED_USER_INSTRUCTION"
  | "UNTRUSTED_EXTERNAL_CONTENT"
  | "UNTRUSTED_TOOL_METADATA";

export interface ProvenancedContent {
  readonly content: string;
  readonly trust: TrustLabel;
  readonly provenance: string;
  readonly observedAt: string;
}

export interface AgentPolicy {
  readonly allow?: readonly string[];
  readonly deny?: readonly string[];
  readonly approvalRequired?: readonly string[];
  readonly ownedPaths?: readonly string[];
  readonly networkDomains?: readonly string[];
  readonly rateLimitPerMinute?: number;
  readonly timeoutMilliseconds?: number;
  readonly outputBytes?: number;
}

export interface GatewayPolicy {
  readonly workspace: string;
  readonly agents: Readonly<Record<string, AgentPolicy>>;
  readonly secrets: readonly string[];
}

export interface Session {
  readonly id: string;
  readonly tokenHash: string;
  readonly agentId: string;
  readonly expiresAt: number;
  revoked: boolean;
}

export interface Approval {
  readonly id: string;
  readonly agentId: string;
  readonly tool: string;
  readonly resource: string;
  readonly expiresAt: number;
  consumed: boolean;
}

export interface ToolContext {
  readonly agentId: string;
  readonly workspace: string;
  readonly signal: AbortSignal;
}

export interface ToolDeclaration<Input, Output> {
  readonly name: string;
  readonly description: ProvenancedContent;
  readonly validateInput: (value: unknown) => Input;
  readonly execute: (input: Input, context: ToolContext) => Promise<Output>;
}

export interface Invocation {
  readonly requestId: string;
  readonly sessionToken: string;
  readonly tool: string;
  readonly input: unknown;
  readonly approvalId?: string;
}

export interface InvocationResult {
  readonly requestId: string;
  readonly status: "ok" | "denied" | "error";
  readonly output?: unknown;
  readonly error?: { readonly code: string; readonly message: string };
  readonly auditId: string;
}

export interface AuditEvent {
  readonly id: string;
  readonly timestamp: string;
  readonly requestId: string;
  readonly agentId: string;
  readonly tool: string;
  readonly status: string;
  readonly inputHash: string;
  readonly outputBytes: number;
  readonly rule?: string;
}
