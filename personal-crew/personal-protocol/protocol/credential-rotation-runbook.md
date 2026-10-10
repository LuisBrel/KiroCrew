# Protocol credential rotation and recovery

This is a review checklist, not an automatic rotation script. It never asks
for, stores, prints, or copies private keys.

## Preconditions

- Keep all ten dedicated Protocol agents stopped.
- Confirm `start_on_app_launch` is off and no runtime PID exists.
- Export only public readback: agent IDs, public keys, channel IDs, and config
  digest. Do not export `private_key_nsec`, `identity.key`, or auth-tag values.
- Confirm the current Buzz provider version and the managed-store file mode.

## Rotation sequence

1. Use Buzz's owner-controlled identity rotation/recovery flow. Do not edit
   `managed-agents.json` or `identity.key` directly.
2. Confirm the new public identity and owner attestation in Buzz readback.
3. Confirm the old public identity is rejected by the provider, or record the
   provider's explicit revocation result.
4. Recompute and review the Protocol agent/config binding digest using public
   metadata only.
5. Run the offline verifier tests for new-owner acceptance, old-owner
   rejection, wrong-agent rejection, wrong-channel rejection, replay, and
   expired/future events.
6. Run the no-output environment preflight with provider-injected values. It
   must reject wrong relay scope, malformed identity, MCP overrides, and
   missing attestation without logging values.
7. Re-read Buzz: all Protocol agents remain stopped, owner-only, and have no
   Protocol-specific tools. Do not start a canary until MCP isolation and the
   verified event callback are separately proven.

## Recovery if rotation fails

- Stop and leave every Protocol agent stopped.
- Do not restore old private material from a repository, shell history, log,
  backup, or retention database.
- Preserve only the non-secret failure code and public readback.
- Escalate to Buzz provider recovery or create a new provider-managed identity.
- Re-run the complete readback and negative tests before any assignment.

Current status: the redaction-safe synthetic provider lifecycle proof is
complete at
`/Users/luisbrel/Desktop/agents/personal/protocol/provider-credential-lifecycle-receipt.v1.json`.
It proves temporary Keychain custody, encrypted recovery sealing, rotation,
revocation, recovery, and cleanup without retaining values. It does not prove
Buzz-managed provider custody: Buzz provider protocol v1 exposes only
`info`/`deploy`, with no managed rotate/revoke/recover/undeploy acknowledgement.
Therefore the managed credential gate remains blocked and no real Protocol
credential rotation has been attempted.
