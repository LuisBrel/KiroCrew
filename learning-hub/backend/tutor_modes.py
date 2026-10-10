"""Tutor modes for one learner turn (R17 K9, gap G2): ``default`` and ``debate``.

The learner picks a mode in the composer; the browser sends it with that one message and
``gateway_routes.send`` frames the turn with ``frame(mode)``. ``default`` adds nothing, so a
normal turn is framed exactly as before. ``debate`` adds the stance contract: the tutor takes
a side, the learner argues back, the tutor counters, and the debate ends with a verdict on the
learner's reasoning. Its reply carries one fenced ``lh-debate`` block that
``render_bridge`` draws as cards. Stdlib only; importable both as ``tutor_modes`` (the app
server) and as a sibling of ``gateway_routes`` (the host route package).
"""
from __future__ import annotations

DEFAULT = "default"
MODES = (DEFAULT, "debate")

DEBATE_CONTRACT = """Debate mode: the learner chose to debate this message with you. Teach by arguing, not by lecturing.
1. Take ONE clear position on the learner's question or claim and defend it with this course's own definitions, results and examples. When the course settles the question, take the side it supports: never defend a claim the course shows is false.
2. State the strongest case for the other side fairly, as a capable student would argue it.
3. When the learner argues back, answer their actual argument first, in prose: name the step that holds and the step that fails. Concede a point only when their reasoning earns it, and say what earned it. Never give in to a weak argument to be agreeable.
4. Keep each round short. After at most three rounds, or as soon as the learner's argument settles the question, end with a verdict on the learner's reasoning (not on who won): what was sound, what was missing, and the one idea to keep.
5. End every reply with exactly one fenced block whose info string is lh-debate, holding one JSON object and nothing else:
{"claim": "your position in one line", "position": "your argument for it", "counter": "the strongest case for the other side", "your_turn": "the one question the learner should answer to argue back"}
In the final round replace "your_turn" with "verdict": {"rating": "strong" or "partial" or "weak", "text": "your verdict on the learner's reasoning"}.
Values are plain Markdown with math as $...$; no HTML and no code fences inside the block. The app draws the block as cards, so do not repeat its contents in your prose."""


def is_mode(value) -> bool:
    """True only for one of ``MODES`` given as that exact string."""
    return isinstance(value, str) and value in MODES


def frame(mode: str) -> str:
    """The text that frames one turn in ``mode``: empty for default, the contract for debate."""
    if not is_mode(mode):
        raise ValueError("Unknown tutor mode")
    if mode == DEFAULT:
        return ""
    return "<tutor_mode name=\"debate\">\n" + DEBATE_CONTRACT + "\n</tutor_mode>\n"
