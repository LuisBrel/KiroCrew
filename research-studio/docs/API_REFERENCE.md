# Shared API route reference — 0.5.1

Source of truth: `backend/api.py:OPS`. The prefix is `/api/apps/research-studio`. Every handler requires a positively authenticated operator; these are not agent self-approval endpoints. Native and standalone paths use the same controller logic.

| Method | Relative path | Operation |
|---|---|---|
| `GET` | `/health` | `health` |
| `GET` | `/curriculum` | `curriculum` |
| `GET` | `/projects` | `projects` |
| `POST` | `/projects` | `create` |
| `GET` | `/projects/{pid}` | `snapshot` |
| `POST` | `/command` | `command` |
| `POST` | `/native` | `native` |
| `POST` | `/control` | `control` |
| `GET` | `/projects/{pid}/export` | `export` |
| `GET` | `/projects/{pid}/validation` | `validation` |
| `POST` | `/import` | `import` |
| `GET` | `/catalog` | `catalog` |
| `GET` | `/projects/{pid}/records` | `records` |
| `GET` | `/projects/{pid}/records/{rid}` | `record` |
| `GET` | `/projects/{pid}/learning` | `learning` |
| `GET` | `/projects/{pid}/screening` | `screening` |
| `POST` | `/documents` | `document` |
| `GET` | `/projects/{pid}/deletion-preview` | `deletion_preview` |
| `POST` | `/erase` | `erase` |
| `GET` | `/retention` | `retention` |
| `GET` | `/methods/{mid}` | `method` |
| `GET` | `/projects/{pid}/manuscript.html` | `manuscript_html` |

## Write envelopes

`POST /command` accepts `{project_id, action, payload, revision, key}`. `revision` is the currently observed optimistic project revision; `key` is a unique request identifier. Actions and payload fields are validated by the engine. Do not guess payloads or bypass planning; inspect the action branch and its tests. Duplicate key behavior is not permission to retry an uncertain external launch.

Project creation accepts `{title, question, method, key}`. Native binding accepts `{project_id}`. Job control accepts `{project_id, job_id, action}`; use supported actions from the implementation. Document import has bounded base64 data and rights metadata. Erasure requires the fresh preview hash, exact project title, revision and confirmation. Import/export formats are different from a draft recovery JSON.

Successful JSON responses come from the controller; ZIP and HTML exports are binary/document responses, not SDK JSON calls. Error objects have `error` and usually a machine-readable `code`. Authentication, validation, optimistic conflict and unavailable capability failures are meaningful states, not successes. Do not auto-retry mutating HTTP requests.

## Read boundaries

Project snapshots are bounded and focus-aware. Use `/records` keyset pages and `/records/{rid}` for exact older material. Query parameters and allowed kinds are implemented in api.py and Store. Never copy a record ID between projects to bypass provenance checks. A successful endpoint response is not evidence of scientific validity or learner independence.

See KIROCREW_WIRING.md for delegated host authentication and the narrower upstream workflow/native-route allowlist. The package does not expose a generic arbitrary-URL request proxy.
