"""Escape-first Markdown -> HTML (frozen interface F2). Stdlib only.

``to_html(text) -> str`` renders tutor replies, notes and contract prose. Every character of
the input is HTML-escaped first; markup is produced only by the constructs below, so no raw
HTML can pass through.

Blocks: ATX headings ``#``-``######``; paragraphs with hard breaks (two trailing spaces or a
trailing backslash); ``---``/``***``/``___`` rules (never setext headings); ``>`` quotes;
bullet (``- * +``) and ordered (``1.`` ``1)``) lists, nested by indentation, loose or tight,
numbered from their first item (``<ol start>``), with ``[ ]``/``[x]`` task items; GFM pipe
tables with alignment; fenced code (backticks or tildes, any indent) highlighted through
``codefmt``; display math ``$$...$$`` and ``\\[...\\]`` through ``mathml``.

Inline: code spans; ``$...$`` (pandoc rule: no space inside the delimiters and no digit
right after the closing ``$``, so prices such as ``$5 and $10`` stay text), ``\\(...\\)``,
``\\[...\\]``; ``**strong**``, ``*em*``, ``***both***``, ``~~del~~``; ``_em_``/``__strong__``
except around a bare identifier (``__init__``, ``snake_case``); links ``[text](url)``,
``<url>`` and bare ``https://`` URLs, **http(s) only**; images become links (never loaded);
backslash escapes.

Nothing is cut silently: input above ``MAX_INPUT_CHARS`` ends with a visible notice.
CSS hooks: ``md-table``, ``md-code``, ``md-math``, ``md-math-error``, ``md-task``,
``md-image-link``, ``md-truncated`` and the ``tok-*`` classes from ``codefmt``.
"""
from __future__ import annotations

import bisect
import html
import re
import unicodedata
from urllib.parse import quote, urlsplit

from . import codefmt, mathml

__all__ = ["to_html", "MAX_INPUT_CHARS"]

MAX_INPUT_CHARS = 1_000_000
MAX_NESTING = 16

_FENCE = re.compile(r"^( {0,3})(`{3,}|~{3,})(.*)$")
_HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$")
_HR = re.compile(r"^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")
_QUOTE = re.compile(r"^ {0,3}> ?(.*)$")
_MARKER = re.compile(r"^( *)([-*+]|(\d{1,9})([.)]))(?:( +)(.*))?$")
_DELIM_CELL = re.compile(r"^\s*(:?)-+(:?)\s*$")
_LANG_OK = re.compile(r"^[A-Za-z0-9_+#.-]{1,32}$")
_TASK = re.compile(r"^\[([ xX])\][ \t]+")
_ASCII_PUNCT = set("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


class _Html(str):
    """Already-rendered markup inside the inline node list."""


class _Delim:
    __slots__ = ("char", "count", "orig", "can_open", "can_close", "both")

    def __init__(self, char, count, can_open, can_close, both):
        self.char, self.count, self.orig = char, count, count
        self.can_open, self.can_close, self.both = can_open, can_close, both


def _is_ws(ch: str) -> bool:
    return not ch or ch.isspace()


def _is_punct(ch: str) -> bool:
    return bool(ch) and (ch in _ASCII_PUNCT or unicodedata.category(ch)[0] in "PS")


def _safe_url(raw: str) -> str | None:
    """Return an escaped http(s) href, or None for every other scheme."""
    url = raw.strip()
    if not url or any(ord(c) < 32 or c in " \t\n<>\"" for c in url):
        return None
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        return None
    return _esc(quote(url, safe=":/?#[]@!$&'()*+,;=%~-._"))


def _link(href: str, label_html: str, title: str = "", cls: str = "") -> _Html:
    attrs = f' class="{cls}"' if cls else ""
    if title:
        attrs += f' title="{_esc(title)}"'
    return _Html(f'<a href="{href}"{attrs} rel="noopener noreferrer" target="_blank">'
                 f"{label_html}</a>")


def _math(tex: str, display: bool) -> _Html:
    try:
        rendered = mathml.latex_to_mathml(tex, display=display)
    except mathml.MathError as exc:
        return _Html(f'<code class="md-math-error" title="{_esc("Formula not rendered: " + str(exc))}">'
                     f"{_esc(tex)}</code>")
    return _Html(rendered)



# ---------------------------------------------------------------- inline
_SPECIAL = re.compile(r"[\\`$!\[<*_~\x00hH]")
_BARE_URL = re.compile(r"https?://[^\s<]+", re.IGNORECASE)
_ANGLE_URL = re.compile(r"<(https?://[^\s<>]*)>", re.IGNORECASE)


def _dollar_closers(text: str) -> list[int]:
    """Positions of every '$' that may close inline math (pandoc rule)."""
    out = []
    for i, ch in enumerate(text):
        if ch != "$" or i == 0:
            continue
        backslashes, k = 0, i - 1
        while k >= 0 and text[k] == "\\":
            backslashes += 1
            k -= 1
        if backslashes % 2:
            continue
        if _is_ws(text[i - 1]) or (i + 1 < len(text) and text[i + 1].isdigit()):
            continue
        out.append(i)
    return out


def _match_bracket(text: str, start: int) -> int:
    """Index of the ']' matching text[start] == '[', or -1."""
    depth, i = 0, start
    while i < len(text):
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "`":
            run = len(text[i:]) - len(text[i:].lstrip("`"))
            end = text.find("`" * run, i + run)
            i = end + run if end >= 0 else i + run
            continue
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _link_tail(text: str, start: int):
    """Parse '(dest "title")' at text[start]; return (dest, title, end) or None."""
    if start >= len(text) or text[start] != "(":
        return None
    i = start + 1
    while i < len(text) and text[i] in " \t\n":
        i += 1
    if i < len(text) and text[i] == "<":
        end = text.find(">", i)
        if end < 0:
            return None
        dest, i = text[i + 1:end], end + 1
    else:
        depth, begin = 0, i
        while i < len(text) and not text[i].isspace():
            if text[i] == "\\":
                i += 2
                continue
            if text[i] == "(":
                depth += 1
            elif text[i] == ")":
                if depth == 0:
                    break
                depth -= 1
            i += 1
        dest = text[begin:i]
    while i < len(text) and text[i] in " \t\n":
        i += 1
    title = ""
    if i < len(text) and text[i] in "\"'":
        quote_char = text[i]
        end = text.find(quote_char, i + 1)
        if end < 0:
            return None
        title, i = text[i + 1:end], end + 1
        while i < len(text) and text[i] in " \t\n":
            i += 1
    if i >= len(text) or text[i] != ")":
        return None
    return dest, title, i + 1


def _trim_url(url: str) -> str:
    while url and url[-1] in "?!.,:*_~'\";":
        url = url[:-1]
    while url.endswith(")") and url.count(")") > url.count("("):
        url = url[:-1]
    return url


# A known authoring defect: every command wrapped in its own $...$, e.g.
# ``P=$\frac${$\lambda$}{2}``. ``$\frac$`` alone is never valid, so this cannot match
# working text; the repair is used only when the de-dollared text is not prose and parses.
_FRAGMENTED = re.compile(r"\$\\(?:[dt]?frac|sqrt|[dt]?binom)\$[{\[]")
_PROSE = re.compile(r"[A-Za-z]{4,}\s+[A-Za-z]{4,}")


def _repair_fragmented(text: str) -> _Html | None:
    if not _FRAGMENTED.search(text):
        return None
    candidate = re.sub(r"(?<!\\)\$", "", text).strip()
    bare = re.sub(r"\\(?:text|mathrm|operatorname)\s*\{[^{}]*\}|\\[A-Za-z]+", " ", candidate)
    if _PROSE.search(bare):
        return None
    try:
        return _Html(mathml.latex_to_mathml(candidate))
    except mathml.MathError:
        return None


def _inline(text: str, in_link: bool = False) -> str:
    repaired = None if in_link else _repair_fragmented(text)
    if repaired is not None:
        return str(repaired)
    nodes: list = []
    buf: list[str] = []
    closers = _dollar_closers(text)
    n, i = len(text), 0

    def flush():
        if buf:
            nodes.append("".join(buf))
            buf.clear()

    while i < n:
        m = _SPECIAL.search(text, i)
        if m is None:
            buf.append(text[i:])
            break
        if m.start() > i:
            buf.append(text[i:m.start()])
        i = m.start()
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if ch == "\x00":
            flush()
            nodes.append(_Html("<br>"))
            i += 1
        elif ch == "\\":
            if nxt in "([":
                closer = "\\)" if nxt == "(" else "\\]"
                end = text.find(closer, i + 2)
                if end > i + 2:
                    flush()
                    nodes.append(_math(text[i + 2:end], display=nxt == "["))
                    i = end + 2
                    continue
            if nxt and nxt in _ASCII_PUNCT:
                buf.append(nxt)
                i += 2
            else:
                buf.append("\\")
                i += 1
        elif ch == "`":
            run = 1
            while i + run < n and text[i + run] == "`":
                run += 1
            j, end = i + run, -1
            while True:
                j = text.find("`" * run, j)
                if j < 0:
                    break
                if (j + run >= n or text[j + run] != "`") and text[j - 1] != "`":
                    end = j
                    break
                j += 1
            if end < 0:
                buf.append("`" * run)
                i += run
                continue
            body = text[i + run:end].replace("\n", " ")
            if len(body) > 1 and body[0] == " " and body[-1] == " " and body.strip():
                body = body[1:-1]
            flush()
            nodes.append(_Html(f"<code>{_esc(body)}</code>"))
            i = end + run
        elif ch == "$":
            if nxt == "$":
                end = text.find("$$", i + 2)
                if end > i + 2:
                    flush()
                    nodes.append(_math(text[i + 2:end], display=True))
                    i = end + 2
                    continue
                buf.append("$$")
                i += 2
                continue
            k = bisect.bisect_right(closers, i + 1)
            if nxt and not _is_ws(nxt) and k < len(closers):
                end = closers[k]
                flush()
                nodes.append(_math(text[i + 1:end], display=False))
                i = end + 1
            else:
                buf.append("$")
                i += 1
        elif ch in "![":
            start = i + 1 if ch == "!" else i
            if in_link or (ch == "!" and nxt != "["):
                buf.append(ch)
                i += 1
                continue
            close = _match_bracket(text, start)
            tail = _link_tail(text, close + 1) if close > 0 else None
            href = _safe_url(tail[0]) if tail else None
            if href is None:
                buf.append(ch)
                i += 1
                continue
            label = text[start + 1:close]
            flush()
            if ch == "!":
                shown = _esc(label) if label.strip() else _esc(tail[0])
                nodes.append(_link(href, shown, tail[1], "md-image-link"))
            else:
                nodes.append(_link(href, _inline(label, in_link=True) or _esc(tail[0]), tail[1]))
            i = tail[2]
        elif ch == "<":
            m2 = _ANGLE_URL.match(text, i)
            href = _safe_url(m2.group(1)) if m2 and not in_link else None
            if href:
                flush()
                nodes.append(_link(href, _esc(m2.group(1))))
                i = m2.end()
            else:
                buf.append("<")
                i += 1
        elif ch in "hH":
            prev = text[i - 1] if i else ""
            m2 = _BARE_URL.match(text, i) if not in_link and not prev.isalnum() else None
            url = _trim_url(m2.group()) if m2 else ""
            href = _safe_url(url) if url else None
            if href:
                flush()
                nodes.append(_link(href, _esc(url)))
                i += len(url)
            else:
                buf.append(ch)
                i += 1
        else:  # * _ ~
            run = 1
            while i + run < n and text[i + run] == ch:
                run += 1
            before = text[i - 1] if i else ""
            after = text[i + run] if i + run < n else ""
            left = not _is_ws(after) and (not _is_punct(after) or _is_ws(before) or _is_punct(before))
            right = not _is_ws(before) and (not _is_punct(before) or _is_ws(after) or _is_punct(after))
            if ch == "_":
                can_open = left and (not right or _is_punct(before))
                can_close = right and (not left or _is_punct(after))
            else:
                can_open, can_close = left, right
            if ch == "~" and run != 2:
                can_open = can_close = False
            flush()
            nodes.append(_Delim(ch, run, can_open, can_close, can_open and can_close))
            i += run
    flush()
    _emphasis(nodes)
    return _render_nodes(nodes)


def _render_nodes(nodes: list) -> str:
    out = []
    for node in nodes:
        if isinstance(node, _Delim):
            out.append(_esc(node.char * node.count))
        elif isinstance(node, _Html):
            out.append(str(node))
        else:
            out.append(_esc(node))
    return "".join(out)


_IDENT = re.compile(r"^[A-Za-z0-9_]+$")


def _emphasis(nodes: list) -> None:
    i = 0
    while i < len(nodes):
        closer = nodes[i]
        if not (isinstance(closer, _Delim) and closer.can_close and closer.count):
            i += 1
            continue
        found = -1
        for j in range(i - 1, -1, -1):
            opener = nodes[j]
            if not (isinstance(opener, _Delim) and opener.char == closer.char
                    and opener.can_open and opener.count):
                continue
            if closer.char == "~":
                if opener.count == 2 and closer.count == 2:
                    found = j
                    break
                continue
            if (opener.both or closer.both) and (opener.orig + closer.orig) % 3 == 0 \
                    and not (opener.orig % 3 == 0 and closer.orig % 3 == 0):
                continue
            if closer.char == "_":
                inner = nodes[j + 1:i]
                if all(type(x) is str for x in inner) and _IDENT.match("".join(inner) or "_"):
                    # A dunder or snake-case token (__init__): both runs are literal text.
                    opener.can_open = closer.can_close = False
                    break
            found = j
            break
        if found < 0:
            i += 1
            continue
        opener = nodes[found]
        use = 2 if closer.char == "~" or (opener.count >= 2 and closer.count >= 2) else 1
        tag = "del" if closer.char == "~" else ("strong" if use == 2 else "em")
        inner_html = _render_nodes(nodes[found + 1:i])
        opener.count -= use
        closer.count -= use
        nodes[found + 1:i] = [_Html(f"<{tag}>{inner_html}</{tag}>")]
        i = found + 2


# ---------------------------------------------------------------- blocks
class _Marker:
    __slots__ = ("ordered", "delim", "number", "indent", "col", "rest")

    def __init__(self, ordered, delim, number, indent, col, rest):
        self.ordered, self.delim, self.number = ordered, delim, number
        self.indent, self.col, self.rest = indent, col, rest


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _marker(line: str) -> _Marker | None:
    m = _MARKER.match(line)
    if not m or _HR.match(line):
        return None
    indent, token = len(m.group(1)), m.group(2)
    ordered = m.group(3) is not None
    spaces, rest = m.group(5) or "", m.group(6) or ""
    width = len(spaces) if 1 <= len(spaces) <= 4 else 1
    return _Marker(ordered, m.group(4) if ordered else token,
                   int(m.group(3)) if ordered else None, indent,
                   indent + len(token) + width, rest.lstrip(" ") if len(spaces) > 4 else rest)


def _split_row(line: str) -> list[str]:
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|") and not text.endswith("\\|"):
        text = text[:-1]
    cells, cur, i = [], [], 0
    dollar_closers = _dollar_closers(text) if "$" in text else []
    while i < len(text):
        ch = text[i]
        if ch == "$" and i + 1 < len(text) and not _is_ws(text[i + 1]):
            if text.startswith("$$", i):
                close = text.find("$$", i + 2)
                end = close + 2 if close > i + 2 else None
            else:
                k = bisect.bisect_right(dollar_closers, i + 1)
                end = dollar_closers[k] + 1 if k < len(dollar_closers) else None
            if end is not None:
                cur.append(text[i:end])
                i = end
                continue
        if ch == "\\" and i + 1 < len(text):
            if text[i + 1] in "([":
                closer = "\\)" if text[i + 1] == "(" else "\\]"
                close = text.find(closer, i + 2)
                if close > i + 2:
                    cur.append(text[i:close + 2])
                    i = close + 2
                    continue
            cur.append(text[i:i + 2])
            i += 2
            continue
        if ch == "`":
            run = len(text[i:]) - len(text[i:].lstrip("`"))
            end = text.find("`" * run, i + run)
            if end >= 0:
                cur.append(text[i:end + run])
                i = end + run
                continue
        if ch == "|":
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    cells.append("".join(cur).strip())
    return cells


def _table_start(lines: list[str], i: int):
    if i + 1 >= len(lines) or "|" not in lines[i] or "|" not in lines[i + 1]:
        return None
    head, delim = _split_row(lines[i]), _split_row(lines[i + 1])
    if len(head) != len(delim) or not all(_DELIM_CELL.match(c) for c in delim):
        return None
    aligns = []
    for cell in delim:
        m = _DELIM_CELL.match(cell)
        left, right = bool(m.group(1)), bool(m.group(2))
        aligns.append("center" if left and right else "right" if right else "left" if left else "")
    return head, aligns


def _render_table(lines: list[str], i: int, head: list[str], aligns: list[str]):
    def cell(tag, text, col):
        align = aligns[col] if col < len(aligns) else ""
        style = f' style="text-align:{align}"' if align else ""
        return f"<{tag}{style}>{_inline(text.replace(chr(92) + '|', '|'))}</{tag}>"

    out = ["<thead><tr>" + "".join(cell("th", t, c) for c, t in enumerate(head)) + "</tr></thead>"]
    body = []
    j = i + 2
    while j < len(lines) and lines[j].strip() and "|" in lines[j]:
        row = _split_row(lines[j])
        row += [""] * (len(head) - len(row))  # short rows padded; long rows keep every cell
        body.append("<tr>" + "".join(cell("td", t, c) for c, t in enumerate(row)) + "</tr>")
        j += 1
    if body:
        out.append("<tbody>" + "".join(body) + "</tbody>")
    return j, '<div class="md-table"><table>' + "".join(out) + "</table></div>"


def _fence_block(lines: list[str], i: int, m: re.Match):
    indent, fence, info = len(m.group(1)), m.group(2), m.group(3).strip()
    lang = info.split()[0] if info else ""
    body, j = [], i + 1
    closer = re.compile(r"^ {0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}[ \t]*$")
    while j < len(lines) and not closer.match(lines[j]):
        line = lines[j]
        body.append(line[min(indent, _indent(line)):])
        j += 1
    code = "\n".join(body)
    canonical = lang if _LANG_OK.match(lang) else ""
    attrs = f' data-lang="{_esc(canonical)}"' if canonical else ""
    if j == len(lines) and canonical.lower() in {"lh-offer", "lh-debate", "visual", "lh-visual"}:
        attrs += ' data-fence-open="true"'
    cls = f' class="language-{_esc(canonical)}"' if canonical else ""
    return min(j + 1, len(lines)), (f'<pre class="md-code"{attrs}><code{cls}>'
                                    f"{codefmt.highlight(code, canonical)}</code></pre>")


def _math_block(lines: list[str], i: int):
    first = lines[i].strip()
    if first.startswith("$$"):
        opener, closer = "$$", "$$"
    elif first.startswith("\\["):
        opener, closer = "\\[", "\\]"
    else:
        return None
    rest = first[len(opener):]
    if closer in rest:
        end = rest.find(closer)
        if rest[end + len(closer):].strip():
            return None  # text follows: inline display math inside a paragraph
        return i + 1, rest[:end]
    body = [rest]
    for j in range(i + 1, min(len(lines), i + 500)):
        if closer in lines[j]:
            end = lines[j].find(closer)
            if lines[j][end + len(closer):].strip():
                return None
            body.append(lines[j][:end])
            return j + 1, "\n".join(body)
        body.append(lines[j])
    return None


def _block_start(lines: list[str], i: int) -> bool:
    line = lines[i]
    return bool(_FENCE.match(line) or _HEADING.match(line) or _HR.match(line)
                or _QUOTE.match(line) or _marker(line) or _math_block(lines, i)
                or _table_start(lines, i))


def _paragraph(plines: list[str], tight: bool) -> str:
    parts = []
    for k, line in enumerate(plines):
        body = line.strip(" ")
        if k < len(plines) - 1:
            if line.endswith("  "):
                body += "\x00"
            elif body.endswith("\\") and not body.endswith("\\\\"):
                body = body[:-1] + "\x00"
        parts.append(body)
    inner = _inline("\n".join(parts))
    return inner if tight else f"<p>{inner}</p>"



def _fence_match(line: str):
    m = _FENCE.match(line)
    if m and m.group(2)[0] == "`" and "`" in m.group(3):
        return None  # ```inline``` code, not a fence
    return m


def _collect_item(lines: list[str], i: int, mk: _Marker):
    col, item, j, fence = mk.col, [mk.rest], i + 1, _fence_match(mk.rest)
    while j < len(lines):
        line = lines[j]
        if not line.strip():
            item.append("")
            j += 1
            continue
        ind = _indent(line)
        child = _marker(line)
        if ind >= col or (child and ind > mk.indent):
            rel = line[min(ind, col):]
        elif (item[-1].strip() and not fence and not _block_start(lines, j)):
            rel = line.strip()  # lazy paragraph continuation
        else:
            break
        item.append(rel)
        if fence is None:
            fence = _fence_match(rel)
        elif rel.strip().startswith(fence.group(2)) and not rel.strip().strip(fence.group(2)[0]):
            fence = None
        j += 1
    trailing = False
    while len(item) > 1 and not item[-1].strip():
        item.pop()
        trailing = True
    internal, in_code = False, None
    for line in item:
        if in_code is None and _fence_match(line):
            in_code = _fence_match(line).group(2)
        elif in_code and line.strip().startswith(in_code) and not line.strip().strip(in_code[0]):
            in_code = None
        elif in_code is None and not line.strip():
            internal = True
    return item, j, trailing, internal


def _list(lines: list[str], i: int, depth: int):
    first = _marker(lines[i])
    items, loose = [], False
    while i < len(lines):
        mk = _marker(lines[i])
        if (mk is None or mk.ordered != first.ordered or mk.delim != first.delim
                or mk.indent > first.indent + 3):
            break
        body, i, trailing, internal = _collect_item(lines, i, mk)
        items.append(body)
        loose = loose or internal
        if trailing:
            nxt = _marker(lines[i]) if i < len(lines) else None
            if nxt and nxt.ordered == first.ordered and nxt.delim == first.delim \
                    and nxt.indent <= first.indent + 3:
                loose = True
            else:
                break
    out = []
    for body in items:
        task = _TASK.match(body[0]) if body and body[0] else None
        prefix, cls = "", ""
        if task:
            checked = " checked" if task.group(1) in "xX" else ""
            prefix, cls = f'<input type="checkbox" disabled{checked}> ', ' class="md-task"'
            body = [body[0][task.end():]] + body[1:]
        out.append(f"<li{cls}>{prefix}{_blocks(body, depth + 1, tight=not loose)}</li>")
    tag = "ol" if first.ordered else "ul"
    start = f' start="{first.number}"' if first.ordered and first.number != 1 else ""
    return i, f"<{tag}{start}>" + "".join(out) + f"</{tag}>"


def _quote(lines: list[str], i: int, depth: int):
    inner, lazy_ok = [], False
    while i < len(lines):
        m = _QUOTE.match(lines[i])
        if m:
            inner.append(m.group(1))
            lazy_ok = bool(m.group(1).strip()) and not _fence_match(m.group(1))
        elif lazy_ok and lines[i].strip() and not _block_start(lines, i):
            inner.append(lines[i].strip())
        else:
            break
        i += 1
    return i, "<blockquote>" + _blocks(inner, depth + 1) + "</blockquote>"


def _blocks(lines: list[str], depth: int, tight: bool = False) -> str:
    out, para, i = [], [], 0
    containers = depth < MAX_NESTING

    def flush():
        if para:
            out.append(_paragraph(para, tight))
            para.clear()

    while i < len(lines):
        line = lines[i]
        if not line.strip():
            flush()
            i += 1
            continue
        fence = _fence_match(line)
        if fence:
            flush()
            i, rendered = _fence_block(lines, i, fence)
            out.append(rendered)
            continue
        math = _math_block(lines, i)
        if math:
            flush()
            i, tex = math
            out.append(f'<div class="md-math">{_math(tex, display=True)}</div>')
            continue
        heading = _HEADING.match(line)
        if heading:
            flush()
            level = len(heading.group(1))
            content = re.sub(r"(?:^|[ \t]+)#+[ \t]*$", "", heading.group(2) or "")
            out.append(f"<h{level}>{_inline(content.strip())}</h{level}>")
            i += 1
            continue
        if _HR.match(line):
            flush()
            out.append("<hr>")
            i += 1
            continue
        if containers and _QUOTE.match(line):
            flush()
            i, rendered = _quote(lines, i, depth)
            out.append(rendered)
            continue
        mk = _marker(line) if containers and _indent(line) <= 3 else None
        if mk and (not para or (mk.rest.strip() and (not mk.ordered or mk.number == 1))):
            flush()
            i, rendered = _list(lines, i, depth)
            out.append(rendered)
            continue
        table = _table_start(lines, i)
        if table:
            flush()
            i, rendered = _render_table(lines, i, *table)
            out.append(rendered)
            continue
        para.append(line)
        i += 1
    flush()
    return "\n".join(out)


def to_html(text: str) -> str:
    """Render Markdown ``text`` as escaped, self-contained HTML (no wrapper element)."""
    source = "" if text is None else str(text)
    source = source.replace("\x00", "\ufffd")
    notice = ""
    if len(source) > MAX_INPUT_CHARS:
        dropped = len(source) - MAX_INPUT_CHARS
        source = source[:MAX_INPUT_CHARS]
        notice = (f'\n<p class="md-truncated" role="note">The text continues: {dropped:,} more '
                  "characters were not displayed.</p>")
    lines = source.replace("\r\n", "\n").replace("\r", "\n").expandtabs(4).split("\n")
    return _blocks(lines, 0) + notice
