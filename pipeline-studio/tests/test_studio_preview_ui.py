# Execute authenticated-preview verification and lifecycle behavior in Node.
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "ui/dist/production/page.mjs"


def _node(script: str) -> dict:
    executable = shutil.which("node")
    if not executable:
        pytest.skip("Node required to execute the UI preview helpers")
    result = subprocess.run(
        [executable, "--input-type=module", "-e", script],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def _helpers() -> str:
    source = PAGE.read_text()
    return source[
        source.index("const EXPORT_CHUNK_BYTES") : source.index("function Outputs(")
    ]


def test_authenticated_preview_uses_verified_blob_not_csp_blocked_data_url():
    result = _node(
        _helpers()
        + r'''
const bytes = new Uint8Array([1, 2, 3, 4, 5]);
const sha256 = await sha256Hex(bytes);
const output = {bytes: bytes.length, sha256};
const response = {
  data_url: "data:video/mp4;base64," + Buffer.from(bytes).toString("base64"),
  mime_type: "video/mp4",
  bytes: bytes.length,
  sha256,
};
const preview = await verifiedPreviewBlob(response, output);
const failures = {};
for (const [name, value] of Object.entries({
  hash: {...response, sha256: "0".repeat(64)},
  content_hash: {...response, data_url: "data:video/mp4;base64,BQQDAgE="},
  encoding: {...response, data_url: "data:video/mp4;base64,AAAA"},
  mime: {...response, mime_type: "text/plain"},
})) {
  try { await verifiedPreviewBlob(value, output); }
  catch (error) { failures[name] = error.message; }
}
process.stdout.write(JSON.stringify({
  blobSize: preview.blob.size,
  blobType: preview.blob.type,
  previewBytes: preview.bytes,
  failures,
}));
'''
    )
    assert result["blobSize"] == 5
    assert result["blobType"] == "video/mp4"
    assert result["previewBytes"] == 5
    assert result["failures"]["hash"] == "Authenticated media hash differs from the run receipt."
    assert result["failures"]["content_hash"] == "Authenticated media hash differs from the run receipt."
    assert result["failures"]["encoding"] == "Authenticated media encoding is invalid."
    assert result["failures"]["mime"] == "This retained output is not browser-previewable media."


def test_preview_handler_replaces_blob_urls_and_ignores_stale_response():
    source = PAGE.read_text()
    handler = source[
        source.index("  function releasePreviewUrl(") : source.index(
            "  async function refreshAiModels("
        )
    ]
    result = _node(
        _helpers()
        + handler
        + r'''
const created = [], revoked = [];
globalThis.URL = {
  createObjectURL: () => { const url = "blob:preview-" + (created.length + 1); created.push(url); return url; },
  revokeObjectURL: (url) => revoked.push(url),
};
const mediaRequestRef = {current: new Map()};
const mediaUrlRef = {current: new Map()};
const previewMountedRef = {current: true};
let media = {};
const setMedia = (change) => { media = change(media); };
const API = "/studio";
const input = new Uint8Array([7, 8, 9]);
const sha256 = await sha256Hex(input);
const output = {path: "nodes/edit/output.mp4", bytes: input.length, sha256};
const run = {id: "run:verified"};
const payload = {
  data_url: "data:video/mp4;base64," + Buffer.from(input).toString("base64"),
  mime_type: "video/mp4",
  bytes: input.length,
  sha256,
};
let resolveSlow;
let calls = 0;
const apiRef = {current: {get: async () => {
  calls += 1;
  if (calls === 1) return new Promise((resolve) => { resolveSlow = resolve; });
  return payload;
}}};
const first = openMedia(run, output, "same");
await Promise.resolve();
const second = openMedia(run, output, "same");
await second;
resolveSlow(payload);
await first;
const afterStale = {url: media.same.url, created: [...created], revoked: [...revoked]};
await openMedia(run, output, "same");
process.stdout.write(JSON.stringify({
  afterStale,
  final: {url: media.same.url, created, revoked},
  map: [...mediaUrlRef.current.entries()],
}));
'''
    )
    assert result["afterStale"] == {
        "url": "blob:preview-1",
        "created": ["blob:preview-1"],
        "revoked": [],
    }
    assert result["final"]["url"] == "blob:preview-2"
    assert result["final"]["created"] == ["blob:preview-1", "blob:preview-2"]
    assert result["final"]["revoked"] == ["blob:preview-1"]
    assert result["map"] == [["same", "blob:preview-2"]]


def test_preview_source_distribution_parity_and_unmount_revocation():
    source = PAGE.read_text()
    # R30 M2: a src-vs-dist self-comparison was retired here (PS ships ui/dist only; no src/dist pair exists).
    assert "verifiedPreviewBlob(result, output)" in source
    assert "URL.createObjectURL(preview.blob)" in source
    assert "for (const url of mediaUrlRef.current.values()) URL.revokeObjectURL(url);" in source
    assert "mediaRequestRef.current.get(key) !== ticket" in source
