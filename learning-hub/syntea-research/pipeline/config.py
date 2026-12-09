"""Configuration and canonical directory layout for Syntea Courses Analysis."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

DEFAULT_RESEARCH_ROOT = Path(__file__).resolve().parents[1]


def get_research_root() -> Path:
    env = os.environ.get("SYNTEA_RESEARCH_ROOT")
    return Path(env).expanduser().resolve() if env else DEFAULT_RESEARCH_ROOT


def get_course_dirs(course_name: str, root: Path | None = None) -> dict[str, Path]:
    """Return canonical Courses Analysis subdirectories for a course."""
    base = (root or get_research_root()) / "Courses Analysis" / course_name
    dirs = {
        "root": base,
        "materials": base / "materials",
        "sessions": base / "materials" / "sessions",
        "staging": base / "materials" / ".staging",
        "raw_runs": base / "raw_runs",
        "rubric_probes": base / "rubric_probes",
        "analytics": base / "analytics",
        "quizzes": base / "quizzes",
        "mock_exams": base / "mock_exams",
        "study_loops": base / "study-loops",
        "open_ended_probes": base / "open-ended-probes",
    }
    return dirs


def ensure_course_dirs(course_name: str, root: Path | None = None) -> dict[str, Path]:
    dirs = get_course_dirs(course_name, root)
    for path in dirs.values():
        path.mkdir(parents=True, exist_ok=True)
    return dirs


@dataclass(frozen=True)
class CourseTarget:
    course_name: str
    course_slug: str
    course_code: str


def classify_and_rename_material(original_name: str, course_code: str = "") -> tuple[str, str]:
    """Map a Syntea File Finder label/filename to (category, canonical_filename).

    Preserves clean, human-readable names while ensuring .pdf extension.
    """
    raw = (original_name or "").strip()
    low = raw.lower()
    stem = raw[:-4] if low.endswith(".pdf") else raw
    clean_stem = re.sub(r"[^\w.\-]+", "_", stem).strip("_")

    if "course_book" in low or "course book" in low or "coursebook" in low:
        return "course_book", f"00_{clean_stem}.pdf"
    if "formulary" in low or "formula" in low:
        return "formulary", f"01_{clean_stem}.pdf"
    if "review book" in low or "review_book" in low:
        return "review_book", f"02_{clean_stem}.pdf"
    if "practice exam" in low or "practice_exam" in low:
        return "practice_exam", f"03_{clean_stem}.pdf"
    if "mastersolution" in low or "master solution" in low:
        return "mastersolution", f"04_{clean_stem}.pdf"
    session_m = re.search(r"session\s*0*(\d+)", low)
    if session_m:
        num = int(session_m.group(1))
        prefix = f"{course_code}_" if course_code and course_code.lower() not in low else ""
        return "session", f"sessions/Session_{num:02d}_{prefix}{clean_stem}.pdf"
    return "other", f"{clean_stem}.pdf"


@dataclass(frozen=True)
class SynteaCourse:
    """One Syntea course and where it lives in Learning Hub."""
    slug: str            # Learning Hub course id (backend/course_catalog.py)
    code: str            # Syntea / IU course code
    folder: str          # Courses Analysis/<folder>  (no ':' or '/')
    syntea_name: str     # the name shown in Syntea's course picker and header
    study_folder: str    # learning-protocol/input/<study_folder>/study_package.json


#: Courses already harvested. Add a new course here (or pass --code/--folder/--syntea-name on the CLI).
SYNTEA_COURSES: dict[str, SynteaCourse] = {c.slug: c for c in (
    SynteaCourse("statistics", "DLBDSSPDS01-01", "Statistics - Probability and Descriptive Statistics",
                 "Statistics - Probability and Descriptive Statistics", "statistics"),
    SynteaCourse("python", "DLBDSIPWP01", "Introduction to Programming with Python",
                 "Introduction to Programming with Python", "python_zero_to_ml_ai"),
    SynteaCourse("cloud-computing", "DLBDSCC01", "Cloud Computing", "Cloud Computing", "cloud_computing"),
    SynteaCourse("oop-functional-python", "DLBDSOOFPP01", "Object Oriented and Functional Programming with Python",
                 "Object Oriented and Functional Programming with Python", "oop_functional_python"),
    SynteaCourse("math-analysis", "DLBDSMFC01", "Mathematics - Analysis", "Mathematics: Analysis", "math_analysis"),
)}


def resolve_course(slug: str, *, code: str = "", folder: str = "", syntea_name: str = "", study_folder: str = "") -> SynteaCourse:
    """The registered course, with any CLI overrides; a new course needs code, folder and syntea_name."""
    known = SYNTEA_COURSES.get(slug)
    if known is None and not (code and folder and syntea_name):
        raise SystemExit(f"Unknown course {slug!r}: pass --code, --folder and --syntea-name (or add it to SYNTEA_COURSES)")
    base = known or SynteaCourse(slug, code, folder, syntea_name, study_folder or slug.replace("-", "_"))
    return SynteaCourse(slug, code or base.code, folder or base.folder, syntea_name or base.syntea_name,
                        study_folder or base.study_folder)
