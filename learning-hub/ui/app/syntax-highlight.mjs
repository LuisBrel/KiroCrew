/** Zero-dependency single-pass syntax highlighter mapping onto render-client `.tok-*` tokens.
 *  Builds pure DocumentFragments via createTextNode (never innerHTML). */

const LANG_META = Object.freeze({
  python: {id: 'python', label: 'Python', badge: 'PY'},
  sql: {id: 'sql', label: 'SQL', badge: 'SQL'},
  markdown: {id: 'markdown', label: 'Markdown', badge: 'MD'},
  json: {id: 'json', label: 'JSON', badge: 'JSON'},
  javascript: {id: 'javascript', label: 'JavaScript', badge: 'JS'},
  typescript: {id: 'typescript', label: 'TypeScript', badge: 'TS'},
  bash: {id: 'bash', label: 'Shell', badge: 'SH'},
  yaml: {id: 'yaml', label: 'YAML', badge: 'YML'},
  css: {id: 'css', label: 'CSS', badge: 'CSS'},
  markup: {id: 'markup', label: 'HTML / XML', badge: 'HTML'},
  text: {id: 'text', label: 'Plain Text', badge: 'TXT'},
});

export function languageFromPath(filePath) {
  const clean = String(filePath || '').trim().toLowerCase();
  const base = clean.split('/').pop() || '';
  const ext = base.includes('.') ? base.split('.').pop() : '';
  if (['py', 'pyw', 'pyi'].includes(ext)) return LANG_META.python;
  if (['sql', 'sqlite', 'ddl', 'dml'].includes(ext)) return LANG_META.sql;
  if (['md', 'markdown', 'mdx'].includes(ext)) return LANG_META.markdown;
  if (['json', 'jsonc'].includes(ext)) return LANG_META.json;
  if (['js', 'mjs', 'cjs', 'jsx'].includes(ext)) return LANG_META.javascript;
  if (['ts', 'tsx', 'mts', 'cts'].includes(ext)) return LANG_META.typescript;
  if (['sh', 'bash', 'zsh'].includes(ext)) return LANG_META.bash;
  if (['yml', 'yaml'].includes(ext)) return LANG_META.yaml;
  if (ext === 'css') return LANG_META.css;
  if (['html', 'htm', 'xml', 'svg'].includes(ext)) return LANG_META.markup;
  return LANG_META.text;
}

const PY_KEYWORDS = new Set([
  'and', 'as', 'assert', 'async', 'await', 'break', 'class', 'continue', 'def', 'del',
  'elif', 'else', 'except', 'finally', 'for', 'from', 'global', 'if', 'import', 'in',
  'is', 'lambda', 'nonlocal', 'not', 'or', 'pass', 'raise', 'return', 'try', 'while',
  'with', 'yield', 'match', 'case',
]);
const PY_LITERALS = new Set(['True', 'False', 'None', 'Ellipsis', 'NotImplemented']);
const PY_BUILTINS = new Set([
  'print', 'len', 'range', 'int', 'str', 'float', 'list', 'dict', 'set', 'tuple', 'bool',
  'type', 'isinstance', 'issubclass', 'enumerate', 'zip', 'map', 'filter', 'sum', 'min',
  'max', 'abs', 'open', 'sorted', 'reversed', 'input', 'round', 'any', 'all', 'super',
  'object', 'iter', 'next', 'hasattr', 'getattr', 'setattr', 'repr', 'format', 'divmod',
  'pow', 'hash', 'id', 'vars', 'dir', 'slice', 'frozenset', 'bytes', 'bytearray',
  'callable', 'chr', 'ord', 'hex', 'bin', 'oct', 'staticmethod', 'classmethod', 'property',
  'Exception', 'ValueError', 'TypeError', 'KeyError', 'IndexError', 'AttributeError',
  'RuntimeError', 'StopIteration', 'ZeroDivisionError', 'NotImplementedError', 'self', 'cls',
]);

const SQL_KEYWORDS = new Set([
  'SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'NOT', 'IN', 'IS', 'AS', 'JOIN', 'LEFT', 'RIGHT',
  'INNER', 'OUTER', 'FULL', 'CROSS', 'ON', 'GROUP', 'BY', 'ORDER', 'HAVING', 'LIMIT',
  'OFFSET', 'INSERT', 'INTO', 'VALUES', 'UPDATE', 'SET', 'DELETE', 'CREATE', 'TABLE',
  'VIEW', 'INDEX', 'DROP', 'ALTER', 'ADD', 'COLUMN', 'PRIMARY', 'KEY', 'FOREIGN',
  'REFERENCES', 'DISTINCT', 'UNION', 'ALL', 'CASE', 'WHEN', 'THEN', 'ELSE', 'END',
  'EXISTS', 'BETWEEN', 'LIKE', 'ILIKE', 'ASC', 'DESC', 'WITH', 'OVER', 'PARTITION',
  'RETURNING', 'DEFAULT', 'UNIQUE', 'CHECK', 'CONSTRAINT', 'IF', 'BEGIN', 'COMMIT',
  'ROLLBACK', 'TRANSACTION', 'INTEGER', 'TEXT', 'REAL', 'BLOB', 'NUMERIC', 'BOOLEAN',
  'AUTOINCREMENT', 'NATURAL', 'USING', 'EXPLAIN', 'PRAGMA',
]);
const SQL_LITERALS = new Set(['NULL', 'TRUE', 'FALSE']);
const SQL_BUILTINS = new Set([
  'COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'COALESCE', 'CAST', 'ROUND', 'LOWER', 'UPPER',
  'LENGTH', 'SUBSTR', 'SUBSTRING', 'TRIM', 'NOW', 'DATE', 'EXTRACT', 'NULLIF',
  'ROW_NUMBER', 'RANK', 'DENSE_RANK', 'LAG', 'LEAD', 'CONCAT', 'ABS', 'TOTAL', 'GROUP_CONCAT',
]);

const JS_KEYWORDS = new Set([
  'break', 'case', 'catch', 'class', 'const', 'continue', 'debugger', 'default', 'delete',
  'do', 'else', 'export', 'extends', 'finally', 'for', 'function', 'if', 'import', 'in',
  'instanceof', 'let', 'new', 'return', 'super', 'switch', 'this', 'throw', 'try',
  'typeof', 'var', 'void', 'while', 'with', 'yield', 'async', 'await', 'of', 'static',
  'get', 'set', 'from', 'as', 'interface', 'type', 'enum', 'implements', 'declare',
]);
const JS_LITERALS = new Set(['true', 'false', 'null', 'undefined', 'NaN', 'Infinity']);
const JS_BUILTINS = new Set([
  'console', 'Math', 'JSON', 'Object', 'Array', 'String', 'Number', 'Boolean', 'Promise',
  'Map', 'Set', 'WeakMap', 'Date', 'Error', 'RegExp', 'Symbol', 'BigInt', 'window', 'document',
]);

const SH_KEYWORDS = new Set([
  'if', 'then', 'else', 'elif', 'fi', 'for', 'while', 'until', 'do', 'done', 'case', 'esac',
  'in', 'function', 'select', 'return', 'exit', 'export', 'local', 'readonly', 'unset',
  'shift', 'break', 'continue', 'source', 'alias',
]);
const SH_BUILTINS = new Set([
  'echo', 'cd', 'ls', 'cat', 'grep', 'rg', 'sed', 'awk', 'printf', 'read', 'test', 'pwd',
  'mkdir', 'rmdir', 'rm', 'cp', 'mv', 'chmod', 'touch', 'head', 'tail', 'sort', 'uniq',
  'wc', 'find', 'xargs', 'curl', 'git', 'python', 'python3', 'pytest', 'node', 'npm', 'env',
]);

const REGEX_BY_LANG = Object.freeze({
  python: /(?<com>#[^\n]*)|(?<str>(?:\b[rRbBuUfF]{1,2})?(?:"""[\s\S]*?(?:"""|$)|'''[\s\S]*?(?:'''|$)|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?))|(?<dec>@[A-Za-z_][\w.]*)|(?<fn>(?<=\b(?:def|class)\s+)[A-Za-z_]\w*)|(?<num>\b(?:0[xXbBoO][0-9a-fA-F_]+|\d[\d_]*(?:\.[\d_]*)?(?:[eE][+-]?\d+)?j?)\b|\.\d[\d_]*(?:[eE][+-]?\d+)?j?\b)|(?<word>\b[A-Za-z_]\w*\b)/gm,
  sql: /(?<com>--[^\n]*|\/\*[\s\S]*?(?:\*\/|$))|(?<str>'(?:''|[^'])*'?)|(?<key>"(?:""|[^"])*"|`[^`]*`|\[[^\]]*\])|(?<num>\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b)|(?<word>\b[A-Za-z_][A-Za-z0-9_]*\b)/gm,
  json: /(?<key>"(?:\\.|[^"\\\n])*"(?=\s*:))|(?<str>"(?:\\.|[^"\\\n])*")|(?<lit>\b(?:true|false|null)\b)|(?<num>-?\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b)/gm,
  javascript: /(?<com>\/\/[^\n]*|\/\*[\s\S]*?(?:\*\/|$))|(?<str>`(?:\\[\s\S]|[^`\\])*`?|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?)|(?<fn>(?<=\bfunction\s+)[A-Za-z_$][\w$]*|\b[A-Za-z_$][\w$]*(?=\s*\())|(?<num>\b(?:0[xXbBoO][0-9a-fA-F_]+n?|\d[\d_]*(?:\.[\d_]*)?(?:[eE][+-]?\d+)?n?)\b)|(?<word>\b[A-Za-z_$][\w$]*\b)/gm,
  bash: /(?<com>#[^\n]*)|(?<str>"(?:\\[\s\S]|[^"\\])*"?|'[^']*'?)|(?<var>\$(?:\{[^}]+\}|[A-Za-z_]\w*|[0-9@#?*!$]))|(?<num>\b\d+(?:\.\d+)?\b)|(?<word>\b[A-Za-z_][A-Za-z0-9_-]*\b)/gm,
  yaml: /(?<com>#[^\n]*)|(?<key>^[ \t]*(?:-[ \t]+)?[A-Za-z0-9_.-]+(?=[ \t]*:))|(?<str>"(?:\\.|[^"\\\n])*"?|'(?:''|[^'])*'?)|(?<lit>\b(?:true|false|null|yes|no|on|off)\b)|(?<num>\b-?\d+(?:\.\d+)?\b)/gm,
  css: /(?<com>\/\*[\s\S]*?(?:\*\/|$))|(?<str>"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?)|(?<dec>@[A-Za-z-]+|:[A-Za-z-]+)|(?<var>--[A-Za-z0-9-]+)|(?<key>[A-Za-z-]+(?=\s*:))|(?<num>-?\b\d+(?:\.\d+)?(?:px|em|rem|%|vh|vw|dvh|s|ms|deg)?\b|#[0-9a-fA-F]{3,8}\b)/gm,
  markup: /(?<com><!--[\s\S]*?(?:-->|$))|(?<str>"(?:[^"\\]|\\.)*"?|'(?:[^'\\]|\\.)*'?)|(?<kw><\/?[A-Za-z][A-Za-z0-9:-]*|\/?>)|(?<key>\b[A-Za-z_:][A-Za-z0-9_.:-]*(?=\s*=))/gm,
  markdown: /(?<kw>^#{1,6}[ \t]+[^\n]*$|^```[^\n]*$|^---+$)|(?<fn>^[ \t]*(?:[-*+]|\d+\.)[ \t]+|^[ \t]*>[ \t]*)|(?<str>`[^`\n]+`)|(?<key>\[[^\]\n]+\]\([^)\n]+\)|\*\*[^*\n]+\*\*)|(?<com>_[^_\n]+_|<!--[\s\S]*?(?:-->|$))/gm,
});

function classifyToken(langId, groups, raw) {
  if (groups.com) return 'tok-com';
  if (groups.str) return 'tok-str';
  if (groups.dec) return 'tok-dec';
  if (groups.var) return 'tok-var';
  if (groups.key) return 'tok-key';
  if (groups.fn) return 'tok-fn';
  if (groups.num) return 'tok-num';
  if (groups.lit) return 'tok-lit';
  if (groups.kw) return 'tok-kw';
  if (groups.word) {
    if (langId === 'python') {
      if (PY_LITERALS.has(raw)) return 'tok-lit';
      if (PY_KEYWORDS.has(raw)) return 'tok-kw';
      if (PY_BUILTINS.has(raw)) return 'tok-bi';
    } else if (langId === 'sql') {
      const upper = raw.toUpperCase();
      if (SQL_LITERALS.has(upper)) return 'tok-lit';
      if (SQL_KEYWORDS.has(upper)) return 'tok-kw';
      if (SQL_BUILTINS.has(upper)) return 'tok-bi';
    } else if (langId === 'javascript' || langId === 'typescript') {
      if (JS_LITERALS.has(raw)) return 'tok-lit';
      if (JS_KEYWORDS.has(raw)) return 'tok-kw';
      if (JS_BUILTINS.has(raw)) return 'tok-bi';
    } else if (langId === 'bash') {
      if (SH_KEYWORDS.has(raw)) return 'tok-kw';
      if (SH_BUILTINS.has(raw)) return 'tok-bi';
    }
  }
  return '';
}

export function highlightToFragment(doc, source, langId) {
  const frag = doc.createDocumentFragment();
  const text = String(source ?? '');
  const baseRe = REGEX_BY_LANG[langId] || (langId === 'typescript' ? REGEX_BY_LANG.javascript : null);
  if (!baseRe || !text) {
    frag.appendChild(doc.createTextNode(text + (text.endsWith('\n') || !text ? ' ' : '')));
    return frag;
  }

  const re = new RegExp(baseRe.source, baseRe.flags);
  let lastIdx = 0;
  let match;
  while ((match = re.exec(text)) !== null) {
    if (match.index > lastIdx) {
      frag.appendChild(doc.createTextNode(text.slice(lastIdx, match.index)));
    }
    const raw = match[0];
    if (!raw) {
      const nextIdx = Math.min(text.length, re.lastIndex + 1);
      if (nextIdx > lastIdx) frag.appendChild(doc.createTextNode(text.slice(lastIdx, nextIdx)));
      re.lastIndex = nextIdx;
      lastIdx = nextIdx;
      continue;
    }
    const cls = classifyToken(langId, match.groups || {}, raw);
    if (cls) {
      const span = doc.createElement('span');
      span.className = cls;
      span.textContent = raw;
      frag.appendChild(span);
    } else {
      frag.appendChild(doc.createTextNode(raw));
    }
    lastIdx = re.lastIndex;
  }
  if (lastIdx < text.length) {
    frag.appendChild(doc.createTextNode(text.slice(lastIdx)));
  }
  if (!text || text.endsWith('\n')) {
    frag.appendChild(doc.createTextNode(' '));
  }
  return frag;
}
