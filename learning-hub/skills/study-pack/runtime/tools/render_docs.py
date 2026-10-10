#!/usr/bin/env python3
"""Render generated DOCX files to PDF and per-page PNGs for mandatory visual QA."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from zipfile import ZipFile

from tools.gen_utils import get_assets_dir, get_output_dir, list_available_courses


# Literal tokens that must never survive into reader-facing text: unconverted
# pseudo-LaTeX / command words that were meant to be native equations, plus
# internal path leakage. This scan runs without a renderer.
# Backslash command words are unambiguous pseudo-LaTeX leaks. Plain-text arrows and
# comparison operators ('->', '<=', '>=') are DELIBERATELY excluded: they appear in
# legitimate prose ("ingest data -> train -> serve", "x <= 10 items") across real
# courses, so substring-matching them produced false failures. Genuine leaked math is
# caught by the backslash tokens above and the structural patterns below.
FORBIDDEN_MATH_TOKENS = (
    r"\frac", r"\sqrt", r"\lim", r"\int", r"\sum", r"\infty", r"\alpha",
    r"\beta", r"\Delta", r"\partial", r"\cdot", r"\times", r"\forall",
    r"\exists", r"\le ", r"\ge ", r"\ne ", r"\to ", r"\Rightarrow",
    "lim_(", "sqrt(",
)
# Un-backslashed pseudo-LaTeX that agents.md explicitly names as forbidden in prose
# (subscripts/superscripts and function-underscore forms that should have become OMML).
# Regexes matched against visible, XML-unescaped text. The base is a SINGLE symbol
# (letter/digit) so genuine math (a_n, a_{n}, x^2, x^{2}, e^{-x}, x_12, v_max) matches
# while multi-character identifiers/filenames (study_outputs, CEFR_A1_German, file_name)
# do NOT — their base 'word' before the underscore is more than one character, which the
# leading (?<![A-Za-z0-9]) + single-char base rejects.
FORBIDDEN_MATH_PATTERNS = (
    (r"(?<![A-Za-z0-9])[A-Za-z]_(?:\{[^}]*\}|[A-Za-z0-9]{1,3})(?![A-Za-z])",
     "bare subscript (e.g. a_n, a_{n}) outside a native equation"),
    (r"(?<![A-Za-z0-9])[A-Za-z0-9]\^(?:\{[^}]*\}|[A-Za-z0-9]+)",
     "bare superscript (e.g. x^2, x^{2}) outside a native equation"),
    (r"\b(?:lim|int|sum|prod)_[({]",
     "function-underscore form (e.g. lim_(...)) outside a native equation"),
)
FORBIDDEN_PATH_TOKENS = (
    "study_package.json", "build_docs.py", "gen_utils.py",
    "C:\\", "D:\\", "/Users/", "/Volumes/", "\\tmp\\", "/tmp/", "/private/",
    "/var/", "/home/", "AppData",
)


def _visible_text(xml: str) -> str:
    """Concatenate reader-facing run text (<w:t>) only, XML-unescaped.

    Native equations (<m:oMath>) are stripped first so that Cambria Math font
    declarations and legitimate LaTeX-derived OMML inside equations are not
    mistaken for pseudo-LaTeX leaking into prose. Text is XML-unescaped so tokens
    containing <, >, or & (e.g. '->', '<=') are detectable rather than hidden behind
    &lt;/&gt;/&amp; entities."""
    without_math = re.sub(r"<m:oMathPara.*?</m:oMathPara>", " ", xml, flags=re.DOTALL)
    without_math = re.sub(r"<m:oMath.*?</m:oMath>", " ", without_math, flags=re.DOTALL)
    raw = " ".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", without_math, re.DOTALL))
    return unescape(raw)


def scan_docx_quality(docx: Path) -> dict:
    """Structurally QA a DOCX without rendering: flag pseudo-LaTeX or path leaks
    in visible (non-equation) text. Returns {docx, findings, ok}."""
    with ZipFile(docx) as archive:
        xml = archive.read("word/document.xml").decode("utf-8")
    visible = _visible_text(xml)
    findings = []
    for token in FORBIDDEN_MATH_TOKENS:
        if token in visible:
            findings.append(f"pseudo-LaTeX '{token}' visible outside a native equation")
    for pattern, label in FORBIDDEN_MATH_PATTERNS:
        if re.search(pattern, visible):
            findings.append(label)
    for token in FORBIDDEN_PATH_TOKENS:
        if token in visible:
            findings.append(f"internal path/filename '{token}' leaked into reader-facing text")
    if "Cambria Math" in visible:
        findings.append("literal 'Cambria Math' string in visible text")
    return {"docx": str(docx), "findings": findings, "ok": not findings}


def _list_docx(directory: Path) -> list[Path]:
    """List real .docx files, skipping Word's owner-lock stubs ('~$Name.docx') which
    are not valid zip archives and would crash ZipFile-based scanning/rendering."""
    return sorted(
        p for p in directory.glob("*.docx")
        if not p.name.startswith("~$") and not p.is_symlink()
    )


def scan_dir_quality(input_dir: Path) -> dict:
    docx_files = _list_docx(input_dir)
    results = [scan_docx_quality(p) for p in docx_files]
    return {
        "input_dir": str(input_dir),
        "files": results,
        "ok": bool(results) and all(r["ok"] for r in results),
        "findings": [] if results else ["No DOCX files found for quality scan"],
    }


def find_renderer() -> tuple[str, str]:
    office = shutil.which("soffice") or shutil.which("libreoffice")
    rasterizer = shutil.which("pdftoppm")
    if not office:
        raise RuntimeError("LibreOffice/soffice is required to render DOCX files")
    if not rasterizer:
        raise RuntimeError("Poppler pdftoppm is required to render PDF pages to PNG")
    return office, rasterizer


def resolve_docx_path(path: Path, input_dir: Path) -> Path:
    path = path.expanduser()
    if path.is_symlink():
        raise ValueError(f"Refusing to render symlinked DOCX: {path}")
    if path.is_absolute():
        return path
    cwd_candidate = path.resolve()
    if cwd_candidate.is_symlink():
        raise ValueError(f"Refusing to render symlinked DOCX: {cwd_candidate}")
    if cwd_candidate.is_file():
        return cwd_candidate
    input_candidate = input_dir / path
    if input_candidate.is_symlink():
        raise ValueError(f"Refusing to render symlinked DOCX: {input_candidate}")
    return input_candidate.resolve()


def update_generation_report(report_path: Path, results: list[dict]) -> None:
    """Keep the root human-readable report aligned with the latest render evidence."""
    if not report_path.is_file():
        return
    total_pages = sum(int(item.get("pages", 0)) for item in results)
    lines = report_path.read_text(encoding="utf-8").splitlines()
    replacement = (
        f"- Render QA: RENDERED ({total_pages} pages) - every page still requires visual inspection"
    )
    for idx, line in enumerate(lines):
        if line.startswith("- Render QA:"):
            lines[idx] = replacement
            break
    else:
        lines.insert(1, replacement)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def render_docx(docx: Path, output_dir: Path, *, dpi: int = 150,
                office: str | None = None, rasterizer: str | None = None) -> dict:
    office, rasterizer = (office, rasterizer) if office and rasterizer else find_renderer()
    docx = docx.resolve()
    if not docx.is_file():
        raise FileNotFoundError(docx)
    target = output_dir / docx.stem
    target.mkdir(parents=True, exist_ok=True)
    for stale in target.glob("page-*.png"):
        stale.unlink()

    with tempfile.TemporaryDirectory(prefix="university-render-") as raw:
        temp = Path(raw)
        profile = temp / "libreoffice-profile"
        profile.mkdir()
        subprocess.run(
            [
                office,
                f"-env:UserInstallation={profile.resolve().as_uri()}",
                "--headless",
                "--convert-to", "pdf",
                "--outdir", str(temp),
                str(docx),
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        generated_pdf = temp / f"{docx.stem}.pdf"
        if not generated_pdf.is_file():
            candidates = list(temp.glob("*.pdf"))
            if len(candidates) != 1:
                raise RuntimeError(f"Office renderer did not create a PDF for {docx}")
            generated_pdf = candidates[0]
        pdf = target / f"{docx.stem}.pdf"
        shutil.copy2(generated_pdf, pdf)

    prefix = target / "page"
    subprocess.run(
        [rasterizer, "-png", "-r", str(dpi), str(pdf), str(prefix)],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    pages = sorted(target.glob("page-*.png"))
    if not pages:
        raise RuntimeError(f"No page images were produced for {docx}")
    return {
        "docx": str(docx),
        "pdf": str(pdf),
        "pages": len(pages),
        "page_images": [str(path) for path in pages],
        "inspection_required": True,
    }


def _rasterize_pdf(pdf: Path, target: Path, *, dpi: int) -> list[Path]:
    """Rasterize a PDF to page-*.png. Prefer Poppler pdftoppm; fall back to PyMuPDF."""
    rasterizer = shutil.which("pdftoppm")
    if rasterizer:
        subprocess.run(
            [rasterizer, "-png", "-r", str(dpi), str(pdf), str(target / "page")],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        return sorted(target.glob("page-*.png"))
    # PyMuPDF fallback (present on this machine even without Poppler).
    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError(
            "Neither Poppler pdftoppm nor PyMuPDF (fitz) is available to rasterize the PDF"
        ) from exc
    pages = []
    doc = fitz.open(pdf)
    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)
    for index, page in enumerate(doc, start=1):
        pixmap = page.get_pixmap(matrix=matrix)
        out = target / f"page-{index:02d}.png"
        pixmap.save(str(out))
        pages.append(out)
    doc.close()
    return sorted(pages)


def render_docx_word_com(docx: Path, output_dir: Path, *, dpi: int = 150) -> dict:
    """Fallback renderer for Windows without LibreOffice: convert DOCX->PDF via the
    installed Microsoft Word (COM automation), then rasterize with Poppler or PyMuPDF.

    Requires pywin32 and a Word installation. Raises RuntimeError when unavailable so
    the caller can report a clean message."""
    try:
        import win32com.client  # type: ignore
        from pywintypes import com_error  # type: ignore
    except ImportError as exc:
        raise RuntimeError("pywin32 (Word COM automation) is not available") from exc

    docx = docx.resolve()
    if not docx.is_file():
        raise FileNotFoundError(docx)
    target = output_dir / docx.stem
    target.mkdir(parents=True, exist_ok=True)
    for stale in target.glob("page-*.png"):
        stale.unlink()
    pdf = target / f"{docx.stem}.pdf"

    word = None
    doc = None
    try:
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        doc = word.Documents.Open(str(docx), ReadOnly=True)
        # Refresh fields (TOC/PAGE) then export as PDF (WdExportFormatPDF = 17).
        try:
            doc.Fields.Update()
        except com_error:
            pass
        doc.ExportAsFixedFormat(str(pdf), 17)
    except com_error as exc:
        raise RuntimeError(f"Word COM export failed for {docx}: {exc}") from exc
    finally:
        if doc is not None:
            doc.Close(False)
        if word is not None:
            word.Quit()

    if not pdf.is_file():
        raise RuntimeError(f"Word did not produce a PDF for {docx}")
    pages = _rasterize_pdf(pdf, target, dpi=dpi)
    if not pages:
        raise RuntimeError(f"No page images were produced for {docx}")
    return {
        "docx": str(docx),
        "pdf": str(pdf),
        "pages": len(pages),
        "page_images": [str(path) for path in pages],
        "engine": "word-com",
        "inspection_required": True,
    }


def select_engine():
    """Return (engine_name, callable) for the best available render backend.

    LibreOffice+Poppler is preferred (cross-platform, headless); on Windows without it
    the Microsoft Word COM path is used. Returns (None, None) when neither is available."""
    if shutil.which("soffice") or shutil.which("libreoffice"):
        if shutil.which("pdftoppm"):
            return "libreoffice", None  # handled by render_docx()
    try:
        import win32com.client  # noqa: F401
        return "word-com", render_docx_word_com
    except ImportError:
        return None, None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("course_slug", nargs="?")
    parser.add_argument("docx_files", nargs="*", type=Path)
    parser.add_argument("--input-dir", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--dpi", type=int, default=150)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--scan-only", action="store_true",
                        help="Run the no-renderer OOXML quality scan (pseudo-LaTeX / path leaks) and stop.")
    args = parser.parse_args()
    if args.input_dir and args.course_slug and Path(args.course_slug).suffix.lower() == ".docx":
        # The optional compatibility slug precedes docx_files in argparse. In path
        # mode, a leading DOCX filename belongs to the requested file list.
        args.docx_files.insert(0, Path(args.course_slug))
        args.course_slug = None
    if args.list:
        print("\n".join(list_available_courses()))
        return 0
    if not args.course_slug and not args.input_dir:
        parser.error("provide course_slug or --input-dir unless --list is used")
    if args.dpi < 72:
        parser.error("--dpi must be at least 72")

    input_dir = (args.input_dir or Path(get_output_dir(args.course_slug))).expanduser().resolve()

    if args.scan_only:
        scan = scan_dir_quality(input_dir)
        print(json.dumps(scan, ensure_ascii=False, indent=2))
        return 0 if scan["ok"] else 1
    output_dir = (
        args.output_dir.expanduser().resolve()
        if args.output_dir
        else (Path(get_assets_dir(args.course_slug)) / "render"
              if args.course_slug else input_dir / "assets" / "render")
    )
    docx_files = args.docx_files or _list_docx(input_dir)
    if not docx_files:
        raise SystemExit(f"No DOCX files found in {input_dir}")

    engine, fallback = select_engine()
    if engine is None:
        print(
            "No render engine available. Install LibreOffice + Poppler (pdftoppm), or on "
            "Windows install Microsoft Word + pywin32. Meanwhile run "
            "`py cli.py render <slug> --scan-only` for the no-renderer structural QA.",
            file=sys.stderr,
        )
        return 2
    office = rasterizer = None
    if engine == "libreoffice":
        office, rasterizer = find_renderer()
    print(f"Render engine: {engine}")

    results, errors = [], []
    for path in docx_files:
        path = resolve_docx_path(path, input_dir)
        try:
            if engine == "libreoffice":
                result = render_docx(path, output_dir, dpi=args.dpi,
                                     office=office, rasterizer=rasterizer)
            else:
                result = fallback(path, output_dir, dpi=args.dpi)
            results.append(result)
            print(f"Rendered {path}: {result['pages']} pages")
        except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
            detail = exc.stderr.strip() if isinstance(exc, subprocess.CalledProcessError) and exc.stderr else str(exc)
            errors.append(f"{path}: {detail}")

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "course_slug": args.course_slug or input_dir.name,
        "engine": engine,
        "dpi": args.dpi,
        "files": results,
        "errors": errors,
        "inspection_required": True,
        "inspection_note": "A human or capable visual model must inspect every listed page image.",
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "render_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    update_generation_report(input_dir / "generation_report.md", results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
