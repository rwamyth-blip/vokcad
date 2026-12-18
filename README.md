# vokcad

CAD drafting with a **Rust core** and a **Python API**. The Rust extension does the
geometry; Python turns it into DXF drawings you can open in any CAD application.

The repository ships the `cadcraft` Python package and three drafting modules built
on it:

| Module | What it writes |
|---|---|
| `cadcraft.floorplan` | a walled metric floor plan — exterior and interior walls with real openings, doors with swing arcs, window symbols, stairs, a porch, room labels and dimensions |
| `cadcraft.houseplan` | the same plan restretched to golden-ratio proportions (1 : 1.618), optionally with Thai room names on a TrueType style |
| `cadcraft.perspective` | a 3D model (round pods, ribbed cones, decks, railings, octagonal courts) projected through a pinhole camera, with back-face culling and roof occlusion masks |

## Requirements

- Rust and Cargo — <https://rustup.rs/>
- Python 3.9 or newer
- For PNG renders only: `matplotlib` and `pillow`

## Install

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -U pip
.\.venv\Scripts\python.exe -m pip install -e .
cargo build --release -p cadcraft
```

`pip install -e .` builds the extension through the `maturin` backend, so Cargo has
to be on `PATH`.

### Windows one-click installers

Double-click **`Vokcad Installation.bat`** (or run it from a terminal). It runs the
steps in order and writes `install-vokcad.log`:

1. Windows 10/11 x64 check
2. git, Python 3.9+, Cargo required
3. create `.venv`, upgrade pip
4. `pip install -e .`
5. `cargo build --release -p cadcraft`
6. write the four example drawings to `out\`
7. tests (`tests\test_cadcraft.py`, 18 checks)

Flags: `-Render` also writes PNG previews, `-SkipBuild` and `-SkipTests` skip those
steps. The batch file is only a wrapper; the work is in
`scripts\install-vokcad.ps1`.

**`Install DeepSeek Harness.bat`** (Windows) and **`Install DeepSeek Harness.command`**
(macOS, Apple Silicon) are a separate downloader for the DeepSeek Harness desktop
app. They read the official update feed the app itself uses, download the package
it names, check size and SHA-512, and stop if either differs.

| Platform | Feed | Package |
|---|---|---|
| Windows 10/11 x64 | `.../feeds/win-x64/stable.yml` | `deepseek-harness-<v>-win-x64.exe` |
| macOS Apple Silicon (arm64) | `.../feeds/mac-arm64/stable-mac.yml` | `deepseek-harness-<v>-mac-arm64.zip` |

Checked 2026-12-18 (version 0.3.0-rc.4): no official desktop feed exists for
Windows arm64, macOS Intel (x64), Linux or iOS at these paths — `-List` shows what
the feeds currently offer. The PowerShell script takes `-Platform win-x64|mac-arm64`
with `-List`, `-DryRun`, `-Install`, `-Silent`, `-Channel NAME`, `-OutDir DIR`; the
macOS shell script (`scripts/install-deepseek-harness.sh`) takes `--install`,
`--dry-run`, `--channel`, `--out`. On Windows the batch file is the wrapper. Neither
downloads anything until the feed has been read and its hash is known.

## Use

```python
import cadcraft

# rectangle corners from the Rust core
print(cadcraft.get_box_vertices(150, 80))
# [(0.0, 0.0), (150.0, 0.0), (150.0, 80.0), (0.0, 80.0)]

cadcraft.generate_blueprint(150, 80, "draft.dxf")          # one closed rectangle
cadcraft.build_reference_house("floorplan.dxf")            # walled metric plan
cadcraft.build_golden_house("golden.dxf", thai=True)       # 1:1.618 plan, Thai labels
cadcraft.build_tandem_perspective("perspective.dxf")       # 3D view
```

Or from the command line:

```powershell
.\.venv\Scripts\python.exe -m cadcraft.floorplan floorplan.dxf
.\.venv\Scripts\python.exe -m cadcraft.houseplan golden.dxf --thai
.\.venv\Scripts\python.exe -m cadcraft.perspective perspective.dxf
```

Units are metres (`$INSUNITS = 6`). Dimensions must be finite and greater than
zero: the Rust core raises `ValueError` rather than emitting degenerate or
inverted geometry.

## Test

```powershell
.\.venv\Scripts\python.exe tests\test_cadcraft.py     # 18 checks, no pytest needed
.\.venv\Scripts\python.exe -m pytest tests            # same checks under pytest
```

Render a result to look at it:

```powershell
.\.venv\Scripts\python.exe -m pip install matplotlib pillow
.\.venv\Scripts\python.exe tests\render_draft.py floorplan.dxf floorplan.png
.\.venv\Scripts\python.exe tests\render_perspective.py perspective.dxf perspective.png --masks
```

## Layout

```
crates/cadcraft/     Rust extension (PyO3): rectangle corners, validated
python/cadcraft/     the package: geometry, drafting, floor plan, house plan, perspective
tests/               regression suite and DXF -> PNG helpers
floorplan/           rendered examples
docs/                AI install prompt for Windows 10/11
.dsh/                agent skills and the CADCraft MCP connection for this workspace
```

## Scope

The plans are schematic, not construction documents: no door/window schedules,
wall types, levels or title blocks beyond the note on the sheet, and the room
layouts are inferred from reference images rather than measured. The perspective
ships as a clean wireframe with its occlusion masks on a layer that stays off;
turn the layer on to plot with hidden surfaces.

## Optional: CADCraft desktop

The separate CADCraft application can display these files and be driven over MCP.
`.dsh/bundles/mcp-cadcraft` connects a running CADCraft window to a DeepSeek
Harness agent; `.dsh/README.md` explains the setup and its machine-specific path.

## License

MIT — see [LICENSE](LICENSE).
