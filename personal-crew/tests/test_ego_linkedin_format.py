"""LinkedIn formatting end to end, offline: format_post.py, the composer readback check, lint alignment.

No browser, no Ego Lite, no network, no LinkedIn. composer_readback.js runs in Node against a
fake DOM when Node is installed and is skipped otherwise. Every failure listed in
references/linkedin/formatting.md section 8 (Q1-Q21) has a test_qN_ case here.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "vendor-skills" / "ego-browser"
TOOLS = SKILL / "tools" / "linkedin"
DESK = SKILL / "references" / "linkedin"
FORMATTING = DESK / "formatting.md"
READBACK_JS = TOOLS / "composer_readback.js"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fp = load(TOOLS / "format_post.py", "pc_format_post")
lp = load(TOOLS / "lint_post.py", "pc_lint_post_fmt")


def styled(text: str, style: int) -> str:
    return "".join(fp.style_char(ch, style) for ch in text)


def B(text: str) -> str:
    return styled(text, fp.BOLD)


def I(text: str) -> str:
    return styled(text, fp.ITALIC)


def BI(text: str) -> str:
    return styled(text, fp.BOLD | fp.ITALIC)


def fmt(source: str, surface: str = "post") -> str:
    return fp.format_text(source, surface).text


def cli(*argv, timeout=60):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, "-B", str(TOOLS / "format_post.py"), *map(str, argv)], cwd=SKILL,
                          env=env, capture_output=True, text=True, encoding="utf-8", timeout=timeout)


SAME = object()
# (case, source, expected formatted text). SAME means the text must come out unchanged.
GOLDEN = [
    ("bold", "Hi **there** you", "Hi " + B("there") + " you"),
    ("italic", "an *aside* here", "an " + I("aside") + " here"),
    ("bold-italic", "***both*** now", BI("both") + " now"),
    ("italic inside bold", "**a *b* c**", B("a ") + BI("b") + B(" c")),
    ("bold digits", "**v2.0 in 30**", B("v2.0 in 30")),
    ("italic digits stay plain", "*3 weeks*", "3 " + I("weeks")),
    ("bold-italic digits use bold digits", "***42***", B("42")),
    ("accents fall back plain", "**acción café über niño**", B("acción café über niño")),
    ("paragraphs kept", "One.\n\nTwo.", SAME),
    ("single line break kept", "line one\nline two", SAME),
    ("blank-line runs collapse", "a\n\n\n\nb", "a\n\nb"),
    ("leading and trailing blank lines dropped", "\n\n a\n\n", "a"),
    ("trailing spaces and tabs stripped", "a  \t\nb\t", "a\nb"),
    ("tab inside a line", "a\tb", "a b"),
    ("CRLF and CR", "a\r\n\r\nb\rc", "a\n\nb\nc"),
    ("Unicode line and paragraph separators", "a\u2029b\u2028c", "a\nb\nc"),
    ("two-space indent", "  quoted", "\u2003quoted"),
    ("tab indent", "\tquoted", "\u2003quoted"),
    ("nested bullet", "- top\n    - nested", "- top\n\u2003\u2003- nested"),
    ("single leading space dropped", " text", "text"),
    ("bullets normalised", "* one\n+ two\n- three", "- one\n- two\n- three"),
    ("asterisk bullets are not italic", "* item one\n* item two", "- item one\n- item two"),
    ("bullet with bold", "* **key** point", "- " + B("key") + " point"),
    ("numbered kept", "1. a\n2) b", "1. a\n2. b"),
    ("heading becomes a bold line", "# Big news\n\nBody", B("Big news") + "\n\nBody"),
    ("deep heading", "### Small", B("Small")),
    ("hashtag line is not a heading", "#AI #LLM", SAME),
    ("URL with _ and * untouched", "see https://ex.com/a_b*c*d_e and **go**", "see https://ex.com/a_b*c*d_e and " + B("go")),
    ("URL trailing period stays text", "at https://ex.com/x. Then", SAME),
    ("URL inside bold stays plain", "**read https://ex.com/a now**", B("read ") + "https://ex.com/a" + B(" now")),
    ("www URL", "www.ex.com/*x* ok", SAME),
    ("e-mail untouched", "write first_last@ex.com *now*", "write first_last@ex.com " + I("now")),
    ("hashtags untouched", "#snake_case_tag and #Año", SAME),
    ("bold hashtag stays plain", "**#AI**", "#AI"),
    ("mention untouched", "thanks @jane_doe *really*", "thanks @jane_doe " + I("really")),
    ("inline code untouched", "run `a**b**c` now", SAME),
    ("emoji untouched", "ship 🚀 **now** 👨‍👩‍👧 ok", "ship 🚀 " + B("now") + " 👨‍👩‍👧 ok"),
    ("emoji modifiers untouched", "❤️ 👍🏽 🇪🇸", SAME),
    ("multiplication is not italic", "2 * 3 * 4 and 2*3*4", SAME),
    ("unpaired markers stay per line", "**open\n\nclose**", SAME),
    ("non-breaking space", "#A\u00a0#B", "#A #B"),
    ("zero-width characters", "a\u200bb\ufeff", "ab"),
    ("NFC", "cafe\u0301", "café"),
    ("curly quotes kept", "“quoted” and ‘single’", SAME),
]


class GoldenTests(unittest.TestCase):
    def test_golden_table(self) -> None:
        for case, source, expected in GOLDEN:
            with self.subTest(case):
                self.assertEqual(fmt(source), source if expected is SAME else expected)

    def test_formatting_twice_equals_once(self) -> None:
        for case, source, _ in GOLDEN:
            with self.subTest(case):
                once = fmt(source)
                self.assertEqual(fmt(once), once)

    def test_round_trip_back_to_plain_letters(self) -> None:
        for source, plain in (("Hi **there** *you* ***all***", "Hi there you all"),
                              ("# Head\n\n**v2.0** shipped", "Head\n\nv2.0 shipped"),
                              ("**acción** *café*", "acción café")):
            self.assertEqual(unicodedata.normalize("NFKC", fmt(source)), plain)

    def test_allowed_styled_input_is_accepted(self) -> None:
        res = fp.format_text(B("ready") + " set " + I("go"))
        self.assertEqual(res.errors, [])
        self.assertEqual((res.stats["styled_runs"], res.stats["styled_chars"]), (2, 7))


class QuirkTests(unittest.TestCase):
    """formatting.md section 8, one case per row."""

    def test_q1_markdown_converted_and_leftovers_fail_lint(self) -> None:
        raw = "The price fell to $0.55 per million tokens, **measured** on 2026-07-20."
        fired = lambda text: {f.rule_id for f in lp.lint(text)[1]}
        self.assertIn("FMT001", fired(raw))
        self.assertFalse({"FMT001", "FMT006"} & fired(fmt(raw)))

    def test_q2_styling_lost_is_caught(self) -> None:
        expected = fmt("**Bold** hook\n\nBody")
        ok, report = fp.verify(expected, {"source": "dom", "blocks": ["Bold hook", "", "Body"], "quillText": None})
        self.assertFalse(ok)
        self.assertIn("styled letters changed or were lost", report[0])

    def test_q3_collapsed_blank_lines_are_caught(self) -> None:
        expected = "One.\n\nTwo.\n\nThree."
        single_paste = {"source": "quill", "quillText": "One.\nTwo.\nThree.\n", "blocks": ["One.", "Two.", "Three."]}
        ok, report = fp.verify(expected, single_paste)
        self.assertFalse(ok)
        self.assertIn("blank lines collapsed", "\n".join(report))

    def test_q4_blank_runs_collapse_and_extra_lines_are_caught(self) -> None:
        self.assertEqual(fmt("a\n\n\n\nb"), "a\n\nb")
        ok, report = fp.verify("a\n\nb", {"source": "dom", "blocks": ["a", "", "", "b"]})
        self.assertFalse(ok)
        self.assertIn("extra blank lines", report[0])

    def test_q5_readback_script_is_read_only(self) -> None:
        js = READBACK_JS.read_text(encoding="utf-8")
        writes = re.compile(r"innerHTML\s*=|textContent\s*=|innerText\s*=|outerHTML|execCommand|setContents|"
                            r"insertText|dispatchEvent|\.value\s*=|appendChild|removeChild|\.remove\(")
        self.assertIsNone(writes.search(js), writes.search(js))
        for path in DESK.rglob("*.md"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("setContents(new Delta", text, path.name)
        self.assertIn("**Never write the post through `page.evaluate`**", FORMATTING.read_text(encoding="utf-8"))

    def test_q6_output_never_carries_regex_backreferences(self) -> None:
        for case, source, _ in GOLDEN:
            with self.subTest(case):
                self.assertNotRegex(fmt(source), r"\\[0-9]")
        self.assertEqual(sorted(p.name for p in TOOLS.glob("*.js")), ["composer_readback.js"])

    def test_q7_paste_html_keeps_every_line(self) -> None:
        self.assertEqual(fp.paste_html("a\nb\n\nc <&>"), "<p>a</p><p>b</p><p><br></p><p>c &lt;&amp;&gt;</p>")

    def test_q8_asterisk_bullets_are_not_italic(self) -> None:
        out = fmt("* first item\n* second item")
        self.assertEqual(unicodedata.normalize("NFKC", out), out)

    def test_q9_unpaired_markers_never_span_lines(self) -> None:
        res = fp.format_text("**open line\nnext line**")
        self.assertEqual(res.text, "**open line\nnext line**")
        self.assertTrue(any("unpaired" in w for w in res.warnings))

    def test_q10_swallowed_first_character_is_caught(self) -> None:
        ok, report = fp.verify("The new agent", {"source": "dom", "blocks": ["he new agent"]})
        self.assertFalse(ok)
        self.assertIn("first character swallowed", report[0])
        self.assertIn("document.activeElement?.closest(\".ql-editor\")", FORMATTING.read_text(encoding="utf-8"))

    def test_q11_invisibles_are_cleaned_and_caught(self) -> None:
        res = fp.format_text("#A\u00a0#B\u200b")
        self.assertEqual(res.text, "#A #B")
        self.assertEqual(len(res.warnings), 2)
        ok, report = fp.verify("#A #B", {"source": "dom", "blocks": ["#A\u00a0#B"]})
        self.assertFalse(ok)
        self.assertIn("invisible or non-breaking", report[0])

    def test_q12_line_endings_normalised_both_sides(self) -> None:
        self.assertEqual(fmt("a\r\nb\u2029c"), "a\nb\nc")
        ok, _ = fp.verify("a\nb\n\nc", {"source": "quill", "quillText": "a\r\nb\u2029\r\nc\n", "blocks": None})
        self.assertTrue(ok)

    def test_q13_trailing_whitespace_stripped(self) -> None:
        self.assertEqual(fmt("a \t \nb  "), "a\nb")

    def test_q14_indentation_becomes_em_spaces(self) -> None:
        self.assertEqual(fmt("  a\n    b\n\t\t\tc\n        d"), "\u2003a\n\u2003\u2003b\n\u2003\u2003\u2003c\n\u2003\u2003\u2003d")

    def test_q15_lengths_count_utf16(self) -> None:
        for text, units in (("a", 1), (B("a"), 2), ("é", 1), ("👍", 2), ("👍🏽", 4), ("🇪🇸", 4), ("\n", 1)):
            self.assertEqual(fp.utf16_len(text), units, text)
        self.assertEqual(fp.format_text(B("a") * 1500).errors, [])
        over = fp.format_text(B("a") * 1501)
        self.assertEqual(len(over.errors), 1)
        self.assertIn("3002 UTF-16 units is over the post limit of 3000", over.errors[0])
        for surface, limit in fp.SURFACES.items():
            with self.subTest(surface):
                self.assertEqual(fp.format_text("x" * limit, surface).errors, [])
                self.assertEqual(len(fp.format_text("x" * (limit + 1), surface).errors), 1)
        fired = {f.rule_id for f in lp.lint("Measured on 2026-07-20 vs before. " + "x" * 2960 + B("a") * 5)[1]}
        self.assertIn("FMT004", fired)

    def test_q16_fold_warnings(self) -> None:
        body = "\n\n" + "Body sentence here. " * 20
        self.assertFalse([w for w in fp.format_text("Short hook." + body).warnings if "fold" in w])
        mobile = [w for w in fp.format_text("x" * 141 + body).warnings if "fold" in w]
        self.assertEqual(len(mobile), 1)
        self.assertIn("mobile fold", mobile[0])
        self.assertNotIn("desktop", mobile[0])
        self.assertIn("desktop fold", [w for w in fp.format_text("x" * 211 + body).warnings if "fold" in w][0])
        self.assertTrue(any("spans 4 lines" in w for w in fp.format_text("a\nb\nc\nd" + body).warnings))
        self.assertFalse([w for w in fp.format_text("x" * 139).warnings if "fold" in w])

    def test_q17_trailing_tag_space_is_ignored_by_verify(self) -> None:
        ok, _ = fp.verify("Close.\n#AI #LLM", {"source": "dom", "blocks": ["Close.", "#AI #LLM "]})
        self.assertTrue(ok)
        self.assertIn('if (/[#@][^\\s#@]+$/.test(line)) await page.keyboard.insertText(" ");',
                      FORMATTING.read_text(encoding="utf-8"))

    def test_q18_settle_wait_before_readback(self) -> None:
        text = FORMATTING.read_text(encoding="utf-8")
        self.assertLess(text.index("await page.waitForTimeout(2_000);"),
                        text.index("composer_readback.js\", \"utf8\"));"))

    def test_q19_out_file_is_exact_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src, out, page = Path(tmp) / "d.md", Path(tmp) / "drafts" / "d.txt", Path(tmp) / "tmp" / "p.html"
            src.write_bytes("**Hook** — dash 🚀\r\n\r\nBody\r\n".encode("utf-8"))
            proc = cli(src, "--out", out, "--html", page)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            data = out.read_bytes()
            self.assertEqual(data.decode("utf-8"), B("Hook") + " — dash 🚀\n\nBody")
            self.assertFalse(data.startswith(b"\xef\xbb\xbf") or b"\r" in data or data.endswith(b"\n"))
            self.assertEqual(page.read_text(encoding="utf-8"), fp.paste_html(data.decode("utf-8")))
            self.assertIn("wrote", proc.stdout)

    def test_q20_accents_fall_back_plain(self) -> None:
        res = fp.format_text("**acción café über niño**")
        self.assertEqual(res.fallback, ["ó", "é", "ü", "ñ"])
        self.assertTrue(all(ch in res.text for ch in "óéüñ"))
        self.assertTrue(any("left plain inside a styled run: ó é ü ñ" in w for w in res.warnings))

    def test_q21_urls_tags_mentions_code_are_protected(self) -> None:
        for source in ("https://ex.com/a_b*c*", "www.ex.com/**x**", "`**x**`", "#tag_x_y", "@a_b_c", "me_x@ex.com",
                       "(see https://ex.com/a_(b)_c)"):
            with self.subTest(source):
                self.assertEqual(fmt(source), source)

    def test_every_quirk_has_a_case(self) -> None:
        rows = sorted({int(n) for n in re.findall(r"^\| Q(\d+) \|", FORMATTING.read_text(encoding="utf-8"), re.M)})
        self.assertEqual(rows, list(range(1, 22)))
        names = {name for name in dir(QuirkTests) if name.startswith("test_q")}
        for n in rows:
            self.assertTrue(any(name.startswith(f"test_q{n}_") for name in names), f"Q{n}")


class FontAndBudgetTests(unittest.TestCase):
    REFUSED = {
        "serif bold": "\U0001d413ext", "script": "\U0001d4b6bc", "fraktur": "\U0001d51ex",
        "double-struck": "\u211d and \U0001d552", "monospace": "\U0001d670x", "small caps": "\u1d00\u0299\u1d04",
        "circled or enclosed letters": "\u24b6", "fullwidth letters": "\uff21\uff22",
        "combining strike-through": "s\u0336t", "combining underline": "u\u0332",
        "plain sans-serif look-alike": "\U0001d5a0",
    }

    def test_only_the_allow_list_passes(self) -> None:
        for kind, sample in self.REFUSED.items():
            with self.subTest(kind):
                errors = fp.format_text("Text " + sample).errors
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(f"font not allowed: {kind}", errors[0])
                self.assertIn("only sans-serif bold, italic and bold-italic", errors[0])
        self.assertEqual(fp.format_text(B("ok") + I("ok") + BI("ok") + B("123")).errors, [])

    def test_refused_cli_exits_4_and_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp) / "d.md", Path(tmp) / "d.txt"
            src.write_text("Fancy \U0001d4c8\U0001d4b8\U0001d4c7\U0001d4be\U0001d4c5\U0001d4c9", encoding="utf-8")
            proc = cli(src, "--out", out)
            self.assertEqual(proc.returncode, 4)
            self.assertIn("font not allowed: script", proc.stderr)
            self.assertFalse(out.exists())
            src.write_text("", encoding="utf-8")
            self.assertEqual(cli(src, "--out", out).returncode, 4)

    def test_use_sparingly_budget(self) -> None:
        three = "**a** one **b** two **c** three"
        four = three + " **d** four"
        self.assertFalse([w for w in fp.format_text(three).warnings if "budget" in w])
        self.assertTrue([w for w in fp.format_text(four).warnings if "budget" in w])
        self.assertTrue([w for w in fp.format_text("**" + "a" * 81 + "**").warnings if "budget" in w])
        base = "The price is $0.55 per million tokens vs $0.11, measured on 2026-07-20. "
        fired = lambda text: {f.rule_id for f in lp.lint(base + fmt(text))[1]}
        self.assertNotIn("FMT006", fired(three))
        self.assertIn("FMT006", fired(four))

    def test_styled_tokens_are_flagged(self) -> None:
        res = fp.format_text("#" + B("AI"))
        self.assertTrue(any("not match search" in w for w in res.warnings))


class ReadbackTests(unittest.TestCase):
    EXPECTED = "Hook " + B("x") + "\n\na\nb\nend"

    def test_match_through_model_and_dom(self) -> None:
        data = {"source": "quill", "quillText": self.EXPECTED + "\n", "blocks": ["Hook " + B("x"), "", "a", "b", "end"]}
        self.assertEqual(fp.verify(self.EXPECTED, data), (True, ["quill: MATCH", "dom: MATCH"]))

    def test_allowlist_only(self) -> None:
        nfd = unicodedata.normalize("NFD", "café")
        self.assertTrue(fp.verify("café x\n\ny", {"source": "dom", "blocks": [nfd + " x  ", "", "y", "", ""]})[0])
        for got, reason in ((["Hook x", "", "a", "b", "end"], "styled letters"),
                            (["Hook " + B("x"), "", "a", "b"], "truncated"),
                            ([], "composer is empty"),
                            (["\u201cHook\u201d"], "text differs")):
            ok, report = fp.verify(self.EXPECTED if reason != "text differs" else '"Hook"', {"source": "dom", "blocks": got})
            self.assertFalse(ok)
            self.assertIn(reason, report[0])

    def test_model_and_dom_must_both_match(self) -> None:
        data = {"source": "quill", "quillText": self.EXPECTED, "blocks": ["Hook " + B("x"), "a", "b", "end"]}
        ok, report = fp.verify(self.EXPECTED, data)
        self.assertFalse(ok)
        self.assertEqual(report[0], "quill: MATCH")

    def test_no_composer(self) -> None:
        ok, report = fp.verify("x", {"source": "none", "editors": 0, "quillText": None, "blocks": []})
        self.assertFalse(ok)
        self.assertIn("composer was not found", report[0])

    def test_cli_exit_codes_and_plain_text_readback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            exp, good, bad = Path(tmp) / "e.txt", Path(tmp) / "r.json", Path(tmp) / "r.txt"
            exp.write_text("One\n\nTwo", encoding="utf-8")
            good.write_text(json.dumps({"source": "dom", "blocks": ["One", "", "Two"]}), encoding="utf-8")
            bad.write_text("One\nTwo", encoding="utf-8")
            match, mismatch = cli("--verify", exp, "--readback", good), cli("--verify", exp, "--readback", bad)
            self.assertEqual((match.returncode, match.stdout.splitlines()[0]), (0, "MATCH"))
            self.assertEqual(mismatch.returncode, 3)
            self.assertIn("do not publish", mismatch.stdout)
            self.assertIn("blank lines collapsed", mismatch.stdout)

    def test_line_by_line_insert_model_round_trips(self) -> None:
        # M1 in formatting.md section 6 against a minimal editor model: insertText fills the
        # current block, Enter starts a new one, so the readback equals the formatted text.
        for case, source, _ in GOLDEN:
            text = fmt(source)
            if not text:
                continue
            blocks = [""]
            for i, line in enumerate(text.split("\n")):
                blocks[-1] += line
                if i < len(text.split("\n")) - 1:
                    blocks.append("")
            with self.subTest(case):
                self.assertTrue(fp.verify(text, {"source": "dom", "blocks": blocks})[0])


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class ReadbackScriptTests(unittest.TestCase):
    HARNESS = r"""
const fs = require("fs");
const text = (v) => ({ nodeType: 3, nodeName: "#text", nodeValue: v, childNodes: [] });
const br = () => ({ nodeType: 1, nodeName: "BR", childNodes: [] });
const el = (name, kids) => ({ nodeType: 1, nodeName: name, childNodes: kids, children: kids.filter((k) => k.nodeType === 1) });
const mode = process.argv[2];
const editor = el("DIV", [el("P", [text("Hook "), el("STRONG", [text("x")])]), el("P", [br()]),
                          el("P", [text("a"), br(), text("b")]), el("P", [text("end"), br()])]);
const container = { __quill: { getText: () => "Hook x\n\na\nb\nend\n" } };
editor.classList = { contains: () => false };
editor.closest = (sel) => (sel === ".ql-editor" ? editor : sel === ".ql-container" ? container : null);
const other = el("DIV", []);
other.closest = () => null;
global.document = mode === "none" ? { querySelectorAll: () => [], activeElement: null }
  : mode === "ambiguous" ? { querySelectorAll: () => [editor, other], activeElement: null }
  : { querySelectorAll: () => [editor, other], activeElement: editor };
process.stdout.write(JSON.stringify(eval(fs.readFileSync(process.argv[1], "utf8"))));
"""

    def run_js(self, mode: str) -> dict:
        proc = subprocess.run(["node", "-e", self.HARNESS, str(READBACK_JS), mode], capture_output=True,
                              text=True, encoding="utf-8", timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_blocks_model_and_verify(self) -> None:
        data = self.run_js("focused")
        self.assertEqual(data["blocks"], ["Hook x", "", "a\nb", "end"])
        self.assertEqual(data["source"], "quill")
        self.assertEqual(fp.verify("Hook x\n\na\nb\nend", data), (True, ["quill: MATCH", "dom: MATCH"]))

    def test_no_or_ambiguous_editor(self) -> None:
        self.assertEqual(self.run_js("none")["source"], "none")
        self.assertEqual(self.run_js("ambiguous")["source"], "ambiguous")
        self.assertFalse(fp.verify("x", self.run_js("ambiguous"))[0])


class PreviewAndDocsTests(unittest.TestCase):
    def test_preview_shows_the_exact_text(self) -> None:
        res = fp.format_text("**Hook** here\n\n  indented")
        out = fp.preview(res)
        begin = out.index("----- exact text to insert (everything between the two marker lines) -----\n")
        body = out[begin:].split("\n", 1)[1]
        self.assertTrue(body.startswith(res.text + "\n----- end -----"))
        self.assertIn("  3 | <U+2003>indented", out)
        self.assertIn("  2 | (blank)", out)
        self.assertIn("UTF-16 units", out)

    def test_json_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "d.md"
            src.write_text("**Hi** there", encoding="utf-8")
            data = json.loads(cli(src, "--json", "--surface", "comment").stdout)
        self.assertEqual((data["surface"], data["limit"], data["utf16"], data["styled_runs"]), ("comment", 1250, 10, 1))

    def test_flow_is_documented_in_order(self) -> None:
        text = FORMATTING.read_text(encoding="utf-8")
        steps = ["1. **Write**", "2. **Format and preview.**", "3. **Lint**", "4. **Approve the text.**",
                 "5. **Insert**", "6. **Read back and verify**", "7. **Approve the post.**"]
        self.assertEqual([text.index(s) for s in steps], sorted(text.index(s) for s in steps))
        for needle in ("await page.keyboard.insertText(line);", 'await page.keyboard.press("Enter");',
                       "await page.keyboard.paste({ text, html });", "--verify", "Use sparingly.",
                       "https://www.linkedin.com/help/linkedin/answer/a528176/"):
            self.assertIn(needle, text)

    def test_router_and_browser_ops_point_at_the_flow(self) -> None:
        router = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        section = router[router.index("## 8. LinkedIn"):router.index("## References")]
        self.assertIn("- Post text: `references/linkedin/formatting.md` (format, insert, read back).", section)
        ops = (DESK / "browser-ops.md").read_text(encoding="utf-8")
        self.assertIn("`references/linkedin/formatting.md` §6", ops)
        self.assertIn("| `TYPE h, text` (composer) | line by line: `await page.keyboard.insertText(line)`", ops)
        self.assertIn("format_post.py --verify", ops)
        self.assertNotIn("await page.keyboard.paste(text);", ops)


if __name__ == "__main__":
    unittest.main()
