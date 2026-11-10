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
- Advertised routes include Bolt, Lightning, Qwen3.6 oQ4e MTP, Solstice Q4,
  Solstice Q6, Bonsai, and Thinklite 27B MLX 4-bit with native MTP.
- Bolt, Lightning, Qwen3.6, and both Solstice routes share the oMLX server on
  port 8095, but each route has its own loaded/unloaded state.
- Occamy also shares that owner. Up to two compatible routes can remain
  resident; a third requires an idle LRU route to be released.
- Thinklite runs in its own `mlx_vlm` process on port 8098 with its own
  Thinklite-native MTP head. It does not replace the LM Studio GGUF route.
- The oMLX owner is heavy; do not assume aliases are separately resident.
- Load is complete only when the requested route reports `loaded: true`.
- Unload model frees one route; stop all servers stops owner processes.
- Lifecycle actions are serialized; do not retry a slow stop as if it failed.
- Idle reaping applies according to the supervisor's per-model TTL policy.
- Process stop can outlive one HTTP request because Metal teardown is slow.

## Safe operation

1. Refresh the page and read the exact supervisor state.
2. Load only the model the owner asked for, then wait for `ready`. Loading a
   second different route beside an active first route is supported while both
   fit the route and memory budgets. If active work temporarily holds the
   remaining budget, report the queued admission and let it finish rather than
   cancelling an active turn.
3. Unload the route, or stop all owner servers when the owner asks to release memory.
4. Use the doctor panel for a fault summary; use bounded logs only when a check
   fails.
5. Keep weights, model engines, and shared caches outside app storage.

Do not edit `~/.omlx/model_settings.json`, patch Homebrew packages, stop unrelated
processes, or change KiroCrew provider configuration unless the owner explicitly
asks for that separate maintenance action.

Qwen3.8 Flash Next is an LM Studio-owned, approximately 91 GB route. It must
run alone; the model router waits for active Local Models requests to finish,
reserves exclusive memory, and only then releases idle oMLX owners.
