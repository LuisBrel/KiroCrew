# Governed Scholarly Breakthrough Radar

This is the operational companion to the desktop [portfolio plan](../../research/SCHOLARLY_BREAKTHROUGH_WATCHLIST_AND_OPPORTUNITY_PLAN.md). It extends the existing `arxiv_publications` scholarly-watchlist family; it does not create a second scholarly skill family. The visible product name is **Protocol · Luis-B**; `LifeOS` remains an internal compatibility namespace.

## Components

- `config/scholarly_breakthrough_portfolio.json` — versioned Tier 1/Tier 2/Tier 3 watchlists, deferred horizon groups, categories, queries, exclusions, cadence, caps, and routes.
- `runtime/scholarly_portfolio.py` — bounded portfolio refresh, deterministic filtering/deduplication/caps, opportunity cards, review transitions, and publication rendering.
- `schemas/scholarly_portfolio_run.schema.json` — run-level provenance and counts.
- `schemas/scholarly_opportunity_card.schema.json` — human-reviewable paper/opportunity lifecycle.
- `schemas/scholarly_buzz_publication.schema.json` — idempotent local Buzz publication receipts.

## Current scope

Active groups cover all requested Tier 1 areas, selected high-crossover Tier 2 areas, and the non-excluded Tier 3 horizon bundles. Quantum, climate/Earth/environmental intelligence, neuroscience/cognition, mathematical/theoretical AI, scientific AI, robotics/control, complex systems, social/information networks, information theory, graph/geometry, HCI, statistics, mathematical physics, economics, and computational science are represented.

Deferred groups remain in the registry but are disabled:

- materials science;
- protein and biological design;
- astronomy, space systems, and scientific instrumentation.

The disabled entries are retained so they can be explicitly reactivated later without reconstructing the policy or losing audit history.

## CLI workflow

```bash
# Inspect the portfolio and current review queue.
python tools/lifeos_local.py --root /path/to/LifeOS scholarly portfolio-status

# Scheduled deployment scan: encrypted state, explicit provider activation,
# and a deployment-owned Source Verifier grant are required. This never
# publishes or archives automatically.
PROTOCOL_SCHOLARLY_GRANT_ID=<grant-id> \
python tools/lifeos_local.py --root /path/to/LifeOS \
  --storage-backend encrypted_memory \
  --db-passphrase-env LIFEOS_DB_PASSPHRASE \
  --allow-live-research-network \
  --enable-research-provider https_readonly \
  --enable-scholarly-provider arxiv_api \
  scholarly scheduled-scan --provider-id arxiv_api

# Offline fixture dry-run. The provider is grant-scoped even in fixture mode.
python tools/lifeos_local.py --root /path/to/LifeOS scholarly portfolio-refresh \
  --grant-id <source-verifier-grant> \
  --provider-id fixture_arxiv \
  --group-id agentic-ai-multiagent

# Record the human opportunity assessment before routing the card.
python tools/lifeos_local.py --root /path/to/LifeOS scholarly card-assess \
  <card-id> --capability-delta "What new capability this enables" \
  --why-now "Why this deserves attention now" --confidence medium

# Review a card as the user.
python tools/lifeos_local.py --root /path/to/LifeOS scholarly card-review \
  <card-id> second-look --note "Read the paper and inspect released artifacts."

# After human review, save the exact approved arXiv PDF in its own folder.
# Use the encrypted deployment-state example below and activate only the PDF provider.

# Inspect saved paper receipts.
python tools/lifeos_local.py --root /path/to/LifeOS scholarly paper-archives

# After cards are human-reviewed, render a local Buzz outbox artifact.
python tools/lifeos_local.py --root /path/to/LifeOS scholarly digest-publish
```

The live providers remain fail-closed until the deployment explicitly enables
the needed provider(s) at runtime. Discovery uses scholarly provider
`arxiv_api`, backed by research provider `https_readonly`; real PDF archiving
additionally requires an encrypted canonical store, the explicit network
switch, `enabled_research_providers=["https_pdf_readonly"]`, and an active
Source Verifier research grant for `arxiv.org`. The CLI archive command must
therefore be invoked with the same global deployment flags as the scan, for
example:

To provision the bounded grant once, first enroll the deployment passphrase in
the local Keychain, then run the explicit bootstrap below. It creates or
reuses a 90-day grant limited to `arxiv.org`/`export.arxiv.org`, the two
read-only research providers, 100 requests, and a 26 MiB response ceiling. The
printed grant ID must be enrolled separately as
`PROTOCOL_SCHOLARLY_GRANT_ID`; it is never written to this repository.

```bash
/Users/luisbrel/Desktop/agents/scripts/agents/keychain-enroll.sh \
  LIFEOS_DB_PASSPHRASE
/Users/luisbrel/Desktop/agents/scripts/agents/with-keychain-env.sh \
  LIFEOS_DB_PASSPHRASE -- \
  python tools/provision_scholarly_grant.py \
  --confirm-source-verifier-grant
```

```bash
export LIFEOS_DB_PASSPHRASE  # provisioned out-of-band; do not paste its value here
python tools/lifeos_local.py --root /path/to/LifeOS \
  --storage-backend encrypted_memory \
  --db-passphrase-env LIFEOS_DB_PASSPHRASE \
  --allow-live-research-network \
  --enable-research-provider https_pdf_readonly \
  scholarly paper-archive <card-id> --grant-id <paper-grant> \
  --provider-id https_pdf_readonly --why "Approved for local second look."
```

Do not put the passphrase or any provider credential in a checked-in config or
command argument. Public arXiv PDF access requires no arXiv credential. The
runtime never persists raw Atom/XML or abstract text and never imports a paper
automatically into knowledge.

## Approved paper archive

Archiving is a separate explicit user action. The card must already be
`human_reviewed` or `published`, the user must provide a reason, and the paper
grant must permit the selected PDF provider and arXiv host. The archive writer
accepts only the card's exact arXiv PDF identifier and an allowlisted host. It
derives arXiv's canonical extensionless PDF endpoint, so it never follows a
redirect; non-PDF content is rejected, a byte limit is enforced, bytes are
hashed, and an atomic folder is written:

```text
<deployment-state>/agents/exports/research-papers/
└── <arxiv-id><version>__<title-slug>/
    ├── paper.pdf
    ├── metadata.json
    └── NOTES.md
```

The PDF is an untrusted artifact. It is not executed, rendered, extracted,
sent to Buzz, or imported into canonical knowledge automatically. Canonical
state stores only the archive receipt, paths, hash, approval reason, and
provenance metadata.

## Research-agent isolation

The agents that may encounter paper or web content are deliberately a
tainted-data plane: `deep_researcher`, `evidence_synthesizer`,
`knowledge_scout`, `research_director`, and `source_verifier`. Their execution
boundary is recorded in `config/agent_execution_boundaries.json` and enforced
by the dispatcher.

They can use only the governed research gateway for bounded search/fetch
operations. They have no shell, local filesystem, browser, connector,
arbitrary-tool, model-tool, export-write, or direct-network capability. The
approved PDF archive is a Protocol service operation after user approval; it
is not an agent capability and is not exposed as a generic tool.

## Review states

```text
discovered -> triaged -> second-look | reproduce | prototype | monitor
                                  \-> deferred | discarded
second-look/reproduce/prototype -> human_reviewed -> published
```

`published` means the reviewed card was included in a local Buzz-compatible digest; it does not mean the scientific claim has been independently reproduced.

## Buzz delivery

The repository-safe default is `local_outbox`. It writes Markdown and JSON under `agents/exports/buzz/scholarly/` inside the Protocol root and stores an idempotent publication receipt in canonical state. The checked-in configuration must remain external-send disabled:

```json
"delivery": {
  "mode": "local_outbox",
  "external_delivery_enabled": false,
  "buzz_channel_id_env": "BUZZ_SCHOLARLY_CHANNEL_ID",
  "buzz_cli": "buzz",
  "require_pinned_executable": true,
  "require_owner_only_key_file": true,
  "allowed_channel_ids": ["<reviewed-research-channel-id>"],
  "broadcast": false
}
```

Optional external CLI delivery is a deployment-only change. It is available only when the deployment deliberately changes `delivery.mode` to `buzz_cli`, sets `delivery.external_delivery_enabled` to `true`, and provides an absolute, owner-controlled Buzz executable plus its reviewed SHA-256 hash. The adapter invokes:

```text
buzz messages send --channel <channel-id> --content - --file <digest.md>
```

It passes the private key to the child process through its environment. The
required deployment variable is:

```text
BUZZ_SCHOLARLY_CHANNEL_ID
```

The production policy requires `BUZZ_PRIVATE_KEY_FILE`. It must be an
absolute, non-symlink, owner-only (`0600`-style) file path. The publisher
reads it only in memory and passes the key only to the child Buzz CLI; it
never copies the key into configuration, Markdown, JSON, or audit receipts.

`BUZZ_SCHOLARLY_CHANNEL_ID` is the default name; `delivery.buzz_channel_id_env` may select a different environment-variable name. The channel must be in `delivery.allowed_channel_ids`, and the executable must match `delivery.buzz_cli_sha256`; a changed Buzz installation therefore fails closed until its hash is deliberately reviewed. `BUZZ_RELAY_URL` and `BUZZ_AUTH_TAG` are optional pass-through variables for a deployment-specific Buzz CLI. Secrets are read only from the process environment or the explicit owner-only key file, never written to the Markdown/JSON publication artifacts, and never included in audit payloads. If the identity, channel, or executable is unavailable, the external attempt fails closed and the local artifacts remain available.

There is no external dry-run in this adapter: enabling `buzz_cli` can send a real message. The test suite checks the command contract with a local fake executable only; that is not proof of Buzz reachability, authentication, channel permission, or successful external publication. External publish therefore cannot be verified from this workspace without a deployment-provided CLI, valid channel, credentials, and an explicitly authorized live send.

When external delivery is enabled, the CLI also requires
`--confirm-reviewed-sha256 <hash>`. Use the `markdown_sha256` from the reviewed
local outbox JSON artifact for the exact selected cards and title. A missing or
mismatched hash is rejected before the Buzz executable is started.

## Current Buzz route readback

On 2026-08-22, the installed Buzz CLI authenticated read-only with the
existing app-managed identity and confirmed the following member channel:

```text
name: research
channel_id: cc5a8cbb-4e9b-4366-a77c-c0343bbeae8a
relay: wss://protocol.communities.buzz.xyz
mode: non-broadcast channel delivery
```

This is a route confirmation, not an enablement. The checked-in portfolio
remains `local_outbox` with external delivery disabled. A live send still
requires explicit approval of the exact digest and destination; no automatic
send is performed by the daily scan.

## Safe relay proof without Buzz ACP workers

`runtime/buzz_relay_probe.py` provides a separate synthetic boundary check. It
reads an existing local Markdown outbox artifact, builds a versioned
`buzz.message.send` envelope, and passes it to an injected in-process runner.
The envelope declares network, credentials, and ACP-worker startup as false;
the probe does not import an ACP client, invoke `buzz`, write files, or inspect
environment credentials. A runner must return an `accepted` status and a
receipt ID for the result to be marked `verified_synthetic`.

This proves local relay-envelope construction and runner response handling
only. It does not prove Buzz reachability, authentication, channel permission,
or live publication. The corresponding test uses an in-memory fake runner and
must remain separate from any deployment/live-send test.
