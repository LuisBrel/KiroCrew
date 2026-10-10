"""Course factory: any course's sources -> study_package contract -> gated offline HTML guide.

The factory chains the protocol's own steps; it adds no second extractor or renderer:

1. intake   ``tools/course_intake.py``  (PDF, DOCX, PPTX, MD, TXT, HTML, ZIP; media via transcript)
2. brief    ``brief.write_brief``      what the MODEL must write, from the intake corpus
3. model    a model writes ``input/<slug>/study_package.json``; the factory never invents it
4. validate ``validation.validate_contract`` (the contract validator; partial when a library is missing)
5. build    ``tools/build_docs.py`` ``html_main`` (the same build as ``aion course build``)
6. gates    ``gates.run_gates``: coverage, structure, priorities, exam signals, diagrams, method cards

``quality.scorecard`` (``aion course quality <slug>``) runs those six gates plus the rubric of
``skills/course-factory/references/quality-rulebook.md`` and names a fix for every miss.

CLI: ``python aion.py course factory|gates|quality <slug>``
(``tools/course_factory/pipeline.py``).  ``UNIVERSITY_ROOT`` moves ``input/`` and ``output/``.
"""
from __future__ import annotations

__all__ = ["GATES", "STAGES"]

#: Stage order of ``aion course factory``.
STAGES = ("intake", "brief", "validate", "build", "gates")
#: Gate order; every gate answers pass or fail with a reason (method_cards may say not-available).
GATES = ("coverage", "structure", "priorities", "exam_signals", "diagrams", "method_cards")
