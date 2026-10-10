#!/usr/bin/env python3
"""format_post.py - the one LinkedIn formatter: source draft in, exact text to insert out.

Offline, standard library only, no network. The flow it serves is in
references/linkedin/formatting.md: write, format and preview, insert, read back
and verify, the user approves, post.

Source syntax (anything else passes through as typed):
  **bold**  *italic*  ***bold-italic***   -> Unicode sans-serif bold / italic /
                                             bold-italic letters and digits
  # Heading                                -> a bold line
  - item  * item  + item                   -> "- item"
  1. item  1) item                         -> "1. item"
  two or more leading spaces (or a tab)    -> one em space (U+2003) per level,
                                              because LinkedIn strips ASCII indentation
URLs, e-mail addresses, #hashtags, @mentions, `inline code` and emoji are never
styled or changed. Runs of blank lines collapse to one, trailing spaces and tabs
are stripped, CRLF / CR / U+2028 / U+2029 become LF, the text is NFC-normalised.

Fonts are an allow-list: sans-serif bold, italic and bold-italic. Any other styled
alphabet in the source (serif bold, script, fraktur, double-struck, monospace,
circled or fullwidth letters, small caps, combining underline or strike-through)
is refused with exit 4. Accented letters have no styled form in Unicode, so they
stay plain inside a styled run and are reported.

Lengths are counted in UTF-16 code units, the unit a JavaScript character counter
uses: a styled letter or most emoji cost 2 (references/linkedin/formatting.md §3).

  python3 tools/linkedin/format_post.py ../../data/linkedin/drafts/<slug>.md --out ../../data/linkedin/drafts/<slug>.txt --preview
  python3 tools/linkedin/format_post.py ../../data/linkedin/drafts/<slug>.comment.md --surface comment --out ../../data/linkedin/drafts/<slug>.comment.txt
  python3 tools/linkedin/format_post.py ../../data/linkedin/drafts/<slug>.txt --html ../../data/linkedin/tmp/paste.html
  python3 tools/linkedin/format_post.py --verify ../../data/linkedin/drafts/<slug>.txt --readback ../../data/linkedin/tmp/readback.json

Exit codes: 0 ok (warnings go to stderr), 2 usage or unreadable input,
3 readback mismatch (do not publish), 4 refused (font, length, empty).
"""

from __future__ import annotations

import argparse
import difflib
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

# UTF-16 code units. "post" is LinkedIn's documented limit (Help a528176); the
# others are observed values (formatting.md §3). Connection notes and DMs are
# counted only; this skill never sends them.
SURFACES = {"post": 3000, "comment": 1250, "headline": 220, "about": 2600, "message": 8000}
# Characters shown before "...see more": (mobile, desktop). LinkedIn does not
# publish them; these are the independent measurements cited in formatting.md §4.
FOLDS = {"post": (140, 210), "about": (300, 300)}
FOLD_LINES = 3
# "Use sparingly": more than this is a warning here and an ERROR in lint_post.py (FMT006).
STYLE_BUDGET_RUNS = 3
STYLE_BUDGET_CHARS = 80

BOLD, ITALIC = 1, 2
STYLE_NAMES = {BOLD: "bold", ITALIC: "italic", BOLD | ITALIC: "bold-italic"}
_LETTERS = {BOLD: (0x1D5D4, 0x1D5EE), ITALIC: (0x1D608, 0x1D622), BOLD | ITALIC: (0x1D63C, 0x1D656)}
# Unicode has no sans-serif italic digits, so italic digits stay plain and
# bold-italic digits use the sans-serif bold ones.
_DIGITS = {BOLD: 0x1D7EC, BOLD | ITALIC: 0x1D7EC}
ALLOWED_STYLED = ((0x1D5D4, 0x1D66F), (0x1D7EC, 0x1D7F5))

_FULLWIDTH = ((0xFF10, 0xFF19), (0xFF21, 0xFF3A), (0xFF41, 0xFF5A))
_ENCLOSED = ((0x2460, 0x24FF), (0x1F100, 0x1F16F))
_OVERLAYS = {"\u0332": "underline", "\u0333": "double underline", "\u0335": "strike-through",
             "\u0336": "strike-through", "\u0338": "slash-through"}
_SMALL_CAPS = set("ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘʀꜱᴛᴜᴠᴡʏᴢ")
_INVISIBLE = {"\u200b": "zero-width space", "\u2060": "word joiner", "\ufeff": "byte-order mark",
              "\u00ad": "soft hyphen"}

_PROTECT = re.compile(
    r"`[^`\n]+`"
    r"|(?:https?://|www\.)[^\s<>]+"
    r"|[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
    r"|(?<![\w&#/])[#\uff03]\w+"
    r"|(?<![\w.@])@\w(?:[\w.-]*\w)?")
_HEADING = re.compile(r"#{1,6}[ \t]+(\S.*)")
_BULLET = re.compile(r"[-*+][ \t]+(\S.*)")
_NUMBERED = re.compile(r"(\d{1,3})[.)][ \t]+(\S.*)")
_PUA = 0xE000


class Result:
    def __init__(self, text: str, surface: str) -> None:
        self.text, self.surface = text, surface
        self.warnings: list[str] = []
        self.errors: list[str] = []
        self.fallback: list[str] = []
        self.stats: dict = {}


def utf16_len(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def _in(cp: int, ranges) -> bool:
    return any(lo <= cp <= hi for lo, hi in ranges)


def is_allowed_styled(ch: str) -> bool:
    return _in(ord(ch), ALLOWED_STYLED)


def style_char(ch: str, style: int) -> str:
    if not style:
        return ch
    if "A" <= ch <= "Z":
        return chr(_LETTERS[style][0] + ord(ch) - 65)
    if "a" <= ch <= "z":
        return chr(_LETTERS[style][1] + ord(ch) - 97)
    if "0" <= ch <= "9" and style in _DIGITS:
        return chr(_DIGITS[style] + ord(ch) - 48)
    return ch


def disallowed_fonts(text: str) -> list[str]:
    """One message per refused styled character kind, naming the first one found."""
    found: dict[str, str] = {}
    for i, ch in enumerate(text):
        cp, kind = ord(ch), None
        if 0x1D400 <= cp <= 0x1D7FF and not is_allowed_styled(ch):
            name = unicodedata.name(ch, "MATHEMATICAL STYLED")
            kind = re.sub(r"^MATHEMATICAL |\s+(CAPITAL|SMALL|DIGIT|NABLA|PARTIAL).*$", "", name).lower()
            kind = {"bold": "serif bold", "italic": "serif italic", "bold italic": "serif bold-italic",
                    "sans-serif": "plain sans-serif look-alike"}.get(kind, kind)
        elif 0x2100 <= cp <= 0x214F and unicodedata.name(ch, "").startswith(
                ("SCRIPT ", "BLACK-LETTER ", "DOUBLE-STRUCK ", "PLANCK CONSTANT")):
            kind = {"black-letter": "fraktur", "planck": "serif italic"}.get(
                unicodedata.name(ch).split(" ")[0].lower(), unicodedata.name(ch).split(" ")[0].lower())
        elif _in(cp, _ENCLOSED):
            kind = "circled or enclosed letters"
        elif _in(cp, _FULLWIDTH):
            kind = "fullwidth letters"
        elif ch in _OVERLAYS:
            kind = "combining " + _OVERLAYS[ch]
        elif ch in _SMALL_CAPS and text[i:i + 3] and all(c in _SMALL_CAPS for c in text[i:i + 3]):
            kind = "small caps"
        if kind and kind not in found:
            found[kind] = f"U+{cp:04X} {ch!r} at offset {i}"
    return [f"font not allowed: {kind} ({where}); only sans-serif bold, italic and "
            f"bold-italic are allowed - write **bold**, *italic* or ***bold-italic*** in plain letters"
            for kind, where in found.items()]


def _protect(line: str):
    spans: list[str] = []

    def keep(m):
        token = m.group(0)
        if token[0] != "`" and re.match(r"https?://|www\.", token):
            while token and (token[-1] in ".,;:!?'\"" or (token[-1] in ")]}" and token.count("(") < token.count(")"))):
                token = token[:-1]
        spans.append(token)
        return chr(_PUA + len(spans) - 1) + m.group(0)[len(token):]

    return _PROTECT.sub(keep, line), spans


def _closer(s: str, start: int, n: int):
    i = start
    while i < len(s):
        if s[i] != "*":
            i += 1
            continue
        j = i
        while j < len(s) and s[j] == "*":
            j += 1
        if j - i == n and i > start and not s[i - 1].isspace():
            return i
        i = j
    return None


def _emphasis(s: str, style: int, out: list, runs: list) -> None:
    i = 0
    while i < len(s):
        if s[i] != "*":
            out.append((s[i], style))
            i += 1
            continue
        j = i
        while j < len(s) and s[j] == "*":
            j += 1
        n = j - i
        opens = 1 <= n <= 3 and j < len(s) and not s[j].isspace() and (i == 0 or not s[i - 1].isalnum())
        k = _closer(s, j, n) if opens else None
        if k is None:
            out.extend((c, style) for c in s[i:j])
            i = j
            continue
        runs.append(1)
        _emphasis(s[j:k], style | {1: ITALIC, 2: BOLD, 3: BOLD | ITALIC}[n], out, runs)
        i = k + n


def _inline(content: str, base: int, res: Result) -> str:
    masked, spans = _protect(content)
    chars: list = []
    _emphasis(masked, base, chars, [])
    out, rest = [], []
    for ch, style in chars:
        cp = ord(ch)
        if _PUA <= cp < _PUA + len(spans):
            token = spans[cp - _PUA]
            if style:
                res.warnings.append(f"left plain inside a styled run: {token!r} (styled links, "
                                    "hashtags and mentions are not searchable or clickable)")
            out.append(token)
            continue
        mapped = style_char(ch, style)
        if style and mapped == ch and ch.isalpha() and ch not in res.fallback:
            res.fallback.append(ch)
        out.append(mapped)
        rest.append(mapped)
    rest = "".join(rest)
    if "**" in rest:
        res.warnings.append(f"unpaired emphasis marker left as typed: {content[:60]!r}")
    if re.search(r"(?<![\w_])_(?=\S)[^_\n]+(?<=\S)_(?![\w_])", rest):
        res.warnings.append(f"_underscore_ emphasis is not converted; write *italic*: {content[:60]!r}")
    return "".join(out)


def styling_report(text: str) -> dict:
    """Styled runs and letters in final text, plus styled characters inside links, tags or mentions."""
    positions = [i for i, ch in enumerate(text) if is_allowed_styled(ch)]
    runs = 0
    for prev, cur in zip([None] + positions, positions):
        if prev is None or re.search(r"[A-Za-z\n]", text[prev + 1:cur]):
            runs += 1
    in_tokens = [m.group(0) for m in _PROTECT.finditer(text) if any(is_allowed_styled(c) for c in m.group(0))]
    return {"runs": runs, "chars": len(positions), "in_tokens": in_tokens}


def _indent(lead: str, res: Result) -> str:
    width = lead.count(" ") + 2 * lead.count("\t")
    if width == 1:
        res.warnings.append("a single leading space was removed (LinkedIn strips it)")
    return "\u2003" * min(width // 2, 3)


def format_text(source: str, surface: str = "post") -> Result:
    if surface not in SURFACES:
        raise ValueError(f"unknown surface {surface!r}; choose one of {', '.join(SURFACES)}")
    text = unicodedata.normalize("NFC", source.lstrip("\ufeff"))
    text = re.sub(r"\r\n?|[\u2028\u2029]", "\n", text)
    res = Result("", surface)
    if "\u00a0" in text:
        res.warnings.append("non-breaking spaces became plain spaces")
        text = text.replace("\u00a0", " ")
    for ch, name in _INVISIBLE.items():
        if ch in text:
            res.warnings.append(f"removed invisible {name} (U+{ord(ch):04X})")
            text = text.replace(ch, "")
    res.errors.extend(disallowed_fonts(text))
    lines: list[str] = []
    tabbed = False
    for raw in text.split("\n"):
        raw = raw.rstrip(" \t")
        lead = raw[:len(raw) - len(raw.lstrip(" \t"))]
        body = raw[len(lead):]
        if "\t" in body:
            tabbed = True
            body = re.sub(r"\t+", " ", body)
        if not body:
            if lines and lines[-1] != "":
                lines.append("")
            continue
        prefix = _indent(lead, res) if lead else ""
        heading, bullet, numbered = _HEADING.fullmatch(body), _BULLET.fullmatch(body), _NUMBERED.fullmatch(body)
        if heading:
            line = _inline(heading.group(1), BOLD, res)
        elif bullet:
            line = "- " + _inline(bullet.group(1), 0, res)
        elif numbered:
            line = f"{numbered.group(1)}. " + _inline(numbered.group(2), 0, res)
        else:
            line = _inline(body, 0, res)
        lines.append(prefix + line)
    while lines and lines[-1] == "":
        lines.pop()
    if tabbed:
        res.warnings.append("tabs inside a line became single spaces")
    res.text = "\n".join(lines)
    _measure(res)
    return res


def _measure(res: Result) -> None:
    text, surface = res.text, res.surface
    limit, units = SURFACES[surface], utf16_len(text)
    hook = text.split("\n\n", 1)[0]
    style = styling_report(text)
    res.stats = {"surface": surface, "limit": limit, "utf16": units, "codepoints": len(text),
                 "lines": text.count("\n") + 1 if text else 0,
                 "paragraphs": len([p for p in text.split("\n\n") if p.strip()]),
                 "hook_utf16": utf16_len(hook), "hook_lines": hook.count("\n") + 1 if hook else 0,
                 "styled_runs": style["runs"], "styled_chars": style["chars"], "fallback_letters": res.fallback}
    if not text.strip():
        res.errors.append("nothing to post: the formatted text is empty")
    if units > limit:
        res.errors.append(f"{units} UTF-16 units is over the {surface} limit of {limit} "
                          f"(styled letters and most emoji count 2); cut {units - limit}")
    if surface in FOLDS and len(text) > FOLDS[surface][0]:
        mobile, desktop = FOLDS[surface]
        if res.stats["hook_utf16"] > mobile:
            res.warnings.append(f"hook is {res.stats['hook_utf16']} units: past the ~{mobile}-character "
                                f"mobile fold" + (f" and the ~{desktop}-character desktop fold"
                                                  if res.stats["hook_utf16"] > desktop else ""))
        if res.stats["hook_lines"] > FOLD_LINES:
            res.warnings.append(f"hook spans {res.stats['hook_lines']} lines; the fold shows about {FOLD_LINES}")
    if style["runs"] > STYLE_BUDGET_RUNS or style["chars"] > STYLE_BUDGET_CHARS:
        res.warnings.append(f"styling is past the use-sparingly budget: {style['runs']} runs and "
                            f"{style['chars']} letters (at most {STYLE_BUDGET_RUNS} runs and "
                            f"{STYLE_BUDGET_CHARS} letters); lint_post.py will reject it (FMT006)")
    for token in style["in_tokens"]:
        res.warnings.append(f"styled letters inside {token!r}: it will not match search or open as a link")
    if res.fallback:
        res.warnings.append("no styled form in Unicode, left plain inside a styled run: " + " ".join(res.fallback))


def paste_html(text: str) -> str:
    """HTML for the paste fallback: one <p> per line, <p><br></p> for a blank line."""
    return "".join("<p><br></p>" if not line else "<p>" + html.escape(line, quote=False) + "</p>"
                   for line in text.split("\n"))


def normalize_readback(text: str) -> str:
    """The only differences a readback may have: line endings, trailing spaces, canonical
    equivalence (NFC) and trailing newlines. Blank lines, quotes, NBSP and styled letters are kept."""
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"\r\n?|[\u2028\u2029]", "\n", text)
    return "\n".join(line.rstrip(" \t") for line in text.split("\n")).rstrip("\n")


def readback_candidates(data) -> list[tuple[str, str]]:
    """(source, text) pairs from composer_readback.js output, or from a plain-text readback."""
    if isinstance(data, str):
        return [("text", data)]
    found = []
    if data.get("quillText") is not None:
        found.append(("quill", data["quillText"]))
    if data.get("blocks") is not None and data.get("source") != "none":
        found.append(("dom", "\n".join(data["blocks"])))
    return found


def diagnose(expected: str, got: str) -> list[str]:
    reasons = []
    squeeze = lambda s: re.sub(r"\n{2,}", "\n", s)
    blanks = lambda s: s.split("\n").count("")
    if blanks(got) < blanks(expected) and squeeze(got) == squeeze(expected):
        reasons.append("blank lines collapsed (browser-ops §4.8 row 1)")
    if blanks(got) > blanks(expected) and squeeze(got) == squeeze(expected):
        reasons.append("extra blank lines (browser-ops §4.8 row 2)")
    if got and expected[1:] == got:
        reasons.append("first character swallowed (browser-ops §4.8 row 3)")
    plain = lambda s: unicodedata.normalize("NFKC", s)
    if got != expected and plain(got) == plain(expected):
        reasons.append("styled letters changed or were lost (bold/italic did not survive)")
    if re.search("[\u00a0\u200b\u2060\ufeff\u00ad]", got):
        reasons.append("invisible or non-breaking characters appeared")
    if got and expected.startswith(got) and len(got) < len(expected):
        reasons.append("text truncated")
    if not got:
        reasons.append("composer is empty")
    return reasons or ["text differs"]


def visible(line: str) -> str:
    out = []
    for ch in line:
        if ch in "\u2003\u00a0\u200b\u200d\u2060\ufeff\u00ad\t" or (ord(ch) < 32):
            out.append(f"<U+{ord(ch):04X}>")
        else:
            out.append(ch)
    return "".join(out)


def verify(expected_text: str, data) -> tuple[bool, list[str]]:
    expected = normalize_readback(expected_text)
    candidates = readback_candidates(data)
    if not candidates:
        return False, ["readback has no text: the composer was not found (source 'none')"]
    report, ok = [], True
    for source, raw in candidates:
        got = normalize_readback(raw)
        if got == expected:
            report.append(f"{source}: MATCH")
            continue
        ok = False
        report.append(f"{source}: MISMATCH - " + "; ".join(diagnose(expected, got)))
        diff = difflib.unified_diff([visible(x) for x in expected.split("\n")],
                                    [visible(x) for x in got.split("\n")], "expected", source, lineterm="", n=1)
        report.extend("  " + line for line in list(diff)[:40])
    return ok, report


def preview(res: Result) -> str:
    s = res.stats
    out = [f"format_post: {s['surface']}, {s['utf16']}/{s['limit']} UTF-16 units ({s['codepoints']} code points), "
           f"{s['lines']} lines, {s['paragraphs']} paragraphs",
           f"styled: {s['styled_runs']} runs, {s['styled_chars']} letters "
           f"(budget {STYLE_BUDGET_RUNS} runs / {STYLE_BUDGET_CHARS} letters)"]
    if s["surface"] in FOLDS:
        out.append(f"hook: {s['hook_utf16']} units over {s['hook_lines']} lines "
                   f"(fold ~{FOLDS[s['surface']][0]} mobile / ~{FOLDS[s['surface']][1]} desktop, ~{FOLD_LINES} lines)")
    out += [f"ERROR {e}" for e in res.errors] + [f"WARN {w}" for w in res.warnings]
    out.append("----- exact text to insert (everything between the two marker lines) -----")
    out.append(res.text)
    out.append("----- end -----")
    out.append("line map (<U+2003> is an em space; nothing else is hidden):")
    out += [f"{n:>3} | {visible(line) if line else '(blank)'}" for n, line in enumerate(res.text.split("\n"), 1)]
    return "\n".join(out)


def _read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="LinkedIn formatter: source draft -> exact text to insert")
    ap.add_argument("source", nargs="?", help="source draft (UTF-8); '-' for stdin")
    ap.add_argument("--surface", choices=sorted(SURFACES), default="post")
    ap.add_argument("--out", help="write the formatted text here (UTF-8, LF, no trailing newline)")
    ap.add_argument("--preview", action="store_true", help="print counts, warnings and the exact text")
    ap.add_argument("--json", action="store_true", help="print the stats as JSON")
    ap.add_argument("--html", help="also write the paste-fallback HTML here")
    ap.add_argument("--verify", metavar="EXPECTED", help="compare a composer readback with this formatted file")
    ap.add_argument("--readback", help="composer_readback.js output (JSON) or a plain-text readback")
    args = ap.parse_args(argv)
    try:
        if args.verify:
            if not args.readback:
                ap.error("--verify needs --readback")
            raw = _read(args.readback)
            try:
                data = json.loads(raw)
            except ValueError:
                data = raw
            ok, report = verify(_read(args.verify), data)
            print("MATCH" if ok else "MISMATCH - do not publish; clear the composer (browser-ops §4.5)")
            print("\n".join(report))
            return 0 if ok else 3
        if not args.source:
            ap.error("give a source draft, or --verify with --readback")
        source = sys.stdin.read() if args.source == "-" else _read(args.source)
    except OSError as exc:
        print(f"format_post: cannot read input: {exc}", file=sys.stderr)
        return 2
    res = format_text(source, args.surface)
    if args.json:
        print(json.dumps({**res.stats, "warnings": res.warnings, "errors": res.errors}, ensure_ascii=False, indent=1))
    elif args.preview or not args.out:
        print(preview(res) if args.preview else res.text)
    if not args.preview and not args.json:
        for message in res.errors:
            print(f"format_post: ERROR {message}", file=sys.stderr)
        for message in res.warnings:
            print(f"format_post: WARN {message}", file=sys.stderr)
    if res.errors:
        return 4
    for path, body in ((args.out, res.text), (args.html, paste_html(res.text) if args.html else None)):
        if path and body is not None:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            Path(path).write_bytes(body.encode("utf-8"))
    if args.out and not (args.preview or args.json):
        print(f"format_post: wrote {args.out} ({res.stats['utf16']}/{res.stats['limit']} UTF-16 units, "
              f"{len(res.warnings)} warnings)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
