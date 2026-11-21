# Verified Architecture

## High-level structure

```text
Browser SPA
  |
  +-- Auth0 (PKCE; auth.iu.org)
  |
  +-- Conversation Core (SSE + WebSocket)
  |     +-- threads
  |     +-- completions
  |     +-- contexts
  |     +-- feature briefs
  |     +-- modules and restoration points
  |
  +-- Content Service
  |     +-- course structure
  |     +-- coursebook
  |     +-- document metadata
  |
  +-- Teaching / Progress / Personalization
  |     +-- recommendations
  |     +-- learning activity
  |     +-- progress
  |     +-- push/WhatsApp registration
  |
  +-- Trainer Service
  |     +-- cycle quiz questions
  |     +-- cycle quiz grading
  |     +-- mock-exam attempts/questions/grade
  |
  +-- Radio Content Service
  |     +-- episodes
  |     +-- audio
  |     +-- synchronized transcript
  |
  +-- Microapp CDN
        +-- manifest.json
        +-- app.js loader
        +-- Vue vendor
        +-- main application
```

## Conversation protocol

### SSE

- `POST /v1/threads`
- `POST /v1/threads/{thread_id}/completions`
- Accepts `text/event-stream`.
- Stream parts include thread/message updates, function calls, RPC descriptors, artifacts, references, and completion status.

### WebSocket

- `/v1/connection`.
- A setup message binds the current thread and access token.
- Browser WebRTC handles live media tracks.
- This is the live-avatar/real-time path, not the normal text-chat path.

## Microapp model

Each app provides a manifest with:

- `manifestVersion`
- `bundleVersion`
- `elementName`
- `config`
- `tools`

Observed config values:

- `defaultSize`
- `supportedSizes`
- `statePersistence`

Observed sizes:

- `nanoapp`
- `microapp`
- `macro`

The microapps execute as custom elements with shadow roots. They are not iframe-isolated from the host document.

## Host/microapp events

Static bundle strings and runtime behavior support these bridge events:

| Event | Purpose |
|---|---|
| `completion` | Send a display result or action into the conversation |
| `track-event` | Send product telemetry |
| `close-app` | Close the panel |
| `push-state` | Create a restoration point |
| `replace-state` | Update an existing restoration point |
| `donate-context` | Add UI-derived context to the next completion |
| `open-new-thread` | Create a related conversation |
| `switch-to-course` | Change active course |
| `rpc` | Pass a backend-requested procedure to the microapp |
| `rpc_response` | Return the procedure outcome to the model |

## Tool inventory

The public manifests exposed 18 tools:

| App | Tool | Main purpose |
|---|---|---|
| Trainer | `open_trainer_hub` | Open mode selection |
| Trainer | `th_start_quiz_round` | Start a cycle quiz |
| Trainer | `th_get_quiz_state` | Read current quiz state |
| Trainer | `th_get_student_answers` | Retrieve submitted answers |
| Trainer | `th_submit_quiz_feedback` | Return graded feedback |
| Trainer | `th_start_mock_exam` | Start the 20-question exam |
| Study Loop | `open_learning_loop` | Open topic selection or warm-up |
| Study Loop | `start_learning_loop_phase` | Advance phase |
| Study Loop | `save_deep_dive_self_description` | Store a narrow learner preference note |
| Radio | `open_radio_syntea` | Open player and optionally play episode |
| Radio | `create_unit_summaries` | Generate personalized summaries |
| Files | `ShowAllAvailableFiles` | Open file browser |
| Files | `GetOpenFile` | Provide context for the currently open file |
| Coursebook | `show_coursebook_material` | Open at unit/cycle |
| Progress | `fetchProgress` | Open progress dashboard |
| WhatsApp | `fetchWhatsAppRegistration` | Read reminder configuration |
| About | `open_about_syntea` | Open info page |
| Feedback | `open_feedback_form` | Open questionnaire |

Full machine-readable evidence is under `evidence/manifests/`.

## Static dependencies and performance

- Core application JS: about 2.4 MB decoded.
- Core CSS: about 1.1 MB decoded.
- Nine downloaded microapp main bundles: about 11.0 MB decoded.
- Additional Vue vendor bundles are loaded per microapp.
- The shell requests most manifests and microapp assets at initial load.

The architecture is modular at the source level but expensive at first load. Our implementation should lazy-load:

1. shell and current course context,
2. active chat only,
3. one microapp manifest and bundle on first use,
4. transcript/audio only when opened,
5. exam content only after start.

## Security and privacy observations

- Auth0 SPA PKCE is used.
- Auth0 cache keys and consent preferences were present in local storage. Token values were not retained.
- WebSocket setup carries the access token into the conversation service.
- Usercentrics, Amplitude, Datadog, and product-tour tooling are present.
- Cross-origin microapp scripts execute as custom elements in the host page. This is a supply-chain isolation risk.
- Tool events are validated by the host, but same-realm JavaScript still has broad browser access.
- Our implementation should use sandboxed iframes or a strict worker/RPC bridge for untrusted microapps.

## Unknowns

- Exact model provider/version.
- Server retrieval algorithm and prompt templates.
- Authorization rules per tool.
- Whether all generated assessments are independently validated.
- Retention periods for telemetry, chat, and learning-state events.
- Whether the coursebook conflict has an official exam ruling.

## Additional runtime endpoint observations

A sanitized resource-timing inventory is in
`../evidence/api-surface.json`. It confirms separate path families for:

- conversation threads, completions, app inventory, contexts, nudges,
  restoration points, and feature flags;
- courseware, book structure, scripts, and assets;
- learning activities, progress, and recommendations;
- academic user state such as bookmarks and first-use status;
- radio episodes, generated episode batches, audio, transcripts, and unit
  summaries.

The inventory intentionally replaces user, thread, audio, and restoration IDs
with templates and omits query strings. Resource timing proves request paths,
not complete methods, schemas, or authorization.

## Additional runtime findings

Fresh microapp mounting works for the focus areas tested. Reopening an existing
thread after reload restored its chat messages but did not restore a visible
panel in the tested Book Reader, Study Loop summary, and Progress cases. A
stale Book Reader card also failed to reopen by semantic or pointer activation.
Treat restoration as a front-end state operation that must verify the mounted
panel's visible dimensions, not merely the presence of app-card text.

The Documents tool correctly identified the selected `Unit1-Slides.pdf`, but the
assistant described page 1 as the only page even though the embedded viewer
showed `1 / 45`. Open-file context therefore needs an explicit page-count and
current-page boundary.

