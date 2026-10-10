# Change 2026-09-15 - Voice panel live controls + registered app page

## What changed

1. **The app now has a page in KiroCrew.** `app.json` gains

   ```json
   "ui": {
     "entry": "dist/index.mjs",
     "pages": [{ "route": "/apps/agentic-voice-crew-bridge", "label": "Agentic Voice",
                 "icon": "Zap", "entryPoint": "dist/index.mjs" }]
   }
   ```

   - Root cause fixed: frontend entry paths resolve against the app's `ui/`
     directory (one static route `/apps/<name>/ui/<entry>` serves every entry an
     app declares), so the previous `ui/dist/index.mjs` resolved to
     `ui/ui/dist/index.mjs`; and with no `ui.pages` entry the product had no
     page/sidebar surface to mount at all. The page bundle (`App.tsx` ->
     `dist/index.mjs`) already existed - it was unreachable.
   - `permissions.api` gains `/api/status` (the page reads it; the matcher is
     exact-path or boundary-prefix, and `/api/status` is deliberately not an
     implicit app-token grant).

2. **Composer Settings tab: live voice & tools controls.** The read-only
   pointer blocks ("Voice (man / woman / options)", "Tools switch") are replaced
   by an editor bound to the xAI speech profile:
   - voice select from the profile's own `voiceChoices` (eve, ara, rex, sal, leo)
   - "Offer tools (one-shot approval)" toggle (`allowToolProposals`)
   - `Save voice settings` -> `PUT /api/voice/providers/xai` through the
     existing write-only bridge route. No credential is re-sent; a key-less save
     preserves the stored credential by design.
   - live route qualification readout from `/api/voice/runtime-health`
   - `Open full settings` navigates to the app page

3. **The "Language" block is removed.** The voice follows the spoken language;
   pinning one is a profile-instructions edit, not a panel setting.

## Requalification boundary (stated in the UI)

The xAI qualification receipt binds the exact `{model, voice, instructions,
allowToolProposals}` tuple. Changing voice or tools invalidates it, and the
route fails closed until one bounded metered canary runs in Agentic Voice ->
Speech Providers -> xAI. The panel states this on save and never claims the new
voice is live before the canary.

## Verification

- UI suite: 21/21. New test: profile load, Language absence, select + toggle,
  save body `{voice, allowToolProposals, expectedRevision, model}` with `apiKey`
  absent, requalification message, navigation to the page.
- Backend suite: 47/47. Contract tests updated: page registration, `ui`-relative
  entry path, `/api/status` grant, credential-free settings editor.
- Bundle rebuilt (`dist/session-control.mjs`); installed copy mirrored
  byte-identical.
