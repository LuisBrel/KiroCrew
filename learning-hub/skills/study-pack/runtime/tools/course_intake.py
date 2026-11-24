#!/usr/bin/env python3
"""Create a complete, auditable source manifest and text corpus for one course."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.gen_utils import get_assets_dir, get_course_path, list_available_courses
from tools.gen_utils import resolve_course_dir, default_pack_dir, pack_assets_dir
from tools.archive_sources import GENERATED_DIRS, GENERATED_FILES, materialize_archive

IGNORED_DIRS = {
    ".git", ".study_cache", "__pycache__", "study_outputs", "generated",
    "node_modules", ".venv", "venv",
}
IGNORED_FILES = {".DS_Store", "study_package.json", "study_content.py", "method_cards.json"}
IGNORED_DIRS |= GENERATED_DIRS
IGNORED_FILES |= GENERATED_FILES | {"source_intake.json", "source_coverage.json"}
TEXT_EXTS = {".txt", ".md"}
HTML_EXTS = {".html", ".htm"}
MEDIA_EXTS = {".mp4", ".mov", ".m4v", ".mkv", ".mp3", ".m4a", ".wav"}
SUPPORTED_EXTS = TEXT_EXTS | HTML_EXTS | {".pdf", ".docx", ".pptx", ".zip"} | MEDIA_EXTS
#: Third-party library each binary format needs (import name -> the library to name in the
#: message). A missing one marks that source ``missing_dependency``; intake never installs.
FORMAT_LIBRARIES = {
    ".pdf": {"fitz": "PyMuPDF", "pypdf": "pypdf"},
    ".docx": {"docx": "python-docx"},
    ".pptx": {"pptx": "python-pptx"},
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _extract_pdf(path: Path) -> tuple[str, dict]:
    # Native mode remains an explicit compatibility path, not an isolated worker.
    try:
        import fitz
    except ImportError:
        from pypdf import PdfReader
        reader = PdfReader(path)
        values = [page.extract_text() or "" for page in reader.pages]
        extractor = "pypdf"
    else:
        with fitz.open(path) as document:
            values = [page.get_text() or "" for page in document]
        extractor = "pymupdf"
    missing = [index for index, value in enumerate(values, 1) if not value.strip()]
    text = "\n".join(f"\n[Page {index}]\n{value}" for index, value in enumerate(values, 1) if value.strip())
    return text, {"pages": len(values), "extractor": extractor,
                  "coverage_complete": bool(values) and not missing,
                  "pages_needing_visual_review": missing,
                  "status": "partial_extraction" if missing or not values else "extracted",
                  "semantic_verification": False}


def _extract_docx(path: Path) -> tuple[str, dict]:
    from docx import Document

    doc = Document(path)
    parts = []
    for paragraph in doc.paragraphs:
        if paragraph.text.strip():
            parts.append(paragraph.text)
    for table_no, table in enumerate(doc.tables, start=1):
        parts.append(f"\n[Table {table_no}]")
        for row in table.rows:
            parts.append(" | ".join(cell.text.replace("\n", " ").strip() for cell in row.cells))
    # Headers and footers carry titles, section names, and running references that the
    # body paragraphs omit; include them so intake sees the whole document.
    header_footer_bits = []
    for section in doc.sections:
        for area_name, area in (("Header", section.header), ("Footer", section.footer)):
            for paragraph in area.paragraphs:
                if paragraph.text.strip():
                    header_footer_bits.append(f"[{area_name}] {paragraph.text.strip()}")
    if header_footer_bits:
        parts.append("\n[Headers/Footers]")
        parts.extend(dict.fromkeys(header_footer_bits))  # de-duplicate repeated running heads
    return "\n".join(parts), {
        "paragraphs": len(doc.paragraphs),
        "tables": len(doc.tables),
        "header_footer_lines": len(set(header_footer_bits)),
    }


def _iter_shape_text(shapes):
    """Recurse into grouped shapes and tables so no on-slide text is dropped."""
    for shape in shapes:
        if shape.shape_type == 6 and hasattr(shape, "shapes"):  # MSO_SHAPE_TYPE.GROUP
            yield from _iter_shape_text(shape.shapes)
            continue
        if getattr(shape, "has_table", False):
            for row in shape.table.rows:
                cells = [cell.text.replace("\n", " ").strip() for cell in row.cells]
                line = " | ".join(cells).strip()
                if line:
                    yield line
            continue
        if hasattr(shape, "text") and shape.text.strip():
            yield shape.text


def _extract_pptx(path: Path) -> tuple[str, dict]:
    from pptx import Presentation

    deck = Presentation(path)
    parts = []
    notes_count = 0
    for slide_no, slide in enumerate(deck.slides, start=1):
        parts.append(f"\n[Slide {slide_no}]")
        for text in _iter_shape_text(slide.shapes):
            parts.append(text)
        # Speaker notes routinely hold the lecture script the slide only summarizes.
        # A slide can have a notes part with no notes body (notes_text_frame is None),
        # so guard it — otherwise one empty notes slide would abort the whole deck.
        if slide.has_notes_slide:
            frame = slide.notes_slide.notes_text_frame
            notes = frame.text.strip() if frame is not None else ""
            if notes:
                notes_count += 1
                parts.append(f"[Slide {slide_no} notes] {notes}")
    return "\n".join(parts), {"slides": len(deck.slides), "notes_slides": notes_count}


def _extract_text(path: Path) -> tuple[str, dict]:
    return path.read_text(encoding="utf-8", errors="replace"), {}


_HTML_SKIP = {"script", "style", "template", "noscript", "svg", "head"}
_HTML_BLOCK = {"p", "div", "section", "article", "main", "header", "footer", "aside", "nav",
               "blockquote", "figure", "figcaption", "dl", "dt", "dd", "ul", "ol", "form", "hr",
               "details", "summary", "caption"}
_HTML_HEADING = re.compile(r"h[1-6]")


class _HtmlText(HTMLParser):
    """Visible text of one HTML page; headings, list items and table rows stay separate lines."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines, self.line, self.title = [], [], []
        self.skip = self.pre = self.headings = self.tables = 0
        self.in_title, self.row, self.cell = False, None, None

    def flush(self):
        text = "".join(self.line)
        text = text.strip("\n") if self.pre else re.sub(r"\s+", " ", text).strip()
        if text.strip():
            self.lines.append(text)
        self.line = []

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True
        elif tag in _HTML_SKIP:
            self.skip += 1
        elif self.skip:
            return
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []
        elif tag == "tr":
            self.flush()
            self.row = []
        elif tag == "table":
            self.flush()
            self.tables += 1
        elif tag == "br":
            if self.cell is not None:
                self.cell.append(" ")
            else:
                self.flush()
        elif _HTML_HEADING.fullmatch(tag):
            self.flush()
            self.line.append("#" * int(tag[1]) + " ")
            self.headings += 1
        elif tag == "li":
            self.flush()
            self.line.append("- ")
        elif tag == "pre":
            self.flush()
            self.pre += 1
        elif tag in _HTML_BLOCK:
            self.flush()

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag in _HTML_SKIP:
            self.skip = max(0, self.skip - 1)
        elif self.skip:
            return
        elif tag in ("td", "th") and self.cell is not None and self.row is not None:
            self.row.append(re.sub(r"\s+", " ", "".join(self.cell)).strip())
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if any(self.row):
                self.lines.append(" | ".join(self.row))
            self.row = None
        elif tag == "pre":
            self.flush()
            self.pre = max(0, self.pre - 1)
        elif _HTML_HEADING.fullmatch(tag) or tag == "li" or tag in _HTML_BLOCK:
            self.flush()

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)
        elif not self.skip:
            (self.cell if self.cell is not None else self.line).append(data)


def _extract_html(path: Path) -> tuple[str, dict]:
    """Stdlib-only HTML reader: visible text, no scripts, styles or embedded SVG."""
    parser = _HtmlText()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    parser.close()
    parser.flush()
    title = re.sub(r"\s+", " ", "".join(parser.title)).strip()
    body = "\n".join(parser.lines)
    text = (f"[Title] {title}\n" if title else "") + body
    return text, {"extractor": "html.parser", "html_title": title, "headings": parser.headings,
                  "tables": parser.tables}


def _missing_library(ext: str, exc: ModuleNotFoundError) -> str | None:
    """The library to name when *exc* is a missing third-party reader for *ext*, else None."""
    known = FORMAT_LIBRARIES.get(ext, {})
    name = (exc.name or "").split(".")[0]
    if name not in known:
        return None
    return " or ".join(dict.fromkeys(known.values())) if ext == ".pdf" else known[name]


def media_transcript(path: Path) -> Path | None:
    """Find a non-empty transcript beside a media file."""
    candidates = [
        path.with_name(path.name + ".transcript.txt"),
        path.with_suffix(".transcript.txt"),
        path.with_suffix(".txt"),
    ]
    for candidate in candidates:
        if candidate.is_file() and candidate.stat().st_size:
            return candidate
    return None


def _is_generated_media_sidecar(path: Path) -> bool:
    """Avoid inventorying canonical generated transcripts twice."""
    suffix = ".transcript.txt"
    if not path.name.endswith(suffix):
        return False
    possible_media = path.with_name(path.name[:-len(suffix)])
    return possible_media.is_file() and possible_media.suffix.lower() in MEDIA_EXTS


def _role_for(path: Path) -> str:
    name = path.name.lower()
    if path.name == "COURSE_PROJECT.md":
        return "course_config"
    if "course_book" in name or "coursebook" in name:
        return "coursebook"
    if any(token in name for token in ("task", "exam", "assessment", "guideline", "master solution", "mastersolution")):
        return "assessment"
    if any(token in name for token in ("session", "slide", "lecture")):
        return "slides"
    if path.suffix.lower() in MEDIA_EXTS:
        return "media"
    if path.suffix.lower() == ".txt" or "transcript" in name:
        return "transcript"
    if any(token in name for token in ("note", "prep question", "research topic")):
        return "personal_notes"
    return "reading"


def _iter_sources(course_dir: Path, *, include_unsupported: bool = False):
    for path in sorted(course_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(course_dir)
        if any(part.casefold() in IGNORED_DIRS or part.startswith(".") for part in rel.parts[:-1]):
            continue
        if path.name in IGNORED_FILES or path.name.casefold() in IGNORED_FILES or path.name.startswith("."):
            continue
        if _is_generated_media_sidecar(path):
            continue
        if path.suffix.lower() not in SUPPORTED_EXTS:
            if include_unsupported:
                yield path, rel  # caller records these as skipped, not extracted
            continue
        yield path, rel


def _source_within(path: Path, roots: tuple[Path, ...]) -> None:
    if path.is_symlink():
        raise ValueError("source_symlink")
    resolved = path.resolve(strict=True)
    if not resolved.is_file() or not any(root.resolve() in resolved.parents for root in roots):
        raise ValueError("source_outside_course_or_archive")


def _unreadable_entry(rel: Path, error: Exception) -> dict:
    return {"source_id": rel.as_posix(), "path": rel.as_posix(), "type": rel.suffix.lstrip("."),
            "role": _role_for(rel), "bytes": 0, "sha256": None, "status": "error",
            "extracted_chars": 0, "error": type(error).__name__ + ": source scope rejected before reading"}



def build_intake(slug: str | None, output_dir: Path, *, course_dir: Path | None = None, pdf_backend: str = "native") -> dict:
    if pdf_backend not in {"native", "shared"}:
        raise ValueError("unknown_pdf_backend")
    course_dir = Path(course_dir).resolve() if course_dir is not None else Path(get_course_path(slug)).resolve()
    if not course_dir.is_dir():
        raise FileNotFoundError(f"Course not found: {course_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    entries = []
    corpus_parts = [
        f"# Extracted course corpus: {slug}",
        "",
        "Generated from source files only. Directories named study_outputs are excluded.",
    ]

    sources = []
    for path, rel in _iter_sources(course_dir, include_unsupported=True):
        try:
            _source_within(path, (course_dir,))
        except (OSError, ValueError, RuntimeError) as exc:
            entries.append(_unreadable_entry(rel, exc))
            continue
        if path.suffix.lower() != ".zip":
            sources.append((path, rel))
            continue
        try:
            members = materialize_archive(path, output_dir / "archive_members")
            entries.append({"source_id": rel.as_posix(), "path": rel.as_posix(), "role": "archive_container", "type": "zip", "bytes": path.stat().st_size, "sha256": sha256(path), "status": "expanded_archive", "members": len(members), "extracted_chars": 0})
            sources.extend((member, Path(rel.as_posix() + "!/" + locator)) for member, locator in members)
        except Exception as exc:
            entries.append({"source_id": rel.as_posix(), "path": rel.as_posix(), "role": "archive_container", "type": "zip", "bytes": path.stat().st_size, "sha256": sha256(path), "status": "error", "error": str(exc), "extracted_chars": 0})

    for path, rel in sources:
        try:
            _source_within(path, (course_dir, output_dir / "archive_members"))
        except (OSError, ValueError, RuntimeError) as exc:
            entries.append(_unreadable_entry(rel, exc))
            continue
        ext = path.suffix.lower()
        entry = {
            "source_id": rel.as_posix(),
            "path": rel.as_posix(),
            "role": _role_for(rel),
            "type": ext.lstrip("."),
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
            "status": "pending",
            "extracted_chars": 0,
        }
        # Unsupported file types are inventoried but NOT extracted, so they are visible
        # in the manifest (auditable) rather than vanishing silently.
        if ext not in SUPPORTED_EXTS:
            entry["status"] = "skipped_unsupported"
            entry["note"] = f"Extension '{ext or '(none)'}' is not a supported source type."
            entries.append(entry)
            continue
        try:
            if ext in TEXT_EXTS:
                text, extra = _extract_text(path)
            elif ext in HTML_EXTS:
                text, extra = _extract_html(path)
            elif ext == ".pdf":
                if pdf_backend == "shared":
                    from tools.pdf_intake_adapter import extract_shared_pdf
                    root = course_dir if course_dir in path.resolve().parents else (output_dir / "archive_members").resolve()
                    text, extra = extract_shared_pdf(path, root, ROOT)
                    if extra.get("extraction_source_sha256") != entry["sha256"]:
                        raise ValueError("source_changed_during_extraction")
                else:
                    text, extra = _extract_pdf(path)
            elif ext == ".docx":
                text, extra = _extract_docx(path)
            elif ext == ".pptx":
                text, extra = _extract_pptx(path)
            else:
                transcript = media_transcript(path)
                if transcript:
                    _source_within(transcript, (course_dir, output_dir / "archive_members"))
                    text, extra = _extract_text(transcript)
                    try:
                        entry["transcript"] = transcript.resolve().relative_to(course_dir.resolve()).as_posix()
                    except ValueError:
                        try:
                            archive_root = (output_dir / "archive_members").resolve()
                            entry["transcript"] = transcript.resolve().relative_to(archive_root).as_posix()
                        except ValueError:
                            entry["transcript"] = transcript.name
                    entry["transcript_sha256"] = sha256(transcript)
                else:
                    text, extra = "", {}
                    entry["status"] = "needs_transcription"
                    entry["note"] = (
                        "Run `python aion.py course transcribe " + slug +
                        "` or provide a sidecar transcript before synthesis."
                    )
            entry.update(extra)
            if not text and entry["status"] == "pending":
                entry["status"] = "empty_extraction"
                entry["note"] = "No readable text; visual inspection or explicit exclusion is required."
            if text:
                if entry["status"] != "partial_extraction":
                    entry["status"] = "extracted"
                entry["extracted_chars"] = len(text)
                corpus_parts.extend([
                    "",
                    f"\n---\n\n## SOURCE: {rel.as_posix()}",
                    f"Role: {entry['role']}",
                    "",
                    text,
                ])
        except ModuleNotFoundError as exc:
            library = _missing_library(ext, exc)
            if library is None:
                entry["status"] = "error"
                entry["error"] = f"{type(exc).__name__}: {exc}"
            else:
                entry["status"] = "missing_dependency"
                entry["missing_library"] = library
                entry["note"] = (f"Not read: {ext} sources need the Python library {library}, "
                                 "which is not importable here. Nothing was installed.")
        except Exception as exc:
            entry["status"] = "error"
            entry["error"] = f"{type(exc).__name__}: {exc}"
        entries.append(entry)

    missing_libraries: dict[str, list[str]] = {}
    for e in entries:
        if e["status"] == "missing_dependency":
            formats = missing_libraries.setdefault(e["missing_library"], [])
            if "." + e["type"] not in formats:
                formats.append("." + e["type"])
    manifest = {
        "schema_version": "1.0",
        "course_slug": slug,
        "course_path": str(course_dir),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "exclusion_rules": sorted(IGNORED_DIRS | IGNORED_FILES),
        "sources": entries,
        "summary": {
            "total_sources": len(entries),
            "extracted": sum(e["status"] == "extracted" for e in entries),
            "needs_transcription": sum(e["status"] == "needs_transcription" for e in entries),
            "skipped_unsupported": sum(e["status"] == "skipped_unsupported" for e in entries),
            "errors": sum(e["status"] == "error" for e in entries),
            "empty_extractions": sum(e["status"] == "empty_extraction" for e in entries),
            "partial_extractions": sum(e["status"] == "partial_extraction" for e in entries),
            "expanded_archives": sum(e["status"] == "expanded_archive" for e in entries),
            "missing_dependencies": sum(e["status"] == "missing_dependency" for e in entries),
            "characters": sum(e["extracted_chars"] for e in entries),
        },
        "missing_libraries": missing_libraries,
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output_dir / "corpus.md").write_text("\n".join(corpus_parts), encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("course_slug", nargs="?")
    parser.add_argument("--input-dir", type=Path,
                        help="Explicit course folder; replaces the legacy repository slug.")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--pdf-backend", choices=["native", "shared"], default="native",
                        help="shared uses the existing bounded Agent Core runtime; no silent fallback")
    parser.add_argument("--list", action="store_true", help="List available courses")
    args = parser.parse_args()
    if args.list:
        print("\n".join(list_available_courses()))
        return 0
    if not args.course_slug and not args.input_dir:
        parser.error("provide course_slug or --input-dir unless --list is used")
    if args.input_dir:
        course_dir = args.input_dir.expanduser().resolve()
        out = args.output_dir or course_dir / "study_pack" / "assets" / "intake"
        manifest = build_intake(course_dir.name, out, course_dir=course_dir, pdf_backend=args.pdf_backend)
    else:
        out = args.output_dir or Path(get_assets_dir(args.course_slug)) / "intake"
        manifest = build_intake(args.course_slug, out, pdf_backend=args.pdf_backend)
    summary = manifest["summary"]
    print(f"Intake report: {summary['total_sources']} sources, "
          f"{summary['extracted']} extracted, "
          f"{summary['needs_transcription']} need transcription, "
          f"{summary['errors']} errors, "
          f"{summary['partial_extractions']} partial extractions")
    for library, formats in manifest.get("missing_libraries", {}).items():
        count = sum(1 for e in manifest["sources"] if e.get("missing_library") == library)
        print(f"Missing library: {library} (needed for {', '.join(formats)}; {count} source(s) not read). "
              "Nothing was installed.")
    print(out)
    return 1 if summary["errors"] or (summary["partial_extractions"] and not summary["extracted"]) or summary["missing_dependencies"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
