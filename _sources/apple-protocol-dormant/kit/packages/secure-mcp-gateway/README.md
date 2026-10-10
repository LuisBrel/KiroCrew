# Gateway integration status — Apple Protocol 1.2

The checked core is a local capability/authorization library and development
JSON-RPC harness, not a fully activated external MCP server. No protocol SDK is
installed implicitly. The current upstream TypeScript v2 uses split
`@modelcontextprotocol/server` and `@modelcontextprotocol/client` packages; the
old `@modelcontextprotocol/sdk ^2` optional dependency was invalid for that split
and has been removed. The earlier optional adapter remains a migration reference,
not an executable v2 integration. Adopt a pinned transport only through a separate
review, actual handshake and authorization tests. Source-library import is not
permission to connect to an AI client or expose filesystem access.

## Historical implementation notes

# Secure MCP Gateway

This package provides a working local JSON-RPC/stdio tool gateway and a structural adapter seam for the official MCP TypeScript SDK v2. Registry-independent core code keeps offline security tests deterministic. Every invocation passes schema, session, registration-trust, permission, resource, path/URL, approval, rate, sanitization, timeout, output-limit, redaction, result, and append-only audit stages. Default tools are bounded file read/list/write and control-plane status; arbitrary shell execution is absent.
