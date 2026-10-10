"""Programming views (Python; hybrid course type).

* Execution labs read as a drill: 1 read the program, 2 predict, 3 run, 4 compare with the expected
  output (folded until you have predicted), 5 change one thing.  Code blocks get a Copy button.
* Master path (the old Python master guide, P4, folded in as a view of the same file): the page's
  View switch shows only the course skeleton -- unit goals, each lesson's focus box, knowledge gates,
  projects and the "Build it" implementation labs -- with the programme roadmap opened.
"""

from __future__ import annotations

from . import guide_view, methods, view
from .common import add_class, data, ends, title_text, view_has

_MASTER_TITLES = {"Knowledge gate", "Projects", "Build it"}


def _qa_parts(q, ctx) -> tuple[str, str]:
    d = data(q)
    question = ctx.leaf(d.get("question"), "span", "q") if d.get("question") else ""
    return question, ctx.blocks(d.get("answer"))


@view("lab", "programming")
def lab(b, ctx):
    d = data(b)
    checks = d.get("checks") or []
    predict = next((c for c in checks if c.get("kind") == "qa" and ends(data(c).get("question"), "/prediction")), None)
    if predict is None:
        return None
    modify = next((c for c in checks if c.get("kind") == "qa" and ends(data(c).get("question"), "/modify")), None)
    others = [c for c in checks if c is not predict and c is not modify]
    code = d.get("code") or []
    run = [c for c in code if ends(c, "/run_command")]
    program = [c for c in code if c not in run]
    steps = []
    if program:
        steps.append(('read', 'Read the program', "".join(ctx.codeblock(c) for c in program)))
    q, ans = _qa_parts(predict, ctx)
    steps.append(("predict", "Predict before you run it", f'<div class="qline">{q}</div>'))
    run_html = "".join(ctx.codeblock(c) for c in run) or '<p class="hint-run">Run the program above.</p>'
    steps.append(("run", "Run it", run_html))
    steps.append(("compare", "Compare",
                  (f'<details class="answer"><summary>Expected output</summary>{ans}</details>' if ans else "")
                  + methods.lab_status(b, ctx)))
    if modify is not None:
        mq, mans = _qa_parts(modify, ctx)
        fold = f'<details class="answer"><summary>Answer</summary>{mans}</details>' if mans else ""
        steps.append(("modify", "Change one thing", f'<div class="qline">{mq}</div>{fold}'))
    lis = "".join(f'<li class="ls-{k}"><p class="ls-h">{h}</p>{body}</li>' for k, h, body in steps)
    return (f'<div class="lab lab-drill"><p class="labkind">Run it</p>{ctx.leaf(d.get("title"), "h5")}'
            f'{ctx.blocks(d.get("body"))}<ol class="lab-steps">{lis}</ol>{ctx.blocks(others)}'
            f'{ctx.blocks(d.get("more"))}</div>')


def _master(b) -> bool:
    d = data(b)
    name = title_text(d.get("title") or d.get("label"))
    return name in _MASTER_TITLES or d.get("lab_kind") == "implementation_labs"


@view("list", "programming")
def master_list(b, ctx):
    if not _master(b):
        return None
    out = ctx.builtin(b)
    return add_class(out, "v-ms") if out else out


@view("group", "programming")
def master_group(b, ctx):
    if not _master(b):
        return None
    out = ctx.builtin(b)
    return add_class(out, "v-ms") if out else out


@view("records", "programming")
def master_records(b, ctx):
    if not _master(b):
        return None
    out = ctx.builtin(b)
    return add_class(out, "v-ms") if out else out


@view("practice", "programming")
def master_practice(b, ctx):
    if not _master(b):
        return None
    out = ctx.builtin(b)
    return add_class(out, "v-ms") if out else out


def _has_labs(v) -> bool:
    return view_has(v, lambda b: b["kind"] == "lab" and data(b).get("lab_kind") == "execution_labs")


guide_view("master", "Master path", "programming", test=_has_labs)
