# How to pause, resume, cancel and recover a research run

Every planned run in **Research runs** can be paused at a safe step, resumed, or cancelled. When the app cannot tell whether work really stopped, it marks the run `interrupted` and blocks new work until you check and record what happened. Each action takes a minute; checking a native run or container takes longer. No model is needed to control a run.

## Goal

Stop or continue a run deliberately, and never treat a run as stopped before you have checked the host operation yourself.

## Before you start

- Open **Research runs**. Each run card shows its status badge, reserved model calls, seconds recorded, output records and **Native run IDs**.
- Know what the statuses mean: `pausing` and `cancelling` are requests still in progress; `interrupted` means the outcome is uncertain.

## Steps

### Pause and resume

1. Choose **Pause after current step**. The status becomes `pausing`; the run stops at the next safe step boundary, then shows `paused`.
2. To continue, choose **Resume approved run**. The app re-checks the scope, mode and executor before it queues the run again. Completed steps are not repeated.

### Cancel

1. Choose **Cancel**. The status becomes `cancelling` while the app stops the work it owns.
2. Wait for the final status. `cancelled` means the app stopped it; `interrupted` means it could not confirm the stop.

### Resolve an uncertain outcome

1. On an `interrupted` run, read the error banner and copy the **Native run IDs** (or the Docker container name in the error).
2. Check the host yourself: the native workflow in KiroCrew, or `docker container ls --all` for a container. Do not acknowledge "stopped" before that check.
3. Choose **Resolve uncertain execution**. In the dialog, write **What did you check, and what established that the work stopped?** (at least 20 characters).
4. Tick **I verified that the prior work is no longer executing.** and choose **Record resolution**. The card shows **Operator confirmed stopped**.
5. An interrupted run cannot resume. Plan a new run if you still need the work.

## What you should see

- Disabled buttons explain why, for example "Unavailable while this run is paused: Pause."
- Changing the working mode neither starts nor cancels existing runs.
- The resolution is recorded as your attestation, not as an automatic probe.

## Common errors and fixes

- **"Only active jobs can be paused."** — only a queued or running run can be paused.
- **"Only a cleanly paused job can resume. Interrupted/ambiguous work requires a new explicit plan after inspection."** — resolve it, then plan again.
- **"Scope changed while paused; create a new plan."** — you saved a protocol or other scope change; plan again.
- **"Controller restarted. Inspect recorded native run IDs before creating new work. No replay occurred."** — the controller restarted mid-run; resolve as above.
- **"Inspect and resolve interrupted work before starting or resuming another job in this project."** — resolve the interrupted run first.
- **"Confirm that the remote or prior work has stopped."** — tick the confirmation box.

## Where to go next

- [Campaigns and synthesis](CAMPAIGNS_SYNTHESIS.md) · [Docker experiment](DOCKER_EXPERIMENT.md)
- [History and activity](HISTORY_ACTIVITY_REFERENCE.md) · [GUI guide](../GUI_GUIDE.md) · [Known limitations](../KNOWN_LIMITATIONS.md)

<!-- Verified against: ui/app.mjs:36,40,251,430,527,594,615; backend/jobs.py:26,65-94,251; backend/admission.py:8-29; backend/engine.py:173-179; docs/GUI_GUIDE.md:53 (Research Studio 0.5.1) -->
