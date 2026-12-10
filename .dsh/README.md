# Project agent setup (`.dsh/`)

Everything here configures the DeepSeek Harness for this workspace. It is not
part of the CAD package; `pip install -e .` never reads it.

## `skills/` — 12 CADCraft agent skills

Vendored from [`full-aigc-skills/cadcraft-skills`](https://github.com/full-aigc-skills/cadcraft-skills)
at commit `42ec4b9`, package version `0.1.0-dev.20261018.2` (Apache-2.0).
Provenance and the exact list: [`cadcraft-skills.source.json`](cadcraft-skills.source.json).

The harness skill provider (`@deepseek-ai/dsh-skill-filesystem`) scans
`<project>/.dsh/skills/<name>/SKILL.md` at rank 100, so the skills appear in this
workspace only, without installing anything globally.

Refresh after updating the source checkout:

```powershell
Copy-Item -Recurse -Force cadcraft\cadcraft-skills\skills\* .dsh\skills\
```

The skills drive the external **CADCraft CLI/MCP**, not this repository's Python
`cadcraft` package. Without `cadcraft-cli` on `PATH` they can describe a job but
not run one.

## `bundles/mcp-cadcraft/` — the MCP connection

A configuration-only bundle that inserts `@deepseek-ai/dsh-mcp-client`:

| Setting | Value |
|---|---|
| server name | `cadcraft` (tools appear as `mcp__cadcraft__*`) |
| command | `cadcraft-cli mcp --connect 127.0.0.1:7979 --lazy` |
| mode | bridged to the running CADCraft window |

Install or reinstall it with the `plugin_manager` tool
(`action: install_bundle`, target: this directory). Bump `version` in
`package.json` first if the bundle is already installed — the manager keys on the
package name and refuses a same-version reinstall.

**Machine-specific:** `cordis.patch.yml` pins `cwd` to this checkout so relative
drawing paths land here. Change that line on another machine, or drop it to
inherit the harness working directory.

Start the app before using the tools:

```powershell
cadcraft.exe <drawing.dxf> --control 7979
```

CADCraft 0.21 deprecates `mcp --connect`; a later release will find the open
window itself. `--lazy` keeps the harness starting even when the app is closed —
tool calls then fail with a clear connection error instead of blocking startup.

## `*.install.json` — what was installed and how it was verified

`cadcraft-cli.install.json`, `mcp-cadcraft.install.json` and
`cadcraft-skills.source.json` record versions, hashes, verification steps and the
known limitations (version skew, unconfined file access, the signed-only
updater). Read them before upgrading.

## `tools/` — development scripts

| Script | Purpose |
|---|---|
| `bridge_call.py` | call one MCP tool on the running app and save an image result |
| `bridge_demo.py` | end-to-end bridge check (list tools, draw, render) |
| `probe_mcp.py` | raw JSON-RPC handshake against any stdio MCP server |
| `fix-dynamic-imports.mjs` | codemod: `import(path)` → `import(pathToFileURL(...))` |
| `fix-url-pathname.mjs` | codemod: `new URL(...).pathname` → `fileURLToPath(...)` |
| `scan-imports.mjs`, `list-unsafe-imports.mjs` | report the two patterns above |
| `diag-main.mjs`, `diag-hooks.mjs` | module loader hook that names the importer on a resolve failure |

`partcraft-windows-patch.md` documents the 190-file portability fix applied to
the separate `cadcraft/partcraft` checkout (not in this repository).
