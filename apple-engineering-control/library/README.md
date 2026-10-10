# Apple App Engineering Kit — v2.2.0

**Integrated module:** begin with the parent Apple Protocol `START_HERE.md` and this module’s [integration contract](PROTOCOL_ADAPTER.md). The standalone starter remains an example, not a second active team.

A repository-local engineering foundation for FieldBrief, not a completed app, installed service or Apple approval. The kit has **34 skills, 16 workflows, 90 requirement/release checks and 93 source records**. V2.2 preserves earlier configuration, backend-conditional, payments, privacy, testing and publishing coverage while adding a product-specific premium frontend system.

## New in this release
- Native-first design brief, generated semantic tokens, components and nine design guides.
- Liquid Glass guidance with an iOS 26 guard and iOS 17 native fallback; content remains readable.
- Debug-only synthetic gallery, preview variants and native gallery/accessibility test definitions.
- Candidate-bound visual-review coverage, integrity checks and a mandatory G063 review record at release.
- Companion-skill routing, stronger original native-test preservation and structured Apple DocC change detection.
- Read-only migration from the actual v2.0 or v2.1 manifests.

Read [changes](FIXES.md), [actual status](IMPLEMENTATION_STATUS.md), [design contract](design/README.md), [remaining gaps](docs/steering/GAP_REGISTER.md) and [execution evidence](evidence/VALIDATION_REPORT.md).

## Verify before use
In a reviewed Python 3.11+ environment with the pinned dependency in `scripts/requirements-checks.txt`:

```sh
python3 scripts/check_kit.py
python3 -m unittest discover -s scripts -p 'test_*.py' -v
swift test --package-path starter/FieldBriefCore
```

The original ZIP identity and selected-file custody records are preserved in the parent provenance directory. Original delivery checksums do not apply to this adapted source; the parent source packager generates and verifies the current complete manifest. A successful structure check is not SwiftUI compilation, visual approval, legal compliance or a revenue forecast.

## Adoption
For a real application, use the parent `scripts/prepare_task.py` with an explicit repository, role, profile, owned paths and acceptance criteria. The original standalone bootstrap/migration helpers are retained for separately supplied standalone kits; they must not detach this module from its parent registries. Preserve existing app source and instructions. In the KiroCrew app package the parent script is not shipped: plan the task with the app's Conductor and record it with `templates/TASK_HANDOFF.md`.

[Native validation](docs/engineering/NATIVE_VALIDATION.md) is the first Mac task. [Premium frontend workflow](workflows/16_PREMIUM_FRONTEND.md) governs screen changes. Tools, model uploads, repository writes, account agreements and publishing retain their explicit authorization boundaries.
