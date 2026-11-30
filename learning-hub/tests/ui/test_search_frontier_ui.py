"""Browser fixtures for the installed search simulator's step semantics."""
import json
from pathlib import Path

import pytest


LESSON_GRID = [[0, 1, 0, 0], [0, 1, 0, 0], [0, 0, 0, 0]]


def mount_search(harness, tmp_path, algorithm="bfs", *, grid=LESSON_GRID, goal=(0, 3), step=None):
    from backend import render_sims

    spec = {"sim_id": "search-mdp-stepper", "title": "Grid search", "params": {
        "mode": "search", "algorithm": algorithm, "grid": grid, "start": [0, 0], "goal": list(goal),
    }}
    if step is not None:
        spec["params"]["step"] = step
    html = tmp_path / "search-grid.html"
    html.write_text("<!doctype html><meta charset='utf-8'>" + render_sims.sim_html(json.dumps(spec)), encoding="utf-8")
    registry = (Path(__file__).resolve().parents[2] / "ui/app/artifacts/sims/registry.mjs").as_uri()
    page = harness(viewport=(1100, 800)).page
    page.goto(html.as_uri())
    page.evaluate("(uri) => import(uri).then(m => m.hydrateSimulators(document))", registry)
    return page


def readout(page):
    return page.locator(".lh-sim-readout").inner_text()


def test_bfs_shows_the_initial_queue_and_expands_the_start_on_the_first_click(harness, tmp_path):
    page = mount_search(harness, tmp_path)
    step = page.get_by_role("button", name="Step", exact=True)
    start = "BFS step 0/10 · expanded=0 · frontier=1 · path cost=0 · queue: (0,0)"
    first = "BFS step 1/10 · expanded=1 · frontier=1 · path cost=0 · queue: (1,0)"
    assert readout(page) == start
    step.click()
    assert readout(page) == first
    step.click()
    assert readout(page) == "BFS step 2/10 · expanded=2 · frontier=1 · path cost=1 · queue: (2,0)"
    page.get_by_role("button", name="Back", exact=True).click()
    assert readout(page) == first
    page.get_by_role("button", name="Back", exact=True).click()
    assert readout(page) == start
    for _ in range(10):
        step.click()
    assert readout(page) == "BFS step 10/10 · expanded=10 · frontier=0 · path cost=7 · queue: empty"


def test_bfs_saved_expansion_and_pending_nodes_keep_their_identity(harness, tmp_path):
    page = mount_search(harness, tmp_path, grid=[[0, 0], [0, 0]], goal=(1, 1), step=1)
    assert readout(page) == "BFS step 2/4 · expanded=2 · frontier=2 · path cost=1 · queue: (1,0), (1,1)"
    step = page.get_by_role("button", name="Step", exact=True)
    step.click()
    assert readout(page) == "BFS step 3/4 · expanded=3 · frontier=1 · path cost=1 · queue: (1,1)"
    step.click()
    assert readout(page) == "BFS step 4/4 · expanded=4 · frontier=0 · path cost=2 · queue: empty"


@pytest.mark.parametrize("algorithm", ["ucs", "astar"])
def test_other_shortest_path_algorithms_keep_their_saved_step_and_cost(harness, tmp_path, algorithm):
    page = mount_search(harness, tmp_path, algorithm, step=2)
    assert readout(page).startswith(algorithm.upper() + " step 3/")
    assert "expanded=3" in readout(page)
    steps = int(readout(page).split("/", 1)[1].split(" ", 1)[0])
    next_step = page.get_by_role("button", name="Step", exact=True)
    for _ in range(steps - 3):
        next_step.click()
    assert readout(page).startswith(f"{algorithm.upper()} step {steps}/{steps}")
    assert readout(page).endswith("path cost=7")
