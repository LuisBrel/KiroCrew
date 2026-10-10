#!/usr/bin/env python3
"""Localizable UI labels for generated documents.

Every fixed piece of reader-facing chrome the DOCX builder emits (headings such as
"Learning objectives", callout captions such as "Watch out", table headers such as
"Why this step") is looked up here by a stable key, so a course authored in another
language renders its scaffolding in that language instead of hard-coded English.

Resolution order for a label:
  1. ``meta.labels`` in the study package (per-course override, highest priority)
  2. the table for ``meta.language`` (matched on the primary subtag, e.g. ``de`` for
     ``de-DE``)
  3. the English table (``en``) as the universal fallback

English is always complete; other languages need only supply the keys they translate,
and any missing key silently falls back to English. This keeps a partially translated
course renderable rather than failing or showing empty chrome.
"""

from __future__ import annotations

import re
from typing import Mapping


# ---------------------------------------------------------------------------
# English is the canonical, COMPLETE set of keys. Every other language table is
# checked against these keys by the test suite, and any key it omits falls back
# to the English string below.
# ---------------------------------------------------------------------------
EN: dict[str, str] = {
    # document subtitles / kickers
    "kicker_study_pack": "UNIVERSITY COURSE STUDY PACK",
    "kicker_workbook": "PRACTICE & SOLUTIONS COMPANION",
    "subtitle_study_guide": "Complete Study Guide",
    "subtitle_workbook": "Worked Examples & Practice Workbook",
    "subtitle_revision": "Active Recall and Revision Companion",
    "subtitle_assessment": "Assessment Companion",
    "whats_inside": "What's inside",
    # navigation / front matter
    "interactive_index": "Interactive Index",
    "back_to_contents": "Back to interactive index",
    "index_hint": (
        "Click any unit or section below to jump there. Word's Navigation pane also "
        "follows the same real heading structure."
    ),
    "how_to_use_guide": "How to Use This Guide",
    "how_to_use_workbook": "How to Use This Workbook",
    "how_to_use_companion": "How to Use This Companion",
    "source_policy": "Source policy",
    "glossary": "Glossary",
    "term": "Term",
    "definition": "Definition",
    "sources": "Sources",
    # unit / section teaching chrome
    "unit": "Unit",
    "learning_objectives": "Learning objectives",
    "unit_learning_route": "Unit learning route",
    "section": "Section",
    "focus": "Focus",
    "evidence_of_learning": "Evidence of learning",
    "evidence_explain": "Independent explanation + retrieval check",
    "evidence_practice": "Independent practice + correction",
    "evidence_execution": "Predict → run → explain → modify",
    "evidence_cando": "Can-do performance + changed-context use",
    "unit_priority": "Unit priority",
    "assessment_priority": "Assessment priority",
    "intuition": "Intuition",
    "why_it_matters": "Why it matters",
    "in_depth": "In depth",
    "connections": "Connections",
    "recognition": "How to recognize this method",
    "method_selection": "Method selection",
    "before_you_calculate": "Before you calculate",
    "check_first": "Check first",
    "core_definitions": "Core definitions",
    "what_you_need_to_know": "What you need to know",
    "formula_and_notation": "Formula and notation",
    "meaning_when_to_use": "Meaning and when to use it",
    "symbol": "Symbol",
    "meaning": "Meaning",
    "exam_sheet_procedure": "Exam-sheet procedure - exactly what to do and write",
    "proc_step": "Step",
    "proc_action": "What you do",
    "proc_write": "What you write",
    "common_misconceptions": "Common misconceptions",
    "misconception": "Misconception",
    "in_fact": "In fact",
    "lose_marks_alerts": "Lose-marks alerts",
    "watch_out": "Watch out",
    "how_to_avoid": "How to avoid it",
    "exam_sheet_checklist": "Exam-sheet checklist",
    "good_practice": "Good practice",
    "quick_retrieval_check": "Quick retrieval check",
    "self_test_suffix": "self-test",
    # worked examples / workbook
    "worked": "Worked",
    "worked_examples": "Worked examples",
    "worked_example": "Worked example",
    "example": "Example",
    "level": "Level",
    "final_answer": "Final answer",
    "full_solutions_in": "full solutions in",
    "exam_style_question": "Exam-style question",
    "clues_in_wording": "Clues hidden in the wording",
    "plan_before_writing": "Plan before writing",
    "knowns": "Knowns",
    "worked_solution": "Worked solution",
    "calculator_computation": "Calculator / computation",
    "verified_with": "Verified with",
    "exam_good_practice": "Exam-sheet good practice",
    "steps_num": "#",
    "steps_working": "Working",
    "steps_why": "Why this step",
    "practice_problems": "Practice problems (try before checking)",
    "hint": "Hint",
    "practice_answers": "Practice answers",
    "best_use": "Best use",
    # difficulty words (used in headings; the router still keys on the English stems)
    "easy": "Easy",
    "medium": "Medium",
    "hard": "Hard",
    # revision companion
    "confidence_scale_label": "Confidence scale",
    "confidence_scale": "Not yet → Partial → Secure",
    "mixed_unit_check": "Mixed unit check",
    "answer": "Answer",
    "model_answer": "Model answer",
    "trap_check": "Trap check",
    "state_formula": "State and explain the formula",
    # assessment companion
    "assessment_preparation": "Preparation",
    "official_signals": "What the official materials signal",
    "task_types": "Task types to practise",
    "where_to_focus": "Where to focus",
    "practice_formats": "Practice formats",
    "commonly_confused": "Commonly confused concepts",
    "concept_a": "Concept A",
    "concept_b": "Concept B",
    "decision_rule": "Decision rule",
    "rubric_self_review": "Rubric-aligned self-review",
    "criterion": "Criterion",
    "weight": "Weight",
    "excellent_work": "Excellent work",
    "final_check": "Final check",
    "final_checklist": "Final checklist",
    "rapid_recall": "Rapid recall",
    "assessment_focus_recall": "Assessment Focus and Rapid Recall",
    "evidence_priority_areas": "Evidence-backed priority areas",
    # language courses (course_type == "language")
    "vocabulary": "Vocabulary",
    "term_source": "Word / phrase",
    "term_target": "Meaning",
    "term_pos": "Type",
    "term_gender": "Gender / article",
    "term_forms": "Forms",
    "term_example": "Example sentence",
    "term_notes": "Notes",
    "dialogues": "Dialogues",
    "dialogue_translation": "Translation",
    "grammar_paradigm": "Grammar paradigm",
    "conjugation": "Conjugation / declension",
    "pronunciation": "Pronunciation",
    "cando": "Can-do goals",
    "practice_language": "Speaking & writing practice",
    # figures
    "missing_figure": "Missing figure",
    "figure_error": "Figure error",
    # long guidance bodies (localized; a contract may override via its own fields)
    "source_policy_body": (
        "The official course book controls unit order and terminology. Assessment priority "
        "appears only where the source package provides evidence."
    ),
    "workbook_how_to_body": (
        "Attempt each example on paper before reading the solution. Each solution is a "
        "compact marking-scheme table: the Working column is what you write, the Why "
        "column is the method mark an examiner awards. Examples are grouped Easy, then "
        "Medium, then Hard so difficulty builds. Finish each section with the unsolved "
        "practice problems, then check the answers at the end of that section."
    ),
    "workbook_best_use_body": (
        "Cover the Why column and re-derive each line, then use the practice problems "
        "as unseen exam questions."
    ),
    "revision_how_to_body": (
        "Attempt each question without looking at the answer. Mark it Not yet, Partial, or "
        "Secure. Revisit the matching study-guide section whenever your answer misses a "
        "definition, mechanism, limitation, or application."
    ),
    "assessment_overview_body": (
        "Use the evidence-backed priorities and practice formats below. Do not treat "
        "unsupported predictions as official assessment information."
    ),
    # prompt box (kept English-agnostic phrasing where possible)
    "prompt_copy_into": "Copy into any AI",
    "prompt_try": "Try",
    "prompt_commands": (
        '"Teach me from zero"  |  "Focus on section ..."  |  "Practice only"  |  '
        '"Test me"  |  "Use Socratic mode"'
    ),
}


# ---------------------------------------------------------------------------
# Partial translations. Only the keys that differ from English need to appear;
# everything else falls back. Contributors can extend these tables freely.
# ---------------------------------------------------------------------------
DE: dict[str, str] = {
    "kicker_study_pack": "UNIVERSITÄTSKURS-LERNPAKET",
    "kicker_workbook": "ÜBUNGS- & LÖSUNGSBEGLEITER",
    "subtitle_study_guide": "Vollständiger Lernleitfaden",
    "subtitle_workbook": "Übungs- und Lösungsheft",
    "subtitle_revision": "Begleiter für aktives Wiederholen",
    "subtitle_assessment": "Prüfungsbegleiter",
    "whats_inside": "Inhalt",
    "interactive_index": "Interaktives Inhaltsverzeichnis",
    "back_to_contents": "Zurück zum Inhaltsverzeichnis",
    "index_hint": (
        "Klicken Sie auf eine Einheit oder einen Abschnitt, um dorthin zu springen. "
        "Der Navigationsbereich von Word folgt derselben Überschriftenstruktur."
    ),
    "how_to_use_guide": "So verwenden Sie diesen Leitfaden",
    "how_to_use_workbook": "So verwenden Sie dieses Übungsheft",
    "how_to_use_companion": "So verwenden Sie diesen Begleiter",
    "source_policy": "Quellenrichtlinie",
    "glossary": "Glossar",
    "term": "Begriff",
    "definition": "Definition",
    "sources": "Quellen",
    "unit": "Einheit",
    "learning_objectives": "Lernziele",
    "unit_learning_route": "Lernweg der Einheit",
    "section": "Abschnitt",
    "focus": "Schwerpunkt",
    "evidence_of_learning": "Lernnachweis",
    "evidence_explain": "Eigenständige Erklärung + Abrufcheck",
    "evidence_practice": "Eigenständige Übung + Korrektur",
    "evidence_execution": "Vorhersagen → ausführen → erklären → verändern",
    "evidence_cando": "Kann-Leistung + Anwendung im veränderten Kontext",
    "unit_priority": "Priorität der Einheit",
    "assessment_priority": "Prüfungspriorität",
    "intuition": "Intuition",
    "why_it_matters": "Warum es wichtig ist",
    "in_depth": "Vertiefung",
    "connections": "Verbindungen",
    "recognition": "So erkennen Sie diese Methode",
    "method_selection": "Methodenwahl",
    "before_you_calculate": "Vor dem Rechnen",
    "check_first": "Zuerst prüfen",
    "core_definitions": "Kerndefinitionen",
    "what_you_need_to_know": "Das müssen Sie wissen",
    "formula_and_notation": "Formel und Notation",
    "meaning_when_to_use": "Bedeutung und Anwendung",
    "symbol": "Symbol",
    "meaning": "Bedeutung",
    "exam_sheet_procedure": "Prüfungsablauf - genau was zu tun und zu schreiben ist",
    "proc_step": "Schritt",
    "proc_action": "Was Sie tun",
    "proc_write": "Was Sie schreiben",
    "common_misconceptions": "Häufige Missverständnisse",
    "misconception": "Missverständnis",
    "in_fact": "Tatsächlich",
    "lose_marks_alerts": "Punktverlust-Warnungen",
    "watch_out": "Achtung",
    "how_to_avoid": "So vermeiden Sie es",
    "exam_sheet_checklist": "Prüfungs-Checkliste",
    "good_practice": "Bewährte Praxis",
    "quick_retrieval_check": "Schnelle Abfrage",
    "self_test_suffix": "Selbsttest",
    "worked": "Gelöst",
    "worked_examples": "Gelöste Beispiele",
    "worked_example": "Gelöstes Beispiel",
    "example": "Beispiel",
    "level": "Niveau",
    "final_answer": "Endergebnis",
    "full_solutions_in": "vollständige Lösungen in",
    "exam_style_question": "Prüfungsähnliche Aufgabe",
    "clues_in_wording": "Versteckte Hinweise im Text",
    "plan_before_writing": "Vor dem Schreiben planen",
    "knowns": "Gegeben",
    "worked_solution": "Ausgearbeitete Lösung",
    "calculator_computation": "Taschenrechner / Berechnung",
    "verified_with": "Verifiziert mit",
    "exam_good_practice": "Gute Prüfungspraxis",
    "steps_num": "#",
    "steps_working": "Rechnung",
    "steps_why": "Begründung",
    "practice_problems": "Übungsaufgaben (erst selbst versuchen)",
    "hint": "Hinweis",
    "practice_answers": "Lösungen der Übungen",
    "best_use": "Beste Nutzung",
    "easy": "Leicht",
    "medium": "Mittel",
    "hard": "Schwer",
    "confidence_scale_label": "Vertrauensskala",
    "confidence_scale": "Noch nicht → Teilweise → Sicher",
    "mixed_unit_check": "Gemischte Einheitsprüfung",
    "answer": "Antwort",
    "model_answer": "Musterlösung",
    "trap_check": "Fallen-Check",
    "state_formula": "Nennen und erklären Sie die Formel",
    "assessment_preparation": "Vorbereitung",
    "official_signals": "Was die offiziellen Materialien signalisieren",
    "task_types": "Zu übende Aufgabentypen",
    "where_to_focus": "Worauf konzentrieren",
    "practice_formats": "Übungsformate",
    "commonly_confused": "Häufig verwechselte Konzepte",
    "concept_a": "Konzept A",
    "concept_b": "Konzept B",
    "decision_rule": "Entscheidungsregel",
    "rubric_self_review": "Bewertungsraster-Selbstprüfung",
    "criterion": "Kriterium",
    "weight": "Gewichtung",
    "excellent_work": "Ausgezeichnete Arbeit",
    "final_check": "Abschlussprüfung",
    "final_checklist": "Abschluss-Checkliste",
    "rapid_recall": "Schnelles Abrufen",
    "assessment_focus_recall": "Prüfungsschwerpunkt und schnelles Abrufen",
    "evidence_priority_areas": "Belegte Schwerpunktbereiche",
    "vocabulary": "Wortschatz",
    "term_source": "Wort / Ausdruck",
    "term_target": "Bedeutung",
    "term_pos": "Wortart",
    "term_gender": "Genus / Artikel",
    "term_forms": "Formen",
    "term_example": "Beispielsatz",
    "term_notes": "Anmerkungen",
    "dialogues": "Dialoge",
    "dialogue_translation": "Übersetzung",
    "grammar_paradigm": "Grammatikparadigma",
    "conjugation": "Konjugation / Deklination",
    "pronunciation": "Aussprache",
    "cando": "Kann-Ziele",
    "practice_language": "Sprech- und Schreibübungen",
    "missing_figure": "Fehlende Abbildung",
    "figure_error": "Abbildungsfehler",
    "source_policy_body": (
        "Das offizielle Kursbuch bestimmt die Reihenfolge der Einheiten und die "
        "Terminologie. Prüfungsprioritäten erscheinen nur dort, wo die Quellen sie belegen."
    ),
    "workbook_how_to_body": (
        "Versuchen Sie jedes Beispiel zuerst auf Papier, bevor Sie die Lösung lesen. Jede "
        "Lösung ist eine kompakte Bewertungstabelle: die Spalte „Rechnung“ ist, was Sie "
        "schreiben, die Spalte „Begründung“ ist der Methodenpunkt. Beispiele sind nach "
        "Leicht, Mittel und Schwer geordnet. Bearbeiten Sie am Ende jedes Abschnitts die "
        "Übungsaufgaben und prüfen Sie die Lösungen."
    ),
    "workbook_best_use_body": (
        "Decken Sie die Spalte „Begründung“ ab und leiten Sie jede Zeile neu her; nutzen "
        "Sie die Übungsaufgaben dann als ungesehene Prüfungsfragen."
    ),
    "revision_how_to_body": (
        "Beantworten Sie jede Frage, ohne die Antwort anzusehen. Bewerten Sie sich mit Noch "
        "nicht, Teilweise oder Sicher. Wiederholen Sie den passenden Abschnitt, wenn Ihrer "
        "Antwort eine Definition, ein Mechanismus, eine Grenze oder eine Anwendung fehlt."
    ),
    "assessment_overview_body": (
        "Nutzen Sie die belegten Prioritäten und Übungsformate unten. Behandeln Sie "
        "unbelegte Vorhersagen nicht als offizielle Prüfungsinformationen."
    ),
    "prompt_copy_into": "In eine beliebige KI kopieren",
    "prompt_try": "Versuchen Sie",
}

ES: dict[str, str] = {
    "kicker_study_pack": "PAQUETE DE ESTUDIO DEL CURSO",
    "kicker_workbook": "COMPAÑERO DE PRÁCTICA Y SOLUCIONES",
    "subtitle_study_guide": "Guía de estudio completa",
    "subtitle_workbook": "Cuaderno de ejemplos resueltos y práctica",
    "subtitle_revision": "Compañero de repaso y recuerdo activo",
    "subtitle_assessment": "Compañero de evaluación",
    "whats_inside": "Contenido",
    "interactive_index": "Índice interactivo",
    "back_to_contents": "Volver al índice interactivo",
    "index_hint": (
        "Haga clic en cualquier unidad o sección para ir allí. El panel de navegación "
        "de Word sigue la misma estructura de títulos."
    ),
    "how_to_use_guide": "Cómo usar esta guía",
    "how_to_use_workbook": "Cómo usar este cuaderno",
    "how_to_use_companion": "Cómo usar este compañero",
    "source_policy": "Política de fuentes",
    "glossary": "Glosario",
    "term": "Término",
    "definition": "Definición",
    "sources": "Fuentes",
    "unit": "Unidad",
    "learning_objectives": "Objetivos de aprendizaje",
    "unit_priority": "Prioridad de la unidad",
    "assessment_priority": "Prioridad de evaluación",
    "intuition": "Intuición",
    "why_it_matters": "Por qué importa",
    "in_depth": "En profundidad",
    "connections": "Conexiones",
    "recognition": "Cómo reconocer este método",
    "method_selection": "Selección de método",
    "before_you_calculate": "Antes de calcular",
    "check_first": "Comprueba primero",
    "core_definitions": "Definiciones clave",
    "what_you_need_to_know": "Lo que necesitas saber",
    "formula_and_notation": "Fórmula y notación",
    "meaning_when_to_use": "Significado y cuándo usarla",
    "symbol": "Símbolo",
    "meaning": "Significado",
    "exam_sheet_procedure": "Procedimiento de examen: exactamente qué hacer y escribir",
    "proc_step": "Paso",
    "proc_action": "Qué haces",
    "proc_write": "Qué escribes",
    "common_misconceptions": "Errores comunes",
    "misconception": "Concepto erróneo",
    "in_fact": "En realidad",
    "lose_marks_alerts": "Alertas de pérdida de puntos",
    "watch_out": "Cuidado",
    "how_to_avoid": "Cómo evitarlo",
    "exam_sheet_checklist": "Lista de verificación de examen",
    "good_practice": "Buena práctica",
    "quick_retrieval_check": "Comprobación rápida",
    "self_test_suffix": "autoevaluación",
    "worked": "Resuelto",
    "worked_examples": "Ejemplos resueltos",
    "worked_example": "Ejemplo resuelto",
    "example": "Ejemplo",
    "level": "Nivel",
    "final_answer": "Respuesta final",
    "full_solutions_in": "soluciones completas en",
    "exam_style_question": "Pregunta tipo examen",
    "clues_in_wording": "Pistas ocultas en el enunciado",
    "plan_before_writing": "Planifica antes de escribir",
    "knowns": "Datos",
    "worked_solution": "Solución desarrollada",
    "calculator_computation": "Calculadora / cálculo",
    "verified_with": "Verificado con",
    "exam_good_practice": "Buena práctica de examen",
    "steps_num": "#",
    "steps_working": "Desarrollo",
    "steps_why": "Justificación",
    "practice_problems": "Problemas de práctica (inténtalo antes de mirar)",
    "hint": "Pista",
    "practice_answers": "Respuestas de práctica",
    "best_use": "Mejor uso",
    "easy": "Fácil",
    "medium": "Medio",
    "hard": "Difícil",
    "confidence_scale_label": "Escala de confianza",
    "confidence_scale": "Aún no → Parcial → Seguro",
    "mixed_unit_check": "Comprobación mixta de la unidad",
    "answer": "Respuesta",
    "model_answer": "Respuesta modelo",
    "trap_check": "Comprobación de trampas",
    "state_formula": "Enuncia y explica la fórmula",
    "assessment_preparation": "Preparación",
    "official_signals": "Lo que señalan los materiales oficiales",
    "task_types": "Tipos de tarea para practicar",
    "where_to_focus": "Dónde centrarse",
    "practice_formats": "Formatos de práctica",
    "commonly_confused": "Conceptos que se confunden",
    "concept_a": "Concepto A",
    "concept_b": "Concepto B",
    "decision_rule": "Regla de decisión",
    "rubric_self_review": "Autoevaluación según la rúbrica",
    "criterion": "Criterio",
    "weight": "Peso",
    "excellent_work": "Trabajo excelente",
    "final_check": "Comprobación final",
    "final_checklist": "Lista final",
    "rapid_recall": "Recuerdo rápido",
    "assessment_focus_recall": "Enfoque de evaluación y recuerdo rápido",
    "evidence_priority_areas": "Áreas prioritarias con evidencia",
    "vocabulary": "Vocabulario",
    "term_source": "Palabra / frase",
    "term_target": "Significado",
    "term_pos": "Tipo",
    "term_gender": "Género / artículo",
    "term_forms": "Formas",
    "term_example": "Frase de ejemplo",
    "term_notes": "Notas",
    "dialogues": "Diálogos",
    "dialogue_translation": "Traducción",
    "grammar_paradigm": "Paradigma gramatical",
    "conjugation": "Conjugación / declinación",
    "pronunciation": "Pronunciación",
    "cando": "Objetivos comunicativos",
    "practice_language": "Práctica oral y escrita",
    "missing_figure": "Figura no encontrada",
    "figure_error": "Error de figura",
    "source_policy_body": (
        "El libro oficial del curso controla el orden de las unidades y la terminología. "
        "La prioridad de evaluación aparece solo donde las fuentes la respaldan."
    ),
    "workbook_how_to_body": (
        "Intenta cada ejemplo en papel antes de leer la solución. Cada solución es una "
        "tabla compacta: la columna Desarrollo es lo que escribes y la columna "
        "Justificación es el punto de método. Los ejemplos se agrupan en Fácil, Medio y "
        "Difícil. Termina cada sección con los problemas de práctica y revisa las respuestas."
    ),
    "workbook_best_use_body": (
        "Tapa la columna Justificación y vuelve a derivar cada línea; luego usa los "
        "problemas de práctica como preguntas de examen no vistas."
    ),
    "revision_how_to_body": (
        "Responde cada pregunta sin mirar la respuesta. Márcala como Aún no, Parcial o "
        "Seguro. Repasa la sección correspondiente cuando a tu respuesta le falte una "
        "definición, un mecanismo, una limitación o una aplicación."
    ),
    "assessment_overview_body": (
        "Usa las prioridades con evidencia y los formatos de práctica de abajo. No trates "
        "las predicciones sin respaldo como información oficial de evaluación."
    ),
    "prompt_copy_into": "Copia en cualquier IA",
    "prompt_try": "Prueba",
}

_TABLES: dict[str, dict[str, str]] = {"en": EN, "de": DE, "es": ES}


def _primary_subtag(language: str) -> str:
    """Return the primary language subtag: 'de-DE' -> 'de', 'English' -> 'en'."""
    value = str(language or "").strip().lower()
    if not value:
        return "en"
    # Accept full names as a convenience for hand-authored contracts.
    aliases = {
        "english": "en", "german": "de", "deutsch": "de",
        "spanish": "es", "español": "es", "espanol": "es",
    }
    if value in aliases:
        return aliases[value]
    return re.split(r"[-_ ]", value, maxsplit=1)[0]


class Labels:
    """Resolve a label key to text for one course's language, with overrides."""

    def __init__(self, language: str = "en",
                 overrides: Mapping[str, str] | None = None):
        self.language = language
        subtag = _primary_subtag(language)
        self.table = _TABLES.get(subtag, EN)
        self.overrides = dict(overrides or {})

    def get(self, key: str, default: str | None = None) -> str:
        if key in self.overrides:
            return self.overrides[key]
        if key in self.table:
            return self.table[key]
        if key in EN:
            return EN[key]
        return default if default is not None else key

    # Callable sugar so builder code can write ``L("watch_out")``.
    __call__ = get


def labels_for(meta: Mapping) -> Labels:
    """Build a Labels resolver from a study package's meta block."""
    meta = meta or {}
    return Labels(
        language=str(meta.get("language", "en")),
        overrides=meta.get("labels") if isinstance(meta.get("labels"), dict) else None,
    )
