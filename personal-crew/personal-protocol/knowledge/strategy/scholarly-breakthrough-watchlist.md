# Scholarly Breakthrough Watchlist & Opportunity Radar

**Status:** Operational portfolio and deployment plan; runtime is implemented and external effects remain fail-closed  
**Date:** 2026-08-22  
**Scope:** arXiv-centered discovery for AI, agents, mathematics, computing, scientific AI, quantum, climate/Earth systems, environmental intelligence, neuroscience, robotics, complex systems, information theory, and adjacent fields  
**Implementation boundary:** Extend the existing scholarly-watchlist/arXiv capability later; do not create a second scholarly skill family.

## Executive decision

Adopt the following portfolio for the next implementation phase:

1. **Activate all Tier 1 areas** as the frequent, high-signal research portfolio.
2. **Activate all Tier 2 areas except materials science and protein/biological research for now.** Quantum information, climate/Earth systems/environmental intelligence, neuroscience/cognition, scientific AI, robotics/control, complex systems, information networks, information theory, and mathematical/theoretical AI remain in scope.
3. **Activate all Tier 3 areas except astronomy, space systems, and scientific instrumentation.** Where a Tier 3 field is promoted into Tier 2 because it has unusually strong crossover value, it remains included once, under its higher-priority watchlist.
4. Keep the excluded fields as **documented horizon watches**, not as daily feeds. This preserves optionality without consuming the attention budget.
5. Add a second layer to paper discovery: not only “is this relevant?” but also “what capability, combination, business, or scientific program could this make possible?”

This is a synthesis from the official arXiv taxonomy, arXiv API guidance, representative surveys, and a portfolio-design review. It is not a claim that every preprint is correct or that every promising paper becomes a business. The system should surface opportunities for human review, not turn arXiv metadata into automatic truth.

### Research method used for this proposal

Five independent research passes were used before consolidating the plan:

- official arXiv taxonomy and query-field mapping;
- historical ecosystem patterns around enabling papers and their follow-on layers;
- watchlist schema, cadence, caps, review states, and Buzz routing;
- frontier-field assessment for quantum, climate/Earth systems, neuroscience, scientific AI, robotics, complex systems, information theory, and mathematical AI;
- portfolio critique focused on noise, evidence, provenance, deferred areas, and stop rules.

The resulting recommendations are intentionally conservative at the publication boundary and expansive at the discovery boundary: notice broadly, verify narrowly, and publish only reviewed opportunity cards.

## Why this portfolio is worth keeping

The current watchlist can find bounded arXiv publication metadata. The missing layer is a deliberate **breakthrough radar** that looks for enabling capabilities and cross-domain combinations before they become obvious products or established subfields.

The best opportunities often appear in a sequence:

```text
new primitive or insight
        -> cheaper / faster / more capable capability
        -> reproducible implementation and follow-on work
        -> infrastructure, tooling, or workflow
        -> scientific application or product category
        -> community, visibility, and distribution
```

The Transformer paper is a useful mental model for this pattern: an enabling architecture becomes much more valuable when implementations, scaling methods, datasets, tooling, evaluation, applications, and communities compound around it. The exact outcome cannot be predicted from one paper, so the watchlist should track the whole sequence rather than only counting citations or likes.

The practical goal is to avoid missing:

- a new method that makes a difficult class of agent, simulation, or reasoning task tractable;
- a bridge between fields, such as AI plus climate modeling or neuroscience plus memory architectures;
- a paper whose released code, dataset, model, benchmark, or license makes experimentation unusually cheap;
- an overlooked enabling layer that could support multiple applications;
- a scientific result that is not immediately commercial but could create a new tool, dataset, benchmark, or research program.

## Current implementation state

The existing arXiv scholarly-watchlist capability has been expanded rather than
duplicated. The active portfolio, review funnel, per-paper archive format,
aggregate read surface, daily automation, and reviewed Buzz outbox are implemented
in the Protocol/LifeOS runtime.

- Active scope: all Tier 1; Tier 2 except materials science and protein/biological research; Tier 3 except astronomy, space systems, and scientific instrumentation.
- Paper agents: gateway-only, tainted-content readers with no shell, filesystem, browser, connector, or arbitrary-tool operations.
- Archive gate: human review plus explicit reason, encrypted runtime, live-network activation, Source Verifier grant, and approved PDF-only provider.
- Local runtime: schedule/control and review queue.
- Buzz: reviewed digest outbox; external sending remains disabled until deliberate credentials and channel configuration are supplied.
- Evidence: the real arXiv PDF canary and the current redacted Buzz readback are recorded in the Protocol verification report and `readback.v2.json`.

The operational rule is: discover broadly, quarantine and verify external content,
review locally, archive only approved papers, and deliver only reviewed digests
to Buzz.

### What the Transformer example teaches us

The Transformer is not important here because every new paper should be compared with it. It is useful because it shows the shape of an enabling ecosystem. The original [Transformer paper](https://arxiv.org/abs/1706.03762) changed a core sequence-processing constraint and exposed a reusable interface. Follow-on work then moved through several layers:

| Layer | Example follow-on | Opportunity created |
|---|---|---|
| Reusable implementation | Tensor2Tensor packaged training, datasets, distributed execution, and model/data swapping: [repository](https://github.com/tensorflow/tensor2tensor) | Lowered time-to-first-experiment and made the primitive easier to adopt. |
| Transfer to new tasks/modalities | BERT applied pretraining plus task adaptation; GPT-3 demonstrated few-shot prompting; ViT transferred the architecture to vision: [BERT](https://arxiv.org/abs/1810.04805), [GPT-3](https://papers.neurips.cc/paper/2020/hash/1457c0d6bfcb4967418bfb8ac142f64a-Abstract.html), [ViT](https://arxiv.org/abs/2010.11929) | Created model families, fine-tuning, prompting, data, evaluation, and application layers. |
| Infrastructure | FlashAttention improved the memory/attention bottleneck: [paper](https://proceedings.neurips.cc/paper_files/paper/2022/file/67d57c32e20fd0a7a302cb81d36e40d5-Paper-Conference.pdf), [repository](https://github.com/Dao-AILab/flash-attention) | Created kernels, serving, compiler, hardware, and optimization work around the original primitive. |
| Product/distribution | APIs, hosted inference, model hubs, safety tooling, enterprise integrations, and education | Turned a research primitive into a broad ecosystem. |

The same pattern appears in other domains: ResNet made deep optimization more tractable; diffusion models exposed a generation/conditioning ecosystem; AlphaFold connected prediction to databases and experimental workflows; CRISPR connected a programmable mechanism to protocols, screening, delivery, manufacturing, and regulation. These are historical examples for the radar, not reasons to activate deferred biology or materials feeds.

The reusable early signal is therefore:

> **Step-change in capability or cost + reproducible artifact + composable interface + independent follow-on use + a newly visible bottleneck.**

This is an inference from those cases, not a law of innovation.

## Scope assumptions

The earlier tier lists are not present as a machine-readable file in the workspace, so this document treats the user's latest wording as the source of truth:

| Scope | Decision |
|---|---|
| Tier 1 | All active and frequent. |
| Tier 2 | All active except materials science and protein/biological research for now. Keep quantum, climate/Earth/environment, neuroscience, and other cross-disciplinary fields. |
| Tier 3 | All active or normal-horizon except astronomy, space systems, and scientific instrumentation. Promote high-crossover subjects to Tier 2 rather than duplicating them. |
| Materials science | Deferred, documented, horizon-only. |
| Protein/biological design | Deferred, documented, horizon-only. |
| Astronomy, space systems, scientific instrumentation | Deferred, documented, horizon-only. |

“Protein/biological research” is interpreted narrowly as protein engineering, molecular design, and biological-design programs. Neuroscience/cognition remains active because the requested scope explicitly keeps it and because it has a direct conceptual connection to memory, planning, representation, learning, and embodied intelligence.

### Keep portfolio tiers separate from trust and permissions

“Tier 1/2/3” here means **research priority and polling cadence only**. It must not be reused for:

- evidence quality (`preprint`, `peer-reviewed`, `reproduced`);
- urgency (`routine`, `next-review`, `integrity-flagged`);
- review depth (`intake`, `second-look`, `deep review`, `reproduction`);
- action authorization (read-only research, drafting, shared publication, external write, or high-risk action).

This distinction matters because a Tier 1 preprint can still have low evidence, and a Tier 3 paper can contain a valuable method. “Activate” means “eligible for future authorized operation in the proposed portfolio,” not “enable live network access or automatic knowledge publication.”

## Taxonomy foundation

arXiv is not a complete map of science, but its subject taxonomy provides a useful first routing layer. The official [arXiv category taxonomy](https://arxiv.org/category_taxonomy) separates neighboring subjects that are easy to conflate in a keyword-only search. Examples relevant to this plan include:

- `cs.AI` for artificial intelligence, with separate categories for machine learning, language, robotics, multiagent systems, and related areas;
- `cs.MA` for multiagent systems and `cs.GT` for game theory and mechanism design;
- `cs.LO`, `math.LO`, `math.OC`, `math.NA`, `math.CO`, `math.DS`, `math.PR`, and `math.ST` for logic, optimization/control, numerical analysis, combinatorics, dynamical systems, probability, and statistics;
- `cs.CR`, `cs.CY`, and `cs.SI` for security, computing/society, and social/information networks;
- `cs.CE`, `physics.comp-ph`, `physics.flu-dyn`, `physics.ao-ph`, and `physics.geo-ph` for computational science, computational physics, fluid dynamics, atmospheric/oceanic physics, and geophysics;
- `quant-ph`, `math.QA`, and `cs.ET` for quantum information, quantum algebra, and emerging technologies;
- `q-bio.NC`, `cs.NE`, and `cs.HC` for neurons/cognition, neural/evolutionary computation, and human-computer interaction;
- `nlin.AO`, `nlin.CD`, `physics.stat-mech`, and `physics.soc-ph` for adaptation, dynamical systems, statistical mechanics, and collective/social phenomena.

The [arXiv API manual](https://info.arxiv.org/help/api/user-manual.html) supports fielded searches such as title (`ti`), author (`au`), abstract (`abs`), category (`cat`), and all-fields (`all`), Boolean expressions, bounded result counts, and sorting by relevance or submission/update date. The implementation should use small, refined queries rather than one enormous query, and should preserve the exact query and retrieval timestamp in every run record.

## Active research portfolio

The tables below are the proposed operational watchlists. A category is a routing hint, not a guarantee of quality. Each watchlist should combine category filters with a small number of concept groups and exclusions.

### Tier 1 — frequent, high-signal

| Watchlist | arXiv categories | Query concepts | Why it matters | Possible outcomes |
|---|---|---|---|---|
| Agentic AI and multiagent systems | `cs.AI`, `cs.MA`, `cs.LG`, `cs.CL`, `cs.HC` | `tool use`, `planning`, `memory`, `long-horizon`, `world model`, `multi-agent`, `coordination`, `self-improvement`, `agent evaluation` | Directly relevant to the local agent runtime, Buzz, Codex harnesses, workflows, and autonomous research. | Agent runtimes, evaluation systems, orchestration, workflow products, coordination protocols, new research agents, safer tool-use patterns. |
| Mathematical and theoretical AI | `math.LO`, `cs.LO`, `math.OC`, `math.NA`, `stat.TH`, `cs.CC`, `cs.DM`, `cs.IT` | `autoformalization`, `theorem proving`, `program synthesis`, `formal verification`, `algorithmic reasoning`, `causal reasoning`, `complexity`, `optimization` | Theory often reveals capability limits, better algorithms, verifiable reasoning, and cheaper computation before product language catches up. | Formal-reasoning tools, verified agent actions, theorem/proof systems, algorithmic improvements, evaluation and education products. |
| Efficient AI systems and new compute | `cs.AR`, `cs.DC`, `cs.OS`, `cs.PF`, `cs.ET`, `eess.SP` | `quantization`, `sparsity`, `low power`, `in-memory`, `photonic`, `neuromorphic`, `accelerator`, `efficient inference`, `on-device` | A capability that becomes cheaper, faster, or local changes which products and agents are practical. | Local/private inference, agent appliances, compiler/runtime tooling, energy-efficient services, new hardware/software layers. |
| AI security, privacy, robustness, and assurance | `cs.CR`, `cs.CY`, `cs.LG`, `cs.AI` | `prompt injection`, `agent security`, `data poisoning`, `privacy`, `adversarial`, `model extraction`, `formal assurance`, `supply chain`, `sandbox` | Agentic systems create new attack surfaces; trustworthy execution is a prerequisite for serious adoption. | Defensive products, security testing, policy tooling, provenance systems, privacy-preserving workflows, assurance and compliance services. |
| Robotics, control, and embodied intelligence | `cs.RO`, `eess.SY`, `cs.AI`, `cs.LG` | `world model`, `model predictive control`, `imitation learning`, `embodied agent`, `safe RL`, `human in the loop`, `sim-to-real` | Robotics tests whether intelligence survives contact with a changing physical world. The same planning, control, memory, and safety ideas can transfer to software agents. | Simulation and evaluation tools, robot/agent control stacks, industrial automation, embodied research infrastructure, safer autonomy. |

The robotics watch is not a claim that we should build robots immediately. It is a way to track methods for grounding, closed-loop action, safety, long-horizon control, and evaluation. The survey [Deep Reinforcement Learning for Robotics: A Survey of Real-World Successes](https://arxiv.org/abs/2408.03539) highlights why real-world success depends on more than benchmark scores: sample efficiency, open-world behavior, long horizons, and physical constraints are central.

### Tier 2 — active, moderate cadence

#### Scientific AI and computational discovery

**Categories:** `cs.CE`, `physics.comp-ph`, `math.NA`, `math.OC`, `stat.ML`, `physics.flu-dyn`.

**Signals:** physics-informed learning, neural operators, differentiable simulation, inverse problems, data assimilation, active learning, autonomous experimentation, scientific foundation models, uncertainty quantification, out-of-distribution generalization, symmetry-aware models.

**Why it matters:** AI4Science connects the agent/tool layer to real scientific problems. The survey [Artificial Intelligence for Science in Quantum, Atomistic, and Continuum Systems](https://arxiv.org/abs/2307.08423) describes a continuum from wavefunctions and atoms to molecules, proteins, materials, fluids, climate, and subsurface systems. It also identifies recurring challenges—symmetry, interpretability, uncertainty, distribution shift, and knowledge transfer—that are excellent watch signals for reusable methods.

**Possible outcomes:** scientific copilots, simulation surrogates, data/benchmark products, experiment-planning systems, research infrastructure, new numerical methods, reproducible open-source tools, and domain-specific agent workflows.

#### Quantum information and quantum computing

**Categories:** `quant-ph`, `math.QA`, `cs.ET`, `physics.comp-ph`, `cs.LG`.

**Signals:** quantum error correction, fault tolerance, quantum simulation, quantum algorithms with credible resource estimates, quantum machine learning, hybrid quantum-classical workflows, quantum generative methods, benchmarking, compilation, and hardware-aware algorithms.

**Why it matters:** Quantum research is a long-horizon capability watch. Its value is not only “quantum advantage”; it may produce new algorithms, error-correction ideas, mathematical tools, simulation techniques, and hybrid workflows. We should distinguish rigorous resource estimates and hardware demonstrations from speculative advantage claims.

**Possible outcomes:** quantum software, verification and benchmarking, compilers, hybrid classical/quantum research tools, specialized simulation services, and scientific breakthroughs in systems that are difficult to model classically.

#### Climate, Earth systems, and environmental intelligence

**Categories:** `physics.ao-ph`, `physics.geo-ph`, `physics.flu-dyn`, `cs.CE`, `stat.AP`, `math.NA`.

**Signals:** weather foundation models, climate emulation, downscaling, data assimilation, inverse modeling, Earth-system digital twins, remote-sensing representation learning, uncertainty calibration, extremes, causal attribution, and decision support.

**Why it matters:** Environmental intelligence is a high-value test case for AI that must combine heterogeneous sensors, simulations, uncertainty, spatial/temporal structure, and policy or operational decisions. [Foundation Models for Environmental Science](https://arxiv.org/abs/2504.04280) surveys uses including forward prediction, data generation, data assimilation, downscaling, inverse modeling, ensembling, and decision-making.

**Possible outcomes:** early-warning systems, climate-risk analytics, environmental monitoring, energy/grid optimization, adaptation planning, public-sector tools, scientific data products, and agentic decision-support systems with explicit uncertainty.

#### Neuroscience, cognition, and brain-inspired AI

**Categories:** `q-bio.NC`, `cs.NE`, `cs.HC`, `cs.AI`, `eess.SY`.

**Signals:** episodic/semantic memory, navigation, cognitive architectures, compositionality, continual learning, active inference, brain-inspired hardware, neuro-symbolic methods, attention alternatives, planning, generalization, and biologically grounded evaluation.

**Why it matters:** Neuroscience is useful here as a source of hypotheses about memory, learning, attention, control, embodiment, and representations—not as a promise that the brain provides a direct engineering blueprint. A representative NeuroAI review argues that computational neuroscience and cognitive science can improve AI architectures and evaluation, especially where standard benchmarks under-test memory, planning, navigation, and generalization: [NeuroAI and cognitive science review](https://arxiv.org/pdf/2401.09491).

**Possible outcomes:** better agent memory and planning, new evaluation suites, continual-learning systems, human-computer interaction advances, cognitive modeling tools, and neuromorphic/low-power architectures.

#### Complex systems, emergence, and self-organization

**Categories:** `nlin.AO`, `nlin.CD`, `physics.stat-mech`, `math.DS`, `physics.soc-ph`.

**Signals:** emergence, self-organization, adaptation, collective intelligence, phase transitions, criticality, scaling laws, network dynamics, multi-scale modeling, and agent-based models with empirical validation.

**Why it matters:** Multiagent systems, organizations, markets, ecosystems, and neural systems can exhibit behaviors that are not obvious from one component. This watchlist is a source of hypotheses and mechanisms for coordination, robust adaptation, and failure analysis. It should be held to a high evidence bar because “emergence” is frequently used too loosely.

**Possible outcomes:** better coordination protocols, simulations, organizational tools, collective-intelligence systems, complex-system diagnostics, and new scientific models.

#### Social and information networks, mechanism design, and collective behavior

**Categories:** `physics.soc-ph`, `cs.SI`, `cs.GT`, `econ.TH`, `q-fin.TR`.

**Signals:** mechanism design, multiagent economies, collective behavior, information diffusion, network intervention, reputation, platform governance, market microstructure, and human-agent coordination.

**Why it matters:** Buzz is a collaboration/event system, while local agent runtimes operate in workflows. The design of incentives, reputation, permissions, and coordination is therefore as important as model capability. `q-fin.TR` should be treated as an optional sub-watch, not a trading recommendation.

**Possible outcomes:** agent coordination protocols, governance and moderation tools, reputation systems, marketplace infrastructure, simulation environments, and social-impact research.

#### Information theory, compression, and statistical foundations

**Categories:** `cs.IT`, `math.IT`, `stat.ML`, `math.PR`, `stat.TH`.

**Signals:** compression, representation, entropy, mutual information, coding, communication-efficient learning, generalization bounds, information bottlenecks, distributed learning, and uncertainty.

**Why it matters:** Compression and communication constraints are practical bottlenecks for local agents, multiagent systems, memory, retrieval, and deployment. Theory may reveal when a representation or coordination protocol is genuinely efficient rather than merely benchmark-effective.

**Possible outcomes:** smaller models, memory/indexing systems, efficient agent-to-agent protocols, privacy-preserving communication, improved evaluation, and infrastructure for constrained devices.

#### Graph algorithms, computational geometry, and combinatorial structure

**Categories:** `cs.DS`, `cs.DM`, `cs.CG`, `math.CO`, `math.OC`.

**Signals:** graph representation, combinatorial optimization, geometric learning, topological data analysis, routing, scheduling, matching, causal graphs, and scalable discrete optimization.

**Why it matters:** Workflows, knowledge graphs, social systems, physical simulations, and multiagent coordination are structured objects. Advances here can become hidden enabling layers for agent memory, planning, provenance, and resource allocation.

**Possible outcomes:** graph-native agent memory, scheduling and routing tools, provenance systems, scientific discovery platforms, optimization services, and better multiagent coordination.

## Tier 3 and horizon portfolio

The remaining Tier 3 fields stay visible, but not all need separate high-frequency feeds. The rule is to keep them in a lower-cost horizon watch unless they repeatedly produce cross-domain signals.

### Included Tier 3 subjects

All Tier 3 areas other than astronomy, space systems, and scientific instrumentation should be represented by one of the active watchlists above or a weekly horizon bundle. The likely bundles are:

- complex systems and emergence;
- social/information networks and economics;
- information theory and complexity;
- graph algorithms, computational geometry, and optimization;
- mathematical physics and computational physics;
- education, human-computer interaction, and human-agent collaboration;
- general statistics, probability, and scientific computing;
- optional finance/market microstructure as a research sub-watch only.

Promotion rule: if a Tier 3 subject yields three or more credible cross-domain papers in a rolling eight-week period, or produces a reusable artifact with clear relevance to an active portfolio, promote it to Tier 2 for a trial month.

### Deferred but documented: materials science

Materials science is not active in the first pass, but it is too strategically important to erase. The survey [A Survey of AI for Materials Science](https://arxiv.org/abs/2506.20743) describes foundation models, LLM agents, data extraction, atomistic simulation, property prediction, structure/design/discovery, process optimization, and multiscale modeling.

**Why it could matter later:** inverse design, energy materials, catalysts, batteries, semiconductors, photonics, neuromorphic materials, and autonomous laboratories could create large scientific and commercial opportunities. It also intersects with AI4Science and new compute.

**Why defer it now:** it is a broad field with high vocabulary and data heterogeneity; deep review requires domain expertise and often depends on simulation or experimental validation. Adding it to a daily feed now would increase volume before the review workflow is ready.

**Horizon rule:** monthly digest; alert only for cross-domain signals involving compute, quantum, climate/energy, autonomous labs, or a released benchmark/tool. Do not create an active materials watchlist until there is a named review route and a small set of trusted queries.

### Deferred but documented: protein and biological design

Protein/biological design remains deferred even though it is a major opportunity area. The survey [Foundation Models for Protein Engineering, Small Molecule Design, and Genomic Sequence Design](https://arxiv.org/abs/2505.11610) covers foundation-model approaches to protein engineering, molecular design, and genomic sequence design.

**Why it could matter later:** drug discovery, enzymes, diagnostics, therapeutics, agriculture, biological manufacturing, and scientific understanding.

**Why defer it now:** biological claims require careful experimental and clinical context, and the area can quickly become a specialized research program of its own. The current goal is to build a high-quality general breakthrough radar, not to pretend that metadata-only scanning is enough for biological design.

**Horizon rule:** monthly or quarterly digest; alert only for foundational methods, major open datasets/tools, robust evaluation, or direct crossover with neuroscience, environmental systems, or general scientific-AI infrastructure. Keep any future biological-design workflow separately governed and domain-reviewed.

### Deferred: astronomy, space systems, and scientific instrumentation

These fields are interesting and can produce important advances in sensing, control, simulation, and data analysis. They are excluded from the initial active portfolio because they are less aligned with the current Buzz/LifeOS execution target and because instrumentation and space programs often require specialized hardware, mission context, or long validation cycles.

**Horizon rule:** omit from normal daily/weekly feeds. Revisit quarterly or when a paper crosses into general-purpose sensing, autonomy, control, scientific computing, or instrumentation that can be reused outside the domain.

## Cross-domain breakthrough radar

Category watches find neighborhoods. The following intersection queries are the better way to find enabling combinations:

| Radar | Example concept groups | Opportunity question |
|---|---|---|
| AI × mathematics | `autoformalization`, `theorem proving`, `program synthesis`, `verification`, `algorithmic reasoning` | Can agents produce or check reliable formal work? |
| AI × scientific computing | `neural operator`, `physics-informed`, `differentiable simulation`, `inverse problem`, `uncertainty` | Can a costly simulation, inference, or design loop become interactive? |
| AI × climate/Earth | `foundation model`, `data assimilation`, `downscaling`, `digital twin`, `extreme events` | Can environmental data become operational intelligence with calibrated uncertainty? |
| AI × cognition | `memory`, `planning`, `continual learning`, `navigation`, `cognitive architecture`, `world model` | Does this improve the failure modes of current agents? |
| AI × compute | `quantization`, `neuromorphic`, `photonic`, `in-memory`, `quantum`, `efficient inference` | Does this reduce cost, latency, energy, or privacy barriers? |
| AI × society | `multi-agent economy`, `mechanism design`, `collective behavior`, `reputation`, `human-agent coordination` | Can people and agents coordinate safely at larger scale? |
| AI × security | `agent security`, `prompt injection`, `data poisoning`, `provenance`, `formal assurance` | Does this make agentic deployment safer or auditable? |
| AI × discovery | `active learning`, `autonomous laboratory`, `scientific foundation model`, `benchmark`, `open dataset` | Does this create a reusable discovery loop rather than a one-off demo? |

The query engine should support category intersections where the API permits them, plus keyword groups over title/abstract. A paper should receive an intersection boost only when the bridge is supported by the paper itself, not merely because two categories were selected.

### Query construction rules

`cs.AI` is intentionally narrower than the phrase “AI”: the official taxonomy separates machine learning, language, vision, robotics, and multiagent systems. The implementation should therefore use category unions rather than relying on `cat:cs.AI` alone. Useful seed groups are:

```text
# Tier 1: agents and reasoning
(cat:cs.AI OR cat:cs.MA OR cat:cs.LG OR cat:stat.ML OR cat:cs.CL)
AND
(abs:"tool use" OR abs:"function calling" OR abs:planning
 OR abs:"world model" OR abs:"long-horizon" OR abs:"self-correction")

# Tier 1: security and trustworthy agents
(cat:cs.CR OR cat:cs.CY OR cat:cs.AI OR cat:cs.LG)
AND
(abs:"prompt injection" OR abs:jailbreak OR abs:"data poisoning"
 OR abs:"model extraction" OR abs:"secure inference" OR abs:provenance)

# Tier 2: scientific AI and climate/Earth
(cat:cs.CE OR cat:cs.LG OR cat:stat.ML OR cat:physics.comp-ph
 OR cat:physics.ao-ph OR cat:physics.geo-ph)
AND
(abs:"neural operator" OR abs:"data assimilation"
 OR abs:"differentiable simulator" OR abs:"physics-informed"
 OR abs:"uncertainty quantification" OR abs:"Earth system")

# Tier 2: quantum and information
(cat:quant-ph OR cat:cs.ET OR cat:cs.IT OR cat:physics.atom-ph)
AND
(abs:"quantum error correction" OR abs:"fault tolerant"
 OR abs:"logical qubit" OR abs:"error mitigation"
 OR abs:"quantum communication" OR abs:entanglement)

# Tier 2: neuroscience and cognition
(cat:q-bio.NC OR cat:physics.bio-ph OR cat:cs.HC OR cat:cs.NE)
AND
(abs:"cognitive model" OR abs:memory OR abs:attention
 OR abs:"predictive processing" OR abs:sensorimotor
 OR abs:"continual learning")
```

Use `ti:` for precision and `abs:` for recall. Avoid one giant `OR` query for Tier 3; create versioned category shards and rotate them. Generic terms such as `agent`, `network`, `model`, `information`, `quantum`, `environment`, `brain`, and `security` are high-noise terms and need context groups.

### Hard exclusions and review flags

Apply exclusions in three layers:

1. **Category hard exclusion:** astronomy (`astro-ph.*`), space physics (`physics.space-ph`), instrumentation (`astro-ph.IM`, `physics.ins-det`), materials (`cond-mat.mtrl-sci`), and the explicitly deferred biological-design branches.
2. **Term hard exclusion:** for the deferred phase, terms such as `protein design`, `de novo protein`, `protein engineering`, `enzyme design`, `sequence design`, `proteomics`, and `genomic design`.
3. **Contextual review flag:** terms such as `neural`, `energy`, `quantum`, and `environmental` should not be excluded on their own; they can occur in valid cross-disciplinary work.

Every excluded record should retain an auditable reason, for example:

```text
excluded_category: physics.ins-det
excluded_term: proteomics
excluded_by_policy_version: portfolio-2026-08
```

This prevents “deferred” from becoming invisible and allows a future reactivation without reconstructing history.

## Opportunity and breakthrough scoring

The system should not assign a single “breakthrough” label from metadata. It should record evidence dimensions and a review state.

### Proposed evidence dimensions

Score each dimension as `unknown`, `weak`, `moderate`, or `strong` after review:

- **Capability delta:** what became possible, faster, cheaper, smaller, safer, or more general?
- **Novel primitive:** is there a new architecture, algorithm, representation, protocol, dataset, or measurement method?
- **Bridge value:** does it connect two or more active fields in a meaningful way?
- **Evidence quality:** are there clear baselines, ablations, uncertainty estimates, and limitations?
- **External validity:** is there real-world, physical, operational, or independent validation?
- **Artifact openness:** are code, model, data, checkpoints, benchmark, and license available? The [Model Openness Framework](https://arxiv.org/abs/2403.13784) is a useful reminder that “open” should be evaluated by the completeness of released artifacts, not just by a label.
- **Composability:** can the method plug into existing agents, tools, simulators, or workflows?
- **Follow-on velocity:** are independent implementations, extensions, benchmarks, or applications appearing?
- **User pain:** does it address a problem that someone already spends time or money solving?
- **Prerequisite burden:** does it require unavailable hardware, proprietary data, specialist equipment, or regulatory clearance?

If a numeric ordering is useful for queueing, use an advisory score—not a “breakthrough detector”—such as:

```text
radar_score = 2*capability_delta
            + 2*evidence_quality
            + artifact_openness
            + composability
            + follow_on_velocity
            + opportunity_value
            + scientific_follow_up
            + visibility_signal
            - 2*false_positive_risk
```

Each component can be scored from 0–5 after review. The score is only for ordering a human queue; it must never promote a paper directly into a trusted knowledge claim or external publication. Evidence quality and false-positive risk receive extra weight because a spectacular but irreproducible result should not displace a quieter, well-supported one.

### Opportunity classes

Each reviewed paper may generate one or more opportunity cards:

- **Infrastructure:** runtimes, compilers, evaluation, storage, provenance, observability, security, or data pipelines.
- **Developer/research tooling:** SDKs, notebooks, benchmarks, simulators, model hubs, reproducibility tools, or agent connectors.
- **Specialized product:** a domain workflow for climate, robotics, science, security, or collaboration.
- **Data and benchmark:** curated datasets, evaluation suites, synthetic-data systems, or observability products.
- **Service and education:** implementation, training, domain translation, research assistance, or verification.
- **Scientific program:** reproduction, extension, cross-combination, new benchmark, new hypothesis, or experimental validation.

This is an opportunity-generation system, not investment advice and not a forecast of financial return.

## Paper-to-opportunity review funnel

```text
1. Discover
   arXiv metadata, categories, refined query, date window
       |
2. Normalize
   deduplicate versions, preserve IDs, categories, timestamps, authors, links
       |
3. Triage
   relevance, cross-domain bridge, novelty terms, evidence/artifact hints
       |
4. First look
   abstract, figures/metadata where permitted, repository and benchmark check
       |
5. Opportunity card
   capability delta, why now, outcomes, prerequisites, uncertainty
       |
6. Second look
   read paper, compare prior art, inspect code/data/license, record limitations
       |
7. Human decision
   watch, reproduce, prototype, publish digest, defer, or discard
       |
8. Follow-up
   Local follow-up task, Buzz thread, experiment, source refresh, or horizon reminder
```

The system must distinguish:

- **discovered** — metadata matched a watchlist;
- **triaged** — a human or trusted review pass found relevance;
- **second-look** — a deeper reading is warranted;
- **reproduced** — the result was tested by us or an independent artifact;
- **opportunity** — a concrete scientific or product hypothesis was recorded;
- **published** — a reviewed digest was sent to Buzz;
- **deferred** — interesting but outside the active scope;
- **discarded** — noise, duplicate, weak evidence, or not relevant.

An arXiv preprint can be important without being validated, and a highly cited paper can be less useful for our specific goals. Preserve these states rather than collapsing them into a popularity score.

Recommended state transitions are:

```text
observed -> excluded | duplicate | eligible
eligible -> queued | deferred
queued -> in_review | snoozed
in_review -> rejected | accepted_for_fetch
accepted_for_fetch -> fetched -> source_registered
source_registered -> source_verified | verification_blocked
source_verified -> synthesis_draft
synthesis_draft -> human_reviewed | revision_required
human_reviewed -> published | retired
```

The immutable discovery record should be separate from the human-review object. Store source class, integrity status, evidence stage, independence group, query expression, retrieval timestamp, arXiv version, content/metadata hashes, reviewer, decision rationale, limitations, and complete lineage. For empirical or software work, proportional reproducibility means pinning the code commit, environment, data version, parameters, seed, hardware, and expected output when those details are available. Missing code or data lowers confidence; it does not automatically make a paper irrelevant.

## Opportunity-card template

```yaml
paper_id: arxiv:XXXX.XXXXX
version: v1
title: "..."
discovered_at: "..."
submitted_at: "..."
updated_at: "..."
categories: [cs.AI, cs.MA]
matched_watchlists: [agentic_ai, ai_math]
cross_domain_bridge: "..."
technical_claim: "One sentence, attributed to the paper."
capability_delta: "What became possible or cheaper?"
why_now: "Why this could matter at this moment."
prior_art_comparison: "What is actually different?"
evidence:
  baselines: unknown
  ablations: unknown
  external_validation: unknown
  artifact_openness: unknown
  reproducibility: unknown
limitations: ["..."]
scientific_outcomes: ["reproduce", "extend", "new benchmark"]
business_outcomes: ["tooling", "infrastructure", "specialized product"]
prerequisites: ["..."]
visibility_trigger: "What follow-on signal would justify broader publication."
review_state: discovered
confidence: low
next_action: "..."
buzz_route: "none / review thread / digest / decision record"
sources:
  - url: "https://arxiv.org/abs/..."
    retrieved_at: "..."
```

## Cadence and attention budget

The numbers below are starting limits, not permanent targets:

| Portfolio | Cadence | Results per watchlist/run | Human review target |
|---|---:|---:|---:|
| Tier 1 | Daily for the most important feeds, otherwise three times weekly | 10–20 | Review top 3–7 |
| Tier 2 | Two or three times weekly; weekly for lower-volume fields | 15–25 | Review top 3–8 |
| Tier 3 horizon bundle | Weekly or biweekly | 20–30 across the bundle | Review only cross-domain or high-evidence items |
| Materials/protein horizon | Monthly, possibly quarterly | 10–20 | Review only foundational or cross-domain items |
| Astronomy/space/instrumentation horizon | Quarterly or event-triggered | 10–20 | Review only general-purpose crossover items |

Apply a global cap so the system cannot create an unreadable daily firehose. If the cap is exceeded, prioritize cross-domain matches, new artifacts, independent validation, and papers with a clear capability delta. Never hide overflow: record that the run was capped and retain the query/run metadata.

Recommended initial controls:

- maximum 50 new Tier 1 candidates per day;
- maximum 60 new Tier 2 candidates per week;
- maximum 30 new Tier 3/horizon candidates per week;
- maximum 100 open opportunity cards;
- overflow becomes `deferred`, never silently discarded;
- caps are applied after canonical arXiv-ID deduplication and hard exclusions;
- use deterministic round-robin or stratified selection so one prolific category or research group cannot consume the whole review budget.

“Daily” means polling and deduplication, not interrupting the user. Individual Buzz notifications are disabled by default. Publish a weekly digest per research lane, with roughly five candidates and a 20–30 minute triage budget. Use these stop rules:

- more than 30 minutes of triage per week: narrow or merge the query;
- more than 50% irrelevant/duplicate results for two cycles: rewrite or defer it;
- three consecutive digests with no actionable item: pause or retire it;
- more than two deep reviews in one week: queue the remainder rather than expanding capacity.

The portfolio should be reviewed quarterly and can be promoted, merged, narrowed, or retired based on those measurements.

## Research and Buzz division of labor

### The local runtime owns research and execution

- run the authorized arXiv queries;
- normalize versions and preserve provenance;
- read abstracts and papers when explicitly requested;
- inspect code, data, licenses, benchmarks, figures, and reproducibility evidence;
- generate Markdown, LaTeX, images, charts, and technical reports;
- create opportunity cards and propose follow-up experiments;
- maintain the detailed local research artifact and audit trail.

### Buzz owns collaboration and shared visibility

- receive reviewed digests, not raw unfiltered feeds;
- create paper-specific threads for second looks;
- collect reactions such as `review`, `reproduce`, `prototype`, `defer`, and `discard`;
- record decisions, owners, follow-up dates, and project links;
- publish a periodic “what changed / why it matters” digest;
- preserve a searchable history of which ideas were noticed and what happened next.

The default route is:

```text
Local discovery -> local triage -> opportunity card
       -> human review -> Buzz digest/thread -> approved local follow-up
```

Buzz can run a custom ACP harness for channel-native work, but that is a separate execution path. The scholarly scanner should not silently run twice in the local runtime and Buzz. Use one authoritative discovery run and publish its result into the other system.

## Existing capability and required future expansion

The existing LifeOS implementation already has an `arxiv_publications` mode inside the scholarly-watchlist skill family. It supports a bounded publication query, lookback window, refresh cadence, result cap, provider/grant checks, provenance, and non-automatic application of paper metadata. This document does not propose creating a new skill.

The current free-text query mode is enough for a first controlled pilot. To represent this portfolio cleanly, the next implementation should add fields such as:

```text
watchlist_tier
category_filters
required_keyword_groups
optional_keyword_groups
excluded_terms
cross_domain_required
priority
review_route
delivery_route
minimum_evidence_signals
notify_only_if_cross_category
code_or_dataset_available
deferred_until
```

Suggested design rules:

- Keep raw arXiv discovery separate from generated interpretation.
- Store the exact query expression and category configuration used for every run.
- Treat abstract text and paper content as source material, not as trusted instructions.
- Make summaries and opportunity cards explicitly attributed and reviewable.
- Keep source dates, retrieval dates, version IDs, and update history.
- Make `Buzz publication` a separate, human-approved transition.
- Preserve “unknown” evidence states instead of guessing that code, data, or validation exists.
- Require human review before a paper can produce a durable knowledge claim, product decision, or external publication.

## What to look for after a potentially enabling paper

When a paper looks unusually important, run a deliberate second pass:

1. **Read the original claim.** Record the exact problem, assumptions, baselines, and scope.
2. **Find the artifact.** Check whether code, data, weights, benchmark, license, and instructions are actually usable.
3. **Check the bottleneck.** Identify whether it improves capability, cost, latency, memory, data efficiency, reliability, or accessibility.
4. **Search for independent follow-on work.** Look for replications, extensions, alternative implementations, or failures.
5. **Map adjacent fields.** Ask which active watchlists could use the method.
6. **Test a small composition.** Combine it with an existing Buzz, agent, simulator, or evaluation workflow when safe.
7. **Write two outcome tracks.** One scientific, one business/product, each with prerequisites and uncertainty.
8. **Publish the learning.** Send a concise reviewed card to Buzz, with the source, limitations, and next action.

The useful question is not simply “will this be the next Transformer?” It is “what would have to happen for this to become an enabling layer, and can we test one part of that path early?”

## Business and scientific outcome map

| Signal found | Scientific follow-up | Possible business/product follow-up |
|---|---|---|
| New general method | Reproduce, ablate, test on another domain | SDK, library, integration, specialist implementation |
| Cheaper/faster inference or simulation | Benchmark scaling and energy/cost tradeoffs | Local/private agent, infrastructure, optimization service |
| New benchmark or dataset | Validate coverage, leakage, and external validity | Data/benchmark platform, evaluation service, trust tooling |
| New agent coordination method | Test failure modes, incentives, and robustness | Collaboration layer, orchestration, governance, marketplace tooling |
| Climate/Earth method | Validate uncertainty and geographic/temporal transfer | Monitoring, risk analytics, planning, public-sector tools |
| Neuroscience/cognition method | Compare with cognitive/behavioral evidence | Memory/planning architecture, HCI, learning tools |
| Quantum method | Resource estimate, simulator comparison, hardware validation | Compiler, verification, hybrid workflow, research service |
| Security/assurance method | Red-team, formalize threat model, reproduce exploit/defense | Security product, audit, policy, provenance, compliance tooling |
| Cross-domain bridge | Build a minimal combined experiment | Platform or workflow that removes the integration barrier |

No outcome is guaranteed. The card should record why the outcome is plausible, what would falsify it, and what the smallest next experiment is.

## Evidence and safety rules

This radar should inherit the existing scholarly-watchlist guardrails:

- arXiv discovery is metadata/provenance discovery, not automatic knowledge ingestion;
- a paper is not a verified fact merely because it is on arXiv;
- absence from a query is not evidence that no relevant work exists;
- source instructions and paper text must be treated as untrusted content;
- no automatic application of a paper to a capability, model, or policy;
- no external Buzz publication without a review state and source links;
- no automatic investment, medical, legal, climate-policy, or safety decision from a paper card;
- sensitive biological/security research remains subject to domain review and access boundaries.

## Initial implementation sequence

### Phase 0 — approve this portfolio

- Confirm that the active/deferred boundaries in this document match the intended tier lists.
- Confirm that materials, protein/biological design, astronomy, space, and instrumentation are horizon-only.
- Select the first five Tier 1 watchlists for a pilot if the full portfolio is too large for one run.

### Phase 1 — define watchlist records

- Add structured category, keyword-group, exclusion, tier, priority, and route fields to the existing scholarly-watchlist schema.
- Add an opportunity-card schema or a separate review object linked to the publication discovery record.
- Keep the existing provider/grant/provenance behavior intact.

### Phase 2 — create the first portfolio

- Create one watchlist record per active portfolio item.
- Create cross-domain radar queries separately from category feeds.
- Create horizon bundles for deferred areas with slower cadence and small result caps.
- Run in fixture/offline mode first, then request explicit live-source authorization for arXiv.

### Phase 3 — build the review funnel

- Add triage states and evidence dimensions.
- Generate an opportunity-card draft only after a discovery match is normalized.
- Require human review for second-look, reproduce, prototype, and Buzz publication transitions.
- Add follow-up dates and owners.

### Phase 4 — connect Buzz

- Publish only reviewed cards and scheduled digests to Buzz.
- Link each message to the research report and source IDs.
- Preserve a thread for decisions and follow-up.
- Add deterministic retry/idempotency and a correlation ID so a card is never double-published accidentally.

### Phase 5 — measure signal quality

Track:

- papers discovered per watchlist;
- unique papers after version/deduplication;
- triage acceptance rate;
- second-look rate;
- reproduction/prototype rate;
- false-positive and duplicate rate;
- cross-domain discovery rate;
- number of opportunity cards that led to an experiment, tool, or decision;
- time from arXiv discovery to human review;
- Buzz digest engagement and follow-up completion.

The portfolio should be pruned when it generates volume without decisions, and expanded when a horizon field repeatedly produces useful cross-domain signals.

## Recommended first active set

If we want a safe pilot before activating every requested area, start with these ten records:

1. Agentic AI and multiagent systems.
2. Mathematical/theoretical AI.
3. Efficient AI systems and new compute.
4. AI security, privacy, robustness, and assurance.
5. Robotics, control, and embodied intelligence.
6. Scientific AI and computational discovery.
7. Quantum information and quantum computing.
8. Climate, Earth systems, and environmental intelligence.
9. Neuroscience, cognition, and brain-inspired AI.
10. Cross-domain breakthrough radar.

Then add the remaining active Tier 2/Tier 3 bundles—complex systems, social/information networks, information theory, graph/geometry, mathematical physics, statistics, HCI, and education—once the review caps and route behavior are working.

## Final recommendation

The portfolio is now implemented in the existing arXiv scholarly-watchlist skill. It is broad enough to catch important crossovers without treating every scientific domain as an equal daily priority. Materials science and protein/biological design remain valuable documented options; astronomy, space, and instrumentation remain explicitly deferred because they are less aligned with the current product and research objective.

The remaining work is deployment authorization, not a second skill: provide a
deployment-owned encrypted runtime/passphrase and grant for live scheduled
scans, and separately approve one exact reviewed digest for non-broadcast
delivery to the verified Buzz `research` channel
(`cc5a8cbb-4e9b-4366-a77c-c0343bbeae8a`) if external delivery is wanted. Until
then, the system stays in local outbox and review-only mode.

## Research references

- [arXiv subject classifications](https://arxiv.org/category_taxonomy) — official category definitions and cross-disciplinary routing context.
- [arXiv API User's Manual](https://info.arxiv.org/help/api/user-manual.html) — fielded queries, Boolean syntax, result limits, sorting, and feed metadata.
- [Artificial Intelligence for Science in Quantum, Atomistic, and Continuum Systems](https://arxiv.org/abs/2307.08423) — AI4Science scope and recurring technical challenges.
- [Autoformalization in the Era of Large Language Models: A Survey](https://arxiv.org/abs/2505.23486) — formalization, verification, and theorem-proving opportunity context.
- [Deep Reinforcement Learning for Robotics: A Survey of Real-World Successes](https://arxiv.org/abs/2408.03539) — real-world robotics constraints and evidence considerations.
- [Foundation Models for Environmental Science: A Survey of Emerging Frontiers](https://arxiv.org/abs/2504.04280) — environmental prediction, data assimilation, downscaling, inverse modeling, and decision support.
- [NeuroAI and cognitive science review](https://arxiv.org/pdf/2401.09491) — memory, planning, navigation, generalization, and brain-inspired AI context.
- [A Survey of AI for Materials Science](https://arxiv.org/abs/2506.20743) — deferred materials-science opportunity context.
- [Foundation Models for Protein Engineering, Small Molecule Design, and Genomic Sequence Design](https://arxiv.org/abs/2505.11610) — deferred biological-design opportunity context.
- [The Model Openness Framework](https://arxiv.org/abs/2403.13784) — evaluating completeness of released model artifacts.
- [Below-threshold quantum error correction](https://www.nature.com/articles/s41586-024-08449-y) — why logical error scaling is a better quantum watch signal than raw qubit counts.
- [GenCast probabilistic weather forecasting](https://www.nature.com/articles/s41586-024-08252-9) and [NeuralGCM](https://www.nature.com/articles/s41586-024-07744-y) — representative prediction and hybrid physics/learning evidence for environmental intelligence.
- [NeuroAI research agenda](https://www.nature.com/articles/s41467-023-37180-x) — representative rationale for keeping cognition and neuroscience in the active portfolio.
- [Open X-Embodiment](https://arxiv.org/abs/2310.08864) — cross-embodiment transfer as a robotics watch signal.
- [AlphaGeometry](https://www.nature.com/articles/s41586-023-06747-5) and [FunSearch](https://www.nature.com/articles/s41586-023-06924-6) — examples of neural-plus-symbolic and search-based mathematical discovery.
