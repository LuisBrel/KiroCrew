# Threat model

## Assets

Name what must be protected:

- credentials and session material;
- customer/personal data;
- integrity of records and transactions;
- availability and resource budgets;
- authorization boundaries;
- source/build/release integrity; and
- internal network or filesystem access.

Use concrete assets from the target, not every item in this list.

## Attackers

Choose realistic capabilities:

- unauthenticated internet user;
- authenticated ordinary user;
- user in another tenant;
- malicious content supplier;
- compromised dependency/build input;
- insider with a bounded role; or
- service controlling a downstream response.

Do not assume administrator access unless the finding is about defense in depth.

## Entry points

List routes, RPC methods, files, messages, webhooks, headers, CLI arguments,
environment/config values, deserialization boundaries, and dependency/update
inputs.

## Trust boundaries

A boundary is where control or privilege changes:

- internet to service;
- user to tenant-authorized operation;
- application to database/filesystem/network;
- untrusted parser to trusted object;
- build input to release artifact;
- low-privilege process to elevated helper.

## Preconditions

Make preconditions visible. A flaw requiring code-signing keys has a different
risk from one reachable before authentication.

## Good model

> Asset: tenant invoice PDFs. Attacker: authenticated user in tenant A. Entry:
> `/exports/{id}`. Boundary: route authorization to object storage key.
> Excluded: compromised storage administrator.

## Bad model

> Attackers may hack the system; data should be secure.

The bad model cannot guide reachability or severity.
