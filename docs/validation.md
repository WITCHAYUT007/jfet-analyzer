# Validation — jfet-analyzer

การตรวจผล Step 7: รันโปรแกรมจริง (`jfet_analyzer.py`) เทียบกับค่าที่คำนวณด้วยมือ
จากสมการ Shockley `I_D = I_DSS(1 - V_GS/V_P)^2`, เงื่อนไข Self-Bias
`V_GS = -I_D*R_S` และเงื่อนไข Saturation `V_DS >= V_GS - V_P`
ตาม Acceptance Criteria ใน `docs/design.md` (AC-01..AC-04)

- Python: 3.12.7
- Git: 2.56.1.windows.1
- หน่วยที่ใช้ตลอด: กระแส mA, ความต้านทาน kOhm, แรงดัน V (`mA x kOhm = V`)

## ผลการทดสอบ

| Case | คำสั่ง / Input | Expected (คำนวณมือ) | Actual (ผลรันจริง) | ผล |
| --- | --- | --- | --- | --- |
| AC-01 Transfer | `IDSS=8 mA, VP=-4 V`; ตรวจ `transfer_id` ที่ `VGS = 0, -2, -4, -5 V` | `8.0, 2.0, 0.0 mA` และที่ `-5 V` (เลย Cutoff) ให้ `0.0 mA` | `8.0, 2.0, 0.0, 0.0` ตามลำดับ | **Pass** |
| AC-02 Self-Bias OK | `python jfet_analyzer.py --idss 8 --vp -4 --vdd 12 --rd 2 --rs 1` | `IDQ=2 mA, VGSQ=-2 V, VS=2 V, VD=8 V, VDSQ=6 V`, สถานะ `OK`; root `ID=8 mA (VGS=-8 V)` ต้องถูกตัดทิ้ง | `I_DQ=2.0000 mA, V_GSQ=-2.0000 V, V_S=2.0000 V, V_D=8.0000 V, V_DSQ=6.0000 V, Status: OK` | **Pass** |
| AC-03 Saturation WARNING | ชุดเดียวกับ AC-02 แต่ `--vdd 6` | `VDSQ=0 V < VGSQ-VP=2 V` ต้องแสดง `WARNING` | `V_D=2.0000 V, V_DSQ=0.0000 V, Status: WARNING` พร้อมข้อความอธิบายว่าไม่อยู่ใน Saturation | **Pass** |
| AC-04 Input Validation | (ก) `--vp 4` (ข) `--rs 0` | ปฏิเสธทั้งสองกรณี ไม่คำนวณต่อ | (ก) `Error: V_P must be < 0 V for N-channel JFET (got 4.0)` exit code 2 (ข) `Error: R_S must be > 0 kOhm (got 0.0)` exit code 2 | **Pass** |

## การตรวจย้อนกลับเชิงวิศวกรรม (AC-02)

- Shockley ที่จุด Q: `transfer_id(VGSQ=-2, IDSS=8, VP=-4) = 2.0 mA` ตรงกับ `IDQ`
- KVL วงจร Gate: `-IDQ*RS = -2.0*1 = -2.0 V` ตรงกับ `VGSQ`
- KVL วงจร Drain: `VD - VS = 8 - 2 = 6 V` ตรงกับ `VDSQ`
- Saturation: `VDSQ (6 V) >= VGSQ - VP (-2 - (-4) = 2 V)` จึงเป็น `OK`

## ตรวจกราฟ

- `transfer.png` (จาก AC-02): แกน `V_GS (V)` ตั้งแต่ -4 ถึง 0, แกน `I_D (mA)` ตั้งแต่ 0 ถึง 8
  กราฟเริ่มที่ 0 ที่ `VGS = VP` (Cutoff), เพิ่มแบบกำลังสองถึง `IDSS` ที่ `VGS = 0 V`
  และจุด Q (เครื่องหมายดาวแดง) อยู่ที่ `(-2 V, 2 mA)` บนเส้นโค้งพอดี

## สรุป

- ผ่าน Acceptance Criteria ทั้ง 4 ข้อ (AC-01 ถึง AC-04)
- ข้อจำกัดที่ยอมรับ: เป็นแบบจำลอง DC อุดมคติ ไม่รวมอุณหภูมิ/ความคลาดเคลื่อนอุปกรณ์จริง
  และไม่ครอบคลุมกรณี `RS = 0`, AC analysis, MOSFET, P-channel ตาม Out-of-Scope ใน `docs/design.md`
