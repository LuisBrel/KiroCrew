# Research/storage continuation handoff — 2026-09-19

## Authority and immediate state

Read AGENTS.md and the current root README. This update supersedes older guidance
that required the separate model repository to run the tiny reference backend or
put heavy experiment output inside an ignored source-tree folder. The user now
explicitly requests external runtime storage. No existing files were auto-moved.

The single existing Research role is now explicitly general-purpose: literature,
method learning, explanation, replication and experimental work, with product and
AI/RSI research as specializations. Name/model/tools remain the same and tools are
still empty by default. No manifest/API/MCP/spawn permission was expanded.

## Source changed in this release

venture-research/research_improvement: bundled tiny backend; managed_cycle entry;
external storage/retention; sampled process/GPU interface; sealed reports and
comparison exports; adapted AirMLX exact-answer smoke; tests and attribution.
The original replay/publication behavior is retained. model_cycle accepts an
observer for the managed path; raw CLI --execute is retired rather than silently
bypassing quotas. No protected upstream model or governance source was edited.

Native KiroCrew Tasks, Artifacts, Knowledge and approval remain canonical. Local
run state is data ownership/retention only. No native task/artifact/graph was created;
no scheduled process remains active after this work. Native GPU/memory admission
and host identities still require an authorized connected computer.

## Reproduction and measurable evidence

Use the component README commands with an actual fresh external root and a pinned
reviewed environment. The demonstrated run uses synthetic data only. Read
storage-resource-v2.json for exact source hashes, 24 worker jobs, CPU/RSS samples,
scientific result, exported report identity and clear unsupported metric status.
Evidence and metadata remain outside source; only compact reviewed summaries enter
Git. Do not copy benchmark timings between hardware/runtime versions.

Run `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q
venture-research/research_improvement/tests` from the apps checkout. The current
suite includes previous replay/model/publication tests plus storage, telemetry,
reporting, role-scope and adapted scorer tests. Old historical counts are not added
to new counts. CPU runtime checks are real; NVIDIA tests use provider doubles;
MLX/GPU results and full upstream repository regressions remain unclaimed.

## Next code improvements before large/untrusted jobs

Native owner route/task binding; OS-enforced resource caps; hidden evaluation
mounts; robust process-group isolation; hardware-specific in-worker CUDA/MLX peaks;
per-sample bounded model-quality metrics; complete crash-recovery/reconciliation
for interrupted quarantine; data dependency/pin graphs spanning multiple studies;
remote object retention/versioning policies only after explicit provider approval.
Do not treat current sampled checks or local hash chains as adversarial enforcement.

The store can manage general completed study files, but model_cycle is still a
fixed synthetic model benchmark. Other experiments should reuse storage/observer
interfaces under an existing admitted native task, not gain arbitrary shell/model
loading through a new app. Use per-domain metrics and source/evaluator contracts.
Do not turn the public AirMLX smoke cases into a held-out research benchmark.

## Retirement is not finished

Read REPOSITORY_REVIEW.md and component-provenance.json. Only two small capabilities
were imported/adapted. Neural Rule Packing Lab's integration branch has 475 unique
commits ahead of its main and one behind; AirMLX's research and legacy branches
serve different preserved purposes. Neither repository is safe to delete. The
AI-Venture placeholder has only .gitattributes and no observed issues/releases;
check uninspected tags, integrations and local work, back it up, then let the owner
choose archive/delete. No destructive action is authorized by this document.

Do not re-enable Actions to satisfy an old migration checklist. Preserve licences,
full branch/metadata/LFS/asset backups and scientific reproducibility before moving
larger source trees or declaring retirement. A recorded commit hash alone is not
an archive. Nothing here overrides existing protected-model promotion governance.

## Prior Venture pending work remains

Single tabbed Venture dashboard and synchronized build; real folder/default-agent
readback; complete coordinator/specialist/reviewer implementation path; all-team
mode installation; private tutor/source/content acceptance; approved read-only AWS
audit; real customer/pricing evidence; protected pretrained model evaluation; full
repository/build checks. Retain these in root README rather than implying the
storage release completed them. No additional dashboard or service is needed.
