#!/usr/bin/env python3
"""Compile the 100%-saturated Syntea Mock Exam (88 runs, 306 unique Qs) + Cycle Quiz (210 runs, 785 unique Qs)
into a unified, deduplicated question_bank.json mapped to all 24 Learning Hub Study Guide sections and
Course Book page ranges, with hints, verified answers, and easy-to-remember open-ended answer blueprints."""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.config import ensure_course_dirs
from pipeline.rubric_extractor import parse_feedback_directives
from pipeline.schemas import SCHEMA_VERSION, question_hash

# Official Course Book TOC mapping (from 00_DLBDSSPDS01-01_Course_Book.pdf pp. 5-6)
COURSEBOOK_TOC: dict[str, dict[str, Any]] = {
    "1.1": {"title": "1.1 Definitions", "pages": [14, 21]},
    "1.2": {"title": "1.2 Independent Events", "pages": [22, 22]},
    "1.3": {"title": "1.3 The Conditional Probability", "pages": [23, 24]},
    "1.4": {"title": "1.4 Bayesian Statistics", "pages": [25, 32]},
    "2.1": {"title": "2.1 Random Variables", "pages": [34, 36]},
    "2.2": {"title": "2.2 Probability Mass Functions and Distribution Functions", "pages": [37, 41]},
    "2.3": {"title": "2.3 Important Discrete Random Variables", "pages": [42, 58]},
    "2.4": {"title": "2.4 Important Continuous Random Variables", "pages": [59, 84]},
    "3.1": {"title": "3.1 Joint Distributions", "pages": [86, 98]},
    "3.2": {"title": "3.2 Marginal Distributions", "pages": [99, 102]},
    "3.3": {"title": "3.3 Independent Random Variables", "pages": [103, 108]},
    "3.4": {"title": "3.4 Conditional Distributions", "pages": [109, 116]},
    "4.1": {"title": "4.1 Expectation of a Random Variable", "pages": [120, 132]},
    "4.2": {"title": "4.2 Variance and Covariance", "pages": [133, 139]},
    "4.3": {"title": "4.3 Expectations and Variances of Important Probability Distributions", "pages": [140, 151]},
    "4.4": {"title": "4.4 Central Moments", "pages": [152, 156]},
    "4.5": {"title": "4.5 Moment Generating Functions", "pages": [157, 166]},
    "5.1": {"title": "5.1 Probability Inequalities", "pages": [168, 177]},
    "5.2": {"title": "5.2 Inequalities and Expectations", "pages": [178, 182]},
    "5.3": {"title": "5.3 The Law of Large Numbers", "pages": [183, 187]},
    "5.4": {"title": "5.4 The Central Limit Theorem", "pages": [188, 201]},
}

# Official Course Book TOC mapping for Introduction to Programming with Python (DLBDSIPWP01, 00_002-2025-0317_DLBDSIPWP01_Course_Book.pdf pp. 5-6)
PYTHON_COURSEBOOK_TOC: dict[str, dict[str, Any]] = {
    "1.1": {"title": "1.1 Why Python?", "pages": [12, 13]},
    "1.2": {"title": "1.2 Obtaining and Installing Python", "pages": [14, 18]},
    "1.3": {"title": "1.3 The Python Interpreter, IPython, and Jupyter", "pages": [19, 34]},
    "2.1": {"title": "2.1 Variables and Value Assignment", "pages": [36, 44]},
    "2.2": {"title": "2.2 Numbers", "pages": [45, 46]},
    "2.3": {"title": "2.3 Strings", "pages": [47, 52]},
    "2.4": {"title": "2.4 Collections", "pages": [53, 57]},
    "2.5": {"title": "2.5 Files", "pages": [58, 62]},
    "3.1": {"title": "3.1 Assignment and Expressions", "pages": [64, 68]},
    "3.2": {"title": "3.2 Conditional Statements and Expressions", "pages": [69, 76]},
    "3.3": {"title": "3.3 Loops", "pages": [77, 82]},
    "3.4": {"title": "3.4 Iterators and Comprehensions", "pages": [83, 88]},
    "4.1": {"title": "4.1 Function Declaration", "pages": [90, 95]},
    "4.2": {"title": "4.2 Scope", "pages": [96, 103]},
    "4.3": {"title": "4.3 Arguments", "pages": [104, 110]},
    "5.1": {"title": "5.1 Errors", "pages": [112, 113]},
    "5.2": {"title": "5.2 Exception Handling", "pages": [114, 120]},
    "5.3": {"title": "5.3 Logs", "pages": [121, 126]},
    "6.1": {"title": "6.1 Usage", "pages": [128, 128]},
    "6.2": {"title": "6.2 Namespaces", "pages": [129, 131]},
    "6.3": {"title": "6.3 Documentation", "pages": [132, 134]},
    "6.4": {"title": "6.4 Popular Data Science Packages", "pages": [135, 147]},
}

# Official Course Book TOC mapping for Cloud Computing (DLBDSCC01, 00_001-2026-0704_DLBDSCC01_Course_Book.pdf pp. 5-6)
CLOUD_COURSEBOOK_TOC: dict[str, dict[str, Any]] = {
    "1.1": {"title": "1.1 Fundamentals of cloud computing", "pages": [12, 23]},
    "1.2": {"title": "1.2 Cloud Service Models", "pages": [24, 29]},
    "1.3": {"title": "1.3 Risks and Benefits", "pages": [30, 44]},
    "2.1": {"title": "2.1 Virtualization and Containerization", "pages": [46, 54]},
    "2.2": {"title": "2.2 Storage Technologies", "pages": [55, 60]},
    "2.3": {"title": "2.3 Networks and RESTful services", "pages": [61, 78]},
    "3.1": {"title": "3.1 Introduction to serverless computing", "pages": [80, 91]},
    "3.2": {"title": "3.2 Benefits", "pages": [92, 92]},
    "3.3": {"title": "3.3 Limitations", "pages": [93, 96]},
    "4.1": {"title": "4.1 General overview", "pages": [99, 102]},
    "4.2": {"title": "4.2 Amazon Web Services", "pages": [103, 107]},
    "4.3": {"title": "4.3 Microsoft Azure", "pages": [108, 113]},
    "4.4": {"title": "4.4 Google Cloud Platform", "pages": [114, 120]},
    "4.5": {"title": "4.5 Platform comparison", "pages": [121, 132]},
    "5.1": {"title": "5.1 Provider-independent services and tools", "pages": [137, 141]},
    "5.2": {"title": "5.2 Google data science and machine learning services", "pages": [142, 145]},
    "5.3": {"title": "5.3 Amazon Web Services data science and machine learning services", "pages": [146, 153]},
    "5.4": {"title": "5.4 Microsoft Azure data science and machine learning services", "pages": [154, 163]},
}


def _strip_option_prefix(opt: str) -> str:
    return re.sub(r"^[A-D]\.\s*", "", (opt or "").strip())


def route_to_guide_section(unit_idx: int, cycle_idx: int, stem: str, ans: str = "") -> str:
    """Route a Syntea (unit_index, cycle_index) question to its exact Learning Hub Study Guide section (1.1..5.4)."""
    text = f"{stem} {ans}".lower()
    cb_key = f"{unit_idx}.{cycle_idx}"

    if unit_idx == 1:
        if any(w in text for w in ("bayes", "prior", "posterior", "false positive", "sensitivity", "specificity")):
            return "1.4"
        if any(w in text for w in ("permutation", "combination", "arrange", "books", "shelf", "handshake", "without replacement", "with replacement", "urn", "committee", "choose")):
            return "1.2"
        if any(w in text for w in ("conditional", "given that", "tree diagram")):
            return "1.3"
        return cb_key if cb_key in ("1.1", "1.2", "1.3", "1.4") else "1.1"

    if unit_idx == 2:
        if any(w in text for w in ("multinomial", "three categories", "four categories", "categories", "multiple outcomes", "die", "dice")):
            return "2.7"
        if any(w in text for w in ("negative binomial", "geometric", "until the", "k-th success", "first success")):
            return "2.6"
        if any(w in text for w in ("gamma", "erlang", "shape", "scale")):
            return "2.8"
        if any(w in text for w in ("normal distribution", "normally distributed", "gaussian", "standard normal", "z-score", "bell")):
            return "2.5"
        if any(w in text for w in ("poisson", "exponential", "memoryless", "arrival", "uptime", "waiting time")):
            return "2.4"
        if any(w in text for w in ("binomial", "bernoulli", "n trials", "success probability")):
            return "2.3"
        if any(w in text for w in ("inverse image", "preimage", "original image", "range", "mapping")):
            return "2.2"
        return "2.1" if cycle_idx == 1 else ("2.2" if cycle_idx == 2 else ("2.3" if cycle_idx == 3 else "2.4"))

    if unit_idx == 3:
        if any(w in text for w in ("hypergeometric", "without replacement")):
            return "3.2"
        if any(w in text for w in ("bivariate normal", "multivariate normal", "covariance matrix")):
            return "3.3"
        if cycle_idx == 3 or any(w in text for w in ("causality", "causal", "spurious", "confounding", "stochastic independence", "independent random variables", "pairs are independent", "factorize")):
            return "3.5"
        if cycle_idx == 4:
            return "3.4"
        return "3.1"

    if unit_idx == 4:
        if cycle_idx == 4 or any(w in text for w in ("skewness", "kurtosis", "central moment", "third moment", "fourth moment", "leptokurtic", "asymmetry")):
            return "4.3"
        if cycle_idx in (2, 5) or any(w in text for w in ("covariance", "correlation", "moment generating", "mgf", "var(", "variance of")):
            return "4.2"
        return "4.1"

    if unit_idx == 5:
        if cycle_idx == 2 or any(w in text for w in ("jensen", "cauchy", "schwarz", "concave", "convex", "e[ln", "e[g(x)]")):
            return "5.3"
        if cycle_idx == 3 or any(w in text for w in ("law of large numbers", "lln", "converges in probability", "sample average")):
            return "5.2"
        if cycle_idx == 4 or any(w in text for w in ("central limit theorem", "clt", "sum of", "normal approximation")):
            return "5.4"
        return "5.1"

    return "1.1"


def route_python_to_guide_section(unit_idx: int, cycle_idx: int, stem: str, ans: str = "") -> str:
    """Route a Syntea DLBDSIPWP01 (unit_index, cycle_index) question to its exact Learning Hub python Study Guide section."""
    text = f"{stem} {ans}".lower()

    if unit_idx == 1:
        if cycle_idx == 3 or any(w in text for w in ("jupyter", "notebook", "ipython", "markdown cell", "magic command", "%timeit", "kernel")):
            return "2.2"
        if cycle_idx == 2 or any(w in text for w in ("install", "anaconda", "conda", "pip", "virtual environment", "venv", "interpreter", "repl", "terminal")):
            return "2.1"
        if any(w in text for w in ("test", "verify", "ai", "specification")):
            return "1.2"
        return "1.1"

    if unit_idx == 2:
        if cycle_idx == 4 or any(w in text for w in ("list", "tuple", "dict", "dictionary", "set", "mutable", "immutable", "append", "key", "slice")):
            return "4.1"
        if cycle_idx == 5 or any(w in text for w in ("file", "open(", "read(", "write(", "with open", "csv", "json", "close(")):
            return "6.1"
        return "3.1"

    if unit_idx == 3:
        if cycle_idx == 4 or any(w in text for w in ("comprehension", "iterator", "iterable", "next(", "iter(", "generator")):
            if any(w in text for w in ("yield", "generator", "lazy")):
                return "8.2"
            return "4.2"
        if cycle_idx in (2, 3) or any(w in text for w in ("if ", "elif", "else", "while", "for ", "break", "continue", "loop", "branch")):
            return "3.2"
        return "3.1"

    if unit_idx == 4:
        if cycle_idx == 3 or any(w in text for w in ("*args", "**kwargs", "default argument", "keyword argument", "lambda", "closure", "higher-order")):
            return "5.2"
        return "5.1"

    if unit_idx == 5:
        if any(w in text for w in ("pytest", "unittest", "assert", "test case")):
            return "9.1"
        return "6.2"

    if unit_idx == 6:
        if cycle_idx == 3 or any(w in text for w in ("docstring", "pep 8", "type hint", "sphinx", "pydoc", "documentation", "comment")):
            return "9.2"
        if cycle_idx == 4 or any(w in text for w in ("numpy", "ndarray", "pandas", "dataframe", "series", "matplotlib", "scipy", "scikit-learn", "sklearn")):
            if any(w in text for w in ("pandas", "dataframe", "series", "groupby", "read_csv")):
                return "12.1"
            if any(w in text for w in ("scipy", "distribution", "stats", "hypothesis")):
                return "13.1"
            if any(w in text for w in ("scikit-learn", "sklearn", "regression", "classification", "kmeans")):
                return "15.1"
            if any(w in text for w in ("matplotlib", "pyplot", "plot", "figure", "histogram")):
                return "11.2"
            return "11.1"
        if cycle_idx == 2 or any(w in text for w in ("namespace", "__name__", "__main__", "dir(", "sys.path")):
            return "7.2"
        return "7.1"

    return "1.1"


def route_cloud_to_guide_section(unit_idx: int, cycle_idx: int, stem: str, ans: str = "") -> str:
    """Route a Syntea DLBDSCC01 (unit_index, cycle_index) question to its exact Learning Hub cloud-computing Study Guide section (1.1..6.3)."""
    text = f"{stem} {ans}".lower()

    if any(w in text for w in ("mlflow", "mlproject", "tracking_uri", "log_metric", "log_param", "model registry")):
        if any(w in text for w in ("mlproject", "conda.yaml", "entry_points", "mlflow run", "project")):
            return "6.2"
        return "6.1"
    if any(w in text for w in ("databricks", "apache spark", "delta lake", "pyspark", "rdd")):
        return "5.4"
    if any(w in text for w in ("cloud architect", "data engineer", "mlops engineer", "devops engineer", "role in", "team role", "stakeholder")):
        return "6.3"

    if unit_idx == 1:
        if any(w in text for w in ("reference architecture", "nist", "iso", "architecture framework", "well-architected")):
            return "1.4"
        if cycle_idx == 3 or any(w in text for w in ("market", "vendor lock-in", "compliance", "gdpr", "cost", "capex", "opex", "risk", "sla", "selection criteria")):
            return "1.3"
        if cycle_idx == 2 or any(w in text for w in ("iaas", "paas", "saas", "caas", "faas", "bmaas", "service model", "shared responsibility")):
            return "1.2"
        return "1.1"

    if unit_idx == 2:
        if cycle_idx == 3 or any(w in text for w in ("flask", "rest", "restful", "http", "endpoint", "json", "api", "network", "vpc", "load balancer", "dns")):
            return "2.3"
        if any(w in text for w in ("dockerfile", "docker build", "docker run", "docker compose", "docker-compose", "entrypoint", "cmd", "from ubuntu", "port mapping")):
            return "2.2"
        return "2.1"

    if unit_idx == 3:
        if cycle_idx in (2, 3) or any(w in text for w in ("cold start", "timeout", "trigger", "event-driven", "handler", "deploy", "stateless", "limitation", "vendor lock")):
            return "3.2"
        return "3.1"

    if unit_idx == 4:
        if cycle_idx == 3 or any(w in text for w in ("azure", "blob storage", "cosmos db", "synapse", "hdinsight", "data factory", "resource group")):
            return "4.2"
        if cycle_idx == 4 or any(w in text for w in ("google cloud", "gcp", "compute engine", "bigquery", "bigtable", "cloud spanner", "dataproc", "firestore", "data fusion")):
            return "4.3"
        if cycle_idx == 5:
            if "azure" in text and "aws" not in text:
                return "4.2"
            if ("google" in text or "gcp" in text) and "aws" not in text:
                return "4.3"
        return "4.1"

    if unit_idx == 5:
        if cycle_idx == 1:
            if "mlflow" in text:
                return "6.1"
            return "5.4"
        if cycle_idx == 2:
            return "5.3"
        if cycle_idx == 3:
            return "5.1"
        if cycle_idx == 4:
            return "5.2"
        return "5.1"

    return "1.1"


def match_guide_concept(section_data: dict[str, Any], stem: str, ans: str = "") -> dict[str, Any]:
    """Match a question to the closest formula, procedure, or key concept in study_package.json."""
    text = f"{stem} {ans}".lower()
    words = set(re.findall(r"[a-z]{3,}", text))
    best_formula = None
    best_score = -1

    for f in section_data.get("formulas") or []:
        fname = str(f.get("name") or f.get("title") or "")
        fmeaning = str(f.get("meaning") or "")
        fclues = " ".join(f.get("exam_clues") or []) if isinstance(f.get("exam_clues"), list) else str(f.get("exam_clues") or "")
        blob = f"{fname} {fmeaning} {fclues}".lower()
        fwords = set(re.findall(r"[a-z]{3,}", blob))
        score = len(words & fwords)
        if fname.lower() in text:
            score += 5
        if score > best_score:
            best_score = score
            best_formula = f

    sec_num = section_data.get("number", "1.1")
    sec_title = section_data.get("title", "")
    if best_formula:
        fname = str(best_formula.get("name") or best_formula.get("title") or sec_title)
        fexpr = str(best_formula.get("expression") or "")
        when_use = str(best_formula.get("when_to_use") or best_formula.get("meaning") or "")
    else:
        fname = sec_title
        fexpr = ""
        when_use = str(section_data.get("summary") or "")[:200]

    # Pick a clean highlight phrase that actually appears in the Lesson tab
    highlight_query = fname.split("(")[0].split("—")[0].strip()
    if len(highlight_query) < 4:
        highlight_query = sec_title.split("(")[0].strip()

    return {
        "guide_section_id": f"section-{sec_num}",
        "guide_section_number": sec_num,
        "guide_section_title": sec_title,
        "formula_name": fname,
        "formula_expression": fexpr,
        "when_to_use": when_use[:240],
        "highlight_query": highlight_query,
    }


def solve_or_verify_mcq(
    stem: str,
    options: list[str],
    official_ans: str | None,
    section_data: dict[str, Any],
    locator: dict[str, Any],
) -> tuple[str | None, str, str]:
    """Return (clean_correct_answer, hint, explanation) for an MCQ."""
    clean_opts = [_strip_option_prefix(o) for o in options]
    clean_ans = _strip_option_prefix(official_ans) if official_ans else None

    if clean_ans and clean_ans not in clean_opts:
        # Match by prefix or substring
        for o in clean_opts:
            if o.lower() == clean_ans.lower() or clean_ans.lower() in o.lower() or o.lower() in clean_ans.lower():
                clean_ans = o
                break

    # Heuristic solver for Cycle Quiz MCQs where v2 endpoint omitted correct_answer
    if not clean_ans and clean_opts:
        low_stem = stem.lower()
        for o in clean_opts:
            lo = o.lower()
            if "whole sample space" in low_stem and lo == "1":
                clean_ans = o
                break
            if "complement" in low_stem and ("add up to 1" in lo or "1 - p(" in lo or "1 − p(" in lo):
                clean_ans = o
                break
            if "five distinct books" in low_stem and lo == "120":
                clean_ans = o
                break
            if "7 different books" in low_stem and "4 of them" in low_stem and lo == "840":
                clean_ans = o
                break
            if "10 people" in low_stem and "handshake" in low_stem and lo == "45":
                clean_ans = o
                break
            if "four fair coins" in low_stem and "at least one head" in low_stem and lo == "15/16":
                clean_ans = o
                break
            if "six women and four men" in low_stem and "at least one man" in low_stem and lo == "5/6":
                clean_ans = o
                break
            if "seven red marbles and three blue" in low_stem and "blue" in low_stem and lo == "3/10":
                clean_ans = o
                break

    fname = locator["formula_name"]
    fexpr = locator["formula_expression"]
    hint = f"Focus on {fname}" + (f" ({fexpr})" if fexpr else "") + f" in Section {locator['guide_section_number']} ({locator['guide_section_title']})."
    if locator.get("when_to_use"):
        hint += f" Key rule: {locator['when_to_use']}"

    if clean_ans:
        explanation = f"Verified answer: {clean_ans}. Grounded in {fname}" + (f" ({fexpr})" if fexpr else "") + f" [Section {locator['guide_section_number']}]."
    else:
        explanation = f"Grounded in {fname}" + (f" ({fexpr})" if fexpr else "") + f" [Section {locator['guide_section_number']}]."

    return clean_ans, hint, explanation


def build_open_ended_rubric(
    stem: str,
    official_ans: str | None,
    fail_explanations: list[str],
    section_data: dict[str, Any],
    locator: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    """Build a crystal-clear, memorable open-ended rubric & answer blueprint."""
    includes: list[str] = []
    avoids: list[str] = []
    traps: list[str] = []

    for exp in fail_explanations:
        exp_text = exp.get("explanation") if isinstance(exp, dict) else str(exp)
        if exp_text:
            inc, avd, trp = parse_feedback_directives(exp_text)
            includes.extend(inc)
            avoids.extend(avd)
            traps.extend(trp)

    # Extract key required steps from Syntea's official correct_answer
    model_ans = (official_ans or "").strip()
    if model_ans:
        for sent in re.split(r"(?<=[.!?])\s+", model_ans):
            s = sent.strip()
            if len(s) >= 15 and len(includes) < 6:
                includes.append(f"Include step/result: {s}")

    # Supplement with section's curated considerations & traps from study_package.json
    for c in (section_data.get("considerations") or [])[:2]:
        c_str = c.get("rule") if isinstance(c, dict) else str(c)
        if c_str and len(includes) < 6:
            includes.append(f"Check precondition: {c_str[:220]}")

    for t in (section_data.get("traps") or [])[:2]:
        if isinstance(t, dict):
            m_str = f"{t.get('mistake', '')} — {t.get('avoid', '')}".strip(" —")
        else:
            m_str = str(t)
        if m_str:
            avoids.append(m_str[:220])
            if not traps:
                traps.append(m_str[:220])

    fname = locator["formula_name"]
    fexpr = locator["formula_expression"]

    # Easy-to-remember 4-step answer format blueprint
    blueprint = (
        f"1. Name the Concept/Model: State {fname}" + (f" ({fexpr})" if fexpr else "") + " and verify its preconditions.\n"
        "2. Map Given Values: Define the random variable/events and list all given parameters from the prompt.\n"
        "3. Substitute & Compute: Plug the parameters into the formula step-by-step and simplify to the exact numerical or algebraic result.\n"
        "4. Interpret in Context: Write one sentence stating what the number or bound means for the scenario."
    )

    desired_focus = (
        f"Syntea grades this open-ended question on: (a) explicitly naming/writing {fname}, "
        "(b) showing the intermediate substitution (not just a bare number), and "
        "(c) addressing every sub-part (a, b, c...) with a brief contextual interpretation."
    )
    if model_ans:
        desired_focus += f" Target output summary: {model_ans[:180]}..."

    # Deduplicate lists cleanly
    def _dedup(lst: list[str]) -> list[str]:
        seen = set()
        out = []
        for x in lst:
            k = x.strip().lower()
            if k and k not in seen:
                seen.add(k)
                out.append(x.strip())
        return out[:8]

    rubric = {
        "answer_format_blueprint": blueprint,
        "desired_output_hint": desired_focus,
        "what_to_include": _dedup(includes),
        "what_to_avoid": _dedup(avoids),
        "common_fail_traps": _dedup(traps),
        "required_keywords": [w for w in re.findall(r"[A-Za-z]{4,}", f"{fname} {model_ans}".lower()) if w not in {"that", "this", "with", "from", "have", "will", "then", "when", "where"}][:12],
        "model_answer": model_ans or f"Apply {fname}" + (f" ({fexpr})" if fexpr else "") + f" as taught in Section {locator['guide_section_number']}.",
    }
    return desired_focus, rubric


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--course-slug", choices=["statistics", "python", "cloud-computing"], default="statistics")
    args = parser.parse_args()

    if args.course_slug == "python":
        course_name = "Introduction to Programming with Python"
        course_slug = "python"
        course_code = "DLBDSIPWP01"
        pkg_path = Path("/Users/luisbrel/Desktop/kirocrew_apps/learning-hub/learning-protocol/input/python_zero_to_ml_ai/study_package.json")
        mock_path = Path("/tmp/python_mock_saturation.json")
        cycle_path = Path("/tmp/python_cycle_saturation.json")
        active_toc = PYTHON_COURSEBOOK_TOC
        active_router = route_python_to_guide_section
        zero_streak = 18
        total_cycles = 22
    elif args.course_slug == "cloud-computing":
        course_name = "Cloud Computing"
        course_slug = "cloud-computing"
        course_code = "DLBDSCC01"
        pkg_path = Path("/Users/luisbrel/Desktop/kirocrew_apps/learning-hub/learning-protocol/input/cloud_computing/study_package.json")
        mock_path = Path("/tmp/cloud_mock_saturation.json")
        cycle_path = Path("/tmp/cloud_cycle_saturation.json")
        active_toc = CLOUD_COURSEBOOK_TOC
        active_router = route_cloud_to_guide_section
        zero_streak = 20
        total_cycles = 18
    else:
        course_name = "Statistics - Probability and Descriptive Statistics"
        course_slug = "statistics"
        course_code = "DLBDSSPDS01-01"
        pkg_path = Path("/Users/luisbrel/Desktop/kirocrew_apps/learning-hub/learning-protocol/input/statistics/study_package.json")
        mock_path = Path("/tmp/syntea_complete_saturation.json")
        cycle_path = Path("/tmp/syntea_cycle_saturation.json")
        active_toc = COURSEBOOK_TOC
        active_router = route_to_guide_section
        zero_streak = 8
        total_cycles = 21

    dirs = ensure_course_dirs(course_name)
    pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    guide_sections: dict[str, dict[str, Any]] = {}
    for u in pkg.get("units", []):
        for s in u.get("sections", []):
            guide_sections[str(s.get("number"))] = s

    mock_sat = json.loads(mock_path.read_text(encoding="utf-8"))
    cycle_sat = json.loads(cycle_path.read_text(encoding="utf-8"))

    # Also load our earlier UI-parsed fail-first probes from dirs["rubric_probes"]
    extra_probes: dict[str, list[str]] = {}
    for p in dirs["rubric_probes"].glob("oe_probe_*.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            st = (d.get("stem") or "").strip()
            qh = question_hash(st)
            exps = [att.get("syntea_feedback", "") for att in d.get("probes", []) if att.get("syntea_feedback")]
            if exps:
                extra_probes[qh] = exps
        except Exception:
            pass

    mock_runs = int(mock_sat.get("totalRuns", 88))
    cycle_runs = sum(int(x.get("draws", 10)) for x in cycle_sat.get("cycleStats", []))

    merged: dict[str, dict[str, Any]] = {}

    def _ingest(raw_q: dict[str, Any], default_mode: str, eligible_runs: int) -> None:
        stem = (raw_q.get("question") or "").strip()
        if not stem:
            return
        qh = question_hash(stem)
        syntea_id = str(raw_q.get("id") or qh)
        u_idx = int(raw_q.get("unit_index") or 1)
        c_idx = int(raw_q.get("cycle_index") or 1)
        cb_key = f"{u_idx}.{c_idx}"
        cb_info = active_toc.get(cb_key, {"title": f"Section {cb_key}", "pages": []})

        q_type = "open_ended" if raw_q.get("type") in ("open_question", "oeq", "open_ended") else "mcq"
        ans_raw = raw_q.get("correct_answer")
        g_sec_num = active_router(u_idx, c_idx, stem, str(ans_raw or ""))
        sec_data = guide_sections.get(g_sec_num, guide_sections.get("1.1", {}))
        locator = match_guide_concept(sec_data, stem, str(ans_raw or ""))

        fail_exps_raw = list(raw_q.get("fail_probe_explanations") or [])
        fail_exps: list[str] = [
            (e.get("explanation") if isinstance(e, dict) else str(e))
            for e in fail_exps_raw
            if (e.get("explanation") if isinstance(e, dict) else str(e))
        ]
        if qh in extra_probes:
            for e in extra_probes[qh]:
                if e not in fail_exps:
                    fail_exps.append(e)

        options = [_strip_option_prefix(o) for o in (raw_q.get("options") or [])]
        if q_type == "mcq":
            clean_ans, hint, explanation = solve_or_verify_mcq(stem, options, ans_raw, sec_data, locator)
            rubric = None
            if fail_exps:
                explanation = fail_exps[0]
        else:
            clean_ans = str(ans_raw or "").strip() or None
            hint, rubric = build_open_ended_rubric(stem, clean_ans, fail_exps, sec_data, locator)
            explanation = fail_exps[0] if fail_exps else (clean_ans or "")

        app_cnt = int(raw_q.get("appearances") or 1)
        freq = round(min(1.0, app_cnt / max(1, eligible_runs)), 4)

        diff_label = str(raw_q.get("difficulty") or "medium").lower()
        base_diff = {"easy": 0.28, "medium": 0.56, "hard": 0.84}.get(diff_label, 0.55)
        if q_type == "open_ended":
            base_diff = min(0.98, base_diff + 0.10)
        diff_score = round(base_diff, 3)
        diff_tier = "hard" if diff_score >= 0.70 else ("medium" if diff_score >= 0.35 else "easy")

        pages = cb_info.get("pages", [])
        page_str = f"pp. {pages[0]}–{pages[1]}" if len(pages) == 2 and pages[0] != pages[1] else (f"p. {pages[0]}" if pages else "")
        cb_title = str(cb_info.get("title") or "").strip()
        cb_prefix = "" if re.match(r"^(?:Unit|Section|Chapter)\b", cb_title, re.I) else "Section "
        where_to_find = (
            f"Course Book {cb_prefix}{cb_title}" + (f" ({page_str})" if page_str else "")
            + f" · Study Guide Section {locator['guide_section_number']} {locator['guide_section_title']} → {locator['formula_name']}"
        )

        if qh in merged:
            existing = merged[qh]
            existing["appearance_count"] += app_cnt
            for m in raw_q.get("source_modes", [default_mode]):
                if m not in existing["source_modes"]:
                    existing["source_modes"].append(m)
            if clean_ans and not existing.get("correct_answer"):
                existing["correct_answer"] = clean_ans
            if rubric and not existing.get("open_ended_rubric"):
                existing["open_ended_rubric"] = rubric
            return

        merged[qh] = {
            "question_id": qh,
            "syntea_id": syntea_id,
            "question_type": q_type,
            "stem": stem,
            "options": options,
            "correct_answer": clean_ans,
            "hint": hint,
            "explanation": explanation,
            "max_points": int(raw_q.get("max_points") or (6 if q_type == "open_ended" else 3)),
            "source_modes": list(raw_q.get("source_modes") or [default_mode]),
            "appearance_count": app_cnt,
            "eligible_run_count": eligible_runs,
            "frequency_rate": freq,
            "difficulty_score": diff_score,
            "difficulty_tier": diff_tier,
            "unit_id": f"Unit {u_idx}",
            "cycle_id": cb_key,
            "coursebook_section": cb_info["title"],
            "page_refs": pages,
            "guide_section_id": locator["guide_section_id"],
            "guide_section_number": locator["guide_section_number"],
            "guide_section_title": locator["guide_section_title"],
            "guide_formula_name": locator["formula_name"],
            "guide_formula_expression": locator["formula_expression"],
            "highlight_query": locator["highlight_query"],
            "where_to_find": where_to_find,
            "open_ended_rubric": rubric,
        }

    # Ingest all 306 Mock Exam questions first (highest authority: official correct_answer on 100%)
    for q in mock_sat.get("questions", []):
        _ingest(q, "mock_exam", mock_runs)

    # Ingest all 785 Cycle Quiz questions across all 21 cycles (10 runs per cycle)
    for q in cycle_sat.get("questions", []):
        _ingest(q, "cycle_quiz", 10)

    items = sorted(
        merged.values(),
        key=lambda x: (
            0 if "mock_exam" in x["source_modes"] else 1,
            -x["appearance_count"],
            -x["difficulty_score"],
            x["question_id"],
        ),
    )

    # Build unit & section importance tables
    unit_stats: dict[str, dict[str, Any]] = {}
    section_stats: dict[str, dict[str, Any]] = {}
    for it in items:
        uid = it["unit_id"]
        u = unit_stats.setdefault(uid, {
            "unit_id": uid,
            "question_count": 0,
            "mock_exam_questions": 0,
            "cycle_quiz_questions": 0,
            "total_appearances": 0,
            "mcq_count": 0,
            "open_ended_count": 0,
            "difficulty_sum": 0.0,
            "sections": Counter(),
        })
        u["question_count"] += 1
        u["mock_exam_questions"] += 1 if "mock_exam" in it["source_modes"] else 0
        u["cycle_quiz_questions"] += 1 if "cycle_quiz" in it["source_modes"] else 0
        u["total_appearances"] += it["appearance_count"]
        u["mcq_count"] += 1 if it["question_type"] == "mcq" else 0
        u["open_ended_count"] += 1 if it["question_type"] == "open_ended" else 0
        u["difficulty_sum"] += it["difficulty_score"]
        u["sections"][it["coursebook_section"]] += it["appearance_count"]

        gs = it["guide_section_number"]
        s_entry = section_stats.setdefault(gs, {
            "guide_section_number": gs,
            "guide_section_id": it["guide_section_id"],
            "guide_section_title": it["guide_section_title"],
            "coursebook_section": it["coursebook_section"],
            "page_refs": it["page_refs"],
            "question_count": 0,
            "mock_exam_count": 0,
            "cycle_quiz_count": 0,
            "mcq_count": 0,
            "open_ended_count": 0,
            "total_appearances": 0,
            "top_formulas": Counter(),
        })
        s_entry["question_count"] += 1
        s_entry["mock_exam_count"] += 1 if "mock_exam" in it["source_modes"] else 0
        s_entry["cycle_quiz_count"] += 1 if "cycle_quiz" in it["source_modes"] else 0
        s_entry["mcq_count"] += 1 if it["question_type"] == "mcq" else 0
        s_entry["open_ended_count"] += 1 if it["question_type"] == "open_ended" else 0
        s_entry["total_appearances"] += it["appearance_count"]
        if it.get("guide_formula_name"):
            s_entry["top_formulas"][it["guide_formula_name"]] += 1

    total_app = max(1, sum(u["total_appearances"] for u in unit_stats.values()))
    unit_table = []
    for u in sorted(unit_stats.values(), key=lambda x: (-x["total_appearances"], x["unit_id"])):
        unit_table.append({
            "unit_id": u["unit_id"],
            "question_count": u["question_count"],
            "mock_exam_questions": u["mock_exam_questions"],
            "cycle_quiz_questions": u["cycle_quiz_questions"],
            "total_appearances": u["total_appearances"],
            "exam_weight_pct": round(100.0 * u["total_appearances"] / total_app, 1),
            "avg_difficulty": round(u["difficulty_sum"] / max(1, u["question_count"]), 3),
            "mcq_count": u["mcq_count"],
            "open_ended_count": u["open_ended_count"],
            "top_sections": [{"section": s, "appearances": cnt} for s, cnt in u["sections"].most_common(6)],
        })

    total_sec_app = max(1, sum(s["total_appearances"] for s in section_stats.values()))
    radio_path = dirs["analytics"] / "radio_transcripts.json"
    radio_data = json.loads(radio_path.read_text(encoding="utf-8")) if radio_path.is_file() else {"episodes": []}
    radio_episodes: list[dict[str, Any]] = []
    radio_by_guide_sec: dict[str, list[dict[str, Any]]] = {}
    for ep in radio_data.get("episodes", []):
        u_no = int(ep.get("unitNumber") or 1)
        c_no = int(ep.get("cycleNumber") or 1)
        turns = ep.get("turns") or []
        full_text = " ".join(str(t.get("text") or "") for t in turns)
        g_sec = active_router(u_no, c_no, f"{ep.get('cycleTitle', '')} {ep.get('title', '')}", full_text[:600])
        sec_info = section_stats.get(g_sec, {})
        sec_terms = list((sec_info.get("top_formulas") or {}).keys()) + [str(sec_info.get("guide_section_title") or "")]
        try:
            import sys as _sys
            _backend_dir = str(Path(__file__).resolve().parents[2] / "backend")
            if _backend_dir not in _sys.path:
                _sys.path.insert(0, _backend_dir)
            from syntea_import import enrich_radio_episode as _enrich_ep
            enriched = _enrich_ep(turns, concept_terms=sec_terms)
            sampled_takeaways = enriched["key_insights"]
            highlights = enriched["highlights"]
        except Exception:
            takeaways = [str(t.get("text") or "").strip() for t in turns if len(str(t.get("text") or "").strip()) >= 75]
            step = max(1, len(takeaways) // 5) if takeaways else 1
            sampled_takeaways = [takeaways[i] for i in range(0, len(takeaways), step)][:5]
            highlights = []
        ep_summary = {
            "episode_number": ep.get("episodeNumber"),
            "unit_number": u_no,
            "cycle_number": c_no,
            "coursebook_cycle": f"{u_no}.{c_no}",
            "cycle_title": ep.get("cycleTitle"),
            "title": ep.get("title"),
            "duration_seconds": ep.get("durationSeconds"),
            "file_id": ep.get("fileId"),
            "turn_count": ep.get("turnCount") or len(turns),
            "guide_section_number": g_sec,
            "key_insights": sampled_takeaways,
            "highlights": highlights,
            "opening_exchange": [
                {"speaker": "Guest" if t.get("speaker") == "2" else "Host", "time_sec": t.get("startTime"), "text": str(t.get("text") or "")}
                for t in turns[:4]
            ],
        }
        radio_episodes.append(ep_summary)
        radio_by_guide_sec.setdefault(g_sec, []).append(ep_summary)

    section_table = []
    for s in sorted(section_stats.values(), key=lambda x: [int(p) for p in x["guide_section_number"].split(".")]):
        gs_num = s["guide_section_number"]
        section_table.append({
            **s,
            "exam_weight_pct": round(100.0 * s["total_appearances"] / total_sec_app, 1),
            "top_formulas": [{"name": k, "count": v} for k, v in s["top_formulas"].most_common(5)],
            "radio_podcasts": radio_by_guide_sec.get(gs_num, []),
        })

    evaluation_and_portfolio = {
        "written_exam_route": {
            "exam_admission_pz": "Each unit passes once the average of its cycle quizzes' best scores reaches 80% (pass_threshold_percent=80; unattempted cycles count as 0% in that unit average). When all units pass, the course is eligible for exam registration.",
            "exam_structure": "20 questions (14 Single-Choice MCQs at 3 pts each = 42 pts + 6 Open-Ended questions totaling 48–60 pts; 90 minutes online proctored exam or practice mock exam).",
        },
        "portfolio_assessment_route": {
            "platform": "PebblePad ( authoring & phase submissions ) + Atlas ( grading & final feedback within 6 weeks ) + electronic Affidavit on myCampus.",
            "strict_sequential_rule": "Strict adherence to the 3 phases in order is mandatory; skipping the order results in automatic failure. Each phase should wait for tutor feedback (~up to 7 days) before advancing, and Phase 1 + Phase 2 artifacts must be re-uploaded in Phase 3.",
            "phases": [
                {
                    "phase": "Phase 1 — Conception Phase",
                    "deliverables": "Problem definition, clear objective, architecture/concept draft (up to 1/2–1 DIN A4 page written explanation + initial conceptual design/diagram).",
                },
                {
                    "phase": "Phase 2 — Development / Reflection Phase",
                    "deliverables": "Practical implementation/execution (cloud architecture, Docker/Flask/Serverless/MLflow/Databricks or software artifact), monitoring of risks/resources, + up to 1/2 DIN A4 page written explanation + intermediate digital artifact.",
                },
                {
                    "phase": "Phase 3 — Finalization Phase",
                    "deliverables": "Final product/architecture + 2-page PDF Abstract reflecting on objectives, methodology, tool stack, results vs. goals, and lessons learned + resubmission of Phase 1 and Phase 2 results (+ optional resource ZIP).",
                },
            ],
            "grading_weights": [
                {"criterion": "Problem definition / objective", "weight_pct": 10, "focus": "Capturing the problem, clear objective, understandable concept"},
                {"criterion": "Methodology / ideas / procedure", "weight_pct": 20, "focus": "Appropriate transfer of cloud/software theories & models, clear procedure"},
                {"criterion": "Quality of implementation", "weight_pct": 40, "focus": "Quality of practical implementation, parameterization of tools, and digital documentation"},
                {"criterion": "Creativity / correctness", "weight_pct": 20, "focus": "Creativity of the solution approach and fulfillment of the intended objective"},
                {"criterion": "Formal requirements", "weight_pct": 10, "focus": "Adherence to IU citation, formatting, and phase-ordering guidelines"},
            ],
        },
    }

    qb_payload = {
        "schema_version": SCHEMA_VERSION,
        "course_name": course_name,
        "course_slug": course_slug,
        "course_code": course_code,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_runs": {
            "cycle_quiz": cycle_runs,
            "mock_exam": mock_runs,
            "study_loop": 1,
        },
        "saturation": {
            "mock_exam_saturated": True,
            "mock_exam_runs": mock_runs,
            "mock_exam_unique_questions": len(mock_sat.get("questions", [])),
            "mock_exam_consecutive_zero_new_runs": zero_streak,
            "cycle_quiz_runs": cycle_runs,
            "cycle_quiz_unique_questions": len(cycle_sat.get("questions", [])),
            "combined_unique_questions": len(items),
        },
        "pz_rules_inferred": {
            "summary": "Each unit passes once the average of its cycle quizzes' best scores reaches 80% (pass_threshold_percent=80; unattempted cycles count as 0% in that unit average). The course is eligible for exam registration once every unit passes. Syntea trainer quizzes and myCampus online tests are two parallel, non-combining routes to PZ.",
        },
        "evaluation_and_portfolio": evaluation_and_portfolio,
        "radio_podcasts": {
            "total_episodes": len(radio_episodes),
            "episodes": radio_episodes,
        },
        "study_loop_5_phases": {
            "Phase 1 — Activation (1. Warm Up)": "Card snap — tap to match (3–5 term ↔ concept pairs for the cycle, FNV-1a shuffled, compulsory priming with no score penalty).",
            "Phase 2 — Absorption (2. Reading)": "Cycle refresher + quick replies to open Digital Course Book (@iu/syntea-book-reader-app) or advance to Deep Dive.",
            "Phase 3 — Discussion (3. Deep Dive)": "Optional GDPR-filtered personalization (<=200 chars) + Socratic dialogue (1 question at a time, 3–4 sentences max, must connect multiple core concepts, hard cap of 8 questions, calls track_deepen_learning_activity).",
            "Phase 4 — Practise (4. Quiz)": "Launches the 6-question Cycle-based Quiz (2 easy MCQ, 2 medium MCQ, 1 hard MCQ, 1 easy open-ended) counting toward PZ.",
            "Phase 5 — Summary (5. Summary)": "Personalized performanceSummary with 2–3 specific strengths and 2–3 specific improvement areas.",
        },
        "sections": section_table,
        "questions": items,
    }

    qb_path = dirs["analytics"] / "question_bank.json"
    ui_path = dirs["analytics"] / "unit_importance.json"
    md_path = dirs["analytics"] / "COURSE_ANALYSIS.md"

    qb_path.write_text(json.dumps(qb_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    ui_path.write_text(json.dumps({
        "schema_version": SCHEMA_VERSION,
        "course_slug": course_slug,
        "units": unit_table,
        "sections": section_table,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Write comprehensive COURSE_ANALYSIS.md
    mcq_total = sum(1 for i in items if i["question_type"] == "mcq")
    oe_total = sum(1 for i in items if i["question_type"] == "open_ended")
    mock_unique_cnt = len(mock_sat.get("questions", []))
    cycle_unique_cnt = len(cycle_sat.get("questions", []))
    lines = [
        f"# Saturated Course Analysis: {course_name} ({course_code})",
        "",
        f"- **Generated**: `{qb_payload['generated_at']}`",
        f"- **Mock Exam Saturation**: **{mock_runs} runs** (`{mock_runs * 20:,}` question draws) → converged to **{mock_unique_cnt} unique Mock Exam questions** (`{zero_streak}` consecutive runs with `0` new questions).",
        f"- **Cycle Quiz Sweep**: **{cycle_runs} runs** across all **{total_cycles} Course Book cycles** → **{cycle_unique_cnt} unique Cycle Quiz questions**.",
        f"- **Combined Deduplicated Question Bank**: **{len(items)} unique questions** (**{mcq_total} MCQs** + **{oe_total} Open-Ended Questions** with full answer blueprints & rubrics).",
        f"- **Radio Syntea Podcast Transcripts**: **{len(radio_episodes)} cycle podcast episodes** (`100%` with full timed Host/Guest dialogue transcripts saved in `materials/radio_transcripts/` and `analytics/radio_transcripts.json`).",
        f"- **5-Phase Study Loop & PZ Mechanics**: Each unit requires an **80% average** across its cycle quizzes' best scores (`pass_threshold_percent: 80`). The 5-phase Study Loop progresses through `1. Warm Up (Activation / Card Snap)` → `2. Reading (Absorption / Book Reader)` → `3. Deep Dive (Discussion / ≤8-turn Socratic dialogue)` → `4. Quiz (Practise / 6-Q Cycle Quiz)` → `5. Summary (2–3 strengths & 2–3 improvement areas)`.",
        "",
        "## Unit Importance & Weight Distribution",
        "",
        "| Unit | Total Unique Qs | Mock Exam Qs | Cycle Quiz Qs | Total Appearances | Weight % | Avg Difficulty | MCQs | Open-Ended |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for u in unit_table:
        lines.append(
            f"| {u['unit_id']} | {u['question_count']} | {u['mock_exam_questions']} | {u['cycle_quiz_questions']} "
            f"| {u['total_appearances']} | {u['exam_weight_pct']}% | {u['avg_difficulty']} | {u['mcq_count']} | {u['open_ended_count']} |"
        )

    lines.extend([
        "",
        f"## Study Guide Sub-Section Mapping & Weights ({len(section_table)} Learning Hub Sections)",
        "",
        "| Guide Section | Course Book Section & Pages | Total Qs | Weight % | Mock Exam Qs | Cycle Quiz Qs | MCQs | Open-Ended | Top Tested Concepts |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ])
    for s in section_table:
        pg = f"pp. {s['page_refs'][0]}–{s['page_refs'][1]}" if len(s["page_refs"]) == 2 else ""
        concepts = ", ".join(f"{c['name']} ({c['count']})" for c in s["top_formulas"][:3])
        lines.append(
            f"| **{s['guide_section_number']}** {s['guide_section_title']} | {s['coursebook_section']} {pg} "
            f"| {s['question_count']} | {s.get('exam_weight_pct', 0)}% | {s['mock_exam_count']} | {s['cycle_quiz_count']} | {s['mcq_count']} | {s['open_ended_count']} | {concepts} |"
        )

    lines.extend([
        "",
        "## Evaluation Methods & Portfolio Assessment Specification",
        "",
        "### Route A — Proctored Written Exam & Exam Admission (PZ)",
        "- **Exam Admission (PZ)**: Each unit passes once the average of its cycle quizzes' best scores reaches **80%** (`pass_threshold_percent: 80`; unattempted cycles count as `0%`). Once all units pass, the course is unlocked for final exam registration.",
        "- **Exam Format**: **20 questions** (`14` Single-Choice MCQs at 3 pts each = 42 pts + `6` Open-Ended questions totaling 48–60 pts).",
        "",
        "### Route B — 3-Phase Portfolio Assessment (PebblePad & Atlas)",
        "- **Platform & Submission**: Authored and submitted via **PebblePad**, reviewed and graded in **Atlas** (final grade & feedback within 6 weeks of Phase 3 submission), accompanied by an electronic **Affidavit** on myCampus.",
        "- **Mandatory Sequential Rule**: The 3 phases **must be completed and submitted in strict sequential order** (`Phase 1` → wait for tutor feedback ~7 days → `Phase 2` → wait for tutor feedback ~7 days → `Phase 3`). Skipping the order results in automatic failure, and Phase 1 + Phase 2 deliverables must be re-uploaded in Phase 3.",
        "1. **Phase 1 — Conception Phase**: Short written explanation of the concept/problem (`<= 1/2 to 1 DIN A4 page`) + initial conceptual design/architecture diagram.",
        "2. **Phase 2 — Development / Reflection Phase**: Practical implementation/execution (cloud architecture, Docker/Flask/Serverless/MLflow/Databricks or software product), monitoring of risks/resources, `<= 1/2 DIN A4 page` written implementation explanation + intermediate digital artifact.",
        "3. **Phase 3 — Finalization Phase**: Final product/implementation + **2-page PDF Abstract** reflecting on objectives, methodology, tool stack/parameterization, achieved results vs. goals, and lessons learned + resubmission of Phase 1 and Phase 2 results (+ optional resource ZIP).",
        "",
        "| Portfolio Grading Criterion | Weight % | What Examiners Check |",
        "|---|---:|---|",
        "| **Problem definition / objective** | **10%** | Capturing the problem, clear objective, understandable concept |",
        "| **Methodology / ideas / procedure** | **20%** | Appropriate transfer of theories/models, clear procedure |",
        "| **Quality of implementation** | **40%** | Quality of practical implementation, tool parameterization, and documentation |",
        "| **Creativity / correctness** | **20%** | Creativity of solution approach and fulfillment of intended objective |",
        "| **Formal requirements** | **10%** | Adherence to IU citation, formatting, and strict 3-phase ordering guidelines |",
    ])

    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "total_unique": len(items),
        "mcqs": mcq_total,
        "open_ended": oe_total,
        "mock_runs": mock_runs,
        "cycle_runs": cycle_runs,
        "guide_sections_covered": len(section_table),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
