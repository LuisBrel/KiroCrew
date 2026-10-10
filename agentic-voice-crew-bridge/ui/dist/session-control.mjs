// src/SessionControl.tsx
import { useAppApi, useAppEvents, useNavigate } from "@kirocrew/app-sdk";
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { jsx, jsxs } from "react/jsx-runtime";
var APP_API = "/apps/agentic-voice-crew-bridge/api";
var DEFAULT_LOOP_INSTRUCTION = "Check this chat, summarize material progress, perform the single safest next step, and stop the loop if approval or clarification is required.";
var DEFAULT_VOICE_PREFERENCES = {
  outputTarget: "computer",
  quietHoursStart: "22:00",
  quietHoursEnd: "07:00",
  proactiveAnnouncements: true
};
var RECEIPT_EVENT_TYPES = /* @__PURE__ */ new Set(["chat_done", "approval"]);
var SPOKEN_EVENT_DEDUPE_MS = 3e4;
var PRIVATE_WEB_TOOLS = /* @__PURE__ */ new Set(["mac_runtime_status", "search_local_files", "web_search"]);
function slotKey(sessionKey) {
  return sessionKey.startsWith("dashboard:") ? sessionKey.slice("dashboard:".length) : sessionKey;
}
function messageOf(error) {
  const text = error instanceof Error ? error.message : String(error);
  try {
    const value = JSON.parse(text.replace(/^API \d+:\s*/, ""));
    return String(value.reason || value.error || text);
  } catch {
    return text;
  }
}
function formatUsageMinutes(value) {
  const minutes = typeof value === "number" && Number.isFinite(value) ? Math.max(0, value) : null;
  if (minutes == null) return "\u2014";
  if (minutes * 60 < 59.5) return `${Math.round(minutes * 60)}s`;
  if (minutes < 59.5) return `${Math.round(minutes)}m`;
  const hours = Math.floor(minutes / 60);
  const remainder = Math.round(minutes - hours * 60);
  return remainder > 0 ? `${hours}h ${remainder}m` : `${hours}h`;
}
function resampleToPcm16(input, sourceRate, targetRate) {
  const ratio = sourceRate / targetRate;
  const length = Math.max(1, Math.round(input.length / ratio));
  const output = new ArrayBuffer(length * 2);
  const view = new DataView(output);
  for (let index = 0; index < length; index += 1) {
    const start = Math.floor(index * ratio);
    const end = Math.min(input.length, Math.max(start + 1, Math.floor((index + 1) * ratio)));
    let sum = 0;
    for (let cursor = start; cursor < end; cursor += 1) sum += input[cursor];
    const sample = Math.max(-1, Math.min(1, sum / Math.max(1, end - start)));
    view.setInt16(index * 2, sample < 0 ? sample * 32768 : sample * 32767, true);
  }
  return output;
}
function isIOSBrowser() {
  const agent = navigator.userAgent || "";
  return /iPad|iPhone|iPod/.test(agent) || navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1;
}
function clockMinutes(value) {
  if (typeof value !== "string" || !/^\d{2}:\d{2}$/.test(value)) return null;
  const [hours, minutes] = value.split(":").map(Number);
  return hours <= 23 && minutes <= 59 ? hours * 60 + minutes : null;
}
function isQuietHours(preferences, now = /* @__PURE__ */ new Date()) {
  const start = clockMinutes(preferences.quietHoursStart);
  const end = clockMinutes(preferences.quietHoursEnd);
  if (start == null || end == null || start === end) return false;
  const current = now.getHours() * 60 + now.getMinutes();
  return start < end ? current >= start && current < end : current >= start || current < end;
}
function receiptAnnouncement(eventType) {
  switch (eventType) {
    // KiroCrew's chat_done is a lifecycle-unblock event and is also emitted
    // after errors/stops. Keep the spoken status deliberately neutral.
    case "chat_done":
      return "KiroCrew reports that this chat stopped. Review its result or error receipt.";
    case "approval":
      return "KiroCrew requires approval. Review the exact action in KiroCrew. Speech cannot approve it.";
    default:
      return null;
  }
}
function eventSessionKey(event) {
  if (!event || typeof event !== "object") return "";
  const value = event;
  for (const key of ["sessionKey", "session_key", "slotKey", "slot_key", "slot"]) {
    if (typeof value[key] === "string" && value[key].length <= 300) return value[key];
  }
  return "";
}
function eventFingerprint(eventType, event) {
  if (!event || typeof event !== "object") return `${eventType}:unidentified`;
  const value = event;
  for (const key of ["eventId", "event_id", "receiptId", "receipt_id", "approvalId", "approval_id", "request_id"]) {
    if (typeof value[key] === "string" || typeof value[key] === "number") return `${eventType}:${String(value[key]).slice(0, 160)}`;
  }
  return `${eventType}:${eventSessionKey(event) || "unidentified"}`;
}
function outputAllowsCurrentBrowser(target, isPhone) {
  if (target === "silent") return false;
  return target === "both" || target === (isPhone ? "phone" : "computer");
}
var PLAYBACK_RATE_KEY = "kirocrew.voice.playbackRate";
var PLAYBACK_RATES = [0.75, 0.85, 1, 1.15, 1.3, 1.5];
function loadPlaybackRate() {
  try {
    const value = Number(window.localStorage.getItem(PLAYBACK_RATE_KEY));
    return PLAYBACK_RATES.includes(value) ? value : 1;
  } catch {
    return 1;
  }
}
function formatElapsed(seconds) {
  const total = Math.max(0, Math.floor(Number.isFinite(seconds) ? seconds : 0));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor(total % 3600 / 60);
  const secs = total % 60;
  const mm = String(minutes).padStart(2, "0");
  const ss = String(secs).padStart(2, "0");
  return hours > 0 ? `${hours}:${mm}:${ss}` : `${mm}:${ss}`;
}
function isLoopbackHostname(hostname) {
  const normalized = hostname.replace(/^\[|\]$/g, "").toLowerCase();
  return normalized === "localhost" || normalized === "::1" || /^127(?:\.\d{1,3}){3}$/.test(normalized);
}
function websocketAuthority(hostname) {
  return hostname.includes(":") && !hostname.startsWith("[") ? `[${hostname}]` : hostname;
}
function trustedTailnetHost(value) {
  if (typeof value !== "string") return null;
  if (value !== value.trim() || value !== value.toLowerCase()) return null;
  return /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+\.ts\.net$/.test(value) ? value : null;
}
function matchesTrustedTailnetHost(hostname, trustedHost) {
  return trustedHost !== null && hostname.replace(/\.$/, "").toLowerCase() === trustedHost;
}
function declaredSampleRate(value, field) {
  if (!Number.isInteger(value) || Number(value) < 8e3 || Number(value) > 96e3) {
    throw new Error(`Voice runtime did not declare a valid ${field}.`);
  }
  return Number(value);
}
function decodeBase64Pcm(value) {
  if (typeof value !== "string" || value.length === 0 || value.length > 4 * 1024 * 1024) return null;
  try {
    const binary = atob(value);
    if (binary.length === 0 || binary.length % 2 !== 0) return null;
    const output = new Uint8Array(binary.length);
    for (let index = 0; index < binary.length; index += 1) output[index] = binary.charCodeAt(index);
    return output.buffer;
  } catch {
    return null;
  }
}
function resolveVoiceWebSocketUrl(configured, trustedHostValue, page = window.location) {
  let runtime;
  try {
    runtime = new URL(configured);
  } catch {
    throw new Error("Voice runtime returned an invalid WebSocket URL.");
  }
  if (runtime.username || runtime.password || runtime.pathname !== "/ws") {
    throw new Error("Voice runtime returned an unsafe WebSocket URL.");
  }
  const runtimeIsLoopback = isLoopbackHostname(runtime.hostname);
  const pageIsLoopback = isLoopbackHostname(page.hostname);
  const trustedHost = trustedTailnetHost(trustedHostValue);
  if (runtimeIsLoopback) {
    if (pageIsLoopback && (runtime.protocol === "ws:" || runtime.protocol === "wss:")) return runtime.toString();
    if (!matchesTrustedTailnetHost(page.hostname, trustedHost)) throw new Error("Voice runtime requires the administrator-trusted Tailnet device.");
    return `wss://${websocketAuthority(page.hostname)}:8443/ws${runtime.search}`;
  }
  if (runtime.protocol !== "wss:" || runtime.port !== "8443" || !matchesTrustedTailnetHost(runtime.hostname, trustedHost)) {
    throw new Error("Remote voice runtime must use the administrator-trusted Tailnet device.");
  }
  return runtime.toString();
}
function privateVoiceHttpOrigin(webSocketUrl, trustedHostValue) {
  let runtime;
  try {
    runtime = new URL(webSocketUrl);
  } catch {
    throw new Error("Voice tool approval requires a valid private voice socket.");
  }
  const hostname = runtime.hostname.toLowerCase();
  if (runtime.protocol !== "wss:" || runtime.port !== "8443" || !matchesTrustedTailnetHost(hostname, trustedTailnetHost(trustedHostValue))) {
    throw new Error("Voice tool approval requires the private Tailnet KiroCrew URL.");
  }
  return `https://${websocketAuthority(hostname)}:8443`;
}
function boundedToolProposal(value) {
  if (!value || value.type !== "tool_proposal" || value.readOnly !== true || value.approvalMode !== "allow_once") return null;
  if (typeof value.function !== "string" || !PRIVATE_WEB_TOOLS.has(value.function)) return null;
  if (typeof value.requestID !== "string" || !/^[0-9a-f-]{20,64}$/i.test(value.requestID)) return null;
  if (typeof value.approvalNonce !== "string" || value.approvalNonce.length < 32 || value.approvalNonce.length > 128) return null;
  if (!value.arguments || typeof value.arguments !== "object" || Array.isArray(value.arguments)) return null;
  if (typeof value.expiresAt !== "string" || !Number.isFinite(Date.parse(value.expiresAt)) || Date.parse(value.expiresAt) <= Date.now()) return null;
  if (JSON.stringify(value.arguments).length > 2e3) return null;
  return {
    requestID: value.requestID,
    approvalNonce: value.approvalNonce,
    function: value.function,
    arguments: value.arguments,
    expiresAt: value.expiresAt
  };
}
function voiceSessionIdOf(admitted) {
  const value = admitted?.session?.voiceSessionId;
  return typeof value === "string" && value.length > 0 && value.length <= 300 ? value : null;
}
var liveState = {
  voiceState: "stopped",
  voiceDetail: "Wanda is off.",
  busy: false,
  error: "",
  usage: null,
  sessionSeconds: null,
  pendingTool: null,
  sessionKey: "",
  approvalMode: "ask"
};
var liveListeners = /* @__PURE__ */ new Set();
function patchLive(patch) {
  liveState = { ...liveState, ...patch };
  liveListeners.forEach((listener) => listener());
}
var setVoiceState = (value) => patchLive({ voiceState: value });
var setVoiceDetail = (value) => patchLive({ voiceDetail: value });
var setBusy = (value) => patchLive({ busy: value });
var setError = (value) => patchLive({ error: value });
var setUsage = (value) => patchLive({ usage: value });
var setSessionSeconds = (value) => patchLive({ sessionSeconds: value });
var setPendingTool = (value) => patchLive({ pendingTool: value });
function useLiveState() {
  return useSyncExternalStore(
    (listener) => {
      liveListeners.add(listener);
      return () => {
        liveListeners.delete(listener);
      };
    },
    () => liveState
  );
}
var apiRef = { current: null };
var sessionKeyRef = { current: "" };
var socketRef = { current: null };
var streamRef = { current: null };
var audioRef = { current: null };
var processorRef = { current: null };
var hardTimerRef = { current: null };
var idleTimerRef = { current: null };
var elapsedIntervalRef = { current: null };
var sessionOpenedAtRef = { current: null };
var playbackRateRef = { current: 1 };
var playbackAtRef = { current: 0 };
var heardSpeechRef = { current: false };
var quietMsRef = { current: 0 };
var voiceGenerationRef = { current: 0 };
var activeVoiceRef = { current: null };
var voicePreferencesRef = { current: DEFAULT_VOICE_PREFERENCES };
var inputSampleRateRef = { current: 16e3 };
var outputSampleRateRef = { current: 16e3 };
var trustedTailnetHostRef = { current: null };
var spokenEventAtRef = { current: /* @__PURE__ */ new Map() };
var backgroundRef = { current: false };
var wakeLockSentinel = null;
async function acquireScreenWakeLock() {
  try {
    const wakeLock = navigator.wakeLock;
    if (!wakeLock || typeof wakeLock.request !== "function") return;
    if (wakeLockSentinel && wakeLockSentinel.released !== true) return;
    const sentinel = await wakeLock.request("screen");
    wakeLockSentinel = sentinel;
    sentinel?.addEventListener?.("release", () => {
      if (wakeLockSentinel === sentinel) wakeLockSentinel = null;
    });
  } catch {
  }
}
async function releaseScreenWakeLock() {
  const sentinel = wakeLockSentinel;
  wakeLockSentinel = null;
  try {
    await sentinel?.release?.();
  } catch {
  }
}
var APPROVAL_MODE_KEY = "kirocrew.voice.approvalMode";
var APPROVAL_MODE_HINT = {
  ask: "Ask - every request shows the one-shot review card (default).",
  trust: "Trust - read-only requests are auto-approved until this call ends.",
  yolo: "YOLO - read-only requests are auto-approved and the mode stays on for future calls."
};
function loadStoredApprovalMode() {
  try {
    const stored = window.localStorage.getItem(APPROVAL_MODE_KEY);
    if (stored === "ask" || stored === "trust" || stored === "yolo") return stored;
  } catch {
  }
  return "ask";
}
var storedApprovalMode = "ask";
var trustThisSession = false;
function refreshApprovalMode() {
  patchLive({ approvalMode: trustThisSession ? "trust" : storedApprovalMode });
}
function selectApprovalMode(mode) {
  if (mode === "trust") {
    trustThisSession = true;
  } else {
    trustThisSession = false;
    storedApprovalMode = mode;
    try {
      window.localStorage.setItem(APPROVAL_MODE_KEY, mode);
    } catch {
    }
  }
  refreshApprovalMode();
}
async function submitToolDecision(proposal, decision) {
  const endpoint = `${privateVoiceHttpOrigin(socketRef.current?.url || "", trustedTailnetHostRef.current)}/api/private/v1/tool-proposals/${encodeURIComponent(proposal.requestID)}/decision`;
  const response = await fetch(endpoint, {
    method: "POST",
    mode: "cors",
    credentials: "omit",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    body: JSON.stringify({ approvalNonce: proposal.approvalNonce, decision })
  });
  const value = await response.json().catch(() => ({}));
  if (!response.ok || value.accepted !== true) throw new Error("the exact approval was rejected or expired");
}
async function autoDecideToolProposal(proposal) {
  try {
    await submitToolDecision(proposal, "allow_once");
  } catch (nextError) {
    setError(`Auto-approval failed for the read-only request: ${messageOf(nextError)}`);
    setPendingTool(proposal);
    setVoiceDetail("Review the exact read-only request below. Voice cannot approve it for you.");
  }
}
function resetLiveVoiceSession() {
  if (hardTimerRef.current != null) window.clearTimeout(hardTimerRef.current);
  if (idleTimerRef.current != null) window.clearTimeout(idleTimerRef.current);
  if (elapsedIntervalRef.current != null) window.clearInterval(elapsedIntervalRef.current);
  hardTimerRef.current = null;
  idleTimerRef.current = null;
  elapsedIntervalRef.current = null;
  sessionOpenedAtRef.current = null;
  const socket = socketRef.current;
  socketRef.current = null;
  if (socket && socket.readyState < WebSocket.CLOSING) socket.close(1e3, "test reset");
  processorRef.current?.disconnect();
  processorRef.current = null;
  streamRef.current?.getTracks().forEach((track) => track.stop());
  streamRef.current = null;
  void audioRef.current?.close().catch(() => void 0);
  audioRef.current = null;
  activeVoiceRef.current = null;
  voiceGenerationRef.current += 1;
  storedApprovalMode = "ask";
  trustThisSession = false;
  void releaseScreenWakeLock();
  patchLive({ voiceState: "stopped", voiceDetail: "Wanda is off.", busy: false, error: "", usage: null, sessionSeconds: null, pendingTool: null, sessionKey: "", approvalMode: "ask" });
}
function VoiceOrchestratorControl({ session }) {
  const api = useAppApi();
  const navigate = useNavigate();
  const slot = useMemo(() => slotKey(session.sessionKey), [session.sessionKey]);
  const [tab, setTab] = useState("voice");
  const [profiles, setProfiles] = useState([]);
  const [agentId, setAgentId] = useState("xai-grok-voice-think-fast-2");
  const [maxMinutes, setMaxMinutes] = useState(10);
  const [idleSeconds, setIdleSeconds] = useState(45);
  const live = useLiveState();
  const voiceState = live.voiceState;
  const voiceDetail = live.voiceDetail;
  const [loopInstruction, setLoopInstruction] = useState(DEFAULT_LOOP_INSTRUCTION);
  const [intervalSeconds, setIntervalSeconds] = useState(60);
  const [maxCycles, setMaxCycles] = useState(6);
  const [maxRuntimeMinutes, setMaxRuntimeMinutes] = useState(60);
  const [loop, setLoop] = useState(null);
  const busy = live.busy;
  const error = live.error;
  const usage = live.usage;
  const sessionSeconds = live.sessionSeconds;
  const [playbackRate, setPlaybackRate] = useState(() => loadPlaybackRate());
  const [voiceProfile, setVoiceProfile] = useState(null);
  const [draftVoice, setDraftVoice] = useState("");
  const [draftTools, setDraftTools] = useState(false);
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileMessage, setProfileMessage] = useState("");
  const [qualification, setQualification] = useState("");
  const [phoneCheck, setPhoneCheck] = useState("Not checked in this browser.");
  const pendingTool = live.pendingTool;
  const initiallyBackground = document.visibilityState !== "visible";
  const [isBackground, setIsBackground] = useState(initiallyBackground);
  const loadGenerationRef = useRef(0);
  const iOSBrowser = useMemo(() => isIOSBrowser(), []);
  useEffect(() => {
    apiRef.current = api;
  }, [api]);
  useEffect(() => {
    storedApprovalMode = loadStoredApprovalMode();
    refreshApprovalMode();
  }, []);
  const xaiAgentId = useMemo(() => profiles.find((entry) => entry.provider === "grok" || entry.provider === "xai")?.id || "", [profiles]);
  const load = useCallback(async () => {
    const generation = loadGenerationRef.current + 1;
    const requestedSessionKey = sessionKeyRef.current;
    loadGenerationRef.current = generation;
    setError("");
    try {
      const [catalog, loopValue, configValue, usageValue] = await Promise.all([
        apiRef.current.get(`${APP_API}/voice-agents`),
        apiRef.current.get(`/api/autonudge/slot/${encodeURIComponent(slot)}`),
        apiRef.current.get(`${APP_API}/config`),
        apiRef.current.get(`${APP_API}/usage`).catch(() => null)
      ]);
      if (loadGenerationRef.current !== generation || sessionKeyRef.current !== requestedSessionKey) return;
      if (usageValue?.totals?.voiceMinutes) setUsage({ voiceMinutes: usageValue.totals.voiceMinutes });
      const rows = Array.isArray(catalog?.profiles) ? catalog.profiles : [];
      setProfiles(rows.filter((row) => row.status !== "deprecated" && (row.provider !== "openrouter" || row.id === "openrouter-grok-voice-pipeline")));
      const configured = String(configValue?.config?.voice?.defaultAgentId || "");
      if (rows.some((row) => row.id === configured && row.status !== "deprecated")) setAgentId(configured);
      const current = loopValue?.loop || null;
      setLoop(current);
      if (current) {
        setLoopInstruction(current.message || DEFAULT_LOOP_INSTRUCTION);
        setIntervalSeconds(current.idle_secs || 60);
        setMaxCycles(current.max_cycles || 6);
        setMaxRuntimeMinutes(Math.max(1, Math.round((current.max_runtime_secs || 3600) / 60)));
      }
      const voice = configValue?.config?.voice || {};
      const outputTarget = voice.outputTarget;
      voicePreferencesRef.current = {
        outputTarget: outputTarget === "phone" || outputTarget === "both" || outputTarget === "silent" ? outputTarget : "computer",
        quietHoursStart: typeof voice.quietHoursStart === "string" ? voice.quietHoursStart : DEFAULT_VOICE_PREFERENCES.quietHoursStart,
        quietHoursEnd: typeof voice.quietHoursEnd === "string" ? voice.quietHoursEnd : DEFAULT_VOICE_PREFERENCES.quietHoursEnd,
        proactiveAnnouncements: voice.proactiveAnnouncements !== false
      };
    } catch (nextError) {
      if (loadGenerationRef.current === generation && sessionKeyRef.current === requestedSessionKey) setError(messageOf(nextError));
    }
  }, [slot]);
  const refreshUsage = useCallback(async () => {
    try {
      const value = await apiRef.current.get(`${APP_API}/usage`);
      if (value?.totals?.voiceMinutes) setUsage({ voiceMinutes: value.totals.voiceMinutes });
    } catch {
    }
  }, []);
  const loadVoiceProfile = useCallback(async () => {
    try {
      const value = await apiRef.current.get(`${APP_API}/voice/control`);
      const rows = Array.isArray(value?.speechProviders?.providers) ? value.speechProviders.providers : [];
      const row = rows.find((item) => item?.providerID === "xai") || null;
      setVoiceProfile(row);
      if (row) {
        setDraftVoice(typeof row.voice === "string" ? row.voice : "");
        setDraftTools(row.allowToolProposals === true);
      }
    } catch {
    }
  }, []);
  const refreshQualification = useCallback(async (selectedAgentId) => {
    if (!selectedAgentId) return;
    try {
      const value = await apiRef.current.get(`${APP_API}/voice/runtime-health?agentId=${encodeURIComponent(selectedAgentId)}`);
      if (value?.available) setQualification("qualified");
      else if (value) setQualification(String(value.qualificationReason || value.state || "not qualified").replace(/_/g, " "));
    } catch {
    }
  }, []);
  const saveVoiceProfile = useCallback(async () => {
    const current = voiceProfile;
    if (!current || profileSaving) return;
    const voice = draftVoice || current.voice;
    const changed = voice !== current.voice || draftTools !== current.allowToolProposals;
    setProfileSaving(true);
    setProfileMessage("");
    try {
      const operationID = typeof crypto !== "undefined" && typeof crypto.randomUUID === "function" ? crypto.randomUUID() : `voice-profile-${Date.now()}`;
      const result = await apiRef.current.put(`${APP_API}/voice/providers/xai`, {
        operationID,
        expectedRevision: current.revision || "unconfigured",
        model: current.model,
        voice,
        instructions: current.instructions ?? "",
        enabled: current.enabled === true,
        cloudProcessingAcknowledged: current.cloudProcessingAcknowledged === true,
        allowToolProposals: draftTools
      });
      if (result && result.ok === false) throw new Error(result.reason || "The speech profile was not saved.");
      setProfileMessage(changed ? "Saved. Voice stays paused until one requalification canary runs in Agentic Voice \u2192 Speech Providers \u2192 xAI." : "Saved \u2014 profile unchanged.");
      await loadVoiceProfile();
      void refreshQualification(xaiAgentId);
    } catch (nextError) {
      setProfileMessage(messageOf(nextError));
    } finally {
      setProfileSaving(false);
    }
  }, [draftTools, draftVoice, loadVoiceProfile, profileSaving, refreshQualification, voiceProfile, xaiAgentId]);
  useEffect(() => {
    void load();
  }, [load]);
  useEffect(() => {
    playbackRateRef.current = playbackRate;
  }, [playbackRate]);
  useEffect(() => {
    void loadVoiceProfile();
  }, [loadVoiceProfile]);
  useEffect(() => {
    void refreshQualification(xaiAgentId);
  }, [refreshQualification, xaiAgentId]);
  const setPlaybackRateValue = useCallback((value) => {
    const next = PLAYBACK_RATES.includes(value) ? value : 1;
    setPlaybackRate(next);
    try {
      window.localStorage.setItem(PLAYBACK_RATE_KEY, String(next));
    } catch {
    }
  }, []);
  const clearTimers = useCallback(() => {
    if (hardTimerRef.current != null) window.clearTimeout(hardTimerRef.current);
    if (idleTimerRef.current != null) window.clearTimeout(idleTimerRef.current);
    hardTimerRef.current = null;
    idleTimerRef.current = null;
  }, []);
  const stopVoiceForSession = useCallback(async (sessionKey, reason = "Voice stopped.", reportFailure = true) => {
    void releaseScreenWakeLock();
    if (trustThisSession) {
      trustThisSession = false;
      refreshApprovalMode();
    }
    const ownedVoice = activeVoiceRef.current;
    const voiceSessionId = ownedVoice?.sessionKey === sessionKey ? ownedVoice.voiceSessionId : null;
    const generation = voiceGenerationRef.current + 1;
    voiceGenerationRef.current = generation;
    activeVoiceRef.current = { sessionKey, generation, voiceSessionId };
    clearTimers();
    const socket = socketRef.current;
    socketRef.current = null;
    if (socket && socket.readyState < WebSocket.CLOSING) socket.close(1e3, "user stop");
    processorRef.current?.disconnect();
    processorRef.current = null;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (audioRef.current) await audioRef.current.close().catch(() => void 0);
    audioRef.current = null;
    playbackAtRef.current = 0;
    setBusy(false);
    setVoiceState("stopped");
    setVoiceDetail(reason);
    if (elapsedIntervalRef.current != null) window.clearInterval(elapsedIntervalRef.current);
    elapsedIntervalRef.current = null;
    sessionOpenedAtRef.current = null;
    setSessionSeconds(null);
    setPendingTool(null);
    if (!voiceSessionId) {
      void refreshUsage();
      return;
    }
    try {
      const result = await apiRef.current.post(`${APP_API}/session-control/stop`, { sessionKey, voiceSessionId });
      if (voiceGenerationRef.current !== generation || sessionKeyRef.current !== sessionKey) return;
      if (result?.ok !== true) throw new Error(String(result?.reason || "backend did not confirm the stop"));
      if (result.stopped && result.reservationDisposition === "already-expired-or-finalized") {
        setVoiceDetail(`${reason} The admission reservation had already expired or been finalized.`);
      }
    } catch (nextError) {
      if (reportFailure && voiceGenerationRef.current === generation && sessionKeyRef.current === sessionKey) {
        setVoiceState("uncertain");
        setError(`Local audio stopped, but backend release is unconfirmed: ${messageOf(nextError)}`);
      }
    } finally {
      void refreshUsage();
    }
  }, [clearTimers, refreshUsage]);
  const stopVoice = useCallback((reason = "Voice stopped.", reportFailure = true) => stopVoiceForSession(activeVoiceRef.current?.sessionKey || sessionKeyRef.current, reason, reportFailure), [stopVoiceForSession]);
  useEffect(() => {
    const updateVisibility = () => {
      const next = document.visibilityState !== "visible";
      backgroundRef.current = next;
      setIsBackground(next);
      if (next) return;
      void acquireScreenWakeLock();
      const socket = socketRef.current;
      if (socket && socket.readyState > WebSocket.OPEN && liveState.voiceState !== "stopped") {
        void stopVoiceForSession(activeVoiceRef.current?.sessionKey || sessionKeyRef.current, "Voice connection ended while this device was away.", false);
      }
    };
    updateVisibility();
    document.addEventListener("visibilitychange", updateVisibility);
    return () => document.removeEventListener("visibilitychange", updateVisibility);
  }, [stopVoiceForSession]);
  useLayoutEffect(() => {
    const previousSessionKey = sessionKeyRef.current;
    if (previousSessionKey === session.sessionKey) return;
    loadGenerationRef.current += 1;
    sessionKeyRef.current = session.sessionKey;
  }, [session.sessionKey]);
  const resetIdle = useCallback(() => {
    if (idleTimerRef.current != null) window.clearTimeout(idleTimerRef.current);
    idleTimerRef.current = window.setTimeout(() => {
      void stopVoice("Voice stopped after the idle limit.");
    }, idleSeconds * 1e3);
  }, [idleSeconds, stopVoice]);
  const enqueueReceiptAnnouncement = useCallback((eventType, event) => {
    if (!RECEIPT_EVENT_TYPES.has(eventType)) return;
    const announcement = receiptAnnouncement(eventType);
    const sessionKey = sessionKeyRef.current;
    const owner = activeVoiceRef.current;
    const socket = socketRef.current;
    const preferences = voicePreferencesRef.current;
    const eventKey = eventSessionKey(event);
    if (!announcement || !eventKey || slotKey(eventKey) !== slotKey(sessionKey)) return;
    if (!owner || owner.sessionKey !== sessionKey || owner.generation !== voiceGenerationRef.current) return;
    if (!socket || socket.readyState !== WebSocket.OPEN) return;
    if (iOSBrowser && backgroundRef.current) return;
    if (!preferences.proactiveAnnouncements || isQuietHours(preferences)) return;
    if (!outputAllowsCurrentBrowser(preferences.outputTarget, iOSBrowser)) return;
    const now = Date.now();
    const fingerprint = eventFingerprint(eventType, event);
    const lastAnnouncedAt = spokenEventAtRef.current.get(fingerprint) || 0;
    if (now - lastAnnouncedAt < SPOKEN_EVENT_DEDUPE_MS) return;
    spokenEventAtRef.current.set(fingerprint, now);
    if (spokenEventAtRef.current.size > 64) {
      for (const [key, at] of spokenEventAtRef.current) {
        if (now - at > SPOKEN_EVENT_DEDUPE_MS) spokenEventAtRef.current.delete(key);
      }
    }
    socket.send(JSON.stringify({
      type: "input_text",
      text: announcement
    }));
    socket.send(JSON.stringify({ type: "response.create" }));
  }, [iOSBrowser]);
  useAppEvents("chat_done", (event) => enqueueReceiptAnnouncement("chat_done", event));
  useAppEvents("approval", (event) => enqueueReceiptAnnouncement("approval", event));
  const playPcm = useCallback((buffer, sampleRate = outputSampleRateRef.current) => {
    const context = audioRef.current;
    if (!context || buffer.byteLength < 2 || buffer.byteLength % 2 !== 0) return;
    const values = new Int16Array(buffer);
    const audio = context.createBuffer(1, values.length, sampleRate);
    const channel = audio.getChannelData(0);
    for (let index = 0; index < values.length; index += 1) channel[index] = values[index] / 32768;
    const source = context.createBufferSource();
    source.buffer = audio;
    source.playbackRate.value = playbackRateRef.current;
    source.connect(context.destination);
    const now = context.currentTime;
    playbackAtRef.current = Math.max(playbackAtRef.current, now + 0.03);
    source.start(playbackAtRef.current);
    playbackAtRef.current += audio.duration;
    resetIdle();
  }, [resetIdle]);
  async function startVoice() {
    const sessionKey = sessionKeyRef.current;
    const owner = activeVoiceRef.current;
    if (owner && liveState.voiceState !== "stopped" && owner.sessionKey && owner.sessionKey !== sessionKey) {
      setError("Wanda is already on in another chat. Stop her there first \u2014 she keeps running until you do.");
      return;
    }
    const generation = voiceGenerationRef.current + 1;
    voiceGenerationRef.current = generation;
    activeVoiceRef.current = { sessionKey, generation, voiceSessionId: null };
    setBusy(true);
    setError("");
    setVoiceState("checking");
    setVoiceDetail("Checking the selected runtime\u2026");
    try {
      const origin = window.location.origin;
      if (window.isSecureContext === false || !navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== "function") {
        throw new Error(`Voice needs the microphone, and this browser grants it only on a secure page. This tab is ${origin}. Re-open KiroCrew over its secure link (https, or localhost) and tap again.`);
      }
      let media;
      try {
        media = await navigator.mediaDevices.getUserMedia({
          audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
        });
      } catch (microphoneError) {
        const name = microphoneError instanceof Error ? microphoneError.name : "Error";
        const detail = microphoneError instanceof Error ? microphoneError.message : String(microphoneError);
        throw new Error(`Microphone unavailable (${name}: ${detail}). Page ${origin} \xB7 secure context ${window.isSecureContext}. Allow microphone access for this site in the browser, then tap again.`);
      }
      if (voiceGenerationRef.current !== generation) {
        media.getTracks().forEach((track) => track.stop());
        return;
      }
      streamRef.current = media;
      void acquireScreenWakeLock();
      const context = new AudioContext({ latencyHint: "interactive" });
      audioRef.current = context;
      await context.resume();
      if (voiceGenerationRef.current !== generation) {
        media.getTracks().forEach((track) => track.stop());
        await context.close().catch(() => void 0);
        if (streamRef.current === media) streamRef.current = null;
        if (audioRef.current === context) audioRef.current = null;
        return;
      }
      const admitted = await apiRef.current.post(`${APP_API}/session-control/start`, {
        sessionKey,
        agentId,
        maxMinutes,
        idleSeconds
      });
      const voiceSessionId = voiceSessionIdOf(admitted);
      if (voiceGenerationRef.current !== generation) {
        if (voiceSessionId) {
          await apiRef.current.post(`${APP_API}/session-control/stop`, { sessionKey, voiceSessionId }).catch(() => void 0);
        }
        media.getTracks().forEach((track) => track.stop());
        await context.close().catch(() => void 0);
        if (streamRef.current === media) streamRef.current = null;
        if (audioRef.current === context) audioRef.current = null;
        return;
      }
      activeVoiceRef.current = { sessionKey, generation, voiceSessionId };
      patchLive({ sessionKey });
      void refreshUsage();
      const wire = admitted?.wire;
      inputSampleRateRef.current = declaredSampleRate(wire?.inputSampleRate, "input sample rate");
      outputSampleRateRef.current = declaredSampleRate(wire?.outputSampleRate, "output sample rate");
      trustedTailnetHostRef.current = trustedTailnetHost(wire?.trustedTailnetHost);
      const webSocketUrl = resolveVoiceWebSocketUrl(
        String(admitted?.webSocketUrl || ""),
        trustedTailnetHostRef.current
      );
      const admittedExpiry = Number(admitted?.session?.expiresAt) * 1e3;
      const hardDelay = Number.isFinite(admittedExpiry) ? Math.max(0, Math.min(maxMinutes * 6e4, admittedExpiry - Date.now())) : maxMinutes * 6e4;
      hardTimerRef.current = window.setTimeout(() => {
        if (voiceGenerationRef.current === generation) {
          void stopVoiceForSession(sessionKey, "Voice stopped at the hard session limit.");
        }
      }, hardDelay);
      const socketStartedAt = Date.now();
      const socket = new WebSocket(webSocketUrl);
      socket.binaryType = "arraybuffer";
      socketRef.current = socket;
      heardSpeechRef.current = false;
      quietMsRef.current = 0;
      socket.onopen = () => {
        if (voiceGenerationRef.current !== generation) {
          socket.close(1e3, "start cancelled");
          return;
        }
        void acquireScreenWakeLock();
        setVoiceState("active");
        setVoiceDetail("Listening \xB7 stop is always available.");
        sessionOpenedAtRef.current = Date.now();
        setSessionSeconds(0);
        if (elapsedIntervalRef.current != null) window.clearInterval(elapsedIntervalRef.current);
        elapsedIntervalRef.current = window.setInterval(() => {
          if (sessionOpenedAtRef.current != null) {
            setSessionSeconds(Math.max(0, Math.floor((Date.now() - sessionOpenedAtRef.current) / 1e3)));
          }
        }, 1e3);
        resetIdle();
        const source = context.createMediaStreamSource(media);
        const processor = context.createScriptProcessor(2048, 1, 1);
        const sink = context.createGain();
        sink.gain.value = 0;
        source.connect(processor);
        processor.connect(sink);
        sink.connect(context.destination);
        processorRef.current = processor;
        processor.onaudioprocess = (event) => {
          if (socket.readyState !== WebSocket.OPEN) return;
          const input = event.inputBuffer.getChannelData(0);
          let energy = 0;
          for (let index = 0; index < input.length; index += 1) energy += input[index] * input[index];
          const rms = Math.sqrt(energy / Math.max(1, input.length));
          const durationMs = input.length / context.sampleRate * 1e3;
          if (rms > 0.018) {
            heardSpeechRef.current = true;
            quietMsRef.current = 0;
            resetIdle();
          } else if (heardSpeechRef.current) {
            quietMsRef.current += durationMs;
          }
          socket.send(resampleToPcm16(input, context.sampleRate, inputSampleRateRef.current));
          if (heardSpeechRef.current && quietMsRef.current >= 750) {
            socket.send(JSON.stringify({ type: "input_audio_buffer.commit", pad_partial: true }));
            heardSpeechRef.current = false;
            quietMsRef.current = 0;
          }
        };
      };
      socket.onmessage = (event) => {
        if (voiceGenerationRef.current !== generation) return;
        if (event.data instanceof ArrayBuffer) return playPcm(event.data);
        if (event.data instanceof Blob) return void event.data.arrayBuffer().then((buffer) => {
          if (voiceGenerationRef.current === generation && socketRef.current === socket) playPcm(buffer);
        });
        try {
          const value = JSON.parse(String(event.data));
          if (value.type === "error") {
            const message = String(value.message || value.code || "Voice runtime error");
            if (/no active response found/i.test(message)) {
              setVoiceDetail("Barge-in raced a finished response (harmless).");
            } else {
              setError(message);
            }
          } else if (value.type === "state") {
            const state = String(value.state || "");
            setVoiceDetail(state === "ready" ? "Listening \xB7 runtime ready." : `Runtime \xB7 ${state}`);
          } else if (value.type === "response.output_audio.delta") {
            let sampleRate;
            try {
              sampleRate = declaredSampleRate(value.sample_rate ?? value.sampleRate ?? outputSampleRateRef.current, "output sample rate");
            } catch {
              setError("Voice runtime sent an invalid output sample rate. Playback was stopped for safety.");
              return void stopVoiceForSession(sessionKey, "Voice stopped because output audio was invalid.");
            }
            const pcm = decodeBase64Pcm(value.delta);
            if (!pcm) {
              setError("Voice runtime sent invalid PCM audio. Playback was stopped for safety.");
              return void stopVoiceForSession(sessionKey, "Voice stopped because output audio was invalid.");
            }
            playPcm(pcm, sampleRate);
          } else if (value.type === "tool_proposal") {
            const proposal = boundedToolProposal(value);
            if (proposal) {
              if (liveState.approvalMode !== "ask") {
                setVoiceDetail(`Auto-approved read-only request \xB7 ${proposal.function} (${liveState.approvalMode} mode).`);
                void autoDecideToolProposal(proposal);
              } else {
                setPendingTool(proposal);
                setVoiceDetail("Review the exact read-only request below. Voice cannot approve it for you.");
              }
            } else {
              setError("Voice proposed an unsupported or invalid tool request. Nothing was approved.");
            }
          } else if (value.type === "tool_result") {
            setPendingTool(null);
            setVoiceDetail(`Tool request \xB7 ${String(value.status || "finished")}`);
          }
        } catch {
        }
      };
      socket.onerror = () => {
        if (voiceGenerationRef.current !== generation) return;
        let target = "the voice runtime";
        try {
          const parsed = new URL(webSocketUrl);
          target = `${parsed.hostname}:${parsed.port || (parsed.protocol === "wss:" ? "443" : "80")}`;
        } catch {
        }
        const elapsed = Math.max(0, Date.now() - socketStartedAt);
        setError(`The voice socket could not connect (${target}, ${elapsed}ms, handshake ${socket.readyState === WebSocket.OPEN ? "open" : "not completed"}). Check Agentic Voice and its Tailnet URL.`);
      };
      socket.onclose = () => {
        if (voiceGenerationRef.current === generation && socketRef.current === socket) {
          void stopVoiceForSession(sessionKey, "Voice connection ended.");
        }
      };
    } catch (nextError) {
      if (voiceGenerationRef.current === generation) {
        setError(messageOf(nextError));
        await stopVoiceForSession(sessionKey, "Voice did not start.");
      }
    } finally {
      if (voiceGenerationRef.current === generation) setBusy(false);
    }
  }
  async function decideToolProposal(decision) {
    const proposal = pendingTool;
    if (!proposal) return;
    setBusy(true);
    setError("");
    try {
      await submitToolDecision(proposal, decision);
      setPendingTool(null);
      setVoiceDetail(decision === "allow_once" ? "Allowed once. Waiting for the verified tool receipt and spoken result." : "Declined. The tool was not run.");
    } catch (nextError) {
      setError(`Tool decision failed: ${messageOf(nextError)}`);
    } finally {
      setBusy(false);
    }
  }
  async function addOrSaveLoop() {
    setBusy(true);
    setError("");
    try {
      const body = {
        message: loopInstruction.trim(),
        idle_secs: intervalSeconds,
        max_cycles: maxCycles,
        max_runtime_secs: maxRuntimeMinutes * 60
      };
      const value = loop ? await api.patch(`/api/autonudge/${encodeURIComponent(loop.id)}`, { ...body, active: loop.active }) : await api.post("/api/autonudge", { ...body, slot_key: slot, active: true });
      setLoop(value.loop);
    } catch (nextError) {
      setError(messageOf(nextError));
    } finally {
      setBusy(false);
    }
  }
  async function setLoopActive(active) {
    if (!loop) return;
    setBusy(true);
    setError("");
    try {
      const value = await api.patch(`/api/autonudge/${encodeURIComponent(loop.id)}`, { active });
      setLoop(value.loop);
    } catch (nextError) {
      setError(messageOf(nextError));
    } finally {
      setBusy(false);
    }
  }
  async function clearLoop() {
    if (!loop) return;
    setBusy(true);
    setError("");
    try {
      await api.del(`/api/autonudge/${encodeURIComponent(loop.id)}`);
      setLoop(null);
    } catch (nextError) {
      setError(messageOf(nextError));
    } finally {
      setBusy(false);
    }
  }
  async function testPhonePath() {
    setBusy(true);
    setError("");
    try {
      const value = await api.get("/api/health");
      setPhoneCheck(value?.ok === false ? "Gateway answered, but reported unhealthy." : `This browser reached ${window.location.host}.`);
    } catch (nextError) {
      setPhoneCheck("This browser could not reach the authenticated KiroCrew health route.");
      setError(messageOf(nextError));
    } finally {
      setBusy(false);
    }
  }
  const field = "w-full rounded-md border border-border bg-bg px-2 py-1.5 text-[12px] text-text outline-none focus:border-accent";
  const button = "rounded-md border border-border px-2.5 py-1.5 text-[11px] font-medium disabled:opacity-40";
  const phoneReadiness = iOSBrowser && (voiceState !== "active" || isBackground) ? isBackground ? "Phone is notification-ready. An active call keeps running while this tab is away \u2014 iOS may suspend the microphone on its own, so keep the screen on for a continuous call." : "Phone is ready for tap-to-speak. Start voice yourself; this control never opens the microphone autonomously." : "";
  return /* @__PURE__ */ jsxs("div", { className: "w-[340px] max-w-full max-h-[min(72vh,620px)] overflow-y-auto bg-bg-elevated p-3 text-text", children: [
    /* @__PURE__ */ jsxs("div", { className: "flex items-center justify-between gap-2", children: [
      /* @__PURE__ */ jsxs("div", { children: [
        /* @__PURE__ */ jsx("div", { className: "text-[13px] font-semibold", children: "Wanda" }),
        /* @__PURE__ */ jsx("div", { className: "text-[10px] text-muted truncate max-w-[245px]", children: session.folderName || slot })
      ] }),
      /* @__PURE__ */ jsxs("span", { className: `text-[10px] ${voiceState === "active" ? "text-ok" : "text-muted"}`, children: [
        voiceState,
        voiceState === "active" && sessionSeconds != null ? ` \xB7 ${formatElapsed(sessionSeconds)}` : ""
      ] })
    ] }),
    /* @__PURE__ */ jsx("div", { className: "mt-2 grid grid-cols-4 gap-1 rounded-md bg-bg p-1", children: ["voice", "loops", "safety", "settings"].map((item) => /* @__PURE__ */ jsx("button", { className: `rounded px-2 py-1 text-[11px] capitalize ${tab === item ? "bg-bg-elevated text-text shadow-sm" : "text-muted"}`, onClick: () => setTab(item), children: item }, item)) }),
    tab === "voice" && /* @__PURE__ */ jsxs("div", { className: "mt-3 space-y-3", children: [
      /* @__PURE__ */ jsxs("label", { className: "block text-[11px] text-muted", children: [
        "Voice route",
        /* @__PURE__ */ jsx("select", { className: field, value: agentId, disabled: voiceState === "active", onChange: (event) => setAgentId(event.target.value), children: profiles.map((profile) => /* @__PURE__ */ jsx("option", { value: profile.id, children: profile.label }, profile.id)) })
      ] }),
      /* @__PURE__ */ jsxs("div", { className: "grid grid-cols-2 gap-2", children: [
        /* @__PURE__ */ jsxs("label", { className: "text-[11px] text-muted", children: [
          "Hard limit (min)",
          /* @__PURE__ */ jsx("input", { className: field, type: "number", min: 1, max: 30, value: maxMinutes, onChange: (event) => setMaxMinutes(Math.max(1, Math.min(30, Number(event.target.value) || 1))) })
        ] }),
        /* @__PURE__ */ jsxs("label", { className: "text-[11px] text-muted", children: [
          "Idle stop (sec)",
          /* @__PURE__ */ jsx("input", { className: field, type: "number", min: 10, max: 300, value: idleSeconds, onChange: (event) => setIdleSeconds(Math.max(10, Math.min(300, Number(event.target.value) || 10))) })
        ] })
      ] }),
      /* @__PURE__ */ jsx("div", { className: "rounded-md border border-border bg-bg p-2 text-[11px] text-muted", children: voiceDetail }),
      pendingTool && /* @__PURE__ */ jsxs("div", { className: "rounded-md border border-accent/40 bg-bg p-2 text-[11px]", children: [
        /* @__PURE__ */ jsxs("div", { className: "font-medium text-text", children: [
          "Read-only request \xB7 ",
          pendingTool.function
        ] }),
        /* @__PURE__ */ jsx("code", { className: "mt-1 block max-h-20 overflow-auto whitespace-pre-wrap break-all text-[10px] text-muted", children: JSON.stringify(pendingTool.arguments) }),
        /* @__PURE__ */ jsxs("div", { className: "mt-2 flex gap-2", children: [
          /* @__PURE__ */ jsx("button", { className: `${button} border-accent bg-accent text-white`, disabled: busy, onClick: () => void decideToolProposal("allow_once"), children: "Allow once" }),
          /* @__PURE__ */ jsx("button", { className: `${button} border-danger text-danger`, disabled: busy, onClick: () => void decideToolProposal("decline"), children: "Decline" })
        ] })
      ] }),
      phoneReadiness && /* @__PURE__ */ jsx("div", { className: "rounded-md border border-border bg-bg p-2 text-[11px] text-muted", children: phoneReadiness }),
      /* @__PURE__ */ jsxs("div", { className: "flex gap-2", children: [
        voiceState === "active" ? /* @__PURE__ */ jsx("button", { className: `${button} border-danger text-danger`, disabled: busy, onClick: () => void stopVoice(), children: "Stop voice" }) : /* @__PURE__ */ jsx("button", { className: `${button} border-accent bg-accent text-white`, disabled: busy || !session.sessionKey, onClick: () => void startVoice(), children: iOSBrowser ? "Tap to speak" : "Start voice" }),
        /* @__PURE__ */ jsx("button", { className: button, disabled: busy, onClick: () => void load(), children: "Refresh" })
      ] }),
      usage && /* @__PURE__ */ jsx("div", { className: "text-right text-[10px] tabular-nums text-muted", children: `Voice \xB7 today ${formatUsageMinutes(usage.voiceMinutes.today)} \xB7 7d ${formatUsageMinutes(usage.voiceMinutes.week)} \xB7 30d ${formatUsageMinutes(usage.voiceMinutes.month)}` })
    ] }),
    tab === "loops" && /* @__PURE__ */ jsxs("div", { className: "mt-3 space-y-3", children: [
      /* @__PURE__ */ jsxs("label", { className: "block text-[11px] text-muted", children: [
        "Loop instruction",
        /* @__PURE__ */ jsx("textarea", { className: `${field} min-h-[92px] resize-y`, maxLength: 4e3, value: loopInstruction, onChange: (event) => setLoopInstruction(event.target.value) })
      ] }),
      /* @__PURE__ */ jsxs("div", { className: "grid grid-cols-3 gap-2", children: [
        /* @__PURE__ */ jsxs("label", { className: "text-[10px] text-muted", children: [
          "Idle sec",
          /* @__PURE__ */ jsx("input", { className: field, type: "number", min: 30, max: 86400, value: intervalSeconds, onChange: (event) => setIntervalSeconds(Math.max(30, Math.min(86400, Number(event.target.value) || 60))) })
        ] }),
        /* @__PURE__ */ jsxs("label", { className: "text-[10px] text-muted", children: [
          "Cycles",
          /* @__PURE__ */ jsx("input", { className: field, type: "number", min: 1, max: 100, value: maxCycles, onChange: (event) => setMaxCycles(Math.max(1, Math.min(100, Number(event.target.value) || 1))) })
        ] }),
        /* @__PURE__ */ jsxs("label", { className: "text-[10px] text-muted", children: [
          "Runtime min",
          /* @__PURE__ */ jsx("input", { className: field, type: "number", min: 1, max: 180, value: maxRuntimeMinutes, onChange: (event) => setMaxRuntimeMinutes(Math.max(1, Math.min(180, Number(event.target.value) || 1))) })
        ] })
      ] }),
      /* @__PURE__ */ jsx("div", { className: "rounded-md border border-border bg-bg p-2 text-[11px] text-muted", children: loop ? `${loop.active ? "Running" : "Stopped"} \xB7 cycle ${loop.cycle_count || 0}/${loop.max_cycles || "\u221E"}` : "No loop \xB7 KiroCrew native auto-nudge remains off." }),
      /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap gap-2", children: [
        /* @__PURE__ */ jsx("button", { className: `${button} border-accent bg-accent text-white`, disabled: busy || !loopInstruction.trim(), onClick: () => void addOrSaveLoop(), children: loop ? "Save changes" : "Add & start" }),
        loop && /* @__PURE__ */ jsx("button", { className: button, disabled: busy, onClick: () => void setLoopActive(!loop.active), children: loop.active ? "Stop" : "Start" }),
        loop && /* @__PURE__ */ jsx("button", { className: `${button} border-danger text-danger`, disabled: busy, onClick: () => void clearLoop(), children: "Clear" })
      ] })
    ] }),
    tab === "safety" && /* @__PURE__ */ jsxs("div", { className: "mt-3 space-y-2 text-[11px] text-muted", children: [
      /* @__PURE__ */ jsxs("div", { className: "rounded-md border border-border bg-bg p-2", children: [
        /* @__PURE__ */ jsx("strong", { className: "text-text", children: "Bounded by default." }),
        /* @__PURE__ */ jsx("br", {}),
        "Wanda stops on idle, the hard limit, a lost connection, or the Stop button \u2014 closing this panel, clicking around the chat, switching chats or backgrounding the device does not stop her. Loops use KiroCrew's native cadence, cycle, and wall-clock caps. Her screen wake lock keeps the phone awake while she is on."
      ] }),
      /* @__PURE__ */ jsxs("div", { className: "rounded-md border border-border bg-bg p-2", children: [
        /* @__PURE__ */ jsx("strong", { className: "text-text", children: "No autonomous approvals." }),
        /* @__PURE__ */ jsx("br", {}),
        "Voice may propose tools, but execution remains behind Agentic Voice/KiroCrew exact Allow once or Decline gates."
      ] }),
      /* @__PURE__ */ jsxs("div", { className: "rounded-md border border-border bg-bg p-2", children: [
        /* @__PURE__ */ jsx("strong", { className: "text-text", children: "Phone access." }),
        /* @__PURE__ */ jsx("br", {}),
        "Use a fresh KiroCrew mobile link on the same Tailnet. A working health page proves routing; microphone use still requires Safari permission. On iPhone, set Settings \u2192 Safari \u2192 Microphone to Allow once (or aA \u2192 Website Settings \u2192 Microphone) so she stops asking every time; adding KiroCrew to the Home Screen keeps that grant."
      ] }),
      /* @__PURE__ */ jsxs("div", { className: "flex items-center gap-2", children: [
        /* @__PURE__ */ jsx("button", { className: button, disabled: busy, onClick: () => void testPhonePath(), children: "Test this browser" }),
        /* @__PURE__ */ jsx("span", { className: "text-[10px]", children: phoneCheck })
      ] }),
      /* @__PURE__ */ jsx("code", { className: "block break-all rounded bg-bg p-2 text-[10px]", children: session.cwd || "No workspace path reported" })
    ] }),
    tab === "settings" && /* @__PURE__ */ jsxs("div", { className: "mt-3 space-y-2 text-[11px] text-muted", children: [
      /* @__PURE__ */ jsx("div", { className: "rounded-md border border-border bg-bg p-2", children: /* @__PURE__ */ jsxs("div", { className: "flex items-center justify-between gap-2", children: [
        /* @__PURE__ */ jsxs("span", { children: [
          /* @__PURE__ */ jsx("strong", { className: "text-text", children: "Playback speed." }),
          /* @__PURE__ */ jsx("br", {}),
          "Wanda's voice only; pitch shifts slightly. Applies from the next audio frame."
        ] }),
        /* @__PURE__ */ jsx("select", { "aria-label": "Playback speed", className: field, value: playbackRate, onChange: (event) => setPlaybackRateValue(Number(event.target.value)), children: PLAYBACK_RATES.map((rate) => /* @__PURE__ */ jsxs("option", { value: rate, children: [
          rate,
          "\xD7"
        ] }, rate)) })
      ] }) }),
      /* @__PURE__ */ jsxs("div", { className: "rounded-md border border-border bg-bg p-2", children: [
        /* @__PURE__ */ jsx("strong", { className: "text-text", children: "Voice & tools." }),
        /* @__PURE__ */ jsx("br", {}),
        "The xAI route's own profile: choose one of its built-in voices and whether reviewed tools may be offered for one-shot approval. Saving re-qualifies the route (one short metered canary in Agentic Voice).",
        voiceProfile ? /* @__PURE__ */ jsxs("div", { className: "mt-2 space-y-2", children: [
          /* @__PURE__ */ jsxs("label", { className: "flex items-center justify-between gap-2", children: [
            /* @__PURE__ */ jsx("span", { children: "Voice" }),
            /* @__PURE__ */ jsx("select", { "aria-label": "Voice", className: field, value: draftVoice, onChange: (event) => setDraftVoice(event.target.value), children: (voiceProfile.voiceChoices || []).map((choice) => /* @__PURE__ */ jsx("option", { value: choice, children: choice }, choice)) })
          ] }),
          /* @__PURE__ */ jsxs("label", { className: "flex items-center justify-between gap-2", children: [
            /* @__PURE__ */ jsx("span", { children: "Offer tools (one-shot approval)" }),
            /* @__PURE__ */ jsx("input", { "aria-label": "Tool proposals", type: "checkbox", checked: draftTools, onChange: (event) => setDraftTools(event.target.checked) })
          ] }),
          /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap items-center gap-2", children: [
            /* @__PURE__ */ jsx("button", { className: button, disabled: profileSaving || draftVoice === voiceProfile.voice && draftTools === voiceProfile.allowToolProposals, onClick: () => void saveVoiceProfile(), children: profileSaving ? "Saving\u2026" : "Save voice settings" }),
            /* @__PURE__ */ jsx("button", { className: button, onClick: () => {
              try {
                navigate("/apps/agentic-voice-crew-bridge");
              } catch {
              }
            }, children: "Open full settings" })
          ] }),
          /* @__PURE__ */ jsxs("div", { className: "text-[10px]", children: [
            "Route xAI \xB7 ",
            qualification || "state unknown",
            voiceProfile.credentialConfigured === false ? " \xB7 no saved credential" : ""
          ] })
        ] }) : /* @__PURE__ */ jsx("div", { className: "mt-1 text-[10px]", children: "Loading the xAI speech profile\u2026" }),
        profileMessage && /* @__PURE__ */ jsx("div", { className: "mt-1 text-[10px] text-text", children: profileMessage })
      ] }),
      /* @__PURE__ */ jsxs("div", { className: "rounded-md border border-border bg-bg p-2", children: [
        /* @__PURE__ */ jsx("strong", { className: "text-text", children: "Permission mode." }),
        /* @__PURE__ */ jsx("br", {}),
        "What happens to the reviewed read-only requests her runtime offers. She can never execute anything herself - the model only proposes.",
        /* @__PURE__ */ jsx("div", { className: "mt-2 flex flex-wrap items-center gap-1", children: ["ask", "trust", "yolo"].map((mode) => /* @__PURE__ */ jsx("button", { "aria-pressed": live.approvalMode === mode, className: `${button} capitalize ${live.approvalMode === mode ? "border-accent bg-accent text-white" : ""}`, onClick: () => selectApprovalMode(mode), children: mode }, mode)) }),
        /* @__PURE__ */ jsx("div", { className: "mt-1 text-[10px]", children: APPROVAL_MODE_HINT[live.approvalMode] })
      ] }),
      /* @__PURE__ */ jsxs("div", { className: "rounded-md border border-border bg-bg p-2", children: [
        /* @__PURE__ */ jsx("strong", { className: "text-text", children: "Always true." }),
        /* @__PURE__ */ jsx("br", {}),
        "Every request is one-shot and the reviewed set is read-only. Approvals are exact; nothing else can be requested."
      ] })
    ] }),
    error && /* @__PURE__ */ jsx("div", { role: "alert", className: "mt-3 rounded-md border border-danger/40 bg-danger/10 p-2 text-[11px] text-danger", children: error })
  ] });
}
export {
  VoiceOrchestratorControl as default,
  formatElapsed,
  formatUsageMinutes,
  isQuietHours,
  loadPlaybackRate,
  privateVoiceHttpOrigin,
  receiptAnnouncement,
  resetLiveVoiceSession,
  resolveVoiceWebSocketUrl
};
