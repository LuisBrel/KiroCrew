# Protocol transport retirement — 2026-09-25

This source decision supersedes the no-tools launcher guidance in the older
CURRENT_STATUS.md and historical setup/readback receipts. Those records retain
their original dates; they are not current launch approval.

The owner retired protocol_no_mcp_server.py and protocol_no_mcp_server.sh.
The existing protocol_safe_acp.sh and protocol_safe_agent_exec.sh launch paths
now stop unconditionally with exit 78. Their Python execution entrypoints also
return 78 before reading managed credentials, preparing scratch state or running
a provider. protocol_render_harness.py refuses registration output, even when
an output file already exists. No empty MCP field or new server is substituted.

The retained pure environment/sandbox functions and historical guards are not
callable authority to activate a retired route. Old profile/definition repair
recipes must not be used to reopen it. Native activation remains blocked.
A future no-tools provider path would require a separately reviewed change and
independent proof that global/provider defaults cannot be inherited.

This transaction only changes GitHub source. Installed Buzz rows, registrations,
private keys, relay accounts, stored conversations, VMs and live processes were
not inspected, changed, stopped or erased. Source deletion does not revoke an
already installed copy. Other Protocol capabilities and the canonical research
engine retain their own ownership and gates.
