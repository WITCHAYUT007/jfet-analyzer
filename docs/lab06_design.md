# Lab 06 Design — FET Bias & Q-Point Analyzer (Web)

> ต่อยอดจาก Repository Lab 5 เดิม (`jfet-analyzer`) โดยไม่แก้พฤติกรรมของ
> `jfet_analyzer.py` (CLI ของ Lab 5) — ตัวแก้สมการ Lab 06 อยู่ในโมดูลใหม่
> `fet_solver.py` และ Web UI ใช้ Flask (มีในเครื่องอยู่แล้ว) เป็นแหล่งคำนวณเดียว

## การตัดสินใจที่นักศึกษาเลือกแล้ว (Step 1)

1. **รูปแบบ Web:** Flask + เว็บเพจโต้ตอบได้ (API คำนวณจาก Python ฝั่งเซิร์ฟเวอร์)
2. **EE01 (JFET Fixed):** `VDD=15 V, RD=2 kOhm, RS=0, IDSS=8 mA, VP=-4 V, VG=-2 V`
3. **EE05 (d-MOSFET Self):** ใช้ชุดเดียวกับ EE02 (`VDD=15, RD=2, RS=1, IDSS=8, VP=-4`)
4. **วิธีแก้สมการ:** จัดรูปกำลังสอง (Quadratic) แล้วเลือก Physical Root

## ขอบเขต EE01–EE09

| รหัส | อุปกรณ์ | วงจรไบอัส | สมการอุปกรณ์ | ความสัมพันธ์วงจร (VGS) |
| --- | --- | --- | --- | --- |
| EE01 | JFET | Fixed | Shockley | `VGS = VG` (Source ต่อกราวด์, RS=0) |
| EE02 | JFET | Self | Shockley | `VG≈0, VGS = -ID*RS` |
| EE03 | JFET | Voltage Divider | Shockley | `VG = VDD*R2/(R1+R2)`, `VGS = VG - ID*RS` |
| EE04 | d-MOSFET | Fixed | Shockley | `VGS = VG` (VGS บวกได้ภายใต้โมเดล) |
| EE05 | d-MOSFET | Self | Shockley | `VG≈0, VGS = -ID*RS` |
| EE06 | d-MOSFET | Voltage Divider | Shockley | `VG = VDD*R2/(R1+R2)`, `VGS = VG - ID*RS` |
| EE07 | e-MOSFET | Fixed | Square-law | `VGS = VG` (เทียบกับ VT) |
| EE08 | e-MOSFET | Voltage Divider | Square-law | `VG = VDD*R2/(R1+R2)`, `VGS = VG - ID*RS` |
| EE09 | e-MOSFET | Drain Feedback | Square-law | `VGS ≈ VD = VDD - ID*RD` (Gate ต่อ Drain ผ่าน RG, IG≈0, RS=0) |

## แบบจำลองอุปกรณ์ (หน่วย: mA, kOhm, V; K ของ e-MOSFET เป็น mA/V^2)

- **JFET / d-MOSFET:** `ID = IDSS*(1 - VGS/VP)^2`, `IDSS > 0`, `VP = VGS(off) < 0`
  - JFET: ใช้ได้เมื่อ `VP <= VGS <= 0`; `VGS > 0` ถือว่าไม่อยู่ในขอบเขต (Invalid);
    `VGS <= VP` คือ Cutoff (`ID = 0`)
  - d-MOSFET: สมการเดียวกัน แต่ `VGS` บวกได้ (Enhancement); `VGS <= VP` คือ Cutoff
- **e-MOSFET:** `ID = K*(VGS - VT)^2` เมื่อ `VGS > VT` เท่านั้น; `VGS <= VT` คือ Cutoff (`ID = 0`)
  ห้ามใช้ Shockley ของ JFET แทน

## วิธีแก้สมการ (Quadratic + Physical Root)

Bias relation ทุกวงจรเขียนได้รูปเดียวกัน: `VGS = VG0 - ID*Reff` โดย

| วงจร | VG0 | Reff |
| --- | --- | --- |
| Fixed | VG | 0 |
| Self | 0 | RS |
| Voltage Divider | `VDD*R2/(R1+R2)` | RS |
| Drain Feedback (EE09) | VDD | RD |

แทน `VGS` ในสมการอุปกรณ์ ได้สมการกำลังสองใน `ID` แก้หา 2 root แล้วกรองเอา
Physical Root: `ID >= 0` และ `VGS` อยู่ในช่วงใช้งานของอุปกรณ์นั้น
(Saturation/Cutoff ตรวจแยกจาก root)
ถ้าไม่มี root ที่นำกระแสได้และ bias ให้ `VGS` อยู่ในช่วง Cutoff → รายงาน `CUTOFF`
ถ้า root ตกนอกช่วงใช้งานของ JFET (เช่น `VGS > 0`) → รายงาน `INVALID/No Physical Root`
และ**ไม่**แสดงคำตอบเดิมแทน (ER-02)

## ผลลัพธ์และสถานะ (ชุด Input ชุดเดียวกันทุกค่า — ER-03)

- ค่าที่แสดง: `IDQ (mA), VGSQ (V), VDSQ (V), VG, VS, VD (V)` โดย
  `VS = IDQ*RS`, `VD = VDD - IDQ*RD`, `VDSQ = VD - VS`
- สถานะ:
  - `OK` — อยู่ใน Saturation ตามโมเดล: JFET/d-MOS `VDSQ >= VGSQ - VP`,
    e-MOS (ขณะนำกระแส) `VDSQ >= VGSQ - VT`
  - `WARNING` — มี root แต่ไม่ผ่านเงื่อนไข Saturation (โมเดลใช้ยืนยัน Q ไม่ได้)
  - `CUTOFF` — อุปกรณ์ปิด (`IDQ = 0`) ตามช่วงของโมเดล
  - `INVALID` — input ไม่ถูกต้อง หรือไม่มี Physical Root ในช่วงใช้งาน

## Validation รายวงจร (RS=0 ใช้ได้เฉพาะวงจรที่กำหนด)

- ทุกวงจร: `VDD > 0`, `RD >= 0`
- Fixed: `RS = 0` (ไม่แสดงช่อง RS); Self: `RS > 0`; Divider: `R1, R2 > 0`, `RS >= 0`;
  Feedback (EE09): `RS = 0`, `RD > 0` (ใช้เป็น Reff)
- อุปกรณ์: Shockley `IDSS > 0, VP < 0`; e-MOSFET `K > 0`, `VT` ระบุชัด (ค่าอ้างอิง `VT > 0`)

## กราฟ (คำนวณจาก Python ส่งเป็นข้อมูลให้เว็บวาด — ER-04)

1. **Transfer + Bias Line** (แกน `VGS (V)` – `ID (mA)`): เส้นโค้งอุปกรณ์ตามชนิดที่เลือก
   ตัดกับเส้น Bias จากความสัมพันธ์วงจรที่จุด Q
   (Fixed = เส้นตั้งที่ VGS คงที่; Self/Divider/Feedback = เส้นตรงตาม Reff)
2. **DC Drain Load Line** (แกน `VDS (V)` – `ID (mA)`): จาก `(VDS=VDD, ID=0)` ถึง
   `(VDS=0, ID=VDD/(RD+RS))` พร้อมจุด Q `(VDSQ, IDQ)` — เป็นการตรวจความสัมพันธ์
   VDS–ID ไม่ใช่เอา Shockley ไปตัดเส้นนี้บนคนละแกน

## โครงสร้างไฟล์และหน้าเว็บ (ออกแบบเอง — ไม่มี Template บังคับ)

```text
fet_solver.py        ตัวแก้สมการหลัก (9 เคส EE01-EE09) ใช้โดย Flask และทดสอบได้จาก CLI
app.py               Flask server: หน้าเว็บ + POST /api/solve (JSON in/out)
templates/index.html หน้าเว็บเดียว: เลือก FET/วงจร, ช่องค่าตามวงจร, ปุ่ม Preset EE01-EE09,
                     การ์ดผล Q + Node Voltages + สถานะ, กราฟ 2 ชุด (Canvas), คำอธิบายสมการ
test_fet_solver.py   สคริปต์ตรวจค่าอ้างอิง EE01-EE09 ด้วย assert (รันด้วย python ตรง)
docs/lab06_design.md เอกสารฉบับนี้
docs/lab06_validation.md หลักฐานตรวจตามหัวข้อ Section 09 ของใบงาน (สร้างใน Step Validation)
```

โครงหน้าเว็บที่นักศึกษาเลือก: คอลัมน์ซ้ายสำหรับควบคุม (เลือก FET/วงจร ช่องกรอก Preset)
และคอลัมน์ขวาสำหรับผลลัพธ์+กราฟ โดยจอแคบสลับเป็นแนวตั้งอัตโนมัติ

หน้าเว็บต้องสื่อวงจรที่เลือกได้ถูกต้อง (ข้อความ/แผนภาพอย่างง่ายตามชนิดอุปกรณ์และ
การต่อ R ที่ใช้จริง ห้ามสลับสัญลักษณ์ JFET กับ MOSFET) และเปลี่ยนพารามิเตอร์ใด ๆ
แล้ว Q/กราฟต้องเปลี่ยนตามสมการทันที (ER-01)

## ชุดค่าอ้างอิงสำหรับตรวจ (Section 08 ของใบงาน + ค่าที่เลือกเอง)

| เคส | ค่าทดลอง (V, kOhm, mA, mA/V^2) |
| --- | --- |
| EE01 | VDD=15, RD=2, RS=0, IDSS=8, VP=-4, VG=-2 (เลือกเอง) |
| EE02 | VDD=15, RD=2, RS=1, IDSS=8, VP=-4 |
| EE03 | VDD=15, RD=1, RS=1, IDSS=8, VP=-4, R1=400, R2=100 |
| EE04 | VDD=15, RD=0.5, RS=0, IDSS=8, VP=-4, VG=+1 |
| EE05 | VDD=15, RD=2, RS=1, IDSS=8, VP=-4 (เลือกใช้ชุด EE02) |
| EE06 | VDD=15, RD=0.5, RS=0.2, IDSS=8, VP=-4, R1=400, R2=100 |
| EE07 | VDD=15, RD=2, RS=0, VT=2, K=1, VG=+4 |
| EE08 | VDD=15, RD=2, RS=0.5, VT=2, K=0.5, R1=200, R2=100 |
| EE09 | VDD=12, RD=2, RS=0, VT=2, K=1 (Gate ต่อ Drain ผ่าน RG) |
