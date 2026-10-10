import { openSync, closeSync, readSync, fstatSync, fsyncSync, writeFileSync, renameSync, unlinkSync, opendirSync, constants } from "node:fs";
import { randomBytes } from "node:crypto";
import type { AgentPolicy, GatewayPolicy, ToolDeclaration } from "./types.js";
import { authorizeOwnedPath, resolveAgentPolicy } from "./policy.js";
import { GatewayError, safeWorkspacePath } from "./security.js";

function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== "object" || Array.isArray(value)) throw new GatewayError("SCHEMA_INVALID", "Input must be an object");
  return value as Record<string, unknown>;
}

function stringField(value: unknown, field: string, maximum = 4096): string {
  const result = object(value)[field];
  if (typeof result !== "string" || !result || result.length > maximum) throw new GatewayError("SCHEMA_INVALID", `${field} must be a non-empty bounded string`);
  return result;
}

function trusted(description: string) {
  return { content: description, trust: "TRUSTED_REPOSITORY_POLICY" as const, provenance: "packages/secure-mcp-gateway/src/tools.ts", observedAt: "2026-07-30" };
}

export function safeTools(policy: GatewayPolicy): readonly ToolDeclaration<any, any>[] {
  const readFile: ToolDeclaration<{ path: string }, { path: string; content: string }> = {
    name: "filesystem.read_workspace", description: trusted("Read one bounded UTF-8 file inside the workspace."),
    validateInput: (value) => ({ path: stringField(value, "path") }),
    execute: async (input, context) => {
      const path = safeWorkspacePath(context.workspace, input.path);
      const fd = openSync(path, constants.O_RDONLY | constants.O_NOFOLLOW);
      try {
        const stat = fstatSync(fd);
        if (!stat.isFile() || stat.size > 256_000) throw new GatewayError("INPUT_LIMIT", "Only bounded regular files may be read");
        const bytes = new Uint8Array(256_001);
        let total = 0;
        while (total < bytes.length) {
          const count = readSync(fd, bytes, total, bytes.length - total, null);
          if (count === 0) break;
          total += count;
        }
        if (total > 256_000) throw new GatewayError("INPUT_LIMIT", "File grew beyond the read limit");
        return { path: input.path, content: new TextDecoder("utf-8", { fatal: true }).decode(bytes.slice(0, total)) };
      } finally { closeSync(fd); }
    },
  };
  const list: ToolDeclaration<{ path: string }, { entries: string[] }> = {
    name: "filesystem.list_workspace", description: trusted("List one workspace directory without following symlinks."),
    validateInput: (value) => ({ path: stringField(value, "path") }),
    execute: async (input, context) => {
      const path = safeWorkspacePath(context.workspace, input.path);
      const directory = opendirSync(path);
      const entries: string[] = [];
      try {
        for (let i = 0; i < 1000; i++) {
          const entry = directory.readSync();
          if (!entry) break;
          entries.push(`${entry.isDirectory() ? "directory" : entry.isSymbolicLink() ? "symlink" : "file"}:${entry.name}`);
        }
      } finally { directory.closeSync(); }
      return { entries };
    },
  };
  const writeOwned: ToolDeclaration<{ path: string; content: string }, { path: string; bytes: number }> = {
    name: "filesystem.write_owned_paths", description: trusted("Atomically replace one file under an explicitly owned path."),
    validateInput: (value) => ({ path: stringField(value, "path"), content: stringField(value, "content", 256_000) }),
    execute: async (input, context) => {
      const agent: AgentPolicy = resolveAgentPolicy(policy, context.agentId);
      const destination = authorizeOwnedPath(context.workspace, agent, input.path, false);
      if (context.signal.aborted) throw new GatewayError("TOOL_CANCELED", "Write canceled before execution");
      if (new TextEncoder().encode(input.content).byteLength > 256_000) throw new GatewayError("INPUT_LIMIT", "Content exceeds byte limit");
      const temporary = `${destination}.${randomBytes(12).toString("hex")}.gateway-tmp`;
      const descriptor = openSync(temporary, constants.O_WRONLY | constants.O_CREAT | constants.O_EXCL | constants.O_NOFOLLOW, 0o600);
      try {
        try { writeFileSync(descriptor, input.content, { encoding: "utf8" }); fsyncSync(descriptor); }
        finally { closeSync(descriptor); }
        authorizeOwnedPath(context.workspace, agent, input.path, false);
        if (context.signal.aborted) throw new GatewayError("TOOL_CANCELED", "Write canceled before replacement");
        renameSync(temporary, destination);
      } finally {
        try { unlinkSync(temporary); } catch (error) { if ((error as { code?: string }).code !== "ENOENT") throw error; }
      }
      return { path: input.path, bytes: new TextEncoder().encode(input.content).byteLength };
    },
  };
  const status: ToolDeclaration<Record<string, never>, { status: string }> = {
    name: "control_plane.read_status", description: trusted("Read a non-secret local control-plane status summary."),
    validateInput: (value) => { if (Object.keys(object(value)).length) throw new GatewayError("SCHEMA_INVALID", "Status takes no fields"); return {}; },
    execute: async () => ({ status: "adapter_not_configured_use_control_plane_api" }),
  };
  return [readFile, list, writeOwned, status];
}
