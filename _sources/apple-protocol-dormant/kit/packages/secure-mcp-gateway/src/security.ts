import { createHash, timingSafeEqual } from "node:crypto";
import { lstatSync, realpathSync } from "node:fs";
import { relative, resolve, sep } from "node:path";

export class GatewayError extends Error {
  public constructor(public readonly code: string, message: string) { super(message); }
}

export function hashText(value: string): string {
  return createHash("sha256").update(value).digest("hex");
}

export function constantTimeHashMatch(value: string, expectedHash: string): boolean {
  const actual = new TextEncoder().encode(hashText(value));
  const expected = new TextEncoder().encode(expectedHash);
  return actual.byteLength === expected.byteLength && timingSafeEqual(actual, expected);
}

export function safeWorkspacePath(workspace: string, relativePath: string, mustExist = true): string {
  if (!relativePath || relativePath.includes("\0") || relativePath.includes("\\") || relativePath.startsWith("/") || /^[A-Za-z]:/.test(relativePath)) {
    throw new GatewayError("PATH_TRAVERSAL", "Only canonical relative paths are permitted");
  }
  const parts = relativePath.split("/");
  const protectedNames = new Set([".git", ".apple-agents", ".ssh", ".aws", ".netrc", ".npmrc"]);
  if (parts.some(part => protectedNames.has(part) || part === ".env" || (part.startsWith(".env.") && part !== ".env.example"))) {
    throw new GatewayError("PROTECTED_PATH_DENIED", "Runtime authority and credential paths require a separate approved capability");
  }
  if (parts.some((part) => part === ".." || part === "" || (part === "." && parts.length > 1))) {
    throw new GatewayError("PATH_TRAVERSAL", "Path traversal and ambiguous segments are forbidden");
  }
  const root = realpathSync(workspace);
  let cursor = root;
  for (let i = 0; i < parts.length; i++) {
    cursor = resolve(cursor, parts[i] ?? "");
    try {
      if (lstatSync(cursor).isSymbolicLink()) throw new GatewayError("SYMLINK_FORBIDDEN", "Symlink access is forbidden, including write parents");
    } catch (error) {
      if (error instanceof GatewayError) throw error;
      if ((error as { code?: string }).code !== "ENOENT" || mustExist || i !== parts.length - 1) throw error;
    }
  }
  const relation = relative(root, cursor);
  if (relation === ".." || relation.startsWith(`..${sep}`)) throw new GatewayError("PATH_ESCAPE", "Path escapes workspace");
  return cursor;
}

export function validateNetworkUrl(raw: string, domains: readonly string[]): URL {
  let url: URL;
  try { url = new URL(raw); } catch { throw new GatewayError("URL_INVALID", "URL is malformed"); }
  if (url.protocol !== "https:" || url.username || url.password || url.port) {
    throw new GatewayError("URL_FORBIDDEN", "Only credential-free HTTPS on the default port is allowed");
  }
  const hostname = url.hostname.toLowerCase().replace(/\.$/, "");
  const first = hostname.split(".").map((part) => Number(part));
  const privateHost = hostname === "localhost" || hostname === "::1" || hostname === "[::1]" ||
    hostname.startsWith("127.") || hostname.startsWith("0.") || hostname.startsWith("10.") ||
    hostname.startsWith("192.168.") || hostname.startsWith("169.254.") ||
    (first.length === 4 && first[0] === 172 && (first[1] ?? 0) >= 16 && (first[1] ?? 0) <= 31);
  if (privateHost) {
    throw new GatewayError("SSRF_BLOCKED", "Local and private network destinations are forbidden");
  }
  if (!domains.some((domain) => hostname === domain || hostname.endsWith(`.${domain}`))) {
    throw new GatewayError("DOMAIN_DENIED", "Network domain is not allowlisted");
  }
  return url;
}

export function redact(value: unknown, secrets: readonly string[]): unknown {
  const replacements = secrets.filter((secret) => secret.length >= 4);
  const visit = (item: unknown): unknown => {
    if (typeof item === "string") {
      let result = item.replace(/[\r\n]+/g, " ");
      for (const secret of replacements) result = result.split(secret).join("[REDACTED]");
      result = result.replace(/Bearer\s+[A-Za-z0-9._~-]+/gi, "Bearer [REDACTED]");
      return result;
    }
    if (Array.isArray(item)) return item.map(visit);
    if (item && typeof item === "object") {
      return Object.fromEntries(Object.entries(item).map(([key, nested]) => [key, /token|secret|password|authorization/i.test(key) ? "[REDACTED]" : visit(nested)]));
    }
    return item;
  };
  return visit(value);
}

export function encodedBytes(value: unknown): number {
  return new TextEncoder().encode(JSON.stringify(value)).byteLength;
}
