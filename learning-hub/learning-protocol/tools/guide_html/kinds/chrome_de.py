"""German reader chrome: English guide labels -> German, used when the reader picks "Deutsch".

Only exact label strings are swapped, and only on elements that carry no atom, so contract text is
never changed (the coverage gate reads the file as written; the swap happens in the browser).
"""

CHROME_DE = {
    # page chrome
    "Contents": "Inhalt", "Print": "Drucken", "Skip to the lessons": "Zu den Lektionen",
    "Filter lessons": "Lektionen filtern", "Glossary": "Glossar", "About this guide": "Über diesen Leitfaden",
    "Done": "Erledigt", "Unit": "Einheit", "More": "Mehr", "Theme": "Design", "auto": "automatisch",
    "light": "hell", "dark": "dunkel", "View": "Ansicht", "Full guide": "Ganzer Leitfaden",
    "Grammar companion": "Grammatik-Begleiter", "Programme": "Programm", "Overview": "Übersicht",
    "lessons done": "Lektionen erledigt", "of": "von",
    # question and solution chrome
    "Hint": "Tipp", "Answer": "Lösung", "Why": "Warum", "Example": "Beispiel", "Common mistake": "Typischer Fehler",
    "Worked solution": "Lösungsweg", "Check yourself": "Selbstkontrolle", "Priority": "Priorität",
    "Text version of the diagram": "Textfassung der Abbildung", "What it shows": "Was es zeigt",
    "Read the diagram": "Abbildung lesen", "Enlarge": "Vergrößern", "Close": "Schließen",
    "Step": "Schritt", "What you do": "Was du tust", "What you write": "Was du schreibst",
    "Work": "Rechnung", "Reason": "Begründung", "Next step": "Nächster Schritt", "Show all": "Alle zeigen",
    # lesson labels (learner_view.LABELS)
    "In short": "Kurz gesagt", "Intuition": "Intuition", "Explanation": "Erklärung",
    "Why it matters": "Warum es wichtig ist", "How to recognise it": "Woran man es erkennt",
    "Choosing the method": "Die Methode wählen", "Keep in mind": "Beachte", "Connections": "Zusammenhänge",
    "Key points": "Kernpunkte", "Exam signal": "Prüfungshinweis", "Why it is a priority": "Warum es Priorität hat",
    "Can-do goals": "Kann-Ziele", "Definitions": "Definitionen", "Formulas": "Formeln", "Procedure": "Vorgehen",
    "Comparisons": "Vergleiche", "Forms": "Formen", "Vocabulary": "Wortschatz", "Core vocabulary": "Kernwortschatz",
    "Dialogues": "Dialoge", "Pronunciation": "Aussprache", "Worked examples": "Musterbeispiele",
    "Watch out": "Achtung", "How to avoid it": "So vermeidest du es", "Misconceptions": "Typische Irrtümer",
    "Misconception": "Irrtum", "Correction": "Korrektur", "Studio": "Studio", "Try it": "Üben",
    "Recall": "Wiederholen", "Knowledge gate": "Wissensschwelle", "Projects": "Projekte",
    "In this unit": "In dieser Einheit", "Unit self-test": "Selbsttest der Einheit", "Diagrams": "Abbildungen",
    "Difficulty": "Schwierigkeit", "Type": "Typ", "Meaning": "Bedeutung", "Translation": "Übersetzung",
    "Word class": "Wortart", "Gender": "Genus", "Plural": "Plural", "Principal parts": "Stammformen",
    "Auxiliary": "Hilfsverb", "Government": "Rektion", "Note": "Hinweis", "Level": "Niveau",
    "Present (3rd sg.)": "Präsens (3. Sg.)", "Preterite (3rd sg.)": "Präteritum (3. Sg.)",
    "Genitive sg.": "Genitiv Sg.", "Inflection": "Flexion", "Comparative": "Komparativ",
    "Superlative": "Superlativ", "Article": "Artikel", "Reflexivity": "Reflexivität",
    "Separability": "Trennbarkeit", "Verb role": "Verbfunktion", "Sense": "Bedeutungsnuance",
    "Number": "Numerus", "Comparison": "Steigerung", "How to use this guide": "So nutzt du diesen Leitfaden",
    "Check your starting point": "Prüfe deinen Ausgangspunkt", "How to study": "So lernst du",
    "Programme roadmap": "Programmübersicht", "Exam preparation": "Prüfungsvorbereitung",
    "Listening practice": "Hörübungen", "Words you need first": "Wörter, die du zuerst brauchst",
    "Reference": "Nachschlagen", "Transcript": "Transkript", "Listen for": "Achte beim Hören auf",
    "Practice exam": "Übungsprüfung", "Often confused": "Oft verwechselt", "Rubric": "Bewertungsraster",
    "Checklist": "Checkliste", "Rapid recall": "Schnellabfrage", "Exam signals": "Prüfungssignale",
    "Where the marks are": "Wo die Punkte liegen", "Task types": "Aufgabentypen",
    "Question styles": "Fragetypen", "Lexicon": "Wörterverzeichnis", "Patterns": "Muster",
    "Examples": "Beispiele", "Practice": "Übung", "Transfer": "Transfer", "Common error": "Typischer Fehler",
    "Introduction": "Einführung", "Questions": "Fragen",
    # B3 view chrome
    "Full entry": "Ganzer Eintrag", "Find a word": "Wort suchen", "Notes that apply to many words":
    "Hinweise zu vielen Wörtern", "Symbols": "Symbole", "Labels": "Beschriftung", "English": "Englisch",
    "Deutsch": "Deutsch", "Copy": "Kopieren", "Copied": "Kopiert", "Master path": "Lernpfad",
    "Read the program": "Programm lesen", "Predict before you run it": "Vorhersagen, dann ausführen",
    "Run it": "Ausführen", "Compare": "Vergleichen", "Expected output": "Erwartete Ausgabe",
    "Change one thing": "Eine Sache ändern",
    # G3 reading layout (contents pane and width switch)
    "Collapse all": "Alle zuklappen", "Expand all": "Alle aufklappen",
    "Comfortable": "Schmal", "Wide": "Breit", "Full": "Volle Breite",
    "match": "Treffer", "matches": "Treffer",
    "No lesson matches that filter.": "Keine Lektion passt zu diesem Filter.",
}
