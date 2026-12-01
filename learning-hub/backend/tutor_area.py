"""Bind a signed-area sketch to one explicit, bounded learner example."""
import re

from . import tutor_modes


_NUMBER = r"[+−-]?(?:[0-9]{1,2}(?:\.[0-9]{1,3})?|\.[0-9]{1,3})"
_LINE = r"[+−-]?\s*(?:[1-9][0-9]?\s*)?x(?:\s*[+−-]\s*[0-9]{1,2})?"
_EXPR = rf"(?:\|\s*{_LINE}\s*\||{_LINE})"
_FUNCTION_HEAD = r"\b(?:f\s*\(\s*x\s*\)|y)\s*=\s*"
_INTEGRAL_HEAD = r"\bintegral\s+of\s+"
_OPEN = r"(?:\$|`|\\\()?"
_CLOSE = r"(?:\$|`|\\\))?"
_BOUNDS = rf"\[\s*({_NUMBER})\s*,\s*({_NUMBER})\s*\]"
_BINDING = re.compile(
    rf"({_FUNCTION_HEAD}|{_INTEGRAL_HEAD}){_OPEN}\s*({_EXPR})\s*{_CLOSE}\s+(?:on|over)\s+"
    rf"(?:the\s+(?:closed\s+)?interval\s+)?{_OPEN}{_BOUNDS}{_CLOSE}", re.I,
)
_CONCEPT = re.compile(r"\b(?:signed (?:area|integral)|geometric area|net area|total area|area between)\b", re.I)
_VISUAL = re.compile(
    r"\b(?:sketch|draw|plot|shade|visuali[sz]e|toggle|a graph|a diagram|(?:a|simple) visual)\b|"
    r"\b(?:show|make|start with|want|need)\b[^.!?\n]{0,40}\b(?:graph|diagram|visual)\b", re.I,
)
_DECLINE = re.compile(
    r"\b(?:text[- ]only|plain[- ]text|only text|just text)\b|"
    r"\b(?:use|rely on|refer to) only (?:the |my )?(?:source|excerpt|passage|material)\b|"
    r"\b(?:no|without|skip|omit|avoid|never|don['’]t|do not)\b[^.!?;\n]{0,35}"
    r"\b(?:sketch|draw|plot|graph|visual\w*|diagram|shad\w*|toggle|widget)\b|"
    r"\b(?:let me (?:try|solve|calculate|predict)|my prediction|from scratch|"
    r"(?:check|reveal) (?:it|the answer|my work) (?:after|once)|save (?:the |your )?feedback)\b", re.I,
)


def select(course, message):
    """Use only explicitly requested graphs of affine curves and their absolute values."""
    if (course != "math-analysis" or len(message) > 1600 or "```" in message or "~~~" in message
            or not _CONCEPT.search(message) or not (visual := _VISUAL.search(message))
            or _DECLINE.search(message) or tutor_modes.uses_only_supplied_source(message)
            or tutor_modes.withholds_teaching_reference(message, course_id=course)):
        return None
    bindings = list(_BINDING.finditer(message))
    if len(bindings) != 1 or len(re.findall(_BOUNDS, message)) != 1:
        return None
    head, formula, first, last = bindings[0].groups()
    named = bool(re.fullmatch(_FUNCTION_HEAD, head, re.I))
    if len(re.findall(_FUNCTION_HEAD, message, re.I)) != int(named):
        return None
    if not named and len(re.findall(_INTEGRAL_HEAD, message, re.I)) != 1:
        return None
    coefficients = re.fullmatch(r"([+\-]?)(\d*)x(?:([+\-])(\d+))?",
                                re.sub(r"\s+", "", formula).replace("−", "-").strip("|").lower())
    if not coefficients:
        return None
    slope = int(coefficients[2] or 1)
    intercept = int(coefficients[4] or 0)
    lower, upper = [float(bound.replace("−", "-")) for bound in (first, last)]
    if slope > 12 or intercept > 12 or not -12 <= lower < upper <= 12:
        return None
    return {"binding": bindings[0][0], "request": visual[0]}


GUIDANCE = (
    " The app will put the exact requested signed-area graph above the completed reply. "
    "Refer to its Signed integral and Geometric area buttons instead of emitting widget markup or another graph. "
    "Read the regions from left to right. Explain that area below the axis contributes negatively to the signed "
    "integral and positively to geometric area, even if the whole interval lies below the axis. "
    "The signed integral stays fixed for the given function and interval. Switching the comparison to "
    "positive magnitudes computes a different quantity, geometric area. Say the displayed total changes "
    "between the two quantities rather than saying the signed integral changes. "
    "Preserve the learner's function, interval and any zero or corner exactly. Use short equations on separate "
    "lines where possible. Keep any later unaided exercise separate and unsolved."
)
