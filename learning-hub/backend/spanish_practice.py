"""Authored self-checks for the Spanish Study lesson on past aspect."""
from __future__ import annotations

import re
import unicodedata

COURSE = "spanish"
SECTION = "s-11-3"
RESPONSE_TYPES = ("production", "recognition")
TENSE_LABELS = {"imperfecto": "imperfecto", "indefinido": "indefinido"}

# Each target carries the infinitive shown in production, then the two possible past forms.
TASKS = {
    "library": ("En la biblioteca", (
        ("Antes del apagón, la sala de lectura ya ___ en silencio.", "estar", "estaba", "estuvo", "imperfecto", "Presenta el estado de la sala en el momento anterior al apagón."),
        ("De repente, a las cinco en punto, la luz ___ por completo.", "apagarse", "se apagó", "se apagaba", "indefinido", "Cuenta el cambio puntual de la luz."),
    )),
    "bridge": ("En el tren", (
        ("Aún en camino hacia el puente, el tren ___ despacio.", "avanzar", "avanzaba", "avanzó", "imperfecto", "Presenta el movimiento que ya estaba en curso."),
        ("Justo al llegar al puente, el tren ___ de golpe.", "frenar", "frenó", "frenaba", "indefinido", "Sitúa la frenada en un momento concreto."),
    )),
    "garden": ("En el jardín", (
        ("De pronto, un gato ___ al jardín por encima de la verja.", "saltar", "saltó", "saltaba", "indefinido", "El salto hace avanzar el relato como hecho puntual."),
        ("En ese momento, Julia todavía ___ las plantas, a mitad de su tarea.", "regar", "regaba", "regó", "imperfecto", "El riego ya estaba en curso cuando ocurrió el salto."),
    )),
    "radio": ("Un programa de radio", (
        ("A las ocho en punto, el presentador ___ el programa con un saludo.", "abrir", "abrió", "abría", "indefinido", "Cuenta el inicio del programa como un hecho puntual."),
        ("Mientras tanto, varios vecinos aún ___ en casa, a mitad de su desayuno.", "desayunar", "desayunaban", "desayunaron", "imperfecto", "Describe lo que estaba ocurriendo al empezar el programa."),
    )),
}

_CONTRAST = re.compile(r"\b(?:indefinido|preterit[eo]|pretérito)\b[\s\S]*\bimperfect(?:o)?\b|"
                       r"\bimperfect(?:o)?\b[\s\S]*\b(?:indefinido|preterit[eo]|pretérito)\b|\bpast (?:tense )?aspect\b", re.I)
_PRACTICE = re.compile(r"\b(?:give me|offer me|dame|ponme|propónme)\b[^.!?\n]{0,55}"
                       r"\b(?:scenario|situation|exercise|question|practice|situación|escena|ejercicio|práctica|pregunta)\b|"
                       r"\b(?:quiz me|test me|quiero practicar|ayúdame a practicar|i (?:want|would like) to practice)\b", re.I)
_RECOGNITION = re.compile(r"\b(?:identif(?:y|icar|ique)|label|classify|clasific(?:ar|a)|name|choose|elige|elegir|nombrar)\b"
                           r"[^.!?\n]{0,38}\b(?:tense|tiempo|category|categoría)s?\b", re.I)
_PRODUCTION = re.compile(r"\b(?:conjug\w*|complete|completa|completar|rellen\w*)\b|"
                          r"\b(?:write|escrib\w*)\b[^.!?\n]{0,35}\b(?:forms?|formas?)\b", re.I)
_STAY = re.compile(r"\b(?:solo|solamente) (?:aquí|por (?:el |este )?chat|en (?:el |este )?chat)\b|"
                   r"\bno (?:me )?(?:abras?|ofrezcas?|muestres?) (?:ninguna? |una? )?(?:actividad(?:es)?|tarjetas?)\b|"
                   r"\b(?:sin|no quiero) (?:actividad(?:es)?|tarjetas?) (?:externas?|interactivas?)\b|"
                   r"\b(?:only|just) (?:here|in chat)\b|"
                   r"\b(?:do not|don['’]t) (?:open|offer|show) (?:an? |any |the )?(?:activit(?:y|ies)|cards?)\b", re.I)


def available(course, section):
    return course == COURSE and section == SECTION


def requested_type(message, intent):
    """Recognize the task shape after the caller checks scope and unaided intent."""
    if intent in {"in_chat", "lookup", "recall", "mock", "voice", "project", "worksheet", "walkthrough", "debate"}:
        return None
    if _STAY.search(message) or not _CONTRAST.search(message) or not (intent in {"practice", "quiz"} or _PRACTICE.search(message)):
        return None
    if _RECOGNITION.search(message) and not _PRODUCTION.search(message):
        return "recognition"
    return "production"


def offer(section_title, response_type):
    production = response_type == "production"
    label = "Tense contrast: write the forms" if production else "Tense contrast: identify the tenses"
    return {"activity": label, "objective": section_title, "source": "requested",
            "reason": "Learning Hub supplies a new situation with feedback after your attempt.",
            "success_criterion": "Supply both forms yourself." if production else "Choose the tense for both blanks.",
            "action": {"kind": "start_tense_contrast", "label": label,
                       "params": {"section_id": SECTION, "response_type": response_type}}}


def exercises(course, section):
    if not available(course, section):
        raise KeyError("This lesson has no tense contrast practice")
    return {"activities": [{"id": key, "title": title, "prompts": [{"text": text, "infinitive": infinitive}
                                 for text, infinitive, *_ in prompts]} for key, (title, prompts) in TASKS.items()]}


def _normalized(value):
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def check(course, section, activity, response_type, answers):
    if not available(course, section) or not isinstance(activity, str) or activity not in TASKS:
        raise KeyError("Tense contrast exercise not found in this lesson")
    if response_type not in RESPONSE_TYPES:
        raise ValueError("Choose forms or tense identification")
    _, targets = TASKS[activity]
    if (not isinstance(answers, list) or len(answers) != len(targets)
            or any(not isinstance(answer, str) or not answer.strip() or len(answer) > 60 for answer in answers)):
        raise ValueError("Submit an answer for both prompts")
    typed = [_normalized(answer) for answer in answers]
    if response_type == "recognition" and any(answer not in TENSE_LABELS for answer in typed):
        raise ValueError("Select a tense for both prompts")
    return {"feedback": [
        {"matches": answer == (form if response_type == "production" else tense),
         "alternative_reading": response_type == "production" and answer == alternative,
         "form": form, "tense": TENSE_LABELS[tense], "reason": reason}
        for answer, (_, _, form, alternative, tense, reason) in zip(typed, targets, strict=True)
    ]}
