# Supervised task handoffs: prepare, verify, then execute

A task packet selects engineering context; it never grants permissions or means
that a model has executed a task. Version 2 also binds the current proposed source
scope, repository steering, product profile, requirements and source inventory.

## Prepare a bounded task

From the protocol `kit/` directory:

```sh
python scripts/prepare_task.py --repo /absolute/path/to/App \
  --role ios-engineer --profile fieldbrief \
  --task "Implement one durable job persistence workflow" \
  --owned-path 'Sources/**' --owned-path 'Tests/**' \
  --criterion "Saved jobs survive closing and reopening" \
  --output /absolute/path/outside-the-app/job-task.json
```

Use exact file paths or a terminal `/**` directory pattern. Select a registered
product profile; FieldBrief is an example, not global policy. Put the packet
outside the app's proposed source scope so writing it does not change its own
fingerprint. The output is private (0600), new-only, and never replaces instructions.

## Verify immediately before execution or handoff

```sh
python scripts/verify_task.py --repo /absolute/path/to/App \
  --packet /absolute/path/outside-the-app/job-task.json
```

A successful result is `CURRENT_NOT_AUTHORIZED`. It confirms current roots,
context, proposed source and instruction hashes, not authority to execute.
Changed or newly added source, deleted files, changed executable modes, changed
instructions, changed policy/source registries, altered packets and packets older
than seven days require explicit regeneration. Version 1 packets also require
regeneration. Never edit a receipt hash to suppress a legitimate stale-task result.

Generated output, recognizable credential files and unowned noninstruction files
are outside the snapshot. This is not a whole-machine or whole-repository audit.
Ordinary owned-source symlinks are rejected rather than followed. Contained client
instruction aliases are handled as described below. Bounds are 5,000 files/aliases,
8 MiB per file and 128 MiB total. Split large tasks instead of weakening limits.
The selected coding client still needs actual access to both the app and protocol
context, its own sandbox/approvals, and real test execution. No model is launched.

After implementation, the pre-change packet is expected to become stale. Prepare
a new reviewer packet for the resulting source, preserving the original task and
actual command results as history. Obtain independent review; a second timestamp
or actor name in the simulator is not a separate reviewer.

## Client-control coverage and aliases

Packets now fingerprint non-secret files in repository-local `.agents`, `.codex`,
`.claude` and `.cursor` directories, including nested instances, skill resources,
subagent configurations, rules and scripts. Their contents are hashed, not executed
or embedded into the packet. This is conservative inventory coverage, not a claim
that every client loads every such file. `.mcp.json` and the legacy `.cursorrules`
are also included. Private environment/key files and generated data are excluded
case-insensitively. They must not be used as an alternative instruction channel.

Contained skill/rule symbolic links record both their link text and resolved target.
Their target contents are hashed once. Retargeting an alias invalidates the packet
even when the new target has identical bytes. External, broken, cyclic or
credential-target aliases stop preparation; no external file content is read.
Unreadable directories fail rather than silently disappearing from coverage.

User/admin/global settings and remote plugins are not scanned. Arbitrary `@file`
imports outside recognized control folders must be included in the explicit owned
source scope or independently bound by the operator. This tool is not a complete
emulator of client loading and is not an OS-level hostile-process sandbox.
After upgrading, regenerate older packets: their narrower snapshots are stale.

Relevant primary references: [Codex skills](https://developers.openai.com/codex/skills),
[Claude skills](https://code.claude.com/docs/en/skills),
[Claude directory layout](https://code.claude.com/docs/en/claude-directory), and
[Cursor rules](https://cursor.com/docs/rules). The existing canonical source catalog
contains the client skill/rule references; follow its source-review workflow before
changing host-specific assumptions.
