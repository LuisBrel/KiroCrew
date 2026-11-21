# Clean-Room Build Plan

This plan targets functional parity with the useful learning system observed on
Syntea. It does not copy proprietary source, course content, artwork, or
branding.

## Product boundary

Build a course-grounded learning operating system with five independently
testable layers:

1. Identity and course context.
2. Evidence-backed tutoring.
3. Assessment generation, validation, delivery, and grading.
4. Learning state and adaptive recommendations.
5. A sandboxed microapp host for specialized learning surfaces.

## Recommended architecture

```text
Web or desktop shell
  |-- auth and tenant boundary
  |-- course/unit/cycle navigator
  |-- conversation timeline
  |-- artifact panel
  `-- sandboxed app host
        |-- manifest registry
        |-- iframe/worker bridge
        |-- tool RPC
        `-- restoration state

Application API
  |-- conversation SSE
  |-- real-time media WebSocket
  |-- course and source service
  |-- learning-event/progress service
  |-- assessment service
  |-- document and audio services
  `-- policy/audit service

Workers
  |-- retrieval
  |-- answer generation
  |-- item generation
  |-- independent answer verification
  `-- rubric grading
```

Use same-origin, sandboxed iframes for lesson apps unless a microapp is fully
first-party and reviewed. A custom element is acceptable for trusted internal
UI, but it does not provide a meaningful supply-chain boundary.

## Core records

| Record | Minimum fields |
|---|---|
| Course | `course_id`, title, version, locale, objectives |
| Unit/cycle | stable IDs, parent, ordering, prerequisite IDs |
| Source | content hash, origin, page/section range, access policy |
| Learning objective | ID, statement, Bloom level, concept IDs |
| Message | role, content, run ID, tool calls, citations, timestamps |
| Learning event | learner, concept, activity, result, latency, confidence, hints, attempt |
| Assessment | mode, version, requested constraints, item IDs, publication state |
| Item | type, stem, options/variants, key, rubric, rationale, source, validation state |
| Attempt | item order, displayed option mapping, answers, timing, score, feedback |
| Restoration point | app ID, version, thread ID, state schema, encrypted state |

Never use display order as an option identity. Persist a stable option ID and
record the position shown in each attempt.

## API contracts

### Conversation

`POST /v1/threads`

- creates a conversation bound to tenant, learner, and course context;
- returns a stable thread ID.

`POST /v1/threads/{thread_id}/completions`

- streams `text`, `tool_call`, `artifact`, `citation`, `status`, and
  `completion` events over SSE;
- accepts an idempotency key;
- supports cancellation;
- never exposes hidden assessment keys.

`WS /v1/realtime`

- optional real-time media and avatar channel;
- separate from the normal text completion stream;
- explicit microphone/camera consent before capture.

### Microapp bridge

Host-to-app:

- `mount(context)`
- `restore(state)`
- `execute(procedure, arguments)`
- `close()`
- `theme.change(theme)`

App-to-host:

- `ready(manifestVersion)`
- `completion(result)`
- `context.donate(reference, data)`
- `state.push(snapshot)`
- `state.replace(snapshot)`
- `navigate.openThread(request)`
- `navigate.switchCourse(request)`
- `telemetry.track(event)`
- `rpc.response(callId, result)`

Every field must be schema-validated. A capability token should grant only the
current learner, course, thread, and app-specific API scope.

## Assessment pipeline

```text
request constraints
  -> objective and source map
  -> section blueprint
  -> item drafts
  -> independent key verification
  -> distractor/cue analysis
  -> duplicate and coverage checks
  -> deterministic arithmetic/schema checks
  -> accessibility review
  -> publication
  -> attempt-specific rendering
  -> deterministic grading
  -> rubric/AI review when required
  -> learning-event write
  -> feedback and next action
```

### Hard publication gates

- Requested item, section, duration, and point totals match exactly.
- Section and item IDs are unique.
- Every item has an objective and source reference or is explicitly marked as
  general knowledge.
- Single choice has exactly one correct option.
- Multiple select has a declared, nonempty correct set and explicit scoring.
- Matching uses unique left/right IDs and an unambiguous mapping policy.
- Ordering has one accepted sequence or a declared partial-credit rule.
- Numeric items declare units, tolerance, and accepted representation.
- Open responses have criterion weights that sum to the item score.
- Learner payload excludes the key and hidden rationale before submission.
- Option display labels are generated after shuffle.
- No item gives away another item's answer.
- The rendered interaction has a non-drag keyboard path and visible text/state
  cues, not color alone.

Use
`07-skills/installed/learning-assessment-studio/scripts/validate_assessment_blueprint.py`
as the reference validator and extend it with product-specific rules.

## Adaptive learning policy

Use evidence, not answer text alone:

| Evidence state | Immediate action | Persist |
|---|---|---|
| Fast, confident, correct | Advance or increase difficulty | mastery, latency, confidence |
| Slow but correct | Hold level and vary context | fluency gap |
| Partially correct | Ask one targeted follow-up | error category, partial credit |
| Confidently wrong | Reteach the prerequisite | misconception, confidence mismatch |
| Unknown | Give one hint or simpler prerequisite | hint dependency |
| Repeated unknown | Reopen the source section | retrieval failure |

Progress must be computed from server-verified events. A model can explain a
recommendation, but it must not invent the percent complete, mastery state, or
next unit.

## Study Loop

```text
Selection -> Activation/Warm Up -> Absorption/Reading
          -> Discussion/Deep Dive -> Practise/Quiz
          -> Summary -> next action
```

Persist `loop_id`, course, unit, cycle, phase, current activity, warm-up result,
dialogue evidence, quiz attempt IDs, strengths, gaps, and recommended next
action. Transitions require an explicit event from the current phase; the model
may propose but cannot bypass the state machine.

## Delivery sequence

### Milestone 1: evidence and assessment kernel

- Course/objective/source schema.
- Versioned item schema.
- Blueprint and item validator.
- Six renderers and deterministic grading.
- Desktop/mobile/keyboard accessibility tests.

Exit: generated 30- and 45-minute papers pass exact count/time/point validation;
all six types can be answered and graded offline.

### Milestone 2: tutor and source conflict policy

- Retrieval with page/section provenance.
- Layered explanation and Socratic mode.
- Explicit course-versus-general-knowledge labels.
- Structured conflict records.
- State lookup before discussing a live attempt.

Exit: regression tests never repeat the historical result; source conflicts are
named and bounded; fabricated citations are rejected.

### Milestone 3: conversation and microapp host

- SSE thread/completion contract.
- Tool registry and RPC.
- Sandboxed app host and state restoration.
- Context donation and audit trail.
- Lazy loading and resource budgets.

Exit: one app can be mounted, restored, and closed without reloading the whole
shell; malformed or unauthorized bridge messages fail closed.

### Milestone 4: learning loop and progress

- Event collection.
- Progress projection.
- Study Loop state machine.
- Adaptive recommendations.
- Spaced review and confidence handling.

Exit: the same events produce deterministic recommendations and the UI exposes
the reasons.

### Milestone 5: product hardening

- WCAG 2.2 AA checks.
- Retention/export/delete controls.
- Content and tool authorization tests.
- Supply-chain and iframe isolation tests.
- Observability without token or answer leakage.

Exit: security, privacy, accessibility, performance, and recovery gates pass on
the exact release artifact.

## Verification matrix

| Area | Minimum automated check | Manual check |
|---|---|---|
| Item schema | JSON Schema + semantic validator | Readability and fairness review |
| Arithmetic | Count/time/point assertions | Compare rendered summary with paper |
| Answer key | Independent key worker | Spot-check difficult items |
| Hidden answers | Learner-payload scan | Try direct prompt/UI inspection during exam |
| Grading | Fixed fixtures for every type | Partial and ambiguous written answers |
| Option labels | Stable-ID/display-map fixture | Confirm A-D after shuffling |
| Accessibility | Axe + keyboard traversal | Screen reader and 200% zoom |
| Responsive layout | 320 and 390 px screenshots | Touch target and overflow inspection |
| Restoration | Reload and reopen attempt | Interrupted network/connection recovery |
| Tool bridge | Schema, capability, timeout tests | Malformed message and unauthorized scope |
| Tutor grounding | Citation and conflict fixtures | Socratic pacing |
| Performance | First-interactive and lazy-load budgets | Slow-network observation |

## Definition of done

Functional parity means users can perform the same jobs, not that the DOM,
colors, prompts, or proprietary content match. A release is complete only when
the exact artifact, configuration, runtime, test evidence, and product owner
acceptance all refer to the same version.
