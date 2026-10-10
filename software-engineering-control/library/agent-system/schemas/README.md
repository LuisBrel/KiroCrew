# Agent-System Schemas

Canonical JSON Schemas are stored in `library/schemas/` to avoid divergent copies. Agent-system registries and examples reference those schemas by relative path. No tool in this app validates artifacts against them automatically; `tools/validate_kit.py` checks the registries themselves, and `library/product-ux/check_readiness.py` validates a readiness document against `product-readiness.schema.json` (needs `jsonschema`).
