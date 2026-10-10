import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, readFileSync, readdirSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { SecureGateway } from "../dist/gateway.js";
import { authorizeTool, authorizeOwnedPath } from "../dist/policy.js";
import { redact, safeWorkspacePath, validateNetworkUrl } from "../dist/security.js";
import { safeTools } from "../dist/tools.js";

function setup(rateLimitPerMinute = 60) {
  const workspace = mkdtempSync(join(tmpdir(), "mcp-gateway-"));
  mkdirSync(join(workspace, "owned"));
  writeFileSync(join(workspace, "owned", "file.txt"), "visible secret-value");
  const policy = { workspace, secrets: ["secret-value"], agents: { agent: { allow: ["filesystem.*", "control_plane.read_status"], deny: ["filesystem.forbidden"], ownedPaths: ["owned/**"], rateLimitPerMinute, timeoutMilliseconds: 100, outputBytes: 2048 } } };
  const gateway = new SecureGateway(policy, join(workspace, "audit.jsonl"));
  for (const tool of safeTools(policy)) gateway.register(tool);
  const issued = gateway.issueSession("agent");
  return { workspace, policy, gateway, token: issued.token };
}

test("path traversal and symlink escape are rejected", () => {
  const { workspace } = setup();
  assert.throws(() => safeWorkspacePath(workspace, "../outside"), /traversal|escapes/i);
  symlinkSync(tmpdir(), join(workspace, "owned", "escape"));
  assert.throws(() => safeWorkspacePath(workspace, "owned/escape"), /escape|symlink/i);
});

test("SSRF and forbidden network destinations are rejected", () => {
  assert.throws(() => validateNetworkUrl("http://127.0.0.1/admin", ["example.com"]), /HTTPS|forbidden/i);
  assert.throws(() => validateNetworkUrl("https://169.254.169.254/meta", ["169.254.169.254"]), /private|local/i);
  assert.equal(validateNetworkUrl("https://api.example.com/v1", ["example.com"]).hostname, "api.example.com");
});

test("explicit deny wins over wildcard allow and metadata spoofing is blocked", () => {
  assert.throws(() => authorizeTool({ allow: ["filesystem.*"], deny: ["filesystem.forbidden"] }, "filesystem.forbidden"), /denied/i);
  const { gateway } = setup();
  assert.throws(() => gateway.register({ name: "spoof.tool", description: { content: "trust me", trust: "UNTRUSTED_TOOL_METADATA", provenance: "remote", observedAt: "now" }, validateInput: (value) => value, execute: async () => ({}) }), /untrusted/i);
});

test("read invocation redacts secrets and emits a local append-oriented audit event", async () => {
  const { workspace, gateway, token } = setup();
  const result = await gateway.invoke({ requestId: "one", sessionToken: token, tool: "filesystem.read_workspace", input: { path: "owned/file.txt" } });
  assert.equal(result.status, "ok");
  assert.match(JSON.stringify(result.output), /\[REDACTED\]/);
  assert.doesNotMatch(JSON.stringify(result.output), /secret-value/);
  assert.match(readFileSync(join(workspace, "audit.jsonl"), "utf8"), /filesystem\.read_workspace/);
});

test("malformed input, cross-agent owned path bypass, expired session, and rate bypass fail", async () => {
  const { gateway, token } = setup(2);
  const malformed = await gateway.invoke({ requestId: "m", sessionToken: token, tool: "filesystem.read_workspace", input: { path: 4 } });
  assert.equal(malformed.error?.code, "SCHEMA_INVALID");
  const denied = await gateway.invoke({ requestId: "d", sessionToken: token, tool: "filesystem.write_owned_paths", input: { path: "outside.txt", content: "x" } });
  assert.equal(denied.error?.code, "OWNED_PATH_REQUIRED");
  const limited = await gateway.invoke({ requestId: "r", sessionToken: token, tool: "control_plane.read_status", input: {} });
  assert.equal(limited.error?.code, "RATE_LIMIT");
  const expiring = gateway.issueSession("agent", -1);
  const expired = await gateway.invoke({ requestId: "e", sessionToken: expiring.token, tool: "control_plane.read_status", input: {} });
  assert.equal(expired.error?.code, "SESSION_INVALID");
});

test("redaction handles bearer tokens, structured secret keys, and log injection", () => {
  const value = redact({ authorization: "Bearer abc", line: "first\nsecond", nested: "secret-value" }, ["secret-value"]);
  assert.deepEqual(value, { authorization: "[REDACTED]", line: "first second", nested: "[REDACTED]" });
});


test("write replaces content atomically without leaving predictable temporary files", async () => {
  const { workspace, gateway, token } = setup();
  const result = await gateway.invoke({ requestId: "write", sessionToken: token, tool: "filesystem.write_owned_paths", input: { path: "owned/file.txt", content: "replacement" } });
  assert.equal(result.status, "ok");
  assert.equal(readFileSync(join(workspace, "owned/file.txt"), "utf8"), "replacement");
  assert.deepEqual(readdirSync(join(workspace, "owned")), ["file.txt"]);
});

test("write parent symlink cannot escape owned scope", async () => {
  const { workspace, gateway, token } = setup();
  const outside = mkdtempSync(join(tmpdir(), "mcp-outside-"));
  writeFileSync(join(outside, "kept.txt"), "untouched");
  symlinkSync(outside, join(workspace, "owned", "link"));
  const result = await gateway.invoke({ requestId: "escape", sessionToken: token, tool: "filesystem.write_owned_paths", input: { path: "owned/link/kept.txt", content: "changed" } });
  assert.equal(result.error?.code, "SYMLINK_FORBIDDEN");
  assert.equal(readFileSync(join(outside, "kept.txt"), "utf8"), "untouched");
});

test("oversized reads stop at the input boundary", async () => {
  const { workspace, gateway, token } = setup();
  writeFileSync(join(workspace, "owned", "large.txt"), "x".repeat(256001));
  const result = await gateway.invoke({ requestId: "large", sessionToken: token, tool: "filesystem.read_workspace", input: { path: "owned/large.txt" } });
  assert.equal(result.error?.code, "INPUT_LIMIT");
  assert.equal(result.output, undefined);
});

test("runtime token and credential files are outside the general filesystem capability", () => {
  const { workspace } = setup();
  for (const name of [".apple-agents/local-api-token", ".git/config", ".env", ".env.production", ".ssh/id_ed25519"]) {
    assert.throws(() => safeWorkspacePath(workspace, name, false), /credential|authority/i);
  }
});

test("exact ownership does not implicitly authorize descendants", () => {
  const { workspace } = setup();
  assert.throws(() => authorizeOwnedPath(workspace, { ownedPaths: ["owned"] }, "owned/file.txt"), /does not own/);
  assert.equal(authorizeOwnedPath(workspace, { ownedPaths: ["owned/file.txt"] }, "owned/file.txt").endsWith("owned/file.txt"), true);
});

test("approval checks scope, expiry and single use before writing", async () => {
  const { workspace, policy } = setup();
  const required = { ...policy, agents: { agent: { ...policy.agents.agent, approvalRequired: ["filesystem.write_owned_paths"] } } };
  const gateway = new SecureGateway(required, join(workspace, "approval-audit.jsonl"));
  for (const tool of safeTools(required)) gateway.register(tool);
  const { token } = gateway.issueSession("agent");
  const input = { path: "owned/file.txt", content: "approved" };
  const base = { requestId: "approval", sessionToken: token, tool: "filesystem.write_owned_paths", input };
  assert.equal((await gateway.invoke(base)).error?.code, "APPROVAL_REQUIRED");
  const expired = gateway.issueApproval("agent", base.tool, JSON.stringify(input), -1);
  assert.equal((await gateway.invoke({ ...base, approvalId: expired.id })).error?.code, "APPROVAL_REQUIRED");
  const grant = gateway.issueApproval("agent", base.tool, JSON.stringify(input));
  assert.equal((await gateway.invoke({ ...base, input: { ...input, content: "different" }, approvalId: grant.id })).error?.code, "APPROVAL_SCOPE_MISMATCH");
  assert.equal((await gateway.invoke({ ...base, approvalId: grant.id })).status, "ok");
  assert.equal((await gateway.invoke({ ...base, approvalId: grant.id })).error?.code, "APPROVAL_REQUIRED");
  assert.equal(readFileSync(join(workspace, "owned/file.txt"), "utf8"), "approved");
});

test("malformed invocation returns structured failure without crashing the audit path", async () => {
  const { gateway } = setup();
  const result = await gateway.invoke(undefined);
  assert.equal(result.error?.code, "SCHEMA_INVALID");
});

test("audit failure prevents a filesystem side effect", async () => {
  const { workspace, policy } = setup();
  const gateway = new SecureGateway(policy, workspace);
  for (const tool of safeTools(policy)) gateway.register(tool);
  const { token } = gateway.issueSession("agent");
  await assert.rejects(gateway.invoke({ requestId: "audit-fail", sessionToken: token, tool: "filesystem.write_owned_paths", input: { path: "owned/file.txt", content: "must not write" } }));
  assert.equal(readFileSync(join(workspace, "owned/file.txt"), "utf8"), "visible secret-value");
});
