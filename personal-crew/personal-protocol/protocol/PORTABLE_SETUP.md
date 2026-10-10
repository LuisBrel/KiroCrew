# Protocol on another Mac

Short version: copy the repository, discover the local paths, install a trusted
Buzz build, connect an approved persistent provider, enroll credentials in that
Mac's Keychain, then run the gates. Never copy secrets or VM state blindly.

## Setup order

```sh
cd /path/to/agents
export PROTOCOL_REPO="$(git rev-parse --show-toplevel)"
export BUZZ_APP="${BUZZ_APP:-/Applications/Buzz.app}"
export BUZZ_APP_SUPPORT="${BUZZ_APP_SUPPORT:-$HOME/Library/Application Support/xyz.block.buzz.app}"
export LIMA_HOME="${LIMA_HOME:-$HOME/.lima}"
```

Then:

1. Install or build a signed and notarized Buzz artifact. Verify it with
   `codesign --verify --deep --strict` and `spctl --assess`.
2. Render the local Safe ACP v2 profile with checkout-local paths, then inspect
   it before registering it in Buzz:

   ```sh
   python3 -B personal-protocol/protocol/runtime/protocol_render_harness.py \
     --template personal-protocol/protocol/runtime/protocol_safe_harness_v2.json \
     "$BUZZ_APP_SUPPORT/custom_harnesses/protocol-safe-acp-v2.json"
   ```
3. Choose an approved persistent provider and relay. The synthetic
   `protocol-qemu` provider is only a test fixture.
4. Let the provider create its worker and durable assignment. Verify restart,
   recovery, relay delivery, and the assignment receipt.
5. Unlock this Mac's login Keychain and let Buzz enroll the provider item.
   Verify encrypted custody, rotation, revocation, recovery, and cleanup.
6. Run the isolation, provider, credential, dispatch, and activation preflights.
   Start Protocol agents only when every required gate returns `0`.

## Portability rules

- Do not hard-code `/Users/luisbrel`, `/Applications/Buzz.app`, or another
  computer's home directory in new configuration.
- Resolve the repository from `PROTOCOL_REPO` or the launcher location.
- Resolve Buzz data from `BUZZ_APP_SUPPORT`, defaulting to the current user's
  macOS Application Support directory.
- Resolve Lima from `LIMA_HOME`, defaulting to the current user's `.lima`.
- Discover provider binaries from an explicit configured directory or `PATH`;
  never assume `/Users/luisbrel/.local/bin`.
- Keep credentials in the local Keychain/provider vault. Do not commit or copy
  private keys, tokens, Keychain exports, or VM disks.
- The tracked `personal -> personal-protocol` alias exists only for backward
  compatibility. New code and documentation must use
  `personal-protocol/protocol`.

## Current status

The repository policies and disposable QEMU route are portable in design, but
native Buzz activation is still fail-closed. The missing evidence is not fixed
by copying this folder: each Mac needs its own locally verified trusted Buzz
artifact, provider assignment, Keychain custody receipt, and provider-issued
isolation receipt. A runtime showing `Ready` only proves local registration.

The Protocol launchers and QEMU/provider helpers now use checkout/user
discovery. The repository Buzz harness JSON is a machine-local registration
template; the rendered copy must be regenerated on each computer, and other
repository stacks still require local
dependencies and permissions. Do not start Protocol on a new computer until
the local template is rendered, the trusted Buzz/provider setup is verified,
and the portability/native gates are clean.

Canonical handoff: `CURRENT_STATUS.md`. Machine-readable gates: `manifest.yaml`.
