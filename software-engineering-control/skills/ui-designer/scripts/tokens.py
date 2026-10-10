#!/usr/bin/env python3
"""Design token generator, validator, and WCAG contrast checker. ui-designer Gate 4.

Why this exists: contrast is arithmetic, and a model asked "does this look
accessible?" will say yes. This computes the actual ratio from the WCAG 2.2
relative-luminance formula and exits 1 when a pair fails. It also generates a
complete, coherent token set from one accent color, so a component never has a
reason to hard-code a value.

Usage
    python tokens.py new --style swiss-utility --accent "#1f6feb" --out app.json
    python tokens.py contrast --tokens app.json
    python tokens.py contrast --pair "#767676" "#ffffff" [--kind body|large|nontext]
    python tokens.py validate --tokens app.json
    python tokens.py emit --tokens app.json --format css
    python tokens.py emit --tokens app.json --format tailwind
    python tokens.py ramp --accent "#1f6feb"
    python tokens.py styles
    python tokens.py self-test

Exit codes
    0  success / all pairs pass
    1  a contrast pair failed, or validation found problems
    2  usage error
"""

from __future__ import annotations

import argparse
import io
import json
import math
import os
import re
import sys

# --------------------------------------------------------------------------
# WCAG targets. references/color.md section 4 owns these; they are fixed by the
# specification, not a preference.
# --------------------------------------------------------------------------

AA_BODY = 4.5           # 1.4.3 Contrast (Minimum), normal text
AA_LARGE = 3.0           # 1.4.3, text >= 18.66px bold or >= 24px
AA_NONTEXT = 3.0         # 1.4.11 Non-text Contrast: UI boundaries, focus, icons
AAA_BODY = 7.0           # 1.4.6, for high-contrast-a11y
AAA_LARGE = 4.5

RAMP_STEPS = [50, 100, 200, 300, 400, 500, 600, 700, 800, 900]

# Target relative luminance per ramp step. Chosen so steps are perceptually
# even rather than evenly spaced in hex, and so 500 is a usable accent on white
# for large text while 600/700 clear 4.5:1 for body text.
RAMP_LUMINANCE = {
    50: 0.930, 100: 0.855, 200: 0.700, 300: 0.520, 400: 0.330,
    500: 0.200, 600: 0.125, 700: 0.075, 800: 0.040, 900: 0.020,
}

SEMANTIC_NAMES = [
    "surface", "surface-raised", "surface-sunken", "text", "text-muted",
    "text-subtle", "border", "border-strong", "accent", "accent-hover",
    "accent-text", "danger", "warn", "ok", "info", "focus-ring", "selection",
]

SPACING = {"0": 0, "1": 4, "2": 8, "3": 12, "4": 16, "5": 20, "6": 24,
           "8": 32, "10": 40, "12": 48, "16": 64, "20": 80, "24": 96}
RADII = {"sm": 4, "md": 8, "lg": 12, "full": 9999}
MOTION = {"instant": 0, "fast": 120, "base": 180, "slow": 240}
EASING = {"enter": "cubic-bezier(0, 0, 0.2, 1)",
          "exit": "cubic-bezier(0.4, 0, 1, 1)",
          "move": "cubic-bezier(0.4, 0, 0.2, 1)"}
Z_LAYERS = {"base": 0, "raised": 10, "sticky": 100, "overlay": 1000,
            "modal": 1100, "toast": 1200}

TYPE_SCALE = {
    "caption": (12, 1.5, 400),
    "body-sm": (13, 1.5, 400),
    "body": (14, 1.5, 400),
    "body-lg": (16, 1.5, 400),
    "h4": (18, 1.4, 600),
    "h3": (20, 1.4, 600),
    "h2": (24, 1.3, 600),
    "h1": (32, 1.2, 600),
    "display": (48, 1.1, 600),
}

DENSITY = {
    "compact": {"row": 32, "base_font": 13, "gap": 8},
    "default": {"row": 40, "base_font": 14, "gap": 12},
    "comfortable": {"row": 48, "base_font": 16, "gap": 16},
}

# The nine style systems. Kept identical to SKILL.md and
# references/style-systems.md — a mismatch here is a bug in one of the three.
STYLES = {
    "swiss-utility": {
        "neutral_hue": 220, "neutral_sat": 0.10, "density": "default",
        "radius": "sm", "shadows": "minimal", "separation": "border",
        "default_accent": "#1f6feb", "font": "system-ui",
        "note": "grid-disciplined, borders over shadows, one accent",
    },
    "warm-editorial": {
        "neutral_hue": 35, "neutral_sat": 0.09, "density": "comfortable",
        "radius": "md", "shadows": "soft", "separation": "space",
        "default_accent": "#9a3412", "font": "serif-heading",
        "note": "generous measure, serif headings, reading-first",
    },
    "technical-dense": {
        "neutral_hue": 215, "neutral_sat": 0.06, "density": "compact",
        "radius": "sm", "shadows": "none", "separation": "border",
        "default_accent": "#0969da", "font": "system-ui",
        "note": "maximum information per pixel, tabular everything",
    },
    "soft-product": {
        "neutral_hue": 240, "neutral_sat": 0.08, "density": "default",
        "radius": "lg", "shadows": "layered", "separation": "shadow",
        "default_accent": "#6366f1", "font": "geometric-sans",
        "note": "rounded, elevated cards, consumer SaaS",
    },
    "brutalist-clarity": {
        "neutral_hue": 0, "neutral_sat": 0.0, "density": "default",
        "radius": "sm", "shadows": "none", "separation": "border-strong",
        "default_accent": "#000000", "font": "system-ui",
        "note": "heavy borders, no decoration, unmistakable hierarchy",
    },
    "native-platform": {
        "neutral_hue": 210, "neutral_sat": 0.04, "density": "default",
        "radius": "md", "shadows": "soft", "separation": "border",
        "default_accent": "#0b6bcb", "font": "system-ui",
        "note": "defers to the OS; system fonts and system controls",
    },
    "dark-console": {
        "neutral_hue": 220, "neutral_sat": 0.14, "density": "compact",
        "radius": "sm", "shadows": "none", "separation": "border",
        "default_accent": "#2f81f7", "font": "mono-accent",
        "note": "dark-first, monospace data, terminal lineage",
        "mode": "dark",
    },
    "high-contrast-a11y": {
        "neutral_hue": 0, "neutral_sat": 0.0, "density": "comfortable",
        "radius": "sm", "shadows": "none", "separation": "border-strong",
        "default_accent": "#0b3d91", "font": "system-ui",
        "note": "AAA targets, large targets, no ambiguity",
        "aaa": True,
    },
    "playful-consumer": {
        "neutral_hue": 250, "neutral_sat": 0.07, "density": "comfortable",
        "radius": "lg", "shadows": "layered", "separation": "fill",
        "default_accent": "#db2777", "font": "geometric-sans",
        "note": "saturated accent, rounded, motion-forward",
    },
}

HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def _make_output_safe():
    """Never crash while printing a finding.

    A Windows console defaults to cp1252, so echoing a flagged emoji or a smart
    quote raises UnicodeEncodeError and the script dies while reporting the very
    character it found. `errors="replace"` keeps the report readable and the exit
    code meaningful. No-op on a UTF-8 console.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(errors="replace")
        except (ValueError, OSError):
            pass


_make_output_safe()


class UserError(Exception):
    pass


# --------------------------------------------------------------------------
# Color math
# --------------------------------------------------------------------------

def parse_hex(text):
    """'#1f6feb' or '1f6feb' or '#abc' -> (r, g, b) ints 0-255."""
    if not isinstance(text, str):
        raise UserError("colour must be a string, got %r" % (text,))
    m = HEX_RE.match(text.strip())
    if not m:
        raise UserError(
            "%r is not a hex colour. Use #rrggbb (or #rgb). Named colours and "
            "rgb() are deliberately not accepted: a token file must be "
            "unambiguous." % text)
    h = m.group(1)
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def to_hex(rgb):
    r, g, b = (max(0, min(255, int(round(c)))) for c in rgb)
    return "#%02x%02x%02x" % (r, g, b)


def _linearize(channel_255):
    """sRGB channel -> linear, per WCAG 2.x relative luminance definition."""
    c = channel_255 / 255.0
    if c <= 0.04045:
        return c / 12.92
    return math.pow((c + 0.055) / 1.055, 2.4)


def luminance(color):
    """WCAG relative luminance. Accepts a hex string or an (r,g,b) tuple."""
    r, g, b = parse_hex(color) if isinstance(color, str) else color
    return (0.2126 * _linearize(r)
            + 0.7152 * _linearize(g)
            + 0.0722 * _linearize(b))


def contrast(a, b):
    """WCAG contrast ratio between two colours. Range 1.0 to 21.0."""
    la, lb = luminance(a), luminance(b)
    lighter, darker = max(la, lb), min(la, lb)
    return (lighter + 0.05) / (darker + 0.05)


def rgb_to_hsl(rgb):
    r, g, b = (c / 255.0 for c in rgb)
    mx, mn = max(r, g, b), min(r, g, b)
    l = (mx + mn) / 2.0
    if mx == mn:
        return (0.0, 0.0, l)
    d = mx - mn
    s = d / (2.0 - mx - mn) if l > 0.5 else d / (mx + mn)
    if mx == r:
        h = ((g - b) / d) % 6
    elif mx == g:
        h = (b - r) / d + 2
    else:
        h = (r - g) / d + 4
    return (h * 60.0, s, l)


def hsl_to_rgb(h, s, l):
    h = h % 360
    c = (1 - abs(2 * l - 1)) * s
    x = c * (1 - abs((h / 60.0) % 2 - 1))
    m = l - c / 2.0
    if h < 60:
        rgb = (c, x, 0)
    elif h < 120:
        rgb = (x, c, 0)
    elif h < 180:
        rgb = (0, c, x)
    elif h < 240:
        rgb = (0, x, c)
    elif h < 300:
        rgb = (x, 0, c)
    else:
        rgb = (c, 0, x)
    return tuple((v + m) * 255.0 for v in rgb)


def with_luminance(base_rgb, target_lum, tol=0.0015, iterations=40):
    """Adjust HSL lightness until relative luminance hits the target.

    Binary search rather than a formula, because luminance is not linear in HSL
    lightness and the relationship depends on hue. 40 iterations converges well
    inside 8-bit precision.
    """
    h, s, _ = rgb_to_hsl(base_rgb)
    lo, hi = 0.0, 1.0
    best = None
    for _ in range(iterations):
        mid = (lo + hi) / 2.0
        rgb = hsl_to_rgb(h, s, mid)
        lum = luminance(tuple(rgb))
        if best is None or abs(lum - target_lum) < abs(best[1] - target_lum):
            best = (rgb, lum)
        if abs(lum - target_lum) <= tol:
            return tuple(rgb)
        if lum < target_lum:
            lo = mid
        else:
            hi = mid
    return tuple(best[0])


def build_ramp(accent_hex, hue_drift=6.0, desat_ends=True):
    """9-step ramp from one accent, perceptually even.

    hue_drift warms the light end and cools the dark end slightly, which is what
    keeps a ramp from looking like a machine-generated tint stack.
    """
    base = parse_hex(accent_hex)
    h, s, _ = rgb_to_hsl(base)
    ramp = {}
    for step in RAMP_STEPS:
        t = (step - 50) / 850.0                       # 0 at the light end
        hue = h + hue_drift * (1 - 2 * t)
        sat = s
        if desat_ends:
            # Chroma falls off at both extremes; without this the 50 step looks
            # like a wash of colour and the 900 step looks muddy.
            edge = abs(t - 0.5) * 2
            sat = s * (1.0 - 0.35 * edge * edge)
        seed = hsl_to_rgb(hue, sat, 0.5)
        ramp[step] = to_hex(with_luminance(tuple(seed), RAMP_LUMINANCE[step]))
    return ramp


def _next_step(ramp, current_hex, delta):
    """The ramp value one step darker (+1) or lighter (-1) than current_hex.

    Used for hover: a hover state that jumps three steps reads as a different
    colour, and one that stays put reads as a dead control.
    """
    for i, step in enumerate(RAMP_STEPS):
        value = ramp[step] if step in ramp else ramp[str(step)]
        if value == current_hex:
            j = max(0, min(len(RAMP_STEPS) - 1, i + delta))
            nxt = RAMP_STEPS[j]
            return ramp[nxt] if nxt in ramp else ramp[str(nxt)]
    return current_hex


def build_neutral_ramp(hue, sat):
    ramp = {}
    for step in RAMP_STEPS:
        seed = hsl_to_rgb(hue, sat, 0.5)
        ramp[step] = to_hex(with_luminance(tuple(seed), RAMP_LUMINANCE[step]))
    return ramp


def pick_on_color(bg_hex, dark="#111318", light="#ffffff"):
    """Choose whichever of two foregrounds contrasts better with bg."""
    return dark if contrast(bg_hex, dark) >= contrast(bg_hex, light) else light


def pick_step(ramp, backgrounds, min_ratio, direction="darker", floor=None):
    """Lightest (or darkest) ramp step clearing min_ratio against every background.

    Hand-picking a step number cannot work: the required step depends on the
    accent's hue, the surface, and whether the target is AA or AAA. A blue-600
    clears 4.5:1 on white while a yellow-600 does not. So the generator solves
    for the requirement instead of guessing, and the contrast gate then has
    nothing left to catch.

    direction="darker" walks 50 -> 900 and returns the first (lightest) step
    that passes, which keeps borders and muted text as light as the requirement
    allows. direction="lighter" walks the other way, for dark mode.
    Returns the extreme step if nothing passes, so the caller still gets the
    best available value and the gate reports the residual failure.
    """
    steps = RAMP_STEPS if direction == "darker" else list(reversed(RAMP_STEPS))
    if floor is not None:
        steps = [s for s in steps if (s >= floor if direction == "darker" else s <= floor)]
    if isinstance(backgrounds, str):
        backgrounds = [backgrounds]
    for step in steps:
        value = ramp[step] if step in ramp else ramp[str(step)]
        if all(contrast(value, bg) + 1e-9 >= min_ratio for bg in backgrounds):
            return value
    last = steps[-1]
    return ramp[last] if last in ramp else ramp[str(last)]


# --------------------------------------------------------------------------
# Token set construction
# --------------------------------------------------------------------------

def build_tokens(style, accent=None, mode=None, density=None):
    if style not in STYLES:
        raise UserError(
            "unknown style %r. The nine systems are fixed in SKILL.md: %s"
            % (style, ", ".join(sorted(STYLES))))
    spec = STYLES[style]
    accent = accent or spec["default_accent"]
    parse_hex(accent)
    mode = mode or spec.get("mode", "light")
    if mode not in ("light", "dark"):
        raise UserError("mode must be light or dark, got %r" % mode)
    density = density or spec["density"]
    if density not in DENSITY:
        raise UserError("density must be one of: %s" % ", ".join(DENSITY))

    aaa = bool(spec.get("aaa"))
    accent_ramp = build_ramp(accent)
    neutral = build_neutral_ramp(spec["neutral_hue"], spec["neutral_sat"])
    danger = build_ramp("#d1242f")
    warn = build_ramp("#9a6700")
    ok = build_ramp("#1a7f37")
    info = build_ramp("#0969da")

    # Semantic aliases. Every value that has a contrast requirement is SOLVED
    # for that requirement rather than pinned to a step number, because the
    # necessary step depends on hue, on the surface, and on AA vs AAA. This is
    # why the generated set passes its own gate for all nine systems, in both
    # modes, with any accent.
    body_need = AAA_BODY if aaa else AA_BODY
    large_need = AAA_LARGE if aaa else AA_LARGE

    if mode == "light":
        surface = "#ffffff"
        raised = neutral[50]
        sunken = neutral[100]
        surfaces = [surface, raised, sunken]
        sem = {
            "surface": surface,
            "surface-raised": raised,
            "surface-sunken": sunken,
            "text": neutral[900],
            # Muted text must stay readable on all three surfaces, not just white.
            "text-muted": pick_step(neutral, surfaces, body_need, floor=500),
            # Subtle text is for large or secondary labels; 3:1 is the floor and
            # it must still clear it on the sunken surface used for disabled.
            "text-subtle": pick_step(neutral, surfaces, large_need, floor=400),
            # 1.4.11 Non-text Contrast: a boundary the eye cannot find is not a
            # boundary. Solved against the raised surface too, which is stricter.
            "border": pick_step(neutral, [surface, raised], AA_NONTEXT, floor=300),
            "border-strong": pick_step(neutral, surfaces, AA_NONTEXT + 1.5, floor=400),
            "accent": pick_step(accent_ramp, surfaces, body_need, floor=500),
            "danger": pick_step(danger, surfaces, body_need, floor=500),
            "warn": pick_step(warn, surfaces, body_need, floor=500),
            "ok": pick_step(ok, surfaces, body_need, floor=500),
            "info": pick_step(info, surfaces, body_need, floor=500),
        }
        sem["accent-hover"] = _next_step(accent_ramp, sem["accent"], +1)
    else:
        # Never pure black: it makes elevation impossible to express by lightness
        # and raises halation on OLED. references/tokens.md section 5.
        surface = "#0d1117"
        raised = "#161b22"
        sunken = "#010409"
        surfaces = [surface, raised, sunken]
        sem = {
            "surface": surface,
            "surface-raised": raised,
            "surface-sunken": sunken,
            "text": "#e6edf3",
            "text-muted": pick_step(neutral, surfaces, body_need,
                                    direction="lighter", floor=400),
            "text-subtle": pick_step(neutral, surfaces, large_need,
                                     direction="lighter", floor=500),
            "border": pick_step(neutral, [surface, raised], AA_NONTEXT,
                                direction="lighter", floor=600),
            "border-strong": pick_step(neutral, surfaces, AA_NONTEXT + 1.5,
                                       direction="lighter", floor=500),
            "accent": pick_step(accent_ramp, surfaces, body_need,
                                direction="lighter", floor=300),
            "danger": pick_step(danger, surfaces, body_need,
                                direction="lighter", floor=300),
            "warn": pick_step(warn, surfaces, body_need, direction="lighter", floor=200),
            "ok": pick_step(ok, surfaces, body_need, direction="lighter", floor=300),
            "info": pick_step(info, surfaces, body_need, direction="lighter", floor=300),
        }
        sem["accent-hover"] = _next_step(accent_ramp, sem["accent"], -1)

    sem["accent-text"] = pick_on_color(sem["accent"])
    # The hover fill still carries the same label, so it has to clear body
    # contrast against that label too — a hover that fails is a state the user
    # cannot read exactly while they are interacting with it.
    if contrast(sem["accent-text"], sem["accent-hover"]) < body_need:
        sem["accent-hover"] = sem["accent"]

    # The focus ring is 1.4.11 / 2.4.11 non-text contrast. It must clear 3:1
    # against every surface it can be drawn on.
    #
    # It is NOT solved against the accent fill, and that is deliberate: no step
    # of the accent ramp can separate 3:1 from the middle of its own ramp, so
    # requiring it would make every accent unusable. The emitted CSS instead
    # uses `outline-offset: 2px`, so a band of surface sits between the ring and
    # the fill — the standard offset-ring technique. That is why PAIRS checks
    # `accent` against `surface`: the gap is only visible if the fill separates
    # from the page. references/interaction.md section 4.
    # The selection wash carries body text on top of it, so it is solved for body
    # contrast against `text` — not pinned to a ramp step. A fixed accent-200
    # works in light mode and is light-on-light in dark mode (1.19:1), which
    # makes selected text unreadable exactly while the user is selecting it.
    sem["selection"] = pick_step(
        accent_ramp, [sem["text"]], body_need,
        direction="lighter" if mode == "light" else "darker")

    ring_backgrounds = [surface, raised, sunken]
    sem["focus-ring"] = pick_step(
        accent_ramp, ring_backgrounds, AA_NONTEXT,
        direction="darker" if mode == "light" else "lighter")
    if contrast(sem["focus-ring"], surface) < AA_NONTEXT:
        # A very pale or very dark accent cannot make a visible ring at all;
        # fall back to maximum contrast rather than shipping an invisible one.
        for candidate in (neutral[900], neutral[50], "#000000", "#ffffff"):
            if all(contrast(candidate, bg) >= AA_NONTEXT for bg in ring_backgrounds):
                sem["focus-ring"] = candidate
                break

    missing = [n for n in SEMANTIC_NAMES if n not in sem]
    if missing:                                        # pragma: no cover
        raise UserError("internal: missing semantic tokens %s" % missing)

    return {
        "meta": {
            "style": style,
            "mode": mode,
            "density": density,
            "accent_source": accent if accent.startswith("#") else "#" + accent,
            "contrast_target": "AAA" if aaa else "AA",
            "generator": "ui-designer/scripts/tokens.py",
            "note": spec["note"],
        },
        "ramps": {
            "accent": accent_ramp, "neutral": neutral,
            "danger": danger, "warn": warn, "ok": ok, "info": info,
        },
        "semantic": sem,
        "type": dict((k, {"size": v[0], "line_height": v[1], "weight": v[2]})
                     for k, v in TYPE_SCALE.items()),
        "space": dict(SPACING),
        "radius": dict(RADII),
        "motion": {"duration": dict(MOTION), "easing": dict(EASING)},
        "z": dict(Z_LAYERS),
        "density": dict(DENSITY[density]),
        "shadow": _shadows(spec["shadows"], mode),
    }


def _shadows(kind, mode):
    if kind == "none" or mode == "dark":
        # In dark mode a shadow is nearly invisible; elevation comes from
        # surface lightness instead. references/tokens.md section 8.
        return {"sm": "none", "md": "none", "lg": "none", "xl": "none"}
    if kind == "minimal":
        return {"sm": "0 1px 2px rgba(16,22,26,0.08)",
                "md": "0 2px 4px rgba(16,22,26,0.10)",
                "lg": "0 4px 8px rgba(16,22,26,0.12)",
                "xl": "0 8px 16px rgba(16,22,26,0.14)"}
    if kind == "soft":
        return {"sm": "0 1px 3px rgba(16,22,26,0.10)",
                "md": "0 3px 8px rgba(16,22,26,0.12)",
                "lg": "0 8px 20px rgba(16,22,26,0.14)",
                "xl": "0 16px 32px rgba(16,22,26,0.16)"}
    return {"sm": "0 1px 2px rgba(16,22,26,0.10)",
            "md": "0 4px 12px rgba(16,22,26,0.14)",
            "lg": "0 12px 28px rgba(16,22,26,0.18)",
            "xl": "0 24px 48px rgba(16,22,26,0.22)"}


# --------------------------------------------------------------------------
# Contrast checking
# --------------------------------------------------------------------------

# (foreground, background, kind, label). This is the list a model would
# otherwise forget half of — notably the disabled, hover, and focus pairs.
#
# `kind` matters rather than a bare number, because AA_LARGE and AA_NONTEXT are
# both 3.0 and they escalate differently: 1.4.3 has an AAA level (1.4.6), while
# 1.4.11 Non-text Contrast has none. Keying off the number alone silently
# raised every border to 4.5:1 in AAA mode, which is not what the spec says.
PAIRS = [
    ("text", "surface", "body", "body text on the page"),
    ("text", "surface-raised", "body", "body text on a raised surface"),
    ("text", "surface-sunken", "body", "body text on a sunken surface"),
    ("text-muted", "surface", "body", "secondary text"),
    ("text-muted", "surface-raised", "body", "secondary text on a card"),
    ("text-subtle", "surface", "large", "subtle labels (large/secondary only)"),
    ("accent", "surface", "large", "accent text and links"),
    ("accent-text", "accent", "body", "label on a filled accent button"),
    ("accent-text", "accent-hover", "body", "label on a hovered accent button"),
    ("danger", "surface", "body", "error text"),
    ("ok", "surface", "body", "success text"),
    ("info", "surface", "body", "info text"),
    ("warn", "surface", "body", "warning text"),
    ("border", "surface", "nontext", "input and card boundaries (1.4.11)"),
    ("border-strong", "surface", "nontext", "emphasised boundaries"),
    ("border", "surface-raised", "nontext", "boundaries on a raised surface"),
    ("text", "selection", "body", "selected text on the selection wash"),
    ("focus-ring", "surface", "nontext", "focus indicator on the page (2.4.11)"),
    ("focus-ring", "surface-raised", "nontext", "focus ring on a card"),
    # The ring around a FILLED control is checked against the surface, not the
    # fill, because the emitted CSS uses `outline-offset: 2px` — a 2px band of
    # surface sits between the ring and the fill, so the surface is the ring's
    # adjacent colour. That band is only perceivable if the fill itself
    # separates from the surface, which the next pair verifies.
    ("accent", "surface", "nontext", "filled control against the page "
                                     "(makes the 2px focus gap visible)"),
]

NEED = {
    "body": (AA_BODY, AAA_BODY),
    "large": (AA_LARGE, AAA_LARGE),
    "nontext": (AA_NONTEXT, AA_NONTEXT),   # 1.4.11 has no AAA level
}


def check_contrast(tokens, strict=False):
    """Return (results, failures). results: list of dicts."""
    sem = tokens.get("semantic", {})
    aaa = tokens.get("meta", {}).get("contrast_target") == "AAA"
    results = []
    for fg_name, bg_name, kind, label in PAIRS:
        need = NEED[kind][1 if aaa else 0]
        if fg_name not in sem or bg_name not in sem:
            results.append({"fg": fg_name, "bg": bg_name, "ratio": 0.0,
                            "need": need, "label": label, "pass": False,
                            "why": "token missing"})
            continue
        ratio = contrast(sem[fg_name], sem[bg_name])
        results.append({
            "fg": fg_name, "bg": bg_name, "fg_hex": sem[fg_name],
            "bg_hex": sem[bg_name], "ratio": ratio, "need": need,
            "label": label, "pass": ratio + 1e-9 >= need, "why": "",
        })

    # Disabled states are the pair most often skipped. A disabled control still
    # has to be *readable* to be understood as disabled rather than broken;
    # WCAG exempts it, but references/states.md requires 3:1 anyway.
    if "text-subtle" in sem and "surface-sunken" in sem:
        ratio = contrast(sem["text-subtle"], sem["surface-sunken"])
        results.append({"fg": "text-subtle", "bg": "surface-sunken",
                        "fg_hex": sem["text-subtle"], "bg_hex": sem["surface-sunken"],
                        "ratio": ratio, "need": AA_NONTEXT,
                        "label": "disabled control label (states.md, not WCAG)",
                        "pass": ratio + 1e-9 >= AA_NONTEXT, "why": ""})

    failures = [r for r in results if not r["pass"]]
    if strict:
        # Every ramp step used for text anywhere must clear AA on white.
        for name, ramp in tokens.get("ramps", {}).items():
            for step in (600, 700, 800, 900):
                key = str(step) if str(step) in ramp else step
                if key not in ramp:
                    continue
                ratio = contrast(ramp[key], "#ffffff")
                if ratio < AA_BODY:
                    failures.append({"fg": "%s-%s" % (name, step), "bg": "#ffffff",
                                     "ratio": ratio, "need": AA_BODY,
                                     "label": "ramp step used as text", "pass": False,
                                     "why": "strict mode"})
    return results, failures


# --------------------------------------------------------------------------
# Emitters
# --------------------------------------------------------------------------

def emit_css(tokens):
    sem = tokens["semantic"]
    meta = tokens["meta"]
    out = []
    out.append("/* Generated by ui-designer/scripts/tokens.py — do not edit by hand. */")
    out.append("/* style: %s | mode: %s | density: %s | target: %s */"
               % (meta["style"], meta["mode"], meta["density"], meta["contrast_target"]))
    out.append(":root {")
    for name in SEMANTIC_NAMES:
        out.append("  --color-%s: %s;" % (name, sem[name]))
    out.append("")
    for family, ramp in sorted(tokens["ramps"].items()):
        for step in RAMP_STEPS:
            key = step if step in ramp else str(step)
            out.append("  --%s-%d: %s;" % (family, step, ramp[key]))
    out.append("")
    for key in sorted(tokens["space"], key=lambda k: int(k)):
        out.append("  --space-%s: %dpx;" % (key, tokens["space"][key]))
    out.append("")
    for name, val in sorted(tokens["radius"].items()):
        out.append("  --radius-%s: %dpx;" % (name, val))
    out.append("")
    for name, spec in sorted(tokens["type"].items(), key=lambda kv: kv[1]["size"]):
        out.append("  --text-%s: %dpx;" % (name, spec["size"]))
        out.append("  --leading-%s: %s;" % (name, spec["line_height"]))
    out.append("")
    for name, val in sorted(tokens["motion"]["duration"].items(), key=lambda kv: kv[1]):
        out.append("  --duration-%s: %dms;" % (name, val))
    for name, val in sorted(tokens["motion"]["easing"].items()):
        out.append("  --ease-%s: %s;" % (name, val))
    out.append("")
    for name, val in sorted(tokens["z"].items(), key=lambda kv: kv[1]):
        out.append("  --z-%s: %d;" % (name, val))
    out.append("")
    for name, val in sorted(tokens["shadow"].items()):
        out.append("  --shadow-%s: %s;" % (name, val))
    out.append("")
    d = tokens["density"]
    out.append("  --row-height: %dpx;" % d["row"])
    out.append("  --font-size-base: %dpx;" % d["base_font"])
    out.append("  --gap-base: %dpx;" % d["gap"])
    out.append("}")
    out.append("")
    out.append("/* The focus indicator. The 2px offset is load-bearing, not")
    out.append("   decoration: it puts a band of --color-surface between the ring")
    out.append("   and a filled control, which is what lets one ring colour clear")
    out.append("   3:1 (WCAG 1.4.11) on both a plain and a filled background.")
    out.append("   scripts/tokens.py contrast verifies the pairs this relies on.")
    out.append("   Use :focus-visible, never :focus, and never remove it. */")
    out.append(":where(a, button, input, select, textarea, summary, [tabindex])"
               ":focus-visible {")
    out.append("  outline: 2px solid var(--color-focus-ring);")
    out.append("  outline-offset: 2px;")
    out.append("}")
    out.append("")
    out.append("/* The selection wash carries body text, so it is contrast-checked")
    out.append("   against --color-text like any other text background. */")
    out.append("::selection {")
    out.append("  background: var(--color-selection);")
    out.append("  color: var(--color-text);")
    out.append("}")
    out.append("")
    out.append("/* Reduced motion: collapse durations rather than deleting")
    out.append("   transitions, so state changes are still perceivable. */")
    out.append("@media (prefers-reduced-motion: reduce) {")
    out.append("  :root {")
    out.append("    --duration-fast: 0ms;")
    out.append("    --duration-base: 0ms;")
    out.append("    --duration-slow: 0ms;")
    out.append("  }")
    out.append("}")
    return "\n".join(out) + "\n"


def emit_tailwind(tokens):
    """A Tailwind v3 config fragment that points at the CSS variables.

    Referencing variables rather than hex values is what lets the theme change
    at runtime without a rebuild. references/react-tailwind.md section 2.
    """
    sem = tokens["semantic"]
    lines = []
    lines.append("// Generated by ui-designer/scripts/tokens.py — do not edit by hand.")
    lines.append("// Tailwind v3: merge into tailwind.config.js `theme.extend`.")
    lines.append("// Tailwind v4: use the emitted CSS with @theme instead.")
    lines.append("// Requires the emitted CSS custom properties to be loaded.")
    lines.append("module.exports = {")
    lines.append("  colors: {")
    for name in SEMANTIC_NAMES:
        lines.append("    '%s': 'var(--color-%s)', // %s" % (name, name, sem[name]))
    for family in sorted(tokens["ramps"]):
        lines.append("    '%s': {" % family)
        for step in RAMP_STEPS:
            lines.append("      '%d': 'var(--%s-%d)'," % (step, family, step))
        lines.append("    },")
    lines.append("  },")
    lines.append("  spacing: {")
    for key in sorted(tokens["space"], key=lambda k: int(k)):
        lines.append("    '%s': 'var(--space-%s)'," % (key, key))
    lines.append("  },")
    lines.append("  borderRadius: {")
    for name in sorted(tokens["radius"]):
        lines.append("    '%s': 'var(--radius-%s)'," % (name, name))
    lines.append("  },")
    lines.append("  fontSize: {")
    for name, spec in sorted(tokens["type"].items(), key=lambda kv: kv[1]["size"]):
        lines.append("    '%s': ['var(--text-%s)', { lineHeight: 'var(--leading-%s)' }],"
                     % (name, name, name))
    lines.append("  },")
    lines.append("  transitionDuration: {")
    for name in sorted(tokens["motion"]["duration"]):
        lines.append("    '%s': 'var(--duration-%s)'," % (name, name))
    lines.append("  },")
    lines.append("  zIndex: {")
    for name in sorted(tokens["z"], key=lambda k: tokens["z"][k]):
        lines.append("    '%s': 'var(--z-%s)'," % (name, name))
    lines.append("  },")
    lines.append("  boxShadow: {")
    for name in sorted(tokens["shadow"]):
        lines.append("    '%s': 'var(--shadow-%s)'," % (name, name))
    lines.append("  },")
    lines.append("}")
    return "\n".join(lines) + "\n"


def emit_json(tokens):
    return json.dumps(tokens, indent=2, sort_keys=True) + "\n"


EMITTERS = {"css": emit_css, "tailwind": emit_tailwind, "json": emit_json}


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------

def validate_tokens(tokens):
    problems = []
    if not isinstance(tokens, dict):
        return ["token file is not a JSON object"]
    sections = ("meta", "semantic", "ramps", "space", "radius", "motion", "type", "z",
                "shadow", "density")
    for key in sections:
        if key not in tokens:
            problems.append("missing top-level key %r" % key)
        elif not isinstance(tokens[key], dict):
            problems.append("%s must be an object" % key)
    if problems:
        return problems  # the checks below index these sections
    for key in ("style", "mode", "density", "contrast_target"):
        if key not in tokens["meta"]:
            problems.append("missing meta.%s" % key)
    for key in ("duration", "easing"):
        if not isinstance(tokens["motion"].get(key), dict):
            problems.append("motion.%s must be an object" % key)
    for key in ("row", "base_font", "gap"):
        if type(tokens["density"].get(key)) is not int:
            problems.append("density.%s must be an integer" % key)
    for section in ("space", "radius", "z"):
        for key, val in tokens[section].items():
            if type(val) is not int:
                problems.append("%s.%s must be an integer" % (section, key))
    for name, spec in tokens["type"].items():
        if not isinstance(spec, dict) or type(spec.get("size")) is not int or "line_height" not in spec:
            problems.append("type.%s needs an integer size and a line_height" % name)
    if problems:
        return problems
    sem = tokens.get("semantic", {})
    for name in SEMANTIC_NAMES:
        if name not in sem:
            problems.append("missing semantic token %r (the 16 names are fixed in "
                            "references/tokens.md section 3)" % name)
        else:
            try:
                parse_hex(sem[name])
            except UserError as exc:
                problems.append("semantic.%s: %s" % (name, exc))
    for name in sem:
        if name not in SEMANTIC_NAMES:
            problems.append("unknown semantic token %r — add it to references/tokens.md "
                            "and SEMANTIC_NAMES, or use an existing alias" % name)
    for family, ramp in tokens.get("ramps", {}).items():
        for step in RAMP_STEPS:
            if step not in ramp and str(step) not in ramp:
                problems.append("ramp %s is missing step %d" % (family, step))
    space = tokens.get("space", {})
    for key, val in space.items():
        if val % 4 != 0 and val != 0:
            problems.append("space.%s = %s is not on the 4px scale" % (key, val))
    for name, val in tokens["motion"]["duration"].items():
        if isinstance(val, (int, float)) and val > 300:
            problems.append("motion.duration.%s = %sms exceeds the 300ms ceiling "
                            "(references/motion.md section 2)" % (name, val))
    for name, val in tokens.get("radius", {}).items():
        if name not in RADII:
            problems.append("radius.%s is not one of sm/md/lg/full" % name)
    meta = tokens.get("meta", {})
    if meta.get("style") and meta["style"] not in STYLES:
        problems.append("meta.style %r is not one of the nine systems" % meta["style"])
    if meta.get("mode") not in (None, "light", "dark"):
        problems.append("meta.mode must be light or dark")
    return problems


def load_tokens(path):
    try:
        with io.open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (IOError, OSError) as exc:
        raise UserError("cannot read %s: %s" % (path, exc))
    except ValueError as exc:
        raise UserError("%s is not valid JSON: %s" % (path, exc))


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------

def cmd_new(args):
    tokens = build_tokens(args.style, args.accent, args.mode, args.density)
    _, failures = check_contrast(tokens)
    text = emit_json(tokens)
    if args.out:
        d = os.path.dirname(os.path.abspath(args.out))
        if d and not os.path.isdir(d):
            os.makedirs(d)
        with io.open(args.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print("wrote %s" % args.out)
        print("  style=%s mode=%s density=%s target=%s"
              % (tokens["meta"]["style"], tokens["meta"]["mode"],
                 tokens["meta"]["density"], tokens["meta"]["contrast_target"]))
        print("  accent=%s -> 500=%s 600=%s"
              % (tokens["meta"]["accent_source"], tokens["ramps"]["accent"][500],
                 tokens["ramps"]["accent"][600]))
    else:
        sys.stdout.write(text)
    if failures:
        sys.stderr.write("\n%d contrast pair(s) fail. Run `contrast --tokens` for "
                         "detail; fix in the token file, never in a component.\n"
                         % len(failures))
        return 1
    print("  contrast: all %d pairs pass" % len(PAIRS))
    return 0


def cmd_contrast(args):
    if args.pair:
        a, b = args.pair
        ratio = contrast(a, b)
        print("%s on %s" % (a, b))
        print("  ratio %.2f:1" % ratio)
        print("  body text (4.5:1)     %s" % ("PASS" if ratio >= AA_BODY else "FAIL"))
        print("  large text (3:1)      %s" % ("PASS" if ratio >= AA_LARGE else "FAIL"))
        print("  non-text / UI (3:1)   %s" % ("PASS" if ratio >= AA_NONTEXT else "FAIL"))
        print("  AAA body (7:1)        %s" % ("PASS" if ratio >= AAA_BODY else "FAIL"))
        need = {"body": AA_BODY, "large": AA_LARGE, "nontext": AA_NONTEXT}[args.kind]
        return 0 if ratio >= need else 1
    if not args.tokens:
        raise UserError("pass --tokens FILE or --pair FG BG")
    tokens = load_tokens(args.tokens)
    results, failures = check_contrast(tokens, strict=args.strict)
    meta = tokens.get("meta", {})
    print("%s  (style=%s mode=%s target=%s)"
          % (args.tokens, meta.get("style", "?"), meta.get("mode", "?"),
             meta.get("contrast_target", "AA")))
    for r in results:
        mark = "ok  " if r["pass"] else "FAIL"
        print("  %s %-14s on %-15s %5.2f:1  need %.1f  %s"
              % (mark, r["fg"], r["bg"], r["ratio"], r["need"], r["label"]))
    print("  ---")
    print("  %d pass, %d fail" % (len(results) - len(failures), len(failures)))
    if failures:
        print()
        print("Fix these in the token file. Darken the foreground step or lighten")
        print("the surface — do not work around a failure inside a component, and")
        print("do not lower the target. references/color.md section 4.")
        return 1
    return 0


def cmd_validate(args):
    tokens = load_tokens(args.tokens)
    problems = validate_tokens(tokens)
    if problems:
        print("%d problem(s) in %s:" % (len(problems), args.tokens))
        for p in problems:
            print("  %s" % p)
        return 1
    print("%s is a valid token set" % args.tokens)
    return 0


def cmd_emit(args):
    tokens = load_tokens(args.tokens)
    problems = validate_tokens(tokens)
    if problems:
        sys.stderr.write("refusing to emit from an invalid token file:\n")
        for p in problems:
            sys.stderr.write("  %s\n" % p)
        return 1
    text = EMITTERS[args.format](tokens)
    if args.out:
        with io.open(args.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print("wrote %s (%d lines)" % (args.out, text.count("\n")))
    else:
        sys.stdout.write(text)
    return 0


def cmd_ramp(args):
    ramp = build_ramp(args.accent)
    print("accent ramp from %s" % args.accent)
    for step in RAMP_STEPS:
        hexv = ramp[step]
        on_white = contrast(hexv, "#ffffff")
        on_black = contrast(hexv, "#0d1117")
        uses = []
        if on_white >= AA_BODY:
            uses.append("body text on white")
        elif on_white >= AA_LARGE:
            uses.append("large text / UI on white")
        if on_black >= AA_BODY:
            uses.append("body text on dark")
        elif on_black >= AA_LARGE:
            uses.append("large text / UI on dark")
        print("  %-4d %s  vs white %5.2f:1  vs dark %5.2f:1   %s"
              % (step, hexv, on_white, on_black, "; ".join(uses) or "fills only"))
    return 0


def cmd_styles(args):
    print("%d style systems (fixed in SKILL.md and references/style-systems.md)"
          % len(STYLES))
    for name in sorted(STYLES):
        s = STYLES[name]
        print("  %-19s %-11s r=%-4s %s"
              % (name, s["density"], s["radius"], s["note"]))
        print("  %-19s accent %s  neutral hue %d sat %.2f%s"
              % ("", s["default_accent"], s["neutral_hue"], s["neutral_sat"],
                 "  DARK-FIRST" if s.get("mode") == "dark" else ""))
    return 0


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------

def self_test():
    import tempfile
    import shutil
    passed = failed = 0

    def check(name, cond, detail=""):
        nonlocal passed, failed
        if cond:
            passed += 1
        else:
            failed += 1
            print("FAIL  %s%s" % (name, ": " + detail if detail else ""))

    def close(a, b, tol=0.02):
        return abs(a - b) <= tol

    # --- known WCAG values ---------------------------------------------
    # These are the anchors. If the luminance formula is wrong, these break.
    check("white on black is 21:1", close(contrast("#ffffff", "#000000"), 21.0, 0.01),
          "%.4f" % contrast("#ffffff", "#000000"))
    check("a colour against itself is 1:1", close(contrast("#1f6feb", "#1f6feb"), 1.0, 0.001),
          "%.4f" % contrast("#1f6feb", "#1f6feb"))
    check("#767676 on white is the classic 4.54:1",
          close(contrast("#767676", "#ffffff"), 4.54, 0.02),
          "%.4f" % contrast("#767676", "#ffffff"))
    check("#767676 on white passes AA body", contrast("#767676", "#ffffff") >= AA_BODY)
    check("#777777 on white fails AA body", contrast("#777777", "#ffffff") < AA_BODY,
          "%.4f" % contrast("#777777", "#ffffff"))
    check("#595959 on white is about 7:1",
          close(contrast("#595959", "#ffffff"), 7.0, 0.05),
          "%.4f" % contrast("#595959", "#ffffff"))
    check("contrast is symmetric",
          close(contrast("#1f6feb", "#ffffff"), contrast("#ffffff", "#1f6feb"), 1e-9))
    check("mid grey luminance is ~0.2159", close(luminance("#808080"), 0.2159, 0.001),
          "%.4f" % luminance("#808080"))
    check("white luminance is 1.0", close(luminance("#ffffff"), 1.0, 1e-9))
    check("black luminance is 0.0", close(luminance("#000000"), 0.0, 1e-9))

    # --- hex parsing ---------------------------------------------------
    check("parses #rrggbb", parse_hex("#1f6feb") == (31, 111, 235))
    check("parses without the hash", parse_hex("1f6feb") == (31, 111, 235))
    check("expands #rgb", parse_hex("#abc") == (170, 187, 204))
    check("round-trips to hex", to_hex((31, 111, 235)) == "#1f6feb")
    for bad in ("blue", "rgb(1,2,3)", "#12345", "", "#gggggg", "#1f6feb00"):
        try:
            parse_hex(bad)
            check("rejects %r" % bad, False)
        except UserError:
            check("rejects %r" % bad, True)
    check("clamps out-of-range channels", to_hex((-20, 300, 128)) == "#00ff80",
          to_hex((-20, 300, 128)))

    # --- hsl round trip ------------------------------------------------
    for hexv in ("#1f6feb", "#db2777", "#1a7f37", "#808080", "#ffffff", "#000000"):
        rgb = parse_hex(hexv)
        h, s, l = rgb_to_hsl(rgb)
        back = to_hex(hsl_to_rgb(h, s, l))
        check("hsl round-trips %s" % hexv, back == hexv, "got %s" % back)

    # --- luminance targeting -------------------------------------------
    for target in (0.05, 0.2, 0.5, 0.93):
        got = luminance(to_hex(with_luminance(parse_hex("#1f6feb"), target)))
        check("with_luminance hits %.2f" % target, abs(got - target) < 0.01,
              "got %.4f" % got)

    # --- ramps ----------------------------------------------------------
    ramp = build_ramp("#1f6feb")
    check("ramp has 10 steps", len(ramp) == 10, str(sorted(ramp)))
    lums = [luminance(ramp[s]) for s in RAMP_STEPS]
    check("ramp is monotonically darker", all(lums[i] > lums[i + 1] for i in range(len(lums) - 1)),
          str(["%.3f" % x for x in lums]))
    check("ramp 50 is very light", luminance(ramp[50]) > 0.85)
    check("ramp 900 is very dark", luminance(ramp[900]) < 0.05)
    check("ramp 600 clears AA body on white", contrast(ramp[600], "#ffffff") >= AA_BODY,
          "%.2f" % contrast(ramp[600], "#ffffff"))
    check("ramp 500 clears AA large on white", contrast(ramp[500], "#ffffff") >= AA_LARGE,
          "%.2f" % contrast(ramp[500], "#ffffff"))
    check("ramp 400 clears AA large on dark", contrast(ramp[400], "#0d1117") >= AA_LARGE,
          "%.2f" % contrast(ramp[400], "#0d1117"))
    check("ramp preserves hue family",
          abs(rgb_to_hsl(parse_hex(ramp[500]))[0] - rgb_to_hsl(parse_hex("#1f6feb"))[0]) < 20,
          "%.1f vs %.1f" % (rgb_to_hsl(parse_hex(ramp[500]))[0],
                            rgb_to_hsl(parse_hex("#1f6feb"))[0]))
    check("a grey accent does not crash the ramp", len(build_ramp("#808080")) == 10)
    check("pure black accent does not crash", len(build_ramp("#000000")) == 10)
    check("pure white accent does not crash", len(build_ramp("#ffffff")) == 10)

    # --- on-colour selection --------------------------------------------
    check("dark text chosen on a light fill", pick_on_color("#f0f0f0") == "#111318")
    check("white text chosen on a dark fill", pick_on_color("#0b3d91") == "#ffffff")

    # --- every style system passes contrast -----------------------------
    # This is the most important test in the file: a shipped style system that
    # fails its own contrast gate would make Gate 4 unpassable.
    for style in sorted(STYLES):
        for mode in ("light", "dark"):
            tokens = build_tokens(style, mode=mode)
            problems = validate_tokens(tokens)
            check("%s/%s validates" % (style, mode), not problems, "; ".join(problems[:3]))
            _, failures = check_contrast(tokens)
            check("%s/%s passes contrast" % (style, mode), not failures,
                  "; ".join("%s on %s %.2f<%.1f" % (f["fg"], f["bg"], f["ratio"], f["need"])
                            for f in failures[:4]))

    # --- custom accents -------------------------------------------------
    for accent in ("#db2777", "#1a7f37", "#9a6700", "#6366f1", "#000000",
                   "#ff0000", "#00ff00", "#0000ff", "#ffff00"):
        tokens = build_tokens("swiss-utility", accent=accent)
        _, failures = check_contrast(tokens)
        check("accent %s passes contrast" % accent, not failures,
              "; ".join("%s/%s %.2f" % (f["fg"], f["bg"], f["ratio"]) for f in failures[:3]))

    # --- density and mode -----------------------------------------------
    t = build_tokens("swiss-utility", density="compact")
    check("compact density sets row 32", t["density"]["row"] == 32, str(t["density"]))
    t = build_tokens("swiss-utility", density="comfortable")
    check("comfortable density sets row 48", t["density"]["row"] == 48, str(t["density"]))
    t = build_tokens("dark-console")
    check("dark-console defaults to dark mode", t["meta"]["mode"] == "dark",
          t["meta"]["mode"])
    check("dark mode has no shadows", all(v == "none" for v in t["shadow"].values()),
          str(t["shadow"]))
    check("dark surface is not pure black", t["semantic"]["surface"] != "#000000",
          t["semantic"]["surface"])
    t = build_tokens("high-contrast-a11y")
    check("high-contrast-a11y targets AAA", t["meta"]["contrast_target"] == "AAA")
    check("AAA body text clears 7:1",
          contrast(t["semantic"]["text"], t["semantic"]["surface"]) >= AAA_BODY,
          "%.2f" % contrast(t["semantic"]["text"], t["semantic"]["surface"]))
    check("AAA muted text clears 7:1",
          contrast(t["semantic"]["text-muted"], t["semantic"]["surface"]) >= AAA_BODY,
          "%.2f" % contrast(t["semantic"]["text-muted"], t["semantic"]["surface"]))

    # --- bad input ------------------------------------------------------
    for bad_style in ("nope", "swiss", "", "SWISS-UTILITY"):
        try:
            build_tokens(bad_style)
            check("rejects style %r" % bad_style, False)
        except UserError:
            check("rejects style %r" % bad_style, True)
    try:
        build_tokens("swiss-utility", mode="sepia")
        check("rejects a bad mode", False)
    except UserError:
        check("rejects a bad mode", True)
    try:
        build_tokens("swiss-utility", density="airy")
        check("rejects a bad density", False)
    except UserError:
        check("rejects a bad density", True)
    try:
        build_tokens("swiss-utility", accent="cornflower")
        check("rejects a named accent", False)
    except UserError:
        check("rejects a named accent", True)

    # --- validation catches real problems -------------------------------
    good = build_tokens("swiss-utility")
    check("a generated set validates", not validate_tokens(good))
    broken = json.loads(json.dumps(good))
    del broken["semantic"]["focus-ring"]
    check("validate catches a missing semantic token",
          any("focus-ring" in p for p in validate_tokens(broken)),
          str(validate_tokens(broken)[:2]))
    broken = json.loads(json.dumps(good))
    broken["semantic"]["brand-gradient"] = "#ff00ff"
    check("validate catches an unknown semantic token",
          any("brand-gradient" in p for p in validate_tokens(broken)))
    broken = json.loads(json.dumps(good))
    broken["semantic"]["text"] = "dark grey"
    check("validate catches a non-hex value",
          any("semantic.text" in p for p in validate_tokens(broken)))
    broken = json.loads(json.dumps(good))
    broken["space"]["7"] = 30
    check("validate catches an off-scale space value",
          any("4px scale" in p for p in validate_tokens(broken)))
    broken = json.loads(json.dumps(good))
    broken["motion"]["duration"]["lazy"] = 600
    check("validate catches a duration over 300ms",
          any("300ms" in p for p in validate_tokens(broken)))
    broken = json.loads(json.dumps(good))
    # A JSON round trip turns the integer ramp keys into strings, so pop both.
    broken["ramps"]["accent"].pop("500", None)
    broken["ramps"]["accent"].pop(500, None)
    check("validate catches a missing ramp step",
          any("missing step 500" in p for p in validate_tokens(broken)))
    check("validate rejects a non-object", validate_tokens([1, 2, 3]))

    # --- contrast checker detects a real failure ------------------------
    bad = json.loads(json.dumps(good))
    bad["semantic"]["text-muted"] = "#cccccc"          # far too light on white
    _, failures = check_contrast(bad)
    check("contrast check catches light muted text",
          any(f["fg"] == "text-muted" for f in failures),
          str([(f["fg"], round(f["ratio"], 2)) for f in failures]))
    bad = json.loads(json.dumps(good))
    bad["semantic"]["border"] = "#fafafa"              # invisible boundary
    _, failures = check_contrast(bad)
    check("contrast check catches an invisible border",
          any(f["fg"] == "border" for f in failures))
    bad = json.loads(json.dumps(good))
    bad["semantic"]["focus-ring"] = "#fdfdfd"
    _, failures = check_contrast(bad)
    check("contrast check catches an invisible focus ring",
          any(f["fg"] == "focus-ring" for f in failures))
    check("the pair list covers a label on a hovered button",
          any(p[0] == "accent-text" and p[1] == "accent-hover" for p in PAIRS))
    check("the pair list verifies the fill separates from the page "
          "(what makes the 2px focus gap work)",
          any(p[0] == "accent" and p[1] == "surface" and p[2] == "nontext"
              for p in PAIRS))
    # A filled control that vanishes into the page defeats the offset ring, so
    # this pair must actually fail when the fill is too pale.
    bad = json.loads(json.dumps(good))
    bad["semantic"]["accent"] = "#fcfcfc"
    _, failures = check_contrast(bad)
    check("contrast check catches a fill that vanishes into the page",
          any(f["fg"] == "accent" and f["bg"] == "surface" for f in failures))
    # 1.4.11 has no AAA level; AAA mode must not silently raise border targets.
    aaa_tokens = build_tokens("high-contrast-a11y")
    results, _ = check_contrast(aaa_tokens)
    border_need = [r["need"] for r in results if r["fg"] == "border"]
    check("AAA mode keeps non-text at 3:1 (1.4.11 has no AAA level)",
          border_need and all(abs(n - AA_NONTEXT) < 1e-9 for n in border_need),
          str(border_need))
    body_need = [r["need"] for r in results if r["fg"] == "text" and r["bg"] == "surface"]
    check("AAA mode raises body text to 7:1",
          body_need and abs(body_need[0] - AAA_BODY) < 1e-9, str(body_need))

    # --- emitters -------------------------------------------------------
    css = emit_css(good)
    check("css emits every semantic token",
          all("--color-%s:" % n in css for n in SEMANTIC_NAMES),
          str([n for n in SEMANTIC_NAMES if "--color-%s:" % n not in css]))
    check("css has balanced braces", css.count("{") == css.count("}"),
          "%d vs %d" % (css.count("{"), css.count("}")))
    check("css includes a reduced-motion block",
          "prefers-reduced-motion" in css)
    check("css includes ramp steps", "--accent-500:" in css)
    check("css includes z layers", "--z-modal:" in css)
    # The offset ring is what makes one focus colour work on both a plain and a
    # filled background, so the emitter must actually produce it.
    check("css emits a focus-visible rule", ":focus-visible {" in css)
    check("css emits outline-offset: 2px", "outline-offset: 2px;" in css)
    check("css uses the focus-ring token for the outline",
          "outline: 2px solid var(--color-focus-ring);" in css)
    check("css styles ::selection", "::selection {" in css)
    tw = emit_tailwind(good)
    check("tailwind references css variables", "var(--color-surface)" in tw)
    check("tailwind is a module export", tw.strip().startswith("//") and "module.exports" in tw)
    check("tailwind names both versions", "v3" in tw and "v4" in tw)
    js = emit_json(good)
    check("json emit round-trips", json.loads(js)["meta"]["style"] == "swiss-utility")

    # --- CLI ------------------------------------------------------------
    tmp = tempfile.mkdtemp(prefix="tokens-test-")
    try:
        out = os.path.join(tmp, "sub", "app.json")
        code = main(["new", "--style", "swiss-utility", "--accent", "#1f6feb",
                     "--out", out])
        check("new exits 0", code == 0, "exit=%d" % code)
        check("new creates the directory", os.path.isfile(out))
        code = main(["validate", "--tokens", out])
        check("validate exits 0 on the generated file", code == 0)
        code = main(["contrast", "--tokens", out])
        check("contrast exits 0 on the generated file", code == 0)
        css_out = os.path.join(tmp, "tokens.css")
        code = main(["emit", "--tokens", out, "--format", "css", "--out", css_out])
        check("emit css exits 0", code == 0)
        check("emit css writes the file", os.path.isfile(css_out))
        code = main(["emit", "--tokens", out, "--format", "tailwind",
                     "--out", os.path.join(tmp, "tw.js")])
        check("emit tailwind exits 0", code == 0)
        code = main(["contrast", "--pair", "#767676", "#ffffff"])
        check("contrast --pair passes for 4.54:1", code == 0)
        code = main(["contrast", "--pair", "#cccccc", "#ffffff"])
        check("contrast --pair fails for a bad pair", code == 1)
        code = main(["ramp", "--accent", "#db2777"])
        check("ramp exits 0", code == 0)
        code = main(["styles"])
        check("styles exits 0", code == 0)
        code = main(["validate", "--tokens", os.path.join(tmp, "nope.json")])
        check("validate on a missing file exits 2", code == 2, "exit=%d" % code)
        bad_json = os.path.join(tmp, "bad.json")
        with io.open(bad_json, "w", encoding="utf-8") as fh:
            fh.write("{not json")
        code = main(["validate", "--tokens", bad_json])
        check("validate on bad json exits 2", code == 2, "exit=%d" % code)
        broken_path = os.path.join(tmp, "broken.json")
        b = build_tokens("swiss-utility")
        b["semantic"]["text-muted"] = "#dddddd"
        with io.open(broken_path, "w", encoding="utf-8") as fh:
            fh.write(emit_json(b))
        code = main(["contrast", "--tokens", broken_path])
        check("contrast exits 1 on a failing set", code == 1, "exit=%d" % code)
        code = main(["emit", "--tokens", broken_path, "--format", "css",
                     "--out", os.path.join(tmp, "x.css")])
        check("emit still works on a contrast-failing but valid set", code == 0)
        b2 = build_tokens("swiss-utility")
        del b2["semantic"]["accent"]
        invalid_path = os.path.join(tmp, "invalid.json")
        with io.open(invalid_path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(b2))
        code = main(["emit", "--tokens", invalid_path, "--format", "css"])
        check("emit refuses an invalid token file", code == 1, "exit=%d" % code)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # --- cross-file consistency ----------------------------------------
    # 17: the 16 documented aliases plus `selection`, added because the selection
    # wash carries body text and therefore needs its own contrast-checked value.
    check("SEMANTIC_NAMES has exactly 17 entries", len(SEMANTIC_NAMES) == 17,
          str(len(SEMANTIC_NAMES)))
    check("selection is contrast-checked against text",
          any(p[0] == "text" and p[1] == "selection" for p in PAIRS))
    check("there are exactly 9 style systems", len(STYLES) == 9, str(len(STYLES)))
    check("radii are only sm/md/lg/full", set(RADII) == {"sm", "md", "lg", "full"})
    check("no motion duration exceeds 300ms", all(v <= 300 for v in MOTION.values()))
    check("every space value is on the 4px scale",
          all(v % 4 == 0 for v in SPACING.values()))
    check("every style's density is defined",
          all(s["density"] in DENSITY for s in STYLES.values()))
    check("every style's radius is defined",
          all(s["radius"] in RADII for s in STYLES.values()))
    check("every style's default accent parses",
          all(parse_hex(s["default_accent"]) for s in STYLES.values()))

    total = passed + failed
    print("\n%d cases, %d passed, %d failed" % (total, passed, failed))
    print("RESULT: %s" % ("PASS" if failed == 0 else "FAIL"))
    return 0 if failed == 0 else 1


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main(argv=None):
    p = argparse.ArgumentParser(
        prog="tokens.py",
        description="ui-designer design tokens: generate, validate, contrast-check, emit.")
    sub = p.add_subparsers(dest="cmd")

    n = sub.add_parser("new", help="generate a token set from one accent colour")
    n.add_argument("--style", required=True, help="one of the nine style systems")
    n.add_argument("--accent", help="hex accent (default: the style's own)")
    n.add_argument("--mode", help="light | dark")
    n.add_argument("--density", help="compact | default | comfortable")
    n.add_argument("--out", help="write JSON here (default: stdout)")

    c = sub.add_parser("contrast", help="check contrast (Gate 4)")
    c.add_argument("--tokens", help="token JSON file")
    c.add_argument("--pair", nargs=2, metavar=("FG", "BG"), help="check two colours")
    c.add_argument("--kind", choices=("body", "large", "nontext"), default="body",
                   help="with --pair: the threshold the exit code enforces (default body, 4.5:1)")
    c.add_argument("--strict", action="store_true",
                   help="also require every dark ramp step to clear AA on white")

    v = sub.add_parser("validate", help="check a token file's shape")
    v.add_argument("--tokens", required=True)

    e = sub.add_parser("emit", help="emit CSS, a Tailwind fragment, or JSON")
    e.add_argument("--tokens", required=True)
    e.add_argument("--format", required=True, choices=sorted(EMITTERS))
    e.add_argument("--out")

    r = sub.add_parser("ramp", help="show a ramp and where each step is legal")
    r.add_argument("--accent", required=True)

    sub.add_parser("styles", help="list the nine style systems")
    sub.add_parser("self-test", help="run the embedded test suite")

    args = p.parse_args(argv)
    if not args.cmd:
        p.print_help()
        return 2
    if args.cmd == "self-test":
        return self_test()
    try:
        return {
            "new": cmd_new, "contrast": cmd_contrast, "validate": cmd_validate,
            "emit": cmd_emit, "ramp": cmd_ramp, "styles": cmd_styles,
        }[args.cmd](args)
    except UserError as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 2


if __name__ == "__main__":
    sys.exit(main())
