# Adapter Boundaries

Adapters translate trusted typed core requests to providers, Git, filesystems, processes, local APIs, or MCP tools. Every adapter validates inputs, uses argument arrays rather than shell strings, enforces root/allowlist restrictions, applies time and output limits, redacts results, and returns structured errors. Default tests use deterministic fakes and make no network calls.
