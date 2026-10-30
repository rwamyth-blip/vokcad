# CADCraft AI Copilot V1.1

ส่วนขยาย Starter สำหรับ CADCraft บน Windows 11 / VS Code / Codex Desktop

## ความสามารถ V1.1
- หน้าเว็บ Copilot สำหรับป้อนคำสั่งภาษาธรรมชาติ
- สร้างแผนคำสั่ง CAD แบบมีโครงสร้าง (Mock Planner)
- Preview รายการ operation และพารามิเตอร์ก่อนอนุมัติ
- ตรวจสอบ operation ด้วย allowlist
- Approval / Reject workflow และ audit log
- CAD adapter อยู่ในโหมด MOCK: ไม่แก้ Drawing จริงและไม่เรียก CLI/MCP

## ข้อสำคัญ
นี่เป็น overlay แยกจาก CADCraft upstream ไม่รวมและไม่แทนที่ CAD Core
ต้องตรวจ Repository และยืนยัน MCP / JSON control channel / CLI schema ของ checkout จริงก่อนพัฒนา adapter ที่รันคำสั่ง CAD ได้

## ติดตั้ง
1. Clone: `git clone https://github.com/storytold/cadcraft.git`
2. ตรวจ `git status --short` และสำรองงานเดิม
3. คัดลอกโฟลเดอร์ `ai-platform` จาก ZIP ไปยัง root ของ CADCraft โดยไม่เขียนทับไฟล์เดิม
4. PowerShell:
```powershell
py -3.11 -m venv .venv-ai
.\.venv-ai\Scripts\Activate.ps1
pip install -r .\ai-platform\requirements.txt
uvicorn app.main:app --app-dir .\ai-platform --host 127.0.0.1 --port 8787 --reload
```
5. เปิด http://127.0.0.1:8787 และ API docs ที่ http://127.0.0.1:8787/docs

## ตัวอย่าง prompt
- `Draw a rectangle 4000 by 5000 mm`
- `Create a line from 0,0 to 1000,0`
- `Create a circle at 2000,2000 radius 500`

ปุ่ม Approve บันทึกการอนุมัติเท่านั้น ไม่มีการ execute CAD command จริง
