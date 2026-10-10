/** Host-mode SDK stand-in WITH useAppEvents, for the R15 G7 push tests (tests/ui/test_chat_push.py).
 * Everything else is fixture-api.mjs; push.html maps '@kirocrew/app-sdk' here. Tests call
 * push.emit(type, data) to play the host delivering an event to the app's subscription. */
export * from './fixture-api.mjs';

const subs = new Map();
export function useAppEvents(type, handler) { subs.set(type, handler); }
export const push = {
  emit(type, data) { const handler = subs.get(type); if (handler) handler(data); return !!handler; },
  types: () => Array.from(subs.keys()).sort(),
};
