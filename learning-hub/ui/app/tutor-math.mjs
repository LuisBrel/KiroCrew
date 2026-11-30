/** Render only explicit formula spans, preserving the learner's editable and sent text. */
const spans = /(```[\s\S]*?(?:```|$)|`[^`\n]*`)|\\\[([\s\S]+?)\\\]|\\\(([\s\S]+?)\\\)|\$\$([\s\S]+?)\$\$|(?<![\\\w$])\$(?![\s$])([^$\n]+?)(?<!\s)\$(?![\w$])/g;

export function mathSpans(text) {
  const items = [];
  for (const match of text.matchAll(spans)) {
    if (match[1]) continue;
    const latex = match[2] ?? match[3] ?? match[4] ?? match[5];
    if (latex.length > 4000) continue;
    items.push({start: match.index, end: match.index + match[0].length,
      latex: latex.trim(), display: match[2] !== undefined || match[4] !== undefined});
    if (items.length === 24) break;
  }
  return items;
}

export async function learnerMathFragment(doc, render, text, spans, preview = false) {
  const out = doc.createDocumentFragment();
  let from = 0;
  const values = await Promise.all(spans.map(token => render.fragment(token.latex, {kind: 'math', display: !preview && token.display})));
  spans.forEach((token, i) => {
    if (!preview) out.append(doc.createTextNode(text.slice(from, token.start)));
    const el = doc.createElement(token.display && !preview ? 'div' : 'span');
    el.className = 'lh-learner-formula'; el.append(values[i]); out.append(el);
    from = token.end;
  });
  if (!preview) out.append(doc.createTextNode(text.slice(from)));
  return out;
}
