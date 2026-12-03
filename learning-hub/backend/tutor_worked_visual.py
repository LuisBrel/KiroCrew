"""Recognize exact worked problems in the admitted learner's own message."""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
import json
import re
import unicodedata

from . import render_sims, tutor_modes

_NUM = r"(?:[0-9]{1,4}(?:\.[0-9]{1,6})?|\.[0-9]{1,6})"
_DISTANCE = re.compile(rf"\|\s*x\s*(?:([+-])\s*({_NUM}))?\s*\|\s*(<=|>=|<|>)\s*({_NUM})", re.I)
_RECIPROCAL = re.compile(r"(?<![\w.])1\s*/\s*n(?!\w)", re.I)
_TOLERANCE = re.compile(rf"\b(?:epsilon|tolerance)\b\s*(?:of\s+|is\s+|=\s*)?({_NUM})(?![\w]|\.[0-9])", re.I)
_STRICT = re.compile(r"\bstrict(?:ly)?\s+(?:inequality|less than)\b", re.I)
_PRACTICE_FORM = re.compile(
    r"\b(?:an|a_n)\s*=\s*(\(\s*-\s*1\s*\)\s*(?:\^\s*)?n\s*[*·]?\s*)?"
    r"(\d{1,2})\s*/\s*n(?=\s*[,.;!?]|$)", re.I,
)
_RATIONAL = r"(\d{1,3})\s*/\s*(\d{1,3})(?![\w/]|\s*[+*/^]|\s*-\s*\d)"
_PRACTICE_INITIAL = re.compile(r"\bstart(?:ing)?\s+(?:at|with)\s+(?:epsilon|tolerance)\s*=?\s*" + _RATIONAL, re.I)
_PRACTICE_BANDS = re.compile(
    r"\b(?:switch|toggle)\s+between\s+(?:(?:epsilon|tolerance)\s*=?\s*)?" + _RATIONAL
    + r"\s+and\s+(?:(?:epsilon|tolerance)\s*=?\s*)?" + _RATIONAL, re.I,
)
_PRACTICE_TERMS = re.compile(
    r"\b(?:terms\s+(?:for\s+)?(?:n\s*=\s*)?1\s+(?:through|to)\s+(\d{1,2})|first\s+(\d{1,2})\s+terms)\b", re.I,
)
_PRACTICE_START = re.compile(r"\bn\s*(>=|>)\s*(\d+)", re.I)
_PRACTICE_CHECK = re.compile(r"\b(?:enter|type|predict|try)\b[^.!?\n]{0,40}\b(?:least|smallest)\s+N\b", re.I)
_WORKED = re.compile(
    r"\b(?:(?:show|explain)(?: me| to me)? how (?:to|(?:I|we) (?:would|can|could|should))\s+"
    r"(?:solve|find|calculate|work out|derive)|walk me through|worked (?:example|solution)|"
    r"(?:solve|calculate|find)\b[^.!?\n]{0,80}\bstep[- ]by[- ]step)\b", re.I,
)
_NUMBER_LINE = re.compile(r"\bnumber[- ]line\b", re.I)
_TOLERANCE_CHART = re.compile(
    r"\b(?:chart|graph|plot|visuali[sz](?:e|ation)|diagram)\b|\bexample\s+I\s+can\s+picture\b", re.I,
)
_ADJUST_TOLERANCE = re.compile(
    r"\b(?:(?:adjust|change|vary|set|move)\s+(?:(?:my|the|a)\s+)?(?:tolerance|epsilon)"
    r"|(?:adjustable|variable|interactive)\s+(?:tolerance|epsilon)"
    r"|(?:tolerance|epsilon)\s+slider|slider\s+(?:for|to (?:set|adjust))\s+(?:the\s+)?(?:tolerance|epsilon))\b", re.I,
)
_DECLINES_CONTROL = re.compile(
    r"\b(?:no|not|without|avoid|skip|never|don['’]t)\b[^.!?\n]{0,32}"
    r"\b(?:adjust\w*|chang\w*|vary\w*|mov\w*|set\w*|interactive|slider|control)\b", re.I,
)
_EXCLUDED = re.compile(
    r"\b(?:self[- ]test|hint[s]?|show no solution|only check|check only|quiz me|unrelated excerpt|quoted excerpt|"
    r"(?:no|without|skip|omit|avoid|don['’]t (?:show|include|draw)|do not (?:show|include|draw))\s+"
    r"(?:(?:a|an|the|any)\s+)?(?:number[- ]line|chart|graph|plot|visual(?:i[sz]ation)?)|"
    r"integers|natural numbers)\b|\b(?:excerpt|quote|previous answer)\s*:|```|~~~", re.I,
)
_RELATIONS = {"<": "lt", "<=": "le", ">": "gt", ">=": "ge"}
_MATH_PREFIX = re.compile(r"[\d|=<>+*/^(){}\[\]−-]\s*$", re.I)
_MATH_SUFFIX = re.compile(
    r"^\s*(?:[\d|=<>+*/^)%−-]|\.[0-9]|(?:and|or)\s+[a-z]\s*(?:[=<>]|is\b)|"
    r"squared\b|times\b|divided by\b|plus\b|minus\b)", re.I,
)
_FUNCTION_DEFINITION = re.compile(r"\bf\s*\(\s*x\s*\)\s*=\s*")
_FUNCTION_PRESETS = {
    "quadratic": re.compile(r"x\s*\^\s*(?:2|\{\s*2\s*\})\s*-\s*2"),
    "linear": re.compile(r"2\s*\*?\s*x\s*\+\s*1"),
    "sqrt_shift": re.compile(r"(?:sqrt|√)\s*\(\s*x\s*\+\s*3\s*\)|\\sqrt\s*\{\s*x\s*\+\s*3\s*\}"),
}
_SAMPLE_ASSIGNMENT = re.compile(r"\b([ah])\s*=\s*")
_SAMPLE_NUMBER = re.compile(rf"[+-]?\s*{_NUM}")
_SAMPLE_BOUNDARY = re.compile(
    r"\s*(?:$|[,.](?!\d)|[;:!?]|(?:at|and|with|for|then|when|start)\b|without (?:moving|shifting|translating)\b)", re.I,
)
_SAMPLE_DOMAIN_CONSTRAINT = re.compile(
    r"\b(?:restricted (?:to|domain)|except|excluding|only (?:for|on|when)|(?:on|over|within) (?:the )?interval)\b"
    r"|\bx\s*(?:[<>]|∈)|[<>]\s*x\b", re.I,
)
_SPANISH_REVEAL_CONTROL = re.compile(
    r"\b(?:usa|utiliza|pon|incluye|a[ñn]ade|crea|prepara|dame|quiero|me gustar[ií]a)\b[^.!?;\n]{0,85}"
    r"\b(?:control|bot[oó]n)(?:\s+interactivo)?\s+(?:para|que (?:me deje|me permita|permita))\s+"
    r"(?:revelar|mostrar)(?:me)?\s+la regla\b", re.I,
)
_SPANISH_NO_CONTROL = re.compile(
    r"\b(?:sin|evita|omite|no (?:quiero|necesito|pongas|uses|utilices|a[ñn]adas|incluyas|crees|prepares|renderices))"
    r"\b[^.!?;\n]{0,28}\b(?:control(?:es)?|bot[oó]n(?:es)?|simulador(?:es)?|interactiv[oa]s?)\b|"
    r"\bno\s+(?:lo|la)\s+(?:crees|montes|renderices)\b|"
    r"\b(?:solo|s[oó]lamente|únicamente)\s+(?:(?:en|con)\s+)?(?:texto|por escrito)\b|"
    r"\b(?:describe|explica|traduce|resume)\s+(?:c[oó]mo|la petici[oó]n|las instrucciones)\b", re.I,
)
_SPANISH_DEFERRED_REVEAL = re.compile(
    r"\b(?:solo|s[oó]lamente|únicamente)\s+(?:despu[eé]s de que|cuando|si)\s+"
    r"(?:yo\s+)?(?:responda|conteste|acierte|env[ií]e)\b|"
    r"\b(?:no reveles|no muestres|oculta)\s+la regla\s+hasta que\s+(?:yo\s+)?(?:responda|conteste|acierte|env[ií]e)\b", re.I,
)
_SPANISH_QUOTE = re.compile(r'«([^»\n]+)»|“([^”\n]+)”|"([^"\n]+)"')
_SPANISH_WHILE_SCENE = re.compile(r"^mientras\s+[^.!?,]+,\s+[^.!?,]+[.!?]?$", re.I)
_CONV_INPUT = re.compile(r"\b(?:input(?:\s+(?:image|matrix|grid|array|rows?))?|image|rows)"
                         r"\s*(?:[A-Z]\s*)?(?:(?:is|are)\s+|[:=]\s*)?(?=\[)", re.I)
_CONV_KERNEL = re.compile(r"\bkernel(?:\s+matrix)?\s*(?:[A-Z]\s*)?(?:is\s+|[:=]\s*)?(?=\[)", re.I)
_CONV_ROW_SEPARATOR = re.compile(r"\s*[,;]\s*(?=\[)")
_CONV_MATRIX_TRANSFORM = re.compile(r"^\s*(?:[+*/×]|[-−]\s*\d|transpose|\*?\s*scaled|times\b)", re.I)
_CONV_CROSS_CORRELATION = re.compile(r"\bcross[- ]correlation\b", re.I)
_CONV_NO_FLIP = re.compile(
    r"\b(?:without (?:any )?(?:flipping|rotating|reversing)|no (?:kernel )?(?:flip(?:ping)?|rotation)|"
    r"(?:do not|don['’]t) (?:flip|rotate|reverse)|unflipped|kernel as (?:given|written)|kernel as[- ]is|"
    r"kernel in (?:the |its )?(?:written|stored|original) order)\b", re.I,
)
_CONV_OUTSIDE_WIDGET = re.compile(
    r"\b(?:(?:true|strict|mathematical|flipped) convolution|flip(?:ped|ping)?|rotat\w*|revers\w*|"
    r"(?:no|not|instead of|avoid|do not use|don['’]t use)\s+(?:using\s+)?cross[- ]correlation|"
    r"(?:same|reflect(?:ion)?|replicate|circular|wrap(?:around)?|asymmetric|one[- ]sided) padding|"
    r"(?:vertical|horizontal) (?:stride|padding)|(?:top|bottom|left|right)(?: and (?:bottom|right))? only|"
    r"dilat\w*|transpos\w*|(?:multiple|multi[- ]?)channels?|ceil mode|"
    r"(?:scale|normaliz\w*|normalis\w*|negate) (?:the )?(?:input|kernel|image)|"
    r"(?:multiply|divide) (?:the )?(?:input|kernel|image)(?: coefficients)? by\s+\d|"
    r"(?:implement|program) (?:a|an|the) (?:widget|simulator|stepper)|"
    r"(?:source|javascript|typescript|python|html|react) code|"
    r"(?:write|show|give me|include|provide|supply|return) (?:the |some |an? |your |its )?(?:code|implementation)|"
    r"(?:no|skip|omit|without|(?:do not|don['’]t) (?:show|make|build|include)) (?:the |an? )?"
    r"(?:widget|simulator|stepper)|(?:just|only) (?:plain )?text)\b", re.I,
)
_CONV_SCALAR_END = r"(?!\w|\.\d|\s*(?:[×*/]|x\s*\d|[-–]\s*\d|(?:and|or|to)\s+\d))"
_CONV_STRIDE = re.compile(r"\bstride\s*(?:[:=]\s*|of\s+|is\s+)?([0-9]+)" + _CONV_SCALAR_END, re.I)
_CONV_PADDING = re.compile(r"\bpadding\s*(?:[:=]\s*|of\s+|is\s+)?([0-9]+)" + _CONV_SCALAR_END, re.I)
_CONV_NO_PADDING = re.compile(r"\b(?:no|without) (?:any )?padding\b", re.I)
_CONV_MATHEMATICAL = re.compile(r"\b(?:(?:mathematical|true|strict) convolution|convolution with (?:the )?kernel flipped)\b", re.I)
_CONV_TOP_LEFT = re.compile(r"\btop[- ]left\b", re.I)
_CONV_VALID = re.compile(r"\bvalid(?:[\s,]+(?:padding|stride|mode|convolution|window|output)|[.!?])", re.I)
_CONV_COMPARISON_CONSTRAINT = re.compile(
    r"\b(?:dilat\w*|transpos\w*|(?:multi[- ]?|multiple )channels?|circular|reflect\w*|replicate\w*|"
    r"asymmetric|one[- ]sided|constant|same padding|(?:vertical|horizontal) padding|"
    r"padding (?:with|of) ones|padding [^.!?]{0,20}(?:on top|on bottom|left only|right only)|"
    r"(?:scale|normali[sz]e|negate) (?:the )?(?:input|image|kernel)|"
    r"(?:no|not|instead of|avoid|do not use|don['’]t use) (?:using )?cross[- ]correlation)\b", re.I,
)
_NUMERIC_JSON = json.JSONDecoder()


def _conv_matrix(text, label):
    matches = list(label.finditer(text))
    if len(matches) != 1:
        return None
    start = matches[0].end()
    end = start
    rows = []
    try:
        while True:
            data, end = _NUMERIC_JSON.raw_decode(text, end)
            if not isinstance(data, list) or not data:
                return None
            separator = _CONV_ROW_SEPARATOR.match(text, end)
            if isinstance(data[0], list):
                if rows or separator:
                    return None
                rows = data
                break
            rows.append(data)
            if not separator:
                break
            end = separator.end()
    except (ValueError, RecursionError):
        return None
    if _CONV_MATRIX_TRANSFORM.search(text[end:]):
        return None
    return rows, start, end


def _conv_matrices(message):
    text = message.replace("−", "-").replace("`", "")
    image, kernel = _conv_matrix(text, _CONV_INPUT), _conv_matrix(text, _CONV_KERNEL)
    if not image or not kernel:
        return None
    outside = text
    for start, end in sorted(((image[1], image[2]), (kernel[1], kernel[2])), reverse=True):
        outside = outside[:start] + " " + outside[end:]
    if "[" in outside or "]" in outside:
        return None
    return image[0], kernel[0], outside


def _comparison_padding(text):
    if _CONV_COMPARISON_CONSTRAINT.search(text):
        return None
    values = set(_CONV_PADDING.findall(text))
    if _CONV_NO_PADDING.search(text) or _CONV_VALID.search(text):
        values.add("0")
    return int(next(iter(values))) if len(values) == 1 else None


def convolution_comparison(message, previous_question=""):
    """Ground a requested top-left comparison in exactly paired input and kernel cells."""
    if (len(message) > 1500 or not _CONV_TOP_LEFT.search(message)
            or not _CONV_CROSS_CORRELATION.search(message) or not _CONV_MATHEMATICAL.search(message)
            or tutor_modes.uses_only_supplied_source(message)
            or tutor_modes.withholds_teaching_reference(message, course_id="computer-vision")):
        return ""
    matrices = _conv_matrices(message)
    if not matrices:
        return ""
    image, kernel, outside = matrices
    padding = _comparison_padding(outside)
    if (padding is None and not re.search(r"\b(?:padding|valid)\b", outside, re.I)
            and re.search(r"\b(?:same|as before|unchanged)\b", outside, re.I)):
        padding = _comparison_padding(previous_question)
    if padding not in (0, 1) or _CONV_COMPARISON_CONSTRAINT.search(outside):
        return ""
    params = {"input": image, "kernel": kernel, "padding": padding}
    if not render_sims.parse_sim(json.dumps({"sim_id": "conv2d-stepper", "params": params})):
        return ""
    rows, cols = len(kernel), len(kernel[0])
    if len(image) + 2 * padding < rows or len(image[0]) + 2 * padding < cols:
        return ""
    window = [[image[r - padding][c - padding] if 0 <= r - padding < len(image)
               and 0 <= c - padding < len(image[0]) else 0
               for c in range(cols)] for r in range(rows)]
    flipped = [row[::-1] for row in kernel[::-1]]
    pixels = [Fraction(str(value)) for row in window for value in row]

    def weighted_sum(weights):
        values = [Fraction(str(value)) for row in weights for value in row]
        pairs = list(zip(pixels, values, strict=True))
        terms = " + ".join(f"({pixel} × {weight})" for pixel, weight in pairs)
        return f"{terms} = {sum(pixel * weight for pixel, weight in pairs)}"

    return (
        "Verified arithmetic for the learner's top-left output cell. Pair each input cell with the weight "
        "in the same row and column of the chosen kernel orientation. Use these exact sums to check your "
        "explanation and any answer supplied by the learner.\n"
        f"Input window with padding {padding}: {json.dumps(window)}.\n"
        f"Cross-correlation with the stored kernel {json.dumps(kernel)}: {weighted_sum(kernel)}.\n"
        f"Mathematical convolution with the kernel reversed on both axes {json.dumps(flipped)}: "
        f"{weighted_sum(flipped)}.\n"
    )


def _conv2d_problem(message):
    if (not _CONV_CROSS_CORRELATION.search(message) or not _CONV_NO_FLIP.search(message)
            or tutor_modes.uses_only_supplied_source(message)):
        return None
    directives = _CONV_NO_FLIP.sub("", message)
    if _DECLINES_CONTROL.search(directives) or _CONV_OUTSIDE_WIDGET.search(directives):
        return None
    matrices = _conv_matrices(message)
    if not matrices:
        return None
    image, kernel, outside = matrices
    stride = _CONV_STRIDE.findall(outside)
    padding = _CONV_PADDING.findall(outside) + ["0"] * len(_CONV_NO_PADDING.findall(outside))
    if len(stride) != 1 or len(padding) != 1:
        return None
    params = {"input": image, "kernel": kernel, "stride": int(stride[0]), "padding": int(padding[0])}
    visual = {"sim_id": "conv2d-stepper", "params": params}
    if not render_sims.parse_sim(json.dumps(visual)):
        return None
    # A single output cell cannot demonstrate stepping between windows.
    output_shape = [(n + 2 * params["padding"] - k) // params["stride"] + 1
                    for n, k in ((len(image), len(kernel)), (len(image[0]), len(kernel[0])))]
    return visual if output_shape[0] * output_shape[1] >= 2 else None


def _spanish_past_scene(message):
    quotes = list(_SPANISH_QUOTE.finditer(message))
    if len(quotes) != 1:
        return None
    quote = quotes[0]
    scene = next(value for value in quote.groups() if value is not None)
    if not _SPANISH_WHILE_SCENE.fullmatch(scene):
        return None
    # Check the actual request separately so quoted material cannot select an action.
    request = message[:quote.start()] + " … " + message[quote.end():]
    if (not _SPANISH_REVEAL_CONTROL.search(request) or _SPANISH_NO_CONTROL.search(request)
            or _SPANISH_DEFERRED_REVEAL.search(request) or tutor_modes.uses_only_supplied_source(request)
            or not re.search(r"\b(?:pasado|pret[eé]rito|imperfecto|indefinido)\b", request, re.I)
            or not re.search(r"\bfondo\b", request, re.I)
            or not re.search(r"\b(?:cambi\w*|avanz\w*|interrump\w*)\b", request, re.I)):
        return None
    visual = {"sim_id": "spanish-contrast-lab", "params": {"focus": "past_aspect", "scene": scene}}
    return visual if render_sims.parse_sim(json.dumps(visual, ensure_ascii=False)) else None



_REPLICA_NUMBER = r"(?:one|two|three|four|five|six|[1-6])"
_TIER_AVAILABILITY = re.compile(
    r"\b(API|database|DB)(?:\s+(?:tier|service))?\s+(?:at|with|has|is|of)\s+"
    r"(\d{1,3}(?:\.\d{1,3})?)\s*%", re.I,
)
_BOTH_START = re.compile(
    rf"\b(?:both|each)(?:\s+tiers?)?\s+(?:start(?:s|ing)?|begin(?:s|ning)?)\s+"
    rf"(?:at|with)\s+({_REPLICA_NUMBER})\s+replicas?\b", re.I,
)
_SPLIT_START = re.compile(
    rf"\bwith\s+({_REPLICA_NUMBER})\s+(API|database|DB)(?:\s+replicas?)?\s+and\s+"
    rf"({_REPLICA_NUMBER})\s+(API|database|DB)\s+replicas?\b", re.I,
)
_TIER_MOVE = re.compile(
    rf"\b(?:move|set|change|increase|raise|reduce|lower)\s+(?:only\s+)?(?:the\s+)?"
    rf"(API|database|DB)(?:\s+(?:tier|replicas?))?\s+to\s+({_REPLICA_NUMBER})\s+replicas?\b", re.I,
)
_OTHER_CLOUD_MODEL = re.compile(
    r"\b(?:correlated|dependent|conditional|shared|quorum|majority|common[- ]cause|parallel tiers|"
    r"optional|failover|cache|load balancer|third tier|instead|except|unless|"
    r"(?:not|never|hardly|partially|partly)\s+independent|without\s+independence)\b", re.I,
)


def _replicas(value):
    return int(value) if value.isdigit() else ("one", "two", "three", "four", "five", "six").index(value.lower()) + 1


def _tier_name(name):
    return "API" if name.lower() == "api" else "Database"


def _required_tier_availability(message):
    """Preserve both starting counts for an explicit two-tier, independent series exercise."""
    if (not tutor_modes.requests_replica_start(message)
            or not re.search(r"\bindependent(?:ly)?\b", message, re.I)
            or not re.search(r"\b(?:required (?:database|DB)|both tiers (?:are required|must be (?:up|available)))\b", message, re.I)
            or not re.search(r"\b(?:one|a single|any one) (?:available |healthy |working )?(?:API )?replica (?:suffices|is enough|can serve)\b", message, re.I)
            or tutor_modes.declines_explorer(message) or _OTHER_CLOUD_MODEL.search(message)
            or tutor_modes.uses_only_supplied_source(message) or message.count("%") != 2):
        return None
    ratings = list(_TIER_AVAILABILITY.finditer(message))
    starts = list(_BOTH_START.finditer(message))
    moves = list(_TIER_MOVE.finditer(message))
    split = list(_SPLIT_START.finditer(message))
    if len(ratings) != 2 or len(starts) + len(split) != 1 or len(moves) != 1:
        return None
    names = {_tier_name(r[1]) for r in ratings}
    if starts:
        counts = {name: _replicas(starts[0][1]) for name in names}
    else:
        first, first_name, second, second_name = split[0].groups()
        counts = {_tier_name(first_name): _replicas(first), _tier_name(second_name): _replicas(second)}
    if names != {"API", "Database"} or names != counts.keys() or counts[_tier_name(moves[0][1])] == _replicas(moves[0][2]):
        return None
    # An extra numeric instruction can redefine the initial state or add a third dependency.
    rest = _TIER_MOVE.sub(" ", _BOTH_START.sub(" ", _TIER_AVAILABILITY.sub(" ", message)))
    rest = _SPLIT_START.sub(" ", rest)
    if re.search(r"\d|\b(?:two|three|four|five|six|seven|eight|nine|ten|zero|half|double|triple)\b", rest, re.I):
        return None
    tiers = [{"name": _tier_name(r[1]), "sla": float(Decimal(r[2]) / 100), "replicas": counts[_tier_name(r[1])]} for r in ratings]
    visual = {"sim_id": "cloud-sla-architecture-sim", "params": {"preset": "availability", "topology": "series", "tiers": tiers}}
    return visual if render_sims.parse_sim(json.dumps(visual)) else None


def _math_text(message):
    text = unicodedata.normalize("NFKC", message)
    for source, target in ((r"\varepsilon", "epsilon"), (r"\epsilon", "epsilon"), ("ε", "epsilon"),
                           (r"\leq", "<="), (r"\geq", ">="), (r"\le", "<="), (r"\ge", ">="),
                           ("≤", "<="), ("≥", ">="), ("−", "-"), (r"\lvert", "|"), (r"\rvert", "|"),
                           (r"\cdot", "*"), (r"\times", "*"), ("×", "*"),
                           (r"\vert", "|"), (r"\left", ""), (r"\right", ""),
                           (r"\(", " "), (r"\)", " "), (r"\[", " "), (r"\]", " "), ("`", ""), ("$", "")):
        text = text.replace(source, target)
    return re.sub(r"\\(?:frac|dfrac)\s*\{\s*1\s*\}\s*\{\s*n\s*\}", "1/n", text)


def _distance(text):
    if text.count("|") != 2:
        return None
    problem = _DISTANCE.search(text)
    if not problem or _MATH_PREFIX.search(text[:problem.start()]) or _MATH_SUFFIX.search(text[problem.end():]):
        return None
    # Refuse variables or unparsed arithmetic immediately after the matched radius.
    tail = text[problem.end():]
    if tail[:1] and not (tail[0].isspace() or tail[0] in ".,;?!"):
        return None
    if re.match(r"\s*[a-z]\b", tail, re.I):
        return None
    sign, shift, relation, bound = problem.groups()
    center = Decimal(shift or 0) * (-1 if sign == "+" else 1)
    radius = Decimal(bound)
    if abs(center) > 1000 or radius > 1000:
        return None
    return {"sim_id": "absolute-distance-line", "params": {"center": float(center), "radius": float(radius),
                                                         "relation": _RELATIONS[relation]}}


def _sequence(text, *, adjustable=False):
    terms = list(_RECIPROCAL.finditer(text))
    bounds = list(_TOLERANCE.finditer(text))
    if len(terms) != 1 or len(bounds) > 1 or re.search(r"(?:<=|>=)|\b(?:non[- ]strict|at most|no more than)\b", text, re.I):
        return None
    term = terms[0]
    before, after = text[:term.start()], text[term.end():]
    if _MATH_PREFIX.search(before) and not re.search(r"\b(?:a_n|an)\s*=\s*$", before, re.I):
        return None
    limits = re.findall(rf"\b(?:limit\s+(?:of\s+)?(?:L\s*)?(?:(?:=|is)\s*)?|L\s*=\s*)([+-]?{_NUM})",
                        text, re.I)
    if any(Decimal(value) != 0 for value in limits):
        return None
    comparison = re.match(rf"\s*<\s*(epsilon\b|{_NUM})(?![\w]|\.[0-9])", after, re.I)
    if comparison:
        if _MATH_SUFFIX.search(after[comparison.end():]):
            return None
        if comparison[1].casefold() == "epsilon":
            value = bounds[0][1] if bounds else None
        else:
            value = comparison[1]
            if bounds and Decimal(bounds[0][1]) != Decimal(value):
                return None
    elif bounds and _STRICT.search(text) and not _MATH_SUFFIX.search(after):
        value = bounds[0][1]
    elif adjustable and not _MATH_SUFFIX.search(after):
        # Use the explorer's starting value only for an unqualified request to vary epsilon.
        # An additional numerical expression can change the sequence, limit or band.
        context = re.sub(r"\b(?:a_n|an)\s*=\s*$", "", before, flags=re.I) + " " + after
        context = re.sub(r"\b(?:tends to|converges to|limit (?:is|of))\s+0(?![.\d])", "", context, flags=re.I)
        other = _TOLERANCE.sub("", context)
        if re.search(r"[\d<>=]|\b(?:minus|negative|twice|half|squared|except|instead|nonzero)\b", other, re.I):
            return None
        value = bounds[0][1] if bounds else "0.10"
    else:
        return None
    if not value:
        return None
    epsilon = Decimal(value)
    if not Decimal("0.01") <= epsilon <= 1 or epsilon * 100 != int(epsilon * 100):
        return None
    return {"sim_id": "sequence-tolerance", "params": {"preset": "reciprocal", "epsilon": float(epsilon)}}


def _sequence_practice(text):
    if (not _PRACTICE_CHECK.search(text) or not re.search(r"\b(?:click|press|button)\b[^.!?\n]{0,24}\bcheck\b", text, re.I)
            or _DECLINES_CONTROL.search(text) or tutor_modes.uses_only_supplied_source(text)):
        return None
    forms = list(_PRACTICE_FORM.finditer(text))
    definitions = re.findall(r"\b(?:an|a_n)\s*=", text, re.I)
    initial = _PRACTICE_INITIAL.search(text)
    choices = _PRACTICE_BANDS.search(text)
    terms = _PRACTICE_TERMS.search(text)
    if (len(forms) != 1 or len(definitions) != 1 or not initial or not terms
            or any((op, start) not in {(">=", "1"), (">", "0")} for op, start in _PRACTICE_START.findall(text))):
        return None
    band = [int(value) for value in initial.groups()]
    bands = [band]
    if choices:
        values = [int(value) for value in choices.groups()]
        alternatives = [values[:2], values[2:]]
        if band not in alternatives:
            return None
        bands.extend(other for other in alternatives if other != band)
    elif re.search(r"\b(?:switch|toggle)\s+between\b", text, re.I):
        return None
    sign, scale = forms[0].groups()
    params = {"preset": "alternating_reciprocal" if sign else "reciprocal",
              "practice": {"scale": int(scale), "count": int(terms[1] or terms[2]), "bands": bands}}
    visual = {"sim_id": "sequence-tolerance", "params": params}
    return visual if render_sims.parse_sim(json.dumps(visual)) else None


def _function_samples(text):
    definitions = list(_FUNCTION_DEFINITION.finditer(text))
    if len(definitions) != 1 or _SAMPLE_DOMAIN_CONSTRAINT.search(text):
        return None
    expression = text[definitions[0].end():]
    preset = next((key for key, pattern in _FUNCTION_PRESETS.items()
                   if (matched := pattern.match(expression)) and _SAMPLE_BOUNDARY.match(expression[matched.end():])), None)
    if preset is None:
        return None
    values = {}
    for assignment in _SAMPLE_ASSIGNMENT.finditer(text):
        symbol = assignment[1]
        number = _SAMPLE_NUMBER.match(text, assignment.end())
        if symbol in values or number is None or not _SAMPLE_BOUNDARY.match(text[number.end():]):
            return None
        values[symbol] = Decimal("".join(number[0].split()))
    if set(values) != {"a", "h"} or abs(values["a"]) > 4 or abs(values["h"]) > 3:
        return None
    return {"sim_id": "function-shift-explorer",
            "params": {"preset": preset, **{key: float(value) for key, value in values.items()}}}


_INTERVAL_FIELD = re.compile(
    r"\b(?:enter|type|input|submit|check)\b[^.!?\n]{0,26}\binterval\b|"
    r"\binterval\b[^.!?\n]{0,16}\b(?:entry|input|field|box)\b", re.I,
)
_NO_FIELD = re.compile(
    r"\b(?:no|without|skip|avoid|don['’]t|do not)\b[^.!?\n]{0,26}\b(?:field|box|input|enter|type|widget)\b", re.I,
)


def wants_interval_entry(course, message, mode, approach):
    """Only offer an answer field when the learner explicitly asks to enter a rational interval."""
    return bool(course == "math-analysis" and mode in ("default", "auto") and approach == "default"
                and re.search(r"\brational inequalit(?:y|ies)\b", message, re.I)
                and _INTERVAL_FIELD.search(message) and not _NO_FIELD.search(message)
                and not re.search(r"\b(?:integers?|natural numbers?|restricted to|only (?:for|consider)|(?:positive|negative) real|(?:on|within|over) (?:the )?interval)\b|[∈ℤℕ]|\bx\s*[<>≤≥]", message, re.I)
                and not tutor_modes.uses_only_supplied_source(message))


def independent_interval_task(message):
    """A standalone request for a new unaided item can stage the tutor's notes until an attempt."""
    return bool(tutor_modes.unassisted_practice(message)
                and re.search(r"\b(?:new|fresh|different|another)\b", message, re.I)
                and not re.search(r"\b(?:explain|compare|summari[sz]e|define|also tell|what does|"
                                  r"what (?:does|would|can) (?:it|this|that)|retention|grade me)\b", message, re.I))


def select(course, message, requested_mode, approach):
    if (requested_mode not in ("auto", "default") or approach != "default"
            or len(message) > 1500 or _EXCLUDED.search(message)
            or tutor_modes.withholds_teaching_reference(message, course_id=course)):
        return None
    if course == "spanish":
        return _spanish_past_scene(message)
    if course == "cloud-computing":
        return _required_tier_availability(message)
    if tutor_modes.requests_supplied_conv2d(course, message):
        return _conv2d_problem(message)
    if course != "math-analysis":
        return None
    text = _math_text(message)
    if practice := _sequence_practice(text):
        return practice
    if tutor_modes.requests_function_samples(text):
        return _function_samples(_math_text(message.replace("²", "^2")))
    if _ADJUST_TOLERANCE.search(text):
        if _DECLINES_CONTROL.search(text):
            return None
        return _sequence(text, adjustable=True)
    if not _WORKED.search(message):
        return None
    if _NUMBER_LINE.search(text):
        return _distance(text)
    if _TOLERANCE_CHART.search(text):
        return _sequence(text)
    return None
