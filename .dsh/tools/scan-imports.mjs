/**
 * Find dynamic `import(<non-URL>)` calls whose specifier is a filesystem path,
 * which Node rejects on Windows ("Received protocol 'd:'").
 *
 * Usage:
 *   node scan-imports.mjs <root>          report only
 *   node scan-imports.mjs <root> --apply  rewrite to pathToFileURL(...).href
 */

import fs from 'node:fs';
import path from 'node:path';

/** Specifiers that are already fine: string literals that are URLs or relative. */
const SAFE_PREFIXES = ["'node:", '"node:', "'file:", '"file:', "'./", '"./', "'../", '"../', "'data:", '"data:', "'http:", '"http:', "'https:", '"https:'];

/** Expressions that mean "an absolute filesystem path" in this repository. */
const PATH_CALLS = ['path.join(', 'path.resolve(', 'pathToFileURL('];

function balancedParenEnd(src, openIndex) {
  let depth = 0;
  let quote = null;
  for (let i = openIndex; i < src.length; i++) {
    const c = src[i];
    if (quote) {
      if (c === '\\') i++;
      else if (c === quote) quote = null;
      continue;
    }
    if (c === '"' || c === "'" || c === '`') {
      quote = c;
      continue;
    }
    if (c === '(') depth++;
    else if (c === ')') {
      depth--;
      if (depth === 0) return i;
    }
  }
  return -1;
}

function classify(inner) {
  const t = inner.trim();
  if (SAFE_PREFIXES.some((p) => t.startsWith(p))) return 'safe';
  if (t.startsWith('pathToFileURL(')) return 'safe';
  if (PATH_CALLS.some((p) => t.startsWith(p))) return 'path';
  return t.startsWith("'") || t.startsWith('"') || t.startsWith('`') ? 'literal' : 'other';
}

function ensurePathToFileURL(src) {
  // Already imported somewhere?
  if (/import\s*\{[^}]*\bpathToFileURL\b[^}]*\}\s*from\s*'node:url'/.test(src)) return src;
  const named = src.match(/import\s*\{([^}]*)\}\s*from\s*'node:url';/);
  if (named) {
    const body = named[1].trim();
    return src.replace(named[0], `import { ${body}${body.endsWith(',') ? '' : ','} pathToFileURL } from 'node:url';`);
  }
  const anyUrl = src.match(/import\s+\*\s+as\s+(\w+)\s+from\s*'node:url';/);
  if (anyUrl) return src.replace(anyUrl[0], `${anyUrl[0]} const { pathToFileURL } = ${anyUrl[1]};`);
  // Insert after the first import line, or at the top.
  const firstImport = src.match(/^(import[^\n]*\n)/m);
  if (firstImport) return src.replace(firstImport[0], `${firstImport[0]}import { pathToFileURL } from 'node:url';\n`);
  return `import { pathToFileURL } from 'node:url';\n${src}`;
}

function walk(dir, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === 'node_modules' || entry.name === 'vendor' || entry.name === 'dist' || entry.name === '.git') continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full, out);
    else if (entry.name.endsWith('.mjs') || entry.name.endsWith('.js')) out.push(full);
  }
  return out;
}

const root = path.resolve(process.argv[2] ?? '.');
const apply = process.argv.includes('--apply');

let files = 0;
let sites = 0;
const report = [];

for (const file of walk(root)) {
  let src = fs.readFileSync(file, 'utf8');
  let changed = 0;
  const edits = [];

  for (let i = 0; i < src.length; i++) {
    if (!src.startsWith('import(', i)) continue;
    const open = i + 'import'.length;
    const close = balancedParenEnd(src, open);
    if (close < 0) continue;
    const inner = src.slice(open + 1, close);
    const kind = classify(inner);
    if (kind !== 'path' && kind !== 'literal' && kind !== 'other') continue;
    if (kind !== 'path') continue; // only rewrite clear filesystem-path calls for now
    edits.push({ start: open + 1, end: close, text: `pathToFileURL(${inner.trim()}).href` });
    changed++;
  }

  if (!changed) continue;
  files++;
  sites += changed;
  report.push(`${changed.toString().padStart(3)}  ${path.relative(root, file)}`);

  if (apply) {
    for (const edit of edits.reverse()) src = src.slice(0, edit.start) + edit.text + src.slice(edit.end);
    src = ensurePathToFileURL(src);
    fs.writeFileSync(file, src);
  }
}

report.sort((a, b) => b.localeCompare(a));
console.log(report.join('\n'));
console.log(`\n${sites} call sites in ${files} files${apply ? ' (rewritten)' : ' (dry run)'}`);
