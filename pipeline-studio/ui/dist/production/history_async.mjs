/** Async UI ownership only; these helpers do not approve outputs or submit jobs. */
export function createRequestGate() {
  let generation = 0, controller = null;
  return {
    begin() {
      controller?.abort();
      const current = ++generation, owned = new AbortController();
      controller = owned;
      return Object.freeze({ signal: owned.signal, abort: () => owned.abort(),
        current: () => generation === current && !owned.signal.aborted });
    },
    invalidate() { generation += 1; controller?.abort(); controller = null; },
  };
}

export function createObjectUrlOwner({ urlAPI = URL, setTimer = setTimeout, clearTimer = clearTimeout } = {}) {
  let preview = null;
  const downloads = new Map();
  function clearPreview() {
    if (preview !== null) { urlAPI.revokeObjectURL(preview); preview = null; }
  }
  return {
    preview(blob) { clearPreview(); preview = urlAPI.createObjectURL(blob); return preview; },
    download(blob) {
      // Keep at most two pending browser hand-offs, not an unbounded session-long
      // collection of up-to-256-MiB blobs. Release after the browser consumes the
      // link; receipt verification is not confirmation of a browser disk save.
      if (downloads.size >= 2) throw new Error("Two exports are being handed to the browser. Wait 30 seconds before another download.");
      const url = urlAPI.createObjectURL(blob);
      downloads.set(url, setTimer(() => { urlAPI.revokeObjectURL(url); downloads.delete(url); }, 30_000));
      return url;
    },
    clearPreview,
    clear() {
      clearPreview();
      for (const [url, timer] of downloads) { clearTimer(timer); urlAPI.revokeObjectURL(url); }
      downloads.clear();
    },
  };
}
