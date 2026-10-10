# Python and production-AI source refresh - 2026-08-26

## Purpose

This note retains the current official-source verification used to audit the
Python P00-P14 roadmap. It supplements `source-manifest.json`; it does not
replace the durable curriculum or turn version-specific APIs into mastery
requirements.

## Confirmed coverage

- Python 3.14 documentation continues to distinguish cooperative `asyncio`,
  thread/process executors, and multiple-interpreter concurrency. P03 therefore
  retains async tasks, cancellation, bounded concurrency, threads, processes,
  backpressure, and workload-based method selection.
- Current PyTorch documentation continues to cover reproducibility limits,
  distributed data parallelism, mixed precision, and profiling. P07 treats
  these as reliability concepts after the learner owns basic training loops,
  checkpointing, and diagnosis.
- Current Hugging Face Transformers documentation preserves tokenization,
  attention masks, pretrained model loading, generation, and fine-tuning as
  separate operational concerns. P10 keeps tokenizer/model compatibility,
  masking, dtype/device, evaluation, model cards, and license boundaries.
- Current scikit-learn documentation continues to recommend pipelines to avoid
  inconsistent preprocessing and leakage. Its calibration guidance separates
  probability quality from discrimination. P05 therefore requires split-first
  design, fitted pipelines, calibration checks, threshold decisions, and a
  final untouched test set.
- Current pgvector documentation distinguishes exact search from HNSW/IVFFlat
  approximate search and documents recall, filtering, multitenancy, iterative
  scans, hybrid retrieval, reranking, memory, and latency tradeoffs. P11 keeps
  an exact-search oracle and explicit filtered-recall and isolation tests.
- Current MLflow documentation continues to define experiment tracking around
  parameters, code versions, metrics, and artifacts. P14 additionally requires
  data/configuration lineage, promotion evidence, rollback, and ownership.
- NIST continues to publish AI RMF 1.0 and the Generative AI Profile while an
  AI RMF revision is in progress. P14 therefore teaches durable risk-management
  functions and requires a freshness check rather than freezing one edition.
- OWASP's GenAI guidance remains a changing security reference. P12-P14 treat
  prompt injection, excessive agency, data disclosure, supply-chain risk,
  authorization, least privilege, and incident response as tested controls.

## Primary links checked

- Python concurrency: https://docs.python.org/3/library/concurrency.html
- Python asyncio: https://docs.python.org/3/library/asyncio.html
- PyTorch reproducibility: https://docs.pytorch.org/docs/stable/notes/randomness.html
- PyTorch distributed: https://docs.pytorch.org/docs/stable/distributed.html
- Hugging Face Transformers: https://huggingface.co/docs/transformers/index
- Hugging Face fine-tuning: https://huggingface.co/docs/transformers/main/training
- scikit-learn pitfalls: https://scikit-learn.org/stable/common_pitfalls.html
- scikit-learn calibration: https://scikit-learn.org/stable/modules/calibration.html
- pgvector: https://github.com/pgvector/pgvector
- MLflow tracking: https://mlflow.org/docs/latest/tracking
- NIST AI RMF: https://www.nist.gov/itl/ai-risk-management-framework
- NIST Generative AI Profile: https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf
- OWASP GenAI Security Project: https://genai.owasp.org/llm-top-10/

## Curriculum inference boundary

The source authorities support technical mechanisms and risk controls. The
phase order, effort ranges, 15-project sequence, seeded-fault gates, independent
transfer tasks, and delayed-retention rule are Learning Protocol curriculum
inferences and must not be attributed to those sources.
