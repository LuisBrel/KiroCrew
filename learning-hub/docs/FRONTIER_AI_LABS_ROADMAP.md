# Frontier AI Labs Career & Skill Roadmap (B.Sc. Applied AI -> OpenAI / Anthropic / DeepMind / Mistral / xAI / Cohere)

> Tailored for **IU B.Sc. Applied Artificial Intelligence (`FS-OI-BAAI`, 180 ECTS, target graduation `2028-03-17`)** based on `data/degree/progress.json` and current job postings from **OpenAI**, **Anthropic**, **Google DeepMind**, **Mistral AI**, **Cohere**, and **xAI**.
> Also rendered interactively inside Learning Hub at **Learning -> Degree -> Frontier AI Labs Career Roadmap** (`ui/app/views/career-roadmap.mjs`).

---

## 1. What Frontier AI Labs Are Asking For

| Lab & Role | Core Stack | Primary Differentiator | Entry Path for Graduates |
|---|---|---|---|
| **OpenAI** — Applied AI Engineer (Startups) / Applied AI Architect / Research Engineer / New Grad SWE | Python, TypeScript/React, Postgres, PyTorch, RL pipelines | Turning ambiguous startup/customer failure modes into **reproducible evals & benchmarks** + RL/training intuition | **Emerging Talent / SWE (New Grad)**, **Research Engineer (Early Career)** |
| **Anthropic** — Applied AI Engineer / Forward Deployed Engineer (FDE) | Python, TypeScript, MCP, RAG, Docker, CI/CD, AWS/GCP | **Agentic tool-use loops**, context engineering, **automated evals & safety guardrails**, live system design | **Applied AI / FDE** (with strong shipped agent/eval portfolio) |
| **Google DeepMind** — Research Engineer / Applied AI Engineer | **Python + C++**, **JAX / PyTorch**, Transformers, RL, VLA | Translating SOTA papers into clean, scalable production code + experiment rigor & red-teaming | **Research Engineer (Early Career)** |
| **Mistral AI** — Applied AI / Solutions Engineer | Python (**PyTorch**, **FastAPI**), TS/C++, Docker/K8s | **Open-weight deployment & inference optimization** (latency, throughput, GPU cost) | **Applied AI / Solutions Engineer** (EU hubs: Paris, London, Berlin, Munich) |
| **Cohere & xAI** — Applied AI / FDE | Python/TS (Cohere); Python + C++/Ray/Spark/K8s (xAI) | Hybrid RAG + reranking + guardrails (Cohere); embedded systems-level debugging & post-training infra (xAI) | **Applied AI / FDE** |

---

## 2. Complete Curriculum by Domain (Foundations -> Lab Target, in Learning Order)

1. **Python (Syntax -> Production Async)**
   - *Order:* Syntax & Data Structures -> Functions/OOP -> Typing & Testing -> Async & APIs
   - *1. Foundations:* Variables, control flow, lists/dicts/sets/tuples, comprehensions, file I/O, exceptions, virtualenvs.
   - *2. Intermediate:* Generators/iterators, decorators, context managers (`with`/`async with`), OOP, `dataclasses`, logging.
   - *3. Lab Target:* Strict type hints (`Protocol`, `Generic`), `pydantic` v2, `asyncio` (`Semaphore`, `TaskGroup`, timeouts), FastAPI SSE.
   - *Libraries & tools:* `uv`, `ruff`, `mypy`/`pyright`, `pytest` (fixtures, parametrize, monkeypatch), `pydantic`, `httpx`, `FastAPI`, `uvicorn`.

2. **HTTP, Networking, Auth & Caching**
   - *Order:* HTTP/JSON -> Streaming & Timeouts -> Auth & Isolation -> Multi-Layer Caching
   - *1. Foundations:* DNS, TCP/TLS basics, HTTP methods/status codes, headers, JSON payloads, `.env` & secret hygiene.
   - *2. Intermediate:* REST design, rate limiting (token bucket), retries with jitter, chunked transfer, SSE vs WebSockets, proxy timeouts.
   - *3. Lab Target:* OAuth2/OIDC/JWT middleware, RBAC/ABAC, exact-match cache (Redis), semantic embedding cache, provider prompt caching.
   - *Libraries & tools:* `httpx`, FastAPI middleware, `Redis`, `PyJWT` / `Authlib`, Nginx/load-balancer keep-alives, AWS PrivateLink concepts.

3. **Databases & Retrieval (SQL -> Hybrid RAG)**
   - *Order:* Relational SQL -> Migrations & Indexing -> Vector Search -> Hybrid RAG & Isolation
   - *1. Foundations:* Tables, primary/foreign keys, `SELECT`/`WHERE`/`GROUP BY`/`JOIN`s, transactions, ACID basics.
   - *2. Intermediate:* B-tree & GIN indexes, `EXPLAIN ANALYZE` query plans, N+1 avoidance, async DB pooling, schema migrations.
   - *3. Lab Target:* Document chunking, `pgvector` (HNSW), Postgres `tsvector` BM25, Reciprocal Rank Fusion, reranking, tenant RBAC filtering.
   - *Libraries & tools:* PostgreSQL, `pgvector`, `psycopg` / `SQLAlchemy` (async), `alembic`, `sentence-transformers` (cross-encoders).

4. **Data Structures & Algorithms (CoderPad Readiness)**
   - *Order:* Complexity -> Linear Structures -> Trees & Graphs -> DP & Concurrency Primitives
   - *1. Foundations:* Big-O time/space, arrays, strings, hash maps/sets, stacks, queues, recursion.
   - *2. Intermediate:* Two pointers, sliding window, binary search, heaps/priority queues, tries, intervals.
   - *3. Lab Target:* Trees/BFS/DFS, topological sort, dynamic programming, LRU Cache, thread/async-safe Rate Limiter.
   - *Libraries & tools:* Python stdlib (`collections`, `heapq`, `bisect`, `functools.lru_cache`, `threading`/`asyncio` locks).

5. **Math, Statistics & Core ML (Theory -> PyTorch)**
   - *Order:* Linear Algebra & Calculus -> Probability & Stats -> Classical ML -> Deep Learning & Transformers
   - *1. Foundations:* Vectors/matrices/dot products, derivatives/chain rule, probability distributions, mean/variance/Bayes.
   - *2. Intermediate:* Matrix rank/SVD, gradients/backprop, cross-entropy loss, train/val/test splits, bias-variance, regularization.
   - *3. Lab Target:* Transformers (QKV attention, LayerNorm, RoPE), AdamW, mixed precision (`bf16`), bootstrap CIs, McNemar test, ECE.
   - *Libraries & tools:* `NumPy`, `PyTorch` (`nn.Module`, autograd, `DataLoader`), `scikit-learn`, `scipy.stats`.

6. **AI Engineering, Agents & Evals**
   - *Order:* Tokenization & Prompts -> Tool Loops & MCP -> Guardrails & Tracing -> Eval Harnesses
   - *1. Foundations:* BPE tokenization, token-to-word ratios, context window limits, system vs user prompts, few-shot.
   - *2. Intermediate:* Structured JSON outputs, raw tool-calling loops, step budgets, error recovery, MCP servers.
   - *3. Lab Target:* Prompt-injection defense, deterministic + calibrated LLM-as-judge evals, `pass^k`, OpenTelemetry tracing, CI gates.
   - *Libraries & tools:* `openai` / `anthropic` SDKs, `mcp` (Model Context Protocol), `jsonschema`, OpenTelemetry / structured JSON logs.

7. **Post-Training, RL & Inference Systems**
   - *Order:* Fine-Tuning Basics -> SFT & LoRA -> Preference/RLVR -> Serving & GPU Benchmarks
   - *1. Foundations:* Forward/decode phases, logits/temperature/top-p, memory footprint of weights (FP16 vs INT4).
   - *2. Intermediate:* Instruction dataset formatting, SFT, LoRA/QLoRA, synthetic data generation + verifier filtering.
   - *3. Lab Target:* DPO / GRPO / RLVR, reward hacking diagnostics, continuous batching, PagedAttention, KV-cache, TTFT/ITL benchmarks.
   - *Libraries & tools:* HuggingFace `transformers`, `peft`, `trl`, `JAX`/`Flax` (`jit`/`vmap`/`grad`), `vLLM` / `SGLang` / `MLX`.

8. **TypeScript, Infra & Distributed Systems**
   - *Order:* Git & Linux -> TypeScript/React -> Docker & CI -> Cloud & GPU Infra
   - *1. Foundations:* Shell/bash, SSH, Git (branch, merge, rebase, bisect), basic HTML/JS/CSS.
   - *2. Intermediate:* Strict TypeScript types, React hooks, fetch/SSE streaming UI, multi-stage Dockerfiles, Docker Compose.
   - *3. Lab Target:* GitHub Actions CI/CD, structured observability, AWS/GCP basics, HBM vs SRAM, Kubernetes & Ray GPU basics.
   - *Libraries & tools:* Git, TypeScript, React, Vite, Docker, GitHub Actions, Ray / Kubernetes.

---

## 3. Minimal-Step Execution Plan (Nov 2026 -> March 2028, 50 Steps)

- **Stage 0 (Week 1):** Weekly split (60/25/15), 3 pinned GitHub repos, Python CI template (`ruff`/`mypy`/`pytest`), `notes/engineering-log.md`.
- **Stage 1 (Nov 2026 -> Apr 2027):** `1A` Python + HTTP/SSE + Auth/JWT + Postgres/Alembic + TS/React + Docker deploy; `1B` 40 DSA problems + LRU/Rate Limiter + 5 timed mocks; `1C` NumPy SVD/attention + bootstrap/McNemar stats + PyTorch Transformer block.
- **Stage 2 (May 2027 -> Aug 2027):** `2A` BPE tokenization + tenant-isolated ingestion + `pgvector`/BM25 hybrid RAG + cross-encoder reranking + citations + Redis/semantic/prompt caching; `2B` raw tool-calling loop + MCP server + OpenTelemetry/trace_id logging + prompt-injection/PII guardrails.
- **Stage 3 (Sep 2027 -> Nov 2027):** `3A` Reusable eval harness (`evalkit`) with 50-100 JSONL cases, Tier 1 deterministic graders, Tier 2 calibrated LLM-as-judge (>= 85% agreement), `pass@1`/`pass^k`/bootstrap CIs, failure taxonomy, and CI regression gate.
- **Stage 4 (Nov 2027 -> Jan 2028):** `4A` SFT+LoRA, synthetic data + verifier filtering, DPO/GRPO/RLVR, JAX tutorial; `4B` vLLM/SGLang/MLX serving + TTFT/ITL/tok/s & quantization benchmarks + GPU memory hierarchy.
- **Stage 5 (Mid 2027 -> Mar 2028):** `5A` AI startup internship (60 ECTS `later_credits`), Bachelor Thesis on evals/RLVR, 3 polished repos, 2-3 empirical write-ups.
- **Stage 6 (Oct 2027 -> Mar 2028):** `6A` 1-page Ashby resume, 6 GenAI System Design drills, 4 debugging critiques, 5 STAR stories, Wave 1 & Wave 2 applications across London, Berlin, Munich, Paris, and Stockholm.
