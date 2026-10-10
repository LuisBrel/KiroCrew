"""Build-time syntax highlighting (frozen interface F2). Stdlib only.

``highlight(code, lang) -> str`` returns the HTML that goes INSIDE ``<pre><code>``: every
character of ``code`` escaped, with recognised tokens wrapped in
``<span class="tok-...">``. Stripping the tags and unescaping gives back ``code`` exactly.

Languages: python, javascript, typescript, bash, json, sql (aliases in ``ALIASES``).
Any other or empty ``lang`` returns plain escaped text.

Token classes: ``tok-com`` comment, ``tok-str`` string, ``tok-num`` number, ``tok-kw``
keyword, ``tok-lit`` literal (True/null/...), ``tok-bi`` builtin, ``tok-fn`` function or
definition name, ``tok-dec`` decorator, ``tok-var`` shell variable, ``tok-key`` JSON key or
quoted SQL identifier.
"""
from __future__ import annotations

import html
import re

__all__ = ["highlight", "language", "ALIASES", "TOKEN_CLASSES"]

TOKEN_CLASSES = ("com", "str", "num", "kw", "lit", "bi", "fn", "dec", "var", "key")
ALIASES = {
    "python": "python", "py": "python", "python3": "python", "py3": "python", "pycon": "python",
    "ipython": "python",
    "javascript": "javascript", "js": "javascript", "jsx": "javascript", "mjs": "javascript",
    "cjs": "javascript", "node": "javascript",
    "typescript": "typescript", "ts": "typescript", "tsx": "typescript", "mts": "typescript",
    "bash": "bash", "sh": "bash", "shell": "bash", "zsh": "bash", "console": "bash",
    "shell-session": "bash", "shellsession": "bash",
    "json": "json", "jsonc": "json", "json5": "json",
    "sql": "sql", "sqlite": "sql", "postgresql": "sql", "postgres": "sql", "mysql": "sql",
    "psql": "sql", "tsql": "sql", "plsql": "sql",
}


def _words(text: str) -> str:
    return r"\b(?:" + "|".join(sorted(set(text.split()), key=len, reverse=True)) + r")\b"


_PY_KW = """and as assert async await break class continue def del elif else except finally
for from global if import in is lambda nonlocal not or pass raise return try while with
yield match case"""
_PY_BI = """print len range int str float list dict set tuple bool type isinstance issubclass
enumerate zip map filter sum min max abs open sorted reversed input round any all super
object iter next hasattr getattr setattr repr format divmod pow hash id vars dir slice
frozenset bytes bytearray callable chr ord hex bin oct staticmethod classmethod property
Exception ValueError TypeError KeyError IndexError AttributeError RuntimeError StopIteration
ZeroDivisionError NotImplementedError FileNotFoundError OSError ImportError self cls"""
_JS_KW = """break case catch class const continue debugger default delete do else export
extends finally for function if import in instanceof let new return super switch this throw
try typeof var void while with yield async await of static get set from as"""
_TS_KW = _JS_KW + """ interface type enum implements declare namespace abstract private
protected public readonly keyof infer is satisfies"""
_JS_BI = """console Math JSON Object Array String Number Boolean Promise Map Set WeakMap Date
Error RegExp Symbol BigInt window document globalThis require module exports process"""
_TS_BI = _JS_BI + " any unknown never number string boolean symbol bigint object void"
_SH_KW = """if then else elif fi for while until do done case esac in function select time
return exit export local readonly declare unset shift break continue source alias"""
_SH_BI = """echo cd ls cat grep sed awk printf read test pwd mkdir rmdir rm cp mv chmod chown
touch head tail sort uniq wc find xargs tar curl wget git python python3 pip pip3 npm node
sudo kill ps env which tee cut tr diff ssh scp make"""
_SQL_KW = """select from where and or not in is as join left right inner outer full cross on
group by order having limit offset insert into values update set delete create table view
index drop alter add column primary key foreign references distinct union all case when then
else end exists between like ilike asc desc with over partition returning default unique
check constraint if begin commit rollback transaction grant revoke truncate natural using"""
_SQL_BI = """count sum avg min max coalesce cast round lower upper length substr substring
trim now date extract nullif row_number rank dense_rank lag lead concat abs"""

_NUM = (r"(?<![\w.$])(?:0[xXbBoO][0-9a-fA-F_]+n?|\d[\d_]*(?:\.[\d_]*)?(?:[eE][+-]?\d+)?[jJn]?"
        r"|\.\d[\d_]*(?:[eE][+-]?\d+)?[jJ]?)")
_C_COMMENT = r"//[^\n]*|/\*[\s\S]*?(?:\*/|\Z)"
_JS_STR = r'"(?:\\.|[^"\\\n])*"?|\'(?:\\.|[^\'\\\n])*\'?|`(?:\\[\s\S]|[^`\\])*`?'
_FN = r"\b[A-Za-z_$][\w$]*(?=\s*\()"


def _rules(lang: str) -> list[tuple[str, str]]:
    if lang == "python":
        prefix = r"(?<![\w])(?:[rRbBuUfF]{1,2})?"
        return [
            ("com", r"#[^\n]*"),
            ("str", prefix + r'(?:"""[\s\S]*?(?:"""|\Z)|\'\'\'[\s\S]*?(?:\'\'\'|\Z))'),
            ("str", prefix + r'(?:"(?:\\.|[^"\\\n])*"?|\'(?:\\.|[^\'\\\n])*\'?)'),
            ("dec", r"(?<![\w)\]])@[A-Za-z_][\w.]*"),
            ("fn", r"(?<=\bdef )[A-Za-z_]\w*|(?<=\bclass )[A-Za-z_]\w*"),
            ("num", _NUM),
            ("lit", r"\b(?:True|False|None|Ellipsis|NotImplemented)\b"),
            ("kw", _words(_PY_KW)),
            ("bi", _words(_PY_BI) + r"(?!\s*=[^=])"),
            ("fn", r"\b[A-Za-z_]\w*(?=\s*\()"),
        ]
    if lang in ("javascript", "typescript"):
        ts = lang == "typescript"
        return [
            ("com", _C_COMMENT),
            ("str", _JS_STR),
            ("dec", r"(?<![\w)\]])@[A-Za-z_][\w.]*") if ts else ("dec", r"(?!x)x"),
            ("fn", r"(?<=\bfunction )[A-Za-z_$][\w$]*|(?<=\bclass )[A-Za-z_$][\w$]*"),
            ("num", _NUM),
            ("lit", r"\b(?:true|false|null|undefined|NaN|Infinity)\b"),
            ("kw", _words(_TS_KW if ts else _JS_KW)),
            ("bi", _words(_TS_BI if ts else _JS_BI)),
            ("fn", _FN),
        ]
    if lang == "bash":
        return [
            ("com", r"(?m)(?:^|(?<=[\s;|&(]))#[^\n]*"),
            ("str", r'"(?:\\[\s\S]|[^"\\])*"?|\'[^\']*\'?'),
            ("var", r"\$(?:\{[^}\n]*\}?|[A-Za-z_]\w*|[0-9@#?$!*-])"),
            ("num", r"(?<![\w.$/-])\d+(?:\.\d+)?(?![\w.])"),
            ("kw", _words(_SH_KW)),
            ("bi", r"(?<![\w./-])(?:" + "|".join(sorted(set(_SH_BI.split()), key=len, reverse=True))
             + r")(?![\w.-])"),
        ]
    if lang == "json":
        return [
            ("com", _C_COMMENT),
            ("key", r'"(?:\\.|[^"\\\n])*"(?=\s*:)'),
            ("str", r'"(?:\\.|[^"\\\n])*"?'),
            ("num", r"(?<![\w.])-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?(?![\w.])"),
            ("lit", r"\b(?:true|false|null)\b"),
        ]
    if lang == "sql":
        return [
            ("com", r"--[^\n]*|/\*[\s\S]*?(?:\*/|\Z)"),
            ("str", r"'(?:''|[^'])*'?"),
            ("key", r'"(?:""|[^"\n])*"?|`[^`\n]*`?|\[[^\]\n]*\]'),
            ("num", _NUM),
            ("lit", r"(?i)\b(?:null|true|false)\b"),
            ("bi", r"(?i)" + _words(_SQL_BI) + r"(?=\s*\()"),
            ("kw", r"(?i)" + _words(_SQL_KW)),
            ("fn", _FN),
        ]
    return []


_COMPILED: dict[str, re.Pattern | None] = {}


def language(lang: str | None) -> str | None:
    """Canonical language id for ``lang`` (an info-string word), or None for plain text."""
    if not lang:
        return None
    return ALIASES.get(str(lang).strip().lower().split()[0] if str(lang).strip() else "")


def _pattern(lang: str) -> re.Pattern | None:
    if lang not in _COMPILED:
        rules = _rules(lang)
        if not rules:
            _COMPILED[lang] = None
        else:
            parts = []
            for index, (cls, rx) in enumerate(rules):
                flags = ""
                body = rx
                for flag in ("(?i)", "(?m)"):
                    if body.startswith(flag):
                        flags += flag[2]
                        body = body[len(flag):]
                group = f"(?{flags}:{body})" if flags else f"(?:{body})"
                parts.append(f"(?P<{cls}_{index}>{group})")
            _COMPILED[lang] = re.compile("|".join(parts))
    return _COMPILED[lang]


def highlight(code: str, lang: str | None) -> str:
    """Escaped, token-classed HTML for ``code`` (no surrounding ``<pre>``/``<code>``)."""
    text = "" if code is None else str(code)
    canonical = language(lang)
    pattern = _pattern(canonical) if canonical else None
    if pattern is None:
        return html.escape(text, quote=False)
    out, cursor = [], 0
    for match in pattern.finditer(text):
        start, end = match.span()
        if end == start:
            continue
        if start > cursor:
            out.append(html.escape(text[cursor:start], quote=False))
        cls = match.lastgroup.split("_", 1)[0]
        out.append(f'<span class="tok-{cls}">{html.escape(match.group(), quote=False)}</span>')
        cursor = end
    out.append(html.escape(text[cursor:], quote=False))
    return "".join(out)
