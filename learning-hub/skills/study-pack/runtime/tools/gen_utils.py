#!/usr/bin/env python3
"""Shared paths and deterministic DOCX components for the course toolkit."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Iterable, Sequence

try:
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor
except ImportError:
    WD_CELL_VERTICAL_ALIGNMENT = WD_TABLE_ALIGNMENT = None
    WD_ALIGN_PARAGRAPH = None
    OxmlElement = qn = None
    Inches = Pt = RGBColor = None

from tools.labels import Labels
from tools.math_omml import (
    append_display_math,
    append_inline_math,
    split_mixed_text,
)
from tools.guide_html.mathdetect import auto_math_segments, merge_math_segments, plain_tex

# English resolver used when a caller does not pass a course-specific one, so the
# builder keeps working for any code path that has not been localized yet.
DEFAULT_LABELS = Labels("en")


UNIVERSITY_ROOT = Path(
    os.environ.get("UNIVERSITY_ROOT", Path(__file__).resolve().parents[1])
).expanduser().resolve()
INPUT_DIR = UNIVERSITY_ROOT / "input"
OUTPUT_DIR = UNIVERSITY_ROOT / "output"
TOOLS_DIR = UNIVERSITY_ROOT / "tools"
PROGRAMS_DIR = UNIVERSITY_ROOT / "knowledge" / "learning-hub" / "programs"
PROGRAM_INPUTS = {"german_b2_c1": "german-c1", "spanish_a1_b2": "spanish"}

CONTENT_WIDTH_DXA = 9360
TABLE_INDENT_DXA = 120
FONT_BODY = "Aptos"
FONT_CODE = "Aptos Mono"
INK = "221B16"
# Learning Protocol house palette: warm terracotta/orange on pearl, with
# restrained semantic accents. Legacy names remain aliases for renderer parity.
TERRACOTTA = "C8613A"
DEEP_TERRACOTTA = "8F3F27"
OCHRE = "B7791F"
SAGE = "657A5D"
PLUM = "8B5C73"
BLUE = TERRACOTTA
DARK_BLUE = DEEP_TERRACOTTA
TEAL = OCHRE
PURPLE = PLUM
GREEN = SAGE
AMBER = OCHRE
RISK = "9B3428"
PALE_BLUE = "F7E2D5"
PALE_TEAL = "F7EDCF"
PALE_PURPLE = "F3E8EE"
PALE_GREEN = "EDF3E9"
PALE_AMBER = "F8EBC8"
PALE_RED = "F9E7E3"
PALE_GRAY = "FCF8F3"
PEARL = "FCF8F3"
WHITE = "FFFFFF"
MUTED = "6E6258"


def _safe_slug(slug: str) -> str:
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", slug):
        raise ValueError(f"Unsafe course slug: {slug!r}")
    return slug


def get_course_path(slug: str) -> str:
    slug = _safe_slug(slug)
    course = INPUT_DIR / slug
    program = PROGRAMS_DIR / PROGRAM_INPUTS.get(slug, slug)
    if not (course / "COURSE_PROJECT.md").is_file() and (program / "COURSE_PROJECT.md").is_file():
        return str(program)
    return str(course)


def get_output_dir(slug: str, *, create: bool = True) -> str:
    path = OUTPUT_DIR / _safe_slug(slug)
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return str(path)


def get_assets_dir(slug: str, *, create: bool = True) -> str:
    """Return the technical-artifact directory beneath a clean course output root."""
    path = Path(get_output_dir(slug, create=create)) / "assets"
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return str(path)


def get_roadmap_dir(slug: str, *, create: bool = True) -> str:
    path = Path(get_output_dir(slug, create=create)) / "roadmap"
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return str(path)


def list_available_courses() -> list[str]:
    inputs = {p.name for p in INPUT_DIR.iterdir() if p.is_dir() and not p.name.startswith((".", "_"))} \
        if INPUT_DIR.is_dir() else set()
    programs = {slug for slug in PROGRAM_INPUTS.values()
                if (PROGRAMS_DIR / slug / "COURSE_PROJECT.md").is_file()}
    return sorted(inputs | programs)


def _set_style_font(style, name: str = FONT_BODY) -> None:
    """Set all Word font slots so Microsoft Word does not fall back to Calibri."""
    style.font.name = name
    rpr = style._element.get_or_add_rPr()
    fonts = rpr.rFonts
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    for slot in ("ascii", "hAnsi", "eastAsia", "cs"):
        fonts.set(qn(f"w:{slot}"), name)


def _set_font(run, name: str = FONT_BODY, size: float | None = None,
              color: str | None = None, bold: bool | None = None,
              italic: bool | None = None) -> None:
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.rFonts
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    fonts.set(qn("w:ascii"), name)
    fonts.set(qn("w:hAnsi"), name)
    if size is not None:
        run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def _normalize_inline_unit_scripts(source: str) -> str:
    """Join prose units with a following explicit superscript math span.

    Authoring such as ``100 m$^2$`` creates a script-only OMML object with no
    base, which Word may tolerate but LibreOffice renders as a replacement glyph.
    Rewriting it to one explicit equation preserves the intended unit.
    """
    return re.sub(
        r"(?<![A-Za-z])([A-Za-zµΩ]+)\$\^\{?(-?\d+)\}?\$",
        lambda match: "$\\mathrm{" + match.group(1) + "}^{" + match.group(2) + "}$",
        source,
    )


def _append_prose_runs(paragraph, value: str, *, name: str, size: float | None,
                       color: str, bold: bool | None, italic: bool | None) -> None:
    """Render light ``**bold**`` emphasis without turning paragraphs into heavy blocks."""
    for token in re.split(r"(\*\*[^*]+\*\*)", value):
        if not token:
            continue
        emphasized = token.startswith("**") and token.endswith("**")
        clean = token[2:-2] if emphasized else token
        _set_font(
            paragraph.add_run(clean),
            name=name,
            size=size,
            color=color,
            bold=True if emphasized else bold,
            italic=italic,
        )


def add_rich_text(paragraph, text: str, *, name: str = FONT_BODY,
                  size: float | None = None, color: str = INK,
                  bold: bool | None = None, italic: bool | None = None,
                  auto_math: bool = False) -> None:
    """Append prose with native inline Word equations for LaTeX math spans."""
    source = _normalize_inline_unit_scripts(str(text))
    segments = split_mixed_text(source)
    if auto_math:
        # The detector is shared with the HTML guide (tools/guide_html/mathdetect.py, R16 H5b); a
        # detected span keeps its literal set braces (A={2,4,6}), explicit $..$ TeX is untouched.
        segments = merge_math_segments(
            [(kind != "text", plain_tex(value) if kind == "auto" else value)
             for kind, value in auto_math_segments(source)])
    for is_math, value in segments:
        if not value:
            continue
        if is_math:
            append_inline_math(
                paragraph,
                value,
                size_pt=size or 11,
                color=color,
            )
        else:
            _append_prose_runs(
                paragraph, value, name=name, size=size, color=color,
                bold=bold, italic=italic,
            )


def add_readable_paragraphs(doc, text: str, *, name: str = FONT_BODY,
                            size: float | None = None, color: str = INK,
                            auto_math: bool = False, max_chars: int = 560):
    """Render dense prose as balanced paragraphs without inserting blank spacer lines."""
    source = str(text or "").strip()
    if not source:
        return []
    chunks: list[str] = []
    for block in re.split(r"\n\s*\n", source):
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-ZÄÖÜ0-9])", block.strip())
        current = ""
        for sentence in sentences:
            candidate = f"{current} {sentence}".strip()
            if current and len(candidate) > max_chars:
                chunks.append(current)
                current = sentence
            else:
                current = candidate
        if current:
            chunks.append(current)
    paragraphs = []
    for chunk in chunks:
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(7)
        paragraph.paragraph_format.line_spacing = 1.18
        add_rich_text(paragraph, chunk, name=name, size=size, color=color,
                      auto_math=auto_math)
        paragraphs.append(paragraph)
    return paragraphs


def _set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def _set_row_cant_split(row) -> None:
    """Keep a table row on one page when it fits, avoiding orphaned cell fragments."""
    tr_pr = row._tr.get_or_add_trPr()
    if tr_pr.find(qn("w:cantSplit")) is None:
        node = OxmlElement("w:cantSplit")
        node.set(qn("w:val"), "true")
        tr_pr.append(node)


def _set_cell_margins(cell, top=80, start=120, bottom=80, end=120) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for edge, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_shading(cell, color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    old = tc_pr.find(qn("w:shd"))
    if old is not None:
        tc_pr.remove(old)
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), color)
    shading.set(qn("w:val"), "clear")
    tc_pr.append(shading)


def _set_table_geometry(table, widths_dxa: Sequence[int]) -> None:
    if sum(widths_dxa) != CONTENT_WIDTH_DXA:
        raise ValueError(f"Table widths must sum to {CONTENT_WIDTH_DXA} DXA")
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    tbl_pr = table._tbl.tblPr
    for tag in ("w:tblW", "w:tblInd", "w:tblLayout"):
        old = tbl_pr.find(qn(tag))
        if old is not None:
            tbl_pr.remove(old)
    tbl_w = OxmlElement("w:tblW")
    tbl_w.set(qn("w:w"), str(CONTENT_WIDTH_DXA))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_pr.append(tbl_w)
    tbl_ind = OxmlElement("w:tblInd")
    tbl_ind.set(qn("w:w"), str(TABLE_INDENT_DXA))
    tbl_ind.set(qn("w:type"), "dxa")
    tbl_pr.append(tbl_ind)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)

    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths_dxa:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)
    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            tc_pr = cell._tc.get_or_add_tcPr()
            tc_w = tc_pr.find(qn("w:tcW"))
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                tc_pr.append(tc_w)
            tc_w.set(qn("w:w"), str(widths_dxa[idx]))
            tc_w.set(qn("w:type"), "dxa")
            _set_cell_margins(cell)


def _add_page_field(paragraph) -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend((begin, instr, separate, end))


def _enable_field_updates(doc) -> None:
    settings = doc.settings._element
    update = settings.find(qn("w:updateFields"))
    if update is None:
        update = OxmlElement("w:updateFields")
        settings.append(update)
    update.set(qn("w:val"), "true")


def _configure_lists(doc) -> None:
    for name in ("List Bullet", "List Number"):
        style = doc.styles[name]
        _set_style_font(style)
        style.font.size = Pt(11)
        style.paragraph_format.left_indent = Inches(0.375)
        style.paragraph_format.first_line_indent = Inches(-0.188)
        style.paragraph_format.space_after = Pt(4)
        style.paragraph_format.line_spacing = 1.25
        # Keep the native numbering tab aligned with the paragraph text indent.
        # The default template's old 360-twip tab otherwise crowds the bullet.
        properties = style.element.get_or_add_pPr()
        contextual = properties.find(qn("w:contextualSpacing"))
        if contextual is not None:
            properties.remove(contextual)
        num_id = properties.find(".//" + qn("w:numId"))
        if num_id is None:
            continue
        numbering = doc.part.numbering_part.element
        num = numbering.find(qn("w:num") + "[@" + qn("w:numId") + "='" + num_id.get(qn("w:val")) + "']")
        if num is None:
            continue
        abstract_id = num.find(qn("w:abstractNumId")).get(qn("w:val"))
        abstract = numbering.find(qn("w:abstractNum") + "[@" + qn("w:abstractNumId") + "='" + abstract_id + "']")
        level = abstract.find(qn("w:lvl") + "[@" + qn("w:ilvl") + "='0']")
        ppr = level.find(qn("w:pPr"))
        if ppr is None:
            ppr = OxmlElement("w:pPr"); level.append(ppr)
        for old in list(ppr.findall(qn("w:tabs"))):
            ppr.remove(old)
        tabs = OxmlElement("w:tabs"); tab = OxmlElement("w:tab")
        tab.set(qn("w:val"), "num")
        tab.set(qn("w:pos"), str(style.paragraph_format.left_indent.twips))
        tabs.append(tab); ppr.insert(0, tabs)
        indent = ppr.find(qn("w:ind"))
        if indent is None:
            indent = OxmlElement("w:ind"); ppr.append(indent)
        indent.set(qn("w:left"), str(style.paragraph_format.left_indent.twips))
        indent.set(qn("w:hanging"), str(-style.paragraph_format.first_line_indent.twips))
        suffix = level.find(qn("w:suff"))
        if suffix is None:
            suffix = OxmlElement("w:suff")
            text = level.find(qn("w:lvlText"))
            level.insert(list(level).index(text), suffix)
        suffix.set(qn("w:val"), "tab")


def anchor_name(value: str) -> str:
    """Create a stable Word bookmark name (letters/digits/underscore only)."""
    value = re.sub(r"[^A-Za-z0-9_]+", "_", str(value)).strip("_")
    if not value or not value[0].isalpha():
        value = "nav_" + value
    return value[:38]


def add_bookmark(paragraph, name: str) -> str:
    """Bookmark an existing paragraph and return the normalized anchor name."""
    name = anchor_name(name)
    document = paragraph.part.document
    existing = document._element.xpath(".//w:bookmarkStart")
    bookmark_id = str(len(existing) + 1)
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), bookmark_id)
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), bookmark_id)
    paragraph._p.insert(0, start)
    paragraph._p.append(end)
    return name


def add_internal_link(paragraph, text: str, anchor: str, *, color: str = BLUE,
                      bold: bool = False, size: float | None = None) -> None:
    """Append a clickable hyperlink to a bookmark inside the same DOCX."""
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("w:anchor"), anchor_name(anchor))
    run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    run.append(r_pr)
    fonts = OxmlElement("w:rFonts")
    fonts.set(qn("w:ascii"), FONT_BODY)
    fonts.set(qn("w:hAnsi"), FONT_BODY)
    r_pr.append(fonts)
    color_el = OxmlElement("w:color")
    color_el.set(qn("w:val"), color)
    r_pr.append(color_el)
    if bold:
        r_pr.append(OxmlElement("w:b"))
    if size is not None:
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), str(int(size * 2)))
        r_pr.append(sz)
        sz_cs = OxmlElement("w:szCs")
        sz_cs.set(qn("w:val"), str(int(size * 2)))
        r_pr.append(sz_cs)
    text_el = OxmlElement("w:t")
    text_el.text = str(text)
    run.append(text_el)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def add_bookmarked_heading(doc, text: str, *, level: int, anchor: str,
                           band: str | None = None):
    """Add a real Word heading plus an internal-navigation bookmark."""
    paragraph = doc.add_heading(text, level=level)
    add_bookmark(paragraph, anchor)
    if band:
        colors = {
            "unit": ("F5D8C2", DARK_BLUE, BLUE),
            "section": ("FBEDE2", INK, AMBER),
        }
        fill, text_color, border_color = colors.get(band, colors["section"])
        paragraph.paragraph_format.left_indent = Inches(0.08)
        paragraph.paragraph_format.right_indent = Inches(0.04)
        p_pr = paragraph._p.get_or_add_pPr()
        shading = OxmlElement("w:shd")
        shading.set(qn("w:fill"), fill)
        p_pr.append(shading)
        borders = OxmlElement("w:pBdr")
        left = OxmlElement("w:left")
        left.set(qn("w:val"), "single")
        left.set(qn("w:sz"), "22")
        left.set(qn("w:space"), "7")
        left.set(qn("w:color"), border_color)
        borders.append(left)
        p_pr.append(borders)
        for run in paragraph.runs:
            _set_font(run, color=text_color, bold=True)
    return paragraph


def add_back_to_contents(doc, labels: Labels | None = None) -> None:
    labels = labels or DEFAULT_LABELS
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(1)
    paragraph.paragraph_format.space_after = Pt(5)
    paragraph.paragraph_format.keep_with_next = True
    add_internal_link(paragraph, labels("back_to_contents"), "contents", color=DARK_BLUE, size=8.5)


def add_label(doc, text: str, *, size: float = 9.5, color: str = MUTED,
              bold: bool = True):
    """A small caption paragraph that always stays with the block that follows it."""
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    _set_font(p.add_run(str(text)), size=size, color=color, bold=bold)
    return p


def apply_compact_density(doc, *, body_size: float = 10.5, space_after: float = 5.5,
                          line_spacing: float = 1.16) -> None:
    """Tighten body, list, and heading spacing so pages pack without feeling padded."""
    normal = doc.styles["Normal"]
    normal.font.size = Pt(body_size)
    normal.paragraph_format.space_after = Pt(space_after)
    normal.paragraph_format.line_spacing = line_spacing
    for name in ("List Bullet", "List Number"):
        style = doc.styles[name]
        style.font.size = Pt(body_size)
        style.paragraph_format.space_after = Pt(max(1, space_after - 2))
        style.paragraph_format.line_spacing = max(1.0, line_spacing - 0.05)
    for level, before, after in ((1, 14, 7), (2, 11, 5), (3, 8, 4), (4, 6, 3)):
        style = doc.styles[f"Heading {level}"]
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)


def style_document(doc, title_text: str, subtitle_text: str, *, course_code: str = "",
                   institution: str = "IU International University of Applied Sciences",
                   source_note: str | None = None, kicker: str = "UNIVERSITY COURSE STUDY PACK",
                   whats_inside: str | None = None, labels: Labels | None = None) -> None:
    """Apply the compact-reference-guide preset and create front matter.

    ``institution`` is supplied by the builder from ``meta.institution`` (falling back
    to IU) so non-IU courses are not mislabelled. ``labels`` localizes the fixed
    chrome; when omitted, English is used."""
    labels = labels or DEFAULT_LABELS
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = section.right_margin = Inches(1)
    section.bottom_margin = section.left_margin = Inches(1)
    section.header_distance = section.footer_distance = Inches(0.492)
    section.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    _set_style_font(normal)
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string(INK)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(7)
    normal.paragraph_format.line_spacing = 1.18

    tokens = {
        1: (19, DARK_BLUE, 18, 9),
        2: (14.5, BLUE, 13, 6),
        3: (12.5, TEAL, 9, 4),
        4: (11, PURPLE, 7, 3),
    }
    for level, (size, color, before, after) in tokens.items():
        style = doc.styles[f"Heading {level}"]
        _set_style_font(style)
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
    _configure_lists(doc)

    background = doc._element.find(qn("w:background"))
    if background is None:
        background = OxmlElement("w:background")
        doc._element.insert(0, background)
    background.set(qn("w:color"), PEARL)

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _set_font(header.add_run(f"{course_code}  |  {subtitle_text}".strip(" |")),
              size=8.5, color=MUTED)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _set_font(footer.add_run("Page "), size=8.5, color=MUTED)
    _add_page_field(footer)

    kicker_p = doc.add_paragraph()
    kicker_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    kicker_p.paragraph_format.space_before = Pt(26)
    kicker_p.paragraph_format.space_after = Pt(10)
    if kicker:
        _set_font(kicker_p.add_run(kicker), size=10, color=TEAL, bold=True)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_after = Pt(6)
    _set_font(title.add_run(title_text), size=28, color=DARK_BLUE, bold=True)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_after = Pt(12)
    _set_font(subtitle.add_run(subtitle_text), size=15, color=PURPLE)

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.paragraph_format.space_after = Pt(10)
    _set_font(meta.add_run(" | ".join(x for x in (course_code, institution) if x)),
              size=9.5, color=MUTED)
    if source_note:
        note = doc.add_paragraph()
        note.alignment = WD_ALIGN_PARAGRAPH.CENTER
        note.paragraph_format.space_before = Pt(2)
        note.paragraph_format.space_after = Pt(4)
        _set_font(note.add_run(source_note), size=9, color=MUTED, italic=True)
    add_horizontal_line(doc)
    if whats_inside:
        add_callout(doc, whats_inside, label=labels("whats_inside"), kind="info")

    doc.core_properties.title = f"{title_text} - {subtitle_text}"
    doc.core_properties.subject = "Source-grounded university study materials"
    _enable_field_updates(doc)


def add_contents_page(doc, entries: Sequence, *,
                      page_break_after: bool = True,
                      labels: Labels | None = None) -> None:
    """Add a clickable, headless-safe index backed by real Word bookmarks."""
    labels = labels or DEFAULT_LABELS
    heading = doc.add_heading(labels("interactive_index"), level=1)
    add_bookmark(heading, "contents")
    note = doc.add_paragraph()
    _set_font(
        note.add_run(labels("index_hint")),
        size=9,
        color=MUTED,
        italic=True,
    )
    for entry in entries:
        if len(entry) == 3:
            title, anchor, children = entry
        else:
            title, children = entry
            anchor = anchor_name(title)
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = bool(children)
        p_pr = p._p.get_or_add_pPr()
        shading = OxmlElement("w:shd")
        shading.set(qn("w:fill"), PALE_BLUE)
        p_pr.append(shading)
        add_internal_link(p, title, anchor, color=DARK_BLUE, bold=True, size=10.5)
        for child in children:
            child_title, child_anchor = child if isinstance(child, (list, tuple)) else (child, child)
            item = doc.add_paragraph(style="List Bullet")
            item.paragraph_format.left_indent = Inches(0.5)
            item.paragraph_format.first_line_indent = Inches(-0.18)
            add_internal_link(item, str(child_title), str(child_anchor), color=BLUE, size=9.75)
    if page_break_after:
        doc.add_page_break()


def add_horizontal_line(doc) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(5)
    p_pr = p._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "D0D5DD")
    borders.append(bottom)
    p_pr.append(borders)


def add_callout(doc, text: str, label: str = "Key point", *, kind: str = "info",
                auto_math: bool = False):
    palette = {
        "info": (DARK_BLUE, PALE_BLUE),
        "key": (TEAL, PALE_TEAL),
        "note": (PURPLE, PALE_PURPLE),
        "prompt": (PURPLE, PALE_PURPLE),
        "tip": (GREEN, PALE_GREEN),
        "success": (GREEN, PALE_GREEN),
        "exam": (AMBER, PALE_AMBER),
        "warning": (RISK, PALE_RED),
        "risk": (RISK, PALE_RED),
        "trap": (RISK, PALE_RED),
    }
    color, fill = palette.get(kind, palette["info"])
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.18)
    p.paragraph_format.right_indent = Inches(0.08)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.keep_together = True
    p_pr = p._p.get_or_add_pPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    p_pr.append(shading)
    borders = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "18")
    left.set(qn("w:space"), "8")
    left.set(qn("w:color"), color)
    borders.append(left)
    p_pr.append(borders)
    _set_font(p.add_run(f"{label}: "), color=color, bold=True)
    add_rich_text(p, text, color=INK, auto_math=auto_math)
    return p


def add_prompt_box(doc, prompt: str, *, unit_label: str,
                   labels: Labels | None = None) -> None:
    """Render a copy-ready unit tutor prompt with visible learner command options."""
    labels = labels or DEFAULT_LABELS
    add_callout(
        doc,
        prompt,
        label=f"{labels('prompt_copy_into')} - {unit_label}",
        kind="prompt",
        auto_math=True,
    )
    commands = doc.add_paragraph()
    commands.paragraph_format.left_indent = Inches(0.22)
    commands.paragraph_format.space_after = Pt(9)
    _set_font(commands.add_run(f"{labels('prompt_try')}: "), size=9, color=PURPLE, bold=True)
    _set_font(
        commands.add_run(labels("prompt_commands")),
        size=9,
        color=MUTED,
        italic=True,
    )


def add_example_heading(doc, title: str, difficulty: str, *, level: int = 3,
                        labels: Labels | None = None):
    """Add a difficulty-coded real heading for a worked example.

    Colour keys on the English difficulty stem (the router-invariant), while the
    DISPLAYED difficulty word is localized so a translated pack reads natively."""
    labels = labels or DEFAULT_LABELS
    normalized = str(difficulty).strip().lower()
    if normalized.startswith("easy"):
        color, fill = GREEN, PALE_GREEN
        display = labels("easy")
    elif normalized.startswith("medium") or "intermediate" in normalized:
        color, fill = AMBER, PALE_AMBER
        display = labels("medium")
    elif normalized.startswith("hard"):
        color, fill = RISK, PALE_RED
        display = labels("hard")
    else:
        color, fill = RISK, PALE_RED
        display = labels("worked") if not str(difficulty).strip() else str(difficulty)
    paragraph = doc.add_heading(level=level)
    paragraph.paragraph_format.left_indent = Inches(0.08)
    paragraph.paragraph_format.right_indent = Inches(0.04)
    p_pr = paragraph._p.get_or_add_pPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    p_pr.append(shading)
    borders = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "20")
    left.set(qn("w:space"), "7")
    left.set(qn("w:color"), color)
    borders.append(left)
    p_pr.append(borders)
    # The difficulty prefix is chrome; the title may contain inline math (e.g. an example
    # titled "Expected value E[X^2]"), so render it with auto_math so bare tokens become
    # native equations instead of leaking as literal pseudo-LaTeX.
    _set_font(paragraph.add_run(f"{display.upper()} - "), color=color, bold=True)
    add_rich_text(paragraph, str(title), color=color, bold=True, auto_math=True)
    return paragraph


def add_definition_box(doc, term: str, definition: str, *, auto_math: bool = True) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.18)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(5)
    # The term can itself contain inline math (e.g. "Category counts n_k"); render it with
    # auto_math so it does not leak as literal pseudo-LaTeX.
    add_rich_text(p, f"{term}: ", color=DARK_BLUE, bold=True, auto_math=auto_math)
    add_rich_text(p, definition, color=INK, auto_math=auto_math)


def add_equation(doc, expression: str, *, label: str | None = None) -> None:
    if label:
        p_label = doc.add_paragraph()
        p_label.paragraph_format.space_after = Pt(2)
        p_label.paragraph_format.keep_with_next = True
        _set_font(p_label.add_run(label), size=9.5, color=MUTED, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_together = True
    p.paragraph_format.left_indent = Inches(0.12)
    p.paragraph_format.right_indent = Inches(0.12)
    p_pr = p._p.get_or_add_pPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), "F6FAFF")
    p_pr.append(shading)
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "3")
    bottom.set(qn("w:color"), "C9DDF8")
    borders.append(bottom)
    p_pr.append(borders)
    append_display_math(p, expression, size_pt=12, color=INK)


def add_code_block(doc, code: str, *, label: str | None = None, language: str | None = None) -> None:
    """Render executable source as code, never as a mathematical equation."""
    if label:
        p_label = doc.add_paragraph()
        p_label.paragraph_format.space_after = Pt(2)
        p_label.paragraph_format.keep_with_next = True
        _set_font(p_label.add_run(label), size=9.5, color=MUTED, bold=True)
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.18)
    p.paragraph_format.right_indent = Inches(0.08)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.05
    p.paragraph_format.keep_together = len(str(code).splitlines()) <= 28
    p_pr = p._p.get_or_add_pPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), "F7F0E8")
    p_pr.append(shading)
    from tools.code_presentation import append_code
    append_code(p,str(code),language=language,font=FONT_CODE)


def resolve_asset_path(src: str, base_dirs: Sequence[Path]) -> Path | None:
    """Locate a figure file named in the contract against a list of base dirs.

    Absolute paths are honoured directly; otherwise each base dir is tried in order
    (typically the course input folder, then the output ``assets/`` folder). Returns
    ``None`` when nothing matches so the caller can degrade to a text placeholder
    rather than crash the build."""
    if not src:
        return None
    candidate = Path(str(src)).expanduser()
    if candidate.is_absolute():
        return candidate if candidate.is_file() else None
    for base in base_dirs:
        resolved = (Path(base) / candidate).resolve()
        if resolved.is_file():
            return resolved
    return None


def add_image(doc, src: str, *, base_dirs: Sequence[Path] | None = None,
              caption: str | None = None, alt_text: str | None = None,
              max_width_in: float = 6.0, labels: Labels | None = None):
    """Embed a figure scaled to the content width, with an optional caption.

    Diagrams are the content in visual subjects; this renders the actual image rather
    than only describing it. If the file cannot be found or python-docx cannot read it,
    a visible placeholder callout is emitted instead so the gap is auditable and the
    build still completes."""
    labels = labels or DEFAULT_LABELS
    base_dirs = list(base_dirs or [])
    resolved = resolve_asset_path(src, base_dirs)
    if resolved is None:
        add_callout(
            doc,
            f"[{src}]" + (f" - {caption}" if caption else ""),
            label=labels("missing_figure"),
            kind="warning",
        )
        return None
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_together = True
    run = p.add_run()
    try:
        # Add at native size first so we can preserve aspect ratio when clamping.
        shape = run.add_picture(str(resolved))
    except Exception as exc:  # unreadable/oversized image: keep the build alive
        add_callout(
            doc,
            f"[{src} - {type(exc).__name__}]",
            label=labels("figure_error"),
            kind="warning",
        )
        return None
    shape._inline.docPr.set('descr', str(alt_text or caption or ('Illustration: ' + Path(src).stem)))
    shape._inline.docPr.set('title', str(caption or Path(src).stem))
    # Clamp to the printable width, preserving aspect ratio.
    limit = Inches(max_width_in)
    if shape.width and shape.width > limit and shape.height:
        shape.height = int(shape.height * (limit / shape.width))
        shape.width = int(limit)
    if caption:
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_after = Pt(6)
        _set_font(cap.add_run(str(caption)), size=9, color=MUTED, italic=True)
    return resolved


def add_figures(doc, figures: Sequence, *, base_dirs: Sequence[Path] | None = None,
                labels: Labels | None = None) -> None:
    """Render a list of figure entries (str path or {src/file, caption, alt})."""
    for fig in figures or []:
        if isinstance(fig, str):
            src, caption, alt = fig, None, None
        else:
            src = fig.get("src") or fig.get("file") or fig.get("path") or ""
            caption = fig.get("caption") or fig.get("title")
            alt = fig.get("alt") or fig.get("alt_text")
        add_image(doc, src, base_dirs=base_dirs, caption=caption, alt_text=alt,
                  labels=labels)


def add_table_with_header(doc, headers: Sequence[str], rows: Iterable[Sequence[object]],
                          *, widths_dxa: Sequence[int] | None = None,
                          auto_math: bool = True,
                          body_size: float = 9.25):
    """``auto_math`` controls only the aggressive legacy-token detection inside cells;
    explicit ``$...$`` spans always render as equations. Pass ``auto_math=False`` for
    language/prose tables where tokens like 'W-question' must not be read as math."""
    if not headers:
        raise ValueError("Table requires at least one header")
    # Short rows can omit empty cells. Extra cells are data: never silently drop
    # authored content to make it fit a table header.
    ncols = len(headers)
    for index, row in enumerate(rows):
        if len(row) > ncols:
            raise ValueError(f"Table row {index + 1} has {len(row)} cells for {ncols} headers")
    rows = [
        (list(row) + [""] * (ncols - len(row)))[:ncols]
        for row in rows
    ]
    if widths_dxa is None:
        base, rem = divmod(CONTENT_WIDTH_DXA, len(headers))
        widths_dxa = [base + (1 if i < rem else 0) for i in range(len(headers))]
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    _set_table_geometry(table, list(widths_dxa))
    _set_repeat_table_header(table.rows[0])
    for idx, header in enumerate(headers):
        cell = table.rows[0].cells[idx]
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_shading(cell, BLUE)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        # Headers may contain inline math (e.g. "Gamma$(\alpha,\beta)$"); render it as
        # native equations rather than literal text.
        if "$" in str(header):
            add_rich_text(p, str(header), size=9.5, color=WHITE, bold=True, auto_math=True)
        else:
            _set_font(p.add_run(str(header)), size=9.5, color=WHITE, bold=True)
    for r_idx, values in enumerate(rows, start=1):
        _set_row_cant_split(table.rows[r_idx])
        for c_idx, value in enumerate(values):
            cell = table.rows[r_idx].cells[c_idx]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if r_idx % 2 == 0:
                set_cell_shading(cell, "F7EDE4")
            else:
                set_cell_shading(cell, "FFFDFC")
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            add_rich_text(p, str(value), size=body_size, color=INK, auto_math=auto_math)
    if len(rows) <= 8:
        for row in table.rows[:-1]:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.keep_with_next = True
    # Minimal guard paragraph: Word merges visually-adjacent tables, but the old
    # full-height spacer wasted vertical space. Keep it near-invisible.
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(2)
    spacer.paragraph_format.line_spacing = 1.0
    for run in spacer.runs:
        run.font.size = Pt(2)
    return table


def _render_working_cell(cell, work: str, render_as: str) -> None:
    """Render one solution step's 'Working' cell as native math, code, or prose."""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.05
    render_as = (render_as or "math").lower()
    # Mixed prose is not a mathematical expression. Explicit dollar-delimited
    # equations remain native math through add_rich_text's inline parser.
    plain = re.sub(r"\\[A-Za-z]+", "", str(work))
    if render_as == "math" and ("$" in str(work) or (not re.search(r"\\[A-Za-z]+", str(work)) and re.search(r"(?:[A-Za-z]{3,}\s+){2}", plain))):
        render_as = "text"
    if render_as == "code":
        _set_font(paragraph.add_run(str(work)), name=FONT_CODE, size=9.5, color=INK)
    elif render_as == "text":
        add_rich_text(paragraph, str(work), size=9.75, color=INK, auto_math=False)
    else:
        append_inline_math(paragraph, str(work), size_pt=11, color=INK)


def add_steps_table(doc, steps: Sequence, *, show_reason: bool = True,
                    labels: Labels | None = None):
    """Render a solution as ONE compact marking-scheme table: [# | Working | Why].

    Each step is a string or a dict with ``work``/``reason``/``format``. Native Word
    equations live in the Working column; the muted reason column reads like the method
    marks an examiner awards. This replaces the old one-shaded-box-plus-callout-per-step
    layout that spread short derivations across the page.
    """
    labels = labels or DEFAULT_LABELS
    steps = list(steps)
    if not steps:
        return None
    has_reason = show_reason and any(
        isinstance(s, dict) and str(s.get("reason", "")).strip() for s in steps
    )
    if has_reason:
        headers = [labels("steps_num"), labels("steps_working"), labels("steps_why")]
        widths = [560, 5200, 3600]
    else:
        headers = [labels("steps_num"), labels("steps_working")]
        widths = [560, 8800]
    table = doc.add_table(rows=1 + len(steps), cols=len(headers))
    table.style = "Table Grid"
    _set_table_geometry(table, widths)
    _set_repeat_table_header(table.rows[0])
    for idx, header in enumerate(headers):
        cell = table.rows[0].cells[idx]
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_shading(cell, PALE_BLUE)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        if idx == 1:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        elif idx == 0:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _set_font(p.add_run(str(header)), size=9.5, color=DARK_BLUE, bold=True)
    for r_idx, step in enumerate(steps, start=1):
        if isinstance(step, str):
            work, reason, render_as = step, "", "math"
        else:
            work = str(step.get("work", ""))
            reason = str(step.get("reason", ""))
            render_as = str(step.get("format", "math"))
        row = table.rows[r_idx]
        _set_row_cant_split(row)
        if r_idx % 2 == 0:
            for cell in row.cells:
                set_cell_shading(cell, "F8FAFC")
        num_cell = row.cells[0]
        num_cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        np = num_cell.paragraphs[0]
        np.alignment = WD_ALIGN_PARAGRAPH.CENTER
        np.paragraph_format.space_after = Pt(0)
        _set_font(np.add_run(str(r_idx)), size=9, color=MUTED, bold=True)
        _render_working_cell(row.cells[1], work, render_as)
        row.cells[1].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        if has_reason:
            reason_cell = row.cells[2]
            reason_cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            rp = reason_cell.paragraphs[0]
            rp.paragraph_format.space_after = Pt(0)
            rp.paragraph_format.line_spacing = 1.05
            add_rich_text(rp, reason, size=9, color=MUTED, auto_math=False)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(2)
    for run in spacer.runs:
        run.font.size = Pt(2)
    return table


def add_worked_example_index(doc, rows: Sequence[Sequence[str]], *,
                             workbook_name: str = "Worked_Examples.docx",
                             section_label: str = "",
                             labels: Labels | None = None) -> None:
    """In the Study Guide, list a section's worked examples compactly and point to
    the workbook that holds the full step-by-step solutions."""
    labels = labels or DEFAULT_LABELS
    pointer = f" ({labels('full_solutions_in')} {workbook_name}"
    if section_label:
        pointer += f", §{section_label}"
    pointer += ")"
    add_label(doc, labels("worked_examples") + pointer, size=10, color=TEAL)
    add_table_with_header(
        doc,
        [labels("example"), labels("level"), labels("final_answer")],
        list(rows),
        widths_dxa=[3300, 1200, 4860],
        body_size=8.25,
    )


def add_source_note(doc, refs: Sequence[dict | str], *, label: str = "Sources") -> None:
    names = []
    for ref in refs:
        if isinstance(ref, str):
            names.append(ref)
            continue
        name = ref.get("file", "Source")
        if ref.get("pages"):
            name += f", pp. {ref['pages']}"
        names.append(name)
    if names:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(6)
        _set_font(p.add_run(f"{label}: " + "; ".join(names)), size=8.5, color=MUTED, italic=True)


def resolve_course_dir(course_slug: str | None = None, input_dir: str | Path | None = None) -> Path:
    """Resolve an explicit course folder, retaining slug mode for compatibility."""
    if input_dir is not None:
        path = Path(input_dir).expanduser().resolve()
    elif course_slug:
        path = Path(get_course_path(course_slug)).resolve()
    else:
        raise ValueError("Provide either course_slug or input_dir")
    if not path.is_dir():
        raise FileNotFoundError(f"Course folder not found: {path}")
    return path

def default_pack_dir(course_dir: str | Path, output_dir: str | Path | None = None,
                     *, create: bool = True) -> Path:
    """Return the path-first output root, defaulting to <course_dir>/study_pack."""
    source = Path(course_dir).expanduser().resolve()
    path = Path(output_dir).expanduser().resolve() if output_dir else source / "study_pack"
    if path == source or source in path.parents:
        # A nested output is intentional and keeps generated files beside the sources,
        # but the source root itself is never a valid output root.
        if path == source:
            raise ValueError("Output directory must not be the course source directory")
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return path

def pack_assets_dir(course_dir: str | Path, output_dir: str | Path | None = None,
                    *, create: bool = True) -> Path:
    path = default_pack_dir(course_dir, output_dir, create=create) / "assets"
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return path
