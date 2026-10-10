"""Small shared data contracts used by integration scripts."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CoursePaths:
    root: Path
    slug: str

    @property
    def input_dir(self) -> Path:
        return self.root / "input" / self.slug

    @property
    def output_dir(self) -> Path:
        return self.root / "output" / self.slug

    @property
    def assets_dir(self) -> Path:
        return self.output_dir / "assets"

    @property
    def content_contract(self) -> Path:
        return self.input_dir / "study_package.json"

    @property
    def course_project(self) -> Path:
        return self.input_dir / "COURSE_PROJECT.md"
