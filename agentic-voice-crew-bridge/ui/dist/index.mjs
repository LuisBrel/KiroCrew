// src/App.tsx
import { useAppApi, useAppEvents, useNavBadge, useNavigate } from "@kirocrew/app-sdk";
import {
  Badge,
  Btn,
  Card,
  CardTitle,
  EmptyState,
  Input,
  PageHeader,
  SegmentedControl,
  StatCard,
  Toggle
} from "@kirocrew/app-sdk/ui";
import { useCallback, useEffect, useState } from "react";
import { Fragment, jsx, jsxs } from "react/jsx-runtime";
var API = "/apps/agentic-voice-crew-bridge/api";
var OUTPUTS = ["computer", "phone", "both", "silent"];
var ROLES = ["voice_command", "task_summary", "planning", "background_monitor"];
var SELECT_CLASS = "mt-1.5 w-full rounded-md border border-border bg-bg-elevated px-3 py-2 text-sm text-text outline-none focus-ring disabled:cursor-not-allowed disabled:opacity-40";
var FALLBACK_VOICE_PROFILE_INSTRUCTIONS = "You are Luis\u2019s Agentic Voice coordinator. Announce verified KiroCrew completion, pending, failure, and approval-required states. Never claim a tool ran before a receipt.";
var ROLE_LABEL = {
  voice_command: "Voice command",
  task_summary: "Task summary",
  planning: "Planning",
  background_monitor: "Background monitor"
};
var PROFILE_STATUS_PRIORITY = { current: 4, composed: 3, candidate: 2, deprecated: 1 };
function providerLabel(provider) {
  switch (provider.toLowerCase()) {
    case "local":
      return "Local";
    case "openrouter":
      return "OpenRouter";
    case "grok":
    case "xai":
      return "Direct xAI";
    default:
      return provider || "Unknown provider";
  }
}
function profileLabel(agent) {
  const label = String(agent.label || agent.model || agent.id);
  const provider = providerLabel(agent.provider);
  return label.toLowerCase().startsWith(provider.toLowerCase()) ? label : `${provider} \xB7 ${label}`;
}
function isDeepSeek(agent) {
  return `${agent.label} ${agent.model}`.toLowerCase().includes("deepseek");
}
function profileKey(agent) {
  const provider = String(agent.provider || "unknown").trim().toLowerCase();
  const model = String(agent.model || "").trim().toLowerCase();
  return `${provider}::${model || `label:${String(agent.label || agent.id).trim().toLowerCase()}`}`;
}
function collapseCatalog(profiles) {
  const unique = /* @__PURE__ */ new Map();
  let hiddenRows = 0;
  let hiddenDeepSeekRows = 0;
  profiles.forEach((profile) => {
    const key = profileKey(profile);
    const existing = unique.get(key);
    if (!existing) {
      unique.set(key, profile);
      return;
    }
    const candidatePriority = PROFILE_STATUS_PRIORITY[profile.status] || 0;
    const existingPriority = PROFILE_STATUS_PRIORITY[existing.status] || 0;
    if (candidatePriority > existingPriority) unique.set(key, profile);
    hiddenRows += 1;
    if (isDeepSeek(profile) || isDeepSeek(existing)) hiddenDeepSeekRows += 1;
  });
  return { profiles: Array.from(unique.values()), hiddenRows, hiddenDeepSeekRows };
}
function runtimeStatus(health) {
  if (health?.available) return { label: "Runtime ready", detail: health.effectiveBackend || health.requestedBackend || "accepted backend readback", variant: "ok" };
  switch (health?.state) {
    case "pending_runtime_adapter":
      return { label: "Pending runtime adapter", detail: health.reason || "Provider is catalogued but not accepted by the current runtime.", variant: "warn" };
    case "qualification_pending":
      return { label: "Qualification required", detail: health.reason || "Authenticate this provider and complete its bounded realtime canary.", variant: "warn" };
    case "catalog_only":
      return { label: "Catalog only", detail: health.reason || "No accepted socket transport; this profile cannot be started.", variant: "warn" };
    case "unsupported_legacy_backend":
      return { label: "Unsupported runtime", detail: health.reason || "This deprecated backend is not silently substituted.", variant: "warn" };
    case "runtime_unavailable":
      return { label: "Runtime unavailable", detail: health.reason || "The bounded runtime health readback did not complete.", variant: "warn" };
    case "unknown_agent":
      return { label: "Runtime not catalogued", detail: health.reason || "No runtime mapping exists for this catalog profile.", variant: "muted" };
    default:
      return { label: "Runtime check unavailable", detail: "No accepted runtime readback is available for this profile.", variant: "muted" };
  }
}
function slotId(slot) {
  return String(slot?.id || slot?.key || slot?.slotKey || "");
}
function clone(value) {
  return JSON.parse(JSON.stringify(value));
}
function setAt(config, path, value) {
  const next = clone(config);
  let cursor = next;
  path.slice(0, -1).forEach((key) => {
    cursor = cursor[key];
  });
  cursor[path[path.length - 1]] = value;
  return next;
}
function shortJson(value) {
  try {
    return JSON.stringify(value).slice(0, 220);
  } catch {
    return "";
  }
}
function activitySummary(event, data) {
  const value = data && typeof data === "object" ? data : {};
  const subject = String(value.title || value.task || value.summary || value.message || value.slot || "").trim();
  const tool = String(value.toolName || value.tool || value.name || "").trim();
  const decision = String(value.decision || value.status || "").trim();
  switch (event) {
    case "chat_done":
      return subject ? `Chat finished \xB7 ${subject}` : "Chat finished with a KiroCrew receipt.";
    case "chat_error":
      return subject ? `Chat failed \xB7 ${subject}` : "Chat failed; review the KiroCrew error receipt.";
    case "chat_status":
      return decision ? `Chat status \xB7 ${decision}` : "Chat status updated; work remains pending.";
    case "tool_call":
      return tool ? `Tool requested \xB7 ${tool}` : "Tool call requested; approval may be required.";
    case "tool_result":
      return tool ? `Tool receipt received \xB7 ${tool}` : "Tool execution receipt received.";
    case "approval":
      return subject ? `Approval required \xB7 ${subject}` : "Approval required before execution.";
    case "approval_resolved":
      return decision ? `Approval resolved \xB7 ${decision}` : "Approval decision received.";
    case "task_update":
      return subject ? `Task pending/update \xB7 ${subject}` : "Task is pending or has an updated status.";
    case "task_complete":
      return subject ? `Task completed \xB7 ${subject}` : "Task completed with a KiroCrew receipt.";
    case "subagent_done":
      return subject ? `Subagent finished \xB7 ${subject}` : "Subagent finished with a receipt.";
    case "voice_complete":
      return "Voice response completed.";
    case "voice_error":
      return subject ? `Voice failed \xB7 ${subject}` : "Voice response failed; no success is claimed.";
    case "proactive_notification":
      return subject ? `Proactive notification \xB7 ${subject}` : "Proactive notification received.";
    case "session_summary":
      return subject ? `Session summary \xB7 ${subject}` : "Session summary received.";
    case "message_sent":
      return subject ? `Command sent \xB7 ${subject}` : "Command accepted by KiroCrew.";
    default:
      return subject || event.split("_").join(" ");
  }
}
function AgenticVoiceCrewBridge() {
  const api = useAppApi();
  const setBadge = useNavBadge();
  const navigate = useNavigate();
  const [config, setConfig] = useState(null);
  const [runtime, setRuntime] = useState({ slots: [], status: null, usage: null, voice: null, control: null, voiceRuntime: null });
  const [voiceAgents, setVoiceAgents] = useState([]);
  const [agentRuntime, setAgentRuntime] = useState({});
  const [catalogSummary, setCatalogSummary] = useState({ hiddenRows: 0, hiddenDeepSeekRows: 0 });
  const [activity, setActivity] = useState([]);
  const [view, setView] = useState("overview");
  const [selectedSlot, setSelectedSlot] = useState("");
  const [draft, setDraft] = useState("");
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [cloudProvider, setCloudProvider] = useState("xai");
  const [cloudModel, setCloudModel] = useState("grok-voice-think-fast-2.0");
  const [cloudVoice, setCloudVoice] = useState("eve");
  const [cloudKey, setCloudKey] = useState("");
  const [cloudAcknowledged, setCloudAcknowledged] = useState(false);
  const [cloudEnabled, setCloudEnabled] = useState(false);
  const [cloudTools, setCloudTools] = useState(false);
  const [credentialSaving, setCredentialSaving] = useState(false);
  const pushActivity = useCallback((event, data) => {
    setActivity((previous) => [
      { event, at: (/* @__PURE__ */ new Date()).toLocaleTimeString(), data },
      ...previous
    ].slice(0, 16));
  }, []);
  const refresh = useCallback(async () => {
    setRefreshing(true);
    setMessage("");
    try {
      const configResponse = await api.get(`${API}/config`);
      const nextConfig = configResponse.config || configResponse;
      setConfig(nextConfig);
      if (!String(nextConfig?.integration?.trustedTailnetHost || "").trim()) void detectTailnetHost();
      const results = await Promise.allSettled([
        api.get("/api/chat/slots"),
        api.get("/api/status"),
        api.get(`${API}/usage`),
        api.get(`${API}/voice/health`),
        api.get(`${API}/voice-agents`),
        api.get(`${API}/voice/control`),
        api.get(`${API}/voice/runtime-health?agentId=${encodeURIComponent(nextConfig?.voice?.defaultAgentId || "")}`)
      ]);
      const slots = results[0].status === "fulfilled" ? results[0].value : [];
      const status = results[1].status === "fulfilled" ? results[1].value : null;
      const usage = results[2].status === "fulfilled" ? results[2].value : null;
      const voice = results[3].status === "fulfilled" ? results[3].value : null;
      const agents = results[4].status === "fulfilled" ? results[4].value : null;
      const control = results[5].status === "fulfilled" ? results[5].value : null;
      const voiceRuntime = results[6].status === "fulfilled" ? results[6].value : null;
      const catalog = collapseCatalog(Array.isArray(agents?.profiles) ? agents.profiles : []);
      const runtimeChecks = await Promise.allSettled(catalog.profiles.map((agent) => api.get(`${API}/voice/runtime-health?agentId=${encodeURIComponent(agent.id)}`)));
      const runtimeByAgent = {};
      runtimeChecks.forEach((result, index) => {
        if (result.status === "fulfilled") runtimeByAgent[catalog.profiles[index].id] = result.value;
      });
      setVoiceAgents(catalog.profiles);
      setAgentRuntime(runtimeByAgent);
      setCatalogSummary({ hiddenRows: catalog.hiddenRows, hiddenDeepSeekRows: catalog.hiddenDeepSeekRows });
      setRuntime({ slots: Array.isArray(slots) ? slots : [], status, usage, voice, control, voiceRuntime });
      if (!selectedSlot && Array.isArray(slots) && slots.length > 0) setSelectedSlot(slotId(slots[0]));
      if (results.some((result) => result.status === "rejected") || runtimeChecks.some((result) => result.status === "rejected")) {
        setMessage("Some runtime readbacks are unavailable; unknown values remain unknown.");
      }
    } catch (error) {
      setMessage(error?.message || "Could not load the bridge configuration.");
    } finally {
      setRefreshing(false);
    }
  }, [api, selectedSlot]);
  useEffect(() => {
    refresh();
  }, [refresh]);
  useAppEvents("chat_done", (data) => {
    pushActivity("chat_done", data);
    refresh();
  });
  useAppEvents("chat_status", (data) => {
    pushActivity("chat_status", data);
    refresh();
  });
  useAppEvents("tool_call", (data) => {
    pushActivity("tool_call", data);
  });
  useAppEvents("tool_result", (data) => {
    pushActivity("tool_result", data);
  });
  useAppEvents("approval", (data) => {
    pushActivity("approval", data);
  });
  useAppEvents("approval_resolved", (data) => {
    pushActivity("approval_resolved", data);
  });
  useAppEvents("subagent_done", (data) => {
    pushActivity("subagent_done", data);
  });
  useAppEvents("voice_complete", (data) => {
    pushActivity("voice_complete", data);
  });
  useAppEvents("voice_error", (data) => {
    pushActivity("voice_error", data);
  });
  useAppEvents("session_summary", (data) => {
    pushActivity("session_summary", data);
  });
  useEffect(() => {
    const pending = activity.filter((item) => item.event === "approval").length;
    setBadge(pending);
  }, [activity, setBadge]);
  const activeSlots = runtime.slots.filter((slot) => slot?.running).length;
  const selected = runtime.slots.find((slot) => slotId(slot) === selectedSlot);
  const selectedVoiceAgent = voiceAgents.find((agent) => agent.id === config?.voice?.defaultAgentId);
  const cloudProfiles = voiceAgents.filter((agent) => cloudProvider === "xai" ? agent.provider === "grok" || agent.provider === "xai" : agent.provider === "openrouter");
  const cloudAgent = (cloudProvider === "openrouter" ? cloudProfiles.find((agent) => agent.id === "openrouter-grok-voice-pipeline") : void 0) || cloudProfiles.find((agent) => agent.status === "current") || cloudProfiles[0];
  const cloudRuntime = cloudAgent ? runtimeStatus(agentRuntime[cloudAgent.id]) : null;
  const saveConfig = async (next) => {
    setSaving(true);
    setMessage("");
    try {
      const response = await api.put(`${API}/config`, next);
      setConfig(response.config || next);
      setMessage("Policy saved. Runtime/provider acceptance is still a separate check.");
    } catch (error) {
      setMessage(error?.message || "Could not save policy.");
    } finally {
      setSaving(false);
    }
  };
  const detectTailnetHost = async () => {
    const pageHost = window.location.hostname;
    const looksLocal = !pageHost || pageHost === "localhost" || pageHost === "127.0.0.1" || pageHost === "::1";
    if (!looksLocal) {
      update(["integration", "trustedTailnetHost"], pageHost);
      setMessage(`Detected ${pageHost} from this page. Review it, then Save output policy.`);
      return;
    }
    try {
      const value = await api.get(`${API}/integration/tailnet-suggest`);
      const host = String(value?.host || "");
      if (!host) {
        setMessage("No Tailnet host could be detected from the KiroCrew dashboard URL. Enter it manually.");
        return;
      }
      update(["integration", "trustedTailnetHost"], host);
      setMessage(`Detected Tailnet host ${host} from the KiroCrew dashboard URL. Review it, then Save output policy.`);
    } catch (error) {
      setMessage(error?.message || "Tailnet detection is unavailable until the app backend restarts.");
    }
  };
  const update = (path, value) => {
    if (!config) return;
    setConfig(setAt(config, path, value));
  };
  const sendToSelectedSlot = async () => {
    if (!config || !selectedSlot || !draft.trim()) return;
    const agentId = config.voice.roleAgents.voice_command;
    const route = voiceAgents.find((agent) => agent.id === agentId);
    if (!route) {
      setMessage("The selected voice agent is not in the app catalog.");
      return;
    }
    if (!window.confirm(`Send this message to ${selected?.name || selectedSlot}?

${draft.trim()}`)) return;
    setMessage("Checking and reserving policy budget\u2026");
    try {
      const reservation = await api.post(`${API}/policy/reserve`, {
        operation: "voice",
        provider: route.provider,
        requestedMinutes: Math.min(config.caps.maxTurnMinutes, 1),
        toolCalls: 0
      });
      if (!reservation.allowed) {
        setMessage(`Blocked by policy: ${reservation.reason}`);
        return;
      }
      try {
        try {
          await api.post("/api/chat", { slot: selectedSlot, message: draft.trim() });
        } catch (error) {
          const detail = String(error?.message || error || "");
          if (!detail.includes("Unexpected token") && !detail.includes("Unexpected end")) throw error;
        }
      } catch (error) {
        if (reservation.reservationId) await api.post(`${API}/policy/release`, { reservationId: reservation.reservationId });
        throw error;
      }
      pushActivity("message_sent", { slot: selectedSlot, voiceAgent: route.id, provider: route.provider, model: route.model });
      setDraft("");
      setMessage("Voice command accepted by KiroCrew. One app-admitted voice minute was reserved; wait for a verified completion receipt.");
      await refresh();
    } catch (error) {
      setMessage(error?.message || "The message was not sent.");
    }
  };
  const voiceAgentLabel = (agentId) => voiceAgents.find((agent) => agent.id === agentId)?.label || "Unknown voice agent";
  const saveCloudVoiceProfile = async () => {
    if (!cloudKey.trim()) {
      setMessage(`Enter the ${cloudProvider === "xai" ? "xAI" : "OpenRouter"} key for this one-time write-only handoff. The app will clear the field after submission.`);
      return;
    }
    const rows = runtime.control?.speechProviders?.providers;
    const current = Array.isArray(rows) ? rows.find((row) => row?.providerID === cloudProvider) : null;
    const operationID = typeof crypto !== "undefined" && typeof crypto.randomUUID === "function" ? crypto.randomUUID() : `${Date.now()}-voice-profile`;
    setCredentialSaving(true);
    setMessage(`Forwarding the ${cloudProvider === "xai" ? "xAI" : "OpenRouter"} credential through the authenticated write-only gateway\u2026`);
    try {
      await api.put(`${API}/voice/providers/${cloudProvider}`, {
        operationID,
        expectedRevision: current?.revision || "unconfigured",
        model: cloudProvider === "openrouter" ? "x-ai/grok-4.6" : cloudModel,
        voice: cloudVoice,
        // Re-send the currently persisted instructions so a save never clobbers
        // the stored identity (and never invalidates the qualification receipt by
        // silently reverting to a hardcoded string). Only fall back to the named
        // constant when the profile has no stored instructions yet.
        instructions: typeof current?.instructions === "string" && current.instructions.trim() ? current.instructions : FALLBACK_VOICE_PROFILE_INSTRUCTIONS,
        enabled: cloudEnabled,
        cloudProcessingAcknowledged: cloudAcknowledged,
        allowToolProposals: cloudProvider === "openrouter" ? false : cloudTools,
        apiKey: cloudKey
      });
      setCloudKey("");
      setMessage(`${cloudProvider === "xai" ? "xAI" : "OpenRouter"} profile submitted to Agentic Voice\u2019s owner-private speech store. Runtime health still decides whether a metered call may start.`);
      await refresh();
    } catch (error) {
      setCloudKey("");
      setMessage(error?.message || `The secure ${cloudProvider === "xai" ? "xAI" : "OpenRouter"} profile handoff was not accepted.`);
    } finally {
      setCredentialSaving(false);
    }
  };
  if (!config) {
    return /* @__PURE__ */ jsxs("div", { className: "flex h-full min-h-0 flex-col bg-bg text-text", children: [
      /* @__PURE__ */ jsx(PageHeader, { title: "Wanda", subtitle: "Loading policy and runtime readback\u2026" }),
      /* @__PURE__ */ jsx("div", { className: "px-4 py-6 text-sm text-muted md:px-6", children: message || "Loading\u2026" })
    ] });
  }
  return /* @__PURE__ */ jsxs("div", { className: "flex h-full min-h-0 flex-col bg-bg text-text", children: [
    /* @__PURE__ */ jsx(
      PageHeader,
      {
        title: "Wanda",
        subtitle: "Receipt-bound voice control for KiroCrew",
        actions: /* @__PURE__ */ jsx(Btn, { primary: true, onClick: refresh, disabled: refreshing, children: refreshing ? "Refreshing\u2026" : "Refresh runtime" })
      }
    ),
    /* @__PURE__ */ jsxs("div", { className: "flex-1 min-h-0 overflow-y-auto px-4 pb-10 md:px-6", children: [
      /* @__PURE__ */ jsx("div", { className: "mb-5 rounded-xl border border-border bg-bg-hover/40 p-3 shadow-sm", children: /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap items-center justify-between gap-3", children: [
        /* @__PURE__ */ jsxs("div", { className: "flex min-w-0 items-center gap-3", children: [
          /* @__PURE__ */ jsx("span", { className: "h-2.5 w-2.5 shrink-0 rounded-full " + (runtime.voiceRuntime?.available ? "bg-ok" : "bg-warn") }),
          /* @__PURE__ */ jsxs("div", { className: "min-w-0", children: [
            /* @__PURE__ */ jsx("div", { className: "text-xs font-semibold uppercase tracking-[0.12em] text-text-strong", children: runtime.voiceRuntime?.available ? "Selected voice runtime ready" : "Voice runtime not accepted" }),
            /* @__PURE__ */ jsx("div", { className: "mt-0.5 truncate text-[11px] text-muted", children: runtime.voiceRuntime?.available ? runtime.voiceRuntime.effectiveBackend || runtime.voiceRuntime.requestedBackend || "backend unknown" : runtime.voiceRuntime?.reason || "Runtime readback unavailable" })
          ] })
        ] }),
        /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap items-center gap-2", children: [
          /* @__PURE__ */ jsx(Badge, { variant: runtime.control?.connected ? "ok" : "muted", children: runtime.control?.connected ? "control authenticated" : "control offline" }),
          /* @__PURE__ */ jsx(Badge, { variant: "muted", children: runtime.usage?.source || "usage unknown" })
        ] })
      ] }) }),
      message && /* @__PURE__ */ jsx("div", { className: "mb-5 rounded-lg border border-border bg-bg-hover px-3 py-2 text-sm text-text", children: message }),
      /* @__PURE__ */ jsxs("div", { className: "mb-5 grid grid-cols-2 gap-3 lg:grid-cols-6", children: [
        /* @__PURE__ */ jsx(StatCard, { label: "Active slots", value: activeSlots, accent: true }),
        /* @__PURE__ */ jsx(StatCard, { label: "Visible slots", value: runtime.slots.length }),
        /* @__PURE__ */ jsx(StatCard, { label: "Voice agents", value: voiceAgents.length || "unknown" }),
        /* @__PURE__ */ jsx(StatCard, { label: "Voice minutes", value: runtime.usage?.admitted?.voiceMinutes ?? "unknown" }),
        /* @__PURE__ */ jsx(StatCard, { label: "Voice control", value: runtime.voice?.connected ? "connected" : "offline" }),
        /* @__PURE__ */ jsx(StatCard, { label: "Selected runtime", value: runtime.voiceRuntime?.available ? "ready" : runtime.voiceRuntime?.state || "unknown" })
      ] }),
      /* @__PURE__ */ jsx("div", { className: "mb-5 overflow-x-auto pb-1", children: /* @__PURE__ */ jsx(
        SegmentedControl,
        {
          segments: [
            { key: "overview", label: "Overview" },
            { key: "agents", label: "Voice agents", count: voiceAgents.length },
            { key: "routing", label: "Routing" },
            { key: "limits", label: "Limits" },
            { key: "activity", label: "Activity", count: activity.length }
          ],
          value: view,
          onChange: (value) => setView(value)
        }
      ) }),
      view === "overview" && /* @__PURE__ */ jsxs("div", { className: "grid gap-5 xl:grid-cols-[minmax(0,1.15fr)_minmax(320px,.85fr)]", children: [
        /* @__PURE__ */ jsxs("div", { className: "space-y-5", children: [
          /* @__PURE__ */ jsxs(Card, { children: [
            /* @__PURE__ */ jsxs("div", { className: "mb-4", children: [
              /* @__PURE__ */ jsx(CardTitle, { children: "Voice output" }),
              /* @__PURE__ */ jsx("p", { className: "text-[12px] text-muted", children: "Choose where verified announcements play. Phone and multi-output routes remain policy until the physical gateway is accepted." })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "grid gap-3 md:grid-cols-2", children: [
              /* @__PURE__ */ jsxs("label", { className: "text-sm font-medium", children: [
                "Output target",
                /* @__PURE__ */ jsx("select", { className: SELECT_CLASS, value: config.voice.outputTarget, onChange: (event) => update(["voice", "outputTarget"], event.target.value), children: OUTPUTS.map((target) => /* @__PURE__ */ jsx("option", { value: target, children: target }, target)) })
              ] }),
              /* @__PURE__ */ jsxs("div", { className: "flex items-center justify-between gap-4 rounded-lg border border-border bg-bg-hover/40 px-3 py-2.5", children: [
                /* @__PURE__ */ jsxs("div", { children: [
                  /* @__PURE__ */ jsx("div", { className: "text-sm font-medium", children: "Proactive announcements" }),
                  /* @__PURE__ */ jsx("div", { className: "mt-0.5 text-[11px] text-muted", children: "Speak only receipt-backed task changes." })
                ] }),
                /* @__PURE__ */ jsx(Toggle, { checked: config.voice.proactiveAnnouncements, onChange: (checked) => update(["voice", "proactiveAnnouncements"], checked), label: "Proactive announcements" })
              ] }),
              /* @__PURE__ */ jsxs("label", { className: "text-sm font-medium", children: [
                "Quiet hours start",
                /* @__PURE__ */ jsx(Input, { className: "mt-1.5 w-full", value: config.voice.quietHoursStart, onChange: (event) => update(["voice", "quietHoursStart"], event.target.value) })
              ] }),
              /* @__PURE__ */ jsxs("label", { className: "text-sm font-medium", children: [
                "Quiet hours end",
                /* @__PURE__ */ jsx(Input, { className: "mt-1.5 w-full", value: config.voice.quietHoursEnd, onChange: (event) => update(["voice", "quietHoursEnd"], event.target.value) })
              ] }),
              /* @__PURE__ */ jsxs("label", { className: "text-sm font-medium md:col-span-2", children: [
                "Agentic Voice control URL",
                /* @__PURE__ */ jsx(Input, { className: "mt-1.5 w-full font-mono text-[12px]", value: config.integration.agenticVoiceControlUrl, onChange: (event) => update(["integration", "agenticVoiceControlUrl"], event.target.value) })
              ] }),
              /* @__PURE__ */ jsxs("label", { className: "text-sm font-medium", children: [
                "Runtime health URL",
                /* @__PURE__ */ jsx(Input, { className: "mt-1.5 w-full font-mono text-[12px]", value: config.integration.voiceRuntimeHealthUrl, onChange: (event) => update(["integration", "voiceRuntimeHealthUrl"], event.target.value) })
              ] }),
              /* @__PURE__ */ jsxs("label", { className: "text-sm font-medium", children: [
                "Runtime WebSocket URL",
                /* @__PURE__ */ jsx(Input, { className: "mt-1.5 w-full font-mono text-[12px]", value: config.integration.voiceRuntimeWebSocketUrl, onChange: (event) => update(["integration", "voiceRuntimeWebSocketUrl"], event.target.value) })
              ] }),
              /* @__PURE__ */ jsxs("label", { className: "text-sm font-medium md:col-span-2", children: [
                "Trusted Tailnet host",
                /* @__PURE__ */ jsxs("div", { className: "mt-1.5 flex items-center gap-2", children: [
                  /* @__PURE__ */ jsx(Input, { className: "w-full font-mono text-[12px]", value: config.integration.trustedTailnetHost, placeholder: "studio.example.ts.net", onChange: (event) => update(["integration", "trustedTailnetHost"], event.target.value) }),
                  /* @__PURE__ */ jsx(Btn, { onClick: () => void detectTailnetHost(), disabled: saving || refreshing, children: "Detect" })
                ] })
              ] }),
              /* @__PURE__ */ jsx("p", { className: "text-[11px] text-muted md:col-span-2", children: "Leave the trusted host empty for local-only use. Phone access accepts only this exact lowercase MagicDNS host over TLS." })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4", children: [
              /* @__PURE__ */ jsxs("span", { className: "text-[11px] text-muted", children: [
                "Control: ",
                runtime.voice?.connected ? (runtime.voice.state || "ready") + " \xB7 " + (runtime.voice.backend || "backend unknown") : runtime.voice?.reason || "unknown"
              ] }),
              /* @__PURE__ */ jsx(Btn, { primary: true, onClick: () => saveConfig(config), disabled: saving, children: saving ? "Saving\u2026" : "Save output policy" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs(Card, { children: [
            /* @__PURE__ */ jsxs("div", { className: "mb-4 flex flex-wrap items-start justify-between gap-3", children: [
              /* @__PURE__ */ jsxs("div", { children: [
                /* @__PURE__ */ jsx(CardTitle, { children: "Live KiroCrew control" }),
                /* @__PURE__ */ jsx("p", { className: "text-[12px] text-muted", children: "Send a confirmed command to one visible KiroCrew slot. KiroCrew keeps approval and execution authority." })
              ] }),
              /* @__PURE__ */ jsx(Badge, { variant: selected?.running ? "warn" : selected ? "ok" : "muted", children: selected?.running ? "running" : selected ? "idle" : "no slot" })
            ] }),
            /* @__PURE__ */ jsxs("label", { className: "text-sm font-medium", children: [
              "Target slot",
              /* @__PURE__ */ jsxs("select", { className: SELECT_CLASS, value: selectedSlot, onChange: (event) => setSelectedSlot(event.target.value), children: [
                /* @__PURE__ */ jsx("option", { value: "", children: "Select an owned slot" }),
                runtime.slots.map((slot) => /* @__PURE__ */ jsx("option", { value: slotId(slot), children: slot.name || slot.title || slotId(slot) }, slotId(slot)))
              ] })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "mt-2 text-[11px] text-muted", children: [
              "Voice route: ",
              voiceAgentLabel(config.voice.roleAgents.voice_command)
            ] }),
            /* @__PURE__ */ jsxs("label", { className: "mt-4 block text-sm font-medium", children: [
              "Confirmed voice command",
              /* @__PURE__ */ jsx("textarea", { className: "mt-1.5 min-h-[96px] w-full resize-y rounded-md border border-border bg-bg-elevated px-3 py-2 text-sm text-text outline-none focus-ring", value: draft, onChange: (event) => setDraft(event.target.value), placeholder: "This action passes the app policy gate and asks for confirmation." })
            ] }),
            /* @__PURE__ */ jsx("div", { className: "mt-3", children: /* @__PURE__ */ jsx(Btn, { primary: true, onClick: sendToSelectedSlot, disabled: !selectedSlot || !draft.trim(), children: "Send after confirmation" }) })
          ] })
        ] }),
        /* @__PURE__ */ jsxs(Card, { children: [
          /* @__PURE__ */ jsxs("div", { className: "mb-4", children: [
            /* @__PURE__ */ jsx(CardTitle, { children: "Cloud voice credential handoff" }),
            /* @__PURE__ */ jsx("p", { className: "text-[12px] text-muted", children: "The credential is forwarded once through the authenticated local control plane. This app does not store, return, or log it. Do not enter a real key in the standalone preview." })
          ] }),
          /* @__PURE__ */ jsxs("div", { className: "space-y-3", children: [
            /* @__PURE__ */ jsxs("label", { className: "text-sm font-medium", children: [
              "Provider",
              /* @__PURE__ */ jsxs("select", { className: SELECT_CLASS, value: cloudProvider, onChange: (event) => setCloudProvider(event.target.value), children: [
                /* @__PURE__ */ jsx("option", { value: "xai", children: "Direct xAI \xB7 runtime readback required" }),
                /* @__PURE__ */ jsx("option", { value: "openrouter", children: "OpenRouter \xB7 committed-turn Grok voice" })
              ] })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "rounded-lg border border-border bg-bg-hover/40 px-3 py-2.5", children: [
              /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap items-center justify-between gap-2", children: [
                /* @__PURE__ */ jsx("span", { className: "text-[11px] font-semibold uppercase tracking-[0.1em] text-muted", children: cloudProvider === "xai" ? "xAI runtime state" : "OpenRouter runtime state" }),
                cloudRuntime && /* @__PURE__ */ jsx(Badge, { variant: cloudRuntime.variant, children: cloudRuntime.label })
              ] }),
              /* @__PURE__ */ jsx("p", { className: "mt-1 text-[11px] text-muted", children: cloudRuntime?.detail || "No matching provider profile is present in the current catalog." })
            ] }),
            /* @__PURE__ */ jsxs("label", { className: "text-sm font-medium", children: [
              "Voice model",
              /* @__PURE__ */ jsx("select", { className: SELECT_CLASS, value: cloudProvider === "openrouter" ? "x-ai/grok-4.6" : cloudModel, onChange: (event) => setCloudModel(event.target.value), disabled: cloudProvider === "openrouter", children: cloudProvider === "openrouter" ? /* @__PURE__ */ jsx("option", { value: "x-ai/grok-4.6", children: "x-ai/grok-4.6 \xB7 fixed STT \u2192 agent \u2192 TTS route" }) : /* @__PURE__ */ jsxs(Fragment, { children: [
                /* @__PURE__ */ jsx("option", { value: "grok-voice-think-fast-2.0", children: "grok-voice-think-fast-2.0 \xB7 current" }),
                /* @__PURE__ */ jsx("option", { value: "grok-voice-think-fast-1.0", children: "grok-voice-think-fast-1.0 \xB7 deprecated" })
              ] }) })
            ] }),
            /* @__PURE__ */ jsxs("label", { className: "text-sm font-medium", children: [
              "Voice",
              /* @__PURE__ */ jsx("select", { className: SELECT_CLASS, value: cloudVoice, onChange: (event) => setCloudVoice(event.target.value), children: ["eve", "ara", "rex", "sal", "leo"].map((voice) => /* @__PURE__ */ jsx("option", { value: voice, children: voice }, voice)) })
            ] }),
            /* @__PURE__ */ jsxs("label", { className: "text-sm font-medium", children: [
              "API key \xB7 write-only",
              /* @__PURE__ */ jsx(Input, { className: "mt-1.5 w-full", type: "password", autoComplete: "off", value: cloudKey, onChange: (event) => setCloudKey(event.target.value), placeholder: runtime.control?.connected ? "One-time owner handoff" : "Authenticate Agentic Voice first", disabled: runtime.control?.connected !== true })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "flex items-center justify-between gap-3 rounded-lg border border-border bg-bg-hover/40 px-3 py-2.5", children: [
              /* @__PURE__ */ jsx("span", { className: "text-[12px] text-text", children: "Metered cloud processing acknowledged" }),
              /* @__PURE__ */ jsx(Toggle, { checked: cloudAcknowledged, onChange: setCloudAcknowledged, label: "Metered cloud processing acknowledged" })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "flex items-center justify-between gap-3 rounded-lg border border-border bg-bg-hover/40 px-3 py-2.5", children: [
              /* @__PURE__ */ jsx("span", { className: "text-[12px] text-text", children: "Enable after save" }),
              /* @__PURE__ */ jsx(Toggle, { checked: cloudEnabled, onChange: setCloudEnabled, label: "Enable provider after save" })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "flex items-center justify-between gap-3 rounded-lg border border-border bg-bg-hover/40 px-3 py-2.5", children: [
              /* @__PURE__ */ jsx("span", { className: "text-[12px] text-text", children: "Allow tool proposals" }),
              /* @__PURE__ */ jsx(Toggle, { checked: cloudProvider === "openrouter" ? false : cloudTools, onChange: setCloudTools, label: "Allow voice tool proposals", disabled: cloudProvider === "openrouter" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs("div", { className: "mt-4 border-t border-border pt-4", children: [
            /* @__PURE__ */ jsx(Btn, { primary: true, onClick: saveCloudVoiceProfile, disabled: credentialSaving || runtime.control?.connected !== true, children: credentialSaving ? "Handing off securely\u2026" : "Save through Agentic Voice" }),
            /* @__PURE__ */ jsxs("p", { className: "mt-3 text-[11px] text-muted", children: [
              "Control plane: ",
              runtime.control?.connected ? "authenticated; storage acceptance still required before paid use" : runtime.control?.reason || "unknown",
              "."
            ] })
          ] })
        ] }),
        /* @__PURE__ */ jsxs(Card, { children: [
          /* @__PURE__ */ jsxs("div", { className: "mb-4 flex flex-wrap items-start justify-between gap-3", children: [
            /* @__PURE__ */ jsxs("div", { children: [
              /* @__PURE__ */ jsx(CardTitle, { children: "KiroCrew Secrets" }),
              /* @__PURE__ */ jsx("p", { className: "text-[12px] text-muted", children: "KiroCrew provides an encrypted, owner-only vault at Settings \u2192 Secrets. Use it for KiroCrew and MCP credentials." })
            ] }),
            /* @__PURE__ */ jsx(Badge, { variant: "ok", children: "host vault" })
          ] }),
          /* @__PURE__ */ jsxs("div", { className: "rounded-lg border border-border bg-bg-hover/40 px-3 py-3 text-[12px] text-text", children: [
            /* @__PURE__ */ jsx("div", { className: "font-medium text-text-strong", children: "Voice keys are kept separate for now." }),
            /* @__PURE__ */ jsxs("p", { className: "mt-1 text-muted", children: [
              "App Kit apps cannot read KiroCrew secret values, so this bridge will not copy a ",
              /* @__PURE__ */ jsx("span", { className: "font-mono text-[11px]", children: "secret://\u2026" }),
              " reference into Agentic Voice or claim that it activates a provider. xAI and OpenRouter use Agentic Voice\u2019s authenticated owner-private speech store; runtime qualification and exact route health still gate every metered call."
            ] })
          ] }),
          /* @__PURE__ */ jsxs("div", { className: "mt-4 flex flex-wrap items-center gap-3", children: [
            /* @__PURE__ */ jsx(Btn, { onClick: () => navigate("/settings/secrets"), children: "Open KiroCrew Secrets" }),
            /* @__PURE__ */ jsx("span", { className: "text-[11px] text-muted", children: "Managing a vault entry alone does not enable voice calling." })
          ] })
        ] })
      ] }),
      view === "agents" && /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsxs("div", { className: "mb-4 flex flex-wrap items-start justify-between gap-3", children: [
          /* @__PURE__ */ jsxs("div", { children: [
            /* @__PURE__ */ jsx(CardTitle, { children: "Voice-agent profiles" }),
            /* @__PURE__ */ jsx("p", { className: "text-[12px] text-muted", children: "Catalogued voice routes only. Provider identity and bounded runtime readback are shown separately; a listed profile is not proof that its provider is live." })
          ] }),
          /* @__PURE__ */ jsxs(Badge, { variant: "muted", children: [
            voiceAgents.length,
            " profiles"
          ] })
        ] }),
        catalogSummary.hiddenRows > 0 && /* @__PURE__ */ jsxs("div", { className: "mb-4 rounded-lg border border-border bg-bg-hover/40 px-3 py-2.5 text-[11px] text-muted", children: [
          /* @__PURE__ */ jsxs("span", { className: "font-medium text-text", children: [
            catalogSummary.hiddenRows,
            " duplicate catalog ",
            catalogSummary.hiddenRows === 1 ? "row" : "rows",
            " collapsed."
          ] }),
          " ",
          catalogSummary.hiddenDeepSeekRows > 0 ? `${catalogSummary.hiddenDeepSeekRows} deprecated/duplicate DeepSeek ${catalogSummary.hiddenDeepSeekRows === 1 ? "row is" : "rows are"} hidden so it is not presented as a separate model option.` : "Rows with the same provider and model are not presented as separate options."
        ] }),
        /* @__PURE__ */ jsx("div", { className: "grid gap-3 md:grid-cols-2", children: voiceAgents.map((agent) => {
          const health = runtimeStatus(agentRuntime[agent.id]);
          return /* @__PURE__ */ jsxs("div", { className: "rounded-xl border border-border bg-bg-hover/30 p-3.5", children: [
            /* @__PURE__ */ jsxs("div", { className: "flex items-start justify-between gap-3", children: [
              /* @__PURE__ */ jsxs("div", { className: "min-w-0", children: [
                /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap items-center gap-2", children: [
                  /* @__PURE__ */ jsx(Badge, { variant: "muted", children: providerLabel(agent.provider) }),
                  /* @__PURE__ */ jsx("div", { className: "text-sm font-semibold text-text-strong", children: profileLabel(agent) })
                ] }),
                /* @__PURE__ */ jsx("div", { className: "mt-1 truncate font-mono text-[10px] text-muted", children: agent.model })
              ] }),
              /* @__PURE__ */ jsx(Badge, { variant: agent.status === "deprecated" ? "warn" : agent.status === "current" ? "ok" : "muted", children: agent.status })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "mt-3 rounded-lg border border-border bg-bg-hover/60 p-2.5", children: [
              /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap items-center justify-between gap-2", children: [
                /* @__PURE__ */ jsx("span", { className: "uppercase tracking-[0.1em] text-muted", children: "Runtime" }),
                /* @__PURE__ */ jsx(Badge, { variant: health.variant, children: health.label })
              ] }),
              /* @__PURE__ */ jsx("div", { className: "mt-1 text-[11px] text-muted", children: health.detail })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "mt-2 grid grid-cols-2 gap-2 text-[11px]", children: [
              /* @__PURE__ */ jsxs("div", { className: "rounded-lg bg-bg-hover/60 p-2.5", children: [
                /* @__PURE__ */ jsx("div", { className: "uppercase tracking-[0.1em] text-muted", children: "Mode" }),
                /* @__PURE__ */ jsx("div", { className: "mt-1 text-text", children: agent.mode })
              ] }),
              /* @__PURE__ */ jsxs("div", { className: "rounded-lg bg-bg-hover/60 p-2.5", children: [
                /* @__PURE__ */ jsx("div", { className: "uppercase tracking-[0.1em] text-muted", children: "Tool route" }),
                /* @__PURE__ */ jsx("div", { className: "mt-1 text-text", children: agent.toolCalling })
              ] })
            ] }),
            /* @__PURE__ */ jsx("p", { className: "mt-3 text-[11px] leading-relaxed text-muted", children: agent.components ? "STT " + agent.components.stt + " \xB7 Agent " + agent.components.agent + " \xB7 TTS " + agent.components.tts : agent.notes }),
            /* @__PURE__ */ jsxs("p", { className: "mt-2 text-[11px] text-muted", children: [
              "Billing: ",
              agent.billing.unit === "audio_minute" ? "$" + agent.billing.rateUsd + "/audio minute" : agent.billing.unit === "local" ? "local \xB7 provider cost unavailable" : "provider receipt required"
            ] })
          ] }, agent.id);
        }) }),
        /* @__PURE__ */ jsxs("div", { className: "mt-5 border-t border-border pt-4", children: [
          /* @__PURE__ */ jsxs("label", { className: "text-sm font-medium", children: [
            "Default voice agent",
            /* @__PURE__ */ jsx("select", { className: SELECT_CLASS, value: config.voice.defaultAgentId, onChange: (event) => update(["voice", "defaultAgentId"], event.target.value), children: voiceAgents.map((agent) => /* @__PURE__ */ jsxs("option", { value: agent.id, disabled: agent.status !== "current" && agent.status !== "composed", children: [
              profileLabel(agent),
              agent.status === "current" || agent.status === "composed" ? "" : ` \xB7 ${agent.status}`
            ] }, agent.id)) })
          ] }),
          /* @__PURE__ */ jsxs("p", { className: "mt-2 text-[11px] text-muted", children: [
            "Selected default: ",
            selectedVoiceAgent?.label || "unknown",
            "."
          ] })
        ] })
      ] }),
      view === "routing" && /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsxs("div", { className: "mb-4", children: [
          /* @__PURE__ */ jsx(CardTitle, { children: "Voice-agent routing" }),
          /* @__PURE__ */ jsx("p", { className: "text-[12px] text-muted", children: "Choose the provider-qualified voice profile for each app-owned role. Deprecated profiles remain visible for existing configuration but cannot be newly selected; runtime state is shown on the profile card." })
        ] }),
        /* @__PURE__ */ jsx("div", { className: "divide-y divide-border rounded-lg border border-border", children: ROLES.map((role) => {
          const agentId = config.voice.roleAgents[role];
          return /* @__PURE__ */ jsxs("div", { className: "grid gap-2 px-3 py-3 md:grid-cols-[minmax(150px,.7fr)_minmax(260px,1.3fr)] md:items-center", children: [
            /* @__PURE__ */ jsxs("div", { children: [
              /* @__PURE__ */ jsx("div", { className: "text-sm font-medium", children: ROLE_LABEL[role] }),
              /* @__PURE__ */ jsx("div", { className: "mt-0.5 text-[11px] text-muted", children: voiceAgentLabel(agentId) })
            ] }),
            /* @__PURE__ */ jsx("select", { className: SELECT_CLASS, value: agentId, onChange: (event) => update(["voice", "roleAgents", role], event.target.value), children: voiceAgents.map((agent) => /* @__PURE__ */ jsxs("option", { value: agent.id, disabled: agent.status !== "current" && agent.status !== "composed", children: [
              profileLabel(agent),
              agent.status === "current" || agent.status === "composed" ? "" : ` \xB7 ${agent.status}`
            ] }, agent.id)) })
          ] }, role);
        }) }),
        /* @__PURE__ */ jsx("div", { className: "mt-4", children: /* @__PURE__ */ jsx(Btn, { primary: true, onClick: () => saveConfig(config), disabled: saving, children: saving ? "Saving\u2026" : "Save voice routing" }) })
      ] }),
      view === "limits" && /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsxs("div", { className: "mb-4", children: [
          /* @__PURE__ */ jsx(CardTitle, { children: "Limits and fail-closed rules" }),
          /* @__PURE__ */ jsx("p", { className: "text-[12px] text-muted", children: "These limits gate actions admitted through this app. They do not cap work started from another KiroCrew surface." })
        ] }),
        /* @__PURE__ */ jsx("div", { className: "grid gap-3 sm:grid-cols-2 lg:grid-cols-3", children: [
          ["voiceMinutesPerDay", "Voice minutes/day"],
          ["agentMinutesPerDay", "Agent minutes/day"],
          ["maxTurnMinutes", "Maximum turn minutes"],
          ["maxTotalMinutesPerDay", "Total minutes/day"],
          ["cloudUsdPerDay", "Cloud USD/day"],
          ["maxToolCallsPerTurn", "Tool calls/turn"]
        ].map(([key, label]) => /* @__PURE__ */ jsxs("label", { className: "rounded-lg border border-border bg-bg-hover/30 p-3 text-sm font-medium", children: [
          label,
          /* @__PURE__ */ jsx(Input, { className: "mt-2 w-full", type: "number", min: "0", value: config.caps[key], onChange: (event) => update(["caps", key], Number(event.target.value)) })
        ] }, key)) }),
        /* @__PURE__ */ jsxs("div", { className: "mt-4 flex items-center justify-between gap-4 rounded-lg border border-border bg-bg-hover/40 px-3 py-3", children: [
          /* @__PURE__ */ jsxs("div", { children: [
            /* @__PURE__ */ jsx("div", { className: "text-sm font-medium", children: "Require authoritative cloud usage" }),
            /* @__PURE__ */ jsx("div", { className: "mt-0.5 text-[11px] text-muted", children: "Refuse cloud actions when provider billing receipts are unavailable." })
          ] }),
          /* @__PURE__ */ jsx(Toggle, { checked: config.caps.requireAuthoritativeCloudUsage, onChange: (checked) => update(["caps", "requireAuthoritativeCloudUsage"], checked), label: "Require authoritative cloud usage" })
        ] }),
        /* @__PURE__ */ jsx("div", { className: "mt-4", children: /* @__PURE__ */ jsx(Btn, { primary: true, onClick: () => saveConfig(config), disabled: saving, children: saving ? "Saving\u2026" : "Save limits" }) })
      ] }),
      view === "activity" && /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsxs("div", { className: "mb-4 flex items-start justify-between gap-3", children: [
          /* @__PURE__ */ jsxs("div", { children: [
            /* @__PURE__ */ jsx(CardTitle, { children: "Receipt activity" }),
            /* @__PURE__ */ jsx("p", { className: "text-[12px] text-muted", children: "Verified KiroCrew events observed during this app session." })
          ] }),
          /* @__PURE__ */ jsxs(Badge, { variant: "muted", children: [
            activity.length,
            " events"
          ] })
        ] }),
        activity.length === 0 ? /* @__PURE__ */ jsx(EmptyState, { icon: "\u25CC", title: "No verified events observed", subtitle: "Completed work, failures, approvals, and tool receipts will appear here when KiroCrew emits them." }) : /* @__PURE__ */ jsx("div", { className: "divide-y divide-border rounded-lg border border-border", children: activity.map((item, index) => /* @__PURE__ */ jsxs("div", { className: "grid gap-1 px-3 py-3 text-sm md:grid-cols-[90px_150px_1fr]", children: [
          /* @__PURE__ */ jsx("span", { className: "font-mono text-[11px] text-muted", children: item.at }),
          /* @__PURE__ */ jsx("span", { className: "font-medium", children: item.event }),
          /* @__PURE__ */ jsx("span", { className: "truncate text-[12px] text-muted", title: shortJson(item.data), children: activitySummary(item.event, item.data) })
        ] }, item.at + "-" + index)) }),
        /* @__PURE__ */ jsx("p", { className: "mt-3 text-[11px] text-muted", children: "Voice summaries are generated from receipts, never from guessed slot state." })
      ] })
    ] })
  ] });
}
export {
  AgenticVoiceCrewBridge as default,
  runtimeStatus
};
