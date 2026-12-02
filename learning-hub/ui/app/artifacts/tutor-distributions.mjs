/** Native explorers use the givens selected on the authenticated learner row. */
import {button, h, uid} from '../dom.mjs';

const courses = {'geometric-series': 'math-analysis', 'binomial-distribution': 'statistics'};
const maxTrials = 500;
const maxRatio = 100;
const mathNamespace = 'http://www.w3.org/1998/Math/MathML';
const displayNumber = new Intl.NumberFormat('en', {maximumSignificantDigits: 10, useGrouping: false});
const decline = /```|~~~|\b(?:plain[- ]text|text[- ]only|only (?:as|in) (?:plain )?text|source code|html source)\b|\b(?:no|without|avoid|skip|omit|don't|don’t|do not)\b[^.!?;\n]{0,24}\b(?:widgets?|sliders?|explorers?|simulators?|interactive (?:controls?|activities))\b/i;

function fraction(raw) {
  const [num, den = '1'] = raw.split('/');
  return [BigInt(num), BigInt(den)];
}

function asNumber([num, den]) { return Number(num) / Number(den); }
function numeric(raw) { return asNumber(fraction(raw)); }
function bounded(raw, min, max) {
  return typeof raw === 'string' && /^-?\d{1,15}(?:\/[1-9]\d{0,14})?$/.test(raw)
    && numeric(raw) >= min && numeric(raw) <= max;
}

function validGivens(kind, givens) {
  if (!givens || typeof givens !== 'object') return false;
  const fields = Object.keys(givens).sort().join(' ');
  if (kind === 'geometric-series') {
    return bounded(givens.first, -1e6, 1e6) && (
      (fields === 'first ratio' && bounded(givens.ratio, -maxRatio, maxRatio)) ||
      (fields === 'first index term' && Number.isInteger(givens.index) && givens.index >= 2 && givens.index <= 9
        && bounded(givens.term, -1e6, 1e6)));
  }
  return ['n p', 'mean variance', 'mean n', 'mean p'].includes(fields)
    && (!('n' in givens) || (bounded(givens.n, 0, maxTrials) && /^\d+$/.test(givens.n)))
    && (!('p' in givens) || bounded(givens.p, 0, 1))
    && (!('mean' in givens) || bounded(givens.mean, -1e6, 1e6))
    && (!('variance' in givens) || bounded(givens.variance, -1e6, 1e6));
}

export function normalizeDistribution(raw, text, course, previous) {
  const contains = value => typeof value === 'string' && value.length > 0 && value.length <= 180 && text.includes(value);
  if (!course || course !== courses[raw?.kind] || typeof text !== 'string' || text.length > 1800 || decline.test(text)
      || !contains(raw.request) || !Array.isArray(raw.bindings) || !raw.bindings.every(contains)
      || !validGivens(raw.kind, raw.givens) || !['live', 'predict'].includes(raw.stage)) return null;
  const {kind, givens, stage, count, check, reveal, attempt, preview, settings, comparison, compare} = raw;
  const series = kind === 'geometric-series';
  if (raw.bindings.length < 1 || raw.bindings.length > 4 || (series && (!Number.isInteger(count) || count < 1 || count > 24))) return null;
  if (check && (series ? check !== 'convergence' || !('ratio' in givens) : check !== 'mean' || !('n' in givens && 'p' in givens))) return null;
  if (preview && (stage !== 'predict' || preview !== (series ? 'finite' : 'baseline'))) return null;
  if (raw.follow) {
    if (previous?.kind !== kind || stage !== 'live' || !Object.keys(givens).every(key => givens[key] === previous.givens[key])) return null;
    if (series ? !bounded(settings?.ratio, -maxRatio, maxRatio) : !validGivens(kind, settings) || !('n' in settings && 'p' in settings)) return null;
    if (comparison && (!Array.isArray(comparison) || comparison.length > 2 || !comparison.every(r => bounded(r, -maxRatio, maxRatio)))) return null;
  } else if (settings || comparison || compare || (series && raw.bindings.length !== 2)) return null;
  return {kind, givens, stage, count, check, reveal: reveal === true, attempt: attempt === true, preview, settings, comparison, compare: compare === true};
}

function mathNode(tag, ...content) {
  const el = document.createElementNS(mathNamespace, tag);
  el.append(...content);
  return el;
}

function math(label, ...nodes) {
  const el = mathNode('math', ...nodes);
  el.setAttribute('aria-label', label);
  return el;
}

const variable = name => mathNode('mi', name);
const symbol = value => mathNode('mo', value);
const index = (name, value) => mathNode('msub', variable(name), mathNode(/\d/.test(value) ? 'mn' : 'mi', value));
const countSymbol = label => math(label, variable('P'), symbol('('), variable('X'), symbol('='), variable('k'), symbol(')'));

function format(value) {
  if (Math.abs(value) && (Math.abs(value) < 1e-6 || Math.abs(value) >= 1e9)) return value.toExponential(6).replace(/\.?0+e/, 'e').replaceAll('-', '−');
  return displayNumber.format(value || 0).replaceAll('-', '−');
}

function gcd(a, b) {
  while (b) [a, b] = [b, a % b];
  return a < 0n ? -a : a;
}

function formatFraction(num, den) {
  const divisor = gcd(num, den);
  num /= divisor;
  den /= divisor;
  let rest = den;
  for (const factor of [2n, 5n]) while (rest % factor === 0n) rest /= factor;
  return rest === 1n ? format(asNumber([num, den])) : displayGiven(`${num}/${den}`);
}

function displayGiven(value) { return value.replaceAll('-', '−'); }

function parseParameter(text) {
  const match = /^([+\-]?(?:\d{1,15}(?:\.\d{1,16})?|\.\d{1,16}))(?:\s*[/]\s*([1-9]\d{0,14})|(%))?$/
    .exec(text.trim().replaceAll('−', '-'));
  if (!match) return null;
  const [, value, divisor, percent] = match;
  const [whole, decimal = ''] = value.split('.');
  const numerator = BigInt(`${whole || '0'}${decimal}`);
  return [numerator, 10n ** BigInt(decimal.length) * BigInt(divisor || (percent ? 100 : 1))];
}

function field(label, value, {min, max, step = 1, fractions = false, onInput}) {
  const id = uid('lh-distribution-field');
  const input = h('input', {id, type: fractions ? 'text' : 'number', value: value ?? '', attrs: fractions
    ? {maxlength: 34, autocomplete: 'off', spellcheck: 'false'} : {min, max, step, inputmode: 'numeric'}, onInput});
  const exact = () => fractions ? parseParameter(input.value) : null;
  function current() {
    if (!input.value || !input.validity.valid) return null;
    if (!fractions) return input.valueAsNumber;
    const parsed = exact();
    if (!parsed) return null;
    const value = asNumber(parsed);
    return value >= min && value <= max ? value : null;
  }
  return {node: h('label', {attrs: {for: id}}, h('span', {text: label}), input), current, input, exact};
}

function lessonTable(title, columns) {
  const tbody = h('tbody');
  const table = h('table', {class: 'lh-distribution-table'}, h('caption', {text: title}),
    h('thead', null, h('tr', null, columns.map(column => h('th', {attrs: {scope: 'col'}}, column)))), tbody);
  return {node: table, setRows(rows) {
    tbody.replaceChildren(...rows.map(([first, ...rest]) => h('tr', null,
      h('th', {attrs: {scope: 'row'}, text: first}), rest.map(text => h('td', {text})))));
  }};
}

function geometricRows(first, ratio, count) {
  let term = first, sum = 0;
  return Array.from({length: count}, () => {
    sum += term;
    const row = [term, sum];
    term *= ratio;
    return row;
  });
}

function geometricRatios(givens, first) {
  if ('ratio' in givens) return [numeric(givens.ratio)];
  if (first === 0) return [];
  const quotient = numeric(givens.term) / first;
  const power = givens.index - 1;
  if (power % 2 === 0 && quotient < 0) return [];
  const magnitude = Math.abs(quotient) ** (1 / power);
  if (power % 2 === 0 && magnitude > 0) return [magnitude, -magnitude];
  return [Math.sign(quotient) * magnitude];
}

function geometricStatus(first, ratio, rawFirst, exactRatio) {
  if (first === 0) return 'Converges to 0. Every term is zero.';
  if (Math.abs(ratio) < 1) {
    const [firstNum, firstDen] = fraction(rawFirst);
    const limit = exactRatio ? formatFraction(firstNum * exactRatio[1], firstDen * (exactRatio[1] - exactRatio[0]))
      : `approximately ${format(first / (1 - ratio))}`;
    return `Converges to ${limit}. The magnitude of r is less than 1.`;
  }
  if (ratio === -1) return `Diverges. The partial sums alternate between ${format(first)} and 0.`;
  if (ratio === 1) return 'Diverges. Each partial sum adds the same nonzero term.';
  return 'Diverges. The term magnitudes grow, so the terms cannot tend to zero.';
}

function geometric(spec, visible, refresh) {
  const {givens, count} = spec;
  const first = numeric(givens.first);
  const ratios = geometricRatios(givens, first);
  const initialRatio = spec.settings ? numeric(spec.settings.ratio) : ratios[0] ?? (first === 0 && numeric(givens.term) === 0 ? 0 : null);
  const comparisonRatios = spec.comparison?.length === 2 ? spec.comparison.map(numeric) : ratios;
  const startingRatio = spec.settings?.ratio ?? givens.ratio ?? initialRatio;
  const ratio = field('Common ratio r', visible || 'ratio' in givens ? startingRatio : null,
    {min: -maxRatio, max: maxRatio, fractions: true, onInput: refresh});
  const terms = field('Number of terms', count, {min: 1, max: 24, step: 1, onInput: refresh});
  const makeTable = title => lessonTable(title, ['Index n', math('Term a sub n', index('a', 'n')),
    math('Partial sum S sub n', index('S', 'n'))]);
  const table = makeTable('Terms and partial sums');
  const previewTable = spec.preview === 'finite' ? makeTable('Preview for your entered ratio') : null;
  const readout = h('p', {class: 'lh-distribution-result', attrs: {role: 'status'}});
  const condition = h('p', null, 'For a nonzero first term, ',
    math('absolute value of r less than one', symbol('|'), variable('r'), symbol('|'), symbol('<'), mathNode('mn', '1')),
    ' gives ', math('infinite sum equals the first term divided by one minus the ratio', index('S', '∞'), symbol('='),
      mathNode('mfrac', index('a', '1'), mathNode('mrow', mathNode('mn', '1'), symbol('−'), variable('r')))), '.');
  const setRatio = value => { ratio.input.value = value ?? ''; refresh(); };
  const candidates = ratios.length === 2 ? `Both r = ${format(ratios[0])} and r = ${format(ratios[1])} fit the givens.` : '';
  let sourceResult = candidates;
  if (!ratios.length) {
    sourceResult = initialRatio === 0 ? 'Both given terms are zero, so every real ratio gives the same zero series.'
      : 'No real ratio fits these givens. You can try ratios separately below.';
  }
  const compare = comparisonRatios.length === 2 ? lessonTable('Partial sums for both ratios',
    ['Number of terms', ...comparisonRatios.map(r => `r = ${format(r)}`)]) : null;
  const more = compare && h('details', {open: spec.compare}, h('summary', {
    text: spec.comparison?.length === 2 ? 'Compare these boundary ratios' : 'Compare both compatible ratios',
  }), compare.node);
  const buttons = h('div', {class: 'lh-distribution-actions'},
    ratios.length === 2 && ratios.map(r => button(`Use r = ${format(r)}`, {onClick: () => setRatio(r)})),
    button('Try r = −1', {onClick: () => setRatio(-1)}),
    button('Try r = 1', {onClick: () => setRatio(1)}),
    button('Reset', {onClick: () => { terms.input.value = count; setRatio(startingRatio); }}));
  const givenText = ['First term ' + displayGiven(givens.first),
    'ratio' in givens ? 'common ratio ' + displayGiven(givens.ratio) : `term ${givens.index} is ${displayGiven(givens.term)}`];
  return {
    given: givenText.join(' · '), fields: [ratio.node, terms.node], buttons, preview: previewTable?.node,
    hint: 'Enter a ratio, then send it and your predicted infinite sum in chat when you want a check.',
    updatePreview() {
      if (!previewTable) return;
      const r = ratio.current(), n = terms.current();
      previewTable.node.hidden = r === null || n === null;
      if (!previewTable.node.hidden) previewTable.setRows(geometricRows(first, r, n).map(([term, sum], i) => [i + 1, format(term), format(sum)]));
    },
    result: [sourceResult && h('p', {class: 'lh-distribution-original', text: sourceResult}), readout,
      condition, table.node, more],
    applyInitial() { if (!ratio.input.value) ratio.input.value = startingRatio ?? ''; },
    expected() { const r = ratio.current(); return r === null ? null : first === 0 || Math.abs(r) < 1 ? 'yes' : 'no'; },
    update() {
      const r = ratio.current(), n = terms.current();
      table.node.hidden = r === null || n === null;
      if (r === null || n === null) {
        readout.textContent = r === null ? 'Enter a ratio from −100 to 100.' : 'Enter a whole number of terms from 1 to 24.';
        return;
      }
      readout.textContent = geometricStatus(first, r, givens.first, ratio.input.value.includes('/') || !/\.\d{9,}/.test(ratio.input.value) ? ratio.exact() : null);
      table.setRows(geometricRows(first, r, n).map(([term, sum], i) => [i + 1, format(term), format(sum)]));
      if (compare) {
        const [left, right] = comparisonRatios.map(value => geometricRows(first, value, n));
        compare.setRows(left.map(([, sum], i) => [i + 1, format(sum), format(right[i][1])]));
      }
    },
  };
}

function fitBinomial(givens) {
  if ('n' in givens && 'p' in givens) return {n: numeric(givens.n), p: numeric(givens.p)};
  const [mean, meanDen] = fraction(givens.mean);
  const impossible = text => ({n: null, p: null, note: text});
  if (mean < 0n) return impossible('A binomial mean cannot be negative.');
  function candidate([count, countDen], [prob, probDen]) {
    if (prob < 0n || prob > probDen || count < 0n) return impossible('No binomial parameters satisfy these givens.');
    if (count % countDen !== 0n) return impossible(`The required trial count is ${format(asNumber([count, countDen]))}. A trial count must be a whole number.`);
    if (count > BigInt(maxTrials) * countDen) return {n: null, p: null,
      note: `The fitted trial count is ${format(asNumber([count, countDen]))}. The explorer accepts up to ${maxTrials} trials.`};
    return {n: asNumber([count, countDen]), p: asNumber([prob, probDen])};
  }
  if ('n' in givens) {
    const n = BigInt(givens.n);
    if (n === 0n && mean === 0n) return {n: 0, p: null, point: true, note: 'With zero trials the count is always zero. The success probability is undetermined.'};
    if (n === 0n) return impossible('Zero trials require a mean of zero.');
    return candidate([n, 1n], [mean, meanDen * n]);
  }
  if ('p' in givens) {
    const [prob, probDen] = fraction(givens.p);
    if (prob === 0n && mean === 0n) return {n: null, p: 0, point: true, note: 'With p = 0, the count is always zero. The trial count cannot be identified.'};
    if (prob === 0n) return impossible('A success probability of zero cannot give a positive mean.');
    return candidate([mean * probDen, meanDen * prob], [prob, probDen]);
  }
  const [variance, varianceDen] = fraction(givens.variance);
  if (variance < 0n) return impossible('A variance cannot be negative.');
  if (mean === 0n) {
    return variance === 0n ? {n: null, p: null, point: true,
      note: 'The count is always zero. The moments allow p = 0 or n = 0, so they do not determine both parameters.'}
      : impossible('A binomial with mean zero has variance zero.');
  }
  const probabilityDen = mean * varianceDen;
  const varianceScaled = variance * meanDen;
  if (varianceScaled === probabilityDen) return impossible('No binomial fits these givens. A variance equal to a positive mean would require p = 0, which gives mean zero.');
  if (varianceScaled > probabilityDen) return impossible('No binomial fits these givens. With positive mean, variance must be smaller than the mean.');
  const probability = probabilityDen - varianceScaled;
  return candidate([mean * probabilityDen, meanDen * probability], [probability, probabilityDen]);
}

/** Start at the mode so calculating the tails does not underflow before reaching the peak. */
function binomialMasses(n, p) {
  const masses = new Array(n + 1).fill(0);
  if (p === 0 || p === 1 || n === 0) {
    masses[p === 1 ? n : 0] = 1;
    return masses;
  }
  const mode = Math.min(n, Math.floor((n + 1) * p));
  masses[mode] = 1;
  for (let k = mode; k > 0; k -= 1) masses[k - 1] = masses[k] * (k / (n - k + 1)) * ((1 - p) / p);
  for (let k = mode; k < n; k += 1) masses[k + 1] = masses[k] * ((n - k) / (k + 1)) * (p / (1 - p));
  const total = masses.reduce((sum, mass) => sum + mass, 0);
  return masses.map(mass => mass / total);
}

function binomial(spec, visible, refresh) {
  const {givens} = spec;
  const start = fitBinomial(spec.settings || givens);
  const n = field('Number of trials n', visible || 'n' in givens ? start.n : null, {min: 0, max: maxTrials, step: 1, onInput: refresh});
  const startingProbability = spec.settings?.p ?? givens.p ?? start.p;
  const p = field('Success probability p', visible || 'p' in givens ? startingProbability : null,
    {min: 0, max: 1, fractions: true, onInput: refresh});
  const peak = h('div', {class: 'lh-distribution-bars', attrs: {role: 'img'}});
  const domainEnd = h('span');
  const chart = h('figure', null, peak, h('figcaption', {class: 'lh-distribution-axis'}, '0', domainEnd));
  const mean = h('dd'), variance = h('dd');
  const metrics = h('dl', {class: 'lh-distribution-moments'},
    h('div', null, h('dt', null, 'Mean ', math('mu equals n times p', variable('μ'), symbol('='), variable('n'), variable('p'))), mean),
    h('div', null, h('dt', null, 'Variance ', math('v equals n times p times one minus p', variable('v'), symbol('='),
      variable('n'), variable('p'), symbol('('), mathNode('mn', '1'), symbol('−'), variable('p'), symbol(')'))), variance));
  const table = lessonTable('Probability for each number of successes', ['Successes k', countSymbol('Probability of exactly k successes')]);
  const probabilities = h('details', null, h('summary', {text: 'View probabilities'}),
    h('div', {class: 'lh-distribution-table-scroll', attrs: {tabindex: 0, role: 'region', 'aria-label': 'Probability values'}}, table.node));
  const readout = h('p', {class: 'lh-distribution-result', attrs: {role: 'status'}});
  const results = h('div', {class: 'lh-distribution-values'}, metrics, chart, probabilities);
  function setValues(trials, probability) { n.input.value = trials ?? ''; p.input.value = probability ?? ''; refresh(); }
  const buttons = h('div', {class: 'lh-distribution-actions'},
    button('Try p = 0', {onClick: () => setValues(n.current(), 0)}),
    button('Try p = 1', {onClick: () => setValues(n.current(), 1)}),
    button('Reset', {onClick: () => setValues(start.n, startingProbability)}));
  const labels = {n: 'Trials n', p: 'Success probability p', mean: 'Mean', variance: 'Variance'};
  const given = Object.entries(givens).map(([key, value]) => `${labels[key]} ${displayGiven(value)}`).join(' · ');
  return {
    given, fields: [n.node, p.node], buttons,
    result: [start.note && h('p', {class: 'lh-distribution-original', text: start.note}), readout, results],
    applyInitial() {
      if (spec.preview === 'baseline') {
        n.input.value = Math.min(maxTrials, 2 * start.n);
        p.input.value = startingProbability;
        return;
      }
      if (!n.input.value) n.input.value = start.n ?? '';
      if (!p.input.value) p.input.value = startingProbability ?? '';
    },
    expected() { const a = n.current(), b = p.current(); return a === null || b === null ? null : a * b; },
    update(starting = false) {
      const trials = starting ? start.n : n.current(), prob = starting ? start.p : p.current();
      const invalid = (n.input.value && trials === null) || (p.input.value && prob === null);
      const partlyKnown = !invalid && ((trials === null && prob === 0) || (trials === 0 && prob === null)
        || (trials === null && prob === null && start.point));
      results.hidden = !partlyKnown && (trials === null || prob === null);
      if (results.hidden) {
        readout.textContent = `Enter a whole number of trials from 0 to ${maxTrials} and a probability from 0 to 1.`;
        return;
      }
      const size = trials ?? 0, chance = prob ?? 0;
      const masses = binomialMasses(size, chance);
      const max = Math.max(...masses), mode = masses.indexOf(max);
      const mu = size * chance, v = mu * (1 - chance);
      const exact = starting ? parseParameter(String(startingProbability)) : p.exact();
      const meanText = exact ? formatFraction(BigInt(size) * exact[0], exact[1]) : format(mu);
      const varianceText = exact ? formatFraction(BigInt(size) * exact[0] * (exact[1] - exact[0]), exact[1] ** 2n) : format(v);
      mean.textContent = meanText;
      variance.textContent = varianceText;
      readout.textContent = max === 1 && (size === 0 || chance === 0 || chance === 1)
        ? `The count is always ${mode}. The mean is ${format(mu)} and the variance is zero.`
        : `Mean ${meanText}. Variance ${varianceText}.`;
      peak.setAttribute('aria-label', `Probability distribution. Highest bar at ${mode} successes with probability ${format(max)}.`);
      peak.style.setProperty('--lh-bar-gap', size < 100 ? '1px' : '0');
      peak.replaceChildren(...masses.map(value => h('span', {style: {'--lh-mass': `${100 * value}%`}})));
      domainEnd.textContent = size ? `${size} successes` : '';
      table.setRows(masses.map((value, k) => [k, format(value)]));
    },
  };
}

export function prependDistribution(root, spec) {
  const series = spec.kind === 'geometric-series';
  const title = series ? 'Geometric series explorer' : 'Binomial distribution explorer';
  let visible = spec.stage === 'live';
  let checked = false;
  const model = (series ? geometric : binomial)(spec, visible, refresh);
  const baseline = spec.preview === 'baseline';
  const results = h('div', {class: 'lh-distribution-values', hidden: !visible && !baseline}, model.buttons, model.result);
  model.buttons.hidden = !visible;
  const baselineNote = baseline && h('p', {class: 'lh-distribution-original', text: 'Starting distribution. Predict what happens when the number of trials doubles.'});
  const controls = h('div', {class: 'lh-distribution-fields'}, model.fields);
  const card = h('section', {class: 'lh-distribution', dataset: {part: spec.kind}, attrs: {'aria-label': title}},
    h('strong', {class: 'lh-distribution-title', text: title}),
    h('p', {class: 'lh-distribution-givens', text: `Problem givens · ${model.given}`}), controls);
  const feedback = h('p', {class: 'lh-distribution-result', attrs: {role: 'status'}});
  const prediction = spec.check === 'convergence' ? h('select', null,
    h('option', {value: '', text: 'Choose…'}), h('option', {value: 'yes', text: 'Converges'}), h('option', {value: 'no', text: 'Diverges'}))
    : h('input', {type: spec.check ? 'number' : 'text', attrs: spec.check ? {step: 'any', inputmode: 'decimal'} : {maxlength: 250}});
  const checkButton = spec.check ? button('Check prediction', {onClick: () => {
    const expected = model.expected();
    if (expected === null) {
      feedback.textContent = 'Enter valid parameters before checking.';
      return;
    }
    const correct = spec.check === 'mean' ? Math.abs(prediction.valueAsNumber - expected) <= 1e-9
      : prediction.value === expected;
    checked = true;
    feedback.textContent = correct ? 'Correct.' : 'That prediction does not match these settings. Try again.';
    syncActions();
  }}) : null;
  const revealButton = spec.reveal ? button('Reveal results', {onClick: () => {
    visible = true;
    model.applyInitial();
    results.hidden = false;
    model.buttons.hidden = false;
    if (baselineNote) baselineNote.hidden = true;
    predictionBox.hidden = true;
    model.update();
    model.buttons.querySelector('button').focus();
  }}) : null;
  const predictionBox = h('div', {class: 'lh-distribution-values'});
  function syncActions() {
    const hasPrediction = !!prediction.value.trim();
    if (checkButton) checkButton.disabled = !hasPrediction;
    if (revealButton) revealButton.disabled = (!!checkButton && !checked) || (spec.attempt && !hasPrediction);
  }
  function refresh() {
    if (visible || baseline) model.update(!visible);
    if (!visible) model.updatePreview?.();
    checked = false;
    feedback.textContent = '';
    syncActions();
  }
  if (!visible) {
    if (checkButton || (revealButton && spec.attempt)) {
      const label = spec.check === 'mean' ? 'Predicted mean' : spec.check === 'convergence' ? 'Will the series converge?' : 'Your prediction';
      predictionBox.append(h('label', {class: 'lh-distribution-field'}, h('span', {text: label}), prediction));
      prediction.addEventListener('input', refresh);
    } else if (!revealButton) predictionBox.append(h('p', {text: model.preview ? model.hint : 'Make your prediction in chat when you are ready.'}));
    if (checkButton || revealButton) predictionBox.append(h('div', {class: 'lh-distribution-actions'}, checkButton, revealButton), feedback);
    if (model.preview) predictionBox.append(model.preview);
    card.append(predictionBox);
  }
  if (baselineNote) card.append(baselineNote);
  card.append(results);
  refresh();
  root.prepend(card);
}
