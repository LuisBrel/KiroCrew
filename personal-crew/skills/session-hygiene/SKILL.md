---
name: session-hygiene
description: >-
  Keep Personal Crew chats out of the top-level chat list without destroying useful
  history: file idle personal-assistant sessions under Personal/Archive/Assistant
  runs, keep the Conductor as the single front door, and close only exact empty or
  owner-approved finished chats.
---

# Personal Crew session hygiene

Use this skill only when Luis asks to organize, archive or close Personal Crew
chats.

## Default layout

- `Personal/Conductor`: the single user-facing front door.
- `Personal/personal-assistant`: optional direct specialist access.
- `Personal/travel-agent`: the travel app folder.
- `Personal/travel-agent/<YYYY-MM>-<origin>-<destination>`: the one folder for each
  trip and every travel-agent chat about it.
- `Personal/travel-agent/Unsorted`: a travel chat awaiting enough intake to name
  its trip folder.
- `Personal/finance-analyst`: optional direct access, allowed only on the exact
  local Qwen model.
- `Personal/Archive/Assistant runs`: completed canaries, acceptance runs and other
  idle personal-assistant chats that should stay recoverable.

Conductor background workers are ephemeral. They must not create sidebar chats.
Finance reviews use the loopback `finance.py review-local` command rather than a
background chat or generic subagent. A direct finance chat needs an explicit owner
request and a verified local-model selection.

## Safe cleanup

1. Call `list_sessions` and read `chat_folder_tree`. Record the exact key, agent, title, folder, message count,
   running/stopping/approval state and last activity.
2. Never touch a running, queued, awaiting-input, approval-pending, linked or
   actively owned session.
3. Rename vague `New Session…` rows to a concrete purpose derived from their key or
   verified content. Do not invent a purpose from appearance alone.
4. Move each travel-agent session into its matching trip folder under
   `Personal/travel-agent/`. Move other idle Personal Crew sessions into the
   matching archive folder. Preserve transcripts; moving is the default.
5. Close a session only when it is empty, or Luis explicitly named that exact
   session for closing. Do not turn “organize my chats” into blanket deletion.
6. Re-read the folder tree and affected slots after each batch and report exactly
   what moved, what remained protected and what, if anything, was closed.

## Boundaries

- This skill never manages a non-Personal-Crew agent unless Luis explicitly names it.
- Host session protections still apply. An app-scoped background session cannot
  read or mutate an arbitrary user session.
- A folder move is not archive storage by itself; it removes clutter from the main
  view while preserving the conversation.
- Never use a token, folder-store file or shell workaround to bypass ownership,
  linked-session or approval refusals.
