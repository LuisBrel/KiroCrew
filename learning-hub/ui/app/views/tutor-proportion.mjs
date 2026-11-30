import {h, uid} from '../dom.mjs';

const precision = 1_000_000;
const scale = BigInt(precision);
const number = new Intl.NumberFormat(undefined, {maximumFractionDigits: 6});
const decimalPoint = number.formatToParts(0.5).find(part => part.type === 'decimal').value;
const operations = {
  multiply: (input, constant) => [input * constant, scale * scale],
  'constant-over-input': (input, constant) => [constant, input],
  'input-over-constant': (input, constant) => [input, constant],
};

function ticks(value) {
  if (!Number.isFinite(value) || Math.abs(value) > precision) return null;
  const scaled = Math.round(value * precision);
  return scaled / precision === value ? BigInt(scaled) : null;
}

function config(node) {
  try {
    const spec = JSON.parse(node.dataset.config);
    const {input, constant, result, operation, reference, prediction} = spec;
    if (!Object.hasOwn(operations, operation)
        || ![input, constant, result].every(x => typeof x?.label === 'string' && typeof x.unit === 'string')
        || !['decimal', 'percent'].includes(result.format)
        || (prediction !== undefined && typeof prediction !== 'string' &&
          (typeof prediction?.prompt !== 'string' || !['result', 'input'].includes(prediction.target)
            || (prediction.target === 'input' && !reference)))
        || (reference !== undefined && (typeof reference?.label !== 'string' || ticks(reference.value) === null))) return null;
    const [low, high, step, start, fixed] = [input.min, input.max, input.step, input.value, constant.value].map(ticks);
    if ([low, high, step, start, fixed].includes(null) || low > start || start > high || low >= high || step <= 0n
        || (high - low) % step || (start - low) % step || (high - low) / step > 2_000n
        || (operation === 'constant-over-input' && low <= 0n && high >= 0n)
        || (operation === 'input-over-constant' && fixed === 0n)) return null;
    return {spec, fixed, low, high, step, start};
  } catch { return null; }
}

function withUnit(text, unit) { return text + (unit === '%' ? '%' : unit ? ` ${unit}` : ''); }

function formatted(numerator, denominator, result) {
  const displayed = result.format === 'percent' ? numerator * 100n : numerator;
  const absolute = n => n < 0n ? -n : n;
  const divisor = absolute(denominator);
  const scaled = absolute(displayed) * scale;
  const rounded = (scaled + divisor / 2n) / divisor;
  const whole = number.format(rounded / scale);
  const fraction = String(rounded % scale).padStart(6, '0').replace(/0+$/, '');
  const sign = rounded !== 0n && (displayed < 0n) !== (denominator < 0n) ? '−' : '';
  const value = sign + whole + (fraction ? decimalPoint + fraction : '');
  return (scaled % divisor !== 0n ? '≈ ' : '') + withUnit(value, result.unit);
}

function label(text, unit) { return unit ? `${text} (${unit})` : text; }

function comparisonChart(result, reference, evaluate, low, high) {
  const fixed = [ticks(reference.value), scale];
  const asNumber = ([value, divisor]) => Number(value) / Number(divisor);
  const domain = [evaluate(low), evaluate(high), fixed, [0n, 1n]].sort((a, b) => asNumber(a) - asNumber(b));
  const first = domain[0], last = domain.at(-1);
  const min = asNumber(first), max = asNumber(last);
  if (!(min < max)) return null;
  const position = fraction => 100 * (asNumber(fraction) - min) / (max - min) + '%';

  function track(name, part) {
    const marker = h('span', {class: 'lh-proportion-marker', dataset: {part}});
    const zero = min < 0 && max > 0 ? h('span', {class: 'lh-proportion-zero', style: {left: position([0n, 1n])}}) : null;
    return {marker, row: h('div', {class: 'lh-proportion-plot-row'}, h('span', {text: name}),
      h('div', {class: 'lh-proportion-track', attrs: {'aria-hidden': 'true'}}, zero, marker))};
  }

  const live = track(result.label, 'proportion-value-marker');
  const baseline = track(reference.label, 'proportion-reference-marker');
  baseline.marker.style.left = position(fixed);
  const node = h('figure', {class: 'lh-proportion-chart', dataset: {part: 'proportion-chart'},
    attrs: {'aria-label': 'Shared comparison scale'}}, live.row, baseline.row,
  h('div', {class: 'lh-proportion-axis'}, h('span', {text: formatted(...first, result)}),
    h('span', {text: formatted(...last, result)})));
  return {node, update: fraction => { live.marker.style.left = position(fraction); }};
}

function mount(node, {spec, fixed, low, high, step, start}) {
  const {input, constant, result, operation, reference, prediction} = spec;
  const target = typeof prediction === 'string' ? null : prediction?.target;
  const prompt = typeof prediction === 'string' ? prediction : prediction?.prompt;
  const promptLine = prediction ? h('p', {text: prompt}) : null;
  const startQuantity = withUnit(number.format(input.value), input.unit);
  const namesInitialSetting = input.unit && prompt?.toLowerCase().includes(startQuantity.toLowerCase());
  const guessUnit = target === 'input' ? input.unit : target === 'result' ? result.unit : '';
  const guessLabel = target === 'input' ? 'Your predicted setting' : 'Your prediction';
  let current = start;
  const rangeId = uid('lh-proportion-range'), entryId = uid('lh-proportion-number');
  const statusId = uid('lh-proportion-status'), guessId = uid('lh-proportion-guess');
  const bounds = {min: input.min, max: input.max, step: input.step};
  const slider = h('input', {id: rangeId, type: 'range', ...bounds, value: input.value});
  const entry = h('input', {id: entryId, type: 'number', ...bounds, value: input.value,
    attrs: {inputmode: 'decimal', 'aria-describedby': statusId}});
  const error = h('p', {id: statusId, class: 'lh-feedback', attrs: {role: 'status'}});
  const readout = h('p', {dataset: {part: 'proportion-result'}, attrs: {role: 'status', 'aria-atomic': 'true', tabindex: '-1'}});
  const guessError = target === 'input' ? h('p', {id: uid('lh-proportion-guess-status'), class: 'lh-feedback', attrs: {role: 'status'}}) : null;
  const guess = prediction ? h('input', {id: guessId, type: 'number', ...(target === 'input' ? bounds : {step: 'any'}),
    attrs: {inputmode: 'decimal', 'aria-describedby': guessError?.id}}) : null;
  const reveal = prediction ? h('button', {type: 'button', class: 'lh-btn', text: 'Reveal result', disabled: true}) : null;
  readout.hidden = Boolean(prediction);

  const evaluate = value => operations[operation](value, fixed);
  const ref = reference ? ticks(reference.value) : null;
  const chart = reference ? comparisonChart(result, reference, evaluate, low, high) : null;
  if (chart) chart.node.hidden = Boolean(prediction);
  const fixedReference = prediction && reference
    ? h('p', {text: `${reference.label} (fixed): ${formatted(ref, scale, result)}.`}) : null;
  function updateReadout() {
    const [value, divisor] = evaluate(current);
    const delta = (value * scale - (ref ?? 0n) * divisor) * (divisor < 0n ? -1n : 1n);
    const relation = delta === 0n ? 'equals' : delta < 0n ? 'is lower than' : 'is higher than';
    const calculated = `${result.label}: ${formatted(value, divisor, result)}.`;
    const comparison = reference ? ` ${result.label} ${relation} ${reference.label} (${formatted(ref, scale, result)}).` : '';
    const predicted = guess && Number.isFinite(guess.valueAsNumber)
      ? ` ${guessLabel}: ${withUnit(number.format(guess.valueAsNumber), guessUnit)}.` : '';
    readout.textContent = calculated + comparison + predicted;
    chart?.update([value, divisor]);
  }

  function hideResult() {
    readout.hidden = true;
    readout.textContent = '';
    if (chart) chart.node.hidden = true;
    if (fixedReference) fixedReference.hidden = false;
  }

  const rangeMessage = `Use a value from ${number.format(input.min)} to ${number.format(input.max)} in steps of ${number.format(input.step)}.`;
  function inputTick(value) {
    const next = ticks(value);
    return next !== null && next >= low && next <= high && (next - low) % step === 0n ? next : null;
  }

  function setValue(next, {keepPrediction = false} = {}) {
    if (next !== current) {
      current = next;
      if (guess && !keepPrediction) {
        guess.value = '';
        guess.removeAttribute('aria-invalid');
        if (guessError) guessError.textContent = '';
        reveal.disabled = true;
        hideResult();
      }
    }
    slider.value = entry.value = String(Number(current) / precision);
    const setting = withUnit(number.format(Number(current) / precision), input.unit);
    slider.setAttribute('aria-valuetext', setting);
    if (promptLine && target !== 'input' && namesInitialSetting) {
      promptLine.textContent = current === start ? prompt : `Make a new prediction for ${input.label} = ${setting}.`;
    }
    entry.removeAttribute('aria-invalid');
    error.textContent = '';
    if (!readout.hidden) updateReadout();
  }

  slider.addEventListener('input', () => setValue(inputTick(slider.valueAsNumber) ?? current));
  entry.addEventListener('input', () => {
    const next = inputTick(entry.valueAsNumber);
    if (next === null) {
      entry.setAttribute('aria-invalid', 'true');
      error.textContent = rangeMessage;
      return;
    }
    setValue(next);
  });
  guess?.addEventListener('input', () => {
    hideResult();
    reveal.disabled = target === 'input' ? inputTick(guess.valueAsNumber) === null : !Number.isFinite(guess.valueAsNumber);
    if (guessError) {
      const invalid = reveal.disabled && Boolean(guess.value || guess.validity.badInput);
      if (invalid) guess.setAttribute('aria-invalid', 'true');
      else guess.removeAttribute('aria-invalid');
      guessError.textContent = invalid ? rangeMessage : '';
    }
  });
  reveal?.addEventListener('click', () => {
    if (reveal.disabled) return;
    if (target === 'input') {
      const next = inputTick(guess.valueAsNumber);
      if (next === null) return;
      setValue(next, {keepPrediction: true});
    }
    readout.hidden = false;
    if (chart) chart.node.hidden = false;
    if (fixedReference) fixedReference.hidden = true;
    updateReadout();
    readout.focus();
  });

  const children = [
    h('p', {text: `${constant.label}: ${withUnit(number.format(constant.value), constant.unit)}.`}),
    fixedReference,
    h('div', {class: 'lh-proportion-controls'},
      h('label', {attrs: {for: rangeId}, text: label(input.label, input.unit)}), slider,
      h('label', {attrs: {for: entryId}, text: label(`Set ${input.label}`, input.unit)}), entry),
    error,
    ...(guess ? [promptLine, h('div', {class: 'lh-proportion-controls'},
      h('label', {attrs: {for: guessId}, text: label(guessLabel, guessUnit)}), guess, reveal), guessError] : []),
    readout,
    chart?.node,
  ];
  node.replaceChildren(...children.filter(Boolean));
  setValue(start);
}

export function hydrateProportions(root) {
  for (const node of root.querySelectorAll('[data-part="scenario"][data-mode="proportion"] [data-part="proportion"]')) {
    const exercise = config(node);
    if (exercise) mount(node, exercise);
    else node.append(h('p', {class: 'lh-truncated', text: 'This interactive example could not be displayed.'}));
  }
}
