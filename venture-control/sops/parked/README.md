# Parked procedures

These SOPs are kept on file but are not part of the app: they are not listed in `app.json`, in any workflow
catalog or in the organization, and no agent, folder or ritual routes to them.

- `youtube-production.md`: video production from brief to publish request.
- `dream-mode-dry-run.md`: a nightly analysis and proposals run.

Both were parked in Venture 0.12.0, when the app turned to client services first. To bring one back, list it in
`app.json` `sops`, `company/workflow-catalog.v1.json`, `company/suite-display-index.v2.json` and
`company/organization.v1.json` again, check that every step owner still ships, and add the tests that pin it.
