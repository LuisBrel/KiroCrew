# Research storage release: final verification — 2026-09-19

This is the latest verification record for the external-storage/general-Research
change. It supersedes the earlier preparation's test/runtime summary, not the
scientific history. storage-resource-v2.json remains historical; current final
measurements and source identities are in storage-release-v3.json.

## Completed source and reference execution

The existing Research lead/skill now explicitly cover general investigation and
method learning. The tiny synthetic worker is imported exactly into kirocrew_apps;
its separate model-repository checkout is no longer needed for this reference.
AirMLX's public whole-answer smoke scorer is adapted with licence/provenance.
No separate application, dashboard, runner service or native authority was added.

New managed execution refuses source/data overlap, reserves finite capacity,
checks disk/RAM and sampled process metrics, retains failures, and seals output,
telemetry, source identities and timelines. Baselines/finalists stay pinned.
Cleanup is an exact-plan quarantine followed by a separately confirmed purge after
a grace period. Intact completed quarantines can now be restored through a new
exact-digest plan; restoration does not overwrite newer work or unseal a run.
Partial purge/restore attempts retain intent and progress, stop, and require
inspection. They are not silently retried or claimed atomic.

The release review reproduced and fixed two genuine defects in the prepared code:
report hashes changed on every export because they included live store usage;
and a runner check covered only its component folder, not the complete app source.
Reports now use sealed usage and do not rewrite or add files when unchanged.
The actual app source boundary is included automatically at store initialization
and checked again before dispatch. Additional changes include exclusive directory
creation, observer setup cleanup, safe CSV text, pre-write export budgets, and an
explicit source-hygiene checker for staged experiment files. It is not an installed
Git hook or a full secret scanner.

The general document and metric-plan templates in venture-research/templates/research
cover questions, methods, evidence, comparisons, limitations, learning applications,
review/revision/retraction and required/unavailable metrics. They create no customer
facts, research claims or native artifact identities.

## Actual evidence

- 244 tests passed, zero skipped, in 2.19 seconds on the final complete component run.
- A fresh 24-process CPU study completed with 273 resource samples and 59 timeline
  events. The observed process CPU-time lower bound was 59.24 seconds; total worker
  process wall time including startup was 63.0665 seconds, excluding operator pauses.
- Peak sampled summed RSS was 328,507,392 bytes. It is not a GPU-memory measurement
  or a hard-allocation peak. Store usage at seal was 1,408,339 logical bytes.
- 122 data files and 48 telemetry files were sealed. Six baseline/finalist tensor
  files were pinned; three rejected checkpoints were explicitly reclaimable later.
  The fresh run produced zero age-eligible prune candidates. No user file was removed.
- Re-exporting the completed real report changed no files, hashes or modification
  times. HTML/CSV/JSON outputs remained outside the source checkout.
- Chromium 144.0.7559.96 displayed the static report at widths 320, 390, 768, 1440
  and 2560 without page overflow, script errors or network requests. This validates
  the exported report, not the KiroCrew dashboard or native Artifact renderer.

The earlier 215-test prepared suite also passed before hardening. Its count is
not added to 244. The same synthetic model benchmark was repeated to validate
execution/storage plumbing, not to claim an independent scientific replication.
The target gain again measured 0.20703125 absolute with maximum retention loss
0.0078125; it still does not establish general RSI, causal replay benefit, or
useful language-model quality. No protected baseline was promoted.

## Reproduce

From the complete reviewed apps checkout and its existing reviewed environment:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q venture-research/research_improvement/tests
python venture-research/research_improvement/source_hygiene.py --repo "$PWD"
```

Use the component README's init/run/resume/seal/report commands with a fresh owner
chosen external data directory. Do not use old repo-local output examples. The
runner now pins its storage policy and Python/package environment in its scope;
changing those means a new run or an explicit separately reviewed migration.

The tests here used reconstructed, hash-matched component files from the prepared
GitHub tree plus the reviewed fixes. This was not a complete local checkout or a
full upstream/model/apps repository suite. No downloads or credential discovery
were used to substitute for missing dependencies. The installed system Chromium
was used after Playwright's bundled executable was found absent.

## Remaining boundaries

Native task/agent admission and Artifact/Knowledge publication remain unbound in
this session; IDs remain null. No native graph or artifact was written. Browsing
permissions in the portable Research manifest remain unchanged. GPU provider
behavior is tested with doubles, not a real NVIDIA job; MLX allocator probes and
Apple hardware qualification remain pending. Sampled limits are not OS/cgroup/
filesystem enforcement. Large untrusted workloads need those stronger boundaries,
protected evaluation and cross-study dependency retention before admission.

Repository inspection remains selected source plus structure/lineage review, not
a line-by-line review of every historical file. Neural Rule Packing Lab and AirMLX
are not safe to delete. AI-Venture's main contains one initial commit and only
.gitattributes; its content is preserved, but external integrations/local work and
restore-tested backup still need review before retirement. No repo/ref was deleted.

Use REPOSITORY_REVIEW.md and RESEARCH_STORAGE_HANDOFF.md for component mapping and
remaining migration gates; the root README retains all older Venture rollout gaps.
Actions, protected model source, app manifests, permissions and schedules were not
changed. Source publication is not live deployment or scientific promotion.

Primary implementation references checked:
- https://psutil.readthedocs.io/stable/
- https://docs.nvidia.com/deploy/nvml-api/api/group__nvmlDeviceQueries.html
- https://ml-explore.github.io/mlx/build/html/python/_autosummary/mlx.core.get_active_memory.html
- https://ml-explore.github.io/mlx/build/html/python/_autosummary/mlx.core.get_peak_memory.html
- https://docs.github.com/en/repositories/archiving-a-github-repository/backing-up-a-repository

KiroCrew's current Artifacts specification was read directly: native save/get/
update/version/revert already provides document history. Do not add a second
artifact database or bypass its owner/session middleware.
