/**
 * List dynamic imports whose specifier is not a safe string literal or URL.
 *
 * Usage: node list-unsafe-imports.mjs <dir> [more dirs...]
 */

import fs from 'node:fs';
import path from 'node:path';

const SKIP = new Set(['node_modules', 'vendor', 'dist', '.git', '.cc-test']);

function walk(dir, out = []) {
  let entries;
  try {
    entries = fs.readdirSync(dir, { withFileTypes: true });
  } catch {
    return out;
  }
  for (const e of entries) {
    if (e.isDirectory()) {
      if (!SKIP.has(e.name)) walk(path.join(dir, e.name), out);
    } else if (/\.(mjs|js)$/.test(e.name)) out.push(path.join(dir, e.name));
  }
  return out;
}

const files = [];
for (const root of process.argv.slice(2)) walk(root, files);

let count = 0;
for (const file of files) {
  const src = fs.readFileSync(file, 'utf8');
  const lines = src.split('\n');
  // line-based heuristic, good enough to locate offenders for a human read
  lines.forEach((line, idx) => {
    const m = line.match(/\bimport\(\s*([^')"`\s][^)]*)/);
    if (!m) return;
    const arg = m[1].trim();
    if (/^(pathToFileURL|'|"|`)/.test(arg)) return;
    if (/^file:|^data:|^https?:/.test(arg)) return;
    count++;
    console.log(`${file.replace(/^.*partcraft[\\/]/, '')}:${idx + 1}: import(${arg.slice(0, 90)}`);
  });
}
console.log(`\n${count} unsafe dynamic import sites`);
