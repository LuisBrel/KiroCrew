// src/App.tsx
import { useAppApi } from "@kirocrew/app-sdk";
import { Badge, Btn, Card, CardTitle, PageHeader } from "@kirocrew/app-sdk/ui";
import { Activity, Cpu, Play, RefreshCw, Square, Terminal } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";

// src/state.ts
function modelState(status, model) {
  const route = status?.routes?.[model.id];
  const owner = status?.models?.[model.owner];
  const fallbackState = owner?.state === "up" ? model.weight === "shared-oMLX" ? "unknown" : "ready" : owner?.state;
  return {
    state: route?.state || fallbackState || "unknown",
    loaded: route?.loaded ?? false,
    port: route?.port ?? owner?.port,
    pid: owner?.pid,
    ttl: route?.ttl ?? owner?.ttl,
    lastUsed: route?.last_used ?? owner?.last_used,
    activeRequests: route?.active_requests ?? owner?.active_requests ?? 0
  };
}
function stateVariant(state) {
  if (state === "ready") return "ok";
  if (state === "starting" || state === "stopping" || state === "error" || state === "unknown") {
    return "warn";
  }
  return "muted";
}

// src/App.tsx
import { jsx, jsxs } from "react/jsx-runtime";
var API = "/apps/local-models/api";
function age(value) {
  if (!value) return "not used this boot";
  const seconds = Math.max(0, Math.floor(Date.now() / 1e3 - value));
  if (seconds < 60) return `${seconds}s ago`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  return `${Math.floor(seconds / 3600)}h ago`;
}
function LocalModels() {
  const api = useAppApi();
  const [status, setStatus] = useState(null);
  const [doctor, setDoctor] = useState(null);
  const [logs, setLogs] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const [refreshing, setRefreshing] = useState(false);
  const refresh = useCallback(async () => {
    setRefreshing(true);
    try {
      const next = await api.get(`${API}/status`);
      setStatus(next);
      if (!error) setError("");
    } catch (cause) {
      setError(cause?.message || "Local-model status is unavailable.");
    } finally {
      setRefreshing(false);
    }
  }, [api, error]);
  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => void refresh(), 8e3);
    return () => window.clearInterval(timer);
  }, [refresh]);
  const models = useMemo(
    () => Array.isArray(status?.advertised) ? status.advertised : [],
    [status]
  );
  const act = async (kind, model) => {
    setBusy(`${kind}:${model}`);
    setError("");
    try {
      await api.post(`${API}/${kind}`, kind === "ensure" ? { model, wait: 240 } : { model });
    } catch (cause) {
      setError(cause?.message || `${kind} did not complete in the request window.`);
    } finally {
      setBusy("");
      await refresh();
    }
  };
  const runDoctor = async () => {
    setBusy("doctor");
    setError("");
    try {
      setDoctor(await api.get(`${API}/doctor`));
    } catch (cause) {
      setError(cause?.message || "Diagnostics are unavailable.");
    } finally {
      setBusy("");
    }
  };
  const showLogs = async () => {
    setBusy("logs");
    setError("");
    try {
      const payload = await api.get(`${API}/logs?limit=120`);
      setLogs(Array.isArray(payload?.lines) ? payload.lines : []);
    } catch (cause) {
      setError(cause?.message || "Supervisor logs are unavailable.");
    } finally {
      setBusy("");
    }
  };
  return /* @__PURE__ */ jsxs("div", { className: "mx-auto w-full max-w-6xl p-4 sm:p-6", children: [
    /* @__PURE__ */ jsx(
      PageHeader,
      {
        title: "Local Models",
        subtitle: "Private Qwen-family lifecycle behind KiroCrew's configured ACP harness.",
        actions: /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap gap-2", children: [
          /* @__PURE__ */ jsxs(Btn, { onClick: () => void refresh(), disabled: refreshing, children: [
            /* @__PURE__ */ jsx(RefreshCw, { className: "lucide-inline", size: 14 }),
            refreshing ? "Refreshing" : "Refresh"
          ] }),
          /* @__PURE__ */ jsxs(
            Btn,
            {
              onClick: () => void act("stop", "all"),
              disabled: busy === "stop:all",
              children: [
                /* @__PURE__ */ jsx(Square, { className: "lucide-inline", size: 14 }),
                busy === "stop:all" ? "Stopping servers" : "Stop all servers"
              ]
            }
          )
        ] })
      }
    ),
    error && /* @__PURE__ */ jsx("div", { className: "mb-4 rounded-lg border border-warn/40 bg-warn/10 px-3 py-2.5 text-sm text-text", children: error }),
    /* @__PURE__ */ jsxs("div", { className: "mb-4 grid gap-3 sm:grid-cols-3", children: [
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsx("div", { className: "text-xs uppercase tracking-[0.12em] text-muted", children: "Supervisor" }),
        /* @__PURE__ */ jsxs("div", { className: "mt-2 flex items-center gap-2", children: [
          /* @__PURE__ */ jsx(Badge, { variant: status?.ok ? "ok" : "warn", children: status?.ok ? "reachable" : "unknown" }),
          /* @__PURE__ */ jsx("span", { className: "font-mono text-xs text-muted", children: "127.0.0.1:8199" })
        ] })
      ] }),
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsx("div", { className: "text-xs uppercase tracking-[0.12em] text-muted", children: "Loopback proxy" }),
        /* @__PURE__ */ jsx("div", { className: "mt-2 truncate font-mono text-xs text-text", children: status?.runtime?.proxy || "unknown" })
      ] }),
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsx("div", { className: "text-xs uppercase tracking-[0.12em] text-muted", children: "Memory policy" }),
        /* @__PURE__ */ jsxs("div", { className: "mt-2 text-sm text-text", children: [
          "max ",
          status?.policy?.max_resident ?? "unknown",
          " server owners"
        ] }),
        /* @__PURE__ */ jsx("div", { className: "mt-1 text-xs text-muted", children: "heavy models mutually exclusive" })
      ] })
    ] }),
    /* @__PURE__ */ jsxs(Card, { children: [
      /* @__PURE__ */ jsxs("div", { className: "mb-4 flex flex-wrap items-start justify-between gap-3", children: [
        /* @__PURE__ */ jsxs("div", { children: [
          /* @__PURE__ */ jsx(CardTitle, { children: "Advertised routes" }),
          /* @__PURE__ */ jsx("p", { className: "text-sm text-muted", children: "Loading is on demand. Bolt, Lightning, and Solstice share one oMLX owner." })
        ] }),
        /* @__PURE__ */ jsxs(Badge, { variant: "muted", children: [
          models.length,
          " routes"
        ] })
      ] }),
      /* @__PURE__ */ jsx("div", { className: "grid gap-3 lg:grid-cols-2", children: models.map((model) => {
        const current = modelState(status, model);
        const actionBusy = busy === `ensure:${model.id}` || busy === `unload:${model.id}`;
        const canUnload = current.loaded && current.activeRequests === 0;
        return /* @__PURE__ */ jsxs("div", { className: "rounded-xl border border-border bg-bg-hover/30 p-4", children: [
          /* @__PURE__ */ jsxs("div", { className: "flex items-start justify-between gap-3", children: [
            /* @__PURE__ */ jsxs("div", { className: "min-w-0", children: [
              /* @__PURE__ */ jsxs("div", { className: "flex items-center gap-2", children: [
                /* @__PURE__ */ jsx(Cpu, { size: 16, className: "text-accent" }),
                /* @__PURE__ */ jsx("div", { className: "font-semibold text-text-strong", children: model.label })
              ] }),
              /* @__PURE__ */ jsx("div", { className: "mt-1 break-all font-mono text-xs text-muted", children: model.id })
            ] }),
            /* @__PURE__ */ jsx(Badge, { variant: stateVariant(current.state), children: current.state })
          ] }),
          /* @__PURE__ */ jsxs("div", { className: "mt-3 grid grid-cols-2 gap-2 text-xs", children: [
            /* @__PURE__ */ jsxs("div", { className: "rounded-lg bg-bg-hover/60 p-2.5", children: [
              /* @__PURE__ */ jsx("div", { className: "uppercase tracking-[0.1em] text-muted", children: "Port" }),
              /* @__PURE__ */ jsx("div", { className: "mt-1 text-text", children: current.port || "idle" })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "rounded-lg bg-bg-hover/60 p-2.5", children: [
              /* @__PURE__ */ jsx("div", { className: "uppercase tracking-[0.1em] text-muted", children: "Idle TTL" }),
              /* @__PURE__ */ jsx("div", { className: "mt-1 text-text", children: current.ttl == null ? "unknown" : current.ttl === 0 ? "pinned" : `${current.ttl}s` })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "rounded-lg bg-bg-hover/60 p-2.5", children: [
              /* @__PURE__ */ jsx("div", { className: "uppercase tracking-[0.1em] text-muted", children: "Context" }),
              /* @__PURE__ */ jsxs("div", { className: "mt-1 text-text", children: [
                Math.round(model.context / 1024),
                "k"
              ] })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "rounded-lg bg-bg-hover/60 p-2.5", children: [
              /* @__PURE__ */ jsx("div", { className: "uppercase tracking-[0.1em] text-muted", children: "Last use" }),
              /* @__PURE__ */ jsx("div", { className: "mt-1 text-text", children: age(current.lastUsed) })
            ] })
          ] }),
          /* @__PURE__ */ jsxs("div", { className: "mt-3 flex flex-wrap gap-2", children: [
            /* @__PURE__ */ jsxs(
              Btn,
              {
                primary: true,
                disabled: actionBusy || current.state === "ready" || current.state === "starting" || current.state === "stopping",
                onClick: () => void act("ensure", model.id),
                children: [
                  /* @__PURE__ */ jsx(Play, { className: "lucide-inline", size: 14 }),
                  actionBusy || current.state === "starting" ? "Loading" : "Load model"
                ]
              }
            ),
            /* @__PURE__ */ jsxs(
              Btn,
              {
                disabled: actionBusy || !canUnload || current.state === "stopping",
                onClick: () => void act("unload", model.id),
                children: [
                  /* @__PURE__ */ jsx(Square, { className: "lucide-inline", size: 14 }),
                  current.state === "stopping" ? "Unloading" : "Unload model"
                ]
              }
            )
          ] })
        ] }, model.id);
      }) })
    ] }),
    /* @__PURE__ */ jsxs("div", { className: "mt-4 grid gap-4 lg:grid-cols-2", children: [
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsxs("div", { className: "mb-3 flex items-center justify-between gap-3", children: [
          /* @__PURE__ */ jsxs("div", { children: [
            /* @__PURE__ */ jsx(CardTitle, { children: "Diagnostics" }),
            /* @__PURE__ */ jsx("p", { className: "text-sm text-muted", children: "Checks paths and supervisor reachability without starting a heavy model." })
          ] }),
          /* @__PURE__ */ jsxs(Btn, { onClick: () => void runDoctor(), disabled: busy === "doctor", children: [
            /* @__PURE__ */ jsx(Activity, { className: "lucide-inline", size: 14 }),
            busy === "doctor" ? "Checking" : "Run doctor"
          ] })
        ] }),
        doctor?.checks?.length ? /* @__PURE__ */ jsx("div", { className: "divide-y divide-border rounded-lg border border-border", children: doctor.checks.map((check) => /* @__PURE__ */ jsxs("div", { className: "flex items-start justify-between gap-3 px-3 py-2.5", children: [
          /* @__PURE__ */ jsxs("div", { children: [
            /* @__PURE__ */ jsx("div", { className: "text-sm font-medium", children: check.name }),
            /* @__PURE__ */ jsx("div", { className: "mt-0.5 break-all text-xs text-muted", children: check.detail })
          ] }),
          /* @__PURE__ */ jsx(Badge, { variant: check.ok ? "ok" : "warn", children: check.ok ? "pass" : "check" })
        ] }, check.name)) }) : /* @__PURE__ */ jsx("div", { className: "text-sm text-muted", children: "No diagnostic run yet." })
      ] }),
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsxs("div", { className: "mb-3 flex items-center justify-between gap-3", children: [
          /* @__PURE__ */ jsxs("div", { children: [
            /* @__PURE__ */ jsx(CardTitle, { children: "Supervisor log" }),
            /* @__PURE__ */ jsx("p", { className: "text-sm text-muted", children: "Bounded tail with credential-shaped values redacted." })
          ] }),
          /* @__PURE__ */ jsxs(Btn, { onClick: () => void showLogs(), disabled: busy === "logs", children: [
            /* @__PURE__ */ jsx(Terminal, { className: "lucide-inline", size: 14 }),
            busy === "logs" ? "Reading" : "Show logs"
          ] })
        ] }),
        logs.length ? /* @__PURE__ */ jsx("pre", { className: "max-h-80 overflow-auto rounded-lg border border-border bg-black/30 p-3 font-mono text-xs leading-relaxed text-text", children: logs.join("\n") }) : /* @__PURE__ */ jsx("div", { className: "text-sm text-muted", children: "No log lines loaded." })
      ] })
    ] })
  ] });
}
export {
  LocalModels as default
};
