/** KiroCrew adapter for Learning Hub. React and the app SDK come from the host import
 * map; everything else is the framework-free app in ./app (no build step anywhere).
 * One mount per component lifetime: a new hook identity must not erase in-memory
 * drafts, so the transport reads the latest useAppApi() through a ref. */
import React, {useEffect, useRef} from 'react';
import * as sdk from '@kirocrew/app-sdk';
import {mountLearningHub} from './app/main.mjs';

/* The SDK delivers activity for this app's own slots. Pass the slot id and event type
 * to the tutor session so it can update its status and refresh the transcript sooner.
 * Hosts without useAppEvents continue to use polling. */
const SLOT_ACTIVITY_EVENT = 'learning-hub:slot-activity';
const PUSH_EVENTS = ['chat_chunk', 'chat_thinking', 'chat_done'];
const useAppEvents = typeof sdk.useAppEvents === 'function' ? sdk.useAppEvents : null;
const SLOT_ID = /^[A-Za-z0-9][A-Za-z0-9._:~@-]{0,199}$/;

function forwardSlotActivity(type, data) {
  const slot = data && typeof data === 'object' ? (data.slot ?? data.slot_key) : null;
  if (typeof slot !== 'string' || !SLOT_ID.test(slot) || typeof window === 'undefined') return;
  window.dispatchEvent(new CustomEvent(SLOT_ACTIVITY_EVENT, {detail: {slot, type}}));
}

export default function LearningHub() {
  const node = useRef(null);
  const api = sdk.useAppApi();
  const theme = sdk.useTheme();
  if (useAppEvents) for (const type of PUSH_EVENTS) useAppEvents(type, data => forwardSlotActivity(type, data));
  const apiRef = useRef(api);
  apiRef.current = api;
  useEffect(() => {
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = new URL('./app/lh.css', import.meta.url).href;
    link.dataset.lhStyles = 'learning-hub';
    document.head.appendChild(link);
    // Method-card styles (G2), shipped with the app; linked right after lh.css.
    const cards = document.createElement('link');
    cards.rel = 'stylesheet';
    cards.href = new URL('./app/method-cards.css', import.meta.url).href;
    cards.dataset.lhStyles = 'learning-hub-method-cards';
    link.after(cards);
    const handle = mountLearningHub(node.current, {
      api: {
        get: (path, init) => apiRef.current.get(path, {...init, redirect: 'error'}),
        post: (path, body) => apiRef.current.post(path, body, {redirect: 'error'}),
      },
      host: true,
    });
    return () => { handle.dispose(); link.remove(); cards.remove(); };
  }, []);
  useEffect(() => {
    if (node.current) node.current.dataset.hostTheme = theme?.mode || '';
  }, [theme?.mode]);
  return React.createElement('div', {ref: node, className: 'lh-app'});
}
