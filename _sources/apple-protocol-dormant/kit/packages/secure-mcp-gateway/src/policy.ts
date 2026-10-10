import type { AgentPolicy, GatewayPolicy } from "./types.js";
import { GatewayError, safeWorkspacePath } from "./security.js";

function matches(pattern: string, tool: string): boolean {
  return pattern === tool || (pattern.endsWith(".*") && tool.startsWith(pattern.slice(0, -1)));
}

export function resolveAgentPolicy(policy: GatewayPolicy, agentId: string): AgentPolicy {
  const agent = policy.agents[agentId];
  if (!agent) throw new GatewayError("AGENT_UNKNOWN", "Agent identity is not configured");
  return agent;
}

export function authorizeTool(agent: AgentPolicy, tool: string): "allow" | "approval" {
  if ((agent.deny ?? []).some((pattern) => matches(pattern, tool))) {
    throw new GatewayError("TOOL_DENIED", "Tool is explicitly denied");
  }
  if ((agent.approvalRequired ?? []).some((pattern) => matches(pattern, tool))) return "approval";
  if (!(agent.allow ?? []).some((pattern) => matches(pattern, tool))) {
    throw new GatewayError("TOOL_NOT_ALLOWED", "Tool is not allowlisted");
  }
  return "allow";
}

export function authorizeOwnedPath(workspace: string, agent: AgentPolicy, relativePath: string, mustExist = true): string {
  const candidate = safeWorkspacePath(workspace, relativePath, mustExist);
  const patterns = agent.ownedPaths ?? [];
  const normalized = relativePath.replaceAll("\\", "/");
  const allowed = patterns.some((pattern) => {
    const prefix = pattern.replace(/\/\*\*$/, "").replace(/\/$/, "");
    return pattern.endsWith("/**") ? normalized.startsWith(`${prefix}/`) : normalized === pattern;
  });
  if (!allowed) throw new GatewayError("OWNED_PATH_REQUIRED", "Agent does not own the requested path");
  return candidate;
}
