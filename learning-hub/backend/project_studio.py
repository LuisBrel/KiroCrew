"""Course-scoped Project Studio workspace store and pedagogical stage machine.

Supports interactive software engineering & SQL projects side-by-side with the
Learning Hub Tutor without giving sandboxed agents host shell/filesystem access.
State persists in SQLite under ``<app_data>/projects/studio.db``.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import threading
import time
from pathlib import Path

import study_timer

STAGES = ("align", "spec", "skeleton", "implement", "review")
SAFE_PROJECT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
SAFE_REL_PATH = re.compile(r"^[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+){0,4}$")
MAX_FILES = 24
MAX_FILE_BYTES = 64 * 1024
MAX_RUN_SUMMARY = 4000
_DB_LOCK = threading.RLock()

TEMPLATES: dict[str, list[dict]] = {
    "python": [
        {
            "id": "py-eval-pipeline",
            "title": "CLI Text Scorer & Evaluation Harness",
            "runner": "python-tests",
            "brief": "Shape requirements, draft an architecture contract, build a pure-Python/NumPy scoring pipeline, and verify edge cases with unittest.",
            "skeleton": [
                {
                    "path": "spec.md",
                    "content": "# Project Spec\n\n## 1. Problem & Users\n- What should this CLI/pipeline do?\n\n## 2. Inputs, Outputs & Data Model\n- Valid input shape and return contract:\n\n## 3. Edge Cases & Failure Modes\n- Empty input, None values, division by zero, malformed rows:\n\n## 4. Non-Goals (Out of Scope)\n- Keep dependencies offline (stdlib + NumPy/pandas only).\n",
                },
                {
                    "path": "src/__init__.py",
                    "content": "",
                },
                {
                    "path": "src/pipeline.py",
                    "content": '"""Core scoring & validation module (implement cleanly from your spec)."""\n\n\ndef score_batch(records: list[dict]) -> dict:\n    """Return summary metrics for valid numeric records.\n\n    TODO: Implement boundary validation (reject empty/invalid inputs cleanly),\n    compute count, mean, and top_k items without mutating caller inputs.\n    """\n    raise NotImplementedError("Write your spec first, then implement score_batch.")\n',
                },
                {
                    "path": "tests/test_pipeline.py",
                    "content": 'import unittest\nfrom src.pipeline import score_batch\n\n\nclass PipelineTests(unittest.TestCase):\n    def test_valid_batch_computes_mean(self):\n        rows = [{"id": "a", "score": 0.8}, {"id": "b", "score": 0.4}]\n        out = score_batch(rows)\n        self.assertEqual(out["count"], 2)\n        self.assertAlmostEqual(out["mean"], 0.6)\n\n    def test_empty_batch_raises_value_error(self):\n        with self.assertRaises(ValueError):\n            score_batch([])\n\n\nif __name__ == "__main__":\n    unittest.main()\n',
                },
            ],
        },
        {
            "id": "py-numpy-nn",
            "title": "NumPy Mini-Perceptron & Gradient Check",
            "runner": "python-tests",
            "brief": "Implement forward pass, loss, and numerical gradient verification using pure NumPy in the browser sandbox.",
            "skeleton": [
                {
                    "path": "spec.md",
                    "content": "# Project Spec: NumPy Perceptron\n\n## 1. Mathematical Contract\n- Shapes: X (N, D), w (D,), b scalar -> sigmoid probabilities (N,)\n\n## 2. Invariants & Numerical Safety\n- Clip logits or use stable log-sum-exp; validate shape mismatches.\n",
                },
                {"path": "src/__init__.py", "content": ""},
                {
                    "path": "src/model.py",
                    "content": 'import numpy as np\n\n\ndef forward(x: np.ndarray, w: np.ndarray, b: float) -> np.ndarray:\n    """TODO: Validate dimensions and compute sigmoid(x @ w + b)."""\n    raise NotImplementedError("Implement forward after completing spec.md")\n',
                },
                {
                    "path": "tests/test_model.py",
                    "content": 'import unittest\nimport numpy as np\nfrom src.model import forward\n\n\nclass ModelTests(unittest.TestCase):\n    def test_zero_weights_give_half(self):\n        x = np.array([[1.0, -2.0], [3.0, 4.0]])\n        out = forward(x, np.zeros(2), 0.0)\n        self.assertTrue(np.allclose(out, [0.5, 0.5]))\n\n\nif __name__ == "__main__":\n    unittest.main()\n',
                },
            ],
        },
    ],
    "sql-databases": [
        {
            "id": "sql-order-warehouse",
            "title": "Order Analytics & NULL-Safe Schema Project",
            "runner": "sql-suite",
            "brief": "Design normalized tables with FK constraints, seed tricky NULL/edge cases, and write analytical GROUP BY / LEFT JOIN queries.",
            "skeleton": [
                {
                    "path": "spec.md",
                    "content": "# SQL Project Spec\n\n## 1. Entities & Relationships\n- customers (1) -> orders (N)\n\n## 2. Constraints & Invariants\n- Positive totals, unique customer emails, explicit NULL semantics.\n\n## 3. Target Analytical Questions\n- Total spend per customer INCLUDING customers with zero orders (`0`, not dropped!).\n",
                },
                {
                    "path": "schema.sql",
                    "content": "-- Define customers and orders tables with PRIMARY KEY, FOREIGN KEY, and CHECK constraints.\nCREATE TABLE customers (\n  id INTEGER PRIMARY KEY,\n  name TEXT NOT NULL,\n  tier TEXT DEFAULT 'free'\n);\n\n-- TODO: Complete the orders table with customer_id FK and CHECK(amount_cents >= 0).\nCREATE TABLE orders (\n  id INTEGER PRIMARY KEY,\n  customer_id INTEGER NOT NULL,\n  amount_cents INTEGER NOT NULL\n);\n",
                },
                {
                    "path": "seed.sql",
                    "content": "INSERT INTO customers (id, name, tier) VALUES\n  (1, 'Ada', 'pro'),\n  (2, 'Lin', 'free'),\n  (3, 'Sam', 'pro'); -- Zero orders intentionally!\n\nINSERT INTO orders (id, customer_id, amount_cents) VALUES\n  (10, 1, 1500),\n  (11, 1, 500),\n  (12, 2, 0);\n",
                },
                {
                    "path": "queries.sql",
                    "content": "-- TODO: Write a query returning customer name, order_count, and total_cents\n-- preserving Sam (0 orders -> 0 total_cents).\nSELECT c.name, COUNT(o.id) AS order_count, COALESCE(SUM(o.amount_cents), 0) AS total_cents\nFROM customers c\nLEFT JOIN orders o ON o.customer_id = c.id\nGROUP BY c.id, c.name\nORDER BY c.id;\n",
                },
                {
                    "path": "tests/test_queries.sql",
                    "content": "-- Verify 3 customer summary rows exist and NULLs are coalesced cleanly.\nSELECT COUNT(*) AS customer_rows FROM customers;\n",
                },
            ],
        }
    ],
    "oop-functional-python": [
        {
            "id": "oop-habit-core",
            "title": "Habit Tracker OOP + Pure Analytics Core",
            "runner": "python-tests",
            "brief": "Separate mutable state cleanly from pure functional streak analytics and cover edge cases with unit tests.",
            "skeleton": [
                {"path": "spec.md", "content": "# Habit Core Spec\n\n## 1. Domain Objects\n- Habit(name, periodicity, completions)\n\n## 2. Pure Analytics Functions\n- Longest streak computation given unsorted/duplicate timestamps.\n"},
                {"path": "src/__init__.py", "content": ""},
                {"path": "src/habit.py", "content": 'from dataclasses import dataclass, field\n\n\n@dataclass\nclass Habit:\n    name: str\n    periodicity: str = "daily"\n    completions: list[str] = field(default_factory=list)\n\n    def record(self, day: str) -> None:\n        """TODO: Validate non-empty ISO date string and avoid duplicate day logs."""\n        raise NotImplementedError("Implement Habit.record")\n'},
                {"path": "tests/test_habit.py", "content": 'import unittest\nfrom src.habit import Habit\n\n\nclass HabitTests(unittest.TestCase):\n    def test_record_deduplicates(self):\n        h = Habit("Read")\n        h.record("2026-11-27")\n        h.record("2026-11-27")\n        self.assertEqual(len(h.completions), 1)\n\n\nif __name__ == "__main__":\n    unittest.main()\n'},
            ],
        }
    ],
    "cloud-computing": [
        {
            "id": "cloud-sla-sim",
            "title": "Composite SLA & Bounded Retry Simulator",
            "runner": "python-tests",
            "brief": "Model serial vs parallel availability, exponential backoff caps, and validate SLA targets with tests.",
            "skeleton": [
                {"path": "spec.md", "content": "# SLA Simulator Spec\n\n## 1. Formulas\n- Serial: prod(a_i); Parallel k-replica: 1 - prod(1 - a_i)\n"},
                {"path": "src/__init__.py", "content": ""},
                {"path": "src/sla.py", "content": 'def parallel_availability(replica_avail: float, count: int) -> float:\n    """TODO: Validate 0 <= replica_avail <= 1 and count >= 1."""\n    raise NotImplementedError("Implement parallel_availability")\n'},
                {"path": "tests/test_sla.py", "content": 'import unittest\nfrom src.sla import parallel_availability\n\n\nclass SlaTests(unittest.TestCase):\n    def test_two_nines_doubled(self):\n        self.assertAlmostEqual(parallel_availability(0.99, 2), 0.9999)\n\n\nif __name__ == "__main__":\n    unittest.main()\n'},
            ],
        }
    ],
    "statistics": [
        {
            "id": "stats-bayes-ci-lab",
            "title": "Bayes Posterior & Wilson / Mean CI Solver",
            "runner": "python-tests",
            "brief": "Implement exact Bayes theorem posterior probabilities and binomial/mean confidence intervals with strict domain guards.",
            "skeleton": [
                {
                    "path": "spec.md",
                    "content": "# Statistics Lab Spec\n\n## 1. Target Functions\n- `bayes_posterior(prior, sensitivity, false_positive_rate) -> float`\n- `normal_mean_ci(samples, z=1.96) -> tuple[float, float]`\n\n## 2. Edge Cases & Invariants\n- Validate probabilities in `[0, 1]`, reject empty samples (`< 2` for sample std), and reject zero marginal probability.\n",
                },
                {"path": "src/__init__.py", "content": ""},
                {
                    "path": "src/stats_lab.py",
                    "content": 'import math\n\n\ndef bayes_posterior(prior: float, sensitivity: float, false_positive_rate: float) -> float:\n    """TODO: Validate probabilities and return P(Disease | Positive)."""\n    raise NotImplementedError("Draft spec.md first, then implement bayes_posterior")\n\n\ndef normal_mean_ci(samples: list[float], z: float = 1.96) -> tuple[float, float]:\n    """TODO: Return (low, high) using sample std (ddof=1) and standard error."""\n    raise NotImplementedError("Implement normal_mean_ci")\n',
                },
                {
                    "path": "tests/test_stats_lab.py",
                    "content": 'import unittest\nfrom src.stats_lab import bayes_posterior, normal_mean_ci\n\n\nclass StatsLabTests(unittest.TestCase):\n    def test_rare_event_bayes(self):\n        # prior=0.01, sens=0.95, fpr=0.05 -> 0.0095 / (0.0095 + 0.0495)\n        self.assertAlmostEqual(bayes_posterior(0.01, 0.95, 0.05), 0.1610169, places=5)\n\n    def test_mean_ci_symmetric(self):\n        lo, hi = normal_mean_ci([10.0, 12.0, 14.0])\n        self.assertAlmostEqual((lo + hi) / 2.0, 12.0)\n\n\nif __name__ == "__main__":\n    unittest.main()\n',
                },
            ],
        }
    ],
    "math-analysis": [
        {
            "id": "math-bisection-lab",
            "title": "Bisection Root Finder & Numerical Derivative Checker",
            "runner": "python-tests",
            "brief": "Implement interval-halving root finding under Intermediate Value Theorem hypotheses and central-difference derivative checks.",
            "skeleton": [
                {
                    "path": "spec.md",
                    "content": "# Math Analysis Lab Spec\n\n## 1. Theorem Hypotheses & Contract\n- `bisect_root(fn, a, b, tol=1e-7, max_iter=100) -> float`\n- Require `a < b`, `tol > 0`, and opposite endpoint signs `fn(a) * fn(b) <= 0`.\n\n## 2. Numerical Accuracy\n- `central_diff(fn, x, h=1e-5) -> float`\n",
                },
                {"path": "src/__init__.py", "content": ""},
                {
                    "path": "src/analysis_lab.py",
                    "content": 'def bisect_root(fn, a: float, b: float, tol: float = 1e-7, max_iter: int = 100) -> float:\n    """TODO: Check IVT sign bracket on [a, b], then iterate midpoint narrowing."""\n    raise NotImplementedError("Implement bisect_root")\n\n\ndef central_diff(fn, x: float, h: float = 1e-5) -> float:\n    """TODO: Validate h > 0 and return (fn(x + h) - fn(x - h)) / (2 * h)."""\n    raise NotImplementedError("Implement central_diff")\n',
                },
                {
                    "path": "tests/test_analysis_lab.py",
                    "content": 'import math\nimport unittest\nfrom src.analysis_lab import bisect_root, central_diff\n\n\nclass AnalysisLabTests(unittest.TestCase):\n    def test_sqrt2_root(self):\n        root = bisect_root(lambda x: x * x - 2.0, 1.0, 2.0)\n        self.assertAlmostEqual(root, math.sqrt(2.0), places=6)\n\n    def test_central_diff_cubic(self):\n        self.assertAlmostEqual(central_diff(lambda x: x ** 3, 2.0), 12.0, places=5)\n\n\nif __name__ == "__main__":\n    unittest.main()\n',
                },
            ],
        }
    ],
    "computer-vision": [
        {
            "id": "cv-conv-sobel-lab",
            "title": "Project: Computer Vision — 2D Convolution & Sobel Kernel",
            "runner": "python-tests",
            "brief": "Implement grayscale 2D valid convolution and horizontal/vertical Sobel edge magnitude in NumPy without black-box wrappers.",
            "skeleton": [
                {
                    "path": "spec.md",
                    "content": "# Project: Computer Vision Spec\n\n## 1. Spatial Shapes & Invariants\n- Input image `H x W`, kernel `Kh x Kw` -> valid output `(H - Kh + 1, W - Kw + 1)`.\n\n## 2. Sobel Operator\n- Compute `gx`, `gy`, and gradient magnitude `sqrt(gx**2 + gy**2)` cleanly.\n",
                },
                {"path": "src/__init__.py", "content": ""},
                {
                    "path": "src/conv_lab.py",
                    "content": 'import numpy as np\n\n\ndef conv2d_valid(image: np.ndarray, kernel: np.ndarray) -> np.ndarray:\n    """TODO: Validate 2D arrays with shape >= kernel, return valid convolution."""\n    raise NotImplementedError("Implement conv2d_valid")\n',
                },
                {
                    "path": "tests/test_conv_lab.py",
                    "content": 'import unittest\nimport numpy as np\nfrom src.conv_lab import conv2d_valid\n\n\nclass ConvLabTests(unittest.TestCase):\n    def test_uniform_box_output_shape_and_values(self):\n        img = np.ones((4, 4), dtype=float)\n        ker = np.ones((3, 3), dtype=float)\n        out = conv2d_valid(img, ker)\n        self.assertEqual(out.shape, (2, 2))\n        self.assertTrue(np.allclose(out, 9.0))\n\n\nif __name__ == "__main__":\n    unittest.main()\n',
                },
            ],
        }
    ],
    "artificial-intelligence": [
        {
            "id": "ai-astar-grid-lab",
            "title": "A* Grid Search & Admissible Heuristic Lab",
            "runner": "python-tests",
            "brief": "Implement deterministic 4-neighbor A* shortest path search on blocked grids using Manhattan heuristic.",
            "skeleton": [
                {
                    "path": "spec.md",
                    "content": "# AI Search Lab Spec\n\n## 1. Search Contract\n- `astar_shortest_path(grid, start, goal) -> list[tuple[int, int]] | None`\n- `0` = open cell, `1` = wall; enforce bounds & return `None` when unreachable.\n",
                },
                {"path": "src/__init__.py", "content": ""},
                {
                    "path": "src/astar_lab.py",
                    "content": 'import heapq\n\n\ndef astar_shortest_path(grid: list[list[int]], start: tuple[int, int], goal: tuple[int, int]):\n    """TODO: Implement A* using g(n) + Manhattan h(n) and reconstruct shortest path."""\n    raise NotImplementedError("Implement astar_shortest_path")\n',
                },
                {
                    "path": "tests/test_astar_lab.py",
                    "content": 'import unittest\nfrom src.astar_lab import astar_shortest_path\n\n\nclass AStarTests(unittest.TestCase):\n    def test_detour_around_wall(self):\n        grid = [[0, 1, 0], [0, 1, 0], [0, 0, 0]]\n        path = astar_shortest_path(grid, (0, 0), (0, 2))\n        self.assertEqual(path[0], (0, 0))\n        self.assertEqual(path[-1], (0, 2))\n        self.assertEqual(len(path), 7)\n\n\nif __name__ == "__main__":\n    unittest.main()\n',
                },
            ],
        }
    ],
    "german": [
        {
            "id": "de-b2-eroerterung",
            "title": "B2 Erörterung & Stellungnahme Workspace",
            "runner": "markdown",
            "brief": "Plan a structured German B2 argumentative essay (Einleitung, Pro/Contra, Fazit) with Konjunktiv II / Nebensatz connectors and self-check.",
            "skeleton": [
                {
                    "path": "spec.md",
                    "content": "# Schreibplan: B2 Erörterung\n\n## 1. Thema & Ziel (Problem & Users)\n- Streitfrage (z. B. Homeoffice vs. Büropräsenz):\n- Zielpublikum & Textsorte (sachliche Stellungnahme, 220–280 Wörter):\n\n## 2. Aufbau (Inputs & Structure)\n- Einleitung (Hinführung + These)\n- 2 Pro-Argumente + 2 Contra-Argumente mit konkretem Beispiel\n- Abwägendes Fazit\n\n## 3. Sprachliche Kriterien (Invariants)\n- Mindestens 3 Nebensätze (`weil`, `obwohl`, `damit` — Verb am Ende!)\n- Mindestens 1 Konjunktiv II (`könnte`, `sollte`, `würde`)\n\n## 4. Nicht-Ziele (Non-Goals)\n- Keine umgangssprachlichen Füllwörter.\n",
                },
                {
                    "path": "aufsatz.md",
                    "content": "# Erörterung (Entwurf)\n\n## Einleitung\n<!-- Hinführung + Fragestellung -->\n\n## Hauptteil: Pro & Contra\n<!-- Argument 1 (weil / obwohl ...) -->\n\n## Fazit\n<!-- Eigene begründete Position -->\n",
                },
                {
                    "path": "redemittel.md",
                    "content": "# B2 Redemittel & Verbstellung\n\n| Funktion | Formulierung |\n|---|---|\n| Einleiten | *In der aktuellen Diskussion stellt sich die Frage, ob ...* |\n| Entgegenhalten | *Obwohl ..., lässt sich nicht leugnen, dass ...* |\n| Abwägen | *Einerseits ..., andererseits ...* |\n| Schlussfolgern | *Zusammenfassend lässt sich sagen, dass ...* |\n",
                },
                {
                    "path": "self_check.md",
                    "content": "# Selbstkontrolle vor Abgabe\n\n- [ ] Verbposition im Hauptsatz (V2) & Nebensatz (Verb am Ende) geprüft?\n- [ ] Kasus nach Präpositionen (`wegen` + Gen., `mit` + Dat.) geprüft?\n- [ ] Wortanzahl im Zielbereich?\n",
                },
            ],
        }
    ],
    "german-c1": [
        {
            "id": "dec1-eroerterung-dossier",
            "title": "C1 Erörterung, FVG & Selbstkorrektur Workspace",
            "runner": "markdown",
            "brief": "Draft a structured C1 Erörterung / Stellungnahme with Nominalstil compression, Funktionsverbgefüge, Konjunktiv I source attribution, and 5-minute error triage.",
            "skeleton": [
                {
                    "path": "spec.md",
                    "content": "# C1 Schreibplan: Erörterung / Stellungnahme\n\n## 1. Streitfrage & These (Problem & Framing)\n- Zentrale Fragestellung:\n- Kernaussage (These) in 1–2 präzisen Sätzen:\n\n## 2. Argumentationsstruktur (Sanduhr / Linear)\n- Ausgangspunkt & Gegenposition (Einräumung mit *wenngleich / obschon*):\n- Hauptargumente (mit *darüber hinaus*, *entscheidend fällt ins Gewicht*):\n- Differenzierte Synthese / Ausblick:\n\n## 3. C1 Sprachliche Invarianten\n- Mindestens 2 Funktionsverbgefüge (*in Kraft treten*, *zur Verfügung stellen*, *in Frage stellen*)\n- Mindestens 1 erweitertes Partizipialattribut oder Nominalisierung (*angesichts* / *aufgrund* + Genitiv)\n- Mindestens 1 Konjunktiv I (*sei / habe*) bei Quellenwiedergabe\n\n## 4. Nicht-Ziele\n- Keine Umgangssprache; keine aneinandergereihten *weil/dass*-Ketten.\n",
                },
                {
                    "path": "eroerterung.md",
                    "content": "# C1 Erörterung (Entwurf)\n\n## Einleitung & Themenrelevanz\n<!-- Hinführung + Paraphrase der Ausgangsthese -->\n\n## Hauptteil: Abwägung & Vertiefung\n<!-- Einräumung (Wenngleich ...) + Gegenargument + eigene Position -->\n\n## Fazit & Ausblick\n<!-- Synthese ohne bloße Wiederholung -->\n",
                },
                {
                    "path": "fvg_kollokationen.md",
                    "content": "# C1 FVG, Konnektoren & Kollokationen\n\n| Funktion | C1-Ausdruck |\n|---|---|\n| Konzessiv | *wenngleich ..., gleichwohl ...* |\n| Restriktiv | *sofern ..., vorausgesetzt, dass ...* |\n| FVG | *Maßnahmen ergreifen*, *in Kauf nehmen*, *einen Beitrag leisten* |\n| Quellenbezug | *dem Gutachten zufolge*, *angesichts der Daten* |\n",
                },
                {
                    "path": "selbstkorrektur.md",
                    "content": "# 5-Minuten C1-Selbstkorrektur-Protokoll\n\n- [ ] Verbposition: V2 im Hauptsatz, Verbletzt im Nebensatz?\n- [ ] Genitiv nach *angesichts, aufgrund, ungeachtet, vorbehaltlich*?\n- [ ] Konjunktiv I/II bei indirekter Rede durchgängig gehalten?\n- [ ] Register durchgehend gehoben (keine B1/Umgangs-Füllwörter)?\n",
                },
            ],
        }
    ],
    "spanish": [
        {
            "id": "es-b2-ensayo-carta",
            "title": "Spanish B2 Essay & Formal Letter (DELE EIE) Workspace",
            "runner": "markdown",
            "brief": "Plan and draft a DELE B2 opinion essay or formal complaint/proposal with clear 4-paragraph structure, subjunctive triggers, por/para precision, and morphology audit.",
            "skeleton": [
                {
                    "path": "spec.md",
                    "content": "# Plan de redacción DELE B2 (EIE)\n\n## 1. Situación y propósito\n- Tipo de texto (carta formal / artículo de opinión, 150–180 palabras):\n- Destinatario y registro (`usted` formal o ensayo impersonal):\n\n## 2. Estructura obligatoria\n- Párrafo 1: Presentación del tema / motivo de la carta\n- Párrafo 2: Desarrollo + datos / argumentos\n- Párrafo 3: Concesión y refutación (*si bien*, *aunque*, *no obstante*)\n- Párrafo 4: Cierre formal / conclusión\n\n## 3. Invariantes gramaticales\n- Mínimo 2 cláusulas en subjuntivo (*de ahí que + subj.*, *es imprescindible que + subj.*)\n- Contraste correcto de *por* vs *para* y *ser* vs *estar*\n- Tildes diacríticas y concordancia de género/número\n\n## 4. Exclusiones\n- No mezclar registro coloquial (*tú*) dentro de cartas formales (*usted*).\n",
                },
                {
                    "path": "ensayo.md",
                    "content": "# Artículo de opinión / Ensayo B2\n\n## Introducción\n<!-- Planteamiento del problema -->\n\n## Argumentación y concesión\n<!-- Si bien ..., cabe destacar que ... -->\n\n## Conclusión\n<!-- En definitiva, ... -->\n",
                },
                {
                    "path": "carta_formal.md",
                    "content": "# Carta formal (modelo DELE B2)\n\nEstimado/a Sr./Sra.:\n\nMe dirijo a usted con el fin de ...\n\n<!-- Desarrollo en 2 párrafos con conectores formales -->\n\nA la espera de su pronta respuesta, le saluda atentamente,\n\n[Nombre]\n",
                },
                {
                    "path": "conectores_subjuntivo.md",
                    "content": "# Revisión rápida: Conectores, Subjuntivo y Tildes\n\n- [ ] `de ahí que` / `para que` / `antes de que` -> **subjuntivo**?\n- [ ] `si bien` / `puesto que` / `dado que` -> **indicativo**?\n- [ ] Concordancia en `se` pasiva refleja (*Se venden pisos*)?\n- [ ] Tildes en pretéritos (`hablé`, `estudió`), esdrújulas (`análisis`) e interrogativos?\n",
                },
            ],
        }
    ],
    "communication-business": [
        {
            "id": "cb-pyramid-memo",
            "title": "Executive Pyramid Memo & Stakeholder Alignment",
            "runner": "markdown",
            "brief": "Draft a SCQA Executive Brief, Stakeholder Objection Matrix, and Clarity Checklist using Communication & Business frameworks.",
            "skeleton": [
                {
                    "path": "spec.md",
                    "content": "# Communication Brief Spec\n\n## 1. Audience & Purpose\n- Primary decision-maker(s) and concrete decision needed:\n\n## 2. Structure Contract (Pyramid / SCQA)\n- Situation -> Complication -> Question -> Answer (lead with recommendation).\n\n## 3. Invariants & Risk Checks\n- Every claim backed by 1 verifiable metric or source; address top stakeholder objection explicitly.\n\n## 4. Non-Goals\n- Skip technical implementation appendix.\n",
                },
                {
                    "path": "executive_brief.md",
                    "content": "# Executive Memo (Draft)\n\n## Recommendation (Answer First)\n\n## Context (Situation & Complication)\n\n## Supporting Pillars & Evidence\n\n## Risks & Next Steps\n",
                },
                {
                    "path": "stakeholder_map.md",
                    "content": "# Stakeholder & 4-Ears Alignment\n\n| Stakeholder | Core Priority | Likely Objection | Empathetic Reframe |\n|---|---|---|---|\n| Finance | Cost / ROI | | |\n| Operations | Reliability | | |\n",
                },
                {
                    "path": "revision_notes.md",
                    "content": "# Clarity & Conciseness Checklist\n\n- [ ] Recommendation appears in the first 3 sentences?\n- [ ] Passive voice replaced by clear actor + action?\n",
                },
            ],
        }
    ],
    "interdisciplinary-knowledge": [
        {
            "id": "ik-synthesis-memo",
            "title": "Cross-Domain Thesis & Evidence Synthesis",
            "runner": "markdown",
            "brief": "Compare two disciplinary perspectives using Toulmin claims, evidence quality, and counterarguments.",
            "skeleton": [
                {
                    "path": "spec.md",
                    "content": "# Synthesis Spec\n\n## 1. Research Question & Scope\n- Answerable cross-disciplinary question:\n\n## 2. Claims, Evidence & Lenses (Toulmin)\n- Claim + Verified Evidence + Warrant + Strongest Counterargument.\n\n## 3. Invariants (Epistemic Discipline)\n- Distinguish correlation from causation; never extrapolate beyond cited data.\n\n## 4. Non-Goals\n- Literature review outside the two named disciplines.\n",
                },
                {
                    "path": "synthesis_memo.md",
                    "content": "# Cross-Domain Synthesis (Draft)\n\n## Thesis Statement\n\n## Disciplinary Lens A vs. Lens B\n\n## Strongest Counterargument & Rebuttal\n\n## Qualified Conclusion\n",
                },
                {
                    "path": "source_matrix.md",
                    "content": "# Evidence & Method Matrix\n\n| Source / Study | Method | Key Finding | Key Limitation |\n|---|---|---|---|\n| | | | |\n",
                },
            ],
        }
    ],
    "research-methods": [
        {
            "id": "rm-study-protocol-lab",
            "title": "Experimental Study Protocol & Confounder Audit Kit",
            "runner": "python-tests",
            "brief": "Operationalize variables, specify randomization and blinding controls, and run automated confounder/attrition checks.",
            "skeleton": [
                {
                    "path": "spec.md",
                    "content": "# Research Study Protocol Spec\n\n## 1. Testable Question & Variables\n- Independent variable (intervention), dependent outcome, and target population:\n\n## 2. Controls & Confounder Guards\n- Randomization, blinding, inclusion/exclusion rules, and pre-registered stopping criteria.\n",
                },
                {"path": "src/__init__.py", "content": ""},
                {
                    "path": "src/audit.py",
                    "content": 'def retention_rate(enrolled: int, analyzed: int) -> float:\n    """TODO: Validate enrolled > 0 and 0 <= analyzed <= enrolled, then return analyzed / enrolled."""\n    raise NotImplementedError("Implement retention_rate")\n',
                },
                {
                    "path": "tests/test_audit.py",
                    "content": 'import unittest\nfrom src.audit import retention_rate\n\n\nclass AuditTests(unittest.TestCase):\n    def test_retention_rate_basic(self):\n        self.assertAlmostEqual(retention_rate(100, 88), 0.88)\n\n\nif __name__ == "__main__":\n    unittest.main()\n',
                },
            ],
        }
    ],
}

FALLBACK_TEMPLATE = {
    "id": "custom-project",
    "title": "Guided Course Project Workspace",
    "runner": "python-tests",
    "brief": "Align on scope, write spec.md, scaffold files, code & test in the sandbox, then submit for Tutor review.",
    "skeleton": [
        {"path": "spec.md", "content": "# Project Spec\n\n## 1. Objective\n\n## 2. Acceptance Criteria\n"},
        {"path": "src/main.py", "content": '"""Starter entry module."""\n\n\ndef solve(x):\n    raise NotImplementedError("Draft spec.md first, then implement solve.")\n'},
        {"path": "tests/test_main.py", "content": 'import unittest\nfrom src.main import solve\n\n\nclass ProjectTests(unittest.TestCase):\n    def test_placeholder(self):\n        self.assertIsNotNone(solve)\n\n\nif __name__ == "__main__":\n    unittest.main()\n'},
    ],
}


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _db_path() -> Path:
    return study_timer._app_data() / "projects" / "studio.db"


def _conn() -> sqlite3.Connection:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(str(path), check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS studio_projects (
            course_id TEXT NOT NULL,
            project_id TEXT NOT NULL,
            title TEXT NOT NULL,
            runner TEXT NOT NULL DEFAULT 'python-tests',
            stage TEXT NOT NULL DEFAULT 'align',
            attempt_num INTEGER NOT NULL DEFAULT 0,
            last_run_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (course_id, project_id)
        );
        CREATE TABLE IF NOT EXISTS studio_files (
            course_id TEXT NOT NULL,
            project_id TEXT NOT NULL,
            path TEXT NOT NULL,
            content TEXT NOT NULL,
            stub_hash TEXT NOT NULL DEFAULT '',
            is_stub INTEGER NOT NULL DEFAULT 0,
            locked INTEGER NOT NULL DEFAULT 0,
            version INTEGER NOT NULL DEFAULT 1,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (course_id, project_id, path),
            FOREIGN KEY (course_id, project_id) REFERENCES studio_projects(course_id, project_id) ON DELETE CASCADE
        );
        """
    )
    return db


def _templates_for(course_id: str) -> list[dict]:
    built_in = TEMPLATES.get(course_id) or [FALLBACK_TEMPLATE]
    if not SAFE_PROJECT_ID.fullmatch(course_id):
        return built_in
    directory = study_timer._app_data() / "imported-projects"
    try:
        with (directory / f"{course_id}.json").open("rb") as stream:
            cap = 2 * 1024 * 1024
            raw = stream.read(cap + 1)
        document = json.loads(raw) if len(raw) <= cap else None
    except (OSError, ValueError):
        return built_in
    if not isinstance(document, dict) or document.get("course_id") != course_id or document.get("version") != 1:
        return built_in
    briefs = document.get("projects")
    if not isinstance(briefs, list) or len(briefs) > 64:
        return built_in
    seen = {template["id"] for template in built_in}
    imported = []
    for brief in briefs:
        if not isinstance(brief, dict):
            continue
        pid, title, spec = (brief.get(key) for key in ("id", "title", "spec"))
        if (not all(isinstance(field, str) and field.strip() for field in (pid, title, spec))
                or not pid.startswith("roadmap-") or not SAFE_PROJECT_ID.fullmatch(pid)
                or pid in seen or len(title) > 120 or len(spec.encode("utf-8")) > MAX_FILE_BYTES):
            continue
        seen.add(pid)
        imported.append({
            "id": pid, "title": title, "brief": "Project milestones and acceptance criteria in spec.md.",
            "runner": "markdown",
            "skeleton": [
                {"path": "spec.md", "content": spec},
                {"path": "work.md", "content": "# Project evidence\n\n## Work completed\n\n"
                 "## Acceptance checks\n\n## Open questions\n"},
            ],
        })
    return [*built_in, *imported]


def _valid_path(path: str) -> str:
    if not isinstance(path, str):
        raise ValueError("File path must be text")
    clean = path.strip().lstrip("/")
    if not clean or ".." in clean.split("/") or not SAFE_REL_PATH.fullmatch(clean):
        raise ValueError(f"Invalid relative file path: {path!r}")
    return clean


def _valid_project_id(pid: str) -> str:
    if not isinstance(pid, str) or not SAFE_PROJECT_ID.fullmatch(pid.strip()):
        raise ValueError("Invalid project_id")
    return pid.strip()


def _serialize_project(db: sqlite3.Connection, course_id: str, row: sqlite3.Row) -> dict:
    pid = row["project_id"]
    files = db.execute(
        "SELECT path, content, is_stub, locked, version, updated_at FROM studio_files WHERE course_id=? AND project_id=? ORDER BY path",
        (course_id, pid),
    ).fetchall()
    try:
        last_run = json.loads(row["last_run_json"] or "{}")
    except ValueError:
        last_run = {}
    return {
        "course_id": course_id,
        "project_id": pid,
        "title": row["title"],
        "runner": row["runner"],
        "stage": row["stage"],
        "attempt_num": int(row["attempt_num"] or 0),
        "last_run": last_run if isinstance(last_run, dict) else {},
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "files": [
            {
                "path": f["path"],
                "content": f["content"],
                "is_stub": bool(f["is_stub"]),
                "locked": bool(f["locked"]),
                "version": int(f["version"] or 1),
                "updated_at": f["updated_at"],
            }
            for f in files
        ],
    }


def _seed_template(db: sqlite3.Connection, course_id: str, tmpl: dict) -> str:
    pid = tmpl["id"]
    now = _now()
    db.execute(
        """INSERT OR IGNORE INTO studio_projects
           (course_id, project_id, title, runner, stage, attempt_num, last_run_json, created_at, updated_at)
           VALUES (?, ?, ?, ?, 'align', 0, '{}', ?, ?)""",
        (course_id, pid, tmpl["title"], tmpl.get("runner", "python-tests"), now, now),
    )
    existing = db.execute(
        "SELECT COUNT(*) AS n FROM studio_files WHERE course_id=? AND project_id=?", (course_id, pid)
    ).fetchone()["n"]
    if existing == 0:
        for item in tmpl.get("skeleton", []):
            p = _valid_path(item["path"])
            c = str(item.get("content") or "")
            db.execute(
                """INSERT INTO studio_files
                   (course_id, project_id, path, content, stub_hash, is_stub, locked, version, updated_at)
                   VALUES (?, ?, ?, ?, ?, 1, 0, 1, ?)""",
                (course_id, pid, p, c, _sha(c), now),
            )
    return pid


def workspace(course_id: str, project_id: str | None = None) -> dict:
    with _DB_LOCK:
        db = _conn()
        try:
            tmpls = _templates_for(course_id)
            rows = db.execute(
                "SELECT * FROM studio_projects WHERE course_id=? ORDER BY updated_at DESC, created_at DESC",
                (course_id,),
            ).fetchall()
            if not rows:
                _seed_template(db, course_id, tmpls[0])
                db.commit()
                rows = db.execute(
                    "SELECT * FROM studio_projects WHERE course_id=? ORDER BY updated_at DESC", (course_id,)
                ).fetchall()
            target = None
            if project_id:
                pid = _valid_project_id(project_id)
                target = next((r for r in rows if r["project_id"] == pid), None)
                if target is None:
                    tmpl = next((t for t in tmpls if t["id"] == pid), None)
                    if tmpl:
                        _seed_template(db, course_id, tmpl)
                        db.commit()
                        rows = db.execute(
                            "SELECT * FROM studio_projects WHERE course_id=? ORDER BY updated_at DESC", (course_id,)
                        ).fetchall()
                        target = next((r for r in rows if r["project_id"] == pid), rows[0])
            if target is None:
                target = rows[0]
            return {
                "course_id": course_id,
                "project": _serialize_project(db, course_id, target),
                "projects": [
                    {"project_id": r["project_id"], "title": r["title"], "stage": r["stage"], "runner": r["runner"]}
                    for r in rows
                ],
                "templates": [
                    {"id": t["id"], "title": t["title"], "brief": t["brief"], "runner": t.get("runner", "python-tests")}
                    for t in tmpls
                ],
            }
        finally:
            db.close()


def apply_skeleton(course_id: str, project_id: str, files: list[dict], *, title: str | None = None, runner: str | None = None) -> dict:
    if not isinstance(files, list) or not files or len(files) > MAX_FILES:
        raise ValueError(f"Skeleton needs 1..{MAX_FILES} files")
    with _DB_LOCK:
        db = _conn()
        try:
            pid = _valid_project_id(project_id)
            now = _now()
            row = db.execute("SELECT * FROM studio_projects WHERE course_id=? AND project_id=?", (course_id, pid)).fetchone()
            if row is None:
                chosen_runner = runner if runner in ("python-tests", "sql-suite") else ("sql-suite" if course_id == "sql-databases" else "python-tests")
                db.execute(
                    "INSERT INTO studio_projects(course_id, project_id, title, runner, stage, attempt_num, last_run_json, created_at, updated_at) VALUES(?,?,?,?,'skeleton',0,'{}',?,?)",
                    (course_id, pid, (title or pid)[:120], chosen_runner, now, now),
                )
            else:
                next_stage = "skeleton" if row["stage"] in ("align", "spec") else row["stage"]
                db.execute(
                    "UPDATE studio_projects SET title=COALESCE(?, title), stage=?, updated_at=? WHERE course_id=? AND project_id=?",
                    (title[:120] if title else None, next_stage, now, course_id, pid),
                )
            for item in files:
                if not isinstance(item, dict):
                    raise ValueError("Each skeleton file must be an object")
                path = _valid_path(item.get("path"))
                content = str(item.get("content") or "")
                if len(content.encode("utf-8")) > MAX_FILE_BYTES:
                    raise ValueError(f"File too large: {path}")
                existing = db.execute(
                    "SELECT is_stub, version FROM studio_files WHERE course_id=? AND project_id=? AND path=?",
                    (course_id, pid, path),
                ).fetchone()
                # Never clobber a learner-modified file unless it is still an untouched stub
                if existing is not None and not existing["is_stub"]:
                    continue
                db.execute(
                    """INSERT INTO studio_files(course_id, project_id, path, content, stub_hash, is_stub, locked, version, updated_at)
                       VALUES (?, ?, ?, ?, ?, 1, 0, ?, ?)
                       ON CONFLICT(course_id, project_id, path)
                       DO UPDATE SET content=excluded.content, stub_hash=excluded.stub_hash, is_stub=1, version=studio_files.version+1, updated_at=excluded.updated_at""",
                    (course_id, pid, path, content, _sha(content), (int(existing["version"]) + 1) if existing else 1, now),
                )
            db.commit()
            return workspace(course_id, pid)
        finally:
            db.close()


def save_file(course_id: str, project_id: str, path: str, content: str) -> dict:
    clean_path = _valid_path(path)
    if not isinstance(content, str):
        raise ValueError("File content must be text")
    if len(content.encode("utf-8")) > MAX_FILE_BYTES:
        raise ValueError("File exceeds 64 KB workspace limit")
    with _DB_LOCK:
        db = _conn()
        try:
            pid = _valid_project_id(project_id)
            row = db.execute("SELECT * FROM studio_projects WHERE course_id=? AND project_id=?", (course_id, pid)).fetchone()
            if row is None:
                raise KeyError("Project not found")
            existing = db.execute(
                "SELECT stub_hash, locked, version FROM studio_files WHERE course_id=? AND project_id=? AND path=?",
                (course_id, pid, clean_path),
            ).fetchone()
            if existing is None:
                cnt = db.execute(
                    "SELECT COUNT(*) AS n FROM studio_files WHERE course_id=? AND project_id=?", (course_id, pid)
                ).fetchone()["n"]
                if cnt >= MAX_FILES:
                    raise ValueError(f"Project file limit ({MAX_FILES}) reached")
            elif existing["locked"]:
                raise ValueError(f"{clean_path} is locked")
            now = _now()
            is_stub = 1 if (existing and existing["stub_hash"] and _sha(content) == existing["stub_hash"]) else 0
            ver = (int(existing["version"]) + 1) if existing else 1
            db.execute(
                """INSERT INTO studio_files(course_id, project_id, path, content, stub_hash, is_stub, locked, version, updated_at)
                   VALUES (?, ?, ?, ?, '', ?, 0, ?, ?)
                   ON CONFLICT(course_id, project_id, path)
                   DO UPDATE SET content=excluded.content, is_stub=?, version=studio_files.version+1, updated_at=excluded.updated_at""",
                (course_id, pid, clean_path, content, is_stub, ver, now, is_stub),
            )
            if not is_stub and clean_path != "spec.md" and row["stage"] in ("align", "spec", "skeleton"):
                db.execute("UPDATE studio_projects SET stage='implement', updated_at=? WHERE course_id=? AND project_id=?", (now, course_id, pid))
            else:
                db.execute("UPDATE studio_projects SET updated_at=? WHERE course_id=? AND project_id=?", (now, course_id, pid))
            db.commit()
            return workspace(course_id, pid)
        finally:
            db.close()


def delete_file(course_id: str, project_id: str, path: str) -> dict:
    clean_path = _valid_path(path)
    if clean_path in ("spec.md",):
        raise ValueError("spec.md is required for project architecture")
    with _DB_LOCK:
        db = _conn()
        try:
            pid = _valid_project_id(project_id)
            existing = db.execute(
                "SELECT locked FROM studio_files WHERE course_id=? AND project_id=? AND path=?",
                (course_id, pid, clean_path),
            ).fetchone()
            if existing and existing["locked"]:
                raise ValueError(f"{clean_path} is locked")
            db.execute("DELETE FROM studio_files WHERE course_id=? AND project_id=? AND path=?", (course_id, pid, clean_path))
            db.execute("UPDATE studio_projects SET updated_at=? WHERE course_id=? AND project_id=?", (_now(), course_id, pid))
            db.commit()
            return workspace(course_id, pid)
        finally:
            db.close()


def reset_stub(course_id: str, project_id: str, path: str) -> dict:
    clean_path = _valid_path(path)
    if clean_path in ("spec.md",):
        raise ValueError("spec.md cannot be reset destructively")
    with _DB_LOCK:
        db = _conn()
        try:
            pid = _valid_project_id(project_id)
            row = db.execute("SELECT * FROM studio_projects WHERE course_id=? AND project_id=?", (course_id, pid)).fetchone()
            if row is None:
                raise KeyError("Project not found")
            existing = db.execute(
                "SELECT locked FROM studio_files WHERE course_id=? AND project_id=? AND path=?",
                (course_id, pid, clean_path),
            ).fetchone()
            if existing and existing["locked"]:
                raise ValueError(f"{clean_path} is locked")
            tmpls = _templates_for(course_id)
            match_tmpl = next((t for t in tmpls if t["id"] == pid), tmpls[0])
            stub_entry = next((s for s in match_tmpl.get("skeleton", []) if s.get("path") == clean_path), None)
            if stub_entry is None:
                raise ValueError(f"No starter stub exists for {clean_path}")
            content = str(stub_entry.get("content") or "")
            now = _now()
            db.execute(
                """INSERT INTO studio_files(course_id, project_id, path, content, stub_hash, is_stub, locked, version, updated_at)
                   VALUES (?, ?, ?, ?, ?, 1, 0, 1, ?)
                   ON CONFLICT(course_id, project_id, path)
                   DO UPDATE SET content=excluded.content, stub_hash=excluded.stub_hash, is_stub=1, version=studio_files.version+1, updated_at=excluded.updated_at""",
                (course_id, pid, clean_path, content, _sha(content), now),
            )
            db.execute("UPDATE studio_projects SET updated_at=? WHERE course_id=? AND project_id=?", (now, course_id, pid))
            db.commit()
            return workspace(course_id, pid)
        finally:
            db.close()


def set_stage(course_id: str, project_id: str, stage: str) -> dict:
    if stage not in STAGES:
        raise ValueError(f"Unsupported stage: {stage!r}")
    with _DB_LOCK:
        db = _conn()
        try:
            pid = _valid_project_id(project_id)
            if stage in ("skeleton", "implement", "review"):
                spec = db.execute(
                    "SELECT content FROM studio_files WHERE course_id=? AND project_id=? AND path='spec.md'", (course_id, pid)
                ).fetchone()
                if not spec or len((spec["content"] or "").strip()) < 20:
                    raise ValueError("Write a brief spec.md (>= 20 chars) before moving to code & skeleton stages.")
            db.execute("UPDATE studio_projects SET stage=?, updated_at=? WHERE course_id=? AND project_id=?", (stage, _now(), course_id, pid))
            db.commit()
            return workspace(course_id, pid)
        finally:
            db.close()


def record_run(course_id: str, project_id: str, run_summary: dict) -> dict:
    if not isinstance(run_summary, dict):
        raise ValueError("run_summary must be an object")
    clean = {
        "ok": bool(run_summary.get("ok")),
        "passed": int(run_summary.get("passed") or 0),
        "failed": int(run_summary.get("failed") or 0),
        "errors": int(run_summary.get("errors") or 0),
        "total": int(run_summary.get("total") or 0),
        "excerpt": str(run_summary.get("excerpt") or "")[:MAX_RUN_SUMMARY],
        "recorded_at": _now(),
    }
    with _DB_LOCK:
        db = _conn()
        try:
            pid = _valid_project_id(project_id)
            db.execute(
                "UPDATE studio_projects SET last_run_json=?, updated_at=? WHERE course_id=? AND project_id=?",
                (json.dumps(clean, ensure_ascii=False), _now(), course_id, pid),
            )
            db.commit()
            return workspace(course_id, pid)
        finally:
            db.close()


def prepare_review(course_id: str, project_id: str) -> dict:
    with _DB_LOCK:
        db = _conn()
        try:
            pid = _valid_project_id(project_id)
            row = db.execute("SELECT * FROM studio_projects WHERE course_id=? AND project_id=?", (course_id, pid)).fetchone()
            if row is None:
                raise KeyError("Project not found")
            files = db.execute(
                "SELECT path, content, is_stub FROM studio_files WHERE course_id=? AND project_id=? ORDER BY path",
                (course_id, pid),
            ).fetchall()
            edited = [f for f in files if not f["is_stub"] or f["path"] == "spec.md"]
            if not any(f["path"] != "spec.md" and not f["is_stub"] for f in files):
                raise ValueError("Edit at least one implementation or test file manually before submitting to Tutor for review.")
            next_attempt = int(row["attempt_num"] or 0) + 1
            now = _now()
            db.execute(
                "UPDATE studio_projects SET stage='review', attempt_num=?, updated_at=? WHERE course_id=? AND project_id=?",
                (next_attempt, now, course_id, pid),
            )
            db.commit()
            data = workspace(course_id, pid)
            run_info = data["project"].get("last_run") or {}
            file_blocks = "\n\n".join(
                f"### {f['path']}\n```text\n{f['content'][:3000]}\n```"
                for f in edited[:6]
            )
            run_line = (
                f"Sandbox run: passed={run_info.get('passed', 0)}, failed={run_info.get('failed', 0)}, errors={run_info.get('errors', 0)}\n{run_info.get('excerpt', '')[:800]}"
                if run_info else "Sandbox run: not run yet"
            )
            prompt = (
                f"[Project Studio Review — Attempt #{next_attempt}: {row['title']}]\n"
                "Evaluate my spec and implementation below as a senior engineer mentor:\n"
                "1) Check alignment against spec.md and edge cases.\n"
                "2) Identify the single highest-impact bug, missing invariant, or architectural flaw (do NOT rewrite all my code for me).\n"
                "3) Ask me ONE developer defense question I should answer or fix next.\n\n"
                f"{run_line}\n\n{file_blocks}"
            )
            return {**data, "tutor_prompt": prompt}
        finally:
            db.close()


def dispatch(course_id: str, method: str, payload: dict | None, params: dict) -> dict:
    if method == "GET":
        pid = params.get("project_id")
        return workspace(course_id, pid)
    if method != "POST":
        raise KeyError("Unknown project-studio method")
    if not isinstance(payload, dict):
        raise ValueError("Expected JSON body")
    action = str(payload.get("action") or "").strip()
    pid = str(payload.get("project_id") or "").strip()
    if action == "select":
        if pid:
            return workspace(course_id, pid)
        title = str(payload.get("title") or "Custom Project").strip()
        slug = re.sub(r"[^a-z0-9-]+", "-", title.lower()).strip("-")[:40] or "custom-project"
        tmpl = _templates_for(course_id)[0]
        return apply_skeleton(course_id, slug, tmpl["skeleton"], title=title, runner=tmpl.get("runner"))
    if not pid:
        pid = workspace(course_id)["project"]["project_id"]
    if action == "stage":
        return set_stage(course_id, pid, str(payload.get("stage") or ""))
    if action == "apply-skeleton":
        return apply_skeleton(course_id, pid, payload.get("files") or [], title=payload.get("title"), runner=payload.get("runner"))
    if action == "save-file":
        return save_file(course_id, pid, payload.get("path"), payload.get("content"))
    if action == "delete-file":
        return delete_file(course_id, pid, payload.get("path"))
    if action == "reset-stub":
        return reset_stub(course_id, pid, payload.get("path"))
    if action == "record-run":
        return record_run(course_id, pid, payload.get("run_summary") or {})
    if action == "prepare-review":
        return prepare_review(course_id, pid)
    raise ValueError(f"Unsupported project-studio action: {action!r}")
