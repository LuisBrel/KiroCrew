"""Bind Tutor's native series and binomial explorers to the learner's own givens."""

import re
from fractions import Fraction

from . import tutor_modes


_NUMBER = r"[+−-]?(?:\\frac\{\d{1,6}\}\{\d{1,6}\}|\d{1,6}[ \t]*/[ \t]*\d{1,6}|(?:\d{1,6}(?:\.\d{1,8})?|\.\d{1,8})%?)"
_MARK = r"(?:\\[()]|[$`])*"
_VALUE = rf"[ \t]*{_MARK}[ \t]*(?:=|:|is\b|of\b)?[ \t]*{_MARK}[ \t]*({_NUMBER})(?![\w/%]|\.\d|[ \t]*[+−*/^])"
_END = rf"[ \t]*{_MARK}"
_LINK = r"[ \t]*(?:[,;][ \t]*(?:and[ \t]+)?|(?:and|with)[ \t]+|[ \t]+)(?:the[ \t]+)?"
_FIRST = r"(?:\bfirst term(?:\s+a(?:₁|_1|_\{1\}|1))?|\ba(?:₁|_1|_\{1\}|1)(?!\w))"
_RATIO = r"(?:\b(?:common )?ratio(?:[ \t]+[rq]\b)?|\b[rq](?=[ \t]*=))"
_ORDINALS = ('second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth')
_TERMS = tuple(
    (index, rf"(?:\b{word} term|\ba(?:{chr(8320 + index)}|_{index}|_\{{{index}\}}|{index})(?!\w))")
    for index, word in enumerate(_ORDINALS, 2)
)
_N = r"(?:\bn\b|\b(?:number of )?trials\b)"
_P = r"(?:\bp\b|\b(?:success probability|probability of success)\b)"
_MEAN = r"(?:\bmean(?:[ \t]+(?:μ|\\mu))?|\bmu\b|μ|\\mu)"
_VARIANCE = r"(?:\bvariance(?:[ \t]+v\b)?|\bv(?=[ \t]*=)|σ²|\\sigma\^2)"

_REQUEST = re.compile(
    r"\b(?:interactive|sliders?|widgets?|simulators?|explorers?|"
    r"(?:let me |(?:can|could) I )(?:change|vary|adjust|move|toggle|set|try)[^.!?;\n]{0,42}"
    r"\b(?:ratios?|probabilit(?:y|ies)|parameters?|n|p|q|r))\b", re.I,
)
_SERIES = re.compile(r"\b(?:geometric (?:series|sequence|progression)|partial sums? of (?:this )?geometric)\b", re.I)
_SUMS_TASK = re.compile(r"\b(?:show|list|compare|display)\b[^.!?;\n]{0,72}\bpartial sums?\b", re.I)
_BINOMIAL = re.compile(r"(?<!negative )(?<!negative-)\bbinomial\b", re.I)
_MOMENTS_TASK = re.compile(r"\b(?:purpose[- ]first (?:formula )?map|parameter map|compare (?:the )?distributions)\b", re.I)
_DECLINE = re.compile(
    r"```|~~~|\b(?:plain[- ]text|text[- ]only|only (?:as|in) (?:plain )?text|source code|html source)\b|"
    r"\b(?:no|without|avoid|skip|omit|don't|don’t|do not)\b[^.!?;\n]{0,24}"
    r"\b(?:widgets?|sliders?|explorers?|simulators?|interactive (?:controls?|activities))\b", re.I,
)
_PREDICT = re.compile(r"\b(?:let me (?:predict|try)|my prediction|first attempt|try (?:it|this) first|predict [^.!?;\n]{1,48} first|before (?:I|we) predict)\b", re.I)
_REVEAL = re.compile(r"\b(?:reveal(?:ing)?|(?:then|button to) (?:show|display) (?:the )?(?:results?|answers?|solutions?))\b", re.I)
_CHECK = re.compile(r"\b(?:check|test|verify)\b[^.!?;\n]{0,38}\b(?:my|our|the) (?:prediction|attempt|answer)\b|\bcheck button\b", re.I)
_NO_REVEAL = re.compile(r"\b(?:no|without|never|don't|don’t|do not)\b[^.!?;\n]{0,28}\b(?:reveal|give (?:me )?(?:the )?(?:results?|answers?|solutions?))\b", re.I)
_CHAT_RESPONSE = re.compile(r"\b(?:in (?:the |this )?chat|after my next (?:message|reply)|until I (?:reply|respond)|when I ask)\b", re.I)

_TRIAL_CONTEXT = re.compile(r"\bwhether each of\s+(\d{1,3})\s+independent\b", re.I)
_DOUBLE_N = re.compile(r"\b(?:when|if) (?:n|the (?:number of trials|trial count)) doubles\b", re.I)
_SAME = re.compile(r"\b(?:same (?:example|control|series|model)|the original (?:example|series|model))\b", re.I)
_ADVANCE = re.compile(r"\b(?:check (?:it|my prediction|my answer)|show both|use the same control|compare)\b", re.I)
_CHANGE_N = re.compile(rf"\bn from[ \t]+({_NUMBER})[ \t]+to[ \t]+({_NUMBER})", re.I)
_STILL_P = re.compile(rf"\bp still[ \t]+({_NUMBER})", re.I)


def _captures(pattern, message):
    return list(re.finditer(pattern, message, re.I))


def _fraction(raw):
    text = re.sub(r"\\frac\{(\d+)\}\{(\d+)\}", r"\1/\2", raw.replace('−', '-'))
    text = re.sub(r"\s+", "", text)
    return Fraction(text.rstrip('%')) / (100 if text.endswith('%') else 1)


def _single(field, message):
    hits = _captures(field + _VALUE, message)
    values = {_fraction(hit[1]) for hit in hits}
    if len(values) > 1:
        raise ValueError('conflicting givens')
    return (hits[0][0], next(iter(values))) if values else None


def _pairs(left, right, message):
    first = [(m[0], _fraction(m[1]), _fraction(m[2])) for m in _captures(left + _VALUE + _END + _LINK + _MARK + right + _VALUE, message)]
    reverse = [(m[0], _fraction(m[2]), _fraction(m[1])) for m in _captures(right + _VALUE + _END + _LINK + _MARK + left + _VALUE, message)]
    return first + reverse


def _timing(message, explicit, target):
    predicts = bool(_PREDICT.search(message))
    withheld = tutor_modes.withholds_teaching_reference(message)
    reveal = bool(_REVEAL.search(message) and not _NO_REVEAL.search(message))
    if not (predicts or withheld or reveal):
        return {'stage': 'live'}
    if not explicit:
        return None
    if _CHAT_RESPONSE.search(message):
        return {'stage': 'predict'}
    check = target if _CHECK.search(message) else None
    return {'stage': 'predict', 'check': check, 'reveal': reveal, 'attempt': predicts or withheld}


def _geometric(message, explicit):
    first = _single(_FIRST, message)
    ratio = _single(_RATIO, message)
    later = [(index, match) for index, field in _TERMS if (match := _single(field, message))]
    if not first or (not ratio and not later) or (not ratio and len(later) != 1) or abs(first[1]) > 1_000_000:
        return None
    if ratio and (abs(ratio[1]) > 100 or any(first[1] * ratio[1] ** (index - 1) != term[1] for index, term in later)):
        return None
    target = 'convergence' if ratio and re.search(r'\b(?:converg\w*|diverg\w*)\b', message, re.I) else None
    if not (timing := _timing(message, explicit, target)):
        return None
    givens = {'first': str(first[1])}
    bindings = [first[0]]
    if ratio:
        givens['ratio'] = str(ratio[1])
        bindings.append(ratio[0])
    elif later:
        index, term = later[0]
        if abs(term[1]) > 1_000_000 or (first[1] and abs(term[1] / first[1]) > 100 ** (index - 1)):
            return None
        givens.update(index=index, term=str(term[1]))
        bindings.append(term[0])
    count = re.search(r'\bfirst (\d{1,2}|three|four|five|six|seven|eight|nine|ten|twelve) (?:terms?|partial sums?)\b', message, re.I)
    count_text = count[1].lower() if count else '8'
    count_names = dict(zip(('three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'twelve'), (3, 4, 5, 6, 7, 8, 9, 10, 12)))
    count = int(count_text) if count_text.isdecimal() else count_names[count_text]
    if not 1 <= count <= 24:
        return None
    preview = 'finite' if timing['stage'] == 'predict' and re.search(r'\bpartial sums?\b', message, re.I) else None
    return dict(kind='geometric-series', bindings=bindings, givens=givens, count=count, **timing,
                **({'preview': preview} if preview else {}))


def _binomial(message, explicit):
    context = _TRIAL_CONTEXT.search(message)
    contextual = []
    if context and (chance := _single(_P, message)):
        contextual = [(context[0] + '\n' + chance[0], Fraction(context[1]), chance[1])]
    alternatives = (
        (('mean', 'variance'), _pairs(_MEAN, _VARIANCE, message)),
        (('n', 'p'), _pairs(_N, _P, message) + [
            (m[0], _fraction(m[1]), _fraction(m[2])) for m in _captures(rf'\b(?:binomial|binom)\s*\(\s*({_NUMBER})\s*,\s*({_NUMBER})\s*\)', message)
        ] + contextual),
        (('n', 'mean'), _pairs(_N, _MEAN, message)),
        (('p', 'mean'), _pairs(_P, _MEAN, message)),
    )
    for fields, matches in alternatives:
        if not matches:
            continue
        if len({(left, right) for _, left, right in matches}) != 1:
            return None
        binding, left, right = matches[0]
        values = dict(zip(fields, (left, right)))
        if (('n' in values and not (values['n'].denominator == 1 and 0 <= values['n'] <= 500))
                or ('p' in values and not 0 <= values['p'] <= 1)
                or any(abs(values.get(name, 0)) > 1_000_000 for name in ('mean', 'variance'))):
            return None
        target = 'mean' if fields == ('n', 'p') and re.search(r'\bmean\b|μ', message, re.I) else None
        if not (timing := _timing(message, explicit, target)):
            return None
        preview = 'baseline' if timing['stage'] == 'predict' and fields == ('n', 'p') and _DOUBLE_N.search(message) else None
        return dict(kind='binomial-distribution', bindings=binding.split('\n'),
                    givens={key: str(value) for key, value in values.items()}, **timing,
                    **({'preview': preview} if preview else {}))
    return None


def _follow_geometric(message, previous):
    first = _single(_FIRST, message)
    givens = previous['givens']
    if first and first[1] != Fraction(givens['first']):
        return None
    matches = _captures(_RATIO + _VALUE, message)
    ratios = list(dict.fromkeys(_fraction(match[1]) for match in matches))
    if not ratios or len(ratios) > 2 or any(abs(ratio) > 100 for ratio in ratios):
        return None
    comparing = len(ratios) == 2 and 'compare' in message.casefold()
    both = bool(re.search(r'\bboth possible ratios\b', message, re.I))
    if not (comparing or both):
        return None
    count = 4 if re.search(r'\b(?:first (?:4|four|few)|both possible ratios)\b', message, re.I) else previous['count']
    return dict(kind=previous['kind'], givens=givens, bindings=[match[0] for match in matches],
                settings={'ratio': str(ratios[0])}, count=count,
                comparison=[str(ratio) for ratio in ratios] if comparing else [], compare=both or comparing)


def _follow_binomial(message, previous):
    givens = previous['givens']
    current = previous.get('settings') or givens
    if not {'n', 'p'} <= set(current):
        return None
    if changed := _CHANGE_N.search(message):
        still = _STILL_P.search(message)
        prob = (still[0], _fraction(still[1])) if still else _single(_P, message)
        if not prob or _fraction(changed[1]) != Fraction(current['n']):
            return None
        p = prob[1]
        n = _fraction(changed[2])
        if p != Fraction(current['p']) or n.denominator != 1 or not 0 <= n <= 500:
            return None
        return dict(kind=previous['kind'], givens=givens, bindings=[changed[0], prob[0]], settings={'n': str(n), 'p': str(p)})
    trials = _single(_N, message)
    matches = _captures(_P + _VALUE, message)
    if trials and str(trials[1]) == current['n'] and {_fraction(match[1]) for match in matches} == {0, 1}:
        return dict(kind=previous['kind'], givens=givens, bindings=[trials[0], *(match[0] for match in matches)],
                    settings={'n': current['n'], 'p': '0'})
    return None


def _select(course, message, previous=None):
    if (not isinstance(message, str) or len(message) > 1800 or _DECLINE.search(message)
            or tutor_modes.uses_only_supplied_source(message)):
        return None
    explicit = _REQUEST.search(message)
    if course == 'math-analysis' and _SERIES.search(message):
        parser, request = _geometric, explicit or _SUMS_TASK.search(message)
    elif course == 'statistics' and (_BINOMIAL.search(message) or (explicit and _TRIAL_CONTEXT.search(message))):
        parser, request = _binomial, explicit or _MOMENTS_TASK.search(message)
    else:
        parser, request = None, None
    try:
        if request and (spec := parser(message, explicit)):
            return {**spec, 'request': request[0]}
        if (previous and _SAME.search(message) and (advance := _ADVANCE.search(message))
                and not tutor_modes.withholds_teaching_reference(message)):
            follow = _follow_geometric if course == 'math-analysis' else _follow_binomial
            if spec := follow(message, previous):
                return {**spec, 'request': advance[0], 'follow': True, 'stage': 'live'}
    except (ValueError, ZeroDivisionError):
        return None
    return None


def select(course, message, mode, approach, prior_rows=()):
    if (course not in {'math-analysis', 'statistics'} or mode not in {'default', 'auto', 'guided', 'coach', 'apply'}
            or approach not in {'default', 'guided', 'coach', 'apply'}):
        return None
    previous = None
    if _SAME.search(message):
        learners = [row.get('content') for row in prior_rows if isinstance(row, dict) and row.get('role') == 'user']
        for earlier in learners[-4:]:
            previous = _select(course, earlier, previous)
    result = _select(course, message, previous)
    if result and (approach not in {'coach', 'apply'} or result.get('follow') or _REQUEST.search(message)):
        return result
    return None


def guidance(spec):
    direction = (
        ' A native Learning Hub control is attached to this reply and uses the learner’s exact givens. '
        'Leave simulator markup and fallback HTML out. Preserve the learner’s numbers and requested order. '
    )
    if spec['stage'] == 'predict':
        preview = ('The chart can show the initial n and p, and leaves the changed case hidden. ' if spec.get('preview') == 'baseline' else
                   'The learner can inspect the finite terms for an entered ratio. The possible ratios and infinite sums stay hidden. ' if spec.get('preview') == 'finite' else '')
        action = 'the built-in Check button' if spec.get('check') else 'the prediction prompt'
        if spec.get('reveal'):
            action += ' and the Reveal results button'
        return (direction + preview + f'Point to {action}. Keep the calculation, inferred values, and answer out of the reply. '
                'Keep feedback and hints aligned with what the learner asked to see after attempting.')
    if spec['kind'] == 'geometric-series':
        return (direction + 'The common ratio and number of terms are editable. Refer to the terms and partial sums as '
                'distinct quantities. Include both real signs whenever both satisfy the givens. For a nonzero first term, '
                'the infinite sum is valid only for |r|<1. Test r=−1 and r=1 by following the partial sums. '
                'If the first term is zero, every partial sum is zero for every real ratio.')
    return (direction + 'The trial count and success probability are editable. An invalid or underdetermined starting '
            'case can have empty parameter fields. For positive μ and variance v, require 0≤v<μ and an admissible '
            'integer n. At v=μ>0, the inferred p=0 contradicts μ>0. At v=0 and μ>0, p=1 and n=μ if μ is an integer. '
            'Given p=0 and μ=0, the count is always zero and the trial count is unidentifiable. '
            'Check admissible parameter pairs by substituting them into both original moment equations.')
