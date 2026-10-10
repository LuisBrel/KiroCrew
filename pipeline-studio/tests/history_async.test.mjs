import test from "node:test";
import assert from "node:assert/strict";
import { createRequestGate, createObjectUrlOwner } from "../ui/dist/production/history_async.mjs";

for (const boundary of ["another run", "another preview", "catalog refresh"]) {
  test(`a result superseded by ${boundary} loses ownership`, async () => {
    const gate = createRequestGate(), previous = gate.begin();
    let resolve;
    const deferred = new Promise(done => { resolve = done; });
    const completion = deferred.then(value => previous.current() ? value : null);
    const current = gate.begin();
    assert.equal(previous.signal.aborted, true);
    assert.equal(current.current(), true);
    resolve("stale response");
    assert.equal(await completion, null);
    assert.equal(current.current(), true);
  });
}

test("unmount invalidates outstanding work, and a subsequent mount can own new work", () => {
  const gate = createRequestGate(), first = gate.begin(); gate.invalidate();
  assert.equal(first.current(), false); assert.equal(first.signal.aborted, true);
  const second = gate.begin(); assert.equal(second.current(), true);
  first.abort(); assert.equal(second.current(), true);
});

test("explicit transfer cancellation prevents publishing even without a new request", () => {
  const request = createRequestGate().begin(); request.abort();
  assert.equal(request.current(), false); assert.equal(request.signal.aborted, true);
});

function ownedURLs() {
  let id = 0;
  const active = new Set(), timers = new Map();
  const owner = createObjectUrlOwner({
    urlAPI: { createObjectURL: () => { const url = `blob:fixture/${++id}`; active.add(url); return url; },
      revokeObjectURL: url => active.delete(url) },
    setTimer: (callback, milliseconds) => { assert.equal(milliseconds, 30_000); const key = Symbol(); timers.set(key, callback); return key; },
    clearTimer: key => timers.delete(key),
  });
  return { owner, active, timers, expire() { for (const [key, callback] of [...timers]) { timers.delete(key); callback(); } } };
}

test("replacing a preview revokes its previous blob immediately", () => {
  const { owner, active } = ownedURLs();
  const first = owner.preview({}), next = owner.preview({});
  assert.equal(active.has(first), false); assert.deepEqual([...active], [next]);
  owner.clearPreview(); assert.equal(active.size, 0);
});

test("browser hand-off leases expire without accumulating until unmount", () => {
  const f = ownedURLs(), preview = f.owner.preview({});
  f.owner.download({}); f.owner.download({});
  assert.equal(f.active.size, 3); f.expire();
  assert.deepEqual([...f.active], [preview]); assert.equal(f.timers.size, 0);
});

test("a third pending download fails before creating another object URL", () => {
  const f = ownedURLs(); f.owner.download({}); f.owner.download({});
  assert.throws(() => f.owner.download({}), /Two exports/);
  assert.equal(f.active.size, 2);
  f.expire(); assert.doesNotThrow(() => f.owner.download({}));
});

test("unmount cancels timers and releases all owned URLs idempotently", () => {
  const f = ownedURLs(); f.owner.preview({}); f.owner.download({});
  f.owner.clear(); f.owner.clear();
  assert.equal(f.active.size, 0); assert.equal(f.timers.size, 0);
});
