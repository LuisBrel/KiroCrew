/** Real export-client regressions; transport responses are fixtures, not provider/media qualification. */
import test from "node:test";
import assert from "node:assert/strict";
import { createHash, webcrypto } from "node:crypto";
import { pathToFileURL } from "node:url";

// Optional exact baseline permits retaining a real failing-before/fixed-after comparison.
const moduleURL = process.env.HISTORY_EXPORT_MODULE
  ? pathToFileURL(process.env.HISTORY_EXPORT_MODULE).href
  : new URL("../ui/dist/production/history_export.mjs", import.meta.url).href;
const { readVerifiedVideo } = await import(moduleURL);
const CHUNK = 1024 * 1024;
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
const contents = Buffer.from("receipt-bound test bytes, not a decoded production video");
const targetFor = bytes => ({ run_id: "studio:" + "a".repeat(32), path: "nodes/edit/edit/media/history-short.mp4",
  sha256: hash(bytes), bytes: bytes.length });
function chunkFor(bytes, target, offset = 0) {
  const data = bytes.subarray(offset, offset + CHUNK), next = offset + data.length;
  return { schema_version: 1, ...target, mime_type: "video/mp4", offset, next_offset: next,
    complete: next === bytes.length, chunk_sha256: hash(data), data_base64: data.toString("base64") };
}
function fixture(bytes = contents, mutate = row => row) {
  const target = targetFor(bytes), queries = [];
  return { target, queries, api: { get: async url => {
    const query = new URL(url, "https://fixture.invalid").searchParams;
    queries.push(query);
    assert.equal(query.get("run_id"), target.run_id);
    assert.equal(query.get("path"), target.path);
    assert.equal(query.get("sha256"), target.sha256);
    return mutate(chunkFor(bytes, target, Number(query.get("offset"))));
  } } };
}

test("reassembles real SHA-256-verified multiple chunks and reports monotonic byte progress", async () => {
  const bytes = Buffer.alloc(CHUNK * 2 + 127);
  for (let index = 0; index < bytes.length; index++) bytes[index] = index % 251;
  const f = fixture(bytes), progress = [];
  const blob = await readVerifiedVideo(f.api, f.target, { onProgress: (done, total) => progress.push([done, total]) });
  assert.deepEqual(Buffer.from(await blob.arrayBuffer()), bytes);
  assert.equal(blob.type, "video/mp4");
  assert.deepEqual(progress, [[CHUNK, bytes.length], [CHUNK * 2, bytes.length], [bytes.length, bytes.length]]);
  assert.deepEqual(f.queries.map(query => Number(query.get("offset"))), [0, CHUNK, CHUNK * 2]);
});

for (const [field, value] of Object.entries({ schema_version: 2, run_id: "studio:" + "b".repeat(32),
  path: "nodes/other/file.mp4", sha256: "0".repeat(64), bytes: contents.length + 1, offset: 1,
  next_offset: 1, complete: false, mime_type: "text/html", chunk_sha256: "0".repeat(64),
  data_base64: "*not-base64*" })) {
  test(`rejects changed response ${field}`, async () => {
    const f = fixture(contents, row => ({ ...row, [field]: value }));
    await assert.rejects(readVerifiedVideo(f.api, f.target));
  });
}

test("rejects a valid chunk hash when the final file hash is wrong", async () => {
  const f = fixture(); f.target.sha256 = "0".repeat(64);
  await assert.rejects(readVerifiedVideo(f.api, f.target), /Complete video hash/);
});

test("rejects MIME changes between otherwise verified chunks", async () => {
  const f = fixture(Buffer.alloc(CHUNK + 1), row => ({ ...row, mime_type: row.offset ? "video/webm" : "video/mp4" }));
  await assert.rejects(readVerifiedVideo(f.api, f.target), /MIME changed/);
});

test("an already aborted transfer performs no API call", async () => {
  const f = fixture(), controller = new AbortController(); controller.abort();
  await assert.rejects(readVerifiedVideo(f.api, f.target, { signal: controller.signal }), /cancelled/);
  assert.equal(f.queries.length, 0);
});

test("cancellation while the request is in flight rejects its response", async () => {
  const controller = new AbortController(), f = fixture(contents, row => { controller.abort(); return row; });
  await assert.rejects(readVerifiedVideo(f.api, f.target, { signal: controller.signal }), /cancelled/);
});

for (const phase of ["chunk", "final"]) {
  test(`cancellation during ${phase} SHA-256 never exports a blob`, async () => {
    const controller = new AbortController(), f = fixture();
    const descriptor = Object.getOwnPropertyDescriptor(globalThis, "crypto");
    let calls = 0;
    Object.defineProperty(globalThis, "crypto", { configurable: true, value: { subtle: {
      digest: async (...args) => {
        const result = await webcrypto.subtle.digest(...args);
        if (++calls === (phase === "chunk" ? 1 : 2)) controller.abort();
        return result;
      },
    } } });
    try {
      await assert.rejects(readVerifiedVideo(f.api, f.target, { signal: controller.signal }), /cancelled/);
    } finally { Object.defineProperty(globalThis, "crypto", descriptor); }
  });
}

test("cancellation from the final progress callback is honored", async () => {
  const f = fixture(), controller = new AbortController();
  await assert.rejects(readVerifiedVideo(f.api, f.target, {
    signal: controller.signal, onProgress: () => controller.abort(),
  }), /cancelled/);
});

test("caller target mutation cannot substitute a different receipt while awaiting transport", async () => {
  const original = targetFor(contents), other = Buffer.alloc(contents.length, 65);
  const api = { get: async () => {
    Object.assign(original, targetFor(other), { run_id: "studio:" + "b".repeat(32), path: "nodes/other/other.mp4" });
    return chunkFor(other, original);
  } };
  await assert.rejects(readVerifiedVideo(api, original));
});

for (const path of ["nodes/../private.mp4", "nodes//edit/video.mp4", "nodes/edit/./video.mp4", "nodes/edit\\file.mp4", "nodes/edit/video\0.mp4"]) {
  test(`rejects noncanonical path ${JSON.stringify(path)} before transport`, async () => {
    const f = fixture(); f.target.path = path;
    await assert.rejects(readVerifiedVideo(f.api, f.target));
    assert.equal(f.queries.length, 0);
  });
}
