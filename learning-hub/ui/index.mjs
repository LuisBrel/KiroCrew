/** KiroCrew adapter for Learning Hub. React and the app SDK come from the host import
 * map; everything else is the framework-free app in ./app (no build step anywhere).
 * One mount per component lifetime: a new hook identity must not erase in-memory
 * drafts, so the transport reads the latest useAppApi() through a ref. */
import React, {useEffect, useRef} from 'react';
import * as sdk from '@kirocrew/app-sdk';
import {mountLearningHub} from './app/main.mjs';

/* Host push (R15 G7). The SDK's useAppEvents delivers chat_chunk / chat_done for this app's own slots.
 * Only the slot id is passed on, as a window event (the same name as SLOT_ACTIVITY_EVENT in
 * ./app/chat.mjs); the tutor session that owns that slot then reads it sooner. No reply text and no
 * credential is forwarded. A host SDK without useAppEvents leaves the 1.5 s polling exactly as it was. */
const SLOT_ACTIVITY_EVENT = 'learning-hub:slot-activity';
const PUSH_EVENTS = ['chat_chunk', 'chat_done'];
const useAppEvents = typeof sdk.useAppEvents === 'function' ? sdk.useAppEvents : null;
const SLOT_ID = /^[A-Za-z0-9][A-Za-z0-9._:~@-]{0,199}$/;

function forwardSlotActivity(data) {
  const slot = data && typeof data === 'object' ? (data.slot ?? data.slot_key) : null;
  if (typeof slot !== 'string' || !SLOT_ID.test(slot) || typeof window === 'undefined') return;
  window.dispatchEvent(new CustomEvent(SLOT_ACTIVITY_EVENT, {detail: {slot}}));
}

export default function LearningHub() {
  const node = useRef(null);
  const api = sdk.useAppApi();
  const theme = sdk.useTheme();
  if (useAppEvents) for (const type of PUSH_EVENTS) useAppEvents(type, forwardSlotActivity);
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
        get: path => apiRef.current.get(path, {redirect: 'error'}),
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
