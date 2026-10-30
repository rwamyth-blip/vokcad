# เชื่อม CADCraft จริงหลัง Repository Audit
1. ระบุ commit CADCraft ที่ใช้และอ่าน docs/control-protocol.md, docs/cli.md
2. ยืนยัน JSON schema และคำสั่งจาก source/CLI help จริง ห้ามเดา protocol
3. ทำ adapter แบบ read-only ก่อน
4. เพิ่ม integration tests ด้วย drawing ตัวอย่างและสำรองไฟล์
5. เพิ่ม explicit approval ที่ผูกกับ plan hash และผู้ใช้
6. เปิด execute เฉพาะ operation ที่ allowlist และทดสอบแล้ว
7. เก็บ audit log และผลลัพธ์หลังคำสั่ง
8. รัน CAD Core regression tests ก่อน merge

ห้ามสมมติว่า operation ใน mock planner เป็นคำสั่ง CADCraft จริง และห้ามรัน shell command ที่สร้างจาก LLM
