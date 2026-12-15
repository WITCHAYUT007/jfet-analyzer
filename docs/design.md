# Design — jfet-analyzer

> สถานะ: Design reviewed and approved by me (อนุมัติหลังทบทวน Diagram ใน Step 4 แล้ว)

## Problem Statement

โปรแกรมช่วยหา Transfer Characteristic และจุดทำงาน Self-Bias ของ N-channel JFET
จากค่า `I_DSS`, `V_P` และค่าอุปกรณ์ในวงจร โดยตรวจช่วงทางฟิสิกส์และเงื่อนไข
Saturation เพื่อไม่ให้ได้ผลผิดโดยไม่รู้ตัว ผลลัพธ์ต้องตรวจสอบกับการคำนวณมือได้
(รายละเอียดที่มาและความต้องการของผู้ใช้: ดู `docs/ideas.md` ส่วน Before AI / AI Review)

## Functional Requirements

### FR-01: Transfer Characteristic

- **Input:** `I_DSS (mA)`, `V_P (V, ต้อง < 0)`
- **Behavior:** Sweep `V_GS` จาก `V_P` ถึง `0 V` (step 0.1 V) คำนวณ
  `I_D = I_DSS (1 - V_GS/V_P)^2` mA;
  ที่ `V_GS <= V_P` ให้ `I_D = 0` (Cutoff)
- **Output:** ตาราง `V_GS (V)`, `I_D (mA)` และกราฟ `I_D (mA)` เทียบ `V_GS (V)`
  (แกนและหน่วยชัดเจนทุกแกน)

### FR-02: Self-Bias Q-Point

- **Input:** `V_DD (V)`, `R_D (kΩ)`, `R_S (kΩ)`, `I_DSS (mA)`, `V_P (V)`
- **Behavior:** แก้สมการกำลังสองจาก Shockley ร่วมกับเงื่อนไข Self-Bias
  `V_GS = -I_D * R_S` และเลือก root ที่ `V_P <= V_GS(Q) <= 0` เท่านั้น
  (ใช้หน่วยภายใน `mA x kΩ = V`)
- **Output:** `I_DQ (mA)`, `V_GSQ (V)`, `V_DSQ (V)`, `V_S (V)`, `V_D (V)`
  พร้อมหน่วยทุกค่า

### FR-03: Region Check และ Warning

- **Input:** ค่า Q-point จาก FR-02
- **Behavior:** คำนวณ `V_DSQ = V_DD - I_DQ*(R_D + R_S)` แล้วตรวจเงื่อนไข
  Saturation `V_DSQ >= V_GSQ - V_P`
  - ผ่าน → สถานะ `OK`
  - ไม่ผ่าน → สถานะ `WARNING` (อยู่นอกช่วง Saturation โมเดล Shockley ใช้ไม่ได้)
- **Edge case:** ถ้าไม่มี root ที่ใช้ได้ (เช่น discriminant ติดลบ หรือ root ทุกตัว
  ไม่อยู่ในช่วง `V_P..0`) ต้องแจ้งเตือนและไม่แสดง Q-point

### FR-04: Input Validation

- ปฏิเสธ (หยุดพร้อมข้อความระบุช่องที่ผิด) เมื่อ:
  `I_DSS <= 0`, `V_P >= 0`, `V_DD <= 0`, `R_D < 0`, `R_S <= 0`
- `V_GS > 0` อยู่นอกขอบเขตของ Lab (ห้าม extrapolate สมการกำลังสองเกินช่วง)

## Non-Functional Requirements

### NFR-01: ตรวจสอบได้ (Verifiable)

- ผลลัพธ์ตรงกับคำนวณมือจากสมการ Shockley และ KVL (`V_GS = -I_D*R_S`) ภายใน
  ความคลาดเคลื่อนจากการปัดเศษการแสดงผล
- ทุก output แสดงหน่วยกำกับ (mA, kΩ, V)

### NFR-02: ใช้งานง่ายภายในคาบ Lab

- เป็น Python CLI รันด้วยคำสั่ง `python` มาตรฐาน ไม่ต้องใช้ Web framework,
  SPICE/ngspice หรือ dependency เกินจำเป็น (ใช้เฉพาะที่จำเป็น เช่น matplotlib)
- แสดงข้อความ error/warning เป็นภาษาที่ผู้ใช้เข้าใจ และรันจบภายในไม่กี่วินาที

## Acceptance Criteria

| รหัส | Input | Expected Behavior |
| --- | --- | --- |
| AC-01 | `I_DSS=8 mA, V_P=-4 V` (Transfer) | `V_GS=0 => I_D=8 mA`; `V_GS=-2 V => I_D=2 mA`; `V_GS=-4 V => I_D=0` (Cutoff) |
| AC-02 | `V_DD=12 V, R_D=2 kΩ, R_S=1 kΩ, I_DSS=8 mA, V_P=-4 V` (Self-Bias) | `I_DQ=2 mA, V_GSQ=-2 V, V_S=2 V, V_D=8 V, V_DSQ=6 V`, สถานะ `OK` (root อีกตัว `I_D=8 mA` ซึ่งให้ `V_GS=-8 V` ต้องถูกตัดทิ้งเพราะอยู่นอกช่วง) |
| AC-03 | ชุดเดียวกับ AC-02 แต่ `V_DD=6 V` | `V_DSQ=0 V < V_GSQ-V_P=2 V` ต้องแสดงสถานะ `WARNING` (ไม่อยู่ใน Saturation) |
| AC-04 | `V_P=+4 V` หรือ `I_DSS<=0` หรือ `R_S=0` | โปรแกรมปฏิเสธ input พร้อมแจ้งเหตุผล ไม่คำนวณต่อ |

## Input / Output Contract

| ชื่อ | สัญลักษณ์ | หน่วย | ช่วง/เงื่อนไข | หมายเหตุ |
| --- | --- | --- | --- | --- |
| Drain Saturation Current | `I_DSS` | mA | `> 0` | ค่าจาก datasheet |
| Pinch-off Voltage | `V_P` (= `V_GS(off)`) | V | `< 0` (N-channel) | ค่าลบเสมอ |
| Drain Supply | `V_DD` | V | `> 0` | |
| Drain Resistance | `R_D` | kΩ | `>= 0` | |
| Source Resistance | `R_S` | kΩ | `> 0` | ไม่รับ `R_S = 0` (Out-of-Scope) |
| Gate-Source Voltage (sweep) | `V_GS` | V | `V_P .. 0` (อัตโนมัติ) | step 0.1 V ตาม FR-01 |

- หน่วยภายในโปรแกรม: `mA`, `kΩ`, `V` สอดคล้องกัน (`mA x kΩ = V`) ห้ามผสมหน่วยโดยไม่แปลง
- Output ทุกค่าต้องมีหน่วยกำกับ ได้แก่ ตาราง/กราฟ FR-01 และ Q-point FR-02
- สถานะผลลัพธ์: `OK` / `WARNING` (FR-03) หรือหยุดพร้อมข้อความ error (FR-04)

## Out-of-Scope

- ไม่ทำ: AC analysis, MOSFET, P-channel, Web UI, SPICE/ngspice, กรณี `R_S = 0`
- เป็นแบบจำลอง DC อุดมคติ ไม่รวมอุณหภูมิหรือความคลาดเคลื่อนของอุปกรณ์จริง
- เหตุผล: เวลา Lab 3 ชั่วโมง และใบงานกำหนดขอบเขต N-channel JFET DC
  (Transfer + Self-Bias) ให้ผลตรวจสอบกับสมการมือได้

## Architecture Diagram (Step 4)

Data flow: `Input -> Validate -> Transfer / Self-Bias -> Region Check -> Result + Plot`

```mermaid
flowchart LR
    U["User Inputs (CLI)<br/>IDSS (mA), VP (V), VDD (V), RD (kΩ), RS (kΩ)"]
    V["Validate Inputs<br/>หน่วย + ช่วงค่าตาม Contract"]
    E["Error: หยุด + แจ้งช่องที่ผิด"]
    T["Transfer Model<br/>Shockley: sweep VGS = VP..0"]
    B["Self-Bias Solver<br/>Quadratic + เลือก root ในช่วง VP..0"]
    R["Region Check<br/>VDSQ ≥ VGSQ − VP ?"]
    P["Table + Plot<br/>ID (mA) vs VGS (V)"]
    O["Result<br/>ตาราง/กราฟ + IDQ, VGSQ, VDSQ, VS, VD<br/>สถานะ OK / WARNING"]

    U --> V
    V -->|ไม่ผ่าน| E
    V -->|ผ่าน| T
    V -->|ผ่าน| B
    T --> P --> O
    B --> R --> O
```

### แบ่งโมดูล (ฟังก์ชันเล็ก หน่วยชัดเจน)

- `validate_inputs(...)` — ตรวจเงื่อนไข FR-04 ตาม Input/Output Contract
- `transfer_id(vgs, idss, vp)` และ sweep `V_GS = V_P..0` — FR-01
- `solve_self_bias(...)` — แก้ quadratic และเลือก root ในช่วง `V_P..0` (FR-02)
- `check_saturation(...)` — ตรวจ `V_DSQ >= V_GS(Q)-V_P` ให้สถานะ OK/WARNING (FR-03)
- `main()` — Python CLI รับ input, แสดงตาราง/Q-point และพล็อตด้วย matplotlib

Design reviewed and approved by me
