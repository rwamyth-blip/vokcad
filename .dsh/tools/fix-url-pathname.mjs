/**
 * Replace filesystem uses of `new URL(...).pathname` with `fileURLToPath(...)`.
 *
 * `new URL(import.meta.url).pathname` yields `/D:/repo/file.mjs` on Windows, so any
 * `path.dirname/path.resolve/path.join` built from it produces `D:\D:\repo\...`.
 * `fileURLToPath` is the portable accessor and also percent-decodes.
 *
 * Rewrites:
 *   new URL('x', import.meta.url).pathname  ->  fileURLToPath(new URL('x', import.meta.url))
 *   new URL(import.meta.url).pathname       ->  fileURLToPath(import.meta.url)
 *
 * Usage: node fix-url-pathname.mjs <dir>... [--apply]
 */

import fs from 'node:fs';
import path from 'node:path';

const SKIP_DIRS = new Set(['node_modules', 'vendor', 'dist', '.git', '.cc-test']);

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

function ensureFileURLToPath(src) {
  if (/import\s*\{[^}]*\bfileURLToPath\b[^}]*\}\s*from\s*'node:url'/.test(src)) return src;
  const named = src.match(/import\s*\{([^}]*)\}\s*from\s*'node:url';/);
  if (named) {
    const body = named[1].trim().replace(/,$/, '');
    return src.replace(
      named[0],
      body ? `import { ${body}, fileURLToPath } from 'node:url';` : "import { fileURLToPath } from 'node:url';",
    );
  }
  const ns = src.match(/import\s+\*\s+as\s+(\w+)\s+from\s*'node:url';/);
  if (ns) return src.replace(ns[0], `${ns[0]} const { fileURLToPath } = ${ns[1]};`);
  const line = "import { fileURLToPath } from 'node:url';\n";
  if (src.startsWith('#!')) {
    const eol = src.indexOf('\n');
    if (eol >= 0) return src.slice(0, eol + 1) + line + src.slice(eol + 1);
  }
  const firstImport = src.match(/^import[^\n]*\n/m);
  if (firstImport) return src.replace(firstImport[0], line + firstImport[0]);
  return line + src;
}

const argv = process.argv.slice(2);
const apply = argv.includes('--apply');
const roots = argv.filter((a) => !a.startsWith('--')).map((d) => path.resolve(d));

let files = 0;
let sites = 0;
const touched = [];

for (const root of roots) {
  for (const file of walk(root)) {
    const src = fs.readFileSync(file, 'utf8');
    let next = src;

    // new URL(<anything but a bare import.meta.url>, import.meta.url).pathname
    next = next.replace(/new URL\(([^()]*(?:\([^()]*\))?[^()]*),\s*import\.meta\.url\)\.pathname/g, (all, arg) => {
      if (arg.trim() === 'import.meta.url') return all;
      return `fileURLToPath(new URL(${arg}, import.meta.url))`;
    });

    // new URL(import.meta.url).pathname
    next = next.replace(/new URL\(import\.meta\.url\)\.pathname/g, 'fileURLToPath(import.meta.url)');

    if (next === src) continue;
    files += 1;
    sites += (src.match(/\.pathname/g) || []).length - (next.match(/\.pathname/g) || []).length;
    touched.push(path.relative(process.cwd(), file));
    if (apply) fs.writeFileSync(file, ensureFileURLToPath(next));
  }
}

touched.sort();
for (const f of touched) console.log('  ' + f);
console.log(`\n${sites} replacements in ${files} files${apply ? ' — REWRITTEN' : ' — dry run'}`);
