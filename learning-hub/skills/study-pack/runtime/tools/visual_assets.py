"""Deterministic teaching visuals from a small, non-executable JSON grammar.

PNG assets are embedded in the unified guide. Editable SVG and JSON specifications
remain internal build assets. Mathematical/data plots are drawn from explicit,
finite samples: no eval, model-generated plotting code, or invented measurements.
"""
from __future__ import annotations
import hashlib
import html
import json
import math
import os
import re
import textwrap
import tempfile
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from tools.visual_scenes import SCENE_KINDS
from tools.learning_diagrams import KINDS as LEARNING_KINDS
from tools.concept_illustrations import KINDS as ILLUSTRATION_KINDS
KINDS = {"concept_map", "mind_map", "flow", "sequence", "contrast", "matrix", "plot", "camera", "image_comparison"} | SCENE_KINDS | LEARNING_KINDS | ILLUSTRATION_KINDS | {"image_asset"}
PORTABLE_KINDS = {"architecture", "layered_stack"}
INK, ACCENT, PAPER, WARM = "#221B16", "#D66A1F", "#FFFFFF", "#FBF8F2"


def visual_issues(spec: dict, *, portable: bool = False) -> list[str]:
    """Report malformed JSON as validation errors, not Python tracebacks."""
    if not isinstance(spec, dict):
        return ["visual must be an object"]
    problems = []
    for field in ("id", "kind", "title", "purpose", "caption", "alt_text"):
        value = spec.get(field)
        if not isinstance(value, str) or not value.strip():
            problems.append(f"visual.{field} must be non-empty text")
    kind = spec.get("kind")
    available = KINDS | PORTABLE_KINDS if portable else KINDS
    if not isinstance(kind, str) or kind not in available:
        return problems + ["unsupported visual kind"]
    limits = {"id": 180, "title": 150, "purpose": 4000, "caption": 12000, "alt_text": 120000}
    for field, maximum in limits.items():
        value = spec.get(field)
        if isinstance(value, str) and len(value) > maximum:
            problems.append(f"visual.{field} exceeds {maximum} characters; author a bounded visual")
    if kind in PORTABLE_KINDS:
        from tools.guide_html.svg import problems as svg_problems
        problems.extend(svg_problems(spec))

    def finite(value):
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return False
        try:
            return math.isfinite(value)
        except (ValueError, OverflowError):
            return False

    if kind == "plot":
        for field in ("x_label", "y_label"):
            value = spec.get(field)
            if not isinstance(value, str) or not value.strip() or len(value) > 200:
                problems.append("graphs require bounded labelled axes including units where relevant")
        series = spec.get("series")
        if not isinstance(series, list) or not 1 <= len(series) <= 12:
            problems.append("graph requires one to twelve data series")
        else:
            for item in series:
                if not isinstance(item, dict):
                    problems.append("graph series must be an object")
                    continue
                xs, ys = item.get("x"), item.get("y")
                if not isinstance(xs, list) or not isinstance(ys, list) or not 1 <= len(xs) <= 2000 or len(xs) != len(ys):
                    problems.append("graph series lengths must match and be bounded")
                elif not all(finite(v) for v in xs + ys):
                    problems.append("graph samples must be finite numeric values")
                if "label" in item and (not isinstance(item["label"], str) or not item["label"].strip() or len(item["label"]) > 200):
                    problems.append("graph series labels must be nonempty text of at most 200 characters")
    if kind in {"flow", "sequence", "concept_map", "mind_map", "contrast"}:
        nodes = spec.get("nodes")
        if not isinstance(nodes, list) or not 1 <= len(nodes) <= 100:
            problems.append("diagrams require one to one hundred nodes; long diagrams are paginated")
        else:
            total = 0
            for node in nodes:
                if isinstance(node, str):
                    label, detail = node, ""
                elif isinstance(node, dict):
                    label, detail = node.get("label"), node.get("detail", "")
                else:
                    problems.append("diagram nodes must be text or labelled objects")
                    continue
                if not isinstance(label, str) or not label.strip() or len(label) > 400:
                    problems.append("diagram node labels need 1–400 characters")
                if not isinstance(detail, str) or len(detail) > 10000:
                    problems.append("diagram details must be text of at most 10000 characters")
                total += len(label) if isinstance(label, str) else 0
                total += len(detail) if isinstance(detail, str) else 0
            if total > 100000:
                problems.append("diagram text exceeds the bounded 100000-character layout budget")
        if "root" in spec and (not isinstance(spec["root"], str) or not spec["root"].strip() or len(spec["root"]) > 300):
            problems.append("diagram root must be nonempty text of at most 300 characters")
    if kind == "matrix":
        panels = spec.get("panels")
        if not isinstance(panels, list) or not 1 <= len(panels) <= 3:
            problems.append("matrix illustration requires one to three panels")
        else:
            for panel in panels:
                if not isinstance(panel, dict):
                    problems.append("matrix panel must be an object")
                    continue
                rows = panel.get("values")
                if (not isinstance(rows, list) or not 1 <= len(rows) <= 9
                        or any(not isinstance(row, list) or not 1 <= len(row) <= 9 for row in rows)
                        or any(len(row) != len(rows[0]) for row in rows)):
                    problems.append("matrix must be a nonempty bounded rectangle")
                elif not all(finite(value) and len(str(value)) <= 48 for row in rows for value in row):
                    problems.append("matrix entries must be finite non-boolean numbers with bounded exact display text")
                if "label" in panel and (not isinstance(panel["label"], str) or len(panel["label"]) > 200):
                    problems.append("matrix label must be bounded text")
    if kind == "image_asset":
        from tools.visual_image_assets import issues as asset_issues
        problems.extend(asset_issues(spec))
    if kind in LEARNING_KINDS:
        from tools.learning_diagrams import issues as diagram_issues
        problems.extend(diagram_issues(spec))
    return problems


@lru_cache(maxsize=128)
def font(size: int, bold: bool = False):
    from tools.reproducible_build import figure_font
    return ImageFont.truetype(str(figure_font(bold)), size)



class Canvas:
    def __init__(self, width=1200, height=650):
        if type(width) is not int or type(height) is not int or not 1 <= width <= 6000 or not 1 <= height <= 16000 or width * height > 30000000:
            raise ValueError('Canvas dimensions must be bounded positive integers')
        self.text_bounds = []
        self.text_sizes = []
        self.width, self.height = width, height
        self.image = Image.new("RGB", (width, height), PAPER)
        self.draw = ImageDraw.Draw(self.image)
        self.svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">', f'<rect width="100%" height="100%" fill="{PAPER}"/>']

    def line(self, xy, fill=ACCENT, width=3, arrow=False, dashed=False):
        if dashed:
            for (x0, y0), (x1, y1) in zip(xy, xy[1:]):
                length = math.hypot(x1 - x0, y1 - y0)
                for start in range(0, math.ceil(length), 16):
                    end = min(start + 9, length)
                    if length:
                        self.draw.line([(x0 + (x1 - x0) * start / length, y0 + (y1 - y0) * start / length),
                                        (x0 + (x1 - x0) * end / length, y0 + (y1 - y0) * end / length)],
                                       fill=fill, width=width)
        else:
            self.draw.line(xy, fill=fill, width=width)
        pts = " ".join(f"{x},{y}" for x,y in xy)
        dash = ' stroke-dasharray="9 7"' if dashed else ''
        self.svg.append(f'<polyline points="{pts}" fill="none" stroke="{fill}" stroke-width="{width}"{dash}/>')
        if arrow:
            (x0,y0),(x,y)=xy[-2:]
            angle=math.atan2(y-y0,x-x0)
            a=(x-14*math.cos(angle-.45),y-14*math.sin(angle-.45))
            b=(x-14*math.cos(angle+.45),y-14*math.sin(angle+.45))
            self.line([a,(x,y),b],fill,width)

    def rect(self, box, fill=WARM, outline=ACCENT):
        self.draw.rounded_rectangle(box, radius=12, fill=fill, outline=outline, width=2)
        x,y,x2,y2=box
        self.svg.append(f'<rect x="{x}" y="{y}" width="{x2-x}" height="{y2-y}" rx="12" fill="{fill}" stroke="{outline}" stroke-width="2"/>')

    def wrapped_lines(self, value, *, width, size, bold=False):
        if width <= 0: raise ValueError('Text width must be positive')
        f=font(size,bold)
        lines=[]; current=""
        for word in str(value).split():
            candidate=(current+" "+word).strip()
            if self.draw.textlength(candidate,font=f)>width and current:
                lines.append(current);current=""
            if self.draw.textlength(word,font=f)>width:
                for char in word:
                    if current and self.draw.textlength(current+char,font=f)>width:
                        lines.append(current);current=""
                    current+=char
            else:
                current=(current+" "+word).strip()
        if current: lines.append(current)
        return lines

    def node_height(self, width, label, detail=""):
        title=len(self.wrapped_lines(label,width=width-34,size=28,bold=True))*37
        body=len(self.wrapped_lines(detail,width=width-34,size=26))*35 if detail else 0
        return 28+title+(6+body if detail else 0)

    def text(self, x, y, value, *, width=1000, size=28, bold=False, fill=INK, center=False):
        f=font(size,bold)
        lines=self.wrapped_lines(value,width=width,size=size,bold=bold)
        for i,line in enumerate(lines):
            xx=x-self.draw.textlength(line,font=f)/2 if center else x
            yy=y+i*(size+9)
            bounds = self.draw.textbbox((xx, yy), line, font=f)
            self.text_bounds.append(bounds)
            self.text_sizes.append(size)
            self.draw.text((xx,yy),line,font=f,fill=fill)
            weight='bold' if bold else 'normal'
            self.svg.append(f'<text x="{xx}" y="{yy+size}" font-family="DejaVu Sans,sans-serif" font-size="{size}" font-weight="{weight}" fill="{fill}">{html.escape(line)}</text>')
        return len(lines)*(size+9)

    def node(self, x, y, width, height, label, detail="", *, label_bold=True):
        needed=self.node_height(width,label,detail)
        if needed > height:
            raise ValueError(f'Diagram node needs {needed}px but only {height}px allocated: {label}')
        if x < 0 or y < 0 or x+width > self.width or y+height > self.height:
            raise ValueError('Diagram node is outside the canvas')
        self.rect((x,y,x+width,y+height))
        used=self.text(x+width/2,y+14,label,width=width-34,size=28,bold=label_bold,center=True)
        if detail:
            self.text(x+width/2,y+20+used,detail,width=width-34,size=26,center=True)

    def save(self, stem: Path):
        if any(x0 < -1 or y0 < -1 or x1 > self.width + 1 or y1 > self.height + 1
               for x0, y0, x1, y1 in self.text_bounds):
            raise ValueError('Visual text falls outside the canvas; expand or paginate the layout')
        self.image.save(stem.with_suffix('.png'), optimize=True)
        stem.with_suffix('.svg').write_text('\n'.join(self.svg+['</svg>']),encoding='utf-8')


def node_text(node):
    return (str(node.get('label','')),str(node.get('detail',''))) if isinstance(node,dict) else (str(node),'')


def _render_plot(spec: dict, stem: Path) -> list[dict]:
    """Readable series panels with identical axes and unchanged source samples."""
    from tools.concept_illustrations import pyplot
    plt = pyplot()   # headless Agg, as when concept_illustrations imported it at module load
    from tools.visual_layout import panel_stem
    series = spec['series']
    all_x = [value for item in series for value in item['x']]
    all_y = [value for item in series for value in item['y']]
    # Shared ranges ensure a later panel cannot make the same value look larger.
    # Matplotlib supplies a safe nonsingular range for constant data.
    from matplotlib.transforms import nonsingular
    x0, x1 = nonsingular(min(all_x), max(all_x), expander=.05)
    y0, y1 = nonsingular(min(all_y), max(all_y), expander=.05)
    xpad = (x1-x0)*.04; ypad = (y1-y0)*.06
    colours = ['#C8613A', '#426D5B', '#9C751D', '#72566F']
    styles = ['-', '--', ':', '-.']
    markers = ['o', 's', '^']
    output = []
    groups = []
    start = 0
    while start < len(series):
        count = min(4, len(series)-start)
        while True:
            selected = series[start:start+count]
            labels = [textwrap.fill(item.get('label', f'Series {start+i+1}'), 34)
                      for i, item in enumerate(selected)]
            legend_lines = max(len(label.splitlines()) for label in labels)*math.ceil(count/2)
            legend_height = max(.35, legend_lines*.17 + .22)
            title_lines = len(textwrap.fill(spec['title']+' (part 12/12; shared axes)',64).splitlines())
            height = 4.35+legend_height+max(0,title_lines-1)*.18
            if height <= 6.5:
                groups.append((start,selected,labels,legend_height,height))
                start += count
                break
            if count == 1:
                raise ValueError('Plot labels exceed a readable panel; no source text was truncated')
            count -= 1
    panel_count = len(groups)
    for start, selected, labels, legend_height, height in groups:
        fig = plt.figure(figsize=(7.2, height), layout='constrained')
        try:
            grid = fig.add_gridspec(2, 1, height_ratios=[3.5, legend_height])
            ax = fig.add_subplot(grid[0]); legend_ax = fig.add_subplot(grid[1]); legend_ax.axis('off')
            for local, (item, label) in enumerate(zip(selected, labels)):
                index = start+local
                ax.plot(item['x'], item['y'], label=label, color=colours[index%4],
                        linestyle=styles[index%4], linewidth=2, marker=markers[index//4],
                        markevery=max(1,len(item['x'])//12), markersize=3)
            ax.set_xlim(x0-xpad, x1+xpad); ax.set_ylim(y0-ypad, y1+ypad)
            ax.tick_params(labelsize=11)
            ax.set_xlabel(textwrap.fill(spec['x_label'],64), fontsize=11)
            ax.set_ylabel(textwrap.fill(spec['y_label'],48), fontsize=11)
            continuation = f' (part {len(output)+1}/{panel_count}; shared axes)' if panel_count>1 else ''
            ax.set_title(textwrap.fill(spec['title']+continuation,64), fontsize=12)
            ax.grid(True,alpha=.25)
            handles, shown_labels = ax.get_legend_handles_labels()
            legend_ax.legend(handles,shown_labels,loc='center',ncol=2,fontsize=11,frameon=False)
            target = panel_stem(stem,len(output))
            from tools.visual_layout import check_figure_text
            check_figure_text(fig)
            fig.savefig(target.with_suffix('.png'),dpi=190,metadata={'Software':'Learning Protocol'})
            fig.savefig(target.with_suffix('.svg'),metadata={'Date':None,'Creator':'Learning Protocol'})
            output.append({'stem':target,'minimum_font_px':11*190/72})
        finally:
            plt.close(fig)
    return output


def _render_fixed(kind: str, stem: Path) -> None:
    if kind == 'camera':
        c = Canvas(height=560)
        c.line([(70,290),(1130,290)],fill=INK,width=2)
        c.line([(185,290),(185,105)],fill=INK,width=5,arrow=True)
        c.line([(635,75),(635,275)],fill=INK,width=5);c.line([(635,305),(635,510)],fill=INK,width=5)
        c.line([(1000,110),(1000,485)],fill=INK,width=5)
        c.line([(185,105),(635,290),(1000,440.0555555556)],arrow=True)
        c.line([(185,290),(635,290),(1000,290)])
        c.line([(1000,290),(1000,440.0555555556)],fill=ACCENT,width=6,arrow=True)
        for x,y,t in [(155,55,'Object'),(515,20,'Pinhole'),(925,35,'Sensor'),(230,460,'Object distance D'),(690,475,'Image distance d')]:
            c.text(x,y,t,width=450,size=26)
    elif kind == 'image_comparison':
        import base64, io
        c = Canvas(height=520)
        base=Image.new('L',(310,310),35);d=ImageDraw.Draw(base)
        d.rectangle((65,65,230,240),fill=205);d.ellipse((150,20,285,155),fill=130)
        imgs=[base,base.filter(ImageFilter.GaussianBlur(6)),base.filter(ImageFilter.FIND_EDGES)]
        labels=['Synthetic image','Gaussian smoothing','Edge response']
        for i,(img,label) in enumerate(zip(imgs,labels)):
            x=45+i*395;c.text(x+155,25,label,width=345,size=27,bold=True,center=True)
            c.image.paste(img.convert('RGB'),(x,120))
            buf=io.BytesIO();img.save(buf,format='PNG')
            encoded=base64.b64encode(buf.getvalue()).decode()
            c.svg.append(f'<image x="{x}" y="120" width="310" height="310" href="data:image/png;base64,{encoded}"/>')
    else:
        raise ValueError('Unsupported fixed visual: ' + kind)
    c.save(stem)
    return [{'stem': stem, 'minimum_font_px': min(c.text_sizes)}]


def render_visual(spec: dict, directory: Path, *, base_dirs=None) -> dict:
    problems = visual_issues(spec)
    if problems:
        label = spec.get('id', 'visual') if isinstance(spec, dict) else 'visual'
        raise ValueError(f"{label}: {'; '.join(problems)}")
    from tools.reproducible_build import key, digest as file_digest, figure_font
    from tools.visual_layout import NODE_KINDS, node_panels, matrix_panels
    import matplotlib
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    sid = re.sub(r'[^a-zA-Z0-9_-]', '_', spec['id'])[:90]
    source_hash = hashlib.sha256(json.dumps(spec, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    # Old assets must remain valid for an earlier guide after renderer changes.
    module_names = ('visual_assets.py', 'visual_layout.py', 'visual_image_assets.py',
                    'learning_diagrams.py', 'concept_illustrations.py', 'visual_scenes.py')
    identity = {'revision': 'visual-layout-v3', 'matplotlib': matplotlib.__version__,
                'pillow': Image.__version__,
                'modules': {name: file_digest(Path(__file__).parent / name) for name in module_names},
                'fonts': [file_digest(figure_font()), file_digest(figure_font(True))]}
    renderer_hash = key(identity)
    filename = sid + '_' + source_hash[:10] + '_' + renderer_hash[:10]
    kind = spec['kind']
    # Build all parts before publishing their specification. No source files are
    # fetched or executed. A rendering error cannot replace an old source-edition asset.
    with tempfile.TemporaryDirectory(prefix='.visual-', dir=directory) as temporary:
        stem = Path(temporary) / filename
        parts = None
        # Ambient notebook styles and TeX settings must not alter a build or
        # cause a source label to start an external TeX process.
        profile = {key: value for key, value in matplotlib.rcParamsDefault.items() if key != 'backend'}
        profile.update({'svg.hashsalt':'learning-protocol-visual-v3', 'svg.fonttype':'none',
                        'font.family':'DejaVu Sans', 'text.usetex':False})
        with matplotlib.rc_context(profile):
            if kind in NODE_KINDS:
                parts = node_panels(spec, stem)
            elif kind == 'matrix':
                parts = matrix_panels(spec, stem)
            elif kind == 'image_asset':
                from tools.visual_image_assets import render
                parts = render(spec, stem, list(base_dirs or []))
            elif kind in ILLUSTRATION_KINDS:
                from tools.concept_illustrations import render
                parts = render(spec, stem)
            elif kind in LEARNING_KINDS:
                from tools.learning_diagrams import render
                parts = render(spec, stem)
            elif kind in SCENE_KINDS:
                from tools.visual_scenes import render_scene
                parts = render_scene(spec, stem)
            elif kind == 'plot':
                parts = _render_plot(spec, stem)
            else:
                parts = _render_fixed(kind, stem)
        parts = parts or [{'stem': stem}]
        records = []
        for index, part in enumerate(parts, 1):
            png, svg = part['stem'].with_suffix('.png'), part['stem'].with_suffix('.svg')
            with Image.open(png) as image:
                width, height = image.size
            record = {'part': index, 'parts': len(parts), 'png': png.name, 'svg': svg.name,
                      'png_sha256': file_digest(png), 'svg_sha256': file_digest(svg),
                      'width_px': width, 'height_px': height}
            if part.get('minimum_font_px'):
                record['minimum_font_px'] = part['minimum_font_px']
            records.append(record)
        for part in parts:
            for suffix in ('.png', '.svg'):
                path = part['stem'].with_suffix(suffix)
                os.replace(path, directory / path.name)
        spec_path = stem.with_suffix('.json')
        spec_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        spec_file_hash = file_digest(spec_path)
        os.replace(spec_path, directory / spec_path.name)
    first = records[0]
    return {'id': spec['id'], 'kind': kind, 'purpose': spec['purpose'],
            'png': first['png'], 'svg': first['svg'], 'png_sha256': first['png_sha256'],
            'svg_sha256': first['svg_sha256'], 'specification': spec_path.name,
            'spec_sha256': source_hash, 'spec_file_sha256': spec_file_hash,
            'renderer_sha256': renderer_hash, 'renderer': identity,
            'parts': records, 'path': str(directory / first['png'])}


def hierarchy_visual(unit: dict) -> dict:
    sections=unit.get('sections',[])
    # A map of the authored hierarchy is not a causal or prerequisite claim.
    selected=sections
    labels=[{'label':str(s.get('number',''))+' '+str(s.get('title',''))} for s in selected]
    return {'id':'unit-'+str(unit.get('number',''))+'-map','kind':'concept_map','title':'Unit '+str(unit.get('number',''))+' concept map','root':str(unit.get('title','')),'nodes':labels,'purpose':'Orient the learner within this unit and support reconstruction of its section structure.','caption':'Branches mean "contains". They do not assert causation or prove prerequisite relationships.','alt_text':'The unit contains: '+'; '.join(x['label'] for x in labels)+'.','question':'Without looking, name the main branches and explain one connection in your own words.','answer':'The branches are '+ '; '.join(x['label'] for x in labels)+'. A valid connection must be justified using the relevant lessons.','source_refs':[{'file':'authored course hierarchy','role':'curriculum structure'}]}


def _visual_clip(value, limit=118):
    """Compatibility name: normalize spacing, never clip a teaching statement.

    The old limit parameter is retained for callers. Measured layout and bounded
    pagination now handle the complete statement instead of deleting its ending.
    """
    return re.sub(r"\s+", " ", str(value or "")).strip()


def derive_section_visual(section: dict, course_type: str = "conceptual") -> dict | None:
    """Project complete selected source fields into a clearly labelled visual.

    This does not invent facts, infer comparison-table orientation, round values,
    or silently remove late procedure steps. Worked equations/code remain native
    in the lesson; an organizational diagram is not a substitute for that work.
    """
    number = str(section.get("number", "section"))
    title = str(section.get("title", "Lesson"))
    identifier = "section-" + re.sub(r"[^A-Za-z0-9_-]", "-", number) + "-learning-map"
    common = {"id": identifier, "source_refs": section.get("source_refs", [])}
    procedure = section.get("procedure") or []
    if procedure:
        nodes = []
        for index, item in enumerate(procedure, 1):
            if isinstance(item, str):
                detail = _visual_clip(item)
            else:
                action = _visual_clip(item.get("action", ""))
                write = _visual_clip(item.get("write", ""))
                detail = action + ((" Work: " + write) if write else "")
            nodes.append({"label": "Step " + str(index), "detail": detail})
        return {**common, "kind": "flow", "title": title + " · procedure map", "nodes": nodes,
                "purpose": "Make the complete authored procedure sequence visible before independent work.",
                "caption": "All authored steps are retained in order. Arrows mean sequence, not causation outside this procedure. Use the lesson's native equations and code for the complete working notation.",
                "alt_text": "Procedure: " + "; ".join(n["label"] + ": " + n["detail"] for n in nodes) + ".",
                "question": "Reconstruct this procedure without reading the labels, then explain where an error would first become visible.",
                "answer": "Follow all authored steps in order and justify the check using the corresponding lesson."}
    comparisons = section.get("comparisons") or []
    if comparisons:
        comparison = comparisons[0]
        headers = [str(x) for x in comparison.get("headers", [])]
        rows = comparison.get("rows", [])
        if len(headers) >= 2 and rows:
            nodes = []
            for row in rows:
                if not isinstance(row, (list, tuple)) or len(row) != len(headers):
                    raise ValueError("Comparison rows must match every header before deriving a visual")
                nodes.append({"label": _visual_clip(headers[0] + ": " + str(row[0])),
                              "detail": " · ".join(_visual_clip(header + ": " + str(value))
                                                   for header, value in zip(headers[1:], row[1:]))})
            return {**common, "kind": "contrast", "title": comparison.get("title") or title + " · comparison",
                    "nodes": nodes, "purpose": "Inspect the first authored comparison with every row and dimension labelled.",
                    "caption": "Complete rows from the first lesson comparison table. Header/value associations are preserved; the layout does not infer a ranking or assume that columns name alternatives.",
                    "alt_text": "; ".join(n["label"] + ": " + n["detail"] for n in nodes) + ".",
                    "question": "Choose one row and explain a labelled distinction using the lesson.",
                    "answer": "Preserve the row label, comparison dimension and stated conditions when explaining the distinction."}
    nodes = []
    if course_type == "language":
        outcomes = section.get("cando") or section.get("can_do") or []
        outcomes = [outcomes] if isinstance(outcomes, str) else outcomes
        nodes.extend({"label": "Can do", "detail": _visual_clip(item)} for item in outcomes)
        for paradigm in section.get("paradigms") or section.get("grammar_paradigms") or []:
            nodes.append({"label": _visual_clip(paradigm.get("title", "Grammar")),
                          "detail": _visual_clip(paradigm.get("note", "Form control"))})
        for dialogue in section.get("dialogues") or []:
            nodes.append({"label": "Interaction", "detail": _visual_clip(dialogue.get("context") or dialogue.get("title") or "Model exchange")})
    else:
        points = section.get("key_points") or []
        points = [points] if isinstance(points, str) else points
        nodes.extend({"label": "Key idea", "detail": _visual_clip(item)} for item in points)
        if len(nodes) < 2:
            for item in section.get("definitions") or []:
                if isinstance(item, dict):
                    term, meaning = item.get("term", "Term"), item.get("definition", "")
                elif isinstance(item, (list, tuple)) and len(item) >= 2:
                    term, meaning = item[:2]
                else:
                    continue
                nodes.append({"label": _visual_clip(term), "detail": _visual_clip(meaning)})
        if len(nodes) < 2:
            choices = section.get("method_selection") or []
            choices = [choices] if isinstance(choices, str) else choices
            nodes.extend({"label": "Choose when", "detail": _visual_clip(item)} for item in choices)
    if len(nodes) < 2:
        return None
    return {**common, "kind": "concept_map", "title": title + " · learning map", "root": title, "nodes": nodes,
            "purpose": "Orient the learner using complete authored lesson components before retrieval practice.",
            "caption": "This is an organizational learning map derived from the retained lesson contract. Branches group ideas; they do not assert causal relationships. Full statements and qualifications are retained.",
            "alt_text": title + " includes: " + "; ".join(n["label"] + ": " + n["detail"] for n in nodes) + ".",
            "question": "Without reading the map, reconstruct its main branches and explain one branch using the lesson.",
            "answer": "Name the authored branches and explain one without adding claims not supported by the lesson."}
