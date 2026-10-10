# How to look up metadata in Crossref and record correction or retraction status

Crossref search finds bibliographic records (title, DOI, publisher) for your question and saves them as metadata-only sources. It is Research Studio's only call to a service outside your machine, so it is off unless the operator opts in, and each search runs only after you approve its exact plan. It takes about 5 minutes, needs network access, and needs no model or KiroCrew account. Recording a correction or retraction status is a separate, manual step that needs no network.

> This lookup is off by default: it runs only when the operator opts in (see **Before you start**), and each search still needs your approval. If **Search Crossref metadata** is missing from **Evidence**, the lookup has been removed from your release.

## Goal

Turn a search query into source records labelled as metadata only, then record what you checked about each source's correction or retraction status.

## Before you start

- A project is open. The search query defaults to its research question.
- The operator has set `RESEARCH_STUDIO_ALLOW_CROSSREF=1` in the environment of the process that runs Research Studio (the KiroCrew gateway, or the standalone controller), before that process started. A model, an agent or a project record cannot turn it on.
- No job is active in the project. Recording a source status is refused while work is running.

## Steps

### Search

1. Open **Evidence**. Under **Record an inspected source**, choose **Search Crossref metadata**.
2. In **Search bibliographic metadata**, edit the **Search query** and set **Maximum results** (1 to 20; the default is 10).
3. Choose **Review network request**. Nothing is sent yet.
4. Read the approval dialog, **Approve this exact run?** **Destinations** reads "Crossref: approved query". **Validity** shows the scope revision and the expiry, 30 minutes after planning. Open **Review the exact inputs and limits** to see the exact query.
5. Tick the acknowledgement and choose **Approve and start**. The app switches to **Research runs**, where the run card shows its status and output records.
6. Back in **Evidence**, each result appears under **Sources and claims** with the access badge `metadata`. Its stored limitation reads "Bibliographic discovery only; source content and claim support not verified."

### Record correction or retraction status

1. Check the publisher's official notice for the work yourself. A Crossref result is saved with retraction status "not independently checked", and the app does not check it for you.
2. On the source card, choose **Record correction / retraction status**.
3. In **Review source status**, set **Current reviewed status** to **Marked retracted / unreliable** or **Not currently marked retracted**.
4. Under **Official notice or evidence you checked**, say what you looked at and when (at least 10 characters). Choose **Save source status**.
5. A retracted source now shows the badge **Marked retracted**.

## What you should see

- New source records with access `metadata`, a DOI link, and location "Crossref metadata API".
- After a status change, the earlier source version is kept. The change raises the project's scope revision, so learning gates after checkpoint 1 and any outstanding approvals become stale and must be redone.
- In **Manuscript**, **Check provenance links** warns "A claim links to metadata-only evidence." and "A claim links to a source marked retracted." where they apply.

## Common errors and fixes

- **Crossref is off: Research Studio makes no external calls unless the operator sets RESEARCH_STUDIO_ALLOW_CROSSREF=1 before starting it. Record sources by hand instead.** -- The opt-in is not set. Ask the operator, or record the source by hand under **Record an inspected source**.
- **Metadata service unavailable; no fabricated or stale fallback was used.** -- The run card shows this when Crossref could not be reached after retries. Check your network and plan again.
- **The run fails with "Crossref returned HTTP" and a status code** -- Crossref refused the request. Wait, then plan a new search.
- **Metadata response could not be parsed.** or **Metadata response exceeds the limit.** -- Narrow the query or lower **Maximum results**.
- **The plan expired.** -- More than 30 minutes passed before approval. Plan again.
- **Project scope or mode changed; create another plan.** -- You changed the project (for example, saved a source status) after planning. Plan again.
- **Pause or cancel active work first.** -- A job is running. Wait for it, or pause or cancel it in **Research runs**, then save the status.

## Where to go next

- Import a document you have rights to and quote it: [IMPORT_DOCUMENTS_PASSAGES.md](IMPORT_DOCUMENTS_PASSAGES.md).
- Screen the sources you found: [SCREENING_CLAIM_SUPPORT.md](SCREENING_CLAIM_SUPPORT.md).
- A synthesis workflow can also search Crossref when the opt-in is on: [CAMPAIGNS_SYNTHESIS.md](CAMPAIGNS_SYNTHESIS.md).
- The basic evidence step: [../TUTORIAL.md](../TUTORIAL.md). Network and privacy limits: [../KNOWN_LIMITATIONS.md](../KNOWN_LIMITATIONS.md).

<!-- Verified against: ui/app.mjs:248,428-429,435,525-526,533; ui/presentation.mjs:311-322; backend/providers.py:141-191; backend/planning.py:57-59,119-123; backend/jobs.py:142-145; backend/engine.py:150-169,255-262; backend/exports.py:29-35; backend/admission.py:31-35 (Research Studio 0.5.1) -->
