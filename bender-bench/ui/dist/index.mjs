import React, { useEffect, useState } from "react";
import { useKiroCrew } from "@kirocrew/app-sdk";
import { Button, EmptyState, PageHeader, Section, StatCard, StatusPill } from "@kirocrew/app-sdk/ui";

const h = React.createElement;

export default function BenderBenchApp() {
  const sdk = useKiroCrew();
  const [state, setState] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState(null);
  const [surgeryCohort, setSurgeryCohort] = useState("pure_svd");
  const [surgeryLayer, setSurgeryLayer] = useState(22);
  const [surgeryAlpha, setSurgeryAlpha] = useState(0.0005);
  const [surgeryResult, setSurgeryResult] = useState(null);

  async function refresh() {
    try {
      const next = await sdk.backend.get("/status");
      setState(next);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh();
    const timer = window.setInterval(refresh, 4000);
    return () => window.clearInterval(timer);
  }, []);

  async function act(label, path, body = {}) {
    setBusy(label);
    setError(null);
    try {
      const res = await sdk.backend.post(path, body);
      if (path === "/simulate_steering") {
        setSurgeryResult(res);
      }
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy("");
    }
  }

  if (loading && !state) {
    return h(EmptyState, {
      title: "Connecting to Bender-Bench Cockpit",
      description: "Querying loopback M4 Max Weight-Space & RSI Swarm daemon at 127.0.0.1:8420."
    });
  }

  const online = Boolean(state && state.cockpit_online);
  const swarm = (state && state.live_swarm) || {};
  const projState = (state && state.project_state) || {};
  const generations = projState.generations || [];
  const logs = (state && state.logs) || [];
  const reports = (state && state.reports) || [];
  const isRunning = Boolean(swarm.is_running);
  const tokens = Number(swarm.tokens_processed || 0);
  const tps = Number(swarm.tokens_per_second || 0).toFixed(1);
  const gen = swarm.current_generation || 0;
  const totalGen = swarm.total_generations || 10;
  const pct = Number(swarm.progress_percent || 0).toFixed(1);
  const activeSuite = String(swarm.active_suite || "aime2024").toUpperCase();

  return h(
    "div",
    { className: "kc-app-page", style: { display: "grid", gap: "18px" } },
    h(PageHeader, {
      eyebrow: "Apple Silicon M4 Max · Loopback 127.0.0.1:8420",
      title: `Bender-Bench · ${projState.project_name || "Proto RSI Swarm"}`,
      description:
        projState.base_architecture ||
        "4-Cohort Parallel Recursive Self-Improvement Swarm, 15-Suite Ground-Truth MLX Evaluator, and Fast Sharded Neural Surgery Kernels.",
      actions: [
        h(StatusPill, {
          key: "online",
          tone: online ? (isRunning ? "success" : "neutral") : "warning",
          label: online ? (isRunning ? `RUNNING · GEN ${gen}/${totalGen}` : "COCKPIT ONLINE") : "COCKPIT OFFLINE"
        }),
        !online
          ? h(
              Button,
              {
                key: "start-cockpit",
                variant: "primary",
                disabled: Boolean(busy),
                onClick: () => act("start-cockpit", "/start_cockpit")
              },
              busy === "start-cockpit" ? "Starting..." : "Start Cockpit Daemon"
            )
          : null,
        h(
          Button,
          {
            key: "switch-proto",
            variant: "secondary",
            disabled: Boolean(busy),
            onClick: () => act("switch-proto", "/select_project", { project_id: "proto" })
          },
          "Proto (Nemotron 3.5)"
        ),
        h(
          Button,
          {
            key: "switch-jimmy",
            variant: "secondary",
            disabled: Boolean(busy),
            onClick: () => act("switch-jimmy", "/select_project", { project_id: "jimmy" })
          },
          "Jimmy (Gemma-4)"
        ),
        h(
          Button,
          {
            key: "conductor",
            variant: "primary",
            onClick: () =>
              sdk.navigation.openChat({
                agent: "bender-bench-conductor",
                folder: "Bender-Bench/Conductor",
                prompt: "Summarize the current Proto 4-Cohort RSI tournament progress, token throughput, and Zero-Regression scorecard findings."
              })
          },
          "Ask Conductor"
        )
      ]
    }),
    error
      ? h(
          "div",
          {
            style: {
              padding: "12px 14px",
              borderRadius: "10px",
              border: "1px solid #d96b63",
              background: "rgba(158, 58, 52, 0.12)",
              fontSize: "13px"
            }
          },
          error
        )
      : null,
    h(
      "div",
      {
        style: {
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
          gap: "12px"
        }
      },
      h(StatCard, {
        label: "Tournament Generation",
        value: `${gen} / ${totalGen} (${pct}%)`,
        hint: `Active Suite: ${activeSuite} · ETA: ${swarm.formatted_eta || "--"}`
      }),
      h(StatCard, {
        label: "Pipeline Tokens Processed",
        value: tokens.toLocaleString(),
        hint: `Throughput: ${tps} tok/s · Sample ${swarm.current_sample_idx || 0}/${swarm.total_samples_in_batch || 0}`
      }),
      h(StatCard, {
        label: "Champion Elo & Leaps",
        value: `${Number(swarm.current_elo || 2239.9).toFixed(1)} Elo`,
        hint: `Champions Crowned: ${swarm.champions_crowned_count ?? 1} · 0.0% Regression Gate`
      }),
      h(StatCard, {
        label: "M4 Max Silicon Envelope",
        value: `${Number(swarm.m4_max_watts || 48.0).toFixed(1)} W`,
        hint: `Peak Memory: ${(Number(swarm.peak_memory_mb || 19296) / 1024).toFixed(1)} GB / 128 GB`
      })
    ),
    h(
      Section,
      {
        title: "Longitudinal 4-Cohort Tournament Ledger",
        description:
          "Two-Stage Funnel (15-sample cohort screening + 50-sample Zero-Regression finalist verification across IFEval, ARC-Challenge, and MATH-500)."
      },
      generations.length === 0
        ? h("p", { style: { fontSize: "13px", opacity: 0.75 } }, "Waiting for generation scorecards...")
        : h(
            "div",
            { style: { display: "grid", gap: "8px" } },
            generations.map((g) =>
              h(
                "div",
                {
                  key: g.generation,
                  style: {
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    padding: "12px 14px",
                    borderRadius: "10px",
                    border: "1px solid var(--kc-border, rgba(128,128,128,0.22))"
                  }
                },
                h(
                  "div",
                  null,
                  h(
                    "div",
                    { style: { fontWeight: 600 } },
                    `Generation ${g.generation} · ${String(g.target_suite || "").toUpperCase()} — ${g.winning_candidate}`
                  ),
                  h(
                    "div",
                    { style: { fontSize: "12px", opacity: 0.78, marginTop: "3px" } },
                    `Base ${(Number(g.baseline_score || 0) * 100).toFixed(1)}% → Champion ${(Number(g.champion_score || 0) * 100).toFixed(1)}% (Cohort: ${g.winning_cohort})`
                  )
                ),
                h(StatusPill, {
                  tone: g.promoted ? "success" : "warning",
                  label: g.promoted ? "CROWNED (0-REG)" : "SHIELDED"
                })
              )
            )
          )
    ),
    h(
      Section,
      {
        title: "Neural Surgery & 4-Cohort Metal Kernel Simulator",
        description:
          "Slices physical safetensors shards in ~2ms and executes orthogonal weight-surgery kernels directly on M4 Max Metal."
      },
      h(
        "div",
        { style: { display: "flex", gap: "10px", flexWrap: "wrap", alignItems: "center", marginBottom: "12px" } },
        h(
          "select",
          {
            value: surgeryCohort,
            onChange: (e) => setSurgeryCohort(e.target.value),
            style: { padding: "8px 12px", borderRadius: "8px", border: "1px solid rgba(128,128,128,0.3)" }
          },
          h("option", { value: "pure_svd" }, "Cohort 1: Pure Plastic Tail SVD"),
          h("option", { value: "pure_dual" }, "Cohort 2: Dual-Circuit Bilinear Procrustes"),
          h("option", { value: "pure_graft" }, "Cohort 3: 128-Neuron Sinkhorn Graft"),
          h("option", { value: "hybrid" }, "Cohort 4: Hybrid Nullspace Crossover")
        ),
        h("input", {
          type: "number",
          value: surgeryLayer,
          min: 0,
          max: 51,
          onChange: (e) => setSurgeryLayer(Number(e.target.value)),
          style: { width: "90px", padding: "8px 10px", borderRadius: "8px", border: "1px solid rgba(128,128,128,0.3)" }
        }),
        h(
          Button,
          {
            variant: "primary",
            disabled: Boolean(busy),
            onClick: () =>
              act("simulate-kernel", "/simulate_steering", {
                cohort: surgeryCohort,
                layer: surgeryLayer,
                module: "mixer.shared_experts.down_proj",
                alpha: surgeryAlpha,
                rank: 16,
                nullspace_projected: true
              })
          },
          busy === "simulate-kernel" ? "Executing Metal Kernel..." : "Execute Physical MLX Kernel"
        )
      ),
      surgeryResult
        ? h(
            "pre",
            {
              style: {
                padding: "12px",
                borderRadius: "10px",
                background: "#1c201b",
                color: "#dce3d4",
                fontSize: "12px",
                overflowX: "auto"
              }
            },
            JSON.stringify(surgeryResult, null, 2)
          )
        : null
    ),
    h(
      Section,
      {
        title: "Live Activity Log Stream",
        description: `Streaming from ledger/${projState.active_project || "proto"}_live.log (${swarm.current_step_name || "Active"})`
      },
      h(
        "pre",
        {
          style: {
            margin: 0,
            maxHeight: "260px",
            overflow: "auto",
            padding: "14px",
            borderRadius: "10px",
            background: "#1c201b",
            color: "#dce3d4",
            fontSize: "12px",
            lineHeight: 1.55
          }
        },
        logs.length ? logs.slice(-30).join("\n") : "Waiting for live swarm activity log lines..."
      )
    ),
    h(
      Section,
      {
        title: "Organized Empirical Reports & Dossiers",
        description: `Structured repository artifacts (${reports.length} indexed across reports/proto, reports/jimmy_4b, and outputs/).`
      },
      h(
        "div",
        { style: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: "8px" } },
        reports.slice(0, 9).map((r) =>
          h(
            "div",
            {
              key: r.name + r.category,
              style: {
                padding: "10px 12px",
                borderRadius: "8px",
                border: "1px solid var(--kc-border, rgba(128,128,128,0.22))",
                fontSize: "12.5px"
              }
            },
            h("div", { style: { fontSize: "10.5px", opacity: 0.7, textTransform: "uppercase" } }, `${r.category} · ${r.type || "DOC"}`),
            h("div", { style: { fontWeight: 600, marginTop: "2px" } }, r.name)
          )
        )
      )
    )
  );
}
