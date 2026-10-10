"""Measured, paginated visual layouts; never shorten a source label to make it fit.

Each returned panel fits the guide's image area at a readable scale. Sequence
continuations are labelled; maps and comparisons never gain causal arrows.
The JSON specification remains the source, not these display fragments.
"""
from __future__ import annotations

import math
from pathlib import Path
import re

WIDTH = 1200
MAX_HEIGHT = 1040
MARGIN = 42
TITLE_SIZE = 30
BODY_SIZE = 26
FOOT_SIZE = 24
GAP = 32
NODE_KINDS = {'flow', 'sequence', 'concept_map', 'mind_map', 'contrast'}


def _normal(text: str) -> str:
    return ' '.join(text.split())


def _stem(stem: Path, index: int) -> Path:
    return stem if index == 0 else stem.with_name(stem.name + f'-part-{index + 1:02d}')


def _height(canvas, width, label, detail=''):
    title = len(canvas.wrapped_lines(label, width=width - 40, size=TITLE_SIZE, bold=True)) * (TITLE_SIZE + 9)
    body = len(canvas.wrapped_lines(detail, width=width - 40, size=BODY_SIZE)) * (BODY_SIZE + 9) if detail else 0
    return 36 + title + (10 + body if body else 0)


def _node(canvas, x, y, width, height, label, detail='', *, outline=None):
    from tools.visual_assets import ACCENT
    canvas.rect((x, y, x + width, y + height), outline=outline or ACCENT)
    used = canvas.text(x + 20, y + 16, label, width=width - 40, size=TITLE_SIZE, bold=True)
    if detail:
        canvas.text(x + 20, y + 26 + used, detail, width=width - 40, size=BODY_SIZE)


def _split_node(canvas, label, detail, *, width, available, index):
    """Use contiguous word spans for long details, retaining every source token."""
    numbered = re.match(r'^(?:(?:Step|Schritt)\s+\d+\b|\d+[.)]\s)', label, re.I)
    base_label = label if numbered else f'{index + 1}. {label}'
    if _height(canvas, width, base_label) > available:
        raise ValueError('Visual node title is too tall; author a short title and put its full explanation in detail')
    if _height(canvas, width, base_label, detail) <= available:
        return [{'label': base_label, 'detail': detail, 'source_index': index, 'continued': False}]
    tokens = list(re.finditer(r'\S+', detail))
    pieces = []
    start = 0
    while start < len(tokens):
        shown_label = base_label + (' (continued)' if pieces else '')
        # Binary search avoids quadratic font measurements for a long explanation.
        lo, hi, best = start + 1, len(tokens), start
        while lo <= hi:
            end = (lo + hi) // 2
            chunk = detail[tokens[start].start():tokens[end - 1].end()]
            if _height(canvas, width, shown_label, chunk) <= available:
                best = end
                lo = end + 1
            else:
                hi = end - 1
        if best == start:
            raise ValueError('A single visual token exceeds a readable panel; retain it in a native code/equation block')
        pieces.append({'label': shown_label,
                       'detail': detail[tokens[start].start():tokens[best - 1].end()],
                       'source_index': index, 'continued': bool(pieces)})
        start = best
    if _normal(' '.join(p['detail'] for p in pieces)) != _normal(detail):
        raise ValueError('Visual pagination did not preserve the source detail')
    return pieces


def node_panels(spec: dict, stem: Path) -> list[dict]:
    from tools.visual_assets import Canvas, node_text, INK
    measure = Canvas()
    kind = spec['kind']
    root = str(spec.get('root') or spec['title'])
    root_lines = len(measure.wrapped_lines(root, width=WIDTH - 2 * MARGIN, size=TITLE_SIZE, bold=True))
    header = MARGIN + root_lines * (TITLE_SIZE + 9) + 26
    footer = 112
    available = MAX_HEIGHT - header - footer
    if available < 180:
        raise ValueError('Visual root title leaves no readable body area')
    # Keep short comparisons side by side. Switch to wider, paginated rows for
    # long labels instead of squeezing ten columns into a single tiny image.
    column_width = (WIDTH - 2 * MARGIN - GAP) / 2
    use_columns = kind in {'contrast', 'concept_map', 'mind_map'} and all(
        _height(measure, column_width, f'{i + 1}. {node_text(n)[0]}', node_text(n)[1]) <= min(420, available)
        for i, n in enumerate(spec['nodes'])
    )
    width = column_width if use_columns else WIDTH - 2 * MARGIN
    fragments = []
    for index, node in enumerate(spec['nodes']):
        label, detail = node_text(node)
        fragments.extend(_split_node(measure, label, detail, width=width,
                                     available=available, index=index))
    rows = []
    for start in range(0, len(fragments), 2 if use_columns else 1):
        items = fragments[start:start + (2 if use_columns else 1)]
        rows.append((items, max(_height(measure, width, p['label'], p['detail']) for p in items)))
    pages = []
    current = []
    used = 0
    for row, height in rows:
        required = height + (GAP if current else 0)
        if current and used + required > available:
            pages.append(current)
            current, used = [], 0
        current.append((row, height))
        used += height + (GAP if len(current) > 1 else 0)
    if current:
        pages.append(current)
    result = []
    for page_index, page in enumerate(pages):
        height = math.ceil(header + sum(h for _, h in page) + GAP * (len(page) - 1) + footer)
        canvas = Canvas(height=max(320, height))
        is_map = kind in {'concept_map', 'mind_map'}
        canvas.text(WIDTH / 2 if is_map else MARGIN, MARGIN, root,
                    width=WIDTH - 2 * MARGIN, size=TITLE_SIZE, bold=True, center=is_map)
        if is_map:
            # Membership branches, not directional or causal arrows. Keep the
            # trunk in the gutter so it cannot cross any labelled box.
            trunk = WIDTH / 2 if use_columns else 18
            join_y = header - 13
            centers = []
            row_y = header
            for items, row_height in page:
                centers.append(row_y + row_height / 2)
                row_y += row_height + GAP
            canvas.line([(WIDTH / 2, join_y - 8), (WIDTH / 2, join_y),
                         (trunk, join_y), (trunk, centers[-1])], fill=INK, width=2)
            for (items, _), center in zip(page, centers):
                if use_columns:
                    canvas.line([(trunk, center), (MARGIN + width, center)], fill=INK, width=2)
                    if len(items) == 2:
                        canvas.line([(trunk, center), (MARGIN + width + GAP, center)], fill=INK, width=2)
                else:
                    canvas.line([(trunk, center), (MARGIN, center)], fill=INK, width=2)
        y = header
        source_items = []
        for row_index, (items, row_height) in enumerate(page):
            for col, item in enumerate(items):
                x = MARGIN + col * (width + GAP)
                _node(canvas, x, y, width, row_height, item['label'], item['detail'])
                source_items.append(item)
            if kind in {'flow', 'sequence'} and row_index < len(page) - 1:
                canvas.line([(WIDTH / 2, y + row_height + 3), (WIDTH / 2, y + row_height + GAP - 3)], arrow=True)
            y += row_height + GAP
        if kind in {'flow', 'sequence'}:
            relationship = 'Arrows show sequence.'
        elif kind == 'contrast':
            relationship = 'Compare the labelled entries; no ranking is implied.'
        else:
            relationship = 'Branches group entries under the title; they do not imply causation.'
        continuation = f'  Part {page_index + 1}/{len(pages)}.' if len(pages) > 1 else ''
        if page_index < len(pages) - 1:
            continuation += ' Continued in the next panel.'
        canvas.text(MARGIN, canvas.height - 82, relationship + continuation,
                    width=WIDTH - 2 * MARGIN, size=FOOT_SIZE)
        target = _stem(stem, page_index)
        canvas.save(target)
        result.append({'stem': target, 'source_items': source_items, 'minimum_font_px': FOOT_SIZE})
    return result


def matrix_panels(spec: dict, stem: Path) -> list[dict]:
    """Tile large matrices with explicit source positions; never round :g values."""
    from tools.visual_assets import Canvas, INK, PAPER, font
    output = []
    for matrix_index, panel in enumerate(spec['panels']):
        measure = Canvas()
        values = panel['values']
        strings = [[str(value) for value in row] for row in values]
        label = str(panel.get('label') or f'Matrix {matrix_index + 1}')
        max_text = max(measure.draw.textlength(value, font=font(BODY_SIZE)) for row in strings for value in row)
        cell_width = max(76, math.ceil(max_text + 28))
        available_width = WIDTH - 180
        if cell_width > available_width:
            raise ValueError('A matrix value exceeds a readable cell; use an exact native numeric table')
        columns_per_part = max(1, min(len(values[0]), int(available_width // cell_width)))
        cell_height = 72
        title_h = len(measure.wrapped_lines(label, width=WIDTH - 2 * MARGIN, size=TITLE_SIZE, bold=True)) * (TITLE_SIZE + 9)
        top = MARGIN + title_h + 76
        rows_per_part = int((MAX_HEIGHT - top - 112) // cell_height)
        if rows_per_part < 1:
            raise ValueError('Matrix label leaves no room for values; author a short label and a full caption')
        for column_start in range(0, len(values[0]), columns_per_part):
            column_end = min(len(values[0]), column_start + columns_per_part)
            for row_start in range(0, len(values), rows_per_part):
                row_end = min(len(values), row_start + rows_per_part)
                height = top + (row_end - row_start) * cell_height + 112
                canvas = Canvas(height=height)
                canvas.text(MARGIN, MARGIN, label, width=WIDTH - 2 * MARGIN, size=TITLE_SIZE, bold=True)
                x0 = (WIDTH - (column_end - column_start) * cell_width) / 2
                for col in range(column_start, column_end):
                    canvas.text(x0 + (col - column_start + .5) * cell_width, top - 43, str(col + 1),
                                width=cell_width - 8, size=BODY_SIZE, center=True)
                for row_index in range(row_start, row_end):
                    y = top + (row_index - row_start) * cell_height
                    canvas.text(x0 - 32, y + 17, str(row_index + 1), width=42, size=BODY_SIZE, center=True)
                    for col in range(column_start, column_end):
                        x = x0 + (col - column_start) * cell_width
                        canvas.rect((x, y, x + cell_width, y + cell_height), fill=PAPER, outline=INK)
                        canvas.text(x + cell_width / 2, y + 17, strings[row_index][col],
                                    width=cell_width - 12, size=BODY_SIZE, center=True)
                footer = (f'Rows {row_start + 1}–{row_end}; columns {column_start + 1}–{column_end}. '
                          'Positions start at 1. Values are unchanged.')
                canvas.text(MARGIN, height - 80, footer, width=WIDTH - 2 * MARGIN, size=FOOT_SIZE)
                target = _stem(stem, len(output))
                canvas.save(target)
                output.append({'stem': target, 'minimum_font_px': FOOT_SIZE})
    return output


def panel_stem(stem: Path, index: int) -> Path:
    return _stem(stem, index)


def check_figure_text(figure) -> None:
    """Reject visible text outside the raster/SVG canvas before publishing it."""
    from matplotlib.text import Text
    figure.canvas.draw()
    renderer = figure.canvas.get_renderer()
    canvas = figure.bbox
    failures = []
    skipped = set()
    # Matplotlib allocates ticks just outside its view interval; their Text
    # objects can say visible=True even though Axis.draw does not draw them.
    for axes in figure.axes:
        for axis in (axes.xaxis, axes.yaxis):
            lower, upper = sorted(axis.get_view_interval())
            tolerance = max(1e-12, (upper-lower)*1e-10)
            for tick in [*axis.get_major_ticks(), *axis.get_minor_ticks()]:
                if (not axes.axison or not axis.get_visible()
                        or not lower-tolerance <= tick.get_loc() <= upper+tolerance):
                    skipped.update((id(tick.label1), id(tick.label2)))
    for text in figure.findobj(match=Text):
        if id(text) in skipped or not text.get_visible() or not text.get_text().strip():
            continue
        bounds = text.get_window_extent(renderer=renderer)
        # Invisible/out-of-range tick labels are not emitted by their axes.
        if text.axes is not None and text.get_clip_on():
            continue
        if bounds.x0 < canvas.x0-1 or bounds.y0 < canvas.y0-1 or bounds.x1 > canvas.x1+1 or bounds.y1 > canvas.y1+1:
            failures.append(text.get_text()[:90])
    if failures:
        raise ValueError('Visual text falls outside the figure: '+repr(failures[:4]))
