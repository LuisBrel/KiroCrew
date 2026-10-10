# Verification boundary

The dated [`LIVE_ACCEPTANCE-2026-09-14.md`](LIVE_ACCEPTANCE-2026-09-14.md)
receipt is historical evidence for installed v0.3.5 only. The current v0.3.7
installation and its exact remaining gates are recorded separately in
[`INSTALLED_READBACK-2026-09-14-v0.3.7.md`](INSTALLED_READBACK-2026-09-14-v0.3.7.md).
The package source identity remains bound by
[`CANDIDATE_SOURCE_READBACK.md`](CANDIDATE_SOURCE_READBACK.md).

This package has two different kinds of evidence:

1. **Static/package evidence** proves that the isolated App Kit package is
   internally coherent. It does not start a service, use a credential, install
   the app, or contact KiroCrew or Agentic Voice.
2. **Live acceptance evidence** requires a selected target Gateway, supported
   host readback, explicit authorization for installation/runtime actions, and
   receipt-backed canaries. Static files, catalog entries, preview data, and a
   green build do not substitute for that evidence.

## Bounded local check

Run from this package root:

```sh
python3 scripts/verify_bridge_contract.py
```

The verifier is read-only and offline. It checks JSON/package references,
required resources, App SDK markers, proxy-auth/redaction markers, Python
syntax in memory, and the presence of this boundary document. It never imports
the backend or invokes a service. `--json` emits the same result as a
machine-readable object without environment values or credential material.

The existing contract tests can be run separately with bytecode disabled:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

The static lifecycle regressions assert the intended source boundaries: explicit
stop failures remain visible, and the backend does not forget an active record
merely because its advisory lease time elapsed. The mounted React tests exercise
host API replacement, active-chat transition without a stop, unmount and
reattach keeping the call alive, and a delayed microphone start that crosses the
hard deadline. The 2026-09-15 additions
add the compact usage-counter render and the secure-context microphone refusal
to that mounted set. These tests still do not
replace installed-host or physical microphone/audio acceptance.

Those tests exercise local pure functions and temporary app-ledger files; they
are still not Gateway, App Kit installation, Agentic Voice, provider, billing,
or phone acceptance.

## Acceptance matrix

| Surface | Static evidence in this package | Live evidence still required | Current state |
| --- | --- | --- | --- |
| Manifest/package | v0.3.7 manifest, referenced files, built `ui/dist/index.mjs`, candidate digest | Installed manifest and target Gateway app readback tied to the candidate digest | **ACCEPTED**: installed v0.3.7 matches the reviewed package except host-owned `installed.json` and ignored source `ui/node_modules` |
| UI/App SDK | `SessionControl.tsx` uses the host SDK; both ESM bundles are present | Physical iPhone rendering, 24 kHz composed-audio playback, and controls | **UNACCEPTED**: mounted UI tests only |
| Backend/proxy | Signature verifier, exact Tailnet boundary, and recursive redaction are present; local tests cover rejection | Fresh valid, stale, and invalid signature canaries | **PARTIAL**: Gateway-proxied runtime health passed against installed v0.3.7 |
| KiroCrew loops | Composer control uses KiroCrew `/api/autonudge` with idle, cycle, and runtime caps | Add, modify, start, stop, persist, fire, and clear one exact chat loop | **BLOCKED**: no installed-host loop canary |
| Models/providers | OpenRouter Grok uses a bounded committed-turn adapter with owner-private profile storage; GPT Audio remains catalog-only | Direct xAI key, qualification, paid canary, and live OpenRouter 24 kHz phone audio | **UNACCEPTED**: no provider call was made |
| Agentic Voice control | Authenticated control-plane paths and redaction behavior are represented | Direct xAI provider acceptance | **PARTIAL**: deployed source revision and local routes passed; xAI credential is configured but rejected by provider preflight and has no qualification receipt |
| Phone output | Output target is a package policy option | Physical iPhone microphone/speaker confirmation | **PARTIAL**: Tailnet TLS/WebSocket speech round-trip passed on the Mac path |
| Caps/cost | App-action gate, unavailable-state behavior, and the rolling app-ledger usage totals (today / 7-day / 30-day) are static/tested | Authoritative usage source, cap refusal at each authority, and exact units/freshness | **BLOCKED**: no authoritative usage receipt |

Report live values as `requested`, `advertised`, `selected`, `effective`, and
`completed` separately. If a value is unavailable or rejected, retain that
state; never substitute a similarly named model or estimate provider tokens,
currency, or audio minutes.

## Exact gates for this change

Installation, App Kit enablement, Gateway-proxied backend health, one-time
voice admission, local generated audio, and the exact Tailnet CORS preflight
are now accepted on the Mac path. Physical iPhone microphone/speaker playback,
the interactive Allow-once card, direct xAI, and authoritative cloud usage
remain live gates. The 2026-09-15 change (rolling usage counter, secure-context
preflight, explicit microphone diagnostics) is verified at file level: 44
backend + 17 UI tests green, the reviewed bundle reproducible with the
documented build flags, and the live gateway serving exactly the reviewed bytes
(SHA-256 prefix `6944bcfd...`). A same-day follow-up adds the live session
duration readback (`active · mm:ss`) and removes open policy reservation holds
from the display totals (cap enforcement unchanged): 45 backend + 18 UI tests
green, bundle SHA-256 prefix `698e7cfc...`; the full records are
[`CHANGE-2026-09-15-usage-counter-mic-diagnostics.md`](CHANGE-2026-09-15-usage-counter-mic-diagnostics.md)
and
[`CHANGE-2026-09-15-live-session-timer.md`](CHANGE-2026-09-15-live-session-timer.md).
Those counts and hashes are historical. On 2026-10-02 (source v0.3.8) the
backend suite is 70 tests on Windows with Python 3.13 (it now imports there);
the UI suite and the bundle were not rebuilt on that host, see
[`CHANGE-2026-10-02-review-fixes.md`](CHANGE-2026-10-02-review-fixes.md).

## Safe repository and update boundary

The app source belongs to the isolated package under the `nibelung-vault/kirocrew_apps`
repository (repository ID `1360666383`), whose canonical checkout is the
owner's local `kirocrew_apps` clone. This worktree is a review surface for
the `agentic-voice-crew-bridge` package only. Do not update the canonical
checkout in place from this verifier, and do not copy this package into a
different repository as a backup.

KiroCrew core is a separate repository (`nibelung-vault/KiroCrew`, repository ID
`1350082325`, canonical checkout `~/kirocrew-build`). Agentic
Voice is also a separate canonical application checkout (the owner's local
`Agentic-Voice` clone). Neither is an implementation target
for this package change. Core, native app, signing, deployment, provider
configuration, and phone work require their own repository/worktree rules and
acceptance evidence.

For a future update, first verify the exact repository, branch, remotes, clean
ownership, and expected base/head. Review the change in an owned branch or
worktree, run this static verifier, then integrate only the reviewed package
paths into the canonical `kirocrew_apps` checkout. Any fetch/rebase/push,
installation, enablement, service start, provider setup, or native-app build
is a separate authorized action; it is never implied by a green static check.
The verifier itself performs none of those actions.
