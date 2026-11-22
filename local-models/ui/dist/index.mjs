// src/App.tsx
import { useAppApi } from "@kirocrew/app-sdk";
import { Badge, Btn, Card, CardTitle, PageHeader } from "@kirocrew/app-sdk/ui";
import { Activity, CheckCircle2, Clock3, Cpu, Play, RefreshCw, Square, Terminal } from "lucide-react";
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
    activeRequests: route?.active_requests ?? owner?.active_requests ?? 0,
    lastError: route?.last_error ?? owner?.last_error ?? "",
    capacityWaiting: route?.capacity_waiting ?? ""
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
function formatContext(context) {
  const short = context >= 1048576 ? `${(context / 1048576).toFixed(context % 1048576 === 0 ? 0 : 1)}M` : context % 1024 === 0 ? `${context / 1024}k` : `${Math.round(context / 1e3)}k`;
  return `${context.toLocaleString()} (${short})`;
}
function age(value) {
  if (!value) return "not used this boot";
  const seconds = Math.max(0, Math.floor(Date.now() / 1e3 - value));
  if (seconds < 60) return `${seconds}s ago`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  return `${Math.floor(seconds / 3600)}h ago`;
}
function gigabytes(value) {
  if (value == null) return "unknown";
  return `${(value / 1e9).toFixed(value >= 1e10 ? 0 : 1)} GB`;
}
function validTTL(raw) {
  const value = Number(raw);
  if (!Number.isFinite(value)) return null;
  if (value === 0) return value;
  return value >= 30 && value <= 86400 ? value : null;
}
function LocalModels() {
  const api = useAppApi();
  const [status, setStatus] = useState(null);
  const [doctor, setDoctor] = useState(null);
  const [logs, setLogs] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const [refreshing, setRefreshing] = useState(false);
  const [lastOperation, setLastOperation] = useState(null);
  const [ttlDrafts, setTtlDrafts] = useState({});
  const [ttlDirty, setTtlDirty] = useState(/* @__PURE__ */ new Set());
  const refresh = useCallback(async (showSpinner = false) => {
    if (showSpinner) setRefreshing(true);
    try {
      const next = await api.get(`${API}/status`);
      setStatus(next);
      setError("");
      return next;
    } catch (cause) {
      setError(cause?.message || "Local-model status is unavailable.");
      return null;
    } finally {
      if (showSpinner) setRefreshing(false);
    }
  }, [api]);
  useEffect(() => {
    void refresh(true);
    const timer = window.setInterval(() => void refresh(false), 8e3);
    return () => window.clearInterval(timer);
  }, [refresh]);
  useEffect(() => {
    const controls = status?.ttl_controls || {};
    setTtlDrafts((previous) => {
      const next = { ...previous };
      for (const [owner, control] of Object.entries(controls)) {
        if (!ttlDirty.has(owner)) next[owner] = String(control.seconds ?? 0);
      }
      return next;
    });
  }, [status?.ttl_controls, ttlDirty]);
  const models = useMemo(
    () => Array.isArray(status?.advertised) ? status.advertised : [],
    [status]
  );
  const ttlControls = useMemo(
    () => Object.entries(status?.ttl_controls || {}),
    [status?.ttl_controls]
  );
  const loadedModels = useMemo(() => {
    const residents = Array.isArray(status?.capacity?.residents) ? status.capacity.residents : [];
    const residentById = new Map(residents.map((resident) => [resident.id, resident]));
    const items = models.map((model) => {
      const current = modelState(status, model);
      const route = status?.routes?.[model.id];
      const resident = residentById.get(model.id);
      const isActive = current.loaded || resident != null || current.state === "ready" || current.state === "starting" || current.state === "stopping";
      if (!isActive) return null;
      const activeRequests = resident?.active_requests ?? current.activeRequests;
      return {
        id: model.id,
        label: model.label,
        state: current.state,
        port: current.port,
        sizeBytes: route?.actual_size_bytes ?? route?.estimated_size_bytes ?? resident?.size_bytes ?? null,
        activeRequests,
        lastUsed: current.lastUsed ?? resident?.last_used ?? null,
        canUnload: current.loaded && activeRequests === 0
      };
    }).filter((item) => item !== null);
    const seen = new Set(items.map((item) => item.id));
    for (const resident of residents) {
      if (seen.has(resident.id)) continue;
      const route = status?.routes?.[resident.id];
      items.push({
        id: resident.id,
        label: resident.id,
        state: resident.is_loading ? "starting" : route?.state || "ready",
        port: route?.port || 0,
        sizeBytes: route?.actual_size_bytes ?? resident.size_bytes ?? route?.estimated_size_bytes ?? null,
        activeRequests: resident.active_requests,
        lastUsed: route?.last_used ?? resident.last_used ?? null,
        canUnload: !resident.is_loading && resident.active_requests === 0
      });
    }
    return items;
  }, [models, status]);
  const anyBusy = busy !== "";
  const act = async (kind, model) => {
    if (anyBusy) return;
    setBusy(`${kind}:${model}`);
    setError("");
    setLastOperation(null);
    let requestOk = false;
    try {
      await api.post(`${API}/${kind}`, kind === "ensure" ? { model, wait: 240 } : { model });
      requestOk = true;
    } catch (cause) {
      setError(cause?.message || `${kind} did not complete in the request window.`);
    }
    const observed = await refresh(false);
    if (kind === "stop") {
      const verified = !!observed && models.every((item) => !modelState(observed, item).loaded);
      setLastOperation({
        kind,
        model: "all servers",
        ok: requestOk,
        verified,
        detail: verified ? "No advertised model route remains loaded." : "A model route still reports loaded."
      });
    } else {
      const item = models.find((candidate) => candidate.id === model);
      const observedState = observed && item ? modelState(observed, item) : null;
      const expectedLoaded = kind === "ensure";
      const verified = !!observedState && observedState.loaded === expectedLoaded;
      setLastOperation({
        kind,
        model,
        ok: requestOk,
        verified,
        detail: observedState ? `Observed ${observedState.state}${observedState.activeRequests ? ` with ${observedState.activeRequests} active request(s)` : ""}.` : "The authoritative route state was unavailable."
      });
    }
    setBusy("");
  };
  const saveTTL = async (owner) => {
    if (anyBusy) return;
    const seconds = validTTL(ttlDrafts[owner] ?? "");
    if (seconds == null) {
      setError("Idle unload must be 0 (pinned) or between 30 and 86400 seconds.");
      return;
    }
    setBusy(`ttl:${owner}`);
    setError("");
    setLastOperation(null);
    try {
      const result = await api.post(`${API}/config/idle-ttl`, { owner, seconds });
      setStatus((previous) => previous ? {
        ...previous,
        ttl_controls: result?.ttl_controls ?? previous.ttl_controls
      } : previous);
      setTtlDirty((previous) => {
        const next = new Set(previous);
        next.delete(owner);
        return next;
      });
      setLastOperation({
        kind: "ttl",
        model: status?.ttl_controls?.[owner]?.label || owner,
        ok: true,
        verified: result?.seconds === seconds,
        detail: result?.seconds === seconds ? `Idle unload set to ${seconds === 0 ? "manual only" : `${seconds}s`}.` : "The supervisor accepted the request without echoing the saved interval."
      });
    } catch (cause) {
      setError(cause?.message || "Idle policy did not save.");
      setLastOperation({
        kind: "ttl",
        model: status?.ttl_controls?.[owner]?.label || owner,
        ok: false,
        verified: false,
        detail: "The existing idle policy remains in force."
      });
    } finally {
      setBusy("");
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
          /* @__PURE__ */ jsxs(Btn, { onClick: () => void refresh(true), disabled: refreshing || anyBusy, children: [
            /* @__PURE__ */ jsx(RefreshCw, { className: "lucide-inline", size: 14 }),
            refreshing ? "Refreshing" : "Refresh"
          ] }),
          /* @__PURE__ */ jsxs(
            Btn,
            {
              onClick: () => void act("stop", "all"),
              disabled: anyBusy || refreshing,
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
    lastOperation && /* @__PURE__ */ jsxs(
      "div",
      {
        role: "status",
        "aria-live": "polite",
        className: "mb-4 flex items-start gap-2 rounded-lg border border-border bg-bg-hover/30 px-3 py-2.5 text-sm text-text",
        children: [
          lastOperation.verified ? /* @__PURE__ */ jsx(CheckCircle2, { className: "mt-0.5 shrink-0 text-[var(--ok)]", size: 16 }) : /* @__PURE__ */ jsx(Clock3, { className: "mt-0.5 shrink-0 text-warn", size: 16 }),
          /* @__PURE__ */ jsxs("div", { children: [
            /* @__PURE__ */ jsxs("div", { className: "font-medium", children: [
              lastOperation.kind === "ensure" ? "Load" : lastOperation.kind === "unload" ? "Unload" : lastOperation.kind === "stop" ? "Stop all" : "Idle policy",
              " \xB7 ",
              lastOperation.model
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "mt-0.5 text-muted", children: [
              lastOperation.verified ? "Verified against current runtime state." : lastOperation.ok ? "Accepted; final state not verified yet." : "Request failed.",
              " ",
              lastOperation.detail
            ] })
          ] })
        ]
      }
    ),
    /* @__PURE__ */ jsxs("div", { className: "mb-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4", children: [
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
        /* @__PURE__ */ jsx("div", { className: "text-xs uppercase tracking-[0.12em] text-muted", children: "oMLX route capacity" }),
        /* @__PURE__ */ jsxs("div", { className: "mt-2 text-sm text-text", children: [
          status?.capacity?.resident_route_count ?? 0,
          " / ",
          status?.capacity?.max_resident_routes ?? status?.policy?.omlx_max_resident_routes ?? "unknown",
          " routes"
        ] }),
        /* @__PURE__ */ jsxs("div", { className: "mt-1 text-xs text-muted", children: [
          gigabytes(status?.capacity?.resident_bytes),
          " resident of ",
          gigabytes(
            status?.capacity?.max_bytes ?? status?.policy?.omlx_route_memory_budget_bytes
          )
        ] }),
        /* @__PURE__ */ jsx("div", { className: "mt-1 text-xs text-muted", children: "Exclusive owners are tracked on their route cards." })
      ] }),
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsx("div", { className: "text-xs uppercase tracking-[0.12em] text-muted", children: "Admissions" }),
        /* @__PURE__ */ jsxs("div", { className: "mt-2 flex items-center gap-2", children: [
          /* @__PURE__ */ jsx(Badge, { variant: status?.capacity?.state === "waiting" ? "warn" : status?.capacity?.state === "full" ? "warn" : "ok", children: status?.capacity?.state ?? "unknown" }),
          /* @__PURE__ */ jsxs("span", { className: "text-sm text-text", children: [
            status?.capacity?.active_requests ?? 0,
            " active"
          ] })
        ] }),
        /* @__PURE__ */ jsxs("div", { className: "mt-1 text-xs text-muted", children: [
          status?.capacity?.queued_admissions ?? 0,
          " queued \xB7 ",
          status?.capacity?.remaining_route_slots ?? 0,
          " route slot(s) free"
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsxs(Card, { className: "mb-4", children: [
      /* @__PURE__ */ jsxs("div", { className: "mb-3 flex flex-wrap items-center justify-between gap-2", children: [
        /* @__PURE__ */ jsxs("div", { children: [
          /* @__PURE__ */ jsx(CardTitle, { className: "mb-0", children: "Currently loaded in memory" }),
          /* @__PURE__ */ jsxs("div", { className: "mt-1 text-xs text-muted", children: [
            loadedModels.length,
            " model(s) active \xB7 ",
            status?.capacity?.resident_bytes != null ? gigabytes(status.capacity.resident_bytes) : "0 GB",
            " total resident RAM"
          ] })
        ] }),
        loadedModels.length > 0 && /* @__PURE__ */ jsxs(
          Btn,
          {
            disabled: anyBusy || refreshing,
            onClick: () => void act("stop", "all"),
            children: [
              /* @__PURE__ */ jsx(Square, { className: "lucide-inline", size: 14 }),
              busy === "stop:all" ? "Unloading all" : "Unload all"
            ]
          }
        )
      ] }),
      loadedModels.length === 0 ? /* @__PURE__ */ jsx("div", { className: "rounded-xl border border-border bg-bg-hover/30 px-4 py-3 text-sm text-muted", children: "No local models currently loaded in memory." }) : /* @__PURE__ */ jsx("div", { className: "grid gap-3 md:grid-cols-2", children: loadedModels.map((item) => {
        const itemBusy = busy === `unload:${item.id}`;
        return /* @__PURE__ */ jsxs("div", { className: "flex flex-col justify-between gap-3 rounded-xl border border-border bg-bg-hover/30 p-4", children: [
          /* @__PURE__ */ jsxs("div", { className: "flex items-start justify-between gap-3", children: [
            /* @__PURE__ */ jsxs("div", { className: "min-w-0", children: [
              /* @__PURE__ */ jsxs("div", { className: "flex items-center gap-2", children: [
                /* @__PURE__ */ jsx(Cpu, { size: 16, className: "text-accent" }),
                /* @__PURE__ */ jsx("div", { className: "font-semibold text-text-strong", children: item.label })
              ] }),
              /* @__PURE__ */ jsx("div", { className: "mt-1 break-all font-mono text-xs text-muted", children: item.id })
            ] }),
            /* @__PURE__ */ jsx(Badge, { variant: stateVariant(item.state), children: item.state })
          ] }),
          /* @__PURE__ */ jsxs("div", { className: "grid grid-cols-2 gap-2 text-xs", children: [
            /* @__PURE__ */ jsxs("div", { className: "rounded-lg bg-bg-hover/60 p-2.5", children: [
              /* @__PURE__ */ jsx("div", { className: "uppercase tracking-[0.1em] text-muted", children: "Memory" }),
              /* @__PURE__ */ jsx("div", { className: "mt-1 text-text", children: item.sizeBytes != null ? gigabytes(item.sizeBytes) : "\u2014" })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "rounded-lg bg-bg-hover/60 p-2.5", children: [
              /* @__PURE__ */ jsx("div", { className: "uppercase tracking-[0.1em] text-muted", children: "Port" }),
              /* @__PURE__ */ jsx("div", { className: "mt-1 text-text", children: item.port || "\u2014" })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "rounded-lg bg-bg-hover/60 p-2.5", children: [
              /* @__PURE__ */ jsx("div", { className: "uppercase tracking-[0.1em] text-muted", children: "Active requests" }),
              /* @__PURE__ */ jsx("div", { className: "mt-1 text-text", children: item.activeRequests })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "rounded-lg bg-bg-hover/60 p-2.5", children: [
              /* @__PURE__ */ jsx("div", { className: "uppercase tracking-[0.1em] text-muted", children: "Last use" }),
              /* @__PURE__ */ jsx("div", { className: "mt-1 text-text", children: age(item.lastUsed) })
            ] })
          ] }),
          /* @__PURE__ */ jsx("div", { className: "flex items-center justify-end", children: /* @__PURE__ */ jsxs(
            Btn,
            {
              disabled: anyBusy || refreshing || !item.canUnload || item.state === "stopping",
              onClick: () => void act("unload", item.id),
              children: [
                /* @__PURE__ */ jsx(Square, { className: "lucide-inline", size: 14 }),
                itemBusy || item.state === "stopping" ? "Unloading" : "Unload"
              ]
            }
          ) })
        ] }, item.id);
      }) })
    ] }),
    (() => {
      const refusals = Object.entries(status?.models || {}).filter(([, m]) => m.last_error);
      const full = status?.capacity?.state === "full";
      if (!refusals.length && !full) return null;
      return /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsxs("div", { className: "mb-3", children: [
          /* @__PURE__ */ jsx(CardTitle, { children: "Why a load was refused" }),
          full && /* @__PURE__ */ jsxs("p", { className: "mt-1 text-sm text-muted", children: [
            "oMLX capacity is full (",
            status?.capacity?.resident_route_count ?? 0,
            "/",
            status?.capacity?.max_resident_routes ?? 0,
            " routes). An exclusive model must wait for the resident route to finish and go idle \u2014 active requests are never interrupted."
          ] })
        ] }),
        /* @__PURE__ */ jsx("ul", { className: "space-y-2 text-sm", children: refusals.map(([name, m]) => /* @__PURE__ */ jsxs("li", { className: "rounded-lg border border-warn/40 bg-warn/10 px-3 py-2", children: [
          /* @__PURE__ */ jsx("span", { className: "font-mono text-xs text-text-strong", children: name }),
          /* @__PURE__ */ jsx("div", { className: "mt-1 text-muted", children: m.last_error })
        ] }, name)) })
      ] });
    })(),
    ttlControls.length > 0 && /* @__PURE__ */ jsxs(Card, { children: [
      /* @__PURE__ */ jsxs("div", { className: "mb-4", children: [
        /* @__PURE__ */ jsx(CardTitle, { children: "Idle unload policy" }),
        /* @__PURE__ */ jsx("p", { className: "text-sm text-muted", children: "Unload weight after this many idle seconds. Active proxy requests are never interrupted. Zero keeps the route loaded until a manual unload." })
      ] }),
      /* @__PURE__ */ jsx("div", { className: "grid gap-3 lg:grid-cols-3", children: ttlControls.map(([owner, control]) => {
        const draft = ttlDrafts[owner] ?? String(control.seconds ?? 0);
        const dirty = ttlDirty.has(owner);
        const thisBusy = busy === `ttl:${owner}`;
        return /* @__PURE__ */ jsxs("div", { className: "rounded-xl border border-border bg-bg-hover/30 p-4", children: [
          /* @__PURE__ */ jsx("div", { className: "text-sm font-semibold text-text-strong", children: control.label || owner }),
          /* @__PURE__ */ jsx("div", { className: "mt-1 break-all font-mono text-xs text-muted", children: (control.models || []).join(" \xB7 ") }),
          /* @__PURE__ */ jsxs("label", { className: "mt-3 block text-xs text-muted", children: [
            "Idle seconds",
            /* @__PURE__ */ jsx(
              "input",
              {
                "aria-label": `${control.label || owner} idle unload seconds`,
                className: "mt-1 w-full rounded-md border border-border bg-bg px-2.5 py-2 font-mono text-sm text-text outline-none focus:border-accent",
                inputMode: "numeric",
                value: draft,
                disabled: anyBusy,
                onChange: (event) => {
                  setTtlDrafts((previous) => ({ ...previous, [owner]: event.target.value }));
                  setTtlDirty((previous) => new Set(previous).add(owner));
                }
              }
            )
          ] }),
          /* @__PURE__ */ jsxs("div", { className: "mt-3 flex items-center justify-between gap-2", children: [
            /* @__PURE__ */ jsx("span", { className: "text-xs text-muted", children: validTTL(draft) == null ? "0 or 30\u201386400" : dirty ? "Unsaved change" : "Saved" }),
            /* @__PURE__ */ jsx(
              Btn,
              {
                primary: dirty,
                disabled: anyBusy || !dirty || validTTL(draft) == null,
                onClick: () => void saveTTL(owner),
                children: thisBusy ? "Saving" : "Save"
              }
            )
          ] })
        ] }, owner);
      }) })
    ] }),
    /* @__PURE__ */ jsxs(Card, { children: [
      /* @__PURE__ */ jsxs("div", { className: "mb-4 flex flex-wrap items-start justify-between gap-3", children: [
        /* @__PURE__ */ jsxs("div", { children: [
          /* @__PURE__ */ jsx(CardTitle, { children: "Advertised routes" }),
          /* @__PURE__ */ jsx("p", { className: "text-sm text-muted", children: "Loading is on demand. Solstice, Occamy, Inkling 2 Mini, and Tiel-Coder share one oMLX owner. Same-model chats run concurrently; a new model waits for route capacity instead of interrupting active work." })
        ] }),
        /* @__PURE__ */ jsxs(Badge, { variant: "muted", children: [
          models.length,
          " routes"
        ] })
      ] }),
      /* @__PURE__ */ jsx("div", { className: "grid gap-3 lg:grid-cols-2", children: models.map((model) => {
        const current = modelState(status, model);
        const route = status?.routes?.[model.id];
        const sizeBytes = route?.actual_size_bytes ?? route?.estimated_size_bytes ?? null;
        const thisBusy = busy === `ensure:${model.id}` || busy === `unload:${model.id}`;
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
              /* @__PURE__ */ jsx("div", { className: "mt-1 text-text", children: formatContext(model.context) })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "rounded-lg bg-bg-hover/60 p-2.5", children: [
              /* @__PURE__ */ jsx("div", { className: "uppercase tracking-[0.1em] text-muted", children: "Last use" }),
              /* @__PURE__ */ jsx("div", { className: "mt-1 text-text", children: age(current.lastUsed) })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "rounded-lg bg-bg-hover/60 p-2.5", children: [
              /* @__PURE__ */ jsx("div", { className: "uppercase tracking-[0.1em] text-muted", children: "Active requests" }),
              /* @__PURE__ */ jsx("div", { className: "mt-1 text-text", children: current.activeRequests })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "rounded-lg bg-bg-hover/60 p-2.5", children: [
              /* @__PURE__ */ jsx("div", { className: "uppercase tracking-[0.1em] text-muted", children: "Owner" }),
              /* @__PURE__ */ jsx("div", { className: "mt-1 text-text", children: current.state === "unloaded" ? "idle route" : "listening" })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "col-span-2 flex items-center justify-between rounded-lg bg-bg-hover/60 p-2.5", children: [
              /* @__PURE__ */ jsx("span", { className: "uppercase tracking-[0.1em] text-muted", children: "Memory footprint" }),
              /* @__PURE__ */ jsx("span", { className: "font-mono text-text", children: sizeBytes != null ? gigabytes(sizeBytes) : "idle" })
            ] })
          ] }),
          !!current.capacityWaiting && /* @__PURE__ */ jsxs("div", { className: "mt-3 rounded-lg border border-warn/40 bg-warn/10 p-2.5 text-xs text-text", children: [
            "Waiting for capacity: ",
            current.capacityWaiting
          ] }),
          !!current.lastError && /* @__PURE__ */ jsxs("div", { className: "mt-3 break-words rounded-lg border border-warn/40 bg-warn/10 p-2.5 text-xs text-text", children: [
            "Owner last error: ",
            current.lastError
          ] }),
          /* @__PURE__ */ jsxs("div", { className: "mt-3 flex flex-wrap gap-2", children: [
            /* @__PURE__ */ jsxs(
              Btn,
              {
                primary: true,
                disabled: anyBusy || refreshing || current.state === "ready" || current.state === "starting" || current.state === "stopping",
                onClick: () => void act("ensure", model.id),
                children: [
                  /* @__PURE__ */ jsx(Play, { className: "lucide-inline", size: 14 }),
                  thisBusy || current.state === "starting" ? "Loading" : "Load model"
                ]
              }
            ),
            /* @__PURE__ */ jsxs(
              Btn,
              {
                disabled: anyBusy || refreshing || !canUnload || current.state === "stopping",
                onClick: () => void act("unload", model.id),
                children: [
                  /* @__PURE__ */ jsx(Square, { className: "lucide-inline", size: 14 }),
                  thisBusy || current.state === "stopping" ? "Unloading" : "Unload model"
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
          /* @__PURE__ */ jsxs(Btn, { onClick: () => void runDoctor(), disabled: anyBusy || refreshing, children: [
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
          /* @__PURE__ */ jsxs(Btn, { onClick: () => void showLogs(), disabled: anyBusy || refreshing, children: [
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
