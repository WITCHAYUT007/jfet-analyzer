# jfet-analyzer

โปรแกรมวิเคราะห์จุดไบอัส (Q-point) ของ FET แบบ N-channel:

- **Lab 06 (เว็บ):** FET Bias & Q-Point Analyzer ที่เลือกชนิดอุปกรณ์ได้ทั้ง
  JFET, d-MOSFET และ e-MOSFET ครอบคลุมวงจร EE01–EE09 (Fixed, Self, Voltage-Divider,
  Drain-to-Gate Feedback) แสดงผล Q, แรงดันโหนด, สถานะการทำงาน และกราฟ
  Transfer/Bias Line กับ DC Drain Load Line ที่คำนวณจากสมการจริง
- **Lab 05 (CLI เดิม):** เครื่องมือคำนวณ Transfer Characteristic และ Self-Bias
  ของ JFET อย่างเดียว ยังรันได้ตามเดิมด้านล่าง

## Lab 06 — วิธีรันเว็บ

ต้องการ Python 3 และ Flask (`python -m pip install flask` ถ้ายังไม่มี)

```powershell
python app.py
# เปิดเบราว์เซอร์ที่ http://127.0.0.1:8000
```

หน้าเว็บแบ่งเป็นด้านซ้ายสำหรับควบคุม (เลือกชนิด FET/วงจร, ปุ่ม Preset EE01–EE09
และช่องค่าพร้อมหน่วย) และด้านขวาแสดงผล Q-point (`IDQ, VGSQ, VDSQ, VG, VS, VD`),
สถานะ `OK / WARNING / CUTOFF / INVALID` และกราฟ 2 ชุด ปรับค่าใด ๆ แล้วกด
**คำนวณจุด Q** (หรือพิมพ์ค่า) ผลและกราฟจะเปลี่ยนตามสมการทันที
ตัวแก้สมการทั้งหมดอยู่ใน `fet_solver.py` ฝั่งเซิร์ฟเวอร์ (`POST /api/solve`)

ตรวจตัวแก้สมการโดยตรง :

```powershell
python fet_solver.py       # แสดงผล 9 เคส EE01-EE09
python test_fet_solver.py  # ตรวจค่าอ้างอิง + Cutoff/Warning/Invalid (ALL PASS)
```

แบบจำลอง: Shockley `ID = IDSS(1 - VGS/VP)^2` สำหรับ JFET/d-MOSFET
(JFET ใช้ได้เมื่อ `VP <= VGS <= 0`, d-MOSFET ให้ VGS บวกได้) และ
`ID = K(VGS - VT)^2` สำหรับ e-MOSFET เมื่อ `VGS > VT` (ต่ำกว่านั้นคือ Cutoff)
ตรวจ Saturation ผ่าน `VDS >= VGS - VP` (Shockley) หรือ `VDS >= VGS - VT` (e-MOSFET)
หน่วยภายใน: mA, kOhm, V (K ของ e-MOSFET เป็น mA/V^2)

## Lab 05 — CLI เดิม (JFET Transfer + Self-Bias)

```powershell
# ตัวอย่างหลัก: IDSS=8 mA, VP=-4 V, VDD=12 V, RD=2 kOhm, RS=1 kOhm
python jfet_analyzer.py --idss 8 --vp -4 --vdd 12 --rd 2 --rs 1
# ไม่ระบุค่า = ใช้ชุดตัวอย่างข้างต้น
python jfet_analyzer.py
```

แสดงตาราง sweep `V_GS (V) / I_D (mA)`, ค่า Q-point พร้อมหน่วยและสถานะ
และบันทึกกราฟลง `transfer.png`

## โครงสร้างไฟล์

- `app.py` + `templates/index.html` — เว็บ Lab 06 (Flask)
- `fet_solver.py` — ตัวแก้สมการ Lab 06 ครบ EE01–EE09 (`test_fet_solver.py` เป็นสคริปต์ตรวจ)
- `jfet_analyzer.py` — CLI Lab 05 (JFET อย่างเดียว)
- `docs/ideas.md` — แนวคิดตั้งต้นและ AI Review (Lab 05)
- `docs/design.md` — Requirements/Diagram (Lab 05)
- `docs/lab06_design.md` — แบบ Lab 06: EE01–EE09, สมการ, สถานะ, โครงเว็บ
- `docs/validation.md` — ผลตรวจ Lab 05 (AC-01..04)
- `docs/lab06_validation.md` — ผลตรวจ Lab 06: ครบ 9 เคส, สมการ, กราฟ, Sensitivity, Model Limits และคำถามสรุปการเรียนรู้
- `transfer.png` — กราฟตัวอย่างจาก CLI Lab 05

## ขอบเขตและข้อจำกัด

N-channel DC แบบอุดมคติเท่านั้น ไม่รวม AC analysis, MOSFET แบบต่างๆ,
P-channel, PID/อุณหภูมิ/ความคลาดเคลื่อนอุปกรณ์จริง และวงจรนอกเหนือ EE01–EE09
(ใน Lab 06 ไม่รองรับ e-MOSFET แบบ Self-Bias ต่อ Gate ลงกราวด์ตามใบงาน)
