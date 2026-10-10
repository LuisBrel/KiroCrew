"""Hash-verified local raster snapshots; no network, SVG input or source execution."""
from __future__ import annotations
import base64
import hashlib
import html
import io
import math
from pathlib import Path
import re
from PIL import Image, ImageOps

LIMIT = 20 * 1024 * 1024
PIXELS = 30_000_000
BACKGROUND = (255, 255, 255, 255)


def issues(spec: dict) -> list[str]:
    if not isinstance(spec, dict):
        return ['Image asset must be an object']
    errors = []
    for field in ('src', 'sha256', 'license', 'attribution'):
        if not isinstance(spec.get(field), str) or not spec[field].strip():
            errors.append('Image asset needs ' + field)
    if not re.fullmatch('[a-f0-9]{64}', str(spec.get('sha256', ''))):
        errors.append('Image asset needs a SHA-256 digest')
    source = spec.get('src', '')
    if isinstance(source, str):
        path = Path(source)
        if (path.is_absolute() or '..' in path.parts or '\\' in source
                or any(ord(char) < 32 for char in source)
                or re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', source)):
            errors.append('Asset path must stay within the supplied source roots')
        if path.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp'}:
            errors.append('Only bounded raster image assets are accepted')
    markers = spec.get('markers', [])
    if not isinstance(markers, list):
        return errors + ['Image markers must be an array']
    if len(markers) > 8:
        errors.append('At most eight image markers')
    for mark in markers:
        if not isinstance(mark, dict):
            errors.append('Image marker must be an object')
            continue
        label = mark.get('label')
        if not isinstance(label, str) or not label.strip() or len(label) > 55:
            errors.append('Asset markers need short text labels')
        box = mark.get('box')
        if (not isinstance(box, (list, tuple)) or len(box) != 4
                or not all(isinstance(v, (float, int)) and not isinstance(v, bool) and 0 <= v <= 1 for v in box)
                or box[0] >= box[2] or box[1] >= box[3]):
            errors.append('Marker boxes must be positive normalized rectangles')
    return errors


def _approved_snapshot(spec: dict, roots: list[Path]) -> tuple[Path, bytes]:
    """Validate and return the exact bytes that rendering will decode.

    Reopening the path after a successful hash check would allow the bytes used
    for output to differ from the approved source. The bounded snapshot avoids it.
    """
    problems = issues(spec)
    if problems:
        raise ValueError('; '.join(problems))
    for supplied_root in roots:
        root = Path(supplied_root).resolve()
        candidate = (root / spec['src']).resolve()
        try:
            candidate.relative_to(root)
        except ValueError:
            continue
        if not candidate.is_file():
            continue
        with candidate.open('rb') as stream:
            raw = stream.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError('Image asset exceeds byte limit')
        if hashlib.sha256(raw).hexdigest() != spec['sha256']:
            raise ValueError('Image asset hash mismatch')
        with Image.open(io.BytesIO(raw)) as image:
            if image.width * image.height > PIXELS:
                raise ValueError('Image asset exceeds pixel limit')
            if image.format not in {'PNG', 'JPEG', 'WEBP'}:
                raise ValueError('Unapproved image format')
            if getattr(image, 'n_frames', 1) != 1:
                raise ValueError('Animated image assets need a reviewed still frame')
            if spec.get('markers') and min(image.size) < 32:
                raise ValueError('Numbered markers need an image at least 32 pixels on both axes')
            image.verify()
        return candidate, raw
    raise FileNotFoundError('Approved image not available within asset roots: ' + spec['src'])


def locate(spec: dict, roots: list[Path]) -> Path:
    """Compatibility preflight; render independently consumes a verified snapshot."""
    return _approved_snapshot(spec, roots)[0]


def render(spec: dict, stem: Path, roots: list[Path]):
    from PIL import ImageDraw, ImageFont
    from tools.reproducible_build import figure_font
    _, raw = _approved_snapshot(spec, roots)
    with Image.open(io.BytesIO(raw)) as source:
        oriented = ImageOps.exif_transpose(source).convert('RGBA')
        # Explicit compositing retains transparency as white paper, not hidden
        # RGB values that may turn transparent diagram backgrounds black.
        image = Image.alpha_composite(Image.new('RGBA', oriented.size, BACKGROUND), oriented).convert('RGB')
    image.thumbnail((1800, 1500), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(image)
    marker_sizes = []
    guide_scale = min(6.25 / image.width, 5.8 / image.height)
    for index, mark in enumerate(spec.get('markers', []), 1):
        x0, y0, x1, y1 = mark['box']
        box = (round(x0 * (image.width - 1)), round(y0 * (image.height - 1)),
               round(x1 * (image.width - 1)), round(y1 * (image.height - 1)))
        draw.rectangle(box, outline='#C8613A', width=max(2, image.width // 350))
        label = str(index)
        size = max(16, math.ceil(10 / (72 * guide_scale)))
        marker_sizes.append(size)
        font = ImageFont.truetype(str(figure_font(True)), size)
        bounds = draw.textbbox((0, 0), label, font=font, stroke_width=1)
        badge_w, badge_h = bounds[2] - bounds[0] + 10, bounds[3] - bounds[1] + 8
        if badge_w >= image.width or badge_h >= image.height:
            raise ValueError('The source image is too narrow for a readable numbered marker; use a reviewed crop or unmarked image')
        x = max(0, min(box[0] + 2, image.width - badge_w - 1))
        y = max(0, min(box[1] + 2, image.height - badge_h - 1))
        draw.rounded_rectangle((x, y, x + badge_w, y + badge_h), radius=3,
                               fill='#FFFFFF', outline='#8F3F27', width=1)
        draw.text((x + 5 - bounds[0], y + 4 - bounds[1]), label, font=font, fill='#8F3F27')
    image.info.clear()
    image.save(stem.with_suffix('.png'), optimize=True)
    payload = base64.b64encode(stem.with_suffix('.png').read_bytes()).decode()
    stem.with_suffix('.svg').write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{image.width}" height="{image.height}" viewBox="0 0 {image.width} {image.height}">'
        f'<title>{html.escape(spec["title"])}</title>'
        f'<desc>{html.escape(spec.get("alt_text", spec["title"]))}</desc>'
        f'<image width="100%" height="100%" href="data:image/png;base64,{payload}"/></svg>', encoding='utf-8')

    return [{'stem':stem, **({'minimum_font_px':min(marker_sizes)} if marker_sizes else {})}]
