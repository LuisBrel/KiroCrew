"use strict";

const LIMIT = 18000;

onmessage = async event => {
  onmessage = null;
  const {assets, code, language, projectFiles} = event.data;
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
    let projectReport;
    if (Array.isArray(projectFiles) && projectFiles.length) {
      py.globals.set("_proj_files", py.toPy(projectFiles));
      py.runPython(MOUNT_PROJECT);
    }
    if (language === "sql" || language === "project-sql") {
      const combinedSql = Array.isArray(projectFiles) && projectFiles.length
        ? ["schema.sql", "seed.sql", "queries.sql", "tests/test_queries.sql"]
            .map(name => projectFiles.find(f => f.path === name)?.content || "")
            .filter(Boolean)
            .join("\n;\n")
          || projectFiles.filter(f => String(f.path || "").endsWith(".sql")).map(f => f.content || "").join("\n;\n")
        : code;
      py.globals.set("_sql_source", combinedSql);
      const result = py.runPython(SQL);
      table = JSON.parse(result);
    } else if (language === "project-python") {
      const reportJson = py.runPython(PROJECT_PY_RUNNER);
      projectReport = JSON.parse(reportJson);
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
    send({output, clipped, table, projectReport});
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

const MOUNT_PROJECT = `
import os as _os, sys as _sys
_PROJ_ROOT = '/workspace'
_os.makedirs(_PROJ_ROOT, exist_ok=True)
for _item in _proj_files:
    _rel = str(_item.get('path') or '').lstrip('/')
    if not _rel or '..' in _rel.split('/'):
        continue
    _full = _os.path.join(_PROJ_ROOT, _rel)
    _parent = _os.path.dirname(_full)
    if _parent:
        _os.makedirs(_parent, exist_ok=True)
    with open(_full, 'w', encoding='utf-8') as _fh:
        _fh.write(str(_item.get('content') or ''))
if _PROJ_ROOT not in _sys.path:
    _sys.path.insert(0, _PROJ_ROOT)
_src_dir = _os.path.join(_PROJ_ROOT, 'src')
if _os.path.isdir(_src_dir) and _src_dir not in _sys.path:
    _sys.path.insert(0, _src_dir)
`;

const PROJECT_PY_RUNNER = `
import io as _io, json as _json, os as _os, traceback as _tb, unittest as _ut

class _JsonResult(_ut.TextTestResult):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.cases = []
    def addSuccess(self, test):
        super().addSuccess(test)
        self.cases.append({'test': test.id(), 'status': 'pass', 'detail': ''})
    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.cases.append({'test': test.id(), 'status': 'fail', 'detail': ''.join(_tb.format_exception(*err))[-1200:]})
    def addError(self, test, err):
        super().addError(test, err)
        self.cases.append({'test': test.id(), 'status': 'error', 'detail': ''.join(_tb.format_exception(*err))[-1200:]})

_buf = _io.StringIO()
_start_dir = '/workspace/tests' if _os.path.isdir('/workspace/tests') else '/workspace'
_suite = _ut.TestLoader().discover(start_dir=_start_dir, pattern='test_*.py', top_level_dir='/workspace')
_runner = _ut.TextTestRunner(stream=_buf, verbosity=2, resultclass=_JsonResult)
_res = _runner.run(_suite)
_summary = _buf.getvalue().strip()
if _summary:
    print(_summary)
_passed = max(0, _res.testsRun - len(_res.failures) - len(_res.errors))
_json.dumps({
    'ok': _res.wasSuccessful() and _res.testsRun > 0,
    'total': _res.testsRun,
    'passed': _passed,
    'failed': len(_res.failures),
    'errors': len(_res.errors),
    'tests': getattr(_res, 'cases', [])[:40],
})
`;
