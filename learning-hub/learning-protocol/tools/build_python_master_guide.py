#!/usr/bin/env python3
"""Build the Python zero-to-production-AI master continuation guide."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.gen_utils import (  # noqa: E402
    add_callout,
    add_readable_paragraphs,
    add_rich_text,
    add_table_with_header,
    apply_compact_density,
    style_document,
)


PHASE_GUIDANCE = {
    "P00": {
        "purpose": "Establish computational ownership before complexity increases. The learner defines behavior, predicts execution, controls AI permissions, and owns the acceptance oracle.",
        "mental_models": ["A program is a state transition with explicit inputs, outputs, invariants, errors, and side effects.", "Generated code is an untrusted contribution, not evidence of understanding or correctness.", "Debugging begins with reproduction, observation, and a falsifiable hypothesis."],
        "failure_modes": ["Starting implementation before defining expected behavior.", "Accepting a successful demo as proof of boundary and failure behavior.", "Letting an assistant replace the learner's tests or correctness oracle."],
    },
    "P01": {
        "purpose": "Build durable fluency with Python values, control flow, collections, functions, files, exceptions, modules, and command-line programs.",
        "mental_models": ["Names bind to objects; mutability and aliasing determine whether changes are shared.", "Functions are contracts and dependency boundaries, not only reusable syntax.", "Exceptions represent expected failure channels that must be designed and tested."],
        "failure_modes": ["Memorizing syntax without tracing values and types.", "Mixing input/output with business logic until neither can be tested.", "Catching broad exceptions and hiding the original failure evidence."],
    },
    "P02": {
        "purpose": "Turn scripts into maintainable software through environments, object design, testing, typing, packaging, and secure dependency review.",
        "mental_models": ["A package is a reproducible installable contract, not merely a directory.", "Types and tests cover different failure classes and should reinforce each other.", "Dependencies expand the trust and maintenance boundary of the system."],
        "failure_modes": ["Testing only happy paths or implementation details.", "Using inheritance where composition and explicit interfaces are clearer.", "Adding libraries without checking provenance, licenses, advisories, or necessity."],
    },
    "P03": {
        "purpose": "Add the systems foundation needed for reliable applications: algorithms, SQL, HTTP, concurrency, cancellation, retries, and backpressure.",
        "mental_models": ["Data structures encode performance tradeoffs and invariants.", "Database transactions protect state transitions; indexes exchange write cost and space for query behavior.", "Concurrency requires ownership, cancellation, bounded work, idempotency, and failure propagation."],
        "failure_modes": ["Choosing an algorithm from habit without measuring constraints.", "Retrying non-idempotent work blindly.", "Launching unbounded tasks or losing exceptions from background work."],
    },
    "P04": {
        "purpose": "Build reproducible numerical and data workflows with NumPy, pandas, SciPy, SQL, visualization, statistics, and notebooks.",
        "mental_models": ["Array shape, dtype, strides, views, and broadcasting are part of program correctness.", "A data transformation is a versioned contract with provenance and quality checks.", "A visualization is an argument whose scales, uncertainty, and omissions must remain truthful."],
        "failure_modes": ["Silent dtype coercion, copied views, or misaligned indexes.", "Treating a notebook's execution history as a reproducible pipeline.", "Reporting statistical significance without effect size, uncertainty, or assumptions."],
    },
    "P05": {
        "purpose": "Develop leakage-resistant classical machine-learning judgment before deep-learning complexity.",
        "mental_models": ["The baseline, split strategy, metric, and deployment decision define the experiment.", "Preprocessing belongs inside the fitted pipeline and must not learn from held-out data.", "Probability quality, subgroup errors, and operational thresholds matter beyond aggregate accuracy."],
        "failure_modes": ["Splitting after preprocessing or feature selection.", "Selecting metrics that do not match the decision cost.", "Tuning against the final test set or presenting interpretation as causality."],
    },
    "P06": {
        "purpose": "Understand neural networks from first principles by implementing forward computation, losses, gradients, backpropagation, and checks without framework magic.",
        "mental_models": ["A network is a composition of differentiable functions with explicit tensor shapes.", "Backpropagation applies the chain rule while accumulating gradients along every path.", "Finite differences are a diagnostic oracle, not a scalable training method."],
        "failure_modes": ["Shape broadcasting that produces plausible but wrong results.", "Incorrect gradient accumulation or activation derivatives.", "Trusting falling loss without gradient checks and controlled baselines."],
    },
    "P07": {
        "purpose": "Build reliable PyTorch training systems with explicit data, model, optimization, validation, checkpoint, reproducibility, and profiling contracts.",
        "mental_models": ["Autograd records operations on tensors; it does not replace shape and gradient reasoning.", "Training and evaluation modes change behavior and must be controlled explicitly.", "A checkpoint is useful only when model, optimizer, scheduler, configuration, and data state can be resumed consistently."],
        "failure_modes": ["Missing zero_grad, train/eval transitions, or device moves.", "Comparing experiments with different seeds, data orders, or preprocessing.", "Optimizing throughput before profiling the real bottleneck."],
    },
    "P08": {
        "purpose": "Learn convolutional inductive biases and build computer-vision systems that remain correct under shape changes, augmentation, transfer learning, and distribution shift.",
        "mental_models": ["Convolution shares local filters; padding, stride, dilation, and kernel size determine output shape and receptive field.", "Augmentation is part of the training distribution and must never leak validation information.", "Vision evaluation needs task metrics plus slice and corruption analysis."],
        "failure_modes": ["Hard-coded flatten dimensions and unnoticed channel-order errors.", "Applying random augmentation to validation or test data.", "Using transfer learning without matching normalization, licenses, and model-card constraints."],
    },
    "P09": {
        "purpose": "Understand recurrent computation, gated memory, sequence batching, temporal leakage, and sequence-specific evaluation before moving to attention.",
        "mental_models": ["A recurrent model reuses a transition function while carrying state through time.", "LSTM and GRU gates regulate information and gradient flow; they do not eliminate evaluation mistakes.", "Padding, masking, packing, state reset, and temporal splits are correctness concerns."],
        "failure_modes": ["Randomly splitting time-dependent examples and leaking future context.", "Including padded positions in losses or metrics.", "Carrying hidden state across unrelated sequences or batches."],
    },
    "P10": {
        "purpose": "Build attention and transformer literacy from tokenization and tensor shapes through masking, blocks, training objectives, fine-tuning, generation, and ablation.",
        "mental_models": ["Attention computes content-dependent weighted aggregation under an explicit mask.", "Tokenization, position information, objective alignment, and decoding jointly determine behavior.", "Pretrained models carry model-card, license, data, dtype, memory, and evaluation boundaries."],
        "failure_modes": ["Mask polarity or broadcasting errors that leak future tokens.", "Shifted-target mistakes that produce misleading loss.", "Fine-tuning without a baseline, held-out evaluation, or resource accounting."],
    },
    "P11": {
        "purpose": "Build semantic retrieval with exact-search oracles, approximate indexes, metadata filtering, hybrid ranking, reranking, isolation, and measured tradeoffs.",
        "mental_models": ["Embeddings define a representation; the distance function and normalization define comparison.", "Approximate nearest-neighbor indexes trade recall for latency, memory, and build cost.", "Filtering and tenant isolation affect both security and retrieval quality."],
        "failure_modes": ["Evaluating an ANN index without an exact-search baseline.", "Ignoring filtered-query recall or cross-tenant exposure.", "Comparing latency without controlling corpus size, hardware, concurrency, and cache state."],
    },
    "P12": {
        "purpose": "Build RAG systems whose ingestion, retrieval, generation, citations, authorization, deletion, abstention, and adversarial behavior are evaluated separately.",
        "mental_models": ["RAG is a pipeline of versioned stages, not a single prompt.", "Retrieval quality, grounding, citation correctness, and answer usefulness require separate metrics.", "Retrieved text is untrusted data and must not gain tool or instruction authority."],
        "failure_modes": ["Judging quality from a few hand-picked answers.", "Allowing unauthorized chunks into retrieval or citations.", "Failing to propagate updates and deletions through chunks, embeddings, caches, and indexes."],
    },
    "P13": {
        "purpose": "Build bounded tool-using agents with typed contracts, least privilege, approvals, budgets, durable state, replay, retries, and adversarial evaluation.",
        "mental_models": ["An agent is a policy operating inside a capability and state boundary.", "Tool schemas validate shape; authorization validates whether an action may occur.", "Traces, idempotency keys, budgets, and receipts make recovery and audit possible."],
        "failure_modes": ["Treating model intent as authorization.", "Retrying side effects without idempotency or compensation.", "Granting filesystem, shell, network, or credentials beyond the bounded task."],
    },
    "P14": {
        "purpose": "Integrate Python, data, ML, AI, security, and operations into a production system that can be observed, governed, changed, and recovered.",
        "mental_models": ["Production readiness is a lifecycle property spanning code, data, model, configuration, infrastructure, and ownership.", "SLIs, SLOs, canaries, rollback, and incident response turn reliability into observable commitments.", "Responsible AI requires measured risks, documented limits, human oversight, and maintained controls."],
        "failure_modes": ["Deploying an artifact that cannot be reproduced from a clean environment.", "Monitoring only uptime while ignoring quality, drift, latency, cost, and subgroup behavior.", "Keeping no tested rollback path, incident runbook, or lifecycle owner."],
    },
}


LIBRARY_GUIDE = [
    ("Python standard library", "Core language, pathlib, json/csv, logging, sqlite3, asyncio, concurrent.futures", "Learn first; prefer it when it keeps the system smaller and auditable."),
    ("pytest + typing", "Behavioral tests, fixtures, parametrization, protocols, generic interfaces", "Use together: tests check examples and failures; types check interface consistency."),
    ("NumPy", "Dense arrays, broadcasting, vectorization, numerical kernels", "Own shapes, dtypes, views, numerical stability, and memory behavior."),
    ("pandas + SQL", "Tabular transformations and relational data systems", "Use explicit schemas, keys, missing-data policy, joins, transactions, and provenance."),
    ("SciPy", "Scientific algorithms, optimization, statistics, signal and spatial tools", "Check assumptions and compare against simple or simulated oracles."),
    ("Matplotlib + seaborn", "Explanatory and exploratory visualization", "Label units, uncertainty, denominators, scales, and excluded data."),
    ("scikit-learn", "Classical estimators, pipelines, model selection, calibration, inspection", "Keep preprocessing inside pipelines and preserve a final untouched test set."),
    ("PyTorch", "Autograd, neural-network training, accelerators, profiling, distributed concepts", "Maintain shape tests, tiny-batch overfit checks, checkpoints, and reproducible comparisons."),
    ("Hugging Face Transformers", "Tokenizers, pretrained transformers, training and generation", "Respect masks, dtype/device, model cards, licenses, data limits, and held-out evaluation."),
    ("pgvector or FAISS", "Exact and approximate vector retrieval", "Measure recall against exact search; test filtering, isolation, reranking, latency, and memory."),
    ("FastAPI", "Typed HTTP service boundaries", "Add authentication, authorization, validation, timeouts, rate limits, and operational tests."),
    ("MLflow", "Experiment tracking, artifacts, lineage, registry and promotion", "Track code, data, configuration, metrics, artifacts, and environment together."),
    ("OpenTelemetry + Prometheus", "Logs, traces, metrics, SLIs and alerting", "Instrument user-visible behavior, dependencies, errors, latency, quality, and cost."),
]


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def bullet(doc, text: str) -> None:
    paragraph = doc.add_paragraph(style="List Bullet")
    add_rich_text(paragraph, text)


def topic_focus(title: str) -> str:
    lower = title.lower()
    if any(word in lower for word in ("testing", "oracle", "verification", "evaluation", "metrics")):
        return "Define an independent expected result, cover boundary and failure behavior, and measure changed-context performance."
    if any(word in lower for word in ("security", "permission", "authorization", "privacy", "supply-chain")):
        return "Threat-model the capability, enforce least privilege, test denials, and retain auditable evidence."
    if any(word in lower for word in ("async", "thread", "process", "retries", "idempotency", "concurrency")):
        return "Trace ownership, scheduling, cancellation, bounded work, failure propagation, and recovery."
    if any(word in lower for word in ("model", "learning", "network", "attention", "transformer", "cnn", "rnn", "lstm", "gru")):
        return "Trace tensor shapes and objectives, establish a simple baseline, diagnose failure modes, and test transfer."
    if any(word in lower for word in ("data", "sql", "pandas", "numpy", "scipy", "statistics")):
        return "Specify schemas, shapes, assumptions, provenance, quality checks, and reproducibility evidence."
    if any(word in lower for word in ("deployment", "container", "observability", "telemetry", "drift", "rollback")):
        return "Define operational behavior, version every dependency, instrument the service, and rehearse failure recovery."
    return "Explain the mechanism and invariants, implement a bounded example, test failures, and repeat in a changed context."


def build_legacy_python_master_guide(output_path: Path) -> Path:
    from docx import Document
    from docx.shared import Inches

    knowledge = ROOT / "knowledge/python-zero-to-ai"
    program = load_json(knowledge / "program.json")
    matrix = load_json(knowledge / "competency-matrix.json")
    projects = load_json(knowledge / "project-ladder.json")["projects"]
    source_manifest = load_json(knowledge / "source-manifest.json")
    matrix_by_id = {phase["phase_id"]: phase for phase in matrix["phases"]}
    projects_by_phase = {project["phase"]: project for project in projects}
    sources = {item["id"]: item for item in source_manifest.get("sources", [])}
    for item in program.get("sources", []):
        sources.setdefault(item["id"], item)

    doc = Document()
    style_document(
        doc,
        "Python from Zero to Production AI",
        "Master Study Guide, Roadmap, Project Ladder, and AI-Coding Discipline",
        course_code="PY-ZERO-AI",
        institution="Learning Protocol",
        source_note="Built from retained official documentation, standards, primary research, and locally authored curriculum in knowledge/python-zero-to-ai/.",
        kicker="MASTER LEARNING PATH",
        whats_inside="15 progressive phases, 80 competencies, 15 evidence-bearing projects, common-library guidance, production gates, and external-tutor continuity.",
    )
    apply_compact_density(doc)

    doc.add_heading("How to use this master guide", level=1)
    add_readable_paragraphs(doc, "Use this guide with the four-document foundation pack. The foundation Study Guide and Worked Examples teach the 18 core units in depth; this master guide keeps the complete P00-P14 pathway visible and adds the advanced continuation through computer vision, sequence models, transformers, retrieval, RAG, agents, and production AI.")
    add_callout(doc, "Do not advance because a document was read or an AI-generated solution ran once. Advance only after independent construction, explanation, an independent oracle, seeded-fault repair, changed-context transfer, and delayed retention.", label="Mastery rule", kind="warning")
    for text in (
        "Start with P00 and use the diagnostic gate to determine whether any foundational phase can be accelerated.",
        "Study one bounded topic, predict behavior before running code, and preserve a small evidence artifact.",
        "Complete each phase project, repair the seeded fault, and defend the design without relying on the generating assistant.",
        "Record confirmed evidence through the Learning Protocol session and tutor-handoff workflow.",
    ):
        bullet(doc, text)

    roadmap = ROOT / "output/status/maps/python-ai-roadmap.png"
    if roadmap.is_file():
        doc.add_heading("Complete roadmap", level=1)
        doc.add_picture(str(roadmap), width=Inches(6.65))
    rows = []
    for phase in program["phases"]:
        project = projects_by_phase.get(phase["id"], {})
        rows.append((phase["id"], phase["title"], phase["effort_hours"], project.get("title", "Knowledge gate")))
    add_table_with_header(doc, ("Phase", "Capability", "Estimated hours", "Primary artifact"), rows, widths_dxa=(800, 3500, 1200, 3860), body_size=8.8, auto_math=False)

    doc.add_heading("Capability and library map", level=1)
    add_callout(doc, "Libraries are examples of durable capability categories, not a permanent dependency checklist. Learn to evaluate unfamiliar libraries from official documentation, minimal experiments, tests, provenance, and maintenance signals.", label="Library rule", kind="info")
    add_table_with_header(doc, ("Tool or layer", "Primary use", "Non-negotiable learning boundary"), LIBRARY_GUIDE, widths_dxa=(1800, 3000, 4560), body_size=8.7, auto_math=False)

    topic_by_id = {item["id"]: item for item in program["topics"]}
    for phase in program["phases"]:
        phase_id = phase["id"]
        matrix_phase = matrix_by_id[phase_id]
        guidance = PHASE_GUIDANCE[phase_id]
        project = projects_by_phase[phase_id]
        topic_rows = []
        for topic_id in phase["topic_ids"]:
            topic = topic_by_id[topic_id]
            topic_rows.append((topic["title"], topic_focus(topic["title"]), "Build + explain + test + repair + transfer"))

        heading = doc.add_heading(f"{phase_id} - {phase['title']}", level=1)
        heading.paragraph_format.page_break_before = True
        add_table_with_header(doc, ("Effort", "Prerequisites", "Project", "Exit gate"), [(
            f"{phase['effort_hours']} hours",
            ", ".join(matrix_phase.get("prerequisites", [])) or "None",
            f"{project['id']} - {project['title']}",
            "Independent artifact + defense + repair + delayed transfer",
        )], widths_dxa=(1200, 1400, 2600, 4160), body_size=8.8, auto_math=False)
        add_readable_paragraphs(doc, guidance["purpose"])

        doc.add_heading("Mental models", level=2)
        for item in guidance["mental_models"]:
            bullet(doc, item)
        doc.add_heading("Core competencies", level=2)
        for item in matrix_phase["competencies"]:
            bullet(doc, item)
        doc.add_heading("Detailed topic map", level=2)
        add_table_with_header(doc, ("Topic", "Study focus", "Required evidence"), topic_rows, widths_dxa=(2200, 4000, 3160), body_size=8.5, auto_math=False)
        doc.add_heading("Common failure modes", level=2)
        for item in guidance["failure_modes"]:
            bullet(doc, item)

        doc.add_heading(f"Project {project['id']} - {project['title']}", level=2)
        add_readable_paragraphs(doc, f"Required evidence: **{project['required_evidence']}**")
        add_callout(doc, project["ai_policy"], label="AI-use boundary", kind="warning")
        doc.add_heading("Observable evidence and knowledge gate", level=2)
        for item in matrix_phase["observable_evidence"]:
            bullet(doc, item)
        add_callout(doc, matrix_phase["knowledge_gate"], label="Phase gate", kind="success")

        doc.add_heading("Knowledge check", level=2)
        for item in (
            f"Explain the central invariants and failure modes of {phase['title'].lower()} without notes.",
            f"Build a minimal changed-context artifact for {phase['title'].lower()} and define the expected result before implementation.",
            "Diagnose one seeded defect, identify the violated invariant, and add a regression test that would have caught it.",
            "State what AI assistance was used and identify which evidence remains independently produced.",
        ):
            bullet(doc, item)

        refs = []
        for source_id in matrix_phase.get("source_ids", []):
            item = sources.get(source_id)
            if item:
                refs.append((source_id, item.get("title", item.get("role", "Source")), item.get("url", "")))
        if refs:
            doc.add_heading("Primary authorities for this phase", level=2)
            add_table_with_header(doc, ("ID", "Authority", "Link"), refs, widths_dxa=(1300, 3000, 5060), body_size=8.0, auto_math=False)

    heading = doc.add_heading("The complete 15-project ladder", level=1)
    heading.paragraph_format.page_break_before = True
    add_readable_paragraphs(doc, "Projects are cumulative evidence, not decorative portfolio pieces. Each project must have a written behavior contract, independent tests, dependency and permission review, a seeded-fault repair, a no-AI changed-context task, and delayed retention evidence.")
    project_rows = [(item["id"], item["phase"], item["title"], item["required_evidence"]) for item in projects]
    add_table_with_header(doc, ("Project", "Phase", "Artifact", "Required evidence"), project_rows, widths_dxa=(900, 700, 2300, 5460), body_size=8.2, auto_math=False)

    doc.add_heading("AI-assisted coding without false confidence", level=1)
    for heading, text in (
        ("1. Specify", "Write inputs, outputs, invariants, errors, side effects, permissions, and acceptance evidence before implementation."),
        ("2. Predict", "Trace representative examples and define expected results independently."),
        ("3. Bound assistance", "Declare whether AI may explain, suggest, scaffold, implement, debug, or review; never grant implicit tools or permissions."),
        ("4. Inspect", "Review every changed line, dependency, data path, secret boundary, and external effect."),
        ("5. Verify", "Test success, boundary, invalid-input, failure, recovery, security, and changed-context behavior."),
        ("6. Defend", "Explain architecture, tradeoffs, limitations, and failure handling without relying on the generated answer."),
        ("7. Retain", "Repeat a related task after delay and repair a new defect without reusing the original solution."),
    ):
        paragraph = doc.add_paragraph()
        add_rich_text(paragraph, f"**{heading}:** {text}")

    doc.add_heading("External tutor continuity", level=1)
    add_readable_paragraphs(doc, "Generate the start prompt from repository state, study one bounded objective, close with the strict tutor-session JSON report, review and confirm the evidence, import it idempotently, and regenerate the living roadmap. An external tutor may propose evidence but cannot mark mastery.")
    for command in (
        "python scripts/tutor_handoff.py --workspace <ws> start-prompt --program python-zero-to-ai --output <prompt.md>",
        "python scripts/tutor_handoff.py --workspace <ws> report-template --program python-zero-to-ai --objective \"...\" --output <report.json>",
        "python scripts/tutor_handoff.py --workspace <ws> import-report --report <report.json>",
        "python scripts/render_learning_dashboard.py --workspace <ws> --output-dir output/status",
    ):
        paragraph = doc.add_paragraph()
        add_rich_text(paragraph, command, name="Aptos Mono", size=9)

    doc.add_heading("Specialization branches after the core", level=1)
    branch_rows = [
        ("Computer vision", "Detection, segmentation, multimodal vision, deployment on constrained devices", "P07-P08 and P14"),
        ("NLP and language models", "Advanced fine-tuning, evaluation, alignment, efficient inference, multilingual systems", "P07, P10-P14"),
        ("Recommender systems", "Ranking, candidate generation, implicit feedback, counterfactual evaluation", "P04-P07, P11, P14"),
        ("Reinforcement learning", "MDPs, value/policy methods, simulation, offline evaluation, safety", "P04-P07 plus a dedicated branch"),
        ("Distributed training", "Data/model parallelism, sharding, communication, fault tolerance, efficiency", "P07 and P14"),
        ("Data and ML platforms", "Orchestration, feature/data contracts, lineage, streaming, governance", "P03-P05 and P14"),
        ("AI security and assurance", "Threat modeling, red teaming, privacy, access control, supply chain, incident response", "P02, P12-P14"),
    ]
    add_table_with_header(doc, ("Branch", "Additional scope", "Core prerequisites"), branch_rows, widths_dxa=(1900, 4400, 3060), body_size=8.6, auto_math=False)
    add_callout(doc, "The core is intentionally broad but finite. Completion means independent capability across the common professional spine and readiness to learn a specialization from authoritative sources; it does not mean every Python library or AI subfield has been exhausted.", label="Completion boundary", kind="info")

    doc.add_heading("Source, freshness, and research retention", level=1)
    add_readable_paragraphs(doc, "All curriculum knowledge, project definitions, source manifests, and the dated 2026-08-26 official-source refresh are retained under knowledge/python-zero-to-ai/. Versioned library behavior and security guidance must be rechecked before a major rebuild or production deployment.")
    source_rows = []
    for source_id in sorted(sources):
        item = sources[source_id]
        source_rows.append((source_id, item.get("title", item.get("role", "Source")), item.get("authority", item.get("role", "")), item.get("url", "")))
    add_table_with_header(doc, ("ID", "Source", "Type or role", "URL"), source_rows, widths_dxa=(1200, 2500, 1800, 3860), body_size=7.6, auto_math=False)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output_path)
    return output_path


def build_python_master_guide(output_path: Path) -> Path:
    from tools.build_docs import build_study_guide, BuildContext
    package = load_json(ROOT / "input/python_zero_to_ml_ai/study_package.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ctx = BuildContext(package, [ROOT / "input/python_zero_to_ml_ai", output_path.parent])
    build_study_guide(package, ctx).save(output_path)
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "output/python_zero_to_ml_ai/Study_Guide.docx")
    args = parser.parse_args()
    path = build_python_master_guide(args.output.resolve())
    print(json.dumps({"output": str(path)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
