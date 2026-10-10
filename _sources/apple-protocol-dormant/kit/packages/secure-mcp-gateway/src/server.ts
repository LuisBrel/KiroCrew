import { existsSync, lstatSync, mkdirSync, writeFileSync, unlinkSync } from "node:fs";
import { resolve } from "node:path";
import { SecureGateway } from "./gateway.js";
import { safeTools } from "./tools.js";
import type { GatewayPolicy, Invocation } from "./types.js";

const workspace = process.argv[2] ?? ".";
const policy: GatewayPolicy = {
  workspace,
  secrets: [],
  agents: {
    "ios-implementer": {
      allow: ["filesystem.read_workspace", "filesystem.list_workspace", "filesystem.write_owned_paths", "control_plane.read_status"],
      deny: ["production.deploy", "secrets.read", "app_store.submit", "database.production_write"],
      ownedPaths: ["apps/golden-reference-product/**", "packages/AppleProductCore/**"],
      rateLimitPerMinute: 60, timeoutMilliseconds: 10_000, outputBytes: 256_000,
    },
    "release-manager": {
      allow: ["filesystem.read_workspace", "filesystem.list_workspace", "control_plane.read_status"],
      approvalRequired: ["app_store.submit", "production.deploy"], ownedPaths: [],
    },
  },
};
const stateDirectory = resolve(workspace, ".apple-agents");
if (existsSync(stateDirectory) && lstatSync(stateDirectory).isSymbolicLink()) throw new Error("Runtime directory may not be a symlink");
mkdirSync(stateDirectory, { recursive: true, mode: 0o700 });
const auditPath = resolve(stateDirectory, "mcp-audit.jsonl");
if (existsSync(auditPath) && lstatSync(auditPath).isSymbolicLink()) throw new Error("Audit path may not be a symlink");
const gateway = new SecureGateway(policy, auditPath);
for (const tool of safeTools(policy)) gateway.register(tool);
const issued = gateway.issueSession("ios-implementer");
const sessionFile = resolve(stateDirectory, `mcp-session-${issued.session.id}.json`);
writeFileSync(sessionFile, JSON.stringify({ token: issued.token, expires_at: issued.session.expiresAt }), { encoding: "utf8", mode: 0o600, flag: "wx" });
process.stderr.write(`Development JSON-RPC harness, not a full MCP server. Private session file: ${sessionFile}\n`);
process.stdin.on("end", () => { try { unlinkSync(sessionFile); } catch { /* A trusted host may have removed its session file. */ } });

let buffer = "";
let inFlight = false;
process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => {
  buffer += chunk;
  if (new TextEncoder().encode(buffer).byteLength > 512_000) { buffer = ""; process.stderr.write("INPUT_LIMIT: oversized transport frame rejected\n"); return; }
  let newline: number;
  while ((newline = buffer.indexOf("\n")) >= 0) {
    const line = buffer.slice(0, newline).trim();
    buffer = buffer.slice(newline + 1);
    if (!line) continue;
    if (inFlight) { process.stdout.write(JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32000, message: "BUSY: one request at a time" } }) + "\n"); continue; }
    inFlight = true;
    void handle(line).finally(() => { inFlight = false; });
  }
});

async function handle(line: string): Promise<void> {
  try {
    const request = JSON.parse(line) as { id: string; method: string; params: Invocation };
    if (request.method !== "tools/call") throw new Error("Only tools/call is supported by the portable stdio transport");
    const result = await gateway.invoke(request.params);
    process.stdout.write(`${JSON.stringify({ jsonrpc: "2.0", id: request.id, result })}\n`);
  } catch (error) {
    process.stdout.write(`${JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32600, message: error instanceof Error ? error.message : "Invalid request" } })}\n`);
  }
}
