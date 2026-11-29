#!/usr/bin/env python3
"""Build the researched German A1-B2 and Python-to-ML/AI course contracts."""
from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "input"
STAMP = "2026-08-26T00:00:00+02:00"


def source(source_id: str, title: str, owner: str, url: str, authority: str,
           claim: str, used_in: list[str], *, published: str | None = None,
           evidence: str = "direct") -> dict:
    return {
        "id": source_id,
        "title": title,
        "owner": owner,
        "url": url,
        "authority": authority,
        "published_or_updated": published,
        "accessed_at": STAMP,
        "rights_note": "Link and paraphrase only; consult the publisher for reuse rights.",
        "claims": [{
            "summary": claim,
            "evidence": evidence,
            "used_in": used_in,
        }],
    }


GERMAN_SOURCES = [
    source("DE-CEFR-2020", "CEFR Companion Volume", "Council of Europe",
           "https://rm.coe.int/common-european-framework-of-reference-for-languages-learning-teaching/16809ea0d4",
           "standard", "Defines A1-B2 outcomes across reception, production, interaction, mediation, plurilingual competence, online interaction, and phonological control.",
           ["program-roadmap", "all-level-gates"], published="2020"),
    source("DE-CEFR-LEVELS", "Official CEFR level descriptions", "Council of Europe",
           "https://www.coe.int/en/web/common-european-framework-reference-languages/level-descriptions",
           "standard", "Provides the global A1, A2, B1, and B2 proficiency descriptors.",
           ["program-roadmap"]),
    source("DE-GOETHE-A1", "Goethe-Zertifikat A1 exam training", "Goethe-Institut",
           "https://www.goethe.de/en/spr/prf/ueb/pa1.html", "official-assessment",
           "Provides official A1 listening, reading, writing, and speaking practice, audio, keys, and an adult vocabulary list.",
           ["A1", "A1-capstone"]),
    source("DE-GOETHE-A2", "Goethe-Zertifikat A2 exam training", "Goethe-Institut",
           "https://www.goethe.de/en/spr/prf/ueb/pa2.html", "official-assessment",
           "Provides official A2 four-skill practice, audio, keys, and vocabulary list.",
           ["A2", "A2-capstone"]),
    source("DE-GOETHE-B1", "Goethe-Zertifikat B1 exam training", "Goethe-Institut",
           "https://www.goethe.de/en/spr/prf/ueb/pb1.html", "official-assessment",
           "Provides official modular B1 practice for listening, reading, writing, and speaking.",
           ["B1", "B1-capstone"]),
    source("DE-GOETHE-B2", "Goethe-Zertifikat B2 exam training", "Goethe-Institut",
           "https://www.goethe.de/en/spr/prf/ueb/pb2.html", "official-assessment",
           "Provides official modular B2 practice for listening, reading, writing, and speaking; no comparable official numerical B2 vocabulary list is published there.",
           ["B2", "B2-capstone"]),
    source("DE-GOETHE-A1-WORDS", "Goethe A1 vocabulary list", "Goethe-Institut",
           "https://www.goethe.de/pro/relaunch/prf/de/A1_SD1_Wortliste_02.pdf", "official-assessment",
           "Supplies the official A1 lexical inventory and communicative domains.", ["A1"]),
    source("DE-GOETHE-A2-WORDS", "Goethe A2 vocabulary list", "Goethe-Institut",
           "https://www.goethe.de/pro/relaunch/prf/de/Goethe-Zertifikat_A2_Wortliste.pdf", "official-assessment",
           "Supplies the official cumulative A2 lexical inventory and domains.", ["A2"]),
    source("DE-GOETHE-B1-WORDS", "Goethe B1 vocabulary list", "Goethe-Institut",
           "https://www.goethe.de/pro/relaunch/prf/de/Goethe-Zertifikat_B1_Wortliste.pdf", "official-assessment",
           "Supplies the official cumulative B1 lexical inventory across private, public, work, school, and training contexts.", ["B1"]),
    source("DE-BAMF-RC", "Framework Curriculum for Integration Courses", "BAMF",
           "https://www.bamf.de/SharedDocs/Anlagen/DE/Integration/Integrationskurse/Kurstraeger/KonzepteLeitfaeden/rahmencurriculum-integrationskurs.pdf?__blob=publicationFile&v=8",
           "government", "Provides action fields for practical life in German-speaking contexts, including authorities, work, health, mobility, media, housing, and learning management.",
           ["themes", "projects"]),
    source("DE-BAMF-ORIENTATION", "Orientation Course curriculum", "BAMF",
           "https://www.bamf.de/SharedDocs/Anlagen/DE/Integration/Integrationskurse/Kurstraeger/KonzepteLeitfaeden/curriculum-orientierungskurs-pdf.html",
           "government", "Provides civic themes covering democracy, history and responsibility, and people and society.", ["B1", "B2", "culture"]),
    source("DE-GOETHE-PRACTICE", "Deutsch fuer dich", "Goethe-Institut",
           "https://www.goethe.de/prj/dfd/en/home.cfm", "official-documentation",
           "Provides official A1-C2 grammar, vocabulary, reading, and listening practice.", ["practice-resources"]),
    source("DE-GOETHE-LIFE", "Mein Weg nach Deutschland", "Goethe-Institut",
           "https://www.goethe.de/prj/mwd/en/deu.html", "official-documentation",
           "Provides practical A1-B2 life and workplace learning resources.", ["projects", "culture"]),
    source("DE-DW-NICOS", "Nicos Weg", "Deutsche Welle",
           "https://www.dw.com/nico", "official-documentation",
           "Provides A1-B1 audiovisual lessons, transcripts, vocabulary, grammar, and culture resources.", ["A1", "A2", "B1", "listening"]),
    source("DE-DW-TOP", "Top-Thema", "Deutsche Welle",
           "https://www.dw.com/topthema", "official-documentation",
           "Provides adapted current-affairs input suitable for B1 progression.", ["B1", "listening"]),
    source("DE-DW-VIDEO", "Video-Thema", "Deutsche Welle",
           "https://www.dw.com/videothema", "official-documentation",
           "Provides audiovisual current-affairs input suitable for B2 progression.", ["B2", "listening"]),
    source("DE-ORTHOGRAPHY-2024", "Official German orthography rules 2024", "Council for German Orthography",
           "https://www.rechtschreibrat.com/DOX/RfdR_Amtliches-Regelwerk_2024.pdf", "standard",
           "Provides the normative orthography reference used for writing and editing.", ["writing", "B1", "B2"], published="2024"),
    source("DE-SPACING", "Spacing effects in second-language learning", "Language Learning",
           "https://doi.org/10.1111/lang.12479", "primary-research",
           "A meta-analysis supports distributed rather than massed L2 practice and delayed review.", ["study-system"], published="2022"),
    source("DE-RETRIEVAL", "Repeated retrieval and foreign-language vocabulary", "Science",
           "https://doi.org/10.1126/science.1152408", "primary-research",
           "Repeated retrieval supports delayed retention of foreign-language vocabulary.", ["study-system"], published="2008"),
    source("DE-FEEDBACK", "Oral corrective feedback meta-analysis", "Studies in Second Language Acquisition",
           "https://doi.org/10.1017/S0272263109990520", "primary-research",
           "Prompting self-repair can produce durable learning effects and informs the feedback sequence.", ["ai-tutor-policy", "speaking"], published="2010"),
]


PYTHON_SOURCES = [
    source("PY-TUTORIAL", "The Python Tutorial", "Python Software Foundation",
           "https://docs.python.org/3/tutorial/index.html", "official-documentation",
           "Primary structural reference for Python syntax, data structures, control flow, functions, modules, errors, classes, and environments.",
           ["foundations", "software-engineering"]),
    source("PY-DATAMODEL", "Python Data Model", "Python Software Foundation",
           "https://docs.python.org/3/reference/datamodel.html", "official-documentation",
           "Defines objects, identity, mutability, attributes, classes, iteration, and special methods.", ["data-structures", "oop"]),
    source("PY-PEP8", "PEP 8", "Python Software Foundation",
           "https://peps.python.org/pep-0008/", "standard",
           "Defines the standard Python style guidance while emphasizing project consistency and justified exceptions.", ["code-quality"]),
    source("PY-TYPING", "Python typing specification", "Python typing community",
           "https://typing.python.org/en/latest/spec/", "standard",
           "Defines Python's static typing model and clarifies that annotations are not runtime validation.", ["typing"]),
    source("PY-PACKAGING", "Python Packaging User Guide", "Python Packaging Authority",
           "https://packaging.python.org/en/latest/", "official-documentation",
           "Defines modern environment, dependency, pyproject, build, wheel, source-distribution, and installation workflows.", ["packaging", "reproducibility"]),
    source("PY-PYTEST", "pytest documentation", "pytest project",
           "https://docs.pytest.org/en/stable/", "official-documentation",
           "Defines behavior-focused assertions, fixtures, parametrization, test isolation, and packaging test practices.", ["testing"]),
    source("PY-GIT", "Git documentation", "Git project",
           "https://git-scm.com/docs/gittutorial", "official-documentation",
           "Defines working tree, index, commits, branches, diffs, merges, and recovery fundamentals.", ["version-control"]),
    source("PY-JUPYTER", "Project Jupyter documentation", "Project Jupyter",
           "https://docs.jupyter.org/en/latest/", "official-documentation",
           "Defines notebooks as interactive documents combining code, prose, data, and visualization; reproducibility still requires restart-and-run-all.", ["notebooks"]),
    source("PY-NUMPY", "NumPy user guide", "NumPy project",
           "https://numpy.org/doc/stable/user/index.html", "official-documentation",
           "Defines arrays, shapes, dtypes, indexing, broadcasting, copies/views, vectorization, random generation, and numerical workflows.", ["numpy"]),
    source("PY-PANDAS", "pandas user guide", "pandas project",
           "https://pandas.pydata.org/docs/user_guide/index.html", "official-documentation",
           "Defines Series/DataFrame operations, dtypes, missing data, grouping, joins, reshaping, time data, and input/output.", ["pandas"]),
    source("PY-MATPLOTLIB", "Matplotlib quick start", "Matplotlib project",
           "https://matplotlib.org/stable/users/explain/quick_start.html", "official-documentation",
           "Defines the Figure/Axes object model and fundamental plotting workflow.", ["visualization"]),
    source("PY-SCIPY", "SciPy user guide", "SciPy project",
           "https://docs.scipy.org/doc/scipy/tutorial/index.html", "official-documentation",
           "Defines scientific algorithms built on NumPy, including statistics, optimization, and sparse computation.", ["statistics", "scientific-python"]),
    source("PY-SQLITE", "Python sqlite3 documentation", "Python Software Foundation",
           "https://docs.python.org/3/library/sqlite3.html", "official-documentation",
           "Defines local relational persistence, transactions, cursors, and parameterized queries.", ["sql", "data-engineering"]),
    source("PY-SKLEARN", "scikit-learn user guide", "scikit-learn project",
           "https://scikit-learn.org/stable/user_guide.html", "official-documentation",
           "Defines estimators, transformers, pipelines, model selection, metrics, calibration, inspection, and persistence.", ["machine-learning"]),
    source("PY-SKLEARN-PITFALLS", "scikit-learn common pitfalls", "scikit-learn project",
           "https://scikit-learn.org/stable/common_pitfalls.html", "official-documentation",
           "Explains inconsistent preprocessing and data leakage and recommends split-first pipelines.", ["machine-learning", "anti-leakage"]),
    source("PY-PYTORCH", "PyTorch Learn the Basics", "PyTorch project",
           "https://docs.pytorch.org/tutorials/beginner/basics/intro.html", "official-documentation",
           "Defines tensors, datasets/loaders, modules, autograd, optimization, and model persistence in a complete workflow.", ["deep-learning"]),
    source("PY-PYTORCH-REPRO", "PyTorch reproducibility notes", "PyTorch project",
           "https://docs.pytorch.org/docs/stable/notes/randomness.html", "official-documentation",
           "Warns that exact reproducibility is not guaranteed across releases, platforms, or devices and motivates environment-scoped claims.", ["deep-learning", "reproducibility"]),
    source("PY-FASTAPI", "FastAPI tutorial", "FastAPI project",
           "https://fastapi.tiangolo.com/tutorial/", "official-documentation",
           "Provides an optional typed API implementation for validated request/response contracts and testing.", ["deployment"]),
    source("PY-NIST-AI", "AI Risk Management Framework", "NIST",
           "https://www.nist.gov/itl/ai-risk-management-framework", "government",
           "Provides Govern, Map, Measure, and Manage functions for responsible AI risk work.", ["responsible-ai", "release-gate"]),
    source("PY-NIST-SSDF", "Secure Software Development Framework", "NIST",
           "https://csrc.nist.gov/Projects/ssdf", "government",
           "Provides secure-development practices for requirements, provenance, review, testing, and vulnerability response.", ["secure-development"]),
    source("PY-OWASP", "OWASP Top 10:2025", "OWASP Foundation",
           "https://owasp.org/Top10/2025/", "standard",
           "Provides common application-risk categories used to drive concrete tests and controls.", ["secure-development", "ai-coding"]),
    source("PY-OPENSSF", "Concise guide for evaluating open-source software", "OpenSSF",
           "https://best.openssf.org/Concise-Guide-for-Evaluating-Open-Source-Software.html", "standard",
           "Requires checking whether a dependency is necessary, authentic, maintained, secure, suitable, and current.", ["dependencies", "ai-coding"]),
    source("PY-AI-NOVICES", "How novices use LLM code generators", "arXiv preprint",
           "https://arxiv.org/abs/2309.14049", "primary-research",
           "Documents step-by-step, hybrid, manual, and one-shot AI coding patterns and signs of over-reliance.", ["ai-coding-policy"], published="2023"),
    source("PY-AI-LEARNING", "Effect of AI code generators on novice learning", "CHI 2023",
           "https://terpconnect.umd.edu/~weintrop/papers/Kazemitabaar_et_al_CHI_2023.pdf", "primary-research",
           "Shows potential performance and frustration benefits while motivating independent knowledge checks and cautious transfer claims.", ["ai-coding-policy"], published="2023"),
]


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def research_manifest(slug: str, sources: list[dict]) -> dict:
    return {
        "schema_version": "1.0",
        "course_slug": slug,
        "research_policy": {
            "authority_order": ["standard", "government", "official-assessment", "official-documentation", "primary-research", "reviewed-secondary"],
            "inference_rule": "Official sources determine external requirements. Pedagogical sequencing, workload, and internal gates are labelled as curriculum decisions.",
            "refresh_rule": "Re-check versioned documentation, exam pages, security standards, and library guidance before a major rebuild.",
        },
        "sources": sources,
        "conflicts": [],
        "updated_at": STAMP,
    }


def write_research_markdown(path: Path, title: str, sources: list[dict], principles: list[str]) -> None:
    lines = [f"# {title}", "", "## Source policy", ""]
    lines.extend(f"- {item}" for item in principles)
    lines.extend(["", "## Authoritative sources", ""])
    for item in sources:
        lines.extend([
            f"### {item['id']} - {item['title']}",
            "",
            f"- Owner: {item['owner']}",
            f"- Authority: {item['authority']}",
            f"- URL: {item['url']}",
            f"- Curriculum use: {item['claims'][0]['summary']}",
            "",
        ])
    path.write_text("\n".join(lines), encoding="utf-8")


def gate(title: str, independent: list[str], explain: list[str], *, debug: list[str] | None = None) -> dict:
    return {
        "pass_rule": f"Advance only when the learner completes the {title} evidence without a generated solution and can explain the result.",
        "independent_tasks": independent,
        "explain": explain,
        "debug": debug or [],
        "retention": ["Repeat a changed-context version after at least seven days without reviewing the original solution."],
    }


def project(title: str, brief: str, deliverables: list[str], checks: list[str],
            knowledge: list[str], *, ai_policy: str, anti: list[str] | None = None,
            stretch: list[str] | None = None) -> dict:
    return {
        "title": title,
        "brief": brief,
        "deliverables": deliverables,
        "acceptance_criteria": checks,
        "knowledge_checks": knowledge,
        "anti_shortcut_checks": anti or [],
        "ai_policy": ai_policy,
        "stretch_goals": stretch or [],
    }


def make_course_project(path: Path, title: str, code: str, course_type: str, source_note: str) -> None:
    path.write_text(
        f"# {title}\n\n"
        f"- Course Code: {code}\n"
        f"- Course Type: {course_type}\n"
        f"- Assessment: evidence-gated portfolio and cumulative mastery checks\n"
        f"- Source policy: {source_note}\n\n"
        "The validated study_package.json is the canonical teaching and artifact contract. "
        "The research_sources.json file distinguishes direct authority from pedagogical inference.\n",
        encoding="utf-8",
    )


def language_capstone(level: str, unit_no: int, title: str, brief: str,
                      independent: list[str], source_ids: str) -> dict:
    section_no = f"{unit_no}.1"
    return {
        "number": str(unit_no),
        "title": f"{level} Capstone and External Calibration",
        "tutor_prompt": f"Coach the learner through the {level} capstone one turn at a time. Require an attempt before correction and keep official Goethe simulation tasks unseen until the scored attempt.",
        "objectives": independent,
        "sections": [{
            "number": section_no,
            "title": title,
            "summary": brief + " The project combines reception, production, interaction, and mediation. External Goethe material calibrates the four traditional skills, while the portfolio captures competencies that a single exam set cannot fully sample.",
            "cando": independent,
            "intuition": "A level is a profile of independent communicative actions, not a checklist of grammar chapters or a vocabulary total.",
            "why_it_matters": "A polished practice dialogue can hide fragile comprehension and retrieval. The capstone changes details, audience, and purpose so the learner must transfer what was learned.",
            "projects": [project(
                f"{level} integrated performance",
                brief,
                ["Listening or reading evidence", "Independent writing", "Recorded speaking and live interaction", "Mediation artifact", "Error-log reflection"],
                ["Task purpose is achieved", "Language is intelligible at the target level", "Support used is recorded", "A changed-context retry succeeds"],
                ["Explain three language choices", "Identify and repair one recurring error", "Describe what the official test does and does not measure"],
                ai_policy="AI may administer practice, role-play, and prompt repair. It may not complete the scored performance or act as the sole final assessor.",
                anti=["At least one cold task is completed without AI", "Speaking and writing receive human review when available"],
            )],
            "knowledge_gate": gate(
                f"{level} capstone",
                independent,
                ["Explain how the evidence demonstrates target-level reception, production, interaction, and mediation."],
            ),
            "practice_problems": [{
                "problem": "Repeat the capstone with a new place, audience, constraint, and source text.",
                "hint": "Preserve the communicative goal while changing the details.",
                "answer": "Success is determined by the target-level rubric and independent completion, not by matching one script.",
                "difficulty": "hard",
            }],
            "recall_questions": [
                {"question": f"What independent evidence is required before claiming {level}?", "answer": "Balanced evidence across reception, production, interaction, mediation, delayed retrieval, and external calibration.", "type": "explain"},
                {"question": "Why is an official model test not the entire curriculum?", "answer": "It samples an examination construct; broader CEFR mediation, online interaction, extensive input, and transfer require additional evidence.", "type": "explain"},
            ],
            "source_refs": [{"file": "AUTHORITATIVE_RESEARCH.md", "location": source_ids, "role": "primary"}],
        }],
        "unit_self_test": [{
            "question": f"Can the learner complete a changed {level} task without a script or generated answer?",
            "answer": "Yes only when the rubric is met with target-level support and the learner can explain and repair the language used.",
            "type": "application",
        }],
    }


def build_german() -> None:
    slug = "german_a1_b2_researched"
    course_dir = INPUT / slug
    sources_dir = course_dir / "sources"
    sources_dir.mkdir(parents=True, exist_ok=True)
    write_json(course_dir / "research_sources.json", research_manifest(slug, GERMAN_SOURCES))
    write_research_markdown(
        course_dir / "AUTHORITATIVE_RESEARCH.md",
        "German A1-B2 Authoritative Research Base",
        GERMAN_SOURCES,
        [
            "CEFR defines outcomes, not a German grammar syllabus; proposed sequencing is pedagogical inference.",
            "Current Goethe materials calibrate listening, reading, writing, and speaking; they do not replace a full acquisition curriculum.",
            "BAMF action fields inform practical themes but are not universal CEFR requirements.",
            "AI is a practice partner and provisional feedback source, not the sole final authority or assessor.",
        ],
    )
    make_course_project(
        course_dir / "COURSE_PROJECT.md",
        "German A1-B2 Comprehensive Learning Program",
        "GER-A1-B2-RESEARCH",
        "language",
        "Council of Europe, Goethe-Institut, BAMF, Deutsche Welle, normative orthography, and peer-reviewed learning research; all pedagogical inference is labelled.",
    )

    intro_unit = {
        "number": "1",
        "title": "Learning System, Placement, and AI Tutor Contract",
        "tutor_prompt": "Diagnose the learner across listening, reading, writing, speaking, interaction, and mediation. Teach one action at a time and require attempts before models.",
        "objectives": [
            "Select an evidence-based starting level rather than guessing from completed chapters.",
            "Use the retrieval-input-interaction-repair lesson loop.",
            "Use AI for practice without mistaking assisted performance for mastery.",
            "Maintain separate evidence for each communicative mode.",
        ],
        "sections": [
            {
                "number": "1.1",
                "title": "Placement and the CEFR evidence profile",
                "summary": "Placement is a profile across reception, production, interaction, mediation, online interaction, and phonological intelligibility. A learner may be stronger in reading than speaking, so the program starts from the weakest prerequisite that blocks the next real-world task rather than assigning one flattering aggregate label.",
                "cando": ["Complete a short four-skill diagnostic", "Identify uneven skills", "Choose a justified entry point"],
                "intuition": "CEFR levels describe what a learner can do under stated conditions. They are not chapter counts.",
                "why_it_matters": "Starting too high creates compensation and memorization; starting too low wastes time and reduces meaningful challenge.",
                "knowledge_gate": gate("placement", ["Complete one unseen task in each traditional skill and one mediation task"], ["Explain the chosen starting level and the weakest blocking prerequisite"]),
                "recall_questions": [{"question": "Why can one aggregate placement score mislead?", "answer": "Language profiles are uneven; different modes may sit at different levels.", "type": "explain"}],
                "source_refs": [{"file": "AUTHORITATIVE_RESEARCH.md", "location": "DE-CEFR-2020; DE-CEFR-LEVELS", "role": "primary"}],
            },
            {
                "number": "1.2",
                "title": "The weekly learning loop and review system",
                "summary": "Each session moves from closed-book retrieval to meaningful input, noticing, pronunciation, purposeful interaction, focused repair, and a new transfer task. Reviews recur after the lesson, then roughly after one, three, seven, fourteen, and thirty days. The schedule is operational guidance, not a guaranteed optimum.",
                "cando": ["Run a complete lesson loop", "Schedule due retrieval", "Record recurring errors and successful transfer"],
                "intuition": "Learning becomes durable when the learner repeatedly reconstructs language and uses it in changed contexts.",
                "why_it_matters": "Rereading and fluent recognition feel easier than independent retrieval but provide weaker evidence of future performance.",
                "knowledge_gate": gate("study system", ["Run a sixty-minute lesson with a cold exit task", "Schedule the next four reviews"], ["Explain the difference between recognition, recall, and transfer"]),
                "recall_questions": [{"question": "What sequence structures a normal session?", "answer": "Retrieval, meaning-focused input, noticing, pronunciation, purposeful use, repair, and exit retrieval.", "type": "recall"}],
                "source_refs": [{"file": "AUTHORITATIVE_RESEARCH.md", "location": "DE-SPACING; DE-RETRIEVAL; DE-FEEDBACK", "role": "primary"}],
            },
            {
                "number": "1.3",
                "title": "AI-supported language learning without false mastery",
                "summary": "AI may generate varied role-plays, quiz old material, explain a verified rule, and prompt self-repair. It must not reveal answers before an attempt, silently rewrite the learner into advanced German, certify pronunciation, invent cultural facts, or serve as the only judge of a consequential level decision.",
                "cando": ["Request one-turn-at-a-time role-play", "Demand source labels", "Separate supported from cold performance"],
                "intuition": "An endlessly patient practice partner is valuable only when the learner still performs the cognitive and communicative work.",
                "why_it_matters": "Smooth generated dialogues and rewrites can conceal weak retrieval, limited listening, and inability to repair spontaneous errors.",
                "knowledge_gate": gate("AI tutor contract", ["Complete one cold task with no AI", "Verify one disputed explanation with an authoritative source"], ["Explain which evidence AI cannot supply reliably"]),
                "recall_questions": [{"question": "What must happen before AI gives a model answer?", "answer": "The learner makes a meaningful attempt unless a worked model was explicitly requested for teaching.", "type": "recall"}],
                "source_refs": [{"file": "AUTHORITATIVE_RESEARCH.md", "location": "DE-CEFR-2020; DE-FEEDBACK", "role": "primary"}],
            },
        ],
        "unit_self_test": [{"question": "Design one study week containing all four skills, mediation, retrieval, and one cold task.", "answer": "A valid plan distributes all modes, includes delayed review, and records supported versus independent evidence separately.", "type": "application"}],
    }

    levels = [
        ("A1", "german_a1", "CEFR_A1_German_Reference.md", "DE-GOETHE-A1; DE-GOETHE-A1-WORDS; DE-DW-NICOS"),
        ("A2", "german_a2", "CEFR_A2_German_Reference.md", "DE-GOETHE-A2; DE-GOETHE-A2-WORDS; DE-DW-NICOS"),
        ("B1", "german_b1", "CEFR_B1_German_Reference.md", "DE-GOETHE-B1; DE-GOETHE-B1-WORDS; DE-BAMF-RC; DE-DW-TOP"),
        ("B2", "german_b2", "CEFR_B2_German_Reference.md", "DE-GOETHE-B2; DE-CEFR-2020; DE-BAMF-ORIENTATION; DE-DW-VIDEO"),
    ]
    units = [intro_unit]
    glossary: list[dict] = []
    seen_terms: set[str] = set()
    unit_no = 1
    for level, source_slug, reference_name, research_ids in levels:
        source_dir = INPUT / source_slug
        package_data = json.loads((source_dir / "study_package.json").read_text(encoding="utf-8"))
        shutil.copy2(source_dir / reference_name, sources_dir / reference_name)
        for original_unit in package_data["units"]:
            unit_no += 1
            unit = copy.deepcopy(original_unit)
            unit["number"] = str(unit_no)
            unit["title"] = f"{level} - {unit.get('title', '')}"
            unit["tutor_prompt"] = (
                f"Teach {level} Unit {unit_no} as an action-oriented spiral. Require learner attempts, "
                "include listening/pronunciation/interaction, and finish with independent transfer."
            )
            for section_index, section in enumerate(unit.get("sections", []), start=1):
                section["number"] = f"{unit_no}.{section_index}"
                section["vocabulary_core"] = list(section.get("vocabulary", []))[:35]
                section.setdefault("intuition", f"This section turns a recurring {level} communicative need into reusable chunks, forms, and repair strategies.")
                section.setdefault("why_it_matters", "The goal is independent communication in a changed situation, not correct repetition of one model dialogue.")
                section["connections"] = f"Recycle this material in later {level} listening, writing, interaction, and mediation tasks; retain the full vocabulary ledger in the contract while studying the core list first."
                section["knowledge_gate"] = gate(
                    f"{level} section {section['number']}",
                    ["Complete one changed-context speaking or writing task", "Retrieve the core vocabulary and target form without options"],
                    ["Explain the communicative purpose and one important form choice"],
                    debug=["Correct one recurring error, then use the repaired form in a new sentence"],
                )
                section["source_refs"] = [
                    {"file": f"sources/{reference_name}", "location": f"Original local {level} content contract", "role": "supporting"},
                    {"file": "AUTHORITATIVE_RESEARCH.md", "location": research_ids, "role": "primary"},
                ]
            units.append(unit)
        capstones = {
            "A1": ("A German survival day", "Plan a route and appointment, select a meal, complete a form, send two short messages, role-play three transactions, and relay opening-time or travel information.", ["Handle predictable personal transactions", "Understand slow clear everyday input", "Write short practical messages", "Relay basic concrete information"]),
            "A2": ("Local-life organiser", "Compare outings or services, negotiate a group choice, make a booking, communicate a change or cancellation, and explain the final plan to someone who did not read the German sources.", ["Manage routine exchanges", "Describe past and planned events", "Resolve a predictable service problem", "Relay the main point of a short source"]),
            "B1": ("Resolve a real-life problem", "Investigate a housing, travel, workplace, consumer, or administrative issue; conduct a phone role-play; write a request or complaint; compare solutions; and mediate the chosen resolution.", ["Handle familiar non-routine situations", "Give connected reasons and explanations", "Write clear formal or informal correspondence", "Summarize straightforward factual information"]),
            "B2": ("Evidence dossier and moderated forum", "Compare at least three German sources on a public or professional issue, explain evidence, write a formal synthesis, present and defend a position, moderate discussion, and communicate the outcome to another audience.", ["Synthesize complex sources", "Sustain and qualify an argument", "Adjust register", "Facilitate perspectives and mediate disagreement"]),
        }
        title, brief, independent = capstones[level]
        unit_no += 1
        units.append(language_capstone(level, unit_no, title, brief, independent, research_ids))
        for item in package_data.get("glossary", []):
            term = str(item.get("term", "")).strip()
            if term and term.casefold() not in seen_terms:
                seen_terms.add(term.casefold())
                entry = copy.deepcopy(item)
                entry["unit"] = level
                glossary.append(entry)

    package = {
        "schema_version": "1.0",
        "meta": {
            "course_name": "German A1-B2 Comprehensive Learning Program",
            "course_code": "GER-A1-B2-RESEARCH",
            "course_type": "language",
            "assessment_type": "portfolio_and_external_calibration",
            "language": "German with English teaching support",
            "institution": "Independent CEFR-aligned Learning Protocol",
            "source_policy": "Council of Europe and current official Goethe/BAMF resources determine requirements; pedagogical sequencing and internal gates are labelled curriculum decisions.",
            "source_policy_note": "CEFR defines outcomes rather than a German grammar syllabus. Goethe model tests calibrate four examination skills; mediation, online interaction, extensive input, pronunciation, and transfer require additional portfolio evidence.",
            "study_guide_intro": "A complete progressive teaching program from first contact through B2, combining level roadmaps, lesson-by-lesson language content, pronunciation, dialogues, core vocabulary, full-contract vocabulary, projects, retrieval, knowledge gates, and external calibration.",
            "generated_from": [item["url"] for item in GERMAN_SOURCES],
            "excluded_sources": ["study_outputs", "Unverified third-party CEFR checklists", "Unofficial exam reconstructions", "AI-only grammar or cultural claims"],
            "unresolved_sources": ["Live human pronunciation and speaking evaluation remains necessary for consequential level decisions."],
        },
        "how_to_use": "Begin with Unit 1 and a diagnostic. At each section, retrieve due material, process input for meaning, notice one form or pronunciation feature, interact for a real purpose, repair high-value errors, and complete the knowledge gate. Advance only after delayed transfer. Use official Goethe sets periodically and preserve unseen material for level gates.",
        "program_roadmap": [
            {"phase": "A1 - Immediate personal survival", "duration": "Approx. 80-200 x 45-minute teaching units from zero; planning estimate only", "focus": "Personal information, basic needs, routine transactions, clear slow input, short messages", "evidence": "A1 survival-day capstone plus official four-skill calibration"},
            {"phase": "A2 - Routine independence", "duration": "Approx. 200-350 cumulative teaching units; planning estimate only", "focus": "Routine exchanges, past events, plans, services, predictable problems", "evidence": "A2 local-life organiser plus official four-skill calibration"},
            {"phase": "B1 - Connected independent participation", "duration": "Approx. 350-650 cumulative teaching units; planning estimate only", "focus": "Connected narration, reasons, opinions, familiar non-routine situations", "evidence": "B1 real-life problem resolution plus modular calibration"},
            {"phase": "B2 - Analytical and register-aware participation", "duration": "Approx. 600-800 cumulative teaching units; planning estimate only", "focus": "Complex input, synthesis, argument, negotiation, register, specialist interests", "evidence": "B2 evidence dossier/forum plus modular calibration"},
        ],
        "study_system": {
            "principle": "Progress is evidence-gated. Hours and completed pages inform planning but do not prove a CEFR level.",
            "weekly_cadence": ["Two integrated lessons", "Two extensive input blocks", "One pronunciation/listening laboratory", "One project and unassisted writing block", "One cumulative review and cold task"],
            "session_loop": ["Closed-book retrieval", "First input for gist", "Second input for detail and noticing", "Pronunciation perception-production cycle", "Purposeful interaction or mediation", "Prompted repair", "Changed-context exit task"],
            "progress_rule": ["Record listening, reading, writing, speaking/interaction, and mediation separately", "Require two unseen performances on different weeks before level advancement", "Use human review for consequential speaking and writing decisions when available"],
            "review_system": ["Review in the lesson and after roughly 1, 3, 7, 14, and 30 days", "Move each item from recall to contrast to changed-context transfer", "Reduce new material regularly to make room for cumulative review"],
        },
        "ai_use_policy": {
            "principle": "AI supplies adaptive practice and provisional feedback; the learner supplies attempts, retrieval, repair, and independent evidence.",
            "allowed": ["One-turn role-play", "Retrieval prompts", "Level-adjusted generated scenarios", "Prompted self-repair", "Explanation linked to an authoritative source"],
            "learner_must": ["Attempt before seeing a model", "Complete a weekly cold task", "Maintain an error log", "Verify disputed rules and cultural claims", "Seek human pronunciation/speaking feedback periodically"],
            "verification": ["Do not treat speech-recognition scores as pronunciation truth", "Do not accept silent rewrites as evidence of writing ability", "Do not claim a CEFR level from AI conversation alone"],
        },
        "units": units,
        "glossary": glossary,
        "assessment": {
            "overview": "Use current official Goethe model material as external calibration and a broader CEFR-aligned portfolio for mediation, online interaction, pronunciation, extensive input, transfer, and independent performance. Internal rules are stricter curriculum decisions, not official Goethe scoring.",
            "signals": ["A1 and A2 combine four sections; B1 and B2 are modular", "Official model sets reproduce current task structure and include keys/audio", "A1-A2-B1 have official vocabulary lists; B2 does not publish a comparable numerical list"],
            "task_types": ["Listening for gist, detail, speaker purpose, and inference", "Reading messages, notices, correspondence, articles, and complex texts", "Independent practical and discursive writing", "Monologue, interaction, negotiation, and repair", "Reception-to-mediation portfolio tasks"],
            "where_marks_are": ["Task achievement", "Range and accuracy appropriate to level", "Fluency and interaction", "Coherence and register", "Phonological intelligibility", "Accurate selection and adaptation in mediation"],
            "question_styles": ["Unseen official model-test items", "Changed-context role-play", "Source synthesis", "Error diagnosis and repair", "Delayed retrieval", "Capstone delivery and defense"],
            "confused_pairs": [
                {"a": "Assisted fluency", "b": "Independent competence", "difference": "Only independent changed-context performance counts as mastery evidence."},
                {"a": "CEFR descriptor", "b": "Grammar syllabus", "difference": "CEFR specifies outcomes; form sequencing is pedagogical design."},
                {"a": "Goethe model test", "b": "Complete curriculum", "difference": "The model test calibrates an exam construct but does not teach or sample every CEFR activity."},
            ],
            "rapid_recall": ["Verb position and sentence bracket", "Case and article cues", "Core connectors by function", "Repair and clarification phrases", "Register choices", "Level-specific task architecture"],
            "rubric": [
                {"criterion": "Task achievement", "weight": "Internal portfolio dimension", "excellent": "Completes the real-world purpose and adapts to changed details.", "check": "Did the outcome succeed without hidden assistance?"},
                {"criterion": "Language control", "weight": "Internal portfolio dimension", "excellent": "Uses target-level range and accuracy without errors defeating meaning.", "check": "Can the learner explain and repair high-value errors?"},
                {"criterion": "Interaction and mediation", "weight": "Internal portfolio dimension", "excellent": "Clarifies, responds, adapts, and relays relevant meaning for the recipient.", "check": "Was communication jointly managed rather than recited?"},
            ],
            "checklist": ["Use unseen material", "Record all support", "Assess skills separately", "Require delayed transfer", "Keep official and internal scoring distinct", "Obtain human review where feasible"],
        },
    }
    write_json(course_dir / "study_package.json", package)


def py_section(number: str, title: str, summary: str, source_ids: str,
               key_points: list[str], definitions: list[tuple[str, str]],
               misconceptions: list[tuple[str, str]], *,
               code: str | None = None, result: str = "",
               practices: list[tuple[str, str]] | None = None,
               section_project: dict | None = None,
               independent: list[str] | None = None,
               explain: list[str] | None = None,
               debug: list[str] | None = None) -> dict:
    practices = practices or []
    independent = independent or [f"Implement a changed {title.lower()} task from a written specification"]
    explain = explain or [f"Explain the mental model and tradeoffs behind {title.lower()}"]
    worked_examples = []
    if code:
        worked_examples.append({
            "title": f"Minimal complete {title.lower()} example",
            "difficulty": "medium",
            "question": f"Build a small, testable example that demonstrates {title.lower()} and explain each design choice.",
            "steps": [
                {"work": "Write expected behavior and edge cases before implementation.", "format": "text", "reason": "The specification, not generated code, must define correctness.", "source": source_ids},
                {"work": code, "format": "code", "reason": "Keep the implementation small enough to trace completely.", "source": source_ids},
                {"work": "Run normal, boundary, invalid-input, and changed-context checks.", "format": "text", "reason": "One happy-path run does not establish correctness.", "source": "Course knowledge gate"},
            ],
            "answer": result or "The implementation satisfies the stated behavior and the learner can explain every logical block.",
            "verification": "Use independent expected results, automated tests where appropriate, and a changed-context retry.",
            "exam_tip": "Reject any code you cannot trace, test, and modify safely.",
        })
    section = {
        "number": number,
        "title": title,
        "priority": "FOUNDATIONAL" if int(number.split(".")[0]) <= 10 else "SPECIALIZATION",
        "priority_rationale": "Later Python, data, machine-learning, and AI work depends on independent control of this material.",
        "summary": summary,
        "intuition": f"Treat {title.lower()} as a model for predicting program behavior, not a collection of syntax to memorize.",
        "why_it_matters": "AI can produce plausible code quickly, but only a programmer who understands the state, data flow, failure paths, and evidence of correctness can maintain it safely.",
        "connections": "Use this section in the next project, revisit it through delayed retrieval, and require one modification that was not present in the worked model.",
        "recognition": f"Use these ideas when a task depends on {title.lower()}, especially when behavior changes at boundaries or across modules.",
        "method_selection": ["State the required behavior and constraints", "Choose the smallest clear representation", "Separate pure logic from external effects", "Write or calculate expected results", "Implement, test, inspect the diff, and explain"],
        "considerations": ["What input is trusted?", "What state can change?", "What can fail?", "How will correctness be checked independently?"],
        "definitions": [{"term": term, "definition": definition} for term, definition in definitions],
        "key_points": key_points,
        "worked_examples": worked_examples,
        "practice_problems": [
            {"problem": prompt, "hint": "Write the behavior and edge cases first.", "answer": answer, "difficulty": "medium"}
            for prompt, answer in practices
        ],
        "projects": [section_project] if section_project else [],
        "misconceptions": [{"misconception": wrong, "correction": correction} for wrong, correction in misconceptions],
        "traps": [
            {"mistake": "Accepting output because it runs once", "avoid": "Check boundaries, failures, invariants, and changed input."},
            {"mistake": "Letting AI rewrite the whole solution after one defect", "avoid": "Reproduce, minimize, form a hypothesis, and make the smallest repair."},
        ],
        "exam_notes": ["Predict before running", "Explain every block", "Use independent expected results", "Record assumptions and limitations"],
        "recall_questions": [
            {"question": f"What is the central mental model for {title.lower()}?", "answer": key_points[0], "type": "explain"},
            {"question": f"Name two failure modes or misconceptions in {title.lower()}.", "answer": "; ".join(item[0] for item in misconceptions[:2]), "type": "recall"},
            {"question": "What evidence would convince you that the behavior is correct?", "answer": "Independent expected results, meaningful automated or manual checks, failure-path evidence, and a changed-context retry.", "type": "application"},
        ],
        "knowledge_gate": gate(title, independent, explain, debug=debug),
        "source_refs": [{"file": "AUTHORITATIVE_RESEARCH.md", "location": source_ids, "role": "primary"}],
    }
    return section


def py_project(title: str, brief: str, deliverables: list[str], checks: list[str],
               knowledge: list[str], *, level: str = "micro-generation") -> dict:
    return project(
        title,
        brief,
        deliverables,
        checks,
        knowledge,
        ai_policy=(
            f"AI permission level: {level}. The learner writes the specification and expected results first, "
            "reviews every diff, approves dependencies separately, and completes a cold reconstruction or modification."
        ),
        anti=["Tests are derived from the specification in a separate context", "At least one seeded defect is detected", "The learner can explain and modify the code without wholesale regeneration"],
    )


def build_python() -> Path:
    slug = "python_zero_to_ml_ai"
    course_dir = INPUT / slug
    course_dir.mkdir(parents=True, exist_ok=True)
    write_json(course_dir / "research_sources.json", research_manifest(slug, PYTHON_SOURCES))
    write_research_markdown(
        course_dir / "AUTHORITATIVE_RESEARCH.md",
        "Python Foundations to Machine Learning and AI - Authoritative Research Base",
        PYTHON_SOURCES,
        [
            "Official Python documentation controls language semantics; tool and library projects control their APIs and recommended workflows.",
            "The curriculum sequence, hours, projects, and internal gates are Learning Protocol design decisions.",
            "AI may propose code, but the learner owns the specification, expected behavior, test oracle, dependency decision, security decision, and final merge.",
            "The final test set, production permissions, and security approval are not delegated to an AI assistant.",
        ],
    )
    make_course_project(
        course_dir / "COURSE_PROJECT.md",
        "Python Foundations to Machine Learning and AI",
        "PY-ZERO-MLAI",
        "hybrid",
        "Official Python, PyPA, pytest, Git, Jupyter, NumPy, pandas, Matplotlib, SciPy, scikit-learn, PyTorch, NIST, OWASP, and primary research sources.",
    )

    units: list[dict] = []

    def add_unit(title: str, sections: list[dict], objectives: list[str]) -> None:
        number = str(len(units) + 1)
        units.append({
            "number": number,
            "title": title,
            "tutor_prompt": f"Teach {title} through prediction, small implementations, independent tests, debugging, and delayed transfer. Do not provide a full solution before the learner attempts the task.",
            "objectives": objectives,
            "sections": sections,
            "unit_self_test": [
                {"question": f"Build a small changed-context artifact using {title} without copying the worked model.", "answer": "The artifact must satisfy its written acceptance criteria and the learner must explain its design and failure behavior.", "type": "application"},
                {"question": "Review a subtly faulty implementation and identify the root cause, not only the changed line.", "answer": "A correct response connects the symptom to a violated invariant and adds a regression check.", "type": "debug"},
                {"question": "What assistance was used, and what evidence remains independent?", "answer": "The learner records AI/tool support and completes a cold prediction, reconstruction, or modification task.", "type": "explain"},
            ],
        })

    add_unit(
        "Learning to Program With and Without AI",
        [
            py_section("1.1", "Computational ownership and specifications",
                "Programming begins by defining behavior precisely: inputs, outputs, invalid cases, state changes, invariants, and resource or security constraints. Code is one implementation of that contract. Before generating or writing code, create normal, boundary, and invalid examples plus an expected result that does not depend on the implementation.",
                "PY-AI-NOVICES; PY-AI-LEARNING; PY-NIST-SSDF",
                ["The learner owns the specification and test oracle", "Observable behavior comes before syntax", "Invariants describe what must remain true", "A small reviewable task is safer than a giant generated patch", "Changed-context performance reveals whether understanding transfers"],
                [("Specification", "A precise statement of externally observable behavior and constraints."), ("Invariant", "A condition that must remain true across valid state changes."), ("Test oracle", "An independent basis for deciding the expected result.")],
                [("If code runs, the problem is solved", "A single run samples one path and says little about boundaries or failures."), ("The model can infer the real requirement", "Ambiguity must be resolved by the accountable learner or stakeholder.")],
                practices=[("Specify a password-strength checker without writing code.", "Define accepted inputs, normalization, invalid cases, expected outputs, and security limits."), ("Create an oracle for a fare calculator.", "Calculate representative normal and boundary cases independently.")],
                independent=["Write a complete behavior contract for an unfamiliar 20-line program", "Create normal, boundary, invalid, and invariant checks before implementation"],
                explain=["Explain why implementation-aware tests can become circular evidence"]),
            py_section("1.2", "Progressive AI permissions and verification",
                "AI permissions expand only after the learner can predict, implement, test, debug, and review at the preceding level. Begin with definitions and Socratic hints, then read-only review, then one small generated unit after an independent specification and oracle. File edits, shell access, dependencies, network access, merging, deployment, and security approval require progressively stronger evidence and enforced sandbox boundaries.",
                "PY-NIST-SSDF; PY-OWASP; PY-OPENSSF; PY-AI-NOVICES",
                ["Instructions to a model are not enforced permissions", "Tests should be derived independently from generated implementation", "Every dependency requires authenticity and necessity review", "Read generated code before running it", "Human review and independent tools remain accountable gates"],
                [("Least privilege", "Grant only the access required for the current task."), ("Comprehension debt", "Accumulated code the learner cannot explain, debug, or safely change."), ("Dependency provenance", "Evidence about the origin, version, maintainer, and build of a component.")],
                [("Approval dialogs are a security boundary", "Real controls are filesystem, network, credential, repository, and branch permissions."), ("AI review replaces human review", "AI is a second reviewer whose findings must be verified.")],
                section_project=py_project("AI-assisted micro-feature", "Specify, test, generate, review, and repair one small function without allowing AI to modify the oracle.", ["Written specification", "Independent tests", "Small implementation diff", "Review note and limitation"], ["Boundary and invalid tests pass", "A seeded defect is detected", "No unapproved dependency or permission change"], ["Reimplement or modify the feature without regeneration", "Explain every block and failure path"], level="micro-generation"),
                independent=["Classify five assistant actions by the permission level they require", "Detect a test suite that encodes the implementation's bug"],
                explain=["Distinguish model instructions from enforced controls", "Explain why an installed package can still be untrustworthy"]),
        ],
        ["Own specifications and expected behavior", "Use AI progressively without surrendering understanding", "Verify code, dependencies, permissions, and tests independently"],
    )

    add_unit(
        "Tools, Execution, Git, and Reproducible Workspaces",
        [
            py_section("2.1", "Terminal, interpreter, scripts, and virtual environments",
                "Learn how the shell starts processes, how the Python REPL differs from a script, how arguments and exit status cross process boundaries, and why each project needs an isolated disposable environment. Invoke package management through the selected interpreter and document one command that recreates and runs the project.",
                "PY-TUTORIAL; PY-PACKAGING",
                ["A process has a working directory, arguments, environment, stdout, stderr, and exit status", "The REPL preserves interactive state; a script starts from its source and inputs", "A virtual environment isolates an interpreter and installed packages", "Use python -m to select a module through the active interpreter", "Recreate environments instead of copying them"],
                [("Process", "A running program with inputs, environment, resources, and an exit status."), ("Virtual environment", "An isolated Python installation context for one project."), ("Working directory", "The directory from which relative filesystem paths are resolved.")],
                [("Relative paths are relative to the source file", "Ordinary relative paths are resolved from the process working directory."), ("A virtual environment is a distributable application", "It isolates installed software; a package creates installable distributions.")],
                code="""from pathlib import Path\nimport sys\n\ndef main(args: list[str]) -> int:\n    target = Path(args[0]) if args else Path.cwd()\n    print(target.resolve())\n    return 0\n\nif __name__ == \"__main__\":\n    raise SystemExit(main(sys.argv[1:]))""",
                result="The script has an explicit argument boundary, deterministic return status, and no hidden dependence on the source-file directory.",
                practices=[("Run the same script from two unrelated directories.", "Explicit paths or documented cwd behavior produce predictable results."), ("Demonstrate that python and python -m pip belong to the same environment.", "Inspect executable paths and package locations.")]),
            py_section("2.2", "Git snapshots and Jupyter reproducibility",
                "Git records selected snapshots through the working tree, index, and commits; a remote is separate. Jupyter combines code, prose, data, and figures, but a live kernel can hide execution-order state. Keep notebooks for exploration and explanation while assessed applications also run from modules and command-line entry points.",
                "PY-GIT; PY-JUPYTER",
                ["The working tree, index, commit history, and remote are distinct states", "A coherent commit records one reasoned change", "Review diffs before committing", "A notebook is reproducible only after restart and run-all", "Reusable logic belongs in importable modules"],
                [("Index", "The staged snapshot proposed for the next Git commit."), ("Commit", "An immutable project snapshot plus metadata and parent relationship."), ("Kernel", "The live process executing notebook cells and retaining state.")],
                [("git add permanently tracks a filename", "It stages selected content for the next snapshot."), ("A notebook always runs top to bottom", "Its kernel follows actual execution history until restarted.")],
                section_project=py_project("Reproducible starter repository", "Create a virtual-environment-backed repository with tiny scripts, a restart-safe notebook, documentation, and coherent Git history.", ["README setup and run commands", "Three coherent commits", "Notebook and importable module", ".gitignore"], ["Clean environment setup works", "Notebook restarts and runs top to bottom", "Git status is clean", "Generated caches are not tracked"], ["Explain staged versus committed state", "Explain which outputs depend on kernel history"], level="read-only tutor"),
                independent=["Create three coherent commits and finish with a clean status", "Restart and run a notebook with reproducible output"],
                explain=["Explain working tree, index, commit, branch, and remote state"]),
        ],
        ["Run Python predictably from the terminal", "Create disposable environments", "Use Git as a reviewable history", "Keep notebooks reproducible"],
    )

    add_unit(
        "Values, Types, Expressions, and Control Flow",
        [
            py_section("3.1", "Values, names, types, operators, and floating point",
                "Python evaluates expressions to objects with a type and value, then binds names to objects. Assignment does not copy an object. Learn integers, floats, strings, booleans, None, arithmetic, comparisons, formatted strings, indexing, slicing, truth testing, equality, and identity. Treat decimal-looking floats as binary approximations unless the domain requires decimal arithmetic.",
                "PY-TUTORIAL; PY-DATAMODEL",
                ["Names bind to objects", "Type determines supported operations", "Equality and identity answer different questions", "Most decimal fractions are not represented exactly as binary floats", "Boundary behavior must be specified"],
                [("Object", "A value with identity, type, and state."), ("Binding", "The association of a name with an object."), ("Truthiness", "The protocol by which an object is interpreted in a boolean context.")],
                [("Assignment copies a value", "It binds another name; mutable objects may be shared."), ("is and == are interchangeable", "is compares identity; == invokes value equality.")],
                code="""def final_price(cents: int, discount_percent: int) -> int:\n    if cents < 0 or not 0 <= discount_percent <= 100:\n        raise ValueError(\"invalid price or discount\")\n    return cents * (100 - discount_percent) // 100""",
                result="Integer minor units make the rounding policy explicit and invalid domains fail visibly.",
                practices=[("Predict types and values for ten mixed expressions.", "Include division, floor division, slices, truthiness, equality, and identity."), ("Explain why 0.1 + 0.2 may not equal 0.3 exactly.", "Binary floating-point approximates most decimal fractions.")]),
            py_section("3.2", "Branches, loops, input validation, and tracebacks",
                "Control flow selects and repeats behavior. Use if/elif/else for mutually exclusive decisions, for to consume an iterable, and while for condition-driven repetition. Validate external text at the boundary, separate parsing from computation, and read tracebacks from the final exception backward through the call path.",
                "PY-TUTORIAL",
                ["A for loop consumes an iterable rather than acting as a C-style counter", "A while loop requires a progress argument", "Validation converts untrusted text into domain values", "Tracebacks show the call path and exception type", "break, continue, and loop else have precise flow effects"],
                [("Iterable", "An object that can supply items one at a time."), ("Boundary validation", "Conversion and checking performed where untrusted data enters the program."), ("Traceback", "The recorded call stack leading to an exception.")],
                [("Catching every exception is robust", "Broad catches often hide defects and destroy diagnostics."), ("A for loop is primarily an index loop", "It iterates directly over items from any iterable.")],
                code="""def parse_rating(raw: str) -> int:\n    try:\n        value = int(raw)\n    except ValueError as exc:\n        raise ValueError(\"rating must be an integer\") from exc\n    if not 1 <= value <= 5:\n        raise ValueError(\"rating must be between 1 and 5\")\n    return value""",
                result="Parsing, domain validation, and preserved exception cause make failure behavior explicit.",
                section_project=py_project("Decision program", "Build a terminal unit converter, fare calculator, and bounded guessing game with validated input.", ["Three commands or modes", "Explicit invalid-input behavior", "Acceptance-case table", "Short design explanation"], ["Normal, empty, negative, boundary, and malformed cases behave as specified", "No infinite loop", "Tracebacks are understood rather than suppressed"], ["Implement one changed rule in a blank file", "Diagnose SyntaxError, NameError, and TypeError"], level="read-only tutor"),
                independent=["Implement a branching and looping program from a blank file", "Pass at least fifteen normal and edge cases"],
                explain=["Explain loop termination, validation boundaries, and traceback reading"],
                debug=["Diagnose one SyntaxError, NameError, and TypeError without asking for a rewrite"]),
        ],
        ["Predict expression values and types", "Model name binding and identity", "Write terminating control flow", "Validate external input"],
    )

    add_unit(
        "Collections, Mutability, Iteration, and Complexity",
        [
            py_section("4.1", "Lists, tuples, dictionaries, sets, and copying",
                "Choose collections by the operations and invariants the problem requires. Lists preserve order and allow duplicates; tuples communicate fixed ordered records; dictionaries map unique keys to values; sets represent unique membership. Understand aliasing, shallow copying, nested mutability, membership, insertion order, and deterministic output.",
                "PY-TUTORIAL; PY-DATAMODEL",
                ["Container choice follows access pattern and invariants", "Mutability belongs to objects, not names", "A shallow copy duplicates the outer container only", "Dictionary and set membership use key hashing and equality", "Deterministic output needs an explicit ordering rule"],
                [("Alias", "Another reference to the same object."), ("Shallow copy", "A new outer container retaining references to nested objects."), ("Hashable", "Suitable for stable hashing and equality as a dictionary key or set member.")],
                [("Two names imply two objects", "Both names may alias one mutable object."), ("copying a list recursively copies its contents", "A normal list copy is shallow.")],
                code="""def tally(items: list[str]) -> dict[str, int]:\n    counts: dict[str, int] = {}\n    for item in items:\n        counts[item] = counts.get(item, 0) + 1\n    return counts""",
                result="The dictionary represents a frequency mapping without depending on repeated linear searches.",
                practices=[("Choose a collection for eight scenarios.", "Justify each choice by lookup, order, uniqueness, mutation, and memory needs."), ("Demonstrate nested shallow-copy aliasing.", "Mutating a nested object is visible through both outer containers.")]),
            py_section("4.2", "Iteration, comprehensions, sorting, and qualitative complexity",
                "Use enumerate, zip, comprehensions, sorting keys, and iterator protocols to express transformations clearly. Predict whether an operation scans, indexes, hashes, sorts, or materializes data. Prefer readable loops when a comprehension or functional chain hides intermediate meaning.",
                "PY-TUTORIAL; PY-DATAMODEL",
                ["Iterate over data directly", "enumerate pairs items with positions", "zip combines streams until the shortest ends unless strict behavior is requested", "Sorting uses a key function and is stable", "Repeated list membership can create quadratic work"],
                [("Stable sort", "Equal keys preserve their previous relative order."), ("Comprehension", "A concise expression that constructs a collection from iteration and optional filtering."), ("Growth rate", "How resource use changes as input size grows.")],
                [("A comprehension is always better than a loop", "Clarity and debuggability can favor an explicit loop."), ("Sorting must be reimplemented for custom order", "Use key functions and stable multi-pass sorting.")],
                code="""def ranked(scores: dict[str, int]) -> list[tuple[str, int]]:\n    return sorted(scores.items(), key=lambda item: (-item[1], item[0].casefold()))""",
                result="The key states score-descending and name-ascending tie behavior explicitly.",
                section_project=py_project("Standings and roster engine", "Validate match records, compute deterministic standings, handle ties, and answer roster queries.", ["Domain fixtures", "Standings computation", "Deterministic report", "Acceptance cases"], ["Duplicate and missing identifiers are rejected", "Tie order is explicit", "Empty inputs work", "No accidental shared mutable state"], ["Justify every collection", "Explain aliasing and sorting behavior", "Add an unseen tie-break rule"], level="read-only tutor"),
                independent=["Implement deterministic multi-field sorting", "Replace a repeated linear membership scan with a justified dictionary or set"],
                explain=["Explain collection choice, stability, and qualitative complexity"]),
        ],
        ["Choose correct data structures", "Predict aliasing and copying", "Iterate and sort clearly", "Reason qualitatively about cost"],
    )

    add_unit(
        "Functions, Scope, and Decomposition",
        [
            py_section("5.1", "Function contracts, parameters, return values, and scope",
                "A function establishes a named behavior with parameters, a return value, side effects, errors, and invariants. Learn positional and keyword arguments, positional-only and keyword-only boundaries, defaults, variadic arguments, docstrings, annotations, local/enclosing/global/built-in name lookup, and the difference between returning a value and printing it.",
                "PY-TUTORIAL; PY-PEP8; PY-DATAMODEL",
                ["Return communicates a value to the caller; print writes text", "Defaults are created at function definition time", "Parameter modes document the calling contract", "Local computation is easier to test than hidden global state", "Annotations describe intent but do not validate runtime input"],
                [("Pure function", "A function whose result depends only on explicit inputs and which has no observable side effects."), ("Closure", "A function retaining access to names from an enclosing scope."), ("Side effect", "An observable change outside the returned value."), ("Local variable", "A local variable is a name bound inside a function, such as a parameter. Each call has its own local bindings, and a nested function can keep using a captured binding after the outer call returns.")],
                [("Mutable defaults are recreated for every call", "The same default object is reused."), ("print and return are interchangeable", "Printing is an external effect; returning preserves composition."),
                 ("Assigning a name in a function always changes the global name.", "An assignment inside a function normally binds a local name. With global it can rebind the module name, or with nonlocal an enclosing function’s name. Local describes where code can find a binding. A closure can keep using that binding after the outer call returns."),
                 ("A local variable disappears the moment the function returns.", "Scope tells you where a name can be used. A new call gets fresh locals. A returned nested function can still use a captured binding from the earlier call.")],
                code="""def add_tag(tag: str, tags: list[str] | None = None) -> list[str]:\n    result = [] if tags is None else list(tags)\n    result.append(tag)\n    return result""",
                result="The function avoids shared default state and makes its copy policy explicit.",
                practices=[("Repair a mutable-default bug and add a regression case.", "Use None or another immutable sentinel and create state inside the call."), ("Convert a print-based calculator into composable functions.", "Computational functions return values; the outer shell handles text.")]),
            py_section("5.2", "Pure core, input/output shell, closures, and maintainable boundaries",
                "Decompose programs by separating domain transformations from input, output, storage, time, network, and process concerns. Small pure functions make behavior easy to predict and test. Closures and higher-order functions are useful when they clarify configuration; do not use them to hide state or create cleverness.",
                "PY-TUTORIAL; PY-PEP8",
                ["A pure core receives values and returns values", "The input/output shell translates external systems into domain data", "Dependencies should be visible at boundaries", "A function should have one coherent reason to change", "Refactoring preserves tested behavior while improving structure"],
                [("Dependency", "A collaborator or external capability required by code."), ("Decomposition", "Splitting behavior into coherent units with clear interfaces."), ("Late binding", "Closure names are normally resolved when the inner function executes, not when it is created.")],
                [("More functions always mean better design", "Tiny fragments without coherent responsibilities increase navigation cost."), ("Lambda is inherently faster", "It is a restricted syntax for creating a function, not a performance feature.")],
                code="""def normalize_record(record: dict[str, str]) -> dict[str, str]:\n    return {key.strip().lower(): value.strip() for key, value in record.items()}\n\ndef render_record(record: dict[str, str]) -> str:\n    return \" | \".join(f\"{key}={value}\" for key, value in sorted(record.items()))""",
                result="Normalization and presentation remain independent and can be tested with ordinary values.",
                section_project=py_project("Refactored rules engine", "Refactor the standings engine into a pure computational core with configurable rules and a thin terminal interface.", ["Pure domain functions", "input/output shell", "Regression cases", "Design rationale"], ["No mutable global state", "Existing behavior is preserved", "A new rule can be added locally", "Functions are callable without terminal input/output"], ["Explain every boundary", "Add an unseen rule within a fixed time", "Demonstrate a closure late-binding failure and repair"], level="micro-generation"),
                independent=["Refactor mixed input/output and computation into testable boundaries", "Add a changed requirement without rewriting unrelated functions"],
                explain=["Explain scope, late binding, purity, and side-effect boundaries"]),
        ],
        ["Write clear function contracts", "Avoid hidden mutable state", "Separate pure logic from effects", "Refactor safely"],
    )

    add_unit(
        "Files, Structured Data, Exceptions, Logging, and Debugging",
        [
            py_section("6.1", "Paths, text, bytes, CSV, JSON, and data boundaries",
                "Filesystem and data formats are external contracts. Use pathlib, explicit encodings, context managers, deterministic output, and validation at the boundary. Distinguish text from bytes, data from presentation, raw from derived files, and syntax-valid JSON or CSV from domain-valid records.",
                "PY-TUTORIAL",
                ["Relative paths resolve from the process working directory", "Text requires an encoding; bytes do not imply text", "Context managers guarantee cleanup", "Parsing format syntax is not domain validation", "Raw inputs should remain immutable and traceable"],
                [("Encoding", "A mapping between text characters and byte sequences."), ("Serialization", "Conversion between in-memory data and a persistent or transmitted representation."), ("Idempotence", "Repeated execution with the same inputs has the same intended result.")],
                [("Valid JSON means valid application data", "Syntax validation does not establish required fields, types, ranges, or relationships."), ("Opening a file without a context manager is harmless", "Cleanup and failure behavior become less reliable.")],
                code="""from pathlib import Path\nimport json\n\ndef load_rules(path: Path) -> dict[str, object]:\n    with path.open(encoding=\"utf-8\") as handle:\n        data = json.load(handle)\n    if not isinstance(data, dict) or \"required\" not in data:\n        raise ValueError(\"rules must contain a required field\")\n    return data""",
                result="The function makes path, encoding, cleanup, parsing, and minimum schema validation explicit.",
                practices=[("Process Unicode CSV with empty and duplicate rows.", "Define encoding, newline, schema, duplicate, and rejection policies."), ("Make a report deterministic across two runs.", "Sort explicitly and avoid timestamps or random ordering in the compared payload.")]),
            py_section("6.2", "Exceptions, tracebacks, logging, and evidence-driven debugging",
                "Exceptions communicate failure up the call stack until an accountable layer can handle them. Catch only errors that can be resolved or translated, preserve causes, clean up with context managers or finally, and report at the application boundary. Debug by reproducing, minimizing, forming a falsifiable hypothesis, instrumenting, and adding a regression check before repair.",
                "PY-TUTORIAL; PY-NIST-SSDF",
                ["Exceptions are part of an interface", "Catch at the layer that can add meaning or recover", "Preserve causes with exception chaining", "Logging records events; it is not a substitute for handling", "A debugger tests hypotheses about state and control flow"],
                [("Exception propagation", "Movement of an unhandled exception through calling frames."), ("Root cause", "The underlying violated assumption or defect producing the symptom."), ("Regression test", "A test that fails for a known defect and prevents its return.")],
                [("Catch Exception everywhere", "Broad catches hide defects and should be limited to accountable boundaries."), ("Debugging means trying edits until the symptom disappears", "A durable fix follows evidence, root cause, and regression protection.")],
                code="""class RecordError(ValueError):\n    pass\n\ndef parse_age(raw: str) -> int:\n    try:\n        age = int(raw)\n    except ValueError as exc:\n        raise RecordError(f\"invalid age: {raw!r}\") from exc\n    if not 0 <= age <= 130:\n        raise RecordError(f\"age outside domain: {age}\")\n    return age""",
                result="The domain exception preserves the low-level conversion cause and distinguishes invalid syntax from invalid range.",
                section_project=py_project("Data-audit processing core", "Read CSV records and JSON rules, normalize valid data, separate rejected records, deduplicate, and produce deterministic reports.", ["Raw fixtures", "Validated domain records", "Clean and rejection outputs", "Debug log and error policy"], ["Valid, empty, malformed, Unicode, duplicate, and missing cases pass", "Original causes are preserved", "Resources are closed", "Repeated runs are deterministic"], ["Diagnose three seeded faults from tracebacks", "Explain recoverable versus fatal errors"], level="micro-generation"),
                independent=["Diagnose seeded failures from tracebacks and debugger evidence", "Translate a low-level error while preserving its cause"],
                explain=["Explain exception boundaries, cleanup, and logging levels"],
                debug=["Repair a boundary error, shared-state error, and swallowed exception using focused regression tests"]),
        ],
        ["Read and write data safely", "Validate schemas and domains", "Design exception contracts", "Debug from evidence"],
    )

    add_unit(
        "Modules, Packages, Command-Line Interfaces, and Git Workflow",
        [
            py_section("7.1", "Modules, import execution, package structure, and dependencies",
                "A module is an executable namespace loaded and cached by the import system; a package organizes modules. Top-level code can run during import, so keep application execution behind an explicit entry point. Separate parsing, domain, storage, reporting, and interface boundaries, and make dependencies explicit rather than relying on working-directory accidents.",
                "PY-TUTORIAL; PY-PACKAGING",
                ["Import locates, initializes, caches, and binds a module", "Top-level import side effects make code fragile", "Packages organize importable code", "python -m runs a module through the selected interpreter", "Dependency isolation and packaging solve different problems"],
                [("Module", "A Python source or extension unit loaded as a namespace."), ("Package", "A namespace and distribution structure containing modules and subpackages."), ("Import side effect", "Observable work performed while a module is imported.")],
                [("Import is textual inclusion", "Import executes module initialization and binds a cached module object."), ("A package and a distribution are the same", "An import package is a code namespace; a distribution is an installable artifact.")],
                code="""def main(argv: list[str] | None = None) -> int:\n    args = [] if argv is None else argv\n    return 0 if args else 2\n\nif __name__ == \"__main__\":\n    raise SystemExit(main())""",
                result="Importing the module defines behavior without starting the application; execution is explicit.",
                practices=[("Import each project module under a write-denied temporary directory.", "Imports should not execute the application or write files."), ("Run a package from two working directories.", "Module execution and explicit paths produce consistent behavior.")]),
            py_section("7.2", "CLI contracts, streams, exit status, branches, diffs, and merges",
                "A command-line interface is a public contract: commands, options, arguments, help, stdout, stderr, exit status, and filesystem effects must be specified. Develop changes on small branches, inspect the complete diff, keep commits coherent, resolve conflicts deliberately, and preserve a recovery path.",
                "PY-TUTORIAL; PY-GIT; PY-NIST-SSDF",
                ["Normal results belong on stdout; diagnostics belong on stderr", "Exit codes are machine-readable outcomes", "Help text is part of the interface", "A diff reveals the actual change, including tests and configuration", "Branches and commits support review and recovery"],
                [("CLI contract", "Documented commands, arguments, outputs, errors, statuses, and effects."), ("Diff", "A representation of changes between snapshots or states."), ("Merge conflict", "Competing changes requiring an explicit content decision.")],
                [("All failures should return zero with an error message", "Nonzero exit status lets automation detect failure."), ("A clean final file proves a safe change", "Review requires the diff, tests, history, and behavior.")],
                code="""import argparse\n\ndef parser() -> argparse.ArgumentParser:\n    p = argparse.ArgumentParser()\n    p.add_argument(\"path\")\n    p.add_argument(\"--strict\", action=\"store_true\")\n    return p""",
                result="The parser defines a stable, inspectable CLI boundary that can be tested without running external work.",
                section_project=py_project("Multi-command data-audit application", "Split the data-audit core into modules and expose validate, clean, and report subcommands with documented statuses.", ["Importable package", "CLI subcommands", "stdout/stderr policy", "Feature branch and merge history"], ["Help works", "Runs from unrelated directories", "Success, validation failure, and fatal input/output errors have distinct statuses", "Imports have no application side effects"], ["Resolve one deliberate conflict", "Explain every file boundary and exit status"], level="sandboxed assistant"),
                independent=["Design and implement a multi-command CLI", "Create, inspect, merge, and if necessary revert a coherent branch"],
                explain=["Explain stdout, stderr, exit status, import state, Git snapshots, and recovery"]),
        ],
        ["Structure importable code", "Design stable command-line contracts", "Review diffs", "Use Git branches and recovery safely"],
    )

    add_unit(
        "Object-Oriented, Functional, and Lazy Python",
        [
            py_section("8.1", "Classes, data classes, composition, inheritance, and invariants",
                "Use classes when identity, state, invariants, behavior, or substitutable interfaces make the model clearer. Start with plain values, functions, and composition; add data classes for record-like domain objects. Use inheritance only when callers can safely substitute the subtype for the base. Keep invalid state out at explicit boundaries.",
                "PY-TUTORIAL; PY-DATAMODEL",
                ["Classes are one modeling tool, not a quality score", "Instances own per-object state", "Class attributes are shared", "Composition usually localizes change", "Inheritance requires substitutability", "Special methods should express real domain semantics"],
                [("Encapsulation", "A boundary that protects invariants and presents a coherent interface."), ("Composition", "Building behavior from collaborating objects rather than subtype inheritance."), ("Substitutability", "A subtype can replace its base without violating expected behavior.")],
                [("Good OOP turns everything into classes", "Functions and modules are often clearer for stateless transformations."), ("A leading underscore is security", "It communicates interface intent, not access control.")],
                code="""from dataclasses import dataclass\n\n@dataclass(frozen=True)\nclass Finding:\n    code: str\n    message: str\n    severity: int\n\n    def __post_init__(self) -> None:\n        if not 1 <= self.severity <= 5:\n            raise ValueError(\"severity must be 1..5\")""",
                result="The immutable domain record validates its invariant at construction without inventing unnecessary inheritance.",
                practices=[("Model a report with composition and explain each boundary.", "Use records for data and services only where stateful behavior is coherent."), ("Review an inheritance hierarchy for substitutability.", "Replace inheritance with composition when callers cannot treat subtypes uniformly.")]),
            py_section("8.2", "Iterables, iterators, generators, higher-order functions, and lazy pipelines",
                "An iterable can produce an iterator; an iterator has state and is consumed. Generators express one-pass lazy computation and can start producing output before the whole input is available. Use higher-order functions, closures, itertools, and comprehensions when they make the transformation clearer, not merely shorter.",
                "PY-TUTORIAL; PY-DATAMODEL",
                ["Iterators are stateful and can be exhausted", "Generators suspend and resume execution", "Lazy pipelines reduce peak memory and support streams", "One-pass inputs expose hidden assumptions", "Readable intermediate names beat opaque chains"],
                [("Iterator", "A stateful object returning the next item until exhaustion."), ("Generator", "An iterator produced by a function or expression using suspended execution."), ("Lazy evaluation", "Computing values only as consumers request them.")],
                [("An iterator can always be restarted", "Many iterators are one-pass and remain exhausted."), ("Functional chains are automatically clearer", "Long anonymous chains can hide state and meaning.")],
                code="""from collections.abc import Iterable, Iterator\n\ndef valid_rows(rows: Iterable[dict[str, str]]) -> Iterator[dict[str, str]]:\n    for row in rows:\n        if row.get(\"id\"):\n            yield row""",
                result="The function accepts any iterable and yields valid rows without materializing the complete input.",
                section_project=py_project("Streaming data pipeline", "Convert the data audit into a one-pass parse-normalize-filter-aggregate pipeline.", ["Generator-based core", "Eager reference implementation", "Memory and correctness checks", "Iterator behavior notes"], ["A one-pass input is consumed once", "First outputs do not require full input", "Lazy and eager results agree", "Large input stays within memory target"], ["Explain iterator exhaustion", "Identify where materialization is necessary", "Repair a two-pass assumption"], level="sandboxed assistant"),
                independent=["Implement a one-pass lazy transformation", "Prove it does not consume the full input for the first outputs"],
                explain=["Explain iterable versus iterator, exhaustion, state, and memory tradeoffs"]),
        ],
        ["Choose classes only when justified", "Protect domain invariants", "Prefer composition", "Build and reason about lazy streams"],
    )

    add_unit(
        "Testing, Static Typing, and Packaging",
        [
            py_section("9.1", "pytest, fixtures, parametrization, isolation, and mutation thinking",
                "Tests encode expected behavior, not implementation details. Use arrange-act-assert, precise exception checks, temporary resources, fixtures with teardown, parametrized boundaries, and separate unit, integration, and command-line layers. Protect tests from being weakened to make generated code pass and use seeded defects or mutation testing to check whether assertions detect faults.",
                "PY-PYTEST; PY-NIST-SSDF",
                ["A test needs an independent oracle", "Fixtures declare resources and cleanup", "Parametrization expresses meaningful behavior classes", "Isolation removes dependence on order, home directories, network, or uncontrolled time", "Coverage is not fault detection"],
                [("Fixture", "A declared test resource with controlled setup, scope, and teardown."), ("Parametrization", "Running one behavior specification over multiple meaningful cases."), ("Mutation test", "A deliberate behavior change used to check whether the suite fails.")],
                [("Many tests prove correctness", "Test quality depends on oracles, boundaries, and fault detection."), ("Tests generated from faulty code are independent", "They may reproduce the same faulty assumption.")],
                code="""import pytest\n\n@pytest.mark.parametrize((\"raw\", \"expected\"), [(\"1\", 1), (\"5\", 5)])\ndef test_parse_rating_valid(raw, expected):\n    assert parse_rating(raw) == expected\n\n@pytest.mark.parametrize(\"raw\", [\"\", \"0\", \"6\", \"x\"])\ndef test_parse_rating_rejects_invalid(raw):\n    with pytest.raises(ValueError):\n        parse_rating(raw)""",
                result="The test matrix covers valid boundaries and distinct invalid classes using specification-derived expectations.",
                practices=[("Create tests in a fresh context from the specification only.", "Compare fault detection against tests written after viewing the implementation."), ("Seed five defects.", "A strong suite fails for boundary, state, error, and output mutations.")],
                section_project=py_project("Layered automated test suite", "Add unit, file/SQLite integration, and subprocess CLI tests to Data Audit.", ["Pure unit tests", "tmp_path and database integration tests", "CLI subprocess tests", "Mutation report"], ["Tests pass alone and together", "Order and local machine do not matter", "Five seeded faults are detected", "Every production bug gets a regression test"], ["Explain what the suite proves and does not prove", "Defend each fixture and boundary case"], level="sandboxed assistant"),
                independent=["Write a layered test suite from prose requirements", "Detect at least five seeded faults"],
                explain=["Explain oracle independence, isolation, fixture scope, and coverage limitations"]),
            py_section("9.2", "Type hints, protocols, generic interfaces, and runtime validation",
                "Type hints let static tools reason about interfaces before execution, but Python does not enforce them at runtime. Use precise built-in generics, unions, protocols, type variables, and narrowing to express intent. Keep Any contained and validate untrusted CSV, JSON, CLI, database, and network values at runtime.",
                "PY-TYPING; PY-TUTORIAL",
                ["Static types and runtime validation solve different problems", "Protocols express structural behavior", "Any disables useful checking", "Narrowing justifies a more precise type", "Public interfaces deserve complete annotations"],
                [("Protocol", "A structural interface satisfied by objects with the required behavior."), ("Type narrowing", "Evidence that reduces a broad static type to a more precise one."), ("Any", "An escape hatch that permits operations without useful static checking.")],
                [("Annotations validate external data", "Runtime input remains untrusted until checked."), ("A shared base class is always needed for an interface", "Protocols can express behavior without inheritance.")],
                code="""from typing import Protocol\n\nclass Writer(Protocol):\n    def write(self, text: str) -> int: ...\n\ndef emit(writer: Writer, lines: list[str]) -> None:\n    for line in lines:\n        writer.write(line + \"\\n\")""",
                result="The protocol captures the behavior needed by emit without coupling callers to one concrete class hierarchy.",
                practices=[("Type a public parsing API strictly.", "Use unions and narrowing while preserving runtime validation."), ("Replace an inheritance-only interface with a protocol.", "Consumers depend on required behavior rather than shared ancestry.")],
                independent=["Reach strict type-checking on project-owned public code", "Reject equivalent malformed input at runtime"],
                explain=["Explain static checking, runtime validation, Any, narrowing, and protocols"]),
            py_section("9.3", "pyproject, builds, wheels, source distributions, and clean installation",
                "Packaging turns source into installable distributions with metadata, dependencies, supported Python versions, and console entry points. Use pyproject.toml, a source layout, a build frontend/backend, and clean-environment installation checks. A working checkout or copied virtual environment is not proof that a distribution is complete.",
                "PY-PACKAGING; PY-PYTEST",
                ["An import package differs from a distribution project", "pyproject.toml declares build and project metadata", "A wheel is a built distribution", "A source distribution must build and install independently", "Tests should run against the installed package"],
                [("Wheel", "A built distribution designed for installation without rebuilding project source."), ("Source distribution", "An archive containing source and metadata needed to build a distribution."), ("Build backend", "A tool implementing standardized build hooks.")],
                [("The checkout working proves packaging works", "Imports may accidentally resolve from the source tree."), ("Publishing is required to test packaging", "Build and clean-install locally before any registry upload.")],
                code="""[build-system]\nrequires = [\"hatchling\"]\nbuild-backend = \"hatchling.build\"\n\n[project]\nname = \"data-audit\"\nversion = \"0.1.0\"\nrequires-python = \">=3.12\"\n\n[project.scripts]\ndata-audit = \"data_audit.cli:main\"""",
                result="The metadata declares a build backend, project identity, supported Python, and console command.",
                section_project=py_project("Installable Data Audit", "Build a wheel and source distribution, install each into a clean environment outside the checkout, and run the same smoke tests.", ["pyproject.toml", "src layout", "Wheel and source distribution", "Console command and clean-install log"], ["Both distributions install cleanly", "Imports work with checkout unavailable", "Metadata and dependencies are correct", "Tests target installed code"], ["Explain build frontend versus backend", "Explain package versus distribution"], level="sandboxed assistant"),
                independent=["Build and clean-install both distribution forms", "Run the console command outside the checkout"],
                explain=["Explain pyproject, source layout, wheel, source distribution, entry point, and dependency metadata"]),
        ],
        ["Write strong tests", "Use static types without confusing them with validation", "Package and install reproducibly"],
    )

    add_unit(
        "Performance, Secure Coding, and Dependency Discipline",
        [
            py_section("10.1", "Complexity, benchmarking, profiling, and memory evidence",
                "Performance work begins with a representative workload and a baseline. Use qualitative complexity to identify likely scaling risks, then time complete operations, profile cumulative cost, trace memory where relevant, and preserve behavior with tests. Optimize the measured bottleneck and keep the clearest version that satisfies the budget.",
                "PY-TUTORIAL; PY-NIST-SSDF",
                ["Growth rate predicts scaling behavior", "A microbenchmark is not the whole application", "Profiling identifies where time is actually spent", "Optimization must preserve behavior", "Time, memory, readability, and maintenance trade off"],
                [("Benchmark", "A controlled measurement of a defined workload."), ("Profile", "A breakdown of resource use by operation or call path."), ("Regression budget", "A declared acceptable range for performance change.")],
                [("Optimize by intuition", "Measure the relevant workload first."), ("Faster on one tiny input means better", "Scaling, variance, memory, and realistic context can reverse the conclusion.")],
                code="""def duplicates(values: list[str]) -> set[str]:\n    seen: set[str] = set()\n    repeated: set[str] = set()\n    for value in values:\n        if value in seen:\n            repeated.add(value)\n        else:\n            seen.add(value)\n    return repeated""",
                result="The algorithm replaces repeated list scanning with set membership while preserving explicit behavior.",
                practices=[("Profile a deliberately quadratic duplicate scan.", "Identify cumulative bottleneck before replacing the data structure."), ("Compare outputs byte-for-byte after optimization.", "Performance evidence is invalid if behavior changed.")],
                independent=["Establish a repeatable baseline", "Use profiling to identify and repair one bottleneck", "Show unchanged behavior and measured improvement"],
                explain=["Explain complexity, benchmark scope, profiler evidence, and memory tradeoffs"]),
            py_section("10.2", "Input safety, secrets, dependencies, provenance, and least privilege",
                "Secure programming requires enforceable controls. Validate untrusted input, parameterize database values, avoid unsafe deserialization, keep secrets out of code and logs, minimize filesystem/network/credential permissions, and review every dependency for necessity, authentic origin, maintenance, vulnerabilities, license, and transitive impact. An AI-suggested package name is untrusted until independently verified.",
                "PY-OWASP; PY-NIST-SSDF; PY-OPENSSF; PY-SQLITE",
                ["Validation belongs at trust boundaries", "Parameterized queries separate data from SQL structure", "Secrets can leak through implicit assistant context and logs", "Dependency installation is a security decision", "Least privilege must be enforced by the environment", "Security categories need tests or controls"],
                [("Trust boundary", "A point where data or control moves between different trust levels."), ("Provenance", "Evidence about an artifact's origin and build process."), ("Parameterized query", "SQL structure separated from externally supplied values through placeholders.")],
                [("If installation succeeds, the dependency is legitimate", "Typosquatting and hallucinated packages can install normally."), ("Telling AI not to read secrets prevents access", "Permissions and context configuration must enforce the boundary.")],
                code="""def find_user(connection, email: str):\n    return connection.execute(\n        \"SELECT id, email FROM users WHERE email = ?\",\n        (email,),\n    ).fetchone()""",
                result="The query treats email as data and does not interpolate it into SQL structure.",
                section_project=py_project("Dependency and permission review", "Evaluate one proposed library and run one assistant task under explicit repository, command, network, and credential boundaries.", ["Necessity decision", "Registry/repository/version/license record", "Transitive dependency review", "Permission matrix and test"], ["Package identity is independently verified", "No secret is exposed", "Network and command access are allowlisted", "Relevant OWASP/NIST risks map to controls"], ["Distinguish instructions from enforced boundaries", "Explain why provenance is not the same as an SBOM or a guarantee"], level="constrained agent"),
                independent=["Review a dependency without relying on the assistant's claim", "Map a threat to an enforceable control and test"],
                explain=["Explain trust boundaries, least privilege, provenance, parameterization, secrets, and transitive risk"]),
        ],
        ["Measure before optimizing", "Preserve behavior", "Secure trust boundaries", "Review dependencies and permissions independently"],
    )

    advanced_units = [
        (
            "Scientific Python: NumPy, Notebooks, and Visualization",
            ["Reason about array shape and memory", "Build reproducible computational narratives", "Choose truthful visual encodings"],
            [
                {
                    "number": "11.1",
                    "title": "NumPy arrays, shapes, dtypes, broadcasting, indexing, and views",
                    "explanation": "NumPy replaces Python-level element loops with typed multidimensional arrays and vectorized operations. Shape is part of the data contract: write expected dimensions beside each transformation, use broadcasting only when the alignment is intentional, and distinguish views from copies before mutating. Stable numerical work also requires explicit dtypes, tolerances, random generators, and handling for missing or non-finite values.",
                    "sources": "PY-NUMPY; PY-SCIPY",
                    "points": ["An ndarray has shape, dtype, strides, and memory ownership", "Broadcasting compares dimensions from the right", "Basic slicing commonly returns a view", "Advanced indexing commonly returns a copy", "Vectorization moves loops into optimized kernels", "Floating-point comparisons need tolerances"],
                    "definitions": [("Broadcasting", "Applying compatible operations across dimensions without explicitly copying the smaller array."), ("View", "An array object sharing underlying data with another array."), ("Vectorization", "Expressing array-wide computation through compiled operations rather than Python element loops.")],
                    "misconceptions": [("Vectorized code is always faster", "Temporary arrays, memory bandwidth, and small inputs can erase the advantage."), ("A slice is an independent copy", "Many basic slices share memory and can mutate the original.")],
                    "code": """import numpy as np

rng = np.random.default_rng(42)
features = rng.normal(size=(100, 4))
mean = features.mean(axis=0, keepdims=True)
scale = features.std(axis=0, keepdims=True)
standardized = (features - mean) / np.where(scale == 0, 1, scale)
assert standardized.shape == features.shape""",
                    "result": "The transformation makes the feature axis explicit, avoids division by zero, and preserves the two-dimensional shape.",
                    "project": py_project("Vectorized simulation laboratory", "Implement and validate a Monte Carlo experiment first with Python loops and then with NumPy.", ["Reference loop implementation", "Vectorized implementation", "Statistical comparison", "Timing and memory report"], ["Seeded runs are reproducible", "Shapes are asserted at boundaries", "Reference and vectorized summaries agree within tolerance", "Performance claims use repeated measurements"], ["Explain each broadcast", "Identify every view/copy boundary", "Defend numerical tolerances"], level="assistant as reviewer"),
                },
                {
                    "number": "11.2",
                    "title": "Jupyter reasoning, Matplotlib visual grammar, and reproducible narratives",
                    "explanation": "A notebook is a computational narrative, not a substitute for a package. Restart-and-run-all is the minimum reproducibility check; reusable logic belongs in importable modules and environment information belongs beside the analysis. In Matplotlib, choose a visual encoding from the analytical question, label units and uncertainty, avoid misleading scales, and separate exploratory figures from publication-ready artifacts.",
                    "sources": "PY-JUPYTER; PY-MATPLOTLIB",
                    "points": ["Notebook order must match execution dependencies", "Hidden state invalidates reproducibility", "Reusable logic belongs in modules", "Plot type follows variable and question", "Axes, units, legends, and uncertainty carry meaning", "A chart can be technically correct and rhetorically misleading"],
                    "definitions": [("Kernel state", "The live variables and imports accumulated in a notebook process."), ("Visual encoding", "A mapping from data values to position, length, color, shape, or another visual property."), ("Reproducible narrative", "A document whose claims can be regenerated from declared inputs and ordered code.")],
                    "misconceptions": [("If every cell currently runs, the notebook is reproducible", "Out-of-order execution may depend on hidden state."), ("More visual decoration improves communication", "Decoration often competes with the comparison the reader needs.")],
                    "code": """fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(history["epoch"], history["validation_loss"], label="validation")
ax.set(xlabel="Epoch", ylabel="Loss", title="Validation loss by epoch")
ax.legend()
fig.tight_layout()
fig.savefig("artifacts/validation_loss.png", dpi=180)""",
                    "result": "The figure has a declared comparison, labels, deterministic output path, and reusable figure/axes objects.",
                },
            ],
        ),
        (
            "Data Systems: pandas, SQL, Quality, and Reproducibility",
            ["Build auditable table pipelines", "Assert joins and schemas", "Use SQL and Python at deliberate boundaries"],
            [
                {
                    "number": "12.1",
                    "title": "pandas indexes, dtypes, missing values, joins, groupby, and tidy transformations",
                    "explanation": "A DataFrame is a labeled, typed table whose index participates in alignment. Reliable pandas work begins with an explicit schema, deliberate missing-value semantics, uniqueness and cardinality assertions before joins, vectorized transformations, and post-operation row-count checks. Chained assignment, object dtypes, implicit alignment, and unexamined many-to-many joins are frequent sources of silent error.",
                    "sources": "PY-PANDAS; PY-NUMPY",
                    "points": ["Indexes align labels, not merely positions", "Nullable dtypes preserve missing-value meaning", "Join cardinality must be asserted", "Groupby follows split-apply-combine", "Method chains need named checkpoints for auditability", "Row counts and key uniqueness are invariants"],
                    "definitions": [("Join cardinality", "The one-to-one, one-to-many, many-to-one, or many-to-many relationship between keys."), ("Nullable dtype", "A dtype designed to represent missing values without collapsing all data into generic objects."), ("Tidy data", "A convention where variables are columns, observations are rows, and observational units form tables.")],
                    "misconceptions": [("A successful merge is a correct merge", "A many-to-many join can multiply rows without raising an error."), ("The index is just cosmetic row numbering", "Automatic label alignment can materially change results.")],
                    "code": """orders = orders.merge(
    customers[["customer_id", "segment"]],
    on="customer_id", how="left", validate="many_to_one", indicator=True,
)
assert orders["_merge"].eq("both").all()
assert orders["order_id"].is_unique""",
                    "result": "The merge states its expected cardinality and verifies both key coverage and post-join uniqueness.",
                    "project": py_project("Reproducible data brief", "Turn two raw public tables into a validated analytical dataset and concise evidence brief.", ["Data dictionary and provenance", "Schema validator", "Join and missingness audit", "Notebook plus importable pipeline", "Three decision-focused charts"], ["Raw inputs remain immutable", "Every join declares cardinality", "Counts reconcile from raw to report", "Restart-run-all succeeds", "Claims link to computed evidence"], ["Explain every exclusion", "Reproduce one headline number without the notebook", "Identify two plausible alternative interpretations"], level="assistant as reviewer"),
                },
                {
                    "number": "12.2",
                    "title": "SQL boundaries, data contracts, provenance, and reproducible pipelines",
                    "explanation": "Use SQL for relational filtering, joining, aggregation, and integrity close to the data; use Python for orchestration, specialized analysis, tests, and presentation. Parameterize values, make transaction boundaries explicit, preserve immutable raw inputs, version schemas and transformation code, and write outputs with provenance. A data contract names fields, types, constraints, units, time semantics, ownership, and allowed evolution.",
                    "sources": "PY-SQLITE; PY-PANDAS; PY-NIST-SSDF",
                    "points": ["SQL and Python have complementary strengths", "Values must be parameterized", "Transactions define atomic change", "Raw, intermediate, and published layers have different guarantees", "A data contract includes semantics, not only column names", "Lineage connects outputs to inputs and code versions"],
                    "definitions": [("Data contract", "An explicit agreement about schema, semantics, constraints, ownership, and evolution."), ("Transaction", "A group of database operations that succeeds or fails atomically."), ("Lineage", "The trace from an output through transformations to its source inputs.")],
                    "misconceptions": [("A CSV is self-describing", "It does not reliably encode types, units, keys, missingness, or time semantics."), ("SQL injection matters only on public websites", "Any untrusted or assistant-generated value can corrupt query structure when interpolated.")],
                    "code": """query = "SELECT segment, COUNT(*) AS n, AVG(amount) AS mean_amount FROM orders WHERE ordered_at >= ? AND ordered_at < ? GROUP BY segment"
summary = pandas.read_sql_query(query, connection, params=(start, end))""",
                    "result": "The database performs a bounded aggregation while date values remain separate from query structure.",
                },
            ],
        ),
        (
            "Statistics, Probability, Simulation, and SciPy",
            ["Define statistical targets before computing", "Validate uncertainty with simulation", "Report effects without threshold mythology"],
            [
                {
                    "number": "13.1",
                    "title": "Distributions, sampling, uncertainty, estimation, and simulation",
                    "explanation": "Statistics connects a data-generating process, a sample, an estimator, and uncertainty. Begin by naming the population, unit, sampling mechanism, estimand, assumptions, and threats before calculating. Simulation tests intuition, approximates sampling distributions, exposes bias and variance, and validates analytical results, but a precise estimate cannot repair biased collection or an undefined target.",
                    "sources": "PY-SCIPY; PY-NUMPY",
                    "points": ["Probability models uncertainty under assumptions", "An estimand is the target quantity", "Sampling design affects generalization", "Bias and variance are different errors", "Confidence intervals are procedures with repeated-sampling coverage", "Simulation checks intuition and implementation"],
                    "definitions": [("Estimand", "The population quantity the analysis intends to learn."), ("Sampling distribution", "The distribution of a statistic across repeated samples under a data-generating process."), ("Standard error", "The estimated spread of an estimator's sampling distribution.")],
                    "misconceptions": [("A 95% confidence interval gives a 95% probability that this fixed interval contains the parameter", "The frequentist guarantee concerns long-run coverage of the procedure."), ("A large sample removes selection bias", "More biased data can produce a more precise biased estimate.")],
                    "code": """rng = np.random.default_rng(7)
sample = observed.to_numpy()
bootstrap_means = np.array([rng.choice(sample, size=sample.size, replace=True).mean() for _ in range(10_000)])
lower, upper = np.quantile(bootstrap_means, [0.025, 0.975])""",
                    "result": "The bootstrap approximates uncertainty under an explicit resampling model and seeded generator.",
                    "project": py_project("Uncertainty and simulation report", "Answer one bounded question with a declared estimand, simulation-validated estimator, and uncertainty analysis.", ["Data-generating assumptions", "Analytical and simulation results", "Coverage or sensitivity study", "Decision-oriented report"], ["The estimand is explicit", "Randomness is controlled", "Simulation agrees with theory where expected", "Limitations separate sampling, measurement, and selection risk"], ["Explain the interval correctly", "Change one assumption and predict the consequence", "Identify what the data cannot establish"], level="assistant as reviewer"),
                },
                {
                    "number": "13.2",
                    "title": "Hypothesis tests, effect sizes, multiple comparisons, and practical significance",
                    "explanation": "A test is a model-based compatibility calculation, not a machine for proving the null or the research story. State the question and decision context first, inspect assumptions and design, report effect size and uncertainty, distinguish confirmatory from exploratory analysis, and control or disclose multiplicity. Practical significance depends on costs and consequences, not only a thresholded p-value.",
                    "sources": "PY-SCIPY",
                    "points": ["A p-value is conditional on the null model and procedure", "Effect size and uncertainty carry substantive meaning", "Assumptions include independence and design", "Repeated optional testing changes error rates", "Multiplicity needs a declared strategy", "Statistical and practical significance differ"],
                    "definitions": [("Effect size", "A quantity expressing the magnitude of a difference or association."), ("Type I error", "Rejecting a true null hypothesis under the procedure."), ("Multiple comparison", "One of several related tests whose combined error behavior must be considered.")],
                    "misconceptions": [("p < 0.05 means the hypothesis is probably true", "It does not provide that posterior probability."), ("A non-significant result proves no effect", "The data may be compatible with a range of meaningful effects.")],
                    "code": """result = stats.ttest_ind(group_a, group_b, equal_var=False)
difference = group_a.mean() - group_b.mean()
print({"mean_difference": difference, "pvalue": result.pvalue})""",
                    "result": "The estimated difference is reported beside the test result and the unequal-variance choice is explicit.",
                },
            ],
        ),
        (
            "Machine Learning Foundations and Leakage-Resistant Evaluation",
            ["Frame ML as a decision system", "Prevent leakage", "Evaluate against baselines with deployment-matched evidence"],
            [
                {
                    "number": "14.1",
                    "title": "Problem framing, baselines, splits, features, and data leakage",
                    "explanation": "Machine learning begins with a decision problem, not a model. Define the prediction unit, target, observation time, prediction time, action, utility, deployment population, and failure costs. Build a simple baseline before feature engineering. Split data according to deployment structure before fitting preprocessing, and remove any feature whose value would not legitimately exist at prediction time or whose construction crosses the evaluation boundary.",
                    "sources": "PY-SKLEARN; PY-NIST-AIRMF",
                    "points": ["A target must connect to a real decision", "The prediction timestamp defines feature availability", "A baseline tests whether complexity adds value", "Random splits are invalid for many grouped or temporal problems", "Learned preprocessing belongs inside the training boundary", "Leakage produces optimistic evaluation without obvious runtime errors"],
                    "definitions": [("Data leakage", "Information entering training that would not legitimately be available for the deployed prediction."), ("Baseline", "A simple reference strategy that a useful model should beat."), ("Prediction unit", "The entity and moment for which one prediction is made.")],
                    "misconceptions": [("Leakage only means the target column is present", "Time, duplicates, groups, preprocessing, and post-outcome features also leak."), ("A high validation score proves deployment value", "The split, metric, costs, and population can all be wrong.")],
                    "code": """splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
train_idx, test_idx = next(splitter.split(X, y, groups=customer_id))
X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]""",
                    "result": "The split keeps customer groups disjoint so repeated observations cannot cross the evaluation boundary.",
                    "project": py_project("Leakage-resistant tabular ML", "Frame and evaluate a public tabular prediction problem using an immutable holdout and baseline-first workflow.", ["Problem and temporal contract", "Data card", "Baseline", "Leakage audit", "Split rationale", "Reproducible evaluation"], ["Target and action are connected", "Holdout remains untouched until final evaluation", "Preprocessing fits only on training folds", "Groups/time are respected", "Model beats a relevant baseline on a decision-aligned metric"], ["Identify unavailable-at-prediction features", "Rebuild evaluation from raw data", "Explain why the split resembles deployment"], level="assistant as reviewer"),
                },
                {
                    "number": "14.2",
                    "title": "Metrics, cross-validation, uncertainty, thresholding, and error analysis",
                    "explanation": "Choose metrics from class balance, ranking needs, probability quality, action thresholds, and asymmetric costs. Cross-validation estimates variability across resamples but does not rescue a mismatched split. Select models and thresholds using training/validation evidence only, preserve a final untouched test set, quantify uncertainty where feasible, and inspect errors by meaningful slices without turning test exploration into repeated tuning.",
                    "sources": "PY-SKLEARN; PY-NIST-AIRMF",
                    "points": ["Accuracy can hide minority failure", "Ranking, classification, calibration, and decision utility differ", "Thresholds translate scores into actions", "Cross-validation must match dependence structure", "The test set is not an iterative tuning dashboard", "Slice analysis can expose concentrated failure"],
                    "definitions": [("Calibration", "Agreement between predicted probabilities and observed frequencies."), ("Decision threshold", "The score cutoff used to trigger an action."), ("Nested cross-validation", "Separate inner model selection from outer performance estimation.")],
                    "misconceptions": [("ROC AUC determines the best operating threshold", "It summarizes ranking but does not encode action costs."), ("Cross-validation eliminates uncertainty", "Dataset and deployment limitations remain.")],
                    "code": """precision, recall, thresholds = precision_recall_curve(y_valid, valid_probability)
eligible = thresholds[recall[:-1] >= 0.80]
chosen_threshold = eligible.max() if eligible.size else 1.0""",
                    "result": "The threshold is selected on validation data under a declared recall constraint rather than from the final test set.",
                },
            ],
        ),
        (
            "scikit-learn Pipelines, Models, Tuning, and Interpretation",
            ["Encapsulate preprocessing", "Compare models fairly", "Tune without contaminating evidence", "Interpret with explicit limits"],
            [
                {
                    "number": "15.1",
                    "title": "Pipelines, model families, regularization, and reproducibility",
                    "explanation": "A scikit-learn Pipeline makes preprocessing and estimation one fitted object, so each cross-validation fold learns transformations only from its training partition. Use ColumnTransformer for heterogeneous features, start with interpretable linear or tree baselines, compare model families under the same split and metric contract, and control all relevant randomness. Hyperparameters express capacity and assumptions; they are not magic values detached from the problem.",
                    "sources": "PY-SKLEARN",
                    "points": ["Pipelines enforce fit/transform boundaries", "ColumnTransformer handles heterogeneous features", "Regularization trades fit for stability", "Model family assumptions matter", "Random states are necessary but not sufficient", "Experiments record data, code, environment, parameters, and seeds"],
                    "definitions": [("Regularization", "A constraint or penalty discouraging overly flexible fitted solutions."), ("Estimator", "An object that learns parameters through fit."), ("Transformer", "An object that learns and applies a representation change.")],
                    "misconceptions": [("Scaling before splitting is harmless", "Statistics learned from all rows contaminate evaluation."), ("A more complex model is a stronger baseline", "Simple models reveal whether framing and features carry useful signal.")],
                    "code": """preprocess = ColumnTransformer([
    ("num", Pipeline([("impute", SimpleImputer()), ("scale", StandardScaler())]), numeric),
    ("cat", Pipeline([("impute", SimpleImputer(strategy="most_frequent")), ("encode", OneHotEncoder(handle_unknown="ignore"))]), categorical),
])
model = Pipeline([("preprocess", preprocess), ("classifier", LogisticRegression(max_iter=2_000))])""",
                    "result": "Learned preprocessing is encapsulated with the model and refit correctly inside each training fold.",
                    "project": py_project("Reproducible scikit-learn experiment", "Extend the tabular baseline into a pipeline comparison with tracked configurations and artifacts.", ["Typed preprocessing pipeline", "Three model families", "Cross-validation table", "Run manifest", "Final holdout report"], ["All transformations are in pipelines", "Search uses training data only", "Results reproduce from one command", "Baseline and uncertainty remain visible", "Final test is evaluated once"], ["Explain every transformer", "Recreate the winning configuration", "Defend model complexity"], level="assistant as reviewer"),
                },
                {
                    "number": "15.2",
                    "title": "Hyperparameter search, calibration, inspection, fairness slices, and model cards",
                    "explanation": "Search only parameters with a reasoned range and budget. Keep thresholding and calibration separate from rank performance, and inspect models only under the assumptions of the chosen method. Interpretation is evidence about model behavior, not proof of causality. Report subgroup performance with sample sizes and uncertainty, intended use, limitations, and monitoring needs in a model card.",
                    "sources": "PY-SKLEARN; PY-NIST-AIRMF",
                    "points": ["Search spaces encode assumptions", "Nested evaluation prevents selection optimism", "Calibration may need held-out data", "Permutation importance is affected by correlated features", "Interpretability is not causality", "Subgroup metrics need sample sizes and uncertainty", "Model cards expose use boundaries"],
                    "definitions": [("Selection bias", "Optimism from choosing the best among noisy candidates and reporting the same evidence."), ("Permutation importance", "Performance decrease after disrupting one feature on evaluation data."), ("Model card", "A structured report of intended use, evaluation, limitations, risks, and maintenance.")],
                    "misconceptions": [("Feature importance tells what causes the outcome", "It describes fitted predictive behavior under assumptions."), ("Fairness is one scalar metric", "Relevant harms, groups, thresholds, and context must be specified.")],
                    "code": """search = RandomizedSearchCV(model, {"classifier__C": [0.01, 0.1, 1, 10]}, n_iter=4, scoring="neg_log_loss", cv=grouped_cv, random_state=42)
search.fit(X_train, y_train, groups=train_groups)""",
                    "result": "Search remains inside grouped training folds and optimizes a declared probability-quality metric.",
                },
            ],
        ),
        (
            "PyTorch: Tensors, Autograd, Training, and Reliable Experiments",
            ["Reason from tensor shapes", "Build transparent training loops", "Compare neural models to strong baselines", "Record reproducible evidence"],
            [
                {
                    "number": "16.1",
                    "title": "Tensor shapes, modules, autograd, datasets, loaders, and devices",
                    "explanation": "PyTorch programs combine tensor operations, parameterized modules, automatic differentiation, and data pipelines. Treat batch and feature dimensions as contracts, move model and tensors to a deliberate device, separate Dataset indexing from DataLoader batching, and understand which tensors require gradients. Avoid accidental graph retention, in-place mutation of needed values, dtype mismatch, and device mismatch.",
                    "sources": "PY-PYTORCH; PY-NUMPY",
                    "points": ["Tensor shape and dtype are interface contracts", "nn.Module registers parameters and submodules", "Autograd records operations needed for gradients", "Dataset defines samples while DataLoader batches them", "Model, inputs, and targets must share a device", "Training and evaluation modes change some layer behavior"],
                    "definitions": [("Computation graph", "Recorded tensor operations connecting outputs to values requiring gradients."), ("Parameter", "A trainable tensor registered by a module."), ("Batch dimension", "The axis indexing examples processed together.")],
                    "misconceptions": [("model.eval disables gradients", "It changes module behavior; inference_mode controls recording."), ("A GPU input automatically moves the model", "All interacting tensors and parameters must share the device.")],
                    "code": """class Classifier(nn.Module):
    def __init__(self, n_features: int) -> None:
        super().__init__()
        self.network = nn.Sequential(nn.Linear(n_features, 32), nn.ReLU(), nn.Linear(32, 2))
    def forward(self, features: torch.Tensor) -> torch.Tensor:
        assert features.ndim == 2
        return self.network(features)""",
                    "result": "The module registers a small network and makes its expected batch-by-feature input rank explicit.",
                    "project": py_project("PyTorch baseline parity", "Reimplement a validated scikit-learn baseline in PyTorch before adding depth.", ["Dataset and DataLoader", "Typed module", "Training and evaluation loops", "Parity comparison", "Shape and gradient tests"], ["The same split and metrics are used", "Baseline parity is reached or explained", "No test data influences training", "Device and seed information is recorded", "Shape failures produce useful messages"], ["Derive output dimensions", "Explain each gradient-bearing tensor", "Compare with the non-neural baseline"], level="assistant as reviewer"),
                },
                {
                    "number": "16.2",
                    "title": "Training loops, optimization, checkpoints, reproducibility, and diagnosis",
                    "explanation": "A reliable training loop performs forward pass, loss computation, gradient reset, backward pass, optimizer step, and separately aggregated evaluation. Record per-example losses, monitor baseline and validation behavior, checkpoint model and optimizer state with configuration, and resume deliberately. Seed every stochastic layer you control, but report hardware and nondeterministic-kernel limits.",
                    "sources": "PY-PYTORCH; PY-NIST-AIRMF",
                    "points": ["zero_grad belongs before the next backward pass", "Loss aggregation must weight batches correctly", "Validation runs without parameter updates", "Checkpoints need code/data/config identity", "Learning curves diagnose underfit, overfit, instability, and leakage", "Reproducibility has controlled and uncontrolled layers"],
                    "definitions": [("Epoch", "One pass through the chosen training sample order."), ("Checkpoint", "Serialized model, optimizer, progress, and configuration state."), ("Gradient accumulation", "Summing gradients across backward calls before an optimizer step.")],
                    "misconceptions": [("Decreasing training loss proves generalization", "Validation and baseline evidence are needed."), ("One seed is enough to compare models", "Stochastic variance may equal the apparent improvement.")],
                    "code": """model.train()
for features, target in train_loader:
    features, target = features.to(device), target.to(device)
    optimizer.zero_grad(set_to_none=True)
    loss = criterion(model(features), target)
    loss.backward()
    optimizer.step()
model.eval()
with torch.inference_mode():
    validation_logits = model(validation_features.to(device))""",
                    "result": "Training updates parameters with fresh gradients; evaluation switches behavior and avoids graph construction.",
                },
            ],
        ),
        (
            "Serving, Monitoring, Responsible AI, and Production Boundaries",
            ["Turn models into bounded services", "Test operations and rollback", "Govern privacy, security, drift, and human oversight"],
            [
                {
                    "number": "17.1",
                    "title": "Prediction interfaces, APIs, containers, observability, and operational testing",
                    "explanation": "A trained model becomes a service only after its input schema, preprocessing artifact, prediction contract, error behavior, version, latency budget, resource limits, and rollback path are explicit. Keep training-serving transformations identical, validate requests at the boundary, return stable machine-readable responses, use structured logs without secrets, and test health, contract, load, failure, and rollback behavior. Containers package an environment; they do not guarantee correctness or security.",
                    "sources": "PY-PACKAGING; PY-NIST-SSDF; PY-OWASP",
                    "points": ["The prediction contract includes schema and semantics", "Preprocessing is serialized with the model", "Health and readiness answer different questions", "Logs need correlation without sensitive payloads", "Latency includes queueing and preprocessing", "Rollback is designed before release", "Operational tests include malformed inputs"],
                    "definitions": [("Training-serving skew", "A mismatch between transformations or semantics during training and prediction."), ("Readiness check", "Evidence that a service can safely receive traffic."), ("Rollback", "A rehearsed method for restoring a prior known-good release.")],
                    "misconceptions": [("A successful local request proves deployment readiness", "Concurrency, malformed input, resources, observability, and rollback remain."), ("A container isolates every risk", "It still needs least privilege, patching, limits, and safe configuration.")],
                    "code": """@dataclass(frozen=True)
class PredictionRequest:
    age: float
    visits_30d: int
    def validate(self) -> None:
        if not 0 <= self.age <= 120:
            raise ValueError("age outside supported range")
        if self.visits_30d < 0:
            raise ValueError("visits_30d must be non-negative")""",
                    "result": "The boundary object rejects values outside the model's supported domain before feature transformation.",
                    "project": py_project("Served responsible-ML capstone", "Package a validated model behind a versioned local API with monitoring and rollback evidence.", ["Versioned schema", "Serialized pipeline/model", "Service and container definition", "Contract and load tests", "Structured telemetry", "Model card, risk register, and rollback runbook"], ["Training-serving parity is tested", "Malformed inputs fail safely", "Secrets and sensitive features are not logged", "Latency and resource budgets are measured", "Prior version can be restored"], ["Explain every production boundary", "Reproduce one prediction offline", "Demonstrate rollback"], level="constrained agent"),
                },
                {
                    "number": "17.2",
                    "title": "Risk, privacy, security, drift, human oversight, and incident response",
                    "explanation": "Responsible AI is a lifecycle practice. Map affected people, intended and prohibited uses, failure severity, privacy and security threats, subgroup and accessibility concerns, human override, monitoring signals, retraining triggers, and incident ownership. Data drift, concept drift, label delay, and feedback loops require different responses. Human-in-the-loop is meaningful only when the person has information, authority, time, and a usable alternative.",
                    "sources": "PY-NIST-AIRMF; PY-NIST-SSDF; PY-OWASP",
                    "points": ["Risk combines likelihood, severity, exposure, and detectability", "Privacy includes collection, context, retention, access, and inference", "Drift is not one phenomenon", "Monitoring needs thresholds and owners", "Human oversight requires authority and fallback", "Feedback loops change future data", "Incidents require evidence preservation and communication"],
                    "definitions": [("Concept drift", "Change in the relationship between inputs and target or desired action."), ("Feedback loop", "A deployed decision changes future data used later for training or evaluation."), ("Human override", "A real operational ability to reject or replace an automated recommendation.")],
                    "misconceptions": [("Removing direct identifiers makes data anonymous", "Linkage and sensitive inference may remain."), ("One fairness metric guarantees fair operation", "Context, thresholds, data, and impacts change.")],
                    "code": """release_gate = {
    "owner": "named human role",
    "intended_use": ["documented workflow"],
    "prohibited_use": ["fully automated adverse decision"],
    "monitoring": ["input drift", "calibration", "slice recall", "latency"],
    "rollback_trigger": "material safety or quality breach",
}""",
                    "result": "The gate turns broad responsibility claims into named boundaries, signals, ownership, and rollback criteria.",
                },
            ],
        ),
        (
            "Portfolio Capstones, AI-Coding Discipline, and Independent Readiness",
            ["Complete and defend five cumulative projects", "Use AI without surrendering specification or judgment", "Maintain skills through delayed independent practice"],
            [
                {
                    "number": "18.1",
                    "title": "The five-project ladder and evidence-based portfolio defense",
                    "explanation": "A portfolio is evidence of independent engineering decisions, not a gallery of generated interfaces. Complete five cumulative projects: a command-line data audit, a reproducible data brief, a simulation laboratory, a leakage-resistant ML system, and a served responsible-ML capstone. Each needs a problem contract, versioned source, tests, reproducible environment, decision log, limitations, security review, and a live defense in which the learner changes and diagnoses the system without assistant help.",
                    "sources": "PY-TUTORIAL; PY-PACKAGING; PY-SKLEARN; PY-PYTORCH; PY-NIST-SSDF; PY-NIST-AIRMF",
                    "points": ["Projects increase integration and ambiguity", "Artifacts need provenance and reproduction instructions", "A decision log exposes reasoning", "Tests and baselines make claims falsifiable", "A defense checks understanding that polish cannot", "Maintenance work is evidence"],
                    "definitions": [("Portfolio defense", "A live explanation, modification, and diagnosis demonstrating ownership."), ("Decision log", "A dated record of alternatives, evidence, choices, and consequences."), ("Reproduction contract", "Exact inputs, environment, commands, and expected outputs needed to regenerate an artifact.")],
                    "misconceptions": [("A large capstone compensates for weak foundations", "Complexity can hide gaps that small independent tasks expose."), ("If a repository has tests, the learner owns it", "The learner must explain test oracles and repair failures independently.")],
                    "code": """PORTFOLIO_GATES = (
    "reproduce from a clean environment",
    "explain architecture and tradeoffs",
    "modify one requirement live",
    "diagnose one seeded fault",
    "state limitations and unsafe uses",
)""",
                    "result": "The gates test reproducibility, explanation, transfer, diagnosis, and responsible boundaries rather than surface polish.",
                    "project": py_project("Independent capstone defense", "Defend the complete responsible-ML capstone without AI assistance.", ["Architecture map", "End-to-end trace", "Live requirement change", "Seeded defect repair", "Risk and prohibited-use defense", "Six-week maintenance revisit"], ["Clean reproduction succeeds", "Every key decision is explained", "A novel change is completed", "A defect is diagnosed from evidence", "Unsafe use is rejected with reasons"], ["Defend split, metric, baseline, and threshold", "Trace one prediction", "Repair a defect", "Explain a prohibited use"], level="assistant as adversarial reviewer only"),
                },
                {
                    "number": "18.2",
                    "title": "AI-assisted coding contract, progressive permissions, and long-term practice",
                    "explanation": "Use AI to accelerate feedback while preserving programmer ownership. Before generation, write the behavior contract, examples, constraints, risks, and independent test oracle. Grant permissions progressively: explanation only, hints, bounded code suggestions, sandboxed edits, and only later constrained agent execution. Review diffs, run independent tests, verify dependencies and sources, protect secrets, inspect failure paths, and retain the ability to reconstruct, explain, modify, and debug the result without the assistant.",
                    "sources": "PY-NIST-SSDF; PY-OWASP; PY-OPENSSF; PY-TYPING; PY-PYTEST",
                    "points": ["The learner owns specification and acceptance criteria", "Tests should not inherit the implementation's assumptions", "Generated dependencies and commands are untrusted proposals", "Permissions expand only after review skill", "Diff review is necessary but not sufficient", "No-AI retrieval prevents fluency illusions", "Maintenance proves durable ownership"],
                    "definitions": [("Independent oracle", "Expected behavior derived from requirements or a trusted reference rather than generated implementation."), ("Progressive permission", "Increasing assistant authority only after the learner demonstrates controls for the next level."), ("Fluency illusion", "Mistaking recognition of plausible code for ability to produce, explain, test, and repair it.")],
                    "misconceptions": [("If I can explain the visible AI answer, I mastered it", "Recognition is weaker than delayed independent production."), ("The assistant ran tests, so the change is safe", "Test quality, permissions, dependencies, and requirements still need review.")],
                    "code": """AI_CHANGE_CHECK = [
    "I wrote behavior and constraints before generation.",
    "Expected results come from an independent oracle.",
    "I reviewed every changed line and dependency.",
    "The tool had only required permissions.",
    "I tested success, boundary, failure, and recovery paths.",
    "I can explain, modify, and debug this without AI.",
]""",
                    "result": "Assistant output is treated as an untrusted contribution governed by specification, permissions, evidence, and learner ownership.",
                },
            ],
        ),
    ]

    for unit_title, outcomes, specs in advanced_units:
        sections = []
        for spec in specs:
            sections.append(py_section(
                spec["number"], spec["title"], spec["explanation"], spec["sources"],
                spec["points"], spec["definitions"], spec["misconceptions"],
                code=spec["code"], result=spec["result"],
                practices=[
                    ("Implement a minimal version and state every invariant.", "Use explicit inputs, outputs, boundaries, and evidence."),
                    ("Diagnose a deliberately faulty version.", "Name the wrong mental model, root cause, repair, and regression check."),
                ],
                section_project=spec.get("project"),
                independent=["Produce the core artifact without AI", "Explain decisions and repair one seeded fault"],
                explain=["Explain the mechanisms, assumptions, failure modes, and evidence limits in this section"],
            ))
        add_unit(unit_title, sections, outcomes)

    package = {
        "schema_version": "1.0",
        "meta": {
            "course_name": "Python Foundations to Machine Learning and AI",
            "course_code": "PY-ZERO-MLAI",
            "course_type": "hybrid",
            "assessment_type": "portfolio_and_independent_defense",
            "language": "en",
            "target": "A learner starting from zero who wants durable Python engineering foundations and the ability to build, evaluate, and responsibly serve ML/AI systems.",
            "source_policy": "Current official documentation and standards control technical claims; curriculum sequence, hour estimates, projects, and gates are labeled Learning Protocol synthesis.",
            "generated_from": [item["url"] for item in PYTHON_SOURCES],
            "status": "research-backed authored contract",
            "excluded_sources": ["study_outputs"],
            "unresolved_sources": [],
        },
        "source_manifest": {
            "policy": "Official documentation and standards define technical claims. Phase order, hour estimates, exercises, projects, and gates are Learning Protocol curriculum syntheses.",
            "authority_manifest": "research_sources.json",
            "research_notes": "AUTHORITATIVE_RESEARCH.md",
            "excluded_sources": [],
            "unresolved_sources": [],
        },
        "how_to_use": " ".join([
            "Begin with diagnostic tasks. Skip a section only after passing its independent production, explanation, and debugging gate.",
            "Use 60- to 90-minute sessions: closed-book retrieval, one focused concept, deliberate implementation, tests, explanation, and scheduled review.",
            "Keep one repository per project with an environment lock, issue log, decision log, tests, and clean reproduction command.",
            "Do not let an assistant mark mastery. Require a cold no-AI task, live explanation, and seeded-fault repair at each unit gate.",
            "Progress through foundations before ML. Numerical libraries amplify Python knowledge; they do not replace it.",
        ]),
        "program_roadmap": [
            {"phase": "0 - Learning contract", "units": "1", "duration": "10-15 hours", "focus": "Safe practice system, diagnostic, and AI permission policy.", "evidence": "Written learning contract, diagnostic baseline, and learner-owned AI permission matrix."},
            {"phase": "1 - Core programming", "units": "2-5", "duration": "120-150 hours", "focus": "Independent command-line programs using control flow, collections, and functions.", "evidence": "Cold-build command-line project, live explanation, and seeded-fault repair."},
            {"phase": "2 - Software engineering", "units": "6-10", "duration": "180-220 hours", "focus": "Tested, typed, packaged, secure, maintainable applications.", "evidence": "Tested, typed, packaged application reproduced from a clean environment."},
            {"phase": "3 - Scientific and data Python", "units": "11-13", "duration": "100-130 hours", "focus": "Reproducible numerical, table, SQL, visualization, and statistical analysis.", "evidence": "Auditable data analysis with numerical checks, SQL boundaries, and uncertainty report."},
            {"phase": "4 - Classical ML", "units": "14-15", "duration": "70-90 hours", "focus": "Leakage-resistant baselines, pipelines, tuning, calibration, and model cards.", "evidence": "Leakage-resistant baseline and pipeline report defended against unseen evaluation."},
            {"phase": "5 - Deep learning", "units": "16", "duration": "45-60 hours", "focus": "Transparent PyTorch experiments that match simple baselines before complexity.", "evidence": "PyTorch parity experiment with reproducible training and failure diagnosis."},
            {"phase": "6 - Production and responsibility", "units": "17", "duration": "45-60 hours", "focus": "Bounded model service with operational tests, monitoring, risk review, and rollback.", "evidence": "Versioned model service with operational tests, risk review, and rollback rehearsal."},
            {"phase": "7 - Capstone defense", "units": "18", "duration": "60-100 hours", "focus": "Reproducible portfolio and independent live defense.", "evidence": "Five-project portfolio, cold modification, seeded-fault diagnosis, and live defense."},
        ],
        "study_system": [
            "Recommended pace: 8-12 focused hours each week. At 10 hours weekly, plan roughly 16-20 months; prior experience shortens the path only through gate evidence.",
            "Review on the same day, then after approximately 1, 3, 7, 14, and 30 days. Reviews require production or diagnosis, not rereading alone.",
            "Use the sequence: recognize, recall, explain, guided execution, independent execution, transfer, delayed retention.",
            "For each defect, record symptom, mistaken model, minimal reproduction, root cause, fix, regression test, and prevention rule.",
            "Every fourth week is consolidation: no new library, one integration task, one cold diagnostic, one code review, and backlog repair.",
        ],
        "ai_use_policy": [
            "Level 0: no AI for diagnostics, delayed retrieval, and final gates.",
            "Level 1: explanations, questions, and feedback without code generation.",
            "Level 2: hints and bounded suggestions after the learner writes the contract and tests.",
            "Level 3: sandboxed edits with diff review, command allowlists, no secrets, and independent verification.",
            "Level 4: constrained agent execution only after the learner can specify, review, test, debug, and roll back the same work.",
            "Never accept a dependency, command, metric, security claim, or source solely because an assistant proposed it.",
        ],
        "units": units,
        "glossary": [
            {"term": "Behavior contract", "definition": "A precise statement of inputs, outputs, invariants, errors, side effects, and acceptance evidence."},
            {"term": "Independent oracle", "definition": "Expected behavior derived independently from the implementation being tested."},
            {"term": "Reproducibility", "definition": "Regenerating a result from declared data, code, environment, configuration, and randomness."},
            {"term": "Data leakage", "definition": "Information entering training that would not legitimately be available at deployment or within the training partition."},
            {"term": "Baseline", "definition": "A simple reference strategy that a more complex system must meaningfully improve upon."},
            {"term": "Calibration", "definition": "Agreement between predicted probabilities and observed outcome frequencies."},
            {"term": "Least privilege", "definition": "Granting only the files, commands, network, credentials, and time required for a task."},
            {"term": "Model card", "definition": "A report of intended use, evidence, limitations, risks, and maintenance requirements."},
        ],
        "assessment": {
            "overview": "Assessment is cumulative and evidence-based: frequent retrieval and debugging, independent unit gates, five integrated projects, delayed retention, and a final responsible-ML defense.",
            "task_types": ["closed-book concept retrieval", "small implementation from a written specification", "test-oracle design", "seeded-fault diagnosis", "code and dependency review", "clean-environment reproduction", "cumulative project defense", "delayed transfer task"],
            "formative": "Section retrieval, explain-back, implementation drills, tests, code reviews, and fault diagnosis.",
            "unit_gate": "One cold no-AI production task, one live explanation, one seeded-fault repair, and one delayed retention check.",
            "portfolio": "Five cumulative projects with clean reproduction, tests, decision logs, limitations, and maintenance evidence.",
            "final": "Responsible ML capstone plus independent architecture explanation, end-to-end trace, live change, fault repair, and prohibited-use analysis.",
            "mastery_rule": "Assistant-supported success is practice evidence only. A gate passes after independent execution, transfer, and delayed retention.",
        },
    }
    write_json(course_dir / "study_package.json", package)
    return course_dir


def main() -> int:
    built = [build_german(), build_python()]
    for path in built:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
