# Selected model-research library in Venture Research

This is an opt-in library inside the existing app, not a new KiroCrew runtime,
dashboard, permission grant, automatic training service or protected model baseline.
Source is adapted from Neural Rule Packing Lab main
85aaba9879afffae008251109da46a173e01722e; old branch/research history still needs
external preservation before the source repository can be retired.

## Included and tested

Paired evidence diagnostics, Pareto candidates and local diagnostic logs;
controlled development selection; explicit final-evaluation receipts; local-only
immutable donor specifications; nonmutating module/LoRA planning; checkpoint
manifests and numerical parity; a CPU-testable recurrent/attention hybrid;
conservative donor tensor transfer and embedding alignment. The normalization
primitive is extracted rather than importing the entire old default model.

The previous transplant helper referenced a missing module. This continuation
completes that dependency chain and adds actual toy-model CPU tests. It does not
assert that all historical architectures or trained model capabilities are migrated.

## Intentional API tightening

- Donor model/tokenizer pins must be full hashes. Remote code is refused. Loading
  requires an explicit external local cache and recorded licence; it never downloads
  missing models, passes stored tokens or falls back to pickle weights.
- run_pinned_pipeline requires runtime_root/cache_directory and a fresh output
  directory outside source. It uses local weights only, bounded training inputs and
  steps, and incomplete/failure markers. Optional Transformers/PEFT dependencies
  must already be reviewed and installed. Missing dependencies are not installed.
- plan_lora no longer changes requires_grad flags; attachment remains explicit.
- evaluate_promotion retains its old name, but accepted is only a numerical
  diagnostic. Empty or invalid policies fail. Bootstrap fractions are not Bayesian
  confidence, calibrated p-values, identity verification or release authorization.
- ControlledEvolutionSelector freezes one development finalist. The legacy field
  hidden_capability must contain DEVELOPMENT evidence during selection. It does
  not physically isolate a test set. record_private_decision returns an explicit
  receipt, not a bool or a promotion event; bool(receipt) is refused. Native approval
  and durable cross-run exposure accounting stay external.
- Tensor/shape compatibility and matching checkpoint outputs do not prove useful
  language competence, semantic equivalence, safety or generalized RSI.

Existing native Tasks/Artifacts/Knowledge and managed external storage remain the
only corresponding app/host authorities. This optional pretrained reference is
not yet bound to the managed native task path; untrusted/large use still needs
supervised OS memory/storage limits and protected evaluation. No caller-provided
object or hash is an authorization token.

## Reproduce the selected tests

From the apps checkout, in an existing reviewed Python/Torch environment:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q -p no:cacheprovider \
  venture-control/modules/research/research_improvement/tests/test_model_research_migration.py \
  venture-control/modules/research/research_improvement/tests/test_neural_library_closure.py
```

The selection holds 87 test cases: 10 migration tests and 77 neural-library
closure checks (the 19 capture-orchestration cases left with capture_neural.py
on 2026-10-02). They need PyTorch; without it the run gives 6 passed, 5 skipped.
The 87-case run has not been repeated since that removal. CPU math,
hybrid forward/packed isolation, ridge alignment and safetensors I/O are real;
Transformers/PEFT and remote capture/preservation providers are explicit doubles.
No real pretrained model, live native host, GPU or full upstream suite was tested.

Full provenance, unchanged-test identity, correction history and the actual
retirement blockers are in repository-root
`docs/consolidation/neural-rule-packing/VERIFICATION_20260920.md` and `RETIREMENT.md`.
The source repo has no declared licence; this internal owner-directed adaptation
does not grant new public redistribution rights. The old protected runtime is not
promoted or modified. Only real archive/restore and local audits can clear deletion.


## Migration hardening review

A post-migration import review found and repaired a missing transplant dependency
chain. It also tightened two fail-closed boundaries: an empty/invalid promotion
policy cannot be accepted, and private-evaluation results can only be recorded for
the finalist selected in the same ledger and only once. These changes deliberately
make the migrated library stricter than the source snapshot.


Late v1.11–v1.17 methodological corrections and measured findings are summarized
in `docs/consolidation/neural-rule-packing/LATE_RESEARCH_FINDINGS.md`. In
particular, exact reproducibility does not repair test-selection leakage, and the
streamed vocabulary-loss path is an opt-in memory/compute trade-off rather than a
universal default.
