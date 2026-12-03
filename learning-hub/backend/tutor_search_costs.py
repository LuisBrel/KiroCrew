"""Complete the cost conditions on an explicitly requested BFS/UCS comparison."""

import re

_BFS = re.compile(r"\b(?:BFS|breadth[ -]first search)\b", re.I)
_UCS = re.compile(r"\b(?:UCS|uniform[ -]cost search)\b", re.I)
_COMPARE = re.compile(r"\b(?:compare|contrast|trace|run)\b", re.I)
_OTHER_SCOPE = re.compile(
    r"\b(?:only (?:give |show )?(?:the )?(?:paths?|routes?|costs?|code)|"
    r"(?:skip|omit|without) (?:any |the )?(?:explanation|rules?|conditions?|guarantees?)|"
    r"(?:answer|reply|respond|explain) in (?!English\b)\w+)\b", re.I,
)

_CONDITIONS = (
    (re.compile(r"\b(?:equal|identical|same|uniform|constant)[\s-]+positive\b|"
                r"\bpositive\b[^.!?\n]{0,40}\b(?:equal|identical|same|uniform|constant)\b", re.I),
     "Equal positive edge costs guarantee that a fewest-edge BFS route is cheapest."),
    (re.compile(r"\b(?:unequal|different|varying|nonuniform)\b[^.!?\n]{0,110}"
                r"(?:\b(?:can|may|might)\b[^.!?\n]{0,60}\b(?:cheapest|optimal|coincide|match)\b|"
                r"\bstill\b[^.!?\n]{0,35}\b(?:cheapest|optimal|coincide|match)\b)", re.I),
     "With unequal edge costs, BFS can still find the cheapest route on particular graphs."),
    (re.compile(r"\b(?:non[ -]?negative|no negative|zero or positive|positive or zero)\b|"
                r"(?:≥|>=|\\geq?)\s*\{?\s*0", re.I),
     "The UCS cheapest-goal guarantee assumes nonnegative edge costs."),
    (re.compile(r"\b(?:pops?|popped|remov\w*|dequeue\w*)\b[^.!?\n]{0,50}\bgoal\b|"
                r"\bgoal\b[^.!?\n]{0,60}\b(?:pop\w*|remov\w*|dequeue\w*)\b", re.I),
     "UCS certifies a cheapest goal when it pops the goal at the lowest cumulative cost."),
)


def requested(message, references):
    return (any(note["id"] == "uniform-cost-search-goal" for note in references)
            and bool(_BFS.search(message) and _UCS.search(message) and _COMPARE.search(message))
            and not _OTHER_SCOPE.search(message))


def complete(answer):
    if not (_BFS.search(answer) and _UCS.search(answer)):
        return answer
    missing = [explanation for condition, explanation in _CONDITIONS if not condition.search(answer)]
    return answer.rstrip() + "\n\n" + " ".join(missing) if missing else answer
