# Ideas — jfet-analyzer

## Before AI

### 1) ชื่อโปรเจกต์
- `jfet-analyzer`

### 2) ผู้ใช้ (ใครใช้)
- นักศึกษา EE33

### 3) ปัญหา (Problem)
การหา `I_D`, `V_GS` และจุดทำงาน (Q-point) ของวงจร Self-Bias JFET ด้วยมือช้าและพลาดง่าย เพราะ:
- หน่วยปนกัน (mA, kΩ, V)
- สมการ Self-Bias ให้คำตอบได้ 2 คำตอบ (root) และเลือกผิดได้
- ลืมตรวจว่า JFET ยังอยู่ในช่วง Saturation หรือไม่

### 4) Problem Statement
โปรแกรมช่วยหา Transfer Characteristic และจุดทำงาน Self-Bias ของ N-channel JFET จากค่า `I_DSS`, `V_P` และค่าอุปกรณ์ในวงจร โดยตรวจช่วงทางฟิสิกส์และเงื่อนไข Saturation เพื่อไม่ให้ได้ผลผิดโดยไม่รู้ตัว ผลลัพธ์ต้องตรวจสอบกับการคำนวณมือได้

### 5) Inputs
- **Transfer Characteristic:** `I_DSS (mA)`, `V_P (V, ค่าลบ)`, `V_GS (V)`
- **Self-Bias:** `V_DD (V)`, `R_D (kΩ)`, `R_S (kΩ)`, `I_DSS (mA)`, `V_P (V)`

### 6) Outputs
- ตารางและกราฟ `I_D (mA)` เทียบ `V_GS (V)` (มีแกนและหน่วยชัดเจน)
- ค่า Q-point: `I_DQ`, `V_GSQ`, `V_DSQ` (และ `V_S`, `V_D`) พร้อมสถานะ `OK` หรือ `WARNING`

### 7) Minimum Features (ทำวันนี้)
- คำนวณและแสดง Transfer Curve พร้อมกราฟ
- คำนวณ Self-Bias Q-point
- Input validation
- เตือน (WARNING) เมื่อไม่อยู่ในช่วง Saturation

### 8) สิ่งที่ต้องตรวจเชิงวิศวกรรม (Engineering Checks)
- `V_P` ของ N-channel ต้องเป็นค่าลบ
- สมการ Shockley ใช้ได้เมื่อ `V_P <= V_GS <= 0`; ถ้า `V_GS <= V_P` ให้ `I_D ≈ 0` (Cutoff); ถ้า `V_GS > 0` อยู่นอกขอบเขต
- ต้องตรวจ `V_DS >= V_GS - V_P` (เงื่อนไข Saturation) ถ้าไม่ผ่าน สมการที่ใช้ไม่ถูกต้อง ต้องเตือน
- สมการ Self-Bias เป็นกำลังสอง จึงมี 2 root ต้องเลือก root ที่ `V_GS` อยู่ในช่วง `V_P` ถึง `0`
- หน่วยต้องสอดคล้องกัน: `mA × kΩ = V` ห้ามผสมหน่วยโดยไม่แปลง
- เป็นแบบจำลอง DC อุดมคติ ไม่รวมอุณหภูมิหรือความคลาดเคลื่อนของอุปกรณ์จริง

### 9) Out-of-Scope (ไม่ทำในคาบนี้) และเหตุผล
- ไม่ทำ: AC analysis, MOSFET, P-channel, Web UI, SPICE, กรณี `R_S = 0`
- เหตุผล: มีเวลา 3 ชั่วโมง และใบงานกำหนดขอบเขต N-channel JFET DC (Transfer + Self-Bias) เพื่อให้ผลที่ได้ตรวจสอบกับสมการมือได้

## AI Review

### คำถาม/ข้อทบทวนจาก AI (Step 2)
1. Input ของ Transfer ระบุ `V_GS` ค่าเดียว แต่ Output เป็นตาราง+กราฟ — ช่วงสแกนของกราฟคืออะไร?
2. Self-Bias เป็นสมการกำลังสองมี 2 root — จะเลือก root ที่ถูกต้องด้วยวิธีใด และทำอย่างไรถ้าไม่มี root ที่ใช้ได้?
3. โปรแกรมฉบับส่งจะอยู่ในรูปแบบใด (CLI / Notebook / Web)?

### สิ่งที่ฉันตัดสินใจยอมรับ
1. **Transfer sweep:** สแกน `V_GS` จาก `V_P` ถึง `0 V` อัตโนมัติ (step 0.1 V) แทนการรับ `V_GS` ค่าเดียว — เห็นจุด Cutoff ที่ `V_P` และ `I_D = I_DSS` ที่ `V_GS = 0`
2. **Self-Bias solver:** แก้สมการกำลังสอง (quadratic) โดยตรง แล้วเลือก root ที่ `V_P <= V_GS(Q) <= 0` เท่านั้น
3. **Program form:** Python CLI + กราฟ matplotlib (แสดงตารางและ Q-point ใน terminal)

### สิ่งที่ฉันตัดสินใจปฏิเสธ/แก้เอง (พร้อมเหตุผล)
- ไม่ใช้ Bisection เป็นวิธีหลัก — เลือก quadratic เพราะตรงกับโจทย์ที่ตั้งไว้ (สมการมี 2 root ต้องเลือกให้ถูก) และตรวจทานกับมือได้ตรงไปตรงมา
- ไม่ทำ Jupyter Notebook / Web UI — เกินขอบเขตและเวลาในคาบนี้

### ประเด็นที่ AI ทักและต้องนำไปกำหนดใน Step 3 (design.md)
- Validation: `I_DSS > 0`, `V_P < 0`, `V_DD > 0`, `R_D >= 0`, `R_S > 0` (ไม่รับ `R_S = 0` ตาม Out-of-Scope); ค่าผิดเงื่อนไขต้องหยุดและแจ้งเหตุผล ไม่คำนวณต่อ
- กรณีไม่มี root ที่ใช้ได้ (discriminant ติดลบ หรือ root ไม่อยู่ในช่วง) ต้องแจ้งเตือน ไม่แสดง Q-point ปลอม
- Saturation: คำนวณ `V_DSQ = V_DD - I_DQ*(R_D + R_S)` แล้วตรวจ `V_DSQ >= V_GSQ - V_P`; ถ้าไม่ผ่านให้แสดง `WARNING` (อยู่นอกช่วง Saturation โมเดล Shockley ใช้ไม่ได้)
- Transfer นอกช่วง: `V_GS <= V_P` ให้ `I_D = 0 (Cutoff)`, `V_GS > 0` อยู่นอกขอบเขต ห้าม extrapolate สมการกำลังสอง
- หน่วย: ใช้ `mA` และ `kΩ` ภายในสอดคล้องกัน (`mA × kΩ = V`) และแสดงหน่วยทุก output
