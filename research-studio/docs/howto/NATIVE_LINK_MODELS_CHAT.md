# How to choose a model, link a project to KiroCrew and use native mentor chat

Inside KiroCrew, Research Studio can do two things the standalone controller cannot: it can let you pick one of the models your KiroCrew advertises for a bounded run, and it can link a project to a real KiroCrew folder and mentor session that you chat with in a side panel. This guide covers both. Allow about 10 minutes. You need the app installed in KiroCrew with a working model backend; every model call is planned and approved separately, so choosing a model starts nothing by itself.

**Native chat is not file-isolated. Do not paste private data into it, and do not use it for private project records.**

## Goal

Pick the right model for a planned run, create a native project link once, and use the mentor conversation for public or synthetic orientation only.

## Before you start

- Open Research Studio from **Apps** in KiroCrew. In the standalone controller the model list offers only **Auto — Kiro chooses per task** and native links are refused.
- The `rs-mentor` agent that ships with the app must be installed. The link refuses rather than falling back to a default agent.
- Read the warning the app shows beside the native controls: "Native mentor chat may access local private files even after a simple greeting. There is no verified per-agent file isolation: Research Studio writes a deny for Claude built-in file, shell and web tools into each linked project folder, but no live host has confirmed that it holds. Public or synthetic prompts do not isolate local files. Use the Studio controls for private project work and approvals."

## Steps

### Choose a model for a run

1. Open a model-backed action, for example **Ask the mentor to evaluate** under **Your attempt** in **Learn by doing**. Its dialog is **Choose a configured mentor model**.
2. The model field shows **Loading available models…** while the app reads KiroCrew's `/api/models` list, then lists the advertised models plus **Auto — Kiro chooses per task**.
3. The model picker lists the models your KiroCrew advertises; check which one is selected before you approve. Auto lets Kiro choose per task; it is not the host default, and no choice grants provider access.
4. If your model is missing, choose **Refresh model list**.
5. For mentor feedback, set **Maximum output tokens for this call (1,000–16,000)**, then choose **Review mentor plan**.
6. In **Approve this exact run?** read the action, destinations, validity and exact inputs, tick the acknowledgement and choose **Approve and start**.

The same picker appears as **Model for this draft**, **Model for this triage**, **Model for this run**, **Model for this campaign** and **Model for this comparison** in the other model-backed dialogs.

### Create the native project link

1. Set **Working mode** to **Learn by doing** or **Assisted research** and open **Learn by doing**. (In **Autonomous research** this card is not shown.)
2. Find the **Native supervision** card on the right and read the warning above its button.
3. Choose **Create native project link**. Studio creates, or reuses, a **Research Studio** folder in your KiroCrew sessions, a folder for this project and a session named `rs-<project-id>` using `rs-mentor`. Unrelated folders are left alone.
4. A notice says "Native project link saved. Open it from Sessions or this button." The card now shows the session key, and the button becomes **Open native mentor session**.

### Use the native mentor conversation

1. Choose **Open native mentor session**. A **Native research conversation** panel opens beside the Studio, with the warning repeated at the top.
2. Ask about a method, a next step or how to use a control. Use public or synthetic examples only.
3. Messages do not save attempts, approvals, evidence or manuscript revisions. Do that work with the Studio controls.
4. Choose **Close conversation**, or press Escape, to close the panel. The session stays in KiroCrew Sessions.

## What you should see

- A run dialog's submit button stays disabled until a listed model is selected.
- Once the project is linked, **Open native mentor session** only opens the existing session; it does not create another.
- Renaming the project in Studio does not rename its native folder.

## Common errors and fixes

- **"Models unavailable"** with **"KiroCrew returned no selectable models. Check the configured backend, then retry."** -- fix the backend in KiroCrew, then choose **Retry model list**.
- **"Could not load the KiroCrew model list: …"** -- the dashboard session may have expired. Reload KiroCrew, then **Retry model list**.
- **"Native sessions require an authenticated KiroCrew connection."** -- you are in the standalone controller, or the dashboard session lapsed. Open the app inside KiroCrew.
- **"App-owned mentor is not available; default-agent fallback refused."** -- reinstall or re-enable the app so `rs-mentor` is installed, then link again.
- **"A top-level Research Studio folder already exists but is not a clean, unbound team folder. Inspect it before another create."** -- inspect that folder in KiroCrew Sessions. Do not delete it on a guess.
- **"The native conversation could not render. …"** -- open the linked session from KiroCrew Sessions and check the host SDK version. Your Studio records are unchanged.
- **The run finished without feedback** -- a failed model call is not feedback. Check the selected model and plan again.

## Where to go next

- [Mentor and human review](MENTOR_AND_HUMAN_REVIEW.md) for what to do with mentor feedback.
- [Working modes](WORKING_MODES.md) for what each mode shows.
- [KiroCrew wiring](../KIROCREW_WIRING.md), section "Native folders and sessions".
- [Host smoke test](../HOST_SMOKE_TEST.md) to verify the link on your installation.

<!-- Verified against: ui/app.mjs:165-201,236,246,266-268,416,436,597; ui/index.mjs:6,10-44; ui/presentation.mjs:7; backend/native.py:47-120; backend/api.py:187; docs/KIROCREW_WIRING.md:47-49,70-78; docs/GUI_GUIDE.md:27-31 (Research Studio 0.5.1) -->
