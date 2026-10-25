# Internet-facing routes

Read this when a change or a finding touches anything reachable from the internet: an API route, stage or
authorizer, a function URL, a public storage bucket, a CDN path, or the infrastructure code that defines them.

## Rules

- When a route is reachable from the internet, do not ship it without authentication. A health check is not an
  exception. "Not production", "internal only", "no sensitive data", an IP allow-list and "the service behind
  it checks" are not reasons either. The only way out is a written exception the owner approves, with the
  business case.
- When requests carry a bearer credential in a header, do not turn on full request or response logging (data
  tracing) for that API. It writes a live credential into the logs, where anyone who reads logs can replay it.
  Access logs are fine; never add an auth header to the access-log format.
- When you judge which routes are protected, do not read only the template. Routes can inherit a default
  authorizer when the stack is built, so the template shows less than what runs. The check that counts is the
  definition exported from the deployed API.
- When the authorizer itself has been reviewed and approved, do not file it again as the finding. The finding is
  the route that skips it.
- When a fix would need a wider permission, a turned-off check or a secret written into code, do not use it to
  get unblocked, not even "for now". The workaround is what ships.
- When a privileged credential profile exists for one purpose, do not let it become the default one. Name the
  profile on every command, so a forgotten flag fails instead of running with more rights.

## Proof a finding needs

- The route or resource, how it is reached from outside, and what it returns without credentials, taken from
  the deployed state. A template line alone is a lead, not a finding.
- When the deployed state needs live cloud access you do not have, say NOT CHECKED and hand the check on. Do
  not guess it from the code.
