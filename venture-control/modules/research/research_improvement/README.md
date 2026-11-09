# General Research, external experiment storage and retained evidence

This component extends existing Venture Research. It is not another app, dashboard,
scheduler, native artifact database or approval service. General research includes
literature, explanation, method learning, comparisons, replication and experiments
across user-selected domains; AI/RSI is one specialization. Native KiroCrew remains
the execution/permission authority. Only the learner confirms assessed learner progress; no agent awards it.

## Code and ownership

- replay.py compares three fixed policies on recorded trees, retrospectively. It
  is not Dream-RSI code, a learned optimizer or prediction of unrecorded outcomes.
- model_cycle.py describes the fixed synthetic model study. Bare invocation is a
  read-only preview; direct CLI --execute is retired in favor of managed_cycle.py.
- backends/tiny_context.py is a byte-identical owner-authorized import from Neural
  Rule Packing Lab. No second checkout is needed for this small reference. It is
  a 5,984-parameter CPU next-token MLP, not a pretrained language model.
- storage.py owns external data layout, capacity, leases, evidence and retention.
- telemetry.py samples owned CPU/RSS/I/O, RAM/storage and optional NVIDIA counters.
- reporting.py renders sealed comparison/resource/timeline HTML, CSV and JSON;
  source_hygiene.py checks staged component paths for heavy/runtime source pollution.
- exact_answer.py adapts AirMLX's public 20-case whole-answer smoke evaluator. It
  is a format-sensitive development check, not a held-out general benchmark.
- publication.py remains an owner-admitted Artifact/Knowledge adapter with native
  ports tested as doubles. The actual native connection is not installed here.

See licences/attribution in licenses/ and repository-root
[component-provenance.json](../../../../docs/consolidation/component-provenance.json).
The small imports do not replace protected architectures, governance, legacy MLX
runtimes, upstream tests or unique research histories. Those repositories must remain.

## Data belongs outside source

Source/tests/plans/docs and compact reviewed evidence stay in Git. Heavy datasets,
checkpoints, raw telemetry, logs, caches, media and generated reports stay in an
owner-initialized external directory. `.gitignore` inside a checkout is not sufficient.
The managed CLI automatically excludes the complete current apps checkout as well
as each supplied source root. No existing user files are moved or cleaned on setup.

```text
kirocrew_apps/venture-control/modules/research/research_improvement/   source only
<external-runtime-root>/
  store.json, reservations.json                   private policy / capacity
  runs/<run-id>/record.json                       scope, state, pins
               data/                             datasets, jobs, checkpoints
               telemetry/                        samples and summaries
               manifest.json                     sealed identities and usage
               timeline.json                     UTC hash-linked events
               exports/                          content-addressed reports
  quarantine/<reviewed-plan-hash>/                exact selected heavy files
```

Metadata does not supply native authorization or a replacement task identity.
The demonstration's native task/artifact IDs remain null. There is no daemon,
automatic cleanup, credential discovery, cloud bucket or unattended training job.

## Setup and bounded execution

Use an existing reviewed environment. Tested: Python 3.13.5, Torch 2.10.0+cpu,
safetensors 0.7.0, psutil 7.2.2 on Linux/POSIX. fcntl locks are required; Windows
is unsupported, Apple/GPU qualification is not implied. Dependencies and models
are not installed or downloaded by the scripts.

Set SOURCE to the real apps source root and DATA to a fresh external directory.
Repeat --source-root for other actual checkouts. Initialization refuses adoption
of existing directories, source overlap, a Git ancestor, symlinks and bad limits.
The numeric values below are reference defaults, not machine-specific advice.

```bash
python venture-control/modules/research/research_improvement/managed_cycle.py init \
  --source-root "${SOURCE:?actual source checkout}" \
  --storage-root "${DATA:?new external experiment directory}" \
  --max-bytes 8589934592 --max-run-bytes 2147483648 --min-free-bytes 2147483648
python venture-control/modules/research/research_improvement/model_cycle.py
python venture-control/modules/research/research_improvement/managed_cycle.py run \
  --storage-root "$DATA" --run-id reviewed-study --max-jobs 3
```

After a paused invocation, repeat run with --resume. Source, Python/package
versions, storage/observation policy, scope, protocol, datasets and prior results
must match. Completed jobs are verified, not retrained. A failed/interrupted job
requires inspection, not deleting its marker or silently retrying. The recover
action only releases a stale reservation after a free lease check and records
failure; it does not kill unrelated processes or repair evidence.

```bash
python venture-control/modules/research/research_improvement/managed_cycle.py seal --storage-root "$DATA" --run-id reviewed-study
python venture-control/modules/research/research_improvement/managed_cycle.py report --storage-root "$DATA" --run-id reviewed-study
python venture-control/modules/research/research_improvement/managed_cycle.py status --storage-root "$DATA"
```

Sealing binds study files, raw/summary telemetry, source scope, measured storage
and the timeline prefix. Later retention events extend the chain. Sealed runs are
not reopened for execution; corrections use new run IDs. Report export verifies
these identities. Repeating an unchanged export leaves all files and modification
times unchanged; sealed usage prevents a recursive report-growth loop.

## Capacity, measurements and limits

Admission reserves the full run maximum against store capacity and free space,
conservatively including existing reservations. Monitoring checks logical/allocated
bytes, entry count, filesystem headroom, run usage, sampled process-tree RSS, RAM
headroom including visible cgroup-v2 limits, and finite job time. Metadata and
telemetry are bounded. Failure stops the owned child process and retains evidence.

Defaults: 8 GiB store, 2 GiB run, 2 GiB free-disk floor, 20,000 entries, 250 ms
sampling, 2 GiB sampled process-tree RSS and 256 MiB effective free RAM. Adjust
explicitly for the approved machine and workload. These are sampled safeguards,
NOT hard filesystem, RAM or VRAM limits. Fast allocation may overshoot between
samples. Untrusted/large work requires OS/container/cgroup/storage enforcement.

Recorded metrics include UTC and elapsed time; observed CPU time/percent; RSS,
threads, supported I/O counters, RAM/cgroup headroom, swap; logical/allocated disk
usage; model quality/NLL/retention; checkpoint hashes/size/reload parity; and warm
next-token forward latency. Optional --gpu-metrics uses NVML when available.
Device-wide GPU utilization, VRAM and board power are labelled device-wide, not
exclusive job consumption. Owned-process VRAM is separately nullable. Short-lived
processes or spikes can be missed; summed RSS can double-count shared pages.

Unavailable metrics are not zero. No actual NVIDIA/MLX experiment, in-worker
allocator peaks, generation throughput, thermal/energy efficiency or cloud billing
was measured here. Apple unified memory is not separate discrete VRAM. A required
unavailable metric blocks its dependent claim, not unrelated qualitative research.
Use the [metric-plan template](../templates/research/metrics-contract.json) to
predeclare units, method, scope, coverage and uncertainty. Do not promise every
conceivable metric or infer energy/SSD traffic from timing and cache-hit proxies.

## Retention: preview, quarantine, restore or purge

Default retention protects everything. The model helper pins baseline/finalist
checkpoints and marks only rejected tensors reclaimable. Reports, methods, plans,
metrics, timelines and checkpoint identity manifests survive. Prune plans require
sealed inactive runs at least 14 days old by default; the CLI has no age bypass.

```bash
python venture-control/modules/research/research_improvement/managed_cycle.py prune-plan \
  --storage-root "$DATA" --run-id reviewed-study
python venture-control/modules/research/research_improvement/managed_cycle.py quarantine \
  --storage-root "$DATA" --plan "$REVIEWED_PLAN" --confirm-digest "$EXACT_PLAN_SHA256"
```

Review and save the returned exact plan before using it. Quarantine only moves
selected files, reclaiming zero bytes. Before purge, an intact complete quarantine
can be restored without overwriting later files or unsealing its source run:

```bash
python venture-control/modules/research/research_improvement/managed_cycle.py restore-plan \
  --storage-root "$DATA" --quarantine-id "$QUARANTINE_ID"
python venture-control/modules/research/research_improvement/managed_cycle.py restore \
  --storage-root "$DATA" --plan "$REVIEWED_RESTORE_PLAN" --confirm-digest "$EXACT_RESTORE_SHA256"
```

Alternatively, after the default seven-day grace period, obtain and separately
confirm a permanent-purge plan:

```bash
python venture-control/modules/research/research_improvement/managed_cycle.py purge-plan \
  --storage-root "$DATA" --quarantine-id "$QUARANTINE_ID"
python venture-control/modules/research/research_improvement/managed_cycle.py purge \
  --storage-root "$DATA" --plan "$REVIEWED_PURGE_PLAN" --confirm-digest "$EXACT_PURGE_SHA256"
```

Deletion uses exact files, not recursive directory removal. Intent/progress and
metadata survive. Interrupted quarantine, restore or purge requires inspection;
there is no complete automatic crash-reconciliation service. Local digest
confirmation is not authenticated native approval. A permitted native owner route
must supply that boundary. Hash chains are integrity checks, not protection
against an actor who can rewrite all data and all its hashes. Cross-study dataset/
checkpoint dependency retention is still future work; do not prune shared inputs.

## Useful reports, papers and native versions

HTML/CSV/JSON exports contain comparisons, methods/protocol identities, measured
resources and chronology. Escaped HTML has no scripts or remote resources; CSV
text is protected against formula prefixes. Reports use sealed inputs, bounded
writes and content-addressed filenames. They are static artifacts, not another
dashboard. Latest local proposal files have no native slug or version.

Use the [paper/article template](../templates/research/document.md) for literature,
experiments, negative results, method explanations and changed claims. Native
artifact_save/update/get/versions/revert provides actual persistent document history
once admitted; retain returned references and exact readback. Do not invent
version numbers or copy documents into a second artifact store. The local export
and publication tests do not prove live KiroCrew persistence.

Only reviewed minimized findings should enter Knowledge. Protected evaluation
answers and private journals/client/learner records do not enter shared retrieval
to bypass access restrictions. Namespace/source filters alone are not privacy ACLs.
Papers and graph references support reasoning; updating model weights requires an
explicitly approved training dataset/job/checkpoint/evaluation, not ingestion alone.

## Verification and continuation

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q venture-control/modules/research/research_improvement/tests
python venture-control/modules/research/research_improvement/source_hygiene.py --repo "$PWD"
```

The final component suite passed 244 tests, zero skipped. A fresh 24-job synthetic
CPU study completed externally with 273 samples, 59 timeline events, sealed
122 data files and 48 telemetry files. Unchanged re-export produced no file growth.
Static reports passed five Chromium viewport checks. GPU tests use doubles; no
native host or full upstream repository suite was tested. The explicit staged
source-hygiene check does not install a hook, enable Actions or scan all secrets.

Current evidence and limits:
[release verification](../../../../docs/consolidation/RELEASE_VERIFICATION_20260919.md),
[v3 measurements](../../../../docs/consolidation/storage-release-v3.json),
[repository review](../../../../docs/consolidation/REPOSITORY_REVIEW.md), and
[handoff](../../../../docs/consolidation/RESEARCH_STORAGE_HANDOFF.md).
Prior v2 results remain historical. Full native task/artifact/Knowledge admission,
GPU/MLX instrumentation, stronger OS limits, complete source migration and the
single Venture dashboard release remain separate acceptance work.
