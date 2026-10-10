# PostgreSQL adapters

## Rung 1 - Existing DBHub

Use DBHub only when it is already configured by the user. Verify that its
connection targets PostgreSQL 14+ with a dedicated read-only role. Do not create
or edit DBHub configuration and do not store credentials in skill state.

Before query execution, record:

- adapter `dbhub`;
- server version;
- `role_superuser` and `role_bypassrls` both false, read from `pg_roles` in the
  adapter's own session (not from the tool description);
- transaction read-only value;
- statement and lock timeouts; and
- approved relation scope.

## Rung 2 - Existing PostgreSQL client

Use another available database MCP/client only if the same posture can be
verified. Tool branding is not a safety control.

## Rung 3 - Local export

Analyze an existing local CSV/JSON/export without connecting. Preserve its as-of
date and note that live state was not checked.

## Rung 4 - Manual

Produce the validated query plan and SQL. Tell the user exactly which read-only
session controls to verify and what result shape to return. Do not imply the
query ran.

## No installation or connection setup

Never install DBHub, PostgreSQL clients, drivers, Docker images, MCP servers, or
packages. Never create credentials, roles, DSNs, SSH tunnels, or connections.

Good:

> Rung 4: no database adapter is available. The PostgreSQL 15 query plan passes
> the guard; run it with the existing read-only role and return aggregate rows.

Bad:

> I installed a driver and connected with the application account.
