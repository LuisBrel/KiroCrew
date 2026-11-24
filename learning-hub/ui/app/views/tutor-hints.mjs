import {h} from '../dom.mjs';

export function tutorHint(control, description = control.title) {
  if (!description) return;
  control.removeAttribute('title');
  control.dataset.tutorHint = description;
  control.setAttribute('aria-description', description);
}

/** Keep one hint inside the desktop viewport for both pointer and keyboard users. */
export function mountTutorHints(root, win) {
  const bubble = h('span', {class: 'lh-tutor-tooltip', hidden: true, attrs: {'aria-hidden': 'true'}});
  root.append(bubble);
  let timer = 0;
  let active = null;
  const find = event => event.target.closest?.('[data-tutor-hint]');
  function hide() {
    win.clearTimeout(timer);
    active = null;
    bubble.hidden = true;
  }
  function schedule(event) {
    const control = find(event);
    if (!control || control === active || event.pointerType === 'touch') return;
    hide();
    active = control;
    timer = win.setTimeout(() => {
      if (!control.isConnected || control.getAttribute('aria-expanded') === 'true') return;
      bubble.textContent = control.dataset.tutorHint;
      bubble.hidden = false;
      const anchor = control.getBoundingClientRect(), hint = bubble.getBoundingClientRect();
      const left = Math.max(8, Math.min(anchor.left, win.innerWidth - hint.width - 8));
      const top = anchor.bottom + hint.height + 7 <= win.innerHeight ? anchor.bottom + 5 : anchor.top - hint.height - 5;
      bubble.style.left = left + 'px';
      bubble.style.top = Math.max(8, top) + 'px';
    }, 380);
  }
  function leave(event) {
    if (active && find(event) === active && !active.contains(event.relatedTarget)) hide();
  }
  function key(event) { if (event.key === 'Escape') hide(); }
  const listeners = [['pointerover', schedule], ['pointerout', leave], ['focusin', schedule],
    ['focusout', leave], ['pointerdown', hide], ['keydown', key], ['scroll', hide]];
  for (const [event, handler] of listeners) root.addEventListener(event, handler, true);
  win.addEventListener('resize', hide);
  return () => {
    hide();
    bubble.remove();
    win.removeEventListener('resize', hide);
    for (const [event, handler] of listeners) root.removeEventListener(event, handler, true);
  };
}
