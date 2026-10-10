// src/App.tsx
import { useAppApi, useNavBadge } from "@kirocrew/app-sdk";
import { Badge, Btn, Card, CardTitle, EmptyState, PageHeader, StatCard } from "@kirocrew/app-sdk/ui";
import { useCallback, useEffect, useMemo, useState } from "react";
import { jsx, jsxs } from "react/jsx-runtime";
var API = "/apps/aws-operations/api";
var severityBadge = {
  critical: "danger",
  high: "danger",
  medium: "warn",
  low: "muted",
  info: "muted"
};
function formatKey(value) {
  return value.replace(/([a-z])([A-Z])/g, "$1 $2").replace(/^./, (letter) => letter.toUpperCase());
}
function formatMoney(amount, unit = "USD") {
  if (amount === void 0) return "-";
  try {
    return new Intl.NumberFormat(void 0, { style: "currency", currency: unit, maximumFractionDigits: 2 }).format(amount);
  } catch {
    return `${new Intl.NumberFormat(void 0, { maximumFractionDigits: 2 }).format(amount)} ${unit}`;
  }
}
function formatDate(value) {
  return value ? new Date(value).toLocaleString() : "Unavailable";
}
function AwsOperations() {
  const api = useAppApi();
  const setBadge = useNavBadge();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [error, setError] = useState("");
  const load = useCallback(async (refresh = false) => {
    refresh ? setScanning(true) : setLoading(true);
    setError("");
    try {
      const payload = refresh ? await api.post(`${API}/scan`, {}) : await api.get(`${API}/report`);
      setReport(payload);
    } catch (_error) {
      setError(refresh ? "The read-only AWS scan is unavailable. No account change was attempted." : "The saved AWS report is unavailable. No scan was requested.");
    } finally {
      setLoading(false);
      setScanning(false);
    }
  }, [api]);
  useEffect(() => {
    void load(false);
  }, [load]);
  useEffect(() => {
    setBadge(report?.state === "current" && report.attentionCount ? String(report.attentionCount) : null);
    return () => setBadge(null);
  }, [report?.attentionCount, report?.state, setBadge]);
  const inventoryTotal = useMemo(
    () => Object.values(report?.inventory || {}).reduce((total, value) => total + value, 0),
    [report?.inventory]
  );
  const incomplete = report?.coverage.filter((item) => item.status === "unavailable").length || 0;
  const oldestKey = Math.max(-1, ...(report?.accessKeys || []).map((key) => key.ageDays ?? -1));
  const topBudget = (report?.budgets || []).reduce((top, budget) => !top || budget.actualAmount > top.actualAmount ? budget : top, null);
  const hasScan = Boolean(report?.generatedAt);
  return /* @__PURE__ */ jsxs("div", { className: "mx-auto max-w-6xl space-y-5 p-5 md:p-8", children: [
    /* @__PURE__ */ jsx(
      PageHeader,
      {
        title: "AWS Operations",
        subtitle: "User-requested read-only posture and exposure checks for the account and Regions in the app settings",
        actions: /* @__PURE__ */ jsx(Btn, { onClick: () => void load(true), disabled: scanning, children: scanning ? "Scanning..." : "Scan now" })
      }
    ),
    report?.state === "stale" && /* @__PURE__ */ jsx("div", { className: "rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 text-sm text-text", role: "status", children: "This saved report is over 24 hours old. Its findings and totals may have changed. Select Scan now to check again." }),
    report?.state === "not_scanned" && /* @__PURE__ */ jsx("div", { className: "rounded-xl border border-border bg-bg-elevated p-4 text-sm text-muted", role: "status", children: "No AWS scan has completed. Select Scan now to request a read-only check." }),
    /* @__PURE__ */ jsxs("div", { className: "grid gap-3 sm:grid-cols-2 lg:grid-cols-4", children: [
      /* @__PURE__ */ jsx(StatCard, { label: "Attention", value: hasScan ? report?.attentionCount ?? "-" : "-", detail: report?.state === "stale" ? "Saved result over 24 hours old" : "Findings from the last scan" }),
      /* @__PURE__ */ jsx(StatCard, { label: "Credits remaining", value: report?.plan ? formatMoney(report.plan.remainingAmount, report.plan.unit) : "-", detail: report?.plan ? `${report.plan.type} / ${report.plan.status}` : "Free Plan readback unavailable" }),
      /* @__PURE__ */ jsx(StatCard, { label: "Budget spend", value: hasScan && topBudget ? formatMoney(topBudget.actualAmount, topBudget.unit) : "-", detail: `highest of ${report?.budgets?.length || 0} monitored budget(s); budgets overlap, so they are not summed` }),
      /* @__PURE__ */ jsx(StatCard, { label: "Oldest access key", value: oldestKey >= 0 ? `${oldestKey}d` : "-", detail: "Metadata only; no key IDs or secrets" })
    ] }),
    /* @__PURE__ */ jsxs(Card, { className: "overflow-hidden border-l-4 border-l-emerald-500", children: [
      /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap items-start justify-between gap-3", children: [
        /* @__PURE__ */ jsxs("div", { children: [
          /* @__PURE__ */ jsx(CardTitle, { children: "Financial boundary" }),
          /* @__PURE__ */ jsx("p", { className: "mt-1 text-sm text-muted", children: "Free Plan and AWS Budgets metadata. Cost Explorer is never queried." })
        ] }),
        report?.plan && /* @__PURE__ */ jsxs(Badge, { variant: report.plan.type === "FREE" && report.plan.status === "ACTIVE" ? "ok" : "danger", children: [
          report.plan.type,
          " / ",
          report.plan.status
        ] })
      ] }),
      /* @__PURE__ */ jsxs("div", { className: "mt-4 grid gap-3 md:grid-cols-[0.8fr_1.2fr]", children: [
        /* @__PURE__ */ jsxs("div", { className: "rounded-xl border border-border bg-bg-elevated p-4", children: [
          /* @__PURE__ */ jsx("div", { className: "text-xs font-semibold uppercase tracking-wide text-muted", children: "Remaining credits" }),
          /* @__PURE__ */ jsx("div", { className: "mt-2 text-3xl font-semibold text-text", children: report?.plan ? formatMoney(report.plan.remainingAmount, report.plan.unit) : "-" }),
          /* @__PURE__ */ jsxs("div", { className: "mt-2 text-xs text-muted", children: [
            "Expires ",
            formatDate(report?.plan?.expirationDate)
          ] })
        ] }),
        /* @__PURE__ */ jsxs("div", { className: "grid gap-2", children: [
          (report?.budgets || []).map((budget) => /* @__PURE__ */ jsxs("div", { className: "rounded-xl border border-border p-4", children: [
            /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap items-center justify-between gap-2", children: [
              /* @__PURE__ */ jsx("span", { className: "font-semibold text-text", children: budget.name }),
              /* @__PURE__ */ jsxs(Badge, { variant: budget.subscriberCount === null ? "warn" : budget.subscriberCount > 0 ? "ok" : "danger", children: [
                budget.subscriberCount ?? "?",
                " recipient(s)"
              ] })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "mt-2 text-sm text-muted", children: [
              formatMoney(budget.actualAmount, budget.unit),
              " of ",
              formatMoney(budget.limitAmount, budget.unit),
              " used",
              budget.percentUsed !== null ? ` (${budget.percentUsed}%)` : ""
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "mt-2 text-xs text-muted", children: [
              budget.notifications.length,
              " threshold notification(s) / ",
              budget.timeUnit.toLowerCase()
            ] })
          ] }, budget.name)),
          hasScan && (report?.budgets || []).length === 0 && /* @__PURE__ */ jsx("p", { className: "text-sm text-muted", children: "No AWS Budget metadata was returned." })
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsxs(Card, { className: "overflow-hidden border-l-4 border-l-amber-500", children: [
      /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap items-start justify-between gap-3", children: [
        /* @__PURE__ */ jsxs("div", { children: [
          /* @__PURE__ */ jsxs(CardTitle, { children: [
            "Attention! (",
            hasScan ? report?.attentionCount ?? 0 : "-",
            ")"
          ] }),
          /* @__PURE__ */ jsx("p", { className: "mt-1 text-sm text-muted", children: "User-requested metadata checks. Paid services are never enabled." })
        ] }),
        /* @__PURE__ */ jsxs("div", { className: "flex gap-2", children: [
          /* @__PURE__ */ jsx(Badge, { variant: report?.state === "current" ? "ok" : "warn", children: report?.profile || "profile not set" }),
          /* @__PURE__ */ jsx(Badge, { variant: "muted", children: report?.region || "Region not set" })
        ] })
      ] }),
      loading && /* @__PURE__ */ jsx("div", { className: "mt-5 text-sm text-muted", children: "Loading the latest cached report..." }),
      error && /* @__PURE__ */ jsx("div", { className: "mt-5 rounded-lg border border-danger/30 bg-danger/5 p-4 text-sm text-danger", children: error }),
      !loading && !error && report?.state === "current" && report.findings.length === 0 && /* @__PURE__ */ jsx("div", { className: "mt-5", children: /* @__PURE__ */ jsx(EmptyState, { title: "No actionable findings", description: "No issue was found in the checks that completed. This is not a complete security guarantee." }) }),
      !loading && report?.findings.length ? /* @__PURE__ */ jsx("div", { className: "mt-5 grid gap-3", children: report.findings.map((finding, index) => /* @__PURE__ */ jsxs("div", { className: "rounded-xl border border-border bg-bg-elevated p-4", children: [
        /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap items-center gap-2", children: [
          /* @__PURE__ */ jsx(Badge, { variant: severityBadge[finding.severity], children: finding.severity }),
          /* @__PURE__ */ jsx("span", { className: "text-xs font-semibold uppercase tracking-wide text-muted", children: finding.service }),
          finding.resource && /* @__PURE__ */ jsx("span", { className: "font-mono text-xs text-muted", children: finding.resource })
        ] }),
        /* @__PURE__ */ jsx("div", { className: "mt-2 font-semibold text-text", children: finding.title }),
        /* @__PURE__ */ jsx("p", { className: "mt-1 text-sm leading-relaxed text-muted", children: finding.detail })
      ] }, `${finding.id}:${finding.resource || ""}:${index}`)) }) : null
    ] }),
    /* @__PURE__ */ jsxs("div", { className: "grid gap-4 lg:grid-cols-2", children: [
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsx(CardTitle, { children: "Regional inventory" }),
        /* @__PURE__ */ jsxs("div", { className: "mt-4 grid grid-cols-2 gap-2", children: [
          Object.entries(report?.inventory || {}).map(([key, value]) => /* @__PURE__ */ jsxs("div", { className: "rounded-lg border border-border p-3", children: [
            /* @__PURE__ */ jsx("div", { className: "text-xl font-semibold text-text", children: value }),
            /* @__PURE__ */ jsx("div", { className: "mt-1 text-xs text-muted", children: formatKey(key) })
          ] }, key)),
          report && Object.keys(report.inventory).length === 0 && /* @__PURE__ */ jsx("p", { className: "text-sm text-muted", children: "No inventory readback yet." })
        ] })
      ] }),
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsx(CardTitle, { children: "Coverage" }),
        /* @__PURE__ */ jsxs("div", { className: "mt-4 flex flex-wrap gap-2", children: [
          (report?.coverage || []).map((item) => /* @__PURE__ */ jsxs(Badge, { variant: item.status === "unavailable" ? "warn" : item.status === "checked" ? "ok" : "muted", children: [
            item.service,
            ": ",
            item.status
          ] }, item.service)),
          report && report.coverage.length === 0 && /* @__PURE__ */ jsx("p", { className: "text-sm text-muted", children: "No service checks completed." })
        ] }),
        /* @__PURE__ */ jsx("div", { className: "mt-5 space-y-2 border-t border-border pt-4", children: (report?.limitations || []).map((item) => /* @__PURE__ */ jsx("p", { className: "text-xs leading-relaxed text-muted", children: item }, item)) })
      ] })
    ] }),
    /* @__PURE__ */ jsxs("div", { className: "grid gap-4 lg:grid-cols-2", children: [
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsx(CardTitle, { children: "Credential age" }),
        /* @__PURE__ */ jsx("p", { className: "mt-1 text-xs text-muted", children: "IAM metadata only. Access-key identifiers and secrets are excluded." }),
        /* @__PURE__ */ jsxs("div", { className: "mt-4 grid gap-2", children: [
          (report?.accessKeys || []).map((key, index) => /* @__PURE__ */ jsxs("div", { className: "flex items-center justify-between gap-3 rounded-lg border border-border p-3", children: [
            /* @__PURE__ */ jsxs("div", { children: [
              /* @__PURE__ */ jsx("div", { className: "font-semibold text-text", children: key.user }),
              /* @__PURE__ */ jsxs("div", { className: "mt-1 text-xs text-muted", children: [
                "Created ",
                formatDate(key.createdAt)
              ] })
            ] }),
            /* @__PURE__ */ jsxs(Badge, { variant: key.status === "Active" && (key.ageDays ?? 0) >= 90 ? "danger" : "ok", children: [
              key.ageDays ?? "?",
              " days / ",
              key.status
            ] })
          ] }, `${key.user}:${index}`)),
          report && (report.accessKeys || []).length === 0 && /* @__PURE__ */ jsx("p", { className: "text-sm text-muted", children: "No access-key metadata was returned." })
        ] })
      ] }),
      /* @__PURE__ */ jsxs(Card, { children: [
        /* @__PURE__ */ jsxs("div", { className: "flex items-center justify-between gap-3", children: [
          /* @__PURE__ */ jsx(CardTitle, { children: "Recent management activity" }),
          /* @__PURE__ */ jsx(Badge, { variant: "muted", children: "CloudTrail Event History" })
        ] }),
        /* @__PURE__ */ jsx("p", { className: "mt-1 text-xs text-muted", children: "Latest 20 sanitized regional events. Raw event payloads are never returned." }),
        /* @__PURE__ */ jsxs("div", { className: "mt-4 max-h-96 space-y-2 overflow-auto pr-1", children: [
          (report?.recentEvents || []).map((event, index) => /* @__PURE__ */ jsxs("div", { className: "rounded-lg border border-border p-3", children: [
            /* @__PURE__ */ jsxs("div", { className: "flex flex-wrap items-center gap-2", children: [
              /* @__PURE__ */ jsx("span", { className: "font-semibold text-text", children: event.name }),
              /* @__PURE__ */ jsx(Badge, { variant: event.readOnly === false ? "warn" : "muted", children: event.readOnly === false ? "write event" : event.readOnly === true ? "read event" : "unknown" })
            ] }),
            /* @__PURE__ */ jsxs("div", { className: "mt-1 text-xs text-muted", children: [
              event.source,
              " / ",
              event.user,
              " / ",
              formatDate(event.time)
            ] }),
            event.resources.length > 0 && /* @__PURE__ */ jsx("div", { className: "mt-1 truncate font-mono text-xs text-muted", children: event.resources.join(", ") })
          ] }, `${event.time}:${event.name}:${index}`)),
          hasScan && (report?.recentEvents || []).length === 0 && /* @__PURE__ */ jsx("p", { className: "text-sm text-muted", children: "No recent regional management events were returned." })
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsxs("div", { className: "text-xs text-muted", children: [
      report?.generatedAt ? `Last scan: ${new Date(report.generatedAt).toLocaleString()}` : "No authenticated scan has completed.",
      report?.account ? ` Account: ${report.account}` : "",
      report ? ` Inventory: ${inventoryTotal}. Coverage gaps: ${incomplete}.` : ""
    ] })
  ] });
}
export {
  AwsOperations as default
};
