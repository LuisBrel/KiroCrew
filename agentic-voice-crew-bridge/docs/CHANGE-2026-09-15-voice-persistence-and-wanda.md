# Change 2026-09-15 - Live session persistence, wake lock, and the Wanda name

## What changed

1. **The live voice call now OUTLIVES the control that started it.** Closing the
   popup, clicking elsewhere in the chat, switching chats, or backgrounding the
   device no longer stops a call. Stop happens only on: the Stop button, the
   idle limit, the hard session limit, or a real connection failure. The
   session machinery moved to module scope (one instance per loaded bundle,
   `useSyncExternalStore` for the live state), so the WebSocket, microphone,
   audio pipeline and timers keep running while no control is mounted; a
   re-opened control re-attaches and shows the live state (state + elapsed
   timer + pending tool card). The Stop button targets the chat the call was
   started in, from whichever chat shows the panel.
2. **Screen wake lock while she is on** (`navigator.wakeLock.request('screen')`,
   acquired on start and re-acquired on foreground) so the phone does not
   auto-lock mid-call. A manual lock still suspends the tab - an iOS platform
   limit for web pages - and the runtime idle limit (45 s default) plus the
   signed hard deadline remain the backstops for a suspended tab.
3. **Returning to the foreground** re-acquires the wake lock and, if the socket
   died while the device was away, reports "Voice connection ended while this
   device was away." instead of pretending the call is live.
4. **The assistant is named Wanda** on every KiroCrew surface: the composer chip
   and app page labels (`app.json`), the page header, and the panel copy
   (playback speed, safety bounds). The SPOKEN identity is the xAI profile's
   `instructions` field and therefore changes with the pending requalification
   canary (fold: name + tools + voice in one canary).
5. **iPhone microphone prompt guidance** added to the Safety tab: set
   Settings -> Safari -> Microphone to Allow once (or aA -> Website Settings ->
   Microphone), and add KiroCrew to the Home Screen to keep the grant.

## Verification

- UI suite 23/23 (new: unmount + reattach keeps the call and never posts a
  stop; chat switch keeps the call, holds the wake lock, and Stop from the
  other chat targets the owner session; iPhone background/pagehide keep the
  socket open).
- Backend 47/47 (contract tests updated: live session outlives the control;
  Wanda labels).
- Installed copy mirrored byte-identical; served bundles match disk.
