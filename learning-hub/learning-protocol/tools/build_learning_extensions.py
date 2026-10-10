#!/usr/bin/env python3
"""Build canonical German A1-B2 and Python-to-AI knowledge extensions.

This compiler exports maintained knowledge; it does not itself rebuild every course guide.
It exports the richer level-specific German contracts, publishes explicit competency
and project matrices, writes editable Mermaid maps, and optionally refreshes the
stable output/german and output/python snapshots.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import sys
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from tools.german_grammar_curriculum import DOMAIN_LESSONS
from tools.build_python_master_guide import build_python_master_guide
INPUT = ROOT / "input"
KNOWLEDGE = ROOT / "knowledge"
OUTPUT = ROOT / "output"


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def slugify(value: str) -> str:
    value = value.lower().replace("ß", "ss")
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return re.sub(r"-+", "-", value).strip("-") or "item"


def normalize_lemma(value: str) -> str:
    text = str(value).strip().lower()
    text = re.sub(r"\([^)]*\)", "", text)
    text = re.split(r"[/;]", text)[0]
    text = re.sub(r"^(der|die|das|den|dem|des|ein|eine|einen|einem|einer|eines)\s+", "", text)
    return re.sub(r"\s+", " ", text).strip()


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def export_grammar_curriculum() -> dict:
    inventory = json.loads((KNOWLEDGE / "german-a1-b2/grammar-inventory.json").read_text(encoding="utf-8"))
    levels = {}
    errors = []
    for level in ("A1", "A2", "B1", "B2"):
        authored = {item["domain"]: item for item in DOMAIN_LESSONS[level]}
        expected = inventory["levels"][level]
        missing = [domain for domain in expected if domain not in authored]
        extra = [domain for domain in authored if domain not in expected]
        if missing or extra:
            errors.append({"level": level, "missing": missing, "extra": extra})
        levels[level] = []
        for index, domain in enumerate(expected, start=1):
            item = dict(authored[domain])
            item["id"] = f"de.{level.lower()}.grammar.{index:02d}.{slugify(domain)}"
            item["level"] = level
            item["evidence_gate"] = ["recognition", "controlled production", "free production", "changed-context transfer", "delayed retention"]
            levels[level].append(item)
    if errors:
        raise ValueError(f"Grammar curriculum does not match inventory: {errors}")
    payload = {
        "schema_version": "1.0",
        "generated_at": now(),
        "scope": "Locally authored A1-B2 teaching curriculum; not an official exhaustive CEFR grammar list.",
        "levels": levels,
    }
    write_json(KNOWLEDGE / "german-a1-b2/grammar/grammar-curriculum.json", payload)
    return {level: len(items) for level, items in levels.items()}


GERMAN_OUTCOMES = {
    "A1": {
        "listening": "Recognize familiar words, times, places, and concrete information in very slow clear speech.",
        "reading": "Understand very short simple texts one phrase at a time and reread as needed.",
        "spoken-production": "Produce simple phrases about self, people, possessions, routines, and places.",
        "writing": "Complete basic forms and write isolated phrases and short practical messages.",
        "interaction": "Ask and answer simple questions with repetition or cooperative support.",
        "online-interaction": "Exchange formulaic messages and basic personal information.",
        "mediation": "Relay predictable information from simple signs, schedules, and notices.",
        "sociolinguistics": "Use greetings, introductions, thanks, apologies, and basic formal/informal address.",
        "pronunciation": "Remain intelligible in a learned repertoire with basic sound and word-stress control.",
    },
    "A2": {
        "listening": "Understand high-frequency language and slowly articulated speech for concrete needs.",
        "reading": "Understand short concrete texts using high-frequency everyday and work language.",
        "spoken-production": "Describe routines, people, past events, conditions, preferences, and plans in short sequences.",
        "writing": "Link simple sentences and write routine notes, messages, invitations, and personal correspondence.",
        "interaction": "Manage predictable transactions, arrangements, invitations, suggestions, and social exchanges.",
        "online-interaction": "Complete simple transactions and short predictable exchanges online.",
        "mediation": "Convey relevant points from short, clearly structured everyday texts or conversations.",
        "sociolinguistics": "Handle invitations, suggestions, apologies, politeness, and routine register choices.",
        "pronunciation": "Make familiar words generally clear using phrase chunking and basic sentence intonation.",
    },
    "B1": {
        "listening": "Understand main points and relevant details in clear everyday or job-related discourse.",
        "reading": "Understand straightforward factual texts related to personal and professional interests.",
        "spoken-production": "Sustain a reasonably fluent linear account of experiences, events, opinions, and plans.",
        "writing": "Produce connected narratives, explanations, summaries, and personal or formal correspondence.",
        "interaction": "Enter unprepared conversations, check information, explain problems, and support opinions.",
        "online-interaction": "Contribute connected messages and collaborate on routine problems online.",
        "mediation": "Relay main points from uncomplicated longer texts and support collaboration with questions.",
        "sociolinguistics": "Use common functions in a neutral register and observe salient politeness conventions.",
        "pronunciation": "Remain intelligible with useful sentence stress, narrative chunking, and self-repair.",
    },
    "B2": {
        "listening": "Understand complex discourse, extended argument, and broadcasts in standard or familiar varieties.",
        "reading": "Read independently, vary strategy, follow viewpoints, and use references selectively.",
        "spoken-production": "Give clear developed descriptions, presentations, and arguments with supporting examples.",
        "writing": "Produce clear structured texts that synthesize information and develop arguments and counterarguments.",
        "interaction": "Interact spontaneously, sustain views, negotiate alternatives, and manage formality.",
        "online-interaction": "Sustain multiparty discussion, clarify misunderstandings, and manage tone online.",
        "mediation": "Reliably convey arguments and details from complex structured texts and bridge perspectives.",
        "sociolinguistics": "Distinguish registers and interpret sociocultural cues without conspicuous inappropriacy.",
        "pronunciation": "Use clear articulation and generally appropriate stress and discourse intonation.",
    },
}

GERMAN_GRAMMAR = {
    "A1": [
        "noun gender, article, and plural", "nominative and accusative", "personal and possessive pronouns",
        "present tense and verb-second order", "sein and haben", "regular and common irregular verbs",
        "modal and separable verbs", "questions and negation", "imperative and polite requests",
        "numbers, dates, and time", "basic temporal and local prepositions", "coordination and sentence bracket",
        "basic adjective and adverb use", "compound nouns and transparent word families",
    ],
    "A2": [
        "perfect tense with haben and sein", "preterite of sein, haben, and modal verbs",
        "dative case and object pronouns", "reflexive and reciprocal verbs", "two-way prepositions",
        "adjective declension in common cases", "comparative and superlative", "weil, dass, wenn, and ob clauses",
        "future plans and temporal sequencing", "zu-infinitive patterns", "verb-preposition government",
        "pronominal adverbs introduction", "word formation with common prefixes and suffixes",
    ],
    "B1": [
        "narrative preterite and past perfect", "full relative clauses", "Konjunktiv II requests and hypotheses",
        "active and passive voice", "genitive and n-declension", "full common adjective declension",
        "indirect questions", "temporal, causal, conditional, final, and concessive clauses",
        "um zu and ohne zu infinitives", "prepositional verbs and adjective government", "da and wo compounds",
        "paired connectors", "participles as adjectives", "nominalization and extended word families",
    ],
    "B2": [
        "Konjunktiv I reported speech", "Konjunktiv II past and irrealis", "passive alternatives and state passive",
        "advanced connector systems", "nominal style and function-verb constructions",
        "extended participial attributes", "formal and genitive prepositions", "complex clause embedding",
        "information structure and expanded prefields", "modal particles and stance", "register and connotation",
        "advanced word formation and specialist compounds", "collocations, idioms, and stylistic alternatives",
        "formal punctuation and dense noun phrases",
    ],
}

GERMAN_PRONUNCIATION = {
    "A1": ["alphabet and spelling", "long and short vowels", "umlauts and diphthongs", "ich and ach sounds", "final devoicing", "initial sp and st", "basic word stress", "statement and question melody"],
    "A2": ["consonant clusters", "schwa and unstressed endings", "prefix and compound stress", "separable-prefix stress", "phrase chunking", "polite-request intonation"],
    "B1": ["sentence and contrastive stress", "narrative chunking", "subordination rhythm", "agreement, doubt, and correction intonation", "self-repair", "standard-variety recognition"],
    "B2": ["discourse prosody", "argument and contrast highlighting", "parenthetical phrasing", "deaccenting given information", "connected-speech recognition", "specialist-word stress prediction"],
}

GERMAN_THEMES = {
    "A1": ["identity and personal data", "countries and languages", "family and people", "numbers, dates, and time", "daily routine", "food and drink", "fruit and vegetables", "shopping, money, colors, and sizes", "housing, rooms, and furniture", "local places and directions", "transport", "weather", "basic health", "school and work identity", "leisure", "phone, post, and emergency services"],
    "A2": ["past experiences", "plans and appointments", "relationships and feelings", "travel and accommodation", "education and training", "work routines", "health care and the body", "household problems", "public services", "banking and insurance basics", "media and digital life", "celebrations and invitations", "consumer situations"],
    "B1": ["authorities and administration", "work and job search", "education and childcare", "banks and insurance", "shopping and consumer rights", "health", "media use", "mobility", "housing", "current events", "environment and sustainability", "cultural life", "social participation and conflict", "learning strategies"],
    "B2": ["society and public policy", "education policy", "science and technology", "environment", "economy and business", "culture and literature", "media criticism", "health debates", "mobility", "identity and relationships", "consumption and abstract values", "current affairs", "job applications and workplace life", "customer communication", "workplace regulation and conflict"],
}

SECTION_TAGS = {
    "german_a1": {
        "1.1": ["identity", "greetings", "countries", "languages"], "1.2": ["alphabet", "spelling", "pronunciation"],
        "1.3": ["numbers", "dates", "time"], "2.1": ["family", "people", "relationships"],
        "2.2": ["pronouns", "identity", "description"], "3.1": ["daily-routine", "time", "appointments"],
        "3.2": ["leisure", "hobbies", "sports"], "4.1": ["food", "drink", "fruit", "vegetables", "meals"],
        "4.2": ["shopping", "money", "colors", "sizes", "quantities"], "5.1": ["housing", "rooms", "furniture", "materials"],
        "5.2": ["directions", "local-places", "transport"],
    },
    "german_a2": {
        "1.1": ["past", "experiences", "sequence"], "1.2": ["past", "common-verbs"],
        "2.1": ["character", "feelings", "relationships"], "2.2": ["people", "help", "dative"],
        "3.1": ["body", "health", "doctor"], "3.2": ["advice", "obligation", "permission"],
        "4.1": ["travel", "transport", "accommodation"], "4.2": ["location", "direction", "space"],
        "5.1": ["work", "workplace", "career"], "5.2": ["plans", "opinions", "reasons"],
    },
    "german_b1": {
        "1.1": ["narrative", "events", "history"], "1.2": ["description", "relative-reference"],
        "2.1": ["wishes", "hypotheses", "alternatives"], "2.2": ["politeness", "advice", "complaints"],
        "3.1": ["environment", "sustainability", "society"], "3.2": ["processes", "media", "public-life"],
        "4.1": ["education", "training", "career"], "4.2": ["formal-style", "nominalization"],
        "5.1": ["opinions", "argument", "discussion"], "5.2": ["connectors", "logic", "cohesion"],
    },
    "german_b2": {
        "1.1": ["logic", "connectors", "precision"], "1.2": ["formal-style", "nominal-style", "collocations"],
        "2.1": ["reporting", "quotation", "sources"], "2.2": ["participles", "dense-description"],
        "3.1": ["economy", "business", "work"], "3.2": ["science", "technology", "digitalization"],
        "4.1": ["politics", "law", "administration"], "4.2": ["modality", "passive", "formal-style"],
        "5.1": ["culture", "literature", "media-criticism"], "5.2": ["idioms", "register", "colloquial-language"],
    },
}

GERMAN_SOURCES = [
    {"id": "CEFR-2020", "url": "https://rm.coe.int/cefr-companion-volume-with-new-descriptors-2020/16809ea0d4", "role": "performance descriptors", "rights": "copyrighted; paraphrase and link, do not bulk-copy"},
    {"id": "GOETHE-A1", "url": "https://www.goethe.de/pro/relaunch/prf/ja/A1_SD1_Wortliste_02.pdf", "role": "A1 exam and lexical reference", "rights": "copyrighted reference"},
    {"id": "GOETHE-A2", "url": "https://www.goethe.de/pro/relaunch/prf/de/Goethe-Zertifikat_A2_Wortliste.pdf", "role": "A2 exam and lexical reference", "rights": "copyrighted reference"},
    {"id": "GOETHE-B1", "url": "https://www.goethe.de/pro/relaunch/prf/de/Goethe-Zertifikat_B1_Wortliste.pdf", "role": "B1 exam and lexical reference", "rights": "copyrighted reference"},
    {"id": "BAMF-B2", "url": "https://www.bamf.de/SharedDocs/Anlagen/DE/Integration/Berufsbezsprachf-ESF-BAMF/BSK-Konzepte/kurskonzept-b2.pdf?__blob=publicationFile&v=15", "role": "B2 occupational language coverage", "rights": "public reference; no open-data license assumed"},
]

PYTHON_PHASES = [
    ("P00", "Learning contract and computational ownership", ["specification", "trace and prediction", "AI permission levels", "independent oracle", "debugging discipline"], "10-15"),
    ("P01", "Python foundations", ["values and binding", "control flow", "collections and mutability", "functions and scope", "files and exceptions", "modules and CLI"], "120-150"),
    ("P02", "Software engineering", ["Git and environments", "object design", "testing", "typing", "packaging", "security and dependency review"], "170-220"),
    ("P03", "Algorithms, databases, networking, and concurrency", ["stacks, queues, heaps, trees, and graphs", "search, recursion, and dynamic programming", "SQL schema, indexes, transactions, and migrations", "HTTP, APIs, retries, and idempotency", "async, threads, processes, cancellation, and backpressure"], "120-170"),
    ("P04", "Scientific and data Python", ["NumPy", "pandas", "SciPy and statistics", "SQL data pipelines", "Matplotlib and seaborn", "reproducible notebooks"], "110-150"),
    ("P05", "Classical machine learning", ["problem framing and baselines", "leakage-resistant splits", "scikit-learn pipelines", "metrics and calibration", "interpretation, fairness slices, and model cards"], "90-120"),
    ("P06", "Neural networks from scratch", ["linear algebra for networks", "losses and gradient descent", "manual backpropagation", "NumPy multilayer perceptron", "finite-difference gradient checks"], "60-90"),
    ("P07", "Reliable deep learning with PyTorch", ["tensors and autograd", "datasets and data loaders", "training, validation, and checkpoint loops", "initialization, normalization, regularization, and optimizers", "reproducibility, mixed precision, distributed concepts, and profiling"], "70-100"),
    ("P08", "CNNs and computer vision", ["convolution, padding, stride, and receptive fields", "pooling and normalization", "image augmentation without leakage", "CNN architectures and transfer learning", "vision metrics, corruption slices, and shape debugging"], "60-90"),
    ("P09", "RNN, LSTM, GRU, and sequence models", ["temporal windows and sequence leakage", "recurrent cells and backpropagation through time", "vanishing gradients and LSTM and GRU gates", "padding, packing, masking, and bidirectionality", "sequence classification and forecasting evaluation"], "60-90"),
    ("P10", "Attention and transformers", ["tokenization and embeddings", "scaled dot-product and multi-head attention", "causal and padding masks plus positional encoding", "encoder and decoder blocks", "pretraining, fine-tuning, generation, and ablation"], "80-120"),
    ("P11", "Embeddings and vector search", ["embedding models and similarity", "exact-search baseline", "approximate nearest-neighbor indexes", "metadata filtering and tenant isolation", "hybrid search, reranking, recall-at-k, latency, and cost"], "55-85"),
    ("P12", "Evaluated retrieval-augmented generation", ["versioned ingestion and chunking", "citation-grounded generation and abstention", "retrieval, grounding, citation, and answer evaluation", "prompt-injection and poisoned-document resistance", "authorization-aware retrieval and deletion propagation"], "70-110"),
    ("P13", "Bounded tool-using agents", ["typed tool contracts and structured outputs", "bounded orchestration and durable state", "permissions, approvals, budgets, and sandboxing", "retries, idempotency, trace replay, and human escalation", "agent, tool, adversarial, and end-to-end evaluation"], "60-100"),
    ("P14", "Production AI, MLOps, and independent capstone", ["FastAPI and authenticated typed services", "containers, CI/CD, and software supply-chain controls", "experiment tracking, data lineage, and model registry", "structured logs, OpenTelemetry, metrics, traces, and SLOs", "drift, canary, rollback, incident response, and cost control", "NIST, OWASP, privacy, fairness, and responsible-AI controls", "live requirement change, seeded-defect repair, and delayed maintenance defense"], "160-240"),
]

PYTHON_PROJECTS = [
    ("PY00", "Behavior-contract microprogram", "Cold implementation, boundary cases, explanation, and one repaired defect."),
    ("PY01", "Installable typed data-audit CLI", "Wheel install, CLI contract, tests, typing, logging, and dependency review."),
    ("PY02", "Async API collector with SQLite", "Timeouts, retries, bounded concurrency, transactions, migration, and failure recovery."),
    ("PY03", "Algorithm and performance laboratory", "Alternative implementations, invariants, complexity argument, benchmark, and profile."),
    ("PY04", "Reproducible scientific data brief", "NumPy, pandas, SciPy, SQL, uncertainty, provenance, and truthful figures."),
    ("PY05", "Leakage-resistant scikit-learn system", "Baseline, pipeline, split rationale, calibration, error slices, and model card."),
    ("PY06", "Neural network from scratch", "NumPy MLP, manual backpropagation, and finite-difference gradient check."),
    ("PY07", "Reliable PyTorch training system", "Parity checks, tiny-batch overfit, deterministic checkpoint resume, profiling, and failure diagnosis."),
    ("PY08", "CNN vision laboratory", "A convolution oracle, CNN-versus-MLP baseline, split-safe augmentation, shape tests, corruption slices, and changed-image transfer."),
    ("PY09", "RNN, LSTM, and GRU sequence laboratory", "Manual recurrent-cell oracle, common split and metric contract, padding invariance, state reset, future-leakage tests, and changed-task transfer."),
    ("PY10", "Transformer laboratory", "Tokenizer and shape trace, attention and mask tests, framework parity, ablation, and a changed-context fine-tuning task."),
    ("PY11", "Semantic search engine", "Embedding model, exact oracle, ANN retrieval, filtered and hybrid search, recall-at-k, latency, isolation, and reranking."),
    ("PY12", "Evaluated RAG service", "Versioned ingestion, citation provenance, separated retrieval and generation evals, injection tests, authorization, deletion, and abstention."),
    ("PY13", "Sandboxed tool-using agent", "Typed tools, permissions, budgets, approvals, retries, idempotency, trace replay, and adversarial tests."),
    ("PY14", "Production AI capstone", "Authenticated API, container, CI, tracked runs, lineage, registry, telemetry, SLO, canary, rollback, incident drill, and responsible-AI defense."),
]

PYTHON_SOURCES = [
    {"id": "PYTHON", "url": "https://docs.python.org/3/", "role": "language and standard library"},
    {"id": "PYPA", "url": "https://packaging.python.org/", "role": "packaging"},
    {"id": "PYTEST", "url": "https://docs.pytest.org/en/stable/", "role": "testing"},
    {"id": "NUMPY", "url": "https://numpy.org/doc/stable/", "role": "numerical arrays"},
    {"id": "PANDAS", "url": "https://pandas.pydata.org/docs/", "role": "tabular data"},
    {"id": "SCIPY", "url": "https://docs.scipy.org/doc/scipy/tutorial/", "role": "scientific algorithms"},
    {"id": "SKLEARN", "url": "https://scikit-learn.org/stable/user_guide.html", "role": "classical ML"},
    {"id": "SQLITE", "url": "https://www.sqlite.org/docs.html", "role": "relational database fundamentals"},
    {"id": "POSTGRESQL", "url": "https://www.postgresql.org/docs/current/", "role": "production relational databases"},
    {"id": "HTTPX", "url": "https://www.python-httpx.org/", "role": "HTTP client and async transport"},
    {"id": "PYTORCH", "url": "https://docs.pytorch.org/tutorials/", "role": "deep learning"},
    {"id": "PYTORCH-CNN", "url": "https://docs.pytorch.org/tutorials/recipes/recipes/defining_a_neural_network.html", "role": "convolutional networks"},
    {"id": "PYTORCH-SEQUENCE", "url": "https://docs.pytorch.org/tutorials/beginner/nlp/sequence_models_tutorial.html", "role": "recurrent sequence models"},
    {"id": "KERAS", "url": "https://www.tensorflow.org/guide/keras", "role": "comparative deep-learning literacy"},
    {"id": "KERAS-RNN", "url": "https://www.tensorflow.org/guide/keras/working_with_rnns", "role": "RNN, LSTM, and GRU reference"},
    {"id": "JAX", "url": "https://docs.jax.dev/en/latest/beginner_guide.html", "role": "comparative autodiff and array programming"},
    {"id": "ATTENTION", "url": "https://arxiv.org/abs/1706.03762", "role": "transformer primary paper"},
    {"id": "TRANSFORMERS", "url": "https://huggingface.co/docs/transformers/index", "role": "transformer tooling"},
    {"id": "HF-DATASETS", "url": "https://huggingface.co/docs/datasets/index", "role": "versioned dataset tooling"},
    {"id": "FAISS", "url": "https://faiss.ai/index.html", "role": "vector search"},
    {"id": "PGVECTOR", "url": "https://github.com/pgvector/pgvector", "role": "database vector search"},
    {"id": "RAG", "url": "https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html", "role": "RAG foundation"},
    {"id": "HF-RAG", "url": "https://huggingface.co/docs/transformers/en/model_doc/rag", "role": "RAG model and implementation reference"},
    {"id": "FASTAPI", "url": "https://fastapi.tiangolo.com/", "role": "typed API serving"},
    {"id": "DOCKER", "url": "https://docs.docker.com/build/building/best-practices/", "role": "container build practices"},
    {"id": "MLFLOW", "url": "https://mlflow.org/docs/latest/ml/tracking/", "role": "experiment tracking"},
    {"id": "OPENTELEMETRY", "url": "https://opentelemetry.io/docs/languages/python/", "role": "telemetry"},
    {"id": "PROMETHEUS", "url": "https://prometheus.io/docs/practices/instrumentation/", "role": "metrics instrumentation"},
    {"id": "NIST-AIRMF", "url": "https://www.nist.gov/itl/ai-risk-management-framework", "role": "AI risk management"},
    {"id": "NIST-GENAI", "url": "https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence", "role": "responsible GenAI"},
    {"id": "NIST-SSDF", "url": "https://csrc.nist.gov/Projects/ssdf", "role": "secure software development"},
    {"id": "OWASP-LLM", "url": "https://genai.owasp.org/llm-top-10/", "role": "LLM and GenAI application security"},
]


def classify_pos(value: str) -> str:
    p = value.strip().lower()
    if p == "noun": return "noun"
    if p == "participle": return "participle"
    if p.startswith("verb") or p in {"modal verb"}: return "verb"
    if "adjective" in p: return "adjective"
    if p == "adverb": return "adverb"
    if "pronoun" in p or p in {"possessive", "determiner", "question word"}: return "pronoun-determiner"
    if p == "preposition": return "preposition"
    if p == "conjunction": return "conjunction"
    if p in {"phrase", "idiom", "collocation", "question phrase"}: return p.replace(" ", "-")
    return p or "other"


def infer_regular_principal_parts(term: str, item: dict) -> str | None:
    """Do not manufacture morphology from a suffix or guess verb regularity.

    Retained for callers: missing principal parts become an explicit review task.
    A dictionary-reviewed lexical record, not this exporter, supplies new forms.
    """
    return None


def export_german() -> dict:
    target = KNOWLEDGE / "german-a1-b2"
    target.mkdir(parents=True, exist_ok=True)
    prior_ids={}
    for prior_file in (target/'lexicon').glob('*.jsonl'):
        for line in prior_file.read_text(encoding='utf-8').splitlines():
            if line:
                prior=json.loads(line)
                prior_ids[(prior['level_intro'],prior['normalized_lemma'])]=prior['id']
    all_seen: set[str] = set()
    counts: dict[str, int] = {}
    pos_counts: dict[str, dict[str, int]] = {}
    inferred = 0
    incomplete: list[dict] = []
    for level, contract_slug in (("A1", "german_a1"), ("A2", "german_a2"), ("B1", "german_b1"), ("B2", "german_b2")):
        package = json.loads((INPUT / contract_slug / "study_package.json").read_text(encoding="utf-8"))
        records = []
        local_seen = set()
        index = 0
        for unit in package.get("units", []):
            for section in unit.get("sections", []):
                section_no = str(section.get("number", ""))
                tags = SECTION_TAGS.get(contract_slug, {}).get(section_no, [slugify(section.get("title", "general"))])
                for source in section.get("vocabulary", []) or section.get("vocab", []):
                    if not isinstance(source, dict): continue
                    term = str(source.get("term", "")).strip()
                    normalized = normalize_lemma(term)
                    if not normalized or normalized in local_seen or normalized in all_seen: continue
                    local_seen.add(normalized); all_seen.add(normalized); index += 1
                    pos = classify_pos(str(source.get("pos", "")))
                    parts = source.get("principal_parts")
                    inferred_parts = False
                    if pos == "verb" and not parts:
                        parts = infer_regular_principal_parts(term, source)
                        inferred_parts = bool(parts)
                        inferred += int(inferred_parts)
                    forms = {
                        "article_or_gender": source.get("gender") or None,
                        "plural": source.get("plural") or None,
                        "principal_parts": parts or None,
                        "perfect_auxiliary": source.get("auxiliary") or None,
                        "separable": source.get("separable") if isinstance(source.get("separable"), bool) else None,
                        "reflexive": True if term.startswith("sich ") else source.get("reflexive") if isinstance(source.get("reflexive"), bool) else None,
                        "paradigm": source.get("forms") or None,
                    }
                    missing = []
                    if pos == "noun": missing += [x for x in ("article_or_gender", "plural") if not forms[x]]
                    if pos == "verb": missing += [x for x in ("principal_parts", "perfect_auxiliary") if not forms[x]]
                    if pos == "preposition" and not source.get("case"): missing.append("governed_case")
                    record = {
                        "id": prior_ids.get((level, normalized)) or source.get("id") or f"de.{level.lower()}.{index:04d}.{slugify(normalized)}",
                        "lemma": term,
                        "normalized_lemma": normalized,
                        "meaning": source.get("meaning", ""),
                        "part_of_speech": pos,
                        "authored_pos": source.get("pos", ""),
                        "level_intro": level,
                        "default_learning_status": "not-started",
                        "theme_tags": tags,
                        "unit": {"number": unit.get("number"), "title": unit.get("title", "")},
                        "section": {"number": section_no, "title": section.get("title", "")},
                        "forms": forms,
                        "government": source.get("case") or None,
                        "example": source.get("example", ""),
                        "notes": source.get("notes", ""),
                        "morphology_provenance": "authored" if source.get("principal_parts") else ("rule-derived-regular" if inferred_parts else "not-applicable-or-pending"),
                        "source_refs": [f"local:{contract_slug}:{section_no}"],
                        "rights": "Original local synthesis. Upstream references remain separately attributed and are not treated as open datasets.",
                        "missing_required_metadata": missing,
                    }
                    for key in ("lexical_details", "lexical_review", "lexical_completion", "lexical_form_type", "base_infinitive", "spelling_alias_of", "display_spelling", "comparative", "superlative", "comparison_scope", "dictionary_forms", "dictionary_evidence", "example_translation"):
                        if key in source: record[key] = source[key]
                    from tools.german_lexical import project
                    missing = project(record)['missing']
                    record['missing_required_metadata'] = missing
                    if missing: incomplete.append({"id": record["id"], "missing": missing})
                    records.append(record)
        path = target / "lexicon" / f"{level.lower()}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in records), encoding="utf-8")
        counts[level] = len(records)
        pos_counts[level] = dict(Counter(x["part_of_speech"] for x in records))

    topics = []
    phases = []
    for level in ("A1", "A2", "B1", "B2"):
        phase_ids = []
        for dimension, outcome in GERMAN_OUTCOMES[level].items():
            tid = f"de.{level.lower()}.can-do.{dimension}"; phase_ids.append(tid)
            topics.append({"id": tid, "title": f"{level} {dimension.replace('-', ' ')}", "phase": level, "kind": "competency", "outcome": outcome, "gate": "Three observations including one unrehearsed transfer task."})
        for item in GERMAN_GRAMMAR[level]:
            tid = f"de.{level.lower()}.grammar.{slugify(item)}"; phase_ids.append(tid)
            topics.append({"id": tid, "title": item, "phase": level, "kind": "grammar", "outcome": f"Use {item} accurately in a level-appropriate communicative task.", "gate": "Recognition, controlled production, free production, and delayed review."})
        for item in GERMAN_THEMES[level]:
            tid = f"de.{level.lower()}.lexicon.{slugify(item)}"; phase_ids.append(tid)
            topics.append({"id": tid, "title": item, "phase": level, "kind": "lexicon-theme", "outcome": f"Understand and productively use core language for {item}.", "gate": "Receptive recall, productive retrieval, collocation use, and changed-context communication."})
        phases.append({"id": level, "title": f"German {level}", "topic_ids": phase_ids, "lexical_records": counts[level], "pronunciation": GERMAN_PRONUNCIATION[level], "exit_gate": "Integrated reception, interaction or production, mediation, and delayed-retention evidence."})

    program = {
        "schema_version": "1.0", "program_id": "german-a1-b2", "title": "German A1 to B2",
        "version": "2026.08", "generated_at": now(), "scope": "Comprehensive local learning inventory, not every word in the German language and not an official CEFR word list.",
        "source_policy": "Paraphrase performance descriptors; preserve rights and URLs; use locally authored lexical records.",
        "phases": phases, "topics": topics, "sources": GERMAN_SOURCES,
    }
    write_json(target / "program.json", program)
    write_json(target / "grammar-inventory.json", {"schema_version": "1.0", "levels": GERMAN_GRAMMAR, "pronunciation": GERMAN_PRONUNCIATION})
    write_json(target / "theme-inventory.json", {"schema_version": "1.0", "levels": GERMAN_THEMES})
    report = {"schema_version": "1.0", "generated_at": now(), "unique_lexical_records": sum(counts.values()), "counts_by_level": counts, "part_of_speech_counts": pos_counts, "rule_inferred_regular_verb_records": inferred, "records_missing_required_metadata": len(incomplete), "missing_metadata_sample": incomplete[:100], "target_basis": "Internal curriculum planning targets; CEFR itself sets no universal vocabulary counts.", "b2_limit": "No freely licensed official Goethe B2 word list was found; B2 completeness is measured by domains, tasks, collocations, register, and performance."}
    write_json(target / "coverage-report.json", report)
    return report


def export_python() -> dict:
    target = KNOWLEDGE / "python-zero-to-ai"
    topics = []
    phases = []
    for phase_id, title, competencies, hours in PYTHON_PHASES:
        ids = []
        for competency in competencies:
            tid = f"py.{phase_id.lower()}.{slugify(competency)}"; ids.append(tid)
            topics.append({"id": tid, "title": competency, "phase": phase_id, "kind": "competency", "outcome": f"Explain, implement, test, debug, and transfer {competency} without delegating the correctness oracle.", "gate": ["independent construction", "explanation", "independent tests", "seeded-fault repair", "delayed changed-context transfer"]})
        phases.append({"id": phase_id, "title": title, "effort_hours": hours, "topic_ids": ids, "exit_gate": "Independent artifact, oral defense, seeded-fault repair, and delayed transfer."})
    projects = []
    for project_id, title, evidence in PYTHON_PROJECTS:
        projects.append({"id": project_id, "title": title, "phase": f"P{int(project_id[2:]):02d}", "required_evidence": evidence, "ai_policy": "Learner owns the specification, oracle, dependency approval, diff review, and final defense."})
    program = {"schema_version": "1.0", "program_id": "python-zero-to-ai", "title": "Python from Zero to Production AI", "version": "2026.08", "generated_at": now(), "scope": "Python engineering, scientific computing, ML, deep learning, RAG, agents, and production AI.", "phases": phases, "topics": topics, "project_ladder": projects, "sources": PYTHON_SOURCES}
    write_json(target / "program.json", program)
    write_json(target / "project-ladder.json", {"schema_version": "1.0", "projects": projects, "universal_gate": ["independent construction", "explanation", "independent oracle", "seeded-fault repair", "delayed transfer"]})
    return {"phases": len(phases), "topics": len(topics), "projects": len(projects)}


def normalize_python_competency_matrix() -> dict:
    path = KNOWLEDGE / "python-zero-to-ai/competency-matrix.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    old_by_id = {item["phase_id"]: item for item in data.get("phases", [])}
    old_map = {
        "P00": "Z0", "P01": "Z1", "P02": "Z2", "P03": "Z3", "P04": "Z4",
        "P05": "Z5", "P06": "Z6", "P07": "Z7", "P10": "Z8", "P11": "Z9",
        "P12": "Z10", "P13": "Z11", "P14": "Z12",
    }
    inserted = {
        "P08": {
            "status_in_base_contract": "new continuation",
            "competencies": [
                "Derive and test convolution output shapes, receptive fields, parameter sharing, padding, stride, dilation, pooling, and normalization.",
                "Build a CNN baseline and compare it fairly with an MLP or classical baseline under one split and metric contract.",
                "Apply image augmentation and transfer learning without validation leakage while preserving normalization, license, and model-card constraints.",
                "Evaluate task metrics, class and corruption slices, calibration where relevant, and changed-image transfer; diagnose channel and shape faults.",
            ],
            "observable_evidence": [
                "A hand-computed convolution oracle matches the framework result for controlled tensors.",
                "Shape tests cover channels, padding, stride, batches, and changed image sizes.",
                "The learner repairs a split-leakage or augmentation fault and explains its effect on reported performance.",
            ],
            "knowledge_gate": "K08: Implement and trace a small CNN, diagnose a shape or leakage fault, and defend the evaluation under a changed image distribution.",
            "source_ids": ["PYTORCH-CNN", "PYTORCH-BASICS"],
        },
        "P09": {
            "status_in_base_contract": "new continuation",
            "competencies": [
                "Construct temporal windows and sequence splits without future leakage and define sequence-specific baselines and metrics.",
                "Implement and trace a recurrent cell and backpropagation through time while explaining vanishing and exploding gradients.",
                "Explain and compare LSTM and GRU gates, state updates, initialization, clipping, and regularization.",
                "Handle padding, packing, masks, bidirectionality, state reset, sequence classification, and forecasting evaluation correctly.",
            ],
            "observable_evidence": [
                "A manual recurrent-cell oracle matches the framework transition on a controlled sequence.",
                "Padding invariance and state-reset tests prove that unrelated examples cannot contaminate one another.",
                "The learner finds a future-leakage or hidden-state fault and transfers the repair to a changed sequence task.",
            ],
            "knowledge_gate": "K09: Implement and trace a recurrent model, diagnose leakage or state contamination, and defend a changed-context sequence evaluation.",
            "source_ids": ["PYTORCH-SEQUENCE", "KERAS-RNN"],
        },
    }
    phase_titles = {phase_id: title for phase_id, title, _topics, _hours in PYTHON_PHASES}
    normalized = []
    for index, (phase_id, _title, _topics, _hours) in enumerate(PYTHON_PHASES):
        if phase_id in inserted:
            item = copy.deepcopy(inserted[phase_id])
        else:
            source = old_by_id.get(phase_id) or old_by_id.get(old_map[phase_id])
            if source is None:
                raise ValueError(f"Missing competency-matrix source for {phase_id}")
            item = copy.deepcopy(source)
        item["phase_id"] = phase_id
        item["title"] = phase_titles[phase_id]
        item["prerequisites"] = [] if index == 0 else [PYTHON_PHASES[index - 1][0]]
        item["project_ids"] = [f"PY{index:02d}"]
        normalized.append(item)
    data["phases"] = normalized
    data["execution_phase_model"] = "P00-P14; one competency matrix phase per execution phase"
    data["status"] = "Canonical 15-phase matrix aligned with program.json and project-ladder.json."
    write_json(path, data)
    return {"phases": len(normalized), "phase_ids": [item["phase_id"] for item in normalized]}


def write_maps() -> None:
    maps = KNOWLEDGE / "maps"; maps.mkdir(parents=True, exist_ok=True)
    german = ["flowchart LR", "  A1[A1: survival and concrete needs] --> A2[A2: routine independence]", "  A2 --> B1[B1: independent everyday user]", "  B1 --> B2[B2: fluent detailed independent user]", "  L[Listening] --> A1", "  R[Reading] --> A1", "  I[Interaction] --> A1", "  M[Mediation] --> A1", "  G[Grammar and pronunciation] --> A1", "  V[Categorized lexicon] --> A1"]
    python = ["flowchart LR"] + [f"  {PYTHON_PHASES[i][0]}[{PYTHON_PHASES[i][1]}] --> {PYTHON_PHASES[i+1][0]}[{PYTHON_PHASES[i+1][1]}]" for i in range(len(PYTHON_PHASES)-1)]
    handoff = ["flowchart LR", "  STATE[Repo learner state] --> PROMPT[Generated tutor start prompt]", "  PROMPT --> TUTOR[External AI tutoring session]", "  TUTOR --> REPORT[Strict close-session JSON report]", "  REPORT --> REVIEW[Repo-connected Codex review and learner confirmation]", "  REVIEW --> UPDATE[Idempotent state update]", "  UPDATE --> DASH[Living roadmap and status DOCX]", "  DASH --> STATE"]
    (maps / "german-roadmap.mmd").write_text("\n".join(german) + "\n", encoding="utf-8")
    (maps / "python-ai-roadmap.mmd").write_text("\n".join(python) + "\n", encoding="utf-8")
    (maps / "tutor-handoff.mmd").write_text("\n".join(handoff) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""): h.update(block)
    return h.hexdigest()


def publish() -> dict:
    from tools.build_docs import PROGRAM_SLUGS  # one app-course -> programme-contract map
    pairs = {
        "german": (OUTPUT / PROGRAM_SLUGS["german"], KNOWLEDGE / "german-a1-b2"),
        "python": (OUTPUT / PROGRAM_SLUGS["python"], KNOWLEDGE / "python-zero-to-ai"),
    }
    manifest = {"generated_at": now(), "programs": {}}
    for name, (document_source, knowledge_source) in pairs.items():
        dest = OUTPUT / name; (dest / "knowledge").mkdir(parents=True, exist_ok=True)
        from tools.unified_quality import require_publication_ready
        require_publication_ready(document_source.name)
        files = []
        for filename in ("Study_Guide.docx",):
            source = document_source / filename
            if source.is_file(): shutil.copy2(source, dest / filename); files.append(dest / filename)
        shutil.copytree(knowledge_source, dest / "knowledge", dirs_exist_ok=True)
        files += [p for p in (dest / "knowledge").rglob("*") if p.is_file()]
        manifest["programs"][name] = {"path": str(dest.relative_to(ROOT)), "files": [{"path": str(p.relative_to(dest)), "sha256": sha256(p)} for p in sorted(files)]}
    write_json(OUTPUT / "publication-manifest.json", manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="Refresh output/german and output/python snapshots")
    args = parser.parse_args()
    german = export_german(); grammar = export_grammar_curriculum(); python = export_python(); matrix = normalize_python_competency_matrix(); write_maps()
    master = build_python_master_guide(OUTPUT / "python_zero_to_ml_ai/Study_Guide.docx")
    result = {"german": german, "german_grammar_lessons": grammar, "python": python, "python_matrix": matrix, "python_master_guide": str(master), "maps": str(KNOWLEDGE / "maps")}
    if args.publish: result["publication"] = publish()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
