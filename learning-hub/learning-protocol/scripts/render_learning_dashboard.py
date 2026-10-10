#!/usr/bin/env python3
"""Render one clean living roadmap/status DOCX plus editable visual maps."""
from __future__ import annotations

import argparse
import json
import math
import textwrap
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from _common import load_json, require_workspace

ROOT = Path(__file__).resolve().parents[1]
PROGRAM_PATHS = [ROOT / "knowledge/german-a1-b2/program.json", ROOT / "knowledge/python-zero-to-ai/program.json"]
COLORS = {"orange": "D66A1F", "dark_orange": "8C3F12", "gold": "B07A1D", "ink": "221B16", "muted": "6E6258", "pearl": "FBF8F2", "pale_orange": "F8E7D9", "pale_gold": "F7EFCF", "green": "EEF3EA", "risk": "FBECEA"}


def status_ratio(program: dict, progress: dict) -> tuple[int, int, float]:
    ids = {x["id"] for x in program.get("topics", [])}; states = [progress.get("topics", {}).get(x, {}).get("status", "not-started") for x in ids]
    complete = sum(x == "mastered" for x in states); return complete, len(ids), complete / len(ids) if ids else 0.0


def fonts(size: int, bold: bool = False):
    from PIL import ImageFont
    candidates = (["/System/Library/Fonts/Supplemental/Avenir Next.ttc", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"] if bold else ["/System/Library/Fonts/Supplemental/Avenir Next.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf"]) + ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for path in candidates:
        try: return ImageFont.truetype(path, size=size, index=1 if bold and path.endswith(".ttc") else 0)
        except OSError: continue
    return ImageFont.load_default()


def draw_roadmap(program: dict, progress: dict, output: Path) -> None:
    from PIL import Image, ImageDraw
    phases = program.get("phases", []); cols = 4
    rows = max(1, math.ceil(len(phases) / cols))
    image_height = max(1120, 165 + (rows - 1) * 275 + 235 + 80)
    image = Image.new("RGB", (1800, image_height), "#F6F2E9"); draw = ImageDraw.Draw(image)
    title_font, phase_font, body_font = fonts(52, True), fonts(26, True), fonts(20)
    draw.text((80, 55), program["title"], fill="#221B16", font=title_font)
    box_w, box_h = 390, 235; left, top = 80, 165
    for i, phase in enumerate(phases):
        row, col = divmod(i, cols)
        if row % 2: col = cols - 1 - col
        x, y = left + col * 420, top + row * 275
        ids = phase.get("topic_ids", []); mastered = sum(progress.get("topics", {}).get(t, {}).get("status") == "mastered" for t in ids)
        ratio = mastered / len(ids) if ids else 0
        fill = "#EEF3EA" if ratio else "#F8E7D9"
        draw.rounded_rectangle((x, y, x + box_w, y + box_h), radius=24, fill=fill, outline="#D66A1F", width=4)
        title = "\n".join(textwrap.wrap(f"{phase['id']}  {phase['title']}", 27)[:3])
        draw.multiline_text((x + 24, y + 20), title, fill="#221B16", font=phase_font, spacing=5)
        draw.text((x + 24, y + 142), f"Topics: {mastered}/{len(ids)} mastered", fill="#221B16", font=body_font)
        draw.rounded_rectangle((x + 24, y + 182, x + box_w - 24, y + 207), radius=12, fill="#E5D8CC")
        draw.rounded_rectangle((x + 24, y + 182, x + 24 + int((box_w - 48) * ratio), y + 207), radius=12, fill="#D66A1F")
        if i < len(phases) - 1:
            nr, nc = divmod(i + 1, cols)
            if nr % 2: nc = cols - 1 - nc
            nx, ny = left + nc * 420, top + nr * 275
            if row == nr: draw.line((x + box_w, y + box_h/2, nx, ny + box_h/2), fill="#B07A1D", width=7)
            else: draw.line((x + box_w/2, y + box_h, x + box_w/2, ny), fill="#B07A1D", width=7)
    output.parent.mkdir(parents=True, exist_ok=True); image.save(output)


def draw_handoff(output: Path) -> None:
    from PIL import Image, ImageDraw
    image = Image.new("RGB", (1800, 720), "#F6F2E9"); draw = ImageDraw.Draw(image); title_font, box_font = fonts(46, True), fonts(25, True)
    draw.text((80, 45), "External tutor continuity loop", fill="#221B16", font=title_font)
    labels = ["Repo learner state", "Generated start prompt", "External AI session", "Strict JSON report", "Learner-confirmed import", "Living status DOCX"]
    for i, label in enumerate(labels):
        x, y = 70 + (i % 3) * 575, 170 + (i // 3) * 260
        draw.rounded_rectangle((x, y, x + 500, y + 150), radius=25, fill="#F8E7D9" if i < 3 else "#F7EFCF", outline="#D66A1F", width=4)
        draw.multiline_text((x + 30, y + 45), "\n".join(textwrap.wrap(label, 27)), fill="#221B16", font=box_font, spacing=5)
        if i < 2: draw.line((x + 500, y + 75, x + 575, y + 75), fill="#B07A1D", width=7)
        elif i == 2: draw.line((x + 250, y + 150, x + 250, y + 260), fill="#B07A1D", width=7)
        elif i < 5: draw.line((x + 500, y + 75, x + 575, y + 75), fill="#B07A1D", width=7)
    output.parent.mkdir(parents=True, exist_ok=True); image.save(output)


def shade(cell, color: str) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tc_pr = cell._tc.get_or_add_tcPr(); shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), color); tc_pr.append(shd)


def repeat_table_header(row) -> None:
    from docx.oxml import OxmlElement
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))


def keep_table_row_together(row) -> None:
    from docx.oxml import OxmlElement
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))


def build_docx(ws: Path, output_dir: Path, programs: list[dict], progress: dict, reviews: dict, misconceptions: dict, maps: dict[str, Path]) -> Path:
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor
    doc = Document(); section = doc.sections[0]; section.top_margin = Inches(0.7); section.bottom_margin = Inches(0.65); section.left_margin = Inches(0.72); section.right_margin = Inches(0.72)
    styles = doc.styles
    styles["Normal"].font.name = "Aptos"; styles["Normal"].font.size = Pt(10.5); styles["Normal"].font.color.rgb = RGBColor.from_string(COLORS["ink"]); styles["Normal"].paragraph_format.space_after = Pt(6); styles["Normal"].paragraph_format.line_spacing = 1.16
    for name, size, color in (("Title", 34, "dark_orange"), ("Heading 1", 22, "dark_orange"), ("Heading 2", 15, "orange")):
        styles[name].font.name = "Aptos"; styles[name].font.size = Pt(size); styles[name].font.color.rgb = RGBColor.from_string(COLORS[color])
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; r = p.add_run("LEARNING PROTOCOL"); r.bold = True; r.font.size = Pt(12); r.font.color.rgb = RGBColor.from_string(COLORS["orange"])
    p = doc.add_paragraph(); p.style = "Title"; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.add_run("Living Roadmap & Learning Status")
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "10")
    bottom.set(qn("w:space"), "8")
    bottom.set(qn("w:color"), COLORS["orange"])
    p_bdr.append(bottom)
    p._p.get_or_add_pPr().append(p_bdr)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.add_run("German A1-B2 and Python to Production AI\nEvidence-based, continuously updateable").italic = True
    doc.add_picture(str(maps["handoff"]), width=Inches(6.85))
    doc.add_heading("Current position", level=1)
    summary = doc.add_table(rows=1, cols=4); summary.style = "Table Grid"
    repeat_table_header(summary.rows[0])
    for cell, text in zip(summary.rows[0].cells, ["Program", "Mastered", "Total topics", "Completion"]): cell.text = text; shade(cell, COLORS["orange"]); cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255,255,255)
    for program in programs:
        complete, total, ratio = status_ratio(program, progress); cells = summary.add_row().cells
        for cell, text in zip(cells, [program["title"], str(complete), str(total), f"{ratio:.0%}"]): cell.text = text
    doc.add_paragraph(f"Exact next action: {progress.get('exact_next_action', 'Not set')}")
    due = [x for x in reviews.get("items", []) if x.get("status") == "due"]; active_mis = [x for x in misconceptions.get("items", []) if x.get("status") != "resolved"]
    doc.add_paragraph(f"Due reviews: {len(due)} | Active misconceptions: {len(active_mis)} | Evidence records: {len(progress.get('evidence', []))}")
    for program in programs:
        doc.add_page_break(); doc.add_heading(program["title"], level=1)
        key = "german" if program["program_id"].startswith("german") else "python"; doc.add_picture(str(maps[key]), width=Inches(6.85))
        table = doc.add_table(rows=1, cols=4); table.style = "Table Grid"
        repeat_table_header(table.rows[0])
        for cell, text in zip(table.rows[0].cells, ["Phase", "Status", "Topics", "Gate"]): cell.text = text; shade(cell, COLORS["orange"]); cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255,255,255)
        for phase in program.get("phases", []):
            ids = phase.get("topic_ids", []); states = Counter(progress.get("topics", {}).get(x, {}).get("status", "not-started") for x in ids); mastered = states.get("mastered", 0)
            row = table.add_row(); keep_table_row_together(row); cells = row.cells
            cells[0].text = f"{phase['id']}  {phase['title']}"
            cells[1].text = "complete" if ids and mastered == len(ids) else "in progress" if any(x != "not-started" for x in states) else "not started"
            cells[2].text = f"{mastered}/{len(ids)} mastered"
            cells[3].text = (
                "Integrated task + delayed retention"
                if key == "german"
                else "Artifact + explanation + repair + delayed transfer"
            )
            for cell in cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.name = "Aptos"
                        run.font.size = Pt(9)
    doc.add_page_break(); doc.add_heading("How to use an external AI tutor", level=1)
    for text in ["Generate a start prompt from current repository state.", "Study one bounded objective with the external tutor.", "Ask the tutor to close with JSON matching tutor-session-report.schema.json.", "Send that JSON to repo-connected Codex for review.", "Confirm accurate activity evidence; the importer updates state idempotently and never promotes mastery from an unconfirmed model claim.", "Regenerate this dashboard."]:
        doc.add_paragraph(text, style="List Number")
    doc.add_heading("Commands", level=2)
    commands = [
        "python scripts/tutor_handoff.py --workspace <ws> start-prompt --program german-a1-b2 --output <prompt.md>",
        "python scripts/tutor_handoff.py --workspace <ws> report-template --program german-a1-b2 --objective \"...\" --output <report.json>",
        "python scripts/tutor_handoff.py --workspace <ws> import-report --report <report.json>",
        "python scripts/tutor_handoff.py --workspace <ws> import-report --report <report.json> --confirm",
        "python scripts/render_learning_dashboard.py --workspace <ws> --output-dir output/status",
    ]
    for command in commands:
        p = doc.add_paragraph(); r = p.add_run(command); r.font.name = "Aptos Mono"; r.font.size = Pt(8.5)
    doc.add_paragraph("Important: no finite list equals all German, and no generated document proves mastery. The knowledge banks define transparent coverage; learner evidence controls advancement.")
    footer = doc.sections[0].footer.paragraphs[0]; footer.alignment = WD_ALIGN_PARAGRAPH.CENTER; footer.add_run("Learning Protocol | living status | regenerate after confirmed sessions")
    path = output_dir / "Learning_Roadmap_Status.docx"; doc.save(path); return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument("--workspace", required=True); parser.add_argument("--output-dir", type=Path, required=True); args = parser.parse_args()
    ws = require_workspace(args.workspace); output = args.output_dir.expanduser().resolve(); output.mkdir(parents=True, exist_ok=True)
    programs = [load_json(path) for path in PROGRAM_PATHS]; progress = load_json(ws / "progress/progress.json"); reviews = load_json(ws / "reviews/review-queue.json"); misconceptions = load_json(ws / "misconceptions/misconception-log.json")
    maps = {"german": output / "maps/german-roadmap.png", "python": output / "maps/python-ai-roadmap.png", "handoff": output / "maps/tutor-handoff.png"}
    draw_roadmap(programs[0], progress, maps["german"]); draw_roadmap(programs[1], progress, maps["python"]); draw_handoff(maps["handoff"])
    docx = build_docx(ws, output, programs, progress, reviews, misconceptions, maps)
    lines = ["# Living Roadmap and Learning Status", "", f"Generated: {datetime.now(timezone.utc).isoformat()}", "", f"Exact next action: {progress.get('exact_next_action')}", ""]
    for program in programs:
        complete, total, ratio = status_ratio(program, progress); lines += [f"## {program['title']}", "", f"- Mastered: {complete}/{total} ({ratio:.0%})", ""]
    markdown = output / "Learning_Roadmap_Status.md"; markdown.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"docx": str(docx), "markdown": str(markdown), "maps": {k: str(v) for k,v in maps.items()}}, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
