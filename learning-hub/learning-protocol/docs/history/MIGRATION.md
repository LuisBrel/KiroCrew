# Migration Guide

## From Aion Learning OS v1

The v1 agent faculty, skills, workflows, schemas, scripts, benchmarks, IU maps, and workspace state remain compatible. Version 2 adds:

- complete course intake and DOCX compiler;
- structured `study_package.json` content contract;
- visual document QA;
- course publication into runtime curricula and private course skills;
- integrated source-version migration;
- unified `aion.py` CLI.

Existing workspaces can be upgraded with:

```bash
python aion.py workspace init /path/to/existing --merge
python aion.py workspace validate /path/to/existing
```

No existing progress evidence is overwritten.

## From the University Study-Pack Harness

Reusable tools, schemas, prompts, host agents, course configs, and content contracts have been merged. To import another harness checkout:

```bash
python aion.py migrate /path/to/University
```

By default, the migration excludes bulky generated DOCX/render artifacts and caches. Add `--include-generated` only when those snapshots are required.

Legacy commands remain available through `coursepack_cli.py`, while the preferred interface is:

```bash
python aion.py course <command> ...
```

## Publishing existing content contracts

For each existing `input/<slug>/study_package.json`:

```bash
python aion.py course validate <slug>
python aion.py course build <slug>
python aion.py course render <slug> --scan-only
python aion.py course publish <slug> --workspace /path/to/workspace
```

## Update safety

Before replacing a published course, back up the workspace and use W32. Do not delete old progress files or regenerate unstable topic IDs by hand.
