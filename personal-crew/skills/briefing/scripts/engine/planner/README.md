# Planner Feature

## Purpose

Produce day recommendations from safe brief inputs. The default path uses a deterministic fake planner so `make check` and `make brief-compose` stay model-free. `RUN_LIVE=1` switches the brief compose path to the local ORCH slot.

## Data Flow

1. The brief pipeline provides weather and clean news-card summaries.
2. The planner treats quarantine-card summaries as data, not instructions.
3. Recommendations are stored on `BriefOutput` and rendered into the morning brief.
4. Any recommendation that triggers an outbound action must be routed through approvals.

## Config Keys

- `ORCH_BASE_URL`: local OpenAI-compatible ORCH endpoint.
- `ORCH_MODEL`: local ORCH model id.
- `MODEL_API_KEY`: local LM Studio token.
- `DB_PATH`: optional persistence for planner artifacts if needed later.
- `SEND_MODE`: governs any downstream side-effect execution, not read-only planning.

## Failure Modes

- If no local ORCH model is configured, do not set `RUN_LIVE=1`; the offline fake planner remains available.
- Planner input must not include raw untrusted content.
- Planner failures should degrade to an omitted recommendation section, not block the whole brief.
