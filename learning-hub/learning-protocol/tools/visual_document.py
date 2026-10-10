"""Embed and verify all visual panels using the same manifest contract.

This helper does not fetch images, modify learner state or certify visual review.
It works with a normal python-docx Document and locally rendered, hashed assets.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from PIL import Image


def _digest(path: Path) -> str:
    with path.open('rb') as stream:
        result = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def _asset(directory: Path, name, suffix: str) -> Path:
    if (not isinstance(name, str) or not name or Path(name).name != name
            or '/' in name or '\\' in name or ':' in name or any(ord(char) < 32 for char in name) or not name.endswith(suffix)):
        raise ValueError('Asset manifest needs a confined ' + suffix + ' filename')
    root = directory.resolve()
    path = (root / name).resolve()
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise ValueError('Visual asset escaped its owning directory') from exc
    return path


def visual_parts(record: dict) -> list[dict]:
    if not isinstance(record, dict):
        raise ValueError('Visual manifest entry must be an object')
    if 'parts' not in record:
        return [record]
    parts = record['parts']
    if not isinstance(parts, list) or not parts or len(parts) > 200:
        raise ValueError('Visual manifest must have 1–200 ordered parts')
    for index, part in enumerate(parts, 1):
        if (not isinstance(part, dict) or type(part.get('part')) is not int
                or part['part'] != index or type(part.get('parts')) is not int
                or part['parts'] != len(parts)):
            raise ValueError('Visual manifest part numbering is incomplete or out of order')
    if any(record.get(field) != parts[0].get(field) for field in ('png', 'svg', 'png_sha256')):
        raise ValueError('Primary visual asset differs from the first part')
    if len({part.get('png') for part in parts if isinstance(part.get('png'), str)}) != len(parts):
        raise ValueError('Duplicate or invalid visual panel filenames')
    return parts


def asset_record_errors(record: dict, directory: Path) -> list[str]:
    """Check every panel, editable SVG and retained JSON, not just the first PNG."""
    errors = []
    try:
        parts = visual_parts(record)
    except ValueError as exc:
        return [str(exc)]
    modern = 'parts' in record
    for index, part in enumerate(parts, 1):
        for suffix, field in (('.png', 'png'), ('.svg', 'svg')):
            try:
                path = _asset(Path(directory), part.get(field), suffix)
                expected = part.get(field + '_sha256')
                if not path.is_file():
                    raise ValueError('Missing ' + field + ' asset')
                if (modern or field == 'png') and (not isinstance(expected, str) or not re.fullmatch('[a-f0-9]{64}', expected)):
                    raise ValueError('Missing ' + field + ' digest')
                if expected is not None and _digest(path) != expected:
                    raise ValueError('Changed ' + field + ' asset')
                if field == 'png':
                    with Image.open(path) as image:
                        if modern and (image.width != part.get('width_px') or image.height != part.get('height_px')):
                            raise ValueError('Visual pixel dimensions differ from the manifest')
                        image.verify()
                elif modern:
                    if path.stat().st_size > 40 * 1024 * 1024:
                        raise ValueError('Editable SVG exceeds the asset bound')
                    root = ET.parse(path).getroot()
                    if root.tag != '{http://www.w3.org/2000/svg}svg':
                        raise ValueError('Editable visual is not an SVG document')
            except (OSError, ValueError, TypeError, ET.ParseError) as exc:
                errors.append(f'Visual {record.get("id", "unknown")} part {index}: {exc}')
    if modern:
        try:
            renderer=record.get('renderer')
            if not isinstance(renderer,dict):
                raise ValueError('Missing visual renderer identity')
            renderer_hash=hashlib.sha256(json.dumps(renderer,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
            if renderer_hash!=record.get('renderer_sha256'):
                raise ValueError('Visual renderer identity changed')
            path = _asset(Path(directory), record.get('specification'), '.json')
            if not isinstance(record.get('spec_file_sha256'), str) or _digest(path) != record['spec_file_sha256']:
                raise ValueError('Missing or changed visual specification')
            spec = json.loads(path.read_text(encoding='utf-8'))
            digest = hashlib.sha256(json.dumps(spec, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            if digest != record.get('spec_sha256') or spec.get('id') != record.get('id'):
                raise ValueError('Visual specification identity mismatch')
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            errors.append(str(exc))
    return errors


def add_visual_panels(doc, record: dict, spec: dict, *, max_width=6.25, max_height=5.8):
    """Add native headings/captions and all panels without shrinking type below 9pt.

    The caller emits interpretation text and questions once after the complete
    visual. Repeated panel headings only identify continuation, not new lessons.
    """
    if not isinstance(max_width, (int, float)) or isinstance(max_width, bool) or not math.isfinite(max_width) or max_width <= 0:
        raise ValueError('Visual width must be positive')
    if not isinstance(max_height, (int, float)) or isinstance(max_height, bool) or not math.isfinite(max_height) or max_height <= 0:
        raise ValueError('Visual height must be positive')
    directory = Path(record['path']).parent
    parts = visual_parts(record)
    problems = asset_record_errors(record, directory)
    if problems:
        raise ValueError('; '.join(problems))
    emitted = []
    # Preflight all sizing before modifying the document body.
    sized = []
    for part in parts:
        path = _asset(directory, part.get('png'), '.png')
        with Image.open(path) as image:
            width = min(float(max_width), float(max_height) * image.width / image.height)
            font_px = part.get('minimum_font_px')
            if font_px is not None and (not isinstance(font_px, (int, float)) or isinstance(font_px, bool)
                                       or not math.isfinite(font_px) or font_px <= 0
                                       or font_px * width / image.width * 72 < 9 - 1e-6):
                raise ValueError('Visual type would be smaller than 9pt; split this panel instead of shrinking it')
        sized.append((part, path, width))
    for index, (part, path, width) in enumerate(sized, 1):
        suffix = f' · Part {index}/{len(parts)}' if len(parts) > 1 else ''
        heading = doc.add_heading(spec['title'] + suffix, level=3)
        heading.paragraph_format.keep_with_next = True
        inline = doc.add_picture(str(path), width=Inches(width))
        picture = doc.paragraphs[-1]
        picture.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        picture.paragraph_format.keep_with_next = True
        picture.paragraph_format.space_after = Pt(4)
        inline._inline.docPr.set('title', spec['title'] + suffix)
        inline._inline.docPr.set('descr', (f'Part {index} of {len(parts)}. ' if len(parts) > 1 else '') + spec['alt_text'])
        caption = doc.add_paragraph(style='Caption')
        caption_text = spec['caption'] if index == 1 else ('Continuation of '+spec['title']+'. The caption and source conditions are given with part 1.')
        caption.add_run(caption_text + suffix)
        if spec.get('kind') == 'image_asset':
            caption.add_run(' · ' + spec['attribution'] + ' · ' + spec['license'])
        emitted.append({'part': index, 'width_inches': width})
    return emitted
