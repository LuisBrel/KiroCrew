import {button, h, uid} from './dom.mjs';

const MATCHES = 'lh-lesson-find';
const CURRENT = 'lh-lesson-find-current';
const activeByDocument = new WeakMap();
const NON_CONTENT = [
  'script', 'style', 'annotation', 'annotation-xml', 'svg', 'button', 'input', 'select', 'textarea',
  '[hidden]', '[inert]', '[aria-hidden="true"]', '.lh-vh', '.lh-lesson-bridge',
  '[data-part="syntea-lesson-radar"]', '[data-part="syntea-concept-bar"]', '[data-part="recall-launcher"]',
].join(', ');

/** Match a literal phrase in visible text, keeping inline formatting within a match. */
function findRanges(pane, query, includeCheckOptions) {
  if (query.includes('\0')) return [];
  const doc = pane.ownerDocument;
  const win = doc.defaultView;
  const parts = [];
  let text = '';

  function visit(node) {
    if (node.nodeType === 3) {
      const value = node.data;
      if (value) parts.push({node, start: text.length, end: text.length + value.length});
      text += value;
      return;
    }
    if (node.nodeType !== 1) return;
    if (node.matches(NON_CONTENT) && !(includeCheckOptions && node.matches('.lh-check-opt'))) {
      if (node.matches('svg, button, input, select, textarea')) text += '\0';
      return;
    }
    const style = win.getComputedStyle(node);
    if (style.display === 'none' || style.visibility !== 'visible' || style.contentVisibility === 'hidden') return;
    if (node.localName === 'br') { text += '\n'; return; }

    // A phrase can span an emphasis, link, or token, but not separate paragraphs or cells.
    const block = !/^(?:inline|contents|math)/.test(style.display);
    if (block) text += '\0';
    if (node.localName === 'details' && !node.open) {
      const summary = node.querySelector(':scope > summary');
      if (summary) visit(summary);
    } else for (const child of node.childNodes) visit(child);
    if (block) text += '\0';
  }

  visit(pane);
  const literal = query.split(/\s+/).map(word => word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('\\s+');
  const ranges = [];
  let i = 0;
  for (const match of text.matchAll(new RegExp(literal, 'giu'))) {
    const start = match.index, end = start + match[0].length;
    while (parts[i].end <= start) i += 1;
    const first = parts[i];
    while (parts[i].end < end) i += 1;
    const last = parts[i];
    const range = doc.createRange();
    range.setStart(first.node, start - first.start);
    range.setEnd(last.node, end - last.start);
    ranges.push({range, offset: start});
  }
  return ranges;
}

function reveal(range, bar) {
  const doc = bar.ownerDocument;
  const win = doc.defaultView;
  const element = range.startContainer.parentElement;
  element.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});

  // A parent can be taller than the viewport, or a code line can overflow it.
  // Scroll any clipped range into the visible area of each scroll container.
  for (let parent = element; parent; parent = parent.parentElement) {
    const viewport = parent === doc.scrollingElement;
    const style = win.getComputedStyle(parent);
    const scrollable = /^(?:auto|scroll|hidden|overlay)$/;
    const scrollX = viewport || (parent.scrollWidth > parent.clientWidth && scrollable.test(style.overflowX));
    const scrollY = viewport || (parent.scrollHeight > parent.clientHeight && scrollable.test(style.overflowY));
    if (!scrollX && !scrollY) continue;
    const hit = range.getClientRects()[0];
    if (!hit) return;
    const bounds = parent.getBoundingClientRect();
    const left = viewport ? 0 : bounds.left + parent.clientLeft;
    const right = left + (viewport ? doc.documentElement.clientWidth : parent.clientWidth);
    const boxTop = viewport ? 0 : bounds.top + parent.clientTop;
    const bottom = boxTop + (viewport ? doc.documentElement.clientHeight : parent.clientHeight);
    const top = Math.min(bottom, Math.max(boxTop, bar.getBoundingClientRect().bottom));
    const deltaX = scrollX && (hit.left < left || hit.right > right) ? (hit.left + hit.right - left - right) / 2 : 0;
    const deltaY = scrollY && (hit.top < top || hit.bottom > bottom) ? (hit.top + hit.bottom - top - bottom) / 2 : 0;
    if (deltaX || deltaY) parent.scrollBy({left: deltaX, top: deltaY, behavior: 'instant'});
  }
}

/** Find operates on rendered text in the active pane. Transcript coverage is supplied separately. */
export function createLessonFind(panel, {scope = 'lesson', roots = pane => [pane],
  keyFor = () => null, onQuery = null, onClose = null, onRetry = null, onReveal = null,
  overlayAnchor = null} = {}) {
  const doc = panel.ownerDocument;
  const win = doc.defaultView;
  const app = panel.closest('.lh-app') || panel;
  const workspace = panel.closest('.lh-main-shell') || app;
  const toolbar = workspace.querySelector('.lh-topbar');
  const registry = typeof win.Highlight === 'function' ? win.CSS?.highlights : null;
  let pane = null, matches = [], current = -1, bookmark = null, opener = null, coverageText = '', frame = 0;
  let revealFirst = false;
  let lastInteractionInApp = app.dataset.embedded !== 'true';
  const findLabel = `Find in ${scope}`;
  const closeLabel = `Close ${scope} find`;

  const input = h('input', {
    type: 'text', inputMode: 'search', class: 'lh-input lh-lesson-find-input', placeholder: findLabel,
    autocomplete: 'off', attrs: {role: 'searchbox', 'aria-label': findLabel, spellcheck: 'false'},
    onInput: event => { if (!event.isComposing) queryChanged(); }, onCompositionend: queryChanged,
    onKeydown: event => {
      if (event.key !== 'Enter' || event.isComposing || event.altKey || event.ctrlKey || event.metaKey) return;
      event.preventDefault();
      move(event.shiftKey ? -1 : 1);
    },
  });
  const status = h('span', {class: 'lh-lesson-find-status', attrs: {role: 'status', 'aria-atomic': 'true'}});
  const previous = button('Previous match', {icon: 'chevron', iconOnly: true, cls: 'lh-lesson-find-prev',
    title: 'Previous match (Shift+Enter)', onClick: () => move(-1)});
  const next = button('Next match', {icon: 'chevron', iconOnly: true, cls: 'lh-lesson-find-next',
    title: 'Next match (Enter)', onClick: () => move(1)});
  const closeButton = button(closeLabel, {icon: 'close', iconOnly: true, title: `${closeLabel} (Esc)`,
    onClick: () => close(true)});
  const coverage = h('span', {attrs: {role: 'status'}});
  const retry = button('Retry', {cls: 'lh-btn-sm', onClick: () => onRetry?.()});
  retry.hidden = true;
  const coverageRow = h('div', {class: 'lh-find-coverage lh-small', hidden: true}, coverage, retry);
  const bar = h('div', {id: uid('lh-lesson-find'), class: 'lh-lesson-find', hidden: true,
    attrs: {role: 'search', 'aria-label': `Find in this ${scope}`}},
    h('div', {class: 'lh-lesson-find-box'}, input, status,
      h('div', {class: 'lh-lesson-find-actions'}, previous, next, closeButton), coverageRow));
  const trigger = button(findLabel, {icon: 'search', iconOnly: true, cls: 'lh-find-trigger', title: `${findLabel} (⌘F / Ctrl+F)`,
    attrs: {'aria-controls': bar.id, 'aria-expanded': 'false', 'aria-keyshortcuts': 'Meta+F Control+F'}, onClick: () => open(trigger)});
  trigger.hidden = true;
  const topLayer = typeof bar.showPopover === 'function';
  if (topLayer) bar.setAttribute('popover', 'manual');
  const boundsObserver = typeof win.ResizeObserver === 'function' ? new win.ResizeObserver(positionBar) : null;
  const observer = new win.MutationObserver(() => {
    if (!input.value.trim() || frame) return;
    frame = win.requestAnimationFrame(() => { frame = 0; refresh(false); });
  });
  const fallback = registry ? null : h('div', {class: 'lh-lesson-find-fallback', hidden: true, attrs: {'aria-hidden': 'true'}});
  if (fallback) panel.appendChild(fallback);

  function positionBar() {
    const bounds = workspace.getBoundingClientRect();
    const viewport = doc.documentElement.clientWidth;
    const left = Math.max(0, bounds.left);
    const right = Math.min(viewport, bounds.right);
    const inset = right - left <= 620 ? 10 : 20;
    const toolbarVisible = toolbar?.getClientRects().length;
    const anchor = toolbarVisible ? toolbar : overlayAnchor?.();
    // The focused Tutor header can sit directly above the first message. Overlay
    // the header in that layout so the bar does not cover the top of its scrollport.
    const top = toolbarVisible ? anchor.getBoundingClientRect().bottom + 8
      : anchor ? anchor.getBoundingClientRect().top + 4 : bounds.top + 8;
    bar.style.setProperty('--lh-find-top', `${Math.max(0, top)}px`);
    bar.style.setProperty('--lh-find-right', `${viewport - right + inset}px`);
    bar.style.setProperty('--lh-find-width', `${Math.max(0, right - left - 2 * inset)}px`);
  }

  function paintFallback() {
    const active = matches[current]?.range;
    fallback.hidden = !active;
    if (!active) { fallback.replaceChildren(); return; }
    const bounds = panel.getBoundingClientRect();
    // Older webviews still show the current position while the field retains focus.
    const clip = scope === 'conversation' ? pane.getBoundingClientRect() : null;
    const rectangles = Array.from(active.getClientRects(), rect => {
      if (!clip) return rect;
      const left = Math.max(rect.left, clip.left), top = Math.max(rect.top, clip.top);
      return {left, top, width: Math.min(rect.right, clip.right) - left, height: Math.min(rect.bottom, clip.bottom) - top};
    }).filter(rect => rect.width > 0 && rect.height > 0);
    while (fallback.children.length > rectangles.length) fallback.lastElementChild.remove();
    rectangles.forEach((rect, index) => {
      let piece = fallback.children[index];
      if (!piece) { piece = h('span'); fallback.append(piece); }
      Object.assign(piece.style, {
        left: `${rect.left - bounds.left}px`, top: `${rect.top - bounds.top}px`,
        width: `${rect.width}px`, height: `${rect.height}px`,
      });
    });
  }

  function paint(scroll = false) {
    const active = matches[current]?.range;
    const message = active ? `${current + 1} of ${matches.length}`
      : input.value.trim() ? (coverageText ? 'No matches so far' : 'No matches') : '';
    if (status.textContent !== message) status.textContent = message;
    previous.disabled = next.disabled = !active;
    if (registry) {
      if (!active) {
        registry.delete(MATCHES);
        registry.delete(CURRENT);
      } else {
        const others = new win.Highlight();
        for (const {range} of matches) if (range !== active) others.add(range);
        registry.set(MATCHES, others);
        registry.set(CURRENT, new win.Highlight(active));
      }
    }
    if (active && scroll) { onReveal?.(); reveal(active, bar); }
    if (fallback) paintFallback();
  }

  function refresh(fromInput) {
    if (bar.hidden || !pane) return;
    const query = input.value.trim();
    const active = bookmark;
    matches = query ? Array.from(roots(pane)).flatMap(root => {
      const key = keyFor(root);
      return findRanges(root, query, scope === 'conversation').map((hit, occurrence) => ({...hit, key, occurrence}));
    }) : [];
    let same = -1;
    if (!fromInput && active) {
      same = matches.findIndex(match => (
        match.range.startContainer === active.range.startContainer && match.range.startOffset === active.range.startOffset
      ) || (active.key !== null && match.key === active.key && match.offset === active.offset));
      if (same < 0 && active.key !== null) {
        same = matches.findIndex(match => match.key === active.key && match.occurrence === active.occurrence);
      }
    }
    current = same >= 0 ? same : Math.min(fromInput ? 0 : Math.max(current, 0), matches.length - 1);
    if (fromInput || same >= 0 || !bookmark) bookmark = matches[current] || null;
    const scroll = current >= 0 && revealFirst;
    if (scroll) revealFirst = false;
    paint(scroll);
  }

  function queryChanged() {
    revealFirst = true;
    onQuery?.(input.value.trim());
    refresh(true);
  }

  function setCoverage(message = '', canRetry = false) {
    coverageText = message;
    coverageRow.hidden = !message;
    if (coverage.textContent !== message) coverage.textContent = message;
    retry.hidden = !canRetry;
    paint();
  }

  function move(step) {
    if (!matches.length) return;
    current = (current + step + matches.length) % matches.length;
    bookmark = matches[current];
    paint(true);
  }

  function open(origin = doc.activeElement) {
    if (!pane || !panel.getClientRects().length) return;
    if (bar.hidden) {
      activeByDocument.get(doc)?.();
      activeByDocument.set(doc, close);
      opener = app.contains(origin) ? origin : panel;
      bar.hidden = false;
      positionBar();
      if (topLayer) bar.showPopover();
      trigger.setAttribute('aria-expanded', 'true');
      boundsObserver?.observe(workspace);
      if (toolbar) boundsObserver?.observe(toolbar);
      if (overlayAnchor) boundsObserver?.observe(overlayAnchor());
      doc.addEventListener('scroll', positionBar, {capture: true, passive: true});
      win.addEventListener('resize', positionBar);
      observer.observe(pane, {subtree: true, childList: true, characterData: true, attributes: true,
        attributeFilter: ['hidden', 'open', 'aria-hidden', 'inert']});
      if (fallback) {
        doc.addEventListener('scroll', paintFallback, {capture: true, passive: true});
        win.addEventListener('resize', paintFallback);
      }
      paint();
    }
    input.focus({preventScroll: true});
    input.select();
  }

  function close(restoreFocus = false) {
    if (bar.hidden) return;
    if (activeByDocument.get(doc) === close) activeByDocument.delete(doc);
    observer.disconnect();
    win.cancelAnimationFrame(frame);
    frame = 0;
    boundsObserver?.disconnect();
    doc.removeEventListener('scroll', positionBar, true);
    win.removeEventListener('resize', positionBar);
    if (fallback) {
      doc.removeEventListener('scroll', paintFallback, true);
      win.removeEventListener('resize', paintFallback);
    }
    if (topLayer) bar.hidePopover();
    bar.hidden = true;
    trigger.setAttribute('aria-expanded', 'false');
    input.value = '';
    matches = [];
    current = -1;
    bookmark = null;
    revealFirst = false;
    setCoverage();
    onClose?.();
    if (restoreFocus) {
      const target = opener?.getClientRects().length && !opener.closest('[inert]') ? opener : panel;
      target.focus({preventScroll: true});
      if (doc.activeElement !== target) panel.focus({preventScroll: true});
    }
    opener = null;
  }

  function setPane(nextPane) {
    if (nextPane === pane) return;
    close();
    pane = nextPane;
    trigger.hidden = !pane;
  }

  function recordInteraction(event) {
    lastInteractionInApp = app.contains(event.target);
  }

  function onKey(event) {
    if (!pane || event.defaultPrevented || event.isComposing) return;
    const find = (event.metaKey || event.ctrlKey) && !event.altKey && !event.shiftKey && event.key.toLowerCase() === 'f';
    const escape = event.key === 'Escape' && !bar.hidden;
    if ((!find && !escape) || !panel.getClientRects().length) return;
    const target = event.target;
    const onPage = target === doc.body || target === doc.documentElement;
    if (!app.contains(target) && !(onPage && lastInteractionInApp)) return;
    if (target.closest?.('dialog, [role="dialog"], [aria-modal="true"]') || doc.querySelector('dialog[open]') ||
        panel.closest('.lh-shell')?.dataset.navOpen === 'true') return;
    event.preventDefault();
    event.stopPropagation();
    if (find) open();
    else close(true);
  }

  doc.addEventListener('keydown', onKey, true);
  doc.addEventListener('pointerdown', recordInteraction, true);
  doc.addEventListener('focusin', recordInteraction, true);
  return {bar, trigger, setPane, setCoverage, close, dispose() {
    close();
    doc.removeEventListener('keydown', onKey, true);
    doc.removeEventListener('pointerdown', recordInteraction, true);
    doc.removeEventListener('focusin', recordInteraction, true);
  }};
}
