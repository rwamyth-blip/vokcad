# AI install prompt — Windows 10/11 (DeepSeek Harness)

A copy-paste brief for an agent running in **DeepSeek Harness** on Windows 10 or 11.
It installs this repository, builds the Rust core, renders the example drawings and
runs the test suite, then reports what actually happened.

The agent needs shell access (the `pwsh` tool) and the repository checked out.

---

## Prompt (ไทย)

```text
ติดตั้งและตรวจสอบโปรเจกต์ vokcad บน Windows 10/11 ให้ใช้งานได้จริง

บริบท
- โปรเจกต์: CAD drafting ด้วย Rust (PyO3 extension) + Python (ezdxf)
- อยู่ใน working directory ปัจจุบัน ห้าม clone ใหม่ทับ
- ใช้ PowerShell (pwsh) เท่านั้น

ขั้นที่ 1 — ตรวจ prerequisites (ถ้าขาดให้รายงานแล้วหยุด ไม่ต้องเดา)
  python --version        ต้อง >= 3.9
  cargo --version
  git --version

ขั้นที่ 2 — สร้าง environment
  python -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -U pip
  .\.venv\Scripts\python.exe -m pip install -e .
  หมายเหตุ: การติดตั้งใช้ maturin build backend จึงต้องมี cargo และต่อเน็ตได้

ขั้นที่ 3 — build Rust core
  cargo build --release -p cadcraft
  ต้องได้ target\release\cadcraft.dll และ cadcraft ที่ import ได้จาก Python

ขั้นที่ 4 — สร้างแบบตัวอย่าง (ต้องได้ไฟล์จริงทุกไฟล์)
  .\.venv\Scripts\python.exe -m cadcraft.floorplan out\house_plan.dxf
  .\.venv\Scripts\python.exe -m cadcraft.houseplan out\golden_house.dxf
  .\.venv\Scripts\python.exe -m cadcraft.houseplan out\golden_house_th.dxf --thai
  .\.venv\Scripts\python.exe -m cadcraft.perspective out\tandem3.dxf

ขั้นที่ 5 — เรนเดอร์ PNG เพื่อตรวจด้วยตา (ติดตั้งเพิ่มได้ เป็น dev dependency)
  .\.venv\Scripts\python.exe -m pip install matplotlib pillow
  .\.venv\Scripts\python.exe tests\render_draft.py out\house_plan.dxf out\house_plan.png
  .\.venv\Scripts\python.exe tests\render_perspective.py out\tandem3.dxf out\tandem3.png --masks
  เปิดภาพดูและบอกว่าอะไรผิดปกติ (เส้นขาด, ตัวหนังสือทับกัน, ภาพว่าง)

ขั้นที่ 6 — รันเทสต์
  .\.venv\Scripts\python.exe tests\test_cadcraft.py
  ต้องผ่าน 18/18 (ถ้ามี pytest จะรัน python -m pytest tests ก็ได้)

ขั้นที่ 7 — รายงานผลเป็นตาราง
  | ขั้น | คำสั่ง | ผล (exit code) | ไฟล์ที่ได้ | หมายเหตุ |
  และสรุปท้ายว่า: อะไรผ่าน, อะไรไม่ผ่านพร้อมสาเหตุจริง, อะไรที่ยังไม่ได้ทดสอบ

ข้อห้าม
- ห้าม commit หรือ push เว้นแต่ผู้ใช้สั่ง
- ห้ามลบหรือเขียนทับไฟล์ .dxf เดิมของผู้ใช้ ให้เขียนลง out\ หรือชื่อใหม่
- ห้ามรายงานว่าผ่านถ้ายังไม่ได้รันจริง
```

---

## Prompt (English)

```text
Install and verify the vokcad project on Windows 10/11.

Context
- CAD drafting with a Rust PyO3 extension and a Python (ezdxf) API.
- The repository is already the current working directory; do not clone over it.
- Use PowerShell (pwsh) only.

1. Prerequisites — report and stop if any is missing; do not guess
   python --version   (>= 3.9),  cargo --version,  git --version

2. Environment
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -U pip
   .\.venv\Scripts\python.exe -m pip install -e .
   (the install uses the maturin build backend, so cargo and network access are required)

3. Build the Rust core
   cargo build --release -p cadcraft
   Expect target\release\cadcraft.dll and an importable extension module.

4. Generate the example drawings (every command must produce a file)
   .\.venv\Scripts\python.exe -m cadcraft.floorplan out\house_plan.dxf
   .\.venv\Scripts\python.exe -m cadcraft.houseplan out\golden_house.dxf
   .\.venv\Scripts\python.exe -m cadcraft.houseplan out\golden_house_th.dxf --thai
   .\.venv\Scripts\python.exe -m cadcraft.perspective out\tandem3.dxf

5. Render PNGs and look at them (dev dependencies)
   .\.venv\Scripts\python.exe -m pip install matplotlib pillow
   .\.venv\Scripts\python.exe tests\render_draft.py out\house_plan.dxf out\house_plan.png
   .\.venv\Scripts\python.exe tests\render_perspective.py out\tandem3.dxf out\tandem3.png --masks
   Describe anything wrong: missing lines, overlapping text, an empty image.

6. Tests
   .\.venv\Scripts\python.exe tests\test_cadcraft.py
   All 18 checks must pass (pytest also works: python -m pytest tests).

7. Report a table: step | command | result (exit code) | files produced | notes
   Then state what passed, what failed with the real cause, and what was not tested.

Rules
- Do not commit or push unless the user asks.
- Do not overwrite the user's existing .dxf files; write to out\ or a new name.
- Never report a step as passing that was not actually run.
```

---

## Optional: the CADCraft CLI, skills and MCP bridge

Not needed for the Python package. Only if the user wants agent-driven drafting in
the CADCraft desktop app:

1. `cadcraft-cli --version` — if absent, build it from the CADCraft checkout with
   `cargo build --release -p cadcraft-cli` (see the throttling note below).
2. Copy `cadcraft/cadcraft-skills/skills/*` into `.dsh/skills/` for the 12 skills.
3. Install `.dsh/bundles/mcp-cadcraft` with the `plugin_manager` tool and start the
   app with `cadcraft.exe <drawing.dxf> --control 7979`.

---

## Known pitfalls (verified while doing this)

| Trap | What happens | What to do |
|---|---|---|
| PowerShell here-string `@"..."@` | `$INSUNITS` and friends are expanded to empty strings, so a check silently tests the wrong thing | write the Python to a `.py` file and run it |
| CADCraft git dependencies | `craft-libs` is 144 MB; `git clone` appears to hang on a throttled link | fetch the codeload tarball at the locked rev and use `[patch]` entries |
| `*.dxf` is gitignored | generated drawings never show up in `git status` | commit the rendered PNGs, or force-add a specific file |
| Thai text | the built-in stroke font is Latin only; CADCraft 0.21 scans `C:\Windows\Fonts`, so a style with `font = "leelawui.ttf"` works, older builds show blanks | use a TrueType style, or label in English |
| `cadcraft-cli mcp --connect` | deprecated in 0.21 | plain `cadcraft-cli mcp` will find the open window |
| `command_line` / `script` with LINE, PLINE | the command stays open and swallows the next lines | end each interactive command with a blank line, or use `execute` with JSON |

## Verified on

Windows 11 (build 26200), Python 3.14.7, Rust 1.99.0, Node 24.20.0 — 18/18 tests,
all four example drawings rendered, CADCraft 0.21.0 built from source.
