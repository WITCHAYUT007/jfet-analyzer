"""ตรวจ fet_solver กับค่าที่คำนวณด้วยมือ/วิธีอิสระ (รัน: python test_fet_solver.py)"""

from fet_solver import device_current_ma, solve_fet, solve_preset

TOL = 1e-3

# (IDQ mA, VGSQ V, VDSQ V) คำนวณอิสระจากสมการในใบงาน Lab 06 Section 08
EXPECTED = {
    "EE01": (2.0, -2.0, 11.0),
    "EE02": (2.0, -2.0, 9.0),
    "EE03": (4.127017, -1.127017, 6.745967),
    "EE04": (12.5, 1.0, 8.75),
    "EE05": (2.0, -2.0, 9.0),
    "EE06": (11.266028, 0.746794, 7.11378),
    "EE07": (4.0, 4.0, 7.0),
    "EE08": (2.0, 4.0, 10.0),
    "EE09": (4.0, 4.0, 4.0),
}


def close(a, b):
    return abs(a - b) <= TOL


def check_preset(code):
    r = solve_preset(code)
    idq, vgsq, vdsq = EXPECTED[code]
    assert r["status"] == "OK", (code, r)
    assert close(r["idq_ma"], idq), (code, r["idq_ma"], idq)
    assert close(r["vgsq_v"], vgsq), (code, r["vgsq_v"], vgsq)
    assert close(r["vdsq_v"], vdsq), (code, r["vdsq_v"], vdsq)
    # device equation at Q
    assert close(device_current_ma(r["device"], r["vgsq_v"], r["params"]), r["idq_ma"]), code
    # bias relation at Q: VGSQ = VG0 - IDQ*Reff
    assert close(r["vgsq_v"], r["vg0_v"] - r["idq_ma"] * r["reff_kohm"]), code
    # node-voltage consistency
    p = r["params"]
    assert close(r["vs_v"], r["idq_ma"] * p["rs"]), code
    assert close(r["vd_v"], p["vdd"] - r["idq_ma"] * p["rd"]), code
    assert close(r["vdsq_v"], r["vd_v"] - r["vs_v"]), code
    # Q inside the plotted transfer range
    assert r["transfer"]["x_min"] - TOL <= r["vgsq_v"] <= r["transfer"]["x_max"] + TOL, code
    print(f"{code}: PASS  IDQ={r['idq_ma']} mA  VGSQ={r['vgsq_v']} V  VDSQ={r['vdsq_v']} V  status=OK")


def check_extra_cases():
    # e-MOSFET cutoff: VG ต่ำกว่า VT
    r = solve_fet("emos", "fixed", dict(vdd=15, rd=2, rs=0, vt=2, k=1, vg=1))
    assert r["status"] == "CUTOFF" and r["idq_ma"] == 0.0, r
    print("eMOS fixed VG<VT cutoff: PASS")

    # JFET cutoff: VG ต่ำกว่า VP
    r = solve_fet("jfet", "fixed", dict(vdd=15, rd=2, rs=0, idss=8, vp=-4, vg=-5))
    assert r["status"] == "CUTOFF" and r["idq_ma"] == 0.0, r
    print("JFET fixed VG<=VP cutoff: PASS")

    # JFET invalid: VGS บวก (นอกโดเมน Shockley ของ JFET) ต้องไม่คืนคำตอบปลอม
    r = solve_fet("jfet", "fixed", dict(vdd=15, rd=2, rs=0, idss=8, vp=-4, vg=1))
    assert r["status"] == "INVALID" and r["idq_ma"] is None, r
    print("JFET fixed VG>0 invalid: PASS")

    # Saturation warning: ลด VDD ของ EE02 จน VDS ไม่ผ่านเกณฑ์
    r = solve_fet("jfet", "self", dict(vdd=3, rd=2, rs=1, idss=8, vp=-4))
    assert r["status"] == "WARNING", r
    print("EE02 with low VDD saturation warning: PASS")

    # Input ที่ผิดต้อง raise ValueError (ข้อความระบุช่อง)
    bad_calls = [
        ("emos", "self", dict(vdd=15, rd=2, rs=1, vt=2, k=1)),          # คู่อุปกรณ์/วงจรที่ไม่รองรับ
        ("jfet", "self", dict(vdd=15, rd=2, rs=0, idss=8, vp=-4)),      # Self ต้องมี RS>0
        ("jfet", "self", dict(vdd=15, rd=2, rs=1, idss=8, vp=4)),       # VP ต้องลบ
        ("emos", "fixed", dict(vdd=15, rd=2, rs=0, vt=2, k=0, vg=4)),   # K ต้อง > 0
    ]
    for device, bias, params in bad_calls:
        try:
            solve_fet(device, bias, params)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {device}/{bias} {params}")
    print("invalid inputs raise ValueError: PASS")


if __name__ == "__main__":
    for code in sorted(EXPECTED):
        check_preset(code)
    check_extra_cases()
    print("ALL PASS")
