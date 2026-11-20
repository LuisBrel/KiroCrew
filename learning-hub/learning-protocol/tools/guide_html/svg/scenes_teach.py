"""Fixed course-teaching scenes (``room_prepositions``, ``case_roles``, ``stack_frames``,
``data_split``, ``metric_grid``, ``cafe_menu``, ``sample_comparison``), redrawn as vector SVG
from ``tools/concept_illustrations.py``: same synthetic content, same labels and caveats."""
from __future__ import annotations

from .base import Svg, text_width, wrap


def render_room_prepositions(spec: dict) -> str:
    svg = Svg(spec)
    panels = (("Location \u2192 dative", "Wo?", "Das Buch liegt auf dem Tisch.", False),
              ("Destination \u2192 accusative", "Wohin?", "Ich lege es auf den Tisch.", True))
    for i, (title, question, sentence, moving) in enumerate(panels):
        x = 16 + i * 352
        svg.rect(x, 16, 336, 290, cls="card", rx=10)
        svg.text(x + 168, 44, [title], size=16, cls="b", anchor="middle")
        svg.path(f"M{x + 48} 192H{x + 288}", cls="ink", extra=' stroke-width="5"')
        svg.path(f"M{x + 70} 192V260M{x + 266} 192V260", cls="ink", extra=' stroke-width="4"')
        svg.rect(x + 132, 172, 74, 18, cls="tint", rx=2)
        if moving:
            svg.rect(x + 54, 84, 74, 18, cls="tint", rx=2, extra=' stroke-dasharray="4 3"')
            svg.path(f"M{x + 120} 108Q{x + 150} 120 {x + 162} 166", cls="hot", arrow=True)
        svg.text(x + 168, 282, [question], size=15, cls="b", anchor="middle")
        svg.text(x + 168, 300, [sentence], size=14, anchor="middle")
    y = 310 + svg.note(316, "Spatial use only; motion alone is not the case rule.")
    return svg.finish(y + 6)


def render_case_roles(spec: dict) -> str:
    svg = Svg(spec)
    sentence = "Lea gibt dem Kind das Buch."
    width = text_width(sentence, 20, True)
    start = 360 - width / 2
    verb_x = start + text_width("Lea ", 20, True) + text_width("gibt", 20, True) / 2
    svg.text(360, 40, [sentence], size=20, cls="b", anchor="middle")
    svg.path(f"M{verb_x - 22:g} 50H{verb_x + 22:g}", cls="hot", extra=' stroke-width="3"')
    boxes = ((40, "Lea", "subject"), (270, "dem Kind", "recipient"), (500, "das Buch", "thing given"))
    for x, label, role in boxes:
        svg.line(verb_x, 54, x + 90, 116, cls="edge", arrow=True)
        svg.rect(x, 120, 180, 56, cls="card2")
        svg.text(x + 90, 154, [label], size=16, cls="b", anchor="middle")
        svg.text(x + 90, 200, [role], size=14, cls="m", anchor="middle")
    svg.text(360, 236, ["The verb geben links the giver, recipient and item."], anchor="middle")
    y = 244 + svg.note(262, "These roles explain this example, not every German verb.")
    return svg.finish(y + 6)


def render_stack_frames(spec: dict) -> str:
    svg = Svg(spec)
    frames = ((40, "subtotal(3): local = 6"), (120, "price(3): quantity = 3"), (200, "Module: rate = 2"))
    for y, label in frames:
        svg.rect(40, y, 300, 60, cls="card2")
        svg.text(190, y + 36, [label], anchor="middle", mono=True)
    steps = ((70, "return 6"), (150, "caller resumes"), (230, "module receives 6"))
    svg.line(346, 70, 456, 70, cls="hot", arrow=True)
    for (y, label), nxt in zip(steps, [150, 230, None]):
        svg.text(470, y + 5, [label], cls="b" if y == 70 else "")
        if nxt:
            svg.line(462, y + 12, 462, nxt - 12, cls="hot", arrow=True)
    y = 268 + svg.note(286, "A call has local state; a returned value is not a printed message.")
    return svg.finish(y + 6)


def render_data_split(spec: dict) -> str:
    svg = Svg(spec)
    svg.text(360, 30, ["Split before learning preprocessing"], size=18, cls="b", anchor="middle")
    parts = ((0.65, "Train", "fit parameters", "card2"), (0.15, "Validation", "choose settings", "tint"),
             (0.20, "Final test", "evaluate once", "card"))
    total, x = sum(p[0] for p in parts), 24.0
    centers = []
    for share, label, caption, cls in parts:
        w = (720 - 48 - 8 * (len(parts) - 1)) * share / total
        svg.rect(x, 52, w, 70, cls=cls, rx=8)
        svg.text(x + w / 2, 93, [label], size=16, cls="b", anchor="middle")
        svg.text(x + w / 2, 144, [caption], size=14, cls="m", anchor="middle")
        centers.append(x + w / 2)
        x += w + 8
    svg.line(centers[0], 154, centers[0], 192, cls="hot", arrow=True)
    svg.text(centers[0] - 70, 214, ["Training mean \u2192 transform every split",
                                    "No fitting on validation or test values"], lh=20)
    return svg.finish(250)


def render_metric_grid(spec: dict) -> str:
    svg = Svg(spec)
    cells = (("8 true positives", "card2"), ("2 false positives", "tint"),
             ("4 false negatives", "tint"), ("16 true negatives", "card2"))
    svg.text(325, 34, ["Actually positive"], cls="b", anchor="middle")
    svg.text(565, 34, ["Actually negative"], cls="b", anchor="middle")
    for r, row_label in enumerate(("Predicted positive", "Predicted negative")):
        svg.text(24, 92 + r * 96, wrap(row_label, 160, 15, True), cls="b", lh=20)
        for c in range(2):
            label, cls = cells[r * 2 + c]
            x, y = 210 + c * 240, 48 + r * 96
            svg.rect(x, y, 230, 88, cls=cls, rx=8)
            svg.text(x + 115, y + 50, [label], size=16, anchor="middle")
    y = 250 + svg.note(266, "Precision = 8/(8+2); recall = 8/(8+4). Counts are synthetic.")
    return svg.finish(y + 6)


def render_cafe_menu(spec: dict) -> str:
    svg = Svg(spec)
    svg.rect(60, 16, 600, 290, cls="tint", rx=12)
    svg.text(360, 58, ["CAF\u00c9 \u00b7 FIKTIVE SPEISEKARTE"], size=18, cls="b", anchor="middle")
    items = (("Kaffee", "3,00 \u20ac", True), ("Tee", "2,50 \u20ac", True), ("Kuchen", "4,00 \u20ac", False))
    for k, (label, price, cup) in enumerate(items):
        y = 116 + k * 64
        if cup:
            svg.path(f"M110 {y - 18}h30v22a8 8 0 0 1-8 8h-14a8 8 0 0 1-8-8z", cls="hot")
            svg.path(f"M140 {y - 12}a7 7 0 0 1 0 14", cls="hot")
            svg.path(f"M104 {y + 16}h44", cls="hot")
        else:
            svg.path(f"M106 {y + 12}h44v-22l-44 8z", cls="hot")
            svg.path(f"M106 {y + 2}h44", cls="hot")
        svg.text(180, y + 6, [label], size=18)
        end = 180 + text_width(label, 18) + 12
        svg.path(f"M{end:g} {y + 4}H{596 - text_width(price, 18, True):g}", cls="grid",
                 extra=' stroke-dasharray="2 5" stroke-width="2"')
        svg.text(610, y + 6, [price], size=18, cls="b", anchor="end")
    return svg.finish(322)


def render_sample_comparison(spec: dict) -> str:
    svg = Svg(spec)
    groups = (("Kurs A: 12 von 20", 20, 12), ("Kurs B: 24 von 40", 40, 24))
    for g, (title, count, positive) in enumerate(groups):
        x0 = 60 + g * 340
        svg.text(x0 + 110, 32, [title], size=16, cls="b", anchor="middle")
        for i in range(count):
            cx, cy = x0 + 54 + (i % 5) * 28, 58 + (i // 5) * 28
            svg.add(f'<circle cx="{cx}" cy="{cy}" r="10" class="{"acc" if i < positive else "card"}"/>')
        last_row = 58 + ((count - 1) // 5) * 28
        svg.text(x0 + 110, last_row + 48, ["60 %"], size=24, cls="b", anchor="middle")
    y = 312 + svg.note(328, "Fiktive Daten: gleicher Anteil, unterschiedliche absolute Zahlen.")
    return svg.finish(y + 6)
