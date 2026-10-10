"""Offline single-file HTML study guide, rendered from an unchanged ``study_package.json``.

Pipeline (stdlib only)::

    contract --learner_view()--> View --render_guide()--> one self-contained .html
                                   \\--guide_coverage.check(view, html)--> coverage report

* ``learner_view``  F1: ``learner_view(contract, *, course_type)``, ``atoms(view)``.
* ``render``        F3: ``render_guide(view)``, ``render_section(view, section_id)``.
* ``kinds``         F3: ``register(kind, fn)`` for course-type views.
* ``tools/guide_coverage.py``  F4: ``check(view, html)``; its CLI exits 1 on any missing atom.

The text engines ``markdown``, ``mathml``, ``codefmt`` and ``svg`` (F2) are optional: when an
import fails or a call raises, the renderer shows escaped text instead.
"""

__all__ = ["learner_view", "render", "kinds"]
