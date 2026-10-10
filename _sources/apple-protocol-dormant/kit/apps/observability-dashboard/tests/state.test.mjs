import test from "node:test";
import assert from "node:assert/strict";
import { initialState, reduce, taskCounts } from "../dist/assets/state.js";

test("loaded snapshot preserves a valid task selection and counts states", () => {
  const snapshot = { tasks: [{ id: "A", title: "A", state: "READY", role: "ios", retries: 0 }], approvals: [], risks: [], decisions: [], checkpoints: [], audit: [] };
  const selected = reduce(initialState, { type: "select-task", taskId: "A" });
  const loaded = reduce(selected, { type: "loaded", snapshot });
  assert.equal(loaded.connection, "connected");
  assert.equal(loaded.selectedTaskId, "A");
  assert.deepEqual(taskCounts(loaded), { READY: 1 });
});

test("disconnected state clears workspace data and exposes a reason", () => {
  const state = reduce(initialState, { type: "disconnected", reason: "token missing" });
  assert.equal(state.connection, "disconnected");
  assert.equal(state.error, "token missing");
});
