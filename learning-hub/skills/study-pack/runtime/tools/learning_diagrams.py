"""Measured educational diagrams whose labels remain meaningful without colour."""
from __future__ import annotations
import math
from pathlib import Path

KINDS = {'sentence_lanes', 'reference_graph', 'timeline'}


def issues(spec):
    if not isinstance(spec, dict):
        return ['Instructional diagram must be an object']
    errors = []
    kind = spec.get('kind')
    if not isinstance(kind, str) or kind not in KINDS:
        return ['Unsupported instructional scene']
    values = []
    if kind == 'sentence_lanes':
        columns, rows = spec.get('columns'), spec.get('rows')
        if not isinstance(columns, list) or not 2 <= len(columns) <= 5:
            errors.append('Sentence lanes require 2–5 columns and 1–5 rows')
        if not isinstance(rows, list) or not 1 <= len(rows) <= 5:
            errors.append('Sentence lanes require 2–5 columns and 1–5 rows')
        if errors:
            return errors
        values.extend(columns)
        for row in rows:
            if not isinstance(row, list) or len(row) != len(columns):
                errors.append('Sentence lane rows must match columns')
            else:
                values.extend(row)
    elif kind == 'reference_graph':
        names, objects, links = spec.get('names'), spec.get('objects'), spec.get('links')
        if not isinstance(names, list) or not 1 <= len(names) <= 5 or not isinstance(objects, list) or not 1 <= len(objects) <= 4:
            return ['Reference graph size outside bounds']
        if not isinstance(links, list) or not 1 <= len(links) <= 10:
            return ['Reference graph needs 1–10 links']
        if any(not isinstance(node, dict) for node in names + objects):
            return ['Reference nodes must be objects']
        identifiers = [node.get('id') for node in names + objects]
        if any(not isinstance(identifier, str) or not identifier.strip() or len(identifier) > 180 for identifier in identifiers):
            errors.append('Reference node IDs must be nonempty bounded strings')
        elif len(set(identifiers)) != len(identifiers):
            errors.append('Reference node IDs must be unique')
        left, right = [n.get('id') for n in names], [n.get('id') for n in objects]
        for edge in links:
            if not isinstance(edge, dict) or edge.get('from') not in left or edge.get('to') not in right:
                errors.append('Reference link has an unknown endpoint')
        values.extend(node.get('label') for node in names + objects)
    else:
        events = spec.get('events')
        if not isinstance(events, list) or not 2 <= len(events) <= 6:
            return ['Timeline requires 2–6 events']
        for event in events:
            if not isinstance(event, dict):
                errors.append('Timeline events must be objects')
                continue
            label, detail = event.get('label'), event.get('detail', '')
            if not isinstance(label, str) or not label.strip() or not isinstance(detail, str):
                errors.append('Timeline events need a text label and text detail')
            else:
                values.append(label + detail)
    if any(not isinstance(value, str) or not value.strip() or len(value) > 180 for value in values):
        errors.append('Diagram labels must be nonempty and bounded')
    return errors


def _sentence_lanes(spec, stem):
    from tools.visual_assets import Canvas
    from tools.visual_layout import WIDTH, MAX_HEIGHT, panel_stem, node_panels
    measure = Canvas()
    columns, rows = spec['columns'], spec['rows']
    width = 1100 / len(columns)
    header_h = max(len(measure.wrapped_lines(label, width=width - 20, size=28, bold=True)) * 37 for label in columns)
    row_heights = [max(90, *(measure.node_height(width - 8, value) for value in row)) for row in rows]
    if header_h > 210 or any(height > MAX_HEIGHT - header_h - 170 for height in row_heights):
        # Wide/long content remains an ordered sentence-position diagram rather
        # than illegible narrow cells. Rows are separate sequences, never linked.
        output = []
        for index, row in enumerate(rows, 1):
            local = {**spec, 'kind': 'sequence', 'title': f'Sentence {index} · {spec["title"]}',
                     'nodes': [{'label': label, 'detail': value} for label, value in zip(columns, row)]}
            output.extend(node_panels(local, panel_stem(stem, len(output))))
        return output
    pages, current, used = [], [], 0
    available = MAX_HEIGHT - header_h - 160
    for index, height in enumerate(row_heights):
        if current and used + height + 20 > available:
            pages.append(current)
            current, used = [], 0
        current.append((index, height))
        used += height + 20
    if current:
        pages.append(current)
    result = []
    for page_index, page in enumerate(pages):
        height = math.ceil(120 + header_h + sum(h + 20 for _, h in page))
        canvas = Canvas(height=height)
        for col, label in enumerate(columns):
            canvas.text(50 + (col + .5) * width, 24, label, width=width - 20, size=28, bold=True, center=True)
        y = 45 + header_h
        for row_index, row_height in page:
            for col, value in enumerate(rows[row_index]):
                canvas.node(54 + col * width, y, width - 8, row_height, value, label_bold=False)
            y += row_height + 20
        label = 'Each column is a sentence position, not necessarily one word.'
        canvas.text(50, height - 50, label, width=1100, size=24)
        target = panel_stem(stem, page_index)
        canvas.save(target)
        result.append({'stem': target, 'minimum_font_px': 24})
    return result


def _reference_graph(spec, stem):
    from tools.visual_assets import Canvas
    from tools.visual_layout import MAX_HEIGHT, panel_stem
    measure = Canvas()
    width = 465
    gap = 20
    heights = {node['id']: max(100, measure.node_height(width, node['label'])) for node in spec['names'] + spec['objects']}
    available = MAX_HEIGHT - 190
    by_id = {node['id']: node for node in spec['names'] + spec['objects']}
    left_order = [node['id'] for node in spec['names']]
    right_order = [node['id'] for node in spec['objects']]
    units = [({'from': edge['from'], 'to': edge['to']}, {edge['from']}, {edge['to']}) for edge in spec['links']]
    linked = {value for edge in spec['links'] for value in (edge['from'], edge['to'])}
    units += [(None, {identifier}, set()) for identifier in left_order if identifier not in linked]
    units += [(None, set(), {identifier}) for identifier in right_order if identifier not in linked]

    def needed(ids):
        return sum(heights[i] for i in ids) + max(0, len(ids) - 1) * gap

    pages = []
    current, left, right = [], set(), set()
    for edge, names, objects in units:
        if current and max(needed(left | names), needed(right | objects)) > available:
            pages.append((current, left, right))
            current, left, right = [], set(), set()
        if max(needed(left | names), needed(right | objects)) > available:
            raise ValueError('Reference labels exceed a readable panel')
        current.append(edge)
        left |= names
        right |= objects
    if current:
        pages.append((current, left, right))
    result = []
    for index, (edges, left, right) in enumerate(pages):
        body_height = max(needed(left), needed(right), 160)
        canvas = Canvas(height=math.ceil(body_height + 190))
        canvas.text(282, 25, 'Names', width=width, size=30, bold=True, center=True)
        canvas.text(917, 25, 'Objects / buffers', width=width, size=30, bold=True, center=True)
        positions = {}
        for x, ids in ((50, [i for i in left_order if i in left]), (685, [i for i in right_order if i in right])):
            y = 90 + (body_height - needed(ids)) / 2
            for identifier in ids:
                positions[identifier] = (x, y, heights[identifier])
                y += heights[identifier] + gap
        for edge in edges:
            if edge is None:
                continue
            x, y, h = positions[edge['from']]
            xx, yy, hh = positions[edge['to']]
            canvas.line([(x + width, y + h / 2), (xx, yy + hh / 2)], arrow=True)
        for identifier, (x, y, height) in positions.items():
            canvas.node(x, y, width, height, by_id[identifier]['label'],
                        label_bold=len(by_id[identifier]['label']) <= 70)
        footer = 'Arrows mean “refers to”; another name does not imply a copy.'
        if len(pages) > 1:
            footer += ' Repeated nodes in later panels are the same objects.'
        canvas.text(50, canvas.height - 83, footer, width=1100, size=24)
        target = panel_stem(stem, index)
        canvas.save(target)
        result.append({'stem': target, 'minimum_font_px': 24})
    return result


def render(spec, stem: Path):
    problems = issues(spec)
    if problems:
        raise ValueError('; '.join(problems))
    if spec['kind'] == 'sentence_lanes':
        return _sentence_lanes(spec, stem)
    if spec['kind'] == 'reference_graph':
        return _reference_graph(spec, stem)
    from tools.visual_layout import node_panels
    # Uniform event order is not a proportional elapsed-time scale.
    local = {**spec, 'kind': 'sequence', 'nodes': spec['events'],
             'title': spec['title'] + ' · event order (not a time scale)'}
    return node_panels(local, stem)
