/**
 * Rewrite dynamic imports whose specifier is a filesystem path so Windows accepts them.
 *
 * Node's ESM loader rejects a bare Windows absolute path (`D:\...`) in a dynamic
 * import with ERR_UNSUPPORTED_ESM_URL_SCHEME. A path must be passed as a file URL:
 * `import(pathToFileURL(p).href)`, which is what the rest of this repository does.
 *
 * Two expression shapes are rewritten:
 *   1. `import(path.join(...))` / `import(path.resolve(...))`
 *   2. concatenations and templates whose leading identifier is a path constant
 *      defined in the same file from path.join/path.resolve/path.dirname/fileURLToPath
 *
 * Bare identifiers such as `import(url)` or `import(m.moduleUrl)` are left alone:
 * they already receive URLs from their caller.
 *
 * Usage:
 *   node fix-dynamic-imports.mjs <dir> [more dirs...]            dry run
 *   node fix-dynamic-imports.mjs <dir> [more dirs...] --apply    write
 */

import fs from 'node:fs';
import path from 'node:path';

const SKIP_DIRS = new Set(['node_modules', 'vendor', 'dist', '.git', '.cc-test']);

function codeMask(src) {
  const n = src.length;
  const isCode = new Uint8Array(n);
  let i = 0;

  function scanCode(inHole) {
    let depth = 0;
    while (i < n) {
      const c = src[i];
      if (c === '/' && src[i + 1] === '/') {
        while (i < n && src[i] !== '\n') i++;
        continue;
      }
      if (c === '/' && src[i + 1] === '*') {
        i += 2;
        while (i < n && !(src[i] === '*' && src[i + 1] === '/')) i++;
        i += 2;
        continue;
      }
      if (c === '"' || c === "'") {
        const quote = c;
        i++;
        while (i < n) {
          if (src[i] === '\\') {
            i += 2;
            continue;
          }
          if (src[i] === quote) {
            i++;
            break;
          }
          i++;
        }
        continue;
      }
      if (c === '`') {
        i++;
        scanTemplate();
        continue;
      }
      if (inHole) {
        if (c === '{') depth++;
        else if (c === '}') {
          if (depth === 0) {
            i++;
            return;
          }
          depth--;
        }
      }
      isCode[i] = 1;
      i++;
    }
  }

  function scanTemplate() {
    while (i < n) {
      const c = src[i];
      if (c === '\\') {
        i += 2;
        continue;
      }
      if (c === '`') {
        i++;
        return;
      }
      if (c === '$' && src[i + 1] === '{') {
        i += 2;
        scanCode(true);
        continue;
      }
      i++;
    }
  }

  scanCode(false);
  return isCode;
}

function matchingParen(src, isCode, openIndex) {
  let depth = 0;
  for (let i = openIndex; i < src.length; i++) {
    if (!isCode[i]) continue;
    if (src[i] === '(') depth++;
    else if (src[i] === ')') {
      depth--;
      if (depth === 0) return i;
    }
  }
  return -1;
}

const PATH_BUILDERS = /^(path\.join|path\.resolve|path\.dirname|fileURLToPath)\b/;

/** Identifiers this file builds from path APIs, directly or by spreading another one. */
function pathConstants(src) {
  const names = new Set();
  const decl = /(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*([^;\n]+)/g;
  let m;
  let grew = true;
  const pending = [];
  while ((m = decl.exec(src))) pending.push([m[1], m[2]]);
  while (grew) {
    grew = false;
    for (const [name, value] of pending) {
      if (names.has(name)) continue;
      const v = value.trim();
      if (PATH_BUILDERS.test(v)) {
        names.add(name);
        grew = true;
        continue;
      }
      const lead = v.match(/^([A-Za-z_$][\w$]*)\s*(\+|$)/);
      if (lead && names.has(lead[1])) {
        names.add(name);
        grew = true;
      }
    }
  }
  return names;
}

function safeArgument(inner) {
  const t = inner.trim();
  if (!t) return true;
  if (/^pathToFileURL\(/.test(t)) return true;
  if (/^'|^"|^`/.test(t)) {
    if (/^'[^']*'\s*$/.test(t) || /^"[^"]*"\s*$/.test(t)) return true; // plain string literal
    return null; // template literal: decide by its leading identifier below
  }
  return false;
}

function leadingIdentifier(t) {
  const m = t.match(/^\s*([A-Za-z_$][\w$]*)/);
  return m ? m[1] : null;
}

// --- import insertion -------------------------------------------------------

function ensurePathToFileURL(src) {
  if (/import\s*\{[^}]*\bpathToFileURL\b[^}]*\}\s*from\s*'node:url'/.test(src)) return src;
  const named = src.match(/import\s*\{([^}]*)\}\s*from\s*'node:url';/);
  if (named) {
    const body = named[1].trim().replace(/,$/, '');
    return src.replace(
      named[0],
      body ? `import { ${body}, pathToFileURL } from 'node:url';` : "import { pathToFileURL } from 'node:url';",
    );
  }
  const ns = src.match(/import\s+\*\s+as\s+(\w+)\s+from\s*'node:url';/);
  if (ns) return src.replace(ns[0], `${ns[0]} const { pathToFileURL } = ${ns[1]};`);
  const line = "import { pathToFileURL } from 'node:url';\n";
  if (src.startsWith('#!')) {
    const eol = src.indexOf('\n');
    if (eol >= 0) return src.slice(0, eol + 1) + line + src.slice(eol + 1);
  }
  const firstImport = src.match(/^import[^\n]*\n/m);
  if (firstImport) return src.replace(firstImport[0], line + firstImport[0]);
  return line + src;
}

function walk(dir, out = []) {
  let entries;
  try {
    entries = fs.readdirSync(dir, { withFileTypes: true });
  } catch {
    return out;
  }
  for (const entry of entries) {
    if (entry.isDirectory()) {
      if (!SKIP_DIRS.has(entry.name)) walk(path.join(dir, entry.name), out);
    } else if (/\.(mjs|js)$/.test(entry.name)) {
      out.push(path.join(dir, entry.name));
    }
  }
  return out;
}

// --- main -------------------------------------------------------------------

const argv = process.argv.slice(2);
const apply = argv.includes('--apply');
const roots = argv.filter((a) => !a.startsWith('--')).map((d) => path.resolve(d));

let sites = 0;
const touched = [];
const manual = [];

for (const root of roots) {
  for (const file of walk(root)) {
    const src = fs.readFileSync(file, 'utf8');
    const isCode = codeMask(src);
    const consts = pathConstants(src);
    const edits = [];

    for (let i = 0; i < src.length; i++) {
      if (!isCode[i] || !src.startsWith('import(', i)) continue;
      const open = i + 'import'.length;
      const close = matchingParen(src, isCode, open);
      if (close < 0) continue;
      const inner = src.slice(open + 1, close).trim();
      const safety = safeArgument(inner);
      if (safety === true) continue;

      const viaCall = PATH_BUILDERS.test(inner);
      const lead = leadingIdentifier(inner);
      const viaConst = lead && consts.has(lead) && !/^path\./.test(inner);

      if (viaCall || viaConst) {
        edits.push({ start: open + 1, end: close, text: `pathToFileURL(${inner}).href` });
      } else {
        manual.push(`${path.relative(process.cwd(), file)}:${lineOf(src, i)}: import(${inner.slice(0, 70)}`);
      }
    }

    if (!edits.length) continue;
    touched.push(path.relative(process.cwd(), file));
    sites += edits.length;
    if (apply) {
      let next = src;
      for (const edit of edits.slice().reverse()) {
        next = next.slice(0, edit.start) + edit.text + next.slice(edit.end);
      }
      fs.writeFileSync(file, ensurePathToFileURL(next));
    }
  }
}

function lineOf(src, index) {
  let n = 1;
  for (let i = 0; i < index; i++) if (src.charCodeAt(i) === 10) n++;
  return n;
}

touched.sort();
for (const f of touched) console.log('  ' + f);
if (manual.length) {
  console.log(`\nleft alone (bare identifiers, presumably URLs): ${manual.length}`);
  for (const m of manual.slice(0, 15)) console.log('  ' + m);
}
console.log(`\n${sites} call sites in ${touched.length} files${apply ? ' — REWRITTEN' : ' — dry run'}`);
