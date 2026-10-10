# How to run approved custom code in a Docker container

A container experiment runs Python code you wrote and reviewed inside a local Docker image, with no network, no host mounts and a read-only root. It takes about 10 minutes once Docker and an image are ready. It needs no model and no KiroCrew; it does need the Docker CLI on the machine running the controller. The app never falls back to running your code outside Docker.

## Goal

Plan one bounded container run, approve its exact code and limits, and get an execution record you can link to a claim.

## Before you start

- Install Docker separately. Research Studio does not install it, and the Docker CLI is not installed on this host, so on this machine the run stops with a clear refusal (see below).
- Have an image already present locally, and know its immutable ID in the form `sha256:` followed by 64 hex characters. Find it with `docker image inspect <image> --format "{{.Id}}"`. No pull is performed.
- The image must not declare `VOLUME`s and must provide `python`.
- Save your protocol in **Methods** first. A later protocol revision makes pending approvals stale.

## Steps

1. Open **Experiments**. Under **Approved custom code**, choose **Prepare a container experiment**.
2. In **Isolated custom experiment**, fill in:
   - **Exact local Docker image ID (sha256:…)** — the full ID, not a tag.
   - **Execution timeout (1–120 seconds)** — default 30.
   - **Python source — review before approval** — replace the placeholder with your experiment. Print your results to standard output.
3. Choose **Review exact code and limits**.
4. Read **Approve this exact run?**: the action, its destinations, the validity (scope revision and expiry) and, under **Review the exact inputs and limits**, the exact code, image and timeout.
5. Tick the acknowledgement and choose **Approve and start**. The app switches to **Research runs**.
6. When the run finishes, open **Experiments** again. The record appears under **Execution records** with its status, the image ID and the code's SHA-256. Choose **Inspect complete execution** to read the full output.
7. To use the result, link it from **Evidence** with **Link a claim to evidence**, and state its limitations.

## What you should see

- A record whose status is `completed` (exit code 0) or `failed` (non-zero exit), never a silent success.
- The isolation note on the record: no mounts or network, read-only root, unprivileged UID, bounded resources. The container runs with 512 MB memory, one CPU and 64 processes at most.
- After every run the app removes the container and checks it is gone before it reports the outcome.

## Common errors and fixes

- **"Docker is not installed. No host-execution fallback is permitted."** — install the Docker CLI on the controller's machine; nothing ran.
- **"Use a locally present immutable Docker image ID. No pull is performed."** — enter `sha256:` plus 64 lowercase hex characters, not a tag such as `python:3.12`.
- **"The exact approved image is not available locally. Pull/install it separately after reviewing its source."** — pull or build the image yourself, re-check its ID, then plan again.
- **"Image-declared volumes are not permitted. Select an image without VOLUME declarations."** — choose or build an image without `VOLUME`.
- **"Execution exceeded its approved time limit."** — plan again with a longer timeout (120 seconds at most) or less work.
- **Could not confirm removal of container …** — the run becomes uncertain, not stopped. Check Docker yourself, then follow [Run control and recovery](RUN_CONTROL_RECOVERY.md).

## Where to go next

- [Run control and recovery](RUN_CONTROL_RECOVERY.md)
- [Tutorial: your first project](../TUTORIAL.md), step 6, to turn the record into a claim
- [GUI guide](../GUI_GUIDE.md) · [Known limitations](../KNOWN_LIMITATIONS.md)

<!-- Verified against: ui/app.mjs:250,428,435,529-530; backend/planning.py:54-56; backend/execution.py:34,53-79; backend/jobs.py:140,251 (Research Studio 0.5.1) -->
