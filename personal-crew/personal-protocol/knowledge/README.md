# knowledge — Personal Knowledge Base

Curated knowledge for the personal-protocol system, structured by domain.
Everything here is either a canonical editable source (`.md`) or its formatted
reading copy (`.pdf`) with identical content.

## Layout

```
knowledge/
├── README.md                  ← you are here
├── lifeos-library/            ← the unified research corpus, 7 sections
│   ├── 00-indexes/            master index · integration guide · annual map
│   ├── 01-japanese-discipline/        discipline & consistency system
│   ├── 02-persona-architecture/       identity design & embodiment
│   ├── 03-generalist-creator/         range, discovery, creator path
│   ├── 04-shared-system/              source rubric · epistemic checklist · weekly OS
│   ├── 90-combined-handbooks/         the 4 COMPLETE merged volumes
│   └── 99-scope-archive/              out-of-scope material, kept for provenance
│   (see its own README.md / MANIFEST.md / LIBRARY_LAYOUT.md inside)
├── strategy/
│   └── scholarly-breakthrough-watchlist.md    opportunities plan feeding the
│                                             Research Breakthrough Radar skill
└── health/
    └── caffeine-alcohol-sugar-one-month-study.pdf   physiological baseline study
```

## Conventions

- **Canonical = Markdown.** PDFs are reading copies only; never edit a PDF.
- **Consumers:** humans and AI assistants. The LifeOS engine's research skills
  (`personal-protocol/lifeos-engine`) and the radar watchlist read from here.
- **Provenance matters:** anything out of scope goes to `99-scope-archive`,
  never deleted.

## Relationship to the rest of personal-protocol

| Folder | Role |
|---|---|
| `protocol/` | how Luis-B operates (declarative rules + Buzz safety runtime) |
| `knowledge/` | what Luis-B knows (this folder) |
| `lifeos-engine/` | the product that operationalizes both |
| `releases/` | sealed audit trail |
