"""R31 T6: the Storyboard's asset chips per shot and the per-shot reference on/off (S7 F15/F28).

The real storyboard.mjs runs on the DOM stand-in of tests/test_studio_storyboard_ui.py; every API
answer is faked. A chip lists an asset on the shot; its toggle is the reference on/off and posts
POST /storyboard/shot-asset, a gated, signed write.
"""
from __future__ import annotations

import copy

from test_studio_storyboard_ui import API, full_example, run_ui  # noqa: E402  (skips without the engine)

ASSETS = {"assets": [
    {"id": "ada", "kind": "character", "name": "Ada", "agents_may_reuse": False, "files": 1, "guidelines": "curls",
     "consent": {"required": True, "status": "recorded", "basis": "fictional"},
     "licence": {"required": True, "status": "recorded", "id": "own-work"}, "used_in": {"recipes": [], "runs": []}},
    {"id": "station", "kind": "location", "name": "Station", "agents_may_reuse": True, "files": 1, "guidelines": "",
     "consent": {"required": False, "status": "not_recorded", "basis": None},
     "licence": {"required": False, "status": "not_recorded", "id": None}, "used_in": {"recipes": [], "runs": []}},
], "invalid": [], "counts": {"assets": 2, "invalid": 0}, "production_approved": False}

SERVE = r"""
const ref = { board: DATA.board };
serve(ref, (method, path, body) => {
  if (method === "GET" && path === API + "/assets") return DATA.assets;
  if (method === "POST" && path === API + "/storyboard/shot-asset") {
    const next = clone(ref.board); next.revision += 1;
    const shot = next.shots[body.shot], chips = (shot.assets || []).filter((c) => c.asset !== body.asset);
    if (body.use !== "none") chips.push({ asset: body.asset, use: body.use });
    if (chips.length) shot.assets = chips; else delete shot.assets;
    ref.board = next; return { storyboard: clone(next) };
  }
});
await mount();
const chips = () => findAll((n) => n.props.className && String(n.props.className).startsWith("vs-chip")).map((n) => ({ text: text(n), cls: n.props.className }));
"""


def board_with(chips):
    board = full_example()
    if chips is not None:
        board["shots"]["s02a"]["assets"] = copy.deepcopy(chips)
    return board


def test_a_shot_shows_its_chips_and_the_toggle_posts_the_exact_payload(tmp_path):
    out = run_ui(tmp_path, SERVE + r"""
const before = chips();
const toggle = button("Reference @ada on shot 02", { aria: true });
const attrs = { pressed: toggle.props["aria-pressed"], run: toggle.props["data-run-control"], label: text(toggle) };
await click(toggle);
const afterOn = { chips: chips(), label: text(button("Reference @ada on shot 02", { aria: true })) };
await click(button("Reference @ada on shot 02", { aria: true }));
await click(button("Remove @ada from shot 02", { aria: true }));
finish({ before, attrs, afterOn, posts: posts("/storyboard/shot-asset"), assetGets: gets("/assets"), live: live(), after: chips() });
""", {"board": board_with([{"asset": "ada", "use": "prompt"}]), "assets": ASSETS})
    assert out["before"] == [{"text": "@adaAda · characterReference offRemove", "cls": "vs-chip"}]
    assert out["attrs"] == {"pressed": "false", "run": "", "label": "Reference off"}
    assert out["afterOn"] == {"chips": [{"text": "@adaAda · characterReference onRemove", "cls": "vs-chip on"}],
                              "label": "Reference on"}
    assert out["posts"] == [
        {"project": "ada-lovelace-60s", "base_revision": 37, "shot": "s02a", "asset": "ada", "use": "reference"},
        {"project": "ada-lovelace-60s", "base_revision": 38, "shot": "s02a", "asset": "ada", "use": "prompt"},
        {"project": "ada-lovelace-60s", "base_revision": 39, "shot": "s02a", "asset": "ada", "use": "none"},
    ]
    assert out["assetGets"] == [API + "/assets"]
    assert out["live"] == "Removed @ada from shot s02a. Revision 40."
    assert out["after"] == []


def test_adding_an_asset_from_the_library_starts_text_only(tmp_path):
    out = run_ui(tmp_path, SERVE + r"""
const select = findAll((n) => n.type === "select" && n.props.id === "sb-asset-s02a")[0];
const options = select.children.filter((n) => n && n.type === "option").map((n) => n.props.value);
const run = select.props["data-run-control"];
await change(select, "station");
finish({ options, run, posts: posts("/storyboard/shot-asset"), chips: chips() });
""", {"board": board_with([{"asset": "ada", "use": "reference"}]), "assets": ASSETS})
    assert out["run"] == ""
    assert out["options"] == ["", "station"]
    assert out["posts"] == [{"project": "ada-lovelace-60s", "base_revision": 37, "shot": "s02a", "asset": "station",
                             "use": "prompt"}]
    assert out["chips"] == [{"text": "@adaAda · characterReference onRemove", "cls": "vs-chip on"},
                            {"text": "@stationStation · locationReference offRemove", "cls": "vs-chip"}]


def test_a_chip_whose_asset_left_the_library_is_named_and_cannot_turn_on(tmp_path):
    out = run_ui(tmp_path, SERVE + r"""
const toggle = button("Reference @eve on shot 02", { aria: true });
finish({ chips: chips(), disabled: !!toggle.props.disabled, remove: !!button("Remove @eve from shot 02", { aria: true }).props.disabled });
""", {"board": board_with([{"asset": "eve", "use": "prompt"}]), "assets": ASSETS})
    assert out["chips"] == [{"text": "@evenot in the asset libraryReference offRemove", "cls": "vs-chip"}]
    assert (out["disabled"], out["remove"]) == (True, False)


def test_a_refused_toggle_shows_the_servers_reason(tmp_path):
    out = run_ui(tmp_path, r"""
const ref = { board: DATA.board };
serve(ref, (method, path) => {
  if (method === "GET" && path === API + "/assets") return DATA.assets;
  if (method === "POST" && path === API + "/storyboard/shot-asset")
    throw apiError(400, { error: "invalid_op", detail: "ops[0] set_shot_asset: asset 'ada' has no image to reference; use prompt" });
});
await mount();
await click(button("Reference @ada on shot 02", { aria: true }));
finish({ live: live(), revision: ref.board.revision });
""", {"board": board_with([{"asset": "ada", "use": "prompt"}]), "assets": ASSETS})
    assert out["live"] == ("The server refused the change: ops[0] set_shot_asset: asset 'ada' has no image to "
                           "reference; use prompt.")
    assert out["revision"] == 37


def test_a_board_without_chips_reads_the_library_only_when_asked(tmp_path):
    out = run_ui(tmp_path, r"""
const ref = { board: DATA.board };
serve(ref, (method, path) => { if (method === "GET" && path === API + "/assets") return DATA.assets; });
await mount();
const rows = findAll((n) => n.props.className === "vs-line vs-assets").length;
const before = gets("/assets");
await click(button("Show assets to add to shot 02", { aria: true }));
const select = findAll((n) => n.type === "select" && n.props.id === "sb-asset-s02a")[0];
finish({ rows, before, after: gets("/assets"), options: select.children.filter((n) => n && n.type === "option").map((n) => n.props.value),
  askAgain: byLabel("Show assets to add to shot 02").length });
""", {"board": board_with(None), "assets": ASSETS})
    assert out == {"rows": 2, "before": [], "after": [API + "/assets"], "options": ["", "ada", "station"], "askAgain": 0}


def test_a_locked_frames_stage_disables_every_chip_control(tmp_path):
    board = board_with([{"asset": "ada", "use": "reference"}])
    board["stages"]["frames"] = {"state": "locked", "locked_at": "2026-10-06T09:00:00+02:00", "locked_revision": 37}
    out = run_ui(tmp_path, SERVE + r"""
const tab = gateTab("Frames");
if (tab) await click(tab);
const select = findAll((n) => n.type === "select" && n.props.id === "sb-asset-s02a")[0];
finish({ toggle: !!button("Reference @ada on shot 02", { aria: true }).props.disabled,
  remove: !!button("Remove @ada from shot 02", { aria: true }).props.disabled, select: !!(select && select.props.disabled) });
""", {"board": board, "assets": ASSETS})
    assert out == {"toggle": True, "remove": True, "select": True}
