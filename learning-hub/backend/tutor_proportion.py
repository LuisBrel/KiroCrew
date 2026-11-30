"""Bounded data for Tutor exercises with one adjustable numeric quantity."""
from decimal import Decimal
import re


MODE = 'proportion'
OPERATIONS = {'multiply', 'constant-over-input', 'input-over-constant'}
_ADJUST = re.compile(
    r'\b(?:slider|range input|number input|adjustable)\b|'
    r'\b(?:can i|i can|let me|i want to|i[’\']d like to) (?:change|adjust|vary|move|enter|set|slide)\b', re.I)
_OTHER = re.compile(
    r'\b(?:drag[- ]and[- ]drop|drag (?:the )?(?:cards?|items?)|sort(?:ing)?|scrub|free[- ]form|execut\w+|'
    r'run (?:my |the |this )?(?:code|program)|quadratic|exponential|compound(?:ed|ing)?|'
    r'nonlinear|sinusoidal|(?:two|multiple|independent) sliders|(?:adjust|vary|change) both)\b', re.I)
_PAIR = [
    (r'\b(?:rise|elevation|contours?)\b', r'\b(?:run|horizontal|gradient|slope|steep\w*)\b'),
    (r'\b(?:levers?|torques?|moments?)\b', r'\b(?:force|pivot|arm|distance|balance\w*)\b'),
    (r'\b(?:unit[- ]price|price per|cost per|per item|each)\b', r'\b(?:price|cost|total|budget|quantity)\b'),
    (r'\b(?:speed|km/h|mph|m/s|per hour|per second)\b', r'\b(?:time|distance|duration|minutes?|hours?|travel\w*)\b'),
]
_DIRECT = re.compile(r'\b(?:directly|inversely) proportional\b|\bproportional relationship\b|'
                     r'\b(?:multipl\w*|divid\w*)\b[^.!?\n]{0,70}\b(?:constant|fixed|per unit)\b', re.I)


def requested(message):
    return bool(re.search(r'\d', message) and _ADJUST.search(message) and not _OTHER.search(message)
                and (_DIRECT.search(message) or any(re.search(a, message, re.I) and re.search(b, message, re.I)
                                                   for a, b in _PAIR)))


def guidance(message):
    staged = (' The learner asked to predict. Include the prediction field and keep the answer behind the in-chat reveal.'
              if re.search(r'\bpredict(?:ion|ing)?\b', message, re.I) else '')
    return (
        ' The learner requested one adjustable quantity. Use the following exact fence once if the requested result '
        'is a product or quotient of that input and one fixed quantity. Copy the actual given quantities and units. '
        'Replace the example labels and numbers. Match every requested starting value and step. '
        'Choose a small sensible input range and align its value and maximum on steps from its minimum. '
        'Use multiply for input times constant, constant-over-input for constant divided by input, and '
        'input-over-constant for input divided by constant. Exclude zero from a variable denominator range. '
        'Set result.format to percent for a ratio expressed as a percentage, or decimal otherwise. A percent reference '
        'is the raw ratio, such as 0.1 for 10%. If the learner named a fixed comparator, include '
        '"reference":{"label":"Comparator name","value":0.1} with its actual result. When the learner compares two named cases, vary one as requested and keep the other at its given values as the labeled reference. Compute that reference with the same formula and units. All units are plain text. '
        'If the learner wants to predict before checking, include "prediction":{"target":"result","prompt":"Question"} '
        'for a prediction of the computed quantity. Use target "input" when the learner predicts the input value '
        'that balances or equals a fixed reference. Include that reference and allow the learner’s intended settings '
        'in the input range. The check applies an input prediction and shows its result relative to the reference. '
        'Keep the answer out of the surrounding reply. The app computes and reveals it locally.' + staged + ' '
        'This control adjusts one quantity and displays the result. Use an appropriate text alternative for other '
        'operations or controls. Omit raw HTML and code for the control. Write prediction prompts that still make sense when the setting changes. Use the learner’s language.\n'
        '```lh-scenario\n'
        '{"mode":"proportion","title":"Short title","operation":"multiply",'
        '"input":{"label":"Variable","unit":"unit","min":0,"max":10,"step":1,"value":2},'
        '"constant":{"label":"Fixed quantity","unit":"unit per unit","value":3},'
        '"result":{"label":"Calculated quantity","unit":"unit","format":"decimal"}}\n```\n'
    )


def _number(value):
    if type(value) not in (int, float):
        raise ValueError('Expected a number')
    number = Decimal(str(value))
    if not number.is_finite() or abs(number) > 1_000_000 or number.as_tuple().exponent < -6:
        raise ValueError('Numeric quantity is out of bounds')
    return number


def _shape(value, fields):
    if not isinstance(value, dict) or value.keys() != set(fields):
        raise ValueError('Unexpected proportional exercise fields')
    return value


def validate(data, text):
    required = {'mode', 'title', 'operation', 'input', 'constant', 'result'}
    if not required <= data.keys() <= required | {'reference', 'prediction'}:
        raise ValueError('Unexpected proportional exercise fields')
    operation = data['operation']
    if not isinstance(operation, str) or operation not in OPERATIONS:
        raise ValueError('Unsupported operation')

    def label(value, limit=80):
        cleaned = text(value, limit)
        if not cleaned:
            raise ValueError('Missing label')
        return cleaned

    def quantity(value):
        return {'label': label(value['label']), 'unit': label(value['unit'], 32) if value['unit'] != '' else ''}

    source = _shape(data['input'], {'label', 'unit', 'min', 'max', 'step', 'value'})
    fixed = _shape(data['constant'], {'label', 'unit', 'value'})
    result = _shape(data['result'], {'label', 'unit', 'format'})
    low, high, step, start = (_number(source[key]) for key in ('min', 'max', 'step', 'value'))
    constant = _number(fixed['value'])
    if not (low <= start <= high and low < high and step > 0
            and (high - low) / step <= 2_000 and (high - low) % step == (start - low) % step == 0):
        raise ValueError('Input is outside an aligned, bounded range')
    if ((operation == 'constant-over-input' and low <= 0 <= high)
            or (operation == 'input-over-constant' and not constant)):
        raise ValueError('Division by zero')
    if result['format'] not in ('decimal', 'percent'):
        raise ValueError('Unsupported result format')
    if result['format'] == 'percent':
        if result['unit'] not in ('', '%'):
            raise ValueError('Percent format requires a percent unit')
        result = {**result, 'unit': '%'}
    cleaned = {'operation': operation, 'input': {**quantity(source), **{k: source[k] for k in ('min', 'max', 'step', 'value')}},
               'constant': {**quantity(fixed), 'value': fixed['value']},
               'result': {**quantity(result), 'format': result['format']}}
    if 'reference' in data:
        reference = _shape(data['reference'], {'label', 'value'})
        _number(reference['value'])
        cleaned['reference'] = {'label': label(reference['label']), 'value': reference['value']}
    if 'prediction' in data:
        prediction = data['prediction']
        if isinstance(prediction, str):
            cleaned['prediction'] = label(prediction, 240)
        else:
            _shape(prediction, {'target', 'prompt'})
            target = prediction['target']
            if target not in ('input', 'result') or (target == 'input' and 'reference' not in cleaned):
                raise ValueError('Unsupported prediction target')
            cleaned['prediction'] = {'target': target, 'prompt': label(prediction['prompt'], 240)}
    return cleaned
