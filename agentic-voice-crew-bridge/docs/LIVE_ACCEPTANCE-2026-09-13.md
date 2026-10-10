# Live acceptance receipt — 2026-09-13

Target: KiroCrew on `localhost:5476`, reached through a fresh five-minute
signed dashboard link. No bearer, cookie, provider key, or signed URL was
printed or retained in this document.

## Accepted

- Source merged to `nibelung-vault/kirocrew_apps` main through the v0.3.0 loop
  control commit `ae7c781867cb144d24f2d63ff631697dd68e3061`.
- Installed package: `agentic-voice-crew-bridge` v0.3.0, enabled and trusted by
  exact app name. Global third-party app execution remains disabled.
- KiroCrew health returned HTTP 200 after restart.
- `/api/apps` advertised the enabled app and one `Voice` session control.
- Gateway-proxied app health returned HTTP 200 with `mode=receipt-only`.
- The live composer displayed the `Voice` button. Its Voice, Loops, and Safety
  tabs opened, and the in-control browser check reached `localhost:5476`.
- The app voice catalog returned all five policy profiles. This proves catalog
  advertisement only, not provider acceptance.
- One existing chat with no prior loop received a bounded canary loop with a
  300-second idle interval, one-cycle cap, and 300-second wall-clock cap. It
  read back active, was deleted immediately, read back null, and never fired a
  model turn.
- With the Agentic Voice runtime unavailable, direct xAI start returned HTTP
  503, left session-control state at `none`, and leaked no app reservation.

## Still blocked

- No service was listening on Agentic Voice runtime port 8888 or authenticated
  control-plane port 8890. The installed native app was running, but reported
  its agent Gateway and voice model unavailable.
- Therefore no requested/selected/effective/completed xAI Grok voice exchange,
  microphone duplex, exact tool-approval relay, authoritative provider usage,
  or audible output was accepted.
- Agentic Voice source activation could not proceed from a compliant owned
  session. Its 40 GiB workspace ceiling is exceeded, while the supported
  closed-session retirement command itself requires an active session owner.
  No active checkout, registry binding, or closed copy was altered to bypass
  that safety guard.

## Interpretation

The KiroCrew app package, backend proxy, composer control, and bounded native
loop integration are installed and live. Voice transport remains fail-closed,
not end-to-end accepted, until Agentic Voice can start ports 8888/8890 from a
valid project-owned session and pass exact backend, completion, approval,
usage, and physical-device canaries.

## v0.3.0 loop-control acceptance

- Installed package v0.3.0 replaced the app's `Goal` tab with `Loops`; the
  control remains in KiroCrew's host-owned session-control row beside the
  composer because App Kit does not expose an input-toolbar insertion point.
- The live control exposed `Add & start`, `Save changes`, `Stop`, `Start`, and
  `Clear`. One exact-chat canary passed all five transitions and was cleared
  at cycle 0, before any agent turn fired.
- The built UI matched the installed UI byte-for-byte. The package test suite
  passed 20 tests, the static verifier passed 31 checks, and `npm audit`
  reported zero vulnerabilities.
- Runtime diagnosis found the installed Agentic Voice app still launching the
  retired `/Users/luisbrel/Desktop/agents/agentic_voice` script. Those stale
  launcher processes were stopped. The bridge does not import that checkout,
  and its selected runtime remains truthfully unavailable until the canonical
  Agentic Voice app/service can be rebuilt and deployed from an owned session.

## Tailnet and physical-device acceptance

- Tailscale Serve remained tailnet-only and continued proxying HTTPS 443 to
  KiroCrew on loopback port 5476. Local and Tailnet health both returned HTTP
  200 after the access-policy changes.
- The tailnet policy was narrowed to a four-device full mesh containing the
  owner-verified Mac Studio, MacBook, current iPhone, and iPad nodes. The
  legacy iPhone and unrelated Raspberry Pi node remained outside the grant;
  policy tests pinned both the trusted paths and those exclusions.
- The saved policy was reloaded from the Tailscale control plane and matched
  the validated draft. No device address, login, session link, or credential
  is retained in this repository receipt.
- The owner physically confirmed that the current iPhone can reach KiroCrew
  and control the Mac Studio through the Screens app. The Mac Studio Screen
  Sharing listener answered on TCP 5900 over its Tailnet address.
- The iPad answered a Tailnet peer probe and is admitted by the same policy.
  Opening KiroCrew and Screens on that physical iPad remains a separate manual
  acceptance step.
- Personal devices are selected by their registered Tailscale node addresses.
  Those addresses remain stable while the nodes stay registered, but removing,
  resetting, or reinstalling a node requires updating and revalidating the
  policy before remote access is expected to work again.
