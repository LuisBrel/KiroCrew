/** Frontier AI Labs Career & Skill Roadmap section for the Degree view. */
import {h, replace, bar} from '../dom.mjs';

const STORAGE_KEY = 'lh.careerRoadmap.v1';

const LABS = [
  {
    lab: 'OpenAI',
    roles: 'Applied AI Engineer (Startups) · Emerging Talent SWE · Early-Career Research Eng',
    stack: 'Python, TypeScript/React, Postgres, PyTorch, RL pipelines',
    edge: 'Turning ambiguous startup failures into reproducible evals & benchmarks + RL/training intuition.',
  },
  {
    lab: 'Anthropic',
    roles: 'Applied AI Engineer · Forward Deployed Engineer (FDE)',
    stack: 'Python, TypeScript, MCP, hybrid RAG, Docker, CI/CD, AWS/GCP',
    edge: 'Agentic tool-use loops, context engineering, automated evals & safety guardrails.',
  },
  {
    lab: 'Google DeepMind',
    roles: 'Research Engineer (Early Career) · Applied AI Engineer',
    stack: 'Python + C++, JAX / PyTorch, Transformers, RL, VLA',
    edge: 'Translating SOTA papers into clean, scalable production code + red-teaming rigor.',
  },
  {
    lab: 'Mistral AI',
    roles: 'Applied AI Engineer · Solutions Engineer',
    stack: 'Python (PyTorch, FastAPI), TS/C++, Docker/Kubernetes',
    edge: 'Open-weight model deployment & inference optimization (latency, throughput, GPU cost).',
  },
  {
    lab: 'Cohere & xAI',
    roles: 'Applied AI Engineer (Cohere) · Forward Deployed Engineer (xAI)',
    stack: 'Python/TS, LangGraph, Rerank/RAG (Cohere); C++/Ray/Spark/K8s (xAI)',
    edge: 'Enterprise hybrid RAG + guardrails (Cohere); embedded infra & post-training debugging (xAI).',
  },
];

const GAPS = [
  {
    title: '1. Production SWE & Web/Auth/Caching',
    why: 'IU covers Python basics, not FastAPI, HTTP/SSE, OAuth2/JWT, caching, TypeScript/React, or CoderPad speed.',
    target: 'Ship FastAPI + Postgres + Auth + Caching + TS/React + Docker apps; solve medium DSA in 25 min.',
  },
  {
    title: '2. Evaluation Science (Evals & Benchmarks)',
    why: '#1 differentiator in OpenAI Applied AI: turning messy failures into reproducible evals.',
    target: 'Deterministic + calibrated LLM-as-judge harnesses, bootstrap CIs, and CI regression gates.',
  },
  {
    title: '3. Context, RAG & Agentic Systems',
    why: 'Core of OpenAI, Anthropic, and Cohere deployment engineering.',
    target: 'Hybrid RAG (BM25 + pgvector + reranking + RBAC), raw tool loops, MCP servers, and tracing.',
  },
  {
    title: '4. Modern Post-Training & RL',
    why: 'DLBAIIRL teaches classical RL, not LLM post-training.',
    target: 'PyTorch SFT + LoRA, synthetic data filtering, and DPO / GRPO / RLVR runs.',
  },
  {
    title: '5. Inference & Distributed ML Systems',
    why: 'Mistral, xAI, and DeepMind screen for latency, throughput, and GPU awareness.',
    target: 'Serve open-weight models (vLLM/SGLang/MLX) and benchmark TTFT, ITL, and quantization.',
  },
  {
    title: '6. Builder Credibility & Proof of Shipping',
    why: 'Labs hire new grads who have shipped real systems and can advise technical founders.',
    target: '1+ AI startup internship (via 60 ECTS later_credits), thesis on evals/RLVR, 3 pinned repos.',
  },
];

/** Complete Foundational -> Target Progression in strict learning order (zero gaps). */
const STACK = [
  {
    domain: '1. Python (Foundations -> Production Async)',
    order: 'Order: Syntax & Data Structures -> Functions/OOP -> Typing & Testing -> Async & APIs',
    l0: 'Variables, control flow, lists/dicts/sets/tuples, comprehensions, file I/O, exceptions, virtualenvs.',
    l1: 'Generators/iterators, decorators, context managers (with/async with), OOP, dataclasses, logging.',
    l2: 'Strict type hints (Protocol, Generic), pydantic v2, asyncio (Semaphore, TaskGroup, timeouts), FastAPI SSE.',
    libs: 'uv, ruff, mypy/pyright, pytest (fixtures, parametrize, monkeypatch), pydantic, httpx, FastAPI, uvicorn.',
  },
  {
    domain: '2. HTTP, Networking, Auth & Caching',
    order: 'Order: HTTP/JSON -> Streaming & Timeouts -> Auth & Isolation -> Multi-Layer Caching',
    l0: 'DNS, TCP/TLS basics, HTTP methods/status codes, headers, JSON payloads, env vars & secret hygiene.',
    l1: 'REST design, rate limiting (token bucket), retries with jitter, chunked transfer, SSE vs WebSockets, proxy timeouts.',
    l2: 'OAuth2/OIDC/JWT middleware, RBAC/ABAC, exact-match (Redis), semantic embedding cache, provider prompt caching.',
    libs: 'httpx, FastAPI middleware, Redis, PyJWT / Authlib, Nginx/load-balancer keep-alives, AWS PrivateLink concepts.',
  },
  {
    domain: '3. Databases & Retrieval (SQL -> Hybrid RAG)',
    order: 'Order: Relational SQL -> Migrations & Indexing -> Vector Search -> Hybrid RAG & Isolation',
    l0: 'Tables, primary/foreign keys, SELECT/WHERE/GROUP BY/JOINs, transactions, ACID basics.',
    l1: 'B-tree & GIN indexes, EXPLAIN ANALYZE query plans, N+1 avoidance, async DB pooling, schema migrations.',
    l2: 'Document chunking, pgvector (HNSW), Postgres tsvector BM25, Reciprocal Rank Fusion, reranking, tenant RBAC filtering.',
    libs: 'PostgreSQL, pgvector, psycopg / SQLAlchemy (async), alembic, sentence-transformers (cross-encoders).',
  },
  {
    domain: '4. Data Structures & Algorithms (CoderPad)',
    order: 'Order: Complexity -> Linear Structures -> Trees & Graphs -> DP & Concurrency Primitives',
    l0: 'Big-O time/space, arrays, strings, hash maps/sets, stacks, queues, recursion.',
    l1: 'Two pointers, sliding window, binary search, heaps/priority queues, tries, intervals.',
    l2: 'Trees/BFS/DFS, topological sort, dynamic programming, LRU Cache, thread/async-safe Rate Limiter.',
    libs: 'Python stdlib (collections, heapq, bisect, functools.lru_cache, threading/asyncio locks).',
  },
  {
    domain: '5. Math, Stats & Core ML (Theory -> PyTorch)',
    order: 'Order: Linear Algebra & Calc -> Probability & Stats -> Classical ML -> Deep Learning & Transformers',
    l0: 'Vectors/matrices/dot products, derivatives/chain rule, probability distributions, mean/variance/Bayes.',
    l1: 'Matrix rank/SVD, gradients/backprop, cross-entropy loss, train/val/test splits, bias-variance, regularization.',
    l2: 'Transformers (QKV attention, LayerNorm, RoPE), AdamW, mixed precision (bf16), bootstrap CIs, McNemar test, ECE.',
    libs: 'NumPy, PyTorch (nn.Module, autograd, DataLoader), scikit-learn, scipy.stats.',
  },
  {
    domain: '6. AI Engineering, Agents & Evals',
    order: 'Order: Tokenization & Prompts -> Tool Loops & MCP -> Guardrails & Tracing -> Eval Harnesses',
    l0: 'BPE tokenization, token-to-word ratios, context window limits, system vs user prompts, few-shot.',
    l1: 'Structured JSON outputs, raw tool-calling loops, step budgets, error recovery, MCP servers.',
    l2: 'Prompt-injection defense, deterministic + calibrated LLM-as-judge evals, pass^k, OpenTelemetry tracing, CI gates.',
    libs: 'openai / anthropic SDKs, mcp (Model Context Protocol), jsonschema, OpenTelemetry / structured JSON logs.',
  },
  {
    domain: '7. Post-Training, RL & Inference Systems',
    order: 'Order: Fine-Tuning Basics -> SFT & LoRA -> Preference/RLVR -> Serving & GPU Benchmarks',
    l0: 'Forward/decode phases, logits/temperature/top-p, memory footprint of weights (FP16 vs INT4).',
    l1: 'Instruction dataset formatting, SFT, LoRA/QLoRA, synthetic data generation + verifier filtering.',
    l2: 'DPO / GRPO / RLVR, reward hacking diagnostics, continuous batching, PagedAttention, KV-cache, TTFT/ITL benchmarks.',
    libs: 'HuggingFace transformers, peft, trl, JAX/Flax (jit/vmap/grad), vLLM / SGLang / MLX.',
  },
  {
    domain: '8. TypeScript, Infra & Distributed Systems',
    order: 'Order: Git & Linux -> TypeScript/React -> Docker & CI -> Cloud & GPU Infra',
    l0: 'Shell/bash, SSH, Git (branch, merge, rebase, bisect), basic HTML/JS/CSS.',
    l1: 'Strict TypeScript types, React hooks, fetch/SSE streaming UI, multi-stage Dockerfiles, Docker Compose.',
    l2: 'GitHub Actions CI/CD, structured observability, AWS/GCP basics, HBM vs SRAM, Kubernetes & Ray GPU basics.',
    libs: 'Git, TypeScript, React, Vite, Docker, GitHub Actions, Ray / Kubernetes.',
  },
];

const STAGES = [
  {
    id: 'stage-0',
    title: 'Stage 0 · Baseline & Weekly Cadence',
    when: 'Week 1 · Setup once',
    iu: 'All IU modules',
    groups: [
      {
        title: '0A · Operating System & GitHub Setup',
        steps: [
          {
            id: '0.1',
            label: 'Lock weekly time split: 60% IU degree modules, 25% hands-on engineering, 15% DSA + papers.',
            done: 'Calendar blocks scheduled recurring every week.',
          },
          {
            id: '0.2',
            label: 'Clean GitHub profile and reserve 3 pinned repo slots (Full-Stack AI App, Eval Harness, Post-Training/Inference).',
            done: 'Zero toy/broken repos pinned; profile README states target roles.',
          },
          {
            id: '0.3',
            label: 'Create standard Python project template (pyproject.toml, uv/venv, ruff, pytest, mypy, Dockerfile, GitHub Actions CI).',
            done: 'Template repo passes ruff + mypy + pytest automatically on push.',
          },
          {
            id: '0.4',
            label: 'Start notes/engineering-log.md for every LLM/agent/system bug.',
            done: 'Each entry records: symptom -> root cause -> fix -> automated regression test.',
          },
        ],
      },
    ],
  },
  {
    id: 'stage-1',
    title: 'Stage 1 · Core Math, Python, Web/Auth & Production SWE',
    when: 'Nov 2026 -> Apr 2027',
    iu: 'DLBDSIPWP · DLBDSOOFPP · DLBDSMFC · DLBDSMFLA · DLBDSSPDS-01 · DLBDSSIS · DLBDSDSSE',
    groups: [
      {
        title: '1A · Python, HTTP/Auth, Postgres & Full-Stack (Repo 1)',
        steps: [
          {
            id: '1.1',
            label: 'Python core & async: generators, decorators, context managers, type hints, asyncio + httpx.AsyncClient + Semaphore + backoff.',
            done: 'Handles 50 concurrent requests with rate-limit retries and 0 unhandled exceptions.',
          },
          {
            id: '1.2',
            label: 'Typed schemas: define all API payloads and structured LLM outputs using pydantic v2 strict models.',
            done: 'Invalid JSON/schema inputs fail fast with structured validation errors.',
          },
          {
            id: '1.3',
            label: 'FastAPI + HTTP/SSE: implement GET /health, POST endpoints, SSE token streaming, proxy keep-alives, and JSON logs.',
            done: 'Curl/client receives streamed tokens + structured request_id without proxy drops.',
          },
          {
            id: '1.4',
            label: 'Auth & secrets: add API key / JWT Bearer auth middleware, RBAC user isolation, and .env secret hygiene.',
            done: 'Unauthenticated/cross-tenant requests return 401/403; secrets never appear in logs/git.',
          },
          {
            id: '1.5',
            label: 'Postgres + SQL + migrations: Docker Compose Postgres, SQL JOINs/indexes/EXPLAIN ANALYZE, async psycopg/SQLAlchemy + Alembic.',
            done: 'alembic upgrade head runs cleanly on a fresh DB and indexed queries use Index Scan.',
          },
          {
            id: '1.6',
            label: 'Automated tests: write pytest unit tests (fixtures/monkeypatch) + 1 real Postgres integration test.',
            done: 'GitHub Actions CI runs ruff + mypy + pytest green on every commit.',
          },
          {
            id: '1.7',
            label: 'Minimal TypeScript + React UI: 1-page app consuming FastAPI SSE stream and rendering tool-call states.',
            done: 'Live streaming response + loading/error states work end-to-end in browser.',
          },
          {
            id: '1.8',
            label: 'Containerize & deploy: multi-stage Dockerfiles for backend + frontend deployed to a live URL.',
            done: 'Public URL responds 200 on /health and serves a full authenticated request.',
          },
        ],
      },
      {
        title: '1B · Data Structures & Algorithms (CoderPad Readiness)',
        steps: [
          {
            id: '1.9',
            label: 'Solve 15 Python problems on Arrays, Hash Maps, Two Pointers, and Sliding Window without autocomplete.',
            done: 'Can write O(n) solutions cleanly with edge-case tests in < 20 min.',
          },
          {
            id: '1.10',
            label: 'Solve 15 Python problems on Trees, Graphs (BFS/DFS), Topological Sort, and Heaps.',
            done: 'Can explain time/space complexity out loud while coding.',
          },
          {
            id: '1.11',
            label: 'Solve 10 problems on DP/Intervals/Tries + implement an LRU Cache and Token-Bucket Rate Limiter from scratch.',
            done: 'Both LRU Cache and Rate Limiter pass concurrency/eviction unit tests.',
          },
          {
            id: '1.12',
            label: 'Complete 5 timed 25-minute mock coding interviews in Python.',
            done: 'Each mock ends with working code + 3 explicit edge-case unit tests.',
          },
        ],
      },
      {
        title: '1C · Math, Stats & ML Foundations (Aligned with IU)',
        steps: [
          {
            id: '1.13',
            label: 'Linear Algebra & Calculus (DLBDSMFC / DLBDSMFLA): implement matmul, cosine similarity, SVD, and scaled dot-product attention in NumPy.',
            done: 'Attention output matches PyTorch F.scaled_dot_product_attention within 1e-5.',
          },
          {
            id: '1.14',
            label: 'Probability & Stats (DLBDSSPDS-01 / DLBDSSIS): implement bootstrap CIs, paired t-test / McNemar test, and calibration (ECE).',
            done: 'Reusable stats helper computes 95% CIs and p-values between two eval runs.',
          },
          {
            id: '1.15',
            label: 'PyTorch from scratch (DLBDSNNDL): build a 2-layer MLP and minimal Transformer block (attention + LayerNorm + residual + AdamW).',
            done: 'Training loop converges on a toy sequence task with logged loss curve.',
          },
        ],
      },
    ],
  },
  {
    id: 'stage-2',
    title: 'Stage 2 · Tokenization, RAG, Caching & Agentic Systems',
    when: 'May 2027 -> Aug 2027',
    iu: 'DLBDSEAIS1 · DLBAIINLP · DLBAIPNLP · DLBDSCC · DLBSEPCP_E',
    groups: [
      {
        title: '2A · Tokenization, Production Hybrid RAG & Caching (Repo 1 Upgrade)',
        steps: [
          {
            id: '2.1',
            label: 'Tokenization & context budgets: inspect BPE tokens, token-to-word ratios, and implement token-aware chunking + overflow truncation.',
            done: 'Pipeline never exceeds model context limits and logs exact input/output token counts.',
          },
          {
            id: '2.2',
            label: 'Deterministic ingestion + tenant ACLs: parse markdown/PDF into overlapping chunks with source, page, and RBAC tenant_id metadata.',
            done: 'Re-running ingestion produces identical chunk IDs and zero cross-tenant leakage.',
          },
          {
            id: '2.3',
            label: 'Hybrid retrieval + reranking: pgvector dense + Postgres tsvector BM25 (RRF) -> cross-encoder rerank top-20 to top-5.',
            done: 'Recall@5 measured before vs after reranking; hybrid beats dense-only on 20 queries.',
          },
          {
            id: '2.4',
            label: 'Grounded citations & refusal: require [chunk_id] citations and verify every ID exists in retrieved context.',
            done: 'Unverified citations are rejected; missing-evidence queries return explicit refusal.',
          },
          {
            id: '2.5',
            label: 'Multi-layer caching: add Redis exact-match cache, semantic embedding cache, and stable system-prompt prefixes for provider prompt caching.',
            done: 'Repeated/near-duplicate queries hit cache with measured latency & token-cost drop.',
          },
        ],
      },
      {
        title: '2B · Agentic Workflows, MCP, Tracing & Guardrails',
        steps: [
          {
            id: '2.6',
            label: 'Raw tool-calling loop (no heavy framework): JSON Schema tool specs, max-step budget, timeouts, and error recovery.',
            done: 'Agent recovers from a malformed tool arg / tool timeout without crashing.',
          },
          {
            id: '2.7',
            label: 'Build 1 standalone MCP server exposing 3-4 validated read/write-separated tools.',
            done: 'Connects cleanly to an MCP client and passes schema + error-path tests.',
          },
          {
            id: '2.8',
            label: 'Observability & tracing: log trace_id, prompt version, span latency (retriever/reranker/LLM), tokens, cost ($), and tool outcomes.',
            done: 'Every request produces one structured trace record queryable by trace_id.',
          },
          {
            id: '2.9',
            label: 'Security & prompt-injection defense: isolate untrusted retrieved text from instructions + add PII redaction before external LLM calls.',
            done: 'Passes a 10-case prompt-injection + PII redaction test suite.',
          },
        ],
      },
    ],
  },
  {
    id: 'stage-3',
    title: 'Stage 3 · Evaluation Science (#1 Frontier Lab Skill)',
    when: 'Sep 2027 -> Nov 2027',
    iu: 'Repo 2 · evalkit',
    groups: [
      {
        title: '3A · Reusable Eval Harness & CI Gate',
        steps: [
          {
            id: '3.1',
            label: 'Versioned eval dataset: create 50-100 hard, realistic JSONL cases tagged by failure mode.',
            done: 'Dataset covers edge cases, refusals, multi-step tools, and ambiguous inputs.',
          },
          {
            id: '3.2',
            label: 'Tier 1 deterministic graders: exact match, JSON schema, AST/regex, tool-arg, and citation grounding checks.',
            done: 'All deterministic graders run offline in < 5 seconds with 0 LLM calls.',
          },
          {
            id: '3.3',
            label: 'Tier 2 calibrated LLM-as-judge: binary/rubric judge with reasoning.',
            done: 'Achieves >= 85% agreement against 30 human-labeled examples.',
          },
          {
            id: '3.4',
            label: 'Statistical rigor: compute pass@1, pass^k consistency, p50/p95 latency, cost/task, and 95% bootstrap CIs.',
            done: 'Every eval run outputs a structured JSON summary with confidence intervals.',
          },
          {
            id: '3.5',
            label: 'Error taxonomy & A/B diff report comparing Model/Prompt A vs B by failure bucket.',
            done: 'Generates a readable markdown/HTML diff showing regressions and improvements.',
          },
          {
            id: '3.6',
            label: 'CI regression gate: wire evalkit into GitHub Actions.',
            done: 'PRs automatically fail if pass rate drops > 2% on the core suite.',
          },
        ],
      },
    ],
  },
  {
    id: 'stage-4',
    title: 'Stage 4 · Post-Training, RL & Inference Systems',
    when: 'Nov 2027 -> Jan 2028',
    iu: 'DLBAIIRL · DLBDSMTP · DLBDSMLSL · DLBDSMLUSL · Repo 3',
    groups: [
      {
        title: '4A · Modern Post-Training & RL (Repo 3)',
        steps: [
          {
            id: '4.1',
            label: 'SFT + LoRA: fine-tune a 3B-8B open-weight model in PyTorch/PEFT on a curated task dataset.',
            done: 'Before vs after eval score on Stage 3 harness is logged and reproducible.',
          },
          {
            id: '4.2',
            label: 'Synthetic data + rejection sampling: generate teacher traces and filter with your deterministic verifier.',
            done: 'Filtered dataset has higher verified pass rate than unfiltered baseline.',
          },
          {
            id: '4.3',
            label: 'Preference / RL run: execute 1 DPO or GRPO/RLVR run using verifiable rewards.',
            done: 'Training curves + observed reward-hacking/collapse notes documented.',
          },
          {
            id: '4.4',
            label: 'JAX familiarity (DeepMind): complete 1 JAX/Flax tutorial using jit, vmap, and grad.',
            done: 'Can read and explain functional JAX training code in an interview.',
          },
        ],
      },
      {
        title: '4B · Serving, Quantization & Systems Fluency',
        steps: [
          {
            id: '4.5',
            label: 'Serve an open-weight model via vLLM / SGLang / MLX exposing /v1/chat/completions.',
            done: 'Your Repo 1 app talks to your local/served model via the OpenAI SDK.',
          },
          {
            id: '4.6',
            label: 'Benchmark serving: measure TTFT, ITL, and tok/s at concurrency 1, 8, and 32 (FP16 vs 4-bit/8-bit).',
            done: 'Published table shows latency/throughput vs Stage 3 eval quality trade-off.',
          },
          {
            id: '4.7',
            label: 'GPU & distributed systems fluency: HBM vs SRAM, KV-cache memory-bandwidth decode bound, Ray/Kubernetes GPU basics.',
            done: 'Can explain why decode is memory-bound and how continuous batching helps.',
          },
        ],
      },
    ],
  },
  {
    id: 'stage-5',
    title: 'Stage 5 · Internship, Thesis & Portfolio Proof',
    when: 'Mid 2027 -> Mar 2028',
    iu: '60 ECTS later_credits (Internship + Thesis)',
    groups: [
      {
        title: '5A · Real-World Proof Before Graduation',
        steps: [
          {
            id: '5.1',
            label: 'Land an AI startup internship (Berlin, Munich, London, Paris, Stockholm, or remote).',
            done: 'Own 1 production LLM/agent workflow + 1 eval suite with quantified impact.',
          },
          {
            id: '5.2',
            label: 'Choose Bachelor Thesis on LLM evaluation, agent reliability, or RLVR.',
            done: 'Thesis ships public reproducible code + eval dataset on GitHub.',
          },
          {
            id: '5.3',
            label: 'Polish your 3 pinned GitHub repos (Full-Stack AI App, Eval Harness, Post-Training/Inference).',
            done: 'Each repo has architecture diagram, passing CI, benchmarks, and 2-min demo.',
          },
          {
            id: '5.4',
            label: 'Publish 2-3 empirical technical write-ups documenting real failure modes and fixes.',
            done: 'Each post cites concrete eval numbers, latency/cost deltas, and code.',
          },
        ],
      },
    ],
  },
  {
    id: 'stage-6',
    title: 'Stage 6 · Interview Drill & Lab Applications',
    when: 'Oct 2027 -> Mar 2028',
    iu: 'Graduation: 2028-03-17',
    groups: [
      {
        title: '6A · Interview Readiness & Application Waves',
        steps: [
          {
            id: '6.1',
            label: 'Build a 1-page Ashby-ready resume: every bullet = Action -> System/Tech -> Quantified Result.',
            done: 'Zero vague bullets; every project cites eval pass rate, latency, or users.',
          },
          {
            id: '6.2',
            label: 'Drill 6 GenAI System Design scenarios (45 min out loud): RAG, agents, evals, serving gateway, RLVR loop, voice.',
            done: 'Can draw architecture + quantify latency, cost, and failure modes for all 6.',
          },
          {
            id: '6.3',
            label: 'Drill 4 broken-repo debugging critiques (bad chunking, missing retries, N+1 DB, eval leakage).',
            done: 'Identify root causes and concrete fixes within 20 minutes each.',
          },
          {
            id: '6.4',
            label: 'Write 5 STAR behavioral stories (0->1 ambiguity, customer-to-eval fix, data disagreement, incident, fast ramp).',
            done: 'Stories are crisp (< 2 min each) with clear personal ownership.',
          },
          {
            id: '6.5',
            label: 'Apply in 2 waves: Wave 1 (OpenAI Emerging Talent/RE, DeepMind RE, Mistral/Anthropic/Cohere/xAI) + Wave 2 bridge startups.',
            done: 'Applications + referrals submitted across London, Berlin, Munich, Paris, Stockholm.',
          },
        ],
      },
    ],
  },
];

function stageSteps(stage) {
  return stage.groups.flatMap(g => g.steps);
}

function loadChecked() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : {};
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

function saveChecked(state) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Ignore storage quota / private mode errors cleanly.
  }
}

export function careerRoadmapSection() {
  const checked = loadChecked();
  const allSteps = STAGES.flatMap(stageSteps);
  const totalSteps = allSteps.length;

  const badge = h('span', {class: 'lh-badge'});
  const progressHost = h('div', {class: 'lh-career-progress'});
  const stageBadges = new Map();
  const groupBadges = new Map();

  function refreshCounts() {
    const done = allSteps.filter(st => Boolean(checked[st.id])).length;
    badge.textContent = `${done} / ${totalSteps} steps done`;
    replace(progressHost, bar(totalSteps ? done / totalSteps : 0));
    for (const stage of STAGES) {
      const steps = stageSteps(stage);
      const sb = stageBadges.get(stage.id);
      if (sb) {
        const stageDone = steps.filter(st => Boolean(checked[st.id])).length;
        sb.textContent = `${stageDone} / ${steps.length}`;
        sb.dataset.complete = stageDone === steps.length ? 'true' : 'false';
      }
      for (const grp of stage.groups) {
        const gb = groupBadges.get(grp.title);
        if (!gb) continue;
        const gDone = grp.steps.filter(st => Boolean(checked[st.id])).length;
        gb.textContent = `${gDone} / ${grp.steps.length}`;
      }
    }
  }

  const labsBlock = h('details', {class: 'lh-career-subdetails'},
    h('summary', null,
      h('span', {text: 'Why these skills · What frontier AI labs ask for'}),
      h('span', {class: 'lh-small', text: `${LABS.length} labs`})),
    h('div', {class: 'lh-career-labs'},
      LABS.map(item => h('div', {class: 'lh-career-lab'},
        h('div', {class: 'lh-career-lab-head'},
          h('strong', {text: item.lab}),
          h('span', {class: 'lh-small', text: item.roles})),
        h('p', {class: 'lh-small'}, h('strong', {text: 'Stack: '}), item.stack),
        h('p', {class: 'lh-small'}, h('strong', {text: 'Edge: '}), item.edge)))));

  const gapsBlock = h('details', {class: 'lh-career-subdetails'},
    h('summary', null,
      h('span', {text: '6 critical gaps vs. your B.Sc. Applied AI (FS-OI-BAAI)'}),
      h('span', {class: 'lh-small', text: 'Outside-class priorities'})),
    h('div', {class: 'lh-two lh-career-gaps'},
      GAPS.map(gap => h('div', {class: 'lh-degree-mini'},
        h('strong', {text: gap.title}),
        h('p', {class: 'lh-small', text: gap.why}),
        h('p', {class: 'lh-small'}, h('strong', {text: '2028 target: '}), gap.target)))));

  const stackBlock = h('details', {class: 'lh-career-subdetails'},
    h('summary', null,
      h('span', {text: 'Complete curriculum by domain · Foundations -> Target (learning order)'}),
      h('span', {class: 'lh-small', text: `${STACK.length} domains`})),
    h('div', {class: 'lh-two lh-career-gaps'},
      STACK.map(item => h('div', {class: 'lh-career-domain'},
        h('h4', {class: 'lh-career-domain-title', text: item.domain}),
        h('p', {class: 'lh-career-domain-order', text: item.order}),
        h('p', {class: 'lh-small'}, h('b', {text: '1. Foundations: '}), item.l0),
        h('p', {class: 'lh-small'}, h('b', {text: '2. Intermediate: '}), item.l1),
        h('p', {class: 'lh-small'}, h('b', {text: '3. Lab Target: '}), item.l2),
        h('p', {class: 'lh-small'}, h('b', {text: 'Libraries & tools: '}), item.libs)))));

  const stageNodes = STAGES.map((stage, idx) => {
    const sb = h('span', {class: 'lh-badge'});
    stageBadges.set(stage.id, sb);

    const groupNodes = stage.groups.map(grp => {
      const gb = h('span', {class: 'lh-small lh-career-subsec-count'});
      groupBadges.set(grp.title, gb);

      const listNode = h('ul', {class: 'lh-career-steps'},
        grp.steps.map(step => {
          const input = h('input', {
            type: 'checkbox',
            checked: Boolean(checked[step.id]),
          });
          input.addEventListener('change', () => {
            checked[step.id] = input.checked;
            saveChecked(checked);
            refreshCounts();
          });
          return h('li', {class: 'lh-career-step'},
            h('label', null,
              input,
              h('span', {class: 'lh-career-step-id', text: step.id}),
              h('span', {class: 'lh-career-step-body'},
                h('span', {class: 'lh-career-step-text', text: step.label}),
                h('span', {class: 'lh-career-step-done'},
                  h('strong', {text: 'Done when: '}),
                  step.done))));
        }));

      return h('div', {class: 'lh-career-subsec'},
        h('div', {class: 'lh-career-subsec-head'},
          h('h3', {text: grp.title}),
          gb),
        listNode);
    });

    const det = h('details', {class: 'lh-career-stage'},
      h('summary', null,
        h('div', {class: 'lh-career-stage-title'},
          h('strong', {text: stage.title}),
          h('span', {class: 'lh-small', text: `${stage.when} · ${stage.iu}`})),
        sb),
      h('div', {class: 'lh-career-stage-body'}, groupNodes));
    if (idx <= 1) det.open = true;
    return det;
  });

  refreshCounts();

  return h('section', {class: 'lh-card lh-career-card', dataset: {part: 'degree-career-roadmap'}},
    h('div', {class: 'lh-career-head'},
      h('div', null,
        h('h2', {text: 'Frontier AI Labs Career Roadmap'}),
        h('p', {class: 'lh-small', text: 'IU B.Sc. Applied AI (2028-03-17) -> OpenAI, Anthropic, Google DeepMind, Mistral AI, Cohere & xAI.'})),
      badge),
    progressHost,
    labsBlock,
    gapsBlock,
    stackBlock,
    h('div', {class: 'lh-career-stages'}, stageNodes));
}
