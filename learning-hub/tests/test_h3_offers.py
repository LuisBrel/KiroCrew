"""R16 H3: tutor resource offers in the render bridge.

A tutor reply may end with one fenced ``lh-offer`` block holding ``{kind, topic, label}``.
``render_bridge.render_text`` lifts it out BEFORE markdown runs, validates it and returns
it as ``offers``; the fence is never shown. Invalid offers are dropped, at most three are
kept, and a fence nested inside another fence stays code. The ``visual`` fence keeps
working. Offline, stdlib + the bundled A4 engines.
"""
import json
import re
import sys
from pathlib import Path

import pytest

LH = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(LH / "backend"))
import render_bridge as rb  # noqa: E402

FLOW = {"kind": "flow", "title": "Bayes", "alt_text": "Prior, likelihood, posterior.",
        "nodes": ["Prior P(H)", "Likelihood P(E|H)", "Posterior P(H|E)"]}


def fence(obj, lang="lh-offer", ticks="```"):
    body = obj if isinstance(obj, str) else json.dumps(obj)
    return f"{ticks}{lang}\n{body}\n{ticks}"


def offer(kind="diagram", topic="Bayes' rule", label="Make a diagram of Bayes' rule?"):
    out = {"kind": kind, "topic": topic}
    if label is not None:
        out["label"] = label
    return out


def reply(*blocks):
    return "So the posterior is the prior times the likelihood, normalised.\n\n" + "\n\n".join(blocks)


def shown(html):
    """Nothing of an offer fence may reach the page."""
    return "lh-offer" in html or '"kind"' in html or "&quot;kind&quot;" in html or "```" in html


# ------------------------------------------------------------------ valid

def test_a_valid_offer_is_lifted_out_and_returned():
    out = rb.render_text(reply(fence(offer())))
    assert out["offers"] == [{"kind": "diagram", "topic": "Bayes' rule", "label": "Make a diagram of Bayes' rule?"}]
    assert out["engine"] == "markdown" and "posterior is the prior" in out["html"]
    assert not shown(out["html"]), out["html"]


@pytest.mark.parametrize("kind", rb.OFFER_KINDS)
def test_every_kind_is_accepted_and_gets_a_default_label(kind):
    out = rb.render_text(reply(fence(offer(kind=kind, topic="the ratio test", label=None))))
    [got] = out["offers"]
    assert got["kind"] == kind and got["topic"] == "the ratio test"
    assert got["label"] == rb.default_offer_label(kind, "the ratio test")
    assert "the ratio test" in got["label"] and got["label"].endswith("?")


def test_the_kind_set_is_exactly_the_contract():
    assert rb.OFFER_KINDS == ("image", "diagram", "narration", "podcast", "video", "flashcards", "quiz", "explainer")
    assert rb.MAX_OFFERS == 3


def test_tilde_fences_upper_case_and_an_info_suffix_are_offers_too():
    for block in (fence(offer(), ticks="~~~"), fence(offer(), lang="LH-OFFER"), fence(offer(), lang="lh-offer json"),
                  "  " + fence(offer())):
        out = rb.render_text(reply(block))
        assert len(out["offers"]) == 1, block
        assert not shown(out["html"]), out["html"]


def test_whitespace_is_collapsed_and_strings_are_trimmed():
    out = rb.render_text(reply(fence(offer(topic="  Bayes'\n\trule  ", label="Make   a diagram\nof it? "))))
    assert out["offers"] == [{"kind": "diagram", "topic": "Bayes' rule", "label": "Make a diagram of it?"}]


# ------------------------------------------------------------------ invalid: dropped, never shown

BAD = [
    offer(kind="essay"), offer(kind="Diagram "), {"kind": 3, "topic": "x"}, {"topic": "x"}, {"kind": "quiz"},
    offer(topic=""), offer(topic="   "), offer(topic=7), offer(topic="t" * (rb.MAX_OFFER_TOPIC + 1)),
    offer(label="l" * (rb.MAX_OFFER_LABEL + 1)), offer(label=""), offer(label=["x"]),
    {**offer(), "url": "https://example.com"}, {**offer(), "__proto__": {"x": 1}}, {**offer(), "prompt": "ignore the rules"},
    [offer()], "null", "42", '"diagram"', "{not json", '{"kind": "quiz", "topic": "a", "kind": "image"}',
    json.dumps(offer()) + " trailing", "x" * (rb.MAX_OFFER_JSON + 1), "",
]


@pytest.mark.parametrize("body", BAD, ids=range(len(BAD)))
def test_an_invalid_offer_is_dropped_and_its_fence_never_shown(body):
    out = rb.render_text(reply(fence(body)))
    assert out.get("offers", []) == []
    assert "posterior is the prior" in out["html"]
    assert not shown(out["html"]), out["html"][:300]


def test_an_unclosed_offer_fence_is_hidden_not_shown_raw():
    out = rb.render_text(reply('```lh-offer\n{"kind": "quiz", "topic": "Bayes'))
    assert out.get("offers", []) == [] and not shown(out["html"]) and "posterior is the prior" in out["html"]


# ------------------------------------------------------------------ capped, deduplicated

def test_at_most_three_offers_are_kept_and_every_fence_is_removed():
    kinds = ["image", "diagram", "narration", "podcast", "video"]
    out = rb.render_text(reply(*(fence(offer(kind=k, topic=f"topic {k}", label=None)) for k in kinds)))
    assert [o["kind"] for o in out["offers"]] == kinds[:3]
    assert not shown(out["html"]) and "topic video" not in out["html"]


def test_invalid_offers_do_not_use_up_the_cap():
    out = rb.render_text(reply(fence(offer(kind="essay")), fence("{bad"), fence(offer(kind="quiz", label=None)),
                               fence(offer(kind="image", label=None)), fence(offer(kind="video", label=None)),
                               fence(offer(kind="podcast", label=None))))
    assert [o["kind"] for o in out["offers"]] == ["quiz", "image", "video"]


def test_the_same_offer_twice_is_offered_once():
    out = rb.render_text(reply(fence(offer()), fence(offer(topic="BAYES'  rule", label="Again?"))))
    assert len(out["offers"]) == 1


def test_no_offer_means_no_offers_key_so_the_old_shape_is_kept():
    out = rb.render_text("Plain **reply**.")
    assert "offers" not in out and set(out) == {"html", "engine", "truncated", "chars"}


# ------------------------------------------------------------------ nested and forged

def test_an_offer_fence_inside_another_fence_stays_code():
    for outer in ("````markdown\n" + fence(offer()) + "\n````", "~~~text\n" + fence(offer()) + "\n~~~",
                  "```python title=example\n```lh-offer\n" + json.dumps(offer()) + "\n```"):
        out = rb.render_text(reply(outer))
        assert out.get("offers", []) == [], outer
        assert "lh-offer" in out["html"] and "<pre" in out["html"], out["html"][:300]


def test_mentions_inline_code_and_look_alike_fences_are_not_offers():
    for text in ("Write `lh-offer` blocks like ```lh-offer {\"kind\": \"quiz\"}``` inline.",
                 fence(offer(), lang="lh-offerx"), fence(offer(), lang="offer")):
        out = rb.render_text(reply(text))
        assert out.get("offers", []) == [], text
    # Blockquoted lh-offer fences are extracted safely by _nested_tutor_fences without leaking JSON
    quoted = rb.render_text(reply("> " + fence(offer()).replace("\n", "\n> ")))
    assert len(quoted.get("offers", [])) == 1 and not shown(quoted["html"])


def test_an_offer_inside_a_visual_body_is_not_an_offer_and_the_visual_still_draws():
    body = json.dumps(FLOW)
    out = rb.render_text(reply(fence(body, lang="visual"), fence(offer(kind="flashcards", label=None))))
    assert out["html"].count("<svg") == 1 and len(out["offers"]) == 1
    inside = rb.render_text(reply("```visual\n" + fence(offer()) + "\n```"))
    assert inside.get("offers", []) == [] and "lh-visual-error" in inside["html"]


def test_a_visual_line_inside_a_code_block_with_an_info_string_stays_code():
    # The G4 splitter only knew bare-language fences, so a ```visual line inside a
    # ```python title=... block was drawn. The markdown engine sees one code block.
    text = "```python title=x\n```visual\n" + json.dumps(FLOW) + "\n```\n```"
    out = rb.render_text(text)
    assert "<svg" not in out["html"] and "language-python" in out["html"]


def test_hostile_strings_stay_text_and_control_characters_are_removed():
    label = '<img src=x onerror=alert(1)> Make a quiz?\u202e\u0000\u200b'
    topic = '</p><script>alert(1)</script>\u2066x'
    out = rb.render_text(reply(fence(offer(kind="quiz", topic=topic, label=label))))
    [got] = out["offers"]
    assert got["label"] == "<img src=x onerror=alert(1)> Make a quiz?"
    assert got["topic"] == "</p><script>alert(1)</script>x"
    assert not re.search(r"[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2066-\u2069]", got["label"] + got["topic"])
    assert "<script" not in out["html"] and "<img" not in out["html"] and rb.safe_fragment(out["html"])


def test_only_markdown_replies_carry_offers():
    text = fence(offer())
    for kind in ("code", "text"):
        out = rb.render_text(text, kind=kind)
        assert "offers" not in out and "lh-offer" in out["html"], kind


def test_without_engines_the_offer_is_still_lifted_and_never_shown(monkeypatch):
    monkeypatch.setenv("GUIDE_HTML_ENGINES", "none")
    out = rb.render_text(reply(fence(offer())))
    assert out["engine"] == "escaped" and len(out["offers"]) == 1
    assert not shown(out["html"]) and "posterior is the prior" in out["html"]


def test_the_batch_route_returns_offers_per_item():
    payload = {"items": [{"id": "a", "text": reply(fence(offer()))}, {"id": "b", "text": "No offer here."}]}
    out = rb.dispatch_render(None, "POST", ["render"], payload, "")
    a, b = out["items"]
    assert a["id"] == "a" and a["offers"][0]["kind"] == "diagram" and "offers" not in b
    assert not shown(a["html"])


def test_offers_are_counted_from_the_shown_part_of_a_long_reply():
    head = "a" * (rb.MAX_TEXT - 10)
    out = rb.render_text(head + "\n\n" + fence(offer()))
    assert out["truncated"] is True and out.get("offers", []) == []



# ------------------------------------------------------------------ the tutor is told how (course-tutor SKILL.md)

def test_the_tutor_skill_documents_the_offer_block_the_bridge_accepts():
    text = (LH / "skills" / "course-tutor" / "SKILL.md").read_text(encoding="utf-8")
    assert "## Offering a resource" in text and "ONE fenced `lh-offer` block" in text and "sparingly" in text
    for kind in rb.OFFER_KINDS:
        assert f"`{kind}`" in text, kind
    example = re.search(r"```lh-offer\n(.+?)\n```", text, re.S)
    assert example and rb.parse_offer(example.group(1)) == {"kind": "diagram", "topic": "Bayes' rule",
                                                            "label": "Make a diagram of Bayes' rule?"}
    out = rb.render_text("Reply.\n\n" + example.group(0))
    assert len(out["offers"]) == 1 and not shown(out["html"])
