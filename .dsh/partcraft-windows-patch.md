# PartCraft on Windows — test harness patch

Repo: `cadcraft/partcraft` (`getcadcraft/partcraft`), commit `900d5e4`, branch `main`, Apache-2.0.
Working tree is now dirty with the changes described here. Nothing was committed.

## Result

| | before | after |
|---|---|---|
| `npm test -- --no-python` | 1 of 7 files passed | **6 of 7 files passed** |
| individual checks | crashed at import | 538 (craftscript) + 118→119 (sw) + the rest all green |

Remaining failure: `test-partcraft.mjs`, blocked by an optional-oracle import that is not
mapped anywhere in this checkout — see "Not fixed" below. It is not a Windows issue.

## Three Windows portability defects, three fixes

### 1. Dynamic import of a bare absolute path (983 sites)

Node's ESM loader rejects `import('D:\repo\x.mjs')` with
`ERR_UNSUPPORTED_ESM_URL_SCHEME` ("Received protocol 'd:'"). A path must be a file URL.

```js
- await import(path.join(ROOT, 'lib/pyhost/schema.js'))
+ await import(pathToFileURL(path.join(ROOT, 'lib/pyhost/schema.js')).href)
```

Covered shapes: `path.join(...)`, `path.resolve(...)`, and concatenations/templates whose
leading identifier is a path constant built from those (e.g. `DEV + 'vec.js'`).
Bare identifiers that already receive URLs (`import(url)`, `import(DEVURL + …)`) and relative
string literals were deliberately left alone.

Tool: `.dsh/tools/fix-dynamic-imports.mjs` (idempotent; skips comments, strings, template holes).

### 2. `new URL(...).pathname` used as a filesystem path (14 sites)

```js
- const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
+ const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
```

On Windows `pathname` is `/D:/repo/bin`, so `path.resolve` produced `D:\D:\repo` — the doubled
drive seen in the errors. `fileURLToPath` is the portable accessor (and percent-decodes).

Tool: `.dsh/tools/fix-url-pathname.mjs`.

### 3. App code: `vendorUrl()` returned a drive-rooted path (`app/cs-lib-io.js`)

```js
- if (u.protocol === 'file:') return { url: u.href, path: decodeURIComponent(u.pathname) };
+ if (u.protocol === 'file:') {
+   const p = decodeURIComponent(u.pathname);
+   return { url: u.href, path: /^\/[A-Za-z]:[\\/]/.test(p) ? p.slice(1) : p };
+ }
```

`wasmoon` (Lua) was handed `/D:/…/glue.wasm`, which became `D:\D:\…` — all 23 "Lua adapter"
checks in `test-craftscript.mjs` failed on it. Browser pages take the `http:` branch, so the
web behaviour is unchanged.

## Also changed

- `tests/bin/test-partcraft-sw.mjs:621` — the assertion expected British "millimetres" while
  `app/lang/en.json` (`xch.swimp.what.units`) says "millimeters", so the "inches" check failed on
  any OS. The regex now accepts either spelling; it still asserts the refusal and the message.
  Review this one: it is a copy/assertion mismatch, not a path bug.

## Not fixed

`test-partcraft.mjs` reaches `await import('replicad-opencascadejs')` from
`app/dev/exact-client.js` — a bare specifier that appears in **neither**
`app/manifest.json` imports (10 entries) nor the `devshell/index.html` import map. The OpenCascade
oracle files are present after `--oracles`, but nothing maps the package name, which is
platform-independent. It needs the build that injects that mapping (Studio), or a decision to add
it here.

## Environment notes

- `python3` is the Microsoft Store alias stub, so the Python-based oracle checks are skipped
  (`--no-python` just makes that quiet).
- `npm ci` fails for some test tools because their lockfiles are stale in the `.cc-test` mirror;
  `npm install` in `.cc-test/tools/partcraft-test` works and is what made the OCCT checks run.
- `.cc-test/`, `devshell/vendor/` and `dist/` are gitignored build artefacts.

## Revert

```sh
cd cadcraft/partcraft
git checkout -- .        # discard all 190 file edits
```
