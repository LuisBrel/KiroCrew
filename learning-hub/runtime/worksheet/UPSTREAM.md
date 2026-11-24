# Worksheet runtime

The pinned Pyodide 0.29.4 browser distribution comes from the official
`pyodide@0.29.4` npm package. Its npm tarball integrity is
`sha512-tCseTsqU3kSxZIjkue5zXxTMNEwrKZwOIIEQRBA/VzHxFN1hoCxe4w41phfCdHd9it9RcCNQb5K/Re0InqMgvA==`.
The WebAssembly file is gzip-compressed with a zero timestamp for the app
package's individual file limit. The repository's first-party launcher and
kernel are `frame.js` and `kernel.js`.

The wheels are from the same pinned Pyodide release distribution. Every wheel
matches the upstream SHA-256 in `pyodide-lock.json`. The adjacent
`manifest.json` records the exact shipped bytes, including the compressed
WebAssembly file. The runtime never downloads packages during a worksheet run.
Upstream notices are in `LICENSE` and the wheels' `.dist-info` directories.
