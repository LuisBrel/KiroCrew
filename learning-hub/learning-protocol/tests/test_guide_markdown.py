"""tools/guide_html/markdown.py (escape-first Markdown) and codefmt.py (highlighting).

One case per a3 chat-render bug C2-C8 (scratch/a3/chat-render.md), named test_c<N>_*.
"""
import html
import json
import random
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

from tools.guide_html import codefmt, markdown
from tools.guide_html.markdown import to_html

ROOT = Path(__file__).resolve().parents[1]
MATHML_TAGS = {"math", "semantics", "annotation", "mrow", "mi", "mn", "mo", "mtext", "mspace",
               "mfrac", "msqrt", "mroot", "msub", "msup", "msubsup", "munder", "mover",
               "munderover", "mtable", "mtr", "mtd", "mstyle", "mphantom"}
ALLOWED = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "blockquote", "pre", "code",
           "span", "a", "strong", "em", "del", "table", "thead", "tbody", "tr", "th", "td", "div",
           "hr", "br", "input"} | MATHML_TAGS
ALLOWED_ATTRS = {"href", "rel", "target", "title", "class", "style", "start", "type", "disabled",
                 "checked", "data-lang", "xmlns", "display", "encoding", "mathvariant", "lspace",
                 "rspace", "stretchy", "fence", "symmetric", "form", "largeop", "movablelimits",
                 "linethickness", "accent", "accentunder", "width", "minsize", "maxsize",
                 "displaystyle", "scriptlevel"}


class _Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.attrs = [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs.extend(attrs)


def parsed(out):
    p = _Tags()
    p.feed(out)
    return p


def assert_safe(out):
    p = parsed(out)
    assert set(p.tags) <= ALLOWED, set(p.tags) - ALLOWED
    assert {k for k, _ in p.attrs} <= ALLOWED_ATTRS
    for key, value in p.attrs:
        if key == "href":
            assert value.startswith(("http://", "https://"))
        if key == "style":
            assert re.fullmatch(r"text-align:(left|right|center)", value or "") or "border" in value


# ------------------------------------------------------------------ a3 bugs C2-C8
def test_c2_pipe_table_renders_as_a_table_with_alignment_and_inline_math():
    out = to_html("| Rule | Formula |\n|:---|:-:|\n| Union | $P(A\\cup B)$ |\n| code | `a|b` \\| x |")
    assert "<table>" in out and len(re.findall(r"<th[ >]", out)) == 2 and out.count("<td") == 4
    assert '<th style="text-align:left">Rule</th>' in out
    assert '<td style="text-align:center"><math' in out
    assert "<code>a|b</code> | x" in out  # pipe inside code and escaped pipe do not split
    assert "|---" not in out


def test_c2_long_rows_keep_every_cell_and_short_rows_are_padded():
    out = to_html("| a | b |\n|---|---|\n| 1 | 2 | 3 |\n| 4 |")
    assert ">3</td>" in out and out.count("<td") == 5


def test_c3_http_links_bare_urls_and_autolinks_become_safe_anchors():
    out = to_html("[docs](https://example.com/a?b=1&c=2) see https://example.org/x. and <https://e.com>")
    assert '<a href="https://example.com/a?b=1&amp;c=2" rel="noopener noreferrer" target="_blank">docs</a>' in out
    assert '<a href="https://example.org/x"' in out and "/x</a>." in out  # trailing dot trimmed
    assert '<a href="https://e.com"' in out
    assert_safe(out)


@pytest.mark.parametrize("src", ["[x](javascript:alert(1))", "[x](data:text/html,hi)", "[x](/relative)",
                                 "[x](vbscript:msgbox)", "<javascript:alert(1)>", "[x](https://)"])
def test_c3_non_http_links_stay_text(src):
    out = to_html(src)
    assert "<a " not in out and "href" not in out


def test_c3_images_become_links_and_are_never_loaded():
    out = to_html("![a figure](https://example.com/f.png)")
    assert "<img" not in out and 'class="md-image-link"' in out and ">a figure</a>" in out


def test_c4_loose_numbered_list_is_one_list_counting_1_2_3():
    out = to_html("1. Invert\n\n2. Multiply\n\n3. Simplify")
    assert out.count("<ol") == 1 and out.count("<li>") == 3 and "start=" not in out
    assert out.count("<p>") == 3  # loose items keep paragraphs


def test_c4_numbering_starts_where_the_author_started():
    assert '<ol start="3">' in to_html("3. three\n4. four")
    tight = to_html("1. a\n1. b\n1. c")
    assert tight.count("<li>") == 3 and "<p>" not in tight


def test_c5_nested_list_and_fence_inside_an_item():
    out = to_html("- step\n  - detail\n  ```python\n  x = 1  # **not bold**\n  ```\n- next")
    assert re.search(r"<li>step\s*<ul><li>detail</li></ul>", out)
    assert '<pre class="md-code" data-lang="python"><code class="language-python">' in out
    assert "**not bold**" in out and "<strong>" not in out
    assert out.count("<ul>") == 2 and "<li>next</li>" in out


def test_c5_four_space_indented_children_nest_under_numbers():
    out = to_html("1. parent\n    - child\n2. second")
    assert re.search(r"<li>parent\s*<ul><li>child</li></ul></li><li>second</li>", out)


def test_c6_identifiers_and_arithmetic_are_kept_intact():
    src = "Call __init__ and __name__ when x == 3 and y == 4; 2 * 3 * 4 = 24; snake_case_var."
    out = to_html(src)
    assert out == "<p>" + html.escape(src) + "</p>"


def test_c6_emphasis_still_works_where_meant():
    out = to_html("**bold**, *em*, _two words_, __strong text__ and a*b*c")
    assert "<strong>bold</strong>" in out and "<em>em</em>" in out
    assert "<em>two words</em>" in out and "<strong>strong text</strong>" in out
    assert "a<em>b</em>c" in out


def test_c7_deep_headings_triple_emphasis_strike_and_tilde_fences():
    out = to_html("#### Step\n\n##### Five ##\n\n###### Six\n\n***x*** and ~~gone~~\n\n~~~\ncode\n~~~")
    assert "<h4>Step</h4>" in out and "<h5>Five</h5>" in out and "<h6>Six</h6>" in out
    assert "<em><strong>x</strong></em>" in out and "<del>gone</del>" in out
    assert '<pre class="md-code"><code>code</code></pre>' in out


def test_c8_long_answers_are_never_cut_silently():
    text = ("Wort " * 6000) + "ENDE-MARKE"
    assert len(text) > 20000
    out = to_html(text)
    assert "ENDE-MARKE" in out and "md-truncated" not in out


def test_c8_beyond_the_hard_cap_a_visible_notice_names_what_is_missing(monkeypatch):
    monkeypatch.setattr(markdown, "MAX_INPUT_CHARS", 100)
    out = to_html("x" * 150)
    assert 'class="md-truncated"' in out and "50 more characters" in out



# ------------------------------------------------------------------ math (C1 for the GUI)
def test_inline_and_display_math_render_as_mathml():
    out = to_html(r"Divide $\frac{3}{4} \div \frac{2}{5}$, then \(x^2\) and \[y_1\]")
    assert out.count("<math ") == 3 and out.count('display="block"') == 1
    block = to_html("$$\n\\sum_{i=1}^{n} i\n$$")
    assert block.startswith('<div class="md-math"><math') and "munderover" in block


def test_prices_stay_text_and_escaped_dollars_are_literal():
    assert to_html("It costs $5 and $10, about $266bn.") == "<p>It costs $5 and $10, about $266bn.</p>"
    out = to_html(r"(a) $E[X]=\$0.50>0$ and \$3")
    assert out.count("<math ") == 1 and "<mo>$</mo>" in out and out.endswith("and $3</p>")


def test_unrenderable_math_falls_back_to_visible_code_not_raw_dollars():
    out = to_html(r"see $\frobnicate{x}$ here")
    assert '<code class="md-math-error"' in out and "$" not in out


def test_fragmented_dollar_formulas_from_contracts_are_repaired():
    out = to_html(r"z=$\frac${x-$\mu$}{$\sigma$}")
    assert out.count("<math ") == 1 and "mfrac" in out and "$" not in out.split("<annotation")[0]
    prose = r"Use $\frac$ {it} when writing words between the formula parts"
    assert "<math" not in to_html(prose)


# ------------------------------------------------------------------ escape-first
@pytest.mark.parametrize("src", [
    "<script>alert(1)</script>", "<img src=x onerror=alert(1)>", '<a href="javascript:x">y</a>',
    "**<b>x</b>**", "[<i>t</i>](https://e.com/\"onmouseover=\"x)", "`<script>`", "$<x>$",
    "| <td> |\n|---|\n| </table> |", "```html\n<script>bad()</script>\n```", "<!-- c --> &amp; &lt;",
])
def test_no_raw_html_passes_through(src):
    out = to_html(src)
    assert "<script" not in out and "<img" not in out and "<b>" not in out and "<i>" not in out
    assert_safe(out)


def test_fuzzed_markdown_only_ever_emits_allowlisted_markup():
    pieces = ["*", "**", "_", "__", "~~", "`", "```", "$", "$$", "\\[", "\\]", "[", "](", ")", "<",
              ">", "|", "---", "\n", "\n\n", "- ", "1. ", "> ", "# ", "https://e.com", "x", " ",
              "&", '"', "'", "\\", "javascript:", "<script>", "\x00", "\t"]
    rng = random.Random(1307)
    for _ in range(400):
        src = "".join(rng.choice(pieces) for _ in range(rng.randint(1, 40)))
        out = to_html(src)
        assert_safe(out)
        assert "<script" not in out


# ------------------------------------------------------------------ other blocks
def test_quotes_tasks_rules_and_hard_breaks():
    out = to_html("> **quoted**\n> more\n\n- [ ] todo\n- [x] done\n\n---\n\nline one  \nline two\\\nthree")
    assert "<blockquote><p><strong>quoted</strong>\nmore</p></blockquote>" in out
    assert '<li class="md-task"><input type="checkbox" disabled> todo</li>' in out
    assert '<input type="checkbox" disabled checked> done' in out
    assert "<hr>" in out and out.count("<br>") == 2


def test_dash_rule_never_turns_a_paragraph_into_a_heading():
    out = to_html("Some text\n---\nmore")
    assert "<h2>" not in out and "<hr>" in out


def test_lists_interrupt_paragraphs_like_llm_output_expects():
    out = to_html("Steps:\n1. first\n2. second")
    assert out.startswith("<p>Steps:</p>") and out.count("<li>") == 2


def test_nul_bytes_and_crlf_are_normalised():
    out = to_html("a\x00b\r\nc\r\n\r\nd")
    assert "\x00" not in out and "\ufffd" in out and out.count("<p>") == 2


# ------------------------------------------------------------------ codefmt
SAMPLES = {
    "python": '@dataclass\nclass A(B):\n    def f(self, x=3):  # note\n        return f"{x}" if x == 3 else None\n"""doc\nstring"""\n',
    "js": "const f = async (a) => { // c\n  return `t ${a}` + 0x1F; }\nconsole.log(f(null))",
    "ts": "interface A { x: number }\n@Dec class B implements A {}",
    "bash": 'for f in *.txt; do echo "$f" ${HOME} # loop\ndone',
    "json": '{"a": [1, -2.5e3, true, null], "b": "s"}',
    "sql": "SELECT name, COUNT(*) FROM \"users\" WHERE age >= 18 -- adults\nGROUP BY name;",
}


def strip(markup):
    return html.unescape(re.sub(r"<[^>]+>", "", markup))


@pytest.mark.parametrize("lang", sorted(SAMPLES))
def test_highlight_round_trips_exactly_and_tags_tokens(lang):
    out = codefmt.highlight(SAMPLES[lang], lang)
    assert strip(out) == SAMPLES[lang]
    assert re.search(r'<span class="tok-(kw|key|str)">', out)
    assert set(re.findall(r'class="tok-(\w+)"', out)) <= set(codefmt.TOKEN_CLASSES)


def test_highlight_classes_specific_tokens():
    py = codefmt.highlight("def area(r):\n    return 3.14 * r ** 2  # pi\n", "py")
    assert '<span class="tok-kw">def</span> <span class="tok-fn">area</span>' in py
    assert '<span class="tok-num">3.14</span>' in py and '<span class="tok-com"># pi</span>' in py
    js = codefmt.highlight("let s = 'a'; // c", "javascript")
    assert "<span class=\"tok-str\">'a'</span>" in js and '<span class="tok-com">// c</span>' in js
    assert '<span class="tok-key">"k"</span>' in codefmt.highlight('{"k": 1}', "json")
    assert '<span class="tok-var">$HOME</span>' in codefmt.highlight("echo $HOME", "sh")


@pytest.mark.parametrize("lang", ["", None, "mermaid", "text", "brainfuck"])
def test_unknown_languages_fall_back_to_escaped_plain_text(lang):
    assert codefmt.highlight("<b>&</b>", lang) == "&lt;b&gt;&amp;&lt;/b&gt;"


def test_highlight_round_trips_random_input_in_every_language():
    rng = random.Random(7)
    alphabet = "abc def \"'`#/*-\n\\${}()[]0123.<>&@=;:"
    for lang in ("python", "javascript", "typescript", "bash", "json", "sql"):
        for _ in range(150):
            src = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 60)))
            assert strip(codefmt.highlight(src, lang)) == src


def test_fenced_code_uses_codefmt_and_drops_unsafe_language_names():
    out = to_html('```Python title="x"\nprint(1)\n```\n\n```"><script>\nx\n```')
    assert 'data-lang="Python"' in out and '<span class="tok-bi">print</span>' in out
    assert "<script" not in out and out.count("<pre") == 2


# ------------------------------------------------------------------ contracts
def _strings(node):
    if isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)
    elif isinstance(node, str):
        yield node


def test_statistics_contract_leaves_no_raw_math_dollar_and_no_math_error():
    data = json.loads((ROOT / "input/statistics/study_package.json").read_text(encoding="utf-8"))
    spans = errors = leftover = 0
    for text in _strings(data["units"]):
        out = to_html(text)
        spans += out.count("<math ")
        errors += out.count("md-math-error")
        visible = re.sub(r"<[^>]+>", "", re.sub(r"<annotation\b.*?</annotation>", "", out, flags=re.S))
        leftover += len(re.findall(r"\$(?!\d)", visible))  # a $ before a digit is a price
    assert spans > 2000 and errors == 0 and leftover == 0
