// Shared by the History page and source tests. No unbound download endpoint.
const API = "/apps/pipeline-studio/api/studio";
const CHUNK = 1024 * 1024, MAXIMUM = 256 * CHUNK;
const HEX = /^[0-9a-f]{64}$/;
export const digestBytes = async (bytes) => Array.from(new Uint8Array(
  await globalThis.crypto.subtle.digest("SHA-256", bytes)
)).map(value => value.toString(16).padStart(2, "0")).join("");

export function validateExportChunk(row, target, offset) {
  if (!row || row.schema_version !== 1 || row.run_id !== target.run_id || row.path !== target.path ||
      row.sha256 !== target.sha256 || !HEX.test(row.sha256) || row.bytes !== target.bytes ||
      !Number.isSafeInteger(row.bytes) || row.bytes <= 0 || row.bytes > MAXIMUM ||
      row.offset !== offset || !Number.isSafeInteger(offset) || offset < 0 || offset % CHUNK !== 0 ||
      row.next_offset !== Math.min(offset + CHUNK, target.bytes) ||
      row.complete !== (row.next_offset === target.bytes) || !/^video\//.test(row.mime_type || "") ||
      !HEX.test(row.chunk_sha256 || "") || typeof row.data_base64 !== "string" ||
      row.data_base64.length > Math.ceil(CHUNK / 3) * 4 + 4) {
    throw new Error("Receipt-bound export response changed or is incomplete.");
  }
  const decoded = globalThis.atob(row.data_base64);
  if (decoded.length !== row.next_offset - offset) throw new Error("Export chunk byte length changed.");
  return Uint8Array.from(decoded, value => value.charCodeAt(0));
}

function requireActive(signal) {
  if (signal?.aborted) throw new Error("Download cancelled; no partial video exported.");
}

function canonicalOutputPath(path) {
  return typeof path === "string" && path.length <= 4096 && path.startsWith("nodes/") &&
    !/[\\\x00-\x1f\x7f]/.test(path) && path.split("/").every(part => part && part !== "." && part !== "..");
}

export async function readVerifiedVideo(api, selection, { signal, onProgress = () => {} } = {}) {
  requireActive(signal);
  // Pin the selected receipt before any asynchronous boundary. A caller changing
  // its selected run/output cannot retarget an in-flight transfer.
  const target = selection && Object.freeze({ run_id: selection.run_id, path: selection.path,
    sha256: selection.sha256, bytes: selection.bytes });
  if (!target || !HEX.test(target.sha256 || "") || !Number.isSafeInteger(target.bytes) ||
      target.bytes <= 0 || target.bytes > MAXIMUM || !/^studio:[0-9a-f]{32}$/.test(target.run_id || "") ||
      !canonicalOutputPath(target.path)) {
    throw new Error("Select one exact receipt-bound Studio video output.");
  }
  const bytes = new Uint8Array(target.bytes);
  let offset = 0, mime = null;
  while (offset < bytes.length) {
    requireActive(signal);
    const query = new URLSearchParams({ run_id: target.run_id, path: target.path, sha256: target.sha256, offset: String(offset) });
    const response = await api.get(API + "/export-chunk?" + query.toString());
    // All response fields used here are scalars. Pin them across digest awaits.
    const row = response && Object.freeze({ ...response });
    requireActive(signal);
    const chunk = validateExportChunk(row, target, offset);
    if (mime !== null && mime !== row.mime_type) throw new Error("Export MIME changed between chunks.");
    mime = row.mime_type;
    if (await digestBytes(chunk) !== row.chunk_sha256) throw new Error("Export chunk hash changed.");
    requireActive(signal);
    bytes.set(chunk, offset);
    offset = row.next_offset;
    onProgress(offset, bytes.length);
  }
  requireActive(signal);
  if (await digestBytes(bytes) !== target.sha256) throw new Error("Complete video hash differs from its receipt.");
  requireActive(signal);
  return new Blob([bytes], { type: mime });
}
