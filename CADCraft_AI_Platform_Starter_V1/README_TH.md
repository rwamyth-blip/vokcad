# CADCraft AI Platform Starter V1 (Windows 11)

ชุดเริ่มต้นสำหรับต่อยอด CADCraft ด้วย AI โดย **ไม่แก้ไขหรือคัดลอกทับ CAD Core เดิม**  
Repository ต้นฉบับ: https://github.com/storytold/cadcraft

## แนวทางสำคัญ
- CADCraft ต้นฉบับเป็นแอป native Rust/egui และมี CLI/MCP/JSON control channel
- ชุดนี้เป็น **overlay/starter แยกส่วน** ไม่ใช่ source code ของ CADCraft และไม่ได้ bundle CADCraft
- ให้ clone CADCraft อย่างเป็นทางการก่อน แล้ววางโฟลเดอร์ `ai-platform` และ `tools` จาก ZIP นี้ลงใน root ของ repo
- ก่อนเชื่อมคำสั่ง CAD จริง ให้ตรวจ `docs/control-protocol.md`, `docs/cli.md` และ output ของ `cadcraft-cli --help` ในเวอร์ชันที่ติดตั้ง
- V1 ใช้ mock planner ได้โดยไม่ต้องมี API key; ยังไม่รันคำสั่ง CAD อัตโนมัติจริง

## โครงสร้างที่ใช้
```text
cadcraft/                         # clone จาก upstream; ห้ามแทนที่
├── apps/
├── crates/
├── docs/
├── examples/
├── Cargo.toml
├── ai-platform/                  # เพิ่มจาก starter นี้
│   ├── app/
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
└── tools/                        # เพิ่มจาก starter นี้
    ├── inspect-repository.ps1
    └── start-ai-platform.ps1
```

## 1. เตรียมเครื่อง
- Windows 11 x64
- Git
- Python 3.11+
- VS Code
- Rust toolchain ที่ตรงกับข้อกำหนดของ CADCraft upstream (README ปัจจุบันระบุ Rust 1.95+)

## 2. Clone และตรวจ Repository ต้นฉบับ
เปิด PowerShell:
```powershell
git clone https://github.com/storytold/cadcraft.git
cd cadcraft
git status --short
.\tools\inspect-repository.ps1
```
ถ้ายังไม่ได้วาง `tools` ให้รันสคริปต์จาก ZIP ก่อน หรือ copy โฟลเดอร์ `tools` เข้ามา

ตรวจสอบชื่อ package/CLI ใน checkout จริงก่อน build:
```powershell
cargo metadata --no-deps --format-version 1
cargo run --release -p cadcraft -- --sample
```
ใช้คำสั่ง CLI ตาม README/`cadcraft-cli --help` ของ checkout จริงเท่านั้น

## 3. ติดตั้ง AI Gateway
จาก root ของ repo:
```powershell
py -3.11 -m venv .venv-ai
.\.venv-ai\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r .\ai-platform\requirements.txt
Copy-Item .\ai-platform\.env.example .\ai-platform\.env
uvicorn app.main:app --app-dir .\ai-platform --host 127.0.0.1 --port 8787 --reload
```
เปิดเอกสาร API: http://127.0.0.1:8787/docs  
Health check: http://127.0.0.1:8787/health

## 4. ทดสอบ
```powershell
$body = @{
  prompt = "Create a 4 by 5 metre room outline"
  discipline = "architecture"
  project_id = "demo-project"
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8787/api/v1/plan `
  -ContentType "application/json" -Body $body
```
ผลลัพธ์เป็น **แผนคำสั่งตัวอย่าง (mock)** เท่านั้น ยังไม่ได้สั่ง CADCraft แก้ drawing จริง

## 5. เชื่อม CADCraft อย่างปลอดภัย (ขั้นถัดไป)
1. อ่าน `docs/control-protocol.md` และ `docs/cli.md` จาก upstream checkout
2. ใช้ MCP/JSON control channel/CLI ที่ upstream รองรับจริง
3. เพิ่ม adapter ใน `app/cad/adapter.py` และทดสอบแบบ read-only ก่อน
4. เพิ่ม allowlist, confirmation ก่อนแก้แบบ, timeout, audit log และ test drawing
5. อย่ารัน shell command ที่โมเดลสร้างโดยตรง และอย่าส่ง API key ไป frontend

## ข้อจำกัด V1
- AI planner ยังเป็น mock ไม่เรียกผู้ให้บริการ LLM
- ยังไม่มีการเชื่อม CAD command จริง, login, billing, database หรือ engineering validation
- Agent Architecture/Structure/Sanitary/Electrical เป็น routing prototype ไม่ใช่ผู้ตรวจรับรองแบบ
- ไม่รวมไฟล์ต้นฉบับ CADCraft; license และ attribution ของ upstream ต้องคงไว้ตามเดิม
