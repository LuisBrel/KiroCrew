#!/usr/bin/env python3
"""Mechanical accessibility and convention audit for UI source. ui-designer Gate 4.

Automated checks catch roughly a third of real accessibility problems. This
script is that third, made blocking — the part that is pure pattern matching and
that a model reviewing its own code will always claim it already handled:
removed focus outlines, div-as-button, placeholder-as-label, blanket
user-select:none, hard-coded colors, missing image dimensions, motion with no
reduced-motion guard, click handlers with no keyboard path.

What it cannot check is in references/accessibility.md section 8: does the focus
order make sense, is the label meaningful, does the screen reader announcement
say something useful. Passing this script is necessary and not sufficient.

Usage
    python audit_ui.py src/components/Button.tsx
    python audit_ui.py src/           # recurses over known extensions
    python audit_ui.py --explain SEM001
    python audit_ui.py --list-rules
    python audit_ui.py --self-test

Exit codes
    0  no findings, or WARN-only with --warn-ok
    1  at least one ERROR (or any finding without --warn-ok)
    2  usage error / nothing to audit
"""

from __future__ import annotations

import argparse
import io
import os
import re
import sys

SEV_ERROR = "ERROR"
SEV_WARN = "WARN"

EXTENSIONS = (".tsx", ".jsx", ".ts", ".js", ".html", ".htm", ".vue", ".svelte",
              ".css", ".scss")
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", "out", "coverage",
             "__pycache__", ".venv", "venv", ".turbo", ".cache", "vendor"}

MAX_HARDCODED_SHOWN = 12


# --------------------------------------------------------------------------
# Rules
# --------------------------------------------------------------------------

RULES = {
    # --- semantics ------------------------------------------------------
    "SEM001": (
        SEV_ERROR,
        "click handler on a non-interactive element",
        "A <div onClick> gets no keyboard focus, no Enter/Space activation, no "
        "role announced to a screen reader, and no disabled semantics. WCAG "
        "2.1.1 Keyboard and 4.1.2 Name, Role, Value. Use <button type=\"button\"> "
        "for an action or <a href> for navigation. If the element must stay a "
        "div, it needs role, tabIndex={0}, and onKeyDown for Enter and Space — "
        "which is four things you get free from <button>. "
        "references/components/button.md.",
    ),
    "SEM002": (
        SEV_ERROR,
        "anchor used as a button (href=\"#\" or missing href)",
        "An <a> with no real destination is a button wearing a link's clothes: it "
        "announces as a link, appears in the link list of a screen reader, and "
        "activates on Enter but not Space. WCAG 4.1.2. Navigation is a link; an "
        "action is a button.",
    ),
    "SEM003": (
        SEV_WARN,
        "heading level skipped or a heading used for size",
        "Heading structure is navigation for a screen reader — jumping h1 to h3 "
        "breaks the outline, and using <h3> because it looks right is a styling "
        "decision made in the wrong layer. WCAG 1.3.1 and 2.4.6. Use the correct "
        "level and set the size with a token.",
    ),
    "SEM004": (
        SEV_WARN,
        "list markup faked with divs",
        "A screen reader announces \"list, 7 items\" from <ul>, which tells the "
        "user how much is there. A stack of divs announces nothing. WCAG 1.3.1.",
    ),
    "SEM005": (
        SEV_ERROR,
        "<button> without a type attribute inside a form",
        "A button with no type defaults to type=\"submit\", so a 'Cancel' or "
        "'Add row' button submits the form. Always state type=\"button\" unless "
        "you mean submit. references/components/form-layout.md.",
    ),

    # --- names and labels ----------------------------------------------
    "A11Y001": (
        SEV_ERROR,
        "<img> without an alt attribute",
        "Missing alt makes a screen reader read the filename. WCAG 1.1.1 "
        "Non-text Content. Decorative images take alt=\"\" (deliberately empty); "
        "informative images describe the information, not the picture; a "
        "functional image inside a link or button describes the destination or "
        "action. references/accessibility.md section 4.",
    ),
    "A11Y002": (
        SEV_ERROR,
        "icon-only control with no accessible name",
        "A button whose only child is an icon or a glyph announces as \"button\" "
        "with no indication of what it does. WCAG 4.1.2. Add aria-label, or "
        "visually-hidden text — the second option is better because it survives "
        "translation and shows up in a text search. This is the single most "
        "common failure in generated UI, and close buttons are the usual victim.",
    ),
    "A11Y003": (
        SEV_ERROR,
        "input with a placeholder but no label",
        "A placeholder disappears the moment the user types, so the field's "
        "purpose vanishes exactly when they need to check it; it also fails "
        "contrast in most implementations and is not reliably announced. WCAG "
        "3.3.2 Labels or Instructions. Use a real <label for> (or aria-label if "
        "the label is genuinely visual elsewhere). references/forms.md.",
    ),
    "A11Y004": (
        SEV_WARN,
        "form control with no associated label at all",
        "An input with no label, aria-label, or aria-labelledby is unusable with "
        "a screen reader and has no click-to-focus target. WCAG 1.3.1 and 3.3.2.",
    ),
    "A11Y005": (
        SEV_WARN,
        "non-descriptive link text",
        "\"Click here\", \"read more\", \"learn more\", \"this link\": a screen "
        "reader user listing the links on a page hears nothing useful. WCAG 2.4.4 "
        "Link Purpose. Name the destination: \"Read the pricing page\".",
    ),
    "A11Y006": (
        SEV_ERROR,
        "aria-hidden on a focusable element",
        "The element is removed from the accessibility tree but still reachable "
        "by Tab, so a keyboard user lands on something a screen reader refuses to "
        "describe. Either remove it from the tab order too, or do not hide it.",
    ),
    "A11Y007": (
        SEV_WARN,
        "possibly invalid ARIA attribute name",
        "A misspelled aria-* attribute is silently ignored, so the code looks "
        "accessible and is not. Check the spelling against the ARIA "
        "specification. The first rule of ARIA still applies: a native element "
        "with no ARIA beats a div with four aria attributes.",
    ),

    # --- focus and keyboard ---------------------------------------------
    "FOCUS001": (
        SEV_ERROR,
        "focus outline removed with no replacement",
        "outline: none / outline: 0 with no :focus-visible style makes the "
        "interface unusable by keyboard — the user cannot tell where they are. "
        "WCAG 2.4.7 Focus Visible. This is the most common accessibility failure "
        "in existence. Style :focus-visible instead; the emitted token CSS "
        "already provides a 2px offset ring. references/interaction.md section 4.",
    ),
    "FOCUS002": (
        SEV_ERROR,
        "positive tabindex",
        "tabindex=\"1\" and above override the document's natural tab order, and "
        "then every future element added to the page fights it. WCAG 2.4.3 Focus "
        "Order. Use 0 to make something focusable, -1 for a programmatic target, "
        "and fix the DOM order instead.",
    ),
    "FOCUS003": (
        SEV_WARN,
        ":focus styled but not :focus-visible",
        "Styling :focus alone shows the ring after a mouse click too, which is "
        "the reason people delete focus rings in the first place. Style "
        ":focus-visible so the ring appears for keyboard use and not for a "
        "pointer.",
    ),
    "FOCUS004": (
        SEV_WARN,
        "keyboard event handler with no key check",
        "onKeyDown that fires for any key intercepts Tab and Escape too. Check "
        "the key: Enter and Space activate, Escape cancels, arrows navigate. "
        "references/interaction.md section 2.",
    ),
    "FOCUS005": (
        SEV_WARN,
        "overflow hidden or auto on a container with interactive children",
        "A 2px focus ring drawn with outline-offset is clipped by an ancestor's "
        "overflow, so focus becomes invisible inside scroll areas and cards. Add "
        "padding for the ring, or use a box-shadow ring inside the element.",
    ),

    # --- selection and copy ---------------------------------------------
    "SEL001": (
        SEV_ERROR,
        "user-select: none applied broadly",
        "On *, body, or a content container this stops the user copying an error "
        "code, an ID, a hash, or a log line — the exact things they need to paste "
        "into a ticket. Restrict it to chrome: buttons, tabs, drag handles, "
        "resizers. references/affordances.md section 1.",
    ),
    "SEL002": (
        SEV_WARN,
        "pointer-events: none on a container",
        "Applied broadly it disables scroll, selection, and every control inside. "
        "It is correct on a decorative overlay and almost never correct on "
        "content.",
    ),
    "SEL003": (
        SEV_WARN,
        "text truncated with no way to see the full value",
        "text-overflow: ellipsis or line-clamp with no title, no tooltip, and no "
        "expand leaves the user with information that exists and cannot be read. "
        "references/affordances.md section 1.",
    ),

    # --- state ----------------------------------------------------------
    "STATE001": (
        SEV_WARN,
        "disabled styled with opacity alone",
        "Opacity drops contrast below any threshold and does not communicate why "
        "the control is unavailable. Use the disabled token pair, keep the label "
        "readable at 3:1, and say what would enable it. references/states.md.",
    ),
    "STATE002": (
        SEV_WARN,
        "interactive element with no hover or focus style in this file",
        "A control that never changes appearance reads as decoration. "
        "references/states.md requires all ten element states.",
    ),
    "STATE003": (
        SEV_WARN,
        "loading state with no aria-busy or status announcement",
        "A spinner is invisible to a screen reader. WCAG 4.1.3 Status Messages: "
        "use aria-busy on the region, or a role=\"status\" live region saying what "
        "is happening.",
    ),
    "STATE004": (
        SEV_WARN,
        "conditional render with no empty-state branch",
        "`items.length > 0 && <List/>` with no else renders nothing at all when "
        "the list is empty — the most common missing state in generated UI. "
        "references/states.md section 4 requires two distinct empty states: "
        "first-run, and filtered-to-nothing.",
    ),

    # --- motion ---------------------------------------------------------
    "MOTION001": (
        SEV_WARN,
        "animation or transition with no prefers-reduced-motion guard",
        "Motion can cause nausea and migraine for people with vestibular "
        "disorders. WCAG 2.3.3. Add a @media (prefers-reduced-motion: reduce) "
        "block that removes movement while keeping short opacity and colour "
        "changes. references/motion.md section 5.",
    ),
    "MOTION002": (
        SEV_WARN,
        "transition or animation longer than 300ms",
        "Over 300ms the interface feels like it is waiting for the animation. "
        "The motion tokens top out at 240ms. references/motion.md section 2.",
    ),
    "MOTION003": (
        SEV_WARN,
        "animating a layout property",
        "Animating width, height, top, left, or margin forces layout on every "
        "frame and drops frames on a mid-range device. Animate transform and "
        "opacity. references/motion.md section 3.",
    ),
    "MOTION004": (
        SEV_WARN,
        "infinite animation",
        "Looping motion with no pause violates WCAG 2.2.2 if it runs over five "
        "seconds, and it is a permanent attention tax. A loading shimmer is the "
        "one defensible case, and it still needs the reduced-motion guard.",
    ),

    # --- tokens and conventions -----------------------------------------
    "TOKEN001": (
        SEV_WARN,
        "hard-coded colour value",
        "A literal hex, rgb(), or hsl() in a component means the theme cannot "
        "change, dark mode cannot work, and scripts/tokens.py contrast cannot "
        "verify it. Use a semantic token. references/tokens.md section 1.",
    ),
    "TOKEN002": (
        SEV_WARN,
        "off-scale spacing value",
        "A px value that is not on the 4px scale breaks the spacing rhythm and is "
        "usually a nudge that should have been a layout fix. "
        "references/tokens.md section 7.",
    ),
    "TOKEN003": (
        SEV_WARN,
        "arbitrary z-index",
        "An ad-hoc z-index starts a stacking war that ends in 9999. Use the six "
        "named layers. references/tokens.md section 8.",
    ),
    "TOKEN004": (
        SEV_WARN,
        "font-size in px below 12px, or a magic font size",
        "Under 12px is unreadable for many users and does not respond to user "
        "font scaling. Use the type scale, in rem for anything body-sized. "
        "references/typography.md section 10.",
    ),

    # --- robustness -----------------------------------------------------
    "ROBUST001": (
        SEV_WARN,
        "<img> without width and height",
        "Without intrinsic dimensions the image has no reserved space, so the "
        "page jumps when it loads. Set width and height (or aspect-ratio). "
        "references/layout.md section 8.",
    ),
    "ROBUST002": (
        SEV_WARN,
        "fixed pixel height on a text container",
        "Text does not fit a fixed box at 200% zoom, in German, or with a long "
        "name. WCAG 1.4.4 Resize Text and 1.4.10 Reflow. Use min-height.",
    ),
    "ROBUST003": (
        SEV_WARN,
        "viewport meta blocks zoom",
        "user-scalable=no or maximum-scale below 2 stops a low-vision user "
        "zooming. WCAG 1.4.4. Remove it.",
    ),
    "ROBUST004": (
        SEV_WARN,
        "flex or grid child with no min-width:0 next to truncation",
        "A flex item's default min-width:auto refuses to shrink below its "
        "content, so text-overflow never triggers and the layout overflows "
        "instead. Add min-w-0 / min-width: 0.",
    ),
    "ROBUST005": (
        SEV_WARN,
        "lorem ipsum or placeholder content",
        "Placeholder copy shipped to a review means the content decisions were "
        "never made. references/content.md.",
    ),
    "ROBUST006": (
        SEV_WARN,
        "unlocalized date or number formatting",
        "toLocaleDateString('en-US') or a hard-coded MM/DD/YYYY breaks for every "
        "other locale and is ambiguous everywhere. references/content.md "
        "section 7.",
    ),

    # --- content --------------------------------------------------------
    "CONTENT001": (
        SEV_WARN,
        "unhelpful error copy",
        "\"Something went wrong\", \"Error occurred\", \"Invalid input\" tell the "
        "user nothing and leave them with no next step. WCAG 3.3.1 and 3.3.3. Say "
        "what happened, which field, what to do. references/content.md section 4.",
    ),
    "CONTENT002": (
        SEV_WARN,
        "vague button label",
        "\"Submit\", \"OK\", \"Yes\" out of context. A button label is verb plus "
        "object and repeats the action being confirmed: \"Delete 3 files\". "
        "references/content.md section 2.",
    ),
    "CONTENT003": (
        SEV_WARN,
        "emoji used as an icon in markup",
        "Emoji render differently on every platform, are announced verbosely by "
        "screen readers, and do not respond to colour tokens. Use an icon with a "
        "text label.",
    ),
}

RULE_ORDER = sorted(RULES.keys())


# --------------------------------------------------------------------------
# Patterns
# --------------------------------------------------------------------------

INTERACTIVE_TAGS = r"(?:button|a|input|select|textarea|summary|label|option)"

# A JSX/HTML element opening tag, captured so we can test its attributes.
TAG_RE = re.compile(r"<([A-Za-z][A-Za-z0-9]*)((?:[^<>]|\{[^{}]*\})*?)/?>", re.DOTALL)

ICONISH = re.compile(
    r"<(?:svg|Icon|[A-Z][A-Za-z0-9]*Icon)\b"
    r"|\bicon\s*[=:]"
    r"|[←-⇿✀-➿×✕✖❌╳]"
    r"|[\U0001F300-\U0001FAFF]",
)

VAGUE_LINKS = re.compile(
    r">\s*(?:click here|here|read more|learn more|more|this link|link|see more|"
    r"details|view|go|continue)\s*<", re.IGNORECASE)

VAGUE_BUTTONS = re.compile(
    r">\s*(?:submit|ok|okay|yes|no|done|go|send|save)\s*<", re.IGNORECASE)

BAD_ERROR_COPY = re.compile(
    r"[\"'`](?:[^\"'`\n]{0,20})?(?:something went wrong|an error occurred|"
    r"error occurred|unknown error|invalid input|invalid value|"
    r"oops[!,. ]|failed to load|请求失败|something broke)"
    r"(?:[^\"'`\n]{0,20})?[\"'`]", re.IGNORECASE)

VALID_ARIA = {
    "activedescendant", "atomic", "autocomplete", "braillelabel",
    "brailleroledescription", "busy", "checked", "colcount", "colindex",
    "colindextext", "colspan", "controls", "current", "describedby",
    "description", "details", "disabled", "dropeffect", "errormessage",
    "expanded", "flowto", "grabbed", "haspopup", "hidden", "invalid",
    "keyshortcuts", "label", "labelledby", "level", "live", "modal",
    "multiline", "multiselectable", "orientation", "owns", "placeholder",
    "posinset", "pressed", "readonly", "relevant", "required",
    "roledescription", "rowcount", "rowindex", "rowindextext", "rowspan",
    "selected", "setsize", "sort", "valuemax", "valuemin", "valuenow",
    "valuetext",
}

HARDCODED_COLOR = re.compile(
    r"(?<![\w-])#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})"
    r"(?![\w-])"
    r"|\brgba?\(\s*\d"
    r"|\bhsla?\(\s*\d")

# Colors that are legitimately literal: fully transparent, and the two values
# used for a pure overlay scrim where a token would be overkill.
COLOR_EXEMPT = re.compile(
    r"transparent|currentColor|inherit|#0000(?![\w-])|rgba?\(\s*0\s*,\s*0\s*,\s*0\s*,"
    r"|rgba?\(\s*255\s*,\s*255\s*,\s*255\s*,")

TAILWIND_ARBITRARY_COLOR = re.compile(
    r"(?:bg|text|border|ring|from|to|via|fill|stroke|shadow|outline|divide|"
    r"decoration|accent|caret|placeholder)-\[#[0-9a-fA-F]{3,8}\]")

# Tailwind's default palette classes. Using them directly bypasses the token
# system just as much as a hex literal does.
TAILWIND_PALETTE = re.compile(
    r"\b(?:bg|text|border|ring|divide|placeholder|from|to|via)-"
    r"(?:slate|gray|grey|zinc|neutral|stone|red|orange|amber|yellow|lime|green|"
    r"emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-"
    r"(?:50|100|200|300|400|500|600|700|800|900|950)\b")

SPACING_OK = {0, 1, 2, 4, 6, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96,
              # 1px and 3px are legitimate for hairlines and optical nudges;
              # 2px for the focus ring; 44/48 for touch targets.
              3, 44}
SPACING_PROPS = re.compile(
    r"\b(?:margin|padding|gap|row-gap|column-gap|top|right|bottom|left|inset)"
    r"(?:-(?:top|right|bottom|left|inline|block|x|y|start|end))?"
    r"\s*:\s*(-?\d+)px")

ZINDEX = re.compile(r"z-index\s*:\s*(\d+)|\bz-\[(\d+)\]")
Z_ALLOWED = {0, 10, 100, 1000, 1100, 1200}

FONT_SIZE_PX = re.compile(r"font-size\s*:\s*(\d+(?:\.\d+)?)px")
TEXT_ARBITRARY = re.compile(r"\btext-\[(\d+(?:\.\d+)?)px\]")

DURATION = re.compile(r"(?:transition|animation)(?:-duration)?\s*:[^;{}\n]*?"
                      r"(\d+(?:\.\d+)?)(m?s)\b")
TW_DURATION = re.compile(r"\bduration-(?:\[(\d+)ms\]|(\d{3,4}))\b")

LAYOUT_ANIM = re.compile(
    r"transition(?:-property)?\s*:\s*[^;{}\n]*\b"
    r"(width|height|top|left|right|bottom|margin|padding)\b"
    r"|@keyframes[^{]*\{[^}]*\b(?:width|height|top|left)\s*:", re.IGNORECASE)

LOREM = re.compile(r"\blorem ipsum\b|\bdolor sit amet\b|\bfoo bar baz\b"
                   r"|\bTODO\b|\bFIXME\b|\bplaceholder text\b", re.IGNORECASE)

LOCALE_HARDCODED = re.compile(
    r"toLocale(?:Date|Time|)String\(\s*['\"]en-US['\"]"
    r"|['\"]MM/DD/YYYY['\"]|['\"]DD/MM/YYYY['\"]")

FIXED_TEXT_HEIGHT = re.compile(r"(?<!min-)height\s*:\s*(\d{2,})px")
TW_FIXED_HEIGHT = re.compile(r"(?<![\w-])h-\[(\d{2,})px\]")

VIEWPORT_BLOCK = re.compile(
    r"user-scalable\s*=\s*no|maximum-scale\s*=\s*(?:1(?:\.0)?|0)\b")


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


def _has_attr(attrs, *names):
    for n in names:
        if re.search(r"(?<![\w-])%s(?=[\s=/>]|$)" % re.escape(n), attrs):
            return True
    return False


def _attr_value(attrs, name):
    m = re.search(r"(?<![\w-])%s\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|\{([^}]*)\})"
                  % re.escape(name), attrs)
    if not m:
        return None
    return m.group(1) or m.group(2) or m.group(3) or ""


# --------------------------------------------------------------------------
# Finding
# --------------------------------------------------------------------------

class Finding(object):
    __slots__ = ("rule", "severity", "path", "line", "message", "excerpt")

    def __init__(self, rule, path, line, message="", excerpt=""):
        self.rule = rule
        self.severity = RULES[rule][0]
        self.path = path
        self.line = line
        self.message = RULES[rule][1] + (" — " + message if message else "")
        self.excerpt = excerpt

    def key(self):
        return (0 if self.severity == SEV_ERROR else 1, self.path, self.line, self.rule)


def _line_of(text, offset):
    return text.count("\n", 0, offset) + 1


def _add(findings, rule, path, text, offset, message="", excerpt=""):
    findings.append(Finding(rule, path, _line_of(text, offset), message,
                            (excerpt or "").strip()[:90]))


# --------------------------------------------------------------------------
# Markup checks
# --------------------------------------------------------------------------

def check_markup(text, path, findings):
    is_markup = path.endswith((".tsx", ".jsx", ".html", ".htm", ".vue", ".svelte",
                               ".js", ".ts"))
    if not is_markup:
        return

    in_form = bool(re.search(r"<form\b", text, re.IGNORECASE))
    heading_levels = []

    for m in TAG_RE.finditer(text):
        tag = m.group(1)
        attrs = m.group(2) or ""
        low_tag = tag.lower()
        raw = m.group(0)

        # SEM001 — click handler on a non-interactive element
        if re.search(r"(?<![\w-])on(?:Click|click)\s*=", attrs):
            interactive = bool(re.match(r"^(?:%s)$" % INTERACTIVE_TAGS, low_tag))
            # A capitalized component name may well render a button; only flag
            # plain lowercase HTML elements, where we can be certain.
            plain_html = low_tag == tag
            if plain_html and not interactive:
                has_role = _attr_value(attrs, "role") in ("button", "link", "menuitem",
                                                          "option", "tab", "checkbox",
                                                          "radio", "switch")
                has_key = re.search(r"onKey(?:Down|Up|Press)\s*=", attrs)
                tabbable = _attr_value(attrs, "tabIndex") is not None or \
                    _attr_value(attrs, "tabindex") is not None
                if not (has_role and has_key and tabbable):
                    missing = []
                    if not has_role:
                        missing.append("role")
                    if not tabbable:
                        missing.append("tabIndex")
                    if not has_key:
                        missing.append("onKeyDown")
                    _add(findings, "SEM001", path, text, m.start(),
                         "<%s> missing %s" % (low_tag, ", ".join(missing)), raw[:80])

        # SEM002 — anchor as a button
        if low_tag == "a":
            href = _attr_value(attrs, "href")
            if href is None or href.strip() in ("#", "", "javascript:void(0)",
                                                "javascript:;"):
                if re.search(r"onClick\s*=", attrs) or href in ("#",):
                    _add(findings, "SEM002", path, text, m.start(),
                         "href=%r" % href, raw[:80])

        # SEM005 — button with no type inside a form.
        #
        # Exception: inside <form method="dialog"> an untyped button is CORRECT.
        # It closes the dialog and returns its `value` as dialog.returnValue,
        # which is the whole point of the native pattern. Adding type="button"
        # there breaks it, so flagging it would push people away from the
        # platform behaviour this skill tells them to prefer.
        if low_tag == "button" and in_form and _attr_value(attrs, "type") is None:
            enclosing = text.rfind("<form", 0, m.start())
            closing = text.rfind("</form", 0, m.start())
            in_dialog_form = False
            if enclosing != -1 and enclosing > closing:
                head = text[enclosing:text.find(">", enclosing) + 1]
                in_dialog_form = bool(
                    re.search(r'method\s*=\s*["\']?dialog', head, re.IGNORECASE))
            if not in_dialog_form:
                _add(findings, "SEM005", path, text, m.start(), "", raw[:80])

        # SEM003 — heading levels
        hm = re.match(r"^h([1-6])$", low_tag)
        if hm:
            heading_levels.append((int(hm.group(1)), m.start()))

        # A11Y001 — img alt
        if low_tag == "img":
            if _attr_value(attrs, "alt") is None and not _has_attr(attrs, "alt"):
                _add(findings, "A11Y001", path, text, m.start(), "", raw[:80])
            # ROBUST001 — dimensions
            has_dims = (_attr_value(attrs, "width") is not None
                        and _attr_value(attrs, "height") is not None)
            if not has_dims and "aspect" not in attrs and "aspect" not in raw:
                _add(findings, "ROBUST001", path, text, m.start(), "", raw[:80])

        # A11Y006 — aria-hidden on something focusable
        if _attr_value(attrs, "aria-hidden") in ("true", "{true}"):
            focusable = bool(re.match(r"^(?:%s)$" % INTERACTIVE_TAGS, low_tag))
            ti = _attr_value(attrs, "tabIndex") or _attr_value(attrs, "tabindex")
            if focusable and ti not in ("-1", "{-1}"):
                _add(findings, "A11Y006", path, text, m.start(),
                     "<%s aria-hidden> is still tabbable" % low_tag, raw[:80])
            elif ti is not None and str(ti).strip().lstrip("{").rstrip("}") == "0":
                _add(findings, "A11Y006", path, text, m.start(),
                     "tabIndex 0 with aria-hidden", raw[:80])

        # A11Y007 — aria spelling
        for am in re.finditer(r"(?<![\w-])aria-([a-zA-Z]+)", attrs):
            if am.group(1).lower() not in VALID_ARIA:
                _add(findings, "A11Y007", path, text, m.start(),
                     "aria-%s" % am.group(1), raw[:80])

        # A11Y003 / A11Y004 — inputs and labels
        if low_tag in ("input", "textarea", "select"):
            itype = (_attr_value(attrs, "type") or "text").strip().lower()
            if itype not in ("hidden", "submit", "button", "reset", "image"):
                labelled = (_attr_value(attrs, "aria-label") is not None
                            or _attr_value(attrs, "aria-labelledby") is not None
                            or _attr_value(attrs, "id") is not None
                            or _attr_value(attrs, "title") is not None)
                has_placeholder = _attr_value(attrs, "placeholder") is not None
                if has_placeholder and not (
                        _attr_value(attrs, "aria-label") is not None
                        or _attr_value(attrs, "aria-labelledby") is not None
                        or _label_for_exists(text, _attr_value(attrs, "id"))):
                    _add(findings, "A11Y003", path, text, m.start(),
                         "placeholder=%r" % (_attr_value(attrs, "placeholder") or "")[:30],
                         raw[:80])
                elif not labelled:
                    _add(findings, "A11Y004", path, text, m.start(), "", raw[:80])

        # FOCUS002 — positive tabindex
        ti = _attr_value(attrs, "tabIndex") or _attr_value(attrs, "tabindex")
        if ti is not None:
            val = str(ti).strip().lstrip("{").rstrip("}").strip("\"'")
            if re.match(r"^[1-9]\d*$", val):
                _add(findings, "FOCUS002", path, text, m.start(),
                     "tabindex=%s" % val, raw[:80])

        # FOCUS004 — key handler with no key check
        if re.search(r"onKey(?:Down|Up|Press)\s*=", attrs):
            window = text[m.start():m.start() + 400]
            if not re.search(r"\.(?:key|code|which)\b|\bkey\s*===|KeyboardEvent", window):
                _add(findings, "FOCUS004", path, text, m.start(), "", raw[:80])

        # ROBUST003 — viewport
        if low_tag == "meta" and (_attr_value(attrs, "name") or "").lower() == "viewport":
            content = _attr_value(attrs, "content") or ""
            if VIEWPORT_BLOCK.search(content):
                _add(findings, "ROBUST003", path, text, m.start(), content[:50], raw[:80])

        # CONTENT003 — emoji as icon
        for ch in attrs:
            if 0x1F300 <= ord(ch) <= 0x1FAFF:
                _add(findings, "CONTENT003", path, text, m.start(),
                     "U+%04X in an attribute" % ord(ch), raw[:80])
                break

    # A11Y002 — icon-only controls with no name
    for m in re.finditer(
            r"<(button|a)\b((?:[^<>]|\{[^{}]*\})*?)>(.*?)</\1>", text, re.DOTALL):
        attrs, inner = m.group(2) or "", m.group(3) or ""
        text_content = re.sub(r"<[^>]*>", "", inner)
        text_content = re.sub(r"\{[^{}]*\}", "", text_content).strip()
        named = (_attr_value(attrs, "aria-label") is not None
                 or _attr_value(attrs, "aria-labelledby") is not None
                 or _attr_value(attrs, "title") is not None
                 or "sr-only" in inner or "visually-hidden" in inner
                 or "visuallyHidden" in inner or "srOnly" in inner)
        if not text_content and not named and ICONISH.search(inner or ""):
            _add(findings, "A11Y002", path, text, m.start(),
                 "<%s> contains only an icon" % m.group(1), m.group(0)[:90])

    # A11Y005 / CONTENT002 — link and button copy
    for m in VAGUE_LINKS.finditer(text):
        start = text.rfind("<a", 0, m.start())
        if start != -1 and m.start() - start < 300:
            _add(findings, "A11Y005", path, text, m.start(), "", m.group(0))
    for m in VAGUE_BUTTONS.finditer(text):
        start = text.rfind("<button", 0, m.start())
        if start != -1 and m.start() - start < 300:
            _add(findings, "CONTENT002", path, text, m.start(), "", m.group(0))

    # SEM003 — skipped heading levels
    prev = None
    for level, offset in heading_levels:
        if prev is not None and level > prev + 1:
            _add(findings, "SEM003", path, text, offset,
                 "h%d follows h%d" % (level, prev))
        prev = level

    # SEM004 — faked lists
    for m in re.finditer(
            r"\.map\(\s*\(?[\w{},\s]*\)?\s*=>\s*\(?\s*<div", text):
        window = text[max(0, m.start() - 300):m.start()]
        if not re.search(r"<(?:ul|ol|tbody|table|dl|nav)\b", window):
            _add(findings, "SEM004", path, text, m.start(), "", m.group(0)[:60])

    # STATE004 — conditional render with no empty branch.
    # Matches `{xs.length > 0 && <List/>}` and `{xs && <List/>}`, but not the
    # ternary form, which has an else branch by construction.
    for m in re.finditer(
            r"\{\s*(!?\w+(?:\.\w+)*)"
            r"(?:\s*\.length\s*(?:>\s*0|!==\s*0|>=\s*1))?"
            r"\s*&&\s*(?:\(\s*)?<", text):
        window = text[m.start():m.start() + 700]
        if not re.search(r"Empty|empty|NoResults|noResults|placeholder|Skeleton",
                         window):
            _add(findings, "STATE004", path, text, m.start(),
                 "%s renders nothing when empty" % m.group(1), m.group(0)[:60])

    # STATE003 — loading with no announcement
    for m in re.finditer(r"\b(?:isLoading|loading|isPending|isFetching)\b", text):
        pass
    if re.search(r"\b(?:isLoading|isPending|isFetching)\b", text):
        if not re.search(r"aria-busy|role\s*=\s*[\"']status[\"']|aria-live", text):
            m = re.search(r"\b(?:isLoading|isPending|isFetching)\b", text)
            _add(findings, "STATE003", path, text, m.start(), "", m.group(0))


def _label_for_exists(text, input_id):
    if not input_id:
        return False
    clean = str(input_id).strip().lstrip("{").rstrip("}").strip("\"'")
    if not clean:
        return False
    # An htmlFor bound to the same expression counts, including `htmlFor={id}`.
    return bool(re.search(r"(?:htmlFor|for)\s*=\s*[\"'{]?%s" % re.escape(clean), text))


# --------------------------------------------------------------------------
# Style checks
# --------------------------------------------------------------------------

def check_styles(text, path, findings):
    # FOCUS001 — outline removed
    for m in re.finditer(r"outline\s*:\s*(?:none|0)\b", text, re.IGNORECASE):
        if not re.search(r":focus-visible", text):
            _add(findings, "FOCUS001", path, text, m.start(),
                 "no :focus-visible style in this file", m.group(0))
    for m in re.finditer(r"\bfocus:outline-none\b|\boutline-none\b", text):
        window = text[max(0, m.start() - 200):m.start() + 200]
        if not re.search(r"focus-visible:|focus:ring|focus-visible:ring", window):
            _add(findings, "FOCUS001", path, text, m.start(),
                 "outline-none with no focus-visible ring nearby", m.group(0))

    # FOCUS003 — :focus without :focus-visible
    if re.search(r":focus(?![-\w])", text) and ":focus-visible" not in text:
        m = re.search(r":focus(?![-\w])", text)
        _add(findings, "FOCUS003", path, text, m.start(), "", m.group(0))

    # FOCUS005 — overflow clipping a ring
    for m in re.finditer(r"overflow(?:-[xy])?\s*:\s*(?:hidden|auto|scroll)\b", text):
        if re.search(r"outline-offset|focus-visible", text):
            _add(findings, "FOCUS005", path, text, m.start(), "", m.group(0))
            break

    # SEL001 — blanket user-select: none
    for m in re.finditer(r"user-select\s*:\s*none", text, re.IGNORECASE):
        # Find the selector this declaration belongs to.
        block_start = text.rfind("{", 0, m.start())
        sel = text[max(0, text.rfind("}", 0, block_start) + 1):block_start].strip()
        broad = bool(re.match(r"^[\s,]*(?:\*|html|body|:root|\.app|#root|#app|"
                              r"\.container|\.content|\.page|main|article|section)"
                              r"[\s,{]*$", sel, re.IGNORECASE)) or sel in ("", "*")
        if broad:
            _add(findings, "SEL001", path, text, m.start(),
                 "selector %r" % (sel[:40] or "(none)"), m.group(0))
    for m in re.finditer(r"\bselect-none\b", text):
        window = text[max(0, m.start() - 120):m.start() + 40]
        if re.search(r"<(?:body|main|div className=\"(?:app|container|content|page)"
                     r"|section|article)\b", window):
            _add(findings, "SEL001", path, text, m.start(),
                 "select-none on a content container", m.group(0))

    # SEL002 — pointer-events: none
    for m in re.finditer(r"pointer-events\s*:\s*none", text, re.IGNORECASE):
        block_start = text.rfind("{", 0, m.start())
        sel = text[max(0, text.rfind("}", 0, block_start) + 1):block_start].strip()
        if re.match(r"^[\s,]*(?:\*|html|body|:root|main|\.container|\.content)[\s,{]*$",
                    sel, re.IGNORECASE):
            _add(findings, "SEL002", path, text, m.start(), "selector %r" % sel[:40],
                 m.group(0))

    # SEL003 — truncation with no escape
    for pat in (r"text-overflow\s*:\s*ellipsis", r"\btruncate\b",
                r"-webkit-line-clamp", r"\bline-clamp-\d\b"):
        for m in re.finditer(pat, text):
            window = text[max(0, m.start() - 400):m.start() + 400]
            if not re.search(r"\btitle\s*=|aria-label|Tooltip|tooltip|data-tooltip",
                             window):
                _add(findings, "SEL003", path, text, m.start(), "", m.group(0))
            break

    # STATE001 — disabled by opacity alone.
    # The CSS form requires a real declaration block, so that the Tailwind
    # `disabled:opacity-50` variant (handled separately below) is not matched
    # twice — double-reporting the same line as two rules trains people to
    # ignore both.
    for m in re.finditer(r"(?::disabled|\[disabled\])[^{}\n]{0,40}\{([^{}]{0,200})\}",
                         text):
        body = m.group(1)
        if "opacity" in body and not re.search(r"color|background|border|cursor", body):
            _add(findings, "STATE001", path, text, m.start(), "", m.group(0)[:60])
    for m in re.finditer(r"\bdisabled:opacity-\d+\b", text):
        # A className string is often wrapped over many lines, so the companion
        # disabled: variants can be far from the opacity one. Search the whole
        # file: what matters is whether the component styles disabled with more
        # than opacity anywhere, not how close the tokens sit.
        if not re.search(r"disabled:(?:bg|text|border|cursor|ring|shadow)", text):
            _add(findings, "STATE001", path, text, m.start(), "", m.group(0))

    # STATE002 — interactive with no hover/focus in the file
    if re.search(r"<button\b|\brole=[\"']button[\"']", text):
        if not re.search(r":hover|hover:|onMouseEnter|data-hover", text):
            m = re.search(r"<button\b", text)
            if m:
                _add(findings, "STATE002", path, text, m.start(),
                     "no hover style found in this file", "<button")

    # MOTION001 — reduced motion guard
    has_motion = bool(re.search(
        r"@keyframes|animation\s*:|animation-name|transition\s*:|transition-property"
        r"|\btransition-(?:all|colors|opacity|transform)\b|\banimate-(?!none)\w+",
        text))
    if has_motion and "prefers-reduced-motion" not in text:
        # A component file legitimately relies on a global guard, so only flag
        # stylesheets and files that define their own keyframes.
        if path.endswith((".css", ".scss")) or "@keyframes" in text:
            m = re.search(r"@keyframes|animation\s*:|transition\s*:", text)
            _add(findings, "MOTION001", path, text, m.start(), "", m.group(0))

    # MOTION002 — duration over 300ms
    for m in DURATION.finditer(text):
        val, unit = float(m.group(1)), m.group(2)
        ms = val * 1000 if unit == "s" else val
        if ms > 300:
            _add(findings, "MOTION002", path, text, m.start(),
                 "%gms" % ms, m.group(0)[:50])
    for m in TW_DURATION.finditer(text):
        ms = int(m.group(1) or m.group(2))
        if ms > 300:
            _add(findings, "MOTION002", path, text, m.start(), "%dms" % ms, m.group(0))

    # MOTION003 — animating layout
    for m in LAYOUT_ANIM.finditer(text):
        _add(findings, "MOTION003", path, text, m.start(), "", m.group(0)[:60])

    # MOTION004 — infinite
    for m in re.finditer(r"\binfinite\b|animation-iteration-count\s*:\s*infinite",
                         text):
        _add(findings, "MOTION004", path, text, m.start(), "", m.group(0))
        break

    # TOKEN001 — hard-coded colour
    shown = 0
    for m in HARDCODED_COLOR.finditer(text):
        seg = text[max(0, m.start() - 40):m.start() + 40]
        if COLOR_EXEMPT.search(m.group(0)) or COLOR_EXEMPT.search(seg):
            continue
        # Inside a token file or a :root block, literals are the point.
        block_start = text.rfind("{", 0, m.start())
        sel = text[max(0, text.rfind("}", 0, block_start) + 1):block_start]
        if ":root" in sel or "@theme" in sel or "tokens" in os.path.basename(path):
            continue
        if shown >= MAX_HARDCODED_SHOWN:
            break
        _add(findings, "TOKEN001", path, text, m.start(), m.group(0), seg.strip()[:60])
        shown += 1
    for m in TAILWIND_ARBITRARY_COLOR.finditer(text):
        _add(findings, "TOKEN001", path, text, m.start(), m.group(0), m.group(0))
    seen_palette = 0
    for m in TAILWIND_PALETTE.finditer(text):
        if seen_palette >= 6:
            break
        _add(findings, "TOKEN001", path, text, m.start(),
             "%s bypasses the semantic tokens" % m.group(0), m.group(0))
        seen_palette += 1

    # TOKEN002 — off-scale spacing
    for m in SPACING_PROPS.finditer(text):
        val = abs(int(m.group(1)))
        if val not in SPACING_OK:
            _add(findings, "TOKEN002", path, text, m.start(),
                 "%dpx is not on the 4px scale" % val, m.group(0))

    # TOKEN003 — arbitrary z-index
    for m in ZINDEX.finditer(text):
        val = int(m.group(1) or m.group(2))
        if val not in Z_ALLOWED:
            _add(findings, "TOKEN003", path, text, m.start(),
                 "z-index %d is not one of the six layers" % val, m.group(0))

    # TOKEN004 — font size
    for m in FONT_SIZE_PX.finditer(text):
        val = float(m.group(1))
        if val < 12:
            _add(findings, "TOKEN004", path, text, m.start(),
                 "%gpx is below the 12px floor" % val, m.group(0))
    for m in TEXT_ARBITRARY.finditer(text):
        val = float(m.group(1))
        if val < 12:
            _add(findings, "TOKEN004", path, text, m.start(),
                 "%gpx is below the 12px floor" % val, m.group(0))

    # ROBUST002 — fixed height on text
    for m in FIXED_TEXT_HEIGHT.finditer(text):
        window = text[max(0, m.start() - 200):m.start() + 200]
        if re.search(r"font-size|line-height|\btext\b|label|title", window,
                     re.IGNORECASE):
            _add(findings, "ROBUST002", path, text, m.start(), m.group(0), m.group(0))
    for m in TW_FIXED_HEIGHT.finditer(text):
        window = text[max(0, m.start() - 120):m.start() + 120]
        if re.search(r"\btext-|\bfont-|leading-", window):
            _add(findings, "ROBUST002", path, text, m.start(), m.group(0), m.group(0))

    # ROBUST004 — flex truncation trap
    if re.search(r"\btruncate\b|text-overflow\s*:\s*ellipsis", text):
        if re.search(r"\bflex\b|display\s*:\s*flex", text) and \
           not re.search(r"min-w-0|min-width\s*:\s*0", text):
            m = re.search(r"\btruncate\b|text-overflow", text)
            _add(findings, "ROBUST004", path, text, m.start(),
                 "truncation inside a flex container with no min-width:0", m.group(0))

    # ROBUST005 — placeholder content
    for m in LOREM.finditer(text):
        _add(findings, "ROBUST005", path, text, m.start(), m.group(0), m.group(0))

    # ROBUST006 — locale
    for m in LOCALE_HARDCODED.finditer(text):
        _add(findings, "ROBUST006", path, text, m.start(), m.group(0)[:40], m.group(0))

    # CONTENT001 — error copy
    for m in BAD_ERROR_COPY.finditer(text):
        _add(findings, "CONTENT001", path, text, m.start(), "", m.group(0)[:60])


def audit_text(text, path):
    findings = []
    check_markup(text, path, findings)
    check_styles(text, path, findings)
    seen = set()
    out = []
    for f in sorted(findings, key=lambda f: f.key()):
        k = (f.rule, f.path, f.line)
        if k in seen:
            continue
        seen.add(k)
        out.append(f)
    return out


# --------------------------------------------------------------------------
# Walking
# --------------------------------------------------------------------------

def collect(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
                for name in sorted(files):
                    if name.endswith(EXTENSIONS):
                        out.append(os.path.join(root, name))
        elif os.path.isfile(p):
            out.append(p)
        else:
            raise FileNotFoundError("not found: %s" % p)
    return out


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------

def _wrap(text, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= width:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def do_explain(rule_id):
    key = rule_id.strip().upper()
    if key not in RULES:
        sys.stderr.write("unknown rule %r. --list-rules for all %d.\n"
                         % (rule_id, len(RULES)))
        return 2
    sev, msg, why = RULES[key]
    print("%s  [%s]" % (key, sev))
    print("  %s" % msg)
    print()
    for line in _wrap(why, 76):
        print("  %s" % line)
    return 0


def do_list_rules():
    print("%d rules" % len(RULES))
    groups = {}
    for key in RULE_ORDER:
        groups.setdefault(re.match(r"^[A-Z]+", key).group(0), []).append(key)
    for group in sorted(groups):
        print("\n%s" % group)
        for key in groups[group]:
            sev, msg, _ = RULES[key]
            print("  %-11s %-5s %s" % (key, sev, msg))
    return 0


# --------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------

GOOD_FIXTURE = """\
import { useId, useState } from 'react'

export function SearchField({ label, value, onChange, onClear }) {
  const id = useId()
  return (
    <div className="flex min-w-0 items-center gap-2">
      <label htmlFor={id} className="text-body text-text">{label}</label>
      <input
        id={id}
        type="search"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="h-9 min-w-0 flex-1 rounded-sm border border-border bg-surface
                   px-3 text-body text-text
                   focus-visible:outline focus-visible:outline-2
                   focus-visible:outline-offset-2 focus-visible:outline-focus-ring"
      />
      <button
        type="button"
        onClick={onClear}
        aria-label="Clear search"
        className="grid h-9 w-9 place-items-center rounded-sm text-text-muted
                   transition-colors duration-fast select-none
                   hover:bg-surface-sunken hover:text-text
                   focus-visible:outline focus-visible:outline-2
                   focus-visible:outline-offset-2 focus-visible:outline-focus-ring
                   disabled:cursor-not-allowed disabled:bg-surface-sunken
                   disabled:text-text-subtle"
      >
        <svg width="16" height="16" aria-hidden="true" focusable="false">
          <use href="#icon-x" />
        </svg>
      </button>
    </div>
  )
}
"""

BAD_FIXTURE = """\
export function Broken({ items, onPick }) {
  return (
    <div className="app select-none" style={{ height: '42px' }}>
      <h1>Title</h1>
      <h3>Subtitle set with a heading level</h3>
      <div onClick={onPick} style={{ background: '#3b82f6', padding: '15px' }}>
        Pick one
      </div>
      <a href="#" onClick={onPick}>click here</a>
      <img src="/logo.png" />
      <input placeholder="Email address" />
      <button style={{ outline: 'none', zIndex: 9999 }} tabIndex="3">
        <svg width="12" height="12" />
      </button>
      <button>Submit</button>
      <span className="truncate">{items[0] && items[0].veryLongName}</span>
      <p style={{ fontSize: '10px', transition: 'width 500ms', animation: 'spin 2s infinite' }}>
        Lorem ipsum dolor sit amet
      </p>
      {items.length > 0 && <ul>{items.map((i) => <div key={i.id}>{i.name}</div>)}</ul>}
      <span>Something went wrong</span>
    </div>
  )
}
"""


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------

def _fired(text, path="test.tsx"):
    return set(f.rule for f in audit_text(text, path))


def self_test():
    passed = failed = 0

    def check(name, cond, detail=""):
        nonlocal passed, failed
        if cond:
            passed += 1
        else:
            failed += 1
            print("FAIL  %s%s" % (name, ": " + detail if detail else ""))

    def fires(name, rule, text, path="test.tsx"):
        got = _fired(text, path)
        check(name, rule in got, "fired %s" % sorted(got))

    def quiet(name, rule, text, path="test.tsx"):
        got = _fired(text, path)
        check(name, rule not in got, "wrongly fired %s" % rule)

    # --- semantics ------------------------------------------------------
    fires("div with onClick", "SEM001", '<div onClick={go}>Pick</div>')
    quiet("button with onClick is fine", "SEM001", '<button type="button" onClick={go}>Go</button>')
    quiet("div with full a11y kit passes", "SEM001",
          '<div role="button" tabIndex={0} onClick={go} onKeyDown={k}>Go</div>')
    quiet("capitalized component is not flagged", "SEM001",
          '<Card onClick={go}>Pick</Card>')
    fires("anchor as button", "SEM002", '<a href="#" onClick={go}>Go</a>')
    quiet("real link is fine", "SEM002", '<a href="/pricing">Pricing page</a>')
    fires("skipped heading", "SEM003", '<h1>A</h1><h3>B</h3>')
    quiet("sequential headings fine", "SEM003", '<h1>A</h1><h2>B</h2><h3>C</h3>')
    fires("faked list", "SEM004", '<div>{items.map((i) => <div key={i}>{i}</div>)}</div>')
    quiet("real list is fine", "SEM004",
          '<ul>{items.map((i) => <li key={i}>{i}</li>)}</ul>')
    fires("button in form without type", "SEM005",
          '<form><button>Add row</button></form>')
    quiet("typed button in form is fine", "SEM005",
          '<form><button type="button">Add row</button></form>')
    # Inside <form method="dialog"> an untyped button is the correct native
    # pattern: it closes the dialog and returns its value.
    quiet("untyped button in a dialog form is correct", "SEM005",
          '<dialog><form method="dialog"><button value="cancel">Cancel</button>'
          '</form></dialog>')
    fires("untyped button in a normal form still fires", "SEM005",
          '<dialog><form method="post"><button value="x">Go</button></form></dialog>')

    # --- names ----------------------------------------------------------
    fires("img without alt", "A11Y001", '<img src="/a.png" width="10" height="10" />')
    quiet("img with empty alt is fine", "A11Y001",
          '<img src="/a.png" alt="" width="10" height="10" />')
    fires("icon-only button", "A11Y002", '<button type="button"><svg /></button>')
    quiet("aria-label satisfies it", "A11Y002",
          '<button type="button" aria-label="Close"><svg /></button>')
    quiet("sr-only text satisfies it", "A11Y002",
          '<button type="button"><svg /><span class="sr-only">Close</span></button>')
    quiet("text button is fine", "A11Y002", '<button type="button">Save changes</button>')
    fires("placeholder as label", "A11Y003", '<input placeholder="Email" />')
    quiet("label htmlFor satisfies it", "A11Y003",
          '<label htmlFor="e">Email</label><input id="e" placeholder="you@co" />')
    quiet("aria-label satisfies it", "A11Y003",
          '<input aria-label="Email" placeholder="you@co" />')
    fires("unlabelled input", "A11Y004", '<input type="text" />')
    quiet("hidden input needs no label", "A11Y004", '<input type="hidden" name="t" />')
    fires("click here link", "A11Y005", '<a href="/x">click here</a>')
    quiet("descriptive link", "A11Y005", '<a href="/x">Read the pricing page</a>')
    fires("aria-hidden on a button", "A11Y006", '<button aria-hidden="true">X</button>')
    quiet("aria-hidden on an svg is correct", "A11Y006", '<svg aria-hidden="true" />')
    fires("misspelled aria", "A11Y007", '<div aria-labeledby="x" />')
    quiet("correct aria passes", "A11Y007", '<div aria-labelledby="x" />')
    quiet("aria-describedby passes", "A11Y007", '<input aria-describedby="err" id="a" />')

    # --- focus ----------------------------------------------------------
    fires("outline none", "FOCUS001", 'button { outline: none; }', "a.css")
    quiet("outline none with focus-visible", "FOCUS001",
          'button { outline: none; } button:focus-visible { outline: 2px solid; }', "a.css")
    fires("tailwind outline-none alone", "FOCUS001",
          '<button className="outline-none">x</button>')
    quiet("outline-none with focus ring", "FOCUS001",
          '<button className="outline-none focus-visible:ring-2">x</button>')
    fires("positive tabindex", "FOCUS002", '<div tabIndex="3" />')
    quiet("tabindex 0 is fine", "FOCUS002", '<div tabIndex={0} role="button" onKeyDown={k} onClick={c} />')
    quiet("tabindex -1 is fine", "FOCUS002", '<div tabIndex={-1} />')
    fires("focus without focus-visible", "FOCUS003", 'a:focus { color: red; }', "a.css")
    fires("key handler with no key check", "FOCUS004",
          '<div onKeyDown={() => doThing()} />')
    quiet("key handler checking the key", "FOCUS004",
          '<div onKeyDown={(e) => { if (e.key === "Enter") go() }} />')
    fires("overflow clipping the ring", "FOCUS005",
          '.card { overflow: hidden; } .card :focus-visible { outline-offset: 2px; }',
          "a.css")

    # --- selection ------------------------------------------------------
    fires("blanket user-select none", "SEL001", 'body { user-select: none; }', "a.css")
    fires("star selector user-select none", "SEL001", '* { user-select: none; }', "a.css")
    quiet("scoped user-select none is correct", "SEL001",
          '.button, .tab { user-select: none; }', "a.css")
    fires("pointer-events none on body", "SEL002", 'body { pointer-events: none; }', "a.css")
    fires("truncate with no title", "SEL003", '<span className="truncate">{n}</span>')
    quiet("truncate with title", "SEL003",
          '<span className="truncate" title={n}>{n}</span>')

    # --- state ----------------------------------------------------------
    fires("disabled by opacity alone", "STATE001",
          '<button className="disabled:opacity-50">x</button>')
    quiet("disabled with colour tokens", "STATE001",
          '<button className="disabled:opacity-50 disabled:bg-surface-sunken '
          'disabled:text-text-subtle">x</button>')
    fires("button with no hover", "STATE002", '<button type="button">Save</button>')
    quiet("button with hover", "STATE002",
          '<button type="button" className="hover:bg-surface-sunken">Save</button>')
    fires("loading with no announcement", "STATE003",
          'const { isLoading } = useQuery(); return isLoading ? <Spinner/> : <List/>')
    quiet("loading with aria-busy", "STATE003",
          'const { isLoading } = useQuery(); return <div aria-busy={isLoading}><List/></div>')
    fires("no empty branch", "STATE004", '{items.length > 0 && <List items={items} />}')
    quiet("ternary with an empty state", "STATE004",
          '{items.length > 0 ? <List items={items} /> : <EmptyState />}')

    # --- motion ---------------------------------------------------------
    fires("keyframes with no guard", "MOTION001",
          '@keyframes spin { to { transform: rotate(360deg) } }', "a.css")
    quiet("keyframes with a guard", "MOTION001",
          '@keyframes spin { to { transform: rotate(360deg) } }\n'
          '@media (prefers-reduced-motion: reduce) { * { animation: none } }', "a.css")
    fires("long transition", "MOTION002", '.a { transition: opacity 500ms; }', "a.css")
    fires("long tailwind duration", "MOTION002", '<div className="duration-700" />')
    quiet("short transition", "MOTION002", '.a { transition: opacity 180ms; }', "a.css")
    fires("animating width", "MOTION003", '.a { transition: width 200ms; }', "a.css")
    quiet("animating transform", "MOTION003", '.a { transition: transform 200ms; }', "a.css")
    fires("infinite animation", "MOTION004", '.a { animation: spin 1s infinite; }', "a.css")

    # --- tokens ---------------------------------------------------------
    fires("hard-coded hex", "TOKEN001", '.a { color: #3b82f6; }', "a.css")
    fires("tailwind arbitrary colour", "TOKEN001", '<div className="bg-[#3b82f6]" />')
    fires("tailwind palette class", "TOKEN001", '<div className="text-gray-600" />')
    quiet("semantic token class", "TOKEN001", '<div className="text-text-muted" />')
    quiet("css variable", "TOKEN001", '.a { color: var(--color-text); }', "a.css")
    quiet("transparent is fine", "TOKEN001", '.a { background: transparent; }', "a.css")
    quiet("root block literals are the point", "TOKEN001",
          ':root { --color-text: #24272c; }', "a.css")
    fires("off-scale spacing", "TOKEN002", '.a { padding: 15px; }', "a.css")
    quiet("on-scale spacing", "TOKEN002", '.a { padding: 16px; }', "a.css")
    quiet("1px hairline is fine", "TOKEN002", '.a { margin-top: 1px; }', "a.css")
    fires("arbitrary z-index", "TOKEN003", '.a { z-index: 9999; }', "a.css")
    quiet("layer z-index", "TOKEN003", '.a { z-index: 1100; }', "a.css")
    fires("tiny font size", "TOKEN004", '.a { font-size: 10px; }', "a.css")
    quiet("12px is the floor", "TOKEN004", '.a { font-size: 12px; }', "a.css")

    # --- robustness -----------------------------------------------------
    fires("img without dimensions", "ROBUST001", '<img src="/a.png" alt="A logo" />')
    quiet("img with dimensions", "ROBUST001",
          '<img src="/a.png" alt="A logo" width="120" height="40" />')
    fires("fixed height on text", "ROBUST002",
          '.label { height: 42px; font-size: 14px; }', "a.css")
    quiet("min-height is fine", "ROBUST002",
          '.label { min-height: 42px; font-size: 14px; }', "a.css")
    fires("viewport blocks zoom", "ROBUST003",
          '<meta name="viewport" content="width=device-width, user-scalable=no" />',
          "a.html")
    quiet("normal viewport", "ROBUST003",
          '<meta name="viewport" content="width=device-width, initial-scale=1" />',
          "a.html")
    fires("flex truncation trap", "ROBUST004",
          '<div className="flex"><span className="truncate" title={n}>{n}</span></div>')
    quiet("min-w-0 present", "ROBUST004",
          '<div className="flex"><span className="min-w-0 truncate" title={n}>{n}</span></div>')
    fires("lorem ipsum", "ROBUST005", '<p>Lorem ipsum dolor sit amet</p>')
    fires("hardcoded locale", "ROBUST006", 'd.toLocaleDateString("en-US")')

    # --- content --------------------------------------------------------
    fires("bad error copy", "CONTENT001", 'setError("Something went wrong")')
    quiet("useful error copy", "CONTENT001",
          'setError("That address is missing an @. Check it and try again.")')
    fires("vague button label", "CONTENT002", '<button type="button">Submit</button>')
    quiet("specific button label", "CONTENT002",
          '<button type="button">Send request</button>')
    fires("emoji as icon", "CONTENT003", '<button type="button" title="\U0001F680 Go" />')

    # --- fixtures -------------------------------------------------------
    good = audit_text(GOOD_FIXTURE, "Good.tsx")
    check("good fixture has zero findings", not good,
          "; ".join("%s:%d %s" % (f.rule, f.line, f.message[:40]) for f in good))
    bad = audit_text(BAD_FIXTURE, "Bad.tsx")
    bad_rules = set(f.rule for f in bad)
    check("bad fixture trips at least 15 rules", len(bad_rules) >= 15,
          "%d: %s" % (len(bad_rules), sorted(bad_rules)))
    check("bad fixture has ERRORs",
          any(RULES[r][0] == SEV_ERROR for r in bad_rules), sorted(bad_rules))

    # --- housekeeping ---------------------------------------------------
    check("every rule has a real explanation",
          all(len(RULES[r][2]) > 80 for r in RULES),
          str([r for r in RULES if len(RULES[r][2]) <= 80]))
    check("every rule id matches the naming convention",
          all(re.match(r"^[A-Z0-9]+\d{3}$", r) for r in RULES),
          str([r for r in RULES if not re.match(r"^[A-Z0-9]+\d{3}$", r)]))
    check("explain works for a known rule", do_explain("SEM001") == 0)
    check("explain rejects an unknown rule", do_explain("NOPE999") == 2)
    check("empty input does not crash", audit_text("", "x.tsx") == [])
    check("binary-ish garbage does not crash",
          audit_text("\x00\xff<<<>>>{{{", "x.tsx") is not None)
    check("a very long line does not hang",
          audit_text("<div>" + "a" * 50000 + "</div>", "x.tsx") is not None)

    total = passed + failed
    print("\n%d cases, %d passed, %d failed" % (total, passed, failed))
    print("RESULT: %s" % ("PASS" if failed == 0 else "FAIL"))
    return 0 if failed == 0 else 1


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main(argv=None):
    p = argparse.ArgumentParser(
        prog="audit_ui.py",
        description="Mechanical a11y and convention audit for UI source (ui-designer Gate 4).")
    p.add_argument("paths", nargs="*")
    p.add_argument("--explain", metavar="RULE_ID")
    p.add_argument("--list-rules", action="store_true")
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--warn-ok", action="store_true",
                   help="exit 0 when only WARN findings are present")
    p.add_argument("--rule", action="append",
                   help="only report these rules (repeatable)")
    p.add_argument("--write-fixtures", metavar="DIR")
    args = p.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.list_rules:
        return do_list_rules()
    if args.explain:
        return do_explain(args.explain)
    if args.write_fixtures:
        d = args.write_fixtures
        if not os.path.isdir(d):
            os.makedirs(d)
        for name, content in (("good-component.tsx", GOOD_FIXTURE),
                              ("bad-component.tsx", BAD_FIXTURE)):
            with io.open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(content)
            print("wrote %s" % os.path.join(d, name))
        return 0
    if not args.paths:
        p.print_usage(sys.stderr)
        sys.stderr.write("\nnothing to audit. Pass a file or a directory.\n")
        return 2

    unknown = sorted(set(r.upper() for r in (args.rule or [])) - set(RULES))
    if unknown:
        sys.stderr.write("unknown rule id(s): %s (see --list-rules)\n" % ", ".join(unknown))
        return 2
    try:
        files = collect(args.paths)
    except FileNotFoundError as exc:
        sys.stderr.write("%s\n" % exc)
        return 2
    if not files:
        sys.stderr.write("no auditable files found (looked for %s)\n"
                         % ", ".join(EXTENSIONS))
        return 2

    only = set(r.upper() for r in (args.rule or []))
    total_err = total_warn = 0
    for path in files:
        try:
            with io.open(path, "r", encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except (IOError, OSError) as exc:
            sys.stderr.write("cannot read %s: %s\n" % (path, exc))
            return 2
        findings = audit_text(text, path)
        if only:
            findings = [f for f in findings if f.rule in only]
        if not findings:
            continue
        print(path)
        for f in findings:
            print("  %-5s %-11s %d  %s" % (f.severity, f.rule, f.line, f.message))
            if f.excerpt:
                print("        %s" % f.excerpt)
            if f.severity == SEV_ERROR:
                total_err += 1
            else:
                total_warn += 1
        print()

    print("%d file(s) audited: %d ERROR, %d WARN"
          % (len(files), total_err, total_warn))
    if total_err or total_warn:
        print("--explain <RULE_ID> for the rationale and the fix.")
    if total_err:
        return 1
    if total_warn and not args.warn_ok:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
