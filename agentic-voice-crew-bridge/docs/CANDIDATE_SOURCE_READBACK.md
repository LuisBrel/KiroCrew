# Candidate source readback contract — v0.3.7

This is an unaccepted candidate. It is not installed, enabled, provider-tested,
or phone-accepted merely because its package builds or the static verifier
passes.

Before any install review, run:

```sh
python3 scripts/verify_bridge_contract.py --root . --json
```

Record `candidate_source_readback.version`, `sha256`, and `files` with the
target Gateway/app readback. The digest deliberately covers the manifest,
backend, TypeScript source, and shipped UI bundles so an installed result can
be tied to this exact candidate rather than a similarly named historical app.

Version 0.3.7 fixes the runtime-status projection used by the voice-agent cards.
It passes the selected agent's actual health record to the renderer, preserves
Agentic Voice's bounded `detail`, `qualificationReason`, and source revision,
and renders `qualification_pending` as an actionable qualification requirement
instead of the generic unavailable state. It does not bypass provider
qualification or substitute another route.

Do not overwrite the historical installed receipt with candidate claims. A new
live-acceptance receipt needs the installed app version, this source digest,
the target identity, and separately observed local/cloud/phone results.

For a phone/Tailnet acceptance, the owner must first configure the exact
lowercase MagicDNS hostname in `integration.trustedTailnetHost`. It defaults to
empty and is not inherited from a process environment. The installed backend
and browser must both read back that exact value before any remote socket is
accepted.
