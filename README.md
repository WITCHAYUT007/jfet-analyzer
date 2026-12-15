# jfet-analyzer

โปรแกรม Python (CLI) คำนวณ Transfer Characteristic และจุดทำงาน Self-Bias ของ
N-channel JFET ตามแบบจำลอง Shockley พร้อมตรวจช่วงทางฟิสิกส์และเงื่อนไข Saturation
สำหรับนักศึกษา EE33 — เป็นโครงงาน Lab 05 (ENG29 2121) แยกจาก BJT Simulator เดิม

## แบบจำลองและสมการ

- Shockley: `I_D = I_DSS * (1 - V_GS/V_P)^2` ใช้ได้เมื่อ `V_P <= V_GS <= 0`
  (`V_P = V_GS(off) < 0` สำหรับ N-channel); `V_GS <= V_P` ให้ `I_D = 0` (Cutoff),
  `V_GS > 0` อยู่นอกขอบเขต
- Self-Bias: `V_GS = -I_D * R_S` แก้เป็นสมการกำลังสอง เลือก root ที่อยู่ในช่วง `V_P..0`
- Saturation: ต้องมี `V_DS >= V_GS - V_P` มิฉะนั้นโปรแกรมแจ้ง `WARNING`
- หน่วยภายใน: กระแส mA, ความต้านทาน kOhm, แรงดัน V (`mA x kOhm = V`)

## วิธีรัน

ต้องการ Python 3 และ matplotlib (`python -m pip install matplotlib`)

```powershell
# ตัวอย่างหลัก (AC-02): IDSS=8 mA, VP=-4 V, VDD=12 V, RD=2 kOhm, RS=1 kOhm
python jfet_analyzer.py --idss 8 --vp -4 --vdd 12 --rd 2 --rs 1

# ไม่ระบุค่า = ใช้ชุดตัวอย่างข้างต้นเป็นค่าเริ่มต้น
python jfet_analyzer.py
```

โปรแกรมแสดงตาราง sweep `V_GS (V) / I_D (mA)`, ค่า Q-point
(`I_DQ, V_GSQ, V_DSQ, V_S, V_D`) พร้อมหน่วยและสถานะ `OK`/`WARNING`
และบันทึกกราฟลง `transfer.png` (`--plot-out` เปลี่ยนปลายทางได้)

ตัวอย่างเตือน Saturation (AC-03) และ input ไม่ถูกต้อง (AC-04):

```powershell
python jfet_analyzer.py --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1   # -> WARNING
python jfet_analyzer.py --idss 8 --vp 4                            # -> Error (exit 2)
```

## โครงสร้างไฟล์

- `jfet_analyzer.py` — โปรแกรมหลัก (Transfer + Self-Bias Solver + Validation + Plot)
- `docs/ideas.md` — แนวคิดตั้งต้น (Before AI) และผล AI Review
- `docs/design.md` — Requirements, Acceptance Criteria, Input/Output Contract และ Diagram
- `docs/validation.md` — ผลตรวจ 4 กรณีเทียบการคำนวณมือ
- `transfer.png` — กราฟ Transfer Characteristic พร้อมจุด Q จากการรันตัวอย่าง

## ขอบเขตและข้อจำกัด

ทำเฉพาะ N-channel JFET แบบ DC อุดมคติ; ไม่รวม AC analysis, MOSFET, P-channel,
Web UI, SPICE, กรณี `R_S = 0`, อุณหภูมิ และความคลาดเคลื่อนของอุปกรณ์จริง
(ดู `docs/design.md` หัวข้อ Out-of-Scope)
