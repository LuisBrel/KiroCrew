# Research directions and notebook sources

Open **Research** to inspect the current campaign's directions or switch to **All directions** for the portfolio. The detail panel shows measured outcomes, blockers, and the next experiment. Evidence opens through the local Library reader when its document is available. Receipt labels preserve the recorded decision. For an adapter, the experiment, promotion decision, and serving check answer different questions.

The engine's `docs/research_notes/research_directions.json` is the catalog used by the app. Edit its questions, outcomes, blockers, and project references there. Keep evidence paths relative to the engine or monorepo root. Run the following from the engine directory to update the checked-in Library and Notebook document.

```sh
python3 scripts/render_research_directions.py
python3 scripts/render_research_directions.py --check
```

**Sync Drive source** updates the existing `43_Research_Directions.md` item in the configured primary notebook folder. The app requires a current local document, resolves the exact Drive item, and compares the returned file with the generated document. The script reuses the same file ID after the initial upload. The existing managed Notebook sources are outside this catalog-only operation.

The three status cells report the local document, the Drive item, and the Notebook copy. Open **AI Research (Gemini Hub)** after a Drive update. Open the source and use its Drive sync control when offered. The Notebook source viewer supplies the confirmation for its own revision. A later local change makes a previous verification stale.

Operators can run the same Drive operation from the engine directory.

```sh
python3 scripts/sync_notebook_drive.py --research-directions --dry-run --json
python3 scripts/sync_notebook_drive.py --research-directions --push --json
```
