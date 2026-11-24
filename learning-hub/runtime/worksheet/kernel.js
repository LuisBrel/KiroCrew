"use strict";

const LIMIT = 18000;

onmessage = async event => {
  onmessage = null;
  const {assets, code, language} = event.data;
  let output = "";
  let clipped = false;
  const push = value => {
    if (clipped) return;
    output += value.slice(0, LIMIT + 1 - output.length);
    if (output.length > LIMIT) {
      clipped = true;
      output = output.slice(0, LIMIT);
    }
  };
  const append = value => push(String(value) + "\n");
  const send = postMessage.bind(self);
  const runtime = "https://worksheet-runtime.invalid/";
  const nativeImport = importScripts.bind(self);
  const resources = new Map(Object.entries(assets));
  const bytes = resources.get("pyodide.asm.wasm.gz");
  const wasm = await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  resources.set("pyodide.asm.wasm", wasm);
  resources.delete("pyodide.asm.wasm.gz");

  // Chromium/WebKit enforce the frame's network policy. The loader can only see bytes
  // passed from the fixed app bundle, through these virtual runtime URLs.
  const filename = value => {
    const url = new URL(value instanceof Request ? value.url : value);
    if (url.origin !== new URL(runtime).origin || url.search || url.hash) throw new Error("Worksheet network access is disabled.");
    const key = url.pathname.slice(1);
    if (!resources.has(key)) throw new Error("This package is not part of the offline worksheet.");
    return key;
  };
  self.fetch = async value => {
    const key = filename(value);
    const type = key.endsWith(".wasm") ? "application/wasm" : "application/octet-stream";
    return new Response(resources.get(key), {headers: {"Content-Type": type}});
  };
  self.importScripts = value => {
    const key = filename(value);
    const url = URL.createObjectURL(new Blob([resources.get(key)], {type: "text/javascript"}));
    try { nativeImport(url); }
    finally { URL.revokeObjectURL(url); }
  };

  // Limit WebAssembly linear memory, including the interpreter and its scientific packages.
  const Memory = WebAssembly.Memory;
  WebAssembly.Memory = class extends Memory {
    constructor(descriptor) {
      super({...descriptor, maximum: Math.min(descriptor.maximum ?? 6144, 6144)});
    }
  };

  try {
    importScripts(runtime + "pyodide.js");
    const py = await loadPyodide({indexURL: runtime, stdout: append, stderr: append});
    const quiet = {messageCallback: () => {}, errorCallback: () => {}};
    const publicPackages = ["sqlite3", "numpy", "pandas", "sympy", "mpmath"];
    const shipped = publicPackages.filter(name => [...resources.keys()].some(key => key.startsWith(name + "-")));
    if (shipped.length) {
      send({loading: true});
      await py.loadPackage(shipped, quiet);
      // A package's first import can take several seconds on WebKit. Set up the
      // bundled libraries before starting the learner-code clock.
      for (const name of shipped) {
        py.runPython(`__import__("${name}"); None`);
      }
    }
    send({running: true});
    let table;
    if (language === "sql") {
      py.globals.set("_sql_source", code);
      const result = py.runPython(SQL);
      table = JSON.parse(result);
    } else {
      const repr = py.runPython("repr");
      const result = py.runPython(code, {filename: "<worksheet>"});
      try {
        if (result !== undefined) append(repr(result));
      } finally {
        result?.destroy?.();
        repr.destroy();
      }
    }
    send({output, clipped, table});
  } catch (error) {
    const lines = String(error?.message || error).trim().split("\n");
    const firstUserFrame = lines.findIndex(line => line.includes('File "<worksheet>"') || line.includes('File "<exec>"'));
    const readable = lines.slice(firstUserFrame < 0 ? -5 : firstUserFrame).slice(-12).join("\n").trim();
    send({error: readable.slice(0, 2800), output, clipped});
  }
};

const SQL = `
import json as _json, sqlite3 as _sqlite3
_db = _sqlite3.connect(':memory:')
_db.set_authorizer(lambda action, *_: _sqlite3.SQLITE_DENY
    if action in (_sqlite3.SQLITE_ATTACH, _sqlite3.SQLITE_DETACH, _sqlite3.SQLITE_PRAGMA)
    else _sqlite3.SQLITE_OK)
_statement, _table, _count = '', None, 0
for _char in _sql_source.strip() + '\\n;':
    _statement += _char
    if _char == ';' and _sqlite3.complete_statement(_statement):
        if _statement.strip() != ';':
            _cursor = _db.execute(_statement)
            _count += 1
            if _cursor.description is not None:
                _rows = _cursor.fetchmany(51)
                _table = {'columns': [str(col[0])[:100] for col in _cursor.description[:24]],
                          'rows': [[None if field is None else str(field)[:240] for field in row[:24]]
                                   for row in _rows[:50]],
                          'clipped': len(_rows) > 50 or len(_cursor.description) > 24}
        _statement = ''
if _statement.strip():
    raise ValueError('Complete each SQL statement before running it.')
_db.close()
if _table is None:
    print(f'{_count} SQL statements ran. Add a SELECT to see results.')
_json.dumps(_table)
`;
