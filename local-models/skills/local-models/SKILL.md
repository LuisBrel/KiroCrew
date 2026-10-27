---
name: local-models
description: Explain and operate the Local Models app's private Qwen supervisor, alias set, load/unload lifecycle, idle policy, loopback proxy, diagnostics, and logs.
---

# Local Models

Use the Local Models page at `/apps/local-models` for current state and controls.
The page is a view over app-owned supervisor APIs; it is not proof that a model
turn has completed.

## Runtime contract

- Supervisor: `127.0.0.1:8199`
- OpenAI-compatible provider surface: `http://127.0.0.1:8199/v1`
- Advertised routes include Flash-Next, Bolt, Lightning, Solstice, and Bonsai.
- Bolt, Lightning, and Solstice share the oMLX server on port 8095.
- Flash-Next is a heavy model and is mutually exclusive with the Bolt owner.
- Idle reaping applies according to the supervisor's per-model TTL policy.
- Unload can outlive one HTTP request because Metal memory release is slow.

## Safe operation

1. Refresh the page and read the exact supervisor state.
2. Load only the model the owner asked for, then wait for `ready`.
3. Stop the owner when the owner asks to release memory.
4. Use the doctor panel for a fault summary; use bounded logs only when a check
   fails.
5. Keep weights, model engines, and shared caches outside app storage.

Do not edit `~/.omlx/model_settings.json`, patch Homebrew packages, stop unrelated
processes, or change KiroCrew provider configuration unless the owner explicitly
asks for that separate maintenance action.
