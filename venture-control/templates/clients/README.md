# Client templates

Blank templates for one client folder and its projects (client-folders skill), and for the hand-off packet
(swe-handoff skill). They hold no client data. A filled copy lives only under `Business/Clients/{client}/`; never
in this app, a code repository or another client's folder.

- `client.json`: the client record, `client.json` in the client folder.
- `project.json`: one per project, in `04-projects/{project}/`.
- `retention.json`: the deletion date per document type; pick the rule from the rules library for the home
  country (`de-records` or `es-records`) and fill `keep_until`.
- `handoff.json` and `spec.md`: the packet, in `04-projects/{project}/spec/`.
- `decisions.md`: the project's decision log, in `04-projects/{project}/`.
- `offboarding.json`: the offboarding record, in `04-projects/{project}/delivery/` (client-offboarding SOP).

Each JSON template wraps a blank record in `data`; a filled copy holds that `data` object only, with the fields
filled or left `null` when they are not known. `external_effects_authorized` is false and cannot be changed to
authorize anything. The English text is the base; German and Spanish copies of the prose templates come with the
contract kit.
